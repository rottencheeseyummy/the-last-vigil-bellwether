"""blender -b --factory-startup -P mourner_build.py     assembles every part: UVs, materials, armature, weights, shape keys -> mourner.blend
Also writes mourner_build/paint.pkl (uv triangles + positions per texture set) for mourner_textures.py and rig.pkl for mourner_anim.py"""
import bpy, sys, os, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mourner_sdf import *
from mourner_dims import *
from mourner_dims import _u
from mourner_bodysdf import body_sdf
from mourner_head import head_sdf
HERE = os.path.dirname(os.path.abspath(__file__)); BD = os.path.join(HERE, 'mourner_build')
def L(n): return pickle.load(open(os.path.join(BD, n), 'rb'))
HD, BO, SK, TP, VL, HR = L('head.pkl'), L('body.pkl'), L('cloth_skirts.pkl'), L('cloth_top.pkl'), L('cloth_veil.pkl')['veil'], L('hair.pkl')
bpy.ops.wm.read_factory_settings(use_empty=True); rng = np.random.default_rng(5)
tob = lambda v: np.stack([v[..., 0], -v[..., 1], v[..., 2]], -1)/100
MATS = 'mourner_face mourner_skin mourner_eye mourner_cornea mourner_teeth mourner_mouth mourner_dress mourner_underskirt mourner_veil mourner_hair mourner_boots mourner_metal'.split()
for m in MATS: bpy.data.materials.new(m)

# ================================================================ skeleton
BONES = []      # name, parent, head, tail (body space, cm)
def bone(n, p, h, t): BONES.append((n, p, np.array(h, float), np.array(t, float)))
j = J; h2b = lambda p: np.asarray(p, float)*HEAD_S+HEAD_O
bone('hips', None, j['hips'], j['spine1']); bone('spine1', 'hips', j['spine1'], j['spine2']); bone('spine2', 'spine1', j['spine2'], j['spine3']); bone('spine3', 'spine2', j['spine3'], j['neck']); bone('neck', 'spine3', j['neck'], j['head']); bone('head', 'neck', j['head'], j['crown'])
bone('jaw', 'head', h2b(HD['hinge']), h2b((.6, 8.5, -11.5)))
for s, x in ((1, 'l'), (-1, 'r')):
    m = np.array([s, 1, 1.]); e = h2b(HD['eyec'][s]); bone('eye_'+x, 'head', e, e+V(0, 2.5, 0))
for s, x in ((1, 'l'), (-1, 'r')):
    m = np.array([s, 1, 1.]); M = lambda k: j[k]*m
    bone('clavicle_'+x, 'spine3', M('clavicle'), M('upperarm')); bone('upperarm_'+x, 'clavicle_'+x, M('upperarm'), M('forearm')); bone('upperarm_twist_'+x, 'upperarm_'+x, (M('upperarm')+M('forearm'))/2, M('forearm'))
    bone('forearm_'+x, 'upperarm_'+x, M('forearm'), M('hand')); bone('forearm_twist_'+x, 'forearm_'+x, (M('forearm')+M('hand'))/2, M('hand')); bone('hand_'+x, 'forearm_'+x, M('hand'), hand2body((0, 9, 0))*m)
    for f in FING:
        P = [hand2body(p)*m for p in F[f]]
        for k in range(3): bone(f'{f}_{k+1}_{x}', 'hand_'+x if k == 0 else f'{f}_{k}_{x}', P[k], P[k+1])
    bone('thigh_'+x, 'hips', M('hip'), M('knee')); bone('shin_'+x, 'thigh_'+x, M('knee'), M('ankle')); bone('foot_'+x, 'shin_'+x, M('ankle'), M('ball')); bone('toe_'+x, 'foot_'+x, M('ball'), M('toe'))
over, under = SK['over'], SK['under']; NSK = 10; SKJ = []
for k in range(NSK):
    a = 2*np.pi*k/NSK; nr, nc = over.shape[:2]; pts = []
    for t in (.10, .33, .56, .78, 1.0):
        row = over[int(round(t*(nr-1)))]; c = row-V(0, -1.6, 0); an = np.arctan2(c[:, 0], c[:, 1]); w = np.exp(-(np.angle(np.exp(1j*(an-a)))/.28)**2); pts.append((row*w[:, None]).sum(0)/w.sum())
    SKJ.append(np.array(pts))
    for i in range(4): bone(f'skirt_{k:02d}_{i}', 'hips' if i == 0 else f'skirt_{k:02d}_{i-1}', pts[i], pts[i+1])
VLJ = []; nr, nc = VL.shape[:2]; vcols = np.linspace(0, nc-1, 5)
for k in range(5):
    w = np.exp(-((np.arange(nc)-np.clip(vcols[k], 6, nc-7))/9)**2); w /= w.sum(); pts = np.array([(VL[int(round(t*(nr-1)))]*w[:, None]).sum(0) for t in (.05, .22, .40, .60, .80, 1.0)]); VLJ.append(pts)
    for i in range(5): bone(f'veil_{k:02d}_{i}', 'head' if i == 0 else f'veil_{k:02d}_{i-1}', pts[i], pts[i+1])
HZ_ = [-3, -11, -19, -28, -38, -50]; HRJ = []
def hair_group(c):
    m = c['v'].mean(0); return (0 if m[0] > 0 else 1)+(0 if c['layer'] in ('front', 'stray') else 2)
for g in range(4):
    vv = np.vstack([c['v'] for c in HR if c['layer'] in ('front', 'back') and hair_group(c) == g]); pts = [np.median(vv[np.abs(vv[:, 2]-z) < 3.5], 0) for z in HZ_]; pts = np.array([[p[0], p[1], z] for p, z in zip(pts, HZ_)]); HRJ.append(h2b(pts))
    for i in range(5): bone(f'hair_{g:02d}_{i}', 'head' if i == 0 else f'hair_{g:02d}_{i-1}', HRJ[-1][i], HRJ[-1][i+1])
arm = bpy.data.armatures.new('MournerRig'); rig = bpy.data.objects.new('MournerRig', arm); bpy.context.scene.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
for n, p, h, t in BONES:
    b = arm.edit_bones.new(n); b.head = tob(h); b.tail = tob(t)
    if p: b.parent = arm.edit_bones[p]; b.use_connect = False
bpy.ops.object.mode_set(mode='OBJECT')
BI = {b[0]: b for b in BONES}

# ================================================================ weights
def seg(p, a, b):
    ab = b-a; t = np.clip(((p-a)@ab)/(ab@ab), 0, 1); return np.linalg.norm(p-(a+t[:, None]*ab), axis=1), t
def W_body(p, only=None, sig=2.2):
    names = [b for b in BI if b.split('_')[0] in ('hips', 'spine1', 'spine2', 'spine3', 'neck', 'clavicle', 'upperarm', 'forearm', 'thigh', 'shin', 'foot', 'toe') and 'twist' not in b]
    if only: names = [n for n in names if only(n)]
    rad = dict(hips=11, spine1=9, spine2=9, spine3=11, neck=5, clavicle=5, upperarm=4, forearm=3, thigh=7.5, shin=4.5, foot=4, toe=3); D = []
    for n in names:
        d, _ = seg(p, BI[n][2], BI[n][3]); r = rad[n.split('_')[0]]; k = d/r
        if n.endswith('_l'): k = k+np.clip(-p[:, 0]*.5, 0, 9)
        if n.endswith('_r'): k = k+np.clip(p[:, 0]*.5, 0, 9)
        D.append(k)
    D = np.array(D); D -= D.min(0); w = np.exp(-(D*sig)**1.5); w /= w.sum(0); w = split_twist({n: w[i] for i, n in enumerate(names)}, p); return w
def split_twist(w, p):
    for x in 'lr':
        for k, a in (('upperarm_', .42), ('forearm_', .40)):
            n = k+x
            if n in w: _, t = seg(p, BI[n][2], BI[n][3]); f = smooth(a-.25, a+.30, t); w[k+'twist_'+x] = w[n]*f; w[n] = w[n]*(1-f)
    return w
def chain_w(b, prefix, n, parent):        # b: continuous joint parameter (0..n)
    c = np.clip(b-.5, -1, n-1); i = np.floor(c).astype(int); f = smooth(0, 1, c-i); w = {parent: np.zeros(len(b))}
    for q in range(n): w[f'{prefix}_{q}'] = np.zeros(len(b))
    nm = [parent]+[f'{prefix}_{q}' for q in range(n)]
    for q in range(-1, n): w[nm[q+1]] += np.where(i == q, 1-f, 0)+np.where(i == q-1, f, 0)
    return w
def mix(lst):
    o = {}
    for w, k in lst:
        for n, a in w.items(): o[n] = o.get(n, 0)+a*k
    return o
def W_skirt(p):
    c = p-V(0, -1.6, 0); an = np.mod(np.arctan2(c[:, 0], c[:, 1]), 2*np.pi)/(2*np.pi)*NSK; k0 = np.floor(an).astype(int) % NSK; f = smooth(0, 1, an-np.floor(an)); out = []
    for k in range(NSK):
        z = SKJ[k][:, 2]; b = np.interp(-p[:, 2], -np.array([z[0]+13, *z]), [-1, 0, 1, 2, 3, 4]); out.append((chain_w(b, f'skirt_{k:02d}', 4, 'hips'), np.where(k0 == k, 1-f, 0)+np.where((k0+1) % NSK == k, f, 0)))
    return mix(out)
def W_hand(p, x):      # p local hand coordinates
    Ds, Ws = [], []
    for f in FING:
        P = np.array(F[f]); d, t = polyline_dist(p, np.vstack([P[:3], P[3]+(P[3]-P[2])*.4])); ll = [np.linalg.norm(P[i+1]-P[i]) for i in range(3)]; s = t*(ll[0]+ll[1]+ll[2]*1.4)
        # signed length before the knuckle
        a = _u(P[1]-P[0]); s = np.where(s < .01, (p-P[0])@a, s); w1 = smooth(-1.0, 1.0, s) if f != 'thumb' else smooth(-1.6, 1.8, s); w2 = smooth(ll[0]-.75, ll[0]+.75, s); w3 = smooth(ll[0]+ll[1]-.6, ll[0]+ll[1]+.6, s)
        Ds.append(d/FR[f][0]); Ws.append({f'{f}_1_{x}': w1*(1-w2), f'{f}_2_{x}': w1*w2*(1-w3), f'{f}_3_{x}': w1*w2*w3, 'hand_'+x: 1-w1})
    D = np.array(Ds); D -= D.min(0); k = np.exp(-(D*2.6)**2); k /= k.sum(0); w = mix([(Ws[i], k[i]) for i in range(5)])
    fa = smooth(-.8, -4.5, p[:, 1]); w = {n: a*(1-fa) for n, a in w.items()}; w['forearm_twist_'+x] = fa; return w
def W_head(raw, jaw):  # raw head space
    z = raw[:, 2]-np.clip(-raw[:, 1], 0, 6)*.35; hw = smooth(-17.5, -8.5, z); sp = smooth(-20.5, -24.5, raw[:, 2]); jw = np.clip(jaw, 0, 1)
    return dict(jaw=jw, head=(1-jw)*hw, neck=(1-jw)*(1-hw)*(1-sp), spine3=(1-jw)*(1-hw)*sp)

# ================================================================ mesh assembly
class Obj:
    def __init__(s, name): s.name = name; s.v = []; s.q = []; s.t = []; s.uvq = []; s.uvt = []; s.u2q = []; s.u2t = []; s.mq = []; s.mt = []; s.w = []; s.keys = []; s.n = 0; s.nor = []; s.part = []
    def add(s, v, q, t, mat, uvq, uvt, w, keys=None, nor=None, u2q=None, u2t=None, part='', matq=None, matt=None):
        v = np.asarray(v, float); q = np.asarray(q, int).reshape(-1, 4); t = np.asarray(t, int).reshape(-1, 3); m = MATS.index(mat)
        s.v.append(v); s.q.append(q+s.n); s.t.append(t+s.n); s.uvq.append(np.zeros((len(q), 4, 2)) if uvq is None else np.asarray(uvq, float)); s.uvt.append(np.zeros((len(t), 3, 2)) if uvt is None or len(t) == 0 else np.asarray(uvt, float))
        s.u2q.append(s.uvq[-1]*4 if u2q is None else u2q); s.u2t.append(s.uvt[-1]*4); s.mq.append(np.full(len(q), m) if matq is None else matq); s.mt.append(np.full(len(t), m) if matt is None else matt)
        s.w.append((len(v), w)); s.keys.append((len(v), keys)); s.nor.append(nor if nor is not None else np.zeros((len(v), 3))); s.part.append((part, s.n, len(v))); s.n += len(v)
def orient(v, q, t, out):          # make windings face 'out' (per-vertex direction hints), majority vote
    n = vnormals(v, [q, t]); 
    if (n*out).sum(1).mean() < 0: q = q[:, ::-1]; t = t[:, ::-1] if len(t) else t; return q, t, True
    return q, t, False
def uvv(uv, f): return np.asarray(uv)[f]
def blender_unwrap(v, q, t, seams=None, method='ANGLE_BASED', smart=False):
    me = bpy.data.meshes.new('u'); me.from_pydata(tob(v).tolist(), [], [list(map(int, f)) for f in q]+[list(map(int, f)) for f in t]); ob = bpy.data.objects.new('u', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True); me.uv_layers.new(name='UVMap')
    if seams is not None:
        ss = set((min(a, b), max(a, b)) for a, b in seams)
        for e in me.edges:
            if (min(e.vertices), max(e.vertices)) in ss: e.use_seam = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    if smart: bpy.ops.uv.smart_project(angle_limit=1.2, island_margin=.006)
    else: bpy.ops.uv.unwrap(method=method, margin=.004)
    bpy.ops.object.mode_set(mode='OBJECT'); uv = np.empty(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); bpy.data.objects.remove(ob); return uv[:len(q)*4].reshape(-1, 4, 2), uv[len(q)*4:].reshape(-1, 3, 2)
def fit(uvs, box, keep=True):
    a = np.vstack([u.reshape(-1, 2) for u in uvs]); lo, hi = a.min(0), a.max(0); sc = np.array([box[2]-box[0], box[3]-box[1]])/(hi-lo); sc = np.minimum(sc[0], sc[1])*np.ones(2) if keep else sc; return [(u-lo)*sc+np.array(box[:2]) for u in uvs]
paint = {}     # texture set -> list of dict(tri uv, tri pos, tri nrm, raw)
def topaint(tset, part, v, q, t, uvq, uvt, **attr):
    n = vnormals(v, [q, t]); tri = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]], t]); uv = np.concatenate([uvq[:, [0, 1, 2]], uvq[:, [0, 2, 3]], uvt]) if len(t) else np.concatenate([uvq[:, [0, 1, 2]], uvq[:, [0, 2, 3]]])
    paint.setdefault(tset, []).append(dict(part=part, tri=tri, uv=uv, v=v, n=n, **attr))

# ---------------------------------------------------------------- head
OH = Obj('Mourner_Head'); fp = HD['parts'][0]; v = h2b(fp['v']); q, t = fp['q'], fp['t']; out = v-h2b((0, 0, -3)); out[:, 2] *= .2
q, t, fl = orient(v, q, t, out); skinq, skint = fp['qm'] == 0, fp['tm'] == 0
g = pickle.load(open(os.path.join(BD, 'head_base.pkl'), 'rb'))[6]['gid']; seams = [(g[(-44, r)], g[(-44, r+1)]) for r in range(71)]
uq, ut = blender_unwrap(v, q[skinq], t[skint], seams, 'MINIMUM_STRETCH')
# make the face upright: rotate so that chin->crown points up
allv = np.concatenate([q[skinq].ravel(), t[skint].ravel()]); allu = np.vstack([uq.reshape(-1, 2), ut.reshape(-1, 2)]); 
def uvof(i): return allu[np.where(allv == i)[0][0]]
d = uvof(g[(0, 18)])-uvof(g[(0, 60)]); a = np.arctan2(d[0], d[1]); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); uq, ut = uq@R.T, ut@R.T
allu = np.vstack([uq.reshape(-1, 2), ut.reshape(-1, 2)]); e = uvof(g[(12, 40)])-uvof(g[(-12, 40)])
if e[0] < 0: uq = uq*[-1, 1]; ut = ut*[-1, 1]
uq, ut = fit([uq, ut], (.004, .004, .996, .90 if False else .996)); print('face uv box', np.vstack([uq.reshape(-1, 2), ut.reshape(-1, 2)]).max(0))
UQ = np.zeros((len(q), 4, 2)); UT = np.zeros((len(t), 3, 2)); UQ[skinq] = uq; UT[skint] = ut
raw = fp['raw']; pl = lambda f: np.stack([.02+.44*np.clip(.5+raw[f][..., 0]/7, 0, 1)*0+np.clip((raw[f][..., 1]-2)/8, 0, 1)*.44, np.clip((raw[f][..., 2]+12)/9, 0, 1)], -1); UQ[~skinq] = pl(q[~skinq]); UT[~skint] = pl(t[~skint])
fm, mm = MATS.index('mourner_face'), MATS.index('mourner_mouth')
topaint('face', 'face', v, q[skinq], t[skint], uq, ut, raw=raw, ao_v=None); low = v[:, 2] < 183; kq, kt = ~low[q].all(1), ~low[t].all(1); print('head lowest', v[:, 2].min(), 'removed below the collar', (~kq).sum()*2+(~kt).sum())
OH.add(v, q[kq], t[kt], 'mourner_face', UQ[kq], UT[kt], W_head(raw, fp['jaw']), {k: d*HEAD_S for k, d in fp['keys'].items()}, part='face', matq=np.where(skinq, fm, mm)[kq], matt=np.where(skint, fm, mm)[kt])
for p in HD['parts'][1:]:
    v = h2b(p['v']); q, t = p['q'], p['t']; s = p['eye']; nm = p['name']; uv = p['uv']; uq, ut = (uv if isinstance(uv, tuple) else (uv, None))
    if nm.startswith(('eye', 'cornea')): uq = .5+(uq-.5)*np.minimum(2, .49/np.maximum(np.linalg.norm(uq-.5, axis=-1, keepdims=True), 1e-6))
    if s or nm.startswith(('caruncle', 'tongue')): o_ = v-v.mean(0)
    elif nm.startswith('teeth'): o_ = np.zeros_like(v); k = 61; o_ = v-np.repeat(v.reshape(-1, k, 3).mean(1), k, 0)
    elif nm.startswith('gum'): o_ = np.tile(V(0, 0, 1 if 'low' in nm else -1), (len(v), 1))
    elif nm.startswith('ear'): o_ = np.tile(V(1 if nm.endswith('l') else -1, 0, 0), (len(v), 1))
    else: o_ = np.tile(V(0, 1, .3), (len(v), 1))
    q, t, fl = orient(v, q, t, o_)
    if fl and uq is not None: uq = uq[:, ::-1]; ut = None if ut is None else ut[:, ::-1]
    if nm.startswith('ear'):
        c = v.reshape(-1, 36, 3); uvp = np.stack([(p['raw'][:, 1]*(-1)), p['raw'][:, 2]], -1); uq = uvp[q]; uq = fit([uq], (.0, .0, .115, .125) if nm.endswith('l') else (.885, .0, 1., .125))[0]
        uq = uq*.94+ (np.array([.003, .003]) if nm.endswith('l') else np.array([.057, .003])); topaint('face', nm, v, q, t, uq, ut, raw=p['raw'], ao_v=None)
    w = {'eye_'+('l' if s > 0 else 'r'): np.ones(len(v))} if s else dict(jaw=p['jaw'], head=1-p['jaw'])
    OH.add(v, q, t, p['mat'], uq, ut, w, {k: d*HEAD_S for k, d in p['keys'].items()}, part=nm)

# ---------------------------------------------------------------- body, hands, boots
OB = Obj('Mourner_Body'); v, q, t = BO['body']; q, t, _ = orient(v, q, t, v-np.stack([np.sign(v[:, 0])*np.where(v[:, 2] < 108, 10, np.clip(np.abs(v[:, 0])-9, 0, 99)*1.0), np.full(len(v), -2.), v[:, 2]], -1))
n = vnormals(v, [q, t]); hide = smooth(18, 34, v[:, 2])*smooth(J['hand'][0]-3, J['hand'][0]-12, np.abs(v[:, 0])); legs = smooth(108, 98, v[:, 2])*smooth(30, 40, v[:, 2]); tor = smooth(112, 122, v[:, 2])*smooth(26, 19, np.abs(v[:, 0])); v = v-n*(.45*hide+1.35*legs+.75*tor)[:, None]
uq, ut = blender_unwrap(v, q, t, smart=True); uq, ut = fit([uq, ut], (.775, .002, .998, .998), False); topaint('skin', 'body', v, q, t, uq, ut)
cov = (v[:, 2] > 112) & (np.abs(v[:, 0]) < J['hand'][0]-11); kq, kt = ~cov[q].all(1), ~cov[t].all(1) if len(t) else np.zeros(0, bool); print('body: hidden skin removed', (~kq).sum()*2+(~kt).sum(), 'of', len(q)*2+len(t))      # never visible under bodice and sleeves, only a source of poke-through
sq, st = (v[q][..., 2].max(1) < 130)[kq], (v[t][..., 2].max(1) < 130)[kt]; UQb, UTb = uq[kq].copy(), ut[kt].copy(); UQb[sq] = UQb[sq]*.10+[.40, .80]; UTb[st] = UTb[st]*.10+[.40, .80]; ds = MATS.index('mourner_underskirt'); sk_ = MATS.index('mourner_skin')      # legs and pelvis are black stockings: no pale skin can ever flash below the waist
OB.add(v, q[kq], t[kt], 'mourner_skin', UQb, UTb, W_body(v), part='body', matq=np.where(sq, ds, sk_), matt=np.where(st, ds, sk_))
hv, hq, ht = BO['hand']; hq, ht, _ = orient(hv, hq, ht, hv-np.stack([hv[:, 0]*.6, hv[:, 1], 0*hv[:, 0]], -1))
def hand_uv(f):
    c = hv[f].mean(1); nn = np.cross(hv[f[:, 1]]-hv[f[:, 0]], hv[f[:, 2]]-hv[f[:, 0]]); back = nn[:, 2] > 0; u = hv[f][..., [0, 1]].copy(); u[..., 0] = np.where(back[:, None], u[..., 0]+4.3, -u[..., 0]+6.8+11.7+.0); u[..., 1] += 4.4; return u*(.80/28.9)+[.022, 0]
uq, ut = hand_uv(hq), hand_uv(ht) if len(ht) else None; print('hand uv', uq.reshape(-1, 2).min(0), uq.reshape(-1, 2).max(0))
for s, x in ((1, 'l'), (-1, 'r')):
    v = hand2body(hv)*[s, 1, 1]; q, t = (hq, ht) if (np.linalg.det(HM) > 0) == (s > 0) else (hq[:, ::-1], ht[:, ::-1]); a, b = (uq, ut) if q is hq else (uq[:, ::-1], None if ut is None else ut[:, ::-1])
    OB.add(v, q, t, 'mourner_skin', a, b, W_hand(hv, x), part='hand_'+x)
    if s > 0: topaint('skin', 'hand', hv, hq, ht, uq, ut if ut is not None else np.zeros((0, 3, 2)))
    for i, (f, gg, Fq) in enumerate(BO['nails']):
        u = np.array([[(c % 7)/6, (c//7)/7] for c in range(56)])*[.045, .15]+[.02+.07*i, .83]; v = hand2body(gg)*[s, 1, 1]; wq, _, fl = orient(v, Fq, np.zeros((0, 3), int), (np.tile(V(0, 0, 1) if f != 'thumb' else V(.75, -.2, .62), (56, 1))@HM)*[s, 1, 1]); OB.add(v, wq, [], 'mourner_skin', u[wq], None, {f'{f}_3_{x}': np.ones(56)}, part='nail')
OFT = Obj('Mourner_Boots'); bvv, bq, bt = BO['boot']; bq, bt, _ = orient(bvv, bq, bt, bvv-np.stack([np.full(len(bvv), 10.6), np.interp(bvv[:, 2], [0, 6, 9, 30], [0, 0, -1, -1])*1.0+np.where(bvv[:, 2] < 6, np.clip(bvv[:, 1], -4, 14), 0), np.where(bvv[:, 2] < 6, 4, bvv[:, 2])], -1)); uq, ut = blender_unwrap(bvv, bq, bt, smart=True); topaint('boots', 'boot', bvv, bq, bt, uq*.98+.01, ut*.98+.01)
def W_boot(p, x):
    sh = smooth(AZ_+1.5, AZ_+7, p[:, 2]); to = smooth(J['ball'][1]-1.5, J['ball'][1]+1.5, p[:, 1])*(1-sh); return {'shin_'+x: sh, 'foot_'+x: (1-sh)*(1-to), 'toe_'+x: to}
AZ_ = J['ankle'][2]
def dome(c, nrm, r, hgt=.5, seg_=8, rings=3):
    nrm = _u(nrm); a = _u(np.cross(nrm, V(0, 0, 1) if abs(nrm[2]) < .9 else V(1, 0, 0))); b = np.cross(nrm, a); P = [c+nrm*r*hgt]; T_ = []; Q_ = []
    for k in range(1, rings+1):
        e = k/rings*np.pi/2*1.15
        for i in range(seg_): th = 2*np.pi*i/seg_; P.append(c+nrm*r*hgt*np.cos(e)+(a*np.cos(th)+b*np.sin(th))*r*np.sin(min(e, np.pi/2)))
    for i in range(seg_): T_.append((0, 1+i, 1+(i+1) % seg_))
    for k in range(rings-1):
        for i in range(seg_): Q_.append((1+k*seg_+i, 1+(k+1)*seg_+i, 1+(k+1)*seg_+(i+1) % seg_, 1+k*seg_+(i+1) % seg_))
    return np.array(P), np.array(Q_), np.array(T_)
for s, x in ((1, 'l'), (-1, 'r')):
    v = bvv*[s, 1, 1]; q, t, a, b = (bq, bt, uq, ut) if s > 0 else (bq[:, ::-1], bt[:, ::-1], uq[:, ::-1], ut[:, ::-1]); OFT.add(v, q, t, 'mourner_boots', a*.98+.01, b*.98+.01, W_boot(v, x), part='boot_'+x)

# ---------------------------------------------------------------- dress
OD = Obj('Mourner_Dress'); OU = Obj('Mourner_Underskirt'); OK_ = Obj('Mourner_Overskirt'); OA = Obj('Mourner_Accessories'); OV = Obj('Mourner_Veil')
def gridpart(G, wrap, box, flipv=True, tile=1.0):
    nr, nc = G.shape[:2]; i = np.arange(nr-1)[:, None]*nc; c = np.arange(nc if wrap else nc-1)[None]; c2 = (c+1) % nc; q = np.stack([i+c, i+c2, i+nc+c2, i+nc+c], -1).reshape(-1, 4)
    r = np.broadcast_to(np.arange(nr-1)[:, None], (nr-1, c.size)).ravel(); cc = np.broadcast_to(c, (nr-1, c.size)).ravel(); D = nc if wrap else nc-1
    uv = np.stack([np.stack([(cc+a)/D, 1-(r+b)/(nr-1)], -1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1)
    wu = np.linalg.norm(np.diff(G, axis=1), axis=2).sum(1).max(); hv_ = np.linalg.norm(np.diff(G, axis=0), axis=2).sum(0).mean(); u2 = uv*[wu/4.0, hv_/4.0]     # detail weave repeats every 4 cm
    return G.reshape(-1, 3), q, uv*[(box[2]-box[0])*tile, box[3]-box[1]]+[box[0], box[1]], u2
BX = dict(over=(0, .5, 1, 1), bodice=(0, 0, .5, .495), sleeve=(.505, 0, .745, .495), collar=(.755, .40, 1, .495), belt=(.755, .32, 1, .39), cuff=(.755, .24, 1, .31))
def garment(O, G, wrap, box, mat, wfn, axis, part, tset=None, mirror=False, hi=None, tile=1.0):
    v, q, uv, u2 = gridpart(G, wrap, box, tile=tile)
    for s in ((1, -1) if mirror else (1,)):
        vv = v*[s, 1, 1]; ax = axis*[s, 1, 1]; q_, _, fl = orient(vv, q, np.zeros((0, 3), int), vv-ax); O.add(vv, q_, [], mat, uv[:, ::-1] if fl else uv, None, wfn(vv, 'l' if s > 0 else 'r'), u2q=u2[:, ::-1] if fl else u2, part=part)
def axz(G, f=-1.6): a = G.reshape(-1, 3).copy(); a[:, 0] = 0; a[:, 1] = f; return a
o2 = over[::2, ::2]; u2_ = under[::2, ::2]
garment(OU, u2_, True, (0, 0, 1, 1), 'mourner_underskirt', lambda p, x: W_skirt(p), axz(u2_), 'under'); garment(OK_, o2, True, BX['over'], 'mourner_dress', lambda p, x: W_skirt(p), axz(o2), 'over')
bod = TP['bodice'][::2, ::2]
def W_bod(p, x):
    w = W_body(p, lambda n: n.split('_')[0] in ('hips', 'spine1', 'spine2', 'spine3', 'neck', 'clavicle', 'upperarm'), 1.5); return w
garment(OD, bod, True, BX['bodice'], 'mourner_dress', W_bod, axz(bod, -3), 'bodice')
slv = TP['sleeve'][::2, ::2]; ax = np.repeat(slv.mean(1), slv.shape[1], 0)
def W_slv(p, x):
    s = 1 if x == 'l' else -1; w = W_body(p, lambda n: n in ('clavicle_'+x, 'upperarm_'+x, 'forearm_'+x), 1.7); c = smooth(J['upperarm'][0]+3.0, J['upperarm'][0]-3.5, p[:, 0]*s); w = {k: a*(1-c) for k, a in w.items()}; w['clavicle_'+x] = w['clavicle_'+x]+c; return w
garment(OD, slv, True, BX['sleeve'], 'mourner_dress', W_slv, ax, 'sleeve', mirror=True)
# standing collar, following the neck
def neck_r(z, th, off):
    o = V(0, np.interp(z, [186, 200], [-3.4, -1.0]), z); d = np.stack([np.sin(th), np.cos(th), 0*th], -1); r = np.full(len(th), 2.5)
    fn = lambda p: np.minimum(head_sdf((p-HEAD_O)/HEAD_S)*HEAD_S, body_sdf(p, False))
    for _ in range(50): r = r-np.clip(fn(o+d*r[:, None])-off, -1, 1)*.8
    return np.minimum(r, np.interp(z, [186, 192], [9.2, 7.3])), o, d
th = np.linspace(0, 2*np.pi, 56, endpoint=False); G = []
for k, z in enumerate((186.2, 189.0, 192.0, 195.0, 198.2, 198.5, 197.2)):
    r, o, d = neck_r(z, th, [1.0, .75, .50, .45, .60, .40, .12][k]); r = (np.roll(r, 1)+2*r+np.roll(r, -1))/4; p = o+d*r[:, None]; p[:, 2] += .9*(-np.cos(th))*min(1, k/3)*1.0+.12*np.sin(5*th+k); G.append(p)
G = np.array(G); W_col = lambda p, x: (lambda a: dict(spine3=1-a, neck=a))(smooth(186, 194, p[:, 2])*.9); garment(OD, G, True, BX['collar'], 'mourner_dress', W_col, axz(G, -2.4), 'collar')
rf = []; th2 = np.linspace(0, 2*np.pi, 113)      # lace frill on the collar
for k, a in enumerate((0, .55, 1.15, 1.75)):
    r, o, d = neck_r(198.0, th2, .45); amp = .32*k/3; p = o+d*(r+.05+.30*k/3+amp*np.sin(26*th2+.8*np.sin(3*th2)))[:, None]; p[:, 2] += .9*(-np.cos(th2))+a; rf.append(p)
garment(OV, np.array(rf), False, (0, .10, 1, .185), 'mourner_veil', W_col, axz(np.array(rf), -2.4), 'collar_lace', tile=2.0)
# cuffs: band + lace falling over the hand
def tube(offs): return np.array([hand2body(np.stack([np.cos(a_)*rx, np.full(len(a_), y), np.sin(a_)*rz-.1], -1)) for a_, y, rx, rz in offs])
a40 = np.linspace(0, 2*np.pi, 40, endpoint=False); a80 = np.linspace(0, 2*np.pi, 97)
C = tube([(a40, -4.6, 2.55, 2.1), (a40, -4.2, 2.95, 2.45), (a40, -1.6, 2.85, 2.35), (a40, -1.3, 2.6, 2.1)]); garment(OD, C, True, BX['cuff'], 'mourner_dress', lambda p, x: {'forearm_twist_'+x: np.ones(len(p))*.8, 'hand_'+x: np.ones(len(p))*.2}, np.repeat(C.mean(1), 40, 0), 'cuff', mirror=True)
C = tube([(a80, -1.9+l, (2.55+w)+am*np.sin(17*a80+.7*np.sin(2*a80)), (2.0+w*.9)+am*np.sin(17*a80+.7*np.sin(2*a80))) for l, w, am in ((0, 0, 0), (1.3, .25, .16), (2.6, .55, .34), (3.8, .80, .50))])
def W_cl(p, x): a = smooth(0, 4, np.linalg.norm(p-(J['hand']*[1 if x == 'l' else -1, 1, 1])-0, axis=1)*0+np.repeat([0, 1.3, 2.6, 3.8], 97)); return {'hand_'+x: .35+.65*a, 'forearm_twist_'+x: .65*(1-a)}
garment(OV, C, False, (0, .0, 1, .095), 'mourner_veil', W_cl, np.repeat(C.mean(1), 97, 0), 'cuff_lace', mirror=True, tile=2.0)
# belt ribbon hides the seam between bodice and skirt
th = np.linspace(0, 2*np.pi, 64, endpoint=False); G = []; bb = TP['bodice']
def girth(z, off):
    pts = np.vstack([bb.reshape(-1, 3), over[:6].reshape(-1, 3)]); pts = pts[np.abs(pts[:, 2]-z) < 2.2]; an = np.arctan2(pts[:, 0], pts[:, 1]+1.8); r = np.hypot(pts[:, 0], pts[:, 1]+1.8); R = np.array([np.max(r[np.abs(np.angle(np.exp(1j*(an-a)))) < .16]) for a in th])
    for _ in range(4): R = np.maximum(R, (np.roll(R, 1)+np.roll(R, -1))/2)*.5+.5*(np.roll(R, 1)+2*R+np.roll(R, -1))/4
    return R+off
for z, o in ((128.6, .02), (128.9, .28), (131, .30), (133.2, .30), (133.5, .02)): r = girth(np.clip(z, 129.5, 132.5), o); G.append(np.stack([np.sin(th)*r, np.cos(th)*r-1.8, z+.35*np.sin(th+1)+0*r], -1))
G = np.array(G); garment(OD, G, True, BX['belt'], 'mourner_dress', lambda p, x: dict(hips=.45*np.ones(len(p)), spine1=.55*np.ones(len(p))), axz(G, -1.8), 'belt'); belt_r = girth(131, .3)
# veil
garment(OV, VL[::2, ::2], False, (0, .20, 1, 1), 'mourner_veil', None or (lambda p, x: W_veil()), np.tile(h2b((0, -1, -4)), (VL[::2, ::2].size//3, 1))*[1, 1, 0]+np.array([0, 0, 1])*VL[::2, ::2].reshape(-1, 3)*[0, 0, 1], 'veil') if False else None
def W_veil(nr, nc):
    r = np.repeat(np.linspace(0, 1, nr), nc); c = np.tile(np.linspace(0, 4, nc), nr); b = np.interp(r, [0, .05, .22, .40, .60, .80, 1.0], [-1, 0, 1, 2, 3, 4, 5]); k0 = np.clip(np.floor(c).astype(int), 0, 3); f = smooth(0, 1, c-k0)
    return mix([(chain_w(b, f'veil_{k:02d}', 5, 'head'), np.where(k0 == k, 1-f, 0)+np.where(k0+1 == k, f, 0)) for k in range(5)])
v2 = VL[::2, ::2]; ax = v2.reshape(-1, 3).copy(); ax[:, 0] *= .2; ax[:, 1] = 0; ax[:, 2] = np.minimum(ax[:, 2], h2b((0, 0, 0))[2]); garment(OV, v2, False, (0, .20, 1, 1), 'mourner_veil', lambda p, x: W_veil(*v2.shape[:2]), ax, 'veil')
# the part of the veil that has slid forward: hangs from the crown over her left eye and cheek
FACE_VEIL = 'faceveil' in sys.argv
if FACE_VEIL: f2 = L('cloth_faceveil.pkl')['v'][::2, ::2]; ax = np.tile(h2b((0, -1, -4)), (f2.size//3, 1)); garment(OV, f2, False, (.12, .22, .62, .72), 'mourner_veil', lambda p, x: {'head': np.ones(len(p))}, ax, 'veil')

# ---------------------------------------------------------------- jet and metal
def mpart(P, q, t, reg, w, part):   # reg 0 jet, 1 tarnished metal
    P = np.asarray(P, float); lo = P.min(0); uvp = np.stack([(P[:, 0]+P[:, 1]-lo[0]-lo[1])/14 % .46, (P[:, 2]-lo[2])/7 % .96], -1)+[.02+.5*reg, .02]; q, t, _ = orient(P, np.asarray(q, int).reshape(-1, 4), np.asarray(t, int).reshape(-1, 3), P-P.mean(0)); OA.add(P, q, t, 'mourner_metal', uvp[q], uvp[t] if len(t) else None, {k: np.full(len(P), a) for k, a in w.items()} if not callable(w) else w(P), part=part)
def torus(c, ax, R, r, nu=14, nv=6, sq=(1, 1), side=None):
    ax = _u(ax); a = _u(np.cross(ax, V(0, 0, 1) if abs(ax[2]) < .9 else V(0, 1, 0))) if side is None else _u(side); b = np.cross(ax, a); P = [c+(a*np.cos(t)*sq[0]+b*np.sin(t)*sq[1])*(R+r*np.cos(s))+ax*r*np.sin(s) for t in np.linspace(0, 2*np.pi, nu, endpoint=False) for s in np.linspace(0, 2*np.pi, nv, endpoint=False)]
    return np.array(P), np.array([(i*nv+k, ((i+1) % nu)*nv+k, ((i+1) % nu)*nv+(k+1) % nv, i*nv+(k+1) % nv) for i in range(nu) for k in range(nv)])
def lathe(c, up, prof, n=12):
    up = _u(up); a = _u(np.cross(up, V(0, 1, 0))); b = np.cross(up, a); P = [c+up*z+(a*np.cos(t)+b*np.sin(t))*r for r, z in prof for t in np.linspace(0, 2*np.pi, n, endpoint=False)]
    return np.array(P), np.array([(i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k) for i in range(len(prof)-1) for k in range(n)])
bfront = bod[:, 0]        # front centre line of the bodice (azimuth 0)
for i, z in enumerate(np.linspace(137, 183, 11)):
    if i == 7: continue                      # one button is lost
    c = np.array([np.interp(z, np.sort(bfront[:, 2]), bfront[np.argsort(bfront[:, 2]), k]) for k in range(3)]); c = c+V(.35, .10, 0); P, Q_, T_ = dome(c, (0, 1, .1), .62, .62, 10, 3); mpart(P, Q_, T_, 0, lambda p: W_bod(p, 'l'), 'button')
r, o, d = neck_r(194.0, np.array([0.]), .55); bc = (o+d*r[:, None])[0]+V(0, .15, -.4); bn = V(0, 1, .12)      # brooch
P, Q_, T_ = dome(bc, bn, 1.0, .55, 16, 4); P = bc+(P-bc)*[1.35, 1, 1.75]; mpart(P, Q_, T_, 0, dict(neck=.7, spine3=.3), 'brooch'); P, Q_ = torus(bc, bn, 1.02, .15, 22, 6); P = bc+(P-bc)*[1.38, 1, 1.78]; mpart(P, Q_, [], 1, dict(neck=.7, spine3=.3), 'brooch')
for i in range(14): t = 2*np.pi*i/14; P, Q_, T_ = dome(bc+V(np.cos(t)*1.66, 0, np.sin(t)*2.08), bn, .17, 1, 6, 2); mpart(P, Q_, T_, 0, dict(neck=.7, spine3=.3), 'brooch')
# chatelaine: ring with three clapperless bells and two small keys, on a short chain at the left hip
az = np.radians(38); br = np.interp(az, th, belt_r); hk = V(np.sin(az)*br, np.cos(az)*br-1.8, 129.6); outd = _u(V(np.sin(az), np.cos(az), 0)); tg = np.cross(outd, V(0, 0, 1)); WC = {'skirt_01_0': .75, 'hips': .25}
def outw(z):          # keep clear of the skirt
    row = over.reshape(-1, 3); c = row-V(0, -1.6, 0); a_ = np.arctan2(c[:, 0], c[:, 1]); m = (np.abs(a_-az) < .22) & (np.abs(row[:, 2]-z) < 3); return np.max((c[m]*outd).sum(1)) if m.any() else br
for i in range(4): z = 128.6-1.25*i; c = outd*(outw(z)+.35)+V(0, -1.6, z); P, Q_ = torus(c, outd if i % 2 else tg, .52, .11, 10, 5, (1, 1.35), tg if i % 2 else outd); mpart(P, Q_, [], 1, WC, 'chain')
zc = 121.2; rc = outd*(outw(zc)+.75)+V(0, -1.6, zc); P, Q_ = torus(rc, outd+V(0, 0, .15), 2.3, .17, 26, 6, side=tg); mpart(P, Q_, [], 1, WC, 'ring')
for i, (a, sc) in enumerate(((-.75, 1.0), (-.05, 1.25), (.62, .85))):
    top_ = rc+tg*np.sin(a)*2.3+V(0, 0, -np.cos(a)*2.3); dn = _u(V(0, 0, -1)+tg*a*.35+outd*.10); P, Q_ = torus(top_+dn*.38, tg if i != 1 else outd, .36, .09, 8, 5); mpart(P, Q_, [], 1, WC, 'bell'); c = top_+dn*(.75)
    P, Q_ = lathe(c, -dn, [(0.02, .02), (.45*sc, -.03), (.72*sc, -.35*sc), (.82*sc, -.95*sc), (1.0*sc, -1.6*sc), (1.32*sc, -2.05*sc), (1.34*sc, -2.18*sc), (1.18*sc, -2.12*sc), (.74*sc, -1.0*sc), (.4*sc, -.4*sc)], 14); q_ = Q_; OA.add(P, orient(P[:14*7], Q_[:14*6], np.zeros((0, 3), int), P[:14*7]-P.mean(0))[0] if False else (Q_ if ((vnormals(P, [Q_])[:14*6]*(P[:14*6]-c-dn*1.1)).sum() > 0) else Q_[:, ::-1]), [], 'mourner_metal', np.stack([.52+.46*(np.arange(len(P)) % 14)/14, .02+.9*(np.arange(len(P))//14)/9], -1)[Q_], None, {k: np.full(len(P), a_) for k, a_ in WC.items()}, part='bell')
for a, ln in ((-1.25, 4.6), (1.15, 3.8)):
    top_ = rc+tg*np.sin(a)*2.3+V(0, 0, -np.cos(a)*2.3); dn = _u(V(0, 0, -1)+tg*a*.12+outd*.06); P, Q_ = torus(top_+dn*.5, outd, .52, .12, 10, 5); mpart(P, Q_, [], 1, WC, 'key'); P, Q_ = lathe(top_+dn*1.0, -dn, [(.02, 0), (.15, 0), (.13, -ln), (.02, -ln)], 6); mpart(P, Q_, [], 1, WC, 'key')
    for k, w_ in ((.86, .75), (.70, .55)):
        c = top_+dn*(1.0+ln*k); e1, e2, e3 = tg*np.sign(a), dn*.22, outd*.09; P = np.array([c+e1*x_*w_+e2*y_+e3*z_ for x_ in (0, 1) for y_ in (-1, 1) for z_ in (-1, 1)]); mpart(P, [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)], [], 1, WC, 'key')
for s, x in ((1, 'l'), (-1, 'r')):
    for c in BO['buttons']: P, Q_, T_ = dome(c*[s, 1, 1]+V(.05*s, 0, 0), (s, 0, .05), .42, .6, 7, 2); mpart(P, Q_, T_, 0, {('shin_' if c[2] > 14 else 'foot_')+x: 1.}, 'bootbutton')

# ---------------------------------------------------------------- hair
OHR = Obj('Mourner_Hair')
for c in HR:
    v = h2b(c['v']); q = c['f']; n = c['n']; o_ = n if n is not None else v-h2b((0, -1, 2)); q_, _, fl = orient(v, q, np.zeros((0, 3), int), o_); uq = c['uvq'] if 'uvq' in c else c['uv'][q]; uq = uq[:, ::-1] if fl else uq
    if c['layer'] in ('cap', 'stray'): w = dict(head=np.ones(len(v)))
    else: g_ = hair_group(c); b = np.interp(-v[:, 2], -HRJ[g_][:, 2], np.arange(6)); b = np.where(v[:, 2] > HRJ[g_][0, 2], np.interp(v[:, 2], [HRJ[g_][0, 2], HRJ[g_][0, 2]+5], [0, -1]), b); w = chain_w(b, f'hair_{g_:02d}', 5, 'head')
    OHR.add(v, q_, [], 'mourner_hair', uq, None, w, nor=n, part=c['layer'])

# ================================================================ to Blender
def finish(O):
    v = np.vstack(O.v); q = np.vstack(O.q); t = np.vstack(O.t); me = bpy.data.meshes.new(O.name); me.from_pydata(tob(v).tolist(), [], q[:, ::-1].tolist()+t[:, ::-1].tolist())     # the axis flip mirrors, so windings are reversed
    used = sorted(set(np.concatenate(O.mq+O.mt).astype(int))); 
    for m in used: me.materials.append(bpy.data.materials[MATS[m]])
    me.polygons.foreach_set('material_index', np.array([used.index(int(m)) for m in np.concatenate(O.mq+O.mt)], np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    for nm, a, b in (('UVMap', O.uvq, O.uvt), ('UVDetail', O.u2q, O.u2t)):
        l = me.uv_layers.new(name=nm); l.data.foreach_set('uv', np.concatenate([np.concatenate(a)[:, ::-1].reshape(-1, 2), np.concatenate(b)[:, ::-1].reshape(-1, 2)]).ravel())
    ob = bpy.data.objects.new(O.name, me); bpy.context.scene.collection.objects.link(ob); n0 = 0; acc = {}
    for ln, w in O.w:
        for b, a in w.items():
            acc.setdefault(b, np.zeros(len(v)))[n0:n0+ln] += a
        n0 += ln
    names = list(acc); A = np.array([acc[b] for b in names]).T; A[A < .004] = 0
    if len(names) > 4: th_ = np.sort(A, 1)[:, -4][:, None]; A = np.where(A >= th_, A, 0)
    s_ = A.sum(1); assert (s_ > 0).all(), O.name; A /= s_[:, None]
    for i, b in enumerate(names):
        g_ = ob.vertex_groups.new(name=b); idx = np.nonzero(A[:, i])[0]
        for k in idx: g_.add([int(k)], float(A[k, i]), 'REPLACE')
    if any(k for _, k in O.keys):
        ob.shape_key_add(name='Basis', from_mix=False); base = tob(v)
        for kn in HD['keys']:
            d = np.zeros_like(v); n0 = 0
            for ln, k in O.keys:
                if k and kn in k: d[n0:n0+ln] = k[kn]
                n0 += ln
            sk = ob.shape_key_add(name=kn, from_mix=False); sk.data.foreach_set('co', (base+tob(d)).ravel()); sk.value = 0; sk.slider_max = 1
    nor = np.vstack(O.nor)
    if (np.abs(nor).sum(1) > 0).any():
        me.update(); vn = np.empty(len(v)*3); me.vertices.foreach_get('normal', vn); vn = vn.reshape(-1, 3); m = np.abs(nor).sum(1) > 0; vn[m] = nor[m]*[1, -1, 1]; me.normals_split_custom_set_from_vertices(vn.tolist())
    ob.parent = rig; mod = ob.modifiers.new('Armature', 'ARMATURE'); mod.object = rig; print(O.name, 'verts', len(v), 'tris', len(q)*2+len(t)); return len(q)*2+len(t)
tot = sum(finish(o) for o in (OH, OB, OFT, OU, OK_, OD, OA, OV, OHR)); print('TOTAL TRIANGLES', tot)
pickle.dump(paint, open(os.path.join(BD, 'paint.pkl'), 'wb')); pickle.dump(dict(bones=BONES, skj=SKJ, vlj=VLJ, hrj=HRJ, tris=tot, boxes=BX), open(os.path.join(BD, 'rig.pkl'), 'wb'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'mourner_mesh.blend')); print('saved')
