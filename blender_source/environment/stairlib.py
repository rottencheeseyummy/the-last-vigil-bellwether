from parts import *


def stair_shell(R, W, L, drop, H, n, spring, k, mats, land=1.0, worn=.02, ribs=None, ribmat='stone_carved', stepmat='stone_floor', nose=.03, wall_fn=None, holes=((), ()), step_jit=0., spw=.7, sag=None, vault_split=None, thick=True):
    """Generic straight stair in local space: x across (-W/2..W/2), y = run 0..L, z = 0 .. -drop. R.M maps to the world."""
    M = R.M; rise = drop / n; run = L - 2 * land; td = run / (n - 1); rnd = R.rnd
    fl = lambda y: 0. if y <= land else -drop if y >= L - land else -(y - land) / td * rise - 0   # nosing line
    R.fl = fl; sl = (n * rise) / run
    line = lambda dz: [(0, dz), (land, dz), (L - land, dz - drop), (L, dz - drop)]
    # floor + steps
    g = R.g('steps')
    def dip(x, i): return -worn * math.exp(-((x + .12 * noise.noise(Vector((i * .4, 0, 5)))) / (W * .16)) ** 2) - .35 * worn * math.exp(-((x - W * .24) / (W * .1)) ** 2)
    nu = 14
    for i in range(n):
        y0, z1, z0 = land + i * td, -i * rise, -(i + 1) * rise; yb = y0 - td if i else 0
        jt = [rnd.uniform(-1, 1) * step_jit for _ in range(4)]
        P = lambda x: [(yb if i else 0, z1), (y0 - .012, z1), (y0 + nose - .012, z1 - .0), (y0 + nose, z1 - .012), (y0 + nose, z1 - .04), (y0 + nose - .012, z1 - .05), (y0, z1 - .05), (y0, z0 - .03)]
        def fn(u, v):
            x = lerp(-W / 2, W / 2, u); j = int(round(v * 7)); y, z = P(x)[j]
            d = dip(x, i) * (1 if i else clamp(0 if j == 0 else 1)); e = 1 if j in (1, 2, 3, 4) else 0
            if j == 0 and i: d = dip(x, i) * .8
            if j > 5: d = 0
            return (x, y - (.55 * abs(d) if e and j < 6 else 0) + e * jt[0] * .5 + .5 * e * step_jit * noise.noise(Vector((x * 2, i, 0))), z + d + (jt[1] * x / W * .6 + jt[2] * .25 if j < 6 else 0))
        o = rnd.random() * 4, rnd.random() * 4
        vs_ = [0, .02, .05, .065, .1, .13, .16, .32]
        grid(g, fn, nu, 7, stepmat(i / n) if callable(stepmat) else stepmat, flip=False, uv=lambda u, v: (u * W / 2 + o[0], vs_[int(round(v * 7))] + o[1]), M=M)
    grid(g, lambda u, v: (lerp(-W / 2, W / 2, u), lerp(L - land, L, v), -drop), 6, 2, stepmat(1.) if callable(stepmat) else stepmat, M=M)
    # collision ramp
    a = W / 2 + .3
    R.colmesh('ramp', [(-a, -.2, 0), (a, -.2, 0), (a, land, 0), (-a, land, 0), (a, L - land + td, -drop), (-a, L - land + td, -drop), (a, L + .2, -drop), (-a, L + .2, -drop)], [[0, 1, 2, 3], [3, 2, 4, 5], [5, 4, 6, 7]], M)
    # side walls
    for s in (-1, 1):
        MW = M @ wall_frame((s * W / 2, L if s > 0 else 0, 0), (s, 0, 0)); fx = (lambda y: L - y) if s > 0 else (lambda y: y)
        R.walls.append((s, MW, fx))
        out = [(fx(y), z) for y, z in line(-.3)] + [(fx(y), z) for y, z in reversed(line(spring + .12))]
        if s < 0: out = out[::-1]
        if wall_fn: wall_fn(s, MW, fx)
        else: sheet(R.g('wall_' + 'lxr'[s + 1]), out, holes[(s + 1) // 2], mats[0], MW, spw)
        R.colmesh('walls', [(x, 0, z) for x, z in out] , [list(range(len(out)))], MW)
    # vault
    gv = R.g('vault'); m = 14; seg = max(8, int(L / .8))
    ys = sorted(set([0, land, L - land, L] + [L * i / seg for i in range(seg + 1)])); q = len(ys) - 1
    for lo, hi, mt in (vault_split or [(0, L + 1, mats[1])]):
        yy = [y for y in ys if lo <= y <= hi]; q = len(yy) - 1
        def fv(u, v):
            y = yy[round(v * q)]; t = -cos(pi * u); x = t * W / 2
            z = fl_line(y, land, L, drop) + spring + (H - spring) * shape_s(abs(t), k)
            return (x, y, z + (sag(x, y, t) if sag else 0))
        grid(gv, fv, m, q, mt, flip=True, M=M)
    if ribs:
        for y in ribs:
            z = fl_line(y, land, L, drop); arch_rib(R.g('ribs'), M @ T(0, y, z), W, spring, H - spring, ribmat, .3, .16, 7, k=k)
            for s in (-1, 1):
                lathe(R.g('ribs'), [(.01, spring - .5), (.06, spring - .44), (.05, spring - .38), (.13, spring - .14), (.17, spring - .1), (.17, spring + .02)], ribmat, 10, M @ T(s * W / 2, y, z), cap1=True)
    return td, rise


def fl_line(y, land, L, drop): return -drop * clamp((y - land) / (L - 2 * land))


def end_wall(R, name, M, W, H, hole, mat, k, spring, revmat='stone_carved', threshold='stone_floor', sp=.6):
    """end wall in local x 0..W, z 0..; rectangular sheet, the vault hides the top"""
    wall_bands(R, R.g(name), M, W, [(0, H, mat, 0)], [hole], sp, .2, revmat, threshold=threshold); col_wall(R, 'walls', M, W, 0, H, [hole], .3)


def handrail(R, g, MW, fx, y0, y1, land, L, drop, h=.95, off=.09, mat='iron_black', step=1.4, r=.021):
    F_ = lambda y: fl_line(y, land, L, drop)
    pts = [(y, h + F_(y)) for y in sorted({y0, min(max(land, y0), y1), max(min(L - land, y1), y0), y1})]
    P = [MW @ Vector((fx(y), -off, z)) for y, z in pts]
    P = [MW @ Vector((fx(y0), -.0, h + F_(y0)))] + P + [MW @ Vector((fx(y1), 0, h + F_(y1)))]
    tube(g, bend(P, .06, 4), r, mat, 8, None, False)
    n = int((y1 - y0) / step)
    for i in range(n + 1):
        y = lerp(y0 + .3, y1 - .3, i / n); z = h + F_(y)
        tube(g, bend([(fx(y), -.0, z - .14), (fx(y), -off, z - .12), (fx(y), -off, z)], .05, 3), .009, mat, 5, MW, False)
        lathe(g, [(.035, 0), (.035, .008), (.02, .014), (0, .016)], mat, 8, MW @ T(fx(y), 0, z - .14) @ Rx(pi / 2))
