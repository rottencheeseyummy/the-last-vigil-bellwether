from stairlib import *
from room_archive import pipe_run, hanger
from room_maintenance import brick_patch


def build():
    R = Room('stair_service', dirt=1.25, wet=.55, wear=1.1, seed=29); rnd = R.rnd; W, L, D, H = 3., 16., 8., 2.8
    R.M = T(14, 48.9, 0) @ Rz(-pi / 2); R.walls = []; R.floor = lambda x, y: fl_line(x - 14, 1, L, D); sp, k = 2.0, 1.15
    hol = [[], []]
    td, ri = stair_shell(R, W, L, D, H, 46, sp, k, ('stone_wall', 'stone_wall'), worn=.012, stepmat='concrete_damp', ribs=None, nose=.015, holes=hol, sag=lambda x, y, t: -.012 * noise.noise(Vector((x, y * .8, 0))))
    for i in range(46): box(R.g('nosings'), (-W / 2 + .25, 1 + i * td - .035, -i * ri - .001), (W / 2 - .25, 1 + i * td + .02, -i * ri + .006), 'iron_rust', .002, '-z', M=R.M)
    F_ = lambda y: fl_line(y, 1, L, D)
    for s, MW, fx in R.walls:
        gt = R.g('trim'); pts = [(fx(y), z) for y, z in ((0, 0), (1, 0), (L - 1, -D), (L, -D))]; path = [(x, 0, z) for x, z in pts]; t = (Vector(path[1]) - Vector(path[0])).cross(Vector((0, -1, 0)))
        sweep(gt, path, [(-.25, 0), (-.25, .04), (.16, .04), (.18, 0)], (0, -1, 0), 'concrete_damp', M=MW, side=1 if t.z > 0 else -1)
        if s > 0: handrail(R, R.g('handrail'), MW, fx, .5, L - .5, 1, L, D, .92, .08, 'iron_rust', 1.6, .017)
    # pipes follow the slope on the other wall and drop to the passage
    g = R.g('pipes'); Mw = R.M; x = -W / 2 + .12
    for r, dz, dx, mt in ((.055, 1.95, 0, 'iron_rust'), (.032, 1.76, -.03, 'iron_black'), (.018, 1.66, -.05, 'brass_aged')):
        P = [(x + dx, -.05, dz), (x + dx, 1, dz), (x + dx, L - 1, dz - D), (x + dx, L + .05, dz - D)]; tube(g, bend([Mw @ Vector(p) for p in P], .2, 4), r, mt, 9 if r > .03 else 6)
        for i in range(9):
            y = .7 + i * 1.8; box(g, (-W / 2, y - .015, dz + F_(y) - r - .02), (x + dx + r * .6, y + .015, dz + F_(y) - r + .002), 'iron_black', .003, M=Mw)
    for i in (2, 5, 7): y = 1.4 + i * 1.8; M_ = Mw @ T(x, y, 1.95 + F_(y)) @ Rx(pi / 2 + atan2(D, L - 2)); lathe(g, [(.055, -.03), (.09, -.025), (.09, .025), (.055, .03)], 'iron_rust', 10, M_)
    for nm, y, into, op in (('wall_top', 0, -1, 'D_SERVICE'), ('wall_bottom', L, 1, 'D_PASSTOP')):
        z = 0 if y == 0 else -D; M = R.M @ wall_frame((-W / 2 if into > 0 else W / 2, y, z), (0, into, 0)); h = hole_local(M, op); end_wall(R, nm, M, W, H, h, 'stone_wall', k, sp, 'concrete_damp', 'concrete_damp', .5)
        box(R.g(nm), (h[0] - .18, -.05, h[3]), (h[2] + .18, 0, h[3] + .2), 'concrete_damp', .01, '+y', M=M)
        for q in (-1, 1): box(R.g(nm), ((h[0] if q < 0 else h[2]) + (-.1 if q < 0 else 0), -.03, 0), ((h[0] if q < 0 else h[2]) + (0 if q < 0 else .1), 0, h[3]), 'concrete_damp', .008, '+y', M=M)
    for y in (1.2, 5.6, 10., 14.6): R.mk('light', R.M @ Vector((0, y, H + F_(y) - .03)), None, note='caged bulb on the vault crown')
    R.lights = [[*(R.M @ Vector((0, y, H + F_(y) - .3))), 22] for y in (1.2, 10., 14.6)]
    R.zone('stair', 14, 30, 47.9, 49.9, 0, 'keep open')
    R.cams = [['down', (14.4, 48.9, 1.62), (24, 48.9, -4.2), 80], ['up', (29.5, 49.2, -6.38), (20, 48.8, -1.2), 80]]
    return R
