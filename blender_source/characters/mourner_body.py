"""blender -b --factory-startup -P mourner_body.py   body, hands, nails, boots from SDF clay -> volume mesh -> quad retopo. Writes mourner_build/body.pkl"""
import bpy, sys, os, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openvdb
from mourner_sdf import *
from mourner_dims import *
from mourner_bodysdf import body_sdf
HERE = os.path.dirname(os.path.abspath(__file__))
def mesh_sdf(fn, lo, hi, h):
    lo = np.array(lo, float); hi = np.array(hi, float); n = np.ceil((hi-lo)/h).astype(int)+1
    ax = [lo[i]+h*np.arange(n[i]) for i in range(3)]; vol = np.empty(n, np.float32)
    for i0 in range(0, n[0], 16):
        X = np.stack(np.meshgrid(ax[0][i0:i0+16], ax[1], ax[2], indexing='ij'), -1); vol[i0:i0+16] = fn(X)
    g = openvdb.FloatGrid(background=3*h); g.copyFromArray(np.clip(vol/h, -3, 3)); 
    v, q = g.convertToQuads(isovalue=0.0); return v*h+lo, np.asarray(q, int)
def retopo(fn, v, q, target, proj=4, sharp=False):
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); me.validate(); ob = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    r = bpy.ops.object.quadriflow_remesh(mode='FACES', target_faces=target, use_preserve_sharp=sharp, use_mesh_symmetry=False, seed=3); me = ob.data
    V_ = np.array([x.co[:] for x in me.vertices]); Q_ = np.array([list(p.vertices) for p in me.polygons if len(p.vertices) == 4], int).reshape(-1, 4); T_ = np.array([list(p.vertices) for p in me.polygons if len(p.vertices) == 3], int).reshape(-1, 3)
    bpy.data.objects.remove(ob); print('retopo', r, len(V_), len(Q_), len(T_)); return project(fn, V_, proj), Q_, T_
def cut(v, q, t, keep):
    """drop faces with a vertex outside, compact"""
    q = q[keep[q].all(1)] if len(q) else q; t = t[keep[t].all(1)] if len(t) else t; used = np.unique(np.concatenate([q.ravel(), t.ravel()])); m = -np.ones(len(v), int); m[used] = np.arange(len(used)); return v[used], m[q], m[t]

# ------------------------------------------------------------ hand (local frame)
def hand_sdf(p):
    d = None
    for f in ('index', 'middle', 'ring', 'pinky'):
        P = F[f]; r = FR[f]; b = P[0]; w0 = V(b[0]*.42, .6, .15)
        c = chain(p, [w0, V(b[0]*.8, b[1]*.55, b[2]*.7+.12), b], [.95, .80, r[0]], .5); d = c if d is None else smin(d, c, .75)
    d = smin(d, ell(p, (0, 5.2, -.55), (3.35, 5.0, 1.05)), .9)                       # palm
    d = smin(d, ell(p, (2.5, 4.0, -1.1), (1.55, 3.0, 1.15)), .9)                      # thenar
    d = smin(d, ell(p, (-2.45, 4.0, -.8), (1.05, 3.6, 1.0)), .9)                     # hypothenar
    d = smax(d, -ell(p, (.2, 6.2, -2.7), (1.6, 3.0, 1.35)), .8)                       # hollow of the palm
    for f in ('index', 'middle', 'ring', 'pinky'):                                    # tendons on the back, valleys between
        b = F[f][0]; d = smin(d, chain(p, [V(b[0]*.30, 1.0, .85), V(b[0]*.75, b[1]*.55, b[2]*.7+.88), b+V(0, 0, .72)], [.16, .19, .22], .1), .38)
    for f in FING:                                                                    # bony fingers: thin shafts, swollen joints
        P = F[f]; r = FR[f]; m = lambda a, b, t: P[a]*(1-t)+P[b]*t
        pts = [P[0], m(0, 1, .28), m(0, 1, .7), P[1], m(1, 2, .35), m(1, 2, .72), P[2], m(2, 3, .45), m(2, 3, .86)]
        rs = [r[0], r[0]*.80, r[1]*.86, r[1], r[1]*.80, r[2]*.88, r[2], r[2]*.86, r[3]]
        c = chain(p, pts, rs, .22); c = smin(c, sph(p, m(0, 2, .5)*0+P[1]+V(0, 0, .12), r[1]*.96), .2)
        d = smin(d, c, .28 if f != 'thumb' else .6)
    a = ecap(p, V(0, 1.4, -.1), V(0, -6, -.1), 1.75, 1.9, (0, 0, 1), .70); d = smin(d, a, 1.3)   # wrist
    d = smin(d, sph(p, (-1.8, -1.0, .62), .60), 1.1)                                    # ulna head
    return d
v, q = mesh_sdf(hand_sdf, (-6, -7, -8), (9, 27.5, 4), .16)
hv, hq, ht = retopo(hand_sdf, v, q, 3300); hv, hq, ht = cut(hv, hq, ht, hv[:, 1] > -4.2)
nails = []
for f in FING:
    P = F[f]; a, b = P[2], P[3]; d = b-a; L = np.linalg.norm(d); d /= L; up = V(0, 0, 1) if f != 'thumb' else V(.75, -.2, .62); up = up-d*(up@d); up /= np.linalg.norm(up); sd = np.cross(d, up); r = FR[f][3]
    nu, nv = 7, 8; g = []
    for j in range(nv):
        t = j/(nv-1); s = .50+.62*t; w = r*.98*(.86+.14*np.sin(t*np.pi))*(1-.42*max(t-.72, 0)/.28)
        rad = np.interp(s, [0, .45, .86, 1.2], [FR[f][2]*.95, FR[f][2]*.86, r*1.0, r*.92])
        for i in range(nu):
            u = -1+2*i/(nu-1); ang = u*np.radians(66); lift = .015+.05*(t > .85)
            if t < .1: lift = -.05
            g.append(a+d*(L*s)+sd*(np.sin(ang)*w)+up*((np.cos(ang)-1)*w*.8+rad+lift-.10*max(t-.8, 0)))
    g = np.array(g); Fq = [(j*nu+i, j*nu+i+1, (j+1)*nu+i+1, (j+1)*nu+i) for j in range(nv-1) for i in range(nu-1)]
    nails.append((f, g, np.array(Fq)))

# ------------------------------------------------------------ body
v, q = mesh_sdf(body_sdf, (-68, -17, 3), (68, 14, 201), 1.0)
bv, bq, bt = retopo(body_sdf, v, q, 3400); bv, bq, bt = cut(bv, bq, bt, (bv[:, 2] < 194.8) & (bv[:, 2] > 8) & (np.abs(bv[:, 0]) < J['hand'][0]-1.0))

# ------------------------------------------------------------ boots (left): narrow, long, worn, low heel, sagging shaft
AN = J['ankle']; BL = J['ball']; TO = J['toe']
def boot_sdf(p):
    x, f, z = p[..., 0], p[..., 1], p[..., 2]
    d = chain(p, [AN+V(0, -2.6, -6.6), AN+V(.2, 3.5, -6.0), BL+V(0, 0, 1.4), TO+V(-.2, 0, .7)], [3.1, 3.3, 3.1, 1.9], 2.2)
    d = smin(d, chain(p, [AN+V(0, 4.2, -3.2), BL+V(0, -1, 2.2)], [3.0, 2.3], 1), 2)
    sh = chain(p, [AN+V(0, -1.4, -3), AN+V(0, -.4, 4), AN+V(-.1, .1, 13), AN+V(-.2, 0, 19)], [3.7, 3.6, 4.6, 5.3], 2); d = smin(d, sh, 2.0)
    d = d+.16*np.sin(z*1.55+f*.35+np.sin(x*.7))*np.exp(-((z-14.5)/3.6)**2)+.10*np.sin(f*2.4+x*.4)*np.exp(-((f-8.5)/2.2)**2)*smooth(3, 6, z)   # creases at ankle and ball
    d = smax(d, 1.15-z, .25); d = smax(d, z-(AN[2]+18.2), .3)
    # sole welt and stacked heel
    foot = np.minimum(np.minimum(cap(p*[1, 1, 0], V(BL[0], BL[1], 0), V(TO[0]-.2, TO[1]+.1, 0), 3.55, 2.2), cap(p*[1, 1, 0], V(AN[0], -5, 0), V(BL[0], BL[1], 0), 2.75, 3.3)), 99)
    sole = smax(foot, np.abs(z-1.05-.012*np.maximum(f-10, 0)**2)-.42, .12); sole = smax(sole, -(smooth(-1, 0, f)*1.0)*0-9, .1); d = np.minimum(d, sole)
    heel = smax(cap(p*[1, 1, 0], V(AN[0], -5.0, 0), V(AN[0], -2.6, 0), 2.6), np.abs(z-.85)-.95, .15); return np.minimum(d, heel)
v, q = mesh_sdf(boot_sdf, (3, -11, -1), (19, 22.5, 31), .3)
fv, fq, ft = retopo(boot_sdf, v, q, 950, 2, True)
# buttons down the outer side
bt_ = []
for i in range(9):
    z = 7.5+i*2.45; o = V(AN[0]+14, 1.2-.10*i+(1.6 if i < 2 else 0), z); dr = V(-1, -.02, 0); t = 0
    for _ in range(60): t += float(boot_sdf((o+dr*t)[None])[0])*.8
    bt_.append(o+dr*t)
pickle.dump(dict(hand=(hv, hq, ht), nails=nails, body=(bv, bq, bt), boot=(fv, fq, ft), buttons=np.array(bt_)), open(os.path.join(HERE, 'mourner_build', 'body.pkl'), 'wb'))
print('hand', len(hq)*2+len(ht), 'body', len(bq)*2+len(bt), 'boot', len(fq)*2+len(ft))
