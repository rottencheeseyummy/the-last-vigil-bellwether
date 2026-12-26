"""Stage A: rasterise the UV atlas, project every texel on the implicit surface and
store position, base normal, tangent frame and anatomical coordinates.  args: uv.npz geo.npz size grid.npz"""
import sys, numpy as np
from analyze import ev, grad, weights, load_grid
from hand_sdf import ORDER
d = np.load(sys.argv[1]); R = int(sys.argv[3]); load_grid(sys.argv[4]); V, F, uv = d['V'], d['F'], d['uv']
idx = -np.ones((R, R), np.int32); bar = np.zeros((R, R, 3), np.float32)
tri = [(i, (0, 1, 2)) for i in range(len(F))] + [(i, (0, 2, 3)) for i in range(len(F))]
def raster(uvt, idv):
    p = np.c_[uvt[:, 0] * R - .5, (1 - uvt[:, 1]) * R - .5]
    x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int) + 1
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, R), min(y1, R)
    X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
    a, b, c = p; D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    if abs(D) < 1e-9: return
    w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / D
    w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / D
    w0 = 1 - w1 - w2; k = (w0 > -.02) & (w1 > -.02) & (w2 > -.02)
    idx[Y[k], X[k]] = idv; bar[Y[k], X[k]] = np.stack([w0[k], w1[k], w2[k]], 1)
for t, (i, c) in enumerate(tri): raster(uv[i][list(c)], t)
yy, xx = np.nonzero(idx >= 0); t = idx[yy, xx]; b = bar[yy, xx]
fi = np.array([q[0] for q in tri])[t]; ci = np.array([q[1] for q in tri])[t]
def interp(A): return (A[fi[:, None], ci] * b[..., None]).sum(1)
P = interp(V[F]); N = interp(d['N']); T = interp(d['T']); sg = d['sg'][fi, ci[:, 0]]
# per-triangle dP/du, dP/dv
q = V[F][fi[:, None], ci]; w = uv[fi[:, None], ci]
e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; a1, a2 = w[:, 1] - w[:, 0], w[:, 2] - w[:, 0]
det = a1[:, 0] * a2[:, 1] - a2[:, 0] * a1[:, 1]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]
Pu = (e1 * a2[:, 1:2] - e2 * a1[:, 1:2]) / det; Pv = (e2 * a1[:, 0:1] - e1 * a2[:, 0:1]) / det
for _ in range(2):
    f, G = grad(P); n2 = (G * G).sum(1, keepdims=True).clip(.1); P = P - G / n2 * np.clip(f, -1.2, 1.2)[:, None]
f, G = grad(P); print('texels', len(P), 'residual', np.abs(f).mean(), np.abs(f).max())
f, I = ev(P, True); W = weights(P, I)
o = {f'{n}_{k}': I[n][k].astype(np.float32) for n in I for k in ('s', 'a', 'b', 'th', 'dn', 'top', 'f')}
np.savez(sys.argv[2], R=R, yy=yy, xx=xx, P=P.astype(np.float32), G=G.astype(np.float32), N=N.astype(np.float32), T=T.astype(np.float32),
         sg=sg.astype(np.float32), Pu=Pu.astype(np.float32), Pv=Pv.astype(np.float32), W=W.astype(np.float32), dorsal=d['dorsal'][fi], S=d['S'], **o)
