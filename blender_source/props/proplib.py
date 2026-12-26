"""Shared helpers for the prop generators (Blender 5.3).

Space: Blender Z up, prop front = -Y, metres. Every primitive returns a Geo with
per-corner UVs in METRES; finalise() converts them (1 UV = 2 m), except for the
unique (U) slots whose UVs are already 0..1.
V always runs along the grain / the sweep direction.
"""
import bpy, bmesh, math, random, os, sys, json, time
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
from math import pi, sin, cos, sqrt, radians, tau

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'assets', 'models', 'props')
UNIQ = {'photo_old', 'screen_crt', 'flame', 'glass_stained'} | {'painting_%02d' % i for i in range(1, 7)}
SLOTS = set("""marble_dark_floor marble_white stone_wall stone_floor stone_carved concrete_damp slate_ancient timber_rot
wood_oak wood_panel wood_floor plaster_aged wallpaper_damask tile_checker carpet_runner brass_aged iron_black iron_rust
gold_leaf glass_clear glass_frosted glass_stained velvet_black leather_old paper_old book_cloth wax ceramic metal_painted
rope photo_old screen_crt bulb_warm flame engraving_dark""".split()) | {'painting_%02d' % i for i in range(1, 7)}
R = random.Random(7)
SOFT = {'leather_old', 'velvet_black', 'wax', 'carpet_runner', 'marble_white'}  # never auto-sharpened below 100 degrees


# ------------------------------------------------------------------ geometry container
class Geo:
    __slots__ = ('v', 'f', 'uv', 'm', 'e')

    def __init__(s, v=None, f=None, uv=None, m=None, e=None):
        s.v = np.zeros((0, 3)) if v is None else np.asarray(v, float).reshape(-1, 3)
        s.f = f or []
        s.uv = uv or []
        s.m = m or []
        s.e = e or []

    def __iadd__(s, o):
        if o is None: return s
        if isinstance(o, (list, tuple)):
            for x in o: s += x
            return s
        n = len(s.v)
        s.v = np.vstack([s.v, o.v])
        s.f.extend([tuple(i + n for i in f) for f in o.f])
        s.uv.extend(o.uv); s.m.extend(o.m); s.e.extend(o.e)
        return s

    def __add__(s, o):
        g = s.copy(); g += o
        return g

    def copy(s):
        return Geo(s.v.copy(), list(s.f), list(s.uv), list(s.m), list(s.e))

    def xf(s, M):
        M = np.array(M)
        s.v = s.v @ M[:3, :3].T + M[:3, 3]
        if np.linalg.det(M[:3, :3]) < 0: s.flip()
        return s

    def flip(s):
        s.f = [f[::-1] for f in s.f]; s.uv = [u[::-1] for u in s.uv]
        return s

    def mv(s, x=0, y=0, z=0):
        s.v = s.v + np.array([x, y, z], float)
        return s

    def rot(s, ax, deg, about=(0, 0, 0)):
        a = np.array(about, float)
        M = np.array(Matrix.Rotation(radians(deg), 3, ax))
        s.v = (s.v - a) @ M.T + a
        return s

    def sc(s, x=1, y=None, z=None):
        y = x if y is None else y; z = x if z is None else z
        s.v = s.v * np.array([x, y, z], float)
        if x * y * z < 0: s.flip()
        return s

    def mir(s, ax=0, both=False):
        g = s.copy(); k = [1, 1, 1]; k[ax] = -1
        g.sc(*k)
        return s.copy() + g if both else g

    def stand(s):
        """XY-plane relief (z towards the viewer) -> stands upright facing the front (-Y)."""
        return s.rot('X', 90)

    def map(s, fn):
        s.v = np.array([fn(*p) for p in s.v], float).reshape(-1, 3)
        return s

    def mat(s, name):
        s.m = [name] * len(s.f)
        return s

    def bounds(s):
        return s.v.min(0), s.v.max(0)

    def ground(s, z=0.0):
        return s.mv(z=z - s.v[:, 2].min())

    def tris(s):
        return sum(len(f) - 2 for f in s.f)

    def jitter(s, amp, scale=4.0, seed=0):
        off = Vector((seed * 7.3, seed * 3.1, seed * 1.7))
        s.v = np.array([Vector(p) + noise.noise_vector(Vector(p) * scale + off) * amp for p in s.v]).reshape(-1, 3)
        return s

    def box_uv(s, grain=2, off=None):
        """Triplanar projection in metres, V along the grain axis when that lies in the face."""
        off = off or (R.random() * 2, R.random() * 2)
        for k, f in enumerate(s.f):
            p = s.v[list(f)]
            n = np.abs(newell(p))
            a = int(n.argmax())
            ax = [i for i in range(3) if i != a]
            if grain in ax:
                va = grain; ua = ax[0] if ax[1] == grain else ax[1]
            else:
                ua, va = ax
            s.uv[k] = [(q[ua] + off[0], q[va] + off[1]) for q in p]
        return s

    def fit_uv(s, ua=0, va=2, flipu=False):
        """Unique 0..1 UVs from the bounding box."""
        lo, hi = s.bounds(); d = np.maximum(hi - lo, 1e-9)
        s.uv = []
        for f in s.f:
            q = (s.v[list(f)] - lo) / d
            s.uv.append([((1 - a[ua]) if flipu else a[ua], a[va]) for a in q])
        return s

    def normals(s):
        n = np.zeros_like(s.v)
        for f in s.f:
            k = newell(s.v[list(f)])
            for i in f: n[i] += k
        l = np.linalg.norm(n, axis=1, keepdims=True)
        return n / np.maximum(l, 1e-12)


def newell(p):
    q = np.roll(p, -1, 0)
    return np.array([((p[:, 1] - q[:, 1]) * (p[:, 2] + q[:, 2])).sum(),
                     ((p[:, 2] - q[:, 2]) * (p[:, 0] + q[:, 0])).sum(),
                     ((p[:, 0] - q[:, 0]) * (p[:, 1] + q[:, 1])).sum()])


def many(g, places):
    """Copies of g at (x,y,z) or (x,y,z,rotz)."""
    o = Geo()
    for p in places:
        c = g.copy()
        if len(p) > 3: c.rot('Z', p[3])
        o += c.mv(*p[:3])
    return o


def around(g, n, a0=0, ax='Z'):
    o = Geo()
    for i in range(n): o += g.copy().rot(ax, a0 + 360 * i / n)
    return o


# ------------------------------------------------------------------ primitives
def skin(rings, mat, closed=True, caps=(True, True), loop=False, fix=True, uoff=None, umul=1.0):
    """Surface through rings (R,N,3). closed: ring is a closed loop. loop: last ring joins the first."""
    rings = np.asarray(rings, float)
    nr, n = rings.shape[:2]
    g = Geo()
    idx = np.zeros((nr, n), int); vs = []
    for i in range(nr):
        if closed and np.ptp(rings[i], 0).max() < 1e-7:
            idx[i, :] = len(vs); vs.append(rings[i, 0])
        else:
            idx[i] = range(len(vs), len(vs) + n); vs.extend(rings[i])
    g.v = np.array(vs)
    seg = np.linalg.norm(np.roll(rings, -1, 1) - rings, axis=2)
    seg = seg.max(0)
    u = np.concatenate([[0], np.cumsum(seg)]) * umul
    dv = np.linalg.norm(np.diff(rings, axis=0), axis=2).mean(1)
    v = np.concatenate([[0], np.cumsum(dv)])
    uo, vo = uoff or (R.random() * 2, R.random() * 2)
    u += uo; v += vo
    if loop:
        v = np.append(v, v[-1] + np.linalg.norm(rings[0] - rings[-1], axis=1).mean())
    for i in range(nr if loop else nr - 1):
        i2 = (i + 1) % nr
        for j in range(n if closed else n - 1):
            j2 = (j + 1) % n
            q = [(idx[i, j], (u[j], v[i])), (idx[i, j2], (u[j + 1], v[i])),
                 (idx[i2, j2], (u[j + 1], v[i + 1])), (idx[i2, j], (u[j], v[i + 1]))]
            k = [q[a] for a in range(4) if q[a][0] != q[a - 1][0]]
            if len(k) < 3: continue
            g.f.append(tuple(int(a[0]) for a in k)); g.uv.append([a[1] for a in k])
    if closed and not loop:
        for c, i in ((caps[0], 0), (caps[1], nr - 1)):
            if c and idx[i, 0] != idx[i, 1]:
                f = [int(a) for a in idx[i]]
                if i == 0: f = f[::-1]
                p = g.v[f]; k = np.abs(newell(p)); a = int(k.argmax()); ax = [b for b in range(3) if b != a]
                g.f.append(tuple(f)); g.uv.append([(q[ax[0]] + uo, q[ax[1]] + vo) for q in p])
    g.m = [mat] * len(g.f); g.e = [0] * len(g.f)
    if fix and volume(g) < 0: g.flip()
    return g


def volume(g):
    c = g.v.mean(0); t = 0
    for f in g.f:
        p = g.v[list(f)] - c
        for k in range(1, len(f) - 1): t += np.dot(p[0], np.cross(p[k], p[k + 1]))
    return t / 6


def bx(x0, x1, y0, y1, z0, z1, mat, b=0.004, grain=None, uv=True):
    """Chamfered box by extents. Chamfer faces are tagged as edges (wear)."""
    lo = np.array([min(x0, x1), min(y0, y1), min(z0, z1)], float)
    hi = np.array([max(x0, x1), max(y0, y1), max(z0, z1)], float)
    d = hi - lo; b = min(b, d.min() * 0.45)
    if grain is None: grain = int(d.argmax())
    vs = []; ix = {}
    for c in range(8):
        sg = [(c >> k) & 1 for k in range(3)]
        for a in range(3):
            p = [(hi[k] - (b if k != a else 0)) if sg[k] else (lo[k] + (b if k != a else 0)) for k in range(3)]
            ix[(c, a)] = len(vs); vs.append(p)
    g = Geo(vs)
    cen = (lo + hi) / 2

    def face(ids, e):
        p = g.v[ids]
        if np.dot(newell(p), p.mean(0) - cen) < 0: ids = ids[::-1]
        g.f.append(tuple(ids)); g.uv.append(None); g.m.append(mat); g.e.append(e)
    for a in range(3):
        o = [k for k in range(3) if k != a]
        for s in (0, 1):
            cs = [(s << a) | (i << o[0]) | (j << o[1]) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
            face([ix[(c, a)] for c in cs], 0)
        for i in (0, 1):
            for j in (0, 1):
                c0 = (i << o[0]) | (j << o[1]); c1 = c0 | (1 << a)
                face([ix[(c0, o[0])], ix[(c0, o[1])], ix[(c1, o[1])], ix[(c1, o[0])]], 1)
    for c in range(8): face([ix[(c, 0)], ix[(c, 1)], ix[(c, 2)]], 1)
    if uv: g.box_uv(grain)
    return g


def cbx(w, d, h, mat, b=0.004, at=(0, 0, 0), grain=None):
    """Chamfered box, centred in x,y, base at z."""
    x, y, z = at
    return bx(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, mat, b, grain)


def spline(pts, n=6, closed=False):
    """Catmull-Rom (centripetal-ish) through points; n samples per span."""
    P = [np.array(p, float) for p in pts]; m = len(P); out = []
    for i in range(m if closed else m - 1):
        p1, p2 = P[i], P[(i + 1) % m]
        p0 = P[i - 1] if (closed or i > 0) else 2 * p1 - p2
        p3 = P[(i + 2) % m] if (closed or i + 2 < m) else 2 * p2 - p1
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed: out.append(P[-1])
    return np.array(out)


def prof(items, z=0.0, seg=4):
    """Moulding / turning profile DSL -> [(r,z)].
    ('p',r) point; ('l',r1,h) line; ('b',r0,out,h) bead bulging to r0+out; ('c',r1,h) cove to r1;
    ('o',r1,h) ogee to r1; ('v',[(r,h)..]) spline through cumulative points."""
    o = []; r = 0
    for it in items:
        k = it[0]
        if k == 'p': r = it[1]; o.append((r, z))
        elif k == 'l': r = it[1]; z += it[2]; o.append((r, z))
        elif k == 'b':
            r0, out, h = it[1:]
            for i in range(seg * 2 + 1):
                a = pi * i / (seg * 2); o.append((r0 + out * sin(a), z + h * (1 - cos(a)) / 2))
            r = r0; z += h
        elif k == 'c':
            r1, h = it[1:]; dr = r1 - r
            for i in range(1, seg + 1):
                a = pi / 2 * i / seg
                o.append((r + dr * (sin(a) if dr < 0 else 1 - cos(a)), z + h * ((1 - cos(a)) if dr < 0 else sin(a))))
            r = r1; z += h
        elif k == 'o':
            r1, h = it[1:]
            for i in range(1, seg * 2 + 1):
                t = i / (seg * 2); o.append((r + (r1 - r) * (3 * t * t - 2 * t ** 3), z + h * t))
            r = r1; z += h
        elif k == 'v':
            pts = [(r, z)]
            for a, h in it[1]: z += h; pts.append((a, z)); r = a
            o.extend([tuple(p) for p in spline(pts, seg)[1:]])
    q = [o[0]]
    for p in o[1:]:
        if abs(p[0] - q[-1][0]) + abs(p[1] - q[-1][1]) > 1e-6: q.append(p)
    return q


def lathe(pr, mat, seg=20, caps=(True, True), at=(0, 0, 0), rfn=None):
    """Turned solid around Z; rfn(theta, z, r)->r for fluting, dents."""
    th = np.linspace(0, tau, seg, endpoint=False)
    rings = []
    for r, z in pr:
        rr = np.full(seg, max(r, 0.0)) if rfn is None or r <= 0 else np.array([rfn(t, z, r) for t in th])
        rings.append(np.stack([rr * np.cos(th), rr * np.sin(th), np.full(seg, z)], 1))
    return skin(rings, mat, caps=caps).mv(*at)


def sqturn(pr, mat, caps=(True, True), at=(0, 0, 0), asp=1.0, b=0.12):
    """Square-section version of a turning (chamfered corners); r is the half width."""
    rings = []
    for r, z in pr:
        c = r * (1 - b); q = [(r, -c), (r, c), (c, r), (-c, r), (-r, c), (-r, -c), (-c, -r), (c, -r)]
        rings.append([(x, y * asp, z) for x, y in q])
    return skin(rings, mat, caps=caps).mv(*at)


def frames(P, closed=False, up=None):
    P = np.asarray(P, float)
    if closed: T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else: T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    a = np.array(up, float) if up is not None else (np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0]))
    N = np.cross(np.cross(T[0], a), T[0]); N /= np.linalg.norm(N)
    Ns = [N]
    for i in range(1, len(P)):
        N = N - T[i] * np.dot(N, T[i]); N /= max(np.linalg.norm(N), 1e-9); Ns.append(N)
    Ns = np.array(Ns)
    if closed:
        e = Ns[0]; l = Ns[-1] - T[0] * np.dot(Ns[-1], T[0]); l /= np.linalg.norm(l)
        ang = math.atan2(np.dot(np.cross(l, e), T[0]), np.dot(l, e)); m = len(P)
        for i in range(m):
            a_ = ang * i / m; Ns[i] = Ns[i] * cos(a_) + np.cross(T[i], Ns[i]) * sin(a_)
    return T, Ns, np.cross(T, Ns)


def tube(pts, r, mat, seg=8, closed=False, caps=(True, True), smooth=0, sec=None, up=None):
    """Round (or custom section) tube. r: number, list, or fn(t). sec: [(n,b)] unit section."""
    P = spline(pts, smooth, closed) if smooth else np.asarray(pts, float)
    T, N, B = frames(P, closed, up); m = len(P)
    if callable(r): rr = [r(i / (m - 1)) for i in range(m)]
    elif np.ndim(r): rr = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(r)), r)
    else: rr = [r] * m
    if sec is None: sec = [(cos(a), sin(a)) for a in np.linspace(0, tau, seg, endpoint=False)]
    sec = np.array(sec)
    rings = [P[i] + rr[i] * (sec[:, :1] * N[i] + sec[:, 1:] * B[i]) for i in range(m)]
    return skin(rings, mat, loop=closed, caps=caps)


def ball(r, mat, seg=12, at=(0, 0, 0), sz=1.0, rings=None):
    n = rings or max(4, seg // 2)
    return lathe([(r * sin(pi * i / n), -r * sz * cos(pi * i / n)) for i in range(n + 1)], mat, seg, at=at)


def torus(Rr, r, mat, seg=20, s2=8, at=(0, 0, 0)):
    return tube([(Rr * cos(a), Rr * sin(a), 0) for a in np.linspace(0, tau, seg, endpoint=False)], r, mat, s2, closed=True).mv(*at)


def dens(path, step, closed=False):
    P = [np.array(p, float) for p in path]; o = []
    n = len(P)
    for i in range(n if closed else n - 1):
        a, b = P[i], P[(i + 1) % n]; k = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        o += [a + (b - a) * j / k for j in range(k)]
    if not closed: o.append(P[-1])
    return np.array(o)


def sweep(path, pr, mat, closed=True, mod=None, back=0.0, z=0.0):
    """Sweep profile [(offset,z)] along a plan path (XY) with mitred corners.
    Offset is outward (right of travel: CCW path -> outward). Profile is closed along offset=-back.
    mod(s, k, o, z)->(o,z) carves along the length."""
    P = np.asarray(path, float)[:, :2]; n = len(P)
    pr = list(pr)
    q = [(-back, pr[0][1])] + pr + [(-back, pr[-1][1])]
    w = [q[0]]
    for p in q[1:]:
        if abs(p[0] - w[-1][0]) + abs(p[1] - w[-1][1]) > 1e-7: w.append(p)
    d = np.roll(P, -1, 0) - P
    if not closed: d[-1] = d[-2]
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    nr = np.stack([d[:, 1], -d[:, 0]], 1)
    pn = np.roll(nr, 1, 0)
    if not closed: pn[0] = nr[0]
    mt = (nr + pn) / np.maximum(1 + (nr * pn).sum(1), 0.25)[:, None]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    rings = []
    for i in range(n):
        ring = []
        for k, (o, zz) in enumerate(w):
            if mod: o, zz = mod(s[i], k, o, zz)
            ring.append((P[i, 0] + mt[i, 0] * o, P[i, 1] + mt[i, 1] * o, zz + z))
        rings.append(ring)
    return skin(rings, mat, loop=closed)


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rring(w, d, pr, mat, at=(0, 0, 0), back=0.01):
    """Moulding round a w x d rectangle centred on `at`."""
    return sweep(rect(-w / 2, w / 2, -d / 2, d / 2), pr, mat, back=back).mv(*at)


def rloft(w, d, pr, mat, at=(0, 0, 0)):
    """Solid rectangular mass w x d with moulded sides; profile offsets outward."""
    rings = [[(-w / 2 - o, -d / 2 - o, z), (w / 2 + o, -d / 2 - o, z), (w / 2 + o, d / 2 + o, z), (-w / 2 - o, d / 2 + o, z)] for o, z in pr]
    return skin(rings, mat).box_uv(0 if w > d else 1).mv(*at)


def grid(nu, nv, fn, mat, uv=None, flip=False):
    """fn(u,v)->(x,y,z), u,v in 0..1; uv=None measures metres from the surface."""
    V = np.array([[fn(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)], float)
    g = Geo(V.reshape(-1, 3))
    du = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(V, axis=1), axis=2).mean(0))])
    dv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=2).mean(1))])
    o = (R.random(), R.random())
    for j in range(nv):
        for i in range(nu):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            g.f.append(tuple(b * (nu + 1) + a for a, b in q))
            g.uv.append([(a / nu, b / nv) if uv == 'unit' else (du[a] + o[0], dv[b] + o[1]) for a, b in q])
    g.m = [mat] * len(g.f); g.e = [0] * len(g.f)
    return g.flip() if flip else g


def shell(g, t, mat=None):
    """Give an open surface thickness (back side + rim). t along the reversed normal."""
    n = g.normals(); k = len(g.v)
    o = g.copy(); o.v = np.vstack([g.v, g.v - n * t])
    ed = {}
    for a, f in enumerate(g.f):
        o.f.append(tuple(i + k for i in f[::-1])); o.uv.append(g.uv[a][::-1]); o.m.append(mat or g.m[a]); o.e.append(0)
        for i in range(len(f)):
            e = (f[i], f[(i + 1) % len(f)]); ed[e] = (a, i)
    for (a, b), (fi, i) in ed.items():
        if (b, a) not in ed:
            u0 = g.uv[fi][i]; u1 = g.uv[fi][(i + 1) % len(g.f[fi])]
            o.f.append((b, a, a + k, b + k)); o.uv.append([u1, u0, (u0[0] + t, u0[1] + t), (u1[0] + t, u1[1] + t)])
            o.m.append(g.m[fi]); o.e.append(1)
    return o


def from_mesh(me, mat, grain=2):
    g = Geo([tuple(v.co) for v in me.vertices])
    for p in me.polygons:
        g.f.append(tuple(p.vertices)); g.uv.append(None); g.m.append(mat); g.e.append(0)
    return g.box_uv(grain)


def to_mesh(g, name='tmp'):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in g.v], [], g.f); me.update()
    return me


def plate(polys, th, mat, b=0.0, grain=1, res=0):
    """Flat piece from closed 2D outlines (nested outlines become holes), base at z=0, bevelled edges."""
    if len(polys) and np.ndim(polys[0][0]) == 0: polys = [polys]
    cu = bpy.data.curves.new('pl', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = max(th / 2 - b, 1e-5); cu.bevel_depth = b; cu.bevel_resolution = res; cu.offset = -b
    for p in polys:
        q = []
        for a in p:
            if not q or math.hypot(a[0] - q[-1][0], a[1] - q[-1][1]) > 1e-5: q.append(a)
        if math.hypot(q[0][0] - q[-1][0], q[0][1] - q[-1][1]) < 1e-5: q.pop()
        s = cu.splines.new('POLY'); s.points.add(len(q) - 1); s.use_cyclic_u = True
        for i, a in enumerate(q): s.points[i].co = (a[0], a[1], 0, 1)
    ob = bpy.data.objects.new('pl', cu); bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m2 = bpy.data.meshes.new('t'); bm.to_mesh(m2); bm.free()
    g = from_mesh(m2, mat, grain)
    for i, p in enumerate(m2.polygons):
        if 0.05 < abs(p.normal.z) < 0.97: g.e[i] = 1
    ob.evaluated_get(dg).to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); bpy.data.meshes.remove(m2)
    return g.mv(z=th / 2)


def grid_cut(g, step, mat):
    """Slice big flat faces along a world grid (x and z) so vertex-colour grime has somewhere to live."""
    bm = bmesh.new(); me = to_mesh(g); bm.from_mesh(me); lo, hi = g.bounds()
    for a in (0, 2):
        for q in np.arange(math.ceil((lo[a] + .05) / step) * step, hi[a] - .05, step):
            no = [0, 0, 0]; no[a] = 1; co = [0, 0, 0]; co[a] = q
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=.004)
    bm.to_mesh(me); bm.free(); o = from_mesh(me, mat); bpy.data.meshes.remove(me); return o


# ------------------------------------------------------------------ 2D outlines
def circ(r, n=24, c=(0, 0), a0=0, a1=360):
    full = abs(a1 - a0) >= 360
    return [(c[0] + r * cos(radians(a0 + (a1 - a0) * i / (n if full else n - 1))),
             c[1] + r * sin(radians(a0 + (a1 - a0) * i / (n if full else n - 1)))) for i in range(n)]


def foil(k, r, n=8, a0=90, c=(0, 0), d=None):
    """k-foil outline with overall radius r."""
    d = r * (0.55 if k > 3 else 0.5) if d is None else d; p = r - d; o = []
    half = pi / k
    for i in range(k * n):
        a = tau * i / (k * n); ph = (a + half) % (2 * half) - half
        s = p * p - (d * sin(ph)) ** 2
        rr = d * cos(ph) + sqrt(max(s, 0))
        o.append((c[0] + rr * cos(a + radians(a0)), c[1] + rr * sin(a + radians(a0))))
    return o


def lancet(w, h, x=0, y=0, n=7, k=1.0):
    """Pointed arch opening, base centred at (x,y), apex at y+h. k: 1 = equilateral, >1 sharper."""
    hw = w / 2; Rr = w * k; rise = sqrt(Rr * Rr - (Rr - hw) ** 2); sp = max(h - rise, 0.0)
    a1 = math.acos((Rr - hw) / Rr)
    r_ = [(x + hw - Rr + Rr * cos(a1 * i / n), y + sp + Rr * sin(a1 * i / n)) for i in range(n + 1)]
    l_ = [(2 * x - a, b) for a, b in r_[:-1]][::-1]
    return [(x - hw, y), (x + hw, y)] + r_ + l_


def cusped(w, h, x=0, y=0, n=5):
    """Trefoil-headed lancet."""
    hw = w / 2; sp = h - w * 0.92
    fo = [(radians(12), hw * 0.55, hw * 0.47), (radians(90), hw * 1.02, hw * 0.62), (radians(168), hw * 0.55, hw * 0.47)]
    o = []
    m = n * 6
    for i in range(m + 1):
        a = pi * i / m; best = hw * 0.5
        for fa, d, p in fo:
            ph = a - fa; s = p * p - (d * sin(ph)) ** 2
            if s >= 0 and cos(ph) > 0: best = max(best, d * cos(ph) + sqrt(s))
        o.append((x + max(-hw, min(hw, best * cos(a))), y + sp + best * sin(a)))
    return [(x - hw, y), (x + hw, y)] + o


def tracery(w, h, n, rail=0.04, mull=0.025, head=0.3, x=0, y=0):
    """Rectangular frame with n trefoil lancets and quatrefoils in the head. Returns outlines for plate()."""
    o = [[(x - w / 2, y), (x + w / 2, y), (x + w / 2, y + h), (x - w / 2, y + h)]]
    iw = w - 2 * rail; cw = (iw - (n - 1) * mull) / n
    for i in range(n):
        cx = x - iw / 2 + cw / 2 + i * (cw + mull)
        lh = h - 2 * rail - (cw * 0.42 if head else 0)
        o.append(cusped(cw, lh, cx, y + rail))
        if head and i < n - 1:
            r = min(cw * 0.30, (h - rail - (y * 0) - (rail + lh - cw * 0.45)) * 0.5)
            o.append(foil(4, r, 5, 0, (cx + (cw + mull) / 2, y + h - rail - r * 1.02)))
    return o


def gear2d(r, n, tooth=None, bore=0.1, spokes=5, rim=0.18, hub=0.25):
    tooth = tooth or r * 2.2 / n; o = []
    for i in range(n):
        a = tau * i / n; p = tau / n
        for f, rr in ((-0.27, r - tooth), (-0.15, r), (0.15, r), (0.27, r - tooth)):
            o.append((rr * cos(a + f * p), rr * sin(a + f * p)))
    out = [o, circ(r * bore, 14)]
    if spokes:
        ro = (r - tooth) * (1 - rim); ri = r * hub
        for i in range(spokes):
            a = tau * i / spokes; g_ = 0.05 * r
            a0, a1 = a + math.asin(g_ / ro), a + tau / spokes - math.asin(g_ / ro)
            b0, b1 = a + math.asin(min(.9, g_ / ri)), a + tau / spokes - math.asin(min(.9, g_ / ri))
            m = 6
            out.append([(ro * cos(a0 + (a1 - a0) * k / m), ro * sin(a0 + (a1 - a0) * k / m)) for k in range(m + 1)] +
                       [(ri * cos(b1 + (b0 - b1) * k / m), ri * sin(b1 + (b0 - b1) * k / m)) for k in range(m + 1)])
    return out


# ------------------------------------------------------------------ lettering (drawn Roman capitals)
def _arc(cx, cy, rx, ry, a0, a1, n=9):
    return [(cx + rx * cos(radians(a0 + (a1 - a0) * i / n)), cy + ry * sin(radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def _L(*p): return list(p)


GLYPH = {  # width, [(thick, polyline)] on a unit cap height
    'A': (.78, [(0, _L((.02, 0), (.37, 1))), (1, _L((.37, 1), (.74, 0))), (0, _L((.15, .36), (.61, .36)))]),
    'B': (.60, [(1, _L((.12, 0), (.12, 1))), (1, [(.12, 1)] + _arc(.28, .76, .24, .24, 90, -90) + [(.12, .52)]), (1, [(.12, .52)] + _arc(.30, .26, .27, .26, 90, -90) + [(.12, 0)])]),
    'C': (.78, [(1, _arc(.45, .5, .40, .5, 48, 312, 14))]),
    'D': (.76, [(1, _L((.12, 0), (.12, 1))), (1, [(.12, 1)] + _arc(.28, .5, .42, .5, 90, -90, 12) + [(.12, 0)])]),
    'E': (.58, [(1, _L((.12, 0), (.12, 1))), (0, _L((.12, .98), (.52, .98))), (0, _L((.12, .52), (.43, .52))), (0, _L((.12, .02), (.54, .02)))]),
    'F': (.54, [(1, _L((.12, 0), (.12, 1))), (0, _L((.12, .98), (.52, .98))), (0, _L((.12, .52), (.43, .52)))]),
    'G': (.80, [(1, _arc(.45, .5, .40, .5, 48, 325, 14)), (1, _L((.74, .02), (.74, .42)))]),
    'H': (.78, [(1, _L((.12, 0), (.12, 1))), (1, _L((.66, 0), (.66, 1))), (0, _L((.12, .51), (.66, .51)))]),
    'I': (.26, [(1, _L((.13, 0), (.13, 1)))]),
    'J': (.34, [(1, _L((.2, 1), (.2, .1), (.12, -.08), (0, -.14)))]),
    'K': (.70, [(1, _L((.12, 0), (.12, 1))), (0, _L((.62, 1), (.14, .45))), (1, _L((.28, .60), (.68, 0)))]),
    'L': (.56, [(1, _L((.12, 0), (.12, 1))), (0, _L((.12, .02), (.54, .02)))]),
    'M': (.92, [(0, _L((.1, 0), (.14, 1))), (1, _L((.14, 1), (.46, .06))), (0, _L((.46, .06), (.77, 1))), (1, _L((.77, 1), (.82, 0)))]),
    'N': (.80, [(0, _L((.12, 0), (.12, 1))), (1, _L((.12, 1), (.68, 0))), (0, _L((.68, 0), (.68, 1)))]),
    'O': (.88, [(1, _arc(.44, .5, .40, .5, 0, 360, 20))]),
    'P': (.58, [(1, _L((.12, 0), (.12, 1))), (1, [(.12, 1)] + _arc(.28, .73, .26, .27, 90, -90) + [(.12, .46)])]),
    'Q': (.88, [(1, _arc(.44, .5, .40, .5, 0, 360, 20)), (1, _L((.46, .1), (.9, -.2)))]),
    'R': (.68, [(1, _L((.12, 0), (.12, 1))), (1, [(.12, 1)] + _arc(.28, .74, .25, .26, 90, -90) + [(.12, .48)]), (1, _L((.30, .48), (.66, 0)))]),
    'S': (.54, [(1, _arc(.27, .75, .19, .23, 35, 200, 8) + [(.18, .58), (.36, .46)] + _arc(.27, .25, .21, .25, 35, -155, 8))]),
    'T': (.68, [(1, _L((.34, 0), (.34, 1))), (0, _L((.03, .98), (.65, .98)))]),
    'U': (.76, [(1, [(.12, 1), (.12, .3)] + _arc(.38, .3, .26, .3, 180, 360, 9) + [(.64, 1)])]),
    'V': (.74, [(1, _L((.02, 1), (.37, 0))), (0, _L((.37, 0), (.72, 1)))]),
    'W': (1.04, [(1, _L((.02, 1), (.28, 0))), (0, _L((.28, 0), (.52, .95))), (1, _L((.52, .95), (.78, 0))), (0, _L((.78, 0), (1.02, 1)))]),
    'X': (.74, [(1, _L((.05, 1), (.68, 0))), (0, _L((.66, 1), (.04, 0)))]),
    'Y': (.70, [(1, _L((.02, 1), (.35, .48))), (0, _L((.35, .48), (.68, 1))), (1, _L((.35, .48), (.35, 0)))]),
    'Z': (.66, [(0, _L((.06, .98), (.6, .98))), (1, _L((.6, .98), (.05, .02))), (0, _L((.05, .02), (.62, .02)))]),
    '0': (.66, [(1, _arc(.33, .5, .27, .5, 0, 360, 18))]), '1': (.36, [(1, _L((.2, 0), (.2, 1))), (0, _L((.2, 1), (.06, .86)))]),
    '2': (.56, [(1, _arc(.28, .74, .22, .26, 160, -35, 8) + [(.05, .02)]), (0, _L((.05, .02), (.54, .02)))]),
    '3': (.56, [(1, _arc(.25, .76, .2, .24, 150, -90, 8)), (1, _arc(.25, .27, .24, .27, 90, -150, 9))]),
    '4': (.60, [(1, _L((.42, 0), (.42, 1))), (0, _L((.42, 1), (.03, .3), (.58, .3)))]),
    '5': (.56, [(0, _L((.5, .98), (.14, .98), (.1, .56))), (1, [(.1, .56)] + _arc(.26, .3, .24, .3, 80, -150, 9))]),
    '6': (.60, [(1, _arc(.3, .3, .24, .3, 0, 360, 14)), (1, _L((.07, .36), (.18, .75), (.46, 1)))]),
    '7': (.54, [(0, _L((.04, .98), (.52, .98))), (1, _L((.52, .98), (.2, 0)))]),
    '8': (.58, [(1, _arc(.29, .76, .19, .24, 0, 360, 12)), (1, _arc(.29, .26, .24, .27, 0, 360, 14))]),
    '9': (.60, [(1, _arc(.3, .7, .24, .3, 0, 360, 14)), (1, _L((.53, .64), (.42, .25), (.14, 0)))]),
    '-': (.40, [(0, _L((.05, .45), (.35, .45)))]), '.': (.22, [(1, _L((.06, .06), (.18, .06)))]),
    ',': (.22, [(1, _L((.13, .08), (.05, -.14)))]), "'": (.2, [(1, _L((.12, 1), (.07, .78)))]),
    '&': (.80, [(1, _L((.72, .0), (.2, .7)) + _arc(.32, .82, .14, .17, 210, -30, 7) + _arc(.3, .24, .25, .26, 110, 330, 9) + [(.72, .5)])]),
    ' ': (.42, []),
}


def strip(pts, w, z=0.0):
    P = np.array(pts, float); d = np.gradient(P, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.stack([-d[:, 1], d[:, 0]], 1) * w / 2
    g = Geo([(a[0], a[1], z) for a in np.vstack([P - n, P + n])]); k = len(P)
    for i in range(k - 1): g.f.append((i, i + 1, i + 1 + k, i + k))
    g.uv = [[(g.v[i][0], g.v[i][1]) for i in f] for f in g.f]
    return g


def letters(text, h, mat='engraving_dark', align=0, space=0.10):
    """Cut capitals, flat in XY, baseline y=0, h = cap height."""
    g = Geo(); x = 0
    for ch in text.upper():
        w, st = GLYPH.get(ch, GLYPH[' '])
        for th, p in st:
            q = [(x + a, b) for a, b in p]
            g += strip(q, .13 if th else .055)
            if p[0] != p[-1]:
                for e, o in ((q[0], q[1]), (q[-1], q[-2])):
                    if abs(e[1] - o[1]) > .3 * abs(e[0] - o[0]) and (e[1] < .05 or e[1] > .95):
                        g += strip([(e[0] - .11, e[1]), (e[0] + .11, e[1])], .045)
        x += w + space
    x -= space
    g.v = g.v * h
    g.mv(x={0: -x * h / 2, -1: 0, 1: -x * h}[align])
    g.m = [mat] * len(g.f); g.e = [0] * len(g.f); g.uv = [[(a * h, b * h) for a, b in u] for u in g.uv]
    return g


# ------------------------------------------------------------------ ornaments
def leaf(L, W, mat, curl=0.35, lobes=4, nu=4, nv=9, t=None, rib=0.12, tip=0.9):
    """Acanthus leaf lying in XY from the origin along +Y, raised to +Z, tip curling up."""
    def fn(u, v):
        s = 2 * u - 1
        w = W / 2 * (sin(pi * min(1, v * 0.93 + 0.07) ** 0.75) ** 0.8) * (1 + 0.22 * abs(sin(lobes * pi * v)) * abs(s))
        a = max(0, v - 0.45) / 0.55
        y = L * (v - 0.25 * curl * a ** 2 * 2); z = L * (0.10 * sin(pi * v) + curl * a ** 2 * tip)
        z += W * rib * (1 - s * s) + W * 0.05 * cos(s * pi * 2.5)
        return (s * w, y, z)
    return shell(grid(nu, nv, fn, mat), t or L * 0.03)


def rosette(r, h, mat, k=8, seg=None, at=(0, 0, 0)):
    seg = seg or k * 4
    pr = [(r, 0), (r * .97, h * .35), (r * .75, h * .6), (r * .45, h * .42), (r * .33, h * .45), (r * .25, h * .9), (0, h)]

    def rf(t, z, rr): return rr * (1 - (0.16 * (1 - abs(cos(k * t / 2))) if rr > r * .4 else 0))
    return lathe(pr, mat, seg, caps=(True, False), rfn=rf, at=at)


def volute(r, mat, turns=1.6, th=0.16, seg=6, n=26, w=None, a0=0, dirn=1):
    """Flat spiral scroll in XY starting at the outside (angle a0) and winding in."""
    pts = []; rr = []
    for i in range(n + 1):
        t = i / n; a = radians(a0) + dirn * tau * turns * t; q = r * (1 - 0.82 * t ** 0.8)
        pts.append((q * cos(a), q * sin(a), 0)); rr.append(r * th * (1 - 0.55 * t))
    g = tube(pts, rr, mat, seg)
    e = pts[-1]
    g += ball(r * th * 1.25, mat, 8, at=e)
    if w: g.sc(1, 1, w / (2 * r * th))
    return g


def chain(p0, p1, mat, link=0.05, r=0.005, seg=10, s2=5):
    p0 = Vector(p0); p1 = Vector(p1); d = p1 - p0; n = max(1, int(round(d.length / (link * 0.72)))); g = Geo()
    q = d.to_track_quat('Z', 'X').to_matrix().to_4x4()
    base = tube([(link * .28 * cos(a), 0, link / 2 * sin(a) * (1.0)) for a in np.linspace(0, tau, seg, endpoint=False)], r, mat, s2, closed=True)
    for i in range(n):
        c = base.copy().rot('Z', 90 * (i % 2)); g += c.xf(Matrix.Translation(p0 + d * ((i + .5) / n)) @ q)
    return g


def candle(r, h, seg=20, nz=14, drips=5, seed=0, wick=True, lean=0.0, flat=False):
    """Part-burned candle: dished uneven top, runs of wax with swollen ends. Returns (geo, wick_top)."""
    rn = random.Random(seed)
    dr = [(rn.random() * tau, rn.uniform(.25, .95), rn.uniform(.26, .42), rn.uniform(.20, .36)) for _ in range(drips)]
    lip = [rn.uniform(-1, 1) for _ in range(3)]
    zs = [0, .02] + [i / (nz - 1) for i in range(1, nz)]
    rings = []
    th = np.linspace(0, tau, seg, endpoint=False)

    def side(t, z):
        rr = r * (1 + 0.03 * (1 - z) + 0.02 * sin(3 * t + seed))
        for a, L, wd, am in dr:
            d = (t - a + pi) % tau - pi; e = 1 - z  # distance from top 0..1
            if e < L: k = 0.75 + 0.55 * math.exp(-((e - L * .93) / .05) ** 2)
            else: k = math.exp(-((e - L) / .02) ** 2)
            rr += r * am * k * math.exp(-(d / wd) ** 2)
        return rr
    for z in zs:
        top = z > 0.9
        rings.append([(side(t, z) * cos(t), side(t, z) * sin(t), h * z + (r * .22 * (lip[0] * sin(t) + lip[1] * sin(2 * t + 1)) if z > .97 else 0)) for t in th])
    for k, dz in ((.86, .02), (.62, -.30), (.3, -.52), (0, -.58)):
        rings.append([(side(t, 1) * k * cos(t), side(t, 1) * k * sin(t), h + dz * r * 1.4 + r * .22 * k * k * (lip[0] * sin(t) + lip[1] * sin(2 * t + 1))) for t in th])
    g = skin(rings, 'wax')
    zt = h - .8 * r
    if wick:
        wl = max(.012, r * .75) + r * .2
        g += tube([(0, 0, zt), (0.0005, 0, zt + wl * .6), (0.0025, .001, zt + wl)], [.0013, .0013, .0009], 'engraving_dark', 5)
        zt += wl
    if lean: g.rot('X', lean)
    return g, zt


def wax_pool(r, h=0.006, seed=0, seg=22):
    rn = random.Random(seed); ph = [rn.random() * tau for _ in range(3)]

    def rf(t, z, rr): return rr * (1 + .16 * sin(2 * t + ph[0]) + .11 * sin(3 * t + ph[1]) + .07 * sin(5 * t + ph[2]))
    return lathe([(r, 0), (r * 1.02, h * .4), (r * .9, h * .85), (r * .55, h), (0, h * 1.05)], 'wax', seg, caps=(False, False), rfn=rf)


def bulb_candle(r=0.011, h=0.085):
    """Electric candle: waxed sleeve with drips and flame-shaped bulb. Returns geo, bulb centre z."""
    g, _ = candle(r, h, 9, 5, 3, seed=R.randrange(99), wick=False)
    g += lathe([(r * .75, h - .006), (r * .72, h + .008)], 'brass_aged', 8, caps=(False, True))
    g += lathe([(r * .62, h + .006), (r * 1.0, h + .018), (r * 1.25, h + .032), (r * 1.0, h + .05), (r * .5, h + .068), (r * .12, h + .083), (0, h + .086)], 'bulb_warm', 9, caps=(False, False))
    return g, h + .035


def flame_geo(h=0.055, w=None):
    w = w or h * .46
    g = Geo()
    for a in (0, 90):
        g += grid(1, 4, lambda u, v: ((u - .5) * w, 0, v * h), 'flame', uv='unit').rot('Z', a)
    return g


def screw(r=0.004, mat='brass_aged', a=20):
    return lathe([(r, 0), (r * .9, r * .35), (0, r * .55)], mat, 8, caps=(False, False)) + bx(-r * .8, r * .8, -r * .12, r * .12, r * .5, r * .6, 'engraving_dark', 0).rot('Z', a)


def knob(r, mat='brass_aged', seg=14):
    """Turned pull along +Z."""
    return lathe(prof([('p', r * .9), ('l', r * .9, r * .15), ('c', r * .35, r * .35), ('l', r * .35, r * .25), ('v', [(r * .8, r * .3), (r, r * .45), (r * .7, r * .45), (0, r * .25)])], seg=3), mat, seg, caps=(False, False))


def escutcheon(s, mat='brass_aged'):
    """Keyhole plate in XY."""
    o = [(a * s * .5, b * s * .5) for a, b in spline([(0, 1.2), (.45, .85), (.5, .3), (.75, 0), (.5, -.4), (.35, -.85), (0, -1.25), (-.35, -.85), (-.5, -.4), (-.75, 0), (-.5, .3), (-.45, .85)], 3, True)]
    g = plate(o, s * .08, mat, s * .02)
    k = circ(s * .11, 8, (0, s * .1)); g += plate(k, s * .02, 'engraving_dark').mv(z=s * .075)
    g += bx(-s * .05, s * .05, -s * .25, s * .1, s * .08, s * .096, 'engraving_dark', 0)
    return g


def bail(w, mat='brass_aged'):
    """Drawer bail pull in XY, w = width."""
    g = Geo()
    for s in (-1, 1): g += rosette(w * .13, w * .06, mat, 6, 12).mv(s * w * .38) + ball(w * .055, mat, 8, at=(s * w * .38, 0, w * .09))
    g += tube([(-w * .38, 0, w * .09), (-w * .40, -w * .12, w * .12), (-w * .28, -w * .24, w * .14), (0, -w * .27, w * .15), (w * .28, -w * .24, w * .14), (w * .40, -w * .12, w * .12), (w * .38, 0, w * .09)],
              [w * .03, w * .032, w * .045, w * .055, w * .045, w * .032, w * .03], mat, 6, smooth=3)
    return g


def cushion(w, d, h, mat, sag=0.0, n=14, pipe=True, puff=1.0, seed=0, tuft=None):
    """Stuffed cushion, base z=0, centre top at ~h-sag; soft corners, wrinkles, piping."""
    off = Vector((seed * 3.7, 1.3, seed))

    def top(u, v, s):
        x = 2 * u - 1; y = 2 * v - 1
        # superellipse mapping keeps corners soft
        k = 1 - 0.055 * (x * x * y * y); X = x * w / 2 * k; Y = y * d / 2 * k
        e = (1 - abs(x) ** 5) * (1 - abs(y) ** 5); z = h / 2 * (max(e, 0) ** .42) * puff
        nz = noise.noise(Vector((X * 9, Y * 9, s)) + off) * h * .06 * e
        z = z + nz
        if s > 0:
            z -= sag * math.exp(-((x / .62) ** 2 + ((y + .1) / .62) ** 2))
            if tuft:
                for tx, ty in tuft:
                    z -= h * .22 * math.exp(-(((X - tx) ** 2 + (Y - ty) ** 2) / (.035 ** 2)))
        return (X, Y, h / 2 + s * z)
    a = grid(n, n, lambda u, v: top(u, v, 1), mat); b = grid(n // 2, n // 2, lambda u, v: top(u, v, -1), mat, flip=True)
    g = a + b
    if pipe:
        pp = [top(i / n, 0, 1) for i in range(n)] + [top(1, i / n, 1) for i in range(n)] + [top(1 - i / n, 1, 1) for i in range(n)] + [top(0, 1 - i / n, 1) for i in range(n)]
        g += tube([(p[0], p[1], h / 2) for p in pp], min(.006, h * .08), mat, 5, closed=True)
    return g


def panel(w, h, mat='wood_panel', stile=0.07, th=0.03, raised=0.012, fmat=None, b=0.003):
    """Frame-and-panel board in XY (z up = front). Fielded raised panel with a moulded sticking."""
    fmat = fmat or mat; g = Geo()
    g += bx(-w / 2, -w / 2 + stile, 0, h, 0, th, fmat, b, 1); g += bx(w / 2 - stile, w / 2, 0, h, 0, th, fmat, b, 1)
    g += bx(-w / 2 + stile, w / 2 - stile, 0, stile, 0, th, fmat, b, 0); g += bx(-w / 2 + stile, w / 2 - stile, h - stile, h, 0, th, fmat, b, 0)
    iw, ih = w - 2 * stile, h - 2 * stile
    if iw > .03 and ih > .03:
        # sticking
        pr = [(0, th * .95), (-.004, th * .95), (-.007, th * .75), (-.013, th * .55), (-.016, th * .35), (0, th * .3)]
        g += sweep(rect(-iw / 2, iw / 2, stile, stile + ih), pr[::-1], fmat, back=-0.0005)
        m = min(.045, iw * .2, ih * .2); z0 = th * .35; z1 = z0 + raised
        rings = [[(-a, stile + ih / 2 - c, z), (a, stile + ih / 2 - c, z), (a, stile + ih / 2 + c, z), (-a, stile + ih / 2 + c, z)]
                 for a, c, z in ((iw / 2, ih / 2, z0), (iw / 2 - m, ih / 2 - m, z1 - .003), (iw / 2 - m - .002, ih / 2 - m - .002, z1))]
        p = skin(rings, mat, caps=(False, True), fix=False); p.box_uv(1); g += p
    return g


# ------------------------------------------------------------------ SDF sculpting
def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k): return -smin(-a, -b, k)


def s_cap(P, a, b, r0, r1=None):
    r1 = r0 if r1 is None else r1
    a = np.array(a, np.float32); b = np.array(b, np.float32); ba = b - a; pa = P - a
    h = np.clip((pa @ ba) / max(ba @ ba, 1e-9), 0, 1)
    return np.linalg.norm(pa - h[:, None] * ba, axis=1) - (r0 + (r1 - r0) * h)


def s_ell(P, c, r, rot=None):
    q = P - np.array(c, np.float32)
    if rot is not None: q = q @ np.array(rot, np.float32)
    r = np.array(r, np.float32)
    k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def s_box(P, c, h, r=0.0, rot=None):
    q = P - np.array(c, np.float32)
    if rot is not None: q = q @ np.array(rot, np.float32)
    q = np.abs(q) - (np.array(h, np.float32) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


def rotm(ax, deg, *more):
    M = Matrix.Rotation(radians(deg), 3, ax)
    for i in range(0, len(more), 2): M = Matrix.Rotation(radians(more[i + 1]), 3, more[i]) @ M
    return np.array(M)


_ngrid = np.random.RandomState(5).rand(32, 32, 32).astype(np.float32) * 2 - 1


def vnoise(P, scale=1.0, oct=1):
    """Vectorised value noise."""
    out = np.zeros(len(P), np.float32); amp = 1.0
    for o in range(oct):
        q = P * scale * 2 ** o + 13.7 * (o + 1); i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f); i &= 31; j = (i + 1) & 31
        c = lambda a, b, d: _ngrid[a, b, d]
        x0, y0, z0 = i.T; x1, y1, z1 = j.T; fx, fy, fz = f.T
        out += amp * ((c(x0, y0, z0) * (1 - fx) + c(x1, y0, z0) * fx) * (1 - fy) * (1 - fz) + (c(x0, y1, z0) * (1 - fx) + c(x1, y1, z0) * fx) * fy * (1 - fz)
                      + (c(x0, y0, z1) * (1 - fx) + c(x1, y0, z1) * fx) * (1 - fy) * fz + (c(x0, y1, z1) * (1 - fx) + c(x1, y1, z1) * fx) * fy * fz)
        amp *= .5
    return out


def sdf_geo(fn, lo, hi, res, mat, tris=None, grain=2):
    """Naive surface nets over fn(P)->d, projected onto the surface, then collapsed to `tris`."""
    lo = np.array(lo, np.float32); hi = np.array(hi, np.float32); n = np.ceil((hi - lo) / res).astype(int) + 1
    ax = [lo[k] + np.arange(n[k], dtype=np.float32) * res for k in range(3)]
    D = np.empty(n, np.float32); st = max(1, int(2_000_000 / (n[1] * n[2])))
    for i in range(0, n[0], st):
        X, Y, Z = np.meshgrid(ax[0][i:i + st], ax[1], ax[2], indexing='ij')
        D[i:i + st] = fn(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)).reshape(X.shape)
    S = D < 0; c = [slice(None, -1), slice(1, None)]
    cnt = sum(S[c[a], c[b], c[d]].astype(np.int8) for a in (0, 1) for b in (0, 1) for d in (0, 1))
    act = (cnt > 0) & (cnt < 8); cells = np.argwhere(act)
    vid = np.full(act.shape, -1, int); vid[act] = np.arange(len(cells))
    acc = np.zeros((len(cells), 3), np.float32); w = np.zeros(len(cells), np.float32)
    cor = np.array([(a, b, d) for a in (0, 1) for b in (0, 1) for d in (0, 1)])
    val = np.stack([D[tuple((cells + k).T)] for k in cor], 1)
    for i in range(8):
        for j in range(i + 1, 8):
            if np.abs(cor[i] - cor[j]).sum() != 1: continue
            a, b = val[:, i], val[:, j]; m = (a < 0) != (b < 0); t = np.where(m, a / np.where(m, a - b, 1), 0)
            acc[m] += (cor[i] + (cor[j] - cor[i]) * t[:, None])[m]; w[m] += 1
    V = lo + (cells + acc / w[:, None]) * res
    F = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[a] = slice(None, -1); s1[a] = slice(1, None)
        A, B = S[tuple(s0)], S[tuple(s1)]
        for sg in (0, 1):
            e = np.argwhere((A & ~B) if sg == 0 else (~A & B))
            e = e[(e[:, b] > 0) & (e[:, d] > 0) & (e[:, b] < n[b] - 1) & (e[:, d] < n[d] - 1)]
            q = []
            for db, dd in ((1, 1), (0, 1), (0, 0), (1, 0)):
                k = e.copy(); k[:, b] -= db; k[:, d] -= dd; q.append(vid[tuple(k.T)])
            q = np.stack(q if sg == 0 else q[::-1], 1); F.append(q)
    F = np.vstack(F)
    h = res * .25
    for _ in range(2):
        d0 = fn(V.astype(np.float32)); G = np.stack([fn((V + np.eye(3)[k] * h).astype(np.float32)) - fn((V - np.eye(3)[k] * h).astype(np.float32)) for k in range(3)], 1) / (2 * h)
        g2 = np.maximum((G * G).sum(1), .2); V = V - np.clip(d0 / g2, -res * .5, res * .5)[:, None] * G
    g = Geo(V, [tuple(int(i) for i in f) for f in F]); g.uv = [None] * len(g.f); g.m = [mat] * len(g.f); g.e = [0] * len(g.f)
    return decimate(g, tris, mat, grain) if tris else g.box_uv(grain)


def decimate(g, tris, mat=None, grain=2, keep_uv=False):
    mat = mat or g.m[0]
    me = to_mesh(g)
    if keep_uv:
        ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', [c for u in g.uv for p in u for c in p])
    ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = min(1, tris / max(1, g.tris())); md.use_collapse_triangulate = True
    m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o = from_mesh(m2, mat, grain)
    if keep_uv:
        d = m2.uv_layers[0].data
        o.uv = [[tuple(d[l].uv) for l in p.loop_indices] for p in m2.polygons]
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); bpy.data.meshes.remove(m2)
    return o


# ------------------------------------------------------------------ cloth
def cloth(g, col, frames_=80, pin=None, quality=8, self_col=True, bend=0.4, tension=15, mass=0.35, thick=0.006,
          gravity=1.0, move=None, shrink=0.0, damp=5.0, friction=12, air=1.0):
    """Simulate g over collider Geo(s). pin: fn(x,y,z)->0..1. move: fn(t, P0)->P for pinned verts via shape hook."""
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames_; sc.gravity = (0, 0, -9.81 * gravity)
    me = to_mesh(g, 'cl'); ob = bpy.data.objects.new('cl', me); sc.collection.objects.link(ob)
    cols = []
    for c in (col if isinstance(col, (list, tuple)) else [col]):
        if c is None: continue
        co = bpy.data.objects.new('co', to_mesh(c, 'co')); sc.collection.objects.link(co)
        co.modifiers.new('c', 'COLLISION'); co.collision.thickness_outer = thick; co.collision.cloth_friction = friction; co.collision.use_culling = False; cols.append(co)
    if pin is not None:
        vg = ob.vertex_groups.new(name='pin')
        for i, p in enumerate(g.v):
            w = pin(*p)
            if w > 0: vg.add([i], w, 'REPLACE')
        if move:
            ob.shape_key_add(name='Basis'); k = ob.shape_key_add(name='m')
            for i, p in enumerate(g.v): k.data[i].co = move(*p)
            k.value = 0; k.keyframe_insert('value', frame=1); k.value = 1; k.keyframe_insert('value', frame=int(frames_ * .6))
    m = ob.modifiers.new('cloth', 'CLOTH'); s = m.settings
    s.quality = quality; s.mass = mass; s.tension_stiffness = tension; s.compression_stiffness = tension; s.shear_stiffness = tension * .4
    s.bending_stiffness = bend; s.tension_damping = damp; s.compression_damping = damp; s.air_damping = air; s.shrink_min = shrink
    if pin is not None: s.vertex_group_mass = 'pin'
    cs = m.collision_settings; cs.distance_min = thick; cs.collision_quality = 3; cs.use_self_collision = self_col; cs.self_distance_min = thick * .8; cs.self_friction = 5
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames_
    for f in range(1, frames_ + 1): sc.frame_set(f)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh()
    o = g.copy(); o.v = np.array([tuple(v.co) for v in em.vertices]); ev.to_mesh_clear()
    for q in [ob] + cols: d = q.data; bpy.data.objects.remove(q); bpy.data.meshes.remove(d)
    sc.frame_set(1); sc.gravity = (0, 0, -9.81)
    return o


def relax(g, it=1, k=0.5):
    nb = [set() for _ in g.v]
    for f in g.f:
        for i in range(len(f)): nb[f[i]].add(f[i - 1]); nb[f[i - 1]].add(f[i])
    nb = [list(a) for a in nb]
    for _ in range(it): g.v = np.array([p + (g.v[nb[i]].mean(0) - p) * k if nb[i] else p for i, p in enumerate(g.v)])
    return g


def smooth_hem(g, it=6, k=.5):
    """Relax only along the open boundary (removes the saw-tooth hem of simulated cloth)."""
    ed = {}
    for f in g.f:
        for i in range(len(f)):
            e = (f[i], f[(i + 1) % len(f)]); ed[e] = 1
    nb = {}
    for a, b in ed:
        if (b, a) not in ed: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    for _ in range(it):
        q = {i: g.v[i] * (1 - k) + g.v[n].mean(0) * k for i, n in nb.items() if len(n) == 2}
        for i, p in q.items(): g.v[i] = p
    return g


def sgrad(fn, V, h=.003):
    V = V.astype(np.float32); E = np.eye(3, dtype=np.float32) * h
    G = np.stack([fn(V + E[k]) - fn(V - E[k]) for k in range(3)], 1)
    return G / np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-9)


def push_out(g, fn, t, it=5):
    """Keep cloth vertices at least t outside an SDF body."""
    for _ in range(it):
        d = fn(g.v.astype(np.float32)); m = d < t
        if not m.any(): break
        g.v[m] += sgrad(fn, g.v[m]) * np.minimum(t - d[m], .02)[:, None]
    return g


# ------------------------------------------------------------------ prop assembly
PROPS = {}


def prop(name, cat, kind='floor', **kw):
    def d(fn): PROPS[name] = dict(fn=fn, cat=cat, kind=kind, **kw); return fn
    return d


class Prop:
    def __init__(s, name, kind='floor', angle=38, dirt=0.35, wear=0.5, wet=0.0, floor_dirt=0.35, jitter=0.0):
        s.name = name; s.kind = kind; s.parts = {name: Geo()}; s.pivot = {name: (0, 0, 0)}; s.marks = []; s.cols = []; s.axis = {}
        s.angle = angle; s.dirt = dirt; s.wear = wear; s.wet = wet; s.floor_dirt = floor_dirt; s.jit = jitter; s.note = {}; s.ang = {}; s.nl = 0; s.nf = 0

    @property
    def g(s): return s.parts[s.name]

    @g.setter
    def g(s, v): s.parts[s.name] = v

    def sub(s, name, geo, pivot=(0, 0, 0), axis=None):
        """Separate object; geo is given in prop space, pivot = its origin."""
        s.parts[name] = geo; s.pivot[name] = tuple(float(c) for c in pivot)
        if axis: s.axis[name] = axis

    def mark(s, name, at, rot=None):
        s.marks.append((name, tuple(float(c) for c in at)))

    def light(s, at):
        s.nl += 1; s.mark('mk_light' if s.nl == 1 else 'mk_light_%d' % s.nl, at)

    def flame(s, at, h=0.05):
        s.nf += 1; n = 'flame' if s.nf == 1 else 'flame_%d' % s.nf
        s.sub(n, flame_geo(h).rot('Z', R.random() * 90).mv(*at), at)

    def col(s, x0, x1, y0, y1, z0, z1): s.cols.append(bx(x0, x1, y0, y1, z0, z1, 'stone_wall', 0))

    # -------------------------------------------------------------- finalise
    def build(s, coll):
        obs = []
        allv = []; allf = []; n = 0
        for k, g in s.parts.items():
            if s.jit and k == s.name: g.jitter(s.jit, 2.3, len(s.name))
            if k.startswith('flame'): continue
            allv.append(g.v); allf += [tuple(i + n for i in f) for f in g.f]; n += len(g.v)
        V = np.vstack(allv); lo, hi = V.min(0), V.max(0); size = float(np.linalg.norm(hi - lo))
        bvh = BVHTree.FromPolygons([tuple(p) for p in V], allf); aod = min(.30, max(.03, size * .12))
        for k, g in s.parts.items():
            bad = set(g.m) - SLOTS
            assert not bad, (s.name, bad)
            obs.append(s._mesh(k, g, bvh, aod, lo, hi, coll))
        if s.cols:
            c = Geo(); c += s.cols; me = to_mesh(c, s.name + '-colonly'); o = bpy.data.objects.new(s.name + '-colonly', me); coll.objects.link(o); o.display_type = 'WIRE'; o.hide_render = True; obs.append(o)
        for nme, at in s.marks:
            o = bpy.data.objects.new(nme, None); o.empty_display_size = .1; o.location = at; coll.objects.link(o); obs.append(o)
        return obs

    def _mesh(s, name, g, bvh, aod, lo, hi, coll):
        piv = np.array(s.pivot[name]); me = bpy.data.meshes.new(name)
        # drop degenerate faces
        ok = [i for i, f in enumerate(g.f) if len(set(f)) == len(f)]
        g.f = [g.f[i] for i in ok]; g.uv = [g.uv[i] for i in ok]; g.m = [g.m[i] for i in ok]; g.e = [g.e[i] for i in ok]
        me.from_pydata([tuple(p) for p in g.v - piv], [], g.f)
        mats = list(dict.fromkeys(g.m))
        for m in mats: me.materials.append(material(m))
        mi = {m: i for i, m in enumerate(mats)}
        me.polygons.foreach_set('material_index', [mi[m] for m in g.m])
        ul = me.uv_layers.new(name='UVMap'); buf = []
        for u, m in zip(g.uv, g.m):
            k = 1.0 if m in UNIQ else .5
            for p in u: buf += [p[0] * k, p[1] * k]
        ul.data.foreach_set('uv', buf)
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        # vertex colours: R dirt (AO + height), G wet, B edge wear
        N = g.normals(); nv = len(g.v); occ = np.zeros(nv); cur = np.zeros(nv); cnt = np.zeros(nv)
        if name.startswith('flame'):
            col = np.ones((sum(len(f) for f in g.f), 4), np.float32)
        else:
            nr = 10 if nv < 15000 else 6; dirs = []
            for i in range(nr):
                z = 1 - (i + .5) / nr * .92; a = i * 2.39996; q = sqrt(1 - z * z); dirs.append((q * cos(a), q * sin(a), z))
            for i in range(nv):
                n = Vector(N[i]);
                if n.length < .5: continue
                t = n.orthogonal().normalized(); b = n.cross(t); o = Vector(g.v[i]) + n * .0015; h = 0
                for d in dirs:
                    r = bvh.ray_cast(o, t * d[0] + b * d[1] + n * d[2], aod)
                    if r[0] is not None: h += 1 - r[3] / aod
                occ[i] = h / nr
            for f in g.f:
                for i in range(len(f)):
                    a, b = f[i - 1], f[i]; d = g.v[b] - g.v[a]; l = np.linalg.norm(d) + 1e-9
                    c = np.dot(N[b] - N[a], d) / (l * l)  # curvature 1/m, convex positive
                    w = min(1.0, .06 / l); cur[a] += c * w; cur[b] += c * w; cnt[a] += 1; cnt[b] += 1
            cur /= np.maximum(cnt, 1)
            P = g.v.astype(np.float32); n1 = vnoise(P, 3.1, 2) * .5 + .5; n2 = vnoise(P, 14, 2) * .5 + .5
            hz = (g.v[:, 2] - lo[2]); fl = np.exp(-hz / .22) * s.floor_dirt if s.kind == 'floor' and (hi - lo)[2] > .35 else 0
            up = np.clip(N[:, 2], 0, 1) * .12
            dirt = np.clip(s.dirt * (occ * 1.5 + .22 * n1) + fl * (.5 + .6 * n1) + up * s.dirt * n2, 0, .95)
            wear = np.clip((cur - 25) / 160, 0, 1) * s.wear * (.3 + .9 * n2)
            wet = np.clip(s.wet * (n1 * 1.3 - .1 + occ * .5), 0, 1)
            col = []
            for f, e in zip(g.f, g.e):
                for i in f:
                    w = max(wear[i], s.wear * (.25 + .85 * n2[i])) if e else min(wear[i], 1)
                    col.append((1 - dirt[i], 1 - wet[i], 1 - min(w, .95), 1))
            col = np.array(col, np.float32)
        ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', col.ravel())
        me.color_attributes.active_color = ca; me.color_attributes.render_color_index = 0
        me.validate(); me.update()
        ob = bpy.data.objects.new(name, me); ob.location = piv; coll.objects.link(ob)
        ang = s.ang.get(name, s.angle)
        if ang < 180:
            me.set_sharp_from_angle(angle=radians(ang))
            soft = [i for i, m in enumerate(mats) if m in SOFT]
            if soft:
                bm = bmesh.new(); bm.from_mesh(me)
                for e in bm.edges:
                    if not e.smooth and len(e.link_faces) == 2 and all(f.material_index in soft for f in e.link_faces) and e.calc_face_angle(0) < 1.75: e.smooth = True
                bm.to_mesh(me); bm.free()
                ca = me.color_attributes['Color']; me.color_attributes.active_color = ca
        md = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True; md.weight = 60; md.mode = 'FACE_AREA'
        return ob


PREV = {  # colour, roughness, metallic, noise strength (preview only, Godot replaces the slots)
    'marble_dark_floor': ((.03, .03, .035), .25, 0), 'marble_white': ((.62, .60, .55), .42, 0), 'stone_wall': ((.26, .25, .23), .85, 0), 'stone_floor': ((.2, .19, .18), .8, 0),
    'stone_carved': ((.36, .34, .31), .8, 0), 'concrete_damp': ((.2, .2, .19), .7, 0), 'slate_ancient': ((.07, .075, .085), .65, 0), 'timber_rot': ((.12, .085, .055), .9, 0),
    'wood_oak': ((.20, .095, .036), .42, 0), 'wood_panel': ((.10, .042, .018), .38, 0), 'wood_floor': ((.16, .08, .04), .5, 0), 'plaster_aged': ((.5, .46, .38), .9, 0),
    'wallpaper_damask': ((.12, .05, .05), .8, 0), 'tile_checker': ((.4, .4, .38), .4, 0), 'carpet_runner': ((.2, .02, .02), .95, 0), 'brass_aged': ((.50, .32, .12), .36, 1),
    'iron_black': ((.045, .045, .05), .5, .85), 'iron_rust': ((.17, .07, .03), .85, .3), 'gold_leaf': ((.75, .48, .15), .36, 1), 'glass_clear': ((.7, .75, .75), .05, 0),
    'glass_frosted': ((.6, .65, .65), .5, 0), 'glass_stained': ((.3, .1, .3), .2, 0), 'velvet_black': ((.018, .016, .022), .95, 0), 'leather_old': ((.10, .035, .02), .5, 0),
    'paper_old': ((.60, .50, .33), .9, 0), 'book_cloth': ((.10, .03, .03), .8, 0), 'wax': ((.70, .60, .42), .45, 0), 'ceramic': ((.62, .60, .54), .22, 0),
    'metal_painted': ((.14, .18, .15), .5, .2), 'rope': ((.30, .22, .13), .95, 0), 'photo_old': ((.35, .28, .2), .5, 0), 'screen_crt': ((.02, .06, .04), .15, 0),
    'bulb_warm': ((1, .6, .25), .3, 0), 'flame': ((1, .5, .12), 1, 0), 'engraving_dark': ((.012, .01, .009), .8, 0),
}


def material(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    c, ro, me = PREV.get(name, ((.25, .17, .1), .6, 0)); t = m.node_tree; b = t.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = ro; b.inputs['Metallic'].default_value = me
    m.diffuse_color = (*c, 1); m.use_backface_culling = True
    return m


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'


def export(obs, path):
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_vertex_color='ACTIVE',
                              export_all_vertex_colors=False, export_active_vertex_color_when_no_material=False, export_image_format='NONE', export_animations=False, export_extras=False,
                              export_cameras=False, export_lights=False, export_materials='EXPORT')


def run(category, only=None):
    """Build, export and save one category. Objects in the .blend are named <prop>.<object>."""
    clear_scene(); os.makedirs(OUT, exist_ok=True); x = 0.0
    names = [n for n, p in PROPS.items() if p['cat'] == category and (not only or n in only)]
    blend = os.path.join(HERE, 'props_%s.blend' % category)
    if only and os.path.exists(blend):
        bpy.ops.wm.open_mainfile(filepath=blend)
        for n in names:
            c = bpy.data.collections.get(n)
            if c:
                x = c.get('layout_x', 0.0)
                for o in list(c.objects): bpy.data.objects.remove(o)
                bpy.data.collections.remove(c)
        bpy.ops.outliner.orphans_purge(do_recursive=True)
    for n in names:
        t = time.time(); d = PROPS[n]; R.seed(sum(ord(c) * (i + 1) for i, c in enumerate(n)))
        P = Prop(n, d['kind'], **{k: v for k, v in d.items() if k not in ('fn', 'cat', 'kind')})
        d['fn'](P)
        old = bpy.data.collections.get(n)
        c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c)
        obs = P.build(c)
        # free the short names before export
        for o in obs:
            pass
        want = list(P.parts) + ([n + '-colonly'] if P.cols else []) + [m[0] for m in P.marks]
        for o, w in zip(obs, want):
            q = bpy.data.objects.get(w)
            if q and q is not o: q.name = w + '~'
            o.name = w
            if o.data: o.data.name = w
        export(obs, os.path.join(OUT, n + '.glb'))
        tri = 0
        dg = bpy.context.evaluated_depsgraph_get()
        info = {'category': category, 'mount': d['kind'], 'objects': {}, 'markers': {}}
        A = []
        for k, g in P.parts.items():
            tt = g.tris(); tri += tt; lo, hi = g.bounds(); A += [lo, hi]
            p = P.pivot[k]; e = {'tris': tt, 'materials': list(dict.fromkeys(g.m))}
            if k != n: e['pivot_godot'] = [round(p[0], 4), round(p[2], 4), round(-p[1], 4)]
            if k in P.axis: e['motion'] = P.axis[k]
            info['objects'][k] = e
        A = np.array(A); lo, hi = A.min(0), A.max(0)
        info['size_m'] = {'width_x': round(float(hi[0] - lo[0]), 3), 'height_y': round(float(hi[2] - lo[2]), 3), 'depth_z': round(float(hi[1] - lo[1]), 3)}
        info['aabb_godot'] = {'min': [round(float(a), 3) for a in (lo[0], lo[2], -hi[1])], 'max': [round(float(a), 3) for a in (hi[0], hi[2], -lo[1])]}
        info['triangles'] = tri; info['collision'] = bool(P.cols)
        for m, at in P.marks: info['markers'][m] = [round(at[0], 4), round(at[2], 4), round(-at[1], 4)]
        if P.note: info['notes'] = P.note
        os.makedirs(os.path.join(HERE, '_info'), exist_ok=True)
        json.dump(info, open(os.path.join(HERE, '_info', n + '.json'), 'w'), indent=1)
        # lay out in the .blend and make names unique
        if not only or not old: pass
        w = float(hi[0] - lo[0]); cx = x + w / 2 if not only else x; c['layout_x'] = cx
        for o, wn in zip(obs, want):
            o.name = n + '.' + wn if wn != n else n; o.location.x += cx
            if o.data: o.data.name = o.name
        if not only: x += w + .6
        print('PROP %-24s %6d tris  %5.2f x %5.2f x %5.2f  %.1fs' % (n, tri, w, hi[1] - lo[1], hi[2] - lo[2], time.time() - t), flush=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)


def main(category):
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    run(category, a or None)
