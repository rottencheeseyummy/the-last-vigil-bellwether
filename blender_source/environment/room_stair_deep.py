from stairlib import *


def build():
    R = Room('stair_deep', dirt=1.2, wet=.9, wear=1.2, seed=77); rnd = R.rnd; W, L, D, H = 4., 8., 4., 3.2
    R.M = T(0, 93.6, -8); R.walls = []; R.floor = lambda x, y: -8 + fl_line(y - 93.6, 1, L, D); sp, k = 1.75, 1.45
    F_ = lambda y: fl_line(y, 1, L, D); old = lambda y: clamp((y - 1.2) / 5.2)      # 0 = the family's masonry, 1 = what was there before
    def wall(s, MW, fx):
        z = -D - .1
        while z < sp + .25:
            h = rnd.uniform(.17, .34)
            # interval of y where this course is visible
            y0 = 0. if z + h > -.2 - 0 else 1 + (-(z + h) - .35) / D * (L - 2)
            y1 = L if z < sp - D + .3 else 1 + (sp + .3 - z) / D * (L - 2)
            y = max(0, y0) - rnd.random() * .3; y1 = min(L, y1)
            while y < y1:
                t = old(max(y, 0)); w = lerp(rnd.uniform(.55, .85), rnd.choice([.3, .55, .8, 1.2]) * rnd.uniform(.8, 1.2), t)
                a, b = max(y, 0), min(y + w, L); y += w
                if b - a < .05: continue
                mt = 'slate_ancient' if rnd.random() < t * 1.35 - .12 else 'stone_carved'
                g = R.g(('wall_l_' if s < 0 else 'wall_r_') + ('1' if a < 4 else '2'), sharp=38); xc = fx((a + b) / 2)
                if t < .25 and mt == 'stone_carved': box(g, (xc - (b - a) / 2 + .002, rnd.uniform(-.004, .006), z + .002), (xc + (b - a) / 2 - .002, .2, z + h - .002), mt, .014, '+y', M=MW, rnd=rnd)
                else: stone(g, MW @ T(xc, lerp(0, rnd.uniform(-.07, .05), t), z), (b - a) / 2 - .004, h - .008, .3, rnd, 0, mt)
            z += h
        out = [(fx(yy), zz) for yy, zz in ((0, -.3), (1, -.3), (L - 1, -D - .3), (L, -D - .3), (L, sp - D + .3), (L - 1, sp - D + .3), (1, sp + .3), (0, sp + .3))]
        sheet(R.g('packing'), out if area2(out) < 0 else out[::-1], [], 'engraving_dark', MW, 2., y=.12)
    def sag(x, y, t): o = old(y); return -.16 * o * (noise.noise(Vector((x * 1.3, y * 1.1, 4))) + .25) - .12 * o * (abs(t) < .9) * max(0, noise.noise(Vector((round(x * 1.6) * 3.1, round(y * 1.4) * 2.7, 8))))
    stair_shell(R, W, L, D, H, 22, sp, k, ('stone_wall', 'stone_wall'), worn=.034, stepmat=lambda t: 'slate_ancient' if t > .3 else 'stone_floor', nose=.035, wall_fn=wall, step_jit=.035, sag=sag, vault_split=[(0, 3.21, 'stone_wall'), (3.19, L + 1, 'slate_ancient')])
    # rough transverse slabs carrying the older part of the vault; one dressed rib at the seam where the house stops
    arch_rib(R.g('ribs'), R.M @ T(0, 1.0, 0), W, sp, H - sp, 'stone_carved', .34, .16, 7, k=k); arch_rib(R.g('ribs'), R.M @ T(0, 3.2, F_(3.2)), W, sp, H - sp, 'stone_carved', .36, .18, 7, k=k)
    for y in (4.4, 5.5, 6.6):
        z = F_(y); n = 9
        for i in range(n):
            t0, t1 = [-1 + 2 * (i + q) / n for q in (0, 1)]; zf = lambda t: z + sp + (H - sp) * shape_s(abs(t), k); a, b = Vector((t0 * W / 2, 0, zf(t0))), Vector((t1 * W / 2, 0, zf(t1))); m = (a + b) / 2; an = atan2(b.z - a.z, b.x - a.x)
            box(R.g('ribs'), (-(b - a).length / 2 + .006, -.2 + rnd.uniform(-.05, .05), -.16 - rnd.uniform(0, .07)), ((b - a).length / 2 - .006, .2 + rnd.uniform(-.05, .05), .12), 'slate_ancient', .025, M=R.M @ T(m.x, y, m.z) @ Ry(-an), jit=.018, rnd=rnd)
    for nm, y, into, op in (('wall_top', 0, -1, 'D_DEEP'), ('wall_bottom', L, 1, 'D_SEALED')):
        z = 0 if y == 0 else -D; M = R.M @ wall_frame((-W / 2 if into > 0 else W / 2, y, z), (0, into, 0)); h = hole_local(M, op); mt = 'stone_wall' if y == 0 else 'slate_ancient'
        end_wall(R, nm, M, W, H + .2, h, mt, k, sp, 'stone_carved' if y == 0 else mt, mt if y else 'stone_floor'); g = R.g(nm)
        if y == 0: casing(g, M, h[0], h[2], 0, h[3], 'stone_carved', .24, .12, head=False)
        else:
            for q in (-1, 1):
                zz = 0.
                while zz < 2.59: hh = min(rnd.uniform(.4, .8), 2.6 - zz); hh = 2.6 - zz if 2.6 - zz - hh < .2 else hh; box(g, (2 + q * .8, -.14 + rnd.uniform(-.03, .03), zz), (2 + q * (1.35 + rnd.uniform(-.1, .1)), .02, zz + hh - .01), 'slate_ancient', .035, M=M, rnd=rnd); zz += hh
            box(g, (.45, -.24, 2.6), (3.55, .02, 3.0), 'slate_ancient', .05, M=M, rnd=rnd)
            for q in range(7): box(g, (1.76 + q * .075, -.2425, 2.72), (1.768 + q * .075, -.239, 2.88 + rnd.uniform(-.02, .02)), 'engraving_dark', 0, '+y', M=M)
    R.wetspots = [(.5, 101., .7, 1.)]; R.mk('puddle', (.5, 101., -12), None, radius=.6)
    R.mk('light', (0, 94.1, -8 + H - .1), None, note='last lamp of the house')
    R.lights = [[0, 94.2, -5.4, 20], [.9, 100.6, -11.2, 12]]
    R.zone('stair', -1.6, 1.6, 93.6, 101.6, -8, 'keep open')
    R.cams = [['down', (0, 93.9, -6.38), (0, 101, -10.6), 82], ['up', (.3, 101.2, -10.38), (0, 95, -6.4), 82]]
    return R
