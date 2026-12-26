from stairlib import *


def build():
    R = Room('stair_main', dirt=1.0, wet=.35, wear=1.1, seed=15); rnd = R.rnd; W, L, D, H = 4., 16., 8., 3.6
    R.M = T(0, 36.8, 0); R.walls = []; R.floor = lambda x, y: fl_line(y - 36.8, 1, L, D); sp, k = 2.2, 1.3
    ny = [2.4 + 2.8 * i for i in range(5)]     # niche positions
    F_ = lambda y: fl_line(y, 1, L, D)
    hol = []
    for s in (-1, 1):
        fx = (lambda y: L - y) if s > 0 else (lambda y: y); hol.append([arch_loop(.52, F_(y) + 1.12, F_(y) + 1.62, .38, 5, fx(y)) for y in ny])
    stair_shell(R, W, L, D, H, 50, sp, k, ('stone_wall', 'stone_wall'), ribs=[1. + 2.8 * i for i in range(6)], holes=hol, sag=lambda x, y, t: -.02 * noise.noise(Vector((x, y * .6, 0))))
    st = 'stone_carved'
    for s, MW, fx in R.walls:
        g = R.g('niches'); gt = R.g('trim')
        for i, y in enumerate(ny):
            lp = hol[(s + 1) // 2][i]; ribbon(g, lp, 0, .32, 'stone_wall', MW, True, True); prism(g, lp, .32, .33, 'stone_wall', 0, MW, sides=False)
            z = F_(y); MN = MW @ T(fx(y), 0, z)
            frame_loop(g, arch_loop(.52, 1.12, 1.62, .38, 5), [(-.02, .0), (0, .05), (.05, .06), (.09, .02), (.1, 0)], st, MN)
            box(g, (-.36, -.12, 1.03), (.36, .3, 1.12), st, .015, M=MN)
            R.mk('candle', MN @ Vector((0, .1, 1.12)), (-s, 0, 0))
        # raking skirting and string course
        for dz, pr in ((.0, [(-.3, 0), (-.3, .07), (.2, .07), (.25, .045), (.29, .03), (.31, 0)]), (sp - .02, [(0, 0), (.02, .03), (.07, .09), (.11, .09), (.13, 0)])):
            pts = [(fx(y), z + dz) for y, z in ((0, 0), (1, 0), (L - 1, -D), (L, -D))]
            path = [(x, 0, z) for x, z in pts]; t = (Vector(path[1]) - Vector(path[0])).cross(Vector((0, -1, 0))); sweep(gt, path, pr, (0, -1, 0), st, M=MW, side=1 if t.z > 0 else -1)
        handrail(R, R.g('handrail'), MW, fx, .55, L - .55, 1, L, D)
        R.col('walls', (0, 0, 0), (.01, .01, .01), MW)
    for nm, y, into, op in (('wall_top', 0, -1, 'D_STAIR'), ('wall_bottom', L, 1, 'D_CRYPT')):
        z = 0 if y == 0 else -D; M = R.M @ wall_frame((-W / 2 if into > 0 else W / 2, y, z), (0, into, 0)); h = hole_local(M, op); end_wall(R, nm, M, W, H, h, 'stone_wall', k, sp)
        g = R.g(nm); casing(g, M, h[0], h[2], 0, h[3], st, .26, .12, head=False)
        frame_loop(g, rect_loop(h[0] - .02, h[3] + .02, h[2] + .02, h[3] + .02 + .001), [(0, 0), (0, .001)], st, M) if False else None
    R.mk('light', (0, 37.6, 3.35), None, note='ceiling lamp, top landing'); R.mk('light', (0, 52.0, -8 + 3.35), None, note='ceiling lamp, bottom landing')
    for m in R.marks:
        if m['kind'] == 'candle' and int(m['name'][-2:]) % 2: p = Vector(m['p']) + Vector(m['face']) * .12; R.lights.append([p.x, p.y, p.z + .25, 8])
    R.zone('stair', -1.6, 1.6, 36.8, 52.8, 0, 'keep open')
    R.cams = [['down', (0, 37.2, 1.62), (0, 48, -4.6), 80], ['up', (.4, 52.2, -6.38), (0, 42, -.6), 80], ['side', (1.2, 41.5, -.35), (-2, 44, -2.2), 80]]
    return R
