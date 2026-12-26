from parts import *

F = -8.
X0, X1, Y0, Y1 = -16., 16., 53.2, 93.2
PY = [55.5, 60.5, 65.5, 70.5, 77.5, 82.5, 87.5, 92.5]          # pier lines
BAYS = [(53.2, 55.5)] + list(zip(PY, PY[1:]))
PX = 7.
NS, NH = F + 4.1, 4.3        # nave springing / rise
AS, AH = F + 3.3, 2.6       # aisle


def hero_tomb(R, key, d, style):
    s = 1 if d['x'] > 0 else -1; rnd = R.rnd
    g = R.g('tomb_%s' % key); lid = R.g('tomb_%s_lid' % key)
    M = wall_frame((d['x'], -d['z'], F), (s, 0, 0))
    st = 'stone_carved'; mw = 'marble_white'
    # steps and chest
    box(g, (-1.42, -1.46, 0), (1.42, 0, .13), 'stone_floor', .02, '+y-z', M=M)
    box(g, (-1.2, -1.2, .13), (1.2, 0, .97), st, .01, '+y-z', M=M)
    pb = [(.16, 0), (.16, .07)] + cove(.16, .07, .03, .17, 3) + [(.05, .19), (.04, .215), (0, .22)]
    u_moulding(g, M, 1.2, -1.2, .13, pb, st)
    n = (5, 4, 3)[style]; pw = 2.3 / n
    for i in range(n):
        cx = -1.15 + pw * (i + .5); w = pw - .1
        lp = arch_loop(w, .4, .62, w * .42, 4, cx) if style != 1 else rect_loop(cx - w / 2, .4, cx + w / 2, .88)
        frame_loop(g, lp, [(-.02, 0), (-.012, .035), (.02, .045), (.045, .0)], st, M, -1.2)
        if style == 1: frame_loop(g, foil_loop(cx, .64, min(w, .48) * .46, 4, 4), prof_bar(.04, .035), st, M, -1.2); prism(g, foil_loop(cx, .64, .07, 4, 2), -1.23, -1.2, 'brass_aged', .01, M)
        else: prism(g, foil_loop(cx, .6, .085, 3, 3, pi / 2), -1.225, -1.2, st, .012, M)
        for sx in (-1, 1):  # side panels, one each
            pass
    for sx in (-1, 1):
        MS = M @ T(sx * 1.2, 0, 0) @ Rz(sx * pi / 2)
        for cx in (-.9 * sx, -.35 * sx): frame_loop(g, rect_loop(cx - .2, .4, cx + .2, .88), [(-.02, 0), (-.012, .03), (.02, .035), (.04, 0)], st, MS, 0)
    # heavy slab: moulded underside, coped coffin on top
    box(lid, (-1.32, -1.33, .97), (1.32, -.02, 1.15), 'marble_dark_floor' if style == 2 else mw, .022, '+y', M=M)
    u_moulding(lid, M, 1.2, -1.2, .9, [(0, 0), (.02, 0)] + cove(.02, 0, .1, .07, 3) + [(0, .07)], st, -.02)
    cof = [(-.98, -.42), (-.98, -.86), (.28, -1.02), (.95, -.82), (.95, -.46), (.28, -.26)]
    rg = [[(x * k, -.64 + (y + .64) * k, z) for x, y in cof] for k, z in ((1, 1.15), (1, 1.2), (.95, 1.225))]
    rg.append([(clamp(x, -.72, .66), -.64, 1.33) for x, y in cof])
    loft(lid, rg, mw if style != 2 else st, True, False, False, M)
    # back panel with inscription
    box(g, (-1.12, -.1, 1.52), (1.12, 0, 2.72), st, .015, '+y', M=M)
    frame_loop(g, rect_loop(-1.0, 1.63, 1.0, 2.6), [(-.03, 0), (-.02, .035), (.03, .05), (.07, 0)], st, M, -.1)
    box(g, (-1.0, -.115, 1.63), (1.0, -.1, 2.6), mw, .004, '+y', M=M)
    if d['name']:
        a, b = d['name'].split(' ')
        MT = M @ T(0, -.115, 0)
        text(g, a, .175, MT, cx=0, z=2.31, rise=.006, wfit=1.78, arcn=7); text(g, b, .175, MT, cx=0, z=2.05, rise=.006, wfit=1.78, arcn=7)
        text(g, d['dates'], .12, MT, cx=0, z=1.83, rise=.005, wfit=1.5, arcn=7)
        for sx in (-1, 1): box(g, (sx * .2 - .16, -.1165, 1.745), (sx * .2 + .16, -.115, 1.753), 'engraving_dark', 0, '+y', M=M)
        prism(g, foil_loop(0, 1.749, .035, 4, 3), -.119, -.114, 'engraving_dark', 0, M)
    # columns
    sm = 'marble_dark_floor' if style != 1 else st
    for sx in (-1, 1):
        colonnette(g, M @ T(sx * 1.17, -1.16, 1.15), .085, 1.62, st, 10, sm, ring=style == 0)
        colonnette(g, M @ T(sx * 1.2, -.08, 1.15), .07, 1.62, st, 6, sm, half=True)
        box(g, (sx * 1.3, -1.3, 2.77), (sx * 1.04, 0, 3.0), st, .012, '+y', M=M)
    # canopy
    W, zs = 2.08, 2.77
    ap = (4.7, 4.15, 4.45)[style]; ri = (1.12, .78, .95)[style]
    arc = [(x, zs + z) for x, z in arch_curve(W, ri, 9)]
    if style == 1:   # square-headed canopy with cresting
        out = [(-1.36, zs), (-1.36, ap), (1.36, ap), (1.36, zs)]
    else: out = [(-1.36, zs), (-1.36, zs + .3), (0, ap), (1.36, zs + .3), (1.36, zs)]
    prism(g, out + arc[::-1], -1.36, -1.1, st, .015, M, back=True, rnd=rnd)
    ribbon(g, arc, -1.1, 0, st, M, True)
    frame_path(g, arc, prof_gothic(.2, .1), st, (0, zs), M, -1.36)
    # cusps under the arch
    for sx in (-1, 1):
        c0 = arc[4] if sx < 0 else arc[-5]
        prism(g, foil_loop(c0[0] - sx * .11, c0[1] - .05, .16, 3, 3, pi / 2), -1.3, -1.18, st, .02, M, back=True)
    zc = lerp(zs + ri, ap, .36) + (.05 if style != 1 else .02); rr = (.2, .13, .17)[style]
    frame_loop(g, circle_loop(0, zc, rr, 14), prof_bar(.05, .05), st, M, -1.36)
    prism(g, foil_loop(0, zc, rr * .8, 4, 4), -1.385, -1.36, 'engraving_dark' if style == 0 else st, .01, M)
    if style == 1:
        moulding(g, M, -1.42, 1.42, ap - .02, [(0, 0), (.05, 0), (.08, .06), (.08, .13), (0, .13)], st, y=-1.36)
        for i in range(9): box(g, (-1.36 + i * .32, -1.36, ap + .11), (-1.36 + i * .32 + .17, -1.2, ap + .27), st, .015, '-z', M=M)
        box(g, (-1.4, -1.36, ap - .1), (1.4, 0, ap + .11), st, .01, '+y', M=M)
        for sx in (-1, 1): box(g, (sx * 1.36, -1.2, zs + .2), (sx * 1.3, 0, ap), st, .01, '+y', M=M)
        for sx in (-1, 1): frame_loop(g, foil_loop(sx * .93, zc + .1, .17, 3, 4, pi / 2), prof_bar(.04, .04), st, M, -1.36)
    else:
        sl = [(-1.43, zs + .26), (0, ap + .05), (1.43, zs + .26)]
        path = [(x, -1.36, z) for x, z in sl]
        sweep(g, path, [(0, .04), (.0, -.3), (.05, -.3), (.09, -.26), (.09, .02), (.06, .07), (0, .07)], (0, -1, 0), st, M=M, side=_side_out(path, (0, -1, 0), (0, -1.36, zs)))
        L = Vector((1.43, ap + .05 - zs - .26)).length; an = atan2(ap + .05 - zs - .26, 1.43)
        for sx in (-1, 1):
            for i in range(1, 6 if style == 0 else 5):
                t = i / (6 if style == 0 else 5); p = (sx * 1.43 * (1 - t), zs + .26 + (ap + .05 - zs - .26) * t)
                crocket(g, M @ T(p[0], -1.27, p[1]) @ (S(-1, 1, 1) if sx < 0 else ID) @ Ry(-(pi / 2 - an) * 0) @ T(.05, 0, .03), .13, st)
            vs = [(sx * 1.4, -1.1, zs + .28), (0, -1.1, ap), (0, 0, ap), (sx * 1.4, 0, zs + .28)]
            f = [0, 1, 2, 3]; g.add(vs, [f if sx < 0 else f[::-1]], 'slate_ancient' if style == 2 else st, None, M)
        finial(g, M @ T(0, -1.24, ap + .06), .95 if style == 0 else .7)
    for sx in (-1, 1): pinnacle(g, M @ T(sx * 1.27, -1.25, zs + .25), .2, (1.35, .95, 1.15)[style], st)
    R.col('tombs', (-1.42, -1.46, 0), (1.42, 0, 1.2), M); R.col('tombs', (-1.36, -.12, 1.2), (1.36, 0, 4), M)
    for sx in (-1, 1): R.col('tombs', (sx * 1.27, -1.27, 1.2), (sx * 1.07, -1.05, 4), M)
    face = (-s, 0, 0)
    for sx in (-1, 1): R.mk('candle', M @ Vector((sx * .86, -1.14, 1.15)), face, tomb=key)
    R.mk('tomb', M @ Vector((0, -1.9, 0)), (s, 0, 0), tomb=key, name=d['name'])


def _side_out(path, N, c):
    from envlib import _side_out as f
    return f(path, N, c)


def sarcophagus(R, name, cx, cy, rot, style, lid_shift=0.):
    g = R.g(name); st = 'stone_carved'; rnd = R.rnd
    M = T(cx, cy, F) @ Rz(rot)
    box(g, (-.68, -1.32, 0), (.68, 1.32, .14), 'stone_floor', .02, '-z', M=M)
    box(g, (-.48, -1.1, .14), (.48, 1.1, .92), st, .012, '-z', M=M)
    block_moulding(g, M, .48, 1.1, .14, [(.13, 0), (.13, .06)] + cove(.13, .06, .02, .16, 3) + [(0, .17)], st)
    block_moulding(g, M, .48, 1.1, .84, [(0, 0), (.015, 0)] + cove(.015, 0, .07, .07, 3) + [(0, .07)], st)
    for sx in (-1, 1):
        MS = M @ T(sx * .48, 0, 0) @ Rz(sx * pi / 2)
        for i in range(4):
            c = -.82 + i * .547
            frame_loop(g, arch_loop(.42, .36, .56, .2, 4, c), [(-.02, 0), (-.012, .03), (.02, .04), (.04, 0)], st, MS)
            if style: prism(g, foil_loop(c, .52, .075, 3, 3, pi / 2), -.02, 0, st, .01, MS)
        ME = M @ T(0, sx * 1.1, 0) @ Rz(pi if sx > 0 else 0)
        frame_loop(g, foil_loop(0, .58, .2, 4, 5), prof_bar(.05, .04), st, ME)
        ring_pull(g, ME @ T(0, 0, .62), .07, 'iron_rust', .012, 10)
    ML = M @ T(lid_shift * .5, lid_shift * .3, 0) @ T(0, 0, .92) @ Rz(lid_shift * .5)
    mt = 'marble_white' if style else st
    rg = [[(x * a, y * b, z) for x, y in ((.58, -1.2), (.58, 1.2), (-.58, 1.2), (-.58, -1.2))] for a, b, z in ((.97, .985, 0), (1, 1, .025), (1, 1, .12), (.95, .975, .15), (.9, .955, .16))]
    rg.append([(x, y, .36 if style else .27) for x, y in ((.05, -.85), (.05, .85), (-.05, .85), (-.05, -.85))])
    loft(g, rg, mt, True, True, True, ML)
    if style:  # long cross on the ridge
        sweep(g, [(0, -1.19, .1), (0, -.85, .375), (0, .85, .375), (0, 1.19, .1)], [(0, -.045), (.035, -.045), (.05, -.025), (.05, .025), (.035, .045), (0, .045)], (1, 0, 0), mt, M=ML, side=1)
        for sx in (-1, 1): sweep(g, [(0, .42, .375), (sx * .5, .42, .19)], [(0, -.045), (.035, -.045), (.05, -.025), (.05, .025), (.035, .045), (0, .045)], (0, 1, 0), mt, M=ML, side=sx * -1)
    if lid_shift: box(g, (-.4, -1.0, .915), (.4, 1.0, .925), 'engraving_dark', 0, '-z', M=M)
    R.col('tombs', (-.68, -1.32, 0), (.68, 1.32, .14), M); R.col('tombs', (-.55, -1.15, 0), (.55, 1.15, 1.2), M)


def build():
    R = Room('crypt', dirt=1.15, wet=.8, wear=.9, seed=1918); rnd = R.rnd
    R.wetspots = [(-2.6, 60.2, 1.5, .95), (4.9, 74.6, 1.7, 1.), (-10.5, 66.0, 1.7, .95), (11.0, 82.0, 1.6, .9), (.6, 88.6, 1.3, .9), (-4.6, 79.6, 1.2, .85)]
    for i, w in enumerate(R.wetspots): R.mk('puddle', (w[0], w[1], F - .02), None, radius=w[2])
    C = LAYOUT['crypts']; tombs = {k: v for k, v in C.items() if k != 'comment'}
    styles = dict(W1=0, W2=2, W3=1, W4=0, W5=1, W6=2, E1=2, E2=1, E3=0, E4=1, E5=0, E6=2)
    for k, d in tombs.items(): hero_tomb(R, k, d, styles[k])

    # ------------------------------------------------ outer walls with burial niches
    wt = 5.95
    def long_wall(side):
        s = 1 if side == 'east' else -1
        g = R.g('wall_' + side); pl = R.g('niches_%s_fronts' % side); me = R.g('niches_%s_metal' % side, sharp=60)
        M = wall_frame((16 * s, Y1 if s > 0 else Y0, F), (s, 0, 0)); L = Y1 - Y0
        loc = lambda y: (Y1 - y) if s > 0 else (y - Y0)
        door = hole_local(M, 'D_PASSAGE' if s > 0 else 'D_UNNAMED')
        blocks = [(loc(-d['z']) - 1.45, loc(-d['z']) + 1.45) for k, d in tombs.items() if (d['x'] > 0) == (s > 0)]
        blocks.append((door[0] - (.32 if s > 0 else .5), door[2] + (.32 if s > 0 else .5)))
        resp = [loc(y) for y in PY]
        blocks += [(c - .21, c + .21) for c in resp]
        
        blocks.sort(); free = []; x = .06
        for a, b in blocks:
            if a - x > .6: free.append((x, a))
            x = max(x, b)
        if L - .06 - x > .6: free.append((x, L - .06))
        holes = []
        for a, b in free:
            wy = [Y1 - a, Y1 - b] if s > 0 else [Y0 + a, Y0 + b]
            deep = not (min(wy) < 78.6 and max(wy) > 69.4)
            holes += niche_field((g, pl, me), M, a, b, 4, .42, rnd, pitch=.78, w=.63, deep_ok=deep, p_empty=.6 if s < 0 and b < 2.4 else .09, p_crack=.2 if s < 0 and b < 2.4 else .1)
        sheet_holes = [door]
        wall_bands(R, g, M, L, [(0, wt, 'stone_wall', 0)], sheet_holes, .7, .2, 'stone_carved', arch_holes=holes)
        for a, b in free:
            moulding(g, M, a, b, 0, [(0, 0), (.09, 0), (.09, .22), (.05, .29), (0, .31)], 'stone_carved')
            moulding(g, M, a, b, 4.24, [(0, 0), (.03, 0), (.09, .07), (.09, .12), (0, .15)], 'stone_carved')
        for c in resp:  # wall responds
            gg = R.g('responds_' + side)
            MM = M @ T(c, 0, 0)
            cluster_column(gg, MM, (.12, 0), [(.1, -pi / 2, .13), (.13, pi, .09), (.13, 0, .09)], 0, 3.3, 'stone_carved', .4, .42, 16, .07)
        col_wall(R, 'walls', M, L, 0, 6, [door], .4)
        # drapery of the unnamed door: a heavy blank frame ; hidden door gets nothing but ashlar jambs
        if s < 0:
            cx = (door[0] + door[2]) / 2
            casing(g, M, door[0], door[2], 0, door[3], 'stone_carved', .3, .16, True, True)
            box(g, (cx - .62, -.12, 3.12), (cx + .62, 0, 3.5), 'stone_carved', .02, '+y', M=M)   # name tablet chiselled away
            for i in range(26):
                x, z = cx + rnd.uniform(-.55, .55), rnd.uniform(3.17, 3.45); a = rnd.uniform(-.6, .6)
                box(g, (-.05, -.123, -.004), (.05, -.12, .004), 'engraving_dark', 0, '+y', M=M @ T(x, 0, z) @ Ry(a))
        else:
            ashlar(g, M, door[0] - .3, 0, door[0], 2.7, y=-.015, d=.02, w=.3, row=.38, rnd=rnd); ashlar(g, M, door[2], 0, door[2] + .3, 2.7, y=-.015, d=.02, w=.3, row=.38, rnd=rnd)
            box(g, (door[0], -.015, 2.3), (door[2], .005, 2.7), 'stone_carved', .012, '+y', M=M)
        return M
    long_wall('west'); long_wall('east')

    def end_wall(side):
        s = 1 if side == 'north' else -1
        g = R.g('wall_' + side); pl = R.g('niches_%s_fronts' % side); me = R.g('niches_%s_metal' % side, sharp=60)
        M = wall_frame((-16 * s, Y1 if s > 0 else Y0, F), (0, s, 0)); L = 32.
        door = hole_local(M, 'D_DEEP' if s > 0 else 'D_CRYPT'); holes = []
        blind = []
        for c in (16 - 11.5, 16 + 11.5):   # blind ashlar recesses, twins of the hidden door
            b = (c - .55, 0, c + .55, 2.3); blind.append(b)
            ashlar(g, M, b[0], 0, b[2], 2.3, y=.1, d=.02, w=.55, row=.3835, rnd=rnd)
            ashlar(g, M, b[0] - .3, 0, b[0], 2.7, y=-.015, d=.02, w=.3, row=.38, rnd=rnd); ashlar(g, M, b[2], 0, b[2] + .3, 2.7, y=-.015, d=.02, w=.3, row=.38, rnd=rnd)
            box(g, (b[0], -.015, 2.3), (b[2], .005, 2.7), 'stone_carved', .012, '+y', M=M)
        hw = 2.25 if s < 0 else 1.75
        rub = (lambda a: s < 0 and a > 28.5)   # west end of the south wall (local x grows to the west there)
        for a, b, t, z in ((.12, 3.62, 4, .42), (5.38, 7.9, 4, .42), (10.1, 16 - hw, 4, .42), (16 + hw, 21.9, 4, .42), (24.1, 26.62, 4, .42), (28.38, 31.88, 4, .42), (3.95, 5.05, 1, 3.27), (26.95, 28.05, 1, 3.27)):
            holes += niche_field((g, pl, me), M, a, b, t, z, rnd, p_empty=.55 if rub(a) else .08, p_crack=.3 if rub(a) else .1)
            if t > 1:
                moulding(g, M, a, b, 0, [(0, 0), (.09, 0), (.09, .22), (.05, .29), (0, .31)], 'stone_carved')
                moulding(g, M, a, b, 4.24, [(0, 0), (.03, 0), (.09, .07), (.09, .12), (0, .15)], 'stone_carved')
        # one more tier high up in the nave part
        if s > 0:
            for a, b in ((11.6, 14.1), (17.9, 20.4)): holes += niche_field((g, pl, me), M, a, b, 1, 4.55, rnd, label=())
        wall_bands(R, g, M, L, [(0, 8.5, 'stone_wall', 0)], [door], .8, .2, 'stone_carved', arch_holes=holes + [])
        cw = Geo('x')
        gothic_portal(g, M, 16, door[2] - door[0], door[3], W=3.5 if s < 0 else 2.7, spring=3.3 if s < 0 else 2.75, rise=2.3 if s < 0 else 2.0, dep=.34)
        col_wall(R, 'walls', M, L, 0, 6, [door], .4)
        # oculus of blind tracery over the portal
        MO = M @ T(16, 0, 0); zc = 6.75
        frame_loop(g, circle_loop(0, zc, .85, 24), prof_gothic(.22, .14), 'stone_carved', MO)
        frame_loop(g, foil_loop(0, zc, .8, 6, 5, pi / 2), prof_bar(.08, .08), 'stone_carved', MO)
        prism(g, circle_loop(0, zc, .85, 24), -.004, 0, 'engraving_dark', 0, MO, sides=False)
    end_wall('north'); end_wall('south')

    # ------------------------------------------------ piers and arcades
    core = (.6, 8); sh = [(.6, i * pi / 2, .25) for i in range(4)] + [(.68, pi / 4 + i * pi / 2, .13) for i in range(4)]
    for sx in (-1, 1):
        sd = 'west' if sx < 0 else 'east'
        for i, y in enumerate(PY):
            g = R.g('piers_%s_%d' % (sd, i // 3 + 1))
            if y > 92: # engaged against the north wall
                cluster_column(g, T(sx * PX, y + .1, F), core, sh, 0, 4.1, 'stone_carved', .6, .62, 40, .12)
                R.col('piers', (sx * PX - .85, y - .75, F), (sx * PX + .85, y + .75, F + 5)); continue
            cluster_column(g, T(sx * PX, y, F), core, sh, 0, 4.1, 'stone_carved', .6, .62, 40, .12)
            for k in range(8):
                a0, a1 = pi / 8 + k * pi / 4, pi / 8 + (k + 1) * pi / 4
            r = .8; oc = [(sx * PX + r * cos(pi / 8 + k * pi / 4), y + r * sin(pi / 8 + k * pi / 4)) for k in range(8)]
            R.colmesh('piers', [(a, b, F) for a, b in oc] + [(a, b, F + 5) for a, b in oc], [[k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k] for k in range(8)])
            # candle bracket towards nave (alternating with aisle light)
            MB = wall_frame((sx * (PX - .84), y, F + 1.55), (sx, 0, 0))
            candle_corbel(g, MB, w=.34, d=.26); R.mk('candle', MB @ Vector((0, -.13, 0)), (-sx, 0, 0))
            if i % 2 == 0: R.mk('light', (sx * (PX + .87), y, F + 2.5), (sx, 0, 0))
        # half pier at south wall
        g = R.g('piers_%s_1' % sd); cluster_column(g, T(sx * PX, Y0, F), core, sh, 0, 4.1, 'stone_carved', .6, .62, 40, .12)
        R.col('piers', (sx * PX - .85, Y0, F), (sx * PX + .85, Y0 + .85, F + 5))
        ga = R.g('arcade_' + sd)
        for (a, b) in BAYS[1:]:
            w = b - a; ow = w - 1.25; zs, ri = 3.3, 2.3
            for nave in (1, 0):
                into = sx if nave else -sx
                x = sx * (PX - .36) if nave else sx * (PX + .36)
                M = wall_frame((x, (a + b) / 2, F), (into, 0, 0))
                arc = [(px, zs + pz) for px, pz in arch_curve(ow, ri, 7)]
                top = 8.5 if nave else wt
                sheet(ga, [(-w / 2, zs), (-w / 2, top), (w / 2, top), (w / 2, zs)] + arc[::-1], [], 'stone_wall', M, .7)
                frame_path(ga, arc, prof_gothic(.3, .16) if nave else [(0, -.01), (0, .08), (.1, .12), (.17, .05), (.27, .1), (.3, -.01)], 'stone_carved', (0, zs), M, caps=False)
                if nave:
                    ribbon(ga, arc, 0, .72, 'stone_carved', M, True)
                    zc = 6.75
                    frame_loop(ga, circle_loop(0, zc, .62, 20), prof_gothic(.18, .12), 'stone_carved', M)
                    frame_loop(ga, foil_loop(0, zc, .58, 4, 5), prof_bar(.07, .07), 'stone_carved', M)
                    prism(ga, circle_loop(0, zc, .62, 20), -.004, 0, 'engraving_dark', 0, M, sides=False)
        for (a, b) in ((Y0, 55.5), (92.5, Y1)):   # solid ends
            for nave in (1, 0):
                M = wall_frame((sx * (PX + (-.36 if nave else .36)), (a + b) / 2, F), (sx if nave else -sx, 0, 0)); w = b - a
                zb = 3.4
                sheet(ga, rect_loop(-w / 2, zb, w / 2, 8.5 if nave else wt), [], 'stone_wall', M, .7)
            vs = [(sx * PX - .36, a, F + zb), (sx * PX + .36, a, F + zb), (sx * PX + .36, b, F + zb), (sx * PX - .36, b, F + zb)]
            ga.add(vs, [[3, 2, 1, 0]], 'stone_carved')

    # ------------------------------------------------ vaults
    sag = lambda x, y: -.06 * max(0, noise.noise(Vector((x * .3, y * .3, 2.))))
    for i, (a, b) in enumerate(BAYS):
        gw, gr = R.g('vault_nave_%d' % (i // 3 + 1)), R.g('ribs_nave_%d' % (i // 3 + 1))
        groin_vault(gw, gr, -PX, PX, a, b, NS, NH, n=8, ribw=.26, ribd=.26, boss=i > 0, sag=sag, k=1.6)
        arch_rib(gr, T(0, a if i else Y0 + .05, 0), 2 * PX, NS, NH, 'stone_carved', .52, .42, 10, k=1.6)
        for sx in (-1, 1):
            sd = 'west' if sx < 0 else 'east'
            gw2, gr2 = R.g('vault_aisle_' + sd), R.g('ribs_aisle_' + sd)
            x0, x1 = sorted((sx * PX, sx * 16))
            groin_vault(gw2, gr2, x0, x1, a, b, AS, AH, n=6, ribw=.2, ribd=.2, boss=i > 0, sag=sag, k=1.6)
            if i: arch_rib(gr2, T((x0 + x1) / 2, a, 0), x1 - x0, AS, AH, 'stone_carved', .4, .3, 8, k=1.6)
    k = lambda u: shape_s(abs(u), 1.6)
    grid(R.g('vault_nave_3'), lambda u, v: (lerp(-PX, PX, u), lerp(92.5, Y1, v), NS + NH * k(2 * u - 1)), 20, 1, 'stone_wall', flip=True)
    arch_rib(R.g('ribs_nave_3'), T(0, 92.5, 0), 2 * PX, NS, NH, 'stone_carved', .52, .42, 10, k=1.6)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * PX, sx * 16)); sd = 'west' if sx < 0 else 'east'
        grid(R.g('vault_aisle_' + sd), lambda u, v: (lerp(x0, x1, u), lerp(92.5, Y1, v), AS + AH * k(2 * u - 1)), 14, 1, 'stone_wall', flip=True)
        arch_rib(R.g('ribs_aisle_' + sd), T((x0 + x1) / 2, 92.5, 0), x1 - x0, AS, AH, 'stone_carved', .4, .3, 8, k=1.6)

    # ------------------------------------------------ floor
    ws = R.wetspots
    def base(g, x0, x1, y0, y1): grid(g, lambda u, v: (lerp(x0, x1, u), lerp(y0, y1, v), F - .055), max(1, int((x1 - x0) / 2)), 10, 'stone_floor')
    gf = R.g('floor_nave'); base(gf, -7.2, 7.2, Y0, Y1)
    ch = 1.5; cw = .13   # drain channels
    slab_field(gf, -ch + cw, ch - cw, Y0, Y1, F, 'stone_floor', rnd, 1.9, 1.35, .07, .06, None, ws)
    for sx in (-1, 1):
        a, b = sorted((sx * (ch + cw), sx * 7.2)); slab_field(gf, a, b, Y0, Y1, F, 'stone_floor', rnd, 1.3, 1.3, .08, .07, None, ws)
        # channel: stone gutter with gratings
        x = sx * ch
        sweep(gf, [(x, Y0, F), (x, Y1, F)], [(-cw, 0), (-cw * .8, -.03), (0, -.05), (cw * .8, -.03), (cw, 0), (cw, -.3), (-cw, -.3)], (0, 0, 1), 'slate_ancient', caps=False)
        for y in (57.2, 67.6, 74.0, 84.2, 90.4):
            for i in range(7): box(R.g('ironwork'), (x - cw + .004, y + i * .07, F - .016), (x + cw - .004, y + i * .07 + .025, F - .002), 'iron_rust', .003, '-z')
        g2 = R.g('floor_aisle_' + ('west' if sx < 0 else 'east')); a, b = sorted((sx * 7.2, sx * 16)); base(g2, a, b, Y0, Y1)
        slab_field(g2, a, b, Y0, Y1, F, 'stone_floor', rnd, 1.45, 1.2, .1, .08, None, ws, along='y')
    R.col('floor', (X0 - .3, Y0 - .3, F - .3), (X1 + .3, Y1 + .3, F))

    # ledger stones with crosses in the middle aisle
    for y in (57.6, 65.2, 69.0, 80.7, 86.4):
        cx = rnd.uniform(-.2, .2)
        for q in ((-.03, -.75, .03, .75), (-.3, .25, .3, .31)): box(R.g('floor_nave'), (cx + q[0], y + q[1], F - .002), (cx + q[2], y + q[3], F + .004), 'engraving_dark', .001, '-z')

    # ------------------------------------------------ free-standing sarcophagi
    sarcophagus(R, 'sarcophagus_1', -3.75, 63, .02, 1); sarcophagus(R, 'sarcophagus_2', 3.75, 63, -.015, 0)
    sarcophagus(R, 'sarcophagus_3', 3.75, 85, .03, 1); sarcophagus(R, 'sarcophagus_4', -3.75, 85, -.05, 0, .32)
    for x, y in ((-3.75, 63), (3.75, 63), (3.75, 85), (-3.75, 85)): R.mk('candle', (x * .84, y - 1.21, F + .14), (0, -1, 0))

    # ------------------------------------------------ iron screens with gates standing open
    gi = R.g('ironwork')
    for (y0, y1), sx, gs in (((65.5, 70.5), -1, 1), ((77.5, 82.5), 1, -1), ((87.5, 92.5), -1, -1), ((60.5, 65.5), 1, 1)):
        M = wall_frame((sx * PX, (y0 + y1) / 2, F), (sx, 0, 0)); h = 2.35; e = 1.58
        gx0, gx1 = (-.15, e - .1) if gs > 0 else (-e + .1, .15)
        iron_panel(gi, M, -e, gx0, h); iron_panel(gi, M, gx1, e, h) if e - gx1 > .3 else None
        if e - gx1 <= .3: box(gi, (gx1 - .02, -.03, 0), (gx1 + .03, .03, h + .1), 'iron_black', .008, M=M)
        if gx0 + e <= .3: pass
        ang = rnd.uniform(1.15, 1.5)
        MG = M @ T(gx0, 0, .03) @ Rz(-ang if gs > 0 else -ang * .8)
        iron_panel(gi, MG, .03, gx1 - gx0 - .05, h - .1, posts=True)
        R.col('screens', (-e, -.03, 0), (gx0, .03, h), M)
        if e - gx1 > .3: R.col('screens', (gx1, -.03, 0), (e, .03, h), M)
        R.col('screens', (.03, -.03, 0), (gx1 - gx0 - .05, .03, h - .1), MG)

    # ------------------------------------------------ rubble corner (south-west)
    gr = R.g('rubble')
    grid(gr, lambda u, v: (lerp(-16, -12.6, u), lerp(Y0, 56.3, v), F - .03 + 1.25 * max(0, 1 - hypot(u * 1.0, v * 1.05)) ** 1.4 + .12 * noise.noise(Vector((u * 5, v * 5, 0))) * max(0, 1 - hypot(u, v))), 14, 12, 'stone_floor')
    for i in range(110):
        u, v = abs(rnd.gauss(0, .42)), abs(rnd.gauss(0, .42))
        if u > 1.05 or v > 1.05: continue
        sz = rnd.uniform(.06, .42) * rnd.uniform(.5, 1) * (1.15 - .5 * hypot(u, v)); x, y = -15.85 + u * 3.2, Y0 + .15 + v * 3.
        z = F + 1.25 * max(0, 1 - hypot(u, v * 1.05)) ** 1.4 + sz * .15
        rock(gr, T(x, y, z) @ Rz(rnd.random() * 6) @ Rx(rnd.uniform(-.6, .6)) @ Ry(rnd.uniform(-.6, .6)), (sz * 1.4, sz, sz * .75), rnd.choice(['stone_wall', 'stone_carved', 'stone_carved', 'marble_white']), rnd)
    sweep(gr, [(-14.9, 54.6, F + .75), (-13.7, 55.5, F + .28)], [(b, a) for a, b in prof_rib(.24, .24)] , (0, 0, 1), 'stone_carved')
    prism(gr, coffin_loop(0, 0, .66, .8), -.02, .03, 'marble_white', .01, T(-13.2, 54.2, F + .02) @ Rz(.5) @ Rx(-1.05), back=True)
    R.colmesh('rubble', [(-16, Y0, F), (-12.9, Y0, F), (-13.6, 55.4, F), (-16, 56.1, F), (-16, Y0, F + 1.5)], [[1, 2, 4], [2, 3, 4]])

    # markers: hanging lamps, hiding places
    for y in (58, 68, 80, 90): R.mk('chandelier', (0, y, NS + NH - .42), None)
    R.mk('hide', (15.2, 92.3, F), (-1, 0, 0), note='dark corner north of E6'); R.mk('hide', (-15.2, 92.3, F), (1, 0, 0), note='dark corner north of W6')
    R.mk('hide', (-8.9, 90.0, F), (-1, 0, 0), note='behind the iron screen')
    R.zone('nave_centre_lane', -2.6, 2.6, 53.4, 93, F, 'keep open: sight line to D_DEEP')
    for i, (a, b) in enumerate(BAYS[1:]):
        R.zone('aisle_west_bay_%d' % (i + 1), -14.0, -8.6, a + .4, b - .4, F, 'free floor, keep 1.6 m lane'); R.zone('aisle_east_bay_%d' % (i + 1), 8.6, 14.0, a + .4, b - .4, F, 'free floor, keep 1.6 m lane')
    # preview set-up
    for y in (58, 68, 80, 90): R.lights.append([0, y, F + 5.2, 55, (1, .72, .45), .2])
    for m in R.marks:
        if m['kind'] == 'candle': R.lights.append([m['p'][0] + (.12 if m['p'][0] < 0 else -.12), m['p'][1], m['p'][2] + .28, 5])
    e = F + 1.62
    R.cams = [['nave', (0, 54.2, e), (0, 90, e + 1.0)], ['tombs', (-9.3, 58.5, e), (-16, 66.5, e + .6)], ['hero', (-12.4, 63.6, e), (-16, 63, e + .5), 75], ['aisle', (11.2, 92.2, e), (11.4, 60, e + .5)],
              ['cross', (5, 71, e), (-16, 75.5, e + .8)], ['rubble', (-9.6, 58.2, e), (-16, 53.5, e - .4)], ['niches', (-13.6, 71.3, e), (-16, 71.6, e), 75], ['floor', (1.0, 72, e), (3.6, 77, F), 80], ['sarc', (-1.4, 60.4, e), (-3.9, 63.4, F + .7), 80], ['north', (0, 80, e), (0, 93, e + 1.6)]]
    return R
