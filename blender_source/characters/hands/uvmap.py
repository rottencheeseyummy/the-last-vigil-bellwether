"""Blender: seams along the sides of the hand, SLIM unwrap, manual packing, tangent export.
args: low2.npz nails.npz out.npz"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
d = np.load(a[0]); V = d['V']; F = d['F']; lab = d['lab']; nl = np.load(a[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
fl = lab[F].mean(1) > 0
# neighbours by edges, remove specks
E = {}
for i, f in enumerate(F.tolist()):
    for k in range(4): E.setdefault(tuple(sorted((f[k], f[(k + 1) % 4]))), []).append(i)
nb = [[] for _ in F]
for e, fs in E.items():
    if len(fs) == 2: nb[fs[0]].append(fs[1]); nb[fs[1]].append(fs[0])
for _ in range(12):
    s = np.array([sum(fl[j] for j in n) for n in nb]); c = np.array([len(n) for n in nb]); fl = np.where(s * 2 > c, True, np.where(s * 2 < c, False, fl))
def islands(m):
    seen = np.zeros(len(F), bool); out = []
    for i in range(len(F)):
        if seen[i] or fl[i] != m: continue
        st = [i]; seen[i] = 1; L = []
        while st:
            x = st.pop(); L.append(x)
            for y in nb[x]:
                if not seen[y] and fl[y] == m: seen[y] = 1; st.append(y)
        out.append(L)
    return sorted(out, key=len, reverse=True)
for m in (True, False):
    for L in islands(m)[1:]: fl[L] = not m
print('islands', [len(x) for x in islands(True)], [len(x) for x in islands(False)])
me = bpy.data.meshes.new('low'); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
for e in me.edges:
    fs = E[tuple(sorted(e.vertices))]; e.use_seam = bool(len(fs) == 2 and fl[fs[0]] != fl[fs[1]])
ob = bpy.data.objects.new('low', me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
me.uv_layers.new(name='UVMap')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.select_mode(type='FACE')
r = bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', iterations=120, margin=0.0, no_flip=True); print(r)
bpy.ops.object.mode_set(mode='OBJECT')
uv = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 4, 2)
P = V[F]                                              # face corners
out = np.zeros_like(uv); W = 0; boxes = []
for m in (True, False):
    k = fl == m; U = uv[k]; p = P[k]
    # true scale, orientation: +V follows +Y of the hand
    A3 = np.linalg.norm(np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]), axis=1).sum() / 2
    d1, d2 = U[:, 2] - U[:, 0], U[:, 3] - U[:, 1]; A2 = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum() / 2
    U = U * np.sqrt(A3 / A2); c = U.reshape(-1, 2) - U.reshape(-1, 2).mean(0); y = p.reshape(-1, 3)[:, 1]; g = (c * (y - y.mean())[:, None]).sum(0)
    ang = np.arctan2(g[0], g[1]); R = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]]); U = U @ R.T
    U -= U.reshape(-1, 2).min(0); out[k] = U; boxes.append(U.reshape(-1, 2).max(0)); print('box', boxes[-1])
mg = 2.0
out[~fl] += (boxes[0][0] + mg, 0)
nh = 20.0; out[..., 1] += nh
NU = nl['UV'].copy()
for k in range(5):
    q = nl['D'] == k; NU[q] += (12 + k * 20.0, 2.0)
S = max(boxes[0][0] + boxes[1][0] + 3 * mg, max(b[1] for b in boxes) + nh + 2 * mg); print('atlas mm', S)
out = (out + mg) / S; NU = (NU + mg) / S; print(NU.min(0), NU.max(0))
me.uv_layers[0].data.foreach_set('uv', out.ravel())
me.shade_smooth(); me.calc_tangents()
T = np.zeros(len(me.loops) * 3); me.loops.foreach_get('tangent', T); sg = np.zeros(len(me.loops)); me.loops.foreach_get('bitangent_sign', sg); N = np.zeros(len(me.loops) * 3); me.loops.foreach_get('normal', N)
np.savez(a[2], V=V, F=F, W=d['W'], bones=d['bones'], uv=out, T=T.reshape(-1, 4, 3), sg=sg.reshape(-1, 4), N=N.reshape(-1, 4, 3), S=S, dorsal=fl, nV=nl['V'], nF=nl['F'], nUV=NU, nD=nl['D'])
