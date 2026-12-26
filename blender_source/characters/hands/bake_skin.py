"""Stage B: procedural skin -> hands_albedo / hands_normal / hands_orm.  args: geo.npz uv.npz outdir grid.npz"""
import sys, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt, gaussian_filter
from hand_sdf import Hand, ORDER, FINGERS
g = np.load(sys.argv[1]); u = np.load(sys.argv[2]); out = sys.argv[3]
R = int(g['R']); yy, xx = g['yy'], g['xx']; P = g['P'].astype(np.float64); n = len(P); H = Hand()
rng = np.random.default_rng(7)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def gs(x, s): return np.exp(-0.5 * (x / s) ** 2)
def noise(p, sc, seed=0):
    """3D gradient-free value noise, -1..1"""
    q = p / sc + 100.37 * (seed + 1); i = np.floor(q).astype(np.int64); f = q - i; f = f * f * f * (f * (f * 6 - 15) + 10); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = (i[:, 0] + a) * 374761393 + (i[:, 1] + b) * 668265263 + (i[:, 2] + c) * 2147483647 + seed * 1274126177
                h = (h ^ (h >> 13)) * 1274126177; h = h ^ (h >> 16); v = (h & 0xffff) / 32767.5 - 1
                r = r + v * (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
    return r
def fbm(p, sc, o=4, seed=0): return sum(noise(p, sc / 2 ** k, seed + k * 7) * .5 ** k for k in range(o)) / 1.9
def cells(p, spacing, seed, stretch=None):
    """distance to cell borders of a jittered surface point set: skin micro relief"""
    area = n * (float(g['S']) / R) ** 2; m = int(area / spacing ** 2); pts = P[np.random.default_rng(seed).choice(n, m, False)]
    if stretch is not None: pts, p = pts * stretch, p * stretch
    d, i = cKDTree(pts).query(p, k=2, workers=8); return d[:, 1] - d[:, 0], d[:, 0], i[:, 0]
D = g['dorsal'].astype(float); W = g['W']; hgt = np.zeros(n); red = np.zeros(n); cav = np.zeros(n); lines = np.zeros(n)
wob = fbm(P, 9, 3, 3)
wid = {k: np.clip(W[:, 1 + 3 * i:4 + 3 * i].sum(1), 0, 1) for i, k in enumerate(['thumb'] + ORDER)}
fing = np.clip(sum(wid.values()), 0, 1); dor = np.zeros(n); wsum = np.zeros(n) + 1e-6
for k in wid: dor += wid[k] * ss(-0.2, 0.35, np.sin(g[k + '_th'])); wsum += wid[k]
zc = np.interp(P[:, 0], [-40, -25, -4, 16, 33, 44], [-2.5, 1, 3.6, 1.8, -3.2, -7.5]) * ss(0, 75, P[:, 1])
dor = np.where(fing > .02, dor / wsum, 0) * fing + (1 - fing) * ss(-4, 5, P[:, 2] - zc)   # 1 = back, 0 = palm
pal = 1 - dor
# --- micro relief
e1, f1, _ = cells(P, 1.15, 1); e2, _, _ = cells(P, 0.62, 2)
hgt += dor * (0.050 * ss(0, .42, e1) + 0.020 * ss(0, .26, e2)) + pal * 0.012 * ss(0, .3, e2)
pores = np.clip(1 - f1 / .17, 0, 1); hgt -= dor * .035 * pores
hgt += 0.05 * fbm(P, 3.2, 3, 11)
# --- joints: knuckle folds on the back, crease nets on the palm side
for k in wid:
    s, a, w = g[k + '_s'].astype(float), g[k + '_a'].astype(float), wid[k]; J = H.d[k].joints; kf = H.d[k].k; dd = ss(.05, .55, np.sin(g[k + '_th']))
    use = ss(.35, .8, w)
    for ji, (jp, amp, sp, ext) in enumerate(((J[-2] if k != 'thumb' else J[0], .34, 1.55, 6.2), (J[-1], .24, 1.15, 3.8))):
        x = s - jp; bow = x * (1 + .016 * a * a / kf ** 2 * np.sign(1)) ; ph = bow / sp + 1.1 * wob + .35 * noise(P, 2.1, 21)
        env = gs(x, ext * kf) * np.clip(1 - (np.abs(a) / (9.8 * kf)) ** 2, 0, 1) * dd * use
        ln = np.abs(np.mod(ph, 1) - .5) * 2; brk = ss(-.75, -.1, noise(P * [1, 1, 1], 4.2, 31 + ji))
        fold = ss(.62, 1, ln) * brk; hgt -= amp * env * fold; lines += env * fold * .9; red += env * [1.0, .7][ji]
    # palmar: secondary creases near each joint
    for jp in ([J[-2], J[-1]] + ([J[1] * .5] if k != 'thumb' else [])):
        for o, am in ((-1.9, .16), (1.7, .2), (3.4, .1)):
            q = s - jp - o - .8 * wob; ff = gs(q, .22) * (1 - dd) * use * ss(-.5, .2, noise(P, 5, 41 + int(o * 3))); hgt -= am * ff; lines += .6 * ff
        lines += .55 * gs(s - jp, .95) * (1 - dd) * use
    # friction ridges on the pads, whorled around the pulp centre
    L = H.d[k].s[-1]; c = L - 11 * kf; r = np.hypot((s - c) * .8, a) + .9 * noise(P, 6, 51); hgt += .016 * np.sin(2 * np.pi * r / .55) * (1 - dd) * use * ss(J[-1], J[-1] + 4, s)
    red += .75 * use * ss(J[-1] + 3, L, s)                                   # fingertips
    # cuticle: thin raised rim, slightly darker
    dn = g[k + '_dn'].astype(float); cu = gs(dn - .5, .32) * g[k + '_top'] * use; hgt += .10 * cu; lines += .55 * gs(dn, .3) * g[k + '_top'] * use; red += .5 * gs(dn - .9, 1.1) * g[k + '_top'] * use
# MCP knuckles: soft folds + redness
for k in ORDER:
    b = FINGERS[k]['base']; r2 = ((P[:, 0] - b[0]) / 8.5) ** 2 + ((P[:, 1] - b[1]) / 8.5) ** 2; env = np.exp(-.5 * r2 * 1.4) * dor
    ph = (P[:, 1] + .02 * (P[:, 0] - b[0]) ** 2) / 1.9 + 1.4 * wob; fold = ss(.6, 1, np.abs(np.mod(ph, 1) - .5) * 2) * ss(-.5, .2, noise(P, 5, 61)); hgt -= .14 * env * fold; lines += .35 * env * fold; red += .85 * env
red += .45 * gs(P[:, 0] + 30, 16) * gs(P[:, 1] - 66, 16) * dor
# --- palm: main creases sharpened, fan of fine lines
import torch
with torch.no_grad(): _, dm = H.palm_creases(torch.tensor(P + np.c_[wob, np.roll(wob, 1), 0 * wob] * [[.9, .9, 0]], dtype=torch.float32)) if n < 3e5 else (None, None)
if dm is None:
    dm = np.concatenate([H.palm_creases(torch.tensor(q, dtype=torch.float32), wob=0)[1].numpy() for q in np.array_split(P + np.c_[wob, -wob, 0 * wob] * .9, 40)])
else: dm = dm.numpy()
palm = pal * (1 - np.clip(sum(wid[k] for k in ORDER), 0, 1)) * (.35 + .65 * ss(-.9, .3, noise(P, 15, 77))); hgt -= .22 * gs(dm, .34) * palm; lines += .42 * gs(dm, 1.0) * palm
for sd, ax, sc, am in ((71, (1.0, .22), 3.6, .10), (72, (.25, 1.0), 4.6, .08), (73, (.75, -.65), 5.2, .08)):
    c = P[:, 0] * ax[1] - P[:, 1] * ax[0] + 3.2 * fbm(P, 22, 2, sd); ln = ss(.86, 1, np.abs(np.mod(c / sc, 1) - .5) * 2) * ss(.0, .5, noise(P, 9, sd + 5)); hgt -= am * ln * pal; lines += .22 * ln * pal
hgt += .010 * np.sin(2 * np.pi * (P[:, 0] * .55 + P[:, 1] * .8 + 2.4 * fbm(P, 16, 2, 81)) / .6) * palm
# --- veins on the back of the hand
VE = [[(24, -44), (20, -12), (17, 16), (24, 40), (25, 62), (25, 84)], [(17, 16), (6, 34), (7, 56), (6, 80)], [(-20, -44), (-21, -14), (-15, 12), (-12, 36), (-15, 58), (-14.5, 82)],
      [(-12, 36), (-2, 46), (7, 56)], [(-15, 12), (-27, 30), (-34, 52)], [(24, 40), (36, 54), (37, 70)]]
vd = np.full(n, 99.); q = P[:, :2] + np.c_[fbm(P, 13, 2, 91), fbm(P, 13, 2, 92)] * 3.2
for L in VE:
    L = np.array(L, float); t = np.linspace(0, 1, len(L)); from scipy.interpolate import CubicSpline
    C = CubicSpline(t, L)(np.linspace(0, 1, 160)); d, i = cKDTree(C).query(q, workers=8); vd = np.minimum(vd, d + 3 * (i / 160) ** 3)
vein = gs(vd, 1.25) * dor * ss(-46, -20, P[:, 1]) * (1 - .6 * fing); hgt += .42 * gs(vd, 1.5) * dor * (1 - fing)
# ------------------------------------------------ height map -> tangent-space normal
def fill(v, bg=None):
    A = np.zeros((R, R) + v.shape[1:], np.float32); A[yy, xx] = v; return A
mask = np.zeros((R, R), bool); mask[yy, xx] = 1; ii = distance_transform_edt(~mask, return_distances=False, return_indices=True)
hm = fill(hgt)[ii[0], ii[1]]; hv, hu = np.gradient(hm); hu = hu[yy, xx] * R; hv = -hv[yy, xx] * R
Pu, Pv = g['Pu'].astype(np.float64), g['Pv'].astype(np.float64)
a, b, c = (Pu * Pu).sum(1), (Pu * Pv).sum(1), (Pv * Pv).sum(1); dt = np.maximum(a * c - b * b, 1e-3)
gr = Pu * ((c * hu - b * hv) / dt)[:, None] + Pv * ((a * hv - b * hu) / dt)[:, None]
from analyze import load_grid, gval
load_grid(sys.argv[4]); G = g['G'].astype(np.float64); vv = P[:, 1] + 90 - np.interp(P[:, 0], [-60, -40, -25.5, -4, 16, 33.5, 44, 60], [82, 86, 88.5, 91.5, 86.5, 77, 70, 66])
def wide(e): return np.stack([gval(P + np.eye(3)[i] * e) - gval(P - np.eye(3)[i] * e) for i in range(3)], 1) / (2 * e)
def nrmz(a): return a / np.linalg.norm(a, axis=1, keepdims=True).clip(1e-6)
Gw = sum(nrmz(wide(e)) for e in (1.2, 2.2, 3.4)); km = ss(94, 104, vv) * ss(140, 128, vv) * dor * ss(16, 4, np.abs(vv - 117) - 8); web = ss(100, 106, vv) * ss(128, 120, vv) * ss(.86, .55, (nrmz(G) * nrmz(Gw)).sum(1)); km = np.clip(km + web, 0, 1)[:, None]; G = nrmz(G) * (1 - km) + nrmz(Gw) * km
nb = G / np.linalg.norm(G, axis=1, keepdims=True); gr -= nb * (gr * nb).sum(1, keepdims=True)
nn = nb - gr * 1.0; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
N = g['N'] / np.linalg.norm(g['N'], axis=1, keepdims=True); T = g['T'] - N * (g['T'] * N).sum(1, keepdims=True); T /= np.linalg.norm(T, axis=1, keepdims=True); B = np.cross(N, T) * g['sg'][:, None]
ts = np.stack([(nn * T).sum(1), (nn * B).sum(1), (nn * N).sum(1)], 1); ts[:, 2] = np.maximum(ts[:, 2], .15); ts /= np.linalg.norm(ts, axis=1, keepdims=True)
# ------------------------------------------------ colour (sRGB space mixing)
def mix(c, t, k): return c * (1 - k[:, None]) + np.array(t, float) * k[:, None]
back, palmc = np.array([201, 154, 130.]), np.array([209, 160, 138.]); C = back * dor[:, None] + palmc * pal[:, None]
m1, m2, m3 = fbm(P, 26, 3, 101), fbm(P, 7, 3, 102), fbm(P, 2.2, 2, 103)
C += m1[:, None] * [9, 1, -3] + m2[:, None] * [6, 9, 8] + m3[:, None] * [4, 4, 4]
C = mix(C, [193, 112, 95], np.clip(red, 0, 1.2) * .42 * (1 + .35 * m2)); C = mix(C, [204, 125, 108], pal * .22 * ss(-.2, .5, m2 + .3 * m1))
C = mix(C, [140, 130, 126], np.clip(vein, 0, 1) * .26); C = mix(C, [215, 178, 150], .18 * dor * ss(.1, .6, -m1) * (1 - np.clip(red, 0, 1)))
C *= (1 - .30 * np.clip(lines, 0, 1.2)[:, None] * [[.62, 1.0, 1.05]]); C *= (1 - dor * (.055 * (1 - ss(0, .3, e1)) + .10 * pores))[:, None]
# freckles and faint sun spots
fk = P[rng.choice(n, 260, False)]; fr = rng.uniform(.25, .85, 260); d, i = cKDTree(fk).query(P, workers=8); C = mix(C, [142, 92, 66], np.clip(1.2 - d / fr[i], 0, 1) * dor * rng.uniform(.12, .42, 260)[i])
ao = np.clip(1 - .42 * np.clip(lines, 0, 1.3) - .05 * (1 - ss(0, .3, e1)) * dor, .3, 1)
ro = .56 * dor + .50 * pal + .05 * m2 - .05 * np.clip(red, 0, 1) + .07 * np.clip(lines, 0, 1) + .03 * m3
alb = fill(C)[ii[0], ii[1]]; nor = fill(ts)[ii[0], ii[1]]; orm = fill(np.stack([ao, ro, 0 * ao], 1))[ii[0], ii[1]]
# ------------------------------------------------ nail plates: own islands along the bottom edge
mg, S = 2.0, float(g['S']); py = S - (np.arange(R) + .5) / R * S; px = (np.arange(R) + .5) / R * S; band = np.nonzero(py < 20.5)[0]
for k, nm in enumerate(['thumb'] + ORDER):
    nl = H.d[nm].nail; kk = nl['w'] / 6.15; cx, cy = mg + 12 + k * 20, mg + 2.0; X, Y = np.meshgrid(px - cx, py[band] - cy); use = np.abs(X) < 9.9
    s0 = 2.6 * kk * (X / nl['w']) ** 2; Ln = nl['s1'] - nl['s0']; q = np.stack([X.ravel(), Y.ravel() * .05, 0 * X.ravel() + k * 50], 1); st = noise(q, .55, 200).reshape(X.shape) + .6 * noise(q, 1.7, 201).reshape(X.shape); q2 = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel() + k * 50], 1); bl = fbm(q2, 5, 3, 202).reshape(X.shape)
    c = np.zeros(X.shape + (3,)) + [214, 166, 148]; mx = lambda c, t, a: c * (1 - a[..., None]) + np.array(t, float) * a[..., None]
    lun = ss(1.0, -.6, (Y - s0 * -1.0 - 3.1 * kk + .10 * X ** 2)); c = mx(c, [232, 203, 188], lun * (.75 if nm == 'thumb' else .45))
    free = ss(-.35, .3, Y - (Ln - .45 * kk - .060 * X ** 2 / kk)); c = mx(c, [198, 122, 104], .5 * gs(Y - (Ln - 1.0 * kk - .060 * X ** 2 / kk), .5)); c = mx(c, [214, 192, 168], free * .7)
    edge = np.maximum(ss(1.1, .1, Y - s0 + .2), ss(.5, .0, nl['w'] - np.abs(X))); c = mx(c, [168, 104, 88], edge * .6); c = mx(c, [120, 98, 80], ss(Ln + .3, Ln + 1.2, Y) * .6); c += (st * 3 + bl * 6)[..., None]
    a = alb[band]; a[use] = c[use]; alb[band] = a; hh = st * .012; gy, gx = np.gradient(hh, S / R); t = np.stack([-gx, gy, np.ones_like(gx)], -1); t /= np.linalg.norm(t, axis=-1, keepdims=True); a = nor[band]; a[use] = t[use]; nor[band] = a
    a = orm[band]; a[use] = np.stack([1 - .45 * edge, .30 + .05 * bl + .22 * edge + .12 * free, 0 * X], -1)[use]; orm[band] = a
sv = lambda A, f: Image.fromarray(np.clip(A + .5, 0, 255).astype(np.uint8)).save(f'{out}/{f}')
sv(alb, 'hands_albedo.png'); sv((nor / np.linalg.norm(nor, axis=-1, keepdims=True) * .5 + .5) * 255, 'hands_normal.png'); sv(orm * 255, 'hands_orm.png'); print('ok', out)
