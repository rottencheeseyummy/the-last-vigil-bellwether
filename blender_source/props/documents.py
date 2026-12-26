import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proplib import *
from parts import *
from office import rr, rloftr, key, tag
C = 'documents'; K = 'iron_black'; B = 'brass_aged'; PA = 'paper_old'; INK = 'engraving_dark'


def scribble(w, h, lines, seed=0, x0=0.0, ragged=.35, z=.0004, th=.0009, para=5):
    """Lines of handwriting as thin ink strips, top left at (0,0), going down."""
    rn = random.Random(seed); g = Geo(); dy = h / lines
    for i in range(lines):
        y = -dy * (i + .6); L = w * (1 - (rn.random() * ragged if (i + 1) % para else rn.uniform(.3, .7))); x = x0 + (w * .06 if i % para == 0 else 0)
        while x < L:
            wl = rn.uniform(.06, .15) * w; n = max(4, int(wl / (dy * .30))); a = dy * .20
            g += strip([(min(x + wl * k / n, w), y + a * rn.uniform(-1, 1) * (1.6 if rn.random() < .15 else 1)) for k in range(n + 1)], th, z); x += wl + w * .025
    g.m = [INK] * len(g.f); g.e = [0] * len(g.f); return g


def on_surface(g, fz):
    g.v = np.array([(x, y, z + fz(x, y)) for x, y, z in g.v]); return g


def pages(w, h, t, seed=0, hollow=.10):
    """Page block, spine at x=0, fore-edge towards +X with the usual hollow, slightly fanned."""
    rn = random.Random(seed); n = 7; rings = []
    for k in range(n):
        v = k / (n - 1); z = t * v; q = hollow * t * (sin(pi * v)); j = rn.uniform(-.0006, .0006)
        rings.append([(0.0, -h / 2, z), (w - q + j, -h / 2 + j, z), (w - q + j, h / 2 + j, z), (0.0, h / 2, z)])
    g = skin(rings, PA); g.box_uv(1); return g


def book(w, h, t, mat, bands=0, seed=0, corners=None, label=None, round_=.6, gold=True):
    """Closed book lying flat: spine along Y at -X, w x h x t, base z=0."""
    rn = random.Random(seed); c = min(.0035, t * .12); g = Geo(); sq = .003; x0 = -w / 2; rd = t * .5 * round_
    for z in (0, t - c): g += bx(x0 + rd * .5, w / 2, -h / 2, h / 2, z, z + c, mat, c * .35, 1)
    # rounded spine shell with joints
    m = 9; o = [(x0 + rd * .5 - rd * sin(pi * i / (m - 1)) , t * (1 - cos(pi * i / (m - 1))) / 2) for i in range(m)]
    inn = [(x + c * .8, min(max(z, c), t - c)) for x, z in o[::-1]]
    ys = [-h / 2, h / 2]
    g += skin([[(x, y, z) for x, z in o + inn] for y in ys], mat)
    for i in range(bands):
        y = -h / 2 + h * (i + 1) / (bands + 1) + h * .02; g += tube([(x - .0008, y, z) for x, z in o], .0018 + t * .012, mat, 5, sec=[(1, .9), (1, -.9), (-.6, -1.3), (-.6, 1.3)])
        if gold:
            for d in (-.0062, .0062): g += skin([[(x - .0005, y + d + e, z) for x, z in o] for e in (-.0005, .0005)], 'gold_leaf', closed=False)
    g += pages(w - rd * .5 - sq - .004, h - sq * 2, t - 2 * c, seed).mv(x0 + rd * .5 + .003, 0, c)
    if corners:
        for sx, sy in ((1, 1), (1, -1)):
            for z in (-.0004, t - .0008): g += plate([(0, 0), (-w * .16, 0), (0, -w * .16 * sy)] if sy > 0 else [(0, 0), (0, w * .16), (-w * .16, 0)], .0012, corners).mv(w / 2 + .0002, sy * (h / 2 + .0002), z)
        g += bx(x0 + rd * .5 - .001, x0 + w * .16, -h / 2 - .0002, h / 2 + .0002, t - .0006, t + .0006, corners, .0002, 1)
    if label:
        g += plate(rr(w * .52, h * .20, .003), .0006, PA).mv(w * .06, h * .16, t); g += sweep(rr(w * .48, h * .17, .002), [(0, 0), (0, .0004), (.0006, .0004), (.0006, 0)], INK, back=0).mv(w * .06, h * .16, t + .0004)
        y = h * .16 + (len(label) - 1) * h * .024
        for i, l in enumerate(label): g += letters(l, h * (.030 if i == 0 else .021)).mv(w * .06, y - i * h * .052 - h * .012, t + .0008)
    return g


@prop('ledger_maintenance', C, dirt=.5, wear=.7, floor_dirt=0)
def ledger_maintenance(P):
    g = P.g; g += book(.215, .30, .028, 'book_cloth', 0, 3, 'leather_old', ('MAINTENANCE', 'NIGHT LOG', '1987')).rot('Z', 0)
    g += shell(grid(1, 4, lambda u, v: ((u - .5) * .011 + .035, -.150 - v * .055, .013 - .011 * v ** 1.5), 'carpet_runner'), .0008)
    # elastic band and a stub of pencil
    g += bx(.078, .083, -.151, .151, .0278, .0288, INK, .0003, 1); g += lathe([(.0036, 0), (.0036, .088), (.0010, .100), (0, .102)], 'wood_oak', 6).rot('X', 90).mv(.092, .04, .0315)


def openpage(s, w, h, t, sag=.012):
    """Height of an open book page at distance x from the gutter."""
    return lambda x, y: t * (1 - .30 * max(0, abs(x) / w)) * min(1, (abs(x) / (w * .10)) ** .5 if abs(x) < w * .10 else 1) + sag * math.exp(-((abs(x) - w * .22) / (w * .22)) ** 2)


@prop('ledger_register', C, dirt=.45, wear=.6, floor_dirt=0)
def ledger_register(P):
    g = P.g; w, h = .335, .46
    for s in (-1, 1):
        g += bx(s * .012, s * (w + .012), -h / 2 - .006, h / 2 + .006, 0, .005, 'leather_old', .0015, 1); t = .030 if s < 0 else .022
        for sy in (-1, 1): g += plate([(0, 0), (-.055 * s, 0), (0, -.055 * sy)] if s * sy > 0 else [(0, 0), (0, -.055 * sy), (-.055 * s, 0)], .0068, B, .001).mv(s * (w + .0135), sy * (h / 2 + .0075), -.0004)
        f = openpage(s, w, h, t)
        top = lambda u, v, s=s, f=f: (s * u * w, (v - .5) * h, .005 + f(u * w, 0) + .0014 * noise.noise((u * 3, v * 3, s)))
        a = grid(14, 6, top, PA, flip=s < 0); g += a
        ed = [[top(i / 14, e) for i in range(15)] for e in (0, 1)]
        for e, r_ in enumerate(ed): q = skin([[(x, y, .005) for x, y, z in r_], r_], PA, closed=False, fix=False); q.flip() if (q.normals()[:, 1].mean() > 0) == (e == 0) else None; g += q
        q = skin([[top(1, j / 6)[:2] + (.005,) for j in range(7)], [top(1, j / 6) for j in range(7)]], PA, closed=False, fix=False); q.flip() if (q.normals()[:, 0].mean() * s) < 0 else None; g += q
        fz = lambda x, y, f=f, s=s: .0058 + f(abs(x), 0) + .0014 * noise.noise((abs(x) / w * 3, (y / h + .5) * 3, s))
        ink = Geo()
        for x in (.075, .205, .262): ink += strip([(s * x if s > 0 else -w + x, y) for y in np.linspace(-.205, .185, 7)], .0007)
        for y in (.187, .183): ink += strip([(s * x, y) for x in np.linspace(.03, w - .018, 12)], .0008)
        for i in range(16):
            y = .160 - i * .0235; o = .024 if s > 0 else -w + .016
            ink += scribble(.045, .020, 1, i + 50 * s, z=0, th=.0011).mv(o, y + .012); ink += scribble(.115, .020, 1, i * 3 + 7 * s, z=0, ragged=.3, th=.0013).mv(o + .060, y + .012); ink += scribble(.040, .020, 1, i * 5 + s, z=0, th=.0011).mv(o + .188, y + .012)
        if s > 0:   # one name struck through, again and again
            for k in range(6): ink += strip([(.082 + j * .011, .160 - 7 * .0235 + .001 * k - .0025 + .0018 * sin(j * 1.7 + k * 2)) for j in range(11)], .0016)
        ink.m = [INK] * len(ink.f); ink.e = [0] * len(ink.f); g += on_surface(ink, fz)
        g += on_surface(letters('REGISTER' if s < 0 else 'OF VIGILS', .014).mv(s * .155, .197), fz)
    g += lathe([(.016, -h / 2 - .005), (.017, 0), (.016, h / 2 + .005)], 'leather_old', 10).rot('X', 90).sc(1, 1, .32).mv(z=.0055)
    g += shell(grid(2, 14, lambda u, v: ((u - .5) * .014 + .006 * sin(v * 5), .225 - v * .56, .0275 - .002 * sin(pi * v) if v < .8 else .0265 - (v - .8) * .125), 'carpet_runner'), .0009)
    P.note = {'struck_line': 'right page, eighth entry is struck through'}


def sheet(w, h, curl, seed, lines=0, title=None, nu=8, nv=10):
    f = lambda x, y: .0006 + curl * (max(0, (x / w + .5) * (y / h + .5) - .45) ** 2 * 3 + max(0, (.5 - x / w) * (.5 - y / h) - .6) ** 2 * 3) + curl * .10 * (1 + noise.noise((x * 9, y * 9, seed)))
    g = shell(grid(nu, nv, lambda u, v: ((u - .5) * w, (v - .5) * h, f((u - .5) * w, (v - .5) * h)), PA), .0004); ink = Geo()
    if lines: ink += scribble(w * .78, h * .72, lines, seed, z=.0003).mv(-w * .39, h * .33)
    if title: ink += letters(title, h * .022).mv(0, h * .39, .0003)
    if len(ink.f): g += on_surface(ink, f)
    return g


@prop('paper_sheet', C, dirt=.5, wear=.3, floor_dirt=0)
def paper_sheet(P): P.g += sheet(.216, .279, .022, 3, 22, 'NOTICE')


@prop('paper_stack', C, dirt=.5, wear=.3, floor_dirt=0)
def paper_stack(P):
    g = P.g; rn = random.Random(4); z = 0
    for i in range(16):
        t = rn.uniform(.0008, .0035); g += bx(-.106, .106, -.138, .138, z, z + t, PA, .0002, 1).rot('Z', rn.gauss(0, 2.4)).mv(rn.uniform(-.004, .004), rn.uniform(-.004, .004)); z += t + .0001
    for i in range(2): g += sheet(.216, .279, .014, i + 8, 20 if i else 0, 'THE BELLWETHER TRUST' if i else None).rot('Z', (-7, 4)[i]).mv(0, 0, z + i * .003)
    g += tube([(.0, .13, 0), (.0, .10, 0), (.006, .097, 0), (.012, .10, 0), (.012, .142, 0), (.004, .147, 0), (-.004, .142, 0), (-.004, .108, 0)], .0006, B, 5, smooth=4).mv(-.07, -.005, z + .006)


@prop('envelope', C, dirt=.5, wear=.4, floor_dirt=0)
def envelope(P):
    g = P.g; w, h = .165, .115
    b = shell(grid(8, 6, lambda u, v: ((u - .5) * w, (v - .5) * h, .0010 + .0035 * sin(pi * u) * sin(pi * v)), PA), .0008); g += b
    f = lambda x, y: .0012 + .0035 * cos(pi * x / w) * cos(pi * y / h)
    for tri, dz in (([(-w / 2, h / 2), (-w / 2, -h / 2), (.012, 0)], .0004), ([(w / 2, -h / 2), (w / 2, h / 2), (-.012, 0)], .0004), ([(-w / 2, -h / 2), (w / 2, -h / 2), (0, .014)], .0008), ([(w / 2, h / 2), (-w / 2, h / 2), (0, -.022)], .0013)):
        q = grid(6, 5, lambda u, v: (tri[0][0] + (tri[1][0] - tri[0][0]) * u + (tri[2][0] - (tri[0][0] + (tri[1][0] - tri[0][0]) * u)) * v, tri[0][1] + (tri[1][1] - tri[0][1]) * u + (tri[2][1] - (tri[0][1] + (tri[1][1] - tri[0][1]) * u)) * v, dz), PA)
        if q.normals()[:, 2].mean() < 0: q.flip()
        g += shell(on_surface(q, f), .0004)
    s = lathe([(.0145, 0), (.0150, .0018), (.0128, .0030), (.0112, .0020), (0, .0020)], 'leather_old', 22, caps=(False, False), rfn=lambda t, z, r: r * (1 + (.07 * sin(3 * t) + .05 * sin(5 * t + 1)) * (r > .012))); s += letters('B', .011, 'leather_old').mv(0, -.0055, .0026); g += s.mv(0, -.016, .0058)


@prop('mourning_card', C, dirt=.45, wear=.4, floor_dirt=0)
def mourning_card(P):
    g = P.g; w, h = .078, .118; f = lambda x, y: .0010 + .0015 * (x / w) ** 2 + .0010 * (y / h) ** 2
    g += shell(grid(6, 8, lambda u, v: ((u - .5) * w, (v - .5) * h, f((u - .5) * w, (v - .5) * h)), PA), .0009); bw = .006
    ink = Geo(); m = 10
    for s in (-1, 1): ink += grid(m, 1, lambda u, v: ((u - .5) * w, s * (h / 2 - bw / 2) + (v - .5) * bw, .0003), INK) + grid(1, m, lambda u, v: (s * (w / 2 - bw / 2) + (u - .5) * bw, (v - .5) * (h - 2 * bw), .0003), INK)
    ink += sweep(dens(rect(-w / 2 + .009, w / 2 - .009, -h / 2 + .009, h / 2 - .009), .012, True), [(0, .0003), (.0006, .0003)], INK, back=0)
    # weeping willow over an urn, drawn in ink
    ink += strip([(.012, .008), (.010, .020), (.004, .030), (-.004, .035)], .0014, .0003)
    for i in range(7): x = -.012 + i * .0036; ink += strip([(.006 - (6 - i) * .0008, .031), (x, .036 - abs(i - 3) * .001), (x - .002, .026), (x - .001, .016 + (i % 3) * .002)], .0006, .0003)
    ink += strip([(-.010, .008), (-.010, .012), (-.006, .014), (-.006, .019)], .003, .0003) + strip([(-.018, .0075), (.018, .0075)], .0008, .0003)
    for t, y, s in (('IN LOVING MEMORY OF', -.004, .0032), ('CONSTANCE', -.014, .0056), ('BELLWETHER', -.0225, .0050), ('1890 - 1918', -.031, .0036), ('MOURNED AS IS FITTING', -.042, .0026)): ink += letters(t, s).mv(0, y, .0003)
    ink.uv = [u if u is not None else [(0, 0)] * len(ff) for u, ff in zip(ink.uv, ink.f)]; ink.m = [INK] * len(ink.f); ink.e = [0] * len(ink.f); g += on_surface(ink, f)


@prop('book_a', C, dirt=.45, wear=.7, floor_dirt=0)
def book_a(P):
    P.g += book(.155, .23, .042, 'leather_old', 4, 1); P.g += sweep(rect(-.055, .065, -.10, .10), [(0, 0), (0, .0005), (.0012, .0005), (.0012, 0)], 'gold_leaf', back=0).mv(z=.0418); P.g += plate(foil(4, .018, 6, 45, (.005, 0)), .0007, 'gold_leaf').mv(z=.0418)


@prop('book_b', C, dirt=.5, wear=.7, floor_dirt=0)
def book_b(P):
    P.g += book(.125, .19, .024, 'book_cloth', 0, 2); P.g += letters('VIGIL', .013, 'gold_leaf').mv(.004, .035, .0245); P.g += letters('AND OFFICE', .007, 'gold_leaf').mv(.004, .021, .0245); P.g += sweep(lancet(.034, .052, .004, -.058, 6), [(0, 0), (0, .0005), (.0012, .0005), (.0012, 0)], 'gold_leaf', back=0).mv(z=.0239) + plate(foil(3, .009, 5, 90, (.004, -.036)), .0005, 'gold_leaf').mv(z=.0239)


def lowbook(w, h, t, mat, seed):
    """Standing shelf book, spine to -Y; about 90 triangles."""
    rn = random.Random(seed); c = .003; g = Geo(); m = 6
    o = [(t / 2 * cos(pi * i / (m - 1)), -w / 2 + .006 - .008 * sin(pi * i / (m - 1))) for i in range(m)][::-1]
    prf = [(-t / 2, w / 2), ] + o + [(t / 2, w / 2), (t / 2 - c, w / 2), (t / 2 - c, -w / 2 + .010), (-t / 2 + c, -w / 2 + .010), (-t / 2 + c, w / 2)]
    g += skin([[(x, y, z) for x, y in prf] for z in (0, h)], mat); g += bx(-t / 2 + c * .8, t / 2 - c * .8, -w / 2 + .008, w / 2 - .005, .004, h - .005, PA, 0, 2)
    sp = lambda z, dz, dy, mt: skin([[(x * 1.01, y - dy, zz) for x, y in o] for zz in (z - dz, z, z + dz)] if dy > .001 else [[(x * 1.01, y - .0006, zz) for x, y in o] for zz in (z - dz, z + dz)], mt, closed=False, fix=False)
    def out(q):
        if q.normals()[:, 1].mean() > 0: q.flip()
        return q
    st = rn.random()
    if st < .55:
        for k in range(1, 5): g += out(sp(h * k / 5 + .004, .0016, .0012 + .0005, mat if rn.random() < .7 else 'gold_leaf'))
    if st < .75: g += out(sp(h * .72, h * .055, 0, 'gold_leaf' if rn.random() < .35 else (INK if rn.random() < .4 else PA)))
    if st > .5: g += out(sp(h * .93, .001, 0, 'gold_leaf')); g += out(sp(h * .07, .001, 0, 'gold_leaf'))
    return g


def bookrun(L, hmax, seed, dmax=.22, gaps=True, lean=True):
    """Row of standing books from x=0 to L, spines on y=0 facing -Y."""
    rn = random.Random(seed); g = Geo(); x = .002; i = 0; mats = ['leather_old', 'book_cloth', 'leather_old', 'book_cloth', 'velvet_black']; run = 0
    while True:
        if run <= 0: run = rn.randint(2, 7); h = rn.uniform(.62, .97) * hmax; w = rn.uniform(.6, .95) * dmax; t = rn.uniform(.018, .058); m = rn.choice(mats); same = rn.random() < .6
        if not same: h = rn.uniform(.62, .97) * hmax; w = rn.uniform(.6, .95) * dmax; t = rn.uniform(.016, .055); m = rn.choice(mats)
        if x + t > L: break
        b = lowbook(w, h, t, m, seed * 100 + i).mv(0, w / 2 + rn.uniform(0, .012), 0); a = 0
        if lean and gaps and rn.random() < .10 and x + t + h * .25 < L:
            a = rn.uniform(7, 13); b.mv(x=t / 2).rot('Y', a).mv(x=x); b.ground(); x = b.v[:, 0].max() + .001; g += b
        else: g += b.rot('Y', rn.uniform(-.5, .5)).ground().mv(x + t / 2); x += t + .0012
        i += 1; run -= 1
    return g


@prop('book_row', C, dirt=.5, wear=.6, floor_dirt=0)
def book_row(P): P.g += bookrun(1.0, .27, 12).mv(-.5, -.10, 0)


@prop('photo_loose', C, dirt=.45, wear=.4, floor_dirt=0)
def photo_loose(P):
    g = P.g; w, h = .10, .14; f = lambda x, y: .0012 + .5 * (x * x) + .35 * y * y
    g += shell(grid(6, 8, lambda u, v: ((u - .5) * w, (v - .5) * h, f((u - .5) * w, (v - .5) * h)), PA), .0006)
    g += grid(6, 8, lambda u, v: ((u - .5) * (w - .010), (v - .5) * (h - .010), .0002 + f((u - .5) * (w - .01), (v - .5) * (h - .01))), 'photo_old', uv='unit')


@prop('blueprint_roll', C, dirt=.5, wear=.4, floor_dirt=0)
def blueprint_roll(P):
    g = P.g; L = .62; R0 = .026; n = 40
    def sp(u, v):
        a = u * tau * 2.6; r = .012 + .014 * u + .0015 * sin(v * 9 + a); return (((v - .5) * L), r * cos(a + 1.2), r * sin(a + 1.2))
    a1 = tau * 2.6 + 1.2; r1 = .026
    def full(u, v):
        if u < .78: return sp(u / .78, v)
        t = (u - .78) / .22; p = np.array(sp(1, v)); tan = np.array([0, -sin(a1), cos(a1)]); d = .05 * t
        return tuple(p + tan * d + np.array([0, cos(a1), sin(a1)]) * (.010 * t * t))
    g += shell(grid(n, 6, full, PA), .0006); g.ground()
    for x in (-.16, .15): g += torus(.0275, .0018, 'rope', 22, 5).rot('Y', 90).mv(x, 0, .028)
    g += tube([(.15, -.022, .044), (.16, -.040, .040), (.175, -.055, .015), (.165, -.07, .003), (.18, -.10, .003)], .0015, 'rope', 5, smooth=4); g += tube([(.15, -.022, .044), (.135, -.045, .035), (.13, -.06, .006), (.115, -.075, .003)], .0015, 'rope', 5, smooth=4)
    lo, hi = g.bounds(); g.mv(0, -(lo[1] + hi[1]) / 2, -lo[2])


@prop('tape_recorder', C, dirt=.4, wear=.6, floor_dirt=0)
def tape_recorder(P):
    g = P.g; w, d, h = .148, .265, .046
    g += rloftr([(w - .008, d - .008, .008, 0, 0, .002), (w, d, .010, 0, 0, .006), (w, d, .010, 0, 0, .024), (w - .003, d - .003, .009, 0, 0, .025), (w - .003, d - .003, .009, 0, 0, .027), (w, d, .010, 0, 0, .028), (w, d, .010, 0, 0, h - .003), (w - .007, d - .007, .008, 0, 0, h)], K)
    for sx in (-1, 1):
        for sy in (-1, 1): g += lathe([(.006, 0), (.006, .003)], 'velvet_black', 8, at=(sx * .055, sy * .11, 0))
    zt = h
    # cassette door: frame, window, cassette with hubs and label
    g += plate([rr(.124, .086, .005, 3, (0, .012)), rr(.098, .044, .003, 3, (0, .016))], .0035, T_, .0008).mv(z=zt); g += bx(-.050, .050, -.007, .039, zt - .001, zt + .0004, 'velvet_black', 0)
    g += bx(-.049, .049, -.004, .037, zt, zt + .0012, 'ceramic', .0003); g += bx(-.044, .044, .022, .035, zt + .0012, zt + .0015, PA, 0); g += letters('W. PRUITT  NIGHT 6', .0045).mv(0, .0265, zt + .0017)
    for s in (-1, 1): g += plate([circ(.0068, 16, (s * .021, .008)), circ(.0036, 6, (s * .021, .008))], .0006, INK).mv(z=zt + .0012)
    g += bx(-.012, .012, .003, .013, zt + .0011, zt + .0014, INK, 0); g += plate(rr(.100, .046, .003, 3, (0, .016)), .0008, 'glass_clear').mv(z=zt + .0022)
    # speaker grille
    g += plate(rr(.124, .062, .005, 3, (0, .093)), .0012, INK).mv(z=zt); 
    for i in range(15): x = -.056 + i * .008; g += bx(x - .0022, x + .0022, .064, .122, zt + .0008, zt + .0030, T_, .0006, 1)
    g += bx(-.030, .030, -.045, -.036, zt, zt + .0012, B, .0003); g += letters('PORTA-CORDER', .0048).mv(0, -.0430, zt + .0014)
    # piano keys, record key red
    for i in range(6):
        x = -.0525 + i * .021; dn = .003 if i in (1,) else 0
        k = skin([[(x - .0094, y, z) for y, z in pr] for pr in ([(-.128, .030), (-.126, .043 - dn), (-.104, .052 - dn), (-.092, .050 - dn), (-.092, .030)],)] + [[(x + .0094, y, z) for y, z in [(-.128, .030), (-.126, .043 - dn), (-.104, .052 - dn), (-.092, .050 - dn), (-.092, .030)]]], 'iron_rust' if i == 0 else 'ceramic'); g += k
    g += bx(-.066, .066, -.090, -.052, zt - .001, zt + .0010, T_, .0004); g += lathe([(.003, 0), (.0028, .002), (0, .003)], 'bulb_warm', 8, at=(-.055, -.070, zt + .001)); 
    for i in range(8): g += bx(-.040 + i * .008, -.0365 + i * .008, -.074, -.066, zt + .0009, zt + .0014, INK, 0)
    for y in (.02, .05): g += lathe(prof([('p', .008), ('l', .0078, .004), ('l', 0, .001)]), B, 16).rot('Y', 90).mv(w / 2, y, .036)
    # carrying handle folded back
    g += tube([(-.066, .128, .034), (-.066, .150, .036), (-.058, .160, .036), (.058, .160, .036), (.066, .150, .036), (.066, .128, .034)], .0052, K, 8, smooth=3)
    P.note = {'front': 'keys face the user (+Z); play key (second from left) is pressed down'}


T_ = 'metal_painted'


@prop('key_brass', C, dirt=.4, wear=.7, floor_dirt=0)
def key_brass(P): P.g += key(.092, B, 'quad', 3, 5, 24).ground()


@prop('key_iron', C, dirt=.5, wear=.6, floor_dirt=0)
def key_iron(P): P.g += key(.125, 'iron_rust', 'trefoil', 3, 8, 22).ground()


@prop('keyring', C, dirt=.4, wear=.7, floor_dirt=0)
def keyring(P):
    g = P.g; Rr = .034; g += torus(Rr, .0019, 'iron_black', 40, 7, (0, 0, .0045)); g += torus(Rr + .0004, .0019, 'iron_black', 40, 7, (.0003, 0, .0078))
    for i, (a, L, m, b) in enumerate(((200, .080, B, 'ring'), (232, .098, 'iron_rust', 'trefoil'), (262, .072, B, 'quad'), (291, .090, 'iron_black', 'ring'), (322, .066, B, 'ring'))):
        k = key(L, m, b, 2 + i % 2, i + 3, 14).mv(0, -L * .34 + (-L * .085 if b == 'ring' else -L * .11), 0).rot('X', 3 + i * .5).rot('Z', a - 270); g += k.mv(Rr * cos(radians(a)), Rr * sin(radians(a)), .006 + i * .0013)
    g += plate([circ(.015, 20, (0, .020)), circ(.0025, 8, (0, .0305))], .0014, B, .0003).mv(z=.0035); g += letters('B', .014).mv(0, .012, .0050); g.mv(0, .03, -g.v[:, 2].min())


if __name__ == '__main__': main(C)
