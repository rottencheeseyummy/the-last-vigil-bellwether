"""Larger reusable pieces: ashlar, slabs, burial niches, iron screens, nave/aisle systems, doors blind and real."""
from envlib import *


def ashlar(g, M, x0, z0, x1, z1, mat='stone_carved', y=0., d=.1, row=.38, w=.62, bev=.012, rnd=random, jit=0., skip='+y'):
    """Wall of individual dressed blocks, front faces at y, body going into the wall."""
    n = max(1, round((z1 - z0) / row)); h = (z1 - z0) / n
    for r in range(n):
        x = x0; first = True
        while x < x1 - 1e-4:
            ww = w * rnd.uniform(.75, 1.25) * (.55 if first and r % 2 else 1)
            if x1 - (x + ww) < w * .45: ww = x1 - x
            e = rnd.uniform(-jit, jit)
            box(g, (x + .001, y + e, z0 + r * h + .001), (x + ww - .001, y + d, z0 + (r + 1) * h - .001), mat, bev, skip, M=M, rnd=rnd)
            x += ww; first = False


def slab(g, poly, z, mat, bev=.014, dep=.05, tilt=(0, 0), rnd=random, off=None):
    """Floor slab from a CCW xy polygon; only the visible top and the chamfer."""
    if area2(poly) < 0: poly = poly[::-1]
    c = (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    zz = lambda x, y: z + (x - c[0]) * tilt[0] + (y - c[1]) * tilt[1]
    n = len(poly); I = inset(poly, bev)
    vs = [(x, y, zz(x, y)) for x, y in I] + [(x, y, zz(x, y) - dep) for x, y in inset(poly, bev * .25)]
    fs = [list(range(n))] + [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]
    o = (rnd.random() * 4, rnd.random() * 4) if off is None else off
    g.add(vs, fs, mat, [[(vs[k][0] / 2 + o[0], vs[k][1] / 2 + o[1]) for k in f] for f in fs])


def slab_field(g, x0, x1, y0, y1, z, mat, rnd, row=1.25, wid=1.25, crack=.06, sink=.05, skip=None, wetspots=(), along='x', bev=.014, step=.004, tilt=.006):
    """Random-coursed flagstone floor."""
    sw = along == 'y'
    if sw: x0, x1, y0, y1 = y0, y1, x0, x1
    n = max(1, round((y1 - y0) / row)); h = (y1 - y0) / n
    for r in range(n):
        x = x0
        while x < x1 - 1e-4:
            w = wid * rnd.uniform(.7, 1.3)
            if x1 - (x + w) < wid * .55: w = x1 - x
            q = [(x, y0 + r * h), (x + w, y0 + r * h), (x + w, y0 + r * h + h), (x, y0 + r * h + h)]
            if sw: q = [(b, a) for a, b in q]
            cx, cy = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
            x += w
            if skip and skip(cx, cy): continue
            dz = rnd.uniform(-step, step); t = (rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt))
            if rnd.random() < sink: dz -= rnd.uniform(.015, .04); t = (t[0] * 3, t[1] * 3)
            for (wx, wy, wr, ws) in wetspots:
                if hypot(cx - wx, cy - wy) < wr: dz -= .022 * (1.25 - hypot(cx - wx, cy - wy) / wr)
            if rnd.random() < crack:
                k = rnd.uniform(.3, .7); j = rnd.uniform(.3, .7); m = (lerp(cx, q[0][0], rnd.uniform(-.2, .2)), lerp(cy, q[0][1], rnd.uniform(-.2, .2)))
                a = (lerp(q[0][0], q[1][0], k), lerp(q[0][1], q[1][1], k)); b = (lerp(q[3][0], q[2][0], j), lerp(q[3][1], q[2][1], j))
                slab(g, [q[0], a, m, b, q[3]], z + dz, mat, bev, .05, t, rnd)
                slab(g, [a, q[1], q[2], b, m], z + dz - rnd.uniform(.004, .02), mat, bev, .05, (-t[0] * 2, t[1]), rnd)
            else: slab(g, q, z + dz, mat, bev, .05, t, rnd)


def u_moulding(g, M, hw, yf, z, prof, mat, y0=0.):
    """Moulding around three sides of a block standing against the wall (front at yf<0)."""
    path = [(hw, y0, z), (hw, yf, z), (-hw, yf, z), (-hw, y0, z)]
    # T from right-back to right-front is -y ; s must be +x : (-y) x (+z) = -x -> side -1
    sweep(g, path, prof, (0, 0, 1), mat, M=M, side=-1, caps=False)


def block_moulding(g, M, hx, hy, z, prof, mat):
    """Moulding around a free-standing block."""
    path = [(hx, hy, z), (hx, -hy, z), (-hx, -hy, z), (-hx, hy, z)]
    sweep(g, path, prof, (0, 0, 1), mat, closed=True, M=M, side=-1)


def colonnette(g, M, r, h, mat, segs=12, shaft=None, base=.18, cap=.24, ring=False, half=False):
    if half:
        a = dict(a0=pi, a1=2 * pi); lathe(g, [(r * 1.75, 0), (r * 1.6, base * .42), (r * 1.25, base * .55), (r * 1.35, base * .8), (r, base)], mat, segs, M, **a); lathe(g, [(r, base), (r * .94, h - cap)], shaft or mat, segs, M, **a)
        lathe(g, [(r * .94, h - cap), (r * 1.2, h - cap + .02), (r, h - cap * .75), (r * 1.7, h - cap * .28), (r * 1.95, h - cap * .16), (r * 1.95, h)], mat, segs, M, **a); return
    """small Gothic column with base, shaft, bell capital and square-ish abacus"""
    lathe(g, [(r * 1.75, 0), (r * 1.75, base * .35), (r * 1.6, base * .42), (r * 1.25, base * .55), (r * 1.4, base * .7), (r * 1.3, base * .85), (r, base)], mat, segs, M)
    lathe(g, [(r, base), (r * .97, h * .5), (r * .94, h - cap)], shaft or mat, segs, M)
    if ring: lathe(g, [(r, h * .5 - .035), (r * 1.3, h * .5 - .02), (r * 1.3, h * .5 + .02), (r, h * .5 + .035)], mat, segs, M)
    lathe(g, [(r * .94, h - cap), (r * 1.2, h - cap + .01), (r * 1.2, h - cap + .03), (r * .98, h - cap + .045), (r * 1.1, h - cap * .5), (r * 1.7, h - cap * .28), (r * 1.55, h - cap * .22), (r * 1.95, h - cap * .16), (r * 1.95, h)], mat, segs, M, cap1=True)


def pinnacle(g, M, w, h, mat):
    k = w / 2 * 1.4142
    M2 = M @ Rz(pi / 4)
    lathe(g, [(k, 0), (k, h * .3), (k * 1.35, h * .34), (k * 1.35, h * .38), (k * .85, h * .42), (k * .1, h * .93)], mat, 4, M2)
    lathe(g, [(w * .1, h * .88), (w * .34, h * .93), (w * .1, h * .985), (.002, h)], mat, 6, M)


def crocket(g, M, s, mat):
    """little curled leaf, points along local +x, grows along +z"""
    pts = [(0, 0), (.5, .05), (.95, .35), (1.05, .8), (.7, 1.0), (.55, .75), (.65, .55), (.3, .45), (0, .5)]
    prism(g, [(x * s, z * s) for x, z in pts], -s * .28, s * .28, mat, s * .1, M, back=True)


def coffin_loop(cx, z0, w, h):
    a = w / 2
    return [(cx - a * .58, z0), (cx - a, z0 + h * .66), (cx - a * .6, z0 + h), (cx + a * .6, z0 + h), (cx + a, z0 + h * .66), (cx + a * .58, z0)]


def ring_pull(g, M, r, mat='iron_black', th=.011, segs=10, boss=True, sides=5):
    """hanging ring in the wall plane, hung from (0,0,0) towards -z; plus boss"""
    c = [(r * sin(2 * pi * i / segs), -.022 - .006 * (1 - cos(2 * pi * i / segs)), -r * (1 - cos(2 * pi * i / segs)) - .004) for i in range(segs + 1)]
    tube(g, c, th, mat, sides, M, False)
    if boss: lathe(g, [(r * .55, 0), (r * .5, .014), (r * .22, .024), (.001, .044)] if sides > 4 else [(r * .55, 0), (r * .42, .018), (.001, .04)], mat, 8 if sides > 4 else 5, M @ Rx(pi / 2))


SURN = 'ABCDEFGHJKLMNOPRSTW'


def niche(gs, M, cx, z0, w, h, kind, rnd, label=True, mat=None):
    """fills one coffin-shaped hole of the wall sheet. gs = (stone, plates, metal)"""
    st, pl, me = gs
    L = coffin_loop(cx, z0, w, h)
    mat = mat or rnd.choice(['marble_white'] * 4 + ['stone_carved', 'slate_ancient'])
    frame_loop(st, L, [(-.004, 0), (.004, .026), (.045, .03), (.06, 0)], 'stone_carved', M)
    if kind == 'sealed' or kind == 'cracked':
        ribbon(st, L, 0, .16 if kind == 'cracked' else .06, 'stone_carved', M, True, True)
        I = inset(L[::-1] if area2(L) < 0 else L, .0015)
        if kind == 'sealed': prism(pl, I, .03 + rnd.uniform(-.008, .012), .07, mat, .018, M, rnd=rnd)
        else:
            prism(st, L, .155, .16, 'engraving_dark', 0, M, sides=False)
            n = len(I); a, b = rnd.choice([(0, 3), (1, 4), (2, 5)])
            pa, pb = Vector(I[a]).lerp(Vector(I[(a + 1) % n]), rnd.uniform(.3, .7)), Vector(I[b]).lerp(Vector(I[(b + 1) % n]), rnd.uniform(.3, .7))
            mid = (pa + pb) / 2 + Vector((rnd.uniform(-.07, .07), rnd.uniform(-.07, .07)))
            A = [tuple(pa)] + [I[k % n] for k in range(a + 1, b + 1)] + [tuple(pb), tuple(mid)]
            B = [tuple(pb)] + [I[k % n] for k in range(b + 1, a + n + 1)] + [tuple(pa), tuple(mid)]
            prism(pl, inset(A, .006), .03, .07, mat, .006, M, rnd=rnd)
            if rnd.random() < .65: prism(pl, inset(B, .006), .055, .09, mat, .006, M @ T(rnd.uniform(-.01, .01), 0, -.012), rnd=rnd)
    else:  # empty
        dep = .85 if kind == 'empty' else .3
        ribbon(st, L, 0, dep, 'stone_wall', M, True, True, 2)
        prism(st, L, dep, dep + .01, 'engraving_dark', 0, M, sides=False)
        if kind == 'empty' and rnd.random() < .5:  # the end of a coffin, pushed in crooked
            C = coffin_loop(0, 0, w * .72, h * .66)
            prism(st, C, .3, .84, 'timber_rot', .012, M @ T(cx + rnd.uniform(-.04, .04), 0, z0 + .012) @ Ry(rnd.uniform(-.05, .05)), rnd=rnd)
        return
    if kind == 'sealed':
        pw, ph = w * .52, .085
        zc = z0 + h * .66
        box(me, (cx - pw / 2, .018, zc - ph / 2), (cx + pw / 2, .034, zc + ph / 2), 'brass_aged', .004 if label else 0, '+y', M=M, rnd=rnd)
        if label:
            y = rnd.randint(1788, 1908); s = '%s.%s. %d' % (rnd.choice(SURN), rnd.choice(SURN + 'BBB'), y)
            text(me, s, .042, M @ T(0, .018, 0), 'engraving_dark', cx, zc - .021, .001, arcn=3, wfit=pw * .86, serif=False)
        ring_pull(me, M @ T(cx, .032, z0 + h * .42), .05, 'iron_black' if rnd.random() < .7 else 'iron_rust', .0085, 8, True, 3)


def niche_field(gs, M, x0, x1, tiers, z0, rnd, pitch=.84, w=.66, h=.8, dz=.95, deep_ok=True, p_empty=.07, p_crack=.09, label=(1,)):
    """returns holes for the wall sheet and fills them"""
    n = int((x1 - x0 + .02) / pitch); holes = []
    if n < 1: return holes
    px = (x1 - x0) / n
    for i in range(n):
        for t in range(tiers):
            cx, z = x0 + px * (i + .5), z0 + t * dz
            r = rnd.random()
            kind = 'empty' if r < p_empty and deep_ok else 'cracked' if r < p_empty + p_crack else 'sealed'
            niche(gs, M, cx, z, w, h, kind, rnd, t in label)
            holes.append(coffin_loop(cx, z, w, h))
    return holes


def spear(g, M, x, z0, z1, r=.009, mat='iron_black', y=0., tip=True):
    tube(g, [(x, y, z0), (x, y, z1)], r * 1.15, mat, 4, M, False)
    if tip: lathe(g, [(r, 0), (r * 2.4, .035), (r * 1.4, .06), (.001, .16)], mat, 4, M @ T(x, y, z1))


def iron_panel(g, M, x0, x1, h, sp=.15, mat='iron_black', posts=True, scroll=True):
    n = max(1, round((x1 - x0) / sp))
    for z in (.12, h * .52, h - .16): box(g, (x0, -.012, z), (x1, .012, z + .035), mat, .004, M=M)
    for i in range(1, n):
        x = lerp(x0, x1, i / n); spear(g, M, x, .05, h if i % 2 else h - .1, .0085, mat)
        if scroll and i % 2 and z:
            lathe(g, [(.009, 0), (.02, .02), (.009, .04)], mat, 4, M @ T(x, 0, h * .3))
    if scroll:
        for i in range(n):
            x = lerp(x0, x1, (i + .5) / n); r = (x1 - x0) / n * .42
            tube(g, [(x + r * cos(2 * pi * k / 6), 0, h * .52 + .035 + r + r * sin(2 * pi * k / 6)) for k in range(7)], .006, mat, 3, M, False)
    if posts:
        for x in (x0, x1): box(g, (x - .022, -.022, 0), (x + .022, .022, h + .05), mat, .006, M=M); finial(g, M @ T(x, 0, h + .05), .3, mat)


def candle_corbel(g, M, mat='stone_carved', w=.3, d=.22):
    """small bracket on a wall. top at z=0"""
    box(g, (-w / 2, -d, -.05), (w / 2, 0, 0), mat, .01, '+y', M=M)
    lathe(g, [(.012, -.26), (.03, -.25), (.035, -.2), (.09, -.1), (d * .62, -.05)], mat, 10, M, a0=pi, a1=2 * pi)


def gothic_portal(g, M, cx, w, h, mat='stone_carved', spring=None, rise=None, W=None, dep=.28, tymp=True, foil=True, z0=0.):
    """Broad pointed surround around a rectangular door: jamb shafts, arch moulding, tympanum with blind tracery."""
    W = W or w + 1.2; spring = spring or h + .1; rise = rise or W * .62
    M = M @ T(cx, 0, z0)
    pts = [(x, spring + z) for x, z in arch_curve(W, rise, 10)]
    frame_path(g, [(-W / 2, 0)] + pts + [(W / 2, 0)], prof_gothic(.34, dep), mat, (0, spring * .6), M)
    for s in (-1, 1): colonnette(g, M @ T(s * (W / 2 - .13), -.13, 0), .075, spring, mat, 10, ring=True)
    frame_path(g, [(x * .86, spring + (z - 0) * .86) for x, z in arch_curve(W, rise, 10)], prof_gothic(.14, dep * .5), mat, (0, spring), M)
    if tymp:
        prism(g, [(x, z) for x, z in pts], -.015, 0, mat, 0, M, sides=False)
        for q in (-1, 1): box(g, (q * w / 2, -.03, 0), (q * (W / 2 - .02), 0, spring), mat, .004, '+y-z' + ('+x' if q < 0 else '-x'), M=M)
        box(g, (-W / 2 + .05, -.1, h + .0), (W / 2 - .05, 0, spring + .02), mat, .015, '+y', M=M)
        if foil:
            r = rise * .27; zc = spring + rise * .4
            frame_loop(g, circle_loop(0, zc, r, 18), prof_bar(.08, .08), mat, M)
            frame_loop(g, foil_loop(0, zc, r * .84, 4, 5), prof_bar(.045, .05), mat, M)
            for s in (-1, 1): frame_loop(g, foil_loop(s * W * .27, spring + rise * .2, r * .5, 3, 5, pi / 2), prof_bar(.045, .05), mat, M)


def blind_door(R, g, M, cx, w=1.0, h=2.2, mat='wood_oak', brass='brass_aged', case='wood_oak', rec=.12, frosted=False):
    """False locked door inside a recess (hole must be cut in the wall)."""
    x0, x1 = cx - w / 2, cx + w / 2
    door_leaf_panels(g, M @ T(x0, rec, 0), w, h, mat, both=False)
    knob(g, M @ T(x1 - .09, rec - .0, 1.0), brass)


def door_leaf_panels(g, M, w, h, mat, th=.05, both=True, rows=None, gap=.004, glass=None):
    """Panelled leaf in local coords: x 0..w, y centred when both, front at y=0 otherwise."""
    st, tr, br, lk = .115, .12, .22, .17
    ys = -th / 2 if both else 0.
    rows = rows or [(br, h * .4 - lk / 2), (h * .4 + lk / 2, h - tr)]
    a, b = gap, w - gap
    bv = .006
    sk = '' if both else '+y'
    box(g, (a, ys, gap), (a + st, ys + th, h - gap), mat, bv, sk, M=M, grain=2); box(g, (b - st, ys, gap), (b, ys + th, h - gap), mat, bv, sk, M=M, grain=2)
    zs = [gap] + [z for r in rows for z in r] + [h - gap]
    for z0, z1 in zip(zs[::2], zs[1::2]): box(g, (a + st - .002, ys + .001, z0), (b - st + .002, ys + th - .001, z1), mat, bv, sk, M=M, grain=0)
    mid = w / 2; mw = .05
    for ri, (z0, z1) in enumerate(rows):
        isg = glass and ri == len(rows) - 1
        cols = [(a + st, b - st)] if isg else [(a + st, mid - mw), (mid + mw, b - st)]
        if not isg: box(g, (mid - mw, ys + .002, z0 - .002), (mid + mw, ys + th - .002, z1 + .002), mat, bv, sk, M=M, grain=2)
        for c0, c1 in cols:
            for sgn in ((1, -1) if both else (1,)):
                MM = M if sgn == 1 else M @ T(w, 0, 0) @ Rz(pi)
                p0, p1 = (c0, c1) if sgn == 1 else (w - c1, w - c0)
                yy = ys + .014
                if isg:
                    frame_loop(g, rect_loop(p0, z0, p1, z1), [(0, 0), (0, .012), (-.014, .008), (-.02, 0)], mat, MM, yy)
                    zz = [(p0, yy + .006, z0), (p1, yy + .006, z0), (p1, yy + .006, z1), (p0, yy + .006, z1)]
                    g.add(zz, [[0, 1, 2, 3]], glass, None, MM)
                else:
                    vs = [(p0, yy, z0), (p1, yy, z0), (p1, yy, z1), (p0, yy, z1)]
                    g.add(vs, [[0, 1, 2, 3]], mat, None, MM)
                    panel(g, MM, p0, z0, p1, z1, mat, yy)


def knob(g, M, mat='brass_aged', plate=True):
    """knob + escutcheon; front towards -y"""
    if plate: box(g, (-.028, -.007, -.11), (.028, .002, .09), mat, .004, '+y', M=M); prism(g, [(-.005, -.075), (.005, -.075), (.004, -.05), (-.004, -.05)], -.0085, 0, 'engraving_dark', 0, M, sides=False)
    lathe(g, [(.017, 0), (.017, .01), (.009, .014), (.009, .035), (.024, .045), (.029, .06), (.024, .073), (.001, .078)], mat, 12, M @ Rx(pi / 2))


def wainscot(g, M, x0, x1, h, mat='wood_panel', pw=.62, base=.2, lock=None, top=True, d=.035, rail=None):
    """Raised-panel dado between x0 and x1."""
    if x1 - x0 < .05: return
    box(g, (x0, -d, 0), (x1, 0, h), mat, .003, '+y-z', M=M, grain=2)
    moulding(g, M, x0, x1, 0, [(d, 0), (d + .035, 0), (d + .035, base * .7), (d + .02, base * .86), (d + .012, base), (d, base)], rail or mat, caps=True)
    if top: moulding(g, M, x0, x1, h - .05, [(d, -.03), (d + .012, -.03), (d + .02, .0), (d + .045, .02), (d + .05, .05), (d + .03, .065), (0, .065)], rail or mat, caps=True)
    L = x1 - x0 - .12
    if L < .16: return
    n = max(1, round(L / pw)); w = L / n
    zs = [(base + .07, h - .13)] if not lock else [(base + .07, lock - .05), (lock + .05, h - .13)]
    for i in range(n):
        for a, b in zs: panel(g, M, x0 + .06 + w * i + .035, a, x0 + .06 + w * (i + 1) - .035, b, mat, -d)


def engaged_column(g, M, r, h, ped=.95, mat='marble_dark_floor', cap='stone_carved', gilt='gold_leaf', pedmat='wood_panel', segs=14):
    """Three-quarter column on a pedestal against a wall. local origin at the wall face."""
    w = r * 1.55; c = -r * .62
    box(g, (-w, c - w, 0), (w, 0, ped), pedmat, .012, '+y-z', M=M, grain=2)
    u_moulding(g, M, w, c - w, 0, [(0, 0), (.05, 0), (.05, .14), (.025, .19), (0, .2)], pedmat)
    u_moulding(g, M, w, c - w, ped - .1, [(0, 0), (.015, .02), (.05, .06), (.05, .1), (0, .1)], pedmat)
    panel(g, M @ T(0, c - w, 0), -w + .06, .26, w - .06, ped - .16, pedmat)
    MC = M @ T(0, c, ped); a = dict(a0=pi - .7, a1=2 * pi + .7)
    lathe(g, [(r * 1.45, 0), (r * 1.45, .06), (r * 1.38, .1), (r * 1.15, .13), (r * 1.12, .16), (r * 1.25, .2), (r * 1.05, .24), (r, .26)], cap, segs, MC, **a)
    H = h - ped
    lathe(g, [(r, .26), (r * 1.01, H * .35), (r * .9, H - .5)], mat, segs, MC, **a)
    lathe(g, [(r * .9, H - .5), (r * 1.05, H - .485), (r * 1.05, H - .455), (r * .92, H - .44)], gilt, segs, MC, **a)
    lathe(g, [(r * .92, H - .44), (r * .98, H - .3), (r * 1.3, H - .14), (r * 1.2, H - .12)], cap, segs, MC, **a)
    for i in range(7):  # leaves
        t = pi + pi * (i + .5) / 7 - 0
        ML = MC @ T(r * .95 * cos(t), r * .95 * sin(t), H - .43) @ Rz(t)
        prism(g, [(0, 0), (.07, .02), (.085, .14), (.13, .24), (.1, .27), (.05, .21), (.0, .2)], -.04, .04, gilt if i % 2 else cap, .006, ML, back=True)
    box(g, (-r * 1.5, c - r * 1.5, h - .13), (r * 1.5, 0, h), cap, .012, '+y', M=M)


def tablet(g, M, cx, z0, w, h, lines, mat='marble_white', frame='stone_carved', gable=True, ts=.09, ink='engraving_dark'):
    """Gothic wall memorial."""
    a = w / 2; MM = M @ T(cx, 0, 0)
    loop = arch_loop(w, z0, z0 + h - w * .55, w * .55, 7) if gable else rect_loop(-a, z0, a, z0 + h)
    prism(g, loop, -.05, 0, mat, .008, MM)
    frame_loop(g, loop, [(-.03, 0), (-.02, .075), (.02, .1), (.05, .07), (.09, .09), (.11, 0)], frame, MM)
    box(g, (-a - .15, -.14, z0 - .13), (a + .15, 0, z0 - .03), frame, .012, '+y', M=MM)
    for s in (-1, 1):
        lathe(g, [(.01, -.2), (.05, -.12), (.06, 0)], frame, 8, MM @ T(s * a * .8, 0, z0 - .13), a0=pi, a1=2 * pi)
    z = z0 + h - (w * .55 if gable else .1) - ts
    if gable: frame_loop(g, foil_loop(0, z0 + h - w * .33, w * .13, 4, 6), prof_bar(.03, .025), frame, MM, -.05)
    for i, t in enumerate(lines):
        text(g, t, ts * (1.15 if i == 0 else .85), MM @ T(0, -.05, 0), ink, 0, z, .003, arcn=6, wfit=w * .82); z -= ts * 1.75


def framed_slab(g, M, x0, z0, x1, z1, mat, frame='stone_carved', w=.07, d=.045):
    frame_loop(g, rect_loop(x0, z0, x1, z1), [(0, 0), (0, d * .6), (w * .35, d), (w * .7, d * .7), (w, 0)], frame, M)
    box(g, (x0, -.012, z0), (x1, 0, z1), mat, .004, '+y', M=M)


def radiator(g, M, w, h, mat='metal_painted', z=.08):
    n = int(w / .075)
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        for y in (-.17, -.08): lathe(g, [(.0, z), (.026, z + .02), (.026, z + .06), (.018, z + .1), (.018, z + h - .1), (.026, z + h - .05), (.02, z + h - .01), (0, z + h)], mat, 6, M @ T(x, y, 0))
        for zz in (z + .02, z + h - .07): box(g, (x - .02, -.19, zz), (x + .02, -.06, zz + .045), mat, .008, M=M)
    for s in (-1, 1):
        for y in (-.19, -.08): box(g, (s * (w / 2 - .06) - .015, y, 0), (s * (w / 2 - .06) + .015, y + .025, z + .03), mat, .003, M=M)
    tube(g, bend([(w / 2 - .04, -.125, z + .05), (w / 2 + .09, -.125, z + .05), (w / 2 + .09, -.125, -.02)], .05), .014, 'iron_black', 6, M)
    lathe(g, [(.012, 0), (.03, .01), (.03, .03), (.01, .045)], 'brass_aged', 8, M @ T(w / 2 + .09, -.125, .2))


def boards(g, x0, x1, y0, y1, z, rnd, w=.14, L=2.6, along='y', mat='wood_floor', gap=.0015):
    """Individual floor boards: 10 tris each, own uv offset, tiny height differences."""
    if along == 'x': a0, a1, b0, b1 = y0, y1, x0, x1
    else: a0, a1, b0, b1 = x0, x1, y0, y1
    n = round((a1 - a0) / w); ww = (a1 - a0) / n
    for i in range(n):
        p = b0 - rnd.random() * L * .8
        while p < b1:
            q = p + L * rnd.uniform(.75, 1.2)
            s, e = max(p, b0), min(q, b1); p = q
            if e - s < .02: continue
            r = [(a0 + i * ww + gap, s + gap), (a0 + (i + 1) * ww - gap, s + gap), (a0 + (i + 1) * ww - gap, e - gap), (a0 + i * ww + gap, e - gap)]
            o = (rnd.random() * 5, rnd.random() * 5); dz = rnd.uniform(-.0015, .0015); t = rnd.uniform(-.004, .004)
            if along == 'x':
                r = [(c, d) for d, c in r][::-1]
            I = inset(r, .0035); vs = [(x, y, z + dz + (x + y) * 0) for x, y in I] + [(x, y, z - .012) for x, y in r]
            fs = [[0, 1, 2, 3]] + [[k, 4 + k, 4 + (k + 1) % 4, (k + 1) % 4] for k in range(4)]
            ax = 1 if along == 'y' else 0
            g.add(vs, fs, mat, [[(vs[k][1 - ax] / 2 + o[0], vs[k][ax] / 2 + o[1]) for k in f] for f in fs])


def tiles(g, x0, x1, y0, y1, z, size, mats, rnd, skip=None, bev=.0025, gap=.0, wear=.0):
    nx, ny = round((x1 - x0) / size), round((y1 - y0) / size); sx, sy = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            r = [(x0 + i * sx, y0 + j * sy), (x0 + (i + 1) * sx, y0 + j * sy), (x0 + (i + 1) * sx, y0 + (j + 1) * sy), (x0 + i * sx, y0 + (j + 1) * sy)]
            if skip and skip(r): continue
            m = mats[(i + j) % len(mats)]; dz = rnd.uniform(-wear, 0)
            if bev:
                slab(g, r, z + dz, m, bev, .004, (0, 0), rnd)
            else: g.add([(x, y, z) for x, y in r], [[0, 1, 2, 3]], m, None)


def stone(g, M, hw, h, dep, rnd, lean, mat):
    """One dry-stone block: irregular pillowed face towards -y, following the lean of the corbel."""
    j = lambda s: rnd.uniform(-s, s)
    b = min(.035, h * .2, hw * .4); top = lean * h
    # outline (x,z) with six irregular points
    o = [(-hw + j(.02), abs(j(.035))), (j(hw * .5), abs(j(.02)) - .01), (hw + j(.02), abs(j(.035))), (hw + j(.02), h - abs(j(.04))), (j(hw * .5), h - abs(j(.025)) + .01), (-hw + j(.02), h - abs(j(.04)))]
    y = lambda x, z, d: d + lean * z
    vs = [(x, y(x, z, .035 + j(.012)), z) for x, z in o]
    c = (0, h / 2)
    I = [(x - (b if x > 0 else -b) * (0 if abs(x) < hw * .6 else 1.3), lerp(z, h / 2, clamp(b * 2.2 / h))) for x, z in o]
    vs += [(x, y(x, z, j(.014)), z) for x, z in I] + [(x, dep, z) for x, z in o]
    n = 6; fs = [[n + k for k in range(n)]]
    for k in range(n):
        q = (k + 1) % n; fs.append([k, q, n + q, n + k]); fs.append([2 * n + k, 2 * n + q, q, k])
    u0, v0 = rnd.random() * 4, rnd.random() * 4
    uv = []
    for f in fs:
        uv.append([(vs[i][0] / 2 + u0 + (vs[i][1] / 2 if len(f) == 4 else 0), vs[i][2] / 2 + v0 + (vs[i][1] / 2 if len(f) == 4 else 0)) for i in f])
    g.add(vs, fs, mat, uv, M)
