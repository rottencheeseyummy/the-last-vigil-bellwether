"""Source-filter voice: glottal pulses, aspiration and frication through moving formants.

Used for the unintelligible murmurs, breath, weeping, throat fry and whispers.
No recorded speech, no text: syllables are drawn at random.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

from dsp import N, SR, T, bp, db, eq, fade, hp, hump, lfo, lp, pad, rms1, seg, smooth, tvbp, tvres, unit

# male formants (Hz); female ~ *1.17
VOWELS = {
    "i": (290, 2250, 2950), "I": (400, 1950, 2550), "e": (530, 1820, 2480), "ae": (660, 1700, 2400), "a": (720, 1100, 2440),
    "o": (560, 860, 2410), "U": (440, 1020, 2240), "u": (310, 880, 2240), "V": (620, 1190, 2390), "3": (480, 1340, 1700), "@": (500, 1450, 2450),
}
WEIGHT = {"@": 5, "I": 3, "V": 2, "e": 2, "ae": 1.6, "i": 1.6, "a": 1.3, "o": 1.3, "u": 1, "U": 1, "3": 1}
# consonants: kind, locus (F1 F2 F3), frication centre, bandwidth, level, voiced
CONS = {
    "p": ("stop", (250, 800, 2200), 900, 1800, .35, 0), "b": ("stop", (220, 800, 2200), 700, 1200, .2, 1),
    "t": ("stop", (250, 1750, 2700), 4300, 3500, .8, 0), "d": ("stop", (220, 1700, 2650), 3800, 3000, .4, 1),
    "k": ("stop", (250, 1900, 2350), 2100, 1300, .7, 0), "g": ("stop", (220, 1800, 2300), 1900, 1200, .35, 1),
    "s": ("fric", (300, 1650, 2650), 6400, 3200, .75, 0), "z": ("fric", (260, 1600, 2600), 6000, 3000, .4, 1),
    "sh": ("fric", (300, 1850, 2500), 3300, 2200, .75, 0), "f": ("fric", (280, 950, 2200), 5500, 9000, .22, 0),
    "th": ("fric", (280, 1350, 2550), 5200, 8000, .2, 0), "v": ("fric", (260, 950, 2200), 4500, 8000, .1, 1),
    "h": ("asp", None, 0, 0, 0, 0),
    "m": ("nas", (260, 1000, 2200), 0, 0, 0, 1), "n": ("nas", (260, 1600, 2550), 0, 0, 0, 1),
    "l": ("liq", (340, 1080, 2700), 0, 0, 0, 1), "r": ("liq", (340, 1150, 1600), 0, 0, 0, 1),
    "w": ("liq", (290, 700, 2200), 0, 0, 0, 1), "y": ("liq", (280, 2150, 2950), 0, 0, 0, 1),
}
ONSET = ["", "", "p", "b", "t", "t", "d", "d", "k", "g", "s", "s", "sh", "f", "th", "th", "v", "h", "h", "m", "n", "n", "l", "r", "w", "w", "y"]
CODA = ["", "", "", "", "t", "d", "n", "n", "m", "s", "z", "l", "r", "k", "v"]


def glottal(f0, rng, oq=0.62, sharp=0.35, jitter=0.012, shimmer=0.06, sub=0.0):
    """Derivative of a Rosenberg-style glottal flow. sub>0 weakens alternate cycles."""
    n = f0.size
    ph = np.cumsum(f0 * (1 + jitter * smooth(rng.normal(size=n), 0.003) * np.sqrt(0.003 * SR * 3.5))) / SR
    c = ph.astype(int)
    p = ph - c
    k = c.max() + 2
    amp = 1 + shimmer * rng.normal(size=k)
    amp[1::2] *= 1 - sub
    tp, tn = oq * (1 - sharp), oq * sharp
    g = np.where(p < tp, 0.5 - 0.5 * np.cos(np.pi * p / tp), np.where(p < oq, np.cos(np.pi * (p - tp) / (2 * tn)), 0.0))
    a = amp[c]
    d = np.diff(g * a, prepend=0) * SR / np.maximum(f0, 20) / 12
    return d, g


def tract(x, F, B, block=64, circ=False):
    """Cascade of formant resonators."""
    for f, b in zip(F, B):
        x = tvres(x, f, b, block, circ)
    # five poles stop at 5 kHz: stand in for the higher formants a real tract has
    return eq(x, [(100, 0), (3800, 0), (6500, 11), (10000, 22), (16000, 28)], circ)


def _tracks(n, F3, scale):
    F = [F3[0] * scale, F3[1] * scale, F3[2] * scale, np.full(n, 3500.0 * scale), np.full(n, 4500.0 * scale)]
    return F


def speech(rng, dur, f0=110, span=1.0, rate=4.3, scale=1.0, breathy=0.12, mumble=0.0, tremor=0.0, creaky=0.0, phrases=None,
           tilt=0.0, pause=(0.25, 0.7)):
    """Random syllables with English-like rhythm, declination and accents."""
    n = N(dur)
    m = n // 48 + 2  # control rate 1 kHz
    f3 = np.zeros((3, m))
    f3[:] = np.array(VOWELS["@"])[:, None]
    av, ah, af, fc, fw, na = (np.zeros(m) for _ in range(6))
    fc += 4000
    fw += 3000
    logf = np.zeros(m)
    acc = np.zeros(m)
    vk = list(VOWELS)
    vw = np.array([WEIGHT[k] for k in vk], float)
    vw /= vw.sum()
    ms = lambda s: int(s * 1000)
    t = rng.uniform(0.05, 0.2)
    end = dur - 0.3
    while t < end - 0.35:
        nsyl = int(rng.integers(4, 10))
        t0 = t
        marks = []
        local = rate * rng.uniform(0.88, 1.14)
        for s in range(nsyl):
            if t > end - 0.2:
                break
            stress = rng.random() < 0.42
            last = s == nsyl - 1
            c = CONS.get(rng.choice(ONSET))
            v = np.array(VOWELS[rng.choice(vk, p=vw) if stress else rng.choice(["@", "I", "V", "U", "@"])], float)
            v = v * (1 - mumble * 0.5) + np.array(VOWELS["@"]) * mumble * 0.5
            ln = (1 / local) * (1.25 if stress else 0.72) * (1.5 if last else 1) * rng.uniform(0.85, 1.15)
            i = ms(t)
            cl = 0
            if c:
                kind, loc, cf, cw, lv, vd = c
                cl = ms({"stop": 0.075, "fric": 0.10, "asp": 0.06, "nas": 0.07, "liq": 0.065}[kind] * rng.uniform(.8, 1.2))
                j = i + cl
                if loc:
                    f3[:, i:j] = np.array(loc)[:, None]
                if kind == "stop":
                    av[i:j] = 0.12 * vd
                    b = ms(0.016 if vd else 0.028)
                    af[j - 2:j + b] = lv * (1 - 0.6 * mumble)
                    fc[i:j + b], fw[i:j + b] = cf, cw
                    if not vd:
                        ah[j:j + b + 15] = 0.35
                elif kind == "fric":
                    af[i:j] = lv * (1 - 0.6 * mumble)
                    fc[i:j], fw[i:j] = cf, cw
                    av[i:j] = 0.3 * vd
                elif kind == "asp":
                    ah[i:j] = 0.45
                elif kind == "nas":
                    av[i:j] = 0.5
                    na[i:j] = 1
                else:
                    av[i:j] = 0.65
            j = i + cl
            k = i + ms(ln)
            f3[:, j:k] = v[:, None]
            av[j:k] = np.maximum(av[j:k], (1.0 if stress else 0.62) * rng.uniform(.85, 1.1) * np.sin(np.pi * np.linspace(0.18, 0.9, max(k - j, 0))) ** 0.5)
            co = CONS.get(rng.choice(CODA))
            if co:
                q = ms(0.07)
                kind, loc, cf, cw, lv, vd = co
                if loc:
                    f3[:, k - q // 2:k + q // 2] = np.array(loc)[:, None]
                av[k - q // 2:k + q // 2] *= 0.35 if vd else 0.05
                if kind == "nas":
                    na[k - q:k + q // 2] = 1
                if kind == "fric":
                    af[k - q // 2:k + q // 2] = lv * 0.7 * (1 - 0.6 * mumble)
                    fc[k - q // 2:k + q // 2], fw[k - q // 2:k + q // 2] = cf, cw
            if stress:
                marks.append(((j + k) / 2, rng.uniform(1.5, 4.0)))
            t += ln
        i0, i1 = ms(t0), min(ms(t) + 40, m)
        rise = rng.random() < 0.2
        L = max(i1 - i0, 1)
        logf[i0:i1] = np.linspace(2.2, -3.4, L)
        q = min(L, 260)
        logf[i1 - q:i1] += np.linspace(0, 4.0 if rise else -2.6, q)
        for c0, h in marks:
            x = np.arange(m)
            acc += h * np.exp(-0.5 * ((x - c0) / 75) ** 2)
        t += rng.uniform(*pause)
    # coarticulation
    g = lambda x, s: ndimage.gaussian_filter1d(x, s)
    f3 = np.stack([g(x, 17 + 8 * mumble) for x in f3])
    av, ah, af, na = g(av, 9), g(ah, 9), g(af, 5), g(na, 10)
    pit = f0 * 2 ** ((g(logf, 25) + acc) * span / 12)
    tc = np.arange(m) / 1000
    up = lambda x: np.interp(T(n), tc, x)
    p = up(pit) * (1 + 0.012 * lfo(n, rng, 3, -1, 1))
    if tremor:
        p *= 1 + tremor * np.sin(2 * np.pi * np.cumsum(5.4 + 0.8 * lfo(n, rng, 1, -1, 1)) / SR)
    AV, AH, AF, NA = up(av), up(ah), up(af), up(na)
    src, op = glottal(p, rng, 0.62 + 0.15 * breathy, 0.36, 0.012 + creaky * 0.03, 0.06 + creaky * 0.2, creaky * 0.5)
    if tremor:
        AV = AV * (1 + tremor * 5 * lfo(n, rng, 7, -1, 1))
    nz = rng.normal(size=n)
    x = src * AV + (breathy * AV * (0.3 + op) + AH * 0.6) * nz * 0.16
    F = [up(v) for v in f3]
    F = _tracks(n, F, scale)
    Bw = [70 + 60 * breathy + 90 * NA, 100 + 80 * NA, 150, 250, 350]
    y = tract(x, F, Bw)
    if tilt:
        y = eq(y, [(100, 0), (500, 0), (4000, -tilt), (16000, -tilt * 1.6)])
    y = y * (1 - 0.35 * NA)
    fr = tvbp(rng.normal(size=n), np.maximum(up(fc), 300), up(fw)) * AF
    e = np.sqrt(np.mean(y[AV > 0.3] ** 2)) if np.any(AV > 0.3) else 1
    air = eq(nz * AV * (0.3 + op), [(1500, -40), (4000, -6), (7000, 0), (14000, -14)])
    y = y / (e + 1e-9) + 1.1 * fr + (0.02 + 0.09 * breathy) * rms1(air)
    return fade(hp(y, 60), 0.02, 0.05)


def whisper(rng, dur, scale=1.1, rate=3.4, slow=False, **kw):
    """Unvoiced speech: noise through moving formants, ventricular hiss."""
    n = N(dur)
    m = n // 48 + 2
    vk = list(VOWELS)
    f3 = np.zeros((3, m))
    a = np.zeros(m)
    af = np.zeros(m)
    fc = np.full(m, 4500.0)
    i = 60
    while i < m - 250:
        L = int(1000 / rate * rng.uniform(.6, 1.5))
        f3[:, i:] = np.array(VOWELS[rng.choice(vk)])[:, None]
        q = int(L * rng.uniform(.25, .4))
        k = rng.random()
        if k < 0.55:
            af[i:i + q] = rng.uniform(.5, 1.1)
            fc[i:i + q] = rng.choice([6500, 3300, 5200, 2300])
        w = a[i + q:i + L].size
        a[i + q:i + L] = np.sin(np.pi * np.linspace(0.1, 0.95, w)) ** 0.7 * rng.uniform(.5, 1)
        i += L + (int(rng.uniform(150, 450)) if rng.random() < 0.22 else 0)
    f3[f3 == 0] = 500
    g = lambda x, s: ndimage.gaussian_filter1d(x, s)
    tc = np.arange(m) / 1000
    up = lambda x: np.interp(T(n), tc, x)
    f3 = [up(g(x, 22)) for x in f3]
    F = _tracks(n, f3, scale)
    x = eq(rng.normal(size=n), [(100, -20), (500, -5), (1500, 0), (6000, -2), (12000, -10)]) * up(g(a, 14))
    y = tract(x, F, [220, 180, 220, 300, 400])
    y = hp(y, 350)
    y = rms1(y) + 0.8 * rms1(tvbp(rng.normal(size=n), up(fc), 2600.0) * up(g(af, 9)))
    return fade(unit(y), 0.05, 0.1)


def breath(rng, dur, kind="in", scale=1.0, mouth=0.7, rough=0.0, F=None):
    """One breath stroke. in = brighter, rising; out = darker, falling."""
    n = N(dur)
    e = hump(n, 0.55 if kind == "in" else 0.28, 0.75)
    e = e * lfo(n, rng, 9, 0.75, 1.0)
    u = np.linspace(0, 1, n)
    if F is None:
        if kind == "in":
            F = (420 + 200 * u, 1450 + 350 * u, 2550 + 150 * u)
        else:
            F = (640 - 190 * u, 1250 - 200 * u, 2450 - 150 * u)
    x = eq(rng.normal(size=n), [(80, -12), (400, 0), (2000, -2), (6000, -9), (14000, -24)])
    y = tract(x * e, [np.asarray(f) * scale for f in F] + [3500 * scale, 4600 * scale], [260, 230, 260, 380, 480])
    nose = bp(x * e, 500, 2600, 1)
    y = mouth * rms1(y) + (1 - mouth) * 0.8 * rms1(nose)
    air = eq(rng.normal(size=n) * e, [(1500, -40), (3500, -8), (6000, 0), (10000, -5), (16000, -18)])
    y = y + (0.20 if kind == "in" else 0.12) * (0.4 + 0.6 * mouth) * rms1(air)  # teeth and lips
    if rough:  # mucus / fold flutter
        f = 26 + 14 * lfo(n, rng, 2)
        fl = np.clip(np.sin(2 * np.pi * np.cumsum(f * (1 + .3 * lfo(n, rng, 15, -1, 1))) / SR), 0, 1) ** 2
        y = y * (1 - rough + 1.8 * rough * fl)
    return fade(y * 0.25, 0.02, 0.04)


def fry(rng, dur, f_pts=((0, 34), (1, 22)), scale=1.0, V="@", env=None, wet=0.3, irregular=0.22):
    """Vocal-fry / dry throat: isolated glottal closures ringing the tract."""
    n = N(dur)
    f = seg([(a * dur, b) for a, b in f_pts], n)
    e = hump(n, 0.35, 0.6) if env is None else env
    x = np.zeros(n)
    i = N(0.01)
    while i < n - 1:
        a = e[i] * rng.lognormal(0, 0.35)
        x[i] += a
        if rng.random() < 0.35:
            j = i + int(rng.uniform(0.003, 0.008) * SR)
            if j < n:
                x[j] -= a * 0.5
        i += max(60, int(SR / f[i] * np.clip(rng.normal(1, irregular), 0.35, 2.2)))
    from phys import contact
    from dsp import conv
    src = conv(x, contact(0.35))[:n]
    asp = rng.normal(size=n) * 0.015 * wet * e
    v = np.array(VOWELS[V], float)[:, None] * (1 + 0.10 * np.stack([lfo(n, rng, 1.6, -1, 1) for _ in range(3)]))
    y = tract(np.diff(src, prepend=0) * 8 + asp, _tracks(n, v, scale), [130, 150, 200, 300, 400])
    return fade(hp(y, 90), 0.01, 0.05)


def phonate(rng, dur, f0, amp, V, scale=1.17, breathy=0.4, jitter=0.012, shimmer=0.08, sub=0.0, bw=1.0, oq=0.7, circ=False):
    """Sustained voice with explicit pitch and amplitude curves.

    V: vowel name, or list of (fraction, vowel) for a glide.
    """
    n = N(dur)
    f0 = np.broadcast_to(f0, (n,)).astype(float)
    amp = np.broadcast_to(amp, (n,))
    V = [(0, V), (1, V)] if isinstance(V, str) else V
    fr = [a for a, _ in V]
    F = [np.interp(np.linspace(0, 1, n), fr, [VOWELS[v][k] for _, v in V]) * (1 + 0.02 * lfo(n, rng, 2, -1, 1)) for k in range(3)]
    s, op = glottal(f0, rng, oq, 0.4, jitter, shimmer, sub)
    x = amp * (s + breathy * (0.35 + op) * rng.normal(size=n) * 0.22)
    # keep F1 above f0, as singers and criers do
    F[0] = np.maximum(F[0] * scale, f0 * 1.05) / scale
    y = tract(x, _tracks(n, F, scale), [90 * bw, 110 * bw, 170 * bw, 260 * bw, 380 * bw], circ=circ)
    air = eq(rng.normal(size=n) * amp * (0.35 + op), [(1500, -40), (4000, -6), (7000, 0), (14000, -14)], circ)
    return hp(y + 0.07 * min(breathy, 1.0) * rms1(air) * np.sqrt(np.mean(y * y)), 80)


def sob(rng, dur=2.6, f0=360, pulses=5, scale=1.17, breathy=0.55, V=((0, "V"), (0.5, "@"), (1, "U"))):
    """One crying phrase: broken voiced exhalations sinking in pitch, then a caught inhale."""
    n = N(dur)
    ex = dur * 0.68
    a = np.zeros(n)
    f = np.full(n, float(f0))
    t = 0.04
    base = f0 * rng.uniform(.95, 1.1)
    tt = T(n)
    for k in range(pulses):
        L = ex / pulses * rng.uniform(.75, 1.2) * (1.35 if k == 0 else 1)
        i, j = N(t), min(N(t + L), n)
        if j <= i + 10:
            break
        u = np.linspace(0, 1, j - i)
        a[i:j] = np.sin(np.pi * np.clip(u * 1.25, 0, 1) ** 0.6) ** 1.2 * (0.95 ** k) * rng.uniform(.6, 1)
        f[i:j] = base * (1 + 0.16 * np.sin(np.pi * u ** 0.7) - 0.10 * u)
        base *= rng.uniform(.88, .97)
        t += L
    f[N(t):] = base * 0.9
    f = smooth(f, 0.012) * (1 + 0.018 * np.sin(2 * np.pi * np.cumsum(6.2 + lfo(n, rng, 2, -1, 1)) / SR))
    a = smooth(a, 0.012)
    y = phonate(rng, dur, f, a, list(V), scale, breathy, 0.02, 0.15, 0.12)
    y = rms1(y) * 0.2
    k = rng.integers(2, 4)
    ti = t + 0.08
    for q in range(k):  # shuddering inhale
        L = (dur - ti - 0.05) / (k - q) * rng.uniform(.7, 1.0)
        if L < 0.07:
            break
        b = breath(rng, L, "in", scale, 0.8) * 0.33
        i = N(ti)
        y[i:i + b.size] += b[:max(0, n - i)]
        ti += L
    return fade(y, 0.01, 0.05)
