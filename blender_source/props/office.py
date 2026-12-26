import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proplib import *
from parts import *
C = 'office'
K = 'iron_black'; B = 'brass_aged'; T = 'metal_painted'


def rr(w, h, r, n=4, c=(0, 0)):
    """Rounded rectangle outline, CCW."""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4); o = []
    for sx, sy, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        o += [(c[0] + sx * (w / 2 - r) + r * cos(radians(a + 90 * i / n)), c[1] + sy * (h / 2 - r) + r * sin(radians(a + 90 * i / n))) for i in range(n + 1)]
    return o


def rloftr(sec, mat, n=4, caps=(True, True)):
    """Loft rounded rectangles [(w, d, r, x, y, z)] stacked in z."""
    return skin([[(x + a, y + b, z) for a, b in rr(w, d, r, n)] for w, d, r, x, y, z in sec], mat, caps=caps)


def key(L, mat=B, bow='ring', bits=3, seed=0, seg=12):
    """Key lying flat in XY, bow at +Y end, bit at -Y, thickness about z=0."""
    rn = random.Random(seed); r = L * .026
    g = tube([(0, y * L, 0) for y in (-.5, .2)], [r, r * 1.15], mat, max(6, seg // 2))
    for y in (.13, .17, .205): g += torus(r * 1.15, r * .45, mat, 8, 4).rot('X', 90).mv(0, y * L, 0)
    if bow == 'ring': g += torus(L * .115, r * .95, mat, seg, 5).sc(1.1, .9, 1).mv(0, L * .325, 0)
    elif bow == 'trefoil':
        for a in (90, 215, 325): g += torus(L * .072, r * .85, mat, max(8, seg - 5), 5).mv(L * .088 * cos(radians(a)), L * .335 + L * .088 * sin(radians(a)), 0)
    else:
        g += plate([foil(4, L * .15, seg // 4, 45, (0, L * .34)), foil(4, L * .085, seg // 4, 45, (0, L * .34))], r * 1.5, mat, r * .4).mv(z=-r * .75)
    bw, bh = L * .15, L * .17; n = bits * 2 + 1; o = [(0, -L * .46)]
    for i in range(n):
        d = bw * (1 if i % 2 == 0 else rn.uniform(.45, .7)); y0 = -L * .46 + bh * i / n; o += [(d, y0), (d, y0 + bh / n)]
    o.append((0, -L * .46 + bh)); g += plate(o, r * 1.1, mat, r * .2).mv(z=-r * .55)
    return g


def tag(seed=0):
    t = plate([[(-.011, 0), (.011, 0), (.011, -.030), (-.011, -.030)] if seed % 2 else circ(.013, 14, (0, -.013)), circ(.0022, 6, (0, -.005))], .0012, 'paper_old')
    return t + letters(str(seed % 40 + 1), .008).mv(y=-.020, z=.0014)


@prop('office_desk', C, dirt=.4, wear=.6)
def office_desk(P):
    g = P.g; W = 'wood_oak'
    g += rloft(1.52, .76, prof([('p', -.004), ('l', .0, .004), ('b', 0, .008, .016), ('l', .004, .004), ('l', .004, .010), ('l', 0, .004)]), W, (0, 0, .735)); zt = .773
    g += plate(rr(1.30, .56, .012), .0015, 'leather_old', .0005).mv(z=zt - .0002); g += sweep(rr(1.30, .56, .012), [(-.001, 0), (-.001, .0018), (.006, .0018), (.006, 0)], 'gold_leaf', back=-.0005, z=zt)
    for s in (-1, 1):
        x0, x1 = sorted((s * .30, s * .735)); xc = (x0 + x1) / 2; w = x1 - x0
        g += rloft(w, .68, prof([('p', .012), ('l', .012, .05), ('o', .0, .022)]), W, (xc, 0, 0))
        for x in (x0, x1 - .018): g += bx(x, x + .018, -.33, .335, .07, .735, W, .002, 2)
        g += panel(.60, .62, 'wood_panel', .07, .012, .006, W).stand().rot('Z', 90 * s).mv(s * .735, 0, .09); g += bx(x0, x1, .32, .335, .07, .735, W, .001, 2)
        zs = (.085, .335, .545, .725); g += bx(x0, x1, -.335, .32, .07, .084, W, .001); g += bx(x0 + .01, x1 - .01, -.325, .32, .720, .735, W, .001)
        for i in range(3):
            z0, z1 = zs[i] + .004, zs[i + 1] - .004; lock = s > 0 and i == 2
            d = panel(w - .044, z1 - z0, W, .026, .020, .007); d += bail(.10).mv(0, (z1 - z0) / 2 + .012, .016)
            d += escutcheon(.020).mv(0, z1 - z0 - .022, .0195)
            f = d.stand().mv(xc, -.332, z0)
            if i: g += bx(x0 + .017, x1 - .017, -.345, .31, zs[i] - .0035, zs[i] + .0035, W, .001)
            if lock:
                a, b = x0 + .026, x1 - .026
                f += bx(a, a + .010, -.333, .24, z0 + .008, z1 - .02, 'wood_floor', .001) + bx(b - .010, b, -.333, .24, z0 + .008, z1 - .02, 'wood_floor', .001) + bx(a, b, .23, .24, z0 + .008, z1 - .02, 'wood_floor', .001) + bx(a, b, -.333, .24, z0 + .004, z0 + .012, 'wood_floor', .001) + bx(a, b, -.334, -.328, z0 + .004, z1 - .012, 'wood_floor', .001)
                P.sub('drawer_locked', f, (xc, -.352, (z0 + z1) / 2), 'slides along +Z (Godot), travel 0.40 m; hollow tray, top open'); P.mark('mk_drawer_item', (xc, -.10, z0 + .014))
            else: g += f + bx(x0 + .02, x1 - .02, -.330, -.32, z0, z1, W, 0)
    g += panel(.56, .11, W, .02, .016, .005).stand().mv(0, -.325, .615); g += bx(-.30, .30, .295, .315, .22, .735, 'wood_panel', .003, 0); g += bail(.09).stand().mv(0, -.342, .675)
    P.col(-.76, .76, -.38, .38, .70, .775); P.col(-.74, -.30, -.34, .34, 0, .7); P.col(.30, .74, -.34, .34, 0, .7)


@prop('desk_chair', C, dirt=.45, wear=.65, jitter=.0015)
def desk_chair(P):
    g = P.g; W = 'wood_oak'
    for i in range(4):
        l = tube([(.03, 0, .17), (.10, 0, .165), (.20, 0, .115), (.28, 0, .085)], [.026, .024, .020, .018], W, 8, smooth=3, sec=[(1, .8), (.8, 1), (-.8, 1), (-1, .8), (-1, -.8), (-.8, -1), (.8, -1), (1, -.8)])
        l += tube([(.265, 0, .085), (.265, 0, .055)], .006, K, 6); c = Geo()
        for y in (-.011, .011): c += lathe([(.0, -.006), (.022, -.006), (.024, 0), (.022, .006), (0, .006)], K, 14).rot('X', 90).mv(0, y, 0)
        c += bx(-.008, .012, -.020, -.016, -.004, .032, B, .001) + bx(-.008, .012, .016, .020, -.004, .032, B, .001) + bx(-.008, .012, -.02, .02, .028, .033, B, .001)
        l += c.rot('Z', 30 * i).mv(.265, 0, .024); g += l.rot('Z', 90 * i + 45)
    g += lathe(prof([('p', .035), ('b', .036, .008, .02), ('l', .032, .05), ('b', .030, .006, .012), ('l', .014, .004), ('l', .014, .12), ('l', .05, .01), ('l', .05, .012)]), K, 16, at=(0, 0, .15))
    g += tube([(.0, .0, .385), (.0, -.16, .392)], .006, K, 6) + ball(.013, K, 8, at=(0, -.165, .392))

    def st(u, v):
        x = 2 * u - 1; y = 2 * v - 1; k = 1 - .10 * abs(y) ** 3 - .07 * max(0, y); q = 1 - .10 * abs(x) ** 3
        z = -.020 * math.exp(-((abs(x) - .42) ** 2 / .06 + (y - .05) ** 2 / .35)) + .006 * math.exp(-(x / .10) ** 2) * max(0, -y) - .010 * abs(y) ** 6 * (y < 0) - .012 * max(0, -y - .8)
        return (x * .235 * k, y * .225 * q, z)
    s = grid(16, 14, st, W); s.uv = [[(b, a) for a, b in u] for u in s.uv]; g += shell(s, .034).mv(z=.462)
    # bow back with splats
    arc = lambda a, r, z: (r * sin(a), .02 + r * .82 * cos(a), z)
    rail = [arc(a, .255, .69 + .0 * abs(a)) for a in np.linspace(-1.95, 1.95, 25)]
    g += tube(rail, .021, W, up=(0, 0, 1), sec=[(-.6, 1.15), (-.9, .7), (-.9, -.7), (-.6, -1.15), (.6, -1.15), (.9, -.7), (.9, .7), (.6, 1.15)])
    top = [arc(a, .262, .790 + .030 * cos(a * 1.15)) for a in np.linspace(-1.15, 1.15, 19)]
    n = len(top); rings = []
    for i, p in enumerate(top):
        a = -1.15 + 2.3 * i / (n - 1); h = .046 * max(.42, cos(a * 1.05)) ** .7 ; r_ = np.array([sin(a), .82 * cos(a), 0]); r_ /= np.linalg.norm(r_); q = np.array(p)
        rings.append([q + r_ * o + np.array([0, 0, z]) for o, z in ((-.010, -h), (.010, -h), (.014, 0), (.014, h * .8), (.007, h), (-.007, h), (-.012, h * .8), (-.012, 0))])
    g += skin(rings, W)
    sp = lathe(prof([('p', .008), ('v', [(.012, .08), (.009, .09), (.007, .05)])]), W, 8)
    for a in np.linspace(-1.75, 1.75, 11):
        p0 = (.200 * sin(a), .01 + .185 * cos(a), .45); p1 = arc(a, .255, .69); d = np.array(p1) - p0; s_ = sp.copy(); s_.sc(1, 1, np.linalg.norm(d) / .22); g += aim(s_, d).mv(*p0)
        if abs(a) < 1.0: g += tube([arc(a, .255, .70), arc(a, .262, .795)], .008, W, 6)
    for s_ in (-1, 1): p = rail[0 if s_ < 0 else -1]; g += turned_leg(.235, .017, W, 10, False).mv(p[0] * .93, p[1] + .01, .452)
    g += cushion(.36, .34, .05, 'leather_old', .012, 10, seed=2).mv(0, -.005, .452)
    P.col(-.24, .24, -.23, .24, 0, .49); P.col(-.25, .25, .15, .26, .49, .86)


def crt(w, h, d, mat=T, bez=.028, bulge=.012, chin=.03, sw=None):
    """CRT monitor standing on z=0, front at y=0 going back to +y."""
    g = Geo(); H = h; z = H / 2
    sec = [(w - .004, H - .004, .010, 0), (w, H, .012, .004), (w, H, .012, .050), (w - .008, H - .008, .012, .054), (w - .008, H - .008, .014, d * .42), (w * .74, H * .76, .03, d * .72), (w * .66, H * .68, .03, d * .98), (w * .64, H * .66, .02, d)]
    g += skin([[(a, y, z + b - (H - hh) * .12) for a, b in rr(ww, hh, r)] for ww, hh, r, y in sec], mat, caps=(False, True))
    sw_, sh = w - 2 * bez, H - 2 * bez - chin; zc = z + chin / 2
    # bezel: outer lip in to recessed tube
    R_ = [[(a, y, zz + b) for a, b in rr(ww, hh, r)] for ww, hh, r, y, zz in ((w - .004, H - .004, .010, 0, z), (sw_ + .014, sh + .014, .018, -.001, zc), (sw_ + .008, sh + .008, .018, .002, zc), (sw_, sh, .022, .014, zc))]
    b_ = skin(R_, mat, caps=(False, False), fix=False)
    if b_.normals()[:, 1].mean() > 0: b_.flip()
    g += b_
    s = grid(10, 8, lambda u, v: ((u - .5) * (sw_ + .006), .0155 - bulge * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2) ** 1.0, zc + (v - .5) * (sh + .006)), 'screen_crt', uv='unit'); g += s
    for i in range(3): g += lathe([(.006, 0), (.0055, .005), (0, .006)], K, 10).rot('X', 90).mv(w / 2 - bez - i * .02, -.001, chin * .55)
    g += bx(-w / 2 + bez, -w / 2 + bez + .05, -.002, .001, chin * .42, chin * .68, B, .0005)
    for i in range(9): g += bx(-w * .30, w * .30, d * .46 + i * d * .025, d * .46 + i * d * .025 + d * .010, H - .0145 - i * .0085 * H / .3, H - .006 - i * .0085 * H / .3, K, 0)
    return g


@prop('computer_terminal', C, dirt=.35, wear=.3, floor_dirt=.1)
def computer_terminal(P):
    g = P.g
    # desktop case
    g += bx(-.21, .21, -.13, .26, .006, .115, T, .004); g += bx(-.205, .205, -.142, -.128, .010, .111, T, .004)
    g += bx(.03, .19, -.1435, -.140, .066, .100, K, .001); g += bx(.045, .175, -.146, -.142, .080, .084, 'engraving_dark', .0005); g += bx(.150, .170, -.1465, -.142, .070, .076, T, .001)
    for i in range(12): g += bx(-.185 + i * .015, -.177 + i * .015, -.1428, -.141, .022, .055, 'engraving_dark', 0)
    g += bx(-.185, -.155, -.147, -.141, .080, .098, T, .002); g += lathe([(.0035, 0), (.003, .002), (0, .003)], 'bulb_warm', 8).rot('X', 90).mv(-.135, -.1415, .089)
    for x in (-.17, .17):
        for y in (-.10, .22): g += lathe([(.012, 0), (.011, .007)], K, 10, at=(x, y, 0))
    g += lathe([(.11, 0), (.115, .006), (.10, .016), (.06, .022), (.055, .03)], T, 24, at=(0, .06, .114)); g += crt(.36, .325, .36).rot('X', -4).mv(.004, -.10, .146)
    # keyboard
    kb = skin([[(-.225, -.075, 0), (.225, -.075, 0), (.225, .075, 0), (-.225, .075, 0)], [(-.227, -.077, .010), (.227, -.077, .010), (.227, .077, .024), (-.227, .077, .024)], [(-.222, -.072, .014), (.222, -.072, .014), (.222, .072, .028), (-.222, .072, .028)]], T); kb.box_uv(0)

    def kc(x, y, w, d):
        z = .014 + (y + .072) / .144 * .014 - .003; a, b = w / 2, d / 2
        k = skin([[(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z)], [(x - a + .0025, y - b + .002, z + .010), (x + a - .0025, y - b + .002, z + .010), (x + a - .0025, y + b - .003, z + .010), (x - a + .0025, y + b - .003, z + .010)]], 'ceramic', caps=(False, True)); return k
    p = .0182
    for r_, (n, off) in enumerate(((0, 0), (12, .010), (13, .004), (14, -.002), (15, -.010))):
        for i in range(n): kb += kc(-.208 + off + p * (i + .5), -.060 + r_ * p, p * .92, p * .90)
    kb += kc(-.085, -.060, p * 7, p * .9); kb += kc(-.19, -.060, p * 1.4, p * .9); kb += kc(.02, -.060, p * 1.4, p * .9)
    for i in range(4):
        for j in range(5): kb += kc(.150 + i * p * .98, -.060 + j * p, p * .9, p * .9)
    for i in range(3): kb += kc(.089 + i * p * .8, -.060, p * .75, p * .8)
    for i in range(14): kb += kc(-.20 + i * .026 + (i // 4) * .006, .052, p * .9, p * .7)
    g += kb.rot('Z', 2).mv(-.01, -.265, .004)
    g += tube([(.05, -.185, .018), (.09, -.165, .008), (.16, -.17, .006), (.235, -.10, .006), (.24, .10, .006), (.15, .27, .03)], .0028, K, 6, smooth=5)
    m = skin([[(a * (.031 if k < 2 else .026) , b * (.05 if k < 2 else .043), z) for a, b in [(cos(t), sin(t)) for t in np.linspace(0, tau, 18, endpoint=False)]] for k, z in enumerate((.002, .014, .026, .031))], T); g += m.rot('Z', -8).mv(.27, -.27, 0); g += tube([(.262, -.222, .012), (.25, -.15, .004), (.28, -.05, .003), (.22, .10, .003), (.15, .27, .03)], .002, K, 5, smooth=5)
    P.mark('mk_screen', (.004, -.115, .325)); P.light((0, -.30, .33)); P.note = {'screen': 'screen_crt UV 0..1, 4:3 approx, u left->right, v up'}


@prop('security_monitor', C, dirt=.4, wear=.4, floor_dirt=0)
def security_monitor(P):
    g = P.g
    for i, s in enumerate((-1, 1)):
        g += crt(.23, .205, .25, K if i == 0 else T, .018, .008, .022).rot('Z', s * -5).rot('X', -3).mv(s * .127, -.10, .036)
    g += bx(-.26, .26, -.09, .16, .018, .030, K, .003); g += bx(-.26, -.248, -.09, .16, .018, .30, K, .002); g += bx(.248, .26, -.09, .16, .018, .30, K, .002); g += bx(-.26, .26, -.06, .15, .29, .30, K, .002)
    for x in (-.22, .22):
        for y in (-.07, .14): g += lathe([(.012, 0), (.010, .02)], K, 8, at=(x, y, 0))
    for s in (-1, 1): g += bx(s * .127 - .028, s * .127 + .028, -.0915, -.0895, .0195, .0295, 'paper_old', 0); g += letters('CAM ' + ('1' if s < 0 else '2'), .0065).stand().mv(s * .127, -.092, .0212)
    for k, x in enumerate((-.13, .12)): g += tube([(x, .14, .12), (x, .19, .10), (x * .7, .20, .03), (x * .2, .19, .006)], .003, K, 6, smooth=5)
    P.light((0, -.25, .15)); P.note = {'screens': 'two screen_crt quads in one object, each with its own full 0..1 UV; for wall use put it on a bracket shelf'}


@prop('telephone_rotary', C, dirt=.4, wear=.4, floor_dirt=0, angle=46)
def telephone_rotary(P):
    g = P.g; n = 6
    # flared bakelite body
    sec = [(.150, .176, .030, 0, .0, .004), (.156, .182, .032, 0, 0, .008), (.156, .182, .032, 0, 0, .014), (.151, .177, .031, 0, 0, .018), (.146, .170, .032, 0, .002, .028), (.134, .148, .034, 0, .010, .048), (.120, .118, .034, 0, .020, .070), (.110, .094, .032, 0, .028, .088), (.106, .084, .030, 0, .031, .098), (.100, .076, .028, 0, .032, .104), (.085, .06, .024, 0, .032, .107)]
    S_ = [tuple(np.interp(t, range(len(sec)), [q[k] for q in sec]) for k in range(6)) for t in np.linspace(0, len(sec) - 1, 23)]
    g += rloftr(S_, K, n); g += rloftr([(.15, .176, .03, 0, 0, .0), (.15, .176, .03, 0, 0, .005)], 'leather_old', n)
    for s in (-1, 1):   # cradle horns
        for y in (.004, .060):
            g += tube([(s * .036, .032, .100), (s * .058, .032 + (y - .032) * .5, .108), (s * .070, y, .114), (s * .073, y + (-.004 if y < .03 else .004), .134)], [.012, .010, .0075, .006], K, 8, smooth=4); g += ball(.0068, K, 8, at=(s * .073, y + (-.004 if y < .03 else .004), .135))
        g += tube([(s * .060, .010, .112), (s * .062, .032, .108), (s * .060, .054, .112)], .007, K, 8, smooth=4); g += lathe([(.005, 0), (.005, .012), (.003, .014)], B, 10, at=(s * .055, .032, .108))
    # dial on the sloping front
    d = lathe(prof([('p', .050), ('l', .050, .006), ('l', .046, .004)]), K, 32, caps=(False, True)); d += lathe([(.045, .0100), (.045, .0108), (.0, .0109)], 'ceramic', 32, caps=(False, False))
    ho = [circ(.0062, 12, (.0325 * cos(a), .0325 * sin(a))) for a in [radians(60 + 29 * i) for i in range(10)]]
    d += plate([circ(.0425, 40)] + ho, .0022, B, .0006).mv(z=.0135)
    lab = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0']
    for i in range(10): a = radians(60 + 29 * i); d += letters(lab[i], .0062).mv(.0325 * cos(a), .0325 * sin(a) - .003, .0111)
    d += lathe([(.016, .0155), (.0155, .0175), (.013, .018)], B, 24, caps=(False, False)); d += lathe([(.0132, .0172), (0, .0174)], 'paper_old', 20, caps=(False, False)); d += letters('4 1 7', .0045).mv(y=-.002, z=.0177)
    d += tube([(.030, -.030, .0145), (.034, -.036, .019), (.028, -.034, .020), (.022, -.028, .0165)], [.0016, .0018, .0014], B, 5, smooth=3)
    g += d.rot('X', 56).mv(0, -.052, .052)
    g += tube([(-.045, .084, .018), (-.055, .11, .010), (-.10, .125, .005), (-.17, .115, .004), (-.23, .13, .004)], .0028, 'rope', 6, smooth=5)
    # handset
    hz = .135; o = spline([(-.108, .0), (-.085, .020), (-.045, .031), (0, .034), (.045, .031), (.085, .020), (.108, 0)], 5)
    h = tube([(x, 0, z) for x, z in o], [.0105, .0115, .0120, .0125, .0120, .0115, .0105], K, 12, up=(0, 1, 0), sec=[(cos(a) * 1.0, sin(a) * 1.18) for a in np.linspace(0, tau, 12, endpoint=False)])
    for s in (-1, 1):
        c = lathe(prof([('p', .010), ('c', .024, .012), ('b', .0235, .0025, .006), ('l', .0245, .008), ('b', .0235, .003, .005), ('l', .020, .001), ('l', .017, -.003), ('l', 0, -.001)] if s < 0 else [('p', .010), ('c', .022, .012), ('b', .0215, .0025, .006), ('c', .029, .012), ('l', .029, .003), ('l', .026, .001), ('l', .020, -.004), ('l', 0, -.001)]), K, 24)
        for i in range(6): c += lathe([(.0018, 0), (0, .0004)], 'engraving_dark', 6, at=(.009 * cos(i * 1.047), .009 * sin(i * 1.047), c.v[:, 2].max() - (.0022 if s < 0 else .0038)))
        c.rot('X', 180).rot('Y', s * 14).mv(s * .108, 0, .010); h += c
    h.mv(0, .032, hz)
    cz = [(.108 + .030, .030, .118)]
    # curly cord: from the handset mouthpiece end to the body
    ax = spline([(.112, .032, .150), (.150, .040, .115), (.172, .050, .050), (.165, .075, .010), (.120, .100, .010), (.060, .092, .018), (.045, .084, .018)], 20); T_, N_, B_ = frames(ax)
    m = len(ax); q = np.array([ax[int(i / 199 * (m - 1))] + .0055 * (cos(i * .95) * N_[int(i / 199 * (m - 1))] + sin(i * .95) * B_[int(i / 199 * (m - 1))]) * min(1, i / 8, (199 - i) / 8) for i in range(200)])
    g += tube(q, .0017, K, 4)
    P.sub('handset', h, (0, .032, hz), 'lift along +Y (Godot); lies across the cradle along X')
    P.note = {'cord': 'the curly cord stays with the base and ends under the mouthpiece'}


@prop('desk_lamp', C, dirt=.35, wear=.4, floor_dirt=0)
def desk_lamp(P):
    g = P.g
    g += skin([[(x * k, y * k, z) for x, y in rr(.20, .13, .055, 6)] for k, z in ((.98, 0), (1, .004), (1, .010), (.95, .015), (.80, .017), (.55, .022), (.30, .030))], B)
    g += lathe(prof([('p', .022), ('b', .016, .007, .012), ('v', [(.013, .03), (.008, .05), (.010, .06), (.007, .06)]), ('b', .008, .005, .010), ('l', .006, .10), ('b', .007, .005, .010)]), B, 16, at=(0, .01, .028))
    zt = .345; g += tube([(0, .01, zt - .02), (0, .012, zt + .03), (0, -.005, zt + .055), (0, -.030, zt + .048)], [.0055, .0055, .005], B, 8, smooth=5)
    # half-cylinder shade with closed scalloped ends
    n = 16; ring = []; L = .125
    pr = [(cos(a) * .058 - .0, sin(a) * .058) for a in np.linspace(-.25, pi * .80, n)]
    R_ = []
    for x, k in ((-1, .62), (-.985, .85), (-.95, .97), (-.88, 1), (-.4, 1.0), (.4, 1.0), (.88, 1), (.95, .97), (.985, .85), (1, .62)): R_.append([(x * L, -.020 - a * k, zt + b * k) for a, b in pr])
    sh = skin(R_, T, closed=False, fix=False); c = sh.normals(); 
    if (c * (sh.v - np.array([0, -.02, zt]))).sum() < 0: sh.flip()
    g += shell(sh, .0022, 'ceramic')
    g += lathe(prof([('p', .010), ('b', .010, .004, .008), ('l', .004, .008), ('b', .003, .003, .006), ('l', 0, .002)]), B, 12, at=(0, -.020, zt + .055))
    g += lathe([(.012, 0), (.013, .03), (.010, .034)], B, 12).rot('Y', 90).mv(-.09, -.022, zt + .012); g += lathe([(.011, 0), (.014, .012), (.014, .09), (.010, .105), (0, .108)], 'bulb_warm', 14).rot('Y', 90).mv(-.057, -.022, zt + .012)
    g += tube([(.03, -.055, zt - .005), (.031, -.056, zt - .06)], .0009, B, 4); g += lathe([(0, 0), (.0045, .004), (.003, .014), (0, .018)], B, 8, at=(.031, -.056, zt - .076))
    g += tube([(0, .06, .008), (.02, .11, .004), (.09, .13, .004), (.15, .16, .004)], .0026, K, 6, smooth=4)
    P.light((0, -.025, zt - .03))


@prop('radio_tube', C, dirt=.4, wear=.5, floor_dirt=0)
def radio_tube(P):
    g = P.g; W = 'wood_oak'; D = 'wood_panel'; w, h = .33, .44; k = .82
    o = lancet(w, h, 0, .03, 12, k); g += plate(o, .20, W, .004, grain=1).stand().mv(y=.115); fr = -.085
    f = plate([lancet(w + .012, h + .010, 0, .026, 12, k), lancet(w - .045, h - .055, 0, .055, 12, k)], .014, D, .005); g += f.stand().mv(y=fr)
    # speaker cloth + fretwork
    g += plate(lancet(.24, .22, 0, .185, 10, .85), .003, 'velvet_black').stand().mv(y=fr); fw = [lancet(.262, .24, 0, .176, 10, .85)]
    for x in (-.072, 0, .072): fw.append(cusped(.052, .150 if x else .165, x, .195, 4))
    fw += [foil(4, .017, 5, 45, (-.036, .352)), foil(4, .017, 5, 45, (.036, .352))]
    g += plate(fw, .009, W, .002).stand().mv(y=fr - .003)
    # dial window
    g += plate([rr(.13, .060, .010, 4, (0, .135)), rr(.108, .042, .005, 4, (0, .135))], .007, B, .002).stand().mv(y=fr); g += plate(rr(.112, .046, .004, 3, (0, .135)), .001, 'bulb_warm').stand().mv(y=fr); g += plate(rr(.112, .046, .004, 3, (0, .135)), .0012, 'glass_clear').stand().mv(y=fr - .003)
    for i in range(11): g += bx(-.048 + i * .0096, -.0472 + i * .0096, fr - .0016, fr - .0011, .140, .152 if i % 5 == 0 else .147, 'engraving_dark', 0)
    g += bx(-.012, -.0108, fr - .0022, fr - .0015, .118, .152, 'iron_rust', 0)
    for x, r_ in ((-.075, .016), (0, .020), (.075, .016)): g += lathe(prof([('p', r_ * 1.15), ('l', r_ * 1.1, .003), ('l', r_, .003), ('l', r_ * .92, .012), ('l', r_ * .8, .003), ('l', 0, .001)]), D, 20, rfn=lambda t, z, r: r * (1 + .05 * cos(12 * t) * (.004 < z < .016))).stand().mv(x, fr, .082)
    g += rloft(w + .02, .215, prof([('p', 0), ('l', .004, .003), ('l', .004, .014), ('o', -.006, .014)]), D, (0, .012, 0))
    g += bx(-.13, .13, .113, .117, .05, .33, 'timber_rot', .001)
    for i in range(6): g += bx(-.09, .09, .1165, .118, .10 + i * .03, .11 + i * .03, 'engraving_dark', 0)
    P.light((0, -.12, .135)); P.note = {'dial': 'the dial lamp uses bulb_warm; swap it for a dark material when switched off'}


@prop('key_cabinet', C, 'wall', dirt=.4, wear=.5)
def key_cabinet(P):
    g = P.g; W = 'wood_oak'; w, h, d = .46, .60, .075; t = .014; rn = random.Random(3)
    g += bx(-w / 2, w / 2, -.010, 0, -h / 2, h / 2, 'wood_panel', .001, 2)
    for s in (-1, 1): g += bx(s * w / 2, s * (w / 2 - t), -d, 0, -h / 2, h / 2, W, .003, 2); g += bx(-w / 2, w / 2, -d, 0, s * h / 2, s * (h / 2 - t), W, .003, 0)
    g += rloft(w, d, prof([('p', 0), ('b', .002, .008, .012), ('l', .006, .004)]), W, (0, -d / 2, h / 2)); g.v[:, 1] = np.minimum(g.v[:, 1], 0)
    k = 0
    for r_ in range(4):
        z = h / 2 - .065 - r_ * .135; g += bx(-w / 2 + t, w / 2 - t, -.018, -.010, z - .014, z + .014, W, .002, 0)
        for i in range(7):
            x = -w / 2 + .052 + i * (w - .104) / 6; k += 1; g += tube([(x, -.016, z), (x, -.032, z - .004), (x, -.040, z - .001), (x, -.041, z + .007)], .0016, B, 5, smooth=2)
            g += bx(x - .010, x + .010, -.0190, -.0178, z + .001, z + .012, 'paper_old', 0); g += letters(str(k), .0065).stand().mv(x, -.0192, z + .0035)
            if rn.random() < .72:
                L = rn.uniform(.062, .092); q = key(L, B if rn.random() < .6 else 'iron_rust', rn.choice(('ring', 'trefoil', 'quad')), rn.randint(1, 2), k, 9).mv(0, -L * .42, 0).stand().rot('Y', rn.uniform(-7, 7)).rot('Z', rn.uniform(-35, 35)); g += q.mv(x, -.034, z - .003)
                if rn.random() < .5: g += tag(k).stand().rot('Y', rn.uniform(-15, 15)).mv(x + .006, -.044, z - .012)
    dr = Geo(); dr += plate([[(0, 0), (w, 0), (w, h), (0, h)], cusped(.15, .47, w * .29, .06, 6), cusped(.15, .47, w * .71, .06, 6)], .018, W, .004)
    dr += plate([[(.03, .04), (w - .03, .04), (w - .03, h - .04), (.03, h - .04)]], .003, 'glass_clear').mv(z=.007); dr += escutcheon(.026).mv(w - .018, h * .5, .0175) + knob(.009).mv(w - .018, h * .43, .017)
    g += dr.stand().mv(0, 0, -h / 2).rot('Z', -112).mv(-w / 2 + .002, -d - .004, 0)      # open door, hinged on the left
    for z in (-.2, .2): g += lathe([(.005, 0), (.005, .05), (.003, .054)], B, 8, at=(-w / 2 - .002, -d - .002, z - .025))
    P.mark('mk_key', (0, -.034, h / 2 - .068 - .135)); P.col(-w / 2, w / 2, -d, 0, -h / 2, h / 2)


@prop('storage_cabinet', C, dirt=.5, wear=.55)
def storage_cabinet(P):
    g = P.g; w, d, h = .92, .46, 1.88
    g += bx(-w / 2, w / 2, -d / 2 + .02, d / 2, .07, h, T, .006); g += bx(-w / 2 + .02, w / 2 - .02, -d / 2 + .05, d / 2 - .01, 0, .08, K, .003); g += bx(-w / 2 - .004, w / 2 + .004, -d / 2 - .003, d / 2, h, h + .022, T, .006)
    for s in (-1, 1):
        dn = lambda x, z: -.007 * math.exp(-(((x - .12) / .07) ** 2 + ((z - .55) / .09) ** 2)) * (s > 0) - .005 * math.exp(-(((x + .08) / .05) ** 2 + ((z - .28) / .05) ** 2))
        dw = w / 2 - .012; dh = h - .10
        f = grid(12, 22, lambda u, v: ((u - .5) * dw, v * dh, .020 + dn((u - .5) * dw, v * dh) + .0015 * noise.noise((u * 3, v * 5, s))), T); q = shell(f, .018).mat(T)
        q += picture_frame(dw - .10, dh - .12, [(-.006, .0195), (0, .0235), (.006, .0195)], T, back=.004).mv(0, dh / 2, 0)
        for i in range(7):
            q += skin([[(-.11, z0, .0195), (.11, z0, .0195), (.11, z0 + .012, .0195), (-.11, z0 + .012, .0195)] if k == 0 else [(-.105, z0 + .001, .0275), (.105, z0 + .001, .0275), (.105, z0 + .002, .0275), (-.105, z0 + .002, .0275)] for z0 in (dh - .17 - i * .024,) for k in (0, 1)], T)
        g += q.stand().mv(s * (w / 4 + .001), -d / 2 + .02, .085)
        for z in (.25, .95, 1.65): g += lathe([(.007, 0), (.007, .07), (.004, .074)], T, 8, at=(s * (w / 2 + .001), -d / 2 + .010, z))
    # lever handle
    q = plate(rr(.040, .15, .012), .005, B, .0015); q += lathe(prof([('p', .013), ('l', .012, .012), ('b', .010, .003, .006), ('l', 0, .002)]), B, 14, at=(0, .02, .004)); q += tube([(0, .02, .016), (0, -.01, .020), (.002, -.06, .018), (.004, -.09, .021)], [.006, .007, .006, .0075], B, 8, smooth=4); q += plate(circ(.004, 8, (0, -.055)), .001, 'engraving_dark').mv(z=.005)
    g += q.stand().mv(.040, -d / 2 - .002, 1.0)
    g += bx(-.33, -.17, -d / 2 - .0035, -d / 2 - .0015, 1.38, 1.44, 'paper_old', 0); g += letters('SUPPLIES', .018).stand().mv(-.25, -d / 2 - .0040, 1.401)
    P.col(-w / 2, w / 2, -d / 2, d / 2, 0, h + .02)


@prop('filing_cabinet', C, dirt=.5, wear=.55)
def filing_cabinet(P):
    g = P.g; w, d, h = .46, .64, 1.33
    for s in (-1, 1): g += bx(s * w / 2, s * (w / 2 - .012), -d / 2 + .02, d / 2, .05, h, T, .003, 2)
    g += bx(-w / 2, w / 2, d / 2 - .012, d / 2, .05, h, T, .003); g += bx(-w / 2 - .003, w / 2 + .003, -d / 2 + .012, d / 2, h - .012, h + .012, T, .005); g += bx(-w / 2 + .01, w / 2 - .01, -d / 2 + .04, d / 2 - .01, 0, .062, K, .003)
    for i in range(5): z = .055 + i * .312; g += bx(-w / 2 + .010, w / 2 - .010, -d / 2 + .02, -d / 2 + .06, z - .006, z + .010, T, .001)
    lab = ('A - F', 'G - M', 'N - S', 'T - Z')
    for i in range(4):
        z0 = .070 + i * .312; out = .13 if i == 2 else (.012 if i == 0 else 0); y = -d / 2 + .018 - out
        q = panel(w - .030, .292, T, .022, .014, .004, b=.004); g += q.stand().mv(0, y + .004, z0)
        p = plate(rr(.095, .040, .005), .003, B, .001) + bx(-.040, .040, -.013, .013, .0028, .0036, 'paper_old', 0) + letters(lab[3 - i], .011).mv(y=-.0055, z=.0038); g += p.stand().mv(-.04, y - .0045, z0 + .205)
        g += tube([(-.048, 0, 0), (-.046, -.020, .003), (0, -.026, .004), (.046, -.020, .003), (.048, 0, 0)], .0052, B, 8, smooth=4, sec=[(1, 0), (.7, 1.3), (0, 1.8), (-.7, 1.3), (-1, 0), (-.7, -1.3), (0, -1.8), (.7, -1.3)]).mv(-.04, y - .004, z0 + .135)
        g += lathe([(.007, 0), (.0065, .004), (0, .005)], B, 10).stand().mv(.165, y - .004, z0 + .24)
        if out > .05:
            for s in (-1, 1): g += bx(s * (w / 2 - .022), s * (w / 2 - .026), y + .006, y + .30, z0 + .01, z0 + .20, T, .001)
            g += bx(-w / 2 + .024, w / 2 - .024, y + .006, y + .30, z0 + .008, z0 + .012, T, .001); rn = random.Random(2)
            for k in range(11): yy = y + .018 + k * .0115; hh = rn.uniform(.20, .235); g += bx(-w / 2 + .03, w / 2 - .03 , yy, yy + rn.uniform(.002, .006), z0 + .014, z0 + hh, 'paper_old', .0005); x = rn.uniform(-.14, .10); g += bx(x, x + .05, yy, yy + .001, z0 + hh, z0 + hh + .010, 'paper_old', 0)
    P.col(-w / 2, w / 2, -d / 2, d / 2, 0, h + .01)


def dial_(r, P, at): 
    import entrance
    return entrance.dial(r, P, 0, at)


@prop('wall_clock', C, 'wall', dirt=.4, wear=.45)
def wall_clock(P):
    g = P.g; W = 'wood_panel'
    g += lathe(prof([('p', .185), ('l', .188, .006), ('b', .184, .010, .022), ('l', .178, .006), ('c', .152, .022), ('l', .150, .002), ('l', .149, -.028)], seg=5), W, 44, caps=(True, False)).stand(); g += plate(circ(.152, 40), .002, W).stand().mv(y=-.028)
    g += dial_(.145, P, (0, -.031, 0)); g += lathe([(.146, .050), (.152, .056), (.158, .053), (.158, .046)], B, 44, caps=(False, False)).stand()
    g += lathe([(.150, .049), (.10, .056), (.05, .059), (0, .060)], 'glass_clear', 36, caps=(False, False)).stand(); g += lathe([(.006, 0), (.006, .010), (0, .011)], B, 10).rot('Y', 90).mv(.19, -.02, 0)


def easel(h, w):
    q = plate([(-w * .18, 0), (w * .18, 0), (w * .12, h * .72), (-w * .12, h * .72)], .003, 'velvet_black', .0005)
    return q.stand().rot('X', 24).mv(0, h * .43, 0)


def pframe(P, w, h, pr, mat, shape='rect', lean=-10, extra=None):
    if shape == 'oval': o = [(w / 2 * cos(a), h / 2 * sin(a)) for a in np.linspace(0, tau, 36, endpoint=False)]
    elif shape == 'arch': o = [(a, b - h / 2) for a, b in lancet(w, h, 0, 0, 9)]
    else: o = rect(-w / 2, w / 2, -h / 2, h / 2)
    f = sweep(o, pr, mat, back=.003); ex = pr[-1][0]
    ph = plate(o, .001, 'photo_old').mv(z=.004); ph.fit_uv(0, 1); f += ph; f += plate(o, .0012, 'glass_clear').mv(z=.0062); f += plate([(a * 1.02, b * 1.02) for a, b in o], .003, 'velvet_black').mv(z=.0005)
    if extra: f += extra(w, h, ex)
    lo = f.v[:, 1].min(); f.mv(y=-lo); H = f.v[:, 1].max(); g = f.stand().rot('X', lean); g += easel(H, w + 2 * ex); g.ground(); P.g += g.mv(0, -.03, 0); P.note = {'photo_m': [w, h], 'photo_uv': '0..1, v up'}


@prop('photo_frame_a', C, dirt=.4, wear=.4, floor_dirt=0)
def photo_frame_a(P):
    ex = lambda w, h, e: rosette(.012, .009, B, 6, at=(0, h / 2 + e * .7, .010)) + leaf(.05, .022, B, .2).rot('Z', 75).mv(-.006, h / 2 + e * .7, .009) + leaf(.05, .022, B, .2).rot('Z', -75).mv(.006, h / 2 + e * .7, .009)
    pframe(P, .13, .175, [(-.003, .007), (0, .010), (.005, .009), (.010, .014), (.016, .013), (.019, .007), (.019, 0)], B, 'oval', extra=ex)


@prop('photo_frame_b', C, dirt=.4, wear=.5, floor_dirt=0)
def photo_frame_b(P): pframe(P, .15, .22, [(-.003, .007), (0, .011), (.006, .012), (.010, .008), (.018, .010), (.024, .016), (.030, .013), (.030, 0)], 'wood_panel', 'arch')


@prop('photo_frame_c', C, dirt=.45, wear=.5, floor_dirt=0)
def photo_frame_c(P):
    def ex(w, h, e):
        q = Geo()
        for sx in (-1, 1):
            for sy in (-1, 1): q += plate(foil(4, .013, 5, 45), .003, B, .001).mv(sx * (w / 2 + e * .5), sy * (h / 2 + e * .5), .0125)
        return q
    pframe(P, .20, .15, [(-.003, .007), (0, .010), (.004, .0125), (.022, .0125), (.026, .009), (.026, 0)], 'wood_oak', 'rect', extra=ex)


def crumple(r, seed):
    g = ball(r, 'paper_old', 14, rings=9); off = seed * 3.3
    g.v = np.array([p * (.92 + .5 * noise.noise(Vector(p) * (2.4 / r) + Vector((off, 0, 0))) + .5 * abs(noise.noise(Vector(p) * (1.7 / r) + Vector((0, off, 0))))) for p in g.v]); return g.box_uv()


@prop('wastebasket', C, angle=26, dirt=.45, wear=.55)
def wastebasket(P):
    g = P.g; h = .30; f = lambda t, z, r: r * (1 + .010 * cos(3 * t + 1) * z / h) - .010 * math.exp(-((t - 4.4) / .25) ** 2 - ((z - .19) / .05) ** 2)
    g += lathe([(.0, .012), (.104, .012), (.108, .010), (.110, 0), (.114, 0), (.114, .012), (.113, .018), (.125, .10), (.127, .103), (.128, .108), (.142, .215), (.145, .218), (.146, .223), (.153, .290), (.158, .294), (.159, .300), (.156, .304), (.151, .301), (.150, .290), (.110, .020), (0, .018)], T, 36, caps=(False, False), rfn=f)
    rn = random.Random(5)
    for i, (x, y, z) in enumerate(((0, 0, .06), (.05, .04, .10), (-.05, .03, .11), (.01, -.06, .12), (.05, -.03, .19), (-.055, -.03, .20), (.0, .06, .21), (.015, .0, .27))): g += crumple(rn.uniform(.040, .052), i).mv(x, y, z)
    g += crumple(.036, 11).mv(.21, -.07, .032); P.col(-.14, .14, -.14, .14, 0, .30)


@prop('mug', C, dirt=.4, wear=.4, floor_dirt=0)
def mug(P):
    g = P.g
    g += lathe([(0, .004), (.030, .004), (.032, 0), (.036, .0), (.038, .004), (.0395, .012), (.040, .088), (.0408, .092), (.0400, .0955), (.0380, .0955), (.0368, .092), (.036, .016), (.030, .010), (0, .009)], 'ceramic', 32, caps=(False, False))
    g += tube([(.038, 0, .078), (.056, 0, .080), (.069, 0, .064), (.068, 0, .040), (.054, 0, .024), (.038, 0, .022)], .0052, 'ceramic', 10, smooth=5, sec=[(cos(a) * .8, sin(a) * 1.35) for a in np.linspace(0, tau, 10, endpoint=False)])
    g += lathe([(.0367, .055), (0, .0555)], 'engraving_dark', 28, caps=(False, False)); g += torus(.0369, .0007, 'leather_old', 28, 4, (0, 0, .0562))      # cold coffee and its tide line


@prop('intercom_box', C, 'wall', dirt=.5, wear=.55)
def intercom_box(P):
    g = P.g; w, h = .20, .30
    g += plate(rr(w + .02, h + .02, .012), .010, 'wood_panel', .003).stand(); g += skin([[(a, -y, b) for a, b in rr(w - q, h - q, .014)] for q, y in ((0, .008), (0, .046), (.006, .052), (.012, .054))], B)
    sp = [circ(.060, 30, (0, .062))] + [[(-hw, .062 + y - .0032), (hw, .062 + y - .0032), (hw, .062 + y + .0032), (-hw, .062 + y + .0032)] for y in np.arange(-.044, .045, .011) for hw in (sqrt(max(.0001, .050 ** 2 - y * y)),)]
    g += plate(circ(.056, 28, (0, .062)), .001, 'velvet_black').stand().mv(y=-.0535); g += plate(sp, .006, B, .0012).stand().mv(y=-.054); g += sweep(circ(.060, 32, (0, .062)), [(-.001, .0), (.0, .007), (.003, .009), (.006, .006), (.006, 0)], B, back=0).stand().mv(y=-.053)
    for i, t in enumerate(('OFFICE', 'HALL', 'CHAPEL', 'CRYPT')):
        x = -.045 if i % 2 == 0 else .045; z = -.045 - (i // 2) * .055
        g += lathe(prof([('p', .012), ('l', .012, .003), ('l', .0085, .001), ('l', .008, .006), ('b', .004, .002, .002), ('l', 0, .001)]), 'ceramic' if i < 3 else 'iron_rust', 16).stand().mv(x, -.054, z)
        g += bx(x - .030, x + .030, -.0552, -.0538, z - .031, z - .017, 'paper_old', 0); g += letters(t, .0085).stand().mv(x, -.0555, z - .0285)
    for sx in (-1, 1):
        for sz in (-1, 1): g += screw(.004, B, 30 * sx + sz * 17).stand().mv(sx * (w / 2 - .014), -.0538, sz * (h / 2 - .014))
    g += lathe([(.004, 0), (.0035, .003), (0, .004)], 'bulb_warm', 10).stand().mv(0, -.054, -.045); g += tube([(0, -.012, h / 2), (0, -.012, h / 2 + .16)], .006, K, 8); P.mark('mk_speaker', (0, -.06, .062))


@prop('space_heater', C, dirt=.5, wear=.5)
def space_heater(P):
    g = P.g
    g += lathe(prof([('p', .11), ('l', .115, .004), ('b', .112, .006, .014), ('c', .03, .035), ('l', .022, .01), ('l', .020, .05)]), K, 28); c = (0, 0, .30)
    b = lathe([(.030, -.075), (.06, -.070), (.11, -.045), (.155, -.002), (.170, .018), (.176, .022), (.178, .017), (.165, -.008), (.12, -.055), (.07, -.080), (.032, -.086), (.0, -.086)], T, 36, caps=(False, False)); k = len(b.f)
    b2 = lathe([(.0, -.070), (.055, -.066), (.105, -.041), (.150, .000), (.170, .019)], B, 36, caps=(False, False)); b2.flip() if b2.normals()[0][2] < 0 else None; b += b2
    b += lathe([(.020, -.07), (.022, -.045), (.018, -.04), (.018, .02), (.012, .028), (0, .030)], 'ceramic', 16, caps=(False, False))
    b += tube([(.0205 * cos(t), .0205 * sin(t), -.036 + .052 * t / (tau * 11)) for t in np.linspace(0, tau * 11, 150)], .0016, 'iron_rust', 4)
    for r_, z in ((.172, .024), (.12, .052), (.065, .066)): b += torus(r_, .0024, B, 36, 5, (0, 0, z))
    for i in range(10): b += tube([(.030 * cos(a), .030 * sin(a), .071) if q == 0 else (r_ * cos(a), r_ * sin(a), z) for a in (tau * i / 10,) for q, (r_, z) in enumerate(((.03, .07), (.065, .0665), (.12, .0525), (.173, .024)))], .0018, B, 5, smooth=3)
    b += torus(.030, .0022, B, 16, 5, (0, 0, .071)); b += tube([(-.04, .13, -.030), (-.035, .17, -.035), (.035, .17, -.035), (.04, .13, -.030)], .004, K, 6, smooth=4)
    g += b.rot('X', 78).mv(*c)
    for s in (-1, 1): g += tube([(s * .018, 0, .11), (s * .11, .0, .15), (s * .180, 0, .24), (s * .182, 0, .30)], [.008, .007, .006], K, 8, smooth=4) + lathe(prof([('p', .010), ('l', .012, .008), ('l', .008, .003)]), K, 10).rot('Y', 90 * s).mv(s * .176, 0, .30)
    g += tube([(0, .09, .02), (.02, .16, .006), (.12, .20, .005), (.20, .16, .005), (.26, .22, .005)], .004, 'rope', 6, smooth=5)
    P.light((0, -.10, .32)); P.col(-.18, .18, -.12, .12, 0, .48); P.note = {'glow': 'the coil uses iron_rust (cold); give it an emissive override when switched on'}


if __name__ == '__main__': main(C)
