"""Score. One idea runs through it: a tolling motif of seven notes in 6/4,

    D5 (3)  A4 (1)  Bb4 (2) | F4 (3)  E4 (1)  C#4 (2) | D4

D minor, falling, stopping on the leading tone. The seventh note (home) is
withheld in every cue until an ending: it is the name nobody wrote down.
"""
import numpy as np

import voicebox as V
from dsp import *
from gen_footsteps import joint
from gen_interactions import iron_body
from phys import *
from registry import snd

M = "music/"
KW = dict(ch=2, level=-20, peak=-1.5, q=6, keep=True)
LOOP = dict(**KW, loop=True, turn=False)
MOTIF = [(0, 74), (3, 69), (4, 70), (6, 65), (9, 64), (10, 61), (12, 62)]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def loud(x):
    """Scale to the RMS of the loud half, so gains read as dB RMS."""
    a = np.sum(x, axis=0) if x.ndim == 2 else x
    w = np.sqrt(np.convolve(a[::16] ** 2, np.ones(600) / 600, "same"))
    return x / (np.percentile(w, 90) + 1e-9)


class Score(Mix):
    def __init__(self, dur, rng, bpm=60.0, loop=True):
        super().__init__(dur, 2, loop)
        self.r, self.q = rng, 60.0 / bpm

    def hum(self, s=.012):  # human timing
        return self.r.normal(0, s)

    def bell(self, m, beat, dur=9, g=-14, pan=0, kind="vigil", hard=.4, bus="dry", ts=.8):
        self.add(unit(bell(self.r, hz(m), dur, kind, hard, ts, .35)), beat * self.q + abs(self.hum(.004)), g + 5, pan, bus)

    def pno(self, m, beat, dur=6, g=-14, pan=-.1, vel=.45, prep="none", bus="dry", damp=None):
        self.add(unit(piano(self.r, hz(m) if m > 0 else -m, dur, vel, prep, damp)), beat * self.q + abs(self.hum()), g + 4.5 + self.r.uniform(-1, .5), pan, bus)

    def str(self, m, beat, beats, g=-24, pan=0, body=None, n=3, att=.35, rel=.4, press=.45, beta=.12, vib=(5.3, 7), bright=.45, vel=.1, noise=.012,
            width=.3, bus="dry", glide=None, trem=0.0, swell=.5, dyn=None, over=.8):
        """A section note. m may be fractional (quarter tones)."""
        d = beats * self.q + over
        k = N(d)
        body = body or ("bass" if m < 43 else "cello" if m < 57 else "viola" if m < 67 else "violin")
        e = seg([(0, 0), (d * att, 1), (d * (1 - rel), .85), (d, 0)], k, "cos") * (.75 + .25 * hump(k, swell))
        if dyn is not None:
            e = e * seg([(a * d, b) for a, b in dyn], k)
        gl = None if glide is None else seg([(a * d, b) for a, b in glide], k)
        x = bowed(self.r, hz(m), d, n, vel, press, beta, vib, 5, e, body, noise, bright, gl, trem)
        spread(self, loud(x), beat * self.q + abs(self.hum(.02)), g, pan, width, bus)

    def reed(self, m, beat, beats, g=-28, pan=0, att=.3, bus="dry", air=.05):
        """Harmonium: two free reeds a few cents apart, bellows pressure shaping the upper partials."""
        d = beats * self.q + .6
        k = N(d)
        t = T(k)
        f = hz(m)
        bel = seg([(0, 0), (d * att, 1), (d * .8, .85), (d, 0)], k, "cos") * lfo(k, self.r, .8, .8, 1)
        out = np.zeros((2, k))
        for c, det in enumerate((-2.2, 2.6)):
            ph = 2 * np.pi * np.cumsum(f * 2 ** ((det + 1.5 * (bel - 1)) / 1200) * np.ones(k)) / SR
            for h in range(1, min(26, int(9000 / f)) + 1):
                a = (1.0 if h % 2 else .7) / h ** 1.05 * (1.6 if 700 < h * f < 1500 else 1)
                out[c] += a * np.sin(h * ph + self.r.uniform(0, 6)) * bel ** (1 + .10 * h)
        nz = bp(self.r.normal(size=k), 300, 3500, 1) * bel * air
        y = np.stack([out[0] + .5 * out[1] + nz, out[1] + .5 * out[0] + nz])
        y = y / np.sqrt(np.mean(y ** 2) + 1e-12)
        self.add(fade(y, .02, .05), beat * self.q, g, pan, bus)

    def voice(self, m, beat, beats, g=-24, pan=0, v="u", scale=1.15, breathy=.6, n=3, att=.35, bus="far", glide=None, vibd=.009):
        d = beats * self.q + .8
        k = N(d)
        for i in range(n):
            f = hz(m) * 2 ** (self.r.normal(0, 7) / 1200) * (1 + vibd * np.sin(2 * np.pi * np.cumsum(5.1 + .5 * lfo(k, self.r, 1, -1, 1)) / SR + self.r.uniform(0, 6)) * np.clip(T(k) / 1.2, 0, 1)) * (1 + .004 * lfo(k, self.r, 2, -1, 1))
            if glide is not None:
                f = f * 2 ** (seg([(a * d, b) for a, b in glide], k) / 12)
            a = seg([(0, 0), (d * att, 1), (d * .7, .8), (d, 0)], k, "cos") * lfo(k, self.r, 3, .85, 1)
            x = V.phonate(self.r, d, f, a, v, scale * self.r.uniform(.96, 1.04), breathy, .006, .05)
            self.add(loud(x), beat * self.q + abs(self.hum(.03)), g - 10 * np.log10(n), pan + (0 if n == 1 else .5 * (2 * i / (n - 1) - 1)), bus)

    def rub(self, m, t, dur, g=-32, pan=0, bus="far", rough=.35):
        """Bowed bell plate (seconds, not beats)."""
        e = hump(N(dur), .5, 1.2)
        f = hz(m)
        self.add(loud(bowed_metal(self.r, [f, f * 1.0035, f * 2.007], dur, e, 7, rough)), t, g, pan, bus)

    def drum(self, beat, g=-12, f=(74, 40), pan=0, dur=.9, skin=.3, bus="dry"):
        x = J2((unit(thump(self.r, f[0], f[1], dur, dur * .6, skin, .5)), 0, 0), (unit(wood_hit(self.r, f[0] * 1.6, 1.2, 20, (.15, .02), 1.5, .5, .1)), 0, -9))
        self.add(x, beat * self.q, g, pan, bus)

    def drone(self, m, g=-22, rate=.08, pan=0, lo=.35):
        k = round(hz(m) * self.dur) / self.dur if self.loop else hz(m)
        t = T(self.n)
        x = sum(a * np.sin(2 * np.pi * round(k * h * self.dur) / self.dur * t + self.r.uniform(0, 6)) * lfo(self.n, self.r, rate, lo, 1) for h, a in ((1, 1), (2, .4), (3, .16), (4, .06)))
        self.add(x * 1.2, 0, g - 7, pan)

    def breath_bed(self, g=-44, pts=((60, -8), (200, 0), (700, -8), (2500, -20), (8000, -36))):
        for p in (-.8, .8):
            self.add(shaped_noise(self.n, self.r, list(pts)) * lfo(self.n, self.r, .12, .3, 1), 0, g, p)

    def finish(self, wet=-8, far=-3, rooms=("score", "cathedral")):
        y = self.out({"dry": (rooms[0], wet, 0), "far": (rooms[1], far, -10)})
        y = eq(y, [(25, -8), (45, -4), (80, 0), (1500, 0), (4000, 3), (9000, 5), (16000, 2)], self.loop)
        y = hp(y, 26, 2, self.loop)
        e = np.sqrt(smooth(np.sum(hp(y, 90, 1, self.loop) ** 2, 0), .35, self.loop) + 1e-12)
        r = e / np.median(e[e > e.max() * .02])
        return y * np.where(r > 1, r, 1) ** -.4  # slow bus compression above the median level


def J2(*p):
    return mixdown(*p)


def motif(s, beat, inst, tr=0, upto=6, start=0, stretch=1.0, **kw):
    """The tolling figure; upto=6 leaves the seventh note out."""
    for i, (b, m) in enumerate(MOTIF[:upto]):
        if i >= start:
            inst(m + tr, beat + b * stretch, **kw)


# ---------------------------------------------------------------------- menu
@snd(M + "mus_menu", "Main theme: Vigil Bell and prepared piano over low strings, 54 bpm 6/4; six of the motif's seven notes", **LOOP)
def mus_menu(rng):
    s = Score(120, rng, 54)
    s.drone(26, -25), s.drone(38, -33, pan=.2)
    s.breath_bed(-45)
    # low strings: Dm | Gm/Bb - A | open fifth, waiting
    for p in range(6):
        b = 18 * p
        lift = (0, 0, 1, 3, -2, -3)[p]
        s.str(38, b, 6, -25 + lift, -.2, n=4)
        s.str(45, b, 6, -29 + lift, .25)
        s.str(34, b + 6, 3.4, -25 + lift, -.2, n=4), s.str(43, b + 6, 3.4, -30 + lift, .3)
        s.str(33, b + 9, 3.2, -25 + lift, -.2, n=4), s.str(52, b + 9, 3.2, -32 + lift, .3)
        s.str(38, b + 12, 6.2, -26 + lift, -.1, n=4), s.str(45, b + 12, 6.2, -31 + lift, .25)
        if p in (1, 2, 3):
            s.str(53, b, 6, -32 + lift, .45), s.str(55, b + 6, 3, -32 + lift, .45), s.str(49, b + 9, 3, -32 + lift, .45), s.str(52, b + 12, 6, -34 + lift, .45, bright=.3)
    motif(s, 0, s.bell, g=-13, pan=.05, dur=10)
    motif(s, 18, s.bell, g=-14, pan=.05, dur=10)
    motif(s, 18 + 1, s.pno, tr=-24, g=-15, prep="bolt", vel=.5, pan=-.35, dur=7)
    motif(s, 36, s.pno, g=-12, prep="none", vel=.42, pan=-.15, dur=8)
    motif(s, 36, s.pno, tr=-12, g=-17, prep="felt", vel=.4, pan=.2, dur=5)
    for m, b, d in ((57, 37, 4), (58, 41, 2), (57, 43, 2), (55, 45, 3), (52, 48, 5)):  # cello line against it
        s.str(m, b, d, -26, .3, "cello", 1, vib=(5.4, 14), bright=.6)
    motif(s, 54, s.bell, g=-13, dur=10, hard=.5)
    motif(s, 54, s.pno, tr=-24, g=-14, prep="bolt", vel=.6, pan=-.35)
    motif(s, 54, s.pno, tr=12, g=-25, prep="felt", vel=.4, pan=.5, dur=3)
    for m in (50, 57, 62):
        s.reed(m, 54, 6, -34, (m - 57) * .08)
    for m in (50, 55, 58):
        s.reed(m, 60, 3, -34, (m - 55) * .08)
    for m in (49, 52, 57):
        s.reed(m, 63, 3, -34, (m - 55) * .08)
    motif(s, 72, s.bell, upto=3, g=-15, dur=9, hard=.3)
    motif(s, 78, s.pno, upto=6, start=3, g=-14, prep="bolt", tr=-12, vel=.4, dur=7)
    s.rub(81, 82, 16, -36, .6), s.rub(76, 90, 14, -37, -.6)
    s.bell(74, 90, g=-17, hard=.25), s.bell(69, 93, g=-19, hard=.2)
    s.pno(38, 96, g=-15, prep="bolt", vel=.4, dur=8), s.pno(61, 100, g=-20, prep="felt")
    return s.finish(-7)


# --------------------------------------------------------------- exploration
@snd(M + "mus_night1", "First night: muted piano fragments, solo cello, harmonium breath; space around every note", **{**LOOP, "level": -21})
def mus_night1(rng):
    s = Score(128, rng, 60)
    s.drone(38, -31), s.drone(33, -33, pan=-.3), s.breath_bed(-42)
    ch = [((38, 45, 53), 0), ((34, 46, 53), 16), ((31, 46, 50), 32), ((33, 45, 52), 48), ((38, 45, 52), 64), ((41, 48, 57), 80), ((34, 41, 50), 96), ((33, 45, 49), 112)]
    for ms, b in ch:
        for i, m in enumerate(ms):
            s.str(m, b + i * 1.5, 13.5 - i, -28 - 2 * i, (-.3, .3, 0)[i], att=.4, press=.4, bright=.3)
    for b, notes in ((3, ((74, 0), (69, 3))), (13, ((70, 0),)), (22, ((65, 0), (64, 3), (61, 4))), (37, ((62 + 12, 0), (69, 2.5), (67, 3.5))), (53, ((64, 0), (61, 1.5))),
                     (67, ((74, 0), (69, 3), (70, 4))), (83, ((72, 0), (69, 2), (65, 3))), (99, ((65, 0), (62, 1), (58, 3))), (115, ((64, 0), (61, 3)))):
        for m, o in notes:
            s.pno(m, b + o, g=-13, prep="felt", vel=.45, pan=-.25, dur=4)
            s.pno(m - 12, b + o + .02, g=-24, vel=.3, pan=.2, dur=7)
    for m, b, d in ((57, 8, 4), (58, 12, 5), (55, 40, 5), (53, 45, 3), (52, 70, 6), (57, 86, 5), (58, 91, 3), (53, 104, 7), (52, 119, 6)):
        s.str(m, b, d, -29.5, .35, "cello", 1, vib=(5, 12), bright=.55, press=.4)
    for m, b in ((62, 28), (57, 28.5), (61, 60), (64, 60.5), (60, 88), (57, 124)):
        s.reed(m, b, 7, -37, .3 if m > 60 else -.3)
    s.bell(50, 0, 12, -22, 0, "funeral", .3, "far"), s.bell(50, 64, 12, -23, 0, "funeral", .3, "far")
    s.rub(86, 44, 16, -39, .7), s.rub(81, 104, 18, -39, -.7)
    return s.finish(-6)


@snd(M + "mus_night2", "Later nights: 5/4 rubber-muted piano figure, quarter-tone strings, the motif out of step with itself", **{**LOOP, "level": -20.5})
def mus_night2(rng):
    s = Score(120, rng, 75)  # 150 beats = 30 bars of 5
    s.drone(26, -26), s.drone(26.6, -31, pan=.4), s.breath_bed(-44)
    for bar in range(30):
        b = bar * 5
        if bar % 10 in (8, 9):
            continue
        lev = -19 + 2.5 * np.sin(np.pi * (bar % 10) / 8)
        for o, m in ((0, 38), (1.5, 45), (2.5, 39), (3.5, 38), (4.25, 50)):
            if rng.random() < .9:
                s.pno(m, b + o, 1.6, lev + rng.uniform(-3, 0), (-.4, .1, -.2, .3, .5)[int(o)], .5, "rubber")
    for b, ms in ((0, (38, 45.5, 51)), (20, (34, 45, 52.5)), (40, (36.5, 43, 51)), (55, (33, 44.5, 52)), (75, (38, 46.5, 50.5)), (95, (31, 43, 49.5)), (110, (32, 44, 51.5)), (130, (33, 45.5, 49))):
        for i, m in enumerate(ms):
            s.str(m, b + i, 19 - 2 * i, -28 - i, (-.4, .5, .1)[i], press=.6, beta=(.12, .07, .06)[i], bright=.6, vib=(4, 3), noise=.02)
    motif(s, 12, s.bell, g=-19, hard=.35, stretch=1.25, pan=.4, dur=8, bus="far")
    motif(s, 13.5, s.pno, tr=-12, g=-17, prep="bolt", stretch=1.25, vel=.5, pan=-.4)
    motif(s, 62, s.pno, tr=-11, g=-17, prep="bolt", stretch=1.667, vel=.55, pan=-.3)
    motif(s, 87, s.bell, tr=-1, upto=5, g=-20, hard=.3, stretch=1.25, pan=.5, bus="far", dur=8)
    for m, b, gl in ((81, 30, -1), (80, 33, .7), (86, 70, -2), (85, 72, 1), (79, 112, .5), (78, 114, -1.2)):
        s.str(m, b, 14, -33, (-.7, .7)[b % 2], "violin", 2, press=.7, beta=.13, bright=.8, vib=(6, 4), glide=[(0, 0), (1, gl)], bus="far", noise=.03)
    for b in (44, 47, 48.5, 102, 105, 143, 146):
        s.add(unit(wood_hit(rng, rng.uniform(140, 260), ms=1.5)), b * s.q, -23, rng.uniform(-.8, .8), "far")
    return s.finish(-7)


@snd(M + "mus_tension", "No melody: breathing clusters, high bowed glass, low prepared strings at uneven intervals", **{**LOOP, "level": -21})
def mus_tension(rng):
    s = Score(100, rng, 60)
    s.drone(26, -23, .12), s.drone(27, -27, .15, .3), s.breath_bed(-40)
    for k in range(10):
        b = k * 10
        root = (50, 50, 51, 49, 50, 52, 51, 49, 48, 49)[k]
        for i, o in enumerate((0, 1, 2.5, 6, 7.5)):
            s.str(root + o, b + .4 * i, 9.6, -33 + 3 * np.sin(np.pi * k / 9), -.8 + .4 * i, n=2, press=.7, beta=.06, bright=.65, vib=(4, 2), noise=.03, swell=.6, att=.55, rel=.3)
    t = 0
    for b in (2, 13.5, 21, 34, 41.5, 45, 58, 66.5, 78, 82, 91):
        s.pno((26, 27, 26, 31, 26, 27, 25, 26, 30, 26, 27)[t], b, 9, -13, (-.3, .3)[t % 2], .6, "bolt")
        s.drum(b, -20, (60, 34), 0, 1.2, 0)
        t += 1
    for i, (m, tt) in enumerate(((93, 5), (92, 22), (95, 40), (91.5, 57), (94, 74), (89, 86))):
        s.rub(m, tt, 15, -34, (-.7, .7)[i % 2], "far", .5)
    for b, m in ((27, 87), (52, 89), (71, 86)):
        s.str(m, b, 11, -35, .5 if m < 88 else -.5, "violin", 3, press=.8, beta=.14, bright=.9, glide=[(0, 0), (.6, -1.5), (1, 1)], bus="far", noise=.04)
    for k in range(16):
        s.add(unit(wood_hit(rng, rng.uniform(300, 700), t=(.05, .01), ms=.5)), rng.uniform(0, 100), rng.uniform(-36, -28), rng.uniform(-.9, .9), "far")
    return s.finish(-6)


@snd(M + "mus_stalk", "She is walking: dragging two-note bass at 46 bpm, cloth, joints, strings that lean in and stop", **{**LOOP, "level": -20})
def mus_stalk(rng):
    s = Score(4 * 24 * 60 / 46, rng, 46)  # 96 beats
    s.drone(25, -25, .1), s.breath_bed(-42)
    for bar in range(24):
        b = bar * 4
        s.pno(25 if bar % 6 != 5 else 28, b, 6, -13, -.2, .6, "bolt"), s.drum(b, -13, (66, 35), 0, 1.2, .1)
        s.str(25 if bar % 6 != 5 else 28, b, 1.7, -23, 0, n=4, press=.8, att=.1, bright=.6, noise=.03, over=.3)
        o = 1.62 + rng.uniform(-.05, .05)  # the second foot comes late
        s.pno(26, b + o, 4, -18, .25, .45, "bolt"), s.drum(b + o, -19, (58, 36), .2, .9, 0)
        s.add(cloth(rng, 1.1, wet=.7), (b + o - .5) * s.q, -29, .35)
        if bar % 3 == 1:
            for j in range(rng.integers(2, 5)):
                s.add(joint(rng), (b + 2.9 + .13 * j) * s.q, -27 - 2 * j, rng.uniform(-.6, .6), "far")
    for k, b in enumerate((6, 22, 38, 54, 70, 84)):  # crescendo that is cut off
        for i, o in enumerate((0, 1, 6.5, 13)):
            s.str((56, 57, 56, 58, 59, 57)[k] + o, b, 7.5, -29, -.7 + .45 * i, n=2, press=.75, beta=.08, bright=.8, att=.9, rel=.02, trem=(0, 9)[k % 2], over=.05, noise=.04, vib=(5, 3))
    motif(s, 45, s.bell, tr=-24, g=-24, kind="funeral", stretch=1.3, upto=3, hard=.4, bus="far", dur=10)
    motif(s, 62, s.bell, tr=-24, g=-24, kind="funeral", stretch=1.3, start=3, upto=6, hard=.4, bus="far", dur=10)
    for t, m in ((12, 83), (60, 84.5), (98, 82)):
        s.rub(m, t, 16, -35, .6 if m > 83 else -.6)
    return s.finish(-7)


@snd(M + "mus_chase", "7/8 at 292 eighths a minute: spiccato basses, prepared piano, frame drums, string shrieks, motif in the bass", **{**LOOP, "level": -17.5, "peak": -1.2})
def mus_chase(rng):
    bars = 64
    s = Score(bars * 7 * 60 / 292, rng, 292)  # beat = eighth
    s.drone(26, -26, .3)
    cache = {}
    def spic(m, b, g, pan):
        k = (m, int(rng.integers(0, 3)))
        if k not in cache:
            d = .34
            e = seg([(0, 0), (.012, 1), (.09, .6), (d, 0)], N(d))
            x = bowed(rng, hz(m), d, 4, .16, .82, .1, (5, 0), 9, e, "bass" if m < 43 else "cello", .04, .8)
            cache[k] = x / np.abs(x.sum(0)).max() * 3
        spread(s, cache[k], b * s.q + abs(rng.normal(0, .004)), g, pan, .4)
    root = [38, 38, 39, 38, 36, 36, 37, 33]
    for bar in range(bars):
        b = bar * 7
        sec = bar // 16
        r = root[(bar // 2) % 8]
        thin = 24 <= bar < 28 or bar >= 60
        for o in range(7):
            acc = o in (0, 3, 5)
            if thin and not acc:
                continue
            m = r + (12 if o == 4 and bar % 2 else 0) + (1 if o == 6 else 0)
            spic(m, b + o, -11 if acc else -17, -.25)
            if sec in (1, 3) and acc:
                spic(m + 12, b + o, -16, .35)
        for o, g in ((0, -7), (3, -12), (5, -10)):
            if not (thin and o):
                s.drum(b + o, g, (92, 48) if o else (78, 38), (-.3, .3, .1)[o // 2 if o < 5 else 2], .5, .5)
        if bar % 2 == 0:
            s.pno(r - 12, b, 1.8, -10, 0, .85, "bolt")
        if sec >= 1 and not thin:
            for o in (1, 2, 4, 6):
                s.add(unit(wood_hit(rng, 420 if o % 2 else 330, t=(.04, .01), ms=.4)), (b + o) * s.q, -24 + rng.uniform(-3, 1), .6 if o % 2 else -.6)
        if bar % 8 == 7:
            s.add(iron_body(rng, 105, 2.2, (1.8, .2), .6), (b + 5) * s.q, -12, .4)
    for bar0, tr in ((8, -36), (32, -36), (48, -24)):  # motif, one beat = two eighths and a bit
        for i, (o, m) in enumerate(MOTIF[:6]):
            nx = MOTIF[i + 1][0] if i < 5 else 14
            s.str(m + tr, bar0 * 7 + o * 7 / 1.5, (nx - o) * 7 / 1.5, -17, .1, n=4, press=.85, att=.05, rel=.2, bright=.85, vel=.15, noise=.03)
            s.bell(m + tr + 12, bar0 * 7 + o * 7 / 1.5, 4, -15, -.2, "funeral", .7, ts=.35)
    for bar, m, gl in ((4, 82, 2), (12, 83, -3), (20, 84, 4), (28, 80, 7), (36, 85, -4), (44, 83, 5), (52, 86, -5), (58, 82, 9)):
        for i in range(3):
            s.str(m + i * 1.1, bar * 7, 16, -26, -.7 + .7 * i, "violin", 1, press=.85, beta=.14, bright=.9, att=.6, rel=.05, glide=[(0, 0), (.7, gl * .5), (1, gl)], trem=11 if bar % 8 else 0, noise=.05)
    for bar in (24, 60):  # gap: her breath
        s.add(unit(V.breath(rng, 1.6, "in", 1.0, 1, .5)), bar * 7 * s.q + .3, -14, 0)
    return s.finish(-12)


@snd(M + "mus_encounter", "Face to face: choir of the dead in semitone clusters, reversed bells, slow bass drum, tremolo strings", **{**LOOP, "level": -19})
def mus_encounter(rng):
    s = Score(112, rng, 60)
    s.drone(26, -22, .1), s.drone(32, -29, .12, -.3), s.breath_bed(-41)
    for k in range(7):
        b = k * 16
        for i, o in enumerate(((62, 63, 69), (61, 62, 68), (65, 66, 70), (62, 63, 69), (60, 61, 67), (58, 59, 65), (61, 62, 64))[k]):
            s.voice(o, b + i * .8, 12, -25, (-.4, .4, 0)[i], ("u", "o", "a")[(k + i) % 3], breathy=.9, n=2)
            s.str(o - 12, b + i, 13, -30, (.5, -.5, 0)[i], n=2, trem=8 + i, press=.65, beta=.08, bright=.6, noise=.03)
        s.drum(b, -10, (62, 31), 0, 1.8, .1), s.drum(b + 6, -16, (62, 33), 0, 1.4, 0), s.drum(b + 7, -14, (62, 33), 0, 1.4, 0)
        s.pno(26, b, 9, -13, -.2, .75, "bolt")
        m = MOTIF[k % 6][1]  # reversed toll swelling into each downbeat
        w = verb(unit(bell(rng, hz(m - 12), 4, "church", .5, .5)), "cathedral", -5)[:N(4)]
        s.add(fade(w, .001, 1)[::-1] * np.linspace(0, 1, N(4)) ** 1.5, b * s.q - 4, -15, (-.4, .4)[k % 2])
        s.bell(m - 12, b, 9, -20, (.4, -.4)[k % 2], "church", .5, "far")
    for m, b, gl in ((74, 24, [(0, 0), (.3, 1), (1, -5)]), (73, 72, [(0, -2), (.4, 1), (1, -4)]), (77, 100, [(0, 0), (.5, -1), (1, -8)])):
        s.voice(m, b, 8, -24, .1, "a", 1.18, .7, 1, .25, "far", gl, .016)
    for i, m in enumerate((86, 87, 92, 93)):
        s.rub(m, 10 + 26 * i, 20, -36, (-.7, .7)[i % 2], "far", .55)
    return s.finish(-7)


@snd(M + "mus_ritual", "A toll every six beats; each pass of the chant adds one note of the motif, never the seventh", **{**LOOP, "level": -20})
def mus_ritual(rng):
    s = Score(144, rng, 60)
    s.drone(26, -26), s.drone(33, -31, pan=.3), s.breath_bed(-44)
    for b in range(0, 144, 6):
        s.bell(38, b, 14, -17, 0, "funeral", .35, ts=.7)
        if b % 12 == 0:
            s.drum(b, -17, (58, 33), 0, 1.6, 0)
    for p in range(6):
        b = p * 24
        for m in (38, 45):
            s.voice(m, b + .5, 23, -26, -.2 if m == 38 else .2, "o", .97, .25, 3, .12, "dry", vibd=.004)
        s.reed(50, b, 12, -36, -.3), s.reed(57, b, 12, -37, .3), s.reed((50, 50, 49, 50, 48, 49)[p], b + 12, 12, -36, -.3), s.reed((57, 58, 57, 55, 57, 52)[p], b + 12, 12, -37, .3)
        motif(s, b + 3, s.bell, upto=p + 1, g=-15, hard=.4, dur=10, pan=.1)
        for i, (o, m) in enumerate(MOTIF[:p + 1]):
            nx = MOTIF[i + 1][0] - o if i < p else 5
            s.voice(m - 12, b + 3 + o, nx, -24, .1, ("u", "o", "a")[i % 3], 1.05, .4, 3, .2, "far")
        if p >= 3:
            for o, m in ((0, 50), (6, 46), (12, 45), (18, 45)):
                s.str(m, b + o, 6, -29 + p - 3, .3, n=3), s.str(m - 12, b + o, 6, -28 + p - 3, -.3, n=3)
    s.rub(88, 60, 22, -38, .6), s.rub(85, 118, 20, -37, -.6)
    return s.finish(-6)


# ------------------------------------------------------------- one-way cues
@snd(M + "mus_opening", "75 s for the opening film: rain-dark drone, harmonium, solo cello stating the theme, full strings, two bell notes and a cut to the unresolved tone", **KW)
def mus_opening(rng):
    s = Score(75, rng, 58, False)
    n = s.n
    g = seg([(0, 0), (6, 1), (64, 1), (70, 0), (75, 0)], n)
    s.breath_bed(-40)
    s.drone(26, -24), s.drone(38, -33)
    for k in s.bus:
        s.bus[k] *= g
    q = lambda sec: sec / s.q
    s.bell(38, q(.8), 14, -18, 0, "funeral", .3, "far")
    for m, a, d in ((38, 3, 14), (45, 6, 11), (34, 17, 9), (41, 18, 8), (33, 26, 8), (40, 27, 7)):
        s.str(m, q(a), q(d), -26, -.3 if m < 40 else .3, n=4)
    for ms, a, d in (((50, 57), 9, 8), ((50, 58), 17, 8.5), ((49, 57), 26, 7.5)):
        for m in ms:
            s.reed(m, q(a), q(d), -33, .25 if m > 52 else -.25)
    t0 = 13.0  # cello, one octave down, slow
    b = 1.15
    for i, (o, m) in enumerate(MOTIF[:6]):
        nx = (MOTIF[i + 1][0] if i < 5 else 14.5) - o
        s.str(m - 12, q(t0 + o * b), q(nx * b), -20, .1, "cello", 1, vib=(5.3, 15), bright=.65, press=.45, att=.18, rel=.25)
    for m, a in ((74, 7), (69, 10.4), (61, 28.5)):
        s.pno(m, q(a), 5, -17, -.3, .35, "felt")
    # second statement, full
    t1 = 33.5
    b = 1.28
    for ms, o, d in (((26, 38, 45, 53, 57), 0, 6), ((34, 41, 50, 53, 58), 6, 3), ((33, 45, 49, 52, 55), 9, 5)):
        for i, m in enumerate(ms):
            s.str(m, q(t1 + o * b), q(d * b), -24 + o * .35, (-.4, -.2, .2, .4, 0)[i], n=4, vib=(5.3, 11), bright=.6)
    for i, (o, m) in enumerate(MOTIF[:6]):
        nx = (MOTIF[i + 1][0] if i < 5 else 14) - o
        s.str(m, q(t1 + o * b), q(nx * b), -20 + o * .3, 0, "violin", 4, vib=(5.6, 13), bright=.6, att=.15, rel=.2)
        s.bell(m, q(t1 + o * b), 7, -19 + o * .3, .2, hard=.45)
        s.drum(q(t1 + o * b), -20 + o * .6, (66, 35), 0, 1.4, .1)
    for i in range(3):
        s.str(80 + i * 1.05, q(44), q(8), -30, -.6 + .6 * i, "violin", 2, press=.7, beta=.13, bright=.9, att=.9, rel=.02, trem=10, over=.05, noise=.04)
    s.drum(q(52.2), -6, (84, 30), 0, 3, .3)
    s.pno(26, q(52.2), 12, -10, 0, .9, "bolt")
    s.bell(74, q(56.5), 14, -11, 0, hard=.45), s.bell(69, q(60), 13, -13, 0, hard=.35)
    s.bell(61, q(64.2), 10, -15, 0, hard=.3)
    s.rub(85, 58, 13, -35, .5)
    s.str(37, q(63.8), q(8), -28, 0, n=4, att=.3, rel=.5)
    return fade(s.finish(-6), .5, 4)


@snd(M + "mus_ending_good", "90 s: the motif's seventh note finally sounds; D minor turns to major, strings, choir, bell at rest", **KW)
def mus_ending_good(rng):
    s = Score(90, rng, 60, False)
    s.breath_bed(-46)
    for k in s.bus:
        s.bus[k] *= seg([(0, 0), (4, 1), (76, 1), (89, 0), (90, 0)], s.n)
    b = 1.12
    # first: alone, on muted piano. The pause before the seventh is held.
    for i, (o, m) in enumerate(MOTIF[:6]):
        s.pno(m, 2 + o * b, 6, -11, -.1, .42, "felt"), s.pno(m - 12, 2 + o * b, 7, -20, .15, .3)
    s.str(38, 2, 6 * b, -29, -.2), s.str(45, 2, 6 * b, -32, .2)
    s.str(34, 2 + 6 * b, 3 * b, -29, -.2), s.str(33, 2 + 9 * b, 5 * b, -29, -.2), s.str(52, 2 + 9 * b, 5 * b, -33, .3)
    h = 2 + 15 * b  # three beats late
    s.bell(62, h, 14, -9, 0, hard=.35), s.pno(62, h, 9, -11, -.1, .5), s.pno(50, h, 9, -14, .1, .45), s.pno(38, h, 10, -15, 0, .45)
    for i, m in enumerate((38, 45, 50, 54, 57, 62)):
        s.str(m, h + .15 * i, 9, -24 - .6 * i, -.5 + .2 * i, n=4, att=.45, vib=(5.2, 9))
    # second: everybody
    t1 = h + 9.5
    b = 1.2
    harm = [((26, 38, 45, 53, 57, 62), 0, 3), ((34, 41, 50, 58, 62), 3, 3), ((31, 43, 50, 58, 62), 6, 3), ((33, 45, 52, 57, 61), 9, 3.2), ((26, 38, 50, 54, 57, 66), 12.4, 8)]
    for ms, o, d in harm:
        for i, m in enumerate(ms):
            s.str(m, t1 + o * b, d * b, -24 + o * .25, -.6 + 1.2 * i / 5, n=4, vib=(5.3, 11), bright=.55, att=.2, rel=.2)
        for m in ms[-3:]:
            s.voice(m, t1 + o * b, d * b, -28 + o * .25, 0, "u" if o < 9 else "a", breathy=.5, n=3)
    for i, (o, m) in enumerate(MOTIF):
        o2 = o + (.4 if i == 6 else 0)
        nx = (MOTIF[i + 1][0] if i < 6 else 20) - o
        s.str(m + (12 if i == 6 else 0), t1 + o2 * b, nx * b, -20 + .25 * o, 0, "violin", 5, vib=(5.7, 14), bright=.6, att=.15, rel=.25)
        s.bell(m, t1 + o2 * b, 10, -14 + (4 if i == 6 else 0), .1, hard=.42), s.pno(m - 12, t1 + o2 * b, 6, -16, -.3, .5)
    # rest: the figure turned upward, thinning
    t2 = t1 + 21.5 * b
    for o, m in ((0, 62), (2, 66), (3, 69), (5, 74), (8, 69), (9, 66), (11, 62)):
        s.pno(m, t2 + o * 1.1, 7, -14 - o * .35, -.1, .36, "felt")
    for m, o, d in ((38, 0, 13), (45, 0, 13), (54, 1, 11), (57, 2, 11), (43, 13, 0.1)):
        if d > 1:
            s.str(m, t2 + o, d, -29, .2 if m > 45 else -.2, n=3, att=.3, rel=.6)
    s.bell(74, t2 + 14, 14, -15, 0, hard=.3)
    return fade(s.finish(-6), .3, 6)


@snd(M + "mus_ending_bad", "70 s: the motif cannot leave its sixth note; it tolls, sinks out of tune, and the room is closed", **KW)
def mus_ending_bad(rng):
    s = Score(70, rng, 60, False)
    s.breath_bed(-42), s.drone(26, -23), s.drone(25, -27, pan=.3)
    for k in s.bus:
        s.bus[k] *= seg([(0, 0), (5, 1), (57, 1), (58.2, 0), (70, 0)], s.n)
    b = 1.15
    motif(s, 1.5, s.bell, g=-13, stretch=b, hard=.42, dur=9), motif(s, 1.5, s.pno, tr=-12, g=-17, stretch=b, prep="bolt", vel=.5, pan=-.3)
    for m, o, d in ((38, 1, 8), (45, 1, 8), (34, 8.4, 4), (33, 12, 7), (49, 12, 7)):
        s.str(m, o, d, -26, .3 if m > 40 else -.3, n=4)
    t, gap = 17.5, 4.2
    k = 0
    while t < 55:  # C sharp, over and over, each toll lower
        s.bell(61 - .13 * k, t, 7, -14 + .35 * k, (-.2, .2)[k % 2], "church" if k > 3 else "vigil", .4 + .03 * k), s.pno(37 - .13 * k, t, 6, -15 + .3 * k, 0, .6, "bolt")
        s.drum(t, -17 + .7 * k, (64, 33), 0, 1.4, .1)
        t += gap
        gap *= .90
        k += 1
    for i, o in enumerate((0, 1, 2, 6, 7, 13)):
        s.str(49 + o, 22 + i * 3, 34 - i * 3, -30, -.8 + .32 * i, n=2, press=.7, beta=.08, bright=.7, att=.85, rel=.015, glide=[(0, 0), (.5, 0), (1, (-1) ** i * (1 + .3 * i))], over=.05, noise=.03, vib=(5, 4))
        if i < 4:
            s.voice(61 + o, 36 + i, 20 - i, -27, -.5 + .3 * i, "a", breathy=.8, n=2, att=.8, glide=[(0, 0), (1, -1.5)])
    s.drum(57.2, -3, (90, 27), 0, 3.5, .4), s.add(iron_body(rng, 64, 6, (4, .3), .8), 57.2, -9, 0)
    s.add(unit(wood_hit(rng, 60, 2.2, 40, (.5, .03), 1.5, 1.2, .3)), 57.2, -5)
    for i, (t, g) in enumerate(((59.6, -15), (60.9, -17), (62.6, -20), (65.0, -24))):  # a heart, slowing
        s.drum(t, g, (56, 44), 0, .5, 0), s.drum(t + .31, g - 5, (64, 50), 0, .4, 0)
    s.bell(61 - 1.3, 61.5, 9, -24, 0, "funeral", .25, "far")
    return fade(s.finish(-6), .3, 2)


@snd(M + "mus_ending_secret", "100 s: her birth name. The motif becomes a lullaby in 3/4 for humming voice, muted piano and strings, answered by its own mirror", **KW)
def mus_ending_secret(rng):
    s = Score(100, rng, 66, False)
    s.breath_bed(-47)
    for k in s.bus:
        s.bus[k] *= seg([(0, 0), (4, 1), (86, 1), (99, 0), (100, 0)], s.n)
    # accompaniment, 3/4, bar chords
    bars = ["d", "d", "g", "a", "d", "f", "g", "a", "D", "b", "G", "A", "D", "b", "G", "Asus", "A", "D", "D", "G6", "D", "G6", "D", "D"]
    C = {"d": (38, 57, 62, 65), "g": (43, 55, 58, 62), "a": (45, 55, 57, 61), "f": (41, 57, 60, 65), "D": (38, 57, 62, 66), "b": (47, 57, 62, 66), "G": (43, 55, 59, 62), "A": (45, 57, 61, 64), "Asus": (45, 57, 62, 64), "G6": (43, 55, 59, 64)}
    o0 = 5
    for i, c in enumerate(bars):
        b = o0 + i * 4.0 * .97
        r = C[c]
        fall = -3 if i < 4 else 0 if i < 17 else -(i - 16) * 1.0
        s.pno(r[0], b, 6, -17 + fall, -.2, .4)
        for j, o in enumerate((1.3, 2.6)):
            s.pno(r[1 + j], b + o * .97, 3, -20 + fall, .1 + .1 * j, .35, "felt")
            s.pno(r[2 + j], b + o * .97 + .03, 3, -21 + fall, .2, .33, "felt")
        if i >= 8:
            for j, m in enumerate(r):
                s.str(m, b, 3.88, -31 + min(i - 8, 5) * .8 + fall, -.5 + .33 * j, n=3, vib=(5.2, 10), att=.25, rel=.25)
    u = 4.0 * .97 / 3
    mel1 = [(0, 74, 3), (3, 69, 1), (4, 70, 2), (6, 65, 3), (9, 64, 1), (10, 61, 2), (12, 62, 6)]  # complete at once: she knows it
    for o, m, d in mel1:
        s.voice(m, o0 + (6 + o) * u, d * u, -20, .05, "u", 1.13, .45, 1, .2, "dry", vibd=.011)
    mirror = [(0, 62, 3), (3, 67, 1), (4, 66, 2), (6, 71, 3), (9, 73, 1), (10, 76, 2), (12, 74, 6), (18, 73, 1.5), (19.5, 71, 1.5), (21, 69, 3), (24, 74, 6)]
    for o, m, d in mirror:
        s.voice(m, o0 + (27 + o) * u, d * u, -20, .05, "o" if o < 12 else "a", 1.13, .4, 1, .2, "dry", vibd=.012)
        s.str(m, o0 + (27 + o) * u, d * u, -25, -.2, "violin", 3, vib=(5.5, 12), bright=.5, att=.2)
        if o >= 6:
            s.voice(m - 12, o0 + (27 + o) * u, d * u, -27, .3, "u", 1.1, .6, 3)
    for o, m in ((12, 62), (33, 74), (39, 74), (51, 74), (57, 69), (60, 66), (63, 62)):
        s.bell(m, o0 + (o if o != 12 else 18) * u, 12, -16, .1, hard=.35)
    s.bell(74, 87, 14, -14, 0, hard=.35), s.bell(81, 90.5, 11, -19, .2, hard=.3)
    return fade(s.finish(-6), .3, 5)


@snd(M + "mus_credits", "Theme in full, 6/4 at 60 bpm: seven notes every time; piano, bell, strings, harmonium in rotation", **LOOP)
def mus_credits(rng):
    s = Score(144, rng, 60)  # 8 phrases of 18
    s.drone(26, -30), s.breath_bed(-46)
    H = {0: [((38, 45, 53, 57), 0, 6), ((34, 46, 53, 62), 6, 3), ((33, 45, 52, 55), 9, 3), ((38, 45, 50, 53), 12, 6)],
         1: [((38, 45, 53, 57), 0, 3), ((41, 48, 53, 60), 3, 3), ((34, 46, 50, 58), 6, 3), ((33, 45, 49, 52), 9, 3), ((38, 45, 50, 57), 12, 6)],
         2: [((43, 50, 58, 62), 0, 6), ((41, 48, 57, 60), 6, 3), ((40, 46, 55, 61), 9, 3), ((38, 45, 54, 57), 12, 6)]}
    plan = [(0, "p"), (0, "pb"), (1, "ps"), (1, "sb"), (2, "sc"), (2, "scb"), (1, "psb"), (0, "bf")]
    for p, (h, who) in enumerate(plan):
        b = 18 * p
        lv = (-4, -2, 0, 1, 1, 2, 0, -4)[p]
        for ms, o, d in H[h]:
            for i, m in enumerate(ms):
                s.str(m, b + o, d, -28 + lv, -.5 + .33 * i, n=3, vib=(5.2, 9), att=.22, rel=.22)
            if "f" in who or p in (2, 6):
                for m in ms[1:]:
                    s.reed(m, b + o, d, -37, 0)
            if "p" in who:
                for j in range(int(d)):
                    s.pno(ms[(j % 3) + 1], b + o + j + .5, 3, -23, .3, .35, "felt")
        for i, (o, m) in enumerate(MOTIF):
            d = (MOTIF[i + 1][0] if i < 6 else 17) - o
            if "p" in who:
                s.pno(m, b + o, 7, -12, -.15, .48), s.pno(m - 24, b + o, 6, -20, -.3, .45, "bolt")
            if "b" in who:
                s.bell(m, b + o, 10, -15, .1, hard=.4)
            if "s" in who:
                s.str(m, b + o, d, -21 + lv, 0, "violin", 4, vib=(5.6, 13), bright=.6, att=.14, rel=.2)
            if "c" in who:
                s.voice(m, b + o, d, -26, 0, ("u", "o", "a")[i % 3], breathy=.5, n=3)
            if "f" in who:
                s.pno(m, b + o, 5, -13, -.1, .4, "felt")
    return s.finish(-7)
