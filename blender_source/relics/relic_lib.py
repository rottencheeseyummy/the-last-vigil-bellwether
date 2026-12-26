"""Small procedural modelling kit for the hero relics (Blender 5.3, metres, Z up, front = -Y).
Everything is accumulated in Geo objects: vertices, faces, material slot, per-corner UV (1 UV = 2 m)."""
import bpy, math, random, numpy as np
from mathutils import Vector, Matrix, geometry
from mathutils.bvhtree import BVHTree
TAU = math.tau
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)
def rotm(axis, deg):
    a = unit(axis); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); M = np.eye(4); M[:3, :3] = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K; return M
def trans(x, y, z): M = np.eye(4); M[:3, 3] = (x, y, z); return M
def scalem(x, y=None, z=None): return np.diag([x, x if y is None else y, x if z is None else z, 1.0])

class Geo:
    def __init__(self): self.V = []; self.F = []; self.M = []; self.U = []
    def add(self, V, F, mat, U=None, M=None):
        """U: per-face list of corner uvs in metres, or None for box projection"""
        V = np.asarray(V, float)
        if M is not None: V = V @ M[:3, :3].T + M[:3, 3]
        flip = M is not None and np.linalg.det(M[:3, :3]) < 0
        b = len(self.V); self.V.extend(V.tolist())
        for i, f in enumerate(F):
            u = None if U is None else U[i]
            if u is None:
                p = V[list(f)]; n = np.zeros(3)
                for k in range(len(f)): n += np.cross(p[k], p[(k + 1) % len(f)])
                ax = int(np.argmax(np.abs(n))); o = [(1, 2), (0, 2), (0, 1)][ax]; u = p[:, o]
            f = [b + q for q in f]; u = [tuple(np.asarray(q, float) * .5) for q in u]
            if flip: f = f[::-1]; u = u[::-1]
            self.F.append(f); self.M.append(mat); self.U.append(u)
        return self
    def merge(self, g, M=None):
        b = len(self.V); V = np.asarray(g.V, float)
        if M is not None: V = V @ M[:3, :3].T + M[:3, 3]
        self.V.extend(V.tolist()); fl = M is not None and np.linalg.det(M[:3, :3]) < 0
        for f, m, u in zip(g.F, g.M, g.U): self.F.append([b + q for q in f][::-1 if fl else 1]); self.M.append(m); self.U.append(u[::-1 if fl else 1])
        return self
    def tris(self): return sum(len(f) - 2 for f in self.F)

# ------------------------------------------------------------------ primitives
def grid_faces(nu, nv, cu=False, cv=False):
    F = []
    for j in range(nv if cv else nv - 1):
        for i in range(nu if cu else nu - 1):
            a = j * nu + i; b = j * nu + (i + 1) % nu; c = ((j + 1) % nv) * nu + (i + 1) % nu; d = ((j + 1) % nv) * nu + i; F.append((a, b, c, d))
    return F
def lathe(g, prof, mat, seg=48, M=None, mats=None, ang=TAU, rfun=None):
    """prof: list of (r, z) from top to bottom on the OUTSIDE (normals point outwards when going down)."""
    P = np.array([p[:2] for p in prof], float); n = len(P); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; rr = max(P[:, 0].max(), 1e-4)
    V = []; full = abs(ang - TAU) < 1e-6; ns = seg if full else seg + 1
    for (r, z) in P:
        for i in range(ns):
            t = ang * i / seg; q = r * (rfun(t, z) if rfun else 1); V.append((q * math.cos(t), q * math.sin(t), z))
    F, U, MM = [], [], []
    for j in range(n - 1):
        for i in range(seg):
            i2 = (i + 1) % ns; a, b, c, d = j * ns + i, j * ns + i2, (j + 1) * ns + i2, (j + 1) * ns + i
            ua, ub = ang * i / seg * rr, ang * (i + 1) / seg * rr; f = [d, c, b, a]; u = [(ua, L[j + 1]), (ub, L[j + 1]), (ub, L[j]), (ua, L[j])]
            if P[j, 0] < 1e-7: f, u = [d, c, a], [u[0], u[1], ((ua + ub) / 2, L[j])]
            elif P[j + 1, 0] < 1e-7: f, u = [d, b, a], [((ua + ub) / 2, L[j + 1]), u[2], u[3]]
            F.append(f); U.append(u); MM.append(mats[j] if mats else mat)
    for m in set(MM):
        k = [i for i, x in enumerate(MM) if x == m]
        if m is not None: _sub(g, V, [F[i] for i in k], m, [U[i] for i in k], M)
    return g
def _sub(g, V, F, m, U, M):
    used = sorted({i for f in F for i in f}); mp = {v: i for i, v in enumerate(used)}; g.add([V[i] for i in used], [[mp[i] for i in f] for f in F], m, U, M)
def smooth_profile(pts, n=8):
    """Catmull-Rom through (r,z) points; points given as (r,z,'c') are corners"""
    segs = []; cur = []
    for p in pts:
        cur.append(p[:2])
        if len(p) > 2 and len(cur) > 1: segs.append(cur); cur = [p[:2]]
    if len(cur) > 1: segs.append(cur)
    out = []
    for s in segs:
        s = np.array(s, float); q = catmull(s, n); out += q[(1 if out else 0):].tolist()
    return out
def catmull(P, n=8, closed=False):
    P = np.asarray(P, float); N = len(P); out = []
    if N == 2 and not closed: return P
    for i in range(N if closed else N - 1):
        p1, p2 = P[i], P[(i + 1) % N]; p0 = P[(i - 1) % N] if closed or i > 0 else 2 * p1 - p2; p3 = P[(i + 2) % N] if closed or i < N - 2 else 2 * p2 - p1
        for k in range(n):
            t = k / n; out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed: out.append(P[-1])
    return np.array(out)
def frames(P, closed, up=None):
    P = np.asarray(P, float); n = len(P); T = np.array([unit(P[(i + 1) % n] - P[i - 1]) if closed or 0 < i < n - 1 else unit(P[1] - P[0]) if i == 0 else unit(P[-1] - P[-2]) for i in range(n)])
    r = np.array(up if up is not None else ((0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0)), float); A = []
    for i in range(n): r = unit(r - T[i] * np.dot(r, T[i])); A.append(r)
    A = np.array(A); B = np.cross(T, A)
    if closed:   # distribute the twist
        r2 = unit(A[-1] - T[0] * np.dot(A[-1], T[0])); tw = math.atan2(np.dot(np.cross(r2, A[0]), T[0]), np.dot(r2, A[0]))
        for i in range(n): a = tw * i / n; A[i], B[i] = A[i] * math.cos(a) + B[i] * math.sin(a), B[i] * math.cos(a) - A[i] * math.sin(a)
    return T, A, B
def sweep(g, path, prof, mat, closed=False, prof_closed=True, scale=None, up=None, caps=True, M=None):
    """sweep a 2D profile (a: along 'up' normal, b: binormal) along a path"""
    P = np.asarray(path, float); prof = np.asarray(prof, float); T, A, B = frames(P, closed, up); n, k = len(P), len(prof); V = []
    for i in range(n):
        s = 1 if scale is None else scale[i]; q = prof * s; V += (P[i] + A[i] * q[:, :1] + B[i] * q[:, 1:2]).tolist()
    Lp = np.r_[0, np.cumsum(np.linalg.norm(np.roll(prof, -1, 0) - prof, axis=1))]; Ls = np.r_[0, np.cumsum(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))]
    F, U = [], []
    for i in range(n if closed else n - 1):
        for j in range(k if prof_closed else k - 1):
            j2 = (j + 1) % k; i2 = (i + 1) % n; F.append((i * k + j, i2 * k + j, i2 * k + j2, i * k + j2)[::-1]); U.append([(Lp[j], Ls[i]), (Lp[j], Ls[i + 1]), (Lp[j + 1], Ls[i + 1]), (Lp[j + 1], Ls[i])][::-1])
    if not closed and caps and prof_closed: F += [tuple(range(k))[::-1], tuple(range((n - 1) * k, n * k))]; U += [None, None]
    g.add(V, F, mat, U, M); return g
def circ(r, n=10, ry=None): return [(r * math.cos(TAU * i / n), (ry or r) * math.sin(TAU * i / n)) for i in range(n)]
def tube(g, path, r, mat, seg=10, closed=False, scale=None, M=None, ry=None, up=None): return sweep(g, path, circ(r, seg, ry), mat, closed, scale=scale, M=M, up=up)
def torus(g, R, r, mat, seg=40, rs=10, M=None, Ry=None): return tube(g, [(R * math.cos(TAU * i / seg), (Ry or R) * math.sin(TAU * i / seg), 0) for i in range(seg)], r, mat, rs, True, M=M, up=(0, 0, 1))
def sphere(g, r, mat, seg=20, rings=12, M=None, sz=1): return lathe(g, [(r * math.sin(math.pi * i / rings), sz * r * math.cos(math.pi * i / rings)) for i in range(rings + 1)], mat, seg, M)
def box(g, c, s, mat, bev=.001, M=None, seg=1):
    """bevelled box: centre, full size"""
    h = np.array(s, float) / 2; b = min(bev, h.min() * .98); V = []; idx = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                S = np.array([sx, sy, sz])
                for ax in range(3): v = S * (h - b); v[ax] = S[ax] * h[ax]; idx[(sx, sy, sz, ax)] = len(V); V.append(v + np.asarray(c, float))
    F = []
    for ax in range(3):
        o = [i for i in range(3) if i != ax]
        for s0 in (-1, 1):
            q = []
            for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k = [0, 0, 0]; k[ax] = s0; k[o[0]] = a; k[o[1]] = b_; q.append(idx[(*k, ax)])
            F.append(q)
    for ax in range(3):
        o = [i for i in range(3) if i != ax]
        for a in (-1, 1):
            for b_ in (-1, 1):
                k1 = [0] * 3; k1[ax] = -1; k1[o[0]] = a; k1[o[1]] = b_; k2 = list(k1); k2[ax] = 1; F.append([idx[(*k1, o[0])], idx[(*k2, o[0])], idx[(*k2, o[1])], idx[(*k1, o[1])]])
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1): F.append([idx[(sx, sy, sz, i)] for i in range(3)])
    V = np.array(V); cc = np.asarray(c, float); F2 = []
    for f in F:
        p = V[f]; nrm = np.cross(p[1] - p[0], p[2] - p[0]); F2.append(f if np.dot(nrm, p.mean(0) - cc) > 0 else f[::-1])
    g.add(V, F2, mat, None, M); return g
def link(g, L, W, r, mat, M=None, seg=7, rs=5):
    """stadium chain link: length along Z, width along X"""
    a = L / 2 - W / 2; p = []
    for i in range(seg): t = math.pi * i / (seg - 1); p.append((W / 2 * math.cos(t), 0, a + W / 2 * math.sin(t)))
    for i in range(seg): t = math.pi + math.pi * i / (seg - 1); p.append((W / 2 * math.cos(t), 0, -a + W / 2 * math.sin(t)))
    return tube(g, p, r, mat, rs, True, M=M, up=(0, 1, 0))
def chain(g, A, B, L, W, r, mat, sag=0, phase=0, seg=5, rs=5):
    """real interlocked links from A to B"""
    A, B = np.asarray(A, float), np.asarray(B, float); D = np.linalg.norm(B - A); pitch = L - 2 * r * 1.15 - 0 * W; n = max(2, round(D / pitch)); pitch = D / n; pts = []
    for i in range(n + 1): t = i / n; q = A * (1 - t) + B * t; q = q + np.array([0, 0, -sag * 4 * t * (1 - t)]); pts.append(q)
    for i in range(n):
        d = unit(pts[i + 1] - pts[i]); x = unit(np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0))); y = np.cross(d, x); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, d, (pts[i] + pts[i + 1]) / 2
        link(g, pitch + 2 * r * 1.6, W, r, mat, M @ rotm((0, 0, 1), 90 * ((i + phase) % 2) + 12), seg, rs)
    return n
# ------------------------------------------------------------------ surface ornament
def strokes(g, paths, mp, mat, w=.0012, h=.0004, lift=0, taper=True, flat=False, cap=True):
    """raised (or flat inlay) strokes. paths: 2D polylines, mp(x, y, height)->3D"""
    for P in paths:
        cl = False
        if isinstance(P, tuple) and P[0] == 'closed': cl = True; P = P[1]
        P = np.asarray(P, float); n = len(P)
        if n < 2: continue
        T = np.array([unit(np.r_[(P[(i + 1) % n] - P[i - 1]) if cl or 0 < i < n - 1 else (P[1] - P[0]) if i == 0 else (P[-1] - P[-2]), 0])[:2] for i in range(n)]); Nn = np.c_[-T[:, 1], T[:, 0]]; V = []; prof = [(-.5, 0), (.5, 0)] if flat else [(-.5, 0), (-.28, 1), (.28, 1), (.5, 0)]; k = len(prof)
        for i in range(n):
            ww = w(i / (n - 1)) if callable(w) else w * (1 if cl or not taper else min(1, .35 + 2.6 * min(i, n - 1 - i) / max(n - 1, 1) * 1.0))
            for a, b in prof: q = P[i] + Nn[i] * a * ww; V.append(mp(q[0], q[1], lift + b * h))
        F = []
        for i in range(n if cl else n - 1):
            for j in range(k - 1): F.append((i * k + j, i * k + j + 1, ((i + 1) % n) * k + j + 1, ((i + 1) % n) * k + j)[::-1])
        if not cl and not flat and cap: F += [(0, 1, 2, 3)[::-1], tuple((n - 1) * k + q for q in (0, 1, 2, 3))]
        # orientation: outward along +height
        p = np.array([V[i] for i in F[0 if flat else 1]]); nn = np.cross(p[1] - p[0], p[2] - p[0]); c0 = P[0]; up = np.asarray(mp(c0[0], c0[1], .001)) - np.asarray(mp(c0[0], c0[1], 0))
        if np.dot(nn, up) < 0: F = [f[::-1] for f in F]
        g.add(V, F, mat)
    return g
def fillpoly(g, poly, mp, mat, h=.0004, lift=0, bev=.3):
    """raised pad: polygon outline with chamfered border"""
    P = np.asarray(poly, float); c = P.mean(0); n = len(P); V = [mp(*p, lift) for p in P] + [mp(*(c + (p - c) * (1 - bev)), lift + h) for p in P] + [mp(*c, lift + h * 1.25)]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
    p = np.array([V[i] for i in F[n]]); nn = np.cross(p[1] - p[0], p[2] - p[0]); up = np.asarray(mp(*c, .001)) - np.asarray(mp(*c, 0))
    if np.dot(nn, up) < 0: F = [f[::-1] for f in F]
    g.add(V, F, mat); return g
class Surf:
    """arc-length parameterised surface of revolution: x = metres around at reference radius, y = metres along profile"""
    def __init__(self, prof, rref=None):
        self.P = np.array([p[:2] for p in prof], float); self.L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.P, axis=0), axis=1))]; self.rref = rref
    def at(self, y): return np.interp(y, self.L, self.P[:, 0]), np.interp(y, self.L, self.P[:, 1])
    def yz(self, z): return float(np.interp(-z, -self.P[:, 1], self.L))
    def __call__(self, x, y, h=0):
        r, z = self.at(y); e = 2e-4; r1, z1 = self.at(y - e); r2, z2 = self.at(y + e); d = unit((r2 - r1, z2 - z1)); nr, nz = -d[1], d[0]; t = x / (self.rref or r); R = r + nr * h
        return (R * math.cos(t), R * math.sin(t), z + nz * h)
# own single-stroke roman capitals on a 1-high box (serif ticks added), y up
_A = lambda cx, cy, rx, ry, a0, a1, n=9: [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]
GLYPH = {
 'A': (.72, [[(0, 0), (.36, 1)], [(.36, 1), (.72, 0)], [(.13, .36), (.59, .36)]]), 'B': (.58, [[(.1, 0), (.1, 1)], [(.1, 1)] + _A(.28, .77, .24, .23, 90, -90) + [(.1, .54)], [(.1, .54)] + _A(.28, .27, .3, .27, 90, -90) + [(.1, 0)]]),
 'C': (.68, [_A(.40, .5, .36, .5, 50, 310, 15)]), 'D': (.70, [[(.1, 0), (.1, 1)], [(.1, 1)] + _A(.26, .5, .42, .5, 90, -90, 13) + [(.1, 0)]]), 'E': (.54, [[(.1, 0), (.1, 1)], [(.1, 1), (.5, 1)], [(.1, .52), (.42, .52)], [(.1, 0), (.52, 0)]]),
 'F': (.52, [[(.1, 0), (.1, 1)], [(.1, 1), (.5, 1)], [(.1, .52), (.42, .52)]]), 'G': (.72, [_A(.40, .5, .36, .5, 50, 340, 15), [(.44, .42), (.74, .42), (.74, .08)]]), 'H': (.70, [[(.1, 0), (.1, 1)], [(.6, 0), (.6, 1)], [(.1, .52), (.6, .52)]]),
 'I': (.22, [[(.11, 0), (.11, 1)]]), 'J': (.40, [[(.3, 1), (.3, .2)] + _A(.15, .2, .15, .2, 0, -150, 7)]), 'K': (.64, [[(.1, 0), (.1, 1)], [(.6, 1), (.1, .45)], [(.24, .6), (.64, 0)]]), 'L': (.52, [[(.1, 1), (.1, 0)], [(.1, 0), (.52, 0)]]),
 'M': (.84, [[(.08, 0), (.14, 1)], [(.14, 1), (.42, .12)], [(.42, .12), (.70, 1)], [(.70, 1), (.78, 0)]]), 'N': (.72, [[(.1, 0), (.1, 1)], [(.1, 1), (.62, 0)], [(.62, 0), (.62, 1)]]), 'O': (.76, [('closed', _A(.38, .5, .35, .5, 0, 340, 18))]),
 'P': (.54, [[(.1, 0), (.1, 1)], [(.1, 1)] + _A(.26, .74, .27, .26, 90, -90) + [(.1, .48)]]), 'Q': (.76, [('closed', _A(.38, .5, .35, .5, 0, 340, 18)), [(.4, .15), (.72, -.14)]]), 'R': (.62, [[(.1, 0), (.1, 1)], [(.1, 1)] + _A(.26, .75, .27, .25, 90, -90) + [(.1, .5)], [(.28, .5), (.62, 0)]]),
 'S': (.52, [_A(.27, .75, .21, .25, 35, 270, 10) + _A(.27, .25, .23, .25, 90, -145, 10)]), 'T': (.62, [[(.31, 0), (.31, 1)], [(.02, 1), (.60, 1)]]), 'U': (.70, [[(.1, 1), (.1, .3)] + _A(.35, .3, .25, .3, 180, 360, 9) + [(.6, 1)]]), 'V': (.68, [[(0, 1), (.34, 0)], [(.34, 0), (.68, 1)]]),
 'W': (.98, [[(0, 1), (.26, 0)], [(.26, 0), (.49, .9)], [(.49, .9), (.72, 0)], [(.72, 0), (.98, 1)]]), 'X': (.66, [[(.02, 1), (.64, 0)], [(.64, 1), (.02, 0)]]), 'Y': (.64, [[(0, 1), (.32, .5)], [(.64, 1), (.32, .5)], [(.32, .5), (.32, 0)]]), 'Z': (.60, [[(.04, 1), (.56, 1)], [(.56, 1), (.02, 0)], [(.02, 0), (.58, 0)]]),
 '1': (.30, [[(.04, .82), (.17, 1), (.17, 0)]]), '9': (.54, [('closed', _A(.27, .72, .23, .28, 0, 340, 14)), [(.5, .72), (.46, .3), (.2, 0)]]), '8': (.54, [('closed', _A(.27, .76, .19, .24, 0, 340, 12)), ('closed', _A(.27, .26, .24, .26, 0, 340, 12))]), '0': (.56, [('closed', _A(.28, .5, .25, .5, 0, 340, 16))]),
 '7': (.5, [[(.02, 1), (.48, 1), (.16, 0)]]), ' ': (.34, []), '.': (.3, [('closed', _A(.15, .5, .07, .07, 0, 300, 6))]), '-': (.4, [[(.05, .5), (.35, .5)]]), '&': (.7, [[(.68, 0), (.2, .72)] + _A(.32, .8, .14, .2, 200, -20, 8) + [(.1, .3)] + _A(.28, .2, .22, .2, 160, 330, 8) + [(.62, .5)]])}
def text(s, size, x=0, y=0, track=.16, align='c', serif=.10):
    """polylines for a line of capitals; origin at baseline"""
    out = []; cx = 0
    for ch in s.upper():
        w, st = GLYPH.get(ch, GLYPH[' '])
        for p in st:
            cl = isinstance(p, tuple); q = [(cx + a, b) for a, b in (p[1] if cl else p)]; out.append(('closed', q) if cl else q)
            if not cl and serif and ch.isalpha():
                for e in (q[0], q[-1]):
                    if (abs(e[1]) < .02 or abs(e[1] - 1) < .02) and len(p) == 2 and abs(p[0][1] - p[1][1]) > .5: out.append([(e[0] - serif, e[1]), (e[0] + serif, e[1])])
        cx += w + track
    W = (cx - track) * size; ox = x - (W / 2 if align == 'c' else 0)
    f = lambda q: [(ox + a * size, y + b * size) for a, b in q]
    return [('closed', f(p[1])) if isinstance(p, tuple) else f(p) for p in out], W
# ------------------------------------------------------------------ the family sigil: a bell under an unfinished circle
def sigil(size):
    """2D strokes, centre (0,0), circle radius = size/2; returns [(path, width factor)]"""
    r = size / 2; k = r; S = []
    S.append(([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in np.linspace(-62, 248, 64)], 1.25))            # the circle never closes at the foot
    S.append(([(.84 * r * math.cos(math.radians(a)), .84 * r * math.sin(math.radians(a))) for a in np.linspace(-46, 232, 52)], .5))
    bell = [(-.46, -.32), (-.40, -.24), (-.33, -.10), (-.29, .10), (-.25, .26), (-.16, .37), (0, .42)]; L = catmull(bell, 6); R_ = [(-a, b) for a, b in L[::-1]]
    S.append(([(a * k, b * k) for a, b in list(map(tuple, L)) + R_[1:]], 1.15)); S.append(([(-.50 * k, -.335 * k), (0, -.375 * k), (.50 * k, -.335 * k)], 1.1)); S.append(([(-.375 * k, -.19 * k), (0, -.225 * k), (.375 * k, -.19 * k)], .5)); S.append(([(-.27 * k, .17 * k), (0, .145 * k), (.27 * k, .17 * k)], .5))
    S.append((('closed', [(.085 * k * math.cos(t), .52 * k + .085 * k * math.sin(t)) for t in np.linspace(0, TAU, 14)[:-1]]), .7))                                # crown loop
    S.append(([(0, -.37 * k), (0, -.60 * k)], .8)); S.append((('closed', [(.062 * k * math.cos(t), -.67 * k + .062 * k * math.sin(t)) for t in np.linspace(0, TAU, 12)[:-1]]), 1.1))   # clapper hangs into the gap
    for i in range(7):                                                                                              # seven nights: seven ticks, the last one missing its partner
        a = math.radians(210 - 40 * i); S.append(([(.90 * r * math.cos(a), .90 * r * math.sin(a)), (.78 * r * math.cos(a), .78 * r * math.sin(a))], .6))
    return S
# ------------------------------------------------------------------ pierced shell
def pierced(g, surf, a0, a1, y0, y1, holes, mat, thick, mat_in=None, res=.004, rref=None):
    """sheet x in [a0,a1] (metres at rref), y along the profile, with polygonal holes, real thickness"""
    pts = []; edges = []; faces_in = []
    def loop(P):
        b = len(pts); pts.extend([Vector(p) for p in P]); edges.extend([(b + i, b + (i + 1) % len(P)) for i in range(len(P))]); return list(range(b, b + len(P)))
    nx = max(2, round((a1 - a0) / res)); ny = max(2, round((y1 - y0) / res)); X = np.linspace(a0, a1, nx + 1); Y = np.linspace(y0, y1, ny + 1)
    outer = [(x, y0) for x in X[:-1]] + [(a1, y) for y in Y[:-1]] + [(x, y1) for x in X[::-1][:-1]] + [(a0, y) for y in Y[::-1][:-1]]; lo = loop(outer); H = [loop(h) for h in holes]
    def inside(p, poly):
        c = False; n = len(poly)
        for i in range(n):
            (x1, y1_), (x2, y2) = poly[i], poly[(i + 1) % n]
            if (y1_ > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1_) / (y2 - y1_) + x1: c = not c
        return c
    def near(p, poly, d): return min((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for q in poly) < d * d
    for x in X[1:-1]:
        for y in Y[1:-1]:
            if not any(inside((x, y), h) or near((x, y), h, res * .45) for h in holes): pts.append(Vector((x, y)))
    v, e, f, ov, oe, of = geometry.delaunay_2d_cdt(pts, edges, [], 0, 1e-7)
    F = []
    for t in f:
        c = sum((v[i] for i in t), Vector((0, 0))) / len(t)
        if not any(inside(c, h) for h in holes): F.append(tuple(t))
    P = [tuple(p) for p in v]; out = [surf(x, y, 0) for x, y in P]; inn = [surf(x, y, -thick) for x, y in P]
    p = np.array([out[i] for i in F[0]]); nn = np.cross(p[1] - p[0], p[2] - p[0]); c = P[F[0][0]]; up = np.array(surf(*c, .001)) - np.array(surf(*c, 0)); F = [f if np.dot(nn, up) > 0 else f[::-1] for f in F]
    U = [[P[i] for i in f] for f in F]; g.add(out, F, mat, U); g.add(inn, [f[::-1] for f in F], mat_in or mat, [u[::-1] for u in U])
    for h in holes:                                    # walls
        n = len(h); W = []
        for x, y in h: W += [surf(x, y, 0), surf(x, y, -thick)]
        fs = [(2 * i, 2 * ((i + 1) % n), 2 * ((i + 1) % n) + 1, 2 * i + 1) for i in range(n)]; c = np.mean([surf(x, y, -thick / 2) for x, y in h], 0); q = np.array([W[i] for i in fs[0]]); nn = np.cross(q[1] - q[0], q[2] - q[0])
        if np.dot(nn, c - q.mean(0)) < 0: fs = [f[::-1] for f in fs]
        g.add(W, fs, mat)
    return g
# ------------------------------------------------------------------ objects, vertex colour, export, preview
COL = {'brass_aged': (.42, .29, .11, .34, 1), 'wood_oak': (.17, .085, .04, .5, 0), 'wood_panel': (.10, .045, .022, .42, 0), 'iron_black': (.028, .028, .03, .42, .85), 'iron_rust': (.16, .07, .035, .8, .4), 'gold_leaf': (.75, .52, .18, .28, 1), 'glass_clear': (.85, .9, .88, .05, 0), 'velvet_black': (.012, .011, .013, .95, 0), 'leather_old': (.085, .04, .022, .55, 0),
       'paper_old': (.56, .45, .29, .85, 0), 'book_cloth': (.10, .06, .05, .9, 0), 'wax': (.018, .015, .016, .3, 0), 'metal_painted': (.12, .16, .13, .45, .1), 'rope': (.36, .26, .15, .95, 0), 'engraving_dark': (.012, .009, .007, .8, 0), 'ceramic': (.75, .74, .7, .15, 0), 'flame': (1, .45, .1, .5, 0), 'bulb_warm': (1, .75, .4, .3, 0), 'marble_white': (.7, .7, .7, .3, 0)}
def material(n):
    m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; c = COL[n]; b.inputs['Base Color'].default_value = (*c[:3], 1); b.inputs['Roughness'].default_value = c[3]; b.inputs['Metallic'].default_value = c[4]
    if n in ('flame', 'bulb_warm'): b.inputs['Emission Color'].default_value = (*c[:3], 1); b.inputs['Emission Strength'].default_value = 6
    m.use_backface_culling = False; return m
def make(name, g, loc=(0, 0, 0), parent=None, angle=38, uv01=None):
    """build the Blender object; geometry is given in model space, `loc` becomes the origin/pivot"""
    me = bpy.data.meshes.new(name); V = np.array(g.V) - np.asarray(loc); me.from_pydata(V.tolist(), [], g.F); names = sorted(set(g.M))
    for n in names: me.materials.append(material(n))
    me.polygons.foreach_set('material_index', [names.index(m) for m in g.M]); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.array([q for f in g.U for q in f], float).ravel()); me.update()
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle)); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if parent: o.parent = parent; o.location = np.asarray(loc) - np.asarray(parent.get('org', (0, 0, 0)))
    else: o.location = loc
    o['org'] = tuple(float(x) for x in loc); return o
def empty(name, loc, parent=None, rot=None):
    o = bpy.data.objects.new(name, None); o.empty_display_size = .02; bpy.context.collection.objects.link(o)
    if parent: o.parent = parent
    o.location = np.asarray(loc) - (np.asarray(parent.get('org', (0, 0, 0))) if parent else 0)
    if rot: o.rotation_euler = rot
    return o
def paint(objs, wet=0, dirt=1.0, wear=1.0, rays=20, dist=.03, seed=1):
    """COLOR_0: R cavity dirt, G wetness, B edge wear"""
    rnd = random.Random(seed); D = []
    for i in range(rays): z = 1 - (i + .5) / rays * .95; r = math.sqrt(1 - z * z); t = i * 2.39996; D.append(Vector((r * math.cos(t), r * math.sin(t), z)))
    AV, AF = [], []
    for o in objs:
        b = len(AV); AV += [o.matrix_world @ v.co for v in o.data.vertices]; AF += [[b + i for i in p.vertices] for p in o.data.polygons]
    bvh = BVHTree.FromPolygons(AV, AF)
    from mathutils import noise
    for o in objs:
        me = o.data; n = len(me.vertices); nrm = [v.normal.copy() for v in me.vertices]; conv = np.zeros(n); cnt = np.zeros(n)
        for e in me.edges:
            a, b = e.vertices; d = (me.vertices[b].co - me.vertices[a].co)
            if d.length < 1e-9: continue
            k = (nrm[b] - nrm[a]).dot(d.normalized()) ; conv[a] += k; conv[b] += k; cnt[a] += 1; cnt[b] += 1
        conv /= np.maximum(cnt, 1); col = np.zeros((n, 4)); Mw = o.matrix_world
        for i, v in enumerate(me.vertices):
            p = Mw @ v.co; nn = nrm[i]; q = nn.to_track_quat('Z', 'Y'); hit = 0
            for d in D:
                h = bvh.ray_cast(p + nn * .0003, q @ d, dist)
                if h[0] is not None: hit += 1 - h[3] / dist * .6
            occ = hit / rays; ns = noise.noise(p * 60) * .5 + noise.noise(p * 170) * .35
            col[i] = (min(1, max(0, dirt * (occ * 1.25 - .12 + .25 * ns))), wet, min(1, max(0, wear * (conv[i] * 1.5 + .28 * ns - .08))), 1)
        # one stray ray hit on a coarse grid would read as a triangular blotch: cap each vertex near its neighbours' mean
        ev = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2); sm = np.zeros(n); np.add.at(sm, ev[:, 0], col[ev[:, 1], 0]); np.add.at(sm, ev[:, 1], col[ev[:, 0], 0]); nb = cnt > 0; col[nb, 0] = np.minimum(col[nb, 0], sm[nb] / cnt[nb] + .10)
        ca = me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); lin = col[vi]; ca.data.foreach_set('color', lin.astype(np.float32).ravel()); me.color_attributes.active_color = ca; me.color_attributes.render_color_index = 0
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def finish(name, root, paths, anim=False):
    """save .blend + .glb, print statistics"""
    objs = [o for o in bpy.data.objects if o.type == 'MESH']; t = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs); mats = sorted({m.name for o in objs for m in o.data.materials})
    bb = np.array([list(o.matrix_world @ Vector(c)) for o in objs for c in o.bound_box]); print(f'STAT {name} tris={t} mats={mats} min={bb.min(0).round(3)} max={bb.max(0).round(3)} objs={[o.name for o in bpy.data.objects]}')
    bpy.ops.wm.save_as_mainfile(filepath=f'{paths[0]}/{name}.blend', compress=True); bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=f'{paths[1]}/{name}.glb', export_format='GLB', export_yup=True, export_apply=False, export_texcoords=True, export_normals=True, export_tangents=False, export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=True, export_animations=anim, export_extras=False, use_selection=False, **({'export_animation_mode': 'NLA_TRACKS'} if anim else {}))
