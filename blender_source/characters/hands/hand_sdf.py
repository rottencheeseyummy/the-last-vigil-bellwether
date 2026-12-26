"""Anatomical implicit model of a RIGHT adult hand (units: millimetres).

Rest frame: wrist centre at the origin, +Y = towards the fingers, +Z = back of
the hand, -X = thumb side (palm-down right hand).  Every digit is a swept body
around a jointed axis whose cross-section (width, dorsal height, palmar height)
varies continuously; the palm is an arched slab with knuckles, tendons and pads.

evaluate(p) -> signed distance (mm), info dict with anatomical coordinates.
"""
import math, numpy as np, torch
from scipy.interpolate import PchipInterpolator

DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
F32 = torch.float32

# ------------------------------------------------------------------ skeleton
# name: base(MCP) xyz, splay deg, roll deg, flex(3) deg, lengths(3), scale(width)
FINGERS = {
    'index':  dict(base=(-25.5, 88.5, 1.0), splay=-7.5, roll=-9, flex=(16, 20, 11), L=(43.5, 25.5, 23.5), w=1.00),
    'middle': dict(base=(-4.0, 91.5, 3.6), splay=-1.5, roll=-2, flex=(15, 22, 12), L=(48.0, 29.5, 24.5), w=1.03),
    'ring':   dict(base=(16.0, 86.5, 1.8), splay=5.0, roll=6, flex=(17, 24, 12), L=(44.5, 28.0, 24.5), w=0.965),
    'little': dict(base=(33.5, 77.0, -3.2), splay=13.5, roll=15, flex=(18, 22, 12), L=(35.0, 20.5, 21.5), w=0.86),
}
ORDER = ['index', 'middle', 'ring', 'little']
THUMB = dict(pts=[(-19.0, 14.0, -9.0), (-45.0, 50.0, -20.5), (-60.5, 80.0, -27.5), (-69.0, 107.5, -32.0)],
             dorsal=(-0.80, 0.02, 0.60))

def _n(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)
def _rot(v, axis, ang):
    axis = _n(axis); c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * np.dot(axis, v) * (1 - c)

def finger_joints(name):
    """joint positions (4), and unit lateral axis (points to +X side), per-segment dirs"""
    f = FINGERS[name]; phi = math.radians(f['splay'])
    d = np.array([math.sin(phi), math.cos(phi), 0.0]); lat = np.array([math.cos(phi), -math.sin(phi), 0.0])
    lat = _rot(lat, d, math.radians(f['roll']))
    p = np.array(f['base'], float); pts = [p]; dirs = []
    for a, L in zip(f['flex'], f['L']):
        d = _rot(d, lat, -math.radians(a)); dirs.append(d); p = p + d * L; pts.append(p)
    return np.array(pts), lat, np.array(dirs)

def thumb_joints():
    pts = np.array(THUMB['pts'], float); dirs = np.diff(pts, axis=0)
    L = np.linalg.norm(dirs, axis=1); dirs = dirs / L[:, None]
    dors = _n(THUMB['dorsal']); lats = []
    for d in dirs:
        lats.append(_n(np.cross(d, dors)))
    return pts, np.array(lats), dirs, L

def _curve(joints, s_joints, lats, pre, n=60, round_r=6.0):
    """smooth sampled axis: returns pts, s, lateral axis; `pre` extends proximally"""
    joints = [np.asarray(j, float) for j in joints]
    d0 = _n(joints[1] - joints[0])
    J = [joints[0] - d0 * pre] + joints; S = [s_joints[0] - pre] + list(s_joints)
    LA = [lats[0]] + list(lats) if len(lats) == len(joints) - 1 else lats
    ss = np.linspace(S[0], S[-1], n * 4); P = []; LL = []
    def pos(s):
        k = min(max(np.searchsorted(S, s) - 1, 0), len(J) - 2)
        t = (s - S[k]) / (S[k + 1] - S[k]); return J[k] * (1 - t) + J[k + 1] * t, k
    for s in ss:
        # gaussian-ish smoothing of the polyline around s
        acc = 0; w = 0; la = 0
        for o in np.linspace(-round_r, round_r, 9):
            so = min(max(s + o, S[0]), S[-1]); ww = 1 - (o / (round_r * 1.2)) ** 2
            # keep symmetric window near the ends
            lim = min(s - S[0], S[-1] - s); oo = max(-lim, min(lim, o)); so = s + oo
            pp, k = pos(so); acc = acc + pp * ww; la = la + LA[k] * ww; w += ww
        P.append(acc / w); LL.append(_n(la))
    idx = np.linspace(0, len(ss) - 1, n).round().astype(int)
    return np.array(P)[idx], ss[idx], np.array(LL)[idx]

class Lut:
    def __init__(self, xs, ys, n=1024):
        xs = np.asarray(xs, float); f = PchipInterpolator(xs, np.asarray(ys, float))
        self.x0, self.x1 = xs[0], xs[-1]
        self.t = torch.tensor(f(np.linspace(xs[0], xs[-1], n)), dtype=F32, device=DEV); self.n = n
    def __call__(self, x):
        u = ((x - self.x0) / (self.x1 - self.x0)).clamp(0, 1) * (self.n - 1)
        i = u.floor().long().clamp(0, self.n - 2); fr = u - i
        return self.t[i] * (1 - fr) + self.t[i + 1] * fr

def smin(a, b, k):
    h = (k - (a - b).abs()).clamp(min=0) / k
    return torch.minimum(a, b) - h * h * k * 0.25
def smax(a, b, k): return -smin(-a, -b, k)
def gauss(x, s): return torch.exp(-0.5 * (x / s) ** 2)
def sstep(a, b, x):
    t = ((x - a) / (b - a)).clamp(0, 1); return t * t * (3 - 2 * t)

class Digit:
    def __init__(self, name):
        self.name = name
        if name == 'thumb':
            pts, lats, dirs, L = thumb_joints()
            s = np.concatenate([[0], np.cumsum(L)]); self.s = s
            j = [p for p in pts]; te = 10.0
            j[-1] = pts[-1] - dirs[-1] * te; sj = list(s); sj[-1] -= te
            P, S, LA = _curve(j, sj, list(lats), 4)
            M, I, T = s[1], s[2], s[3]
            self.te = te
            xs = [-4, 10, M * .6, M - 5, M + 3, (M + I) / 2 + 2, I - 1, I + 5, I + 14, T - te]
            w = [9, 11.5, 12.0, 12.0, 11.9, 10.5, 11.5, 11.2, 11.1, 8.6]
            hd = [6, 7.5, 8.0, 9.8, 10.2, 7.6, 8.8, 7.2, 5.8, 4.4]
            hp = [10, 14, 14.5, 12.5, 11.0, 9.2, 8.6, 9.2, 9.6, 6.8]
            self.nail = dict(s0=T - 17.5, s1=T - 1.2, w=7.7)
            self.creases = [(M + 3, 0.6, 1.6), (I - 0.5, 0.85, 1.4)]
            self.joints = [M, I]
        else:
            pts, lat, dirs = finger_joints(name); f = FINGERS[name]
            s = np.concatenate([[0], np.cumsum(f['L'])]); self.s = s; k = f['w']; te = 7.2 * k
            j = [p for p in pts]; j[-1] = pts[-1] - dirs[-1] * te; sj = list(s); sj[-1] -= te
            P, S, LA = _curve(j, sj, [lat] * 3, 14)
            I, D, T = s[1], s[2], s[3]; self.te = te
            xs = [-14, -4, 6, I * .42, I * .68, I - 6, I, I + 6, (I + D) / 2 + 1, D - 4, D, D + 5, D + 12 * k, T - te]
            w = np.array([6, 9.0, 9.7, 9.75, 9.25, 9.55, 9.95, 9.5, 8.75, 8.7, 8.75, 8.35, 8.2, 7.1]) * k
            hd = np.array([5, 9.0, 9.2, 8.0, 7.5, 8.2, 8.9, 8.1, 6.7, 6.6, 6.85, 5.9, 5.0, 4.1]) * k
            hp = np.array([4, 7.0, 9.2, 10.3, 9.9, 9.0, 8.5, 8.9, 8.8, 7.6, 7.2, 7.7, 8.5, 6.6]) * k
            self.nail = dict(s0=T - 13.8 * k, s1=T - 0.6, w=6.15 * k)
            self.creases = [(I * .50, 0.55, 1.5), (I - .8, 0.8, 1.35), (I + 2.2, 0.35, 1.0), (D - .3, 0.65, 1.2)]
            self.joints = [0, I, D]
        self.k = 1.15 if name == 'thumb' else FINGERS[name]['w']
        tt = lambda a: torch.tensor(np.asarray(a), dtype=F32, device=DEV)
        self.P, self.S, self.LA = tt(P), tt(S), tt(LA)
        self.w, self.hd, self.hp = Lut(xs, w), Lut(xs, hd), Lut(xs, hp)
        self.pn = P; self.sn = S
    def coords(self, p):
        A, B = self.P[:-1], self.P[1:]; AB = B - A; L2 = (AB * AB).sum(-1)
        # N x M projection
        t = ((p[:, None, :] - A[None]) * AB[None]).sum(-1) / L2[None]
        tc = t.clamp(0, 1); q = A[None] + AB[None] * tc[..., None]
        d2 = ((p[:, None, :] - q) ** 2).sum(-1); i = d2.argmin(1); r = torch.arange(len(p), device=p.device)
        tt = tc[r, i]; q = q[r, i]; T = AB[i] / L2[i].sqrt()[:, None]
        lat = self.LA[i] * (1 - tt)[:, None] + self.LA[i + 1] * tt[:, None]
        lat = lat - T * (lat * T).sum(-1, keepdim=True); lat = lat / lat.norm(dim=-1, keepdim=True)
        dors = torch.cross(lat, T, dim=-1)
        v = p - q; a = (v * lat).sum(-1); b = (v * dors).sum(-1)
        e = (v * T).sum(-1)
        last = i == len(A) - 1; over = torch.where(last, e.clamp(min=0), torch.zeros_like(e))
        under = torch.where(i == 0, (-e).clamp(min=0), torch.zeros_like(e))
        s = self.S[i] * (1 - tt) + self.S[i + 1] * tt
        return s, a, b, over, under
    def body(self, p):
        s, a, b, over, under = self.coords(p)
        w, hd, hp = self.w(s), self.hd(s), self.hp(s)
        dorsal = b >= 0
        # nail bed: flatter dorsal cross-section
        nl = self.nail; nz = sstep(nl['s0'] - 5, nl['s0'] + 3, s)
        h = torch.where(dorsal, hd, hp)
        n = torch.where(dorsal, 2.05 + 0.35 * nz, 2.25 + 0 * s)
        rho2 = ((a.abs() / w).clamp(min=1e-5) ** n + (b.abs() / h).clamp(min=1e-5) ** n) ** (2 / n)
        # tip: dorsal side cuts shorter (nail), pulp rounder
        te = self.te; rho = torch.sqrt(rho2 + (over / te) ** 2 + (under / 6.0) ** 2)
        r = torch.sqrt(a * a + b * b + over ** 2 + under ** 2)
        f = r - r / rho.clamp(min=1e-3)
        f = torch.where(rho < 0.15, -torch.minimum(w, h), f)
        th = torch.atan2(b, a)
        palmar = sstep(0.15, 0.75, -torch.sin(th))
        for sc, dep, sg in self.creases:
            f = f + dep * gauss(s - sc, sg) * palmar
        stot = s + over
        dn = self.nail_dist(stot, a)
        top = sstep(0.25, 0.6, torch.sin(th))
        fold = 0.55 * torch.exp(-((dn - 0.9) / 0.95) ** 2) * (1 - sstep(self.nail['s1'] - 3.5, self.nail['s1'] - 0.5, stot))
        bed = 0.35 * sstep(0.4, -0.5, dn)
        f = f - (fold - bed) * top
        info = dict(s=stot, a=a, b=b, th=th, w=w, dn=dn, top=top)
        return f, info
    def nail_dist(self, s, a):
        """signed distance-like (mm) to the nail outline, negative on the nail"""
        nl = self.nail; wn = nl['w'] * (0.93 + 0.07 * sstep(nl['s0'], nl['s0'] + 5, s))
        k = nl['w'] / 6.15
        d = smax(a.abs() - wn, nl['s0'] + 2.6 * k * (a / wn) ** 2 - s, 1.6)
        return torch.maximum(d, s - nl['s1'])
    def nail_mask(self, info):
        """(u,v) nail coordinates: u in -1..1 across, v 0 proximal fold .. 1 free edge"""
        nl = self.nail; v = (info['s'] - nl['s0']) / (nl['s1'] - nl['s0']); u = info['a'] / nl['w']
        return u, v

def ellipsoid(p, c, r, R=None):
    q = p - torch.tensor(c, dtype=F32, device=DEV)
    if R is not None: q = q @ torch.tensor(np.asarray(R).T, dtype=F32, device=DEV)   # rows of R = axes
    r = torch.tensor(r, dtype=F32, device=DEV)
    k0 = (q / r).norm(dim=-1); k1 = (q / (r * r)).norm(dim=-1)
    return k0 * (k0 - 1) / k1.clamp(min=1e-6)

def axes_from(y, z_hint):
    y = _n(y); x = _n(np.cross(y, z_hint)); z = np.cross(x, y); return np.array([x, y, z])

class Hand:
    def __init__(self):
        self.d = {n: Digit(n) for n in ORDER + ['thumb']}
        bx = [FINGERS[n]['base'][0] for n in ORDER]; by = [FINGERS[n]['base'][1] for n in ORDER]; bz = [FINGERS[n]['base'][2] for n in ORDER]
        self.mcpy = Lut([-60, -40] + bx + [44, 60], [82, 86] + by + [70, 66])
        self.arch = Lut([-60, -40] + bx + [44, 60], [-5, -2.5] + bz + [-7.5, -11])
        self.bend = Lut([-40, 70, 84, 92, 100, 110, 125], [0, 0, 0.25, 1.3, 3.4, 6.6, 12])
        ys = [-40, 0, 18, 42, 65, 85, 105, 125]
        self.xl = Lut(ys, [-22, -25, -29.5, -33.5, -36, -36.8, -35, -33])
        self.xr = Lut(ys, [22, 25, 32, 39.0, 42.0, 43.2, 43, 43])
        self.Hd = Lut([-40, 0, 18, 40, 65, 86, 94, 103, 112, 122], [12, 14.5, 15.8, 14.5, 12.6, 11.6, 10.4, 7.6, 4.2, 1.5])
        self.Hp = Lut([-40, 0, 14, 40, 62, 80, 95, 107, 122], [12, 15, 17.8, 15.2, 13.4, 14.6, 14.6, 12.0, 8.0])
    # ---- palm slab
    def palmF(self, p):
        x, y, z = p.unbind(-1)
        v = y + (90 - self.mcpy(x)) * sstep(15, 85, y)
        xl, xr = self.xl(v), self.xr(v); xc = (xl + xr) / 2; hw = (xr - xl) / 2
        zc = self.arch(x) * sstep(0, 75, y) * 0.95 - self.bend(v)
        u = ((x - xc) / hw).abs().clamp(min=1e-5)
        Hd, Hp = self.Hd(v), self.Hp(v)
        # knuckle heads and valleys on the back
        kn = torch.zeros_like(x); val = torch.zeros_like(x); td = torch.zeros_like(x)
        for i, n in enumerate(ORDER):
            b = FINGERS[n]['base']; amp = [3.0, 3.9, 3.2, 2.7][i]
            kn = kn + amp * torch.exp(-0.5 * (((x - b[0]) / 7.2) ** 2 + ((v - 90.5) / 8.0) ** 2))
            # extensor tendon ridge from wrist to knuckle
            t = (y / b[1]).clamp(0, 1); tx = (-1.5 + i * 2.2) * (1 - t) + b[0] * t
            tx = tx + 0
            td = td + [0.9, 1.25, 1.05, 0.8][i] * gauss(x - tx, 2.3) * sstep(8, 40, y) * (1 - sstep(82, 95, v))
            if i < 3:
                b2 = FINGERS[ORDER[i + 1]]['base']; mx = (b[0] + b2[0]) / 2
                val = val + 2.6 * torch.exp(-0.5 * (((x - mx) / 4.6) ** 2 + ((v - 97) / 12.0) ** 2))
                # intermetacarpal hollows
                val = val + 0.9 * gauss(x - (mx * .92), 4.0) * sstep(35, 60, v) * (1 - sstep(80, 95, v))
        Hd = Hd + kn + td - val
        # palm relief: hollow, distal pads, web pads
        hollow = 4.6 * torch.exp(-0.5 * (((x - 1.0) / 13.0) ** 2 + ((v - 54) / 19.0) ** 2))
        pads = torch.zeros_like(x)
        for i in range(3):
            b, b2 = FINGERS[ORDER[i]]['base'], FINGERS[ORDER[i + 1]]['base']; mx = (b[0] + b2[0]) / 2
            pads = pads + 1.1 * torch.exp(-0.5 * (((x - mx) / 6.0) ** 2 + ((v - 100) / 7.0) ** 2))
        Hp = Hp - hollow + pads
        up = z >= zc; H = torch.where(up, Hd, Hp).clamp(min=1.0)
        n = 2.5
        rr = (u ** n + ((z - zc).abs() / H).clamp(min=1e-5) ** n) ** (2 / n)
        over = (v - 101).clamp(min=0); under = (-(y + 20)).clamp(min=0)
        return torch.sqrt(rr + (over / 13.5) ** 2 + (under / 15) ** 2) - 1
    def palm(self, p):
        e = 0.35; F = self.palmF(p); g = []
        for i in range(3):
            q = p.clone(); q[:, i] += e; g.append((self.palmF(q) - F) / e)
        gn = torch.sqrt(sum(x * x for x in g)).clamp(min=1 / 30.)
        return F / gn
    def arm(self, p):
        x, y, z = p.unbind(-1)
        if not hasattr(self, '_aw'):
            ys = [-130, -80, -50, -26, -8, 6, 20]
            self._aw = Lut(ys, [41, 36, 32, 29.6, 28.8, 28.8, 27]); self._ad = Lut(ys, [31, 26, 22.5, 20.2, 18.8, 17.5, 14]); self._ap = Lut(ys, [33, 28, 24, 21.4, 19.6, 18.5, 16])
        w, hd, hp = self._aw(y), self._ad(y), self._ap(y); h = torch.where(z >= 0, hd, hp); n = 2.25
        over = (y - 12).clamp(min=0)
        rho = torch.sqrt(((x.abs() / w).clamp(min=1e-5) ** n + (z.abs() / h).clamp(min=1e-5) ** n) ** (2 / n) + (over / 12) ** 2)
        r = torch.sqrt(x * x + z * z + over ** 2); f = r - r / rho.clamp(min=1e-3)
        f = torch.where(rho < 0.15, -h, f)
        # flexor tendons on the inner wrist, extensor hollow
        for tx, a in ((-7, .9), (0.5, 1.2)):
            f = f - a * gauss(x - tx, 2.2) * (z < 0) * sstep(-90, -30, y) * (1 - sstep(0, 12, y)) * sstep(0, 14, -z)
        return f
    def evaluate(self, p, info=False):
        f = self.arm(p); f = smin(f, self.palm(p), 16.0)
        # ulnar styloid (wrist bone)
        f = smin(f, ellipsoid(p, (19.5, -20, 9.5), (8.5, 13.0, 9.0)), 9)
        # hypothenar eminence
        f = smin(f, ellipsoid(p, (27, 33, -9.5), (12.0, 29, 11.5), axes_from((0.16, 1, 0.02), (0, 0, 1))), 10)
        # thumb with thenar mass, first dorsal interosseous and web
        T = self.d['thumb']; ft, it = T.body(p)
        th = ellipsoid(p, (-24.5, 32, -14.5), (13.5, 29, 13.0), axes_from((-0.42, 1, -0.2), (0.3, 0, 1)))
        ft = smin(ft, th, 12)
        web = ellipsoid(p, (-37, 57, -8.0), (8.0, 25, 6.5), axes_from((-0.12, 1, 0.02), (-0.45, 0, 1)))
        f = smin(f, ellipsoid(p, (-30.5, 62, 0.5), (8.0, 25, 8.5), axes_from((-0.06, 1, 0.0), (-0.3, 0, 1))), 7)
        f = smin(f, web, 12)
        f = smin(f, ft, 13)
        fi = None; infos = {'thumb': (ft, it)}
        for n in ORDER:
            ff, ii = self.d[n].body(p); infos[n] = (ff, ii)
            fi = ff if fi is None else smin(fi, ff, 0.8)
        f = smin(f, fi, 7.0)
        # palmar creases (life, head, heart lines) as shallow folds
        f = f + self.palm_creases(p)[0]
        return (f, infos) if info else f
    CREASES = [  # polyline xy, depth, sigma
        ('life', [(-33, 74), (-20, 71), (-9, 58), (-4, 40), (-6, 22), (-9, 8)], 0.95, 1.5),
        ('head', [(-33, 75), (-18, 70), (0, 61), (18, 51), (30, 42)], 0.75, 1.35),
        ('heart', [(41, 65), (28, 70), (12, 77), (-3, 85), (-11, 95)], 0.85, 1.4),
        ('fate', [(1, 20), (2, 40), (1, 62)], 0.35, 1.2),
        ('wrist1', [(-26, 1), (-10, -2), (8, -2), (26, 1)], 0.7, 1.3),
        ('wrist2', [(-24, -9), (0, -12), (24, -9)], 0.35, 1.2),
    ]
    def palm_creases(self, p, wob=0.0):
        x, y, z = p.unbind(-1); tot = torch.zeros_like(x); dmin = torch.full_like(x, 99.)
        if not hasattr(self, '_cr'):
            self._cr = []
            for _, pts, dep, sg in self.CREASES:
                pts = np.array(pts, float); t = np.linspace(0, 1, len(pts)); tt = np.linspace(0, 1, 24)
                q = np.stack([PchipInterpolator(t, pts[:, i])(tt) for i in range(2)], 1)
                self._cr.append((torch.tensor(q, dtype=F32, device=DEV), dep, sg))
        pal = sstep(2, 9, -z + 0)
        q = torch.stack([x, y], -1) + wob
        for C, dep, sg in self._cr:
            A, B = C[:-1], C[1:]; AB = B - A
            t = (((q[:, None] - A) * AB).sum(-1) / (AB * AB).sum(-1)).clamp(0, 1)
            d = (q[:, None] - A - AB * t[..., None]).norm(dim=-1); dm, i = d.min(1)
            sp = (i + t.gather(1, i[:, None])[:, 0]) / len(A)
            env = sstep(0, .12, sp) * (1 - sstep(.86, 1, sp))
            tot = tot + dep * gauss(dm, sg) * env * pal; dmin = torch.minimum(dmin, dm + (1 - env * pal) * 20)
        return tot, dmin

def grid(hand, lo=(-90, -60, -60), hi=(62, 206, 36), h=0.6, chunk=120000, c=6):
    """narrow-band sampling: a coarse grid finds the cells near the surface"""
    lo = np.array(lo, float); hi = np.array(hi, float); nc = np.ceil((hi - lo) / (h * c)).astype(int); H = h * c
    def ev(P):
        with torch.no_grad():
            return np.concatenate([hand.evaluate(torch.tensor(q, dtype=F32, device=DEV)).cpu().numpy() for q in np.array_split(P, max(1, len(P) // chunk))])
    ijk = np.stack(np.meshgrid(*[np.arange(k) for k in nc], indexing='ij'), -1).reshape(-1, 3)
    fc = ev(lo + (ijk + 0.5) * H); near = np.abs(fc) < H * 1.35
    g = np.repeat(np.repeat(np.repeat(np.sign(fc).reshape(nc) * 4.0, c, 0), c, 1), c, 2).astype(np.float32)
    off = np.stack(np.meshgrid(*[np.arange(c)] * 3, indexing='ij'), -1).reshape(-1, 3)
    I = (ijk[near][:, None] * c + off[None]).reshape(-1, 3)
    P = lo + I * h; val = ev(P)
    # local relaxation of the back-of-finger-root region (removes the slab/finger seam)
    from scipy.ndimage import gaussian_filter
    g[I[:, 0], I[:, 1], I[:, 2]] = val
    g = np.clip(g, -4, 4)
    sm = gaussian_filter(g, 3.0 / h)
    vv = P[:, 1] + (90 - hand.mcpy(torch.tensor(P[:, 0], dtype=F32)).cpu().numpy())
    zc = hand.arch(torch.tensor(P[:, 0], dtype=F32)).cpu().numpy() - np.clip(vv - 88, 0, 60) * 0.42
    m = np.exp(-0.5 * ((vv - 112) / 6.5) ** 2) * np.clip((P[:, 2] - zc - 1.5) / 4, 0, 1)
    g[I[:, 0], I[:, 1], I[:, 2]] = g[I[:, 0], I[:, 1], I[:, 2]] * (1 - m) + sm[I[:, 0], I[:, 1], I[:, 2]] * m
    return g, lo, h

if __name__ == '__main__':
    import sys, time
    h = float(sys.argv[2]) if len(sys.argv) > 2 else 0.8
    t = time.time(); H = Hand(); g, lo, h = grid(H, h=h)
    np.savez(sys.argv[1], g=np.clip(g, -4, 4), lo=lo, h=h); print(g.shape, time.time() - t)
