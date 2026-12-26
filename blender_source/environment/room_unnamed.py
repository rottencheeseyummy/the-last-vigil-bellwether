from parts import *


def build():
    R = Room('unnamed', dirt=1.1, wet=.6, wear=.9, seed=7777); rnd = R.rnd
    X0, X1, Y0, Y1, F, H = -24.4, -16.4, 70., 78., -8., 4.; L = 8.; st = 'stone_carved'
    walls = dict(south=wall_frame((X1, Y0, F), (0, -1, 0)), north=wall_frame((X0, Y1, F), (0, 1, 0)), east=wall_frame((X1, Y1, F), (1, 0, 0)), west=wall_frame((X0, Y0, F), (-1, 0, 0)))
    def tally(g, M, x, z, s, tilt=0.):
        """one week: seven strokes, scratched"""
        for i in range(7):
            h = s * rnd.uniform(.85, 1.15); a = tilt + rnd.uniform(-.09, .09); w = .0035 + .0025 * rnd.random()
            MS = M @ T(x + i * s * .22 + rnd.uniform(-.004, .004), 0, z + rnd.uniform(-.008, .008)) @ Ry(a)
            g.add([(-w, -.0018, 0), (w, -.0018, 0), (w * .3, -.0018, h), (-w * .3, -.0018, h)], [[0, 1, 2, 3]], 'engraving_dark', None, MS)
    for k, M in walls.items():
        g = R.g('wall_' + k); door = [hole_local(M, 'D_UNNAMED')] if k == 'east' else []
        wall_bands(R, g, M, L, [(0, H, 'stone_wall', 0)], door, .6, .2, st); col_wall(R, 'walls', M, L, 0, H, door, .3)
        for a, b in gaps(L, [(d[0] - .3, 0, d[2] + .3, 0) for d in door]): moulding(g, M, a, b, 0, [(0, 0), (.08, 0), (.08, .2), (.03, .26), (0, .27)], st)
        for d in door: box(g, (d[0] - .3, -.1, 0), (d[0], 0, 2.6), st, .02, '+y-z', M=M); box(g, (d[2], -.1, 0), (d[2] + .3, 0, 2.6), st, .02, '+y-z', M=M); box(g, (d[0] - .4, -.14, 2.6), (d[2] + .4, 0, 3.0), st, .025, '+y', M=M)
        gt = R.g('tallies'); 
        # low down, at the height of somebody sitting on the floor, then higher and more ragged
        dens = dict(west=74, north=40, south=30, east=9)[k]
        for i in range(dens):
            row = i // 11; x = 1.0 + (i % 11) * .56 + rnd.uniform(-.05, .05); z = .55 + row * .21 + rnd.uniform(-.03, .03)
            if door and door[0][0] - .5 < x < door[0][2] + .5: continue
            if x + .25 > L - .6: continue
            tally(gt, M, x, z, .12 + (.05 if row > 4 else 0), rnd.uniform(-.05, .05))
        if k == 'west':
            for i in range(3): tally(gt, M, 2.6 + i * 1.1, 2.2, .34, rnd.uniform(-.1, .1))
    gv = R.g('vault'); grid(R.g('vault'), lambda u, v: (lerp(X0, X1, u), lerp(Y0, Y1, v), F + 2.0), 1, 1, 'stone_wall') if False else None
    groin_vault(gv, Geo('x'), X0, X1, Y0, Y1, F + 2.0, 1.95, 'stone_wall', st, n=9, boss=False, k=1.35, sag=lambda x, y: -.03 * noise.noise(Vector((x * .8, y * .8, 0))))
    # groins marked by a plain chamfered band only
    for s in (-1, 1):
        path = [((X0 + X1) / 2 + 4 * t * s, 74 + 4 * t, F + 2.0 + 1.95 * shape_s(abs(t), 1.35)) for t in [sin(pi / 2 * i / 9) for i in range(-9, 10)]]
        d = Vector((s, 1, 0)).normalized(); rib_sweep(gv, path, Vector((-d.y, d.x, 0)), .22, .07, st)
    gf = R.g('floor'); R.wetspots = [(-22.6, 71.6, 1.0, .95)]; R.mk('puddle', (-22.6, 71.6, F - .02), None, radius=.9)
    slab_field(gf, X0, X1, Y0, Y1, F, 'stone_floor', rnd, 1.0, 1.1, .1, .08, None, R.wetspots); grid(gf, lambda u, v: (lerp(X0, X1, u), lerp(Y0, Y1, v), F - .05), 4, 4, 'engraving_dark')
    R.col('floor', (X0 - .3, Y0 - .3, F - .3), (X1 + .3, Y1 + .3, F))
    # plinth sarcophagus, no name, lid ajar
    g = R.g('sarcophagus'); C = (-20.6, 74.); M = T(C[0], C[1], F) @ Rz(.0)
    box(g, (-.85, -1.5, 0), (.85, 1.5, .16), 'stone_floor', .02, '-z', M=M); box(g, (-.7, -1.35, .16), (.7, 1.35, .3), st, .02, '-z', M=M)
    a, b, t, z0, z1 = .52, 1.16, .12, .3, 1.0
    for q in (-1, 1): box(g, (q * a, -b, z0), (q * (a - t), b, z1), st, .012, M=M); box(g, (-a + t - .01, q * b, z0), (a - t + .01, q * (b - t), z1), st, .012, M=M)
    box(g, (-a + t, -b + t, z0), (a - t, b - t, z0 + .06), 'engraving_dark', 0, M=M)
    block_moulding(g, M, a, b, z0, [(0, 0), (.09, 0), (.09, .04), (.03, .1), (0, .12)], st)
    # smooth place on the side where the plate should be: four empty dowel holes
    for x, z in ((-.28, .52), (.28, .52), (-.28, .8), (.28, .8)): lathe(g, [(.012, .0), (.001, .001)], 'engraving_dark', 8, M @ T(a + .001, x, z) @ Ry(pi / 2))
    prism(g, rect_loop(-.32, .48, .32, .84), -.004, 0, 'marble_white', .003, M @ T(a, 0, 0) @ Rz(pi / 2))
    gl = R.g('lid'); ML = M @ T(-.2, .16, z1 + .002) @ Rz(.13)
    rg = [[(x * p, y * q, z) for x, y in ((.6, -1.26), (.6, 1.26), (-.6, 1.26), (-.6, -1.26))] for p, q, z in ((.96, .98, 0), (1, 1, .03), (1, 1, .13), (.94, .97, .16))]; rg.append([(x, y, .24) for x, y in ((.1, -.95), (.1, .95), (-.1, .95), (-.1, -.95))]); loft(gl, rg, 'stone_carved', True, True, True, ML)
    R.mk('lid_axis', ML @ Vector((0, 0, 0)), None, note='current pose of unnamed_lid; closed pose is x=-20.6 z=-74 rotation 0', yaw=.13)
    R.col('sarcophagus', (-.85, -1.5, 0), (.85, 1.5, .16), M); R.col('sarcophagus', (-.72, -1.37, .16), (.72, 1.37, 1.15), M)
    R.mk('candle', M @ Vector((.62, -1.2, .3)), (1, 0, 0)); R.mk('candle', M @ Vector((.62, 1.2, .3)), (1, 0, 0)); MB = walls['west'] @ T(4, 0, 1.5); candle_corbel(R.g('wall_west'), MB); R.mk('candle', MB @ Vector((0, -.12, 0)), (1, 0, 0))
    R.mk('hide', (-23.9, 77.5, F), (1, -1, 0), note='corner behind the sarcophagus')
    R.zone('west_side', -24.1, -22.2, 72.8, 77.6, F, 'clear floor'); R.zone('door_lane', -19.4, -16.4, 73, 75, F, 'keep clear')
    R.lights = [[-19.7, 72.8, F + .6, 9], [-19.7, 75.2, F + .6, 9], [-24.0, 74, F + 1.85, 9]]
    e = F + 1.62; R.cams = [['a', (-16.9, 74.4, e), (-23, 73.6, F + 1.0), 85], ['b', (-23.6, 71.2, e), (-17, 76, F + 1.1), 85], ['tally', (-22.4, 74.8, e - .4), (-24.4, 73.6, F + .9), 75]]
    return R
