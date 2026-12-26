from parts import *

X0, X1, Y0, Y1, H = -10., 10., 6.4, 36.4, 10.
CX = 5.5
PY = [10.5, 15.5, 20.5, 25.5, 30.5]
BY = [Y0] + PY + [Y1]
BAYS = list(zip(BY, BY[1:]))
NS, NH, AS_, AH = 5.6, 4.3, 5.6, 3.2
WT = 8.95


def plaques(g, M, x0, x1, n, rnd):
    for r in range(n):
        zz = 1.78 - r * .36; cx = (x0 + x1) / 2; pw = min(.36, (x1 - x0) * .36)
        box(g, (cx - pw, -.026, zz), (cx + pw, -.01, zz + .2), 'brass_aged', .005, '+y', M=M)
        text(g, rnd.choice(SURN) + '. ' + rnd.choice(['BELLWETHER', 'TREASURER', 'FOUNDER', 'BENEFACTOR', 'WARDEN']), .045, M @ T(0, -.026, 0), cx=cx, z=zz + .11, rise=.0012, arcn=4, wfit=pw * 1.7, serif=False)
        text(g, str(rnd.randint(1850, 1918)), .04, M @ T(0, -.026, 0), cx=cx, z=zz + .04, rise=.0012, arcn=4, serif=False)


def build():
    R = Room('hall', dirt=.85, wet=.12, wear=.7, seed=1911); rnd = R.rnd
    st = 'stone_carved'
    # ------------------------------------------------ long walls
    TXT = [['IN MEMORIAM', 'BELLWETHER', '1841'], ['REQUIESCANT', 'IN PACE'], ['MEMENTO', 'MORI'], ['IN MEMORIAM', 'BELLWETHER', '1866'], ['KEEP', 'THE VIGIL'], ['SILENCE', 'IS PRAYER'], ['IN MEMORIAM', 'BELLWETHER', '1899'], ['TOLL', 'FOR THE DEAD']]
    ti = 0
    for s, sd in ((-1, 'west'), (1, 'east')):
        g = R.g('wall_' + sd); gd = R.g('memorials_' + sd); gw = R.g('windows_' + sd); gl = R.g('glass_' + sd)
        M = wall_frame((10 * s, Y1 if s > 0 else Y0, 0), (s, 0, 0)); L = Y1 - Y0
        loc = lambda y: (Y1 - y) if s > 0 else (y - Y0)
        door = hole_local(M, 'D_CORRIDOR' if s > 0 else 'D_ARCHIVE'); dc = (door[0] + door[2]) / 2
        wins = []
        for a, b in BAYS:
            c = loc((a + b) / 2); ww = 1.75 if b - a > 4.5 else 1.4
            lp = arch_loop(ww, 5.0, 6.95, ww * .84, 8, c); wins.append(lp)
            ribbon(g, lp, 0, .2, st, M, True, True)
            MW = M @ T(c, 0, 0)
            tracery(gw, MW, ww, 5.0, 6.95, ww * .84, st, 'glass_stained', y=.12, lights=2, bar=.1, depth=.12, unique=True, gg=gl)
            frame_path(gw, [(-ww / 2, 5.0)] + arch_loop(ww, 5.0, 6.95, ww * .84, 8)[1:-1] + [(ww / 2, 5.0)], prof_gothic(.22, .13), st, (0, 6), MW)
            box(gw, (-ww / 2 - .3, -.17, 4.86), (ww / 2 + .3, .19, 5.0), st, .015, M=MW)
            # leading of the glass
            for z in (5.45, 5.95, 6.45): box(gw, (-ww / 2, .11, z), (ww / 2, .128, z + .02), 'iron_black', 0, '+y', M=MW)
        wall_bands(R, g, M, L, [(0, 3.45, 'stone_wall', 0), (3.45, WT, 'plaster_aged', 0)], [door], .8, .2, st, arch_holes=wins, threshold='marble_dark_floor')
        resp = [loc(y) for y in PY]
        # string courses, plinth
        dg = (door[0] - .33, 0, door[2] + .33, 0)
        for a, b in gaps(L, [dg]): moulding(g, M, a, b, 0, [(0, 0), (.1, 0), (.1, .26), (.06, .34), (.045, .4), (0, .42)], st)
        moulding(g, M, 0, L, 3.38, [(0, 0), (.03, 0), (.05, .05), (.11, .09), (.12, .15), (.07, .19), (0, .2)], st)
        moulding(g, M, 0, L, 4.62, [(0, 0), (.02, 0), (.09, .08), (.09, .13), (0, .15)], st)
        for a, b in BAYS:
            la, lb = sorted((loc(a), loc(b))); la += .3; lb -= .3; c = (la + lb) / 2
            # blind arcade between the string courses
            n = 7 if b - a > 4.5 else 5; w = (lb - la) / n
            for i in range(n):
                cx = la + w * (i + .5)
                frame_path(g, [(-w / 2 + .05, 3.6)] + [(x, 4.05 + z) for x, z in arch_curve(w - .1, .42, 4)] + [(w / 2 - .05, 3.6)], [(-.03, 0), (-.02, .05), (.03, .06), (.05, 0)], st, (0, 4), M @ T(cx, 0, 0), caps=False)
            if la < dc < lb:
                gothic_portal(gd, M, dc, door[2] - door[0], door[3], st, spring=2.42, rise=.85, W=1.62, dep=.22, foil=False)
                frame_loop(gd, foil_loop(0, 2.78, .2, 4, 4), prof_bar(.05, .05), st, M @ T(dc, 0, 0))
                spans = [(la, dc - 1.02), (dc + 1.02, lb)]
            else:
                tw = 1.25; tablet(gd, M, c, 1.05, tw, 1.95, TXT[ti % 8], ts=.105); ti += 1
                spans = [(la, c - .92), (c + .92, lb)]
            for p, q in spans:
                if q - p < .45: continue
                k = max(1, round((q - p) / 1.15)); w = (q - p) / k
                for i in range(k):
                    x0, x1 = p + w * i + .1, p + w * (i + 1) - .1
                    framed_slab(gd, M, x0, .62, x1, 2.2, 'marble_dark_floor'); framed_slab(gd, M, x0, 2.4, x1, 3.18, 'marble_white')
                    plaques(gd, M, x0, x1, 3 if (i + ti) % 2 else 1, rnd)
                    if x1 - x0 > .62 and i % 2 == 0: text(gd, 'BELLWETHER', .07, M @ T(0, -.012, 0), cx=(x0 + x1) / 2, z=2.86, rise=.002, arcn=5, wfit=(x1 - x0) * .8); text(gd, str(rnd.randint(1790, 1905)), .07, M @ T(0, -.012, 0), cx=(x0 + x1) / 2, z=2.68, rise=.002, arcn=5)
        for c, y in zip(resp, PY):
            cluster_column(R.g('responds_' + sd), M @ T(c, 0, 0), (.1, 0), [(.12, -pi / 2, .12), (.13, pi, .08), (.13, 0, .08)], 0, NS, st, .5, .5, 16, .06, ring=(3.48,))
        col_wall(R, 'walls', M, L, 0, 6, [door], .35)
        for i, (a, b) in enumerate(BAYS):
            yy = (a + b) / 2; R.zone('aisle_%s_bay_%d' % (sd, i + 1), *sorted((s * 8.0, s * 9.75)), a + .5, b - .5, 0, 'against wall; keep door swing clear' if a < abs(door[0]) else '')

    # ------------------------------------------------ end walls
    for s, sd, nm in ((-1, 'south', 'D_HALL'), (1, 'north', 'D_STAIR')):
        g = R.g('wall_' + sd)
        M = wall_frame((-10 * s, Y1 if s > 0 else Y0, 0), (0, s, 0)); door = hole_local(M, nm); MC = M @ T(10, 0, 0)
        ah = []
        if s > 0:
            lp = arch_loop(3.4, 5.95, 7.3, 1.95, 10, 10); ah = [lp]; ribbon(g, lp, 0, .2, st, M, True, True)
            tracery(R.g('windows_north'), MC, 3.4, 5.95, 7.3, 1.95, st, 'glass_stained', y=.12, lights=4, bar=.11, depth=.13, unique=True, gg=R.g('glass_north'))
            frame_path(R.g('windows_north'), arch_loop(3.4, 5.95, 7.3, 1.95, 10), prof_gothic(.28, .16), st, (0, 7), MC)
            box(R.g('windows_north'), (-2.1, -.2, 5.8), (2.1, .19, 5.95), st, .015, M=MC)
        wall_bands(R, g, M, 20, [(0, 3.45, 'stone_wall', 0), (3.45, 10, 'plaster_aged', 0)], [door], .9, .2, st, arch_holes=ah, threshold='marble_dark_floor')
        gothic_portal(g, M, 10, 2.4, 3.2, st, spring=3.3, rise=1.95 if s > 0 else 2.5, W=3.9, dep=.42)
        for a, b in gaps(20, [(10 - 2.35, 0, 10 + 2.35, 0)]):
            moulding(g, M, a, b, 0, [(0, 0), (.1, 0), (.1, .26), (.06, .34), (.045, .4), (0, .42)], st); moulding(g, M, a, b, 3.38, [(0, 0), (.03, 0), (.05, .05), (.11, .09), (.12, .15), (.07, .19), (0, .2)], st)
        for sx in (-1, 1):
            tablet(g, M, 10 + sx * 3.55, 1.05, 1.1, 1.9, [['BELLWETHER', 'FOUNDERS', 'OF BELLS'], ['BUILT', '1911']][sx > 0] if s < 0 else [['HERE BELOW', 'THEY WAIT'], ['LET THEM', 'BE WEPT FOR']][sx > 0], ts=.1)
            for a, b in ((.35, 2.15), (2.35, 4.15)):
                x0, x1 = sorted((10 + sx * (10 - a), 10 + sx * (10 - b))); framed_slab(g, M, x0, .62, x1, 2.2, 'marble_dark_floor'); framed_slab(g, M, x0, 2.4, x1, 3.18, 'marble_white')
                for q in range(3): plaques(g, M, lerp(x0, x1, q / 3), lerp(x0, x1, (q + 1) / 3), 3 if (q + sx) % 2 else 2, rnd)
        if s < 0:  # blind rose over the entrance
            zc = 7.75; prism(g, circle_loop(0, zc, 1.15, 28), -.006, 0, 'engraving_dark', 0, MC, sides=False)
            frame_loop(g, circle_loop(0, zc, 1.15, 28), prof_gothic(.3, .18), st, MC)
            for i in range(8):
                a = 2 * pi * i / 8; frame_loop(g, foil_loop(.76 * cos(a), zc + .76 * sin(a), .3, 3, 3, a), prof_bar(.05, .07), st, MC)
                sweep(g, [(.36 * cos(a + pi / 8), 0, zc + .36 * sin(a + pi / 8)), (1.15 * cos(a + pi / 8), 0, zc + 1.15 * sin(a + pi / 8))], prof_bar(.06, .09), (0, -1, 0), st, M=MC, caps=False)
            frame_loop(g, circle_loop(0, zc, .36, 16), prof_bar(.08, .1), st, MC); frame_loop(g, foil_loop(0, zc, .3, 6, 3), prof_bar(.04, .06), st, MC)
        col_wall(R, 'walls', M, 20, 0, 6, [door], .35)

    # ------------------------------------------------ columns and arcades
    core = (.3, 0); sh = [(.31, i * pi / 2, .15) for i in range(4)] + [(.35, pi / 4 + i * pi / 2, .075) for i in range(4)]
    for sx in (-1, 1):
        sd = 'west' if sx < 0 else 'east'; ga = R.g('arcade_' + sd)
        for i, y in enumerate(PY):
            g = R.g('columns_%s_%d' % (sd, i // 3 + 1))
            cluster_column(g, T(sx * CX, y, 0), core, sh, 0, NS, st, .6, .75, 48, .085, ring=(2.6,))
            for q in range(8):  # leaf capital
                a = pi / 8 + q * pi / 4; prism(g, [(0, 0), (.05, .03), (.06, .2), (.13, .33), (.09, .37), (.03, .29), (0, .3)], -.05, .05, st, .01, T(sx * CX, y, NS - .6) @ Rz(a) @ T(.36, 0, 0), back=True)
            r = .55; R.colmesh('columns', [(sx * CX + r * cos(pi / 8 + k * pi / 4), y + r * sin(pi / 8 + k * pi / 4), z) for z in (0, 5) for k in range(8)], [[k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k] for k in range(8)])
            R.mk('light', (sx * (CX - .5), y, 2.75), (-sx, 0, 0), note='bracket lamp on nave side of column')
        for y, d in ((Y0, 1), (Y1, -1)): cluster_column(R.g('columns_%s_%d' % (sd, 1 if d > 0 else 2)), T(sx * CX, y, 0), core, sh, 0, NS, st, .6, .75, 40, .085, ring=(2.6,))
        for (a, b) in BAYS:
            w = b - a; ow = w - .72; zs, ri = NS, 2.95
            for nave in (1, 0):
                M = wall_frame((sx * (CX + (-.24 if nave else .24)), (a + b) / 2, 0), (sx if nave else -sx, 0, 0))
                arc = [(x, zs + z) for x, z in arch_curve(ow, ri, 8)]; top = 10 if nave else WT
                sheet(ga, [(-w / 2, zs), (-w / 2, top), (w / 2, top), (w / 2, zs)] + arc[::-1], [], 'plaster_aged', M, .9)
                frame_path(ga, arc, prof_gothic(.24, .12), st, (0, zs), M, caps=False)
                if nave: ribbon(ga, arc, 0, .48, st, M, True)
    # ------------------------------------------------ vaults
    for i, (a, b) in enumerate(BAYS):
        gw, gr = R.g('vault_nave_%d' % (i // 2 + 1)), R.g('ribs_nave_%d' % (i // 2 + 1))
        groin_vault(gw, gr, -CX, CX, a, b, NS, NH, 'plaster_aged', st, n=9, ribw=.2, ribd=.22, k=1.6)
        arch_rib(gr, T(0, a if i else a + .05, 0), 2 * CX, NS, NH, st, .36, .32, 10, k=1.6)
        sweep(gr, [(0, a, NS + NH), (0, b, NS + NH)], [(-.08, 0), (-.05, -.13), (.05, -.13), (.08, 0)], (0, 0, 1), st, caps=False)   # ridge rib
        for sx in (-1, 1):
            sd = 'west' if sx < 0 else 'east'; x0, x1 = sorted((sx * CX, sx * 10.)); g1, g2 = R.g('vault_aisle_' + sd), R.g('ribs_aisle_' + sd)
            groin_vault(g1, g2, x0, x1, a, b, AS_, AH, 'plaster_aged', st, n=7, ribw=.15, ribd=.16, k=1.6)
            arch_rib(g2, T((x0 + x1) / 2, a if i else a + .05, 0), x1 - x0, AS_, AH, st, .26, .22, 7, k=1.6)
    arch_rib(R.g('ribs_nave_3'), T(0, Y1 - .05, 0), 2 * CX, NS, NH, st, .36, .32, 10, k=1.6)
    for y in (12.9, 23, 33.4): R.mk('chandelier', (0, y, NS + NH - .4))

    # ------------------------------------------------ floor: dark marble, pale bands, carpet
    gf = R.g('floor'); md, mw = 'marble_dark_floor', 'marble_white'
    def strip(x0, x1, mat, size, zz=0.): tiles(gf, x0, x1, Y0, Y1, zz, size, [mat], rnd, bev=.003, wear=.0025)
    strip(-1.35, 1.35, md, .9)
    for sx in (-1, 1):
        for a, b, m, sz in ((1.35, 1.6, mw, .25), (1.6, 4.6, md, 1.0), (4.6, 4.85, mw, .25), (4.85, 6.15, md, 1.3), (6.15, 6.4, mw, .25), (6.4, 10.0, md, .9)):
            x0, x1 = sorted((sx * a, sx * b))
            if sz == .25: tiles(gf, x0, x1, Y0, Y1, 0, 1.0, [m], rnd, bev=.003) if False else [slab(gf, [(x0, y), (x1, y), (x1, y + 1), (x0, y + 1)], 0, m, .003, .004, (0, 0), rnd) for y in [Y0 + k for k in range(30)]]
            else: strip(x0, x1, m, sz)
    grid(gf, lambda u, v: (lerp(-10, 10, u), lerp(Y0, Y1, v), -.006), 4, 6, 'engraving_dark')
    R.col('floor', (-10.3, Y0 - .3, -.3), (10.3, Y1 + .3, 0))
    gc = R.g('carpet')
    # carpet: worn runner with slightly wavy edge, 9 mm thick, brass stair-rod style end bars
    def cz(x, y): return .009 + .004 * noise.noise(Vector((x * 1.3, y * .6, 4))) + .010 * max(0, noise.noise(Vector((x * .8, y * .35, 9))) - .35)
    def edge(y): return .03 * noise.noise(Vector((0, y * .5, 1)))
    ya, yb = Y0 + .75, Y1 - .55
    grid(gc, lambda u, v: (lerp(-1.02, 1.02, u) + edge(lerp(ya, yb, v)), lerp(ya, yb, v), 0 if u in (0, 1) else cz(lerp(-1, 1, u), lerp(ya, yb, v))), 8, 90, 'carpet_runner', uv=lambda u, v: (u * 1.02, v * (yb - ya) / 2))
    for y in (ya, yb): box(gc, (-1.06, y - .02, 0), (1.06, y + .02, .012), 'brass_aged', .004, '-z')

    # ------------------------------------------------ dais: two platforms framing the way down
    gd = R.g('dais'); y0 = 33.1
    for sx in (-1, 1):
        xa, xb = 1.95, 9.98
        for k in range(3):
            o = .32 * k; z0, z1 = .15 * k, .15 * (k + 1)
            x0, x1 = sorted((sx * (xa + o), sx * xb))
            box(gd, (x0, y0 + o, z0), (x1, Y1, z1 - .03), st, .004, '-z+y')
            nx0, nx1 = sorted((sx * (xa + o - .025), sx * xb)); sk = '+y' + ('-x' if sx < 0 else '+x')
            box(gd, (nx0, y0 + o - .025, z1 - .035), (nx1, Y1, z1), mw if k == 2 else md, .009, sk)
        xi = xa + .64
        x0, x1 = sorted((sx * xi, sx * xb)); R.col('dais', (x0, y0 + .64, 0), (x1, Y1, .45))
        a, b = sx * xa, sx * xb
        vs = [(a, y0, 0), (b, y0, 0), (b, y0 + .72, .45), (sx * xi, y0 + .72, .45), (sx * xi, Y1, .45), (a, Y1, 0)]
        R.colmesh('dais', vs, [[0, 1, 2, 3], [0, 3, 4, 5]])
        # newel posts with iron rail along the passage side
        for y in (y0 + .85, Y1 - .55):
            MP = T(sx * (xi + .2), y, .45)
            box(gd, (-.13, -.13, 0), (.13, .13, 1.0), st, .015, '-z', M=MP); block_moulding(gd, MP, .13, .13, 0, [(0, 0), (.04, 0), (.04, .1), (0, .16)], st)
            box(gd, (-.18, -.18, 1.0), (.18, .18, 1.08), st, .015, M=MP); lathe(gd, [(.13, 1.08), (.1, 1.1), (.05, 1.14), (.1, 1.2), (.12, 1.27), (.07, 1.35), (.001, 1.4)], st, 10, MP)
            R.col('dais', (-.15, -.15, 0), (.15, .15, 1.3), MP)
        x = sx * (xi + .2)
        for z in (.55, 1.3): box(gd, (x - .02, y0 + .97, z), (x + .02, Y1 - .67, z + .04), 'iron_black', .006)
        for i in range(12):
            y = lerp(y0 + 1.05, Y1 - .75, i / 11); tube(gd, [(x, y, .57), (x, y, 1.32)], .011, 'iron_black', 5, None, False)
        R.col('dais', (x - .03, y0 + .9, .45), (x + .03, Y1 - .6, 1.35))
        R.zone('dais_' + ('west' if sx < 0 else 'east'), *sorted((sx * 3.3, sx * 9.6)), y0 + .8, Y1 - .2, .45, 'raised 0.45 m')
        R.mk('candle', (sx * (xi + .2), y0 + .85, .45 + 1.4), (0, -1, 0)); R.mk('candle', (sx * (xi + .2), Y1 - .55, .45 + 1.4), (0, -1, 0))
        R.mk('hide', (sx * 9.3, 35.9, .45), (0, -1, 0), note='dark corner of the dais')
        R.mk('hide', (sx * 9.4, 7.0, 0), (0, 1, 0), note='corner behind the first respond')
    R.zone('nave_centre_lane', -1.8, 1.8, 6.6, 36.2, 0, 'keep open')
    R.zone('nave_west', -4.7, -2.0, 7.5, 32.4, 0, 'pews / chairs, keep 1.6 m cross lanes at y of doors'); R.zone('nave_east', 2.0, 4.7, 7.5, 32.4, 0, 'pews / chairs')
    for m in R.marks:
        if m['kind'] == 'light': R.lights.append([m['p'][0] - .15 * (1 if m['p'][0] > 0 else -1), m['p'][1], 2.9, 14])
        if m['kind'] == 'chandelier': R.lights.append([0, m['p'][1], 7.2, 130, (1, .75, .5), .3])
    e = 1.62
    R.cams = [['nave', (0, 7.2, e), (0, 34, e + 1.6)], ['aisle', (7.8, 34, 2.05), (7.6, 14, e + .9)], ['side', (-3.2, 16, e), (10, 11.6, e + 1.4)], ['dais', (0.6, 26, e), (0, 36, e + 1.4)], ['back', (-1.5, 22, e), (.5, 6.4, e + 3.0)], ['vault', (2, 18, e), (-7, 25, 7.5)], ['wall', (-7.2, 23, e), (-10, 23.4, e + .3), 75]]
    return R
