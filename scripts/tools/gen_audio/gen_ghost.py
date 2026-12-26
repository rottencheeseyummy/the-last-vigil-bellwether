"""The Hollow Mourner, the Bearer, and the player's own body."""
import numpy as np

import voicebox as V
from dsp import *
from gen_footsteps import joint
from gen_interactions import J, iron_body, stone_drag
from phys import *
from registry import snd

G = "ghost/"
VEIL = [(100, -3), (400, 0), (1200, -3), (3000, -5), (7000, -10), (14000, -20)]  # cloth over a mouth


def cycle_loop(rng, dur, make, n_cycles, wob=.12):
    """Place n breaths round a loop at uneven spacing."""
    m = Mix(dur, 1)
    p = dur / n_cycles
    for i in range(n_cycles):
        make(m, .15 + (i + rng.uniform(-wob, wob)) * p, i)
    return m.out()


@snd(G + "ghost_breath_far", "Long veiled breaths, far down a passage; exhale longer than lungs allow", loop=True, level=-30, peak=-8)
def ghost_breath_far(rng):
    def mk(m, t, i):
        a = unit(V.breath(rng, rng.uniform(1.8, 2.3), "in", 1.05, .8, .15))
        b = unit(V.breath(rng, rng.uniform(3.3, 4.2), "out", 1.0, .9, .3))
        m.add(a, t, -4), m.add(b, t + a.size / SR + .25, 0)
    x = cycle_loop(rng, 32, mk, 4)
    return verb(eq(x, [(100, 0), (600, 0), (1500, -8), (4000, -22), (10000, -44)], True), "crypt", -1, -8, True)


@snd(G + "ghost_breath_near", "Close wet breath behind a veil: throat flutter, lip and tongue ticks, dry fold clicks", loop=True, level=-26, peak=-4)
def ghost_breath_near(rng):
    def mk(m, t, i):
        d1, d2 = rng.uniform(1.3, 1.8), rng.uniform(2.6, 3.4)
        a = unit(V.breath(rng, d1, "in", 1.08, .9, .35))
        b = unit(V.breath(rng, d2, "out", 1.0, .95, .55))
        fr = unit(V.fry(rng, d2 * .8, ((0, 30), (.5, 21), (1, 13)), 1.02, "V", wet=.6))
        m.add(a, t, -2), m.add(b, t + d1 + .15, 0), m.add(fr, t + d1 + .35, -9)
        for _ in range(rng.integers(2, 5)):
            m.add(joint(rng, .8), t + rng.uniform(.1, d1 + d2), rng.uniform(-24, -17))
        s = N(.25)
        m.add(unit(bubbles(rng, s, 50, (500, 2000), .012)), t + d1 * .85, -22)
    return eq(cycle_loop(rng, 27, mk, 5, .08), VEIL, True)


@snd(G + "ghost_cloth", "Heavy wet mourning cloth: granular fibre slip with clinging bubbles", 4, level=-26, peak=-5)
def ghost_cloth(rng, i):
    d = (1.0, 1.5, .7, 1.9)[i]
    n = N(d)
    e = (hump(n, .3), hump(n, .6) * lfo(n, rng, 5, .3, 1), hump(n, .2), np.maximum(hump(n, .25), .8 * hump(n, .75)))[i]
    return J((cloth(rng, d, e, .85, (.5, .8, .3, .7)[i], 800), 0, 0), (unit(lp(rng.normal(size=n), 260) * e), 0, -10))


@snd(G + "ghost_throat", "Vocal-fold fry: sparse irregular closures ringing a slack vocal tract", 4, level=-24, peak=-4)
def ghost_throat(rng, i):
    d = (1.6, 2.4, 1.1, 3.0)[i]
    fp = (((0, 40), (.6, 24), (1, 12)), ((0, 14), (.4, 30), (1, 9)), ((0, 52), (1, 34)), ((0, 9), (.5, 17), (.8, 44), (1, 20)))[i]
    x = V.fry(rng, d, fp, (1.05, .96, 1.12, 1.0)[i], ("V", "o", "ae", "@")[i], wet=.5, irregular=(.2, .35, .15, .4)[i])
    b = V.breath(rng, d, ("out", "in", "in", "out")[i], 1.0, .9, .4)
    return verb(eq(J((unit(x), 0, 0), (unit(b), 0, -13)), VEIL), "small", -16)


@snd(G + "ghost_vocal", "Formant-synthesised female voice failing: moan, cracked call, sub-harmonic collapse; no words", 5, level=-23, peak=-3)
def ghost_vocal(rng, i):
    d = (1.9, 2.2, 3.6, 1.7, 4.2)[i]
    n = N(d)
    t = T(n)
    f = (seg([(0, 233), (.4, 262), (1.15, 220), (1.9, 175)], n, "exp"), seg([(0, 330), (.3, 466), (.9, 440), (2.2, 262)], n, "exp"), seg([(0, 175), (1.2, 185), (2.4, 294), (3.6, 139)], n, "exp"),
         seg([(0, 523), (.2, 622), (.7, 415), (1.7, 220)], n, "exp"), seg([(0, 294), (1, 349), (1.6, 330), (2.6, 294), (4.2, 277)], n, "exp"))[i]
    vw = ([(0, "u"), (.4, "o"), (1, "@")], [(0, "@"), (.3, "a"), (1, "V")], [(0, "u"), (.6, "a"), (1, "u")], [(0, "e"), (.3, "ae"), (1, "@")], [(0, "u"), (.3, "o"), (.7, "V"), (1, "u")])[i]
    a = hump(n, (.3, .2, .6, .15, .4)[i], .8) * lfo(n, rng, 6, .75, 1)
    f = f * (1 + .014 * np.sin(2 * np.pi * np.cumsum(5.2 + lfo(n, rng, 1.5, -1, 1)) / SR)) * (1 + .02 * lfo(n, rng, 8, -1, 1))
    x = V.phonate(rng, d, f, a, vw, 1.15, .7, .02, .14, (.1, .35, .25, .5, .05)[i])
    ghostly = V.phonate(rng, d, f * (1.0595 if i % 2 else .944), a, vw, 1.06, 1.0, .03, .2, .3)  # a second set of folds, a semitone off
    fr = V.fry(rng, d, ((0, 26), (.6, 34), (1, 14)), .95, "V", env=a * seg([(0, .2), (d, 1)], n))
    y = J((unit(x), 0, 0), (unit(ghostly), .012, (-11, -8, -9, -5, -14)[i]), (unit(fr), 0, (-14, -9, -8, -7, -18)[i]), (unit(V.breath(rng, d, "out", 1.1)), 0, -17))
    return verb(eq(y, [(100, 0), (3000, 0), (7000, -6), (14000, -20)]), "crypt", -9)


def weeping(rng, dur, near):
    m = Mix(dur, 1)
    t = .3
    k = 0
    while t < dur - 3.4:
        d = rng.uniform(2.2, 3.3)
        if k % 4 == 3:  # long unbroken moan between sobs
            n = N(d)
            f = seg([(0, 330), (d * .25, 392), (d, 262)], n, "exp") * (1 + .02 * np.sin(2 * np.pi * np.cumsum(5.8 + lfo(n, rng, 2, -1, 1)) / SR))
            x = V.phonate(rng, d, f, hump(n, .25) * lfo(n, rng, 7, .5, 1), [(0, "u"), (.5, "@"), (1, "u")], 1.15, .8, .015, .12)
            m.add(unit(x), t, -6)
        else:
            m.add(unit(V.sob(rng, d, rng.uniform(300, 400), int(rng.integers(3, 7)), 1.15, .75)), t, rng.uniform(-5, 0))
        t += d + rng.uniform(.25, 1.3)
        if near and rng.random() < .5:  # sniff
            q = rng.uniform(.18, .3)
            b = bp(rng.normal(size=N(q)), 1200, 7000, 1) * hump(N(q), .7)
            m.add(unit(b), t - .3, -14)
        k += 1
    return m.out()


@snd(G + "ghost_weep_far", "Broken voiced exhalations with shuddering inhales, heard through stone", loop=True, level=-30, peak=-8)
def ghost_weep_far(rng):
    x = eq(weeping(rng, 40, False), [(100, -8), (250, 0), (900, 0), (1800, -10), (4000, -26), (10000, -50)], True)
    return verb(x, "cathedral", 0, -10, True)


@snd(G + "ghost_weep_near", "The same weeping at arm's length: breath noise, sniffs, throat", loop=True, level=-25, peak=-4)
def ghost_weep_near(rng):
    return verb(eq(weeping(rng, 34, True), [(100, 0), (2500, 0), (6000, -5), (14000, -16)], True), "small", -17, 0, True)


@snd(G + "ghost_joint", "Joint cavitation cracks in a run, dry tendon creak", 3, level=-23, peak=-3)
def ghost_joint(rng, i):
    p = []
    t = .01
    for k in range((3, 7, 5)[i]):
        p.append((joint(rng), t, rng.uniform(-9, 0)))
        t += rng.uniform(.03, .22) if i != 1 else rng.uniform(.02, .09)
    p.append((creak(rng, t + .1, [(0, 60), (t, 25)], 480, (.018, .006), jitter=.25), 0, -14))
    p.append((unit(thump(rng, 120, 80, .15, .06)), .01, -14))
    return verb(J(*p), "small", -18)


@snd(G + "ghost_presence", "Room pressure bending: beating sub, reversed breaths, faint inharmonic bell friction", loop=True, level=-27, peak=-6)
def ghost_presence(rng):
    d = 30
    m = Mix(d, 1)
    n = m.n
    t = T(n)
    for f, g in ((43.0, 0), (45.4, -2), (64.2, -7), (86.6, -9), (129.2, -15)):
        k = round(f * d) / d
        m.add(np.sin(2 * np.pi * k * t) * lfo(n, rng, .3, .2, 1), 0, g - 8)
    m.add(shaped_noise(n, rng, [(30, 0), (120, -3), (400, -16), (1500, -34)]) * lfo(n, rng, .5, .3, 1), 0, -13)
    for i in range(4):
        b = unit(V.breath(rng, 4.5, "out", .9, 1, .5))[::-1]
        m.add(eq(b, VEIL), i * 7.5 + 1, -9)
    for i, f in enumerate((311.1, 493.9, 739.9)):
        e = hump(N(12), .6, 1.4)
        m.add(unit(bowed_metal(rng, [f, f * 1.006], 12, e, 4, .6)), i * 10 + 2, -15)
    return verb(m.out(), "sealed", -7, 0, True)


@snd(G + "ghost_appear", "Air drawn out of the room, then a soft low arrival and one breath", level=-22, peak=-3)
def ghost_appear(rng):
    n = N(1.5)
    e = np.linspace(0, 1, n) ** 3
    suck = tvbp(rng.normal(size=n), seg([(0, 200), (1.5, 1900)], n, "exp"), 500) * e
    r = verb(unit(bell(rng, 233.1, 2, "funeral", .3, .2)), "cathedral", -4)[:N(1.5)][::-1]
    return verb(J((fade(unit(suck), .1, .004), 0, -3), (fade(r, .3, .004), 0, -6), (unit(thump(rng, 60, 34, 1.0, .7, 0, .5)), 1.5, 0), (cloth(rng, 1.0, wet=.7), 1.5, -10),
                  (unit(V.breath(rng, 1.5, "in", 1.05, 1, .4)), 1.7, -9), (unit(wood_hit(rng, 70, ms=3)), 1.5, -6)), "crypt", -10)


@snd(G + "ghost_disappear", "Cloth collapsing with nothing inside, exhale thinning into the room", level=-24, peak=-4)
def ghost_disappear(rng):
    n = N(2.4)
    e = seg([(0, 0), (.08, 1), (.5, .5), (2.4, 0)], n)
    x = tvbp(rng.normal(size=n), seg([(0, 1500), (2.4, 230)], n, "exp"), 480) * e
    return verb(J((unit(x), .05, 0), (cloth(rng, .9, hump(N(.9), .15), wet=.4), 0, -3), (unit(V.breath(rng, 2.2, "out", 1.05, .9, .2)), .1, -6), (unit(thump(rng, 70, 40, .5, .3)), .18, -7)), "crypt", -5)


@snd(G + "ghost_disrupted", "The bell strikes her: voice torn between two pitches, stuttering folds, metal ring", level=-20, peak=-2)
def ghost_disrupted(rng):
    d = 2.2
    n = N(d)
    f = seg([(0, 415), (.15, 740), (.5, 523), (2.2, 156)], n, "exp") * (1 + .10 * lfo(n, rng, 18, -1, 1))
    g = 1 - .85 * (lfo(n, rng, 13, 0, 1) > .55)
    a = seg([(0, 0), (.03, 1), (.9, .6), (2.2, 0)], n) * smooth(g, .004)
    x = V.phonate(rng, d, f, a, [(0, "ae"), (.4, "a"), (1, "u")], 1.15, .9, .04, .3, .5)
    y = V.phonate(rng, d, f * 1.06, a[::-1] * .6 + a * .4, [(0, "i"), (1, "o")], 1.2, 1.2, .04, .3, .3)
    s = sat(unit(x) + .6 * unit(y), 2.2)
    return verb(J((unit(s), 0, 0), (unit(bell(rng, 622.3, 2.2, "vigil", .8, .2)), 0, -10), (unit(V.fry(rng, 1.6, ((0, 60), (1, 15)), .9)), .5, -6), (cloth(rng, 1.4, wet=.5), .1, -9), (unit(thump(rng, 90, 40, .6, .3)), 0, -5)), "crypt", -9)


@snd(G + "ghost_hunt_start", "A held breath, seven joints straightening, then an open-throated low cry with sub impact", ch=2, level=-19, peak=-1.5)
def ghost_hunt_start(rng):
    m = Mix(5.5, 2, False)
    m.add(unit(V.breath(rng, 1.2, "in", 1.0, 1, .5)), 0, -6)
    t = .5
    for k in range(7):
        m.add(joint(rng), t, -10 + k, rng.uniform(-.5, .5))
        t += .13 * .86 ** k
    h = 1.32
    d = 2.8
    n = N(d)
    for f0, s, g, p in ((1, 1.12, 0, 0), (1.498, 1.18, -8, .5), (.5, .92, -5, -.4), (1.06, 1.05, -7, -.6)):
        f = f0 * seg([(0, 196), (.25, 311), (1.2, 277), (2.8, 131)], n, "exp") * (1 + .03 * lfo(n, rng, 9, -1, 1))
        a = seg([(0, 0), (.05, 1), (1.4, .8), (2.8, 0)], n)
        x = V.phonate(rng, d, f, a, [(0, "@"), (.15, "a"), (.6, "ae"), (1, "o")], s, .9, .03, .25, .4)
        m.add(unit(sat(unit(x), 2.4)), h, g - 2, p)
    m.add(unit(thump(rng, 72, 29, 1.4, 1.0, .1, .5)), h, 0)
    m.add(iron_body(rng, 74, 3, (2.6, .2), 1), h, -9, .3)
    m.add(cloth(rng, 1.2, wet=.7), h, -8, -.3)
    return m.out({"dry": ("crypt", -8, 0)})


@snd(G + "ghost_reverse_swell", "Reversed vault tail of a bell and a voice, rising to silence", ch=2, level=-22, peak=-2)
def ghost_reverse_swell(rng):
    x = J((unit(bell(rng, 277.2, 2, "funeral", .5, .25)), 0, 0), (unit(V.phonate(rng, 1.2, 311, hump(N(1.2)), "a", breathy=.9)), 0, -4), (unit(rng.normal(size=N(.1)) * edecay(N(.1), .08)), 0, -8))
    w = verb(x, "cathedral", 0, -20, stereo=True)[:, :N(3.6)]
    y = w[:, ::-1] * np.linspace(0, 1, w.shape[1]) ** 1.6
    return fade(y, .3, .005)


# -------------------------------------------------------------------- Bearer
@snd(G + "bearer_presence", "A great weight standing still: slow bass-body creaks, chest air, rope strain", loop=True, level=-27, peak=-5)
def bearer_presence(rng):
    m = Mix(28, 1)
    n = m.n
    m.add(shaped_noise(n, rng, [(28, 0), (60, 0), (150, -9), (500, -24), (2000, -44)]) * lfo(n, rng, .4, .3, 1), 0, -9)
    for i in range(4):
        b = unit(V.breath(rng, 2.9, "in", .74, .7, .5))
        c = unit(V.breath(rng, 3.4, "out", .7, .9, .6))
        m.add(lp(b, 1600), i * 7 + .4, -10), m.add(lp(c, 1300), i * 7 + 3.4, -6)
        m.add(unit(V.fry(rng, 3, ((0, 19), (1, 11)), .72, "o")), i * 7 + 3.5, -11)
    for i in range(6):
        m.add(creak(rng, rng.uniform(.8, 1.7), [(0, 8), (.6, 26), (1.7, 9)], rng.uniform(150, 230), (.06, .015), jitter=.2), rng.uniform(0, 28), rng.uniform(-13, -8))
    return verb(m.out(), "crypt", -13, 0, True)


@snd(G + "bearer_step", "Coffin-bearer's tread: floor-shaking mass, stone answer, load creaking after it", 3, level=-19, peak=-2)
def bearer_step(rng, i):
    return verb(J((unit(thump(rng, 74, 33, .9, .5, .1, .6)), .0, 0), (unit(wood_hit(rng, 64, 1.5, 36, (.3, .02), 1.8, .8, .2)), .002, -3), (unit(grit(rng, N(.5), seg([(0, 900), (.5, 0)], N(.5)), (900, 6000), .004)), .01, -12),
                  (creak(rng, .8, [(0, 14), (.3, 42), (.8, 12)], (170, 205, 150)[i], (.06, .015)), .18, -11), (iron_body(rng, 410, .5, (.2, .03)), .21 + .03 * i, -20)), "crypt", -11)


# -------------------------------------------------------------------- player
@snd(G + "heartbeat", "S1/S2 valve closures as damped chest modes, 76 bpm with slight variability", loop=True, turn=False, level=-24, peak=-3)
def heartbeat(rng):
    m = Mix(60 / 76 * 16, 1)
    b = 60 / 76
    for i in range(16):
        t = .06 + i * b + rng.normal(0, .008)
        for dt, f, g, q in ((0, 52, 0, .16), (.30, 66, -4, .11)):
            n = N(.32)
            tt = T(n)
            fr = f * (1 + .6 * np.exp(-tt / .02))
            x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * edecay(n, q, .012)
            x = sat(x, 2.2, .25)  # chest wall: harmonics so small speakers carry it
            x += .10 * bp(rng.normal(size=n), 90, 420, 1) * edecay(n, q * .5, .006)
            m.add(fade(x, .003, .05), t + dt, g + rng.uniform(-1, .5))
    return lp(m.out(), 520, 1, True)


def player_breath(rng, dur, cycles, din, dout, scared):
    m = Mix(dur, 1)
    p = dur / cycles
    for i in range(cycles):
        t = .1 + i * p + rng.uniform(-.04, .04) * p
        a = unit(V.breath(rng, din * rng.uniform(.9, 1.1), "in", 1.0, .9 if scared else .25, .1 if scared else 0))
        b = unit(V.breath(rng, dout * rng.uniform(.9, 1.1), "out", 1.0, .95 if scared else .45))
        if scared:
            b = b * (1 - .45 * lfo(b.size, rng, 9, 0, 1))  # shaking
        m.add(a, t, -3 if scared else -5)
        m.add(b, t + din + (.05 if scared else .25), rng.uniform(-2, 0))
        if scared and rng.random() < .35:
            k = N(.12)
            m.add(unit(V.phonate(rng, .12, 135, hump(k), "@", 1.0, 1.0)), t + din + .08, -15)
        if scared and i in (4, 11):
            m.add(joint(rng, 1), t + din + dout, -22)  # swallow
    return eq(m.out(), [(80, -8), (300, 0), (5000, 0), (12000, -8)], True)


@snd(G + "player_breath_calm", "Nasal breathing at rest, 14 a minute", loop=True, level=-36, peak=-14)
def player_breath_calm(rng):
    return player_breath(rng, 30, 7, 1.4, 1.9, False)


@snd(G + "player_breath_scared", "Fast shaking mouth breathing, traces of voice, a swallow", loop=True, level=-28, peak=-6)
def player_breath_scared(rng):
    return player_breath(rng, 24, 16, .58, .72, True)


@snd(G + "player_gasp", "Sharp ingressive breath with a voiced catch", level=-24, peak=-4)
def player_gasp(rng):
    n = N(.55)
    b = unit(V.breath(rng, .55, "in", 1.0, 1)) * seg([(0, .3), (.06, 1), (.35, .8), (.55, 0)], n)
    k = N(.14)
    v = V.phonate(rng, .14, seg([(0, 190), (.14, 330)], k), hump(k), "@", 1.0, 1.2, .03)
    return J((b, 0, 0), (unit(v), .02, -11), (unit(V.breath(rng, .8, "out", 1.0, .9)) * lfo(N(.8), rng, 9, .4, 1), .85, -9))
