"""Offline GLB furnishing audit. Requires NumPy, SciPy and Pillow."""
import json
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / 'assets/models'
LAYOUT = json.loads((ROOT / 'resources/layout.json').read_text())


@lru_cache(None)
def info(name):
    return json.loads((ROOT / f'blender_source/props/_info/{name}.json').read_text())


def glb(path):
    data = path.read_bytes()
    size, = struct.unpack_from('<I', data, 12)
    doc = json.loads(data[20:20+size])

    def array(index):
        a = doc['accessors'][index]
        view = doc['bufferViews'][a['bufferView']]
        offset = 28 + size + view.get('byteOffset', 0) + a.get('byteOffset', 0)
        dt = np.dtype({5126:'<f4', 5125:'<u4', 5123:'<u2', 5121:'u1'}[a['componentType']])
        width = {'SCALAR':1, 'VEC3':3}[a['type']]
        return np.ndarray((a['count'], width), dt, data, offset,
                          (view.get('byteStride', width*dt.itemsize), dt.itemsize))

    def visit(index, parent):
        node = doc['nodes'][index]
        mat = np.eye(4)
        mat[:3,:3] = Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix() * node.get('scale',1)
        mat[:3,3] = node.get('translation',0)
        world = parent @ (np.reshape(node['matrix'],(4,4)).T if 'matrix' in node else mat)
        if 'mesh' in node:
            for prim in doc['meshes'][node['mesh']]['primitives']:
                v = array(prim['attributes']['POSITION']) @ world[:3,:3].T + world[:3,3]
                yield node['name'], v[array(prim['indices']).reshape(-1,3)].astype('f')
        for child in node.get('children',[]):
            yield from visit(child,world)

    for root in doc['scenes'][doc.get('scene',0)]['nodes']:
        yield from visit(root,np.eye(4))


class Mesh:
    def __init__(self, triangles):
        self.t = triangles
        self.lo = triangles.min(1)
        self.hi = triangles.max(1)
        self.low = self.lo.min(0)
        self.high = self.hi.max(0)

    def subset(self, low, high):
        mask = np.ones(len(self.t),bool)
        for i in (0,2,1):
            mask &= (self.hi[:,i]>=low[i]) & (self.lo[:,i]<=high[i])
        return self.t[mask]

    def hits(self, point, axis=1):
        low = np.array(point,float)-1e-5
        high = low+2e-5
        low[axis],high[axis] = -np.inf,np.inf
        t = self.subset(low,high)
        i,j = (axis+1)%3,(axis+2)%3
        a,b,c = t.transpose(1,0,2)
        u,v,w = b-a,c-a,np.array(point)-a
        det = u[:,i]*v[:,j]-u[:,j]*v[:,i]
        with np.errstate(divide='ignore', invalid='ignore'):
            s = (w[:,i]*v[:,j]-w[:,j]*v[:,i])/det
            r = (u[:,i]*w[:,j]-u[:,j]*w[:,i])/det
            ok = (s>=-1e-4)&(r>=-1e-4)&(r+s<=1.0001)
            return (a[:,axis]+s*u[:,axis]+r*v[:,axis])[ok]


@lru_cache(2)
def room(name):
    parts = list(glb(MODELS/f'environment/room_{name}.glb'))
    return tuple(Mesh(np.concatenate([t for n,t in parts if ('-colonly' in n)==col]))
                 for col in (False,True))


@lru_cache(None)
def prop(name):
    return np.concatenate([t for n,t in glb(MODELS/f'props/{name}.glb') if '-colonly' not in n])


def room_at(p):
    x,y,z = p[:3]
    def distance(r):
        if 'center' in r:
            return max(0,np.hypot(x,z+112)-10)
        return min(max(0,b['x'][0]-x,x-b['x'][1],b['z'][0]-z,z-b['z'][1])
                   for b in r.get('segments',[r]))
    return min(LAYOUT['rooms'], key=lambda k:distance(LAYOUT['rooms'][k]))


def markers(name):
    return json.loads((ROOT/f'blender_source/environment/markers/{name}.json').read_text())['markers']


def oriented_hit(t, center, half, rotation):
    """Triangle vs oriented box, using all separating axes."""
    v = (t-center) @ rotation
    v = v[((v.min(1)<half)&(v.max(1)>-half)).all(1)]
    if not len(v):
        return False
    edges = np.roll(v,-1,axis=1)-v
    axes = np.concatenate([np.cross(edges[:,0],edges[:,1])[:,None,:],
                           *(np.cross(edges,i) for i in np.eye(3))],1)
    radii = abs(axes) @ half
    dots = v @ axes.transpose(0,2,1)
    return ((dots.min(1)<=radii+1e-8)&(dots.max(1)>=-radii-1e-8)).all(1).any()


class Item(Mesh):
    def __init__(self,e,index):
        self.entry = e
        self.name = e.get('a',e.get('model'))
        self.label = f"{index} {e.get('id',self.name)}"
        self.p = np.array(e['p'],float)
        self.rot = Rotation.from_euler('YXZ',[e.get(k,0) for k in ('r','rx','rz')],degrees=True).as_matrix()
        v = prop(self.name)*e.get('s',1)
        self.center = (v.min((0,1))+v.max((0,1)))/2 @ self.rot.T+self.p
        self.half = np.ptp(v,axis=(0,1))/2
        self.meta = info(self.name)
        self.mount = self.meta['mount']
        if self.mount=='wall' and self.rot[1,2]>.999:
            self.mount='floor'  # flat wreath
        super().__init__(v @ self.rot.T+self.p)

    def intersects(self,other):
        t = other.subset(self.low,self.high)
        if self.mount=='hang' and len(t):
            # Separate canopy, chain and shade so empty air beside the chain stays empty.
            for y in np.arange(self.low[1],self.high[1],.08):
                section = self.subset(self.low*[1,0,1]+[0,y,0], self.high*[1,0,1]+[0,y+.08,0])
                if not len(section):
                    continue
                low,high=section.min((0,1)),section.max((0,1))
                low[1],high[1]=y,min(y+.08,self.high[1]-.03)
                if high[1]>y and oriented_hit(t,(low+high)/2,(high-low)/2,np.eye(3)):
                    return True
            return False
        return len(t) and oriented_hit(t,self.center,np.maximum(.001,self.half-.030),self.rot)

    def front(self):
        # Wall-contact plane is at local zero. Read the protruding side from _info.
        box = self.meta['aabb_godot']
        sign = np.sign(box['max'][2]+box['min'][2])
        if not sign:
            raise ValueError(f'{self.label}: ambiguous wall depth')
        return self.rot[:,2]*sign


def audit_item(obj,shell,items,marks):
    p = obj.p
    wall = obj.mount=='wall'
    hang = obj.mount=='hang'
    direction = obj.front() if wall else np.array([0,-1 if hang else 1,0])
    axis = abs(direction).argmax()
    if wall or hang:
        hits = np.concatenate([shell.hits(p+obj.rot[:,0]*u+obj.rot[:,1 if wall else 2]*v,axis)
                               for u in (0,-.04,.04) for v in (0,-.04,.04)])
        distances = (hits-p[axis])*direction[axis]
        near = distances[abs(distances)<.025]
        if not len(near):
            yield f"detached {obj.mount}, nearby offsets {np.unique(distances[abs(distances)<.6].round(3))}"
        if wall:
            # A short ray from the room side must reach the backplate, not the opposite face.
            r = LAYOUT['rooms'][room_at(p)]
            if 'x' in r and np.dot(direction, [np.mean(r['x'])-p[0],0,np.mean(r['z'])-p[2]])<0:
                yield "faces into wall"
    else:
        hits = [shell.hits(p)]
        if obj.entry.get('k') in ('candle','candles'):
            # Include pointed finials whose apex is smaller than ray roundoff.
            tip = shell.subset(p-.003,p+.003).reshape(-1,3)
            hits.append(tip[np.linalg.norm(tip-p,axis=1)<.003,1])
        for other in items:
            if other is not obj and other.low[1]<obj.low[1]-.015 and np.all(
                    (other.low[[0,2]]<=p[[0,2]]) & (other.high[[0,2]]>=p[[0,2]])):
                hits.append(other.hits(p))
        h = np.concatenate(hits)
        below = h[h<=obj.low[1]+.10]
        if not len(below):
            yield "no support"
        elif abs(obj.low[1]-below.max())>.015:
            yield f"base {obj.low[1]:.3f}, support {below.max():.3f}"
    if 'model' in obj.entry:
        if 'light_at' in obj.entry and not np.allclose(obj.entry['light_at'],obj.rot @ obj.meta['markers']['mk_light'],atol=.01):
            yield "light offset misses bulb"
        # The portable desk lamp has no room fixture. It must sit on the office desk.
        if obj.name=='desk_lamp':
            if not any(o.name=='office_desk' and np.any(abs(o.hits(p)-obj.low[1])<.015) for o in items):
                yield "desk lamp off desk"
        else:
            kind = 'candle' if obj.entry['k'].startswith('candle') else (
                'chandelier' if obj.name.startswith('chandelier') else 'light')
            for m in marks:
                if m['kind']!=kind:
                    continue
                delta = p-m['position']
                if wall and np.dot(direction,m.get('facing',[0,0,0]))<.99:
                    continue
                if np.linalg.norm(np.delete(delta,axis))<.01 and abs(delta[axis])<(.4 if hang else .05):
                    break
            else:
                yield "off fixture marker"
    if obj.intersects(shell):
        yield "shell penetration"
    for key,o in LAYOUT['openings'].items():
        half = np.array([1.4,o['h']/2,o['w']/2])
        if o['normal']=='z':
            half=half[::-1]
        center=np.array(o['pos'])+[0,half[1],0]
        if np.all(obj.high>center-half) and np.all(obj.low<center+half) and oriented_hit(obj.t,center,half,np.eye(3)):
            yield f'blocks {key}'


def check(data):
    entries = data['props']+[e for e in data['lights'] if 'model' in e]
    objects = [Item(e,i) for i,e in enumerate(entries)]
    errors=[]
    for name in LAYOUT['rooms']:
        items=[i for i in objects if room_at(i.p)==name]
        shell,col=room(name)
        for ix,obj in enumerate(items):
            for msg in audit_item(obj,shell,items,markers(name)):
                errors.append(f"{name} {obj.label}: {msg}")
            for other in items[:ix]:
                if np.any(np.minimum(obj.high,other.high)-np.maximum(obj.low,other.low)<=.03):
                    continue
                if {obj.name,other.name}=={'bier_cloth','coffin_bier'} and np.array_equal(obj.p,other.p) and np.allclose(obj.rot,other.rot):
                    continue  # purpose-made cover
                if obj.intersects(other) or other.intersects(obj):
                    errors.append(f"{name} {obj.label} intersects {other.label}")
        errors.extend(access(name,col,items,data))
    if errors:
        print(*errors,sep='\n')
    print(f"{len(objects)} models, {len(data['anchors'])} anchors, "
          f"{len(data['patrol'])} patrol points, {len(data['hides'])} hides, {len(errors)} issues")
    return bool(errors)


def access(name,col,items,data):
    # Rasterize the exported collision shell and conservative prop footprints.
    # Only walkable horizontal faces supply ground. Open doors seed each room.
    floor = LAYOUT['rooms'][name]['floor']
    points = [(f"patrol {i}",p,True) for i,p in enumerate(data['patrol'])]
    points += [(f"hide {i}",h['p'],True) for i,h in enumerate(data['hides'])]
    standing = set("""start crane hall_far office_stand archive_back corridor_end corridor_mid
                      corridor_near corridor_start mourning_center crypt_entry crypt_far crypt_center
                      crypt_pillar crypt_east unnamed_stand unnamed_corner passage_corner passage_mid
                      sealed_entry sealed_far sealed_stand""".split())
    points += [(k,p,k in standing or k.startswith('crypt_front_') or abs(p[1]-floor)<.025)
               for k,p in data['anchors'].items()]
    points = [t for t in points if room_at(t[1])==name]
    if not points:
        return
    scale=25
    origin = col.low[[0,2]]-1
    size = tuple(np.ceil((col.high[[0,2]]+1-origin)*scale).astype(int))
    def pixel(p):
        return np.rint((np.asarray(p)[...,[0,2]]-origin)*scale).astype(int)
    ground=Image.new('L',size)
    obstacles=Image.new('L',size)
    walk,block=ImageDraw.Draw(ground),ImageDraw.Draw(obstacles)
    for t in col.t:
        y=t[:,1]-floor
        polygon=pixel(t).flatten().tolist()
        if np.ptp(y)<.01 and -.12<=y.max()<=.48:
            walk.polygon(polygon,fill=1)
        if y.max()>.48 and y.min()<1.75:
            block.polygon(polygon,fill=1)
    for obj in items:
        if obj.low[1]>=floor+1.75 or obj.high[1]<=floor:
            continue
        v=obj.t.reshape(-1,3)
        block.polygon(pixel(v[ConvexHull(v[:,[0,2]]).vertices]).flatten().tolist(),fill=1)
    free=np.asarray(ground).astype(bool)&~np.asarray(obstacles).astype(bool)
    labels,_=ndimage.label(ndimage.distance_transform_edt(free)>=.35*scale)
    def nearby(p,r):
        x,z=pixel(p)
        d=int(np.ceil(r*scale))
        region=labels[max(0,z-d):z+d+1,max(0,x-d):x+d+1]
        if not region.size:
            return set()
        zz,xx=np.indices(region.shape)
        return set(region[(xx-d)**2+(zz-d)**2<=(r*scale)**2])-{0}
    reachable=set()
    for opening in LAYOUT['openings'].values():
        if name in opening['rooms']:
            reachable.update(nearby(opening['pos'],.95))
    for key,p,stand in points:
        if stand and not np.any(abs(col.hits(p[:3])-p[1])<.04):
            yield f'{name} {key} at {p}: no collision floor at feet'
        if not reachable.intersection(nearby(p,0 if stand else 1.25)):
            yield f'{name} {key} at {p}: no reachable capsule'
    if name=='crypt':
        for m in markers(name):
            if m['kind']!='tomb':
                continue
            key=m['tomb']
            x,_,z=m['position']
            for prefix in ('crypt_','crypt_front_'):
                p=data['anchors'][prefix+key]
                if abs(p[2]-z)>.01 or abs(p[0])>abs(x)+.01 or abs(p[3]+90*np.sign(x))>.01:
                    yield f'{prefix+key} misses tomb front'



if __name__=='__main__':
    raise SystemExit(check(json.loads((ROOT/'resources/placements.json').read_text())))

