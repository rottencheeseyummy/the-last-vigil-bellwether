"""blender -b --factory-startup -P mourner_cloth.py -- skirts|top|veil     drapes the garments with Blender's cloth solver and stores the settled shape
Every garment is a clean (rows x columns) grid at simulation density; the game mesh is every 2nd row/column of it, the rest feeds the normal map."""
import bpy, sys, os, pickle, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mourner_sdf import *
from mourner_dims import *
from mourner_dims import _u
HERE = os.path.dirname(os.path.abspath(__file__)); BD = os.path.join(HERE, 'mourner_build')
which = sys.argv[sys.argv.index('--')+1]; rng = np.random.default_rng(7)
from mourner_bodysdf import body_sdf
def tob(v): return np.stack([v[:, 0], -v[:, 1], v[:, 2]], 1)/100
def fromb(v): return np.stack([v[:, 0], -v[:, 1], v[:, 2]], 1)*100
def grid_q(nr, nc, wrap):
    i = np.arange(nr-1)[:, None]*nc; c = np.arange(nc if wrap else nc-1)[None]; c2 = (c+1) % nc
    return np.stack([i+c, i+c2, i+nc+c2, i+nc+c], -1).reshape(-1, 4)
def mkobj(name, v, faces):
    me = bpy.data.meshes.new(name); me.from_pydata(tob(v).tolist(), [], [list(map(int, f)) for f in faces]); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); ob.select_set(False); return ob
def collider(name, v, faces, th=.004, fr=8):
    ob = mkobj(name, v, faces); ob.modifiers.new('c', 'COLLISION'); ob.collision.thickness_outer = th; ob.collision.cloth_friction = fr; ob.collision.use_culling = False; return ob
def sim(name, v, q, pin, frames, mass=.3, bend=.5, tension=15, qual=7, selfcol=False, shrink=0.0, th=.004, grav=1.0, air=1.0, pressure=0, damping=5):
    ob = mkobj(name, v, q); g = ob.vertex_groups.new(name='pin')
    for w in np.unique(np.round(pin, 2)):
        if w > 0: g.add([int(i) for i in np.where(np.round(pin, 2) == w)[0]], float(w), 'REPLACE')
    m = ob.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = qual; s.mass = mass; s.air_damping = air
    s.tension_stiffness = s.compression_stiffness = tension; s.shear_stiffness = tension*.4; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = damping; s.shear_damping = damping; s.bending_damping = .5
    s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.0; s.shrink_min = -shrink; s.effector_weights.gravity = grav
    if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
    c = m.collision_settings; c.use_collision = True; c.distance_min = th; c.collision_quality = 3; c.use_self_collision = selfcol; c.self_distance_min = .004
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames; sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; t = time.time()
    for f in range(1, frames+1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh(); out = np.empty(len(v)*3); me.vertices.foreach_get('co', out); print(name, 'sim', round(time.time()-t, 1), 's'); out = fromb(out.reshape(-1, 3))
    bpy.data.objects.remove(ob); return out
bpy.ops.wm.read_factory_settings(use_empty=True)
B = pickle.load(open(os.path.join(BD, 'body.pkl'), 'rb')); bv, bq, bt = B['body']; fv, fq, ft = B['boot']
def noise1(th, n, seed):     # periodic noise
    r = np.random.default_rng(seed); return sum(r.normal()*np.sin(k*th+r.uniform(0, 6.28))/k**.6 for k in range(1, n+1))/np.sqrt(n)*1.0
if which == 'skirts':
    collider('body', bv, list(bq)+list(bt), .008)
    for s in (1, -1): collider('boot', fv*[s, 1, 1], list(fq)+list(ft), .004)
    fl = np.array([[-200, -200, 0], [200, -200, 0], [200, 200, 0], [-200, 200, 0]], float); collider('floor', fl, [(0, 1, 2, 3)], .002, 15)
    out = {}
    for name, nr, nc, z0, hemz, rf, rb, npl, amp, seed in (('under', 73, 192, 128.5, .4, 32, 46, 17, 2.6, 3), ('over', 97, 256, 131.0, 13.0, 34, 50, 22, 3.0, 11)):
        th = np.linspace(0, 2*np.pi, nc, endpoint=False); s = np.linspace(0, 1, nr)     # th 0 = front, + to her left
        ph = npl*th+1.6*noise1(th, 7, seed); irr = .75+.35*noise1(th, 9, seed+1)
        hem = hemz+(1.2 if name == 'under' else 3.5)*noise1(th, 26, seed+2)+(-1.5 if name == 'under' else -7)*(.5-.5*np.cos(th))
        P = np.zeros((nr, nc, 3))
        for j, t in enumerate(s):
            z = z0+(hem-z0)*t; back = .5-.5*np.cos(th); W0 = 1/np.sqrt((np.sin(th)/(10.9 if name == 'over' else 9.9))**2+(np.cos(th)/(9.3 if name == 'over' else 8.3))**2); R = W0+(rf*(1-back)+rb*back-W0)*(t**.72); 
            hip = 16.8*np.exp(-((z-113)/15)**2); R = np.maximum(R, hip+1.5*(t > .05)); A = amp*(.04+.40*smooth(0, .12, t)+.75*t)*irr; 
            r = R+A*(np.sin(ph)+.35*np.sin(2*ph+1)); sq = .90+.10*t
            P[j] = np.stack([np.sin(th)*r*1.0, np.cos(th)*r*(1-.10*np.sin(np.clip(t*3,0,1)*np.pi/2)*(1-t))-1.6-2*back*t, z], -1)
        v = P.reshape(-1, 3); q = grid_q(nr, nc, True); pin = np.zeros((nr, nc)); pin[0] = 1; pin[1] = .8
        r = sim(name, v, q, pin.ravel(), 70, mass=.35, bend=.8 if name == 'over' else .5, tension=20, qual=7, th=.005); out[name] = r.reshape(nr, nc, 3); out[name+'_init'] = P
        collider(name+'_c', r, list(q), .006)
    pickle.dump(out, open(os.path.join(BD, 'cloth_skirts.pkl'), 'wb'))
if which == 'top':
    out = {}
    torso = lambda p: body_sdf(p, False)
    # corseted torso: rays from the spine onto the clay
    nr, nc = 65, 145-1; th = np.linspace(0, 2*np.pi, nc, endpoint=False); P = np.zeros((nr, nc, 3)); O = np.zeros((nr, nc, 3)); nl = 40
    for j in range(nr):
        k_ = j/(nr-1); z = np.interp(k_, [0, .5, 1], [126.5, 160, 176]); o = V(0, -2.2-1.8*min(1, k_*1.6), z); e = np.radians(77*smooth(.38, 1.02, k_))
        d = np.stack([np.sin(th)*np.cos(e), np.cos(th)*np.cos(e), np.full(nc, np.sin(e))], -1); t = np.full(nc, 2.0)
        for _ in range(60): t = t-np.clip(torso(o+d*t[:, None])-1.0, -1.5, 1.5)*.8
        P[j] = o+d*t[:, None]
    v = P.reshape(-1, 3); q = grid_q(nr, nc, True); col = collider('body', bv, list(bq)+list(bt), .004, 20)
    pin = np.zeros((nr, nc)); pin[:3] = 1; pin[-4:] = 1; pin[3:, :] += .0
    r = sim('bodice', v, q, pin.ravel(), 45, mass=.25, bend=.5, tension=22, shrink=.022, th=.003, grav=.6); out['bodice'] = r.reshape(nr, nc, 3); out['bodice_init'] = P
    a, b, c = J['upperarm'], J['forearm'], J['hand']; nr, nc = 129, 72; th = np.linspace(0, 2*np.pi, nc, endpoint=False); P = np.zeros((nr, nc, 3)); start = a+V(-3.6, .2, .4)
    L1 = np.linalg.norm(b-start); L2 = np.linalg.norm(c-b); tot = L1+L2-1.0
    for j in range(nr):
        l = tot*j/(nr-1); k = smooth(L1-5, L1+5, l); d = _u(_u(b-start)*(1-k)+_u(c-b)*k); p = start+_u(b-start)*l if l < L1 else b+_u(c-b)*(l-L1)
        sm = 1.2*np.exp(-((l-L1)/4)**2); p = p+_u(_u(start-b)+_u(c-b))*sm*.3
        fx = _u(np.cross(d, V(0, 1, 0))); fy = np.cross(fx, d); fy = fy if fy[1] > 0 else -fy
        arm = np.interp(l, [0, 12, 26, L1, L1+9, L1+26, tot], [4.4, 3.7, 3.1, 2.8, 3.0, 2.3, 2.05]); ease = np.interp(l, [0, 5, 14, L1, L1+14, tot-5, tot], [.9, 2.0, 1.8, 1.6, 1.15, .7, .55])
        r = arm+ease+.18*np.sin(9*th+l*.13)*np.interp(l, [0, 6, 20], [.6, 1.2, .3]); P[j] = p+np.outer(np.cos(th)*r, fx)+np.outer(np.sin(th)*r, fy)
    pin = np.zeros((nr, nc)); pin[:4] = 1; pin[-6:] = 1; r = sim('sleeve', P.reshape(-1, 3), grid_q(nr, nc, True), pin.ravel(), 50, mass=.2, bend=.35, tension=18, shrink=.06, th=.003, grav=.8); out['sleeve'] = r.reshape(nr, nc, 3)
    pickle.dump(out, open(os.path.join(BD, 'cloth_top.pkl'), 'wb'))
if which == 'veil':
    S = pickle.load(open(os.path.join(BD, 'cloth_skirts.pkl'), 'rb')); Tp = pickle.load(open(os.path.join(BD, 'cloth_top.pkl'), 'rb')); hd = pickle.load(open(os.path.join(BD, 'head.pkl'), 'rb'))
    f = hd['parts'][0]; hvv = f['v'].copy()                      # head inflated by the hair volume
    n = vnormals(hvv, [f['q'], f['t']]); n *= np.sign((n*(hvv-V(0, -1, 0))).sum(1).mean()); up = smooth(-3, 3, hvv[:, 2])*smooth(8, 4, hvv[:, 1])+smooth(2, -2, hvv[:, 1])*smooth(-16, -8, hvv[:, 2]); hvv = hvv+n*(1.0*np.clip(up, 0, 1))[:, None]
    collider('head', hvv*HEAD_S+HEAD_O, list(f['q'])+list(f['t']), .004, 25)
    for nm in ('over',): c = S[nm]; collider(nm, c.reshape(-1, 3), list(grid_q(*c.shape[:2], True)), .006, 6)
    c = Tp['bodice']; collider('b', c.reshape(-1, 3), list(grid_q(*c.shape[:2], True)), .006, 15); c = Tp['sleeve']
    ang = np.radians(33); r_ = c.reshape(-1, 3)-J['upperarm']; c2 = np.stack([r_[:, 0]*np.cos(ang)+r_[:, 2]*np.sin(ang), r_[:, 1], r_[:, 2]*np.cos(ang)-r_[:, 0]*np.sin(ang)], -1)+J['upperarm']      # arms hanging: that is how she is seen
    for s in (1, -1): collider('s', c2*[s, 1, 1], list(grid_q(*c.shape[:2], True)), .006, 10)
    nr, nc = 141, 129; b = np.radians(np.linspace(-112, 112, nc)); t = np.linspace(0, 1, nr); P = np.zeros((nr, nc, 3))
    band = np.stack([8.35*np.sin(b), .6-1.5*np.cos(b)+1.3*np.abs(np.sin(b)), 2.7+9.35*np.cos(b)], -1)*HEAD_S+HEAD_O
    cb = np.clip(np.cos(b), 0, 1)**.8; Ln = 82+66*cb; dr = np.stack([np.sin(b)*(.30+.35*cb), -cb*.95-.12, -.80*(1-cb)-.15], -1); dr /= np.linalg.norm(dr, axis=1, keepdims=True)
    rp = 2.2*(np.sin(b*19+1.5*np.sin(b*3))+.5*np.sin(b*31+2))
    for j in range(nr):
        l = t[j]*Ln; amp = smooth(0, .25, t[j])*(.5+.9*t[j]); P[j] = band+dr*l[:, None]+np.outer(rp*amp, V(0, -.3, .9)); P[j, :, 2] += 1.2*np.sin(np.clip(l/9, 0, np.pi))
    pin = np.zeros((nr, nc)); pin[:2] = 1; pin[2] = .5
    r = sim('veil', P.reshape(-1, 3), grid_q(nr, nc, False), pin.ravel(), 95, mass=.12, bend=.05, tension=8, qual=6, th=.005, air=2.0); pickle.dump(dict(veil=r.reshape(nr, nc, 3)), open(os.path.join(BD, 'cloth_veil.pkl'), 'wb'))

if which == 'faceveil':
    hd = pickle.load(open(os.path.join(BD, 'head.pkl'), 'rb')); f = hd['parts'][0]; hvv = f['v'].copy(); n = vnormals(hvv, [f['q'], f['t']]); n *= np.sign((n*(hvv-V(0, -1, 0))).sum(1).mean()); up = smooth(-3, 3, hvv[:, 2])*smooth(9, 5, hvv[:, 1]); hvv = hvv+n*(.35+1.0*np.clip(up, 0, 1))[:, None]
    collider('head', hvv*HEAD_S+HEAD_O, list(f['q'])+list(f['t']), .006, 12); Tp = pickle.load(open(os.path.join(BD, 'cloth_top.pkl'), 'rb')); c = Tp['bodice']; collider('b', c.reshape(-1, 3), list(grid_q(*c.shape[:2], True)), .012, 15)
    nr, nc = 81, 65; b = np.radians(np.linspace(-24, 88, nc)); t = np.linspace(0, 1, nr); P = np.zeros((nr, nc, 3)); u = np.linspace(0, 1, nc)
    band = np.stack([8.55*np.sin(b), .6-1.5*np.cos(b)+1.3*np.abs(np.sin(b)), 2.9+9.55*np.cos(b)], -1)*HEAD_S+HEAD_O
    Ln = 25+21*smooth(0, .45, u)-7*smooth(.7, 1, u)+.9*np.sin(u*23)+.7*np.sin(u*41+1); dr = np.stack([.18*np.sin(b), np.full(nc, 1.0), np.full(nc, -.12)], -1); dr /= np.linalg.norm(dr, axis=1, keepdims=True); rp = .8*np.sin(u*26+1)+.5*np.sin(u*47)
    for j in range(nr): l = t[j]*Ln; P[j] = band+dr*l[:, None]+np.outer(rp*smooth(.05, .5, t[j]), V(0, .2, 1)); P[j, :, 2] += 1.0*np.sin(np.clip(l/8, 0, np.pi))
    pin = np.zeros((nr, nc)); pin[:2] = 1; pin[2] = .5
    r = sim('fv', P.reshape(-1, 3), grid_q(nr, nc, False), pin.ravel(), 90, mass=.12, bend=.08, tension=8, qual=7, th=.006, air=2.0).reshape(nr, nc, 3); print('lowest', r[..., 2].min(), 'front', r[..., 1].max()); pickle.dump(dict(v=r), open(os.path.join(BD, 'cloth_faceveil.pkl'), 'wb'))
