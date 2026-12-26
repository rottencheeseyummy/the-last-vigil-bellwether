"""blender -b --python verify.py -- <glb> ...   sanity checks on exported files"""
import bpy, sys, os, math, random, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from envlib import CONTRACT, LAYOUT, OUT
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args = sys.argv[sys.argv.index('--') + 1:] or [os.path.join(OUT, f) for f in sorted(os.listdir(OUT)) if f.endswith('.glb')]
for path in args:
    if not os.path.isabs(path): path = os.path.join(OUT, path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    ob = [o for o in bpy.data.objects if o.type == 'MESH']; ren = [o for o in ob if 'colonly' not in o.name]; col = [o for o in ob if 'colonly' in o.name]
    mats = {m.name.split('.')[0] for o in ren for m in o.data.materials if m}; bad = mats - CONTRACT
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ren)
    P, F, own = [], [], []
    for o in ren:
        b = len(P); P += [o.matrix_world @ v.co for v in o.data.vertices]; F += [[b + i for i in p.vertices] for p in o.data.polygons]; own += [(o.name, o.data.materials[p.material_index].name) for p in o.data.polygons]
    A = np.array([tuple(p) for p in P]); lo, hi = A.min(0), A.max(0)
    novc = [o.name for o in ren if not o.data.color_attributes]; nouv = [o.name for o in ren if not o.data.uv_layers]
    print('==', os.path.basename(path), 'KB', os.path.getsize(path) // 1024, 'tris', tris, 'objs', len(ren), 'col', len(col), 'empties', sum(o.type == 'EMPTY' for o in bpy.data.objects), 'bounds', np.round(lo, 2), np.round(hi, 2), 'BADMAT' if bad else '', bad or '', 'NOVC' if novc else '', 'NOUV' if nouv else '', 'IMAGES' if bpy.data.images else '')
    rid = os.path.basename(path)[5:-4]
    if rid in LAYOUT['rooms'] and path.find('room_') >= 0:
        r = LAYOUT['rooms'][rid]; bvh = BVHTree.FromPolygons(P, F); rnd = random.Random(1); pts = []
        segs = r.get('segments') or ([dict(x=[-6, 6], z=[-118, -106])] if r.get('shape') else [r])
        for s in segs:
            for _ in range(160):
                x, z = rnd.uniform(s['x'][0] + .5, s['x'][1] - .5), rnd.uniform(s['z'][0] + .5, s['z'][1] - .5); fl = r['floor']
                if 'floor_end' in r:
                    dv = r['descends']; q = {'-z': s['z'][1] - z, '+x': x - s['x'][0]}[dv]; Ln = (s['z'][1] - s['z'][0]) if 'z' in dv else (s['x'][1] - s['x'][0]); ld = r['landing']
                    fl += (r['floor_end'] - r['floor']) * min(1, max(0, (q - ld) / (Ln - 2 * ld)))
                pts.append(Vector((x, -z, fl + rnd.choice([.6, 1.4, 1.9]))))
        back, miss, tot = {}, 0, 0; leak = []
        for p in pts:
            hs = []
            for _ in range(60):
                d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(); h = bvh.ray_cast(p, d)
                hs.append((h, d))
            bk = sum(h[1] is not None and h[1].dot(d) > 0 for h, d in hs)
            if bk > 30: continue  # point sits inside a solid
            for h, d in hs:
                tot += 1
                if h[0] is None:
                    miss += 1; ok = False
                    for o in LAYOUT['openings'].values():
                        if rid not in o['rooms']: continue
                        gx, gy, gz = o['pos']; k = 0 if o['normal'] == 'x' else 1; c = (gx, -gz, gy)
                        if abs(d[k]) < 1e-6: continue
                        t = (c[k] - p[k]) / d[k]; q = p + d * t
                        if t > 0 and abs(q[1 - k] - c[1 - k]) < o['w'] / 2 + .3 and -.3 < q.z - gy < o['h'] + .3: ok = True
                    if not ok:
                        t = min((((hi[i] if d[i] > 0 else lo[i]) - p[i]) / d[i]) for i in range(3) if abs(d[i]) > 1e-6); leak.append(tuple(round(x, 1) for x in p + d * t))
                elif h[1].dot(d) > 1e-4: back[own[h[2]]] = back.get(own[h[2]], 0) + 1
        print('   LEAKS', len(leak), leak[:10]) if leak else None
        print('   rays', tot, 'miss %.2f%%' % (100 * miss / max(tot, 1)), 'backfaces %.2f%%' % (100 * sum(back.values()) / max(tot, 1)), sorted(back.items(), key=lambda a: -a[1])[:8])
        # openings: straight ray through each doorway centre and near its corners must be free
        for n, o in LAYOUT['openings'].items():
            if rid not in o['rooms']: continue
            gx, gy, gz = o['pos']; c = Vector((gx, -gz, gy)); ax = Vector((1, 0, 0)) if o['normal'] == 'x' else Vector((0, 1, 0)); u = Vector((0, 1, 0)) if o['normal'] == 'x' else Vector((1, 0, 0))
            bl = []
            for a in (-.49, -.25, 0, .25, .49):
                for hh in (.03, .5, .97):
                    q = c + u * (o['w'] * a) + Vector((0, 0, o['h'] * hh))
                    for s in (1, -1):
                        h = bvh.ray_cast(q, ax * s, .45)
                        if h[0] is not None: bl.append((a, hh, s, own[h[2]]))
            print('   opening', n, 'clear' if not bl else 'BLOCKED %s' % bl[:3])
