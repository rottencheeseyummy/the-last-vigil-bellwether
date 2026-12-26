"""Doors, objects, electrics, communications, interface."""
import numpy as np

import voicebox as V
from dsp import *
from gen_ambience import wrapgen
from phys import *
from registry import snd

I = "interactions/"
EV = dict(level=-22, peak=-2)


def J(*p):
    return mixdown(*p)


def latch(rng, f=1300, heavy=0.0):
    """Spring latch: tongue snaps, strike plate answers, spring rings."""
    a = unit(metal_hit(rng, f, 14, 8, (.10 + .1 * heavy, .02), .14, .3, .2))
    b = unit(metal_hit(rng, f * .62, 12, 9, (.14 + .15 * heavy, .02), .25, .3, .15))
    c = unit(wood_hit(rng, 190 - 60 * heavy, ms=.8, noise=.2))
    s = unit(modal(f * np.array([2.1, 2.9, 4.2]), [1, .6, .3], [.25, .2, .1], .3, rng))
    return J((a, 0, -4), (b, .014 + .01 * heavy, 0), (c, .015 + .01 * heavy, -3), (s, .016, -26))


def handle(rng, f=900):
    n = N(.22)
    sq = creak(rng, .2, [(0, 90), (.2, 190)], f * .8, (.02, .008), jitter=.06)
    return J((sq, 0, -20), (unit(metal_hit(rng, f * 1.7, 10, 7, (.05, .012), .15, .2, .15)), .11, -8), (unit(bp(rng.normal(size=n), 700, 4000, 1) * hump(n)), 0, -26))


def slam(rng, f1, gap=.006, rattle=.3, t=(.3, .03), n_modes=40):
    """Leaf meets frame along its height: several contacts within milliseconds."""
    p = []
    for k in range(4):
        p.append((unit(wood_hit(rng, f1 * rng.uniform(.93, 1.08), 2.1, n_modes, t, 1.2, .7, .3)), k * gap * rng.uniform(.6, 1.6), -2.2 * k))
    p.append((unit(thump(rng, f1 * 1.1, f1 * .62, .45, .22, 0, .5)), .001, -3))
    if rattle:
        n = N(.35)
        q = stickslip(n, seg([(0, 55), (.35, 25)], n), edecay(n, .22), rng, .3)
        p.append((unit(conv(q, modal(rng.uniform(600, 3400, 8), 1, .03, .1, rng))), .02, -22 + 12 * rattle))
    return J(*p)


def air(rng, d, f=(120, 420), peak=.6):
    n = N(d)
    e = hump(n, peak)
    return unit(tvbp(rng.normal(size=n), f[0] + (f[1] - f[0]) * e, 220) * e)


# --------------------------------------------------------------------- doors
@snd(I + "door_wood_open", "Handle, spring latch, hinge stick-slip creak, air movement", **EV)
def door_wood_open(rng):
    c = creak(rng, 1.25, [(0, 34), (.35, 95), (.8, 58), (1.25, 16)], 265, amp=seg([(0, 0), (.1, 1), (.6, .6), (1.25, 0)], N(1.25)), jitter=.09)
    c2 = creak(rng, .7, [(0, 130), (.5, 230), (.7, 110)], 540, (.03, .012), jitter=.05, squeal=.1)
    x = J((handle(rng), 0, -4), (latch(rng), .17, -3), (c, .3, -7), (c2, .62, -15), (air(rng, 1.4), .25, -24))
    return verb(x, "small", -17)


@snd(I + "door_wood_close", "Air, short creak, leaf-to-frame slam in plate modes, latch, loose rattle", **EV)
def door_wood_close(rng):
    x = J((air(rng, .6, (150, 700), .85), 0, -17), (creak(rng, .5, [(0, 26), (.5, 85)], 280), .02, -17), (slam(rng, 92, rattle=.7), .52, 0), (latch(rng), .535, -4))
    return verb(x, "small", -15)


@snd(I + "door_heavy_open", "Oak double door: bolt lift, deep slow hinge groan, leaf mass moving", **EV)
def door_heavy_open(rng):
    g = creak(rng, 2.3, [(0, 13), (.6, 42), (1.3, 27), (2.3, 8)], 118, (.09, .02), amp=seg([(0, 0), (.15, 1), (1.4, .75), (2.3, 0)], N(2.3)), jitter=.13, bright=-.1)
    g2 = creak(rng, 1.3, [(0, 58), (.7, 120), (1.3, 40)], 330, (.05, .015), jitter=.08)
    x = J((latch(rng, 620, 1), 0, 0), (unit(thump(rng, 80, 50)), .03, -4), (g, .3, -4), (g2, .8, -14), (air(rng, 2.4, (60, 180)), .3, -15),
          (unit(wood_hit(rng, 68, ms=2.5)), 2.5, -13))
    return verb(x, "corridor", -14)


@snd(I + "door_heavy_close", "Heavy oak leaf: air compression, boom of frame and floor, iron latch, tail", **EV)
def door_heavy_close(rng):
    x = J((air(rng, .95, (60, 320), .88), 0, -12), (creak(rng, .7, [(0, 16), (.7, 38)], 130, (.08, .02)), .1, -17), (slam(rng, 58, .011, .6, (.42, .035)), .9, 0),
          (latch(rng, 560, 1), .925, -5), (unit(thump(rng, 62, 34, .7, .5, 0, .4)), .9, -2))
    return verb(x, "corridor", -11)


def iron_body(rng, f1, d=1.6, t=(1.5, .12), ms=.5):
    r = np.array([1, 1.51, 2.09, 2.76, 3.42, 4.31, 5.4, 6.2, 7.7, 8.93, 10.6, 12.4, 15.1, 18.2])
    f = f1 * r * (1 + rng.normal(size=r.size) * .015)
    return unit(strike(f, rng.uniform(.4, 1, r.size) * r ** -.3, damp(f, *t), d, rng, ms, .15, .003))


@snd(I + "door_iron_open", "Iron gate: bolt drawn, rusted hinge shriek (stick-slip into bar modes)", **EV)
def door_iron_open(rng):
    f = 214 * np.array([1, 1.51, 2.09, 2.76, 3.42, 4.31, 5.4, 6.2, 7.7, 8.93, 10.6])
    n = N(1.9)
    s = stickslip(n, seg([(0, 40), (.4, 190), (.9, 130), (1.4, 260), (1.9, 60)], n, "exp") * lfo(n, rng, 6, .88, 1.12), seg([(0, 0), (.1, 1), (1.2, .7), (1.9, 0)], n) * lfo(n, rng, 9, .3, 1), rng, .05, .12)
    sh = unit(conv(s, modal(f, np.arange(1, 12) ** -.2, damp(f, .35, .04), .6, rng)))
    bolt = scrape(rng, .28, None, [900, 1700, 2900, 4100], .04, 900)
    x = J((unit(bolt), 0, -9), (iron_body(rng, 260, 1), .29, -2), (sh, .5, -5), (unit(thump(rng, 70, 45)), .3, -7), (iron_body(rng, 214, 1.8), 2.35, -13))
    return verb(x, "crypt", -13)


@snd(I + "door_iron_close", "Iron gate slam: bar modes, frame thud, bolt, long ring", **EV)
def door_iron_close(rng):
    x = J((creak(rng, .5, [(0, 60), (.5, 170)], 420, (.12, .03), jitter=.05), 0, -14), (iron_body(rng, 196, 2.4, (2.2, .15), .35), .48, 0), (iron_body(rng, 331, 1.6), .487, -5),
          (iron_body(rng, 205, 1.6), .56, -8), (unit(thump(rng, 78, 42, .5, .3)), .48, -1), (unit(metal_hit(rng, 700, 14, 9, (.2, .03), .2, .4, .2)), .78, -5))
    return verb(x, "crypt", -12)


def stone_drag(rng, d, env, f=(74, 118, 163, 241, 377, 590), dens=700, dark=1500):
    n = N(d)
    a = scrape(rng, d, env, np.array(f, float), .07, dens, dark=dark)
    ch = lfo(n, rng, 16, 0, 1) ** 2  # chatter: the slab jumps
    low = unit(lp(rng.normal(size=n), 95, 2) * env * (.4 + ch))
    hi = unit(grit(rng, n, 900 * env * (.3 + ch), (1400, 7000), .004))
    return unit(unit(a) * (.5 + ch) + .7 * low + .3 * hi)


@snd(I + "door_stone_slide", "Slate slab: asperity-impact friction, chatter, sub weight, grit, seat thud", **EV)
def door_stone_slide(rng):
    d = 4.2
    n = N(d)
    e = seg([(0, 0), (.08, 1), (.35, .45), (1, .8), (2.8, .9), (3.9, .5), (4.2, 0)], n) * lfo(n, rng, 2.5, .55, 1)
    x = J((unit(thump(rng, 58, 36, .5, .3, .2)), 0, -3), (stone_drag(rng, d, e), .06, -3), (unit(thump(rng, 66, 30, .8, .5, .2, .5)), 4.12, 0),
          (unit(grit(rng, N(1.2), seg([(0, 300), (1.2, 0)], N(1.2)), (1500, 7000), .004)), 4.15, -18))
    return verb(x, "crypt", -11)


@snd(I + "door_locked", "Handle turned twice against a dead lock, leaf knocks in the frame", **EV)
def door_locked(rng):
    p = []
    for t, g in ((0, -2), (.26, 0), (.39, -5)):
        p += [(handle(rng, 820), t, g - 6), (unit(metal_hit(rng, 1050, 14, 8, (.08, .015), .2, .3, .2)), t + .12, g - 3), (unit(wood_hit(rng, 104, ms=1.1)), t + .126, g - 1)]
    return verb(J(*p), "small", -16)


@snd(I + "door_unlock", "Key bitting on levers, bolt throw", **EV)
def door_unlock(rng):
    p = [(unit(scrape(rng, .16, None, [2100, 3300, 5200], .015, 700, dark=6000)), 0, -17)]
    for k, t in enumerate((.2, .27, .33, .42)):
        p.append((unit(metal_hit(rng, rng.uniform(1700, 2900), 9, 6, (.05, .012), .12, .2, .15)), t, -13 + k))
    p += [(unit(metal_hit(rng, 760, 16, 10, (.13, .02), .2, .4, .2)), .56, 0), (unit(wood_hit(rng, 150)), .562, -3), (unit(metal_hit(rng, 1300, 10, 7, (.07, .015), .15, .3, .1)), .61, -8)]
    return verb(J(*p), "small", -18)


# ------------------------------------------------------------------- objects
@snd(I + "key_pickup", "Three keys and a ring: clustered high modes struck at random intervals", **{**EV, "level": -25})
def key_pickup(rng):
    p = [(cloth(rng, .25), 0, -22)]
    keys = rng.uniform(2300, 4300, 3)
    t = .03
    for k in range(9):
        p.append((unit(metal_hit(rng, keys[k % 3] * rng.uniform(.985, 1.015), 9, 4.5, (.28, .05), .06, .5, .05, -.5)), t, -2 - k * 1.3 + rng.uniform(-3, 2)))
        t += rng.exponential(.045) + .012
    return J(*p)


def paper(rng, d, env=None, crisp=1.0, dens=420):
    """Sheet flexing: crackle from buckling cells plus broadband slide."""
    n = N(d)
    e = hump(n, .4, .7) if env is None else env
    ck = grit(rng, n, dens * e ** 1.5, (900, 8500), .0022, 1.2)
    sl = eq(rng.normal(size=n), [(200, -28), (900, -9), (2500, 0), (6000, -3), (12000, -12)]) * e * lfo(n, rng, 22, .3, 1)
    fl = lp(rng.normal(size=n), 300, 1) * e * lfo(n, rng, 15, 0, 1) ** 2
    return unit(hp(crisp * unit(ck) + .30 * unit(sl) + .12 * unit(fl), 220, 2))


@snd(I + "paper_pickup", "Sheet lifted: buckling crackle and slide", level=-27, peak=-5)
def paper_pickup(rng):
    return J((paper(rng, .55), 0, 0), (paper(rng, .2, dens=250), .42, -7))


@snd(I + "paper_turn", "Page turn: slide, flap of air, landing", 3, level=-28, peak=-5)
def paper_turn(rng, i):
    d = (.55, .7, .48)[i]
    return J((paper(rng, d, seg([(0, 0), (.1, .7), (d * .6, .4), (d * .85, 1), (d, 0)], N(d)), .7), 0, 0), (air(rng, .3, (250, 900), .7), d * .55, -10), (unit(lp(rng.normal(size=N(.05)), 900) * edecay(N(.05), .04)), d * .93, -8))


@snd(I + "book_open", "Board cover creak, spine, leaves settling", level=-26, peak=-4)
def book_open(rng):
    return J((creak(rng, .35, [(0, 70), (.35, 150)], 480, (.025, .01)), 0, -12), (paper(rng, .5, crisp=.6), .22, -6), (unit(wood_hit(rng, 175, ms=2.2, noise=.1)), .5, -4), (paper(rng, .3, crisp=.4), .5, -13))


@snd(I + "book_close", "Leaves compress, air is pushed out, boards clap", level=-24, peak=-3)
def book_close(rng):
    return J((paper(rng, .3, crisp=.4), 0, -12), (air(rng, .14, (300, 1200), .8), .18, -12), (unit(wood_hit(rng, 145, 1.3, 30, (.09, .015), 1.6)), .3, 0), (unit(thump(rng, 120, 70, .2, .1)), .3, -4))


@snd(I + "item_pickup", "Cloth handling and a small object leaving a wooden top", level=-26, peak=-5)
def item_pickup(rng):
    return J((unit(wood_hit(rng, 320, ms=.7, noise=.2)), .02, -5), (unit(scrape(rng, .12, None, [420, 780, 1400], .02, 500)), .02, -15), (cloth(rng, .42), .05, -4), (unit(metal_hit(rng, 1900, 7, 4, (.06, .02), .2, .2, .05)), .09, -20))


@snd(I + "drawer_open", "Wood-on-wood runner friction, contents shifting, stop", level=-24, peak=-3)
def drawer_open(rng):
    n = N(.75)
    e = seg([(0, 0), (.07, 1), (.5, .8), (.75, .3)], n) * lfo(n, rng, 10, .5, 1)
    return verb(J((unit(metal_hit(rng, 1400, 9, 6, (.05, .01), .2, .2, .1)), 0, -13), (unit(scrape(rng, .75, e, [160, 290, 470, 760, 1220], .035, 800, dark=2400)), .05, -4),
                  (creak(rng, .4, [(0, 90), (.4, 60)], 310), .2, -16), (unit(wood_hit(rng, 128)), .8, -1), (paper(rng, .3), .8, -15), (unit(metal_hit(rng, 2600, 6, 4, (.05, .02), .1, .2, .05)), .86, -19)), "small", -18)


@snd(I + "lever", "Iron lever: pivot groan, travel, detent clank", level=-22, peak=-2)
def lever(rng):
    return verb(J((creak(rng, .5, [(0, 28), (.5, 90)], 240, (.1, .03), jitter=.08), 0, -9), (iron_body(rng, 340, .9, (.5, .06)), .5, 0), (unit(thump(rng, 90, 55, .3, .14)), .5, -4), (iron_body(rng, 520, .6, (.3, .04)), .57, -10)), "small", -14)


@snd(I + "fuse_on", "Knife switch: spring, copper contact, arc spit, relay and hum onset", level=-22, peak=-2)
def fuse_on(rng):
    n = N(1.3)
    t = T(n)
    hum = sum(a * np.sin(2 * np.pi * 60 * h * t) for h, a in ((2, 1), (4, .6), (6, .35), (10, .2))) * seg([(0, 0), (.02, 1), (.4, .5), (1.3, 0)], n)
    arc = unit(bp(rng.normal(size=N(.09)), 1500, 12000) * (rng.random(N(.09)) < .12) * edecay(N(.09), .08))
    return verb(J((unit(metal_hit(rng, 800, 14, 9, (.12, .02), .2, .4, .25)), 0, -3), (arc, .012, -9), (unit(wood_hit(rng, 210, ms=.8)), .004, -4), (unit(metal_hit(rng, 1500, 10, 6, (.06, .02), .15, .3, .2)), .1, -7), (unit(hum), .02, -17)), "small", -16)


@snd(I + "valve_turn", "Seized valve wheel: thread stick-slip, squeal, water starting in the pipe", level=-23, peak=-3)
def valve_turn(rng):
    p = []
    for k, t in enumerate((0, .75, 1.45)):
        p.append((creak(rng, .6, [(0, 35), (.25, 150 + 40 * k), (.6, 60)], 520, (.09, .02), jitter=.05, squeal=.25), t, -3 - k))
        p.append((unit(metal_hit(rng, 620, 12, 8, (.15, .03), .4, .3, .1)), t + .6, -13))
    n = N(1.6)
    w = shaped_noise(n, rng, [(100, -10), (500, 0), (2000, -5), (8000, -22)]) * seg([(0, 0), (1, .8), (1.6, 0)], n) + rms1(bubbles(rng, n, 120, (250, 900), .03)) * .6 * seg([(0, 0), (1, 1), (1.6, 0)], n)
    p.append((unit(w), 1.1, -15))
    return verb(J(*p), "small", -15)


@snd(I + "crank_gears", "Hand crank: pawl on ratchet, meshing teeth, frame resonance", level=-23, peak=-3)
def crank_gears(rng):
    m = Mix(3.0, 1, False)
    t = .05
    k = 0
    while t < 2.6:
        sp = 10 + 4 * np.sin(2 * np.pi * t / 1.05)  # arm pushes and pulls
        m.add(unit(metal_hit(rng, 1150 * (1.04 if k % 2 else 1), 12, 8, (.09, .015), .15, .22, .15)), t, rng.uniform(-6, -2))
        m.add(iron_body(rng, 290, .3, (.15, .03)), t + .008, rng.uniform(-14, -10))
        t += 1 / sp * rng.uniform(.95, 1.05)
        k += 1
    m.add(creak(rng, 2.5, [(0, 22), (1.2, 48), (2.5, 18)], 190, (.06, .02)), .05, -15)
    return verb(m.out(), "small", -15)


@snd(I + "match_strike", "Head friction (dense grit), ignition flare with roar, settling flame", level=-25, peak=-3)
def match_strike(rng):
    n = N(.22)
    e = seg([(0, 0), (.02, .8), (.2, 1), (.22, .2)], n)
    s = unit(unit(grit(rng, n, 5200 * e, (2200, 11000), .0015)) + .5 * unit(hp(rng.normal(size=n), 2500) * e))
    m = N(1.5)
    ef = seg([(0, 0), (.03, 1), (.14, .65), (.5, .22), (1.5, 0)], m)
    fl = tvbp(rng.normal(size=m), 500 + 3800 * ef, 3000) * ef * lfo(m, rng, 22, .5, 1)
    lo = lp(rng.normal(size=m), 190) * ef * lfo(m, rng, 14, .2, 1)
    return J((s, 0, -5), (unit(fl), .2, 0), (unit(lo), .2, -5), (unit(crackle(rng, m, 60 * ef, .02)), .22, -9))


@snd(I + "candle_light", "Wick catching: soft puff, flutter, two wax spits", level=-30, peak=-8)
def candle_light(rng):
    n = N(1.0)
    e = seg([(0, 0), (.06, 1), (.3, .4), (1, 0)], n)
    return J((unit(lp(rng.normal(size=n), 420) * e * lfo(n, rng, 13, .2, 1)), 0, 0), (unit(bp(rng.normal(size=n), 1500, 6000) * e ** 2), 0, -13), (unit(crackle(rng, n, 9, .1)), .05, -10))


@snd(I + "candle_out", "Breath of air, flame collapse, wick sizzle", level=-29, peak=-7)
def candle_out(rng):
    n = N(.35)
    e = hump(n, .3)
    s = N(.8)
    sz = unit(grit(rng, s, seg([(0, 700), (.8, 0)], s), (3000, 11000), .001)) * seg([(0, 1), (.8, 0)], s)
    return J((unit(tvbp(rng.normal(size=n), 380 + 700 * e, 600) * e), 0, 0), (unit(lp(rng.normal(size=N(.1)), 250) * edecay(N(.1), .07, .005)), .16, -4), (sz, .2, -19))


@snd(I + "flashlight_click", "Slide switch: two spring contacts in a tin tube", level=-27, peak=-5)
def flashlight_click(rng):
    return J((unit(metal_hit(rng, 2400, 9, 5, (.02, .006), .1, .1, .3)), 0, -5), (unit(metal_hit(rng, 1500, 12, 7, (.035, .008), .15, .12, .25)), .028, 0), (unit(wood_hit(rng, 420, t=(.02, .006), ms=.5)), .028, -6), (unit(modal([890, 1610, 2380], [1, .5, .3], .05, .1, rng)), .028, -17))


# ------------------------------------------------------------ communications
@snd(I + "phone_ring", "Two brass gongs struck by a 20 Hz clapper, resonating the housing; 2 s on, 4 s off", loop=True, turn=False, level=-24, peak=-3)
def phone_ring(rng):
    m = Mix(6, 1)
    g = []
    for f in (1180, 1487):
        r = np.array([1, 2.02, 2.76, 4.1, 5.38, 6.9, 8.3])
        g.append(lambda f=f, r=r: strike(f * r, [1, .5, .8, .55, .4, .25, .15], [.9, .6, .5, .3, .2, .12, .08], 1.4, rng, .16, .08, .002))
    t = 0.0
    k = 0
    while t < 2.0:
        m.add(g[k % 2](), t + .05, rng.uniform(-1.5, 0) - (3 if t < .1 else 0))
        m.add(unit(metal_hit(rng, 700, 8, 6, (.02, .01), .3, .06, .3)), t + .05, -10)
        t += .025 * rng.normal(1, .03)
        k += 1
    x = m.out()
    box = modal([310, 520, 840, 1260], [1, .8, .7, .5], [.03, .03, .02, .02], .1, rng)
    return verb(unit(x) + .25 * unit(conv(x, box, True)), "small", -17, 0, True)


@snd(I + "phone_pickup", "Bakelite handset lifted, hook switch springs, line opens", level=-25, peak=-4)
def phone_pickup(rng):
    n = N(.7)
    ln = bp(rng.normal(size=n), 350, 3200) * seg([(0, 0), (.005, 1), (.7, .5)], n)
    return J((unit(wood_hit(rng, 390, 1.3, 26, (.05, .01), .6)), 0, 0), (unit(wood_hit(rng, 510, 1.5, 20, (.04, .01), .5)), .05, -6), (unit(metal_hit(rng, 1700, 9, 6, (.12, .02), .15, .3, .15)), .12, -8), (unit(ln), .14, -25))


@snd(I + "phone_hangup", "Handset into cradle, bell shell sympathetic ring", level=-24, peak=-3)
def phone_hangup(rng):
    r = np.array([1, 2.02, 2.76, 4.1])
    return J((unit(wood_hit(rng, 330, 1.3, 28, (.06, .01), .6)), 0, 0), (unit(wood_hit(rng, 440, 1.5, 22, (.05, .01), .6)), .045, -3), (unit(metal_hit(rng, 1300, 9, 6, (.05, .01), .2, .2, .1)), .03, -8),
             (unit(modal(1180 * r, [1, .5, .5, .3], [.9, .5, .4, .2], 1, rng)), .046, -21), (unit(modal(1487 * r, [1, .5, .5, .3], [.8, .5, .4, .2], 1, rng)), .001, -23))


def crackly(rng, n, dens, band=(600, 3200)):
    """Bad contact: clustered impulses, band-limited."""
    c = lfo(n, rng, 1.3, 0, 1) ** 3
    return bp((rng.random(n) < dens * (.05 + c) / SR) * rng.lognormal(0, 1, n) * rng.choice([-1, 1], n), *band, 2, True)


@snd(I + "phone_static", "Subscriber line: 300-3400 Hz noise, contact crackle, induction hum, crosstalk swells", loop=True, level=-28, peak=-5)
def phone_static(rng):
    n = N(18)
    t = T(n)
    x = shaped_noise(n, rng, [(250, -40), (320, -6), (700, 0), (2200, -3), (3300, -8), (3800, -50)]) * lfo(n, rng, .7, .55, 1)
    x += .8 * unit(crackly(rng, n, 260)) * 5
    x += .18 * sum(np.sin(2 * np.pi * 60 * h * t + h) / h ** .5 for h in (3, 5, 7, 9, 11))
    w = tvbp(rng.normal(size=n), 900 + 500 * lfo(n, rng, .5), 25, circ=True)
    return sat(rms1(x) * .25 + .06 * rms1(w * lfo(n, rng, .3, 0, 1) ** 3), 1.4)


@snd(I + "intercom_on", "Push-to-talk click, amplifier thump, short feedback whine", level=-24, peak=-4)
def intercom_on(rng):
    n = N(.9)
    t = T(n)
    fb = np.sin(2 * np.pi * np.cumsum(1870 + 60 * np.exp(-t * 5)) / SR) * seg([(0, 0), (.12, 1), (.3, .2), (.9, 0)], n)
    nz = bp(rng.normal(size=n), 500, 3400) * seg([(0, 0), (.01, 1), (.9, .3)], n)
    x = J((unit(metal_hit(rng, 1500, 9, 6, (.03, .01), .2, .1, .2)), 0, -2), (unit(modal([95, 180, 410], [1, .6, .4], [.12, .08, .05], .3, rng)), .03, -4), (unit(nz), .03, -13), (fb, .06, -19))
    return peak_eq(bp(sat(x, 2), 280, 4500, 1), 1100, 1.5, 5)


@snd(I + "intercom_noise", "Open intercom: small-speaker resonance, rectifier hum, hiss, dropouts", loop=True, level=-28, peak=-5)
def intercom_noise(rng):
    n = N(16)
    t = T(n)
    b = np.clip(np.sin(2 * np.pi * 120 * t), .3, 1) - .3
    x = rms1(b) * .5 + rms1(bp(rng.normal(size=n), 500, 4200, 2, True)) * lfo(n, rng, 3, .5, 1) + unit(crackly(rng, n, 90, (500, 4000))) * 3
    x = peak_eq(x, 1150, 2, 8, True)
    return bp(sat(x * .5, 1.5), 260, 4600, 1, True)


@snd(I + "radio_static", "AM receiver between stations: noise bursts, drifting heterodynes, sferics", loop=True, level=-26, peak=-4)
def radio_static(rng):
    n = N(30)
    x = shaped_noise(n, rng, [(80, -14), (300, 0), (1800, 0), (4200, -9), (5500, -40)]) * lfo(n, rng, 6, .45, 1) * lfo(n, rng, .4, .5, 1)
    sf = conv((rng.random(n) < 5 / SR) * rng.lognormal(0, .8, n), rng.normal(size=N(.03)) * edecay(N(.03), .025), True)
    het = np.zeros(n)
    for _ in range(2):
        f = 500 + 1900 * lfo(n, rng, .22, 0, 1)
        ph = np.cumsum(f)
        ph *= np.round(ph[-1] / SR) * SR / ph[-1]
        het += np.sin(2 * np.pi * ph / SR) * lfo(n, rng, .5, 0, 1) ** 4
    return bp(sat(.4 * x + .9 * unit(sf) + .12 * het, 1.3), 180, 4800, 1, True)


@snd(I + "tape_play", "Piano-key cassette switch, solenoid, motor run-up, hiss opening", level=-24, peak=-3)
def tape_play(rng):
    n = N(1.2)
    t = T(n)
    f = 95 * (1 - np.exp(-t / .12))
    mo = (np.sin(2 * np.pi * np.cumsum(f) / SR) + .5 * np.sin(2 * np.pi * np.cumsum(f * 3.02) / SR) + .2 * rng.normal(size=n)) * seg([(0, 0), (.1, 1), (1.2, .0)], n)
    hs = eq(rng.normal(size=n), [(200, -20), (1500, -6), (5000, 0), (12000, -8)]) * seg([(0, 0), (.15, 0), (.3, 1), (1.2, 0)], n)
    return J((unit(wood_hit(rng, 260, 1.4, 26, (.05, .01), .8, .4, .3)), 0, 0), (unit(metal_hit(rng, 1250, 12, 7, (.05, .01), .2, .2, .2)), .012, -3), (unit(wood_hit(rng, 340, 1.4, 20, (.04, .01), .6)), .07, -5), (unit(mo), .06, -19), (unit(hs), .06, -22))


@snd(I + "tape_hiss", "Cassette: ferric hiss, capstan rumble, slow head-contact variation", loop=True, level=-32, peak=-8)
def tape_hiss(rng):
    n = N(20)
    x = shaped_noise(n, rng, [(80, -22), (300, -20), (1500, -8), (4500, 0), (9000, -3), (13000, -16), (16000, -40)]) * lfo(n, rng, 4, .85, 1)
    r = shaped_noise(n, rng, [(30, 0), (90, -4), (200, -22)]) * .35
    t = T(n)
    return x + r + .06 * np.sin(2 * np.pi * 60 * t) + .04 * np.sin(2 * np.pi * 180 * t)


# ------------------------------------------------------------------ electrics
def ballast(n, rng, circ=True):
    t = T(n)
    s = np.sin(2 * np.pi * 120 * t)
    b = np.sign(s) * np.abs(s) ** 6
    nz = rng.normal(size=n) * np.clip(np.abs(s) - .85, 0, 1) * 6
    x = b + .3 * nz
    return rms1(conv(x, modal([720, 1480, 2380, 3500, 5200], [.6, 1, .8, .5, .3], [.012, .01, .008, .006, .004], .05, rng), circ)[:n]) + .5 * s


@snd(I + "light_buzz", "Failing fluorescent ballast: 120 Hz clipped flux into a loose tin tray", loop=True, level=-28, peak=-6)
def light_buzz(rng):
    n = N(15)
    return ballast(n, rng) * lfo(n, rng, 5, .7, 1) * lfo(n, rng, .5, .6, 1)


@snd(I + "light_flicker", "Tube re-striking: starter ticks, glass ping, broken ballast bursts", level=-26, peak=-4)
def light_flicker(rng):
    m = Mix(1.7, 1, False)
    b = ballast(N(1.7), rng, False)
    g = np.zeros(N(1.7))
    for t, d in ((.02, .05), (.13, .03), (.31, .12), (.52, .04), (.61, .03), (.9, .25), (1.22, .08), (1.36, .3)):
        g[N(t):N(t + d)] = rng.uniform(.5, 1)
        m.add(unit(metal_hit(rng, 3100, 8, 4, (.03, .01), .06, .1, .2)), t, rng.uniform(-9, -3))
        m.add(unit(modal([2650, 4380, 6900], [1, .6, .3], [.1, .06, .03], .15, rng)), t, -18)
    m.add(b / 4 * smooth(g, .002), 0, -3)
    return m.out()


@snd(I + "light_break", "Bulb implosion: pressure pop, glass shards bouncing, filament zing", level=-21, peak=-2)
def light_break(rng):
    n = N(.05)
    pop = unit(rng.normal(size=n) * edecay(n, .025, .0002) + 2 * np.sin(2 * np.pi * 210 * T(n)) * edecay(n, .03))
    p = [(pop, 0, 0), (unit(modal([1720, 3390, 5100], [1, .6, .3], [.5, .3, .1], .6, rng)), 0, -20)]
    t = .004
    for k in range(110):
        f = np.exp(rng.uniform(np.log(2400), np.log(9500)))
        s = modal(f * np.array([1, 1.63, 2.4, 3.1]), [1, .7, .5, .3], np.array([.09, .06, .04, .02]) * rng.uniform(.5, 1.6), .2, rng)
        if t < .1:
            tt, g = t, rng.uniform(-10, -3)
        else:
            tt, g = t, rng.uniform(-22, -9) - 6 * t
        p.append((unit(s), tt, g))
        t += rng.exponential(.002 if k < 50 else .022)
    return verb(J(*p), "small", -16)


@snd(I + "power_down", "Mains lost: contactor clack, transformer pitch sagging, lamps ticking as they cool", level=-22, peak=-3)
def power_down(rng):
    n = N(3.2)
    t = T(n)
    f = 60 * np.exp(-np.clip(t - .05, 0, 9) / 1.15)
    ph = 2 * np.pi * np.cumsum(f) / SR
    e = seg([(0, 1), (.05, 1), (1.2, .45), (3.2, 0)], n)
    h = sum(a * np.sin(ph * k + k) for k, a in ((1, .4), (2, 1), (4, .6), (6, .5), (8, .25), (10, .22), (14, .12), (20, .07))) * e
    nz = tvbp(rng.normal(size=n), 60 + f * 14, 300) * e
    x = J((unit(h), 0, -5), (unit(nz), 0, -17), (iron_body(rng, 230, .9, (.4, .04)), .05, 0), (unit(thump(rng, 85, 40, .5, .3)), .05, -1), (iron_body(rng, 310, .6, (.3, .04)), .19, -7))
    return verb(J((x, 0, 0), *[(unit(metal_hit(rng, rng.uniform(2200, 3800), 6, 4, (.04, .01), .08, .1, .1)), tt, -26) for tt in (1.4, 1.95, 2.1, 2.9)]), "hall", -16)


@snd(I + "power_up", "Contactor, inrush, transformer rising to 60 Hz hum, relays down the corridor", level=-22, peak=-3)
def power_up(rng):
    n = N(3.0)
    t = T(n)
    f = 60 * (1 - np.exp(-t / .28))
    ph = 2 * np.pi * np.cumsum(f) / SR
    e = seg([(0, 0), (.05, .8), (.45, 1), (1.4, .5), (3, 0)], n)
    h = sum(a * np.sin(ph * k + k) for k, a in ((1, .4), (2, 1), (4, .6), (6, .4), (8, .3), (10, .2), (14, .12), (20, .07))) * e
    p = [(iron_body(rng, 210, 1, (.45, .04)), 0, 0), (unit(thump(rng, 92, 46, .5, .28)), 0, -1), (unit(h), .02, -6)]
    for k, tt in enumerate((.7, 1.15, 1.55, 1.9)):
        p.append((lp(iron_body(rng, 380, .5, (.2, .03)), 5000 / (k + 1), 1), tt, -11 - 4 * k))
    return verb(J(*p), "hall", -15)


# ------------------------------------------------------------ furniture, misc
@snd(I + "chair_scrape", "Wooden legs on a hard floor: stick-slip near 90 Hz in the seat frame", level=-22, peak=-3)
def chair_scrape(rng):
    d = .95
    n = N(d)
    a = seg([(0, 0), (.05, 1), (.4, .5), (.7, 1), (d, 0)], n)
    x = creak(rng, d, [(0, 70), (.3, 135), (.6, 95), (d, 50)], 225, (.05, .015), a, .07, .15)
    y = creak(rng, d, [(0, 74), (.3, 141), (.6, 90), (d, 58)], 310, (.05, .015), a, .07, .2)
    return verb(J((x, 0, 0), (y, .01, -4), (unit(scrape(rng, d, a, [700, 1300, 2100], .015, 900)), 0, -15), (unit(wood_hit(rng, 170)), d, -7)), "small", -15)


@snd(I + "object_fall", "Object dropped: first impact, shrinking bounces, roll and rest", level=-22, peak=-2)
def object_fall(rng):
    p = []
    t, v, g = .02, .34, 0
    for k in range(7):
        p += [(unit(wood_hit(rng, 190 * rng.uniform(.92, 1.1), 1.4, 30, (.12, .02), .7)), t, g), (unit(metal_hit(rng, 950 * rng.uniform(.97, 1.03), 12, 7, (.3, .04), .2, .5, .1)), t, g - 8)]
        t += v
        v *= .58
        g -= 4.5
    n = N(.9)
    r = stickslip(n, seg([(0, 24), (.9, 9)], n), seg([(0, .8), (.9, 0)], n), rng, .15)
    p.append((unit(conv(r, modal([220, 410, 730, 1210], 1, .05, .1, rng))), t, -20))
    p.append((unit(thump(rng, 110, 60, .25, .13)), .02, -3))
    return verb(J(*p), "small", -14)


@snd(I + "glass_tap", "Fingernail on a pane, three times", level=-26, peak=-5)
def glass_tap(rng):
    f = plate_modes(290, 1.3, 40, rng)
    p = []
    for t, g in ((.01, -2), (.33, -1), (.71, 0)):
        p.append((unit(strike(f, rng.uniform(.3, 1, f.size) * (f / 290) ** .1, damp(f, .16, .05), .4, rng, .22, .2, .001)), t, g))
    return verb(J(*p), "small", -18)


@snd(I + "knock_slow", "Three slow knuckle knocks, the last one softer", level=-23, peak=-3)
def knock_slow(rng):
    p = []
    for t, g in ((.01, 0), (1.12, -.5), (2.42, -5)):
        for d, q in ((0, 0), (.007, -6)):  # two knuckles
            p.append((unit(wood_hit(rng, 96, 2.0, 40, (.2, .02), 1.6, .6, .12)), t + d, g + q))
        p.append((unit(thump(rng, 105, 70, .2, .1)), t, g - 7))
    return verb(J(*p), "corridor", -12)


@snd(I + "stone_grind", "Stone turning on stone: friction chatter with sub weight", level=-23, peak=-3)
def stone_grind(rng):
    d = 2.6
    n = N(d)
    e = seg([(0, 0), (.12, .9), (1.2, .6), (2.1, 1), (d, 0)], n) * lfo(n, rng, 3, .4, 1)
    return verb(J((stone_drag(rng, d, e, (92, 151, 226, 340, 530, 810), 900, 2200), 0, 0), (unit(thump(rng, 70, 40, .5, .3, .2)), d - .1, -4)), "crypt", -13)


@snd(I + "scratch_stone", "Fingernails drawn down slate: four slightly offset stick-slip points", level=-26, peak=-4)
def scratch_stone(rng):
    p = []
    for k in range(4):
        d = rng.uniform(.8, 1.1)
        n = N(d)
        a = hump(n, .3, .6) * lfo(n, rng, 12, .2, 1)
        s = stickslip(n, seg([(0, 300), (d * .5, 640), (d, 260)], n) * rng.uniform(.8, 1.3), a, rng, .22, .08)
        f = np.array([1350, 2140, 3260, 4600, 6400]) * rng.uniform(.93, 1.07, 5)
        p.append((unit(conv(s, modal(f, [.7, 1, .9, .6, .3], .008, .05, rng))[:n]) + .3 * unit(hp(rng.normal(size=n), 2500) * a), k * .021 + rng.uniform(0, .01), -k * 1.5))
    q = [(x, t + 1.35, g - 5) for x, t, g in p[:3]]
    return verb(J(*p, *q), "crypt", -14)


@snd(I + "write_pen", "Steel nib on laid paper: letter-shaped strokes", level=-31, peak=-8)
def write_pen(rng):
    m = Mix(2.6, 1, False)
    t = .02
    while t < 2.2:
        d = rng.uniform(.05, .16)
        n = N(d)
        e = hump(n, rng.uniform(.3, .7), .5) * lfo(n, rng, 30, .4, 1)
        s = unit(grit(rng, n, 6500 * e, (1800, 8500), .0012)) + .5 * unit(bp(rng.normal(size=n), 2200, 7000, 1) * e)
        m.add(unit(s), t, rng.uniform(-6, 0))
        if rng.random() < .3:
            m.add(unit(wood_hit(rng, 500, t=(.015, .005), ms=.4)), t, -12)
        t += d + (rng.uniform(.12, .25) if rng.random() < .25 else rng.uniform(.005, .05))
    return m.out()


@snd(I + "coffin_lid", "Swollen lid: nails letting go, long hinge groan, hollow box thud", level=-22, peak=-2)
def coffin_lid(rng):
    g = creak(rng, 2.0, [(0, 16), (.5, 55), (1.1, 34), (2, 11)], 142, (.12, .02), jitter=.14)
    p = [(unit(wood_hit(rng, 130, ms=.8)), 0, -4), (creak(rng, .25, [(0, 220), (.25, 90)], 700, (.02, .01)), 0, -9), (unit(wood_hit(rng, 118, ms=.8)), .22, -7), (g, .35, -2),
         (unit(wood_hit(rng, 61, 2.6, 36, (.5, .03), 2.5, 1.0, .1)), 2.45, 0), (unit(thump(rng, 72, 44, .5, .3)), 2.45, -3), (unit(grit(rng, N(1), seg([(0, 200), (1, 0)], N(1)), (1500, 6000), .004)), 2.5, -20)]
    return verb(J(*p), "crypt", -13)


@snd(I + "wheelchair_roll", "Hard rubber on tile joints, spoke tick, dry axle squeak each turn", level=-25, peak=-4)
def wheelchair_roll(rng):
    d = 4.0
    n = N(d)
    v = seg([(0, 0), (.5, 1), (2.8, .8), (4, 0)], n)
    x = unit(lp(rng.normal(size=n), 480) * v * lfo(n, rng, 20, .5, 1))
    p = [(x, 0, -8), (unit(grit(rng, n, 260 * v, (1200, 5000), .003)), 0, -17)]
    pos = np.cumsum(v) / SR
    for k in np.arange(.2, pos[-1], .31):
        t = np.searchsorted(pos, k) / SR
        for o in (0, .055):
            p.append((unit(wood_hit(rng, 140, t=(.05, .01), ms=1.8)), t + o, -7 - 6 * (o > 0)))
    for k in np.arange(.35, pos[-1], .92):
        t = np.searchsorted(pos, k) / SR
        p.append((creak(rng, .34, [(0, 420), (.17, 760), (.34, 380)], 1250, (.04, .02), jitter=.03, squeal=.6), t, -12))
        p.append((unit(metal_hit(rng, 1900, 8, 5, (.08, .02), .15, .2, .1)), t + .4, -20))
    return verb(J(*p), "corridor", -15)


# ----------------------------------------------------------------- interface
@snd(I + "ui_hover", "Fingertip on card stock", level=-38, peak=-14)
def ui_hover(rng):
    n = N(.05)
    return J((unit(bp(rng.normal(size=n), 900, 3800, 1) * edecay(n, .03, .002)), 0, -4), (unit(modal([340], 1, .05, .06, rng)), 0, -8))


@snd(I + "ui_click", "Small wooden latch with a trace of bell", level=-30, peak=-8)
def ui_click(rng):
    return J((unit(wood_hit(rng, 310, t=(.05, .01), ms=.6)), 0, 0), (unit(bell(rng, 880, .8, "vigil", .5, .06)), 0, -20))


@snd(I + "ui_back", "The same latch, lower and softer", level=-31, peak=-8)
def ui_back(rng):
    return J((unit(wood_hit(rng, 215, t=(.06, .01), ms=1.2)), 0, 0), (unit(wood_hit(rng, 260, t=(.05, .01), ms=1.2)), .045, -8))


@snd(I + "objective_new", "First two motif notes (D5, A4) on muted piano and distant bell", ch=2, level=-27, peak=-6)
def objective_new(rng):
    m = Mix(4.5, 2, False)
    for f, t, g in ((587.33, 0, 0), (440.0, .62, -2)):
        m.add(piano(rng, f, 3, .4, "felt"), t, g, -.1)
        m.add(unit(bell(rng, f, 3.6, "vigil", .3, .35)), t, g - 13, .2)
    return m.out({"dry": ("score", -9, 0)})


@snd(I + "objective_done", "Motif cell answered upward (F4, A4, D5) on muted piano and bell", ch=2, level=-27, peak=-6)
def objective_done(rng):
    m = Mix(5.0, 2, False)
    for f, t, g in ((349.23, 0, -2), (440.0, .3, -2), (587.33, .62, 0)):
        m.add(piano(rng, f, 3, .42, "felt"), t, g, -.1)
    m.add(unit(bell(rng, 587.33, 4.2, "vigil", .35, .4)), .62, -11, .2)
    return m.out({"dry": ("score", -8, 0)})


@snd(I + "note_found", "Paper, then one low prepared-piano note with a bowed-bell shadow", ch=2, level=-27, peak=-6)
def note_found(rng):
    m = Mix(4.5, 2, False)
    m.add(paper(rng, .4), 0, -13)
    m.add(unit(piano(rng, 146.83, 4, .45, "bolt")), .12, -2, -.2)
    e = hump(N(3.6), .35, 1.2)
    b = bowed_metal(rng, [554.4, 1108], 3.6, e, 4)
    m.add(unit(b), .3, -16, .3)
    return m.out({"dry": ("score", -9, 0)})
