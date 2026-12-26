from parts import *


def drape(g, x0, x1, z0, z1, y, folds, amp, rnd, mat='velvet_black', M=None, gather=None, nz=10, flip=False):
    """hanging cloth: folds deepen downwards; gather=(z, factor, side) ties it back"""
    n = folds * 6; ph = rnd.random() * 6; js = [rnd.uniform(.7, 1.3) for _ in range(folds + 2)]
    def fn(u, v):
        z = lerp(z1, z0, v); x = lerp(x0, x1, u); k = u * folds; a = amp * js[int(k)] * (.45 + .55 * v)
        if gather:
            gz, gf, side = gather; t = math.exp(-((z - gz) / .42) ** 2) if z > gz else math.exp(-((z - gz) / .9) ** 2)
            w = lerp(1, gf, t); x = lerp(x0 if side < 0 else x1, x, w); a *= lerp(1, 1.4, t)
        return (x + .012 * sin(k * 9 + ph), y + a * sin(2 * pi * k + ph + .4 * v), z + .02 * sin(k * 2 * pi) * (v > .99))
    grid(g, fn, n, nz, mat, flip=not flip, M=M)
    grid(g, lambda u, v: tuple(Vector(fn(u, v)) + Vector((0, .006, 0))), n, nz, mat, flip=flip, M=M)


def build():
    R = Room('mourning', dirt=.95, wet=.12, wear=.8, seed=33); rnd = R.rnd
    X0, X1, Y0, Y1, H = 14., 20., 15., 22., 3.6; st, wp, pl = 'stone_carved', 'wood_panel', 'plaster_aged'
    walls = dict(south=(wall_frame((X1, Y0, 0), (0, -1, 0)), 6.), north=(wall_frame((X0, Y1, 0), (0, 1, 0)), 6.), east=(wall_frame((X1, Y1, 0), (1, 0, 0)), 7.), west=(wall_frame((X0, Y0, 0), (-1, 0, 0)), 7.))
    AW, AS, AR, AD = 2.7, 1.95, 1.2, 1.15    # alcove
    for k, (M, L) in walls.items():
        g = R.g('wall_' + k); door = [hole_local(M, 'D_MOURNING')] if k == 'west' else []; ah = []
        if k == 'east':
            lp = arch_loop(AW, 0, AS, AR, 9, 3.5)
            sheet(g, [(0, 0), (0, H), (L, H), (L, 0)] + lp[::-1], [], pl, M, .6)
        else: wall_bands(R, g, M, L, [(0, 1.05, pl, 0), (1.05, H, pl, 0)], door, .6, .2, 'wood_oak', threshold='wood_floor')
        stops = [(d[0] - .18, 0, d[2] + .18, 0) for d in door] + ([(3.5 - AW / 2 - .3, 0, 3.5 + AW / 2 + .3, 0)] if k == 'east' else [])
        gt = R.g('trim')
        for a, b in gaps(L, stops): wainscot(gt, M, a, b, 1.05, wp, .5, .18, rail='wood_oak')
        for d in door: casing(gt, M, d[0], d[2], 0, d[3], 'wood_oak', .16, .055)
        # blind tracery: a row of tall lancets with trefoils
        gb = R.g('tracery_' + k); n = {6.: 4, 7.: 5}[L]; w = L / n
        for i in range(n):
            cx = w * (i + .5)
            if any(s[0] - .35 < cx + w / 2 - .1 and cx - w / 2 + .1 < s[2] + .35 for s in stops): continue
            MW = M @ T(cx, 0, 0); ow = w - .34
            frame_path(gb, [(-ow / 2, 1.13)] + [(x, 2.25 + z) for x, z in arch_curve(ow, ow * .72, 7)] + [(ow / 2, 1.13)], prof_gothic(.13, .09), st, (0, 2), MW)
            for q in (-1, 1): frame_path(gb, [(q * ow / 4 - ow / 4 + .03, 1.13)] + [(q * ow / 4 + x, 2.1 + z) for x, z in arch_curve(ow / 2 - .06, .36, 5)] + [(q * ow / 4 + ow / 4 - .03, 1.13)], prof_bar(.045, .05), st, (q * ow / 4, 1.9), MW, caps=False)
            frame_loop(gb, foil_loop(0, 2.25 + ow * .36, .17, 3, 5, pi / 2), prof_bar(.045, .05), st, MW)
            if k in ('south', 'north') and i in (1, 2): R.mk('light', MW @ Vector((0, -.02, 1.75)), M.to_3x3() @ Vector((0, -1, 0)))
        moulding(gt, M, 0, L, H - .32, [(0, 0), (.04, 0), (.05, .04)] + cove(.05, .04, .2, .24, 4) + [(.22, .26), (.22, .32), (0, .32)], st)
        if k != 'east': col_wall(R, 'walls', M, L, 0, H, door, .3)
        else: R.col('walls', (0, 0, 0), (3.5 - AW / 2, .3, H), M); R.col('walls', (3.5 + AW / 2, 0, 0), (L, .3, H), M)
    # ---------------- alcove
    M = walls['east'][0] @ T(3.5, 0, 0); g = R.g('alcove'); arc = arch_loop(AW, 0, AS, AR, 9)
    ribbon(g, arc, 0, AD, st, M, True, False, 2); sheet(g, arc, [], pl, M, .5, y=AD)
    g.add([(-AW / 2, 0, .0), (AW / 2, 0, .0), (AW / 2, AD, .0), (-AW / 2, AD, .0)], [[0, 1, 2, 3]], 'marble_dark_floor', None, M)
    frame_path(g, arc, prof_gothic(.28, .16), st, (0, 1), M)
    box(g, (-AW / 2, .02, 0), (AW / 2, AD, .15), 'marble_dark_floor', .015, '+y-z', M=M); box(g, (-AW / 2, .12, .15), (AW / 2, AD, .3), 'marble_dark_floor', .015, '+y-z', M=M)
    gd = R.g('drapes')
    drape(gd, -AW / 2 + .06, AW / 2 - .06, .3, 2.95, AD - .12, 11, .055, rnd, M=M)             # back cloth
    for s in (-1, 1): drape(gd, *sorted((s * (AW / 2 - .02), s * .12)), .02, 2.72, .02, 6, .05, rnd, M=M, gather=(1.25, .2, s), nz=18); tube(gd, [M @ Vector((s * (AW / 2 - .04), .03, 1.32)), M @ Vector((s * (AW / 2 - .2), -.08, 1.24)), M @ Vector((s * (AW / 2 - .36), .0, 1.25))], .014, 'gold_leaf', 6)
    # pelmet swags
    for i in range(3):
        x0, x1 = -AW / 2 + .02 + (AW - .04) * i / 3, -AW / 2 + .02 + (AW - .04) * (i + 1) / 3
        grid(gd, lambda u, v: (lerp(x0, x1, u), -.05 - .06 * sin(pi * u) * sin(pi * min(1, v * 1.2)) - .012 * sin(v * 26), 2.78 - .06 * v - .36 * v * sin(pi * u) ** .8), 12, 12, 'velvet_black', flip=True, M=M)
    tube(gd, [M @ Vector((-AW / 2 + .02, -.02, 2.78)), M @ Vector((AW / 2 - .02, -.02, 2.78))], .022, 'brass_aged', 8)
    for s in (-1, 1): R.mk('candle', M @ Vector((s * (AW / 2 - .22), .3, .3)), (-1, 0, 0))
    R.mk('altar', M @ Vector((0, .7, .3)), (-1, 0, 0), note='kneeler / catafalque / portrait stands here'); R.col('walls', (-AW / 2, AD, 0), (AW / 2, AD + .2, 3.2), M)
    for s in (-1, 1): R.col('walls', (s * AW / 2, 0, 0), (s * (AW / 2 + .2), AD, 3.2), M)
    R.col('floor', (-AW / 2, .1, 0), (AW / 2, AD, .3), M); R.col('floor', (-AW / 2, .0, 0), (AW / 2, .12, .15), M); R.col('floor', (-AW / 2, 0, -.3), (AW / 2, AD, 0), M)
    R.mk('hide', M @ Vector((AW / 2 - .35, .8, .3)), (-1, 0, 0), note='behind the tied-back curtain')
    # ---------------- ceiling: two shallow ribbed bays; floor
    gc, gr = R.g('ceiling'), R.g('ribs')
    for y0, y1 in ((Y0, 18.5), (18.5, Y1)): groin_vault(gc, gr, X0, X1, y0, y1, 2.95, .64, pl, st, n=6, ribw=.13, ribd=.11, k=1.5)
    for y in (Y0 + .05, 18.5, Y1 - .05): arch_rib(gr, T(17, y, 0), 6., 2.95, .64, st, .2, .14, 7, k=1.5)
    for x, s in ((X0, 1), (X1, -1)):
        cb = T(x, 18.5, 0); lathe(gr, [(.02, 2.5), (.07, 2.55), (.06, 2.62), (.13, 2.78), (.17, 2.82), (.17, 2.9)], st, 12, cb, cap1=True)
    for y in (16.75, 20.25): R.mk('chandelier', (17, y, 2.95 + .64 - .24))
    gf = R.g('floor'); boards(gf, X0, X1, Y0, Y1, 0, rnd, .15, 2.2); gf.add([(X0, Y0, -.012), (X1, Y0, -.012), (X1, Y1, -.012), (X0, Y1, -.012)], [[0, 1, 2, 3]], 'engraving_dark')
    grid(R.g('carpet'), lambda u, v: (lerp(14.9, 19.6, u), lerp(17.7, 19.3, v), 0 if u in (0, 1) or v in (0, 1) else .009 + .004 * noise.noise(Vector((u * 7, v * 3, 0)))), 24, 8, 'carpet_runner', uv=lambda u, v: (v * .8, u * 2.35))
    R.col('floor', (X0 - .3, Y0 - .3, -.3), (X1 + .3, Y1 + .3, 0))
    R.zone('seats_south', 14.6, 18.6, 15.4, 17.4, 0, 'two rows of chairs facing +x'); R.zone('seats_north', 14.6, 18.6, 19.6, 21.6, 0, 'two rows of chairs facing +x'); R.zone('aisle', 14, 19.9, 17.7, 19.3, 0, 'keep open')
    R.lights = [[m['p'][0], m['p'][1], m['p'][2] + (.3 if m['kind'] == 'candle' else -.7), 9 if m['kind'] == 'candle' else 26] for m in R.marks if m['kind'] in ('candle', 'chandelier')]
    for l in R.lights:
        if l[0] > 20: l[0] = 19.9
    R.cams = [['a', (14.3, 18.0, 1.62), (20, 18.7, 1.4), 85], ['b', (19.5, 21.4, 1.62), (14, 16, 1.7), 85]]
    return R
