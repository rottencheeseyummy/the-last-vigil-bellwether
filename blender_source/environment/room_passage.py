from parts import *
from room_archive import pipe_run, hanger
from room_maintenance import brick_patch


def build():
    R = Room('passage', dirt=1.3, wet=.85, wear=1., seed=304); rnd = R.rnd; F, H = -8., 2.8; bw, cd = 'stone_wall', 'concrete_damp'; sp, k = 2.34, 1.1
    A = (30.4, 33.4, 47.4, 75.4); B = (16.4, 30.4, 72.4, 75.4)
    defs = [('a_west', (30.4, 47.4), (-1, 0), 25., 'D_PASSTOP'), ('a_east', (33.4, 75.4), (1, 0), 28., None), ('a_south', (33.4, 47.4), (0, -1), 3., None), ('b_north', (16.4, 75.4), (0, 1), 17., None), ('b_south', (30.4, 72.4), (0, -1), 14., None), ('b_west', (16.4, 72.4), (-1, 0), 3., 'D_PASSAGE')]
    hy = 61.0
    for nm, (x, y), (ix, iy), L, op in defs:
        M = wall_frame((x, y, F), (ix, iy, 0)); g = R.g('wall_' + nm); door = [hole_local(M, op)] if op else []; ah = []; hs = list(door)
        n = int(L / 6)
        for i in range(n):
            cx = 2.5 + (L - 5) * (i + rnd.uniform(.2, .8)) / n
            if nm == 'a_east' and abs(cx - (75.4 - hy)) < 1.6: continue
        # render is gone in big sheets: lower wall slate/stone, upper brick
        bands = [(0, .95, 'stone_wall', 0), (.95, H, 'stone_wall', 0)]
        if nm == 'a_east':
            c = 75.4 - hy; rc = (c - .5, 0, c + .5, 2.05); wall_bands(R, g, M, L, [(0, H, bw, 0)], [rc], .6, .75, bw, threshold=cd)
            sheet(g, rect_loop(rc[0], 0, rc[2], 2.05), [], bw, M, .5, y=.75); box(g, (rc[0] - .15, -.03, 2.05), (rc[2] + .15, .1, 2.27), 'stone_carved', .015, '+y', M=M)
            R.mk('hide', M @ Vector((c, .4, 0)), (-1, 0, 0), note='blocked-up side opening, 0.75 m deep'); R.col('walls', (rc[0], .75, 0), (rc[2], .9, 2.1), M); R.col('floor', (rc[0], 0, -.3), (rc[2], .8, 0), M); R.col('walls', (rc[0] - .1, .25, 0), (rc[0], .8, 2.1), M); R.col('walls', (rc[2], .25, 0), (rc[2] + .1, .8, 2.1), M); hs = [rc]
        else: wall_bands(R, g, M, L, [(0, H, bw, 0)], door, .6, .2, cd, threshold=cd)
        col_wall(R, 'walls', M, L, 0, H, hs, .25)
        for a, b in gaps(L, [(h[0] - .02, 0, h[2] + .02, 0) for h in hs]): moulding(g, M, a, b, 0, [(0, 0), (.05, 0), (.05, .12), (0, .17)], cd)
        # brick-on-edge band at the springing, a few courses modelled proud / missing
        if L > 5:
            for i in range(int(L / .235)):
                if rnd.random() < .06: continue
                box(g, (i * .235 + .004, -.022 + rnd.uniform(-.006, .006), sp - .09), (i * .235 + .231, .0, sp - .015), bw, .005, '+y', M=M, rnd=rnd)
            for i in range(int(L * 1.6)):    # displaced stones
                x_, z_ = rnd.uniform(.4, L - .4), rnd.uniform(.25, 1.7)
                if any(h[0] - .4 < x_ < h[2] + .4 for h in hs): continue
                box(g, (x_ - rnd.uniform(.1, .22), -rnd.uniform(.012, .04), z_), (x_ + rnd.uniform(.1, .22), 0, z_ + rnd.uniform(.1, .2)), bw if rnd.random() < .7 else 'slate_ancient', .012, '+y', M=M, rnd=rnd)
        for d in door:
            for q in (-1, 1): e = d[0] if q < 0 else d[2]; box(g, (e, -.04, 0), (e + q * .16, 0, 2.3), 'stone_carved', .012, '+y-z', M=M)
            box(g, (d[0] - .25, -.05, 2.3), (d[2] + .25, 0, 2.52), 'stone_carved', .015, '+y', M=M)
    # vaults
    gv = R.g('vault_a'); gb = R.g('vault_b'); s_ = lambda t: shape_s(abs(t), k); dv = lambda x, y: -.018 * noise.noise(Vector((x * .9, y * .9, 0)))
    def barrel(g, fn, n): grid(g, fn, 12, n, bw, flip=True)
    barrel(gv, lambda u, v: (31.9 - 1.5 * cos(pi * u), lerp(47.4, 72.4, v), F + sp + (H - sp) * s_(cos(pi * u))), 32)
    barrel(gb, lambda u, v: (lerp(30.4, 16.4, v), 73.9 - 1.5 * cos(pi * u), F + sp + (H - sp) * s_(cos(pi * u))), 18)
    groin_vault(gb, Geo('x'), 30.4, 33.4, 72.4, 75.4, F + sp, H - sp, bw, bw, n=6, boss=False, k=k)
    gr = R.g('ribs')
    for y in [48.0 + 3.05 * i for i in range(9)]: arch_rib(gr, T(31.9, y, 0), 3., F + sp, H - sp, bw, .24, .09, 6, k=k)
    for x in [17.2 + 3.2 * i for i in range(5)]: arch_rib(gr, T(x, 73.9, 0) @ Rz(pi / 2), 3., F + sp, H - sp, bw, .24, .09, 6, k=k)
    # floor with a gutter along the outer wall
    ws = [(31.6, 56.5, .9, 1.), (31.9, 68.0, 1.1, 1.), (24.6, 73.7, .9, 1.)]; R.wetspots = ws
    for w in ws: R.mk('puddle', (w[0], w[1], F - .02), None, radius=w[2])
    gf = R.g('floor_a'); slab_field(gf, 30.4, 33.05, 47.4, 75.4, F, 'stone_floor', rnd, .95, .9, .09, .1, None, ws); sweep(gf, [(33.22, 47.4, F), (33.22, 75.4, F)], [(-.17, 0), (-.12, -.05), (.1, -.06), (.18, 0), (.18, -.2), (-.17, -.2)], (0, 0, 1), cd, caps=False)
    g2 = R.g('floor_b'); slab_field(g2, 16.4, 30.4, 72.4, 75.4, F, 'stone_floor', rnd, .95, 1., .09, .1, None, ws)
    for a in (A, B): grid(gf, lambda u, v: (lerp(a[0], a[1], u), lerp(a[2], a[3], v), F - .07), 3, 8, 'engraving_dark')
    R.col('floor', (30.1, 47.1, F - .3), (33.7, 75.7, F)); R.col('floor', (16.1, 72.1, F - .3), (30.4, 75.7, F))
    # pipes under the springing of the east/north wall
    gp = R.g('pipes'); x, y = 33.22, 75.22
    pipe_run(gp, [(x, 47.3, F + 1.78), (x, y, F + 1.78), (17.4, y, F + 1.78), (17.4, 75.5, F + 1.78)], .065, 'iron_rust', [((x, q, F + 1.78), (0, 1, 0)) for q in (50.2, 54.6, 65.0, 70.1)] + [((q, y, F + 1.78), (1, 0, 0)) for q in (28.2, 23.4)], 10)
    pipe_run(gp, [(x + .02, 47.3, F + 1.6), (x + .02, 57.3, F + 1.6), (x + .02, 57.3, F + .06), (x + .1, 57.3, F - .05)], .035, 'iron_black', [((x + .02, 57.3, F + 1.0), (0, 0, 1))], 8)
    pipe_run(gp, [(30.52, 50.2, F + 1.8), (30.52, 72.3, F + 1.8)], .025, 'metal_painted', (), 7)      # electrical conduit
    for q in [48.6 + 2.9 * i for i in range(9)]: box(gp, (x - .02, q - .015, F + 1.69), (33.4, q + .015, F + 1.715), 'iron_black', .003); box(gp, (x - .02, q - .015, F + 1.69), (x + .0, q + .015, F + 1.86), 'iron_black', .003)
    for q in (19.4, 22.4, 25.6, 29): box(gp, (q - .015, y - .02, F + 1.69), (q + .015, 75.4, F + 1.715), 'iron_black', .003)
    # fallen brick and grit
    ru = R.g('rubble')
    for c, m, sd in (((30.75, 66.0), 26, .3), ((28.6, 72.7), 16, .25), ((33.0, 51.6), 12, .22)):
        for _ in range(m):
            px, py = c[0] + rnd.gauss(0, sd), c[1] + rnd.gauss(0, sd * 1.8); sz = rnd.uniform(.05, .2)
            if not (30.45 < px < 33.35 and py < 75.3 or 16.5 < px < 30.4 and 72.45 < py < 75.3): continue
            rock(ru, T(px, py, F + sz * .25) @ Rz(rnd.random() * 6) @ Rx(rnd.uniform(-.4, .4)), (sz * 1.6, sz, sz * .6), bw, rnd)
    for q in (50.5, 58., 66.): R.mk('light', (31.9, q, F + H - .04), None, note='bulkhead lamp on the crown')
    for q in (27.0, 19.0): R.mk('light', (q, 73.9, F + H - .04), None, note='bulkhead lamp on the crown')
    R.lights = [[m['p'][0], m['p'][1], m['p'][2] - .25, 20] for m in R.marks if m['kind'] == 'light' and m['name'][-1] in '135']
    R.zone('a_lane', 31.0, 32.9, 47.6, 75.2, F, 'keep at least 1.2 m clear'); R.zone('a_west_side', 30.45, 30.9, 52, 71, F, 'crates against the wall'); R.zone('b_lane', 16.4, 30.4, 72.9, 74.9, F, 'keep clear')
    e = F + 1.62; R.cams = [['a', (31.7, 47.9, e), (31.9, 75, e - .1), 80], ['b', (32.6, 74.6, e), (17, 73.7, e - .1), 80], ['c', (31.2, 57.5, e), (33.4, 61.6, e - .4), 80]]
    return R
