import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proplib import *
from parts import *
from office import rr, rloftr
C = 'maintenance'; B = 'brass_aged'; K = 'iron_black'; W = 'wood_oak'; T = 'metal_painted'; RU = 'iron_rust'; IN = 'engraving_dark'


def rivet(r=.012, mat=K): return lathe([(r, 0), (r * .8, r * .5), (0, r * .75)], mat, 6, caps=(False, False))


def flange(r, t, mat, bolts=6, rb=None):
    g = lathe([(r, 0), (r, t), (r * .97, t + .002)], mat, 24)
    for i in range(bolts): a = tau * i / bolts; g += lathe([(r * .085 + .003, 0), (r * .085 + .003, .009)], RU, 6, at=(r * .80 * cos(a), r * .80 * sin(a), t))
    return g


def handwheel(r, mat=RU, n=5, seg=36):
    """Valve wheel in XY facing +z."""
    g = tube([((r + .003 * cos(n * a)) * cos(a), (r + .003 * cos(n * a)) * sin(a), 0) for a in np.linspace(0, tau, seg, endpoint=False)], r * .105, mat, 8, closed=True)
    for i in range(n): a = tau * (i + .5) / n; g += tube([(r * .16 * cos(a), r * .16 * sin(a), -r * .10), (r * .55 * cos(a + .12), r * .55 * sin(a + .12), -r * .06), (r * .98 * cos(a), r * .98 * sin(a), 0)], [r * .075, r * .06, r * .075], mat, 6, smooth=3)
    return g + lathe([(r * .20, -r * .22), (r * .22, -r * .16), (r * .20, r * .02), (r * .11, r * .04)], mat, 14) + lathe([(r * .09, r * .03), (r * .09, r * .12)], B, 6)


def gauge(r):
    g = lathe(prof([('p', r * .8), ('l', r, r * .1), ('l', r, r * .4), ('b', r * .97, r * .06, r * .12), ('l', r * .90, .001), ('l', r * .89, -r * .12)]), B, 28, caps=(True, False)); z = r * .5; g += lathe([(r * .9, z), (0, z + .0005)], 'ceramic', 28, caps=(False, False))
    for i in range(11): g += bx(-r * .012, r * .012, r * .66, r * .80, z + .001, z + .0016, IN, 0).rot('Z', 130 - 26 * i)
    return g + plate([(-r * .05, -r * .2), (r * .05, -r * .2), (0, r * .66)], .001, RU).rot('Z', 74).mv(z=z + .003) + lathe([(r * .07, z), (r * .06, z + .006)], B, 8) + lathe([(r * .9, z + .010), (0, z + .013)], 'glass_clear', 24, caps=(False, False))


@prop('boiler_old', C, dirt=.6, wear=.5, wet=.1)
def boiler_old(P):
    g = P.g; r = .47; z0 = .20; dn = lambda t, z, q: q * (1 - .018 * math.exp(-((t - 5.6) / .22) ** 2 - ((z - 1.35) / .12) ** 2) + .003 * sin(5 * t + z * 4))
    g += lathe(prof([('p', .40), ('l', .50, .03), ('l', .50, .06), ('o', r + .012, .04), ('l', r + .012, .05), ('l', r, .004), ('l', r, .42), ('l', r + .010, .003), ('l', r + .010, .07), ('l', r, .003), ('l', r, .40), ('l', r + .010, .003), ('l', r + .010, .07), ('l', r, .003), ('l', r, .30), ('b', r, .016, .035), ('v', [(.40, .10), (.26, .075), (.13, .025)]), ('l', .13, .05)]), RU, 44, at=(0, 0, z0), rfn=dn)
    for z in (.36, .815, 1.29): g += around(rivet(.012, RU).rot('X', 90).mv(0, -(r + .010), z0 + z), 26)
    for i in range(12): g += rivet(.012, RU).rot('X', 90).mv(0, -(r + .001), z0 + .42 + i * .030).rot('Z', 118)
    for i in range(4): g += (plate([(-.06, 0), (.06, 0), (.045, .06), (.05, .22), (-.05, .22), (-.045, .06)], .06, K, .008).stand().mv(0, -.41, 0) + bx(-.075, .075, -.50, -.40, 0, .022, K, .006)).rot('Z', 45 + 90 * i)
    # fire door, set in a cast front plate that follows the shell
    f = plate([rr(.48, .62, .05, 5, (0, .31)), lancet(.30, .33, 0, .22, 7), rr(.28, .10, .01, 3, (0, .10))], .05, K, .008); f += bx(-.22, .22, .02, .60, -.10, .004, K, 0, 1)
    dr = plate(lancet(.325, .355, 0, .207, 9), .026, K, .008) + plate(lancet(.24, .25, 0, .245, 8), .010, K, .004).mv(z=.024) + plate(foil(4, .045, 6, 45, (0, .355)), .008, K, .002).mv(z=.032)
    for z in (.27, .42): dr += bx(-.20, -.02, z - .016, z + .016, .024, .036, K, .003, 0) + lathe([(.014, -.025), (.014, .025)], K, 10).rot('X', 90).mv(-.195, z, .030)
    dr += tube([(.12, .36, .03), (.16, .36, .055), (.165, .33, .062), (.165, .27, .062), (.16, .255, .055)], [.010, .011, .013, .013, .010], B, 8, smooth=3); f += dr.mv(z=.045)
    for i in range(7): f += bx(-.125 + i * .038, -.112 + i * .038, .058, .142, .01, .048, K, .002, 1)
    f += plate(rr(.30, .055, .006, 2), .006, B, .0015).mv(0, .585, .050) + letters('BELLWETHER', .019).mv(0, .586, .0565) + letters('FOUNDRY 1911', .011).mv(0, .568, .0565)
    for sx in (-1, 1):
        for y in (.05, .31, .57): f += rivet(.012).mv(sx * .215, y, .05)
    g += f.stand().mv(0, -.445, z0 + .13)
    # flue, elbow into the wall behind
    g += tube([(0, 0, 1.80), (0, 0, 2.15), (0, .02, 2.27), (0, .10, 2.36), (0, .24, 2.38), (0, .56, 2.38)], .115, RU, 20, smooth=4); 
    for z in (1.93, 2.12): g += torus(.117, .010, RU, 24, 6, (0, 0, z))
    g += torus(.117, .010, RU, 24, 6).rot('X', 90).mv(0, .30, 2.38)
    # gauge on a siphon, gauge glass, safety valve
    g += tube([(-.16, -.42, 1.46), (-.16, -.50, 1.46), (-.16, -.52, 1.49), (-.16, -.52, 1.55)], .010, B, 8, smooth=3); g += gauge(.075).stand().mv(-.16, -.49, 1.62)
    g += (lathe([(.007, 0), (.007, .26)], 'glass_clear', 8) + many(lathe([(.014, 0), (.014, .03), (.009, .034)], B, 6), [(0, 0, -.02), (0, 0, .245)]) + many(tube([(0, 0, 0), (0, .07, 0)], .008, B, 6), [(0, 0, 0), (0, 0, .26)]) + many(tube([(.022, .01, .0), (-.022, .01, .0)], .005, B, 6), [(0, 0, -.005), (0, 0, .265)])).mv(.17, -.495, 1.36)
    g += lathe(prof([('p', .035), ('l', .035, .05), ('l', .05, .004), ('l', .05, .015), ('l', .026, .004), ('l', .024, .07), ('b', .026, .008, .015), ('l', .008, .004), ('l', .008, .03)]), B, 16, at=(.20, .05, 1.76)); g += bx(.05, .36, .04, .06, 1.935, 1.955, K, .004, 0) + lathe([(.035, 0), (.035, .05)], K, 14, at=(.07, .05, 1.88))
    # feed and return pipes with a valve
    p = [(.44, 0, .52), (.62, 0, .52), (.70, 0, .55), (.72, 0, .64), (.72, 0, 1.10), (.72, 0, 1.70), (.72, .03, 1.80), (.72, .12, 1.84), (.72, .56, 1.84)]; g += tube(p, .030, RU, 12, smooth=4); g += flange(.062, .014, RU).rot('Y', 90).mv(.455, 0, .52)
    for z in (.80, 1.24): g += flange(.058, .012, RU, 5).mv(.72, 0, z) + flange(.058, .012, RU, 5).rot('X', 180).mv(.72, 0, z)
    g += ball(.056, K, 14, at=(.72, 0, 1.02), sz=1.1); g += tube([(.72, -.04, 1.02), (.72, -.13, 1.02)], [.024, .018], K, 10); g += lathe([(.030, 0), (.030, .02)], B, 6).rot('X', 90).mv(.72, -.085, 1.02); g += handwheel(.075, RU, 4, 24).stand().mv(.72, -.145, 1.02)
    g += tube([(-.44, .05, .42), (-.60, .06, .42), (-.66, .10, .40), (-.67, .16, .34), (-.67, .17, .0)], .024, RU, 10, smooth=4) + flange(.052, .012, RU, 5).rot('Y', -90).mv(-.455, .05, .42)
    P.col(-.50, .50, -.56, .50, 0, 1.95); P.col(.66, .78, -.18, .06, 0, 1.85); P.mark('mk_steam', (.20, .05, 1.96)); P.mark('mk_fire', (0, -.40, .60)); P.note = {'flue': 'leaves at y=2.38 towards -Z, ends 0.56 m behind the origin'}


@prop('fuse_box', C, 'wall', dirt=.55, wear=.55)
def fuse_box(P):
    g = P.g; w, h, d, t = .46, .62, .15, .012
    g += bx(-w / 2, w / 2, -.012, 0, -h / 2, h / 2, T, .002)
    for s in (-1, 1): g += bx(s * w / 2, s * (w / 2 - t), -d, 0, -h / 2, h / 2, T, .003, 2); g += bx(-w / 2, w / 2, -d, 0, s * h / 2, s * (h / 2 - t), T, .003, 0)
    g += bx(-w / 2 + .03, w / 2 - .03, -.040, -.012, -h / 2 + .03, h / 2 - .03, 'slate_ancient', .004, 2)
    y = -.040
    for i in range(4):      # knife switches: jaws, hinge, bus, lever
        x = -.135 + i * .09; zt, zb = .215, .085
        for z in (zt, zb): g += bx(x - .024, x + .024, y - .006, y, z - .016, z + .016, B, .001) + bx(x - .017, x - .013, y - .028, y - .005, z - .011, z + .011, B, .001) + bx(x + .013, x + .017, y - .028, y - .005, z - .011, z + .011, B, .001) + screw(.004, B, i * 40).stand().mv(x, y - .006, z + .011 * (1 if z > .1 else -1))
        pv = (x, y - .020, zb); l = Geo()
        for s in (-1, 1): l += bx(x + s * .013 - .0018, x + s * .013 + .0018, y - .026, y - .013, zb - .006, zt + .012, B, .0008, 2)
        l += bx(x - .018, x + .018, y - .028, y - .010, zt + .008, zt + .024, 'wood_panel', .003) + lathe(prof([('p', .006), ('l', .006, .012), ('v', [(.011, .015), (.012, .02), (.007, .012), (0, .003)])]), K, 12).stand().mv(x, y - .026, zt + .016) + tube([(x - .022, y - .020, zb), (x + .022, y - .020, zb)], .0032, B, 8)
        P.sub('lever_%d' % (i + 1), l, pv, 'closed (ON) as modelled; opens by rotating about local X (Godot) by up to +75 degrees (handle swings out towards +Z and down)')
        f = lathe(prof([('p', .026), ('l', .026, .010), ('l', .022, .003), ('l', .021, .016), ('b', .019, .003, .005), ('l', .012, .001)]), 'ceramic', 18, caps=(True, False)) + lathe([(.012, .033), (0, .034)], 'glass_clear' if i != 2 else IN, 14, caps=(False, False)) + lathe([(.0125, .030), (0, .0302)], B, 12, caps=(False, False)); g += f.stand().mv(x, y, -.035)
        g += bx(x - .026, x + .026, y - .0016, y - .0005, -.092, -.074, 'paper_old', 0) + letters(('HALL', 'CHAPEL', 'CRYPT', 'WORKS')[i], .0085).stand().mv(x, y - .0019, -.0875)
        g += tube([(x, y - .006, zb - .01), (x, y - .016, .03), (x, y - .012, -.01)], .0028, IN, 5, smooth=3); g += tube([(x, y - .010, -.06), (x + .01, y - .02, -.13), (x * .7, y - .018, -.19), (x * .5, y - .010, -h / 2 + .02)], .0032, ('carpet_runner', IN, 'rope', IN)[i], 5, smooth=4)
    g += bx(-.17, .17, y - .010, y, -.215, -.195, B, .002, 0)
    for x in (-.10, .10): g += tube([(x, -.075, h / 2 - .005), (x, -.075, h / 2 + .22)], .016, RU, 10) + lathe([(.024, 0), (.024, .012)], RU, 6, at=(x, -.075, h / 2)); g += bx(-.15, .15, -.004, 0, h / 2 + .14, h / 2 + .165, RU, .001, 0)
    dw, dh = w + .004, h + .004; dr = panel(dw, dh, T, .035, .010, .004) + bx(-dw / 2, dw / 2, .002, dh - .002, -.012, .002, T, .001, 1); dr += plate([(-.036, 0), (.036, 0), (0, .064)], .002, B, .0005).mv(0, .40, .008) + strip3([(.006, .449), (-.008, .428), (.005, .428), (-.006, .409)], .004, .0106)
    dr += lathe(prof([('p', .012), ('l', .011, .006), ('l', .006, .003)]), B, 12).mv(dw / 2 - .02, dh / 2, .009) + bx(-.004, .004, -.022, .022, .016, .022, B, .002).mv(dw / 2 - .02, dh / 2)
    P.sub('door', dr.stand().mv(0, -d - .002, -h / 2 - .002), (-w / 2, -d - .002, 0), 'hinge on the left edge, rotates about local Y (Godot); negative angle opens; closed as modelled')
    for z in (-.2, .2): g += lathe([(.007, 0), (.007, .05)], T, 8, at=(-w / 2 - .004, -d - .002, z - .025))
    P.mark('mk_sparks', (.045, -.08, .15)); P.col(-w / 2, w / 2, -d, 0, -h / 2, h / 2)


def strip3(pts, w, z):
    g = strip(pts, w, z); g.m = [IN] * len(g.f); g.e = [0] * len(g.f); return g


@prop('toolbox', C, dirt=.5, wear=.75, floor_dirt=.15)
def toolbox(P):
    g = P.g; w, d, h = .46, .21, .16; t = .004
    g += bx(-w / 2, w / 2, -d / 2, d / 2, 0, .006, T, .002)
    for s in (-1, 1): g += bx(-w / 2, w / 2, s * d / 2, s * (d / 2 - t), 0, h, T, .0015, 0) + bx(s * w / 2, s * (w / 2 - t), -d / 2, d / 2, 0, h, T, .0015, 1) + bx(-w / 2 - .001, w / 2 + .001, s * (d / 2 + .001), s * (d / 2 - .001), .05, .056, T, .001, 0)
    # lift-out tray full of tools
    g += bx(-w / 2 + .012, w / 2 - .012, -d / 2 + .012, d / 2 - .012, .100, .103, T, .001); 
    for s in (-1, 1): g += bx(-w / 2 + .012, w / 2 - .012, s * (d / 2 - .012), s * (d / 2 - .015), .100, .140, T, .001, 0) + bx(s * (w / 2 - .012), s * (w / 2 - .015), -d / 2 + .012, d / 2 - .012, .100, .140, T, .001, 1)
    g += bx(-w / 2 + .012, w / 2 - .012, -.002, .002, .100, .135, T, .001, 0)
    def driver(L, m): return lathe(prof([('p', .004), ('l', .011, .006), ('l', .012, .035), ('l', .010, .03), ('l', .006, .008), ('l', .0032, .001), ('l', .003, L - .02)]), m, 10, rfn=lambda t_, z, r: r * (1 + .10 * cos(6 * t_) * (r > .009))).rot('Y', 90)
    g += driver(.12, 'carpet_runner').rot('Z', 4).mv(-.19, -.045, .118) + driver(.09, W).rot('Z', 176).mv(.18, -.072, .116) + driver(.07, IN).rot('Z', 8).mv(-.15, -.075, .115)
    wr = plate([[(-.09, -.007), (.07, -.009), (.085, -.022), (.108, -.020), (.092, -.005), (.092, .005), (.108, .020), (.085, .022), (.07, .009), (-.09, .007), (-.105, .017), (-.125, .010), (-.125, -.010), (-.105, -.017)], circ(.0075, 6, (-.113, 0))], .007, RU, .0015); g += wr.copy().rot('Z', -7).mv(.02, .045, .104) + wr.sc(.7, .7, .8).rot('Z', 12).mv(-.07, .068, .112)
    hm = tube([(-.12, 0, 0), (.12, 0, 0)], [.011, .009], W, 8, sec=[(cos(a) * .8, sin(a) * 1.2) for a in np.linspace(0, tau, 8, endpoint=False)]) + lathe(prof([('p', .012), ('l', .014, .003), ('l', .014, .014), ('l', .010, .01), ('l', .012, .03), ('l', .009, .015), ('l', .012, .03)]), K, 10).rot('X', 90).mv(.12, .045, 0); g += hm.rot('Z', 5).mv(.03, .020, .124)
    # lid thrown back
    pr = [(0, 0), (0, .020), (.030, .052), (.075, .066), (.135, .066), (.180, .052), (.210, .020), (.210, 0)]
    lid = shell(skin([[(x, y, z) for y, z in pr] for x in (-w / 2, w / 2)], T, closed=False, fix=False), .003)
    if lid.normals()[:len(pr) * 2, 2].mean() < 0: lid = shell(skin([[(x, y, z) for y, z in pr] for x in (w / 2, -w / 2)], T, closed=False, fix=False), .003)
    for s in (-1, 1): lid += plate(pr, .004, T, .001).rot('X', 90).rot('Z', 90).mv(s * w / 2 - .002, 0, 0)
    lid += tube([(-.09, .105, .066), (-.085, .105, .088), (-.05, .105, .096), (.05, .105, .096), (.085, .105, .088), (.09, .105, .066)], [.004, .005, .008, .008, .005, .004], K, 8, smooth=3)
    lid.sc(1, -1, 1); g += lid.rot('X', -112).mv(0, d / 2 + .002, h + .004)
    for s in (-1, 1): g += bx(s * .13 - .016, s * .13 + .016, -d / 2 - .006, -d / 2, h - .055, h - .010, B, .002) + bx(s * .13 - .011, s * .13 + .011, -d / 2 - .011, -d / 2 - .005, h - .045, h - .025, B, .002)
    P.col(-w / 2, w / 2, -d / 2, d / 2, 0, h)


@prop('bucket_mop', C, dirt=.55, wear=.6, wet=.25)
def bucket_mop(P):
    g = P.g; h = .29
    g += lathe([(0, .012), (.100, .012), (.106, 0), (.111, 0), (.112, .012), (.121, .09), (.124, .094), (.126, .10), (.138, .20), (.141, .204), (.142, .21), (.151, .284), (.157, .286), (.159, .293), (.155, .298), (.149, .292), (.112, .022), (0, .020)], T, 36, caps=(False, False), rfn=lambda t, z, r: r * (1 + .008 * cos(2 * t + .5) * z / h)); g += lathe([(.140, .175), (0, .1755)], 'concrete_damp', 30, caps=(False, False))
    for s in (-1, 1): g += bx(s * .148, s * .160, -.018, .018, .235, .285, T, .003) + rivet(.006).rot('Y', 90 * s).mv(s * .160, 0, .245)
    g += tube([(-.160, 0, .268), (-.175, -.04, .25), (-.15, -.115, .19), (-.06, -.162, .14), (.06, -.162, .14), (.15, -.115, .19), (.175, -.04, .25), (.160, 0, .268)], .0036, K, 6, smooth=4); g += lathe(prof([('p', .008), ('v', [(.012, .03), (.012, .05), (.008, .03)])]), W, 10).rot('Y', 90).mv(-.055, -.162, .14)
    # perforated wringer cone
    cn = lathe([(.135, .300), (.128, .290), (.085, .215), (.060, .205), (0, .203)][::-1], T, 24, caps=(False, False)); g += shell(cn if cn.normals()[:, 2].mean() > 0 else cn.flip(), .002).mv(0, .012, .006)
    for i in range(14): a = i * tau / 14; g += lathe([(.007, 0), (0, .0004)], IN, 8, caps=(False, False)).rot('X', -40).rot('Z', math.degrees(a) - 90 + 180).mv(.107 * cos(a), .012 + .107 * sin(a), .260)
    # mop standing in the wringer
    m = tube([(0, 0, .06), (.002, 0, .7), (0, 0, 1.28)], [.013, .0125, .012], W, 10, smooth=3) + ball(.0125, W, 10, at=(0, 0, 1.28)) + lathe(prof([('p', .020), ('l', .022, .01), ('l', .022, .05), ('l', .015, .02)]), K, 12, at=(0, 0, .055)) + tube([(-.055, 0, .055), (.055, 0, .055)], .009, K, 8)
    rn = random.Random(4)
    for i in range(40):
        a = rn.random() * tau; r = rn.uniform(.03, .075); L = rn.uniform(.03, .14); x0 = rn.uniform(-.05, .05)
        m += tube([(x0, 0, .062), (x0 + r * .6 * cos(a), r * .6 * sin(a), .070), (x0 * .8 + r * 1.2 * cos(a), r * 1.2 * sin(a), .035), (x0 * .6 + r * 1.25 * cos(a + .2), r * 1.25 * sin(a + .2), .02 - L * .3), (x0 * .5 + r * 1.0 * cos(a + .4), r * 1.0 * sin(a + .4), max(-.012, .01 - L))], [.0055, .0060, .0050, .0045], 'rope', 5, smooth=2)
    g += m.rot('Y', 9).rot('X', -7).mv(-.010, .014, .235); P.col(-.16, .16, -.16, .16, 0, .30)


@prop('pipe_valve', C, 'wall', dirt=.55, wear=.5, wet=.25)
def pipe_valve(P):
    g = P.g; y = -.17; r = .048
    for s in (-1, 1):
        g += tube([(s * .60, y, 0), (s * .115, y, 0)], r, RU, 18); g += flange(.092, .018, K, 8).rot('Y', -90 * s).mv(s * .150, y, 0) + flange(.092, .018, K, 8).rot('Y', 90 * s).mv(s * .150, y, 0); g += lathe([(r + .012, 0), (r + .013, .004), (r + .013, .05), (r + .010, .055)], RU, 18).rot('Y', 90).mv(s * .56 - .028, y, 0)
        x = s * .40; g += bx(x - .020, x + .020, -.10, 0, -.012, .012, K, .003) + bx(x - .035, x + .035, -.010, 0, -.075, .075, K, .003, 2) + many(rivet(.009), [(0, 0, 0)]).stand().mv(x, -.010, .055) + rivet(.009).stand().mv(x, -.010, -.055)
        g += tube([(x, y + (r + .006) * cos(a), (r + .006) * sin(a)) for a in np.linspace(0, tau, 20, endpoint=False)], 1, K, closed=True, up=(1, 0, 0), sec=[(.018, -.005), (.018, .005), (-.018, .005), (-.018, -.005)])
    g += lathe(prof([('p', .055), ('v', [(.070, .05), (.088, .075), (.070, .075), (.055, .05)])]), K, 24).rot('Y', 90).mv(-.125, y, 0)
    b = lathe(prof([('p', .062), ('l', .060, .045), ('l', .078, .004), ('l', .078, .016), ('l', .076, .003), ('l', .078, .003), ('l', .078, .014), ('l', .050, .004), ('o', .030, .035), ('l', .030, .016), ('l', .024, .003)]), K, 20) + lathe([(.012, 0), (.012, .235)], B, 12) + lathe([(.026, .143), (.027, .147), (.027, .166), (.024, .170)], B, 6)
    for i in range(6): a = tau * i / 6; b += lathe([(.010, 0), (.010, .048)], RU, 6, at=(.064 * cos(a), .064 * sin(a), .040))
    g += b.stand().mv(0, y - .035, 0)
    c = (0, y - .262, 0); P.sub('wheel', handwheel(.115, RU, 5).stand().mv(*c), c, 'turns about local Z (Godot) on the stem')
    P.mark('mk_drip', (0, y, -.09)); P.col(-.6, .6, y - .06, 0, -.09, .09); P.note = {'pipe_axis': 'pipe runs along X, 0.17 m off the wall, 1.2 m long, both ends open to continue'}


@prop('crate_wood', C, dirt=.5, wear=.7, jitter=.003)
def crate_wood(P):
    g = P.g; w, d, h = .72, .52, .50; rn = random.Random(6); A = 'timber_rot'; M_ = 'wood_floor'
    def nails(pts, ax):
        return sum([[rivet(.005, RU).stand().rot('Z', ax).mv(*p)] for p in pts], [])
    n = 4; ph = (h - .02) / n
    for s in (-1, 1):
        for i in range(n):
            z = .01 + i * ph; e = rn.uniform(-.006, .006); g += bx(-w / 2 + e, w / 2 + rn.uniform(-.006, .006), s * d / 2, s * (d / 2 - .018), z + rn.uniform(.001, .006), z + ph - rn.uniform(.002, .007), M_ if rn.random() < .7 else A, .003, 0).rot('Y', rn.uniform(-.4, .4))
            for sx in (-1, 1): g += nails([(sx * (w / 2 - .035), s * (d / 2 + .0185), z + ph * q) for q in (.3, .7)], 0 if s < 0 else 180)
            g += bx(s * w / 2, s * (w / 2 - .018), -d / 2 + .018, d / 2 - .018, z + rn.uniform(.001, .006), z + ph - rn.uniform(.002, .007), M_ if rn.random() < .7 else A, .003, 1)
        for sx in (-1, 1): g += bx(sx * w / 2, sx * (w / 2 - .07), s * d / 2, s * (d / 2 + .018), 0, h, M_, .004, 2)
        g += bx(s * (w / 2 - .001), s * (w / 2 + .020), -d / 2 + .02, d / 2 - .02, h * .60, h * .60 + .07, M_, .004, 1)
        g += tube([(s * (w / 2 + .022), -.09, h * .67), (s * (w / 2 + .045), -.085, h * .64), (s * (w / 2 + .050), 0, h * .54), (s * (w / 2 + .045), .085, h * .64), (s * (w / 2 + .022), .09, h * .67)], .009, 'rope', 7, smooth=4) + ball(.016, 'rope', 7, at=(s * (w / 2 + .024), -.09, h * .67)) + ball(.016, 'rope', 7, at=(s * (w / 2 + .024), .09, h * .67))
    for i in range(5):
        y0 = -d / 2 + i * d / 5; g += bx(-w / 2 + rn.uniform(-.004, .008), w / 2 + rn.uniform(-.008, .004), y0 + .003, y0 + d / 5 - .003, h - .004, h + .014, M_ if i != 2 else A, .003, 0).rot('Z', .6 * (i == 3)).rot('X', 1.6 * (i == 3))
    g += bx(-w / 2 + .02, w / 2 - .02, -d / 2 + .02, d / 2 - .02, .0, .03, A, .002)
    g += letters('BELLWETHER', .042).stand().mv(0, -d / 2 - .0012, .315) + letters('FOUNDRY', .042).stand().mv(0, -d / 2 - .0012, .195)
    P.col(-w / 2, w / 2, -d / 2, d / 2, 0, h + .01)


@prop('oil_can', C, dirt=.55, wear=.65, floor_dirt=0)
def oil_can(P):
    g = P.g; g += lathe(prof([('p', .052), ('b', .052, .003, .006), ('l', .052, .055), ('b', .052, .0025, .005), ('v', [(.040, .022), (.020, .018), (.013, .012)]), ('l', .015, .002), ('l', .015, .012), ('l', .010, .004)]), T, 32, rfn=lambda t, z, r: r * (1 - .05 * math.exp(-((t - 4.2) / .3) ** 2 - ((z - .035) / .014) ** 2)))
    g += tube([(0, 0, .130), (0, 0, .150), (.018, 0, .185), (.075, 0, .235), (.150, 0, .285)], [.0075, .0065, .0050, .0035, .0022], B, 10, smooth=5); g += lathe([(.011, 0), (.011, .010)], B, 6, at=(0, 0, .130))
    g += tube([(-.050, 0, .060), (-.080, 0, .070), (-.088, 0, .098), (-.070, 0, .122), (-.030, 0, .118)], .0042, T, 8, smooth=4, sec=[(cos(a) * .7, sin(a) * 1.7) for a in np.linspace(0, tau, 8, endpoint=False)]); g += tube([(-.012, 0, .122), (-.045, 0, .138), (-.078, 0, .142)], [.0045, .0055, .006], B, 8, smooth=3)
    g += plate(rr(.045, .025, .003, 2), .0006, 'paper_old').stand().mv(0, -.0528, .025) + letters('OIL', .011).stand().mv(0, -.0536, .032)
    g.rot('Z', -20)


@prop('lamp_cage', C, 'wall', dirt=.55, wear=.5)
def lamp_cage(P):
    g = P.g; o = lambda k: [(a * .085 * k, b * .125 * k) for a, b in circ(1, 32)]
    g += plate([(a * 1.12, b * 1.1) for a, b in o(1)], .012, K, .003).stand(); g += skin([[(a, -y, b) for a, b in o(k)] for k, y in ((1, .010), (1, .040), (.96, .046), (.90, .046))], K, caps=(True, False)); g += skin([[(a, -y, b) for a, b in o(k)] for k, y in ((.90, .044), (.89, .070), (.80, .092), (.60, .106), (.30, .112), (.001, .113))], 'glass_frosted', caps=(False, False))
    g += lathe([(.013, 0), (.014, .03), (.020, .045), (.027, .07), (.024, .09), (.012, .103), (0, .106)], 'bulb_warm', 14, caps=(False, False)).mv(0, -.030, -.055)
    for k, y in ((.93, .066), (.70, .108)): g += tube([(a, -y, b) for a, b in o(k)], .0036, K, 6, closed=True)
    for a in (0, 45, 90, 135):
        c, s = cos(radians(a)), sin(radians(a)); g += tube([(c * .085 * k, -y, s * .125 * k) for k, y in ((1.02, .036), (.97, .062), (.72, .108), (.35, .122), (0, .125), (-.35, .122), (-.72, .108), (-.97, .062), (-1.02, .036))], .0036, K, 6, smooth=2)
    for s in (-1, 1): g += rivet(.007).stand().mv(s * .088, -.011, 0)
    g += lathe([(.018, 0), (.018, .03), (.013, .032)], K, 6).mv(0, -.028, .118) + tube([(0, -.028, .14), (0, -.028, .40)], .010, RU, 10); g += bx(-.028, .028, -.004, 0, .30, .318, RU, .001) + tube([(-.020, -.004, .309), (-.013, -.030, .309), (0, -.040, .309), (.013, -.030, .309), (.020, -.004, .309)], .003, RU, 6, smooth=3)
    P.light((0, -.15, 0))


@prop('wheelchair_old', C, dirt=.5, wear=.65, jitter=.002)
def wheelchair_old(P):
    g = P.g; Rw = .30; yw = -.02; cane = 'rope'
    def rod(pts, r=.013, m=W, sm=4, sg=8): return tube(pts, r, m, sg, smooth=sm)
    for s in (-1, 1):
        x = s * .255; w = tube([(Rw * cos(a), Rw * sin(a), 0) for a in np.linspace(0, tau, 40, endpoint=False)], .013, W, 8, closed=True, sec=[(cos(a) * 1.1, sin(a) * .8) for a in np.linspace(0, tau, 8, endpoint=False)]) + torus(Rw + .015, .007, IN, 40, 6) + torus(Rw - .055, .006, K, 36, 6, (0, 0, .040))
        for k in range(20): a = tau * k / 20; w += tube([(.022 * cos(a + .25 * (-1) ** k), .022 * sin(a + .25 * (-1) ** k), .014 * (-1) ** k), (Rw * cos(a), Rw * sin(a), 0)], .0018, K, 4)
        for k in range(5): a = tau * k / 5 + .1; w += tube([((Rw - .01) * cos(a), (Rw - .01) * sin(a), .008), ((Rw - .055) * cos(a), (Rw - .055) * sin(a), .040)], .003, K, 5)
        w += lathe(prof([('p', .014), ('l', .024, .008), ('l', .024, .008), ('l', .014, .008), ('l', .014, .012), ('l', .024, .008), ('l', .020, .010), ('l', .010, .004)]), B, 14, at=(0, 0, -.030)); w.rot('Y', 90)
        if s < 0: w.sc(-1, 1, 1)
        g += w.mv(s * .315, yw, Rw + .022)
        # side frame: back post, arm, front post, scrolls
        g += rod([(x, .20, .14), (x, .215, .47), (x, .27, .80), (x, .36, 1.12), (x, .42, 1.16)], [.013, .015, .014, .012, .013]); g += rod([(x, -.235, .16), (x, -.24, .47), (x, -.225, .62), (x * 1.04, -.23, .70)], .013)
        g += tube([(x * 1.02, .262, .72), (x * 1.06, .10, .715), (x * 1.08, -.08, .71), (x * 1.08, -.22, .712), (x * 1.08, -.285, .690)], [.013, .017, .020, .021, .014], W, 8, smooth=4, sec=[(cos(a) * .6, sin(a) * 1.3) for a in np.linspace(0, tau, 8, endpoint=False)])
        g += rod([(x, .215, .46), (x, .0, .455), (x, -.24, .46)], .014, W, 2); g += rod([(x, .20, .18), (x, -.10, .17), (x, -.235, .18)], .011, W, 2); g += rod([(x, .10, .46), (x, .04, .56), (x, -.06, .60), (x, -.14, .70)], .008) + volute(.045, W, 1.3, .15, 6, 14, a0=90).rot('Y', 90).mv(x, .06, .60)
        g += tube([(s * .235, yw, Rw + .022), (s * .31, yw, Rw + .022)], .010, K, 8); g += bx(x - .010, x + .010, yw - .03, yw + .03, Rw - .02, .46, K, .003, 2)
        # rear caster
        c = torus(.052, .009, IN, 20, 6) + lathe([(.046, -.006), (.046, .006)], W, 16) + lathe([(.012, -.012), (.012, .012)], B, 8); g += c.rot('Y', 90).mv(s * .15, .40, .062)
        g += rod([(s * .150, .40, .064), (s * .150, .375, .12), (s * .160, .32, .17), (s * .20, .22, .19), (x, .20, .19)], .009, K); g += rod([(s * .20, -.235, .20), (s * .195, -.36, .15), (s * .19, -.43, .115)], .010)
    for y, z in ((.215, .46), (-.24, .46), (.20, .17), (-.235, .19)): g += rod([(-.255, y, z), (.255, y, z)], .012, W, 1)
    g += rod([(-.255, .36, 1.12), (0, .375, 1.145), (.255, .36, 1.12)], .013) + rod([(-.255, .225, .53), (.255, .225, .53)], .010, W, 1) + rod([(-.255, .42, 1.16), (-.15, .43, 1.165), (.15, .43, 1.165), (.255, .42, 1.16)], .011)
    g += bx(-.19, .19, -.52, -.40, .095, .112, W, .005, 0).rot('X', -14, (0, -.45, .1)) + rod([(-.19, -.43, .11), (.19, -.43, .11)], .009, K, 1)
    seat = grid(10, 10, lambda u, v: ((u - .5) * .48, -.225 + v * .43, .468 - .030 * sin(pi * u) * sin(pi * v)), cane); g += shell(seat, .006); back = grid(8, 12, lambda u, v: ((u - .5) * .49, np.interp(v, [0, .45, 1], [.222, .278, .352]) + .022 * sin(pi * u) * sin(pi * v), .54 + v * .56), cane); g += shell(back, .005) if back.normals()[:, 1].mean() < 0 else shell(back.flip(), .005)
    for i in range(1, 12):  # visible cane weave
        q = i / 12; g += tube([((q - .5) * .48, -.225 + v * .43, .4695 - .030 * sin(pi * q) * sin(pi * v)) for v in np.linspace(0, 1, 7)], .0024, 'wax', 3); g += tube([((u - .5) * .48, -.225 + q * .43, .470 - .030 * sin(pi * u) * sin(pi * q)) for u in np.linspace(0, 1, 7)], .0024, 'wax', 3)
    for i in range(1, 9): q = i / 9; g += tube([((q - .5) * .49, np.interp(v, [0, .45, 1], [.222, .278, .352]) + .022 * sin(pi * q) * sin(pi * v) - .002, .54 + v * .56) for v in np.linspace(0, 1, 8)], .0030, 'wax', 3)
    for i in range(1, 10): v = i / 10; g += tube([((q - .5) * .49, np.interp(v, [0, .45, 1], [.222, .278, .352]) + .022 * sin(pi * q) * sin(pi * v) - .002, .54 + v * .56) for q in np.linspace(0, 1, 6)], .0030, 'wax', 3)
    # a folded blanket slipped to one side
    bl = grid(16, 14, lambda u, v: (.255 - .42 * u, -.20 + v * .26 + .02 * sin(u * 5), .484 + .008 * sin(u * 9 + v * 5) + .005 * sin(v * 14 + u * 3)), 'velvet_black'); g += shell(bl, .012)
    P.col(-.34, .34, -.32, .30, 0, .72); P.col(-.28, .28, .22, .42, .4, 1.15)


if __name__ == '__main__': main(C)
