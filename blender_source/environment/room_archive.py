from parts import *


def pipe_run(g, path, r, mat, flanges=(), segs=10, br=.14):
    tube(g, bend(path, br, 5), r, mat, segs)
    for (p, d) in flanges:
        M = Matrix.Translation(Vector(p)) @ Vector(d).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        lathe(g, [(r, -.03), (r * 1.6, -.025), (r * 1.6, .025), (r, .03)], mat, segs, M)
        for k in range(4): a = pi / 4 + k * pi / 2; lathe(g, [(0, -.036), (r * .16, -.034), (r * .16, .034), (0, .036)], mat, 5, M @ T(r * 1.35 * cos(a), r * 1.35 * sin(a), 0))


def hanger(g, x, y, z, ztop, r, mat='iron_black', along='x'):
    t = [(cos(a) * (r + .008), sin(a) * (r + .008)) for a in [pi * 2 * i / 10 for i in range(11)]]
    for s in (-.012, .012): tube(g, [(x + s, y + a, z + b) if along == 'x' else (x + a, y + s, z + b) for a, b in t], .004, mat, 4, None, False)
    tube(g, [(x, y, z + r), (x, y, ztop)], .006, mat, 5, None, False)


def duct(g, p, q, w, h, mat='metal_painted', seam=1.2):
    """rectangular sheet duct along x or y, p,q centres"""
    ax = 0 if abs(q[0] - p[0]) > abs(q[1] - p[1]) else 1; L = abs(q[ax] - p[ax]); n = max(1, round(L / seam)); a0 = min(p[ax], q[ax]); o = p[1 - ax]
    for i in range(n):
        a, b = a0 + L * i / n, a0 + L * (i + 1) / n
        lo, hi = [0, 0, p[2] - h / 2], [0, 0, p[2] + h / 2]; lo[ax], hi[ax] = a + .01, b - .01; lo[1 - ax], hi[1 - ax] = o - w / 2, o + w / 2; box(g, lo, hi, mat, .006)
        lo, hi = [0, 0, p[2] - h / 2 - .015], [0, 0, p[2] + h / 2 + .015]; lo[ax], hi[ax] = b - .015, b + .015; lo[1 - ax], hi[1 - ax] = o - w / 2 - .015, o + w / 2 + .015; box(g, lo, hi, mat, .003)


def barred_window(R, g, M, c, w, sill, h, wall_g):
    ribbon(wall_g, rect_loop(c - w / 2, sill, c + w / 2, sill + h), 0, .2, 'plaster_aged', M, True, True)
    for a, b in ((c - w / 2, c - w / 2 + .05), (c + w / 2 - .05, c + w / 2), (c - .02, c + .02)): box(g, (a, .13, sill), (b, .17, sill + h), 'metal_painted', .004, M=M)
    for a, b in ((sill, sill + .05), (sill + h - .05, sill + h)): box(g, (c - w / 2, .13, a), (c + w / 2, .17, b), 'metal_painted', .004, M=M)
    R.g('glass').add([(c - w / 2, .15, sill), (c + w / 2, .15, sill), (c + w / 2, .15, sill + h), (c - w / 2, .15, sill + h)], [[0, 1, 2, 3]], 'glass_frosted', None, M)
    n = int(w / .13)
    for i in range(1, n): x = c - w / 2 + w * i / n; tube(g, [(x, .06, sill), (x, .06, sill + h)], .009, 'iron_rust', 6, M, False)
    for z in (sill + h * .33, sill + h * .67): box(g, (c - w / 2, .05, z), (c + w / 2, .07, z + .02), 'iron_rust', .003, M=M)
    box(g, (c - w / 2 - .08, -.05, sill - .05), (c + w / 2 + .08, .1, sill), 'stone_carved', .01, M=M)


def build():
    R = Room('archive', dirt=1.05, wet=.3, wear=.9, seed=61); rnd = R.rnd
    X0, X1, Y0, Y1, H = -22.4, -10.4, 14., 24., 4.; pl, ok = 'plaster_aged', 'wood_oak'
    walls = dict(south=(wall_frame((X1, Y0, 0), (0, -1, 0)), 12.), north=(wall_frame((X0, Y1, 0), (0, 1, 0)), 12.), east=(wall_frame((X1, Y1, 0), (1, 0, 0)), 10.), west=(wall_frame((X0, Y0, 0), (-1, 0, 0)), 10.))
    for k, (M, L) in walls.items():
        g = R.g('wall_' + k); door = [hole_local(M, 'D_ARCHIVE')] if k == 'east' else []
        wins = {'west': [2.2, 5.0, 7.8], 'north': [2.4, 6.0, 9.6]}.get(k, []); ah = [rect_loop(c - .65, 2.75, c + .65, 3.4) for c in wins]
        wall_bands(R, g, M, L, [(0, 1.5, 'tile_checker', -.012), (1.5, H, pl, 0)], door, .6, .2, ok, threshold='tile_checker', arch_holes=ah)
        for c in wins: barred_window(R, R.g('windows'), M, c, 1.3, 2.75, .65, g); R.mk('window', M @ Vector((c, 0, 3.05)), M.to_3x3() @ Vector((0, -1, 0)))
        for a, b in gaps(L, [(d[0] - .17, 0, d[2] + .17, 0) for d in door]):
            moulding(R.g('trim'), M, a, b, 0, prof_base(.045, .18), 'stone_carved'); moulding(R.g('trim'), M, a, b, 1.47, [(0, 0), (.02, 0), (.035, .02), (.035, .045), (0, .06)], 'ceramic')
        for d in door: casing(R.g('trim'), M, d[0], d[2], 0, d[3], ok, .15, .05)
        col_wall(R, 'walls', M, L, 0, H, door, .3)
        if k != 'east':   # brick piers under the beams
            for c in ([3., 6., 9.] if k in ('south', 'north') else []):
                box(R.g('piers'), (c - .24, -.2, 0), (c + .24, 0, 3.55), pl, .02, '+y-z', M=M); box(R.g('piers'), (c - .3, -.26, 3.4), (c + .3, 0, 3.55), 'stone_carved', .012, '+y', M=M); box(R.g('piers'), (c - .27, -.23, 0), (c + .27, 0, .3), 'stone_carved', .012, '+y-z', M=M); R.col('walls', (c - .26, -.22, 0), (c + .26, 0, 3.5), M)
    gc = R.g('ceiling'); grid(gc, lambda u, v: (lerp(X0, X1, u), lerp(Y0, Y1, v), H - .02 * max(0, noise.noise(Vector((u * 5, v * 4, 1))))), 24, 20, pl, flip=True)
    gb = R.g('beams')
    for x in (-19.4, -16.4, -13.4):     # riveted steel beams cased in timber lower flange
        box(gb, (x - .15, Y0, H - .06), (x + .15, Y1, H), 'metal_painted', .004, '+z'); box(gb, (x - .02, Y0, H - .4), (x + .02, Y1, H - .05), 'metal_painted', 0, '+z'); box(gb, (x - .15, Y0, H - .44), (x + .15, Y1, H - .4), 'metal_painted', .006)
        for i in range(40):
            for s in (-1, 1): lathe(gb, [(.0, -.012), (.013, -.007), (.016, 0)], 'metal_painted', 6, T(x + s * .1, Y0 + .12 + i * .25, H - .44))
    for y in (15.7, 17.4, 19.1, 20.8, 22.5): box(gb, (X0, y - .05, H - .17), (X1, y + .05, H), 'timber_rot', .008, '+z', grain=0)
    gp = R.g('pipes')
    y1 = 23.45
    pipe_run(gp, [(X0 - .1, y1, 3.12), (-12.2, y1, 3.12), (-12.2, y1, 2.2), (-12.2, 24.1, 2.2)], .075, 'iron_rust', [((x, y1, 3.12), (1, 0, 0)) for x in (-20.5, -17.9, -15.0)] + [((-12.2, y1, 2.55), (0, 0, 1))])
    pipe_run(gp, [(X0 - .1, y1 - .22, 3.2), (X1 + .1, y1 - .22, 3.2)], .04, 'iron_black', [((x, y1 - .22, 3.2), (1, 0, 0)) for x in (-19, -14.2)], 8)
    pipe_run(gp, [(X0 - .1, y1 + .2, 3.0), (-18.1, y1 + .2, 3.0), (-18.1, y1 + .2, .5), (-18.1, 24.1, .5)], .03, 'brass_aged', (), 8, .08)
    for x in (-21.3, -18.6, -16.0, -13.6):
        hanger(gp, x, y1, 3.12, H, .075); hanger(gp, x + .1, y1 - .22, 3.2, H, .04)
    # valve wheel
    MV = T(-15.9, y1 - .02, 3.12) @ Rx(pi / 2); lathe(gp, [(.03, .05), (.03, .2)], 'iron_black', 8, MV); tube(gp, [MV @ Vector((.12 * cos(2 * pi * i / 16), .12 * sin(2 * pi * i / 16), .2)) for i in range(17)], .012, 'iron_rust', 6, None, False)
    for i in range(3): a = pi * i / 3; tube(gp, [MV @ Vector((.12 * cos(a), .12 * sin(a), .2)), MV @ Vector((-.12 * cos(a), -.12 * sin(a), .2))], .009, 'iron_rust', 5)
    gd = R.g('ducts'); duct(gd, (X0, 15.1, 3.2), (-13.0, 15.1, 3.2), .55, .36); duct(gd, (-13.0, 14.0, 3.2), (-13.0, 15.38, 3.2), .55, .36)
    for x in (-20.8, -17.4, -14.6):
        for s in (-.29, .29): tube(gd, [(x, 15.1 + s, 3.0), (x, 15.1 + s, H)], .006, 'iron_black', 5, None, False)
        box(gd, (x - .02, 14.79, 2.985), (x + .02, 15.41, 3.015), 'iron_black', .003)
    for x in (-19.1, -15.9):     # grilles
        box(gd, (x - .24, 15.375, 3.06), (x + .24, 15.39, 3.34), 'metal_painted', .004)
        for i in range(7): box(gd, (x - .2, 15.385, 3.09 + i * .033), (x + .2, 15.41, 3.1 + i * .033), 'iron_black', 0, M=None)
    # floor: small encaustic tiles with border and a floor drain
    gf = R.g('floor')
    def sl(x0, x1, y0, y1, m, s): tiles(gf, x0, x1, y0, y1, 0, s, [m], rnd, bev=.002, wear=.0025)
    sl(X0 + .4, X1 - .4, Y0 + .4, Y1 - .4, 'tile_checker', 1.15)
    for a in ((X0, Y0, X1, Y0 + .4), (X0, Y1 - .4, X1, Y1), (X0, Y0 + .4, X0 + .4, Y1 - .4), (X1 - .4, Y0 + .4, X1, Y1 - .4)): sl(a[0], a[2], a[1], a[3], 'stone_floor', .4)
    grid(gf, lambda u, v: (lerp(X0, X1, u), lerp(Y0, Y1, v), -.006), 4, 4, 'engraving_dark')
    prism(gf, circle_loop(-16.4, -21.2, .14, 18), -.006, 0, 'iron_black', .003, Rx(-pi / 2) if False else Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, -1, 0, 0), (0, 0, 0, 1))))
    R.col('floor', (X0 - .3, Y0 - .3, -.3), (X1 + .3, Y1 + .3, 0))
    R.zone('stacks', -21.9, -13.2, 14.9, 23.0, 0, 'shelving rows along y, aisles >= 1.1 m'); R.zone('desk_by_door', -12.9, -10.9, 20.4, 23.2, 0, 'reading table'); R.zone('door_lane', -12.4, -10.4, 18.2, 19.8, 0, 'keep clear')
    for x in (-20.9, -17.9, -14.9, -11.9): R.mk('light', (x, 19.1, H - .18), (0, 0, -1), note='pendant from joist')
    R.mk('hide', (-21.8, 14.6, 0), (1, 1, 0), note='corner under the duct')
    R.wetspots = [(-18.1, 23.2, .8, .9)]; R.mk('puddle', (-18.1, 23.2, 0), None, radius=.8)
    R.lights = [[-14.9, 19.1, 3.2, 60, (1, .78, .55), .1], [-20.9, 19.1, 3.2, 60, (1, .78, .55), .1]]
    R.cams = [['a', (-11, 18.4, 1.62), (-20, 21.5, 1.9)], ['b', (-21.6, 22.6, 1.62), (-12, 15, 2.1)]]
    return R
