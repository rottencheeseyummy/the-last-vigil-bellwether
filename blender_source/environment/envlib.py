"""Shared helpers for the environment generators (The Last Vigil).

Everything is authored in BLENDER world coordinates: x = godot x, y = -godot z, z = godot y.
Wall-local frame used everywhere: x = to the viewer's right, y = INTO the wall, z = up
(so anything "on" the wall sits at negative local y and faces the viewer).
"""
import bpy, bmesh, json, math, os, random, sys
import numpy as np
from math import pi, sin, cos, sqrt, atan2, hypot, radians
from mathutils import Matrix, Vector, noise, geometry
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'assets', 'models', 'environment')
LAYOUT = json.load(open(os.path.join(ROOT, 'resources', 'layout.json'), encoding='utf8'))

CONTRACT = set(('marble_dark_floor marble_white stone_wall stone_floor stone_carved concrete_damp slate_ancient '
  'timber_rot wood_oak wood_panel wood_floor plaster_aged wallpaper_damask tile_checker carpet_runner brass_aged '
  'iron_black iron_rust gold_leaf glass_clear glass_frosted glass_stained velvet_black leather_old paper_old '
  'book_cloth wax ceramic metal_painted rope photo_old screen_crt bulb_warm flame engraving_dark').split()
  + ['painting_%02d' % i for i in range(1, 7)])
WOODS = {'wood_oak', 'wood_panel', 'wood_floor', 'timber_rot'}


# ---------------------------------------------------------------- maths
def V(*a): return Vector(a)
def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def T(x, y, z): return Matrix.Translation((x, y, z))
def Rz(a): return Matrix.Rotation(a, 4, 'Z')
def Rx(a): return Matrix.Rotation(a, 4, 'X')
def Ry(a): return Matrix.Rotation(a, 4, 'Y')
def S(x, y, z): return Matrix.Diagonal((x, y, z, 1))
ID = Matrix.Identity(4)


def wall_frame(origin, into):
    """Matrix: local x = viewer's right, y = into wall, z = up."""
    w = Vector(into).normalized()
    u = w.cross(Vector((0, 0, 1)))
    m = Matrix((u, w, (0, 0, 1))).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


def arch_curve(w, rise, n=10):
    """Two-centred pointed arch, points from (-w/2,0) over (0,rise) to (w/2,0). n segs per half."""
    a = w / 2
    if rise < a * 1.3:  # low arches: keep a distinctly pointed crown (affinely flattened lancet)
        L = [(-a * cos(pi / 2 * i / n), rise * shape_s(cos(pi / 2 * i / n), 1.55)) for i in range(n + 1)]; L[0] = (-a, 0.); L[-1] = (0., rise)
    else:
        c = (rise * rise - a * a) / (2 * a)
        r = c + a
        te = atan2(rise, c)
        L = [(c - r * cos(te * i / n), r * sin(te * i / n)) for i in range(n + 1)]
        L[-1] = (0., rise)
    return L + [(-x, z) for x, z in reversed(L[:-1])]


def arch_loop(w, z0, spring, rise, n=10, cx=0.):
    """Closed outline (list of 2D points, clockwise from bottom-left) of an arched opening."""
    return [(cx - w / 2, z0)] + [(cx + x, spring + z) for x, z in arch_curve(w, rise, n)] + [(cx + w / 2, z0)]


def rect_loop(x0, z0, x1, z1): return [(x0, z0), (x0, z1), (x1, z1), (x1, z0)]


def circle_loop(cx, cz, r, n=16, a0=0.):
    return [(cx + r * cos(a0 + 2 * pi * i / n), cz + r * sin(a0 + 2 * pi * i / n)) for i in range(n)]


def foil_loop(cx, cz, r, foils=4, n=5, a0=pi / 4):
    """Outline of a trefoil / quatrefoil (true lobes meeting in cusps) of overall radius r."""
    k = {3: .5, 4: .46, 5: .4, 6: .36}.get(foils, .3)
    rr = r * k; d = r - rr; half = pi / foils
    q = rr * rr - (d * sin(half)) ** 2
    if q <= 0: rr = d * sin(half) * 1.02; q = rr * rr - (d * sin(half)) ** 2
    t = d * cos(half) + sqrt(q)            # cusp on the bisector (outer intersection)
    t2 = d * cos(half) - sqrt(q)
    ae = atan2(t * sin(half), t * cos(half) - d)
    if foils == 3: ae = min(ae, pi * .8)
    pts = []
    for j in range(foils):
        ax = a0 + 2 * pi * j / foils
        for i in range(n + 1):
            if j and i == 0: continue
            if j == foils - 1 and i == n: continue
            th = lerp(-ae, ae, i / n)
            pts.append((cx + d * cos(ax) + rr * cos(ax + th), cz + d * sin(ax) + rr * sin(ax + th)))
    return pts


def area2(p): return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2


def in_poly(P, loop):
    x, y = P[:, 0], P[:, 1]
    r = np.zeros(len(P), bool)
    L = np.asarray(loop, float)
    for (x1, y1), (x2, y2) in zip(np.roll(L, 1, 0), L):
        if y1 == y2: continue
        c = (y1 > y) != (y2 > y)
        r ^= c & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return r


# ---------------------------------------------------------------- mesh buffer
class Geo:
    def __init__(self, name, sharp=48, wn=True):
        self.name, self.sharp, self.wn = name, sharp, wn
        self.v, self.f, self.m, self.uv = [], [], [], []
        self.w = {}  # vertex index -> forced wetness

    def add(self, verts, faces, mat, uvs=None, M=None, flip=False):
        b = len(self.v)
        if M is not None:
            verts = [M @ Vector(p) for p in verts]
            if M.to_3x3().determinant() < 0: flip = not flip
        self.v.extend((p[0], p[1], p[2]) for p in verts)
        for i, f in enumerate(faces):
            uv = uvs[i] if uvs else None
            if flip:
                f = f[::-1]
                uv = uv[::-1] if uv else None
            self.f.append(tuple(b + k for k in f))
            self.m.append(mat)
            self.uv.append(uv)
        return b

    def tris(self): return sum(len(f) - 2 for f in self.f)


# ---------------------------------------------------------------- primitives
_BOXF = {'-x': (0, -1), '+x': (0, 1), '-y': (1, -1), '+y': (1, 1), '-z': (2, -1), '+z': (2, 1)}


def box(g, lo, hi, mat, bev=.012, skip='', M=None, jit=0., grain=None, rnd=random, uvoff=True):
    """Chamfered box (44 tris). skip: string of faces to leave out, e.g. '-z+y' (then no chamfer strips are lost)."""
    lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
    d = [hi[i] - lo[i] for i in range(3)]
    b = min(bev, min(d) * .45)
    sk = {skip[i:i + 2] for i in range(0, len(skip), 2)}
    if grain is None:
        grain = d.index(max(d)) if mat in WOODS else 2
    o = (rnd.random() * 4, rnd.random() * 4) if uvoff else (0, 0)
    js = {}
    if jit:
        for c in range(8): js[c] = [rnd.uniform(-jit, jit) for _ in range(3)]

    def corner(sx, sy, sz, ax):
        s = (sx, sy, sz)
        p = [hi[i] if s[i] > 0 else lo[i] for i in range(3)]
        if b > 0:
            for i in range(3):
                if i != ax: p[i] -= s[i] * b
        if jit:
            j = js[(sx > 0) + 2 * (sy > 0) + 4 * (sz > 0)]
            p = [p[i] + j[i] for i in range(3)]
        return p
    verts, idx = [], {}

    def vid(s, ax):
        k = (s, ax if b > 0 else 0)
        if k not in idx:
            idx[k] = len(verts); verts.append(corner(*s, ax))
        return idx[k]

    def uvf(f, ax):
        o2 = [i for i in range(3) if i != ax]
        va = grain if grain in o2 else (2 if 2 in o2 else (o2[0] if d[o2[0]] > d[o2[1]] else o2[1]))
        ua = [i for i in o2 if i != va][0]
        return [(verts[k][ua] / 2 + o[0], verts[k][va] / 2 + o[1]) for k in f]
    faces, uvs = [], []
    for name, (ax, sg) in _BOXF.items():
        if name in sk: continue
        a, c = [i for i in range(3) if i != ax]
        q = []
        for sa, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            s = [0, 0, 0]; s[ax] = sg; s[a] = sa; s[c] = sc
            q.append(vid(tuple(s), ax))
        # orientation: a x c = +ax for ax 0,2 ; -ax for 1
        ok = (sg > 0) == (ax != 1)
        q = q if ok else q[::-1]
        faces.append(q); uvs.append(uvf(q, ax))
    if b > 0:
        nm = lambda ax, s: ('+' if s > 0 else '-') + 'xyz'[ax]
        for e in range(3):  # edges parallel to axis e
            a, c = [i for i in range(3) if i != e]
            for sa in (-1, 1):
                for sc in (-1, 1):
                    if nm(a, sa) in sk or nm(c, sc) in sk: continue
                    s0 = [0, 0, 0]; s0[a] = sa; s0[c] = sc
                    s1 = list(s0); s0[e] = -1; s1[e] = 1
                    q = [vid(tuple(s0), a), vid(tuple(s1), a), vid(tuple(s1), c), vid(tuple(s0), c)]
                    faces.append(_orient(verts, q, [s0[i] + s1[i] for i in range(3)])); uvs.append(uvf(faces[-1], a))
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    if nm(0, sx) in sk or nm(1, sy) in sk or nm(2, sz) in sk: continue
                    s = (sx, sy, sz)
                    q = [vid(s, 0), vid(s, 1), vid(s, 2)]
                    faces.append(_orient(verts, q, s)); uvs.append(uvf(faces[-1], 0))
    g.add(verts, faces, mat, uvs, M)


def _orient(verts, q, out):
    a, b, c = (Vector(verts[q[i]]) for i in range(3))
    return q if (b - a).cross(c - a).dot(Vector(out)) >= 0 else q[::-1]


def cbox(g, c, size, mat, bev=.012, **k):
    """box from centre-bottom and size"""
    box(g, (c[0] - size[0] / 2, c[1] - size[1] / 2, c[2]), (c[0] + size[0] / 2, c[1] + size[1] / 2, c[2] + size[2]), mat, bev, **k)


def prism(g, loop, d0, d1, mat, bev=0., M=None, back=False, sidemat=None, rnd=random, uvu=None, sides=True):
    """Extrude a 2D (x,z) outline along local y. Front (viewer side) is at d0 < d1. bev insets the front edge."""
    if area2(loop) < 0: loop = loop[::-1]
    n = len(loop)
    o = (rnd.random() * 4, rnd.random() * 4)
    rings = []
    if bev > 0:
        rings = [(inset(loop, bev), d0), (loop, d0 + bev), (loop, d1)]
    else:
        rings = [(loop, d0), (loop, d1)]
    if not sides: rings = rings[:1]
    verts, faces, uvs = [], [], []
    for L, d in rings: verts += [(x, d, z) for x, z in L]
    uvf = (lambda p: uvu(p[0], p[2])) if uvu else (lambda p: (p[0] / 2 + o[0], p[2] / 2 + o[1]))
    f = list(range(n))  # CCW in x,z seen from -y  => normal -y : x cross z = -y  ok
    faces.append(f); uvs.append([uvf(verts[k]) for k in f])
    mats = [mat]
    arc = [0.]
    for i in range(n): arc.append(arc[-1] + hypot(loop[(i + 1) % n][0] - loop[i][0], loop[(i + 1) % n][1] - loop[i][1]))
    for r in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            q = [r * n + i, (r + 1) * n + i, (r + 1) * n + j, r * n + j]
            faces.append(q); mats.append(sidemat or mat)
            da, db = rings[r][1], rings[r + 1][1]
            uvs.append([(arc[i] / 2 + o[0], da / 2), (arc[i] / 2 + o[0], db / 2), (arc[i + 1] / 2 + o[0], db / 2), (arc[i + 1] / 2 + o[0], da / 2)])
    if back:
        k = (len(rings) - 1) * n
        f = [k + i for i in reversed(range(n))]
        faces.append(f); uvs.append([uvf(verts[q]) for q in f]); mats.append(mat)
    b = len(g.v)
    for m in dict.fromkeys(mats):
        ids = [i for i in range(len(faces)) if mats[i] == m]
        if m == mats[0]: g.add(verts, [faces[i] for i in ids], m, [uvs[i] for i in ids], M)
        else:  # share verts
            fl = M is not None and M.to_3x3().determinant() < 0
            for i in ids:
                ff = faces[i][::-1] if fl else faces[i]; uu = uvs[i][::-1] if fl else uvs[i]
                g.f.append(tuple(b + k for k in ff)); g.m.append(m); g.uv.append(uu)


def inset(loop, d):
    """Inset a CCW polygon by d with mitred corners (clamped)."""
    n = len(loop); out = []
    for i in range(n):
        p0, p1, p2 = Vector(loop[i - 1]), Vector(loop[i]), Vector(loop[(i + 1) % n])
        a, b = (p1 - p0), (p2 - p1)
        if a.length < 1e-7 or b.length < 1e-7: out.append(tuple(p1)); continue
        a.normalize(); b.normalize()
        na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x))
        m = na + nb
        if m.length < 1e-4: m = na
        m.normalize()
        k = d / max(.35, m.dot(na))
        out.append((p1.x + m.x * k, p1.y + m.y * k))
    return out


def sweep(g, path, profile, N, mat, closed=False, caps=True, M=None, side=1, uvscale=.5, rnd=random):
    """Sweep an open or closed profile [(s,n)...] along a planar path. N = plane normal, s axis = T x N * side."""
    P = [Vector(p) for p in path]
    N = Vector(N).normalized()
    # remove duplicate points
    Q = [P[0]]
    for p in P[1:]:
        if (p - Q[-1]).length > 1e-5: Q.append(p)
    if closed and (Q[0] - Q[-1]).length < 1e-5: Q.pop()
    P = Q; n = len(P); k = len(profile)
    seg = lambda i: (P[(i + 1) % n] - P[i % n]).normalized()
    frames = []
    for i in range(n):
        if closed or 0 < i < n - 1:
            t0, t1 = seg(i - 1 if i else n - 1), seg(i)
            s0, s1 = t0.cross(N) * side, t1.cross(N) * side
            m = s0 + s1
            m = s0.copy() if m.length < 1e-4 else m.normalized()
            s = m / max(.3, m.dot(s0))
        else:
            s = (seg(0) if i == 0 else seg(n - 2)).cross(N) * side
        frames.append(s)
    verts = [tuple(P[i] + frames[i] * a + N * b) for i in range(n) for a, b in profile]
    # profile orientation
    A = area2(profile)
    s0 = seg(0).cross(N) * side
    e = None
    for j in range(k - 1):
        dx, dy = profile[j + 1][0] - profile[j][0], profile[j + 1][1] - profile[j][1]
        if hypot(dx, dy) > 1e-6: e = (j, dx, dy); break
    j, dx, dy = e
    out2 = (dy, -dx) if A > 0 else (-dy, dx)
    out = s0 * out2[0] + N * out2[1]
    nrm = seg(0).cross(s0 * dx + N * dy)   # normal of quad (i,j),(i+1,j),(i+1,j+1),(i,j+1)
    fl = nrm.dot(out) < 0
    pl = [0.]
    for j in range(k - 1): pl.append(pl[-1] + hypot(profile[j + 1][0] - profile[j][0], profile[j + 1][1] - profile[j][1]))
    tl = [0.]
    for i in range(n): tl.append(tl[-1] + (P[(i + 1) % n] - P[i]).length)
    ou, ov = rnd.random() * 4, rnd.random() * 4
    faces, uvs = [], []
    for i in range(n if closed else n - 1):
        i2 = (i + 1) % n
        for j in range(k - 1):
            q = [i * k + j, i2 * k + j, i2 * k + j + 1, i * k + j + 1]
            uv = [(pl[j] * uvscale + ou, tl[i] * uvscale + ov), (pl[j] * uvscale + ou, tl[i + 1] * uvscale + ov),
                  (pl[j + 1] * uvscale + ou, tl[i + 1] * uvscale + ov), (pl[j + 1] * uvscale + ou, tl[i] * uvscale + ov)]
            if fl: q, uv = q[::-1], uv[::-1]
            faces.append(q); uvs.append(uv)
    if caps and not closed and k > 2:
        for i, d in ((0, -seg(0)), (n - 1, seg(n - 2))):
            q = [i * k + j for j in range(k)]
            if hypot(profile[0][0] - profile[-1][0], profile[0][1] - profile[-1][1]) < 1e-6: q = q[:-1]
            nn = Vector((0, 0, 0))
            for a in range(len(q)): nn += Vector(verts[q[a - 1]]).cross(Vector(verts[q[a]]))
            c = Vector((0, 0, 0))
            if nn.dot(d) < 0: q = q[::-1]
            faces.append(q); uvs.append([(profile[x % k][0] / 2, profile[x % k][1] / 2) for x in q])
    g.add(verts, faces, mat, uvs, M)


def loft(g, rings, mat, closed=True, cap0=False, cap1=False, M=None, flip=False, uvw=None):
    """Quads between successive rings of equal length. Rings CCW seen from above, going up => outward normals."""
    n = len(rings[0]); verts = [p for r in rings for p in r]
    faces, uvs = [], []
    per = [0.]
    R0 = max(rings, key=lambda r: sum((Vector(r[i]) - Vector(r[i - 1])).length for i in range(n)))
    for i in range(n): per.append(per[-1] + (Vector(R0[(i + 1) % n]) - Vector(R0[i])).length)
    h = [0.]
    for a, b in zip(rings, rings[1:]):
        h.append(h[-1] + max((Vector(a[i]) - Vector(b[i])).length for i in range(0, n, max(1, n // 4))))
    for r in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            faces.append([r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i])
            uvs.append([(per[i] / 2, h[r] / 2), (per[i + 1] / 2, h[r] / 2), (per[i + 1] / 2, h[r + 1] / 2), (per[i] / 2, h[r + 1] / 2)])
    if cap0: faces.append(list(reversed(range(n)))); uvs.append([(verts[i][0] / 2, verts[i][1] / 2) for i in faces[-1]])
    if cap1:
        k = (len(rings) - 1) * n
        faces.append([k + i for i in range(n)]); uvs.append([(verts[i][0] / 2, verts[i][1] / 2) for i in faces[-1]])
    g.add(verts, faces, mat, uvs, M, flip)


def lathe(g, prof, mat, segs=16, M=None, a0=0., a1=2 * pi, cap0=False, cap1=False, sq=1.):
    """prof: [(r,z)...] going up. Rings CCW => outward."""
    full = abs(a1 - a0 - 2 * pi) < 1e-6
    n = segs if full else segs + 1
    rings = [[(r * cos(a0 + (a1 - a0) * i / segs), r * sin(a0 + (a1 - a0) * i / segs) * sq, z) for i in range(n)] for r, z in prof]
    loft(g, rings, mat, full, cap0, cap1, M)


def tube(g, path, r, mat, segs=8, M=None, caps=True):
    """Round pipe along any 3D polyline (parallel-transport frame). r may be a list."""
    P = [Vector(p) for p in path]; n = len(P)
    rr = r if isinstance(r, (list, tuple)) else [r] * n
    t = (P[1] - P[0]).normalized()
    a = t.orthogonal().normalized()
    rings = []
    for i in range(n):
        t1 = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        a = (a - t1 * a.dot(t1)).normalized(); b = t1.cross(a)
        rings.append([tuple(P[i] + (a * cos(2 * pi * k / segs) + b * sin(2 * pi * k / segs)) * rr[i]) for k in range(segs)])
    loft(g, rings, mat, True, caps, caps, M)


def bend(path, r=.12, n=4):
    """Round the corners of a polyline (for pipes)."""
    P = [Vector(p) for p in path]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b = (P[i - 1] - P[i]), (P[i + 1] - P[i])
        k = min(r, a.length * .45, b.length * .45)
        p0, p2 = P[i] + a.normalized() * k, P[i] + b.normalized() * k
        for j in range(n + 1):
            t = j / n; out.append(p0 * (1 - t) ** 2 + P[i] * 2 * t * (1 - t) + p2 * t * t)
    return out + [P[-1]]


def grid(g, fn, nu, nv, mat, flip=False, uv=None, M=None, diag=None):
    """fn(u,v)->3D point, u,v in 0..1"""
    verts = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    W = nu + 1
    if uv is None:
        A = np.array(verts).reshape(nv + 1, W, 3)
        lu = np.zeros((nv + 1, W)); lv = np.zeros((nv + 1, W))
        lu[:, 1:] = np.cumsum(np.linalg.norm(np.diff(A, axis=1), axis=2), 1)
        lv[1:, :] = np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=2), 0)
        mu, mv = lu.mean(0), lv.mean(1)
        uvp = [(mu[i] / 2, mv[j] / 2) for j in range(nv + 1) for i in range(W)]
    else:
        uvp = [uv(i / nu, j / nv) for j in range(nv + 1) for i in range(W)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i
            dd = diag(i, j) if diag else 0
            if dd == 0: faces.append([a, b, c, d])
            elif dd == 1: faces += [[a, b, c], [a, c, d]]
            else: faces += [[a, b, d], [b, c, d]]
    g.add(verts, faces, mat, [[uvp[k] for k in f] for f in faces], M, flip)


def sheet(g, outline, holes, mat, M=None, sp=.8, y=0., jit=0., uv=None, extra=(), bulge=None, flip=False):
    """Flat wall sheet in local x,z with arbitrary holes, facing the viewer (-y). Interior grid of spacing sp for vertex colours."""
    def sub(L):
        out = []
        for i in range(len(L)):
            a, b = L[i], L[(i + 1) % len(L)]
            k = max(1, int(round(hypot(b[0] - a[0], b[1] - a[1]) / sp)))
            out += [(lerp(a[0], b[0], t / k), lerp(a[1], b[1], t / k)) for t in range(k)]
        return out
    loops = [sub(outline)] + [list(h) for h in holes]
    pts, edges = [], []
    for L in loops:
        b = len(pts); n = len(L); pts += L
        edges += [(b + i, b + (i + 1) % n) for i in range(n)]
    xs = [p[0] for p in outline]; zs = [p[1] for p in outline]
    nx, nz = max(1, round((max(xs) - min(xs)) / sp)), max(1, round((max(zs) - min(zs)) / sp))
    G = np.array([(lerp(min(xs), max(xs), i / nx), lerp(min(zs), max(zs), j / nz)) for i in range(1, nx) for j in range(1, nz)] + list(extra), float).reshape(-1, 2)
    if len(G):
        keep = in_poly(G, loops[0])
        for h in loops[1:]: keep &= ~in_poly(G, h)
        E = np.array([(pts[a], pts[b]) for a, b in edges], float)
        A, B = E[:, 0], E[:, 1]; D = B - A; L2 = (D ** 2).sum(1) + 1e-12
        t = np.clip(((G[:, None] - A) * D).sum(2) / L2, 0, 1)
        dist = np.linalg.norm(G[:, None] - (A + t[..., None] * D), axis=2).min(1)
        G = G[keep & (dist > sp * .3)]
        pts += [tuple(p) for p in G]
    vo, _, fo, *_ = geometry.delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5, False)
    P = np.array([tuple(v) for v in vo]); F = np.array(fo)
    C = P[F].mean(1)
    keep = in_poly(C, loops[0])
    for h in loops[1:]: keep &= ~in_poly(C, h)
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    ar = ((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0])
    keep &= np.abs(ar) > 1e-7
    F = F[keep]; ar = ar[keep]
    faces = [list(map(int, f)) if s > 0 else list(map(int, f[::-1])) for f, s in zip(F, ar)]  # CCW in xz -> faces -y
    used = sorted({k for f in faces for k in f}); re = {k: i for i, k in enumerate(used)}
    faces = [[re[k] for k in f] for f in faces]
    verts = [(P[k][0], y + (bulge(P[k][0], P[k][1]) if bulge else 0), P[k][1]) for k in used]
    uvs = [[uv(P[used[k]][0], P[used[k]][1]) for k in f] for f in faces] if uv else None
    g.add(verts, faces, mat, uvs, M, flip)


def ribbon(g, loop, d0, d1, mat, M=None, inward=True, closed=False, div=1):
    """Extrude an (x,z) polyline through local y from d0 to d1: the reveal of an opening. inward: faces look into the hole."""
    A = area2(loop)
    L = list(loop); n = len(L)
    verts, faces, uvs = [], [], []
    arc = [0.]
    for i in range(n): arc.append(arc[-1] + hypot(L[(i + 1) % n][0] - L[i][0], L[(i + 1) % n][1] - L[i][1]))
    for d in range(div + 1): verts += [(x, lerp(d0, d1, d / div), z) for x, z in L]
    for d in range(div):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            q = [d * n + i, d * n + j, (d + 1) * n + j, (d + 1) * n + i]
            y0, y1 = lerp(d0, d1, d / div), lerp(d0, d1, (d + 1) / div)
            u = [(y0 / 2, arc[i] / 2), (y0 / 2, arc[i + 1] / 2), (y1 / 2, arc[i + 1] / 2), (y1 / 2, arc[i] / 2)]
            # CCW loop (A>0): edge dir t, normal of (i,j,j') = t x y ; inside is left of t in (x,z)
            fl = (A > 0) == (not inward)
            if d1 < d0: fl = not fl
            if not fl: q, u = q, u
            else: q, u = q[::-1], u[::-1]
            faces.append(q); uvs.append(u)
    # verify orientation with the first long edge
    k = max(range(n if closed else n - 1), key=lambda i: arc[i + 1] - arc[i])
    a, b = L[k], L[(k + 1) % n]
    left = Vector((-(b[1] - a[1]), 0, b[0] - a[0])) * (1 if A > 0 else -1)
    want = left if inward else -left
    q = faces[k]; nn = (Vector(verts[q[1]]) - Vector(verts[q[0]])).cross(Vector(verts[q[2]]) - Vector(verts[q[0]]))
    if nn.dot(want) < 0: faces = [f[::-1] for f in faces]; uvs = [u[::-1] for u in uvs]
    g.add(verts, faces, mat, uvs, M)


# ---------------------------------------------------------------- profiles  (s = away from the wall/edge, n = other axis)
def cove(x0, y0, x1, y1, n=4, concave=True):
    """quarter ellipse from p0 to p1"""
    r = []
    for i in range(n + 1):
        t = pi / 2 * i / n
        if concave: r.append((x0 + (x1 - x0) * (1 - cos(t)), y0 + (y1 - y0) * sin(t)))
        else: r.append((x0 + (x1 - x0) * sin(t), y0 + (y1 - y0) * (1 - cos(t))))
    return r


def prof_cornice(o=.45, h=.5):
    """(out, up) relative to the wall/ceiling corner. Ends on the ceiling."""
    p = [(0, -h), (.06 * o, -h), (.06 * o, -.9 * h), (.14 * o, -.86 * h)]
    p += cove(.14 * o, -.86 * h, .45 * o, -.42 * h, 5)
    p += [(.52 * o, -.42 * h), (.52 * o, -.34 * h), (.6 * o, -.34 * h)]
    p += cove(.6 * o, -.34 * h, .86 * o, -.12 * h, 4, False)
    p += [(.94 * o, -.12 * h), (.94 * o, -.04 * h), (o, -.04 * h), (o, 0), (0, 0)]
    return p


def prof_base(o=.04, h=.24):
    return [(0, 0), (o, 0), (o, h * .74)] + cove(o, h * .74, o * .45, h * .92, 3) + [(o * .45, h), (0, h)]


def prof_rail(o=.06, h=.09):
    return [(0, 0), (o * .3, 0)] + cove(o * .3, 0, o * .8, h * .5, 3) + [(o, h * .55), (o, h * .85), (o * .8, h), (0, h)]


def prof_casing(w=.16, d=.05):
    """(outward from the opening, towards the viewer)"""
    return [(0, 0), (0, d * .55), (w * .12, d * .7), (w * .22, d * .45), (w * .6, d * .5)] + \
           cove(w * .6, d * .5, w * .8, d, 3, False) + [(w * .97, d), (w, d * .8), (w, 0)]


def prof_gothic(w=.3, d=.2):
    """deep Gothic arch moulding: hollows and rolls. (outward, towards viewer)"""
    p = [(0, -.02)]
    p += cove(0, 0, w * .22, d * .3, 2)
    p += [(w * .22 + w * .16 * (1 - cos(t)), d * .3 + d * .3 * sin(t)) for t in (pi * .3, pi * .7)]
    p += [(w * .56, d * .42)]
    p += cove(w * .56, d * .42, w * .82, d * .95, 2)
    p += [(w * .86, d), (w * .97, d), (w, d * .85), (w, -.02)]
    return p


def prof_rib(w=.16, d=.18):
    """vault rib: s across (symmetric), n = down from the web"""
    h = w / 2
    r = [(-h, -.03), (-h, d * .35), (-h * .6, d * .5), (-h * .55, d * .8), (-h * .2, d)]
    return r + [(-a, b) for a, b in reversed(r)]


def prof_bar(w=.07, d=.08):
    h = w / 2
    return [(-h, 0), (-h, d * .45), (-h * .3, d), (h * .3, d), (h, d * .45), (h, 0)]


# ---------------------------------------------------------------- lettering (own stroke serif capitals)
_K, _t = .15, .065
def _L(x0, y0, x1, y1, w): return ('l', x0, y0, x1, y1, w)
def _A(cx, cy, rx, ry, a0, a1): return ('a', cx, cy, rx, ry, a0, a1)
def _S(*xs, y=0): return [('s', x, y) for x in xs]


GLYPH = {
 'A': (.74, [_L(.05,0,.38,1,_t), _L(.35,1,.67,0,_K), _L(.17,.35,.55,.35,_t)] + _S(.05,.67)),
 'B': (.62, [_L(.13,0,.13,1,_K), _L(.05,.97,.32,.97,_t), _L(.05,.53,.34,.53,_t), _L(.05,.03,.34,.03,_t), _A(.3,.75,.2,.22,90,-90), _A(.33,.28,.23,.25,90,-90)]),
 'C': (.78, [_A(.43,.5,.36,.47,48,312), _L(.68,.7,.68,.92,_t), _L(.68,.08,.68,.3,_t)]),
 'D': (.78, [_L(.13,0,.13,1,_K), _L(.05,.97,.34,.97,_t), _L(.05,.03,.34,.03,_t), _A(.33,.5,.36,.47,90,-90)]),
 'E': (.6, [_L(.13,0,.13,1,_K), _L(.05,.97,.53,.97,_t), _L(.05,.52,.42,.52,_t), _L(.05,.03,.55,.03,_t), _L(.52,.82,.52,1,_t), _L(.54,0,.54,.2,_t), _L(.41,.43,.41,.61,_t)]),
 'F': (.56, [_L(.13,0,.13,1,_K), _L(.05,.97,.53,.97,_t), _L(.05,.5,.42,.5,_t), _L(.52,.8,.52,1,_t), _L(.41,.41,.41,.59,_t)] + _S(.13)),
 'G': (.82, [_A(.43,.5,.36,.47,48,312), _L(.68,.7,.68,.92,_t), _L(.7,.06,.7,.42,_K)] + [('s',.7,.4)]),
 'H': (.8, [_L(.13,0,.13,1,_K), _L(.67,0,.67,1,_K), _L(.13,.52,.67,.52,_t)] + _S(.13,.67) + _S(.13,.67,y=.95)),
 'I': (.28, [_L(.14,0,.14,1,_K)] + _S(.14) + _S(.14,y=.95)),
 'J': (.42, [_L(.28,.18,.28,1,_K), _A(.13,.16,.15,.16,0,-120)] + _S(.28,y=.95)),
 'K': (.76, [_L(.13,0,.13,1,_K), _L(.62,.98,.17,.42,_t), _L(.3,.6,.66,0,_K)] + _S(.13,.66) + _S(.13,.62,y=.95)),
 'L': (.58, [_L(.13,0,.13,1,_K), _L(.05,.03,.54,.03,_t), _L(.53,0,.53,.24,_t)] + _S(.13,y=.95)),
 'M': (.92, [_L(.12,0,.12,1,_t), _L(.13,1,.46,.05,_K), _L(.46,.05,.78,1,_t), _L(.78,0,.78,1,_K)] + _S(.12,.78) + _S(.1,.8,y=.95)),
 'N': (.8, [_L(.12,0,.12,1,_t), _L(.13,1,.67,0,_K), _L(.67,0,.67,1,_t)] + _S(.12) + _S(.1,.67,y=.95)),
 'O': (.86, [_A(.43,.5,.36,.47,0,360)]),
 'P': (.6, [_L(.13,0,.13,1,_K), _L(.05,.97,.32,.97,_t), _L(.13,.47,.32,.47,_t), _A(.3,.72,.22,.25,90,-90)] + _S(.13)),
 'Q': (.86, [_A(.43,.5,.36,.47,0,360), _L(.42,.18,.74,-.14,_K)]),
 'R': (.7, [_L(.13,0,.13,1,_K), _L(.05,.97,.32,.97,_t), _L(.13,.5,.32,.5,_t), _A(.3,.735,.21,.235,90,-90), _L(.32,.5,.62,0,_K)] + _S(.13,.62)),
 'S': (.58, [_A(.29,.74,.2,.23,40,270), _A(.29,.27,.22,.24,90,-140), _L(.46,.76,.46,.96,_t), _L(.09,.04,.09,.24,_t)]),
 'T': (.7, [_L(.03,.97,.67,.97,_t), _L(.35,0,.35,1,_K), _L(.05,.8,.05,1,_t), _L(.65,.8,.65,1,_t)] + _S(.35)),
 'U': (.8, [_L(.14,.32,.14,1,_K), _L(.66,.32,.66,1,_t), _A(.4,.33,.26,.3,180,360)] + _S(.14,.66,y=.95)),
 'V': (.74, [_L(.06,1,.37,0,_K), _L(.37,0,.67,1,_t)] + _S(.06,.67,y=.95)),
 'W': (1.0, [_L(.05,1,.28,0,_K), _L(.28,0,.5,.95,_t), _L(.5,.95,.73,0,_K), _L(.73,0,.94,1,_t)] + _S(.05,.94,y=.95)),
 'X': (.72, [_L(.07,1,.63,0,_K), _L(.63,1,.07,0,_t)] + _S(.07,.63) + _S(.07,.63,y=.95)),
 'Y': (.7, [_L(.05,1,.35,.45,_K), _L(.64,1,.35,.45,_t), _L(.35,0,.35,.47,_K)] + _S(.35) + _S(.05,.64,y=.95)),
 'Z': (.64, [_L(.06,.97,.58,.97,_t), _L(.55,.97,.08,.03,_K), _L(.05,.03,.58,.03,_t), _L(.06,.8,.06,1,_t), _L(.57,0,.57,.2,_t)]),
 '0': (.62, [_A(.31,.5,.23,.47,0,360)]),
 '1': (.4, [_L(.22,0,.22,1,_K), _L(.06,.82,.2,.97,_t)] + _S(.22)),
 '2': (.58, [_A(.28,.72,.2,.25,170,-30), _L(.44,.6,.08,.04,_t), _L(.06,.04,.52,.04,_K * .7), _L(.52,0,.52,.2,_t)]),
 '3': (.56, [_A(.26,.74,.18,.23,150,-90), _A(.26,.27,.21,.24,90,-150)]),
 '4': (.62, [_L(.42,1,.04,.3,_t), _L(.04,.3,.58,.3,_t), _L(.42,0,.42,1,_K)] + _S(.42)),
 '5': (.56, [_L(.12,.97,.48,.97,_K * .7), _L(.12,.52,.12,.97,_t), _A(.26,.3,.21,.28,120,-150)]),
 '6': (.6, [_A(.3,.29,.21,.27,0,360), _A(.48,.4,.39,.56,95,180)]),
 '7': (.56, [_L(.05,.95,.52,.95,_K * .7), _L(.5,.95,.2,0,_K * .9), _L(.05,.78,.05,.98,_t)]),
 '8': (.58, [_A(.29,.75,.17,.22,0,360), _A(.29,.27,.21,.25,0,360)]),
 '9': (.6, [_A(.3,.71,.21,.27,0,360), _A(.12,.6,.39,.56,0,-85)]),
 '-': (.44, [_L(.08,.45,.36,.45,_t * 1.2)]), '.': (.22, [_L(.11,0,.11,.12,.12)]), ' ': (.4, []),
 '&': (.76, [_A(.3,.77,.15,.2,0,360), _A(.28,.27,.22,.24,60,330), _L(.2,.68,.66,0,_K * .8)]),
}


def text_width(s, h, track=.1): return sum(GLYPH[c][0] + track for c in s) * h - track * h


def text(g, s, h, M, mat='engraving_dark', cx=0., z=0., rise=.004, track=.1, y=0., arcn=9, wfit=None, serif=True):
    """Letters as ridged inlay strokes (4 tris per stroke) centred on cx, baseline z, facing -y."""
    if wfit:
        w = text_width(s, h, track)
        sx = min(1., wfit / w)
    else: sx = 1.
    x = cx - text_width(s, h, track) * sx / 2
    y0, y1 = y - .0015, y - .0015 - rise
    vs, fs = [], []

    def stroke(P, W):
        b = len(vs); n = len(P)
        for i in range(n):
            a, c = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
            d = Vector((c[0] - a[0], c[1] - a[1]))
            d.normalize(); q = (-d.y, d.x); w = W[i] / 2
            for k, yy in ((w, y0), (0, y1), (-w, y0)):
                vs.append((x + (P[i][0] + q[0] * k) * h * sx, yy, z + (P[i][1] + q[1] * k) * h))
        for i in range(n - 1):
            for k in (0, 1):
                f = [b + i * 3 + k, b + i * 3 + k + 1, b + i * 3 + k + 4, b + i * 3 + k + 3]
                A, B, C = (Vector(vs[f[t]]) for t in (0, 1, 2))
                fs.append(f if (B - A).cross(C - A).y < 0 else f[::-1])
    for ch in s:
        w, st = GLYPH[ch]
        for e in st:
            if e[0] == 'l': stroke([(e[1], e[2]), (e[3], e[4])], [e[5]] * 2)
            elif e[0] == 's':
                if not serif: continue
                yy = e[2] + .025; stroke([(e[1] - .13, yy), (e[1] + .13, yy)], [.05] * 2)
            else:
                _, cx_, cy, rx, ry, a0, a1 = e
                n = max(3, int(round(abs(a1 - a0) / 360 * arcn * 1.5)))
                aa = [radians(lerp(a0, a1, i / n)) for i in range(n + 1)]
                stroke([(cx_ + rx * cos(a), cy + ry * sin(a)) for a in aa], [lerp(_t, _K, abs(cos(a)) ** 1.3) for a in aa])
        x += (w + track) * h * sx
    if fs: g.add(vs, fs, mat, None, M)


# ---------------------------------------------------------------- compound architecture
def cluster_outline(core, shafts, off=0., n=48):
    """Radial outline of a clustered column. core=(radius, sides or 0) shafts=[(dist, angle, radius)]"""
    pts = []
    for i in range(n):
        a = 2 * pi * i / n
        r = core[0] + off
        if core[1]:
            s = core[1]; k = (a + pi / s) % (2 * pi / s) - pi / s
            r = r / cos(k)
        for d, b, sr in shafts:
            R_ = sr + off; k = a - b; q = R_ * R_ - (d * sin(k)) ** 2
            if q > 0:
                t = d * cos(k) + sqrt(q)
                r = max(r, t)
        pts.append((r * cos(a), r * sin(a)))
    return pts


def cluster_column(g, M, core, shafts, z0, z1, mat, base=.55, cap=.6, n=48, spread=.12, ring=None):
    """Lofted clustered pier with moulded base and bell capitals."""
    O = lambda off, z: [(x, y, z) for x, y in cluster_outline(core, shafts, off, n)]
    b, c = base, cap; s = spread
    rings = [(s * 1.5, 0), (s * 1.5, b * .42), (s * 1.3, b * .47), (s * 1.0, b * .5), (s * 1.1, b * .6), (s * .85, b * .7), (s * .4, b * .74), (s * .3, b * .82), (s * .55, b * .9), (s * .3, b * .97), (0, b)]
    H = z1 - z0
    if ring:
        for zz in ring: rings += [(0, zz - .07), (s * .35, zz - .04), (s * .35, zz + .04), (0, zz + .07)]
    rings += [(0, H - c), (s * .3, H - c + .03), (s * .3, H - c + .07), (0.01, H - c + .1), (s * .15, H - c * .6), (s * .5, H - c * .4), (s * 1.05, H - c * .3), (s * 1.1, H - c * .26),
              (s * .8, H - c * .22), (s * 1.2, H - c * .16), (s * 1.5, H - c * .12), (s * 1.5, H)]
    loft(g, [O(o, z0 + z) for o, z in rings], mat, True, False, True, M)


def shape_s(t, k=1.9):
    """normalised pointed-arch height for |t| in 0..1 (0 = centre, 1 = springing)"""
    # two-centred arch of half width 1 and rise k
    c = (k * k - 1) / 2; r = c + 1
    return sqrt(max(0, r * r - (c + t) ** 2)) / k


def groin_vault(gw, gr, x0, x1, y0, y1, zs, h, mat='stone_wall', rib='stone_carved', n=8, k=1.35, ribw=.17, ribd=.17, boss=True, sag=None):
    """Pointed groin vault over a rectangular bay; zs springing, h rise. gw webs, gr ribs."""
    cx, cy, a, b = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    # parameter spacing denser near springing
    par = [sin(pi / 2 * i / n) for i in range(n + 1)]
    P = [-p for p in reversed(par[1:])] + par
    N = 2 * n
    H = lambda u, v: zs + h * shape_s(min(abs(u), abs(v)), k)

    def fn(u, v):
        uu, vv = P[int(round(u * N))], P[int(round(v * N))]
        z = H(uu, vv)
        if sag: z += sag(cx + a * uu, cy + b * vv)
        return (cx + a * uu, cy + b * vv, z)
    grid(gw, fn, N, N, mat, flip=True, diag=lambda i, j: 1 if (i < n) == (j < n) else 2)
    # diagonal ribs
    m = n
    for sx in (1, -1):
        path = []
        for i in range(-m, m + 1):
            t = sin(pi / 2 * i / m)
            path.append((cx + a * t * sx, cy + b * t, zs + h * shape_s(abs(t), k)))
        d = Vector((a * sx, b, 0)).normalized(); nn = Vector((-d.y, d.x, 0))
        rib_sweep(gr, path, nn, ribw, ribd, rib)
    if boss:
        lathe(gr, [(0.02, -ribd - .13), (.09, -ribd - .12), (.15, -ribd - .06), (.13, -ribd - .02), (.2, -ribd + .02), (.2, 0)], rib, 10, T(cx, cy, zs + h * shape_s(0, k)))


def rib_sweep(g, path, planeN, w, d, mat):
    """rib following a curve in a vertical plane with normal planeN; hangs d below the curve"""
    pr = prof_rib(w, d)
    P = [Vector(p) for p in path]; N = Vector(planeN).normalized()
    # sweep frame wants s axis = T x N; we need n' = plane normal across and s' = below. Swap the roles.
    s = (P[1] - P[0]).normalized().cross(N)
    prof = [(b, a) for a, b in pr]
    side = 1 if s.z < 0 or (abs(s.z) < 1e-6) else -1
    # decide with the middle of the arch: below the crown = -z
    mid = len(P) // 2
    s = (P[mid] - P[mid - 1]).normalized().cross(N)
    side = 1 if s.z < 0 else -1
    sweep(g, P, prof, N, mat, side=side, caps=False)


def arch_rib(g, M, w, zs, rise, mat, rw=.3, rd=.25, n=8, cx=0., y=0., k=None):
    """transverse arch rib in the local x,z plane"""
    pts = arch_curve(w, rise, n) if k is None else [(sx * w / 2, rise * shape_s(abs(sx), k)) for sx in [sin(pi / 2 * i / n) for i in range(-n, n + 1)]]
    path = [M @ Vector((cx + x, y, zs + z)) for x, z in pts]
    N = (M.to_3x3() @ Vector((0, 1, 0)))
    rib_sweep(g, path, N, rw, rd, mat)


def casing(g, M, x0, x1, z0, z1, mat, w=.16, d=.05, plinth=True, head=True, y=0.):
    """Door architrave on the wall face around a rectangular hole."""
    path = [(x1, y, z0), (x1, y, z1), (x0, y, z1), (x0, y, z0)]
    sweep(g, path, prof_casing(w, d), (0, -1, 0), mat, M=M, side=_side_out(path, (0, -1, 0), ((x0 + x1) / 2, y, (z0 + z1) / 2)))
    if plinth:
        for a, b in ((x0 - w - .012, x0), (x1, x1 + w + .012)):
            box(g, (a, y - d - .015, z0), (b, y + .0, z0 + .26), mat, .008, '+y-z', M=M)
    if head:
        h = z1 + w
        pr = [(0, 0), (d + .01, 0), (d + .01, .05)] + cove(d + .01, .05, d + .07, .11, 3) + [(d + .085, .115), (d + .085, .15), (0, .17)]
        a, b = x0 - w - .03, x1 + w + .03
        moulding(g, M, a, b, h, pr, mat, y=y)


def _side_out(path, N, centre):
    P = [Vector(p) for p in path]; t = (P[1] - P[0]).normalized(); s = t.cross(Vector(N))
    return 1 if s.dot((P[0] + P[1]) / 2 - Vector(centre)) > 0 else -1


def moulding(g, M, x0, x1, z, prof, mat, y=0., caps=True, ret=True):
    """Straight horizontal moulding on a wall; profile (out,up); ends returned to the wall with caps."""
    # path +x, N = +z : s = x cross z = -y = out into the room
    sweep(g, [(x0, y, z), (x1, y, z)], prof, (0, 0, 1), mat, caps=caps, M=M)


def ring_moulding(g, rect, z, prof, mat, y=0.):
    """Moulding around the inside of a rectangle (x0,y0,x1,y1); profile (out into room, up)."""
    x0, y0, x1, y1 = rect
    path = [(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)]
    sweep(g, path, prof, (0, 0, 1), mat, closed=True, side=1)  # T=+y x z = +x : into room


def frame_loop(g, loop, prof, mat, M=None, y=0., outward=True):
    """Moulding following a closed or open (x,z) loop on a wall. outward: s axis grows away from the loop centre."""
    c = (sum(p[0] for p in loop) / len(loop), y, sum(p[1] for p in loop) / len(loop))
    path = [(x, y, z) for x, z in loop]
    sd = _side_out(path, (0, -1, 0), c)
    sweep(g, path, prof, (0, -1, 0), mat, closed=True, side=sd if outward else -sd, M=M)


def frame_path(g, pts, prof, mat, centre, M=None, y=0., outward=True, caps=True):
    path = [(x, y, z) for x, z in pts]
    sd = _side_out(path, (0, -1, 0), (centre[0], y, centre[1]))
    sweep(g, path, prof, (0, -1, 0), mat, side=sd if outward else -sd, M=M, caps=caps)


def panel(g, M, x0, z0, x1, z1, mat, y=0., d=.03, stile=0., field=.05, bead=None):
    """Raised-and-fielded panel sunk behind a bead: bead frame + bevelled field."""
    pr = [(0, 0), (0, .012), (.012, .02), (.024, .016), (.03, .004), (.03, 0)]
    frame_loop(g, rect_loop(x0, z0, x1, z1), [(-a, b) for a, b in pr], bead or mat, M, y)
    a = .045
    L0, L1 = rect_loop(x0 + a, z0 + a, x1 - a, z1 - a), rect_loop(x0 + a + field, z0 + a + field, x1 - a - field, z1 - a - field)
    if x1 - x0 < 2 * (a + field) + .02 or z1 - z0 < 2 * (a + field) + .02: return
    vs = [(x, y - .001, z) for x, z in L0] + [(x, y - .018, z) for x, z in L1] + [(x, y - .022, z) for x, z in rect_loop(x0 + a + field + .004, z0 + a + field + .004, x1 - a - field - .004, z1 - a - field - .004)]
    fs = []
    for r in (0, 4):
        for i in range(4):
            j = (i + 1) % 4; fs.append([r + i, r + 4 + i, r + 4 + j, r + j])
    fs.append([8, 9, 10, 11])
    fs = [_orient(vs, f, (0, -1, 0)) for f in fs]
    o = random.random() * 3
    g.add(vs, fs, mat, [[(vs[k][0] / 2 + o, vs[k][2] / 2 + o) for k in f] for f in fs], M)


def tracery(g, M, w, sill, spring, rise, mat='stone_carved', glass='glass_clear', y=.1, lights=2, bar=.09, depth=.1, blind=False, unique=False, gg=None, n=8, foil=True, back=True):
    """Gothic window filling: outer bar, mullions, sub-arches and an oculus with foils. Local x centred on 0."""
    loop = arch_loop(w, sill, spring, rise, n)
    pb = prof_bar(bar, depth)
    c = (0, (sill + spring) / 2)
    frame_loop(g, inset(loop[::-1] if area2(loop) < 0 else loop, bar * .4), pb, mat, M, y)
    lw = w / lights
    for i in range(1, lights):
        x = -w / 2 + lw * i
        sweep(g, [(x, y, sill), (x, y, spring + (rise * .15 if lights == 2 else 0))], pb, (0, -1, 0), mat, M=M, caps=False)
    r2 = min(rise * .5, lw * .95)
    for i in range(lights):
        x = -w / 2 + lw * (i + .5)
        pts = [(x + a, spring + b - .02) for a, b in arch_curve(lw, r2, 5)]
        frame_path(g, pts, pb, mat, (x, spring), M, y, caps=False)
    if foil:
        R_ = w * .2 if lights > 1 else w * .25
        cz = spring + rise * .56
        frame_loop(g, circle_loop(0, cz, R_, 16), prof_bar(bar * .8, depth * .9), mat, M, y)
        frame_loop(g, foil_loop(0, cz, R_ * .86, 4, 4), prof_bar(bar * .5, depth * .6), mat, M, y)
    if back:
        G = gg or g
        x0, z0, z1 = -w / 2, sill, spring + rise
        uv = (lambda x, z: ((x - x0) / w, (z - z0) / (z1 - z0))) if unique else None
        sheet(G, loop, [], glass, M, sp=1.2, y=y + .012, uv=uv)


def finial(g, M, s, mat='stone_carved'):
    lathe(g, [(.045 * s, 0), (.05 * s, .05 * s), (.03 * s, .09 * s), (.03 * s, .16 * s), (.09 * s, .24 * s), (.1 * s, .3 * s), (.045 * s, .38 * s), (.03 * s, .42 * s), (.05 * s, .47 * s), (.02 * s, .56 * s), (.002, .62 * s)], mat, 8, M)


def rock(g, M, size, mat, rnd, n=1):
    """Irregular boulder / rubble piece"""
    box(g, (-size[0] / 2, -size[1] / 2, -size[2] / 2), (size[0] / 2, size[1] / 2, size[2] / 2), mat, min(size) * .16 if min(size) > .12 else 0, M=M, jit=min(size) * .16, rnd=rnd)


# ---------------------------------------------------------------- room container
class Room:
    def __init__(self, rid, dirt=1., wet=0., wear=1., seed=1):
        self.id = rid; self.geos = {}; self.cols = {}; self.marks = []; self.count = {}; self.zones = []
        self.dirt, self.wet, self.wear = dirt, wet, wear
        self.rnd = random.Random(seed); random.seed(seed)
        self.L = LAYOUT['rooms'].get(rid)
        self.floor = lambda x, y: (self.L or {}).get('floor', 0)
        self.wetspots = []; self.vc_hook = None; self.fname = 'room_' + rid; self.lights = []; self.cams = []

    def g(self, name, **k):
        if name not in self.geos: self.geos[name] = Geo(name, **k)
        return self.geos[name]

    def col(self, name, lo, hi, M=None):
        """collision box"""
        if name not in self.cols: self.cols[name] = Geo(name)
        box(self.cols[name], lo, hi, 'stone_wall', 0, M=M, uvoff=False)

    def colmesh(self, name, verts, faces, M=None):
        if name not in self.cols: self.cols[name] = Geo(name)
        self.cols[name].add(verts, faces, 'stone_wall', None, M)

    def mk(self, kind, pos, face=None, **info):
        """marker. face = direction it looks at (into the room), Blender coords"""
        self.count[kind] = self.count.get(kind, 0) + 1
        self.marks.append(dict(name='mk_%s_%02d' % (kind, self.count[kind]), kind=kind, p=tuple(pos), face=tuple(face) if face else None, info=info))

    def zone(self, name, x0, x1, y0, y1, z, note=''):
        self.zones.append(dict(name=name, x=[round(x0, 3), round(x1, 3)], z=[round(-y1, 3), round(-y0, 3)], floor=z, note=note))


GD = lambda p: [round(p[0], 4), round(p[2], 4) + 0., round(-p[1], 4) + 0.]


def opening(name, rid=None):
    o = LAYOUT['openings'][name]; gx, gy, gz = o['pos']
    return dict(x=gx, y=-gz, z=gy, w=o['w'], h=o['h'], n=o['normal'])


def hole_local(M, name):
    """opening as local (x0,z0,x1,z1) for a wall matrix M"""
    o = opening(name); p = M.inverted() @ Vector((o['x'], o['y'], o['z']))
    return (p.x - o['w'] / 2, p.z, p.x + o['w'] / 2, p.z + o['h'])


def wall_bands(R, g, M, length, bands, holes=(), sp=.8, reveal=.2, revmat=None, threshold='stone_floor', arch_holes=()):
    """bands: [(z0,z1,mat,y)], holes: rect (x0,z0,x1,z1) cut with a reveal; arch_holes: loops cut without reveal."""
    for z0, z1, mat, y in bands:
        outline = rect_loop(0, z0, length, z1)
        hs = []
        # doors touching the bottom become notches of the outline
        notch = sorted([h for h in holes if h[1] <= z0 + 1e-6 and h[3] > z0 + 1e-6], key=lambda h: h[0])
        full = [h for h in notch if h[3] >= z1 - 1e-6]
        part = [h for h in notch if h[3] < z1 - 1e-6]
        inner = [h for h in holes if h[1] > z0 + 1e-6 and h[1] < z1 and h[3] < z1 - 1e-6]
        # split at full-height gaps
        xs = [0.] + [c for h in full for c in (h[0], h[2])] + [length]
        for a, b in zip(xs[::2], xs[1::2]):
            if b - a < 1e-4: continue
            out = [(a, z0), (a, z1), (b, z1), (b, z0)]
            for h in sorted([h for h in part if a - 1e-6 <= h[0] and h[2] <= b + 1e-6], key=lambda h: -h[0]):
                out += [(h[2], z0), (h[2], h[3]), (h[0], h[3]), (h[0], z0)]
            ah = [L for L in arch_holes if min(p[0] for p in L) > a and max(p[0] for p in L) < b and min(p[1] for p in L) > z0 and max(p[1] for p in L) < z1]
            sheet(g, out, [rect_loop(*h) for h in inner if a < h[0] and h[2] < b] + ah, mat, M, sp, y)
    for h in holes:
        door = h[1] <= bands[0][0] + 1e-6
        y0 = min(b[3] for b in bands)
        loop = [(h[0], h[1]), (h[0], h[3]), (h[2], h[3]), (h[2], h[1])]
        if door:
            _reveal(g, loop, y0, reveal, revmat or bands[-1][2], M, False)
            if threshold:
                vs = [(h[0], y0, h[1]), (h[2], y0, h[1]), (h[2], reveal, h[1]), (h[0], reveal, h[1])]
                g.add(vs, [[0, 1, 2, 3]], threshold, [[(p[0] / 2, p[1] / 2) for p in vs]], M)
        else: _reveal(g, loop, y0, reveal, revmat or bands[-1][2], M, True)


def _reveal(g, loop, y0, y1, mat, M, closed):
    ribbon(g, loop, y0, y1, mat, M, True, closed)


def gaps(length, holes, pad=0.):
    """intervals of 0..length not covered by holes (each (x0,..,x1..))"""
    r, x = [], 0.
    for h in sorted(holes, key=lambda h: h[0]):
        if h[0] - pad > x + 1e-3: r.append((x, h[0] - pad))
        x = max(x, h[2] + pad)
    if x < length - 1e-3: r.append((x, length))
    return r


def col_wall(R, name, M, length, z0, z1, holes=(), th=.35, y=0.):
    """collision for a wall with rectangular door holes"""
    for a, b in gaps(length, [h for h in holes if h[1] <= z0 + .3]): R.col(name, (a, y, z0), (b, y + th, z1), M)
    for h in holes:
        if h[3] < z1: R.col(name, (h[0], y, h[3]), (h[2], y + th, z1), M)


# ---------------------------------------------------------------- finalise: mesh, uv, normals, vertex colour, markers, export
def preview_material(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    base = dict(marble_dark_floor=(.045, .045, .05, .18), marble_white=(.55, .53, .49, .3), stone_wall=(.21, .2, .18, .85), stone_floor=(.17, .165, .155, .7),
      stone_carved=(.29, .275, .245, .75), concrete_damp=(.2, .2, .195, .8), slate_ancient=(.085, .09, .1, .6), timber_rot=(.09, .065, .045, .9), wood_oak=(.13, .065, .03, .45),
      wood_panel=(.085, .04, .02, .4), wood_floor=(.12, .065, .035, .5), plaster_aged=(.42, .38, .31, .9), wallpaper_damask=(.09, .1, .075, .8), tile_checker=(.3, .3, .28, .4),
      carpet_runner=(.13, .02, .025, .95), brass_aged=(.42, .28, .1, .4), iron_black=(.03, .03, .032, .5), iron_rust=(.13, .055, .03, .8), gold_leaf=(.7, .45, .12, .3),
      glass_clear=(.02, .025, .035, .05), glass_frosted=(.5, .55, .55, .4), glass_stained=(.05, .09, .2, .2), velvet_black=(.012, .011, .013, .95), rope=(.2, .15, .09, .9),
      metal_painted=(.12, .16, .14, .5), ceramic=(.6, .6, .56, .2), engraving_dark=(.015, .013, .012, .6), wax=(.7, .62, .45, .5), bulb_warm=(1, .7, .4, .3)).get(name, (.3, .3, .3, .7))
    nt = m.node_tree; nt.nodes.clear()
    N = nt.nodes.new; Lk = nt.links.new
    out = N('ShaderNodeOutputMaterial'); b = N('ShaderNodeBsdfPrincipled'); Lk(b.outputs[0], out.inputs[0])
    vc = N('ShaderNodeVertexColor'); vc.layer_name = 'Col'; sep = N('ShaderNodeSeparateColor'); Lk(vc.outputs[0], sep.inputs[0])
    uv = N('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 9; ns.inputs['Detail'].default_value = 9; ns.inputs['Roughness'].default_value = .65; Lk(uv.outputs[0], ns.inputs[0])
    ramp = N('ShaderNodeMapRange'); ramp.inputs[1].default_value = .3; ramp.inputs[2].default_value = .7; ramp.inputs[3].default_value = .6; ramp.inputs[4].default_value = 1.35; Lk(ns.outputs[0], ramp.inputs[0])
    dirt = N('ShaderNodeMapRange'); dirt.inputs[3].default_value = .3; dirt.inputs[4].default_value = 1; Lk(sep.outputs[0], dirt.inputs[0])
    wear = N('ShaderNodeMapRange'); wear.inputs[3].default_value = 1.7; wear.inputs[4].default_value = 1; Lk(sep.outputs[2], wear.inputs[0])
    m1 = N('ShaderNodeMath'); m1.operation = 'MULTIPLY'; Lk(ramp.outputs[0], m1.inputs[0]); Lk(dirt.outputs[0], m1.inputs[1])
    m2 = N('ShaderNodeMath'); m2.operation = 'MULTIPLY'; Lk(m1.outputs[0], m2.inputs[0]); Lk(wear.outputs[0], m2.inputs[1])
    tint = N('ShaderNodeVectorMath'); tint.operation = 'SCALE'; tint.inputs[0].default_value = base[:3]; Lk(m2.outputs[0], tint.inputs['Scale']); Lk(tint.outputs[0], b.inputs['Base Color'])
    rg = N('ShaderNodeMapRange'); rg.inputs[3].default_value = .08; rg.inputs[4].default_value = base[3]; Lk(sep.outputs[1], rg.inputs[0]); Lk(rg.outputs[0], b.inputs['Roughness'])
    if name in ('brass_aged', 'gold_leaf', 'iron_black', 'iron_rust'): b.inputs['Metallic'].default_value = .85
    if name in ('stone_wall',):  # suggest masonry in previews only
        br = N('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = .42; br.inputs['Row Height'].default_value = .19; br.inputs['Mortar Size'].default_value = .006
        Lk(uv.outputs[0], br.inputs[0])
        bp0 = N('ShaderNodeBump'); bp0.invert = True; bp0.inputs['Distance'].default_value = .02; bp0.inputs['Strength'].default_value = .8; Lk(br.outputs['Fac'], bp0.inputs['Height'])
    else: bp0 = None
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25 if 'glass' not in name else 0; bp.inputs['Distance'].default_value = .02; Lk(ns.outputs[0], bp.inputs['Height'])
    if bp0: Lk(bp0.outputs[0], bp.inputs['Normal'])
    Lk(bp.outputs[0], b.inputs['Normal'])
    if name == 'glass_stained':
        b.inputs['Emission Color'].default_value = (.08, .14, .4, 1); b.inputs['Emission Strength'].default_value = .25
    if name == 'glass_clear':
        b.inputs['Emission Color'].default_value = (.05, .08, .16, 1); b.inputs['Emission Strength'].default_value = .12
    return m


def _mesh(geo):
    me = bpy.data.meshes.new(geo.name)
    me.from_pydata(geo.v, [], geo.f)
    names = list(dict.fromkeys(geo.m))
    for n in names:
        assert n in CONTRACT, n
        me.materials.append(preview_material(n))
    ix = {n: i for i, n in enumerate(names)}
    me.polygons.foreach_set('material_index', [ix[m] for m in geo.m])
    # uv
    nl = len(me.loops); lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
    nf = len(me.polygons); fn = np.empty(nf * 3); me.polygons.foreach_get('normal', fn); fn = fn.reshape(-1, 3)
    tot = np.empty(nf, np.int32); me.polygons.foreach_get('loop_total', tot)
    lf = np.repeat(np.arange(nf), tot)
    co = np.array(geo.v)[lv]; ax = np.abs(fn).argmax(1)[lf]
    uv = np.where((ax == 0)[:, None], co[:, [1, 2]], np.where((ax == 1)[:, None], co[:, [0, 2]], co[:, [0, 1]])) / 2
    k = 0
    has = np.array([u is not None for u in geo.uv])
    if has.any():
        flat = np.array([c for u in geo.uv if u is not None for c in u], float)
        uv[has[lf]] = flat
    me.uv_layers.new(name='UVMap').uv.foreach_set('vector', uv.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(nf, bool))
    me.set_sharp_from_angle(angle=radians(geo.sharp))
    return me


def fbm(p, s, seed=0.): return noise.noise(Vector((p[0] * s + seed, p[1] * s - seed, p[2] * s))) * .65 + noise.noise(Vector((p[0] * s * 2.7 - seed, p[1] * s * 2.7, p[2] * s * 2.7 + seed))) * .35


def paint(R, objs):
    allv, allf = [], []
    for o in objs:
        b = len(allv); allv += [tuple(v.co) for v in o.data.vertices]; allf += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    bvh = BVHTree.FromPolygons(allv, allf)
    rnd = random.Random(5); dirs = []
    for i in range(10):  # cosine-ish hemisphere (local z = normal)
        u, a = (i + .5) / 10, i * 2.399963
        r = sqrt(u) * .95; dirs.append((r * cos(a), r * sin(a), sqrt(1 - r * r)))
    for o in objs:
        me = o.data; n = len(me.vertices); geo = o['_g']
        co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        no = np.empty(n * 3); me.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
        # convexity
        nl = len(me.loops); lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
        nf = len(me.polygons); fc = np.empty(nf * 3); me.polygons.foreach_get('center', fc); fc = fc.reshape(-1, 3)
        tot = np.empty(nf, np.int32); me.polygons.foreach_get('loop_total', tot); lf = np.repeat(np.arange(nf), tot)
        d = co[lv] - fc[lf]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        c = (d * no[lv]).sum(1); cx = np.zeros(n); cnt = np.zeros(n); np.add.at(cx, lv, c); np.add.at(cnt, lv, 1); cx /= np.maximum(cnt, 1)
        cols = np.ones((n, 4), np.float32)
        for i in range(n):
            p, nn = Vector(co[i]), Vector(no[i])
            t = nn.orthogonal(); t.normalize(); bt = nn.cross(t); q = p + nn * .012; occ = 0.
            for a, b, z in dirs:
                h = bvh.ray_cast(q, t * a + bt * b + nn * z, .7)
                if h[3] is not None: occ += 1 - h[3] / .7 * .6
            occ /= 10
            h = p.z - R.floor(p.x, p.y)
            n1, n2 = fbm(p, .45, 3.1), fbm(p, 1.9, 7.7)
            foot = math.exp(-max(h, 0) / .35) * (.55 + .5 * n1)
            dirt = R.dirt * (occ * 1.0 + foot * .6 + max(0, n1) * .45 + .12 * n2)
            wet = R.wet * (clamp(.45 + 1.5 * n1) * .55 * math.exp(-max(h, 0) / 1.1) + max(0, n2 + n1 - .25) * .7)
            for (wx, wy, wr, ws) in R.wetspots:
                dd = hypot(p.x - wx, p.y - wy)
                if h < .35 and dd < wr * 1.6: wet = max(wet, ws * clamp((1.6 - dd / wr) / .7))
            wear = R.wear * clamp(cx[i] * 2.2 - .15) * (.35 + .65 * math.exp(-max(h - 1, 0) / 1.4)) * clamp(.55 + 1.4 * n2)
            if R.vc_hook: dirt, wet, wear = R.vc_hook(geo, p, nn, dirt, wet, wear)
            cols[i, 0] = 1 - clamp(dirt, 0, .95); cols[i, 1] = 1 - clamp(wet); cols[i, 2] = 1 - clamp(wear)
        at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', cols.ravel())
        me.color_attributes.active_color = at; me.color_attributes.render_color_index = 0


def finish(R, blend=True, export=True):
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    objs = []
    for name, geo in R.geos.items():
        if not geo.f: continue
        o = bpy.data.objects.new(R.id + '_' + name, _mesh(geo)); sc.collection.objects.link(o)
        o['_g'] = name; objs.append(o)
        if geo.wn:
            m = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 60
    paint(R, objs)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.modifiers:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
            old = o.data; nm = old.name; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old); me.name = o.name
            me.color_attributes.active_color = me.color_attributes['Col']
        del o['_g']
    ex = list(objs)
    for name, geo in R.cols.items():
        me = bpy.data.meshes.new(name); me.from_pydata(geo.v, [], geo.f)
        # Trimesh collision is solid from the front only, so every closed box has to face outward.
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('%s_%s-colonly' % (R.id, name), me); sc.collection.objects.link(o); o.hide_render = True; o.display_type = 'WIRE'; ex.append(o)
    ml = []
    for m in R.marks:
        e = bpy.data.objects.new(m['name'], None); e.empty_display_size = .15; e.location = m['p']
        if m['face']:
            d = Vector(m['face']).normalized(); e.rotation_euler = (0, 0, atan2(d.x, -d.y))
        sc.collection.objects.link(e); ex.append(e)
        r = dict(name=m['name'], room=R.id, kind=m['kind'], position=GD(m['p']))
        if m['face']: r['facing'] = GD(m['face'])
        r.update(m['info']); ml.append(r)
    os.makedirs(os.path.join(HERE, 'markers'), exist_ok=True)
    if R.L: json.dump(dict(room=R.id, markers=ml, free_floor_zones=R.zones), open(os.path.join(HERE, 'markers', R.id + '.json'), 'w'), indent=1)
    tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs}
    print('TRIS', R.id, sum(tris.values()), {k[len(R.id) + 1:]: v for k, v in sorted(tris.items(), key=lambda a: -a[1])})
    sc['cams'] = json.dumps(R.cams); sc['prelights'] = json.dumps(R.lights)
    bpy.context.view_layer.update()
    if export:
        for o in bpy.data.objects: o.select_set(o in ex)
        gltf(os.path.join(OUT, R.fname + '.glb'))
    if blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, R.fname + '.blend'), compress=True)


def gltf(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_image_format='NONE',
        export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_extras=False, export_lights=False, export_cameras=False, export_animations=False, export_tangents=False)
