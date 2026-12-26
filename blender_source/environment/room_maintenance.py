from parts import *
from room_archive import pipe_run, hanger, duct


def brick_patch(g, M, cx, cz, a, b, rnd):
    """hole in the render with real bricks behind it; returns the hole outline"""
    lp = [(cx + a * cos(t) * (1 + .4 * noise.noise(Vector((cos(t) * 2, sin(t) * 2, cx)))), cz + b * sin(t) * (1 + .4 * noise.noise(Vector((cos(t) * 2, sin(t) * 2, cx + 9))))) for t in [2 * pi * i / 20 for i in range(20)]]
    ribbon(g, lp, 0, .035, 'concrete_damp', M, True, True); prism(g, lp, .055, .06, 'engraving_dark', 0, M, sides=False)
    r = 0; z = cz - b * 1.45
    P = np.array(lp)
    while z < cz + b * 1.45:
        x = cx - a * 1.5 - (r % 2) * .11
        while x < cx + a * 1.5:
            q = np.array([(x + .1, z + .03), (x + .02, z + .03), (x + .2, z + .03)])
            if in_poly(q, lp).any(): box(g, (x, .03 + rnd.uniform(-.005, .008), z), (x + .21, .06, z + .063), 'stone_wall', .005, '+y', M=M, rnd=rnd)
            x += .222
        z += .075; r += 1
    return lp


def build():
    R = Room('maintenance', dirt=1.25, wet=.6, wear=1.1, seed=86); rnd = R.rnd
    X0, X1, Y0, Y1, H = 14., 20., 28., 34., 3.2; cd = 'concrete_damp'
    walls = dict(south=wall_frame((X1, Y0, 0), (0, -1, 0)), north=wall_frame((X0, Y1, 0), (0, 1, 0)), east=wall_frame((X1, Y1, 0), (1, 0, 0)), west=wall_frame((X0, Y0, 0), (-1, 0, 0))); L = 6.
    pt = dict(south=[(1.4, 1.1, .6, .5), (4.6, 2.3, .5, .35)], north=[(4.7, .8, .7, .45)], east=[(.8, 2.0, .35, .6)], west=[(4.9, 1.5, .5, .7)])
    for k, M in walls.items():
        g = R.g('wall_' + k); door = [hole_local(M, 'D_MAINT')] if k == 'west' else []
        ah = [brick_patch(g, M, *p, rnd) for p in pt[k]]
        if k == 'east':   # recess for the boiler
            rc = rect_loop(1.9, 0, 4.9, 2.6)
            out = [(0, 0), (0, H), (L, H), (L, 0)] + [(4.9, 0), (4.9, 2.6), (1.9, 2.6), (1.9, 0)]; sheet(g, out, ah, cd, M, .5)
            ribbon(g, rc, 0, 1.2, 'stone_wall', M, True, False, 2); sheet(g, rc, [], 'stone_wall', M, .5, y=1.2); g.add([(1.9, 0, 0), (4.9, 0, 0), (4.9, 1.2, 0), (1.9, 1.2, 0)], [[0, 1, 2, 3]], cd, None, M)
            box(g, (1.65, -.03, 2.6), (5.15, .16, 2.85), 'stone_carved', .015, '+y', M=M)
            R.col('walls', (0, 0, 0), (1.9, 1.3, H), M); R.col('walls', (4.9, 0, 0), (L, 1.3, H), M); R.col('walls', (1.9, 1.2, 0), (4.9, 1.4, H), M); R.col('floor', (1.9, 0, -.3), (4.9, 1.3, 0), M)
        elif k == 'north':  # shallow recess with the electrical panel
            sheet(g, [(0, 0), (0, H), (L, H), (L, 0)], ah + [rect_loop(1.5, .7, 2.9, 2.3)], cd, M, .5); ribbon(g, rect_loop(1.5, .7, 2.9, 2.3), 0, .18, cd, M, True, True); prism(g, rect_loop(1.5, .7, 2.9, 2.3), .18, .19, cd, 0, M, sides=False)
        else: wall_bands(R, g, M, L, [(0, H, cd, 0)], door, .5, .2, cd, threshold=cd, arch_holes=ah)
        for d in door: casing(R.g('fittings'), M, d[0], d[2], 0, d[3], 'metal_painted', .1, .03, head=False)
        if k != 'east': col_wall(R, 'walls', M, L, 0, H, door, .3)
        for a, b in gaps(L, [(d[0] - .12, 0, d[2] + .12, 0) for d in door] + ([(1.9, 0, 4.9, 0)] if k == 'east' else [])): moulding(g, M, a, b, 0, [(0, 0), (.05, 0), (.05, .1), (0, .14)], cd)
    # --- boiler: riveted horizontal drum on brick saddle, fire door, gauge
    M = walls['east'] @ T(3.4, .62, 0); b = R.g('boiler')
    for s in (-.9, .9): box(b, (s - .16, -.45, 0), (s + .16, .45, .62), 'stone_wall', .012, '-z', M=M)
    MB = M @ T(-1.22, 0, 1.18) @ Ry(pi / 2)
    lathe(b, [(.0, -.09), (.25, -.075), (.45, -.03), (.55, .03), (.56, .06), (.56, .1), (.58, .1), (.58, .16), (.56, .16), (.56, .78), (.58, .78), (.58, .86), (.56, .86), (.56, 1.58), (.58, 1.58), (.58, 1.66), (.56, 1.66), (.56, 2.3), (.58, 2.3), (.58, 2.36), (.55, 2.4), (.45, 2.46), (.25, 2.51), (0, 2.525)], 'metal_painted', 28, MB)
    for z in (.13, .82, 1.62, 2.33):
        for i in range(24): a = 2 * pi * i / 24; lathe(b, [(.014, 0), (.011, .009), (0, .012)], 'iron_black', 5, MB @ T(0, 0, z) @ Rz(a) @ T(.579, 0, 0) @ Ry(pi / 2))
    box(b, (-.42, -.68, .72), (.28, -.45, 1.3), 'iron_black', .02, M=M); box(b, (-.36, -.71, .78), (.02, -.67, 1.18), 'iron_rust', .012, M=M)
    for z in (.84, 1.08): tube(b, [(-.38, -.71, z), (-.38, -.71, z + .06)], .016, 'iron_black', 6, M); box(b, (-.38, -.725, z + .02), (-.12, -.705, z + .045), 'iron_black', .003, M=M)
    tube(b, bend([(-.02, -.71, .98), (-.02, -.77, .98), (.04, -.78, .9)], .02), .01, 'brass_aged', 6, M)
    lathe(b, [(.02, 0), (.02, .1), (.075, .1), (.085, .115), (.085, .14), (.075, .15), (0, .15)], 'brass_aged', 16, M @ T(.55, -.42, 1.55) @ Rx(pi / 2)); lathe(b, [(.0, .1515), (.07, .151)][::-1], 'ceramic', 16, M @ T(.55, -.42, 1.55) @ Rx(pi / 2))
    pipe_run(b, [M @ Vector((.2, 0, 1.7)), M @ Vector((.2, 0, 2.35)), M @ Vector((.2, -1.4, 2.35 + .45)), M @ Vector((.2, -5.6, 2.8))], .09, 'iron_rust', [(M @ Vector((.2, 0, 1.95)), (0, 0, 1)), (M @ Vector((.2, -2.6, 2.8)), (1, 0, 0))], 12, .2)
    pipe_run(b, [M @ Vector((-.7, 0, 1.7)), M @ Vector((-.7, 0, 2.2)), M @ Vector((-.7, .7, 2.2))], .13, 'iron_black', (), 14, .15)
    R.col('props', (-1.35, -.75, 0), (1.4, .6, 1.85), M)
    # --- electrical panel
    M = walls['north'] @ T(2.2, 0, 0); e = R.g('panel')
    box(e, (-.55, -.02, .85), (.55, .17, 2.2), 'metal_painted', .012, M=M); box(e, (-.47, -.028, .95), (.47, -.018, 2.1), 'marble_dark_floor', .003, M=M)
    for i in range(4):
        x = -.33 + i * .22
        for z in (1.72, 1.52): lathe(e, [(.02, 0), (.02, .03), (.012, .035), (0, .036)], 'brass_aged', 8, M @ T(x - .035, -.028, z) @ Rx(pi / 2)); lathe(e, [(.02, 0), (.02, .03), (.012, .035), (0, .036)], 'brass_aged', 8, M @ T(x + .035, -.028, z) @ Rx(pi / 2))
        tl = rnd.choice([0, 0, .9]); MS = M @ T(x, -.05, 1.52) @ Rx(tl)
        for s in (-.035, .035): box(e, (s - .006, -.008, 0), (s + .006, .008, .22), 'brass_aged', .002, M=MS)
        box(e, (-.05, -.012, .2), (.05, .012, .23), 'ceramic', .004, M=MS); lathe(e, [(.014, 0), (.018, .06), (.0, .075)], 'wood_oak', 8, MS @ T(0, 0, .23) @ Rx(pi / 3))
        for q in (-1, 1): lathe(e, [(.022, 0), (.026, .02), (.026, .05), (.018, .06), (0, .062)], 'ceramic', 10, M @ T(x + q * .04, -.028, 1.22) @ Rx(pi / 2))
    lathe(e, [(.08, 0), (.08, .03), (.07, .04), (0, .042)], 'iron_black', 16, M @ T(-.25, -.028, 1.98) @ Rx(pi / 2)); lathe(e, [(.08, 0), (.08, .03), (.07, .04), (0, .042)], 'iron_black', 16, M @ T(.25, -.028, 1.98) @ Rx(pi / 2))
    for x in (-.4, -.2, .1, .35): tube(e, [(x, .08, 2.2), (x, .08, 3.2)] if False else [(x, -.03, 2.32), (x, -.03, 3.2)], .013, 'iron_black', 6, M)
    R.mk('panel', M @ Vector((0, -.03, 1.5)), (0, -1, 0), note='fuse panel, interactable')
    # --- pipes along the south wall and ceiling, slop sink
    p = R.g('pipes'); y = Y0 + .22
    pipe_run(p, [(X0 - .1, y, 2.75), (X1 + .1, y, 2.75)], .06, 'iron_rust', [((x, y, 2.75), (1, 0, 0)) for x in (15.3, 18.4)]); pipe_run(p, [(X0 - .1, y, 2.55), (16.8, y, 2.55), (16.8, y, -.1)], .04, 'iron_black', [((16.8, y, 1.4), (0, 0, 1))], 8)
    pipe_run(p, [(X0 - .1, y + .02, 2.38), (17.4, y + .02, 2.38), (17.4, y + .02, 1.25), (17.4, y + .16, 1.2)], .02, 'brass_aged', (), 8, .06)
    for x in (14.9, 16.4, 18.9): hanger(p, x, y, 2.75, H, .06)
    s = R.g('sink'); MS = walls['south'] @ T(X1 - 17.4, 0, 0)
    for a in ((-.33, -.5, .55, .33, -.46, .92), (-.33, -.5, .55, -.29, 0, .92), (.29, -.5, .55, .33, 0, .92), (-.33, -.5, .52, .33, 0, .6), (-.33, -.05, .55, .33, 0, 1.15)): box(s, a[:3], a[3:], 'ceramic', .015, M=MS)
    for q in (-.25, .25): box(s, (q - .025, -.42, 0), (q + .025, -.37, .53), 'iron_rust', .004, M=MS)
    R.col('props', (-.33, -.5, 0), (.33, 0, 1.0), MS)
    gc = R.g('ceiling'); grid(gc, lambda u, v: (lerp(X0, X1, u), lerp(Y0, Y1, v), H - .015 * max(0, noise.noise(Vector((u * 5, v * 5, 1))))), 12, 12, cd, flip=True)
    for yy in (29.5, 31, 32.5): box(gc, (X0, yy - .12, H - .22), (X1, yy + .12, H), cd, .015, '+z')
    gf = R.g('floor'); dr = (16.3, 31.0)
    grid(gf, lambda u, v: (lerp(X0, X1, u), lerp(Y0, Y1, v), -.02 * clamp(1 - hypot(lerp(X0, X1, u) - dr[0], lerp(Y0, Y1, v) - dr[1]) / 1.6) + .003 * noise.noise(Vector((u * 9, v * 9, 0)))), 40, 40, cd)
    for i in range(9):
        a = -.14 + i * .035; box(gf, (dr[0] + a, dr[1] - sqrt(max(0, .0225 - a * a)), -.018), (dr[0] + a + .014, dr[1] + sqrt(max(0, .0225 - a * a)) + .001, -.01), 'iron_rust', 0)
    lathe(gf, [(.185, -.018), (.18, -.006), (.155, -.006), (.15, -.02)], 'iron_rust', 20, T(dr[0], dr[1], 0))
    R.wetspots = [(16.3, 31, 1.1, .95), (17.4, 28.9, .6, .9)]; R.mk('puddle', (16.3, 31, -.015), None, radius=1.0)
    R.col('floor', (X0 - .3, Y0 - .3, -.3), (X1 + .3, Y1 + .3, 0))
    R.mk('light', (17, 31, H - .22), (0, 0, -1), note='bare bulb'); R.mk('hide', (15.0, 33.6, 0), (0, -1, 0), note='gap beside the panel recess')
    R.zone('workbench', 17.4, 19.8, 32.9, 33.9, 0, 'against north wall'); R.zone('shelf', 14.1, 14.6, 32.2, 33.9, 0); R.zone('centre', 14.6, 18.6, 29.2, 32.6, 0, 'keep clear')
    R.lights = [[17, 31, 2.7, 55, (1, .78, .5), .05]]
    R.cams = [['a', (14.5, 30.2, 1.62), (20, 31.4, 1.3), 85], ['b', (19.2, 29.2, 1.62), (14.8, 34, 1.5), 85]]
    return R
