import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proplib import *
from parts import *
from maintenance import rivet, handwheel
C = 'mechanism'; B = 'brass_aged'; K = 'iron_black'; W = 'wood_oak'; RU = 'iron_rust'


def wrap(g, rz, z, e=.001):
    """Bend flat XY lettering round a turned body (front = -Y); rz(z) = radius there."""
    o = []
    for x, y, h in g.v:
        zz = z + y; r = rz(zz) + e + h; a = x / rz(z); o.append((r * sin(a), -r * cos(a), zz))
    g.v = np.array(o); return g


@prop('bell_frame', C, dirt=.5, wear=.5, floor_dirt=.4)
def bell_frame(P):
    g = P.g; zp = 1.98   # swing axis height
    # ---- cast bell, 1.2 m across the mouth
    out = [(.600, 0), (.602, .015), (.592, .055), (.560, .110), (.520, .170), (.470, .260), (.430, .360), (.398, .470), (.374, .580), (.356, .680), (.342, .760), (.330, .810), (.305, .848), (.255, .875), (.18, .892), (.09, .900), (0, .902)]
    ou = spline(out, 3); rz_ = lambda z: float(np.interp(z, ou[:, 1], ou[:, 0])); bz = [(.085, .010), (.100, .006), (.195, .008), (.205, .008), (.700, .007), (.712, .007), (.800, .007)]
    pr = []
    zs = sorted(set([float(p[1]) for p in ou] + [z + d for z, a in bz for d in (-.006, -.003, 0, .003, .006)] + [.62, .66]))
    for z in zs: pr.append((rz_(z) + max([a * max(0, 1 - (abs(z - c) / .006) ** 2) for c, a in bz] + [0]), z))
    pr[-1] = (0, pr[-1][1]); inn = [(.0, .845), (.17, .840), (.265, .815), (.300, .760), (.318, .660), (.340, .540), (.372, .400), (.410, .290), (.455, .190), (.500, .110), (.545, .045), (.575, .008)]
    b = lathe(inn + pr, B, 64, caps=(False, False), rfn=lambda t, z, r: r * (1 + .0025 * sin(3 * t + z * 5)))
    b += wrap(letters('LET NO ONE LEAVE UNMOURNED', .052, B, space=.16), rz_, .625, .0015) + wrap(letters('LET NO ONE LEAVE UNMOURNED', .052, 'engraving_dark', space=.16).sc(1.0), rz_, .6225, .0006)
    b += wrap(letters('BELLWETHER FOUNDRY   1911', .034, B, space=.12), rz_, .140, .0020)
    for i in range(24): a = i * 15; l = leaf(.062, .042, B, .02, 3, 2, 5, rib=.08).stand().rot('X', -7).mv(0, -rz_(.735) - .002, .722); b += l.rot('Z', a)
    c = plate(foil(4, .085, 7, 45), .008, B, .003) + plate(foil(4, .048, 6, 0), .007, B, .002).mv(z=.007); b += c.stand().rot('X', 13).mv(0, -rz_(.42) - .001, .42)
    zb = zp - .16 - .902 - .055       # mouth height
    b.mv(z=zb)
    zc = zb + .895                     # canons (loops) + headstock
    b += lathe(prof([('p', .10), ('c', .06, .03), ('l', .055, .06)]), B, 20, at=(0, 0, zc - .01))
    for a in range(0, 360, 60): b += tube([(.045, 0, zc + .02), (.13, 0, zc + .02), (.165, 0, zc + .07), (.13, 0, zc + .115), (.045, 0, zc + .105)], [.022, .024, .024, .024, .020], B, 8, smooth=3).rot('Z', a)
    hs = bx(-.60, .60, -.085, .085, zp - .11, zp + .10, W, .014, 0); k = np.abs(hs.v[:, 0]) > .5; hs.v[k, 2] = np.where(hs.v[k, 2] > zp, hs.v[k, 2] - .045, hs.v[k, 2] + .035); b += hs
    for x in (-.40, -.14, .14, .40): b += bx(x - .024, x + .024, -.093, .093, zp - (.118 if abs(x) < .2 else .108), zp + .108 - (.010 if abs(x) > .2 else 0), K, .004, 1); b += many(lathe([(.016, 0), (.016, .016)], K, 6), [(x, -.05, zp + .104), (x, .05, zp + .104)])
    for x in (-.14, .14):
        for y in (-.05, .05): b += tube([(x, y, zp - .12), (x * .85, y * .9, zc + .07)], .011, K, 7)
    b += tube([(-.82, 0, zp), (-.55, 0, zp)], .030, K, 14) + tube([(.55, 0, zp), (.96, 0, zp)], .030, K, 14)
    # rope wheel
    xw = .76; w = torus(.52, .020, W, 48, 8).sc(1, 1, 1.0) + torus(.545, .010, K, 48, 6, (0, 0, .020)) + torus(.545, .010, K, 48, 6, (0, 0, -.020)) + torus(.30, .013, W, 32, 6)
    for i in range(8): w += tube([(.05, 0, 0), (.52, 0, 0)], [.022, .016], W, 6).rot('Z', 45 * i)
    w += lathe([(.07, -.035), (.075, -.03), (.075, .03), (.07, .035)], K, 18); b += w.rot('Y', 90).mv(xw, 0, zp)
    P.sub('bell', b, (0, 0, zp), 'swings about local X (Godot); pivot on the gudgeon axis; +/- 60 degrees is safe inside the frame')
    cl = tube([(0, 0, zb + .84), (0, 0, zb + .30), (0, 0, zb + .10)], [.018, .022, .030], K, 10) + ball(.075, K, 18, at=(0, 0, zb + .075), sz=1.15) + lathe([(.028, 0), (.03, .05), (.012, .09)], K, 12).rot('X', 180).mv(0, 0, zb + .0) + torus(.035, .012, K, 14, 6).rot('X', 90).mv(0, 0, zb + .845)
    P.sub('clapper', cl, (0, 0, zb + .845), 'swings about local X (Godot); parent it to "bell" at runtime')
    # ---- riveted iron A-frames
    def beam(p0, p1, w=.10, t=.012, d=.09):
        p0 = np.array(p0, float); p1 = np.array(p1, float); L = np.linalg.norm(p1 - p0); s = bx(-w / 2, w / 2, -t / 2, t / 2, 0, L, K, .002, 2) + bx(-w / 2, -w / 2 + t, -d / 2, d / 2, 0, L, K, .003, 2) + bx(w / 2 - t, w / 2, -d / 2, d / 2, 0, L, K, .003, 2)
        return s, p0, (p1 - p0) / L
    def lay(p0, p1, face, **kw):
        s, p, d = beam(p0, p1, **kw); f = np.array(face, float); u = np.cross(d, f); u /= np.linalg.norm(u); f = np.cross(u, d); M = np.eye(4); M[:3, 0] = -u; M[:3, 1] = f; M[:3, 2] = d; M[:3, 3] = p; return s.xf(M)
    for s in (-1, 1):
        x = s * .90
        for sy in (-1, 1): g += lay((x, sy * .62, .10), (x, sy * .10, zp - .07), (1, 0, 0))
        g += lay((x, -.46, .62), (x, .46, .62), (1, 0, 0), w=.08)
        g += lay((x, -.78, .05), (x, .78, .05), (1, 0, 0), w=.10, d=.16)
        gp = [(-.20, -.10), (.20, -.10), (.15, .10), (.12, .145), (-.12, .145), (-.15, .10)]; q = plate(gp, .014, K, .003).mv(z=-.007).stand().rot('Z', 90); g += q.copy().mv(x - s * .048, 0, zp - .10) + q.mv(x + s * .048, 0, zp - .10)
        for yy, zz in ((-.13, -.06), (.13, -.06), (-.11, .05), (.11, .05)): g += many(rivet(.013).stand().rot('Z', 90 * s), [(x + s * .056, yy, zp - .10 + zz)])
        # plummer block
        bl = plate([(-.12, 0), (.12, 0), (.12, .022), (.062, .030)] + [(.062 * cos(t), .055 + .062 * sin(t)) for t in np.linspace(0, pi, 12)] + [(-.062, .030), (-.12, .022)], .11, K, .005).mv(z=-.055).stand().rot('Z', 90); g += bl.mv(x, 0, zp - .057) + many(lathe([(.014, 0), (.014, .018)], RU, 6), [(x, -.095, zp - .038), (x, .095, zp - .038)]) + lathe([(.012, 0), (.012, .02), (.006, .03)], B, 8, at=(x, 0, zp + .06))
        for sy in (-1, 1):
            gs = plate([(0, 0), (.26, 0), (.045, .26), (0, .22)], .010, K, .002).stand().rot('Z', 90); gs = gs if sy > 0 else gs.sc(1, -1, 1); g += gs.sc(1, -1, 1).mv(x + s * .052, sy * .74, .10)
            for q in ((.06, .15), (.13, .15), (.10, .25)): g += rivet(.011).stand().rot('Z', 90 * s).mv(x + s * .062, sy * (.74 - q[0]), q[1])
            g += many(lathe([(.020, 0), (.020, .018), (.010, .020), (.010, .04)], RU, 6), [(x - s * .055, sy * .70, .10)])
    for sy in (-1, 1): g += lay((-.90, sy * .70, .05), (.90, sy * .70, .05), (0, 1, 0), w=.10, d=.12)
    for a, b_ in (((-.86, .54, .30), (.86, .54, .30)),): g += lay(a, b_, (0, 1, 0), w=.06, d=.05)
    for d in (1, -1): g += bx(-1.02, 1.02, .555, .565, -.022, .022, K, .002, 0).rot('Y', d * 26).mv(0, 0, .62)
    # bell rope over the wheel
    rp = [(xw, -.545 * cos(t), zp + .545 * sin(t)) for t in np.linspace(pi * .55, 0, 10)] + [(xw, -.547, zp - .5), (xw + .01, -.55, .70), (xw, -.56, .30), (xw - .06, -.60, .02)]; g += tube(rp, .013, 'rope', 8, smooth=2) + tube([(xw - .06 + .11 * cos(a), -.72 + .11 * sin(a), .018 + a * .004) for a in np.linspace(1.4, tau * 1.8, 30)], .013, 'rope', 7)
    g += lathe(prof([('p', .014), ('v', [(.026, .05), (.030, .12), (.026, .12), (.014, .05)])]), 'carpet_runner', 12, at=(xw + .01, -.55, .80))
    P.col(-.98, -.82, -.75, .75, 0, 2.05); P.col(.82, .98, -.75, .75, 0, 2.05); P.col(-.60, .60, -.60, .60, zb, zb + .9); P.mark('mk_strike', (0, -.58, zb + .10)); P.note = {'bell_mouth_diameter': 1.2, 'mouth_height': round(zb, 3)}


@prop('memorial_mechanism', C, dirt=.45, wear=.5)
def memorial_mechanism(P):
    g = P.g; w, d, h = 1.24, .52, 1.74
    g += rloft(w, d, prof([('p', .03), ('l', .03, .09), ('o', .0, .04), ('b', .0, .008, .014), ('l', -.008, .006)]), W); z0 = .14
    for sx in (-1, 1):
        for sy in (-1, 1): g += sqturn(prof([('p', .038), ('l', .038, .10), ('o', .030, .02), ('l', .030, h - z0 - .38), ('b', .031, .008, .016), ('l', .038, .02), ('l', .038, .10)]), W, at=(sx * (w / 2 - .042), sy * (d / 2 - .042), z0))
    g += bx(-w / 2 + .04, w / 2 - .04, d / 2 - .04, d / 2 - .02, z0, h - .12, 'wood_panel', .002, 2)
    for s in (-1, 1): g += plate([[(-.18, 0), (.18, 0), (.18, 1.36), (-.18, 1.36)], cusped(.13, 1.12, -.085, .12, 5), cusped(.13, 1.12, .085, .12, 5)], .016, W, .004).stand().rot('Z', 90 * s).mv(s * (w / 2 - .035), 0, z0) + bx(s * (w / 2 - .045), s * (w / 2 - .055), -.18, .18, z0, 1.5, 'wood_panel', 0, 2)
    # brass movement plates
    yp = .06; g += bx(-w / 2 + .075, w / 2 - .075, yp, yp + .012, z0 + .06, 1.42, K, .003, 2)
    o = [[(-.53, 0), (.53, 0), (.53, .16), (-.53, .16)]] + [foil(4, .050, 7, 45, (x, .08)) for x in (-.42, -.28, -.14, 0, .14, .28, .42)]; g += plate(o, .012, B, .003).stand().mv(0, -.160, z0 + .02)
    for x in (-.47, .47): g += tube([(x, -.16, z0 + .05), (x, yp, z0 + .05)], .014, B, 10)
    # meshing train
    yg = -.045; n = {'a': 48, 'b': 30, 'c': 20}; md = .0056; r = {k: v * md for k, v in n.items()}; th = .0122
    ca = np.array([-.20, .78]); d1 = radians(28); cb = ca + (r['a'] + r['b'] - th) * np.array([cos(d1), sin(d1)]); d2 = radians(82); cc = cb + (r['b'] + r['c'] - th) * np.array([cos(d2), sin(d2)])
    pB, pC = tau / n['b'], tau / n['c']; ra = d1; rb = d1 + pi + pB / 2; s_ = ((rb - d2 + pB / 2) % pB) - pB / 2; rc = d2 + pi - s_ * (r['b'] - th / 2) / (r['c'] - th / 2) + pC / 2

    def gear(rr_, nn, rot, t, sp, y, c, name=None, hub=.16):
        q = plate(gear2d(rr_, nn, th, .05, sp), t, B, .0014); q += lathe(prof([('p', rr_ * hub), ('l', rr_ * hub, t + .012), ('c', rr_ * hub * .6, .010)]), B, 18, at=(0, 0, -.006)) + lathe([(.011, -.10), (.011, t + .04), (.007, t + .048)], K, 12)
        for i in range(sp): a = tau * (i) / sp; q += rivet(.006, B).mv(rr_ * .80 * cos(a), rr_ * .80 * sin(a), t)
        q.rot('Z', math.degrees(rot)).stand(); at = (c[0], y, c[1]); q.mv(*at)
        if name: P.sub(name, q, at, 'turns about local Z (Godot); %d teeth' % nn)
        return q
    gear(r['a'], n['a'], ra, .016, 6, yg, ca, 'gear_a'); gear(r['b'], n['b'], rb, .016, 5, yg, cb, 'gear_b'); gear(r['c'], n['c'], rc, .016, 4, yg, cc, 'gear_c')
    for c_, y in ((ca, yg), (cb, yg), (cc, yg)): g += lathe(prof([('p', .030), ('l', .030, .006), ('l', .020, .003), ('l', .018, .01)]), B, 14).stand().mv(c_[0], yp, c_[1])
    # fixed wheels behind, pinned knell drum, fly
    for (x, z, rr_, nn, sp) in ((-.40, 1.13, .135, 30, 5), (.40, .62, .16, 36, 5), (-.44, .46, .10, 22, 4)): q = plate(gear2d(rr_, nn, None, .06, sp), .010, B, .001) + lathe([(.02, -.05), (.02, .03)], K, 12); g += q.stand().mv(x, .035, z)
    dr = lathe([(.070, 0), (.074, .004), (.074, .036), (.066, .040), (.066, .36), (.074, .364), (.074, .396), (.070, .40)], B, 28); rn = random.Random(7)
    for i in range(46): a = rn.random() * tau; dr += lathe([(.0026, 0), (.0022, .011)], K, 4, caps=(False, True)).rot('Y', 90).mv(.066, 0, .055 + .0145 * rn.randint(0, 20)).rot('Z', math.degrees(a))
    g += dr.rot('Y', 90).mv(-.12, -.02, .36)
    for i in range(14): x = -.065 + i * .021; g += bx(x - .006, x + .006, -.150, -.088, .352, .357, K, .001, 1)
    g += bx(-.10, .24, -.165, -.145, .338, .356, B, .003, 0) + tube([(-.16, -.02, .36), (.34, -.02, .36)], .011, K, 10)
    # seven nights: enamel discs on an arc, the last one blank
    num = ('I', 'II', 'III', 'IV', 'V', 'VI', '')
    arc = [(-.02 + .47 * cos(radians(150 - i * 20)), .98 + .47 * sin(radians(150 - i * 20))) for i in range(7)]
    ap = [(-.02 + q * cos(radians(a)), .98 + q * sin(radians(a))) for q, aa in ((.51, np.linspace(158, 22, 18)), (.43, np.linspace(22, 158, 18))) for a in aa]; g += plate(ap[::-1], .008, B, .002).stand().mv(0, -.165, 0) 
    for i, (x, z) in enumerate(arc): c = lathe(prof([('p', .029), ('l', .029, .003), ('l', .026, .003), ('l', 0, .0005)]), 'ceramic' if i < 6 else 'engraving_dark', 22) + (letters(num[i], .017).mv(0, -.0085, .0070) if num[i] else Geo()) + torus(.029, .0028, B, 22, 5, (0, 0, .004)); g += c.stand().mv(x, -.173, z)
    for x in (-.40, .36): g += tube([(x, -.165, 1.17 if x < 0 else 1.17), (x, yp, 1.17)], .008, B, 8)
    # three small bells with hammers on the headrail
    for i, (x, k) in enumerate(((-.20, 1.0), (.0, .82), (.18, .68))):
        bl = lathe([(.060, 0), (.061, .004), (.050, .022), (.040, .050), (.034, .070), (.022, .082), (0, .086)], B, 24, caps=(False, False)); bl = shell(bl if bl.normals()[:, 2].mean() > 0 else bl.flip(), .004); bl += tube([(0, 0, .08), (0, 0, .12)], .006, K, 6); g += bl.sc(k).mv(x, -.02, 1.52 - .115 * k + .015); g += tube([(x + .085 * k, -.02, 1.52), (x + .088 * k, -.02, 1.46), (x + .070 * k, -.02, 1.42)], .004, K, 6, smooth=3) + ball(.012, K, 8, at=(x + .070 * k, -.02, 1.415))
    g += bx(-w / 2 + .08, w / 2 - .08, -.04, .06, 1.52, 1.55, W, .004, 0)
    # head: cornice, cresting, plaque
    g += rloft(w, d, prof([('p', -.004), ('l', .0, .004), ('l', .0, .07), ('b', 0, .008, .016), ('c', .040, .040), ('b', .040, .008, .016), ('l', .03, .005)]), W, (0, 0, h - .13))
    for i in range(9): g += plate([lancet(.115, .105, 0, 0, 4), foil(3, .026, 4, 90, (0, .042))], .012, W, .002).stand().mv(-.52 + i * .13, -d / 2 - .012, h + .018)
    g += (plate([(-.17, -.026), (.17, -.026), (.185, 0), (.17, .026), (-.17, .026), (-.185, 0)], .004, B, .001) + letters('SEVEN NIGHTS', .024).mv(0, -.012, .0043)).stand().mv(0, -d / 2 - .001, h - .088)
    g += bx(-w / 2 + .075, w / 2 - .075, -d / 2 + .025, -d / 2 + .055, z0, z0 + .05, W, .004, 0)
    # crank on the right-hand side
    xc, yc, zc = w / 2 + .012, -.02, .62; g += lathe(prof([('p', .060), ('l', .060, .006), ('b', .054, .004, .008), ('l', .030, .004), ('l', .026, .016)]), B, 24).rot('Y', 90).mv(w / 2 - .028, yc, zc)
    cr = lathe([(.022, 0), (.024, .004), (.024, .030), (.020, .034)], K, 16) + plate([(-.017, -.024), (.017, -.024), (.012, .20), (-.012, .20)], .014, K, .004).mv(z=.010) + lathe([(.018, .008), (.018, .028)], K, 14, at=(0, .20, 0)) + lathe(prof([('p', .009), ('l', .009, .012), ('v', [(.017, .02), (.019, .035), (.014, .035), (.016, .012), (0, .006)])]), 'wood_panel', 14, at=(0, .20, .024))
    P.sub('crank', cr.rot('X', 90).rot('Z', 90).mv(xc, yc, zc), (xc, yc, zc), 'turns about local X (Godot); handle points up as modelled')
    P.light((0, -.10, 1.35)); P.mark('mk_relic', (0, -.10, h + .04)); P.col(-w / 2 - .03, w / 2 + .03, -d / 2 - .03, d / 2, 0, h)


if __name__ == '__main__': main(C)
