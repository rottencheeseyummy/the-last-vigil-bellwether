from parts import *
H = 7.


def build():
    R = Room('entrance', dirt=.7, wet=.08, wear=.7, seed=7); rnd = R.rnd
    X, Y = 7., 6.; st = 'stone_carved'; ok, wp = 'wood_oak', 'wood_panel'
    WH, CT = 2.45, 5.75          # wainscot height, underside of the entablature
    walls = {'south': wall_frame((X, -Y, 0), (0, -1, 0)), 'north': wall_frame((-X, Y, 0), (0, 1, 0)), 'east': wall_frame((X, Y, 0), (1, 0, 0)), 'west': wall_frame((-X, -Y, 0), (-1, 0, 0))}
    LEN = dict(south=14., north=14., east=12., west=12.)
    WX = 3.55; ww, sill, spr, ri = 1.5, 1.05, 3.75, 1.2
    dl = {'south': 'D_ENTRANCE', 'north': 'D_HALL', 'east': 'D_OFFICE', 'west': None}
    for k, M in walls.items():
        g = R.g('wall_' + k); L = LEN[k]
        door = [hole_local(M, dl[k])] if dl[k] else []
        ah = []; stops = [(d[0] - (.75 if k == 'south' else 1.32 if k == 'north' else .2), 0, d[2] + (.75 if k == 'south' else 1.32 if k == 'north' else .2), 0) for d in door]
        if k == 'south':
            for c in (7 - WX, 7 + WX):
                lp = arch_loop(ww, sill, spr, ri, 8, c); ah.append(lp); MW = M @ T(c, 0, 0)
                ribbon(g, lp, 0, .2, st, M, True, True)
                tracery(R.g('windows'), MW, ww, sill, spr, ri, st, 'glass_clear', y=.11, lights=2, bar=.09, depth=.11, gg=R.g('glass'))
                for z in (1.6, 2.15, 2.7, 3.25): box(R.g('windows'), (-ww / 2, .095, z), (ww / 2, .12, z + .025), 'iron_black', .003, M=MW)
                frame_path(R.g('windows'), arch_loop(ww, sill, spr, ri, 8), prof_casing(.2, .09), ok, (0, 3), MW)
                box(R.g('windows'), (-ww / 2 - .28, -.2, sill - .07), (ww / 2 + .28, .1, sill), ok, .012, M=MW, grain=0)
                R.mk('window', MW @ Vector((0, 0, 2.6)), (0, 1, 0))
                stops.append((c - ww / 2 - .24, 0, c + ww / 2 + .24, 0))
        wall_bands(R, g, M, L, [(0, WH, 'plaster_aged', 0), (WH, CT + .4, 'wallpaper_damask', 0), (CT + .4, H, 'plaster_aged', 0)] if k != 'south' else [(0, CT + .4, 'wallpaper_damask', 0), (CT + .4, H, 'plaster_aged', 0)], door, .7, .2, ok, arch_holes=ah, threshold='marble_dark_floor')
        gg = R.g('wainscot_' + k)
        for a, b in gaps(L, stops): wainscot(gg, M, a, b, WH, wp, .66, .24, .95 if False else None, rail=ok)
        # upper row of small panels, a frieze under the cap
        if k == 'south':
            for c in (7 - WX, 7 + WX): wainscot(gg, M, c - ww / 2 - .24, c + ww / 2 + .24, sill - .07, wp, .6, .24, top=False, rail=ok)
        # engaged columns
        pos = dict(south=[7 - 5.45, 7 - 2.1, 7 + 2.1, 7 + 5.45], north=[7 - 5.6, 7 - 3.15, 7 + 3.15, 7 + 5.6], east=[1.6, 4.2, 7.8, 10.4], west=[1.6, 4.2, 7.8, 10.4])[k]
        for c in pos:
            engaged_column(R.g('columns_' + k), M @ T(c, 0, 0), .2, CT, 1.0, 'marble_dark_floor', st, 'gold_leaf', ok)
            R.col('columns', (c - .3, -.45, 0), (c + .3, 0, 3), M)
            box(g, (c - .3, -.42, CT), (c + .3, 0, CT + .42), st, .01, '+y', M=M)
        # entablature between and over the columns
        moulding(g, M, 0, L, CT, [(0, 0), (.1, 0), (.1, .1), (.13, .11), (.13, .22), (.1, .23), (.1, .42), (0, .42)], st)
        if k == 'east':
            d = door[0]; casing(g, M, d[0], d[2], 0, d[3], ok, .17, .07)
            c = (d[0] + d[2]) / 2
            # broken pediment with a bell cartouche
            for sx in (-1, 1): sweep(g, [(c + sx * .8, -.0, 2.64), (c + sx * .25, -.0, 2.95)], [(0, 0), (0, .13), (.05, .13), (.05, .06), (.09, .0)], (0, -1, 0), ok, M=M, side=-sx)
            prism(g, foil_loop(c, 2.86, .16, 4, 7), -.1, 0, 'brass_aged', .015, M)
        if k == 'west':  # bronze dedication panel instead of a door
            tablet(g, M, 6., 2.85, 1.7, 2.1, ['BELLWETHER', 'MEMORIAL HOUSE', 'ERECTED 1911'], ts=.14)
        for lx in [c for c in pos]:
            pass
        col_wall(R, 'walls', M, L, 0, 4, door, .35)
        if k in ('east', 'west'):
            for c in (2.9, 9.1): R.mk('light', M @ Vector((c, -.02, 3.1)), M.to_3x3() @ Vector((0, -1, 0)))
        else:
            for c in ((7 - 4.4, 7 + 4.4) if k == 'north' else (7 - 6.3, 7 + 6.3)): R.mk('light', M @ Vector((c, -.02, 3.1)), M.to_3x3() @ Vector((0, -1, 0)))
    # crown cornice + ceiling
    gc = R.g('ceiling'); ring_moulding(gc, (-X, -Y, X, Y), 6.68, prof_cornice(.5, .5), 'plaster_aged')
    # dentils
    for k, M in walls.items():
        n = int(LEN[k] / .28)
        for i in range(n): box(gc, (.05 + i * .28, -.2, 6.27), (.05 + i * .28 + .14, -.05, 6.39), 'plaster_aged', 0, '+y+z', M=M)
    xs = [-7, -5, -3, -1, 1, 3, 5, 7]; ys = [-6, -3.6, -1.2, 1.2, 3.6, 6]; bw, zb, zt = .17, 6.66, 6.98
    def cell(x0, y0, x1, y1, big=False):
        a = (x0 + bw, y0 + bw, x1 - bw, y1 - bw)
        ring_moulding(gc, a, zt, [(0, zb - zt), (.03, zb - zt), (.05, zb - zt + .06), (.05, -.13), (.09, -.1), (.13, -.03), (.13, 0)], ok)
        grid(gc, lambda u, v: (lerp(a[0], a[2], u), lerp(a[1], a[3], v), zt), 6 if big else 2, 6 if big else 2, 'plaster_aged', flip=True)
        c = ((x0 + x1) / 2, (y0 + y1) / 2)
        if not big:
            ring_moulding(gc, (a[0] + .3, a[1] + .3, a[2] - .3, a[3] - .3), zt, [(0, 0), (-.0, -.03), (.05, -.04), (.07, 0)], 'plaster_aged')
            lathe(gc, [(.0, -.09), (.05, -.08), (.07, -.04), (.16, -.05), (.2, 0)], 'gold_leaf', 10, T(c[0], c[1], zt))
    for i in range(7):
        for j in range(5):
            if 2 <= i <= 4 and 1 <= j <= 3: continue
            cell(xs[i], ys[j], xs[i + 1], ys[j + 1])
    cell(-3, -3.6, 3, 3.6, True)
    # beam soffits
    for sx in (-1, 1):
        for sy in (-1, 1): box(gc, (sx * 1 - bw, sy * 3.6 - bw, zb), (sx * 1 + bw, sy * 3.6 + bw, zb + .1), ok, .012, '+z')
    def soff(x0, y0, x1, y1):
        box(gc, (x0, y0, zb), (x1, y1, zb + .1), ok, .012, '+z', grain=0 if x1 - x0 > y1 - y0 else 1)
    for x in xs[1:-1]:
        if abs(x) == 1:
            soff(x - bw, -6, x + bw, -3.6 - bw); soff(x - bw, 3.6 + bw, x + bw, 6)
        else: soff(x - bw, -6, x + bw, 6)
    for i in range(7):
        for y in ys[1:-1]:
            if 2 <= i <= 4 and abs(y) < 2: continue
            soff(xs[i] + bw * (i > 0), y - bw, xs[i + 1] - bw * (i < 6), y + bw)
    # the rose
    Mr = T(0, 0, zt)
    lathe(gc, [(.12, -.3), (.2, -.29), (.24, -.22), (.4, -.2), (.46, -.12), (.62, -.1), (.66, -.05), (.95, -.06), (1.0, -.1), (1.08, -.1), (1.12, -.02), (1.6, -.012), (1.66, -.07), (1.8, -.08), (1.9, -.02), (1.94, 0)], 'plaster_aged', 48, Mr)
    lathe(gc, [(.001, -.34), (.1, -.33), (.12, -.3)], 'brass_aged', 16, Mr)
    for i in range(16):
        a = 2 * pi * i / 16
        prism(gc, [(0, -.055), (.18, -.1), (.34, -.03), (.4, 0), (.34, .03), (.18, .1), (0, .055)], -.05, 0, 'plaster_aged', .02, Mr @ Rz(a) @ T(.66 + (0 if i % 2 else .0), 0, -.02) @ Rx(pi / 2) @ S(.8, 1, 1))
        prism(gc, [(0, -.07), (.2, -.05), (.42, 0), (.2, .05), (0, .07)], -.05, 0, 'plaster_aged', .015, Mr @ Rz(a) @ T(1.14, 0, 0) @ Rx(pi / 2))
    R.mk('chandelier', (0, 0, zt - .34))
    # north arch to the hall
    gp = R.g('portal_north'); M = walls['north']
    gothic_portal(gp, M, 7, 2.4, 3.2, st, spring=3.35, rise=2.15, W=4.1, dep=.42)
    casing(gp, M, 7 - 1.2, 7 + 1.2, 0, 3.2, ok, .2, .08, head=False)
    gp = R.g('portal_south'); M = walls['south']
    casing(gp, M, 7 - 1.2, 7 + 1.2, 0, 3.2, ok, .24, .1, head=True)
    prism(gp, [(7 + x, 3.6 + z) for x, z in arch_curve(2.9, 1.35, 8)] , -.05, 0, ok, .01, M)
    frame_path(gp, [(7 + x, 3.6 + z) for x, z in arch_curve(2.9, 1.35, 8)], prof_gothic(.2, .14), ok, (7, 3.6), M)
    frame_loop(gp, foil_loop(7, 4.15, .42, 4, 5), prof_bar(.07, .06), ok, M, -.05)
    for sx in (-1, 1): frame_loop(gp, foil_loop(7 + sx * .85, 3.92, .2, 3, 4, pi / 2), prof_bar(.05, .05), ok, M, -.05)

    # ------------------------------------------------ floor
    gf = R.g('floor'); md, mw = 'marble_dark_floor', 'marble_white'; b1, b2 = .7, .85
    zz = .0
    def ring(o, i, mat, seg):
        for (ax, ay, bx, by) in ((-X + o, -Y + o, X - o, -Y + i), (-X + o, Y - i, X - o, Y - o), (-X + o, -Y + i, -X + i, Y - i), (X - i, -Y + i, X - o, Y - i)):
            n = max(1, round(max(bx - ax, by - ay) / seg))
            for q in range(n):
                if bx - ax > by - ay: p = [(lerp(ax, bx, q / n), ay), (lerp(ax, bx, (q + 1) / n), ay), (lerp(ax, bx, (q + 1) / n), by), (lerp(ax, bx, q / n), by)]
                else: p = [(ax, lerp(ay, by, q / n)), (bx, lerp(ay, by, q / n)), (bx, lerp(ay, by, (q + 1) / n)), (ax, lerp(ay, by, (q + 1) / n))]
                slab(gf, p, 0, mat, .002, .003, (0, 0), rnd)
    ring(0, b1, md, 1.0); ring(b1, b2, mw, 1.4); ring(b2, 1.0, md, 1.5)
    MR = 1.75
    tiles(gf, -X + 1, X - 1, -Y + 1, Y - 1, 0, .5, [md, mw], rnd, skip=lambda r: all(hypot(*p) < MR - .02 for p in r), bev=.002, wear=.0015)
    def sector(r0, r1, a0, a1, mat, n=3, z=.004):
        P = [(r1 * cos(lerp(a0, a1, i / n)), r1 * sin(lerp(a0, a1, i / n))) for i in range(n + 1)] + [(r0 * cos(lerp(a1, a0, i / n)), r0 * sin(lerp(a1, a0, i / n))) for i in range(n + 1)] if r0 > 0 else None
        slab(gf, P, z, mat, .002, .004, (0, 0), rnd)
    for i in range(24): sector(1.5, MR, 2 * pi * i / 24, 2 * pi * (i + 1) / 24, md, 2)
    for i in range(16): sector(1.44, 1.5, 2 * pi * i / 16, 2 * pi * (i + 1) / 16, 'brass_aged', 3)
    for i in range(8):   # eight-point star
        a = pi / 8 + i * pi / 4; A = lambda r, t: (r * cos(t), r * sin(t))
        r1 = 1.44
        slab(gf, [A(.36, a - pi / 8), A(.62, a - pi / 8 + pi / 8 * 0), A(r1, a), A(.62, a + pi / 8)][0:0] or [A(.3, a - pi / 8), A(.72, a - pi / 8), A(r1, a)], .004, mw, .002, .004, (0, 0), rnd)
        slab(gf, [A(.3, a - pi / 8), A(r1, a), A(.72, a + pi / 8), A(.3, a + pi / 8)], .004, 'marble_white' if False else md, .002, .004, (0, 0), rnd)
        n = 3; b = a + pi / 8
        slab(gf, [A(.72, b), A(r1, a)][:1] + [A(r1, a + pi / 4)] + [A(r1, lerp(a + pi / 4, a, k / 4)) for k in range(1, 5)], .004, st if i % 2 else 'stone_floor', .002, .004, (0, 0), rnd)
    for i in range(8): sector(.24, .3, 2 * pi * i / 8 + pi / 8, 2 * pi * (i + 1) / 8 + pi / 8, 'brass_aged', 2, .0045)
    slab(gf, circle_loop(0, 0, .24, 20), .004, md, .002, .004, (0, 0), rnd)
    prism(gf, [(-.13, -.12), (.13, -.12), (.13, -.09), (.095, -.06), (.08, .05), (.05, .1), (.02, .12), (.02, .15), (-.02, .15), (-.02, .12), (-.05, .1), (-.08, .05), (-.095, -.06), (-.13, -.09)], -.0065, 0, 'brass_aged', .0015, Rx(-pi / 2))   # inlaid bell
    grid(gf, lambda u, v: (lerp(-X, X, u), lerp(-Y, Y, v), -.006), 4, 4, 'engraving_dark')
    R.col('floor', (-X - .3, -Y - .3, -.3), (X + .3, Y + .3, 0))
    R.zone('west_wall', -6.4, -4.2, -4.8, 4.8, 0, 'bench, umbrella stand, long-case clock'); R.zone('east_wall_south', 4.4, 6.4, -4.8, -1.2, 0); R.zone('east_wall_north', 4.4, 6.4, 1.2, 4.8, 0)
    R.zone('centre', -1.7, 1.7, -1.7, 1.7, 0, 'medallion, keep open'); R.zone('lane', -1.6, 1.6, -6, 6, 0, 'door to door, keep open')
    R.mk('hide', (-6.4, -5.4, 0), (1, 1, 0), note='corner beside the window')
    for m in R.marks:
        if m['kind'] == 'light': p = Vector(m['p']) + Vector(m['face']) * .3; R.lights.append([p.x, p.y, 3.2, 14])
    R.lights.append([0, 0, 4.9, 130, (1, .75, .5), .35])
    e = 1.62
    R.cams = [['in', (0, -5.5, e), (0, 6, e + 1.3)], ['back', (-2.2, 4.8, e), (1.2, -6, e + 1.2)], ['corner', (-5.6, -4.6, e), (7, 3, e + 1.2)], ['ceil', (-3, -3, e), (1, 1.5, 7), 85], ['floor', (0, -4.2, 2.6), (0, .4, 0), 75], ['wall', (3.6, -1.6, e), (7, .4, e + .2), 75]]
    return R
