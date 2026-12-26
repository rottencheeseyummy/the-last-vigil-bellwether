from parts import *
CX, CY, F, RR, HH = 0., 112., -12., 10., 12.
SL = 'slate_ancient'


def rad(z):
    """inner radius of the corbelled dome at height z above the floor"""
    if z < 2.7: return RR - .02 * z
    t = (z - 2.7) / (HH - 2.7)
    return max(.55, (RR - .054) * (1 - t ** 1.55) ** .92)


def P(r, a, z=0.): return (CX + r * cos(a), CY + r * sin(a), F + z)


def build():
    R = Room('sealed', dirt=1.25, wet=1., wear=1.1, seed=777); rnd = R.rnd
    ANG = [-pi / 2 + 2 * pi * (k + .5) / 7 for k in range(7)]
    doorw = .8
    # ------------------------------------------------ dry-stone corbelled wall, stone by stone
    z = 0.; course = 0
    nh, nw = 2.35, .62    # niche height, half width
    bnds = []
    while z < HH - .35:
        h = rnd.choice([rnd.uniform(.12, .2), rnd.uniform(.2, .3), rnd.uniform(.26, .4)]) * (1 if z < 6 else .85)
        if z < 2.6 < z + h + .12: h = 2.6 - z
        elif z < nh < z + h + .1: h = nh - z
        r = rad(z + h / 2); lean = (rad(z + h) - rad(z)) / h
        g = R.g('dome_%s' % ('a_wall_%d', 'b_mid_%d', 'c_top_%d')[0 if z < 3.4 else 1 if z < 7.5 else 2][:20] % 1) if False else None
        a = rnd.random() * 2; a_end = a + 2 * pi
        while a < a_end - 1e-3:
            w = rnd.choice([rnd.uniform(.3, .6), rnd.uniform(.6, 1.1), rnd.uniform(1.0, 1.7)]) * (1 if r > 5 else .75 if r > 2.5 else .55) * (1.25 if h > .3 else 1)
            da = w / r
            if a_end - (a + da) < .4 * da: da = a_end - a
            am = a + da / 2; a0, a1 = a, a + da; a += da
            # openings: entrance (south) and the seven niches
            spans = [(a0, a1)]
            def cut(c, half, top):
                nonlocal spans
                if z >= top - .01: return
                hh = math.asin(min(1, half / r)); out = []
                for s0, s1 in spans:
                    d0 = (s0 - c + pi) % (2 * pi) - pi; d1 = d0 + (s1 - s0)
                    if d1 <= -hh or d0 >= hh:
                        if d1 > 2 * pi - hh: d1 = 2 * pi - hh
                        out.append((c + d0, c + d1)); continue
                    if d0 < -hh: out.append((c + d0, c - hh))
                    if d1 > hh: out.append((c + hh, c + d1))
                spans = out
            cut(-pi / 2, doorw, 2.6)
            for q in ANG: cut(q, nw, nh)
            for s0, s1 in spans:
                ww = (s1 - s0) * r
                if ww < .05: continue
                m = (s0 + s1) / 2; sec = int(((m + pi / 2) % (2 * pi)) / (2 * pi) * 4)
                gg = R.g(('dome_low_%d' % sec) if z < 3.3 else ('dome_mid_%d' % sec) if z < 7.6 else 'dome_top', sharp=38)
                j = rnd.uniform(-.075, .06); dep = .5
                M = T(CX, CY, F) @ Rz(m - pi / 2) @ T(0, r + j, z)
                # chord-corrected block with irregular corners; leaning face
                stone(gg, M, ww / 2 - .006, h - .012, dep, rnd, lean, SL if rnd.random() > .06 else 'stone_wall')
        z += h; course += 1
    # dark packing behind the joints
    gb = R.g('dome_packing')
    prof = [(rad(i / 24 * HH) + .22, i / 24 * HH) for i in range(25)]
    def cutout(a, z0): return False
    segs = 84
    for i in range(24):
        for k in range(segs):
            a0, a1 = 2 * pi * k / segs, 2 * pi * (k + 1) / segs; am = (a0 + a1) / 2; zt = prof[i][1]
            if zt < 2.6 and abs(((am + pi / 2) + pi) % (2 * pi) - pi) * RR < 1.35: continue
            if zt < nh and any(abs((am - q + pi) % (2 * pi) - pi) * RR < 1.0 for q in ANG): continue
            vs = [P(prof[i][0], a0, prof[i][1]), P(prof[i][0], a1, prof[i][1]), P(prof[i + 1][0], a1, prof[i + 1][1]), P(prof[i + 1][0], a0, prof[i + 1][1])]
            gb.add(vs, [[3, 2, 1, 0]], 'engraving_dark')
    # crown: one great slab with a hole that goes on into the dark
    gt = R.g('dome_top'); r = rad(HH - .3)
    for k in range(9):
        a = 2 * pi * k / 9; rock(gt, T(CX, CY, F + HH - .12) @ Rz(a) @ T(r * .62, 0, 0), (r * .7, r * .6, .3), SL, rnd)
    lathe(gt, [(.9, HH - .1), (.9, HH)], 'engraving_dark', 12, T(CX, CY, F) @ S(1, 1, 1), cap1=False)
    gt.add([P(1.0, 2 * pi * k / 10, HH - .001) for k in range(10)], [list(reversed(range(10)))], 'engraving_dark')

    # ------------------------------------------------ the way in: a megalithic doorway
    g = R.g('doorway', sharp=38); MD = wall_frame((0, CY - RR, F), (0, -1, 0))
    for sx in (-1, 1):
        zz = 0.
        for hh in (.95, .85, .8):
            box(g, (sx * doorw, -.3, zz), (sx * (doorw + .55), .22, zz + hh - .01), SL, .04, '', M=MD, jit=0., rnd=rnd); zz += hh
        box(g, (sx * doorw, -.12, 0), (sx * (doorw + .04), .2, 2.6), SL, .0, '-z', M=MD)
    box(g, (-1.75, -.42, 2.6), (1.75, .2, 3.12), SL, .06, M=MD)
    box(g, (-1.2, -.3, 3.1), (1.25, .2, 3.4), SL, .06, M=MD, jit=.03, rnd=rnd)
    g.add([(-doorw, -.3, 0), (doorw, -.3, 0), (doorw, .2, 0), (-doorw, .2, 0)], [[0, 1, 2, 3]], SL, None, MD)
    # tally of seven sevens on the lintel
    for q in range(7):
        for t in range(7):
            x = -1.2 + q * .36 + t * .032; box(g, (x, -.4235, 2.74 + rnd.uniform(-.015, .015)), (x + .008, -.42, 2.95 + rnd.uniform(-.02, .02)), 'engraving_dark', 0, '+y', M=MD)

    # ------------------------------------------------ seven niches
    for i, a in enumerate(ANG):
        g = R.g('niche_%d' % (i + 1), sharp=38)
        M = wall_frame(P(RR, a), (cos(a), sin(a), 0)); d = 1.05
        for sx in (-1, 1):
            zz = 0.
            while zz < nh - .01:
                hh = min(rnd.uniform(.28, .5), nh - zz)
                if nh - zz - hh < .15: hh = nh - zz
                box(g, (sx * (nw + rnd.uniform(-.0, .03)), -.16 + rnd.uniform(-.04, .04), zz + .005), (sx * (nw + .42), d + .1, zz + hh - .005), SL, .025, M=M, rnd=rnd); zz += hh
        box(g, (-nw - .5, -.24, nh), (nw + .5, d + .2, nh + .34), SL, .045, M=M, jit=.02, rnd=rnd)
        # back of rough slabs, floor
        zz = 0.
        while zz < nh - .01:
            hh = min(rnd.uniform(.35, .6), nh - zz); box(g, (-nw - .05, d + rnd.uniform(-.03, .02), zz + .004), (nw + .05, d + .3, zz + hh - .004), SL, .02, '+y', M=M, rnd=rnd); zz += hh
        box(g, (-nw - .05, -.2, -.2), (nw + .05, d + .1, .07), SL, .025, M=M, rnd=rnd)
        # the recess holds nothing but a worn hollow at standing height, the shape of shoulders
        prism(g, [(-.2, .07), (-.24, .9), (-.3, 1.55), (-.24, 1.78), (-.1, 1.86), (-.1, 2.05), (0, 2.14), (.1, 2.05), (.1, 1.86), (.24, 1.78), (.3, 1.55), (.24, .9), (.2, .07)], d - .035, d - .03, 'engraving_dark', 0, M, sides=False)
        for q in range(i + 1): box(g, (-.2 + q * .065, -.2425, nh + .1), (-.19 + q * .065, -.24, nh + .24), 'engraving_dark', 0, '+y', M=M)
        R.mk('niche', M @ Vector((0, .5, .07)), (-cos(a), -sin(a), 0), index=i + 1)
        R.mk('candle', M @ Vector((nw - .15, -.02, .07)), (-cos(a), -sin(a), 0))
        R.col('walls', (-nw - .3, d - .05, 0), (nw + .3, d + .2, 3), M)
        for sx in (-1, 1): R.col('walls', (sx * nw, -.12, 0), (sx * (nw + .3), d, 3), M)
    # wall collision: chain of boxes between the openings
    n = 56
    for k in range(n):
        a = 2 * pi * (k + .5) / n
        if abs((a + pi / 2 + pi) % (2 * pi) - pi) * RR < 1.0 + .3 or any(abs((a - q + pi) % (2 * pi) - pi) * RR < nw + .25 for q in ANG): continue
        M = wall_frame(P(RR, a), (cos(a), sin(a), 0)); R.col('walls', (-.62, -.05, 0), (.62, .3, 3.2), M)
    for sx in (-1, 1): R.col('walls', (sx * doorw, -.3, 0), (sx * (doorw + .7), .2, 2.6), MD)

    # ------------------------------------------------ seats
    for i, a in enumerate(ANG):
        g = R.g('seats', sharp=38); M = T(*P(4.25, a)) @ Rz(a + pi / 2 + pi)      # front (-y) looks at the bier
        M = T(*P(4.25, a)) @ Rz(a - pi / 2) @ Rz(rnd.uniform(-.05, .05))
        w = rnd.uniform(.36, .42)
        box(g, (-w, -.3, 0), (w, .32, .43), SL, .045, '-z', M=M, jit=.02, rnd=rnd)
        box(g, (-w - .05, -.36, .43), (w + .05, .36, .53), SL, .035, M=M @ Rx(rnd.uniform(-.015, .015)), jit=.012, rnd=rnd)
        hb = rnd.uniform(1.25, 1.75)
        lp = [(-w - .02, .5), (-w + .02, hb * .72), (-w * .55, hb), (w * .4, hb + rnd.uniform(-.08, .1)), (w - .01, hb * .74), (w + .02, .5)]
        prism(g, lp, .24, .24 + rnd.uniform(.14, .2), SL, .03, M @ T(0, 0, 0) @ Rx(-.05), back=True, rnd=rnd)
        # seat hollowed by use
        prism(g, [(x * .8, z * .55) for x, z in circle_loop(0, 0, .3, 12)], -.0015, 0, 'engraving_dark' if False else 'stone_wall', 0, M @ T(0, -.02, .5325) @ Rx(-pi / 2), sides=False)
        R.col('seats', (-w, -.34, 0), (w, .36, .53), M); R.col('seats', (-w, .22, .5), (w, .42, 1.6), M)
        R.mk('seat', M @ Vector((0, 0, .53)), (-cos(a), -sin(a), 0), index=i + 1)

    # ------------------------------------------------ bier
    g = R.g('bier', sharp=38); MB = T(CX, CY, F) @ Rz(.0)
    for i, (hx, hy, z0, z1) in enumerate(((1.0, 1.65, 0, .16), (.78, 1.42, .16, .3))):
        n = 5
        for q in range(n): box(g, (-hx, -hy + 2 * hy * q / n + .006, z0), (hx * rnd.uniform(.96, 1.02), -hy + 2 * hy * (q + 1) / n - .006, z1), SL, .03, '-z', M=MB, jit=.012, rnd=rnd)
    box(g, (-.52, -1.12, .3), (.52, 1.12, .52), SL, .05, '-z', M=MB, jit=.02, rnd=rnd)
    box(g, (-.6, -1.2, .52), (.6, 1.2, .64), SL, .035, M=MB, jit=.012, rnd=rnd)
    # body-shaped polish on the slab
    prism(g, [(-.12, -1.0), (-.2, -.2), (-.27, .45), (-.2, .62), (-.07, .66), (-.1, .8), (0, .95), (.1, .8), (.07, .66), (.2, .62), (.27, .45), (.2, -.2), (.12, -1.0)], -.0015, 0, 'stone_wall', 0, MB @ T(0, 0, .653) @ Rx(-pi / 2), sides=False)
    R.col('bier', (-1.0, -1.65, 0), (1.0, 1.65, .16), MB); R.col('bier', (-.78, -1.42, .16), (.78, 1.42, .3), MB); R.col('bier', (-.6, -1.2, .3), (.6, 1.2, .65), MB)
    R.mk('bier', P(0, 0, .655), (0, -1, 0)); 
    for sx in (-1, 1):
        for sy in (-1, 1): R.mk('candle', (CX + sx * .68, CY + sy * 1.3, F + .3), (0, -1, 0))

    # ------------------------------------------------ floor: concentric rings, one of them trodden into a groove
    gf = R.g('floor', sharp=38)
    rings = [(.0, 1.1), (1.1, 2.05), (3.45, 4.0), (4.0, 5.1), (5.1, 6.2), (6.2, 7.35), (7.35, 8.5), (8.5, 9.4), (9.4, 10.35)]
    gf.add([P(10.9, 2 * pi * k / 48, -.06) for k in range(48)], [list(range(48))], 'engraving_dark')
    for q, (r0, r1) in enumerate(rings):
        if r0 == 0: continue
        rm = (r0 + r1) / 2; n = max(6, int(2 * pi * rm / rnd.uniform(.95, 1.35))); o = rnd.random()
        A = [2 * pi * (k + o + rnd.uniform(-.2, .2)) / n for k in range(n)] ; A.append(A[0] + 2 * pi)
        for k in range(n):
            a0, a1 = A[k], A[k + 1]; m = max(1, int((a1 - a0) * rm / .6))
            po = [(CX + r1 * cos(lerp(a0, a1, t / m)), CY + r1 * sin(lerp(a0, a1, t / m))) for t in range(m + 1)] + [(CX + r0 * cos(lerp(a1, a0, t / m)), CY + r0 * sin(lerp(a1, a0, t / m))) for t in range(m + 1)]
            sk = rnd.uniform(-.012, .008) - (.03 if rnd.random() < .07 else 0)
            slab(gf, po, F + sk, SL, rnd.uniform(.015, .03), .05, (rnd.uniform(-.012, .012), rnd.uniform(-.012, .012)), rnd)
    # the walked ring: high-resolution polar strip with prints circling the bier
    gp = R.g('floor_path', sharp=60); r0, r1 = 2.05, 3.45; prints = []
    nst = 34
    for lane, (rr, ph, dirn) in enumerate(((2.62, 0., 1), (2.95, .5, 1))):
        for k in range(nst if lane == 0 else nst + 3):
            c = nst if lane == 0 else nst + 3; a = 2 * pi * (k + ph) / c + rnd.uniform(-.012, .012); side = 1 if k % 2 else -1
            prints.append((a, rr + side * .085 + rnd.uniform(-.02, .02), dirn, side, rnd.uniform(.7, 1)))
    prints_by = sorted(prints)
    def depth(r, a):
        d = .014 * math.exp(-((r - 2.78) / .33) ** 2)      # general groove
        for pa, pr, dn, sd, s in prints_by:
            da = (a - pa + pi) % (2 * pi) - pi; u = da * r * dn; v = (r - pr)
            if abs(u) > .2 or abs(v) > .09: continue
            t = (u + .14) / .28   # 0 heel .. 1 toe
            if not 0 < t < 1: continue
            hw = .032 + .014 * sin(clamp(t) * pi * .5) ** 2 + (.006 if t > .55 else 0) - (.012 * math.exp(-((t - .42) / .13) ** 2))
            e = clamp(1.3 - 1.3 * (abs(v) / hw) ** 2) * clamp(min(t, 1 - t) * 5.5) ** .8
            d = max(d, d * .5 + .027 * s * e)
        return d
    na, nr = 860, 40
    joints = sorted(2 * pi * (k + rnd.uniform(-.2, .2)) / 15 for k in range(15))
    def fp(u, v):
        a, r = 2 * pi * u, lerp(r0, r1, v); z = -depth(r, a) + .002 * noise.noise(Vector((r * cos(a) * 3, r * sin(a) * 3, 1)))
        if min(abs((a - j + pi) % (2 * pi) - pi) for j in joints) * r < .009 or v in (0, 1): z -= .022
        return (CX + r * cos(a), CY + r * sin(a), F + z)
    def hook(name, p, n, d, w, b):
        if name != 'floor_path': return d, w, b
        r, a = hypot(p.x - CX, p.y - CY), atan2(p.y - CY, p.x - CX); q = clamp((depth(r, a) - .012) / .016)
        return d * .7 + .55 * q, max(w, .55 * q), max(b, .5 * math.exp(-((r - 2.78) / .4) ** 2) * (1 - q))
    R.vc_hook = hook
    grid(gp, fp, na, nr, SL, flip=True, uv=lambda u, v: ((u * 2 * pi * 2.75) / 2, lerp(r0, r1, v) / 2))
    R.col('floor', (CX - 11, CY - 10.2, F - .3), (CX + 11, CY + 11, F))
    R.prints = prints

    # ------------------------------------------------ crooked timbers: seven raking posts, a broken ring beam, ropes without bells
    g = R.g('timbers_posts', sharp=50); g2 = R.g('timbers_ring', sharp=50); gr = R.g('ropes', sharp=80)
    tops = []
    def timber(gg, p, q, w, h, tw=0., n=7, mat='timber_rot'):
        p, q = Vector(p), Vector(q); d = (q - p); L = d.length; d.normalize()
        up = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((cos(1), sin(1), 0)); s = d.cross(up).normalized(); u = s.cross(d)
        sd = rnd.random() * 50; rg = []
        for i in range(n + 1):
            t = i / n; c = p + d * L * t + s * .11 * noise.noise(Vector((t * 2.4, sd, 0))) * L * .3 + u * .1 * noise.noise(Vector((t * 2.4, sd, 9))) * L * .25
            a = tw * t; k = 1 + .16 * noise.noise(Vector((t * 5, sd, 4)))
            ss, uu = s * cos(a) + u * sin(a), u * cos(a) - s * sin(a); pts = []
            for x, y in ((-1, -.7), (-.7, -1), (.7, -1), (1, -.7), (1, .7), (.7, 1), (-.7, 1), (-1, .7)):
                pts.append(tuple(c + ss * x * w / 2 * k + uu * y * h / 2 * k))
            rg.append(pts)
        # orientation: rings run along d ; make outward
        loft(gg, rg, mat, True, True, True)
        a_, b_, c_ = Vector(rg[0][0]), Vector(rg[0][1]), Vector(rg[1][0])
        if (b_ - a_).cross(c_ - a_).dot((a_ - p)) < 0:
            nq = len(rg) - 1; tot = nq * 8 + 2
            for i in range(len(gg.f) - tot, len(gg.f)): gg.f[i] = gg.f[i][::-1]; gg.uv[i] = gg.uv[i][::-1]
        return p, q
    for i in range(7):
        a = -pi / 2 + 2 * pi * i / 7 + (0.42 if i == 0 else rnd.uniform(-.06, .06))
        if i == 0: a = -pi / 2 + .38
        zt = rnd.uniform(5.0, 5.9); rt = rnd.uniform(2.3, 2.8)
        foot = P(7.55 + rnd.uniform(-.2, .3), a, -.02); top = P(rt, a + rnd.uniform(-.09, .09), zt)
        timber(g, foot, top, .3, .27, rnd.uniform(-.5, .5), 9)
        rock(g, T(*P(7.6, a, .08)) @ Rz(a), (.75, .62, .24), SL, rnd)
        tops.append((a, rt, zt)); R.col('timbers', (-.22, -.22, 0), (.22, .22, 2.4), T(*P(7.3, a)) @ Rz(a))
        # collar brace back to the wall
        tm = .62; mid = Vector(foot).lerp(Vector(top), tm); zz = mid.z - F + .5; wl = P(rad(zz) + .15, a + rnd.uniform(-.12, .12), zz)
        timber(g, mid, wl, .19, .2, 0, 4)
    for i in range(7):
        a0, r0_, z0 = tops[i]; a1, r1_, z1 = tops[(i + 1) % 7]
        if i == 4:   # broken beam, hanging
            p = Vector(P(r0_, a0, z0 - .1)); q = Vector(P(r1_, a1, z1 - .1)); m = p.lerp(q, .55) - Vector((0, 0, 1.15)); timber(g2, p, m, .22, .24, .2, 5); continue
        p, q = Vector(P(r0_, a0, z0 - .12)), Vector(P(r1_, a1, z1 - .12)); e = (q - p).normalized() * .45
        timber(g2, p - e, q + e, .23, .26, .1, 6)
    # two bearers that once carried a bell frame, crossing over the bier at a wrong angle
    timber(g2, P(3.3, 2.0, 5.95), P(3.5, 2.0 + pi + .35, 5.45), .28, .32, .15, 8); timber(g2, P(3.4, .55, 5.6), P(3.3, .55 + pi - .3, 6.1), .26, .3, -.2, 8)
    # iron straps
    for (a, rt, zt) in tops: box(g2, (-.17, -.17, -.05), (.17, .17, .03), 'iron_rust', .01, M=T(*P(rt, a, zt - .28)) @ Rz(a) @ Ry(.55))
    for i in range(7):   # ropes: one from the middle of each ring beam, frayed end, nothing on it
        (a0, r0_, z0), (a1, r1_, z1) = tops[i], tops[(i + 1) % 7]; m = Vector(P(r0_, a0, z0 - .12)).lerp(Vector(P(r1_, a1, z1 - .12)), .55 if i == 4 else .5)
        a, rr, zt = atan2(m.y - CY, m.x - CX), hypot(m.x - CX, m.y - CY), m.z - F - (1.3 if i == 4 else .1); ze = [2.05, 2.3, 1.7, 2.45, 2.15, 1.35, 2.25][i]
        sw = rnd.uniform(-.1, .1); pts = []
        for k in range(13):
            t = k / 12; pts.append(P(rr + sw * t * t + .03 * sin(t * 9 + i), a + .015 * sin(t * 7 + i * 2), lerp(zt, ze, t)))
        tube(gr, pts, .021, 'rope', 7)
        e = Vector(pts[-1])
        lathe(gr, [(.018, -.03), (.03, -.01), (.033, .02), (.03, .045), (.021, .06)], 'rope', 8, Matrix.Translation(e))
        for k in range(6):
            b = 2 * pi * k / 6; tube(gr, [e, e + Vector((cos(b) * .025, sin(b) * .025, -.07)), e + Vector((cos(b) * .05, sin(b) * .05, -.15 - .05 * rnd.random()))], [.008, .006, .002], 'rope', 4)
        R.mk('rope', e, None, index=i + 1)
        lathe(gr, [(.021, -.04), (.045, -.02), (.05, .02), (.04, .06)], 'rope', 8, T(*P(rr, a, zt)))
        for q in (-.03, .03): tube(gr, [Vector(P(rr - .16, a + q * .3, zt + o)) + Vector((0, 0, 0)) if False else Vector(P(rr + dx, a + q, zt + dz)) for dx, dz, o in ((-.15, .0, 0), (-.15, .27, 0), (.15, .27, 0), (.15, .0, 0), (-.15, 0, 0))], .02, 'rope', 6)
        R.mk('light', P(6.6, a, 2.2), (-cos(a), -sin(a), 0), note='free-standing light position')
    # fallen stones
    g = R.g('rubble', sharp=38)
    for i in range(46):
        a = rnd.choice([1.15, 3.6, -.35]) + rnd.gauss(0, .16); rr = 9.3 - abs(rnd.gauss(0, .7)); s_ = rnd.uniform(.08, .4) * rnd.uniform(.5, 1)
        if any(abs((a - q + pi) % (2 * pi) - pi) * rr < .8 for q in ANG): continue
        rock(g, T(*P(rr, a, s_ * .2)) @ Rz(rnd.random() * 6) @ Rx(rnd.uniform(-.4, .4)), (s_ * 1.6, s_, s_ * .5), SL, rnd)
    R.zone('outer_ambulatory', -8.5, 8.5, 104, 120, F, 'ring between r=5.2 and r=7 around (0,112) is free'); R.zone('entrance_lane', -.9, .9, 102, 108, F, 'keep open')
    for i in (0, 2, 3, 5): m = [m for m in R.marks if m['kind'] == 'candle'][i]; R.lights.append([m['p'][0] * .97, 112 + (m['p'][1] - 112) * .97, m['p'][2] + .3, 11])
    for sx, sy in ((-1, 1), (1, -1), (1, 1), (-1, -1)): R.lights.append([sx * .72, 112 + sy * 1.3, F + .62, 9])
    e = F + 1.62
    R.cams = [['in', (0, 102.4, e), (0, 112, e + .3)], ['up', (-1.5, 107, e), (.3, 112.5, F + 8), 88], ['seat', (2.6, 114.8, e), (-3, 110, e - .6)], ['path', (-2.6, 108.2, e), (.3, 110.6, F), 80], ['niche', (4.2, 110, e), (10, 109.8, e), 80], ['out', (1, 118.5, e), (0, 102, e + .5)]]
    return R
