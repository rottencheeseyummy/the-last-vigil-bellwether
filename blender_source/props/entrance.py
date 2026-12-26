import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proplib import *
from parts import *
C = 'entrance'


@prop('reception_desk', C, dirt=.4, wear=.55)
def reception_desk(P):
    g = P.g; Rr = 3.0125; yf = -.44; cy = yf + Rr; half = math.asin(1.5 / Rr)
    A = lambda a, r=Rr: (r * sin(a), cy - r * cos(a))
    path = [A(a) for a in np.linspace(-half, half, 29)]
    W = 'wood_oak'
    # plinth, carcass, counter
    g += sweep(path, prof([('p', .045), ('l', .045, .10), ('o', .025, .035), ('b', .02, .008, .014), ('l', .012, .01)]), W, closed=False, back=.05)
    g += sweep(path, [(0, .15), (0, .94)], 'wood_panel', closed=False, back=.03)
    g += sweep(path, prof([('p', .008), ('b', .008, .012, .016), ('l', .012, .035), ('c', .05, .04), ('l', .055, .008)], .885), W, closed=False, back=.05)
    top = prof([('p', .06), ('l', .075, .004), ('b', .075, .012, .022), ('l', .088, .004), ('l', .092, .010), ('l', .086, .006)], .984)
    g += sweep(path, top, W, closed=False, back=.32)
    g += sweep(path, [(-.02, 1.0305), (-.02, 1.0335), (-.021, 1.034)], 'leather_old', closed=False, back=.27)  # inset writing leather
    n = 7; da = 2 * half / n; bw = 2 * Rr * math.tan(da / 2)
    for i in range(n):
        a = -half + da * (i + .5); x, y = A(a, Rr * cos(da / 2) + .002)
        b = Geo()
        pw = bw - .085; ph = .70
        b += plate(tracery(pw, ph, 2, .045, .028), .022, W, .005)
        b += panel(pw, ph, 'wood_panel', .02, .006, .0).mv(z=-.004)
        for s in (-1, 1): b += rosette(.014, .012, W, 5, 10, at=(s * pw * .40, ph * .955, .02))
        g += b.stand().mv(z=.165).rot('Z', math.degrees(a)).mv(x, y)
    for i in range(n + 1):  # buttress pilasters with corbels
        a = -half + da * i; x, y = A(a)
        if i == 0: a += .012
        if i == n: a -= .012
        b = sqturn(prof([('p', .042), ('l', .042, .10), ('o', .032, .025), ('l', .032, .015), ('l', .030, .36), ('b', .030, .008, .016), ('l', .026, .01), ('l', .026, .10), ('b', .027, .010, .016)]), W, at=(0, -.012, .145))
        b += lathe(prof([('p', .012), ('l', .012, .30)]), W, 8, caps=(False, False), at=(0, -.046, .32))
        b += corbel(.135, .075, .05, W).mv(0, -.03, .90)
        b += rosette(.017, .014, W, 6, 12).stand().mv(0, -.052, .22)
        g += b.rot('Z', math.degrees(a)).mv(x, y)
    # end panels
    for s in (-1, 1):
        x, y = A(s * half); D = .44 - y - .02
        e = panel(D, .82, 'wood_panel', .07, .028, .012, W).stand().rot('Z', 90 * s).mv(s * 1.475, y + D / 2 + .01, .14); g += e
        g += bx(s * 1.44, s * 1.505, y, .44, 0, .145, W, .006); g += bx(s * 1.44, s * 1.51, y + .28, .44, .955, .984, W, .005)
        g += bx(s * 1.20, s * 1.548, y + .015, .455, .984, 1.027, W, .010, 1)
        # pedestal of drawers, staff side
        for k, (z0, z1) in enumerate(((.12, .34), (.35, .54), (.55, .72))):
            g += bx(s * .92, s * 1.43, -.02, .39, z0 - .01, z1 + .01, 'wood_panel', .002)
            f = panel(.47, z1 - z0 - .012, W, .03, .02, .006); f += bail(.09).mv(0, (z1 - z0) / 2 + .01, .02)
            g += f.stand().rot('Z', 180).mv(s * 1.175, .39, z0 + .004)
        g += bx(s * .915, s * .94, -.10, .41, 0, .735, W, .004, 2); g += bx(s * .92, s * 1.45, -.05, .40, 0, .11, W, .004)
    ip = [A(a, Rr - .035) for a in np.linspace(-half * .985, half * .985, 21)]
    # work surface follows a straight back edge
    v = [(p[0], p[1]) for p in ip] + [(1.45, .43), (-1.45, .43)]
    g += plate(v, .035, W, .006, grain=0).mv(z=.735)
    v2 = [(p[0], p[1]) for p in [A(a, Rr - .035) for a in np.linspace(-.30, .30, 11)]] + [(.90, .20), (-.90, .20)]
    g += plate(v2, .022, W, .004, grain=0).mv(z=.36)
    for k in range(5): g += bx(-.7 + k * .31, -.688 + k * .31, -.25, .08, .845, .98, W, .002, 1)  # pigeon holes
    g += bx(-.72, .58, -.26, .09, .838, .848, W, .002)
    P.col(-.75, .75, -.55, -.06, 0, 1.04); P.col(-1.55, -.75, -.36, .45, 0, 1.04); P.col(.75, 1.55, -.36, .45, 0, 1.04); P.col(-.75, .75, -.06, .44, .7, .78)
    P.note = {'use': 'Visitors stand on the +Z side; staff knee space, drawers and writing shelf on the -Z side. Writing shelf top y=0.77, counter top y=1.034.'}


def arm(pts, r, zc, mat='brass_aged', lo=False, seg=7, pan=.045, sm=5):
    """Chandelier/sconce arm in XZ plus drip pan and electric candle at the end."""
    g = tube([(x, 0, z) for x, z in pts], r, mat, seg, smooth=sm)
    x, z = pts[-1]
    g += lathe(prof([('p', .006), ('l', .014, .008), ('c', pan, .018), ('l', pan * 1.08, .003), ('l', pan, .003), ('l', .016, -.004), ('l', .014, .022)], seg=1 if lo else 3), mat, 10 if lo else 14, at=(x, 0, z - .005))
    b, c = bulb_candle(.0125, zc); g += b.mv(x, 0, z + .025)
    return g


@prop('chandelier_large', C, 'hang', dirt=.55, wear=.35)
def chandelier_large(P):
    g = P.g; B = 'brass_aged'; top = -1.55
    g += lathe(prof([('p', .05), ('l', .05, .03), ('c', .10, .05), ('b', .11, .012, .02), ('o', .17, .045), ('l', .18, .015)]), B, 28, at=(0, 0, -.16))
    g += around(leaf(.10, .06, B, .3).rot('X', 150).mv(0, .16, -.02), 8)
    g += torus(.035, .009, B, 16, 6).rot('X', 90).mv(0, 0, -.185); g += chain((0, 0, -.21), (0, 0, top + .03), B, .085, .0085, 10, 5)
    g += torus(.045, .011, B, 18, 7).rot('X', 90).mv(0, 0, top)
    # stem, listed from the bottom finial upwards
    st = prof([('p', 0), ('l', .018, .006), ('v', [(.034, .035), (.016, .04)]), ('b', .02, .014, .022), ('l', .02, .012), ('v', [(.085, .07), (.115, .07), (.075, .06)]), ('b', .07, .016, .026), ('l', .045, .012), ('c', .035, .05),
               ('l', .03, .16), ('b', .032, .02, .035), ('v', [(.05, .05), (.082, .09), (.05, .09), (.03, .05)]), ('b', .035, .018, .03), ('l', .026, .02), ('l', .024, .22), ('b', .03, .022, .035), ('v', [(.065, .07), (.03, .08)]), ('b', .02, .012, .02), ('l', .016, .02), ('l', .012, .05)], seg=3)
    H = st[-1][1]; z0 = top - .05 - H

    def gad(t, z, r): return r * (1 + (.05 * abs(sin(6 * t)) if .10 < z < .30 else 0))
    g += lathe(st, B, 20, rfn=gad, at=(0, 0, z0))
    # lower crown ring: pierced gothic band
    zr = z0 + .36
    ring = [(.50 * cos(a), .50 * sin(a)) for a in np.linspace(0, tau, 48, endpoint=False)]
    g += sweep(ring, prof([('p', .010), ('b', .006, .010, .014), ('l', .003, .004), ('l', .003, .034), ('b', .006, .010, .014)]), B, back=.004, z=zr)
    for i in range(16):
        a = i * 22.5
        o = plate([lancet(.10, .11, 0, 0, 2), foil(3, .027, 2, 90, (0, .044))], .006, B); o += ball(.009, B, 6, at=(0, .118, .003), sz=1.3, rings=4)
        g += o.stand().mv(0, -.505, zr + .062).rot('Z', a)
    n1, n2 = 10, 6
    a1 = arm([(.055, z0 + .24), (.26, z0 + .12), (.50, z0 + .20), (.72, z0 + .40), (.90, z0 + .33), (1.02, z0 + .40), (1.03, z0 + .52)], [.019, .017, .015, .013, .011], .10, lo=True, seg=6, pan=.05, sm=6)
    a1 += volute(.085, B, 1.5, .15, 4, 18, a0=200).rot('X', 90).mv(.66, 0, z0 + .30); a1 += volute(.065, B, 1.4, .16, 4, 15, a0=20, dirn=-1).rot('X', 90).mv(.36, 0, z0 + .205)
    a1 += leaf(.17, .07, B, .4, 3, 2, 7).rot('X', 35).rot('Z', -90).mv(.10, 0, z0 + .225); a1 += leaf(.12, .055, B, .45, 3, 2, 6).rot('X', 40).rot('Z', -90).mv(.73, 0, z0 + .40)
    g += around(a1, n1)
    a2 = arm([(.035, z0 + .74), (.17, z0 + .64), (.33, z0 + .72), (.46, z0 + .86), (.55, z0 + .83), (.60, z0 + .92)], [.014, .012, .011, .010], .09, lo=True, seg=6, pan=.042, sm=6)
    a2 += volute(.055, B, 1.4, .16, 5, 12, a0=200).rot('X', 90).mv(.42, 0, z0 + .785); a2 += leaf(.12, .05, B, .4, 3, 2, 6).rot('X', 35).rot('Z', -90).mv(.07, 0, z0 + .72)
    g += around(a2, n2, 18)
    for i in range(5):  # stay chains, one gone slack
        a = radians(72 * i + 36); q = (.50 * cos(a), .50 * sin(a), zr + .06)
        g += chain((.06 * cos(a), .06 * sin(a), z0 + .93), q, B, .062, .0032, 6, 3)
    g += around(leaf(.11, .06, B, .5).rot('X', -60).mv(0, .06, z0 + .30), 8)
    P.light((0, 0, z0 + .62)); P.note = {'drop_m': round(-z0, 2)}


@prop('chandelier_small', C, 'hang', dirt=.55, wear=.35)
def chandelier_small(P):
    g = P.g; B = 'iron_black'; b = 'brass_aged'
    g += lathe(prof([('p', .03), ('c', .07, .04), ('l', .078, .012)]), B, 20, at=(0, 0, -.052)); g += chain((0, 0, -.05), (0, 0, -.62), B, .055, .005)
    st = prof([('p', 0), ('v', [(.022, .03), (.008, .03)]), ('b', .012, .014, .02), ('v', [(.05, .04), (.058, .04), (.03, .05)]), ('b', .025, .012, .018), ('l', .013, .015), ('l', .013, .20), ('b', .018, .014, .022), ('v', [(.032, .04), (.012, .05)]), ('l', .008, .04)])
    z0 = -.63 - st[-1][1]; g += lathe(st, b, 18, at=(0, 0, z0)); g += torus(.02, .005, B, 12, 5).rot('X', 90).mv(0, 0, -.625)
    a = arm([(.04, z0 + .14), (.15, z0 + .06), (.28, z0 + .13), (.36, z0 + .22), (.42, z0 + .20), (.44, z0 + .27)], [.009, .008, .007, .006], .085, B, pan=.036)
    a += volute(.04, B, 1.4, .13, 5, 14, a0=200).rot('X', 90).mv(.29, 0, z0 + .175); a += leaf(.09, .04, b, .4).rot('X', 35).rot('Z', -90).mv(.06, 0, z0 + .13)
    g += around(a, 5)
    ring = [(.24 * cos(t), .24 * sin(t)) for t in np.linspace(0, tau, 32, endpoint=False)]; g += sweep(ring, [(.004, 0), (.004, .022), (0, .022)], B, back=.004, z=z0 + .115)
    P.light((0, 0, z0 + .33)); P.note = {'drop_m': round(-z0, 2)}


@prop('wall_sconce', C, 'wall', dirt=.5, wear=.4)
def wall_sconce(P):
    g = P.g; B = 'brass_aged'
    o = [(a, b) for a, b in spline([(0, .19), (.035, .13), (.055, .09), (.045, .03), (.06, -.02), (.05, -.08), (.025, -.12), (0, -.17), (-.025, -.12), (-.05, -.08), (-.06, -.02), (-.045, .03), (-.055, .09), (-.035, .13)], 4, True)]
    g += plate(o, .012, B, .004).stand(); g += plate([(a * .72, b * .78) for a, b in o], .008, B, .003).stand().mv(y=-.011)
    g += plate([foil(4, .022, 5, 45)], .006, B, .002).stand().mv(0, -.017, .085); g += rosette(.03, .02, B, 8).stand().mv(0, -.018, -.01)
    for s in (-1, 1):
        a = arm([(.0, 0), (.05, -.055), (.11, -.05), (.145, .015), (.15, .06)], [.008, .0075, .006], .09, B, pan=.034, seg=7)
        a += volute(.028, B, 1.3, .15, 5, 14, a0=190).rot('X', 90).mv(.10, 0, -.012)
        g += a.rot('Z', -90 + s * 42).mv(0, -.02, -.01)
    P.light((0, -.12, .16))


@prop('pew_bench', C, dirt=.4, wear=.7, jitter=.0015)
def pew_bench(P):
    g = P.g; W = 'wood_oak'
    end = spline([(-.26, 0), (-.27, .10), (-.23, .22), (-.24, .40), (-.285, .52), (-.25, .60), (-.14, .59), (-.03, .64), (.05, .78), (.09, .93), (.17, .985), (.235, .93), (.235, .70), (.215, .4), (.235, .12), (.25, 0)], 4)
    hol = [foil(4, .062, 6, 45, (.125, .80)), cusped(.17, .30, -.02, .13, 4)]
    for s in (-1, 1):
        e = plate([end] + hol, .045, W, .006); e += plate([[(-.12, .10), (.08, .10), (.08, .46), (-.12, .46)]], .018, 'wood_panel', .0).mv(z=.0135)
        e.mv(z=-.0225).rot('X', 90).rot('Z', 90); e.rot('Z', 0)
        # outline x -> depth (y), y -> height
        g += e.mv(x=s * 1.075)
        g += lathe(prof([('p', .012), ('b', .014, .012, .014), ('v', [(.034, .035), (.026, .03), (.03, .025), (0, .05)])]), W, 12, at=(s * 1.075, .165, .975), rfn=lambda t, z, r: r * (1 + .16 * abs(sin(2 * t)) * (z > .02)))  # poppyhead
        g += bx(s * 1.075 - .04, s * 1.075 + .04, -.285, .265, 0, .05, W, .008, 1)
    seat = grid(12, 5, lambda u, v: (-1.055 + 2.11 * u, -.255 + .43 * v, .455 - .008 * sin(pi * u) - .012 * sin(pi * v) + .006 * v), W)
    seat.uv = [[(b, a) for a, b in u] for u in seat.uv]; g += shell(seat, .032)
    for z0, z1, y in ((.50, .60, .165), (.60, .715, .178), (.715, .83, .191), (.83, .915, .203)):
        g += bx(-1.055, 1.055, y, y + .022, z0 + .001, z1 - .001, W, .003)
    g += sweep([(-1.055, .19), (1.055, .19)], prof([('p', .012), ('b', .014, .010, .02), ('l', .016, .01), ('l', .022, .004), ('b', .02, .008, .018), ('l', .0, .006)]), W, closed=False, back=.05).mv(z=.91)
    g += bx(-1.05, 1.05, -.21, -.185, .32, .425, W, .004); g += bx(-1.05, 1.05, -.03, -.005, .10, .16, W, .004)
    g += bx(-1.055, 1.055, .235, .275, .62, .645, W, .004); g += bx(-1.055, 1.055, .275, .29, .62, .665, W, .003)
    g += bx(-.02, .02, -.18, .17, .0, .425, W, .005, 2)
    P.col(-1.1, 1.1, -.27, .16, 0, .46); P.col(-1.1, 1.1, .15, .28, 0, 1.0)


@prop('armchair', C, dirt=.45, wear=.6, jitter=.003)
def armchair(P):
    g = P.g; W = 'wood_panel'; L = 'leather_old'
    for s in (-1, 1):
        g += cabriole(s * .275, -.27, .33, (s, -1), W, .036)
        g += tube([(s * .245, .335, 0), (s * .24, .30, .17), (s * .235, .27, .36), (s * .25, .30, .62), (s * .245, .37, .92)], [.017, .021, .026, .022, .017], W, 8, smooth=4)
        # arm: rises from the seat front, sweeps back into the stile
        g += tube([(s * .30, -.245, .32), (s * .315, -.20, .44), (s * .345, -.19, .55), (s * .345, -.235, .645), (s * .345, -.15, .675), (s * .33, .06, .665), (s * .28, .25, .70), (s * .25, .31, .74)], [.026, .021, .02, .024, .023, .02, .019, .016], W, 8, smooth=4)
        g += volute(.036, W, 1.3, .3, 6, 16, a0=100, dirn=1, w=.036).rot('Y', 90).mv(s * .345, -.238, .642)
        pad = cushion(.075, .23, .05, L, 0, 8, puff=1).rot('X', 2).mv(s * .338, -.03, .672); g += pad
        g += leaf(.09, .04, W, .2).rot('X', 90).mv(s * .305, -.268, .34)
    rail = [(-.30, -.28), (.30, -.28), (.255, .28), (-.255, .28)]
    g += sweep(rail, prof([('p', .0), ('l', .012, .004), ('b', .010, .007, .014), ('l', .008, .05), ('b', .008, .008, .014)]), W, back=.05, z=.27)
    ap = spline([(-.24, 0), (-.15, -.012), (-.07, -.05), (0, -.062), (.07, -.05), (.15, -.012), (.24, 0)], 4)
    g += plate(list(ap) + [(.24, .03), (-.24, .03)], .018, W, .004).stand().mv(0, -.275, .275)
    for s in (-1, 1): g += leaf(.11, .045, W, .25).rot('Z', s * -75).stand().mv(s * .012, -.294, .255)
    g += rosette(.026, .02, W, 7).stand().mv(0, -.293, .25)
    g += cushion(.625, .595, .20, L, .035, 16, seed=3, pipe=False).mv(0, -.005, .285)
    # buttoned back, raked
    ol = lambda v: .80 + .20 * sin(pi * min(1, .12 + v * .74)) - .16 * max(0, v - .72) / .28
    bk = tuft_pad(.53, .58, .085, L, .125, .16, 26, 28, ol); bw = grid(8, 10, lambda u, v: ((2 * u - 1) * .265 * ol(v), v * .58, -.02 - .02 * sin(pi * u) * sin(pi * v)), L, flip=True)
    fr = [(.265 * ol(v) * s, v * .58) for s, vs in ((1, np.linspace(0, .97, 14)), (-1, np.linspace(.97, 0, 14))) for v in vs]
    fr = fr[:14] + [(x, .585 + .040 * cos(pi * x / .36)) for x in (.16, .12, .06, 0, -.06, -.12, -.16)] + fr[14:]
    f = tube([(a, b, .0) for a, b in fr], .021, W, 8, closed=True, sec=[(1, 0), (.7, .8), (0, 1.15), (-.7, .8), (-1, 0), (-.7, -.9), (0, -1.1), (.7, -.9)], up=(0, 0, 1))
    for s in (-1, 1): f += leaf(.17, .05, W, .12, 5, 4, 10).rot('Z', s * -98).mv(s * .012, .622, .018)
    f += rosette(.035, .03, W, 8, at=(0, .62, .02)); f += leaf(.07, .055, W, .35).mv(0, .63, .012)
    g += (bk + bw + f).stand().rot('X', -11).mv(0, .235, .455)
    for i in range(22): g += ball(.005, 'brass_aged', 6, at=(-.29 + .58 * i / 21, -.292, .345), sz=1)
    P.col(-.36, .36, -.32, .30, 0, .5); P.col(-.3, .3, .22, .42, .3, 1.08)


@prop('side_table', C, dirt=.35, wear=.55)
def side_table(P):
    g = P.g; W = 'wood_panel'
    oct_ = [(.27 * cos(radians(a)) / cos(radians(22.5)), .27 * sin(radians(a)) / cos(radians(22.5))) for a in np.arange(22.5, 360, 45)]
    g += plate(oct_, .02, W, .001, grain=0).mv(z=.665); g += sweep(oct_, prof([('p', -.012), ('c', .0, .012), ('l', .004, .003), ('b', .003, .009, .018), ('l', 0, .003)]), W, back=.03, z=.652)
    g += sweep([(x * .82, y * .82) for x, y in oct_], [(0, 0), (.004, .004), (.004, .06), (0, .064)], W, back=.012, z=.59)
    for i in range(8):
        p = plate([[(-.075, 0), (.075, 0), (.075, .045), (-.075, .045)], foil(4, .017, 4, 45, (-.036, .022)), foil(4, .017, 4, 45, (.036, .022))], .008, W, .002).stand().mv(0, -.2215, .6).rot('Z', 45 * i); g += p
    g += lathe(prof([('p', .03), ('b', .03, .01, .02), ('v', [(.045, .06), (.058, .05), (.032, .07), (.024, .08), (.030, .12)]), ('b', .03, .012, .02), ('l', .022, .01), ('l', .022, .05), ('c', .075, .05), ('l', .08, .01)]), W, 16, at=(0, 0, .11))
    for i in range(3):
        l = plate(spline([(.02, .24), (.075, .25), (.15, .17), (.22, .055), (.285, .035), (.295, .012), (.28, 0), (.235, .004), (.165, .055), (.09, .13), (.02, .11)], 4), .032, W, .006).mv(z=-.016).rot('X', 90)
        g += l.rot('Z', 120 * i - 90)
    P.col(-.27, .27, -.27, .27, .55, .69); P.col(-.1, .1, -.1, .1, 0, .6)


@prop('console_table', C, dirt=.35, wear=.5)
def console_table(P):
    g = P.g; W = 'wood_oak'
    g += rloft(1.30, .40, prof([('p', 0), ('l', .008, .003), ('b', .008, .010, .016), ('l', .012, .004), ('l', .016, .004), ('l', .012, .004)]), 'marble_dark_floor', (0, 0, .825)); g += rloft(1.27, .37, prof([('p', -.02), ('c', .0, .02), ('l', .004, .004)]), W, (0, 0, .802))
    g += rloft(1.20, .33, [(0, .68), (.004, .684), (.004, .80)], W)
    f = Geo()
    for i in (-1, 0, 1):
        f += panel(.34, .10, W, .018, .012, .006).mv(i * .385, .69, .004); f += rosette(.02, .016, 'brass_aged', 6, at=(i * .385, .74, .012))
    g += f.stand().mv(0, -.165)
    for sx in (-1, 1):
        for sy in (-1, 1): g += turned_leg(.69, .032, W, 16).mv(sx * .56, sy * .125)
        g += bx(sx * .56 - .02, sx * .56 + .02, -.11, .11, .10, .135, W, .005)
        a = plate([[(0, 0), (.16, 0)] + [(.16 * cos(t) ** 1.6, -.16 * sin(t) ** 1.6) for t in np.linspace(.05, pi / 2 - .05, 9)] + [(0, -.16)], foil(3, .034, 5, 45, (.048, -.048))], .016, W, .003).sc(-sx, 1, 1)
        g += a.stand().mv(sx * .53, -.115, .685)
    g += tube([(-.55, 0, .118), (-.25, 0, .118), (0, 0, .118), (.25, 0, .118), (.55, 0, .118)], [.014, .017, .02, .017, .014], W, 10, smooth=3); g += lathe(prof([('p', .012), ('v', [(.03, .03), (.012, .04), (.02, .02), (0, .03)])]), W, 12, at=(0, 0, .13))
    P.col(-.66, .66, -.21, .21, .66, .86); P.col(-.6, .6, -.17, .17, 0, .66)


def dial(r, P, name_z, at, mat_face='ceramic', hmat='iron_black', arabic=False, pre=''):
    """Clock face in XY facing +z at `at` (stood upright), hands as separate objects."""
    f = plate(circ(r, 40), .004, mat_face, .001); num = ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
    for i in range(12):
        l = letters(num[i] if not arabic else str(i or 12), r * (.20 if not arabic else .17), space=.02).sc(.8, 1, 1).mv(y=r * .68, z=.0046); f += l.rot('Z', -30 * i)
    for i in range(60):
        w = .012 if i % 5 == 0 else .004
        f += bx(-r * w, r * w, r * .92, r * .97, .0043, .0048, 'engraving_dark', 0).rot('Z', 6 * i)
    f += sweep(circ(r, 40), [(.0, 0), (.0, .008), (.004, .012), (.012, .012), (.016, .004), (.016, 0)], 'brass_aged', back=.002)
    g = f.stand().mv(*at); x, y, z = at

    def hand(L, w, zz):
        o = [(-w * .3, -L * .16), (w * .3, -L * .16), (w * .35, 0), (w * .3, L * .42), (w * 1.2, L * .60), (w * .25, L * .76), (0, L), (-w * .25, L * .76), (-w * 1.2, L * .60), (-w * .3, L * .42), (-w * .35, 0)]
        h = plate([o, circ(w * .45, 8, (0, L * .60))], .0018, hmat, .0004).mv(z=zz); h += lathe([(w * .8, 0), (w * .8, .003), (w * .4, .005)], 'brass_aged', 12, at=(0, 0, zz)); return h
    P.sub('hand_hour', hand(r * .56, r * .055, .008).stand().mv(*at), at, 'rotate about local Z (Godot); modelled pointing to 12; clockwise from the front = negative angle')
    P.sub('hand_minute', hand(r * .84, r * .042, .012).stand().mv(*at), at, 'rotate about local Z (Godot); modelled pointing to 12; clockwise from the front = negative angle')
    return g


@prop('grandfather_clock', C, dirt=.35, wear=.45)
def grandfather_clock(P):
    g = P.g; W = 'wood_oak'; D = 'wood_panel'; B = 'brass_aged'
    # base
    g += rloft(.56, .30, prof([('p', .01), ('l', .01, .10), ('o', -.004, .03), ('b', -.004, .006, .012), ('l', -.012, .006)]), W)
    g += rloft(.52, .27, [(0, .14), (0, .56)], W); g += rloft(.52, .27, prof([('p', 0), ('b', .0, .012, .02), ('o', -.03, .045), ('l', -.036, .01)]), W, (0, 0, .55))
    f = plate([[(-.225, .165), (.225, .165), (.225, .53), (-.225, .53)], foil(4, .135, 9, 45, (0, .3475))], .016, W, .004); f += plate(foil(4, .10, 7, 45, (0, .3475)), .010, D, .004); f += rosette(.045, .028, W, 8, at=(0, .3475, .008))
    for sx in (-1, 1):
        for sy in (-1, 1): f += plate(foil(3, .026, 5, 45 if sx * sy > 0 else 135, (sx * .185, .3475 + sy * .145)), .004, D, .001).mv(z=.0155)
    g += f.stand().mv(0, -.134)
    # trunk (hollow)
    hw = .20; z0, z1 = .62, 1.56
    for s in (-1, 1): g += bx(s * hw, s * (hw - .022), -.105, .13, z0, z1, W, .002, 2); g += panel(.20, z1 - z0 - .06, D, .035, .01, .008, W).stand().rot('Z', s * 90).mv(s * (hw - .001), .012, z0 + .03)
    g += bx(-hw, hw, .115, .13, z0, z1, D, .001, 2); g += bx(-hw, hw, -.105, .13, z0, z0 + .02, W, .001); g += bx(-hw, hw, -.105, .13, z1 - .02, z1, W, .001)
    dw, dh = .30, .86
    dr = plate([[(-dw / 2, 0), (dw / 2, 0), (dw / 2, dh), (-dw / 2, dh)], lancet(dw - .09, dh - .10, 0, .045, 8, .9)], .022, W, .005)
    ol = lancet(dw - .09, dh - .10, 0, .045, 8, .9); dr += sweep(ol, [(-.002, .012), (.002, .028), (.008, .030), (.013, .022)], W, back=.004)
    dr += plate(ol, .003, 'glass_clear').mv(z=.008); dr += escutcheon(.03).mv(dw / 2 - .022, .42, .021)
    for s in (-1, 1): dr += plate(foil(3, .022, 5, 90, (s * .112, dh - .05)), .006, D, .002).mv(z=.020)
    g += dr.stand().mv(0, -.105, z0 + .04)
    for s in (-1, 1):  # quarter columns
        g += bx(s * hw, s * (dw / 2 + .002), -.107, -.085, z0, z1, W, .002, 2)
        c = lathe(prof([('p', .017), ('l', .017, .03), ('b', .012, .006, .012), ('l', .0115, .01), ('l', .0115, .78), ('b', .012, .006, .012), ('l', .017, .02), ('l', .017, .02)]), W, 12, at=(s * .178, -.112, z0 + .03)); g += c
    # hood
    g += rloft(.42, .245, prof([('p', -.012), ('c', .03, .05), ('l', .034, .006), ('b', .034, .008, .014), ('l', .030, .006)]), W, (0, .005, z1 - .01)); zh = z1 + .062
    hh = .47; hx = .235
    for s in (-1, 1): g += bx(s * hx, s * (hx - .02), -.12, .13, zh, zh + hh, W, .003, 2); g += plate([[(-.10, .05), (.10, .05), (.10, .42), (-.10, .42)], cusped(.12, .30, 0, .085, 4)], .006, W, .0015).stand().rot('Z', s * 90).mv(s * hx, .005, zh)
    g += bx(-hx, hx, .115, .13, zh, zh + hh, D, .001, 2); g += bx(-hx, hx, -.12, .13, zh + hh - .02, zh + hh, W, .002)
    mk = plate([[(-.215, 0), (.215, 0), (.215, hh), (-.215, hh)], circ(.168, 36, (0, .235))], .012, W, .003); g += mk.stand().mv(0, -.100, zh)
    g += plate([[(-.215, .01), (.215, .01), (.215, hh - .02), (-.215, hh - .02)]], .003, B).stand().mv(0, -.072, zh)
    c = (0, -.078, zh + .235); g += dial(.15, P, zh, c)
    fr = plate([[(-.217, 0), (.217, 0), (.217, hh), (-.217, hh)], circ(.172, 36, (0, .235))], .018, W, .004); fr += sweep(circ(.172, 36, (0, .235)), [(-.002, .008), (.0, .024), (.007, .027), (.012, .018)], B, back=.004); fr += plate(circ(.172, 30, (0, .235)), .003, 'glass_clear').mv(z=.006)
    for sx in (-1, 1):
        for y in (.045, .425): fr += plate(foil(3, .026, 5, 90 if y > .2 else 270, (sx * .172, y)), .005, B, .0015).mv(z=.017) + rosette(.010, .007, B, 5, 10, at=(sx * .172, y, .021))
    g += fr.stand().mv(0, -.114, zh)
    for s in (-1, 1): g += lathe(prof([('p', .017), ('l', .017, .02), ('b', .011, .007, .014), ('l', .011, .006), ('l', .010, .36), ('b', .011, .007, .014), ('l', .018, .02), ('l', .018, .026)]), W, 12, at=(s * .222, -.136, zh), rfn=lambda t, z, r: r * (1 + (.07 * cos(t * 1 + z * 60) if .06 < z < .40 else 0)))
    g += rloft(.47, .26, prof([('p', .0), ('b', .0, .008, .014), ('l', .004, .01), ('c', .035, .035), ('b', .036, .008, .014), ('l', .03, .004)]), W, (0, .0, zh + hh)); zt = zh + hh + .077
    # gabled pediment with crockets and finials
    ga = [(-.24, 0), (.24, 0), (.24, .03), (0, .27), (-.24, .03)]
    pd = plate([ga, foil(4, .052, 7, 45, (0, .105)), foil(3, .022, 5, 90, (-.115, .05)), foil(3, .022, 5, 90, (.115, .05))], .022, W, .004); pd += plate([(-.22, .005), (.22, .005), (0, .23)], .008, D).mv(z=.002)
    for s in (-1, 1):
        d = Vector((.24, .24)).normalized(); path = [(s * .262, .008), (0, .285)]
        pd += tube([(s * .262, .022, .012), (0, .290, .012)], .015, W, 6, sec=[(1, -.6), (1, .9), (.5, 1.5), (-.5, 1.2), (-1, -.6)], up=(0, 0, 1))
        for k in range(4): t = (k + .6) / 4.6; pd += leaf(.045, .035, W, .5).rot('Z', s * -10).mv(s * .262 * (1 - t), .022 + .268 * t + .008, .008)
    g += pd.stand().mv(0, -.128, zt)
    g += bx(-.23, .23, -.10, .125, zt, zt + .02, W, .003)
    fin = lathe(prof([('p', .016), ('l', .016, .02), ('b', .010, .010, .014), ('l', .009, .01), ('v', [(.022, .03), (.012, .04), (.004, .05), (0, .012)])]), W, 12, rfn=lambda t, z, r: r * (1 + .1 * abs(sin(4 * t)) * (z > .05)))
    g += fin.copy().sc(1.25).mv(0, -.118, zt + .275); g += many(fin, [(-.245, -.118, zt + .02), (.245, -.118, zt + .02)])
    # weights + pendulum
    for s, zz in ((-1, .92), (1, .84)): g += lathe(prof([('p', .0), ('l', .021, .004), ('b', .021, .004, .02), ('l', .021, .15), ('b', .021, .004, .014), ('c', .004, .02), ('l', .003, .02)]), B, 14, at=(s * .062, .06, zz)); g += tube([(s * .062, .06, zz + .22), (s * .062, .06, z1)], .0015, B, 4)
    pv = (0, .015, z1 - .03); L = .74
    p = bx(-.006, .006, -.0015, .0015, -L + .02, 0, W, .001, 2); p += lathe([(0, 0), (.03, .002), (.058, .008), (.064, .012), (.058, .016), (.03, .022), (0, .024)], B, 28).rot('X', 90).mv(0, .012, -L); p += lathe([(.018, 0), (.02, .004), (0, .007)], B, 14, caps=(False, False)).rot('X', 90).mv(0, -.012, -L)
    p += lathe([(.005, 0), (.007, .01), (.005, .02), (.002, .035)], B, 8).mv(0, 0, -L - .10); p += bx(-.012, .012, -.004, .004, -.02, .006, B, .002)
    P.sub('pendulum', p.mv(*pv), pv, 'swing about local Z (Godot), +/- 4 degrees')
    P.col(-.29, .29, -.16, .15, 0, 2.25)


def paint(P, n, w, h, style):
    g = P.g; m = {'gold': 'gold_leaf', 'dark': 'wood_panel', 'oak': 'wood_oak'}[style[0]]
    d = .02
    if style[1] == 'baroque':
        pr = [(-.012, d + .012), (-.004, d + .018), (.004, d + .012), (.018, d + .010), (.035, d + .022), (.055, d + .045), (.080, d + .058), (.105, d + .052), (.118, d + .034), (.126, d + .034), (.134, d + .020), (.134, 0)]
        md = lambda s, k, o, z: carve('leaf', .085, .014, {6, 7, 8})(s, k, *carve('gad', .026, .005, {2, 3})(s, k, o, z)); st = .0142
    elif style[1] == 'gothic':
        pr = [(-.010, d + .006), (-.002, d + .010), (.012, d + .010), (.022, d + .030), (.032, d + .032), (.036, d + .024), (.066, d + .024), (.070, d + .036), (.082, d + .038), (.090, d + .026), (.090, 0)]; md = None; st = .1
    else:
        pr = [(-.010, d + .004), (-.004, d + .010), (.008, d + .012), (.020, d + .022), (.040, d + .034), (.056, d + .032), (.066, d + .018), (.074, d + .016), (.074, 0)]; md = carve('rope', .030, .004, {4, 5, 6}); st = .010
    nper = 2 * (w + h)
    f = picture_frame(w, h, pr, m, md, max(st, nper / 420), back=.006); e = pr[-1][0]; hi = max(z for _, z in pr)
    if style[1] == 'baroque':
        for sx in (-1, 1):
            for sy in (-1, 1):
                q = Geo(); q += leaf(.16, .10, m, .22, 4, 6, 9).rot('Z', -90).mv(-.01, 0, 0); q += leaf(.16, .10, m, .22, 4, 6, 9).mv(0, -.01, 0); q += leaf(.13, .10, m, .35, 4, 6, 9).rot('Z', 135 + 180).mv(.0, .0, .008); q += rosette(.032, .024, m, 8, at=(0, 0, .022))
                if sx * sy > 0: q.rot('Z', 180)
                else: q.rot('Z', 90)
                # leaves run along both rails away from the corner
                q.v[:, 0] = np.abs(1) * q.v[:, 0]
                f += corner(q, sx, sy, w, h, .07, hi - .022)
        for s in (-1, 1): f += (leaf(.13, .075, m, .25, 4, 5, 8).rot('Z', -88) + leaf(.13, .075, m, .25, 4, 5, 8).rot('Z', 88) + rosette(.034, .03, m, 9, at=(0, 0, .012))).mv(0, s * (h / 2 + .078), hi - .016)
        f += (leaf(.10, .11, m, .3, 5, 6, 8) + leaf(.09, .06, m, .3).rot('Z', 50) + leaf(.09, .06, m, .3).rot('Z', -50)).mv(0, h / 2 + .105, hi - .03)
    elif style[1] == 'gothic':
        for sx in (-1, 1):
            for sy in (-1, 1): f += rloft(.115, .115, prof([('p', 0), ('l', 0, d + .036), ('o', -.012, .008)]), m, (sx * (w / 2 + .038), sy * (h / 2 + .038), 0)); f += plate(foil(4, .036, 6, 0), .006, 'gold_leaf', .002).mv(sx * (w / 2 + .038), sy * (h / 2 + .038), d + .043)
        k = int(w / .09)
        for i in range(k): f += plate(foil(4, .0125, 3, 45), .004, 'gold_leaf', .0012).mv((i + .5) / k * w - w / 2, h / 2 + .051, d + .0235) + plate(foil(4, .0125, 3, 45), .004, 'gold_leaf', .0012).mv((i + .5) / k * w - w / 2, -h / 2 - .051, d + .0235)
        k = int(h / .09)
        for i in range(k): f += many(plate(foil(4, .0125, 3, 45), .004, 'gold_leaf', .0012), [(s * (w / 2 + .051), (i + .5) / k * h - h / 2, d + .0235) for s in (-1, 1)])
        f += picture_frame(w, h, [(-.012, d + .003), (-.012, d + .008), (-.004, d + .012), (.0, d + .008)], 'gold_leaf')
    cv = grid(6, 6, lambda u, v: ((u - .5) * w, (v - .5) * h, d + .001 - .004 * sin(pi * u) * sin(pi * v)), n, uv='unit'); f += cv
    f += bx(-w / 2 - .02, w / 2 + .02, -h / 2 - .02, h / 2 + .02, .002, .012, 'timber_rot', .001)
    if style[2]: f += plate([[(-.09, 0), (.09, 0), (.09, .03), (-.09, .03)]], .003, 'brass_aged', .001).mv(0, -h / 2 - e * .62, hi - .006 if style[1] != 'gothic' else d + .034)
    g += f.stand(); g.rot('Z', 0)
    P.note = {'canvas_m': [w, h], 'canvas_uv': 'u left->right, v bottom->top, full 0..1'}


def corner(q, sx, sy, w, h, off, z):
    """Place a corner ornament whose leaves were built along +X and +Y from the origin, mirrored into the right quadrant."""
    c = Geo(); m = q.m[0]
    c += leaf(.17, .095, m, .22, 4, 6, 9).rot('Z', -90); c += leaf(.17, .095, m, .22, 4, 6, 9); c += leaf(.10, .10, m, .35, 4, 6, 8).rot('Z', 135); c += rosette(.034, .026, m, 8, at=(0, 0, .018))
    c.sc(-sx, -sy, 1)
    return c.mv(sx * (w / 2 + off), sy * (h / 2 + off), z)


for _n, _w, _h, _s in ((1, 1.05, 1.40, ('gold', 'baroque', 1)), (2, .75, 1.00, ('dark', 'gothic', 1)), (3, 1.40, 1.05, ('gold', 'baroque', 0)), (4, .60, .80, ('gold', 'rope', 1)), (5, .90, 1.20, ('oak', 'gothic', 1)), (6, .75, 1.00, ('dark', 'rope', 0))):
    prop('painting_%02d' % _n, C, 'wall', dirt=.55, wear=.35, angle=50)(lambda P, n=_n, w=_w, h=_h, s=_s: paint(P, 'painting_%02d' % n, w, h, s))


@prop('memorial_plaque', C, 'wall', dirt=.5, wear=.4)
def memorial_plaque(P):
    B = 'brass_aged'; f = Geo()
    o = [(-.42, -.29), (.42, -.29), (.42, .20)] + [(.42 - .10 + .10 * cos(t), .20 + .0 + .10 * sin(t)) for t in ()] + spline([(.42, .20), (.33, .22), (.26, .29), (.12, .30), (0, .38), (-.12, .30), (-.26, .29), (-.33, .22), (-.42, .20)], 4)[1:].tolist()
    f += plate([(a * 1.06, b * 1.08) for a, b in o], .02, 'wood_panel', .007); f += plate(o, .010, B, .003).mv(z=.02)
    f += sweep(o, [(-.026, .028), (-.024, .033), (-.018, .035), (-.012, .033), (-.010, .028)], B, back=.027)
    y = .165
    f += letters('IN MEMORY OF', .026).mv(y=y, z=.0304); y -= .066
    f += letters('THE BELLWETHERS', .046).mv(y=y, z=.0304); y -= .056
    f += letters('TAKEN IN THE AUTUMN OF 1918', .022).mv(y=y, z=.0304); y -= .056
    for s in ('ALDEN   -   EZRA', 'CONSTANCE'): f += letters(s, .028).mv(y=y, z=.0304); y -= .046
    f += letters('LET NO ONE LEAVE UNMOURNED', .021).mv(y=-.225, z=.0304); f += bx(-.17, .17, -.168, -.166, .0298, .0308, 'engraving_dark', 0)
    # small tolling bell crest
    f += lathe(prof([('p', .036), ('l', .037, .004), ('c', .022, .03), ('l', .018, .02), ('c', .0, .012)]), B, 18).rot('X', -90).sc(1, 1, .35).mv(0, .248, .031)
    for s in (-1, 1): f += leaf(.10, .035, B, .1).rot('Z', s * -80).mv(s * .035, .255, .029)
    for sx in (-1, 1):
        for sy in (-.26, .172): f += lathe([(.011, 0), (.0105, .004), (.006, .008), (0, .009)], B, 12, caps=(False, False), at=(sx * .392, sy, .03))
    P.g += f.stand()


@prop('flower_stand', C, dirt=.4, wear=.4)
def flower_stand(P):
    g = P.g; W = 'wood_panel'; rn = random.Random(4)
    g += lathe(prof([('p', .10), ('l', .16, .006), ('b', .158, .008, .014), ('l', .15, .006)]), W, 24, at=(0, 0, .80)); g += lathe(prof([('p', .022), ('b', .022, .012, .02), ('v', [(.03, .08), (.042, .10), (.026, .12), (.02, .14)]), ('b', .022, .012, .018), ('v', [(.036, .06), (.024, .08)]), ('c', .08, .05)]), W, 16, at=(0, 0, .145), rfn=lambda t, z, r: r * (1 + .05 * cos(3 * t + z * 40) * (.05 < z < .45)))
    for i in range(3): g += plate(spline([(.01, .23), (.05, .23), (.11, .15), (.17, .05), (.225, .03), (.225, 0), (.18, .0), (.11, .055), (.05, .12), (.01, .12)], 4), .026, W, .005).mv(z=-.013).rot('X', 90).rot('Z', 120 * i + 30)
    v = prof([('p', .055), ('l', .055, .008), ('c', .035, .015), ('v', [(.075, .07), (.092, .07), (.06, .08), (.042, .05), (.062, .03)]), ('l', .058, .002), ('v', [(.038, -.03), (.05, -.05)]), ('l', 0, -.01)])
    g += lathe(v, 'ceramic', 32, at=(0, 0, .834), rfn=lambda t, z, r: r * (1 + (.045 * abs(cos(8 * t)) if .03 < z < .20 else 0)))
    for s in (-1, 1): g += tube([(s * .055, 0, 1.10), (s * .10, 0, 1.115), (s * .115, 0, 1.05), (s * .088, 0, .99)], [.008, .007, .007, .010], 'ceramic', 8, smooth=5)
    g += sweep(circ(.050, 24), prof([('p', 0), ('b', .0, .006, .010)]), 'gold_leaf', back=.004, z=1.082)
    for i in range(13):
        a = rn.random() * tau; t = rn.uniform(.10, .75)
        g += stem_flower((cos(a) * .025, sin(a) * .025, 1.12), (cos(a) * t, sin(a) * t, 1), rn.uniform(.24, .40), rn.uniform(.35, 1.0), i + 5, rn.uniform(.034, .056), ('paper_old', 'leather_old')[i % 2])
    for i in range(6): g += dead_leaf(.05, i + 40).rot('Z', i * 60 + 11).mv(cos(i) * .11, sin(i) * .11, .8365)
    for i in range(3): g += dead_leaf(.055, i + 60).rot('Z', i * 130).mv(cos(i * 2.2) * .2, sin(i * 2.2) * .2, .006)
    P.col(-.12, .12, -.12, .12, 0, 1.1)


def iron_foot(r, h, B, n=3):
    g = Geo()
    for i in range(n):
        q = tube([(.0, 0, h), (r * .30, 0, h * .93), (r * .62, 0, h * .45), (r * .90, 0, h * .12), (r, 0, .018)], [.012, .012, .010, .010, .012], B, 7, smooth=4); q += volute(.028, B, 1.3, .3, 5, 12, a0=90, dirn=-1).rot('X', 90).mv(r, 0, .034)
        q += volute(.042, B, 1.4, .17, 5, 14, a0=30, dirn=1).rot('X', 90).mv(r * .30, 0, h * .55); g += q.rot('Z', 360 / n * i - 90)
    return g


@prop('candelabra_floor', C, dirt=.45, wear=.35)
def candelabra_floor(P):
    g = P.g; B = 'iron_black'; b = 'brass_aged'
    g += iron_foot(.24, .24, B)
    g += lathe(prof([('p', .012), ('b', .014, .016, .025), ('l', .012, .02), ('l', .011, .30), ('b', .013, .012, .02), ('v', [(.022, .03), (.013, .04)]), ('l', .011, .36), ('b', .013, .014, .024), ('v', [(.03, .05), (.012, .06)]), ('l', .010, .10)]), B, 12, at=(0, 0, .21), rfn=lambda t, z, r: r * (1 + .10 * cos(2 * t + z * 70)))
    R.seed(3); hs = [.10, .13, .19, .115, .155]
    for i, x in enumerate((-.30, -.155, 0, .155, .30)):
        zz = 1.27 - .10 * (abs(x) / .30) ** 1.2 + (.02 if x == 0 else 0)
        if x:
            s = 1 if x > 0 else -1
            g += tube([(0, 0, 1.02 + (.06 if abs(x) < .2 else 0)), (x * .45, 0, .985 + (.07 if abs(x) < .2 else 0)), (x * .92, 0, 1.05 + (.05 if abs(x) < .2 else 0)), (x, 0, zz)], [.008, .007, .0065], B, 7, smooth=5)
            g += volute(abs(x) * .16, B, 1.4, .16, 5, 14, a0=(200 if s > 0 else -20), dirn=s).rot('X', 90).mv(x * .72, 0, 1.075 + (.06 if abs(x) < .2 else 0))
        else: g += tube([(0, 0, 1.15), (0, 0, zz)], .009, B, 8)
        g += lathe(prof([('p', .010), ('c', .040, .016), ('l', .042, .005), ('l', .038, .002), ('l', .018, -.005), ('l', .016, .018)], seg=3), b, 16, at=(x, 0, zz - .004))
        g += wax_pool(.027, .006, i).mv(x, 0, zz + .012)
        c, w = candle(.0145, hs[i], 14, 10, 5, seed=i + 2, lean=0); g += c.rot('X', R.uniform(-2, 2)).mv(x, 0, zz + .01); P.flame((x, 0, zz + .006 + w), .05)
    g += leaf(.09, .05, b, .4).rot('X', 90).mv(0, -.012, 1.03)
    P.light((0, 0, 1.52)); P.col(-.12, .12, -.12, .12, 0, 1.4)


@prop('candle_single', C, dirt=.4, wear=.4, floor_dirt=0)
def candle_single(P):
    g = P.g; B = 'brass_aged'
    g += lathe(prof([('p', .058), ('l', .062, .003), ('l', .076, .015), ('b', .076, .003, .004), ('l', .072, -.002), ('l', .060, -.013), ('l', .026, 0), ('c', .013, .024), ('b', .013, .006, .010), ('l', .013, .012), ('l', .020, .004), ('l', .019, .003)], seg=3), B, 24)
    g += tube([(.072, 0, .017), (.100, 0, .030), (.108, 0, .012), (.070, 0, .008)], [.004, .005, .004], B, 6, smooth=4)
    zb = max(g.v[:, 2]) - .012
    g += wax_pool(.024, .008, 5).mv(.004, 0, zb + .008); g += wax_pool(.03, .004, 9).mv(.022, -.018, .014)
    c, w = candle(.0135, .10, 18, 14, 6, seed=11); g += c.rot('Y', 1.5).mv(0, 0, zb); P.flame((.0025, 0, zb + w - .003), .048); P.light((0, 0, zb + w + .03))


@prop('candle_cluster', C, dirt=.3, wear=.2, floor_dirt=0)
def candle_cluster(P):
    g = P.g; rn = random.Random(8)
    g += wax_pool(.125, .009, 3, 40); g += wax_pool(.07, .012, 6, 26).mv(.03, -.03, .002)
    for i, (x, y, r, h) in enumerate(((0, .02, .030, .21), (.068, .0, .026, .13), (-.062, .012, .028, .155), (.02, -.062, .024, .085), (-.04, -.058, .022, .055), (.055, .062, .020, .10), (-.03, .078, .018, .045), (.10, -.045, .016, .03))):
        c, w = candle(r, h, 20, 14, rn.randint(5, 9), seed=i + 20); g += c.mv(x, y, .004)
        g += wax_pool(r * 1.7, .010, i + 3).mv(x, y, .003)
        if i not in (4, 6): P.flame((x + .0025, y, w + .001), rn.uniform(.04, .055))
    P.light((0, 0, .26))


@prop('candle_wall_ledge', C, 'wall', dirt=.5, wear=.4)
def candle_wall_ledge(P):
    g = P.g; S = 'stone_carved'
    g += plate([lancet(.24, .42, 0, 0, 8)], .03, S, .006).stand().mv(z=-.10); g += plate([lancet(.17, .32, 0, 0, 8)], .006, 'engraving_dark').stand().mv(0, -.0265, -.05)
    o = lancet(.17, .32, 0, 0, 8); g += sweep(o, [(-.004, .028), (.0, .036), (.008, .038), (.013, .030)], S, back=.005).stand().mv(z=-.05)
    g += skin([[(-.12 - q, .0, z), (-.10 - q, -.12 - q, z), (-.05, -.17 - q, z), (.05, -.17 - q, z), (.10 + q, -.12 - q, z), (.12 + q, 0, z)] for q, z in ((-.05, -.14), (-.045, -.12), (-.01, -.095), (0, -.085), (0, -.055), (-.006, -.05))], S)
    g += skin([[(-a, 0, z), (-a * .82, -a, z), (0, -a * 1.35, z), (a * .82, -a, z), (a, 0, z)] for a, z in ((0.0001, -.30), (.018, -.285), (.022, -.265), (.014, -.255), (.016, -.245), (.042, -.215), (.050, -.18), (.074, -.150), (.080, -.135))], S)
    for i, (x, y, r, h) in enumerate(((-.045, -.10, .021, .11), (.03, -.115, .018, .07), (.055, -.06, .02, .15))):
        g += wax_pool(r * 1.9, .009, i).mv(x, y, -.052); c, w = candle(r, h, 18, 12, 6, seed=i + 60); g += c.mv(x, y, -.05); P.flame((x + .0025, y, -.052 + w), .045)
    for i, (x, l) in enumerate(((-.05, .07), (-.035, .04), (.03, .055))): g += tube([(x, -.150 - .02 * (abs(x) < .05), -.048), (x, -.176, -.058), (x, -.178, -.058 - l * .6), (x, -.172, -.058 - l)], [.004, .0045, .003, .0045], 'wax', 6, smooth=3)
    P.light((0, -.10, .13))


@prop('umbrella_stand', C, dirt=.45, wear=.5)
def umbrella_stand(P):
    g = P.g; B = 'iron_black'
    g += rloft(.24, .24, prof([('p', 0), ('l', .012, .004), ('l', .012, .02), ('o', -.002, .015), ('l', -.012, .0), ('l', -.02, -.02)]), B); g += bx(-.10, .10, -.10, .10, .008, .012, 'iron_rust', 0)
    for i in range(4):
        q = plate([[(-.10, 0), (.10, 0), (.10, .52), (-.10, .52)], cusped(.076, .40, -.046, .03, 4), cusped(.076, .40, .046, .03, 4), foil(4, .036, 6, 45, (0, .465))], .008, B, .002).stand().mv(0, -.108, .035).rot('Z', 90 * i); g += q
        g += lathe(prof([('p', .010), ('l', .010, .53), ('b', .010, .005, .01), ('v', [(.013, .015), (0, .03)])]), B, 8).mv(.108, .108, .03).rot('Z', 90 * i)
    g += rring(.216, .216, prof([('p', 0), ('b', .002, .007, .014), ('l', 0, .001)]), B, (0, 0, .55), .008)

    def umb(L, seed, mat):
        u = lathe(prof([('p', .002), ('l', .004, .05), ('l', .008, .02), ('v', [(.024, .16), (.030, .16), (.022, .14)]), ('l', .010, .03), ('l', .006, .01)]), mat, 32, rfn=lambda t, z, r: r * (1 + (.22 * (abs(((t * 8 / tau + z * 1.2) % 1) - .5) * 2 - .5) if r > .009 else 0)))
        u += tube([(0, 0, .55), (0, 0, L - .07), (0, .004, L - .02), (0, .035, L), (0, .062, L - .025), (0, .064, L - .05)], [.0055, .006, .007, .009, .009, .008], 'wood_panel', 8, smooth=3); u += tube([(.024, 0, .33), (0, .026, .335), (-.026, 0, .33), (0, -.027, .325)], .003, mat, 4, closed=True); return u
    g += umb(.86, 1, 'velvet_black').rot('Y', 5).rot('X', -4).rot('Z', 30).mv(-.03, .03, .012); g += umb(.80, 2, 'velvet_black').rot('Y', -6).rot('X', 5).rot('Z', 200).mv(.045, -.03, .012)
    c = tube([(0, 0, 0), (0, 0, .84)], [.007, .010], 'wood_oak', 8) + lathe([(.011, 0), (.012, .02), (.012, .03)], 'brass_aged', 10, at=(0, 0, .82)) + ball(.021, 'brass_aged', 12, at=(0, 0, .865)); g += c.rot('Y', 7).rot('Z', 80).mv(.04, .05, .012)
    P.col(-.12, .12, -.12, .12, 0, .6)


@prop('coat_rack', C, dirt=.4, wear=.5)
def coat_rack(P):
    g = P.g; W = 'wood_panel'
    g += lathe(prof([('p', .03), ('b', .028, .012, .02), ('l', .024, .01), ('v', [(.034, .12), (.026, .16), (.022, .12)]), ('b', .022, .012, .02), ('l', .020, .01), ('v', [(.024, .28), (.018, .30)]), ('b', .02, .012, .02), ('v', [(.028, .08), (.02, .10)]), ('l', .018, .22), ('b', .02, .012, .02), ('v', [(.03, .05), (.012, .05)]), ('b', .01, .012, .022), ('l', 0, .006)]), W, 14, at=(0, 0, .16))
    for i in range(4):
        l = tube([(.015, 0, .36), (.06, 0, .33), (.13, 0, .20), (.20, 0, .10), (.27, 0, .045), (.31, 0, .014)], [.014, .016, .015, .014, .015, .014], W, 8, smooth=4); g += l.rot('Z', 90 * i + 45)
    for i in range(6):
        h = tube([(.012, 0, 1.58), (.07, 0, 1.56), (.13, 0, 1.60), (.17, 0, 1.69), (.155, 0, 1.755)], [.009, .009, .008, .008, .010], W, 7, smooth=4); h += ball(.013, W, 8, at=(.153, 0, 1.762)); h += tube([(.03, 0, 1.57), (.08, 0, 1.50), (.12, 0, 1.49), (.135, 0, 1.53)], [.007, .007, .008], W, 7, smooth=4); h += ball(.011, W, 8, at=(.136, 0, 1.536)); g += h.rot('Z', 60 * i + 15)
    # a felt hat and a scarf left behind
    hat = lathe([(.0, .118), (.05, .122), (.082, .112), (.094, .07), (.098, .02), (.12, .006), (.155, .010), (.168, .022), (.166, .018), (.15, .004), (.10, -.002), (.09, .02)][::-1], 'velvet_black', 28, caps=(False, False), rfn=lambda t, z, r: r * (1 + .09 * abs(cos(t)))); g += hat.rot('X', 24).rot('Z', 15 + 90).mv(.17 * cos(radians(15)), .17 * sin(radians(15)), 1.72)

    def sc(u, v):
        s = v * 2 - 1; d = abs(s); x = .012 + .03 * sin(u * 9) * .5; return (.148 + .028 * s * 1.2 + .012 * sin(u * 12 + d * 3), (u - .5) * (.05 + .10 * d), 1.545 - max(0, d - .04) * (.62 if s > 0 else .50) + .008 * sin(u * pi))
    g += shell(grid(8, 22, sc, 'carpet_runner'), .004).rot('Z', 135)
    P.col(-.1, .1, -.1, .1, 0, 1.75)


if __name__ == '__main__': main(C)
