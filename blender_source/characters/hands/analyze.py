"""Project the retopologised hand on the implicit surface, derive skin weights and
dorsal/palmar labels from the anatomical coordinates.  args: low.npz out.npz grid.npz"""
import sys, numpy as np, torch, scipy.sparse as sp
from hand_sdf import *
BONES = ['hand'] + [f'{n}_{i}' for n in ['thumb'] + ORDER for i in (1, 2, 3)]
H = Hand()
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def ev(V, info=False):
    with torch.no_grad():
        P = torch.tensor(V, dtype=F32, device=DEV)
        if not info: return np.concatenate([H.evaluate(q).cpu().numpy() for q in P.split(100000)])
        out = [H.evaluate(q, True) for q in P.split(100000)]
        f = np.concatenate([o[0].cpu().numpy() for o in out]); I = {}
        for n in ORDER + ['thumb']:
            I[n] = dict(f=np.concatenate([o[1][n][0].cpu().numpy() for o in out]))
            for k in ('s', 'a', 'b', 'th', 'dn', 'top'): I[n][k] = np.concatenate([o[1][n][1][k].cpu().numpy() for o in out])
        return f, I
_GR = {}
def load_grid(path):
    """use the sampled (and locally relaxed) grid for projection and normals: fast and identical to the sculpt"""
    from scipy.ndimage import spline_filter
    d = np.load(path); _GR.update(c=spline_filter(d['g'].astype(np.float32), order=3, output=np.float32), lo=d['lo'], h=float(d['h']))
def gval(V):
    from scipy.ndimage import map_coordinates
    return map_coordinates(_GR['c'], ((V - _GR['lo']) / _GR['h']).T, order=3, prefilter=False, mode='nearest')
def grad(V, e=0.3):
    if _GR:
        f0 = gval(V); return f0, np.stack([gval(V + np.eye(3)[i] * e) - gval(V - np.eye(3)[i] * e) for i in range(3)], 1) / (2 * e)
    f0 = ev(V); G = np.stack([ev(V + np.eye(3)[i] * e) - ev(V - np.eye(3)[i] * e) for i in range(3)], 1) / (2 * e); return f0, G

def adjacency(F, n):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e = e[(e >= 0).all(1)]
    A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); A = ((A + A.T) > 0).astype(float)
    return sp.diags(1 / np.maximum(A.sum(1).A1 if hasattr(A.sum(1), 'A1') else np.asarray(A.sum(1)).ravel(), 1)) @ A

def weights(V, I):
    n = len(V); W = np.zeros((n, 16)); names = ORDER
    fd = np.stack([I[k]['f'] for k in names], 1); m = np.exp(-np.clip(fd - fd.min(1, keepdims=True), 0, 40) / 1.6); m /= m.sum(1, keepdims=True)
    tot = np.zeros(n)
    dt = np.hypot(I['thumb']['a'], I['thumb']['b'])
    th = I['thumb']; T = H.d['thumb'].joints; s = th['s']
    # metacarpal of the thumb carries the thenar mass
    m1 = ss(2, 32, s) * ss(33, 13, dt) * ss(12, -2, th['f'])
    m2 = ss(T[0] - 9, T[0] + 9, s) * ss(22, 12, dt); m3 = ss(T[1] - 6.5, T[1] + 6.5, s) * ss(20, 12, dt)
    closer = ss(2.0, -4.0, th['f'] - fd.min(1))           # thumb vs index
    m1, m2, m3 = [q * np.where(s > 40, closer, 1) for q in (m1, m2, m3)]
    W[:, 1] = m1 * (1 - m2); W[:, 2] = m2 * (1 - m3); W[:, 3] = m3 * m2
    tr = 1 - W[:, 1:4].sum(1)
    for i, k in enumerate(names):
        q = I[k]; J = H.d[k].joints; kf = FINGERS[k]['w']; s = q['s']; pal = ss(0.35, -0.35, np.sin(q['th']))
        c = 1.0 + 6.0 * pal; hw = 12 + 5 * pal
        a = ss(c - hw, c + hw, s)
        hp = 7.5 * kf; b = ss(J[1] - hp, J[1] + hp, s); hd = 5.6 * kf; d = ss(J[2] - hd, J[2] + hd, s)
        mm = m[:, i] * tr
        W[:, 4 + i * 3] = mm * a * (1 - b); W[:, 5 + i * 3] = mm * a * b * (1 - d); W[:, 6 + i * 3] = mm * a * b * d
    W[:, 0] = np.clip(1 - W[:, 1:].sum(1), 0, 1)
    return W / W.sum(1, keepdims=True)

if __name__ == '__main__':
    d = np.load(sys.argv[1]); load_grid(sys.argv[3]); V = d['V'].astype(np.float64); F = d['F']
    # orient outward
    keep = (V[F[:, :3]].mean(1)[:, 1] > -44); F = F[keep]
    u = np.unique(F[F >= 0]); mp = -np.ones(len(V) + 1, int); mp[u] = np.arange(len(u)); V = V[u]; F = mp[F]
    A = adjacency(F, len(V))
    for it in range(4):                       # relax tangentially + reproject
        f, G = grad(V); N = G / np.linalg.norm(G, axis=1, keepdims=True).clip(1e-6)
        V = V - N * np.clip(f / np.linalg.norm(G, axis=1).clip(.3), -1, 1)[:, None]
        if it < 3:
            L = A @ V - V; bd = V[:, 1] < -38; L -= N * (L * N).sum(1, keepdims=True); L[bd] = 0; V = V + 0.35 * L
    f, G = grad(V); N = G / np.linalg.norm(G, axis=1, keepdims=True); print('max |f|', np.abs(f).max(), np.abs(f).mean())
    e1 = V[F[:, 1]] - V[F[:, 0]]; e2 = V[F[:, 2]] - V[F[:, 0]]
    if (np.cross(e1, e2) * N[F[:, 0]]).sum(1).mean() < 0: F = F[:, ::-1]; print('flipped')
    f, I = ev(V, True); W = weights(V, I)
    for _ in range(3): W = 0.5 * W + 0.5 * (A @ W)
    # max four influences
    o = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, o, 0, 1); W /= W.sum(1, keepdims=True)
    # dorsal/palmar label (vertex scalar, later faces)
    zc = H.arch(torch.tensor(V[:, 0], dtype=F32)).cpu().numpy() * ss(0, 75, V[:, 1])
    lab = (V[:, 2] - zc) / 14.
    for k in ORDER:
        w = np.clip(W[:, 4 + ORDER.index(k) * 3:7 + ORDER.index(k) * 3].sum(1) * 1.4 - .2, 0, 1); lab = lab * (1 - w) + w * I[k]['b'] / 8.
    # the thumb nail faces the radial side: seam runs along its true sides
    w = np.clip(W[:, 1:4].sum(1) * 1.6 - .5, 0, 1); lab = lab * (1 - w) + w * I['thumb']['b'] / 9.
    for _ in range(4): lab = 0.5 * lab + 0.5 * (A @ lab)
    np.savez(sys.argv[2], V=V, F=F, W=W, N=N, lab=lab, bones=BONES, arrange=0,
             **{f'jt_{k}': H.d[k].s for k in ORDER + ['thumb']})
    print(len(V), len(F), W.max(0).round(2))
