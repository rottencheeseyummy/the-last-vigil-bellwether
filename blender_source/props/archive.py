import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proplib import *
from parts import *
from office import rr, rloftr
from documents import bookrun, lowbook, scribble
C = 'archive'; B = 'brass_aged'; K = 'iron_black'; PA = 'paper_old'; W = 'wood_oak'


def abox(w, d, h, seed=0, label=None, lid=True, mat=PA):
    """Archive carton with a drop-on lid, sagging sides, tape and a written label. Base z=0, front -Y."""
    rn = random.Random(seed); n = 6; g = Geo()
    per = dens(rect(-w / 2, w / 2, -d / 2, d / 2), max(w, d) / 4, True); hl = min(.055, h * .3); top = h - .004

    def ring(o, z, bow):
        r = []
        for x, y in per:
            ex = 1 - (2 * x / w) ** 2; ey = 1 - (2 * y / d) ** 2; q = bow * sin(pi * min(1, z / h))
            r.append((x + (o + q * ey) * (1 if x > 0 else -1) * (abs(abs(x) - w / 2) < 1e-6), y + (o + q * ex) * (1 if y > 0 else -1) * (abs(abs(y) - d / 2) < 1e-6), z))
        return r
    bw = rn.uniform(-.006, .008); body = skin([ring(-.004, 0, 0), ring(0, .003, 0), ring(0, h * .35, bw), ring(0, h * .65, bw), ring(0, top, 0)], mat, caps=(True, False)); body.box_uv(0); g += body
    if lid:
        sag = rn.uniform(.004, .012); lr = skin([ring(.0035, h - hl, 0), ring(.0042, h - hl + .002, 0), ring(.0042, h - .003, 0), ring(.002, h, 0)], mat, caps=(False, False)); lr.box_uv(0); g += lr
        t = grid(5, 5, lambda u, v: ((u - .5) * (w + .004), (v - .5) * (d + .004), h - sag * sin(pi * u) * sin(pi * v)), mat); g += t
    zc = h * .40; lw = min(.10, w * .5); g += plate(rr(lw, lw * .62, .003, 2), .0008, PA).stand().mv(0, -d / 2 - bw * .9 - .001, zc)
    q = scribble(lw * .8, lw * .34, 3, seed, th=.0014).mv(-lw * .4, lw * .10, .001)
    if label: q += letters(label, min(lw * .15, lw * 1.12 / len(label))).mv(0, lw * .14, .001)
    g += q.stand().mv(0, -d / 2 - bw * .9 - .001, zc); g += plate([rr(.030, .016, .008, 3)], .001, 'engraving_dark').stand().mv(0, -d / 2 - bw - .0008, h * .60 if h > .2 else h * .66) if not lid or h > .2 else None
    return g


def shelfcase(P, w=1.22, d=.36, h=2.27):
    g = P.g; zs = [.115, .53, .92, 1.28, 1.625, 1.93]
    for s in (-1, 1):
        g += bx(s * w / 2, s * (w / 2 - .034), -d / 2, d / 2, 0, h - .06, W, .004, 2)
        g += plate([[(-d / 2 + .035, .16), (d / 2 - .035, .16), (d / 2 - .035, h - .16), (-d / 2 + .035, h - .16)], cusped(d - .15, .95, 0, .24, 4), cusped(d - .15, .95, 0, 1.24, 4)], .010, W, .003).stand().rot('Z', 90 * s).mv(s * (w / 2 - .001))
        c = sqturn(prof([('p', .026), ('l', .026, .11), ('o', .020, .02), ('l', .0195, h - .32), ('b', .020, .006, .014), ('l', .024, .02), ('l', .024, .05)]), W, at=(s * (w / 2 - .018), -d / 2 - .010, 0), asp=.75); g += c
    g += bx(-w / 2 + .03, w / 2 - .03, d / 2 - .016, d / 2 - .004, .05, h - .07, 'wood_panel', .001, 2)
    for i, z in enumerate(zs):
        sg = .006 + .003 * (i % 2); t = .026; sh = grid(6, 1, lambda u, v: (-w / 2 + .032 + (w - .064) * u, -d / 2 + .004 + (d - .02) * v, z - sg * sin(pi * u)), W); sh.uv = [[(b, a) for a, b in u] for u in sh.uv]; g += shell(sh, t)
    g += rloft(w, d + .02, prof([('p', -.004), ('b', -.004, .010, .018), ('l', .0, .035), ('c', .045, .05), ('b', .046, .008, .016), ('l', .03, .004)]), W, (0, 0, h - .08)); g.v[:, 1] = np.minimum(g.v[:, 1], d / 2)
    n = 9
    for i in range(n): g += (plate([lancet((w - .06) / n * .92, .075, 0, 0, 3), foil(3, .018, 3, 90, (0, .030))], .012, W).stand()).mv(-w / 2 + .03 + (w - .06) / n * (i + .5), -d / 2 - .018, h + .040)
    g += bx(-w / 2, w / 2, -d / 2 - .004, -d / 2 + .02, 0, .09, W, .004); g += plate(rr(.12, .045, .005), .002, B, .0006).stand().mv(0, -d / 2 - .012, h - .045)
    P.col(-w / 2, w / 2, -d / 2, d / 2, 0, h); return zs


@prop('shelf_archive_empty', C, dirt=.5, wear=.55)
def shelf_archive_empty(P):
    shelfcase(P); P.g += letters('E', .022).stand().mv(0, -.1945, 2.215); P.note = {'shelf_heights': [.115, .53, .92, 1.28, 1.625, 1.93]}


@prop('shelf_archive', C, dirt=.5, wear=.55)
def shelf_archive(P):
    zs = shelfcase(P); g = P.g; f = -.155; rn = random.Random(9); P.g += letters('B', .022).stand().mv(0, -.1945, 2.215)
    def box(x, z, w, d, h, s, l=None): return abox(w, d, h, s, l).rot('Z', rn.uniform(-3, 3)).mv(x, .0, z - .004)
    g += box(-.37, zs[0], .37, .30, .30, 1, '1911') + box(.03, zs[0], .37, .30, .30, 2, '1912') + box(.415, zs[0], .33, .29, .25, 3, '1913') + box(.41, zs[0] + .25, .28, .22, .11, 4)
    g += bookrun(.72, .31, 31, .24).mv(-.565, f, zs[1] - .003); g += box(.36, zs[1], .36, .29, .28, 5, 'TRUST')
    g += bookrun(1.13, .29, 47, .25).mv(-.565, f, zs[2] - .004)
    g += box(-.40, zs[3], .30, .28, .22, 6, 'F - K') + bookrun(.52, .27, 53, .22).mv(-.23, f, zs[3] - .005)
    z = zs[3] - .005     # a lying pile and a roll
    for i in range(5): t = rn.uniform(.02, .045); g += lowbook(.20, .27, t, rn.choice(('leather_old', 'book_cloth')), i).mv(0, 0, -.135).rot('Y', 90).rot('Z', rn.uniform(-8, 8)).mv(.44, f + .11, z + t / 2); z += t
    g += bookrun(.62, .24, 61, .21).mv(-.565, f, zs[4] - .003); g += box(.24, zs[4], .27, .27, .19, 8, '1918') + box(.50 - .02, zs[4], .19, .26, .24, 9)
    for i in range(6): a = rn.uniform(0, 360); g += lathe([(.013, 0), (.0135, .30)], PA, 9).rot('X', -90).mv(-.50 + (i % 3) * .030 + (i // 3) * .015, -.14, zs[5] + .012 + (i // 3) * .026)
    g += bookrun(.42, .20, 71, .2).mv(-.36, f, zs[5] - .003); g += box(.28, zs[5], .40, .29, .19, 10, 'BELLS')


@prop('archive_box', C, dirt=.5, wear=.5, floor_dirt=.15)
def archive_box(P): P.g += abox(.33, .41, .27, 4, 'BELLWETHER'); P.col(-.17, .17, -.21, .21, 0, .27)


@prop('table_reading', C, dirt=.4, wear=.65)
def table_reading(P):
    g = P.g; w, d = 2.2, .95
    g += rloft(w, d, prof([('p', -.03), ('c', -.004, .018), ('l', .0, .003), ('b', 0, .009, .022), ('l', .004, .003), ('l', -.002, .004)]), W, (0, 0, .725)); g += bx(-w / 2 + .11, w / 2 - .11, -d / 2 + .11, d / 2 - .11, .775, .7762, 'leather_old', .0005)
    g += rring(w - .22, d - .22, [(-.002, 0), (-.002, .0022), (.006, .0022), (.006, 0)], 'gold_leaf', (0, 0, .7748), .0)
    g += rloft(w - .20, d - .20, [(0, .62), (.004, .625), (.004, .724)], W); o = [(-d / 2 + .13, 0), (d / 2 - .13, 0), (d / 2 - .13, .035), (d / 2 - .19, .075), (d / 2 - .19, .52), (d / 2 - .13, .56), (d / 2 - .13, .625), (-d / 2 + .13, .625), (-d / 2 + .13, .56), (-d / 2 + .19, .52), (-d / 2 + .19, .075), (-d / 2 + .13, .035)]
    for s in (-1, 1):
        g += plate([o, cusped(.17, .37, -.125, .11, 5), cusped(.17, .37, .125, .11, 5), foil(4, .055, 6, 45, (0, .515))], .05, W, .007).mv(z=-.025).stand().rot('Z', 90).mv(s * (w / 2 - .22)); g += rloft(.12, d - .20, prof([('p', .01), ('l', .01, .03), ('o', -.02, .03)]), W, (s * (w / 2 - .22), 0, 0))
        for y in (-.31, 0, .31): g += plate([(0, 0), (.13, 0)] + [(.13 * cos(t) ** 1.5, -.13 * sin(t) ** 1.5) for t in np.linspace(.1, pi / 2 - .1, 6)] + [(0, -.13)], .022, W, .003).mv(z=-.011).stand().sc(-s, 1, 1).mv(s * (w / 2 - .24), y, .622) if y else Geo()
    g += bx(-w / 2 + .20, w / 2 - .20, -.055, .055, .17, .205, W, .006, 0); g += bx(-w / 2 + .20, w / 2 - .20, -.016, .016, .20, .30, W, .005, 0)
    for s in (-1, 1):
        for x in (-.5, .5):
            f = panel(.46, .082, W, .016, .008, .004) + knob(.011).mv(0, .041, .010); g += f.stand().rot('Z', 0 if s < 0 else 180).mv(x, s * (d / 2 - .096), .632)
    for s in (-1, 1): g += lathe(prof([('p', .010), ('b', .010, .006, .01), ('v', [(.014, .01), (0, .014)])]), W, 10).rot('Y', 90 * s).mv(s * (w / 2 - .193), 0, .19)
    P.col(-w / 2, w / 2, -d / 2, d / 2, .62, .776); P.col(-w / 2 + .18, -w / 2 + .26, -.36, .36, 0, .62); P.col(w / 2 - .26, w / 2 - .18, -.36, .36, 0, .62)


@prop('card_catalog', C, dirt=.4, wear=.6)
def card_catalog(P):
    g = P.g; w, d, z0, z1 = .98, .46, .42, 1.20; nx, nz = 5, 6; rn = random.Random(2); fr = -d / 2 + .012
    g += bx(-w / 2, w / 2, -d / 2 + .10, d / 2, z0, z1, W, .003, 0)
    for s in (-1, 1): g += bx(s * w / 2, s * (w / 2 - .022), -d / 2, d / 2, z0, z1, W, .003, 2); g += panel(d - .03, z1 - z0 - .02, 'wood_panel', .06, .010, .006, W).stand().rot('Z', 90 * s).mv(s * (w / 2 - .001), 0, z0 + .01)
    g += bx(-w / 2, w / 2, -d / 2, d / 2, z0, z0 + .020, W, .003, 0); cw = (w - .044) / nx; ch = (z1 - z0 - .036) / nz
    for i in range(nx - 1): x = -w / 2 + .022 + cw * (i + 1); g += bx(x - .007, x + .007, -d / 2 + .003, -d / 2 + .10, z0 + .02, z1, W, .002, 2)
    for j in range(nz): z = z0 + .020 + ch * j; g += bx(-w / 2 + .02, w / 2 - .02, -d / 2 + .004, -d / 2 + .10, z - .005, z + .006, W, .002, 0)
    k = 0
    for j in range(nz):
        for i in range(nx):
            k += 1; x = -w / 2 + .022 + cw * (i + .5); z = z0 + .026 + ch * j; op = {7: .11, 18: .05, 24: .015}.get(k, rn.uniform(0, .003)); y = -d / 2 + .012 - op
            f = bx(-cw / 2 + .010, cw / 2 - .010, 0, ch - .015, 0, .012, W, .003, 0); f += plate(rr(.075, .034, .003, 2), .002, B, .0006).mv(0, ch * .60, .012) + bx(-.031, .031, ch * .60 - .011, ch * .60 + .011, .0138, .0146, PA, 0); f += scribble(.044, .008, 1, k, th=.0012).mv(-.022, ch * .60 + .006, .0149)
            f += tube([(-.018, ch * .60 - .018, .013), (-.014, ch * .60 - .030, .024), (.014, ch * .60 - .030, .024), (.018, ch * .60 - .018, .013)], .0028, B, 5, smooth=2)
            g += f.stand().mv(x, y, z)
            if op > .02:
                a = cw / 2 - .014
                for s in (-1, 1): g += bx(x + s * a, x + s * (a - .006), y, y + op + .03, z + .004, z + ch * .62, 'wood_floor', .001)
                for q in range(int(op / .004)): g += bx(x - a + .008, x + a - .008, y + .006 + q * .004, y + .0085 + q * .004, z + .006, z + ch * rn.uniform(.74, .82), PA, 0)
    g += rloft(w, d, prof([('p', 0), ('b', 0, .010, .016), ('c', .028, .022), ('l', .032, .012), ('l', .028, .004)]), W, (0, 0, z1)); g += rloft(w - .03, d - .03, prof([('p', .012), ('b', .012, .008, .014), ('l', .0, .004), ('l', 0, .05)]), W, (0, 0, z0 - .068))
    for sx in (-1, 1):
        for sy in (-1, 1): g += turned_leg(z0 - .05, .028, W, 14).mv(sx * (w / 2 - .06), sy * (d / 2 - .06))
    for s in (-1, 1): g += bx(-w / 2 + .06, w / 2 - .06, s * (d / 2 - .06) - .012, s * (d / 2 - .06) + .012, .10, .13, W, .004, 0)
    P.col(-w / 2, w / 2, -d / 2, d / 2, z0 - .06, z1 + .05); P.col(-w / 2 + .03, w / 2 - .03, -d / 2 + .03, d / 2 - .03, 0, z0)


@prop('ladder_library', C, dirt=.4, wear=.75, jitter=.001)
def ladder_library(P):
    g = P.g; H = 2.62; lean = .52
    a = math.degrees(math.atan2(lean, H)); L = math.hypot(lean, H); wd = lambda z: .245 - .055 * z / L
    for s in (-1, 1):
        r = skin([[(s * wd(z) + s * q[0], q[1], z) for q in ((-.013, -.035), (.013, -.035), (.013, .035), (-.013, .035))] for z in np.linspace(.07, L - .03, 6)], W); r.box_uv(2); g += r
        g += lathe(prof([('p', .014), ('v', [(.022, .025), (0, .03)])]), W, 10, at=(s * wd(L), 0, L - .035))
        wl = lathe([(.0, -.011), (.030, -.011), (.036, -.008), (.036, .008), (.030, .011), (0, .011)], K, 18).rot('Y', 90).mv(s * wd(0), 0, .036); g += wl
        g += bx(s * wd(0) - .019, s * wd(0) - .013, -.018, .018, .02, .16, B, .002) + bx(s * wd(0) + .013, s * wd(0) + .019, -.018, .018, .02, .16, B, .002) + tube([(s * wd(0) - .022, 0, .036), (s * wd(0) + .022, 0, .036)], .006, B, 8)
        g += tube([(s * wd(L * .93), .03, L * .93), (s * wd(L * .93), .10, L * .945), (s * wd(L * .93), .135, L * .92), (s * wd(L * .93), .125, L * .895)], [.010, .010, .009], B, 8, smooth=4)
    n = 8
    for i in range(n):
        z = .32 + i * .295; w = wd(z) - .012; t = bx(-w, w, -.045, .050, -.012, .012, W, .004, 0); t.rot('X', a); g += t.mv(0, 0, z); g += tube([(-w, .0, z - .055), (w, 0, z - .055)], .0065, B if i % 3 == 1 else W, 8) if i % 3 == 1 else None
    g.rot('X', -a).mv(0, -lean / 2, 0); g.ground()
    P.col(-.26, .26, -lean / 2 - .06, -lean / 2 + .10, 0, .9); P.note = {'pose': 'leans back (away from +Z) %.0f degrees; top hooks reach y=%.2f at 0.36 m behind the origin' % (a, H * .93)}


@prop('lamp_ceiling_archive', C, 'hang', dirt=.55, wear=.5)
def lamp_ceiling_archive(P):
    g = P.g; T = 'metal_painted'; z = -1.05
    g += lathe(prof([('p', .012), ('c', .055, .028), ('l', .058, .008)]), K, 20, at=(0, 0, -.036)); g += tube([(0, 0, -.03), (.004, 0, z * .5), (0, 0, z + .16)], .0045, 'rope', 6, smooth=6); g += chain((.012, 0, -.03), (.012, 0, z + .16), K, .032, .0022, 6, 3)
    g += lathe(prof([('p', .030), ('l', .034, .004), ('l', .034, .055), ('b', .032, .004, .008), ('c', .014, .025), ('l', .011, .02)]), K, 18, at=(0, 0, z + .055))
    sh = lathe([(.030, .085), (.05, .078), (.085, .060), (.135, .025), (.170, -.012), (.182, -.030), (.186, -.034), (.186, -.038), (.182, -.038)], T, 36, caps=(False, False), rfn=lambda t, zz, r: r * (1 - .02 * math.exp(-((t - 2) / .3) ** 2) * (zz < 0))).mv(z=z); sh = sh if (sh.normals()[:, 2].mean() > 0) else sh.flip(); g += shell(sh, .0022, 'ceramic')
    g += lathe([(.013, .065), (.014, .035), (.022, .015), (.031, -.010), (.029, -.032), (.016, -.047), (0, -.052)][::-1], 'bulb_warm', 18, caps=(False, False), at=(0, 0, z)); P.light((0, 0, z - .06))


if __name__ == '__main__': main(C)
