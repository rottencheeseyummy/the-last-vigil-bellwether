import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proplib import *
from parts import *
C = 'exterior'; SW = 'stone_wall'; SC = 'stone_carved'; SL = 'slate_ancient'; K = 'iron_black'; B = 'brass_aged'; IN = 'engraving_dark'


def finial(h, r, mat=SC, seg=8):
    """Crocketed stone finial."""
    g = lathe(prof([('p', r * .7), ('l', r * .7, h * .12), ('b', r * .7, r * .5, h * .08), ('v', [(r * .45, h * .16), (r * .35, h * .16)]), ('b', r * .4, r * .75, h * .16), ('v', [(r * .45, h * .10), (r * .30, h * .12), (0, h * .10)])], seg=2), mat, seg)
    for i in range(4): g += leaf(h * .22, r * .9, mat, .7, 2, 2, 4).rot('X', 70).mv(0, r * .35, h * .50).rot('Z', 90 * i + 45)
    return g


def coping(p0, p1, w, d, mat=SC, crockets=0):
    """Raking coping stone between two points in the XZ plane, y centred at 0 with depth d."""
    p0 = np.array(p0, float); p1 = np.array(p1, float); L = np.linalg.norm(p1 - p0); a = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    g = skin([[(x, y, z) for y, z in ((-d / 2, 0), (d / 2, 0), (d / 2, w * .5), (d * .12, w), (-d * .12, w), (-d / 2, w * .5))] for x in np.linspace(0, L, max(2, int(L / 1.2)))], mat); g.box_uv(0)
    for i in range(crockets): g += leaf(w * 1.5, w * 1.1, mat, .8, 2, 2, 4).rot('X', 60).rot('Z', -90).mv((i + .6) / (crockets + .2) * L, 0, w * .8)
    return g.rot('Y', -a).mv(p0[0], 0, p0[1])


@prop('gate_pillar', C, dirt=.55, wear=.35, wet=.15, jitter=.004, floor_dirt=.5)
def gate_pillar(P):
    g = P.g; w = .86; rn = random.Random(3)
    g += rloft(w + .16, w + .16, prof([('p', 0), ('l', 0, .42), ('c', -.05, .05), ('l', -.055, .02)]), SC, (0, 0, -.15)); z = .34
    for i in range(6):      # ashlar courses with worn arrises
        h = .33 if i % 2 else .37; e = .0 if i % 2 else .012
        for sx in (-1, 1):
            for sy in (-1, 1): g += bx(sx * (w / 2 + e + rn.uniform(-.004, .004)), sx * .002, sy * (w / 2 + e + rn.uniform(-.004, .004)), sy * .002, z + .006, z + h - .006, SW, .016, 0)
        g += bx(-w / 2 + .02, w / 2 - .02, -w / 2 + .02, w / 2 - .02, z - .01, z + h, SC, 0); z += h
    g += rloft(w, w, prof([('p', -.01), ('b', .0, .022, .05), ('c', .075, .07), ('l', .085, .05), ('b', .08, .014, .03), ('l', .06, .02)]), SC, (0, 0, z - .005)); z += .21
    for i in range(4):      # gablets with quatrefoils
        a = plate([(-.42, 0), (.42, 0), (.42, .06), (0, .48), (-.42, .06)], .10, SC, .012) + plate([foil(4, .115, 7, 45, (0, .16)), foil(4, .085, 6, 45, (0, .16))], .03, SC, .006).mv(z=.095); a += tube([(-.44, .07, .06), (0, .505, .06)], .035, SC, 6) + tube([(.44, .07, .06), (0, .505, .06)], .035, SC, 6)
        g += a.stand().mv(0, -w / 2 + .06, z).rot('Z', 90 * i)
    g += skin([[(-a, -a, zz), (a, -a, zz), (a, a, zz), (-a, a, zz)] for a, zz in ((.42, z), (.40, z + .06), (.16, z + .60), (.15, z + .62), (.12, z + .64))], SC); g += finial(.62, .13, SC, 12).mv(0, 0, z + .62)
    for sx in (-1, 1):
        for sy in (-1, 1): g += finial(.34, .055, SC, 8).mv(sx * .40, sy * .40, z - .01)
    pl = plate([(-.27, -.13), (.27, -.13), (.27, .13), (-.27, .13)], .018, B, .005) + letters('BELLWETHER', .060).mv(0, .035, .0184) + letters('MEMORIAL HOUSE', .036).mv(0, -.035, .0184) + letters('1911', .028).mv(0, -.095, .0184); g += pl.stand().mv(0, -w / 2 - .012, 1.52)
    for zz in (.62, 1.95): g += bx(w / 2, w / 2 + .05, -.03, .03, zz - .035, zz + .035, K, .006) + tube([(w / 2 + .075, 0, zz - .05), (w / 2 + .075, 0, zz + .07)], .018, K, 10) + torus(.026, .012, K, 12, 6, (w / 2 + .075, 0, zz))
    P.col(-w / 2 - .06, w / 2 + .06, -w / 2 - .06, w / 2 + .06, 0, z + .5); P.note = {'hinge_pins': 'gate pins on the +X side at x=%.2f, y=0.62 and 1.95; rotate/mirror for the other pillar; foundation runs 0.15 m below ground' % (w / 2 + .075)}


class Facade:
    def __init__(s, g): s.g = g; s.n = 0

    def window(s, x, z, w, h, yf, n=2, lit=0, dep=.30, hood=True, rz=0):
        """Traceried window for a rectangular-with-pointed-head opening; returns the outline of the hole."""
        k = .92; o = lancet(w, h, x, z, 7, k); hole = o; g = Geo(); hw = w / 2
        fr = [lancet(w + .02, h + .01, 0, -.005, 7, k)]; m = .075; cw = (w - .10 - m * (n - 1)) / n; rise = sqrt((w * k) ** 2 - (w * k - hw) ** 2); sp = h - rise
        panes = []
        for i in range(n):
            cx = -w / 2 + .05 + cw / 2 + i * (cw + m); lh = sp + cw * (.55 if n < 3 else (.75 if i != 1 else .95)); fr.append(cusped(cw, lh, cx, .06, 3)); panes.append((cx, cw, lh))
        r = min(cw * .52, rise * .30) if n > 1 else 0
        if r > .05: fr.append(foil(4, r, 5, 45, (0, h - rise * (.40 if n == 2 else .36) - r * .2)))
        t = plate(fr, .12, SC, .02); g += t.mv(z=-.5 * .12)
        for i, (cx, cw_, lh) in enumerate(panes):
            ml = 'bulb_warm' if (lit >> i) & 1 else 'glass_frosted'; q = plate([(cx - cw_ / 2 - .01, .05), (cx + cw_ / 2 + .01, .05), (cx + cw_ / 2 + .01, lh + .05), (cx - cw_ / 2 - .01, lh + .05)], .01, ml); g += q.mv(z=-.03)
            nb = max(2, int(lh / .42))
            for j in range(1, nb): g += bx(cx - cw_ / 2, cx + cw_ / 2, .06 + lh * j / nb - .008, .06 + lh * j / nb + .008, -.022, -.004, K, 0)
            g += bx(cx - .008, cx + .008, .06, lh, -.022, -.004, K, 0)
        if r > .05: g += plate(circ(r * 1.05, 10, (0, h - rise * (.40 if n == 2 else .36) - r * .2)), .01, 'bulb_warm' if lit else 'glass_frosted').mv(z=-.03)
        g += plate([lancet(w + .04, h + .04, 0, -.02, 6, k)], .01, IN).mv(z=-.16)
        g.stand().mv(x, yf + dep, z)
        # moulded surround, sill and hood
        pts = lancet(w, h, 0, 0, 7, k); q = sweep(pts, [(-.002, -.10), (.0, .03), (.05, .055), (.10, .05), (.13, .02), (.13, -.02)], SC, back=.0)
        g += q.stand().mv(x, yf, z); g += bx(x - hw - .22, x + hw + .22, yf - .14, yf + .10, z - .16, z, SC, .03, 0)
        if hood:
            hp = pts[2:]; q = sweep(np.array(hp), [(.15, .0), (.15, .08), (.20, .12), (.25, .10), (.26, .0)], SC, closed=False, back=-.15); g += q.stand().mv(x, yf, z)
            for sx in (-1, 1): g += ball(.085, SC, 8, at=(x + sx * (hw + .205), yf - .06, z + sp - .05), sz=1.2)
        if rz: g.rot('Z', rz)
        s.g += g; return hole

    def wall(s, outline, holes, y0, th=.5, mat=SW): s.g += grid_cut(plate([outline] + holes, th, mat, 0, 1).stand().mv(0, y0 + th, 0), 1.15, mat)

    def buttress(s, x, yf, h, w=.62, d=.85):
        o = [(0, -.5), (d + .12, -.5), (d + .12, .55), (d, .72), (d, h * .52), (d * .62, h * .52 + .55), (d * .62, h * .86), (.0, h)]
        q = plate([(-a, b) for a, b in o][::-1], w, SW, .035).mv(z=-w / 2).rot('X', 90).rot('Z', 90); s.g += q.mv(x, yf, 0)
        for (za, da, zb, db) in ((h * .52, d, h * .52 + .55, d * .62), (h * .86, d * .62, h, 0)):
            a = math.degrees(math.atan2(zb - za, da - db)); L = math.hypot(zb - za, da - db); s.g += bx(-w / 2 - .05, w / 2 + .05, 0, L + .02, 0, .09, SC, .02, 0).rot('X', a).mv(x, yf - da - .03, za - .02)
        s.g += bx(x - w / 2 - .04, x + w / 2 + .04, yf - d - .17, yf, .50, .62, SC, .03, 0)

    def quoins(s, x, yf, z0, z1, side, d=.55):
        z = z0; i = 0
        while z < z1 - .3: L = .62 if i % 2 else .38; s.g += bx(x + side * .035, x - side * L, yf - .035, yf + (d if i % 2 == 0 else .3), z + .012, z + .43, SC, .025, 0); z += .44; i += 1

    def course(s, x0, x1, yf, z, big=False):
        pr = prof([('p', .0), ('c', .10, .10), ('l', .12, .07), ('l', .0, .06)]) if not big else prof([('p', 0), ('b', 0, .05, .10), ('c', .22, .20), ('l', .26, .12), ('b', .24, .04, .09), ('l', 0, .08)])
        s.g += sweep([(x0, yf), (x1, yf)], pr, SC, closed=False, back=.05, z=z)

    def slope(s, a, b, c, d, nu, nv, sag=.10, seed=0):
        """Slate roof plane a,b (eave) -> d,c (ridge), subtly sagging, with stepped courses."""
        a, b, c, d = [np.array(p, float) for p in (a, b, c, d)]; n = np.cross(b - a, d - a); n /= np.linalg.norm(n); n = n if n[2] > 0 else -n
        H = np.linalg.norm(d - a)
        def f(u, v):
            p = (a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v; return tuple(p + n * (-sag * sin(pi * u) * sin(pi * v) + .05 * noise.noise((u * 7 + seed, v * 5, 1))))
        rows = []
        for j in range(nv):
            for q in (0, 1): rows.append([np.array(f(i / nu, (j + q) / nv)) + n * (.055 if q == 0 else .0) for i in range(nu + 1)])
        q = skin(rows, SL, closed=False, fix=False); q = q if q.normals()[:, 2].mean() > 0 else q.flip(); s.g += q

    def cresting(s, p0, p1, h=.42):
        p0 = np.array(p0, float); p1 = np.array(p1, float); L = np.linalg.norm(p1 - p0); n = int(L / .5); a = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])); q = bx(0, L, -.14, .14, -.04, .12, SL, .03, 0) + bx(0, L, -.015, .015, .15, .18, K, 0)
        for i in range(n): x = (i + .5) * L / n; q += tube([(x, 0, .10), (x, 0, .12 + h)], .014, K, 4) + lathe([(.0, 0), (.035, .04), (0, .13)], K, 5, at=(x, 0, .10 + h)) + tube([(x - .2, 0, .18), (x - .16, 0, .34), (x, 0, .40), (x + .16, 0, .34), (x + .2, 0, .18)], .011, K, 4)
        s.g += q.rot('Z', a).mv(*p0)

    def chimney(s, x, y, z0, z1, n=3):
        w = .62; W_ = n * w + .3; s.g += bx(x - W_ / 2, x + W_ / 2, y - .5, y + .5, z0, z0 + (z1 - z0) * .45, SW, .04, 2) + rloft(W_, 1.0, prof([('p', 0), ('c', .10, .10), ('l', .12, .10), ('o', -.10, .16)]), SC, (x, y, z0 + (z1 - z0) * .45)); zb = z0 + (z1 - z0) * .45 + .36
        for i in range(n):
            cx = x - W_ / 2 + .15 + w * (i + .5); s.g += lathe([(.25, zb - .02), (.25, z1 - .5), (.34, z1 - .36), (.34, z1 - .2), (.28, z1 - .16), (.28, z1 - .02)], SW, 8, at=(cx, y, 0)) + lathe(prof([('p', .16), ('l', .13, .35), ('b', .13, .03, .06), ('l', .13, .04), ('l', .09, 0), ('l', .09, -.1)]), 'iron_rust', 10, at=(cx, y, z1 - .03))


@prop('house_facade', C, dirt=.5, wear=.3, wet=.15, floor_dirt=0)
def house_facade(P):
    F = Facade(P.g); y0 = 1.0; eave = 8.5; yr = 6.2; ridge = 14.0; rn = random.Random(1918)
    CW = 4.4          # half width of the entrance pavilion
    lay = {}
    # ---------------- entrance pavilion, front face at y = -0.25
    yf = -.25; holes = [[(-1.2, -.02), (1.2, -.02), (1.2, 3.2), (-1.2, 3.2)]]
    holes.append(F.window(0, 7.05, 2.5, 3.5, yf, 3, 0b010)); holes += [F.window(s * 2.95, 7.05, .85, 2.7, yf, 1, 1 if s > 0 else 0) for s in (-1, 1)]; holes += [F.window(s * 3.35, 2.0, .62, 2.3, yf, 1, 0) for s in (-1, 1)]
    rc = (0, 12.55); rr_ = 1.15; holes.append(circ(rr_, 28, rc))
    F.wall([(-CW, -.5), (CW, -.5), (CW, 9.9), (0, 17.0), (-CW, 9.9)], holes, yf)
    rs = plate([circ(rr_ + .01, 28)] + [circ(.17, 10)] + [cusp_ring(i, 8, .30, rr_ - .09) for i in range(8)] + [foil(3, .10, 4, 90 + 45 * i + 22.5 - 90, ((rr_ - .15) * cos(radians(45 * i + 22.5)), (rr_ - .15) * sin(radians(45 * i + 22.5)))) for i in range(8)], .12, SC, .02) + plate(circ(rr_, 24), .01, 'glass_frosted').mv(z=.02); P.g += rs.stand().mv(0, yf + .32, rc[1])
    P.g += sweep(circ(rr_, 32), [(-.002, -.10), (0, .04), (.06, .07), (.14, .10), (.22, .06), (.24, .0)], SC, back=0).stand().mv(0, yf, rc[1])
    for s in (-1, 1):
        c = coping((s * (CW + .28), 9.62), (0, 17.0), .34, .85, SC, 7) if s > 0 else coping((CW + .28, 9.62), (0, 17.0), .34, .85, SC, 7).sc(-1, 1, 1); P.g += c.mv(0, yf + .25, 0); F.buttress(s * (CW - .05), yf, 9.6, .8, 1.15); F.quoins(s * CW, yf, 9.9 - 3.0, 9.6, s); P.g += bx(s * CW, s * (CW - .5), yf + .45, y0 + 1.0, -.5, 9.9, SW, .02, 2)
        P.g += finial(1.7, .24, SC, 10).mv(s * (CW + .02), yf - .10, 9.75)
        F.slope((s * (CW + .35), yf + .5, 9.55), (s * (CW + .35), 9.5, 9.55), (0, 9.5, 16.75), (0, yf + .5, 16.75), 5, 14, .08, s)
    P.g += finial(1.05, .22, SC, 12).mv(0, yf + .25, 16.95)
    F.course(-CW, CW, yf, 6.35)
    P.g += (plate([(-.75, -.24), (.75, -.24), (.75, .24), (-.75, .24)], .05, SC, .015) + letters('MCMXI', .27).mv(0, -.135, .060)).stand().mv(0, yf, 11.05)
    F.cresting((0, yf + 1.2, 16.78), (0, 9.4, 16.78))
    # ---------------- porch: three pointed arches, vault slab, gable
    pw, pd, ph = 3.0, 3.1, 4.75; yp = yf - pd
    P.g += plate([[(-pw, -.02), (pw, -.02), (pw, ph), (0, ph + 2.55), (-pw, ph)], lancet(3.1, 4.25, 0, .0, 10, .85), foil(4, .40, 8, 45, (0, ph + .72))], .55, SW, .0).stand().mv(0, yp + .55, 0)
    P.g += plate(circ(.5, 16), .02, IN).stand().mv(0, yp + .20, ph + .72)
    for k, (o_, zz) in enumerate(((0, .04), (.17, .10), (.34, .16))): P.g += sweep(np.array(lancet(3.1, 4.25, 0, 0, 12, .85)[1:]), [(o_, -.02), (o_, zz), (o_ + .06, zz + .05), (o_ + .12, zz), (o_ + .14, -.02)], SC, closed=False, back=-o_).stand().mv(0, yp, 0)
    P.g += sweep(np.array(lancet(3.1, 4.25, 0, 0, 12, .85)[1:]), [(-.10, -.45), (-.10, -.30), (-.02, -.18), (.0, .02)], SC, closed=False, back=0).stand().mv(0, yp, 0)
    for s in (-1, 1):
        q = plate([[(yp + .5, -.02), (yf, -.02), (yf, ph), (yp + .5, ph)], lancet(1.7, 3.5, (yp + yf) / 2 + .2, .75, 7, .9)], .45, SW).stand().rot('Z', 90); P.g += q.mv(pw if s > 0 else -pw + .45, 0, 0)
        for x in (s * (1.55 + .16), s * (1.55 + .36)): P.g += lathe(prof([('p', .13), ('l', .13, .12), ('b', .10, .03, .06), ('l', .075, .03), ('l', .075, 1.65), ('b', .08, .025, .05), ('c', .14, .16), ('l', .15, .07)], seg=3), SC, 12, at=(x, yp - .10, 0)) if x == s * (1.55 + .16) else Geo()
        F.buttress(s * (pw - .08), yp, 4.6, .55, .60); P.g += finial(1.15, .17, SC, 8).mv(s * (pw - .02), yp + .2, ph - .05)
        c = coping((pw + .20, ph - .14), (0, ph + 2.55), .26, .75, SC, 5); P.g += (c if s > 0 else c.sc(-1, 1, 1)).mv(0, yp + .28, 0); F.slope((s * (pw + .25), yp + .55, ph - .05), (s * (pw + .25), yf, ph - .05), (0, yf, ph + 2.42), (0, yp + .55, ph + 2.42), 3, 9, .03, 4 + s)
    P.g += finial(.95, .19, SC, 10).mv(0, yp + .28, ph + 2.55); P.g += bx(-pw + .4, pw - .4, yp + .5, yf, ph - .35, ph - .25, SC, .02, 1)
    for yy in (yp + 1.2, yp + 2.2): P.g += sweep(np.array(lancet(4.9, 4.55, 0, 0, 10, .75)[1:]), [(-.12, 0), (-.12, .22), (0, .22), (0, 0)], SC, closed=False, back=.0).stand().mv(0, yy, 0)
    P.g += bx(-pw - .1, pw + .1, yp - .75, yf + .3, -.45, -.005, 'stone_floor', .03, 0) + bx(-pw + .3, pw - .3, yp - 1.15, yp - .70, -.45, -.16, 'stone_floor', .03, 0)
    # door surround and blind tympanum over the 2.4 x 3.2 opening
    P.g += sweep(np.array([(1.2, 0), (1.2, 3.2), (-1.2, 3.2), (-1.2, 0)]), [(0, -.4), (0, .05), (.06, .09), (.12, .05), (.18, .09), (.24, .05), (.24, -.02)], SC, closed=False, back=0).stand().mv(0, yf, 0)
    P.g += bx(-1.75, 1.75, yf + .5, yf + 2.6, -.1, 3.9, IN, 0).flip()      # dark interior behind the doors
    P.g += (plate([(-1.35, 0), (1.35, 0), (1.35, .42), (-1.35, .42)], .07, SC, .02) + letters('LET NO ONE LEAVE UNMOURNED', .135, space=.10).sc(.92, 1, 1).mv(0, .14, .080)).stand().mv(0, yf - .02, 3.50)
    # porch lantern
    lz = 3.35; P.g += chain((0, yp + 1.6, ph - .35), (0, yp + 1.6, lz + .55), K, .09, .009, 8, 4) + lathe([(.0, .55), (.06, .50), (.23, .36), (.25, .34), (.25, .32), (.21, .31)], K, 6, at=(0, yp + 1.6, lz)) + lathe([(.17, 0), (.21, .31)], 'glass_frosted', 6, caps=(False, False), at=(0, yp + 1.6, lz)) + lathe([(0, -.10), (.05, -.06), (.19, -.02), (.19, .01)], K, 6, at=(0, yp + 1.6, lz)) + ball(.075, 'bulb_warm', 10, at=(0, yp + 1.6, lz + .15)); P.light((0, yp + 1.6, lz + .15))
    for i in range(6): a = tau * i / 6; P.g += tube([(.18 * cos(a), yp + 1.6 + .18 * sin(a), lz), (.22 * cos(a), yp + 1.6 + .22 * sin(a), lz + .32)], .012, K, 4)
    # ---------------- wings
    EX = 11.9          # end pavilion starts here (right); tower on the left
    bays = [-10.55, -8.45, -6.35, 6.35, 8.45, 10.55]; litg = {6.35: 0b01, -8.45: 0b10}; litu = {-10.55: 0b11, 8.45: 0b10}
    for s in (-1, 1):
        h_ = []
        for x in [b for b in bays if b * s > 0]: h_ += [F.window(x, 1.35, 1.35, 3.25, y0, 2, litg.get(x, 0)), F.window(x, 5.55, 1.25, 2.45, y0, 2, litu.get(x, 0))]
        a, b = sorted((s * (CW - .2), s * (EX + .2))); F.wall([(a, -.5), (b, -.5), (b, eave), (a, eave)], h_, y0)
        F.course(a, b, y0, 5.0); F.course(a, b, y0, .62); F.course(a, b, y0, eave - .42, True)
        for x in (5.30, 7.40, 9.50, 11.55): F.buttress(s * x, y0, 7.6, .55, .75)
        n = int((b - a) / .62)
        for i in range(n): x = a + (b - a) * (i + .5) / n; P.g += bx(x - .10, x + .10, y0 - .20, y0 + .02, eave - .72, eave - .44, SC, .03, 2)      # corbel table
        P.g += tube([(a, y0 - .36, eave + .12), (b, y0 - .36, eave + .10)], .09, K, 6)                                          # gutter
        F.slope((a, y0 - .35, eave + .05), (b, y0 - .35, eave + .05), (b, yr, ridge), (a, yr, ridge), 12, 16, .16, 3 * s); F.slope((a, 2 * yr - y0, eave), (b, 2 * yr - y0, eave), (b, yr, ridge), (a, yr, ridge), 4, 4, .1, 5 * s); F.cresting((a, yr, ridge), (b, yr, ridge))
        for x in (s * 7.40, s * 9.75):     # dormers
            yd = 1.55; dz = 9.45; o = lancet(.62, 1.25, x, dz + .30, 6, .9); F.window(x, dz + .30, .62, 1.25, yd, 1, 1 if x == -7.40 else 0, .22, False)
            P.g += plate([[(x - .62, dz - .5), (x + .62, dz - .5), (x + .62, dz + 1.35), (x, dz + 2.55), (x - .62, dz + 1.35)], o], .28, SC, .01).stand().mv(0, yd + .28, 0)
            for q in (-1, 1): F.slope((x + q * .74, yd - .1, dz + 1.22), (x + q * .74, 4.6, dz + 1.22), (x, 4.9, dz + 2.62), (x, yd - .1, dz + 2.62), 2, 5, .0, x + q); P.g += bx(x + q * .60, x + q * .52, yd + .1, 4.0, dz - .6, dz + 1.36, SL, 0, 2)
            P.g += lathe([(.05, 0), (.03, .25), (.06, .32), (0, .55)], K, 6, at=(x, yd, dz + 2.6))
        P.g += tube([(s * 11.15, y0 - .30, eave), (s * 11.15, y0 - .12, eave - .5), (s * 11.15, y0 - .12, .1), (s * 11.15, y0 - .3, .0)], .06, K, 8, smooth=2) + many(torus(.075, .02, K, 10, 5), [(s * 11.15, y0 - .12, zz) for zz in (1.5, 3.6, 5.7, 7.3)])
    F.chimney(-5.6, yr + .8, ridge - 1.6, 17.4, 3); F.chimney(6.0, yr + .8, ridge - 1.6, 17.0, 2)
    # ---------------- right-hand gabled end pavilion
    x0, x1 = EX, 17.0; xm = (x0 + x1) / 2; ye = .35; hs = [F.window(xm, 1.35, 2.3, 3.45, ye, 3, 0b100), F.window(xm, 5.75, 2.0, 2.9, ye, 3, 0), F.window(xm, 10.2, .7, 1.6, ye, 1, 0)]
    F.wall([(x0, -.5), (x1, -.5), (x1, 9.1), (xm, 14.2), (x0, 9.1)], hs, ye); F.course(x0, x1, ye, 5.15); F.course(x0, x1, ye, .62); F.course(x0, x1, ye, 9.0)
    c = coping((x1 - xm + .25, 8.85), (0, 14.2), .30, .75, SC, 6)
    P.g += c.copy().mv(xm, ye + .25, 0) + c.sc(-1, 1, 1).mv(xm, ye + .25, 0)
    for s, x in ((-1, x0), (1, x1)): F.buttress(x - s * .10, ye, 8.2, .7, .95); F.quoins(x, ye, 6.9, 8.9, s); P.g += finial(1.3, .20, SC, 8).mv(x, ye + .15, 8.95) + bx(x, x - s * .5, ye + .45, 11.0, -.5, 9.1, SW, .02, 2); F.slope((xm + s * (x1 - xm + .3), ye + .5, 8.8), (xm + s * (x1 - xm + .3), 11, 8.8), (xm, 11, 14.0), (xm, ye + .5, 14.0), 5, 11, .1, 9 + s)
    P.g += finial(1.1, .20, SC, 10).mv(xm, ye + .25, 14.1); F.cresting((xm, ye + 1.2, 14.02), (xm, 10.8, 14.02))
    # ---------------- bell tower on the left, 18 m to the tip
    tx, ty, tw = -14.45, 2.35, 2.55; tf = ty - tw; hs = [F.window(tx, 1.35, 1.5, 3.3, tf, 2, 0), F.window(tx, 6.0, .8, 2.2, tf, 1, 1)]; bel = [lancet(1.15, 2.7, tx + q * .85, 9.75, 7, .9) for q in (-1, 1)]
    F.wall([(tx - tw, -.5), (tx + tw, -.5), (tx + tw, 13.2), (tx - tw, 13.2)], hs + bel, tf)
    for q in (-1, 1):
        P.g += sweep(np.array(lancet(1.15, 2.7, 0, 0, 7, .9)), [(-.0, -.25), (0, .03), (.08, .07), (.15, .02), (.15, -.02)], SC, back=0).stand().mv(tx + q * .85, tf, 9.75)
        for i in range(8): P.g += bx(-.60, .60, -.02, .26, -.02, .02, 'timber_rot', .005, 0).rot('X', 38).mv(tx + q * .85, tf + .15, 9.95 + i * .29)      # louvres
        P.g += bx(tx + q * tw, tx + q * (tw - .5), tf + .45, ty + tw, -.5, 13.2, SW, .02, 2); F.buttress(tx + q * (tw - .12), tf, 9.0, .8, .95); F.quoins(tx + q * tw, tf, 8.9, 12.6, q)
    P.g += bx(tx - tw + .3, tx + tw - .3, tf + .47, tf + .5, 9.5, 12.8, IN, 0) + bx(tx - tw, tx + tw, ty + tw - .4, ty + tw, -.5, 13.2, SW, 0, 2)
    for z in (.62, 5.2, 9.1): F.course(tx - tw, tx + tw, tf, z)
    P.g += rloft(2 * tw, 2 * tw, prof([('p', 0), ('b', 0, .05, .10), ('c', .24, .22), ('l', .28, .14), ('l', .10, .04)]), SC, (tx, ty, 12.75))
    for q in range(4):          # battlements
        for i in range(4): P.g += bx(-.42, .42, -tw - .20, -tw + .12, 13.2, 13.95, SC, .04, 2).mv(-tw + .72 + i * 1.22, 0, 0).rot('Z', 90 * q).mv(tx, ty, 0)
        P.g += (bx(-tw, tw, -tw - .16, -tw + .10, 13.15, 13.42, SC, .02, 0)).rot('Z', 90 * q).mv(tx, ty, 0); P.g += finial(1.25, .20, SC, 8).mv(tw + .02, tw + .02, 13.35).rot('Z', 90 * q).mv(tx, ty, 0)
    rg = []
    for j in range(15):
        v = j / 14; a = 2.30 * (1 - v) ** 1.12 + .05
        for e in (.05, 0): zz = 13.35 + 4.0 * min(1, v + (1 / 14 if e == 0 else 0)); aa = (2.30 * (1 - min(1, v + (1 / 14 if e == 0 else 0))) ** 1.12 + .05) + e; rg.append([(tx + aa * p, ty + aa * q, zz) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    P.g += skin(rg, SL); P.g += tube([(tx, ty, 17.2), (tx, ty, 18.0)], .03, K, 6) + ball(.10, K, 8, at=(tx, ty, 17.45)) + (plate([(-.42, -.03), (.30, -.03), (.30, -.10), (.50, 0), (.30, .10), (.30, .03), (-.42, .03)], .015, K).stand().rot('Z', 24)).mv(tx, ty, 17.75)
    # plinth under everything
    for a, b, y in ((-tw + tx - .12, tx + tw + .12, tf), (tx + tw, -CW, y0), (CW, EX, y0), (EX - .1, 17.12, ye), (-CW - .1, CW + .1, yf)):
        if y == yf: P.g += bx(a, -pw, y - .14, y + .1, -.5, .48, SC, .05, 0) + bx(pw, b, y - .14, y + .1, -.5, .48, SC, .05, 0)
        else: P.g += bx(a, b, y - .14, y + .1, -.5, .48, SC, .05, 0)
    # dead creeper climbing the tower and the right wing
    for (sx, yy, zt, n, sd) in ((tx - 1.6, tf - .04, 11.5, 13, 1), (11.6, y0 - .05, 8.0, 9, 2), (tx + 1.9, tf - .04, 8.0, 7, 4)):
        rn = random.Random(sd); st = [((sx + rn.uniform(-.3, .3), -.1), 90 + rn.uniform(-15, 15), .045, 0) for _ in range(n // 3)]; cnt = 0
        while st and cnt < n * 5:
            (px, pz), an, r, dp = st.pop(); pts = [(px, yy, pz)]; cnt += 1
            for k in range(rn.randint(7, 14)):
                an += rn.uniform(-24, 24) + (90 - an) * .10; px += .30 * cos(radians(an)); pz += .30 * sin(radians(an))
                if pz > zt or pz < -.2: break
                pts.append((px, yy - .02 - .03 * rn.random(), pz))
                if rn.random() < .24 and dp < 3: st.append(((px, pz), an + rn.choice((-50, 50)) + rn.uniform(-15, 15), r * .6, dp + 1))
            if len(pts) > 2: P.g += tube(pts, [r, r * .7, r * .3], 'timber_rot', 4)
    P.mark('mk_door', (0, 0, 0)); P.note = {'door_opening': '2.4 x 3.2 m, centred on the origin, wall 0.5 m thick from z=+0.25 to z=-0.25 (Godot); no door leaves included', 'ground': 'ground level y=0; plinth and porch slab continue 0.5 m below', 'use': 'opening cinematic only, no collision; side and back are only roughed in'}


def cusp_ring(i, n, r0, r1):
    """Radial light of a rose window."""
    a = tau * i / n; hw = pi / n * .78; o = []
    for t in np.linspace(-1, 1, 7): rr_ = r1 - .30 + .30 * sqrt(max(0, 1 - t * t)); w = hw * .80 * t; o.append((rr_ * cos(a + w), rr_ * sin(a + w)))
    return [(r0 * cos(a - .10), r0 * sin(a - .10))] + o + [(r0 * cos(a + .10), r0 * sin(a + .10))]


if __name__ == '__main__': main(C)
