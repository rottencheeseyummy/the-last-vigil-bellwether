"""Shared furniture sub-assemblies."""
from proplib import *


def tuft_pad(w, h, depth, mat, a=.13, b=.17, nu=26, nv=26, outline=None, buttons=True, seed=0):
    """Deep-buttoned pad in XY (z up). outline(v)->half width factor."""
    ol = outline or (lambda v: 1.0)

    def z(x, y, u, v):
        s = 2 * u - 1; t = 2 * v - 1
        e = max(0, (1 - abs(s) ** 7) * (1 - abs(t) ** 7)) ** .45
        p = x / a + (y - h / 2) / b; q = x / a - (y - h / 2) / b
        k = abs(sin(pi * p) * sin(pi * q)) ** .42
        pit = math.exp(-((sin(pi * p) ** 2 + sin(pi * q) ** 2) / .10))
        return depth * e * (.50 + .50 * k - .24 * pit) + noise.noise((x * 7, y * 7, seed)) * .004

    def fn(u, v):
        x = (2 * u - 1) * w / 2 * ol(v); y = v * h
        return (x, y, z(x, y, u, v))
    g = grid(nu, nv, fn, mat)
    if buttons:
        n = int(w / a) + 2
        for i in range(-n, n + 1):
            for j in range(-n * 2, n * 2 + 1):
                x = (i + j) * a / 2; y = h / 2 + (i - j) * b / 2; v = y / h
                if .08 < v < .94 and abs(x) < w / 2 * ol(v) * .86:
                    g += ball(.009, mat, 8, at=(x, y, z(x, y, (x / (w / 2 * ol(v)) + 1) / 2, v) + .003), sz=.6)
    return g


def cabriole(x, y, h, out, mat, r=.034, foot=True):
    """S-curved leg, knee pushed towards `out` (unit xy)."""
    ox, oy = out; L = math.hypot(ox, oy); ox /= L; oy /= L
    P = [(x, y, h), (x + ox * .035, y + oy * .035, h * .80), (x + ox * .022, y + oy * .022, h * .50), (x + ox * .008, y + oy * .008, h * .22), (x + ox * .03, y + oy * .03, h * .055)]
    g = tube(P, [r * .95, r * 1.12, r * .72, r * .50, r * .62], mat, 10, smooth=4)
    if foot:
        g += lathe(prof([('p', r * .5), ('b', r * .55, r * .45, h * .10)]), mat, 10, at=(x + ox * .034, y + oy * .034, 0))
        l = leaf(h * .42, r * 2.0, mat, curl=.12, nu=4, nv=6); l.rot('X', -90)  # hangs down from the knee, face towards -Y
        l.rot('X', 8).mv(0, -r * .55, 0).rot('Z', math.degrees(math.atan2(oy, ox)) + 90).mv(x + ox * .024, y + oy * .024, h * .98); g += l
    return g


def turned_leg(h, r, mat, seg=14, sq=True, style=0):
    """Turned leg from the floor to h; square block at the top."""
    k = h * .18 if sq else 0
    a = h - k
    pr = prof([('p', r * .45), ('b', r * .45, r * .25, a * .05), ('l', r * .42, a * .02), ('v', [(r * .5, a * .1), (r * .72, a * .33), (r * .86, a * .18)]), ('l', r * .6, a * .015),
               ('b', r * .6, r * .4, a * .05), ('l', r * .6, a * .012), ('c', r * .95, a * .06), ('b', r * .8, r * .25, a * .045), ('l', r * .62, a * .012), ('v', [(r * .95, a * .09), (r * .7, a * .07)]), ('l', r * .9, a * .031)], seg=3)
    s = a / pr[-1][1]; pr = [(p, z * s) for p, z in pr]
    g = lathe(pr, mat, seg)
    if sq: g += cbx(r * 2, r * 2, k, mat, .004, (0, 0, a - .001))
    return g


def dead_bloom(r, seed=0, mat='paper_old', petals=9):
    rn = random.Random(seed); g = Geo()
    for i in range(petals):
        l = r * rn.uniform(.75, 1.15); w = r * rn.uniform(.7, 1.0); cu = rn.uniform(.5, 1.6); tw = rn.uniform(-.5, .5)

        def fn(u, v):
            s = 2 * u - 1; a = v * cu
            return (s * w / 2 * sin(pi * min(1, .15 + v * .8)) + tw * v * r * .3, l * sin(a) / cu, l * (1 - cos(a)) / cu + abs(s) * w * .22 + .1 * r * sin(5 * s + i) * v)
        p = grid(2, 3, fn, mat); g += shell(p, r * .02).rot('X', rn.uniform(5, 60)).rot('Z', i * 137.5)
    g += ball(r * .3, 'timber_rot', 6, at=(0, 0, r * .06))
    return g


def dead_leaf(L, seed=0, mat='timber_rot'):
    rn = random.Random(seed); c = rn.uniform(.6, 1.6)

    def fn(u, v):
        s = 2 * u - 1; a = v * c
        return (s * L * .24 * sin(pi * v ** .8) , L * sin(a) / c, -L * (1 - cos(a)) / c + abs(s) * L * .12 * rn_)
    rn_ = rn.uniform(.3, 1.2)
    return shell(grid(2, 4, fn, mat), L * .012)


def aim(g, d, up=(0, 0, 1)):
    """Rotate +Z of g onto direction d."""
    q = Vector(d).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return g.xf(q)


def stem_flower(p0, dirn, L, droop, seed, r=.035, mat='paper_old'):
    rn = random.Random(seed); d = np.array(dirn, float); d /= np.linalg.norm(d); hz = np.array([d[0], d[1], 0]) + 1e-3
    hz /= np.linalg.norm(hz); P = []; p = np.array(p0, float); v = d.copy()
    for i in range(8):
        P.append(p.copy()); v = v + (hz * .25 + np.array([rn.uniform(-.1, .1), rn.uniform(-.1, .1), -1.0])) * droop * (i / 7) ** 1.5; v /= np.linalg.norm(v); p = p + v * L / 7
    g = tube(P, [.0032, .0028, .0022], 'timber_rot', 5)
    b = dead_bloom(r, seed, mat); g += aim(b, v).mv(*P[-1])
    for k in (3, 4, 5):
        l = dead_leaf(rn.uniform(.05, .09), seed + k); g += l.rot('Z', rn.uniform(0, 360)).mv(*P[k])
    return g


def carve(kind, step, amp, ks=None):
    """Length-wise carving for sweep(): makes gadroons / leaf bands on the profile points with offset index in ks."""
    def f(s, k, o, z):
        if ks and k not in ks: return o, z
        t = s / step
        if kind == 'gad': return o, z + amp * abs(sin(pi * t)) ** .6
        if kind == 'leaf': return o, z + amp * (abs(sin(pi * t)) ** .5 - .35 * abs(sin(3 * pi * t)))
        if kind == 'rope': return o, z + amp * sin(tau * t + k * .9)
        return o, z
    return f


def picture_frame(w, h, pr, mat, mod=None, step=.03, back=.0):
    """Frame moulding around a w x h opening in XY (offset outward)."""
    return sweep(dens(rect(-w / 2, w / 2, -h / 2, h / 2), step, True) if mod else rect(-w / 2, w / 2, -h / 2, h / 2), pr, mat, mod=mod, back=back)


def corbel(h, d, w, mat, lf=True):
    """Scrolled bracket: back on y=0, projecting to -Y, top at z=0, x centred."""
    o = spline([(0, 0), (d, 0), (d * 1.0, -h * .14), (d * .80, -h * .24), (d * .72, -h * .42), (d * .42, -h * .62), (d * .25, -h * .80), (d * .20, -h * .95), (0, -h)], 4)
    g = plate([(-a, b) for a, b in o], w, mat, min(.004, w * .1))  # in XY: x=-depth
    g.mv(z=-w / 2).rot('X', 90).rot('Z', 90)      # depth -> -Y
    if lf:
        l = leaf(h * .8, w * 1.05, mat, curl=.18, nu=4, nv=7).rot('X', -90).rot('X', -28).mv(0, -d * .80, -h * .08); g += l
    return g
