"""Jumpscares and stings. Every one has its own idea; none relies on level alone."""
import numpy as np

import voicebox as V
from dsp import *
from gen_footsteps import joint
from gen_interactions import J, iron_body, slam, stone_drag
from phys import *
from registry import snd

S = "jumpscares/"


def scream(rng, d, fpts, a, vw, scale=1.15, sub=.5, drive=3.0, wob=.04):
    n = N(d)
    f = seg(fpts, n, "exp") * (1 + wob * lfo(n, rng, 14, -1, 1))
    x = V.phonate(rng, d, f, a, vw, scale, 1.0, .035, .3, sub, bw=1.3)
    return unit(sat(unit(x), drive, .15))


def shriek_strings(rng, d, root, env, k=7, body="violin", span=6.0):
    """Cluster of over-pressed strings sliding apart."""
    out = []
    n = N(d)
    for j in range(k):
        gl = seg([(0, 0), (d, rng.uniform(-span, span))], n)
        x = bowed(rng, root * 2 ** (j * 1.06 / 12), d, 1, .14, .9, .1, (7, 25), 20, env, body, .05, .9, gl)[0]
        out.append(unit(x))
    return out


def rev(rng, d, f=277.2, noise=.4):
    x = J((unit(bell(rng, f, 1.5, "funeral", .5, .2)), 0, 0), (unit(rng.normal(size=N(.08)) * edecay(N(.08), .06)), 0, 20 * np.log10(noise)))
    w = verb(x, "cathedral", 0, -30, stereo=True)[:, :N(d)][:, ::-1]
    return fade(unit(w * np.linspace(0, 1, w.shape[1]) ** 2), .05, .004)


HOT = dict(ch=2, level=-13.5, peak=-1.2, q=6)


@snd(S + "scare_corridor", "She crosses the corridor: far door slap, a run of cloth approaching in a third of a second, breath at the ear, then nothing", **HOT)
def scare_corridor(rng):
    m = Mix(4.2, 2, False)
    m.add(slam(rng, 88, .004, .5), 0, -7, -.7)
    n = N(.62)
    for k in range(9):  # accelerating drags, right-to-left and nearer
        t = .22 + .4 * (1 - .8 ** k)
        m.add(cloth(rng, .16, wet=.6), t, -20 + 1.6 * k, .8 - .17 * k)
        m.add(unit(thump(rng, 95, 55, .16, .07)), t, -20 + 1.5 * k, .8 - .17 * k)
    wh = tvbp(rng.normal(size=n), seg([(0, 300), (.5, 2600), (.62, 700)], n, "exp"), 900) * seg([(0, 0), (.5, 1), (.62, 0)], n) ** 2
    m.add(unit(wh), .1, -10, .1)
    h = .62
    m.add(scream(rng, .9, [(0, 392), (.08, 880), (.9, 554)], seg([(0, 0), (.015, 1), (.35, .6), (.9, 0)], N(.9)), [(0, "e"), (.3, "ae"), (1, "@")]), h, -1, -.15)
    for j, x in enumerate(shriek_strings(rng, 1.1, 1046, seg([(0, 0), (.01, 1), (.3, .45), (1.1, 0)], N(1.1)), 6)):
        m.add(x, h, -10, -.9 + .36 * j)
    m.add(unit(thump(rng, 88, 36, .9, .55, .2, .5)), h, 0)
    m.add(unit(V.breath(rng, 1.6, "out", 1.05, 1, .6)), h + .95, -14, -.85)  # after: at the left ear
    return m.out({"dry": ("corridor", -13, 0)})


@snd(S + "scare_reflection", "The glass knows first: a pane under strain, half a second of real silence, then a shatter-tone with an ingressive cry", **HOT)
def scare_reflection(rng):
    m = Mix(4.0, 2, False)
    n = N(1.0)
    f = np.array([1712, 2467, 3391, 4704])
    st = conv(stickslip(n, seg([(0, 60), (1, 520)], n, "exp"), np.linspace(0, 1, n) ** 1.5, rng, .06, .1), modal(f, 1, .05, .1, rng))[:n]
    m.add(fade(unit(st), .1, .004), 0, -13, .3)
    h = 1.36
    for j, r in enumerate((1, 1.4142, 1.4983, 2.02, 2.91, 3.17, 4.4)):  # inharmonic glass chord
        x = modal(np.array([1, 1.004, 2.32, 4.25]) * 932 * r, [1, .8, .4, .2], [1.6, 1.4, .6, .3], 2.2, rng)
        m.add(unit(x), h, -9 - j, -.9 + .3 * j)
    m.add(unit(grit(rng, N(.8), seg([(0, 5000), (.05, 900), (.8, 0)], N(.8)), (2500, 12000), .004, 1.2)), h, -6)
    d = .95
    ing = scream(rng, d, [(0, 660), (.35, 1175), (d, 784)], seg([(0, 0), (.02, .8), (.4, 1), (d, 0)], N(d)), [(0, "i"), (.5, "e"), (1, "I")], 1.2, .35, 2.2, .06)
    m.add(ing, h, -3, 0)
    m.add(ing[::-1], h + .06, -11, .8)
    m.add(unit(thump(rng, 120, 41, .7, .4, .3)), h, -2)
    m.add(unit(tvbp(rng.normal(size=N(.5)), seg([(0, 5000), (.5, 900)], N(.5), "exp"), 2200) * edecay(N(.5), .45, .001)), h, -5)
    return m.out({"dry": ("hall", -13, 0)})


@snd(S + "scare_crypt", "Something under the floor: slab leaps, stone roar an octave below speech, chest-level pressure", **HOT)
def scare_crypt(rng):
    m = Mix(5.0, 2, False)
    m.add(stone_drag(rng, .5, np.linspace(0, 1, N(.5)) ** 2), 0, -14, .3)
    h = .54
    for f, g, p in ((78, 0, -.2), (111, -4, .4), (52, -3, 0)):
        m.add(unit(wood_hit(rng, f, 1.5, 40, (.7, .03), .6, 1.6, .4)), h, g, p)
    m.add(unit(thump(rng, 96, 27, 1.8, 1.3, .3, .6)), h, 1)
    d = 1.9
    for s, r, g, p in ((.72, 1, 0, 0), (.8, 1.06, -4, -.7), (.66, .749, -5, .7), (.9, 2.0, -9, .2)):
        m.add(scream(rng, d, [(0, 82 * r), (.12, 147 * r), (.8, 110 * r), (d, 58 * r)], seg([(0, 0), (.03, 1), (1.0, .7), (d, 0)], N(d)), [(0, "@"), (.2, "a"), (.7, "o"), (1, "u")], s, .7, 4, .06), h + .02, g - 2, p)
    m.add(unit(grit(rng, N(2.4), seg([(0, 900), (.4, 200), (2.4, 0)], N(2.4)), (900, 7000), .006, 1.2)), h, -10)
    for t, g in ((.41, -9), (.66, -13), (1.05, -17)):
        m.add(unit(wood_hit(rng, rng.uniform(130, 240), t=(.09, .02), ms=.6, noise=.4)), h + t, g, rng.uniform(-.8, .8))
    m.add(iron_body(rng, 61, 3.4, (3, .3), .8), h, -8)
    return m.out({"dry": ("crypt", -9, 0)})


@snd(S + "scare_office", "The telephone screams: its own bell seized at full rate, receiver feedback, desk slam, a word cut off", **HOT)
def scare_office(rng):
    m = Mix(3.4, 2, False)
    gongs = [unit(strike(f * np.array([1, 2.02, 2.76, 4.1, 5.38, 6.9, 8.3]), [1, .5, .8, .55, .4, .3, .2], [.6, .4, .35, .2, .15, .1, .08], .9, rng, .1, .12)) for f in (1180, 1251)]
    t = 0.0
    k = 0
    while t < .92:
        m.add(gongs[k % 2], t, -11 + 5 * t, .35)
        t += .042 * np.exp(-t * 1.1)
        k += 1
    m.add(slam(rng, 118, .003, .8, (.18, .02)), 0, -3, .2)
    m.add(unit(thump(rng, 125, 48, .5, .25, .3)), 0, -2)
    n = N(.9)
    fb = sat(np.sin(2 * np.pi * np.cumsum(seg([(0, 900), (.2, 2210), (.9, 2380)], n, "exp")) / SR) * seg([(0, 0), (.25, .7), (.88, 1), (.9, 0)], n), 3)
    m.add(unit(bp(fb + .3 * rng.normal(size=n) * seg([(0, 0), (.9, 1)], n), 400, 5000)), .02, -8, -.3)
    v = scream(rng, .8, [(0, 294), (.15, 587), (.8, 698)], seg([(0, 0), (.05, .8), (.78, 1), (.8, 0)], N(.8)), [(0, "u"), (.3, "o"), (1, "a")], 1.12, .4, 5)
    m.add(unit(bp(v, 350, 3600, 3)), .13, -1, -.1)
    # everything stops at .93: the shock is the hole
    m.add(unit(metal_hit(rng, 900, 14, 8, (.08, .02), .2, .3, .3)), .935, -5, .2)
    m.add(unit(V.breath(rng, 1.5, "out", 1.1, 1, .5)), 1.55, -17, -.5)
    return m.out({"dry": ("office", -14, 0)})


@snd(S + "scare_final", "Every vigil at once: seven bell strikes collapse into one, choir of mourners tears open, sub drop, bare hum note", **{**HOT, "level": -13})
def scare_final(rng):
    m = Mix(7.5, 2, False)
    t = 0
    for k in range(7):
        x = unit(bell(rng, 146.83 * 2 ** ([12, 7, 8, 3, 2, -1, 0][k] / 12), 3.5, "funeral", .5 + .07 * k, .4))
        m.add(x, t, -11 + 1.4 * k, (-.8, .8, -.5, .5, -.2, .2, 0)[k])
        t += .30 * .74 ** k
    m.add(rev(rng, t - .03, 277.2), 0, -7)
    h = t
    d = 2.6
    for j in range(8):
        r = 2 ** ([0, 1, 6, 7, 11, 13, 18, -12][j] / 12)
        v = scream(rng, d, [(0, 220 * r), (.2 + .03 * j, 311 * r), (1.2, 293.7 * r), (d, 185 * r)], seg([(0, 0), (.02 + .02 * j, 1), (1.3, .75), (d, 0)], N(d)), [(0, "@"), (.15, "a"), (.7, "ae"), (1, "o")], rng.uniform(1.0, 1.22), rng.uniform(.2, .6), 2.6)
        m.add(v, h + .008 * j, -7 - (j > 5) * 3, -1 + 2 * j / 7)
    m.add(unit(thump(rng, 110, 24, 2.6, 2.0, .3, .5)), h, 1)
    for j, x in enumerate(shriek_strings(rng, 2.4, 587, seg([(0, 0), (.02, 1), (1, .6), (2.4, 0)], N(2.4)), 6, "viola", 9)):
        m.add(x, h, -12, -.9 + .36 * j)
    m.add(iron_body(rng, 58, 4, (3.4, .3), .6), h, -5)
    m.add(unit(bell(rng, 293.66, 5, "vigil", .5, .7)), h, -9)
    return m.out({"dry": ("cathedral", -12, 0)})


@snd(S + "scare_caught", "2.2 s, hit at 0.55 s: veil rush and inhale, joints, face-to-face cry with sub drop, muffled fold into black", **HOT, keep=True)
def scare_caught(rng):
    m = Mix(2.3, 2, False)
    h = .55
    n = N(h)
    m.add(unit(V.breath(rng, h, "in", 1.02, 1, .4)) * np.linspace(.2, 1, n), 0, -8)
    m.add(unit(tvbp(rng.normal(size=n), seg([(0, 260), (h, 2400)], n, "exp"), 700) * np.linspace(0, 1, n) ** 3), 0, -6)
    m.add(cloth(rng, h, np.linspace(0, 1, n) ** 1.5, wet=.6), 0, -9)
    m.add(rev(rng, h - .012, 311), 0, -9)
    for k, t in enumerate((.16, .27, .35, .41, .455, .49)):
        m.add(joint(rng), t, -13 + 1.2 * k, (-.6, .6)[k % 2])
    # 12 ms of nothing before the hit makes it land
    d = 1.5
    e = seg([(0, 0), (.008, 1), (.55, .72), (1.1, .3), (d, 0)], N(d))
    for s, r, g, p in ((1.14, 1, 0, 0), (1.02, 1.0595, -5, -.6), (1.24, 1.5, -8, .6), (.8, .5, -4, .15)):
        m.add(scream(rng, d, [(0, 311 * r), (.06, 698 * r), (.5, 622 * r), (d, 233 * r)], e, [(0, "e"), (.1, "a"), (.6, "ae"), (1, "o")], s, .5, 3.2, .05), h, g - 1, p)
    m.add(unit(thump(rng, 105, 31, 1.4, .95, .3, .5)), h, 1)
    m.add(unit(wood_hit(rng, 84, 1.5, 36, (.3, .02), .4, .8, .5)), h, -3)
    for j, x in enumerate(shriek_strings(rng, 1.2, 830, seg([(0, 0), (.006, 1), (.4, .5), (1.2, 0)], N(1.2)), 5)):
        m.add(x, h, -12, -.8 + .4 * j)
    y = m.out({"dry": ("sealed", -15, 0)})
    # vision goes: treble closes from 1.45 s
    dark = lp(y, 240, 2)
    w = seg([(0, 0), (1.35, 0), (1.95, 1), (2.32, 1)], y.shape[1], "cos")
    y = y * (1 - w) + dark * w * 1.5
    return fade(y, .002, .16)


@snd(S + "sting_soft", "Quiet dread: (1) bowed glass over cello harmonics, (2) prepared piano and breath, (3) reversed bell into bowed minor second", 3, ch=2, level=-23, peak=-5, q=6)
def sting_soft(rng, i):
    m = Mix(5.5, 2, False)
    if i == 0:
        for f, p in ((880, -.5), (932.3, .5), (1396.9, 0)):
            d = 4.2
            m.add(unit(bowed_metal(rng, [f, f * 1.004], d, hump(N(d), .25, 1.2), 5, .3)), .05, -6, p)
        x = bowed(rng, 146.83, 4.2, 3, .07, .6, .06, env=hump(N(4.2), .3), body="cello")
        spread(m, x / np.abs(x).max(), 0, -4, 0, .5)
    elif i == 1:
        m.add(unit(piano(rng, 92.5, 5, .5, "bolt")), 0, 0, -.2)
        m.add(unit(piano(rng, 98.0, 5, .35, "bolt")), .03, -5, .3)
        m.add(unit(V.breath(rng, 1.8, "in", 1.05, 1, .3)), .25, -13, .6)
        m.add(unit(thump(rng, 60, 37, .8, .6)), 0, -4)
    else:
        m.add(rev(rng, 1.3, 293.7, .1), 0, -5)
        for f, p in ((233.1, -.4), (246.9, .4)):
            d = 3.2
            x = bowed(rng, f, d, 3, .09, .7, .07, env=seg([(0, 0), (.05, 1), (1, .5), (d, 0)], N(d)), body="viola")
            spread(m, x / np.abs(x).max(), 1.3, -3, p, .3)
        m.add(unit(thump(rng, 66, 40, .8, .5)), 1.3, -3)
    return m.out({"dry": ("score", -7, 0)})


@snd(S + "sting_deep", "Weight arriving: (1) bass cluster and funeral bell, (2) stone and sub glide, (3) low prepared piano, breathy choir", 3, ch=2, level=-18, peak=-2, q=6)
def sting_deep(rng, i):
    m = Mix(7, 2, False)
    m.add(unit(thump(rng, (84, 100, 72)[i], (33, 25, 36)[i], 1.8, (1.1, 1.7, .9)[i], .1, .5)), .02, 0)
    if i == 0:
        for f, p in ((55, -.5), (58.27, .5), (77.78, 0)):
            d = 5
            x = bowed(rng, f, d, 3, .12, .85, .07, env=seg([(0, 0), (.03, 1), (1.2, .5), (d, 0)], N(d)), body="bass", noise=.03, bright=.7)
            spread(m, x / np.abs(x).max(), .02, -5, p, .3)
        m.add(unit(bell(rng, 116.5, 6, "funeral", .6, .6)), .02, -6)
    elif i == 1:
        n = N(2.6)
        m.add(stone_drag(rng, 2.6, seg([(0, 1), (.4, .4), (2.6, 0)], n)), .02, -8, .2)
        t = T(n)
        g = np.sin(2 * np.pi * np.cumsum(seg([(0, 98), (2.6, 31)], n, "exp")) / SR) * edecay(n, 3, .02)
        m.add(sat(g, 2.5), .02, -7)
        m.add(iron_body(rng, 66, 4.5, (3.5, .2), 1), .02, -8, -.3)
    else:
        for f, p, g in ((36.71, 0, 0), (38.89, .4, -4), (55, -.4, -3)):
            m.add(unit(piano(rng, f, 6, .85, "bolt")), .02, g - 2, p)
        for f, p in ((146.8, -.7), (155.6, .7), (220, 0)):
            d = 4.5
            n = N(d)
            v = V.phonate(rng, d, f * (1 + .008 * np.sin(2 * np.pi * 4.6 * T(n))), hump(n, .35), "u", 1.1, 1.3)
            m.add(unit(v), .3, -13, p)
    return m.out({"dry": ("cathedral", -9, 0)})
