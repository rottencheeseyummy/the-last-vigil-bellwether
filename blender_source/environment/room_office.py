from parts import *


def build():
    R = Room('office', dirt=1.0, wet=.15, wear=1., seed=94); rnd = R.rnd
    X0, X1, Y0, Y1, H = 7.4, 14.4, -3.5, 3.5, 3.4; ok, wp, pl = 'wood_oak', 'wood_panel', 'plaster_aged'
    WH = 1.25
    walls = dict(south=(wall_frame((X1, Y0, 0), (0, -1, 0)), 7.), north=(wall_frame((X0, Y1, 0), (0, 1, 0)), 7.), east=(wall_frame((X1, Y1, 0), (1, 0, 0)), 7.), west=(wall_frame((X0, Y0, 0), (-1, 0, 0)), 7.))
    ww, sill, wh = 1.5, 1.0, 1.75
    for k, (M, L) in walls.items():
        g = R.g('wall_' + k); door = [hole_local(M, 'D_OFFICE')] if k == 'west' else []; hs = list(door)
        win = (3.5 - ww / 2, sill, 3.5 + ww / 2, sill + wh)
        # lost plaster: a shallow broken patch showing laths/brick
        patches = dict(south=[(5.3, 2.25, .5, .3)], north=[(1.3, 2.35, .42, .33), (4.9, 1.75, .28, .2)], east=[(1.2, 2.0, .35, .42)], west=[(5.6, 2.3, .45, .28)])[k]; ah = []
        for cx, cz, a, b in patches:
            lp = [(cx + a * cos(t) * (1 + .35 * noise.noise(Vector((cos(t) * 2, sin(t) * 2, cx)))), cz + b * sin(t) * (1 + .4 * noise.noise(Vector((cos(t) * 2, sin(t) * 2, cx + 9))))) for t in [2 * pi * i / 22 for i in range(22)]]
            ah.append(lp); ribbon(g, lp, 0, .022, pl, M, True, True)
            prism(g, lp, .045, .05, 'engraving_dark', 0, M, sides=False)
            z = cz - b * 1.3
            while z < cz + b * 1.3:      # laths
                box(g, (cx - a * 1.4, .022 + rnd.uniform(0, .004), z), (cx + a * 1.4, .034, z + .034), 'timber_rot', .002, '+y', M=M, grain=0); z += .044
        if k == 'east':
            wall_bands(R, g, M, L, [(0, 2.95, pl, 0), (2.95, H, pl, 0)], [win], .5, .2, ok, arch_holes=ah)
        else: wall_bands(R, g, M, L, [(0, 2.95, pl, 0), (2.95, H, pl, 0)], hs, .5, .2, ok, threshold='wood_floor', arch_holes=ah)
        gt = R.g('trim')
        st = [(d[0] - .18, 0, d[2] + .18, 0) for d in door]
        if k == 'east':
            wainscot(gt, M, 0, win[0] - .17, WH, wp, .58, .2, rail=ok); wainscot(gt, M, win[2] + .17, L, WH, wp, .58, .2, rail=ok); wainscot(gt, M, win[0] - .17, win[2] + .17, sill - .06, wp, .6, .2, top=False, rail=ok)
        else:
            for a, b in gaps(L, st): wainscot(gt, M, a, b, WH, wp, .58, .2, rail=ok)
        for a, b in gaps(L, [(win[0] - .15, 0, win[2] + .15, 0)] if k == 'east' else []): moulding(gt, M, a, b, 2.62, prof_rail(.045, .06), ok)
        moulding(gt, M, 0, L, H - .22, [(0, 0), (.02, 0), (.03, .03)] + cove(.03, .03, .16, .19, 4) + [(.17, .22), (0, .22)], pl)
        for d in door: casing(gt, M, d[0], d[2], 0, d[3], ok, .16, .055)
        for _ in range(3): x = rnd.uniform(.5, 2.4 if k == 'east' else L - .5); tube(gt, [(x - .02, -.045, 2.68), (x, -.055, 2.60), (x + .0, -.05, 2.56)], .004, 'brass_aged', 5, M)
        if k == 'east':
            gw = R.g('window'); c = 3.5; x0, x1 = c - ww / 2, c + ww / 2; z1 = sill + wh
            casing(gw, M, x0, x1, sill, z1, ok, .14, .05, plinth=False)
            box(gw, (x0 - .2, -.12, sill - .045), (x1 + .2, .1, sill), ok, .01, M=M, grain=0)
            for (za, zb, y) in ((sill, sill + wh / 2 + .03, .1), (sill + wh / 2 - .03, z1, .135)):
                for a, b in ((x0, x0 + .055), (x1 - .055, x1)): box(gw, (a, y, za), (b, y + .035, zb), ok, .005, M=M)
                for a, b in ((za, za + .06), (zb - .045, zb)): box(gw, (x0, y, a), (x1, y + .035, b), ok, .005, M=M, grain=0)
                for q in (1, 2): xx = lerp(x0, x1, q / 3); box(gw, (xx - .011, y + .006, za), (xx + .011, y + .03, zb), ok, .003, M=M)
                gg = R.g('glass'); gg.add([(x0, y + .018, za), (x1, y + .018, za), (x1, y + .018, zb), (x0, y + .018, zb)], [[0, 1, 2, 3]], 'glass_clear', None, M)
            lathe(gw, [(.03, 0), (.025, .01), (.01, .015), (.012, .03), (0, .032)], 'brass_aged', 8, M @ T(c, .1, sill + wh / 2 + .015) @ Rx(pi / 2))
            radiator(R.g('radiator'), M @ T(c, -.02, 0), 1.25, .68); R.col('props', (c - .7, -.24, 0), (c + .8, 0, .85), M); R.mk('window', M @ Vector((c, 0, 1.9)), (-1, 0, 0))
        col_wall(R, 'walls', M, L, 0, H, door, .3)
    R.g('trim')
    # ceiling: sagging, with the relief of a water stain and a long crack
    stain = Vector((12.3, 1.7))
    def cz(x, y):
        d = hypot(x - stain.x, (y - stain.y) * 1.2); r = 1.05 + .25 * noise.noise(Vector((x * 1.1, y * 1.1, 3)))
        return H - .035 * clamp(1 - d / r) - .009 * math.exp(-((d - r) / .05) ** 2) - .006 * math.exp(-((d - r * .72) / .05) ** 2) - .012 * max(0, noise.noise(Vector((x * .5, y * .5, 7))))
    gc = R.g('ceiling'); grid(gc, lambda u, v: (lerp(X0, X1, u), lerp(Y0, Y1, v), cz(lerp(X0, X1, u), lerp(Y0, Y1, v))), 70, 70, pl, flip=True)
    def crack(p, a, n, w):
        L_, R_ = [], []
        for i in range(n):
            q = w * (1 - i / n) * rnd.uniform(.5, 1.2); s = (-sin(a), cos(a))
            L_.append((p[0] + s[0] * q, p[1] + s[1] * q)); R_.append((p[0] - s[0] * q, p[1] - s[1] * q))
            if n > 12 and i in (6, 13, 19): crack(p, a + rnd.choice([-.9, .8]), 7, w * .6)
            a += rnd.uniform(-.5, .5); p = (p[0] + .11 * cos(a), p[1] + .11 * sin(a))
        for i in range(n - 1):
            q = [L_[i], R_[i], R_[i + 1], L_[i + 1]]; gc.add([(x, y, cz(x, y) - .002) for x, y in q], [[0, 1, 2, 3] if area2(q) < 0 else [3, 2, 1, 0]], 'engraving_dark')
    crack((12.0, 2.3), -2.5, 30, .005); crack((12.9, 1.2), -.6, 12, .004)
    R.vc_hook = lambda nm, p, n, d, w, b: (d + (.55 * clamp(1.15 - hypot(p.x - stain.x, (p.y - stain.y) * 1.2)) + (.35 if .95 < hypot(p.x - stain.x, (p.y - stain.y) * 1.2) < 1.15 else 0)) if nm == 'ceiling' else d, w + (.4 * clamp(1 - hypot(p.x - stain.x, p.y - stain.y)) if nm == 'ceiling' else 0), b)
    lathe(gc, [(.05, -.05), (.12, -.045), (.16, -.02), (.26, -.025), (.3, 0)], pl, 20, T(10.9, 0, H - .004)); R.mk('chandelier', (10.9, 0, H - .05), None, note='office ceiling lamp')
    gf = R.g('floor'); boards(gf, X0, X1, Y0, Y1, 0, rnd, .12, 2.4, along='x'); gf.add([(X0, Y0, -.012), (X1, Y0, -.012), (X1, Y1, -.012), (X0, Y1, -.012)], [[0, 1, 2, 3]], 'engraving_dark')
    R.col('floor', (X0 - .3, Y0 - .3, -.3), (X1 + .3, Y1 + .3, 0))
    R.zone('desk', 10.4, 12.9, -1.4, 1.4, 0, 'desk facing the door'); R.zone('north_wall', 7.7, 14.1, 2.7, 3.4, 0, 'filing cabinets, bookcase'); R.zone('south_wall', 7.7, 14.1, -3.4, -2.7, 0, 'sofa, safe, key cabinet'); R.zone('door_swing', 7.4, 8.8, -.9, .9, 0, 'keep clear')
    R.mk('light', (X0 + .02, 1.6, 1.95), (1, 0, 0)); R.mk('picture', (9.2, Y1, 1.95), (0, -1, 0), size=[.8, .6]); R.mk('picture', (12.6, Y1, 1.95), (0, -1, 0), size=[.8, .6]); R.mk('picture', (9.4, Y0, 1.95), (0, 1, 0), size=[1.0, .7])
    R.mk('hide', (12, 0, 0), (-1, 0, 0), note='kneehole of the desk')
    R.lights = [[10.9, 0, 2.5, 55, (1, .75, .5), .15], [8, 1.6, 2.1, 8]]
    R.cams = [['a', (7.8, -2.9, 1.62), (13.6, 2.6, 1.5)], ['b', (13.6, 3.0, 1.62), (7.6, -1.2, 1.4)], ['ceil', (10.2, -.6, 1.62), (12.2, 1.6, 3.4), 80]]
    return R
