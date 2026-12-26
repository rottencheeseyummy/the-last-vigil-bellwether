from parts import *
X0, X1, Y0, Y1, H = 10.4, 13.6, 8.4, 50.4, 3.6
PIL = [11 + 3 * k for k in range(14)]            # 11 .. 50
ZS, CR = 2.95, .58                                # ceiling springing and rise


def tight(y): return clamp((y - 11) / 36)        # the passage closes in towards the north


def build():
    R = Room('corridor', dirt=.95, wet=.18, wear=.9, seed=42); rnd = R.rnd
    ok, wp = 'wood_oak', 'wood_panel'; W = X1 - X0; cx = (X0 + X1) / 2
    wh = 1.12
    M = {'west': wall_frame((X0, Y0, 0), (-1, 0, 0)), 'east': wall_frame((X1, Y1, 0), (1, 0, 0))}
    loc = {'west': lambda y: y - Y0, 'east': lambda y: Y1 - y}
    real = {'west': ['D_CORRIDOR'], 'east': ['D_MOURNING', 'D_MAINT', 'D_SERVICE']}
    # blind doors: bay centres (y)
    blind = {'west': [18.5, 24.5, 30.5, 36.5 + 9, 48.5 - 0], 'east': [12.5, 24.5, 36.5, 42.5]}
    blind['west'] = [21.5, 27.5, 33.5, 45.5]
    hide = 39.5
    for sd in ('west', 'east'):
        m, L, lc = M[sd], Y1 - Y0, loc[sd]
        doors = [hole_local(m, n) for n in real[sd]]
        bl = [lc(y) for y in blind[sd]]; bw, bh = 1.02, 2.2
        bh_ = [(c - bw / 2, 0, c + bw / 2, bh) for c in bl]
        hh = [(lc(hide) - .5, 0, lc(hide) + .5, 2.25)] if sd == 'west' else []
        allh = doors + bh_ + hh
        # split the long wall in three pieces for culling
        cuts = [0] + sorted(lc(y) for y in (23, 38)) + [L]
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            g = R.g('wall_%s_%d' % (sd, i + 1)); mm = m @ T(a, 0, 0); hs = [(h[0] - a, h[1], h[2] - a, h[3]) for h in allh if a < h[0] < b]
            wall_bands(R, g, mm, b - a, [(0, wh, 'plaster_aged', 0), (wh, 3.0, 'wallpaper_damask', 0)], [h for h in hs if h[3] == 2.3], .6, .2, ok, threshold='wood_floor', arch_holes=()) if all(h[3] == 2.3 for h in hs) else _mixed(R, g, mm, b - a, wh, hs, ok)
            st = [(h[0] - .2, 0, h[2] + .2, 0) for h in hs] + [(lc(y) - a - .19, 0, lc(y) - a + .19, 0) for y in PIL if a - .1 < lc(y) < b + .1]
            for p, q in gaps(b - a, st): wainscot(g, mm, p, q, wh, wp, .52, .2, rail=ok)
            # torn / hanging wallpaper strips
            for _ in range(3):
                x = rnd.uniform(.4, b - a - .4)
                if any(h[0] - .5 < x < h[2] + .5 for h in hs) or any(abs(x - (lc(y) - a)) < .5 for y in PIL): continue
                w_, l_, zt = rnd.uniform(.12, .3), rnd.uniform(.3, .9), rnd.uniform(2.2, 2.75); cu = rnd.uniform(.04, .12)
                grid(g, lambda u, v: (x + (u - .5) * w_ * (1 - .5 * v), -.003 - cu * v * v - .03 * v * (u - .5), zt - l_ * v), 2, 6, 'wallpaper_damask', flip=True, M=mm)
                grid(g, lambda u, v: (x + (u - .5) * w_ * (1 - .5 * v), -.001 - cu * v * v - .03 * v * (u - .5), zt - l_ * v), 2, 6, 'paper_old', M=mm)
                box(g, (x - w_ * .45, -.0015, zt - l_ * .9), (x + w_ * .45, 0, zt), 'plaster_aged', 0, '+y', M=mm)
        gd = R.g('doors_blind_' + sd); gc = R.g('casings_' + sd)
        for h in doors: casing(gc, m, h[0], h[2], 0, h[3], ok, .16, .055)
        for i, h in enumerate(bh_):
            t = tight(blind[sd][i]); casing(gc, m, h[0], h[2], 0, h[3], ok, .16, .055)
            blind_door(R, gd, m, (h[0] + h[2]) / 2, bw, bh, ok if i % 3 else wp)
            box(gd, (h[0] + .3, .108, 1.52), (h[2] - .3, .122, 1.62), 'brass_aged', .003, '+y', M=m)      # empty name plate
            box(gd, (h[0], .06, 0), (h[2], .16, .018), ok, .005, '+y-z', M=m)
            for z in (.3, 1.85): lathe(gd, [(.0, 0), (.011, .003), (.011, .1), (0, .103)], 'brass_aged', 8, m @ T(h[0] + .006, .115, z))
        for h in hh:    # recess for hiding: a cupboard-deep niche behind a door standing half open
            g = R.g('hide_recess'); casing(gc, m, h[0], h[2], 0, h[3], ok, .16, .055)
            d = 1.02
            ribbon(g, [(h[0], 0), (h[0], h[3]), (h[2], h[3]), (h[2], 0)], 0, d, wp, m, True, False, 2)
            sheet(g, rect_loop(h[0], 0, h[2], h[3]), [], wp, m, .5, y=d)
            g.add([(h[0], 0, 0), (h[2], 0, 0), (h[2], d, 0), (h[0], d, 0)], [[0, 1, 2, 3]], 'wood_floor', None, m)
            box(g, (h[0], d - .05, 1.68), (h[2], d, 1.78), ok, .006, '+y', M=m, grain=0)
            for x in (.2, .5, .8): tube(g, bend([(h[0] + x, d - .05, 1.74), (h[0] + x, d - .13, 1.72), (h[0] + x, d - .14, 1.78)], .02), .006, 'iron_black', 6, m)
            ang = 1.18   # leaf hung on the inside, folded into the corridor side
            ml = m @ T(h[2] - .005, -.03, 0) @ Rz(pi + ang)
            door_leaf_panels(g, ml, .97, 2.23, ok, .045, True); knob(g, ml @ T(.89, -.022, 1.0)); knob(g, ml @ T(.89, .022, 1.0) @ Rz(pi))
            c = (h[0] + h[2]) / 2
            R.mk('hide', m @ Vector((c, .6, 0)), m.to_3x3() @ Vector((0, -1, 0)), note='cupboard recess, door half open')
            R.col('hide', (h[0] - .05, d, 0), (h[2] + .05, d + .1, 2.4), m); R.col('hide', (h[0] - .1, .3, 0), (h[0], d, 2.4), m); R.col('hide', (h[2], .3, 0), (h[2] + .1, d, 2.4), m)
            R.col('hide', (0, -.025, 0), (.97, .025, 2.2), ml); R.col('floor', (h[0], 0, -.3), (h[2], d, 0), m)
        col_wall(R, 'walls', m, L, 0, 3.6, doors + hh, .3)
        # long mouldings: dado handled by the wainscot; picture rail and springing cornice
        gt = R.g('trim_' + sd)
        moulding(gt, m, 0, L, 2.42, prof_rail(.04, .06), ok)
        moulding(gt, m, 0, L, 2.84, [(0, 0), (.03, 0), (.045, .03)] + cove(.045, .03, .13, .11, 3) + [(.14, .12), (.14, .15), (0, .17)], 'plaster_aged')
        # pilasters, stepping forward more and more
        for i, y in enumerate(PIL):
            t = tight(y); d = lerp(.1, .24, t); hw = lerp(.15, .19, t); c = lc(y); gp = R.g('pilasters_%s_%d' % (sd, i // 5 + 1))
            box(gp, (c - hw, -d, 0), (c + hw, 0, 2.84), ok, .012, '+y-z', M=m, grain=2)
            mp = m @ T(c, 0, 0)
            u_moulding(gp, mp, hw, -d, 0, [(0, 0), (.045, 0), (.045, .24), (.03, .29), (.0, .31)], ok)
            u_moulding(gp, mp, hw, -d, wh - .03, [(0, 0), (.02, .02), (.04, .05), (.03, .07), (0, .07)], ok)
            u_moulding(gp, mp, hw, -d, 2.52, [(0, 0), (.02, .0), (.02, .03), (0, .04)], ok)
            u_moulding(gp, mp, hw, -d, 2.68, [(0, 0), (.02, .02)] + cove(.02, .02, .1, .13, 3) + [(.1, .17), (0, .17)], ok)
            for a in (-1, 0, 1):   # flutes as sunk strips
                x = a * hw * .55; frame_loop(gp, rect_loop(x - .022, wh + .12, x + .022, 2.45), [(-.006, .0), (0, .006), (.006, 0)], ok, mp, -d)
            panel(gp, mp, -hw + .045, .36, hw - .045, wh - .1, ok, -d)
            R.col('pilasters', (c - hw, -d, 0), (c + hw, 0, 2.8), m)
            if i % 2 == 1: R.mk('light', m @ Vector((c, -d, 1.95)), m.to_3x3() @ Vector((0, -1, 0)), note='sconce on pilaster')
    # ---------------------------------------------- ceiling: segmental vault cut by ribs
    k = lambda u: shape_s(abs(2 * u - 1), 1.35)
    edges = [Y0] + PIL + [Y1]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        gv = R.g('ceiling_%d' % (i // 5 + 1)); n = max(1, round((b - a) / .75))
        def fn(u, v, a=a, b=b):
            uu = .5 - .5 * cos(pi * u); y = lerp(a, b, v)
            return (lerp(X0, X1, uu), y, ZS + CR * k(uu) - .03 * max(0, noise.noise(Vector((uu * 2, y * .7, 3)))))
        grid(gv, fn, 12, n, 'plaster_aged', flip=True)
        if b - a > 2:   # panel moulding on the web
            for xx in (cx - .75, cx + .75):
                z = ZS + CR * k((xx - X0) / W)
                sweep(gv, [(xx, a + .35, z), (xx, b - .35, z)], [(-.03, .02), (-.02, -.02), (.02, -.02), (.03, .02)], (0, 0, 1), 'plaster_aged')
            zc = ZS + CR
            lathe(gv, [(.03, -.07), (.08, -.06), (.12, -.03), (.2, -.03), (.26, .02)], 'plaster_aged', 16, T(cx, (a + b) / 2, zc - .02))
            if i % 2 == 1: R.mk('chandelier', (cx, (a + b) / 2, zc - .09), None, note='hanging corridor lamp')
    for i, y in enumerate(PIL):
        t = tight(y); arch_rib(R.g('ceiling_%d' % (i // 5 + 1)), T(cx, y, 0), W, ZS - .02, CR + .03, ok, lerp(.3, .38, t), lerp(.13, .3, t), 7, k=1.35)
    # end walls
    for s, y in ((-1, Y0), (1, Y1)):
        g = R.g('wall_' + ('north' if s > 0 else 'south')); me = wall_frame((cx - s * W / 2, y, 0), (0, s, 0))
        wall_bands(R, g, me, W, [(0, wh, 'plaster_aged', 0), (wh, 3.6, 'wallpaper_damask', 0)], [], .6)
        if s > 0:   # the corridor ends in a tall blind double door
            casing(g, me, W / 2 - .85, W / 2 + .85, 0, 2.5, ok, .18, .07)
            for q in (0, 1): door_leaf_panels(g, me @ T(W / 2 - .85 + .85 * q, -.02, 0), .85, 2.5, wp, .04, False)
            knob(g, me @ T(W / 2 + .1, -.02, 1.0)); knob(g, me @ T(W / 2 - .1, -.02, 1.0))
            for a, b in ((.0, W / 2 - 1.06), (W / 2 + 1.06, W)): wainscot(g, me, a, b, wh, wp, .5, .2, rail=ok)
        else:
            wainscot(g, me, 0, W, wh, wp, .52, .2, rail=ok)
            frame_loop(g, rect_loop(W / 2 - .55, 1.35, W / 2 + .55, 2.35), prof_casing(.09, .035), ok, me); R.mk('picture', me @ Vector((W / 2, 0, 1.85)), (0, 1, 0), size=[1.1, 1.0])
        moulding(g, me, 0, W, 2.84, [(0, 0), (.03, 0), (.045, .03)] + cove(.045, .03, .13, .11, 3) + [(.14, .12), (.14, .15), (0, .17)], 'plaster_aged')
        R.col('walls', (0, 0, 0), (W, .3, 3.6), me)
    # ---------------------------------------------- floor
    for i, (a, b) in enumerate(((Y0, 23), (23, 38), (38, Y1))):
        g = R.g('floor_%d' % (i + 1)); boards(g, X0, X1, a, b, 0, rnd, .135, 2.8)
        g.add([(X0, a, -.012), (X1, a, -.012), (X1, b, -.012), (X0, b, -.012)], [[0, 1, 2, 3]], 'engraving_dark')
    R.col('floor', (X0 - .3, Y0 - .3, -.3), (X1 + .3, Y1 + .3, 0))
    # runner, rucked and slightly off line
    hw = .62; ya, yb = Y0 + .7, Y1 - .75
    off = lambda y: .05 * noise.noise(Vector((3, y * .22, 1)))
    ruck = [(19.2, .05, .32), (36.4, .075, .38), (43.8, .04, .25)]
    def rz(x, y):
        z = .008 + .004 * noise.noise(Vector((x * 2, y, 2)))
        for ry, rh, rw in ruck: z += rh * math.exp(-((y + .22 * x - ry) / (rw * .4)) ** 2)
        return z
    ys = sorted(set([lerp(ya, yb, i / 84) for i in range(85)] + [ry + d * .055 for ry, _, _ in ruck for d in range(-7, 8)])); n = len(ys) - 1
    gr = R.g('runner')
    grid(gr, lambda u, v: (cx + off(ys[round(v * n)]) + lerp(-hw, hw, u), ys[round(v * n)], (.0005 if u in (0, 1) else 0) + rz(lerp(-hw, hw, u), ys[round(v * n)]) * (.55 if u in (0, 1) else 1)), 6, n, 'carpet_runner', uv=lambda u, v: (u * hw, ys[round(v * n)] / 2))
    for sg in (-1, 1): grid(gr, lambda u, v: (cx + off(ys[round(v * n)]) + sg * hw, ys[round(v * n)], u * (.0005 + rz(sg * hw, ys[round(v * n)]) * .55)), 1, n, 'carpet_runner', flip=sg > 0)
    R.zone('runner', cx - .7, cx + .7, Y0, Y1, 0, 'walking lane, keep open'); R.zone('south_end', 10.6, 13.4, 8.5, 9.6, 0, 'console table / chair'); 
    R.zone('west_side_bays', 10.6, 10.95, 14.3, 19.7, 0, 'shallow furniture only'); R.zone('east_side_bays', 13.05, 13.4, 26.3, 28.7, 0, 'shallow furniture only')
    for m_ in R.marks:
        if m_['kind'] == 'light' and m_['name'][-1] in '0369': p = Vector(m_['p']) + Vector(m_['face']) * .18; R.lights.append([p.x, p.y, 2.1, 9])
    e = 1.62
    R.cams = [['long', (12, 9.2, e), (12, 50, e - .05), 75], ['mid', (11.5, 27, e), (12.4, 45, e)], ['back', (12.3, 47.5, e), (12, 9, e), 75], ['hide', (12.9, 36.6, e), (10.2, 40.2, e - .3)], ['door', (11.2, 23.2, e), (13.6, 25, e - .2), 75], ['ceil', (11.4, 20, e), (12.4, 24, 3.5)]]
    return R


def _mixed(R, g, m, L, wh, hs, ok):
    """walls whose holes are partly real doors (0.2 reveal) and partly recesses filled by blind doors"""
    wall_bands(R, g, m, L, [(0, wh, 'plaster_aged', 0), (wh, 3.0, 'wallpaper_damask', 0)], hs, .6, .2, ok, threshold='wood_floor')
