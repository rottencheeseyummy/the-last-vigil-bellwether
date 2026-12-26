"""The four relics: Vigil Bell, censer, seal, lantern - and the ledger."""
import numpy as np

import voicebox as V
from dsp import *
from gen_ambience import wrapgen
from gen_interactions import J, iron_body, paper, stone_drag
from phys import *
from registry import snd

I = "interactions/"
D5 = 587.33


@snd(I + "bell_ring", "Vigil Bell: 16 beating partial pairs (hum, prime, minor tierce, quint, nominal...), clapper noise; same bell, three strikes", 3, level=-22, peak=-3, q=6)
def bell_ring(rng, i):
    hard = (.55, .42, .7)[i]
    x = unit(bell(rng, D5, 13, "vigil", hard, 1.0, .5))
    cl = unit(metal_hit(rng, 1650, 12, 7, (.05, .01), .12, .15, .2))  # clapper pivot
    y = J((x, .02, 0), (cl, 0, -30))
    if i == 2:  # the clapper falls back once
        y = J((y, 0, 0), (unit(bell(rng, D5, 11, "vigil", .25, 1, .3)), .64, -15))
    return verb(y, "hall", -24)


@snd(I + "bell_distant", "Funeral bell (strike note D3) heard through earth and stone: low-pass, long vault tail, no direct sound", level=-27, peak=-6)
def bell_distant(rng):
    x = unit(bell(rng, 146.83, 15, "funeral", .35, .8, .2))
    x = eq(x, [(40, 0), (180, 0), (400, -7), (900, -20), (2500, -46)])
    return verb(x, "cathedral", -3, -9, pre=.05)


@snd(I + "bell_reversed", "The Vigil Bell run backwards into its own strike, cut dead", level=-23, peak=-3)
def bell_reversed(rng):
    x = unit(bell(rng, D5, 6, "vigil", .5, .5, .5))
    w = verb(x, "cathedral", -8)[:N(5)]
    y = fade(w, .001, 1.2)[::-1]
    y = y * np.linspace(0, 1, y.size) ** .8
    return J((fade(y, .05, .006), 0, 0), (unit(thump(rng, 70, 45, .4, .25)), 5.0 - .012, -12))


def chain(rng, n, dens, f=2600):
    """Fine brass chain: links as a Poisson crowd of little bars."""
    out = np.zeros(n)
    irs = [metal_hit(rng, f * rng.uniform(.7, 1.6), 7, 4, (.09, .02), .05, .2, .05) for _ in range(9)]
    for ir in irs:
        imp = (rng.random(n) < dens / 9 / SR) * rng.lognormal(-.3, .8, n)
        out += conv(imp, unit(ir))[:n]
    return out


@snd(I + "censer_swing", "Chain links, pot swinging through air, lid tick at each end of the arc", level=-24, peak=-4)
def censer_swing(rng):
    d = 2.6
    n = N(d)
    t = T(n)
    v = np.abs(np.cos(2 * np.pi * t / 1.9 + .3)) * np.exp(-t / 2.5) * np.clip(t / .1, 0, 1)
    p = [(unit(chain(rng, n, 10 + 70 * v)) * (.25 + v), 0, -3), (unit(tvbp(rng.normal(size=n), 260 + 420 * v, 260) * v ** 1.5), 0, -10)]
    for tt, g in ((.36, -5), (1.32, -9), (2.2, -15)):
        p.append((unit(modal(1240 * np.array([1, 2.71, 4.9, 7.3]), [1, .6, .4, .2], [.5, .3, .15, .08], .7, rng)), tt, g - 3))
        p.append((unit(metal_hit(rng, 1900, 9, 6, (.07, .02), .15, .2, .15)), tt, g))
    return verb(J(*p), "small", -17)


@snd(I + "censer_burn", "Resin on charcoal: fine sizzle, soft pops, bubbling gum, breath of draught", loop=True, level=-31, peak=-10)
def censer_burn(rng):
    n = N(24)
    sz = shaped_noise(n, rng, [(400, -34), (2000, -12), (6000, 0), (12000, -6), (18000, -20)]) * lfo(n, rng, 5, .3, 1) * lfo(n, rng, .3, .5, 1)
    a = wrapgen(lambda k: crackle(rng, k, 24, .01), n)
    b = wrapgen(lambda k: bubbles(rng, k, 5, (260, 900), .03), n)
    lo = shaped_noise(n, rng, [(60, 0), (200, -4), (700, -22)]) * lfo(n, rng, .5, .2, 1)
    return .30 * sz + .8 * unit(a) * 2 + .5 * unit(b) + .3 * lo


@snd(I + "censer_reveal", "Smoke taking a shape: reversed resonances of the censer lid opening into a breathy vowel", level=-24, peak=-4)
def censer_reveal(rng):
    d = 3.8
    n = N(d)
    e = seg([(0, 0), (1.7, 1), (2.3, .7), (d, 0)], n, "cos")
    x = tvres(tvres(rng.normal(size=n), seg([(0, 260), (1.8, 640), (d, 420)], n), 90), seg([(0, 900), (1.8, 1500), (d, 1050)], n), 130)
    bm = bowed_metal(rng, 1240 * np.array([1, 2.71, .5]), d, e ** 1.5, 5)
    r = unit(bell(rng, 440, 3, "vigil", .3, .3))[::-1][-N(1.7):]
    v = V.phonate(rng, d, seg([(0, 220), (1.8, 233), (d, 208)], n) * (1 + .01 * np.sin(2 * np.pi * 4.7 * T(n))), e ** 2, [(0, "u"), (.5, "a"), (1, "@")], breathy=1.6)
    return verb(J((unit(rms1(x) * e), 0, 0), (unit(bm), 0, -9), (fade(r, .2, .01), 0, -12), (unit(v), 0, -11), (unit(crackle(rng, n, 50 * e, .02)), 0, -22)), "crypt", -8)


@snd(I + "seal_press", "Brass matrix into warm wax: soft tack, squeeze, table contact", level=-26, peak=-5)
def seal_press(rng):
    n = N(.5)
    e = hump(n, .4)
    wax = unit(lp(grit(rng, n, 900 * e, (300, 2200), .006), 1800) + .4 * bp(rng.normal(size=n), 200, 1400) * e * .3)
    return verb(J((unit(thump(rng, 130, 80, .2, .1, .1)), 0, 0), (wax, .02, -9), (iron_body(rng, 620, .7, (.5, .06), .8), .01, -14), (unit(bubbles(rng, n, 60 * e, (300, 900), .02)), .06, -16)), "small", -17)


@snd(I + "seal_hold", "Strained stone and bronze: high-Q partials driven by friction noise over a sub pulse", loop=True, turn=False, level=-26, peak=-6)
def seal_hold(rng):
    d = 12
    n = N(d)
    t = T(n)
    x = np.zeros(n)
    for f, g in ((146.8, 0), (155.6, -4), (220, -5), (293.7, -6), (311.1, -11), (440, -12), (698.5, -17), (932.3, -20)):
        y = tvbp(rng.normal(size=n), f, 1.6 + f * .002, circ=True)
        x += rms1(y) * db(g)
    pulse = np.exp(-((t * 1.0) % 1.0) / .16) * np.sin(2 * np.pi * 41 * (t % 1.0))
    pulse = eq(pulse, [(30, 0), (200, 0), (400, -30)], True)
    gr = wrapgen(lambda k: grit(rng, k, 90, (500, 3200), .008), n)
    return x * lfo(n, rng, 3, .5, 1) + 2.2 * pulse + .5 * rms1(gr) * lfo(n, rng, 2, 0, 1)


@snd(I + "seal_break", "Slab fracture: crack burst, splitting run, debris, a released bell partial", level=-20, peak=-1.5)
def seal_break(rng):
    n = N(.35)
    cr = grit(rng, n, seg([(0, 9000), (.02, 2500), (.35, 60)], n), (500, 9000), .003, 1.3) * edecay(n, .4)
    m = N(1.8)
    db_ = grit(rng, m, seg([(0, 200), (.3, 90), (1.8, 0)], m), (700, 5000), .010, 1.2)
    p = [(unit(cr), .0, -2), (unit(wood_hit(rng, 74, 1.4, 40, (.4, .02), .4, 1.2, .5)), 0, -1), (unit(thump(rng, 82, 33, .9, .6, .3, .5)), 0, 0), (unit(db_), .12, -11),
         (unit(bell(rng, D5 / 2, 3.5, "funeral", .8, .35, .6)), .01, -12)]
    for t, g in ((.27, -9), (.43, -13), (.7, -16)):
        p.append((unit(wood_hit(rng, rng.uniform(190, 330), t=(.06, .015), ms=.5, noise=.5)), t, g))
    return verb(J(*p), "crypt", -9)


@snd(I + "lantern_light", "Shutter, wick catching, glass chimney warming", level=-27, peak=-5)
def lantern_light(rng):
    n = N(1.3)
    e = seg([(0, 0), (.05, 1), (.35, .4), (1.3, 0)], n)
    return J((unit(metal_hit(rng, 1450, 11, 6, (.1, .02), .25, .2, .2)), 0, -3), (unit(lp(rng.normal(size=n), 520) * e * lfo(n, rng, 12, .25, 1)), .16, 0), (unit(bp(rng.normal(size=n), 1800, 8000) * e ** 2), .16, -10),
             (unit(modal(np.array([1870, 3120, 4650]), [1, .6, .3], [.6, .35, .2], .8, rng)), .5, -24), (unit(metal_hit(rng, 1100, 9, 6, (.12, .02), .2, .2, .1)), .9, -11))


@snd(I + "lantern_loop", "Oil flame in a chimney: flutter through a glass-tube resonance, handle ticks", loop=True, level=-34, peak=-12)
def lantern_loop(rng):
    n = N(26)
    x = flame(rng, n, size=.5)
    tube = tvbp(rng.normal(size=n), 410 + 40 * lfo(n, rng, 2, -1, 1), 90, circ=True)
    x = x + .5 * rms1(tube) * lfo(n, rng, 9, .1, 1) + .5 * unit(wrapgen(lambda k: crackle(rng, k, 3, 0), n))
    tk = conv((rng.random(n) < .25 / SR) * 1.0, unit(metal_hit(rng, 1700, 8, 5, (.1, .02), .2, .2, .05)), True)
    return eq(x, [(40, -12), (120, -3), (400, 0)], True) + .35 * tk


@snd(I + "lantern_reveal", "Hidden writing catching light: glass harmonics swelling, dust falling, low bowed answer", level=-25, peak=-4)
def lantern_reveal(rng):
    d = 3.6
    n = N(d)
    p = []
    for k, (f, t) in enumerate(((587.3, 0), (880, .25), (1396.9, .5), (1864.7, .8))):
        e = hump(N(d - t), .4, 1.3)
        p.append((unit(bowed_metal(rng, [f, f * 1.003], d - t, e, 7, .25)), t, -2 - 3 * k))
    c = bowed(rng, 146.83, d, 2, .08, .6, .08, env=hump(n, .5), body="cello")
    p += [(unit(c.sum(0)), 0, -7), (unit(grit(rng, n, 60 * hump(n, .4), (3000, 10000), .002)), 0, -21)]
    return verb(J(*p), "hall", -8)


@snd(I + "ledger_open", "Large ledger: board and spine creak, heavy leaf, thud, room answering", level=-24, peak=-3)
def ledger_open(rng):
    return verb(J((creak(rng, .7, [(0, 28), (.4, 80), (.7, 40)], 300, (.04, .012)), 0, -6), (paper(rng, .8, crisp=.5), .4, -9), (unit(wood_hit(rng, 105, 1.4, 30, (.16, .02), 2.4)), .85, 0),
                  (unit(thump(rng, 85, 55, .3, .16)), .85, -3), (paper(rng, .5, crisp=.4), .95, -13)), "office", -13)


@snd(I + "ledger_name", "A name accepted: pen stroke, breath let go, D minor opening to its major third on bell and strings", ch=2, level=-23, peak=-3, q=6)
def ledger_name(rng):
    from gen_interactions import write_pen
    m = Mix(7.5, 2, False)
    m.add(unit(write_pen(rng))[:N(.9)], 0, -15, -.2)
    m.add(unit(V.breath(rng, 1.8, "out", 1.16, .8)), .9, -15, .1)
    m.add(unit(bell(rng, D5, 6, "vigil", .4, .7)), .95, 0, 0)
    m.add(unit(bell(rng, D5 / 2, 6, "church", .3, .5)), .95, -8, 0)
    for f, t, g, pan in ((146.83, .9, -8, -.4), (220, 1.0, -10, .3), (369.99, 1.6, -11, -.1), (587.33, 2.0, -16, .4)):
        d = 5.2
        x = bowed(rng, f, d, 3, .1, .45, .13, env=seg([(0, 0), (1.4, 1), (3, .8), (d, 0)], N(d), "cos"), body="cello" if f < 300 else "viola")
        spread(m, x / np.abs(x).max(), t, g, pan, .2)
    return m.out({"dry": ("score", -6, 0)})


@snd(I + "ledger_reject", "A name refused: page snapped, minor-second bell pair choked, ink-dry scratch, low thud", ch=2, level=-22, peak=-2)
def ledger_reject(rng):
    m = Mix(4.0, 2, False)
    m.add(paper(rng, .35, crisp=1.4), 0, -9, .2)
    m.add(unit(wood_hit(rng, 88, 1.4, 36, (.25, .02), 1.0, .8, .3)), .28, -1)
    m.add(unit(thump(rng, 72, 36, .7, .4, .2)), .28, 0)
    for f, p in ((277.18, -.4), (293.66, .4), (415.3, 0)):
        b = bell(rng, f, 2.4, "church", .7, .28, .5, .5)
        m.add(unit(b), .28, -9, p)
    s = bowed(rng, 73.4, 1.6, 3, .13, .97, .06, env=seg([(0, 0), (.04, 1), (.5, .5), (1.6, 0)], N(1.6)), body="bass", noise=.04, bright=.9)
    spread(m, s / np.abs(s).max(), .28, -8, 0, .4)
    return m.out({"dry": ("crypt", -9, 0)})
