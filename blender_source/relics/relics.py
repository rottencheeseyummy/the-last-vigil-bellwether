"""Builds every relic.  blender -b --factory-startup --python relics.py -- <name|all> ..."""
import sys, os, math, random, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from relic_lib import *
OUT = os.environ.get("RELIC_OUT") or os.path.normpath(HERE + "/../../assets/models/relics"); PATHS = (HERE, OUT)
plane = lambda M: (lambda x, y, h=0: tuple((M @ np.array([x, y, h, 1.0]))[:3]))          # x right, y up, h outwards
def frontM(o=(0, 0, 0)): M = np.eye(4); M[:3, 0] = (1, 0, 0); M[:3, 1] = (0, 0, 1); M[:3, 2] = (0, -1, 0); M[:3, 3] = o; return M
def beads(g, r, z, rb, n, mat, seg=6, rings=4): 
    for i in range(n): sphere(g, rb, mat, seg, rings, trans(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z))
def sprig(x, y, h, side=1, lean=0):
    """weeping-willow sprig: stem and hanging leaves (mourning motif)"""
    S = []; stem = catmull([(x, y), (x + side * .10 * h, y + .55 * h), (x + side * .34 * h + lean, y + .92 * h), (x + side * .62 * h + lean, y + .86 * h)], 4); S.append(stem.tolist())
    for k in (5, 7, 9, 11):
        p = stem[min(k, len(stem) - 1)]; l = h * (.62 - .035 * k + .05 * (k % 4)); S.append(catmull([p, (p[0] + side * .05 * h, p[1] - .25 * l), (p[0] + side * .03 * h, p[1] - l)], 2).tolist())
    return S
def tear(cx, cy, s, n=12): return [(cx + s * .55 * math.sin(t) * math.sin(t / 2) ** 1.0, cy + s * math.cos(t)) for t in np.linspace(0, TAU, n, endpoint=False)]
def handle_wood(g, z0, z1, r, mat='wood_oak', seg=32):
    """turned palm swell with beads"""
    H = z1 - z0; f = lambda t: z1 - H * t
    p = [(0, f(0), 'c')] if False else []
    p += [(r * .62, f(0)), (r * .80, f(.03)), (r * .84, f(.06)), (r * .70, f(.095)), (r * .66, f(.12), 'c'), (r * .78, f(.125)), (r * .92, f(.24)), (r * 1.0, f(.42)), (r * .99, f(.56)), (r * .86, f(.74)), (r * .70, f(.86)), (r * .66, f(.90), 'c'), (r * .80, f(.905)), (r * .86, f(.94)), (r * .80, f(.985)), (r * .74, f(1.0))]
    lathe(g, smooth_profile(p, 4), mat, seg)

# =============================================================== 1 bell
def relic_bell():
    reset(); g = Geo(); handle_wood(g, -.044, .047, .0150, seg=24)
    # finial and ferrule
    lathe(g, smooth_profile([(0, .0640), (.0035, .0632), (.0062, .0595), (.0055, .0560), (.0040, .0542, 'c'), (.0088, .0534), (.0100, .0512), (.0092, .0490), (.0099, .0470, 'c'), (.0094, .0455)], 4), 'brass_aged', 24)
    lathe(g, smooth_profile([(.0108, -.0428), (.0122, -.0438, 'c'), (.0122, -.0462, 'c'), (.0098, -.0470), (.0080, -.0500), (.0084, -.0525), (.0128, -.0540, 'c'), (.0140, -.0552), (.0128, -.0566, 'c'), (.0118, -.0572)], 4), 'brass_aged', 36)
    # bell body
    pr = smooth_profile([(.0118, -.0570), (.0190, -.0588), (.0243, -.0632), (.0266, -.0690), (.0272, -.0720, 'c'), (.0281, -.0724), (.0286, -.0734), (.0281, -.0744), (.0274, -.0748, 'c'), (.0280, -.0800), (.0288, -.0850, 'c'), (.0297, -.0854), (.0301, -.0864), (.0297, -.0874), (.0291, -.0878, 'c'), (.0284, -.0880, 'c'),
                         (.0287, -.0930), (.0298, -.1010), (.0302, -.1030, 'c'), (.0310, -.1032, 'c'), (.0318, -.1038), (.0322, -.1050), (.0318, -.1062), (.0315, -.1068, 'c'), (.0338, -.1150), (.0376, -.1250), (.0416, -.1330, 'c'), (.0426, -.1334), (.0432, -.1346), (.0430, -.1358, 'c'), (.0452, -.1405), (.0470, -.1435), (.0474, -.1452), (.0466, -.1466), (.0450, -.1470, 'c')], 3)
    mats = ['engraving_dark' if (-.1031 < (pr[i][1] + pr[i + 1][1]) / 2 < -.0879) else 'brass_aged' for i in range(len(pr) - 1)]
    lathe(g, pr, 'brass_aged', 50, mats=mats)
    lathe(g, smooth_profile([(.0450, -.1470), (.0432, -.1440), (.0385, -.1330), (.0335, -.1230), (.0290, -.1100), (.0262, -.0950), (.0245, -.0760), (.0200, -.0660), (.0100, -.0625), (0, -.0620)], 2), 'brass_aged', 36)
    S = Surf(pr, .0291); y0 = S.yz(-.1003); rref = .0291
    st, W = text('I CALL THE WATCH . 1911 . ', .0093, 0, 0, .22); k = TAU * rref / (W + .0035)
    st = [('closed', [(x * k, y0 - y) for x, y in p[1]]) if isinstance(p, tuple) else [(x * k, y0 - y) for x, y in p] for p in st]
    strokes(g, st, S, 'brass_aged', w=.00115, h=.00055, taper=False)
    n = 9; S2 = Surf(pr, .0350)                                        # willow frieze on the flare
    for i in range(n):
        x = TAU * .035 * i / n; ya, yb = S2.yz(-.1305), S2.yz(-.1085); q = sprig(0, 0, .0205, 1) + sprig(0, 0, .0205, -1); strokes(g, [[(x + a * 1.0, ya + (yb - ya) * b / .0205) for a, b in p] for p in q], S2, 'brass_aged', w=.00085, h=.0005)
        fillpoly(g, tear(x + TAU * .035 / n / 2, S2.yz(-.1255), .0030), S2, 'brass_aged', .0006)
    S3 = Surf(pr, .0278)
    for i in range(24): fillpoly(g, tear(TAU * .0278 * i / 24, S3.yz(-.0800), .0032, 8)[::-1], S3, 'brass_aged', .0005)
    body = make('relic_bell', g); c = Geo(); pv = (0, 0, -.0660)
    torus(c, .0042, .0011, 'iron_black', 16, 6, trans(0, 0, -.0660) @ rotm((1, 0, 0), 90)); lathe(c, smooth_profile([(.0018, -.0695), (.0024, -.0720), (.0019, -.0760), (.0022, -.1050), (.0030, -.1140), (.0062, -.1200), (.0086, -.1262), (.0074, -.1318), (.0040, -.1350), (.0026, -.1375), (.0030, -.1395), (0, -.1405)], 4), 'iron_black', 20)
    cl = make('clapper', c, pv, body); paint([body, cl], seed=3); return 'relic_bell', body

# =============================================================== 2 censer
def relic_censer():
    reset(); g = Geo(); rnd = random.Random(4); B = 'brass_aged'
    # carrying ring (oval), origin = middle of its top bar
    path = [(.0315 * math.cos(t) * (1 + .10 * abs(math.sin(t))), 0, -.0205 + .0205 * math.sin(t)) for t in np.linspace(0, TAU, 40, endpoint=False)]; tube(g, path, .0029, B, 8, True, scale=[1 + .22 * max(0, math.sin(t)) ** 3 for t in np.linspace(0, TAU, 40, endpoint=False)], up=(0, 1, 0))
    for s in (-1, 1): sphere(g, .0042, B, 14, 8, trans(s * .0317, 0, -.0205), .8)
    link(g, .0150, .0085, .00125, B, trans(0, 0, -.0455) @ rotm((0, 0, 1), 90), 7, 8)
    cap = smooth_profile([(0, -.0500), (.0030, -.0502), (.0040, -.0520), (.0030, -.0540, 'c'), (.0060, -.0546), (.0130, -.0565), (.0180, -.0598), (.0196, -.0625), (.0200, -.0640, 'c'), (.0190, -.0652, 'c'), (.0150, -.0635), (.0060, -.0600), (0, -.0595)], 4); lathe(g, cap, B, 36)
    SC = Surf(cap, .015)
    for i in range(12): strokes(g, [[(TAU * .015 * i / 12, SC.yz(-.0560)), (TAU * .015 * (i + .5) / 12, SC.yz(-.0608)), (TAU * .015 * (i + 1) / 12, SC.yz(-.0560))]], SC, B, .0008, .0004, taper=False)
    R0 = .0455; zr = -.1840; T3 = [math.radians(-90 + 60 + 120 * i) for i in range(3)]
    # bowl
    bowl = smooth_profile([(.0470, zr, 'c'), (.0482, zr - .0010), (.0486, zr - .0026), (.0478, zr - .0042), (.0466, zr - .0048, 'c'), (.0468, zr - .0120), (.0462, zr - .0210, 'c'), (.0472, zr - .0216), (.0474, zr - .0228), (.0464, zr - .0238, 'c'), (.0440, zr - .0300), (.0370, zr - .0400), (.0250, zr - .0480), (.0140, zr - .0515), (.0100, zr - .0530, 'c'), (.0110, zr - .0545), (.0104, zr - .0565), (.0075, zr - .0580), (.0070, zr - .0600), (.0110, zr - .0640), (.0190, zr - .0680), (.0236, zr - .0700, 'c'), (.0240, zr - .0725, 'c'), (.0225, zr - .0735, 'c'), (.0120, zr - .0715), (0, zr - .0700)], 3)
    SB = Surf(bowl, .0466); yA, yB = SB.yz(zr - .0052), SB.yz(zr - .0206)
    i0 = next(i for i, p in enumerate(bowl) if p[1] <= zr - .0048 + 1e-6); i1 = next(i for i, p in enumerate(bowl) if p[1] <= zr - .0210 + 1e-6)
    lathe(g, bowl[:i0 + 1], B, 45); lathe(g, bowl[i1:], B, 36)
    n = 15; w = TAU * .0466 / n; holes_g = Geo()
    for i in range(n):                                               # pierced gallery: round-headed arches and quatrefoil dots
        x0 = w * i; cx = x0 + w / 2; yt, yb = yA + .0022, yB - .0020; a = .0058
        arch = [(cx - a, yb), (cx - a, yt + a * .9)] + [(cx - a * math.cos(t), yt + a * .9 - a * .9 * math.sin(t)) for t in np.linspace(0, math.pi, 9)[1:-1]] + [(cx + a, yt + a * .9), (cx + a, yb)]
        pierced(g, SB, x0, x0 + w, SB.yz(zr - .0048), SB.yz(zr - .0210), [arch], B, .0016, res=.0058)
        strokes(g, [[(cx - a - .0011, yb + .0004), (cx - a - .0011, yt + a * .9)] + [(cx - (a + .0011) * math.cos(t), yt + a * .9 - (a + .0011) * .9 * math.sin(t)) for t in np.linspace(0, math.pi, 9)[1:-1]] + [(cx + a + .0011, yt + a * .9), (cx + a + .0011, yb + .0004)]], SB, B, .0009, .0005, taper=False)
    lathe(g, [(.0236, zr - .0465), (.0330, zr - .0400), (.0415, zr - .0300), (.0448, zr - .0205), (.0452, zr - .0050), (.0450, zr - .0002), (.0470, zr)], 'engraving_dark', 30)
    lathe(g, [(0, zr - .0475), (.0236, zr - .0465)], 'engraving_dark', 30)
    for i in range(18):                                              # gadroons below the gallery
        x = TAU * .0466 * i / 18; P = []; ys = np.linspace(SB.yz(zr - .0262), SB.yz(zr - .0490), 9); strokes(g, [[(x, y) for y in ys]], SB, B, w=lambda t: .0078 * (1 - .62 * t) * min(1, .25 + 5 * t) * min(1, .2 + 4 * (1 - t)), h=.0017, lift=.0002)
    # domed lid with pierced teardrops
    lid = smooth_profile([(0, -.1235), (.0024, -.1240), (.0040, -.1262), (.0030, -.1290), (.0022, -.1302, 'c'), (.0060, -.1312), (.0070, -.1326), (.0058, -.1342), (.0050, -.1350, 'c'), (.0130, -.1372), (.0240, -.1432), (.0330, -.1520), (.0400, -.1640), (.0432, -.1740), (.0440, -.1790, 'c'), (.0462, -.1798), (.0474, -.1812), (.0474, zr + .0006, 'c')], 4); SL = Surf(lid, .0400)
    j0 = next(i for i, p in enumerate(lid) if p[1] <= -.1395); j1 = next(i for i, p in enumerate(lid) if p[1] <= -.1770)
    lathe(g, lid[:j0 + 1], B, 36); lathe(g, lid[j1:], B, 48); y0, y1 = SL.L[j0], SL.L[j1]; m = 11; w = TAU * .04 / m
    for i in range(m):
        cx = w * (i + .5); ym = y0 + (y1 - y0) * .64; up = tear(cx, ym, -.0100, 14); up = [(cx + (x - cx) * 1.25, y) for x, y in up]
        pierced(g, SL, cx - w * .36, cx + w * .64, y0, y1, [up, [(cx + w * .5 + .0019 * math.cos(t), y0 + (y1 - y0) * .42 + .0024 * math.sin(t)) for t in np.linspace(0, TAU, 9)[:-1]]], B, .0014, res=.0056)
        o = [(cx + (x - cx) * 1.28, ym + (y - ym) * 1.18) for x, y in up]; strokes(g, [('closed', o)], SL, B, .0009, .00055, taper=False)
    lathe(g, [(.0462, zr + .0006), (.0424, -.1790), (.0300, -.1520), (.0150, -.1400), (0, -.1372)], 'engraving_dark', 40)
    # rim lugs and real chains
    for t in T3:
        d = np.array([math.cos(t), math.sin(t), 0]); M = np.eye(4); M[:3, 0] = d; M[:3, 1] = (-d[1], d[0], 0); M[:3, 3] = d * .0500 + np.array([0, 0, zr - .0030]); torus(g, .0036, .0012, B, 14, 6, M @ rotm((1, 0, 0), 90)); sphere(g, .0030, B, 10, 6, trans(*(d * .0478 + np.array([0, 0, zr - .0030]))))
        A = d * .0172 + np.array([0, 0, -.0655]); torus(g, .0024, .0008, B, 12, 5, trans(*A) @ rotm((0, 0, 1), math.degrees(t)) @ rotm((1, 0, 0), 90)); chain(g, A + (0, 0, -.0014), d * .0508 + np.array([0, 0, zr + .0004]), .0112, .0064, .00092, B, phase=rnd.randint(0, 1), seg=4, rs=4)
    body = make('relic_censer', g); e = Geo()                         # ember bed: lumpy coals
    for i in range(13):
        r = .0 if i == 0 else (.013 if i < 6 else .025); a = i * 1.26 + (0 if i < 6 else .4); s = rnd.uniform(.0065, .0095); M = trans(r * math.cos(a), r * math.sin(a), zr - .0165 - rnd.uniform(0, .004)) @ rotm((rnd.random(), rnd.random(), rnd.random()), rnd.uniform(0, 360)) @ scalem(s, s * .8, s * .7); b0 = len(e.F); sphere(e, 1, 'flame', 9, 6, M)
        for f in range(b0, len(e.F)): e.U[f] = [(.5 + .45 * math.cos(q[0]) * rnd.uniform(.4, 1), .1 + .35 * (q[1] % 1)) for q in e.U[f]]
    em = make('ember', e, (0, 0, zr - .0180), body); empty('mk_smoke', (0, 0, -.1330), body); paint([body], seed=5, dirt=1.15); return 'relic_censer', body

# =============================================================== 3 seal
def relic_seal():
    reset(); g = Geo(); B = 'brass_aged'; handle_wood(g, -.040, .046, .0158, 'wood_oak', 36)
    lathe(g, smooth_profile([(0, .0560), (.0060, .0552), (.0100, .0525), (.0112, .0495), (.0104, .0468, 'c'), (.0116, .0462), (.0118, .0450), (.0105, .0440)], 5), B, 36)
    top = smooth_profile([(.0116, -.0385), (.0134, -.0392, 'c'), (.0134, -.0418, 'c'), (.0108, -.0428), (.0098, -.0450), (.0112, -.0478), (.0170, -.0498), (.0210, -.0504, 'c'), (.0222, -.0499), (.0232, -.0506, 'c'), (.0238, -.0516, 'c'), (.0400, -.0516, 'c'), (.0408, -.0506), (.0420, -.0502), (.0436, -.0506), (.0444, -.0516, 'c'), (.0462, -.0520), (.0474, -.0534), (.0470, -.0552), (.0456, -.0566), (.0446, -.0590, 'c'), (.0434, -.0596, 'c')], 4)
    mats = ['engraving_dark' if .0237 < (top[i][0] + top[i + 1][0]) / 2 < .0401 and top[i][1] < -.0512 and top[i + 1][1] < -.0512 else B for i in range(len(top) - 1)]; lathe(g, top, B, 72, mats=mats)
    face = [(.0434, -.0596), (.0420, -.0596), (.0414, -.0586), (0, -.0586)]; lathe(g, face, B, 72)
    # inscription ring on the back of the plate (reads from above)
    rr = .0320; mp = lambda x, y, h=0: ((rr - .0055 + y) * math.cos(-x / rr + math.pi / 2), (rr - .0055 + y) * math.sin(-x / rr + math.pi / 2), -.0516 + h)
    st, W = text('SEAL THE DOOR . KEEP THE NAME . ', .0098, 0, 0, .24); k = TAU * rr / (W + .003); strokes(g, [('closed', [(x * k, y + .0008) for x, y in p[1]]) if isinstance(p, tuple) else [(x * k, y + .0008) for x, y in p] for p in st], mp, B, .0013, .0006, taper=False)
    # sigil cut into the face (mirrored, as on a real die): dark cut with raised burr
    fm = lambda x, y, h=0: (x, y, -.0586 - h)
    for p, wf in sigil(.072): strokes(g, [p], fm, 'engraving_dark', .0021 * wf + .0002, 0, lift=.00012, flat=True, taper=False)
    for p, wf in sigil(.072): strokes(g, [p], lambda x, y, h=0: (x, y, -.0586 - max(h, -.0004)), B, .0021 * wf + .0011, .0001, lift=-.00005, taper=False)
    # fixing screws, brass clips and the stick of black ritual wax lying across the plate
    for a in (35, 145, 215, 325): x, y = .0222 * math.cos(math.radians(a)), .0222 * math.sin(math.radians(a)); sphere(g, .0019, B, 10, 5, trans(x, y, -.0504), .6)
    ob = make('relic_seal', g); w = Geo(); zc = -.0445; yw = -.0285; rnd = random.Random(2)
    path = [(x, yw + .0005 * math.sin(x * 190), zc) for x in np.linspace(-.043, .041, 15)]; pr = [(.0060 * c * (1.0), .0060 * s) for c, s in ((1, .72), (.72, 1), (-.72, 1), (-1, .72), (-1, -.72), (-.72, -1), (.72, -1), (1, -.72))]; sweep(w, path, pr, 'wax', scale=[.80, .97] + [1 + rnd.uniform(-.03, .03) for _ in range(11)] + [.92, .55], up=(0, 0, 1))
    for i in range(4): sphere(w, .0042, 'wax', 10, 7, trans(.0405 + rnd.uniform(-.004, .002), yw + rnd.uniform(-.003, .003), zc + rnd.uniform(-.004, .003)) @ scalem(1.2, 1, 1))
    wx = make('ritual_wax', w, (0, yw, zc), ob, angle=60); c = Geo()
    for x in (-.021, .021):
        q = [(x, yw + sy * .0077, zc + sz) for sy, sz in ((-1, -.0068), (-1.02, 0), (-1.05, .0045), (-.80, .0072))]; tube(c, catmull(q, 4), .0011, B, 6, ry=.0028, up=(0, 1, 0)); q = [(x, yw + sy * .0077, zc + sz) for sy, sz in ((1, -.0068), (1.02, 0), (1.05, .0045), (.80, .0072))]; tube(c, catmull(q, 4), .0011, B, 6, ry=.0028, up=(0, -1, 0)); box(c, (x, yw, zc - .0066), (.0056, .0166, .0014), B, .0004)
    cp = make('wax_clips', c, (0, 0, 0), ob); paint([ob, wx, cp], seed=6); return 'relic_seal', ob

def seal_wax_print():
    reset(); rnd = random.Random(12); g = Geo(); from mathutils import noise; seg, R = 96, .047
    def rim(t): return .0605 + .0045 * noise.noise(Vector((math.cos(t) * 1.4, math.sin(t) * 1.4, 3.1))) * 2 + .0022 * noise.noise(Vector((math.cos(t) * 5, math.sin(t) * 5, 1.1))) * 2 + sum(a * math.exp(-((math.remainder(t - c, TAU)) / s) ** 2) for a, c, s in ((.0085, -1.45, .10), (.0060, -1.95, .085), (.0038, -.95, .08)))
    rows = [(0, .0040), (.45, .0040), (.80, .0040), (.965, .0040), (1.0, .0046), (1.02, .0092)]; V = []
    for k, h in rows:
        for i in range(seg): t = TAU * i / seg; r = R * k; V.append((r * math.cos(t), r * math.sin(t), h + .0004 * noise.noise(Vector((r * 90 * math.cos(t), r * 90 * math.sin(t), 0)))))
    for k, h in ((.12, .0112), (.32, .0122), (.55, .0112), (.78, .0078), (.93, .0036), (1.0, 0)):
        for i in range(seg):
            t = TAU * i / seg; R1 = rim(t); r = R * 1.02 + (R1 - R * 1.02) * k; n = noise.noise(Vector((math.cos(t) * 3, math.sin(t) * 3, 7))); V.append((r * math.cos(t), r * math.sin(t), h * (1 + .35 * n) * (1 if k < 1 else 0)))
    nr = len(rows) + 6; F = [f for f in grid_faces(seg, nr, True)][seg:]; F += [tuple(range(seg, 2 * seg))]                                     # flat centre cap
    M = frontM(); mp = plane(M); V3 = [mp(*v) for v in V]; F = [f for f in F]
    p = np.array([V3[i] for i in F[0]]); nn = np.cross(p[1] - p[0], p[2] - p[0]); F = F if nn[1] < 0 else [f[::-1] for f in F]; cen = F[-1]; q = np.array([V3[i] for i in cen[:3]]); nn = np.cross(q[1] - q[0], q[2] - q[1]); F[-1] = cen if nn[1] < 0 else cen[::-1]
    g.add(V3, F, 'wax'); jit = lambda x, y, h=0: mp(x, y, .0040 + h * (1 + .35 * noise.noise(Vector((x * 120, y * 120, 5)))) + .0004 * noise.noise(Vector((x * 90, y * 90, 0))))
    for p, wf in sigil(.072): strokes(g, [p], jit, 'wax', .0021 * wf + .0011, .0017, lift=-.0003, taper=False)
    for x, y, s in ((.066, .031, .0032), (-.0668, -.020, .0024), (-.058, .047, .0018)): sphere(g, s, 'wax', 12, 8, M @ trans(x, y, 0) @ scalem(1.2, 1, .7))
    ob = make('seal_wax_print', g, angle=75); paint([ob], seed=8, dirt=.8); return 'seal_wax_print', ob

# =============================================================== 4 lantern
def relic_lantern():
    reset(); g = Geo(); B, I = 'brass_aged', 'iron_black'; N = 7; off = -90 + 180 / N; H = rotm((0, 0, 1), off - 0)
    ap = lambda a: a / math.cos(math.pi / N)                         # apothem -> circumradius
    def hept(prof, mat): lathe(g, [(ap(r), z) for r, z in prof], mat, N, H)
    # bail with a turned wooden roller grip; origin = grip centre
    Rx = rotm((0, 1, 0), 90); lathe(g, smooth_profile([(.0026, .0440), (.0092, .0435, 'c'), (.0108, .0410), (.0112, .0370), (.0094, .0345), (.0106, .0310), (.0128, .0150), (.0132, 0), (.0128, -.0150), (.0106, -.0310), (.0094, -.0345), (.0112, -.0370), (.0108, -.0410), (.0092, -.0435, 'c'), (.0026, -.0440)], 4), 'wood_oak', 28, Rx)
    bail = catmull([(-.044, 0, 0), (-.050, 0, -.0005), (-.0585, 0, -.010), (-.0615, 0, -.034), (-.0610, 0, -.070), (-.0585, 0, -.098), (-.0560, 0, -.1085)], 6)
    for s in (1, -1): tube(g, [(x * s, y, z) for x, y, z in bail], .0023, I, 10, scale=[1.25] * 4 + [1] * (len(bail) - 4)); lathe(g, [(0, .0043), (.0040, .0040), (.0052, .0025), (.0052, -.0025), (.0040, -.0040), (0, -.0043)], B, 18, trans(s * .0560, 0, -.1105) @ Rx); box(g, (s * .0520, 0, -.1105), (.0065, .0085, .0110), B, .0012)
    # finial, chimney, stepped heptagonal roof
    lathe(g, smooth_profile([(0, -.0500), (.0030, -.0505), (.0052, -.0535), (.0044, -.0566), (.0028, -.0580, 'c'), (.0070, -.0588), (.0078, -.0600), (.0066, -.0612, 'c'), (.0060, -.0640), (.0100, -.0668), (.0140, -.0680, 'c')], 4), B, 32)
    hept([(.0125, -.0676), (.0165, -.0690), (.0165, -.0712), (.0135, -.0722)], B)
    ch = lambda i: plane(H @ rotm((0, 0, 1), 360 / N * (i + .5)) @ trans(.0140, 0, 0) @ np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    side = lambda a: a * math.tan(math.pi / N)
    for i in range(N): s = side(.0140); pierced(g, ch(i), -s, s, -.0850, -.0715, [[(x, z) for x, z in ((-.0030, -.0820), (.0030, -.0820), (.0030, -.0765), (0, -.0738), (-.0030, -.0765))]], B, .0012, res=.0055)
    hept([(.0130, -.0838), (.0160, -.0842), (.0172, -.0852), (.0172, -.0868), (.0205, -.0885), (.0290, -.0930), (.0385, -.0990), (.0470, -.1050), (.0535, -.1085), (.0545, -.1100), (.0545, -.1125), (.0520, -.1138), (.0500, -.1140)], B)
    roof = lambda i: rotm((0, 0, 1), off + 360 / N * i)
    for i in range(N):                                               # ridge ribs and engraved drops on the roof faces
        M = roof(i); pts = [np.array([ap(r) + .0004, 0, z]) for r, z in ((.0172, -.0868), (.0205, -.0885), (.0290, -.0930), (.0385, -.0990), (.0470, -.1050), (.0535, -.1085))]; tube(g, [(M[:3, :3] @ p) for p in pts], .0015, B, 6); p = M[:3, :3] @ np.array([ap(.0548), 0, -.1108]); sphere(g, .0034, B, 12, 8, trans(*p))
        a = math.radians(off + 360 / N * (i + .5)); n = np.array([math.cos(a), math.sin(a), 0]); r0, z0, r1, z1 = .0290, -.0930, .0470, -.1050; d = unit(n * (r1 - r0) + np.array([0, 0, z1 - z0])); t = np.array([-n[1], n[0], 0]); nn = np.cross(t, d); nn = nn if nn[2] > 0 else -nn; o = n * r0 + np.array([0, 0, z0]); mp = lambda x, y, h=0: tuple(o + t * x + d * y + nn * h)
        fillpoly(g, [(x, y) for x, y in tear(0, .0125, -.0068, 14)], mp, 'engraving_dark', .0003, .0001); strokes(g, [('closed', tear(0, .0125, -.0088, 16))], mp, B, .0010, .0006, taper=False); strokes(g, [[(-.0135, .0205), (-.0065, .0185), (0, .0215), (.0065, .0185), (.0135, .0205)]], mp, B, .0009, .0005)
    # inner soffit
    hept([(.0500, -.1140), (.0440, -.1150), (.0150, -.1100), (.0130, -.0850)], 'engraving_dark')
    # seven tall narrow panels: engraved frame, arched opening, glass
    zt, zb, A = -.1140, -.2560, .0470; s = side(A); arch_h = .1180
    PM = lambda i, a: H @ rotm((0, 0, 1), 360 / N * (i + .5)) @ trans(a, 0, 0) @ np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])
    gl = Geo(); num = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII']
    for i in range(N):
        mp = plane(PM(i, A)); hw = s - .0052; z0 = zb + .0165; z1 = zt - .0175; op = [(-hw, z0), (hw, z0), (hw, z1)] + [(hw * math.cos(t), z1 + hw * .85 * math.sin(t)) for t in np.linspace(0, math.pi, 11)[1:-1]] + [(-hw, z1)]
        pierced(g, mp, -s, s, zb, zt, [op], B, .0028, res=.0085); o2 = [(x * 1.075, (z - z0) * 1.012 + z0 - .0012) for x, z in op[2:]]; strokes(g, [[(op[0][0] * 1.075, z0 - .0012), (op[1][0] * 1.075, z0 - .0012)] + o2 + [(op[0][0] * 1.075, z0 - .0012)]], mp, B, .0011, .0007, taper=False)
        st, _ = text(num[i], .0068, 0, zb + .0042, .22, serif=.16); strokes(g, st, mp, 'engraving_dark', .0010, 0, .00012, flat=True, taper=False)      # the seven nights
        G = plane(PM(i, A - .0016)); V = [G(x, z, h) for h in (0, -.0010) for x, z in ((-hw - .002, z0 - .002), (hw + .002, z0 - .002), (hw + .002, z1 + hw), (-hw - .002, z1 + hw))]; gl.add(V, [(0, 1, 2, 3), (7, 6, 5, 4)], 'glass_clear')
        c = roof(i)[:3, :3] @ np.array([ap(A) - .0008, 0, 0]); M = trans(c[0], c[1], 0)                                                             # corner colonnettes
        lathe(g, smooth_profile([(.0034, zt), (.0044, zt - .0025), (.0034, zt - .0050, 'c'), (.0026, zt - .0070), (.0026, (zt + zb) / 2 + .006), (.0036, (zt + zb) / 2), (.0026, (zt + zb) / 2 - .006), (.0026, zb + .0070), (.0036, zb + .0050, 'c'), (.0044, zb + .0025), (.0034, zb)], 3), B, 10, M)
    hept([(.0455, zb + .0006), (.0495, zb + .0005), (.0540, zb - .0010), (.0555, zb - .0030), (.0545, zb - .0050), (.0520, zb - .0060), (.0520, zb - .0140), (.0565, zb - .0170), (.0590, zb - .0195), (.0590, zb - .0225), (.0560, zb - .0235), (0, zb - .0225)], B); hept([(0, zb + .0010), (.0470, zb + .0010)], 'engraving_dark')
    for i in range(N): p = roof(i)[:3, :3] @ np.array([ap(.0540), 0, zb - .0260]); sphere(g, .0050, B, 12, 8, trans(*p))
    for i in range(N):
        mp = plane(PM(i, .0520)); strokes(g, [[(x, zb - .0100 + .0022 * math.sin(x * 640)) for x in np.linspace(-.021, .021, 26)]], mp, B, .0011, .0006)
    # candle in a cup
    lathe(g, smooth_profile([(.0100, zb + .0170, 'c'), (.0128, zb + .0168), (.0130, zb + .0150), (.0118, zb + .0130), (.0060, zb + .0090), (.0052, zb + .0050), (.0130, zb + .0022), (.0190, zb + .0010)], 3), B, 24); rnd = random.Random(3)
    lathe(g, [(0, zb + .0440), (.0045, zb + .0442), (.0078, zb + .0462), (.0093, zb + .0452), (.0097, zb + .0420), (.0096, zb + .0300), (.0100, zb + .0150)], 'wax', 22, rfun=lambda t, z: 1 + .035 * math.sin(3 * t + z * 90) + .03 * math.sin(7 * t)); tube(g, catmull([(0, 0, zb + .0435), (.0004, 0, zb + .0480), (.0014, .0003, zb + .0515)], 4), .0008, 'engraving_dark', 6)
    body = make('relic_lantern', g); gls = make('glass', gl, (0, 0, 0), body); f = Geo(); fz = zb + .0475
    pr = [(0, 0), (.0034, .0010), (.0056, .0050), (.0060, .0095), (.0048, .0160), (.0030, .0225), (.0014, .0285), (0, .0330)][::-1]; lathe(f, [(r, z + fz) for r, z in pr], 'flame', 16, rfun=lambda t, z: 1 + .06 * math.sin(2 * t + z * 200)); f.U = [[(.5 + .5 * math.cos(q[0] * 2 / .006), max(0, 1 - q[1] * 2 / .034)) for q in u] for u in f.U]; f.U = [[(a * 1, b * 1) for a, b in u] for u in f.U]
    fl = make('flame', f, (0, 0, fz), body); empty('mk_light', (0, 0, fz + .014), body); paint([body], seed=9); return 'relic_lantern', body

# =============================================================== 5 ledger
def scribble(rnd, x0, x1, y, h):
    """cursive-looking handwriting polyline"""
    out = []; x = x0
    while x < x1 - .004:
        L = min(rnd.uniform(.010, .024), x1 - x); n = int(L / .0011); p = [(x, y)]; ph = rnd.uniform(0, 6)
        for i in range(1, n): a = h * (1.25 if i in (1, 2) else rnd.choice((.45, .5, .55, .5, .95 if rnd.random() < .5 else .5))); p.append((x + i * .0011 + (.0004 if i % 2 else 0), y + (a if i % 2 else (-.45 * h if rnd.random() < .10 else 0))))
        out.append(p); x += L + .0035
    return out
def page(g, mp, x0, x1, H, seed, struck=None, blank_from=99, flip=1):
    rnd = random.Random(seed); n = 17; top = H / 2 - .026; bot = -H / 2 + .014; st = [];
    for i in range(n + 1): y = top - (top - bot) * i / n; st.append([(x, y) for x in np.linspace(x0, x1, 12)])
    strokes(g, st, mp, 'book_cloth', .00035, 0, .00010, flat=True, taper=False); xs = [x0 + (x1 - x0) * f for f in (.14, .68)]; strokes(g, [[(x, y) for y in np.linspace(top + .004, bot, 12)] for x in xs], mp, 'iron_rust', .00045, 0, .00012, flat=True, taper=False); strokes(g, [[(x, top + .0035) for x in np.linspace(x0, x1, 12)]], mp, 'iron_rust', .0007, 0, .00012, flat=True, taper=False)
    ink = scribble(rnd, x0 + .04, x1 - .035, top + .0085, .0052)
    for i in range(n):
        if i >= blank_from: break
        y = top - (top - bot) * (i + .72) / n; ink += scribble(rnd, x0 + .002, xs[0] - .002, y, .0028); ink += scribble(rnd, xs[0] + .003, xs[1] - rnd.uniform(.004, .030), y, .0032); ink += scribble(rnd, xs[1] + .003, x1 - rnd.uniform(.001, .008), y, .0028)
    strokes(g, ink, mp, 'engraving_dark', .00042, 0, .00016, flat=True, taper=False)
    if struck is not None:
        y = top - (top - bot) * (struck + .72) / n + .0013
        for k in range(4): strokes(g, [[(x, y + .0007 * (k - 1.5) + .0005 * math.sin(x * 260 + k * 2)) for x in np.linspace(xs[0] + .001, xs[1] - .010 + .002 * k, 14)]], mp, 'engraving_dark', .0011, 0, .0002 + .00003 * k, flat=True)
def relic_ledger():
    """model space: spine on Z at x=0, back cover outer face y=0, front cover outer face y=-T, pages run to +X"""
    reset(); W, H, T, ct = .188, .262, .046, .0034; L, B, P = 'leather_old', 'brass_aged', 'paper_old'; hx = (0, -T / 2, 0); rnd = random.Random(5)
    def board(front):
        g = Geo(); y0 = -T if front else -ct; n = -1 if front else 1; yo = -T if front else 0; box(g, (W / 2 + .0008, y0 + ct / 2, 0), (W + .0044, ct, H), L, .0010); M = np.eye(4); M[:3, 0] = (-n, 0, 0) if not front else (1, 0, 0); M[:3, 1] = (0, 0, 1); M[:3, 2] = (0, n, 0); M[:3, 3] = (W / 2 + .003, yo, 0)
        if not front: M[:3, 0] = (-1, 0, 0)
        mp = plane(M); a, b = W / 2, H / 2
        for k, w in ((.0085, .0014), (.0125, .0007), (.0290, .0009)): strokes(g, [('closed', [(-a + k, -b + k), (a - k, -b + k), (a - k, b - k), (-a + k, b - k)])], mp, L if w > .001 else 'gold_leaf', w, .0007 if w > .001 else 0, .00012, flat=w <= .001, taper=False)
        for sx in (-1, 1):                                            # brass corners with bosses
            for sy in (-1, 1):
                c = [(sx * a, sy * b), (sx * (a - .040), sy * b), (sx * (a - .034), sy * (b - .010)), (sx * (a - .021), sy * (b - .014)), (sx * (a - .014), sy * (b - .021)), (sx * (a - .010), sy * (b - .034)), (sx * a, sy * (b - .040))]; c = [(x + sx * .0012, y + sy * .0012) if i in (0,) else (x + (sx * .0012 if abs(abs(x) - a) < 1e-6 else 0), y + (sy * .0012 if abs(abs(y) - b) < 1e-6 else 0)) for i, (x, y) in enumerate(c)]
                m = len(c); V = [mp(*p, 0) for p in c] + [mp(*(np.array(p) * .996 + np.array([sx * (a - .014), sy * (b - .014)]) * .004), .0011) for p in c]; F = [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]
                cen = len(V); V.append(mp(sx * (a - .013), sy * (b - .013), .0011)); F += [(m + i, m + (i + 1) % m, cen) for i in range(m)]; q = np.array([V[i] for i in F[-1]]); nn = np.cross(q[1] - q[0], q[2] - q[0]); up = np.array(mp(0, 0, 1)) - np.array(mp(0, 0, 0)); F = F if np.dot(nn, up) > 0 else [f[::-1] for f in F]; g.add(V, F, B)
                for x, z in ((a + .0006, None), (None, b + .0006)):
                    if x: box(g, M[:3, :3] @ np.array([sx * x, sy * (b - .0195), -ct / 2 + .0002]) + M[:3, 3], np.abs(M[:3, :3] @ np.array([.0014, .0400, ct + .0010])), B, .0004)
                    else: box(g, M[:3, :3] @ np.array([sx * (a - .0195), sy * z, -ct / 2 + .0002]) + M[:3, 3], np.abs(M[:3, :3] @ np.array([.0400, .0014, ct + .0010])), B, .0004)
                lathe(g, smooth_profile([(0, .0056), (.0030, .0048), (.0046, .0030), (.0056, .0018), (.0062, .0010)], 3), B, 16, M @ trans(sx * (a - .0135), sy * (b - .0135), 0)); strokes(g, [catmull([(sx * (a - .034), sy * (b - .004)), (sx * (a - .022), sy * (b - .008)), (sx * (a - .008), sy * (b - .022)), (sx * (a - .004), sy * (b - .034))], 4).tolist()], lambda x, y, h=0: mp(x, y, .0011 + h), 'engraving_dark', .0009, 0, .00012, flat=True)
        if front:
            lathe(g, smooth_profile([(0, .0014), (.0290, .0014, 'c'), (.0300, .0026), (.0316, .0028), (.0332, .0018), (.0340, 0)], 3), B, 56, M @ trans(0, .012, 0))
            for p, wf in sigil(.050): strokes(g, [p], lambda x, y, h=0: mp(x, y + .012, .0014 + h), B, .0014 * wf + .0004, .0009, taper=False)
            for tx, sz, y in (('NAMES OF THE KEPT', .0085, .0720), ('1911', .0085, -.0560)): st, _ = text(tx, sz, 0, y, .26); strokes(g, st, mp, 'gold_leaf', .0010, 0, .00013, flat=True, taper=False)
        return g, mp
    def half(front):
        """half of the text block: layered edges, concave fore-edge, slightly cockled top sheet"""
        g = Geo(); n = 13; y_in = -T / 2; y_out = -T + ct if front else -ct; w = W - .008; h = H / 2 - .005; ys = np.linspace(y_in, y_out, n); s = np.sign(y_out - y_in); V = []; nz = 10
        for k, y in enumerate(ys):
            e = .0006 * (k % 2) + rnd.uniform(0, .0005); xx = w - .0052 * (1 - ((k / (n - 1))) ** 2) - e
            V += [(.0006, y, -h + e), (xx, y, -h + e), (xx, y, h - e), (.0006, y, h - e)]
        F = []
        for k in range(n - 1):
            for i in range(4): F.append((4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i))
        if s < 0: F = [f[::-1] for f in F]
        F = [f if s < 0 else f for f in F]; g.add(V, F, P)
        return g, w - .0055, h
    # check orientation helper: outward normals for the block sides
    def orient(g, c):
        for i, f in enumerate(g.F):
            p = np.array([g.V[k] for k in f]); nn = np.cross(p[1] - p[0], p[2] - p[0])
            if np.dot(nn, p.mean(0) - c) < 0: g.F[i] = f[::-1]; g.U[i] = g.U[i][::-1]
        return g
    def sheet(sg, w, h, lift=.0008, two=False, bow=.0016):
        """page surface near the gutter plane y=-T/2 ; sg=-1: faces -Y (right page), +1: faces +Y while closed (left page)"""
        nx, nz = 13, 8; f = lambda x, z, k=0: (x, -T / 2 + sg * (lift + k + bow * math.sin(min(1, x / w) * math.pi) ** 1.0 * (.8 + .2 * math.cos(z * 23)) - (.0008 if x < .004 else 0)), z); return f, nx, nz
    back, _ = board(False); blk, w, h = half(False); orient(blk, np.array([W / 2, -T / 4, 0])); back.merge(blk); hasp = back
    # right page (static), faces -Y
    def add_page(g, sg, seed, lift, bow, struck=None, blank=99, nx=13, nz=8, both=False):
        f, _, _ = sheet(sg, w, h, lift, bow=bow); X = np.linspace(.0006, w, nx); Z = np.linspace(-h, h, nz); V = [f(x, z) for z in Z for x in X]; F = grid_faces(nx, nz); q = np.array([V[i] for i in F[0]]); nn = np.cross(q[1] - q[0], q[2] - q[0]); F = F if nn[1] * sg > 0 else [a[::-1] for a in F]; g.add(V, F, P)
        if sg < 0: mp = lambda x, y, hh=0: (x, f(max(x, .0006), y)[1] - hh, y); page(g, mp, .016, w - .010, 2 * h, seed, struck, blank)
        else: mp = lambda x, y, hh=0: (w - x, f(max(w - x, .0006), y)[1] + hh, y); page(g, mp, .010, w - .016, 2 * h, seed, struck, blank)
    add_page(back, -1, 21, 0, .0014, blank=6); base = make('relic_ledger', back)
    fr, _ = board(True); blk, _, _ = half(True); orient(blk, np.array([W / 2, -T * 3 / 4, 0])); fr.merge(blk)
    # in the closed book both page surfaces share the gutter plane; bows are kept flat to avoid intersections
    add_page(fr, 1, 33, 0, 0.0, struck=9)
    cf = make('cover_front', fr, hx, base)
    pt = Geo(); X = np.linspace(.0006, w - .0004, 15); Z = np.linspace(-h, h, 9); fy = lambda x, z: -T / 2 - .0004 - .0014 * math.sin(x / w * math.pi) * (.8 + .2 * math.cos(z * 23)); V = [(x, fy(x, z), z) for z in Z for x in X] + [(x, fy(x, z) + .00018, z) for z in Z for x in X]; F = grid_faces(15, 9); m = 15 * 9; pt.add(V, [f for f in F] + [tuple(m + i for i in f[::-1]) for f in F], P); q = np.array([V[i] for i in F[0]]); page(pt, lambda x, y, hh=0: (x, fy(x, y) - hh, y), .016, w - .010, 2 * h, 55, None, 99); page(pt, lambda x, y, hh=0: (w - x, fy(w - x, y) + .00018 + hh, y), .010, w - .016, 2 * h, 56, None, 99); pg = make('page_turn', pt, hx, base)
    # spine: rounded leather back with raised bands; pivots by half the cover angle
    sp = Geo(); pv = (T / 4, -T / 4, 0); hz = H / 2; arc = [(-.0035 - .0030 * math.sin(math.pi * t), -T * t, 0) for t in np.linspace(0, 1, 11)]; pr = [(x, y) for x, y, _ in arc] + [(x + .0022, y) for x, y, _ in arc[::-1]]; zs = [-hz, -hz + .001] + [z for c in (-.092, -.046, 0, .046, .092) for z in (c - .0045, c - .0025, c, c + .0025, c + .0045)] + [hz - .001, hz]; zs = sorted(zs); V = []; bnd = (-.092, -.046, 0, .046, .092)
    for z in zs:
        up = max(math.exp(-((z - c) / .0026) ** 2) for c in bnd) * .0022
        for i, (x, y) in enumerate(pr): V.append((x - (up if i < 11 else 0), y, z))
    k = len(pr); F = grid_faces(k, len(zs), True) + [tuple(range(k))[::-1], tuple(range((len(zs) - 1) * k, len(zs) * k))]; sp.add(V, F, L)
    F = []; smp = lambda x, y, h_=0: (-.0035 - .0030 * math.sin(math.pi * (.5 + x / T)) - h_, -T / 2 - x, y); st, _ = text('VII', .0110, 0, .0180, .25); strokes(sp, st, smp, 'gold_leaf', .0011, 0, .0002, flat=True, taper=False); sn = make('spine', sp, pv, base, angle=50)
    cl = []
    for j, z in enumerate((-.070, .070)):                             # brass clasps hinged on the back board
        c = Geo(); xo = W + .003; path = catmull([(xo - .002, .0006, z), (xo + .0035, -.0020, z), (xo + .0042, -T / 2, z), (xo + .0036, -T + .001, z), (xo - .004, -T - .0016, z), (xo - .020, -T - .0018, z)], 5); sweep(c, path, [(-.0006, -.0065), (.0006, -.0065), (.0009, 0), (.0006, .0065), (-.0006, .0065)], B, up=(0, -1, 0), scale=[1.15] * 4 + [1.0] * (len(path) - 10) + [1.15] * 6); lathe(c, [(.0024, .0085), (.0024, -.0085)], B, 12, trans(xo - .001, .0004, z)); lathe(c, smooth_profile([(0, .0026), (.0030, .0020), (.0042, .0006)], 3), B, 14, frontM((xo - .016, -T - .0022, z))); cl.append(make(f'clasp_{j+1}', c, (xo - .001, .0004, z), base))
    # delivered OPEN (how it is held): cover_front 0 deg = closed, -180 = open; spine follows by half
    cf.rotation_euler = (0, 0, -math.pi); sn.rotation_euler = (0, 0, -math.pi / 2)
    for c in cl: c.rotation_euler = (0, 0, math.radians(118))
    bpy.context.view_layer.update(); paint([base, cf, sn, pg] + cl, seed=10, dist=.02)
    return 'relic_ledger', base

def relic_pen():
    """dip pen used by ledger_write; origin = pinch point, shaft along +Z, nib down"""
    reset(); g = Geo(); lathe(g, smooth_profile([(0, .1220), (.0022, .1212), (.0032, .1180), (.0036, .1000), (.0043, .0500), (.0046, .0100), (.0042, -.0040), (.0040, -.0060, 'c')], 5), 'wood_oak', 18); lathe(g, smooth_profile([(.0040, -.0060), (.0045, -.0066, 'c'), (.0045, -.0080), (.0040, -.0088, 'c'), (.0038, -.0180), (.0032, -.0200)], 3), 'brass_aged', 18)
    V = []; Z = [(-.0170, .0030), (-.0230, .0032), (-.0290, .0026), (-.0350, .0012), (-.0400, .0002)]
    for z, w in Z:
        for i in range(7): a = math.radians(-80 + 160 * i / 6); V.append((w * math.sin(a), -.0030 * math.cos(a) * (w / .0032) ** .5 + (0 if z > -.02 else .0002), z))
    F = grid_faces(7, 5); g.add(V, [f[::-1] for f in F], 'iron_black'); g.add([(x, y + .0003, z) for x, y, z in V], F, 'iron_black'); o = make('relic_pen', g); paint([o], seed=4); return 'relic_pen', o

# =============================================================== 6 flashlight + pickups
def flashlight():
    reset(); g = Geo(); K = 'iron_black'; M = rotm((1, 0, 0), -90)                                                       # lathe Z -> +Y (Godot -Z)
    r = .0168; lathe(g, smooth_profile([(0, -.1120), (.0100, -.1120), (.0150, -.1112), (.0172, -.1092, 'c'), (.0174, -.1010, 'c'), (.0166, -.1002, 'c'), (.0166, -.0992, 'c'), (.0174, -.0984, 'c'), (.0174, -.0900, 'c'), (.0166, -.0892, 'c'), (r - .0004, -.0880)], 3)[::-1], K, 60, M)
    n = 60; rows = np.linspace(-.0880, .0330, 48); V = []                                                                   # knurled grip: alternating pyramids
    for j, z in enumerate(rows):
        for i in range(n): b = 0 if j in (0, len(rows) - 1) else (.00042 if (i + j) % 2 else -.00010); t = TAU * i / n; V.append(((r + b) * math.cos(t), (r + b) * math.sin(t), z))
    F, U = [], []
    for j in range(len(rows) - 1):
        for i in range(n):
            i2 = (i + 1) % n; a, b, c, d = j * n + i, j * n + i2, (j + 1) * n + i2, (j + 1) * n + i; ua, ub = TAU * r * i / n, TAU * r * (i + 1) / n; q = {a: (ua, rows[j]), b: (ub, rows[j]), c: (ub, rows[j + 1]), d: (ua, rows[j + 1])}; T2 = [(a, b, c), (a, c, d)] if (i + j) % 2 == 0 else [(a, b, d), (b, c, d)]
            for t in T2: F.append(t); U.append([q[v] for v in t])
    g.add(V, F, K, U, M); lathe(g, smooth_profile([(r - .0004, .0330), (.0176, .0336, 'c'), (.0178, .0420), (.0178, .0580, 'c'), (.0170, .0590, 'c'), (.0170, .0606, 'c'), (.0184, .0616), (.0215, .0700), (.0262, .0780, 'c'), (.0270, .0786, 'c'), (.0270, .0830, 'c'), (.0262, .0838, 'c'), (.0262, .0862, 'c'), (.0270, .0870, 'c'), (.0270, .0912, 'c'), (.0262, .0920, 'c'), (.0262, .0944, 'c'), (.0274, .0954, 'c'), (.0278, .1030), (.0272, .1050), (.0252, .1052, 'c'), (.0250, .1030, 'c')], 3)[::-1], K, 60, M)
    lathe(g, smooth_profile([(.0246, .1020), (.0215, .0950), (.0165, .0890), (.0100, .0855), (.0040, .0845)], 4)[::1], 'ceramic', 40, M @ np.eye(4)); g.F = [f for f in g.F]
    lathe(g, [(0, .1024), (.0250, .1022)], 'glass_clear', 40, M); sphere(g, .0034, 'bulb_warm', 14, 10, M @ trans(0, 0, .0890)); lathe(g, [(.0034, .0880), (.0036, .0840)], 'brass_aged', 14, M)
    lathe(g, smooth_profile([(0, .0030), (.0040, .0026), (.0056, .0012), (.0060, -.0020)], 3), 'metal_painted', 24, trans(0, .0500, .0184)); torus(g, .0068, .0010, K, 28, 8, trans(0, .0500, .0180)); torus(g, .0040, .0011, K, 18, 6, trans(0, -.1135, 0) @ rotm((0, 1, 0), 90))
    ob = make('flashlight', g, angle=30); empty('mk_beam', (0, .1060, 0), ob, None); paint([ob], seed=2, rays=14); return 'flashlight', ob
def matchbox():
    reset(); g = Geo(); rnd = random.Random(1); L, W, H, t = .056, .037, .0160, .0007
    for s in (-1, 1): box(g, (0, 0, H / 2 + s * (H / 2 - t / 2)), (L, W, t), 'paper_old', .0002); box(g, (0, s * (W / 2 - t / 2), H / 2), (L, t, H), 'paper_old', .0002); box(g, (0, s * (W / 2 + .0001), H / 2), (L - .002, .0004, H - .005), 'engraving_dark', .0001)
    mp = lambda x, y, h=0: (x, y, H + h); fillpoly(g, [(-.025, -.0155), (.025, -.0155), (.025, .0155), (-.025, .0155)], mp, 'book_cloth', .00012, .00002, .02)
    st, _ = text('VESPER', .0062, 0, .0055, .25); strokes(g, st, mp, 'gold_leaf', .0009, 0, .0004, flat=True, taper=False); st, _ = text('SAFETY MATCHES', .0030, 0, -.0125, .3); strokes(g, st, mp, 'gold_leaf', .0005, 0, .0004, flat=True, taper=False); strokes(g, [('closed', [(-.0235, -.0142), (.0235, -.0142), (.0235, .0142), (-.0235, .0142)])] + [[(-.017, -.0070), (.017, -.0070)]], mp, 'gold_leaf', .0005, 0, .0004, flat=True, taper=False); strokes(g, [('closed', tear(0, -.0010, .0042, 14))], mp, 'gold_leaf', .0008, 0, .0004, flat=True, taper=False)
    dx = .017
    for a in ((dx, 0, .0014, L - .002, W - .0022, .0008), (dx + L / 2 - .0014, 0, .0076, .0008, W - .0022, .0132), (dx - L / 2 + .0014, 0, .0076, .0008, W - .0022, .0132), (dx, W / 2 - .0016, .0076, L - .002, .0008, .0132), (dx, -W / 2 + .0016, .0076, L - .002, .0008, .0132)): box(g, a[:3], a[3:], 'paper_old', .0002)
    for i in range(26):
        y = -W / 2 + .0036 + (i % 11) * .0029 + rnd.uniform(-.0004, .0004); z = .0032 + (i // 11) * .0024; a = rnd.uniform(-2.5, 2.5); M = trans(dx, y, z) @ rotm((0, 0, 1), a); box(g, (-.002, 0, 0), (.043, .0019, .0019), 'wood_oak', .0002, M); sphere(g, .0017, 'iron_rust', 8, 6, M @ trans(.0205, 0, 0) @ scalem(1.35, 1, 1))
    o = make('matchbox', g); paint([o], rays=12, dist=.012); return 'matchbox', o
def incense_pouch():
    reset(); from mathutils import noise; g = Geo(); seg, C = 36, 'velvet_black'; prof = smooth_profile([(0, .0008), (.020, .0010), (.0285, .0050), (.0330, .0150), (.0320, .0290), (.0250, .0420), (.0140, .0520), (.0098, .0560), (.0100, .0600), (.0170, .0680), (.0240, .0745), (.0225, .0740), (.0150, .0670), (.0080, .0600), (0, .0580)], 2); V = []
    for (r, z) in prof:
        for i in range(seg):
            t = TAU * i / seg; gt = math.exp(-((z - .057) / .016) ** 2); q = 1 + .16 * gt * math.sin(11 * t + 1.3 * math.sin(2 * t)) + .10 * noise.noise(Vector((math.cos(t) * 1.6, math.sin(t) * 1.6, z * 45))) + (.05 * math.sin(5 * t + z * 40) if z < .045 else 0); V.append((r * q * math.cos(t) * 1.06, r * q * math.sin(t) * .94, max(0, z + (.004 * noise.noise(Vector((math.cos(t) * 2, math.sin(t) * 2, 9))) if z > .06 else 0))))
    F = grid_faces(seg, len(prof), True); Ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(prof), axis=0), axis=1))]; U = [[(TAU * .03 * (i + a) / seg, Ln[j + b]) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))] for j in range(len(prof) - 1) for i in range(seg)]; g.add(V, F, C, U)
    for dz, rr in ((0, .0118), (.0030, .0115)): tube(g, [(rr * (1 + .06 * math.sin(11 * t)) * math.cos(t), rr * (1 + .06 * math.sin(11 * t)) * math.sin(t), .0560 + dz + .0005 * math.sin(3 * t)) for t in np.linspace(0, TAU, 33, endpoint=False)], .0014, 'rope', 6, True)
    sphere(g, .0034, 'rope', 10, 8, trans(0, -.0135, .0575))
    for s in (-1, 1): p = catmull([(s * .001, -.0135, .0572), (s * .006, -.0200, .0530), (s * .010, -.0285, .0360), (s * .014, -.0345, .0160), (s * .019, -.0400, .0030), (s * .026, -.0430, .0016)], 4); tube(g, p, .0012, 'rope', 6); sphere(g, .0026, 'rope', 9, 6, trans(*p[-1]))
    front = lambda x, y, h=0: (x, -.0318 * math.cos(x / .033) - .0012 - h, .021 + y)
    for p, wf in sigil(.026): strokes(g, [p], front, 'gold_leaf', .0009 * wf + .0003, .0003, .0002, taper=False)
    o = make('incense_pouch', g, angle=70); paint([o], rays=14); return 'incense_pouch', o
def lamp_oil_tin():
    reset(); g = Geo(); K = 'metal_painted'; W, D, H = .098, .052, .150
    def ringp(s): a, b, c = W / 2 - s, D / 2 - s, max(.0085 - s, .001); out = []; [out.append((sx * (a - c) + c * math.cos(math.radians(q)), sy * (b - c) + c * math.sin(math.radians(q)))) for sx, sy, st in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for q in np.linspace(st, st + 90, 6)]; return out
    lv = [(.003, 0), (0, .0010), (-.0012, .0018), (-.0012, .0040), (0, .0050), (0, .0300), (0, .0800), (0, .1300), (0, H - .005), (-.0012, H - .004), (-.0012, H - .0018), (.0005, H - .0008), (.0030, H - .0014), (.0034, H - .0040), (.0080, H - .0036), (.0160, H + .0010)]; V = []; n = 24
    for s, z in lv:
        for x, y in ringp(s): V.append((x, y, z))
    F = grid_faces(n, len(lv), True) + [tuple(range(n))[::-1], tuple(range((len(lv) - 1) * n, len(lv) * n))]; per = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(ringp(0), ringp(0)[1:] + ringp(0)[:1])])]; U = [[(per[i + a], lv[j + b][1]) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))] for j in range(len(lv) - 1) for i in range(n)] + [None, None]; g.add(V, F, K, U)
    lathe(g, smooth_profile([(0, H + .0290), (.0100, H + .0288), (.0116, H + .0270, 'c'), (.0118, H + .0170, 'c'), (.0108, H + .0160, 'c'), (.0092, H + .0120), (.0110, H + .0050), (.0170, H + .0008)], 4), 'brass_aged', 36, trans(-.024, 0, 0), rfun=lambda t, z: 1 + (.025 * (1 if math.sin(18 * t) > 0 else -1) if H + .0165 < z < H + .0275 else 0))
    p = catmull([(.004, 0, H + .0005), (.006, 0, H + .0120), (.014, 0, H + .0200), (.030, 0, H + .0200), (.038, 0, H + .0120), (.040, 0, H - .0002)], 6); tube(g, p, .0016, 'iron_rust', 8, ry=.0050, up=(1, 0, 0))
    fr = lambda x, y, h=0: (x, -D / 2 - .0003 - h, .075 + y); X = np.linspace(-.036, .036, 9); Z = np.linspace(-.038, .040, 9); V = [fr(x, z) for z in Z for x in X]; g.add(V, grid_faces(9, 9), 'paper_old')
    st, _ = text('LAMP OIL', .0098, 0, .0190, .22); strokes(g, st, fr, 'engraving_dark', .0014, 0, .0002, flat=True, taper=False); st, _ = text('CLEAR BURNING', .0040, 0, .0110, .3); strokes(g, st, fr, 'engraving_dark', .0006, 0, .0002, flat=True, taper=False); st, _ = text('NO SMOKE . NO ODOR', .0034, 0, -.0335, .3); strokes(g, st, fr, 'engraving_dark', .0005, 0, .0002, flat=True, taper=False)
    strokes(g, [('closed', [(-.034, -.036), (.034, -.036), (.034, .038), (-.034, .038)])], fr, 'iron_rust', .0010, 0, .0002, flat=True, taper=False); fl = lambda s: tear(0, -.0080 - .1 * s, s, 18); strokes(g, [('closed', fl(.0160))], fr, 'iron_rust', .0016, 0, .0002, flat=True, taper=False); fillpoly(g, fl(.0085), fr, 'iron_rust', .0002, .0001)
    o = make('lamp_oil_tin', g); paint([o], rays=14, dirt=1.4, wear=1.5); return 'lamp_oil_tin', o
def wax_stick():
    reset(); g = Geo(); rnd = random.Random(8); r = .0075; pr = [(r * c, r * s) for c, s in ((1, .74), (.74, 1), (-.74, 1), (-1, .74), (-1, -.74), (-.74, -1), (.74, -1), (1, -.74))]; path = [(x, .0006 * math.sin(x * 90), r) for x in np.linspace(-.055, .050, 24)]; sweep(g, path, pr, 'wax', scale=[.75, .95] + [1 + rnd.uniform(-.035, .035) for _ in range(19)] + [.95, .8, .4], up=(0, 0, 1))
    for i in range(7): sphere(g, rnd.uniform(.0030, .0048), 'wax', 12, 8, trans(.0480 + rnd.uniform(-.008, .003), rnd.uniform(-.0035, .0035), r + rnd.uniform(-.002, .0030)) @ scalem(1.4, 1, 1)); 
    sphere(g, .0052, 'wax', 14, 8, trans(.050, -.003, .0016) @ scalem(1.8, 1.4, .35)); tube(g, catmull([(.049, 0, r), (.0545, .0004, r + .0005), (.0585, .0012, r + .0022)], 4), .0007, 'engraving_dark', 6)
    band = [(-.031, a, b) for a, b in [(p[1] * 1.05, r + p[0] * 1.05) for p in pr]]
    for x0, x1 in ((-.036, -.010),): V = [(x, a, b) for x in (x0, x1) for a, b in [(p[1] * 1.13, r + p[0] * 1.13) for p in pr]]; g.add(V, [f for f in grid_faces(8, 2, True)], 'paper_old'); q = np.array([V[i] for i in (0, 1, 9)])
    for i in range(len(g.F) - 8, len(g.F)):
        p = np.array([g.V[k] for k in g.F[i]]); nn = np.cross(p[1] - p[0], p[2] - p[0])
        if np.dot(nn, p.mean(0) - (p.mean(0) * [1, 0, 0] + [0, 0, r])) < 0: g.F[i] = g.F[i][::-1]; g.U[i] = g.U[i][::-1]
    mp = lambda x, y, h=0: (-.023 + x, y, r * 2.13 + h); st, _ = text('VII', .0062, 0, -.0031, .25); strokes(g, st, mp, 'engraving_dark', .0008, 0, .0002, flat=True, taper=False)
    o = make('wax_stick', g, angle=60); paint([o], rays=14); return 'wax_stick', o

ALL = dict(relic_bell=relic_bell, relic_censer=relic_censer, relic_seal=relic_seal, seal_wax_print=seal_wax_print, relic_lantern=relic_lantern, relic_ledger=relic_ledger, relic_pen=relic_pen, flashlight=flashlight, matchbox=matchbox, incense_pouch=incense_pouch, lamp_oil_tin=lamp_oil_tin, wax_stick=wax_stick)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; a = list(ALL) if a == ['all'] else a
    try: import relic_anim
    except ImportError: relic_anim = None
    for n in a:
        name, root = ALL[n](); an = relic_anim.animate(name) if relic_anim else False; finish(name, root, PATHS, an)
