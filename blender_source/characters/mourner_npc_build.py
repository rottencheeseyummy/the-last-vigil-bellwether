"""blender -b --factory-startup -P mourner_npc_build.py -- crane|bearer     SDF clay -> quad retopo -> UVs, armature, weights, shape keys
-> mourner_npc_<who>_mesh.blend and mourner_build/<who>_paint.pkl (for mourner_npc_textures.py). cm; x her left, f forward, z up"""
import bpy, sys, os, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openvdb
from mourner_sdf import *
import mourner_dims as D
WHO = sys.argv[sys.argv.index('--')+1]; HERE = os.path.dirname(os.path.abspath(__file__)); BD = os.path.join(HERE, 'mourner_build')
bpy.ops.wm.read_factory_settings(use_empty=True); CR = WHO == 'crane'
u_ = D._u; tob = lambda v: np.stack([v[..., 0], -v[..., 1], v[..., 2]], -1)/100
if CR: J = dict(hips=(0, -1, 94), spine1=(0, -1, 100), spine2=(0, -1.6, 110), spine3=(0, -2.6, 120), neck=(0, -2.6, 133), head=(0, -.6, 142), crown=(0, 0, 163), clavicle=(1.8, .5, 130.5), upperarm=(14.2, -2.2, 129.6), hip=(8.2, -.5, 89), knee=(8.0, .8, 48), ankle=(7.6, -1.2, 9.5), ball=(8.4, 10.2, 2.2), toe=(8.8, 16.2, 2.0)); LA, LF, HS = 27., 24.5, np.array([.88, .655, .92])
else: J = dict(hips=(0, -1, 102), spine1=(0, -1, 109), spine2=(0, -2, 121), spine3=(0, -3.6, 134), neck=(0, -3.4, 152), head=(0, .6, 162), crown=(0, 1, 185), clavicle=(2, .5, 149), upperarm=(18.6, -2.8, 148.5), hip=(9.4, -.5, 97), knee=(9.6, 1.0, 53), ankle=(10.2, -1.4, 10.5), ball=(11.2, 11, 2.8), toe=(11.8, 18.5, 2.4)); LA, LF, HS = 31.5, 28.5, np.array([1.12, .76, 1.14])
J = {k: np.array(v, float) for k, v in J.items()}; J['forearm'] = J['upperarm']+D._a*LA; J['hand'] = J['forearm']+D._b*LF; HM = D.HM; h2b = lambda p: (np.asarray(p, float)*HS)@HM+J['hand']
FN = {f: [np.asarray(p) for p in D.F[f]] for f in D.FING}; HO = np.array([0, .6, 151.6])

# ---------------------------------------------------------------- mesh tools
def mesh_sdf(fn, lo, hi, h):
    lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi-lo)/h).astype(int)+1; ax = [lo[i]+h*np.arange(n[i]) for i in range(3)]; vol = np.empty(n, np.float32)
    for i in range(0, n[0], 12): vol[i:i+12] = fn(np.stack(np.meshgrid(ax[0][i:i+12], ax[1], ax[2], indexing='ij'), -1))
    g = openvdb.FloatGrid(background=3*h); g.copyFromArray(np.clip(vol/h, -3, 3)); v, q = g.convertToQuads(isovalue=0.0); return v*h+lo, np.asarray(q, int)
def retopo(fn, v, q, target, proj=4, sharp=False):
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); me.validate(); ob = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); r = bpy.ops.object.quadriflow_remesh(mode='FACES', target_faces=target, use_preserve_sharp=sharp, seed=3); me = ob.data
    V_ = np.array([x.co[:] for x in me.vertices]); Q = np.array([list(p.vertices) for p in me.polygons if len(p.vertices) == 4], int).reshape(-1, 4); T = np.array([list(p.vertices) for p in me.polygons if len(p.vertices) == 3], int).reshape(-1, 3); bpy.data.objects.remove(ob); V_ = project(fn, V_, proj)
    n = vnormals(V_, [Q, T]); g = grad(fn, V_)      # windings: outward along the gradient
    if (n*g).sum(1).mean() < 0: Q = Q[:, ::-1]; T = T[:, ::-1]
    print(' retopo', r, len(Q)*2+len(T)); return V_, Q, T
def clay(fn, lo, hi, h, target, **k):
    for f in (1, 1.07, .94, 1.15, .88, 1.25):      # QuadriFlow refuses the odd non-manifold voxel contact; another grid spacing avoids it
        v, q = mesh_sdf(fn, lo, hi, h*f); r = retopo(fn, v, q, target, **k)
        if len(r[1])*2+len(r[2]) < target*3: return r
    raise RuntimeError('retopo failed')
def unwrap(v, q, t, margin=.006):
    me = bpy.data.meshes.new('u'); me.from_pydata(tob(v).tolist(), [], [list(map(int, f)) for f in q]+[list(map(int, f)) for f in t]); ob = bpy.data.objects.new('u', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=margin); bpy.ops.object.mode_set(mode='OBJECT'); uv = np.empty(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); bpy.data.objects.remove(ob); uv = uv*[-1, 1]+[1, 0]      # the axis flip mirrors the islands: undo it
    return uv[:len(q)*4].reshape(-1, 4, 2), uv[len(q)*4:].reshape(-1, 3, 2)
paint = {}
def topaint(ts, part, v, q, t, uq, ut, **k):
    tri = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]], np.asarray(t, int).reshape(-1, 3)]); uv = np.concatenate([uq[:, [0, 1, 2]], uq[:, [0, 2, 3]], np.zeros((0, 3, 2)) if ut is None else ut]); paint.setdefault(ts, []).append(dict(part=part, tri=tri, uv=uv, v=v, n=vnormals(v, [tri]), **k))
def pack(sub, box): return [None if a is None else a*[box[2]-box[0], box[3]-box[1]]+np.array(box[:2]) for a in sub]
def noise3(p, f, s=0): return np.sin(p[..., 0]*f+1.3*np.sin(p[..., 1]*f*.7+s))*np.sin(p[..., 1]*f*1.1+1.1*np.sin(p[..., 2]*f*.8+s*2))*np.sin(p[..., 2]*f*.9+s*3)

# ---------------------------------------------------------------- skeleton
BONES = []
def bone(n, p, h, t): BONES.append((n, p, np.array(h, float), np.array(t, float)))
bone('hips', None, J['hips'], J['spine1']); bone('spine1', 'hips', J['spine1'], J['spine2']); bone('spine2', 'spine1', J['spine2'], J['spine3']); bone('spine3', 'spine2', J['spine3'], J['neck']); bone('neck', 'spine3', J['neck'], J['head']); bone('head', 'neck', J['head'], J['crown'])
if CR:
    HD = pickle.load(open(os.path.join(BD, 'crane_head.pkl'), 'rb')); bone('jaw', 'head', HD['hinge']+HO, V(0, 7.5, -11)+HO)
for s, x in ((1, 'l'), (-1, 'r')):
    m = np.array([s, 1, 1.])
    if CR: bone('eye_'+x, 'head', HD['eyec'][s]+HO, HD['eyec'][s]+HO+V(0, 2.5, 0))
    a, b, c = J['upperarm']*m, J['forearm']*m, J['hand']*m; bone('clavicle_'+x, 'spine3', J['clavicle']*m, a); bone('upperarm_'+x, 'clavicle_'+x, a, b); bone('forearm_'+x, 'upperarm_'+x, b, c); bone('forearm_twist_'+x, 'forearm_'+x, b*.5+c*.5, c); bone('hand_'+x, 'forearm_'+x, c, h2b(FN['middle'][0])*m)
    for f in D.FING:
        for i in range(3): bone(f'{f}_{i+1}_{x}', 'hand_'+x if i == 0 else f'{f}_{i}_{x}', h2b(FN[f][i])*m, h2b(FN[f][i+1])*m)
    bone('thigh_'+x, 'hips', J['hip']*m, J['knee']*m); bone('shin_'+x, 'thigh_'+x, J['knee']*m, J['ankle']*m); bone('foot_'+x, 'shin_'+x, J['ankle']*m, J['ball']*m); bone('toe_'+x, 'foot_'+x, J['ball']*m, J['toe']*m)
if CR: g_ = h2b(V(1.2, 9.2, -2.2))*[-1, 1, 1]; bone('keys_r', 'hand_r', g_, g_+V(0, 0, -6))      # the key ring always hangs straight down from the fingers
RN = 'CraneRig' if CR else 'BearerRig'; arm = bpy.data.armatures.new(RN); rig = bpy.data.objects.new(RN, arm); bpy.context.scene.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
for n, p, h, t in BONES:
    b = arm.edit_bones.new(n); b.head = tob(h); b.tail = tob(t)
    if p: b.parent = arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT'); BI = {b[0]: b for b in BONES}
def seg(p, a, b): ab = b-a; t = np.clip(((p-a)@ab)/(ab@ab), 0, 1); return np.linalg.norm(p-(a+t[:, None]*ab), axis=1), t
RAD = dict(hips=13, spine1=12, spine2=12, spine3=13, neck=6, head=9, clavicle=6, upperarm=5, forearm=4, thigh=8, shin=5.5, foot=4.5, toe=4)
def W(p, kinds, faces, sig=2.0, it=6, skirt=None):
    names = [b for b in BI if b.split('_')[0] in kinds and 'twist' not in b]; K = []
    for n in names:
        d, _ = seg(p, BI[n][2], BI[n][3]); k = d/RAD[n.split('_')[0]]; k = k+np.clip(-p[:, 0]*.35, 0, 9)*n.endswith('_l')+np.clip(p[:, 0]*.35, 0, 9)*n.endswith('_r'); K.append(k)
    K = np.array(K); K -= K.min(0); w = np.exp(-(K*sig)**1.5); w /= w.sum(0)
    if skirt is not None:      # a skirt hangs from the hips; the thighs only carry it along, blended wide across the middle
        k = smooth(J['hip'][2]+6, J['hip'][2]-26, p[:, 2])*skirt(p); l = smooth(-9, 9, p[:, 0]); a = .84*smooth(J['hip'][2]+4, J['hip'][2]-30, p[:, 2]); keep = {'hips': 1-a, 'thigh_l': a*l, 'thigh_r': a*(1-l)}
        for i, n in enumerate(names): w[i] = w[i]*(1-k)+keep.get(n, 0)*k
    E = np.vstack([np.stack([f[:, i], f[:, (i+1) % f.shape[1]]], 1) for f in faces if len(f) for i in range(f.shape[1])]); cnt = np.bincount(E.ravel(), minlength=len(p)).astype(float)
    for _ in range(it):
        for i in range(len(names)): s = np.bincount(E[:, 0], w[i][E[:, 1]], len(p))+np.bincount(E[:, 1], w[i][E[:, 0]], len(p)); w[i] = .5*w[i]+.5*s/np.maximum(cnt, 1)
    o = {n: w[i] for i, n in enumerate(names)}
    for x in 'lr':
        n = 'forearm_'+x
        if n in o: _, t = seg(p, BI[n][2], BI[n][3]); f = smooth(.25, .85, t); o['forearm_twist_'+x] = o[n]*f; o[n] = o[n]*(1-f)
    return o
def W_hand(p, x):      # p in the local frame of the Mourner's hand
    Ds, Ws = [], []
    for f in D.FING:
        P = np.array(FN[f]); d, t = polyline_dist(p, np.vstack([P[:3], P[3]+(P[3]-P[2])*.4])); ll = [np.linalg.norm(P[i+1]-P[i]) for i in range(3)]; s = t*(ll[0]+ll[1]+ll[2]*1.4); a = u_(P[1]-P[0]); s = np.where(s < .01, (p-P[0])@a, s); w1 = smooth(-1.0, 1.0, s) if f != 'thumb' else smooth(-1.6, 1.8, s); w2 = smooth(ll[0]-.75, ll[0]+.75, s); w3 = smooth(ll[0]+ll[1]-.6, ll[0]+ll[1]+.6, s); Ds.append(d/D.FR[f][0]); Ws.append({f'{f}_1_{x}': w1*(1-w2), f'{f}_2_{x}': w1*w2*(1-w3), f'{f}_3_{x}': w1*w2*w3, 'hand_'+x: 1-w1})
    K = np.array(Ds); K -= K.min(0); k = np.exp(-(K*2.6)**2); k /= k.sum(0); o = {}
    for i in range(5):
        for n, a in Ws[i].items(): o[n] = o.get(n, 0)+a*k[i]
    fa = smooth(-.8, -4.5, p[:, 1]); o = {n: a*(1-fa) for n, a in o.items()}; o['forearm_twist_'+x] = fa; return o

# ---------------------------------------------------------------- output objects
TOT = [0]
def emit(name, chunks, keys=()):
    """chunks: list of dict(v, q, t, mat or per-face mats, uq, ut, w, keys)"""
    vs, fs, us, ms, acc, n0 = [], [], [], [], {}, 0; N = sum(len(c['v']) for c in chunks); mats = []
    for c in chunks:
        v, q, t = c['v'], np.asarray(c['q'], int).reshape(-1, 4), np.asarray(c.get('t', []), int).reshape(-1, 3); mq = c['mq'] if 'mq' in c else [c['mat']]*len(q); mt = c['mt'] if 'mt' in c else [c['mat']]*len(t); vs.append(v)
        for F, U, M in ((q, c['uq'], mq), (t, c.get('ut'), mt)):
            for i, f in enumerate(F): fs.append((f[::-1]+n0).tolist()); us.append(np.asarray(U[i])[::-1]); mats.append(M[i]) if M[i] not in mats else None; ms.append(M[i])
        for b, a in c['w'].items(): acc.setdefault(b, np.zeros(N))[n0:n0+len(v)] += a
        n0 += len(v)
    v = np.vstack(vs); me = bpy.data.meshes.new(name); me.from_pydata(tob(v).tolist(), [], fs); seen = list(dict.fromkeys(ms))
    for m in seen: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set('material_index', np.array([seen.index(m) for m in ms], np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(fs), bool)); l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.concatenate(us).ravel()); l2 = me.uv_layers.new(name='UVDetail'); l2.data.foreach_set('uv', (np.concatenate(us)*24).ravel())
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); names = list(acc); A = np.array([acc[b] for b in names]).T; A[A < .004] = 0
    if len(names) > 4: th = np.sort(A, 1)[:, -4][:, None]; A = np.where(A >= th, A, 0)
    assert (A.sum(1) > 0).all(), name; A /= A.sum(1)[:, None]
    for i, b in enumerate(names):
        g = ob.vertex_groups.new(name=b)
        for k in np.nonzero(A[:, i])[0]: g.add([int(k)], float(A[k, i]), 'REPLACE')
    if keys:
        ob.shape_key_add(name='Basis', from_mix=False); base = tob(v)
        for kn in keys:
            d = np.zeros_like(v); n0 = 0
            for c in chunks: 
                if c.get('keys') and kn in c['keys']: d[n0:n0+len(c['v'])] = c['keys'][kn]
                n0 += len(c['v'])
            sk = ob.shape_key_add(name=kn, from_mix=False); sk.data.foreach_set('co', (base+tob(d)).ravel()); sk.value = 0
    ob.parent = rig; ob.modifiers.new('Armature', 'ARMATURE').object = rig; n = sum(len(f)-2 for f in fs); TOT[0] += n; print(name, 'tris', n)
def simple(fn_or_mesh, mat, ts, part, w, box=(0, 0, 1, 1)):
    v, q, t = fn_or_mesh; uq, ut = pack(unwrap(v, q, t), box); topaint(ts, part, v, q, t, uq, ut); return dict(v=v, q=q, t=t, mat=mat, uq=uq, ut=ut, w=w(v, [q, t]) if callable(w) else {k: np.full(len(v), a) for k, a in w.items()})
def torus(c, n, R, r, nu=18, nv=6, sc=(1, 1)):
    n = u_(n); a = u_(np.cross(n, V(0, 0, 1) if abs(n[2]) < .9 else V(1, 0, 0))); b = np.cross(n, a); P = np.array([c+(a*np.cos(t)*sc[0]+b*np.sin(t)*sc[1])*(R+r*np.cos(s))+n*r*np.sin(s) for t in np.linspace(0, 2*np.pi, nu, endpoint=False) for s in np.linspace(0, 2*np.pi, nv, endpoint=False)]); Q = np.array([(i*nv+j, ((i+1) % nu)*nv+j, ((i+1) % nu)*nv+(j+1) % nv, i*nv+(j+1) % nv) for i in range(nu) for j in range(nv)]); return P, Q
def hands(glove=False):
    BO = pickle.load(open(os.path.join(BD, 'body.pkl'), 'rb')); hv, hq, ht = BO['hand']; hv = hv.copy(); n = vnormals(hv, [hq, ht]); n *= np.sign((n*(hv-V(0, 5, -.5))).sum(1).mean()); mat = 'bearer_gloves' if glove else 'crane_skin'; hv = hv+n*(.17 if glove else .10); out = []; v0 = h2b(hv); q, t = hq, ht
    if (vnormals(v0, [q, t])*(n*HS@HM)).sum(1).mean() < 0: q, t = q[:, ::-1], t[:, ::-1]
    uq, ut = unwrap(v0, q, t); topaint('gloves' if glove else 'skin', 'hand', v0, q, t, uq, ut, raw=hv)
    for s, x in ((1, 'l'), (-1, 'r')):
        a = (q, t, uq, ut) if s > 0 else (q[:, ::-1], t[:, ::-1], uq[:, ::-1], ut[:, ::-1]); out.append(dict(v=v0*[s, 1, 1], q=a[0], t=a[1], mat=mat, uq=a[2], ut=a[3], w=W_hand(hv, x)))
        if not glove:
            for f, g, Fq in BO['nails']:
                P = h2b(g+V(0, 0, .09))*[s, 1, 1]; Fq = np.array(Fq); up = (V(0, 0, 1) if f != 'thumb' else V(.75, -.2, .62))@HM*[s, 1, 1]; Fq = Fq if (vnormals(P, [Fq])@up).mean() > 0 else Fq[:, ::-1]; out.append(dict(v=P, q=Fq, t=[], mat=mat, uq=np.full((len(Fq), 4, 2), .003)+np.random.default_rng(1).uniform(0, .001, (len(Fq), 4, 2)), w={f'{f}_3_{x}': np.ones(len(P))}))
    return out
def cone(p, z0, z1, r0, r1, c=(0, -1)):      # elliptical frustum shell between two heights
    k = np.clip((p[..., 2]-z0)/(z1-z0), 0, 1); rx = r0[0]+(r1[0]-r0[0])*k; ry = r0[1]+(r1[1]-r0[1])*k; return (np.sqrt(((p[..., 0]-c[0])/rx)**2+((p[..., 1]-c[1])/ry)**2)-1)*np.minimum(rx, ry)
exec(open(os.path.join(HERE, f'mourner_npc_{WHO}.py')).read())
print('TOTAL', WHO, TOT[0]); pickle.dump(paint, open(os.path.join(BD, WHO+'_paint.pkl'), 'wb')); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, f'mourner_npc_{WHO}_mesh.blend'))
