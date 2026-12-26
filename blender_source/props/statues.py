import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proplib import *
from parts import *
C = 'statues'
M = 'marble_white'; S = 'stone_carved'


def folds(P, cx, cy, n, amp, seed=0.0, twist=0.6):
    """Irregular vertical cloth folds: sharp ridges, broad valleys. Returns outward displacement."""
    t = np.arctan2(P[:, 1] - cy, P[:, 0] - cx) + twist * .12 * np.sin(P[:, 2] * 3 + seed)
    w = t * n + 1.1 * np.sin(2 * t + seed) + .7 * np.sin(3 * t + seed * 2.3) + .35 * np.sin(P[:, 2] * 7 + seed)
    a = np.abs(np.sin(w * .5)) ** .7; b = np.sin(w * 1.5 + seed + P[:, 2] * 1.3) * .22
    return amp * ((1 - a) * 1.5 - .5 + b)


def head(P, c, tilt, s=1.0, hair=True, turn=0):
    """Sculpted face: brow, sockets, nose, lips, chin. Faces -Y, tilt bows it forward."""
    Rm = rotm('X', tilt, 'Z', turn); q = ((P - np.array(c, np.float32)) @ Rm.astype(np.float32)) / s
    d = s_ell(q, (0, .012, .022), (.076, .094, .098)); d = smin(d, s_ell(q, (0, -.022, -.045), (.056, .066, .068)), .035)
    d = smin(d, s_ell(q, (0, -.076, -.094), (.020, .018, .016)), .022)                       # chin
    for x in (-1, 1):
        d = smin(d, s_cap(q, (x * .012, -.088, .022), (x * .046, -.072, .020), .0075), .016)       # brow
        d = smax(d, -s_ell(q, (x * .030, -.094, .002), (.016, .010, .009)), .012)                 # socket
        d = smin(d, s_ell(q, (x * .030, -.071, .001), (.015, .013, .010)), .005)                  # closed lid
        d = smin(d, s_ell(q, (x * .040, -.062, -.026), (.020, .018, .016)), .02)                  # cheek
        d = smin(d, s_ell(q, (x * .008, -.093, -.031), (.008, .009, .007)), .006)                 # nostril
    d = smin(d, s_cap(q, (0, -.086, .014), (0, -.105, -.027), .0065, .0095), .010)
    d = smin(d, s_ell(q, (0, -.088, -.056), (.021, .010, .0055)), .005); d = smin(d, s_ell(q, (0, -.086, -.067), (.017, .010, .006)), .005)
    if hair:
        part = np.exp(-(q[:, 0] / .006) ** 2); w = np.sin(np.abs(q[:, 0]) * 150 - q[:, 1] * 30 + 1.2 * np.sin(q[:, 2] * 45))
        h = s_ell(q, (0, .022, .032), (.083, .097, .096)) - .0026 * w + .006 * part; h = np.maximum(h, -(q[:, 1] + .058 - .55 * np.maximum(0, .045 - q[:, 2])))
        r = np.hypot(q[:, 0], q[:, 2] + .012); an = np.arctan2(q[:, 2] + .012, q[:, 0])
        d = smin(d, h, .005); d = smin(d, s_ell(q, (0, .112, -.012), (.043, .036, .040)) - .0035 * np.sin(an * 2 + r * 300), .010)
    return d * s


def hand(P, w, f, side, spread=.0, s=1.0):
    """Relaxed hand from wrist w towards finger direction f."""
    w = np.array(w, float); f = np.array(f, float); f /= np.linalg.norm(f); u = np.cross(f, side); u /= np.linalg.norm(u); v = np.cross(u, f)
    pc = w + f * .045 * s; d = s_cap(P, w, pc + f * .02 * s, .021 * s, .026 * s)
    for i in range(4):
        o = v * (i - 1.5) * .0165 * s; a = pc + f * .025 * s + o; b = a + f * (.038 - .004 * abs(i - 1.4)) * s + v * (i - 1.5) * spread * s - u * .006 * s; e = b + f * .028 * s - u * .018 * s
        d = smin(d, np.minimum(s_cap(P, a, b, .0098 * s, .0088 * s), s_cap(P, b, e, .0088 * s, .0072 * s)), .007)
    a = pc - v * .026 * s - f * .01 * s; d = smin(d, s_cap(P, a, a + f * .040 * s - v * .010 * s, .011 * s, .0085 * s), .010)
    return d


def plinth(w, d, h, mat=S, chips=.006, tris=2600, seed=0):
    """Weathered moulded block with knocked arrises."""
    def f(P):
        q = P + seed * 3.1
        a = s_box(P, (0, 0, h * .14), (w / 2, d / 2, h * .14), .006); a = np.minimum(a, s_box(P, (0, 0, h * .5), (w / 2 - .035, d / 2 - .035, h * .5), .008)); a = np.minimum(a, s_box(P, (0, 0, h * .90), (w / 2 - .008, d / 2 - .008, h * .10), .008))
        a = smin(a, s_box(P, (0, 0, h * .33), (w / 2 - .018, d / 2 - .018, h * .10), .01), .012)
        return a + chips * np.maximum(0, vnoise(q, 14, 2) * 1.9 - .55) * 2.2 + .0012 * vnoise(q, 30)
    return sdf_geo(f, (-w / 2 - .02, -d / 2 - .02, -.01), (w / 2 + .02, d / 2 + .02, h + .02), .0095, mat, tris)


@prop('mourning_statue', C, dirt=.55, wear=.25, angle=180, floor_dirt=.45)
def mourning_statue(P):
    g = P.g; z0 = .22

    def body(Q, fold=1.0):
        sk = np.clip((1.12 - Q[:, 2]) / .9, 0, 1)
        d = s_cap(Q, (.0, .03, .26), (0, .015, 1.02), .245, .135); d = smin(d, s_ell(Q, (0, .015, 1.02), (.165, .13, .15)), .06)
        d = smin(d, s_ell(Q, (.075, -.105, .70), (.085, .10, .20)), .07)                                      # forward knee
        d = smin(d, s_cap(Q, (0, .02, 1.12), (0, .015, 1.42), .115, .135), .07); d = smin(d, s_cap(Q, (-.135, .025, 1.485), (.135, .025, 1.485), .062), .06)
        if fold: d = d - folds(Q, 0, .02, 13, .030, 1.7) * sk ** .75 - folds(Q, 0, .02, 17, .007, 4.1) * (1 - sk)
        d = np.maximum(d, -(Q[:, 2] - z0 + .01))
        for s in (-1, 1):
            e = (s * .225, -.045, 1.20)
            a = s_cap(Q, (s * .172, .02, 1.475), e, .058, .056); a = smin(a, s_cap(Q, e, (s * .055, -.205, 1.285), .056, .040), .03)
            if fold: a = a - .006 * np.sin(Q[:, 2] * 95 + Q[:, 0] * 60 * s + 2 * np.sin(Q[:, 1] * 30))
            sl = s_cap(Q, (s * .20, -.06, 1.16), (s * .10, -.165, 1.10), .042, .020); d = smin(d, smin(a, sl, .05), .028)   # hanging sleeve
        d = smin(d, s_cap(Q, (0, .02, 1.50), (0, -.025, 1.62), .052, .048), .03)
        return np.minimum(d, head(Q, (0, -.062, 1.705), 20, 1.08, hair=False))

    def full(Q):
        d = body(Q)
        d = smin(d, hand(Q, (.050, -.208, 1.288), (-.75, -.42, .42), (0, .5, 1)), .008); return smin(d, hand(Q, (-.050, -.205, 1.290), (.75, -.55, .30), (0, .5, 1)), .006)
    rob = sdf_geo(full, (-.36, -.36, z0 - .02), (.36, .36, 1.86), .0085, M, 11500)
    col = sdf_geo(lambda Q: full(Q), (-.36, -.36, .9), (.36, .36, 1.86), .012, M, 9000)
    # the veil: falls to the hands in front, to the calves behind
    nx, ny = 96, 116; W = .70
    zt = rob.v[:, 2].max(); cy = float(rob.v[rob.v[:, 2] > zt - .004][:, 1].mean())
    sh = grid(nx, ny, lambda u, v: ((u - .5) * 2 * W, -.62 + v * 1.76, zt + .009 + .004 * sin(u * 31) * sin(v * 23) * min(1, abs(u - .5) * 8)), M)
    v = cloth(sh, col, 95, pin=lambda x, y, z: 1.0 if math.hypot(x, y - cy) < .042 else 0, quality=7, bend=.25, tension=12, mass=.25, thick=.005, air=1.5, friction=25)
    # wet drapery: the veil clings to brow, nose and mouth
    V = v.v.copy(); c = np.array([0, -.10, 1.695]); face = (V[:, 1] < -.05) & (np.abs(V[:, 0]) < .11) & (np.abs(V[:, 2] - c[2]) < .15)
    q = V[face].astype(np.float32); m = np.zeros(len(q), bool)
    for _ in range(40):
        d = full(q) - .005; st = np.clip(d, -.01, .012); st[(q[:, 1] > .02)] = 0; q[:, 1] += st * .8
    w = np.exp(-((V[face][:, 0] / .066) ** 4)) * np.exp(-(((V[face][:, 2] - c[2]) / .098) ** 4)) * .92
    V[face] += (q - V[face]) * w[:, None]; v.v = V
    m = np.hypot(v.v[:, 0], v.v[:, 1] - cy) < .085; q = v.v[m].astype(np.float32)      # settle the pinned crown
    for _ in range(12): q[:, 2] -= np.clip(full(q) - .006, -.01, .02) * .8
    v.v[m] = q
    v = smooth_hem(relax(v, 2, .4), 10); v = push_out(v, full, .0075); v.v[:, 2] = np.maximum(v.v[:, 2], z0 + .012)
    v = decimate(v, 5800, M, keep_uv=True); g += rob; g += shell(v, .0055)
    pl = plinth(.66, .60, z0, S, seed=1); g += pl
    P.ang[P.name] = 180
    P.col(-.33, .33, -.30, .30, 0, z0); P.col(-.25, .25, -.25, .28, z0, 1.85)


def feather(L, W, mat, curl=.06):
    def fn(u, v):
        s = 2 * u - 1; w = W / 2 * min(1, (v * 5 + .35)) * sqrt(max(.004, 1 - (max(0, v - .70) / .30) ** 2))
        return (s * w + .10 * W * v * v, -L * v, W * .16 * (1 - abs(s)) + W * .05 * (1 - s * s) - curl * L * v * v)
    return shell(grid(2, 7, lambda u, v: fn(u, 1 - (1 - v) ** 1.5), mat), W * .09)


def wing(broken=False, seed=1):
    """Right-hand wing in XZ (out = +X), front face -Y; root at the origin."""
    rn = random.Random(seed); g = Geo(); wr = np.array([.27, 0, .30])
    bone = spline([(0, 0, 0), (.09, 0, .15), (.18, 0, .27), (.27, 0, .30), (.36, 0, .20), (.41, 0, .04)], 5)
    cut = .46 if broken else 1.0; n = len(bone); k = max(4, int(n * cut)); g += tube(bone[:k], [.042, .040, .034, .026, .012] if not broken else [.042, .042, .045], M, 10)
    for row, (cnt, L0, L1, w, y, t0) in enumerate(((13, .42, .78, .085, .012, .06), (13, .26, .42, .075, -.008, .03), (12, .15, .22, .062, -.024, .0), (10, .085, .12, .050, -.036, .0))):
        for i in range(cnt):
            t = t0 + (1 - t0) * i / (cnt - 1)
            if t > cut + .02: continue
            p = bone[min(n - 1, int(t * (n - 1)))]; L = L0 + (L1 - L0) * sin(pi * min(1, t * .78)) ** 1.0
            if broken: L *= max(.22, 1 - (t / cut) ** 2 * .9) * rn.uniform(.7, 1)
            f = feather(L * rn.uniform(.95, 1.05), w * rn.uniform(.92, 1.08), M).rot('X', 90).rot('Z', 180)   # hangs down, ridge to the front
            f.rot('Y', -(10 - 34 * t + rn.uniform(-3, 3))); f.rot('X', rn.uniform(-2, 2)); g += f.mv(p[0], p[1] + y + rn.uniform(-.003, .003), p[2] + .01)
    if broken:   # raw fracture
        c = bone[k - 1]
        g += sdf_geo(lambda Q: s_ell(Q, c, (.040, .036, .046)) + .010 * vnoise(Q.astype(np.float32), 60, 2) + np.maximum(0, (Q[:, 0] - c[0]) * .8), c - .08, c + .08, .007, M, 500)
    return g


@prop('angel_statue', C, dirt=.6, wear=.3, angle=180, floor_dirt=.4)
def angel_statue(P):
    g = P.g; zb = .46

    def seat(Q):
        a = s_box(Q, (0, .06, zb / 2), (.31, .27, zb / 2), .02); a = np.minimum(a, s_box(Q, (0, .0, .05), (.38, .40, .05), .012))
        return a + .012 * np.maximum(0, vnoise(Q, 11, 2) * 1.8 - .5) + .003 * vnoise(Q, 22, 2)

    def body(Q):
        d = s_ell(Q, (0, .09, zb + .11), (.165, .15, .13))
        d = smin(d, s_cap(Q, (0, .085, zb + .16), (.0, .02, zb + .45), .115, .125), .06); d = smin(d, s_cap(Q, (-.12, .015, zb + .555), (.12, .015, zb + .555), .056), .06)
        for s in (-1, 1): d = smin(d, s_ell(Q, (s * .055, -.085, zb + .44), (.058, .050, .055)), .03)
        t = np.clip((Q[:, 2] - zb - .1) / .15, 0, 1); d = smin(d, s_ell(Q, (0, .13, zb + .045), (.225, .17, .085)), .05); d = d - folds(Q, 0, .06, 15, .010, 2.2) * (.45 + .55 * t) * (Q[:, 1] > -.10)
        for s, kn, ft in ((1, (.115, -.30, zb + .125), (.12, -.27, .15)), (-1, (-.11, -.33, zb + .10), (-.085, -.33, .15))):
            d = smin(d, s_cap(Q, (s * .08, .04, zb + .095), kn, .085, .066), .05); d = smin(d, s_cap(Q, kn, ft, .064, .040), .02)
            d = smin(d, smin(s_cap(Q, (ft[0], ft[1] + .01, .135), (ft[0], ft[1] - .10, .118), .030, .021), s_cap(Q, (ft[0], ft[1] - .09, .117), (ft[0], ft[1] - .135, .113), .020, .013), .01), .02)
        d = smin(d, s_cap(Q, (0, .01, zb + .57), (.01, -.045, zb + .67), .046, .044), .03)
        d = np.minimum(d, head(Q, (.022, -.098, zb + .755), 34, 1.05, True, 10))
        # right arm: elbow on the knee, hand to the brow
        e = (.165, -.235, zb + .235); w = (.128, -.185, zb + .610)
        a = s_cap(Q, (.150, .01, zb + .55), e, .046, .038); a = smin(a, s_cap(Q, e, w, .038, .023), .02); a = smin(a, hand(Q, w, (-.30, .42, .86), (.6, 1, 0)), .010); d = smin(d, a, .012)
        # left arm resting across the lap
        e = (-.215, -.02, zb + .27); w = (-.07, -.25, zb + .215)
        a = s_cap(Q, (-.150, .01, zb + .55), e, .046, .039); a = smin(a, s_cap(Q, e, w, .038, .023), .02); a = smin(a, hand(Q, w, (.80, -.50, -.22), (0, .6, .8)), .010)
        return smin(d, a, .012)
    lo, hi = (-.42, -.52, .06), (.42, .36, 1.40)
    sg = sdf_geo(seat, (-.41, -.43, -.01), (.41, .43, zb + .03), .011, S, 3200)
    b = sdf_geo(body, lo, hi, .0085, M, 12500)
    cl = sdf_geo(body, lo, (.42, .36, 1.0), .013, M, 7000); sc = sdf_geo(seat, (-.41, -.43, -.01), (.41, .43, zb + .03), .02, S, 2500)
    # robe over the lap, pinned round the waist
    wz = zb + .245
    nx, ny = 88, 74

    def sheet(u, v):
        x = (u - .5) * 1.30; y = -.035 - v * 1.0; k = 1 - v
        return (x * (.30 + .70 * min(1, v * 3)), y + .10 * (abs(u - .5) * 2) ** 2 * max(0, 1 - v * 3), wz + .03 + .05 * (1 - k ** 4) + .004 * sin(u * 40))
    sh = grid(nx, ny, sheet, M); top = wz + .031
    v = cloth(sh, [cl, sc], 85, pin=lambda x, y, z: 1.0 if y > -.036 + .10 * min(1, (abs(x) / .195)) ** 2 - .004 and z < top + .004 else 0, quality=7, bend=.25, tension=12, mass=.3, thick=.005, air=1.5, friction=30)
    both = lambda Q: np.minimum(body(Q), seat(Q)); v = push_out(smooth_hem(relax(v, 1, .3), 10), both, .0075); v.v[:, 2] = np.maximum(v.v[:, 2], .012); g += b; g += sg; g += shell(decimate(v, 5000, M, keep_uv=True), .006)
    g += torus(.155, .013, M, 26, 6).sc(1, .92, 1).rot('X', -6).mv(0, .068, wz + .02)      # girdle
    w = wing(False, 3); w.rot('Z', -28).mv(.055, .125, zb + .50); g += w
    w = wing(True, 5); w.rot('Z', -28).mv(.055, .125, zb + .50).sc(-1, 1, 1); g += w
    rn = random.Random(4)                                                                 # fallen pieces on the base
    for i in range(5): g += feather(rn.uniform(.08, .15), .055, M).rot('X', rn.uniform(-8, 8)).rot('Z', rn.uniform(0, 360)).mv(-.21 + rn.uniform(-.03, .04), .20 + rn.uniform(-.04, .04), .112 + i * .006 + .36)
    P.col(-.38, .38, -.42, .34, 0, .5); P.col(-.25, .25, -.35, .25, .5, 1.25)


@prop('urn_large', C, dirt=.55, wear=.3, angle=50, floor_dirt=.4)
def urn_large(P):
    g = P.g; g += plinth(.50, .50, .40, S, seed=3)
    pr = prof([('p', .15), ('l', .15, .035), ('b', .13, .014, .025), ('c', .055, .06), ('b', .055, .014, .024), ('v', [(.13, .05), (.205, .10), (.225, .10), (.20, .08)]), ('b', .195, .014, .024), ('c', .135, .055), ('l', .13, .05), ('o', .185, .045), ('b', .18, .010, .020), ('c', .09, .06), ('b', .075, .012, .02), ('v', [(.035, .02), (.055, .03), (.045, .035), (0, .022)])], seg=5)
    H = pr[-1][1]
    u = lathe(pr, M, 48, rfn=lambda t, z, r: r * (1 + (.045 * abs(sin(9 * t)) if .15 < z < .30 else 0))); u.mv(z=.395); g += u
    for s in (-1, 1):
        g += tube([(s * .165, 0, .97), (s * .235, 0, 1.00), (s * .275, 0, .93), (s * .255, 0, .84), (s * .205, 0, .80)], [.014, .017, .018, .017, .015], M, 9, smooth=5)
    g += letters('1911', .05).stand().mv(0, -.2165, .175)
    top = .395 + H
    sh = grid(72, 72, lambda a, b: ((a - .5) * .98 + .10, (b - .5) * .98 - .10, top + .02 + .003 * sin(a * 30) * sin(b * 27)), M).rot('Z', 28)
    hc = lathe([(r * .99, z) for r, z in pr[::2]] + [(0, H)], M, 24, at=(0, 0, .395)); hc += many(tube([(.165, 0, .97), (.235, 0, 1.00), (.275, 0, .93), (.255, 0, .84), (.205, 0, .80)], .017, M, 6, smooth=2), [(0, 0, 0), (0, 0, 0, 180)]); hc += bx(-.24, .24, -.24, .24, 0, .40, S, .01)
    v = cloth(sh, hc, 80, quality=7, bend=.3, tension=12, mass=.3, thick=.005, friction=30, air=1.5)
    g += shell(decimate(smooth_hem(relax(v, 2, .35), 10), 4200, M, keep_uv=True), .006)
    P.col(-.25, .25, -.25, .25, 0, 1.2)


if __name__ == '__main__': main(C)
