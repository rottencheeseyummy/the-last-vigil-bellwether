"""Footsteps: heel strike, roll, ball of the foot and scuff, each through the floor's own body."""
import numpy as np

from dsp import *
from phys import *
from registry import snd

F = "footsteps/"

# material: (modes f1, aspect, count, T60 low/high, contact ms, mode level, sole band, sole level, thump level, grit/s, grit band, scuff level, lowpass)
MAT = {
    "marble": (640, 1.6, 34, (.045, .012), .22, 0, (900, 7000), -4, -17, 60, (2500, 9000), -21, 13000),
    "stone": (380, 1.4, 34, (.04, .010), .45, 0, (500, 4200), -3, -14, 700, (1400, 7000), -13, 9000),
    "wood": (98, 2.6, 34, (.13, .016), .9, 0, (450, 3500), -9, -13, 40, (1500, 5000), -20, 7000),
    "tile": (860, 1.2, 30, (.055, .012), .18, 0, (1300, 9000), -5, -19, 120, (3000, 10000), -20, 15000),
    "carpet": (75, 1.5, 12, (.05, .010), 5.0, -9, (180, 1300), -2, -5, 0, (900, 3000), -10, 2600),
    "damp": (330, 1.4, 26, (.04, .010), .7, -3, (400, 3000), -3, -12, 350, (1200, 6000), -15, 9000),
}


def contact_hit(rng, mat, weight=1.0):
    f1, asp, cnt, t60, ms, ml, sb, sl, tl, *_ = MAT[mat]
    f = plate_modes(f1 * rng.uniform(.94, 1.07), asp, cnt, rng, .05)
    a = rng.uniform(.3, 1, f.size) * (f / f1) ** -.35
    b = unit(strike(f, a, damp(f, *t60), .35, rng, ms * rng.uniform(.8, 1.25), .3, .003, (1500, 9000)))
    n = N(.05)
    sole = unit(bp(rng.normal(size=n), *sb, 1) * edecay(n, .03, .0006))
    th = unit(thump(rng, rng.uniform(95, 120), rng.uniform(62, 80), .16, .07, 0, .5))
    return mixdown((b, 0, ml), (sole, 0, sl), (th, 0, tl)) * weight


def step(rng, mat, creaky=0.0, splash=0.0):
    f1, asp, cnt, t60, ms, ml, sb, sl, tl, gd, gb, scl, lpf = MAT[mat]
    toe = rng.uniform(.085, .125)
    parts = [(contact_hit(rng, mat), .004, 0), (contact_hit(rng, mat), .004 + toe, rng.uniform(-11, -7))]
    n = N(toe + .12)
    e = seg([(0, 0), (.01, .5), (toe, .8), (toe + .05, .35), (toe + .12, 0)], n)
    sc = unit(bp(rng.normal(size=n), sb[0] * .8, sb[1], 1) * e * lfo(n, rng, 40, .2, 1))
    parts.append((sc, .006, scl))
    if gd:
        parts.append((unit(grit(rng, n, gd * e, gb, .003)), .006, scl + 2))
    if creaky:
        c = creak(rng, .28, [(0, 40), (.15, 120), (.28, 50)], rng.uniform(260, 420), (.04, .012))
        parts.append((c, .03, -24 + creaky))
    if splash:
        m = N(.16)
        es = seg([(0, 0), (.004, 1), (.05, .5), (.16, 0)], m)
        sp = unit(bp(rng.normal(size=m), 700, 6500, 1) * es ** 2 * lfo(m, rng, 60, .1, 1))
        bb = unit(bubbles(rng, m, 260 * es, (500, 3200), .018))
        parts += [(sp, .004, -5), (.6 * sp, toe, -9), (bb, .012, -16)]
    return lp(mixdown(*parts), lpf, 1)


def _reg(mat, level, **kw):
    @snd(F + f"step_{mat}", f"Heel/roll/toe impacts on {mat}: contact pulse into short plate modes, sole noise, grit", 6, level=level, peak=-3)
    def f(rng, i):
        k = dict(kw)
        if mat == "wood" and i in (1, 4):
            k["creaky"] = 6.0 if i == 1 else 2.0
        return step(rng, mat, **k)
    return f


for _m, _l in (("marble", -27), ("stone", -27), ("wood", -26), ("tile", -27), ("carpet", -31)):
    _reg(_m, _l)
_reg("damp", -27, splash=1.0)


@snd(F + "ghost_step", "Soaked cloth dragged over stone (granular fibre slip + bubbles), dry joint click", 6, level=-26, peak=-4)
def ghost_step(rng, i):
    d = rng.uniform(.85, 1.25)
    n = N(d)
    e = seg([(0, 0), (.12, .35), (d * .45, 1), (d * .7, .5), (d, 0)], n, "cos") * lfo(n, rng, 8, .35, 1)
    drag = cloth(rng, d, e, .8, .8, 700)
    drag2 = unit(lp(rng.normal(size=n), 420, 2) * e * lfo(n, rng, 25, .2, 1))
    jt = d * rng.uniform(.55, .8)
    p = [(drag, 0, -2), (drag2, 0, -9), (joint(rng), jt, -5)]
    if i % 2:
        p.append((joint(rng), jt + rng.uniform(.04, .09), -11))
    p.append((unit(thump(rng, 62, 44, .3, .18, 0, .5)), d * .72, -13))
    return mixdown(*p)


def joint(rng, wet=.3):
    """Cavitation crack of a joint: one or two sharp pressure steps in a small fleshy cavity."""
    n = N(.09)
    x = np.zeros(n)
    x[N(.002)] = 1
    if rng.random() < .6:
        x[N(.002 + rng.uniform(.0015, .007))] = -rng.uniform(.4, .9)
    f = np.array([rng.uniform(330, 520), rng.uniform(900, 1300), rng.uniform(1900, 2600), rng.uniform(3600, 4800)])
    y = conv(x, modal(f, [.7, 1, .8, .45], [.028, .016, .009, .005], .08, rng))[:n]
    y = conv(y, contact(.12))[:n]
    return unit(y) + wet * .3 * unit(bubbles(rng, n, 70, (500, 1800), .012) + 1e-9 * x)


@snd(F + "ceiling_step", "Weight on joists overhead: low plate modes, lath rattle, falling dust, plaster low-pass", 4, level=-26, peak=-4)
def ceiling_step(rng, i):
    m = Mix(1.6, 1, False)
    for t, g in ((0, 0), (rng.uniform(.13, .2), -7)):
        m.add(unit(wood_hit(rng, rng.uniform(52, 64), 2.2, 30, (.3, .03), 4, .7, .04)), t + .01, g)
        m.add(unit(thump(rng, 74, 47, .4, .22)), t + .01, g - 3)
    m.add(creak(rng, .6, [(0, 18), (.3, 46), (.6, 16)], rng.uniform(170, 240)), .1, -15 if i % 2 else -10)
    n = N(1.1)
    x = lp(m.out(), 900, 2)
    d = unit(grit(rng, n, seg([(0, 0), (.08, 160), (1.1, 0)], n), (2200, 8000), .003))
    y = verb(x, "small", -9)
    return mixdown((unit(y), 0, 0), (d, .09, -27))


@snd(F + "land_soft", "Two-foot landing: body mass thump, cloth, knees", level=-24, peak=-3)
def land_soft(rng):
    return mixdown((unit(thump(rng, 105, 48, .4, .2, .2, .5)), 0, 0), (contact_hit(rng, "stone"), .002, -8), (contact_hit(rng, "stone"), .023, -10),
                   (cloth(rng, .45), .01, -12), (unit(thump(rng, 80, 50, .3, .15)), .06, -9))


@snd(F + "crouch_cloth", "Fibre-slip fabric rustle, leather creak", 2, level=-32, peak=-8)
def crouch_cloth(rng, i):
    return mixdown((cloth(rng, (.55, .7)[i]), 0, 0), (creak(rng, .22, [(0, 60), (.22, 130)], 620, (.02, .008)), .15, -20))
