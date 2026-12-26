"""Subtitled dialogue: unintelligible, speech-paced murmurs through period devices."""
import numpy as np

import voicebox as V
from dsp import *
from gen_interactions import crackly
from phys import *
from registry import snd

O = "voice/"
# Lengths follow the subtitle each file is played with (scripts/gameplay/nights): the voice stops just before the text does.


def mu(x, bits=8):
    m = 255.0
    y = np.sign(x) * np.log1p(m * np.abs(np.clip(x, -1, 1))) / np.log1p(m)
    q = 2 ** (bits - 1)
    y = np.round(y * q) / q
    return np.sign(y) * np.expm1(np.abs(y) * np.log1p(m)) / m


def level(x, amt=.55):
    """Slow compressor: speech recorded by a cheap device sits forward."""
    e = np.sqrt(smooth(x * x, .05) + 1e-8)
    return x * (e / e.max() + .02) ** (-amt)


@snd(O + "voice_phone", "Formant murmur of a woman on a subscriber line: carbon mic, 300-3400 Hz, mu-law steps, line crackle", 6, level=-23, peak=-3)
def voice_phone(rng, i):
    d = (3.9, 4.1, 4.6, 7.2, 5.0, 4.6)[i]
    x = V.speech(rng, d, 178, 1.0, 4.0, 1.15, .2, .35, .008)
    x = unit(level(x))
    x = sat(x + .15 * x ** 2, 1.8)
    x = bp(bp(x, 310, 3300, 3), 310, 3300, 2)
    x = peak_eq(x, 1100, 1.2, 4)
    n = x.size
    x = unit(x) + .035 * bp(rng.normal(size=n), 350, 3200) + .10 * unit(crackly(rng, n, 80)) + .003 * np.sin(2 * np.pi * 180 * T(n))
    return fade(mu(unit(x), 7), .03, .06)


@snd(O + "voice_intercom", "Murmur through a 1970s intercom: overdriven small speaker, hum, gated noise", 4, level=-23, peak=-3)
def voice_intercom(rng, i):
    d = (3.3, 3.8, 3.3, 6.4)[i]
    fem = i % 2 == 0
    x = V.speech(rng, d, 172 if fem else 104, .9, 4.0, 1.15 if fem else 1.0, .18, .35)
    x = sat(unit(level(x, .65)), 4.5)
    n = x.size
    x = x + .06 * bp(rng.normal(size=n), 500, 4000) + .05 * np.clip(np.sin(2 * np.pi * 120 * T(n)), .4, 1)
    x = bp(x, 420, 3900, 2)
    x = peak_eq(peak_eq(x, 1150, 2.2, 8), 2300, 3, 4)
    k = metal_hit(rng, 1500, 9, 6, (.03, .01), .15, .1, .2)
    x = unit(x)
    x[:k.size] += .4 * unit(k)
    return verb(x, "corridor", -15)


@snd(O + "voice_tape_pruitt", "Walter Pruitt, tired: low creaky murmur, tremor, long pauses, on a worn cassette (wow, flutter, hiss, dropouts)", 6, level=-23, peak=-3, q=5)
def voice_tape_pruitt(rng, i):
    d = (4.2, 4.7, 5.6, 6.6, 7.1, 6.6)[i]
    x = V.speech(rng, d, (101, 97, 104, 95, 92, 88)[i], .75, (3.5, 3.4, 3.6, 3.3, 3.2, 3.0)[i], .97, .26, .4, .012, .45, tilt=5, pause=(.45, 1.1))
    n = x.size
    if i in (1, 4, 5):  # a breath he does not hide
        b = unit(V.breath(rng, .8, "in", 1.0, .8, .2)) * .22 * np.abs(x).max()
        x[:b.size] += b * .8
    w = 1 + .006 * np.sin(2 * np.pi * .55 * T(n) + rng.uniform(0, 6)) + .0035 * np.sin(2 * np.pi * 1.6 * T(n)) + .0018 * lfo(n, rng, 11, -1, 1)
    x = warp(unit(level(x, .4)), w)
    x = verb(x, "small", -13, 0, tail=False)
    x = sat(x, 1.7)
    x = eq(x, [(60, -20), (130, -5), (250, 0), (1500, 1), (3500, -2), (6000, -11), (10000, -34)])
    x = x * (1 - .5 * lfo(n, rng, 3, 0, 1) ** 6)  # oxide dropouts
    hiss = shaped_noise(n, rng, [(80, -26), (600, -16), (2500, -5), (5500, 0), (10000, -5), (14000, -26)])
    ru = shaped_noise(n, rng, [(30, 0), (100, -5), (220, -26)])
    return fade(unit(x) + .022 * hiss + .012 * ru, .08, .15)


@snd(O + "voice_crane", "Mrs. Crane in the room: older woman's measured murmur, slight tremor, office reflections", 5, level=-23, peak=-3)
def voice_crane(rng, i):
    d = (3.7, 5.8, 5.7, 3.6, 5.2)[i]
    x = V.speech(rng, d, (186, 180, 194, 176, 183)[i], .95, 3.7, 1.13, .28, .4, .011, .15, tilt=6, pause=(.3, .8))
    x = eq(unit(level(x, .3)), [(80, -14), (180, 0), (2500, 0), (4500, -7), (9000, -16)])
    return verb(x, "office", -10)
