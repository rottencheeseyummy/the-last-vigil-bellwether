"""Physical-model building blocks: modal bodies, bells, strings, friction, grains, water, fire."""
from __future__ import annotations

import functools

import numpy as np
from scipy import signal

from dsp import (N, SR, T, bp, conv, curve, db, edecay, eq, fade, hp, hump, lfo, lp, pad, rms1, rng_for, sat, seg,
                 shaped_noise, smooth, tvbp, unit)


# ---------------------------------------------------------------------- modal
def modal(freqs, amps, t60s, dur, rng=None, phases=None):
    """Sum of exponentially damped sinusoids."""
    n = N(dur)
    out = np.zeros(n)
    freqs, amps, t60s = np.broadcast_arrays(np.atleast_1d(freqs).astype(float), amps, t60s)
    if phases is None:
        phases = rng.uniform(0, 2 * np.pi, freqs.size) if rng is not None else np.zeros(freqs.size)
    for f, a, d, p in zip(freqs, amps, t60s, phases):
        if f >= SR * 0.46 or abs(a) < 1e-6:
            continue
        m = min(n, int(d * 1.6 * SR) + 8)
        t = np.arange(m) / SR
        out[:m] += a * np.exp(-6.9078 * t / d) * np.sin(2 * np.pi * f * t + p)
    return out


def contact(ms, n=None):
    """Hertzian contact pulse: longer contact = softer, darker strike."""
    m = max(3, int(ms * 1e-3 * SR))
    p = np.sin(np.pi * np.arange(m) / m) ** 1.5
    return p / p.sum()


def strike(freqs, amps, t60s, dur, rng, ms=0.6, noise=0.0, noise_t=0.01, noise_band=(500, 9000)):
    """Modal body hit through a finite contact time plus a burst of contact noise."""
    x = conv(modal(freqs, amps, t60s, dur, rng), contact(ms))
    if noise > 0:
        k = bp(rng.normal(size=N(noise_t * 4)), *noise_band) * edecay(N(noise_t * 4), noise_t * 2, 0.0003)
        x[:k.size] += noise * k * np.max(np.abs(x)) / (np.max(np.abs(k)) + 1e-9)
    return fade(x, 0.0002, 0.02)


def plate_modes(f1, aspect, count, rng, spread=0.03):
    """Simply supported plate, slightly irregular (doors, panels, table tops)."""
    m, k = np.meshgrid(np.arange(1, 14), np.arange(1, 14))
    r = np.sort((m ** 2 + (k * aspect) ** 2).ravel() / (1 + aspect ** 2))[:count]
    return f1 * r * (1 + rng.normal(size=r.size) * spread)


def bar_modes(f1, count=7):
    b = np.array([1.0, 2.756, 5.404, 8.933, 13.34, 18.64, 24.82, 31.87])
    return f1 * b[:count]


def damp(freqs, t_low, t_high, f_ref=200.0):
    """Frequency-dependent T60 falling from t_low (at f_ref) to t_high (at 8 kHz)."""
    u = np.clip(np.log(np.maximum(freqs, f_ref) / f_ref) / np.log(8000 / f_ref), 0, 1.2)
    return t_low * (t_high / t_low) ** u


def wood_hit(rng, f1=110, aspect=1.7, count=36, t=(0.16, 0.025), ms=0.9, dur=0.6, noise=0.25, bright=-2.0):
    f = plate_modes(f1, aspect, count, rng)
    a = rng.uniform(0.3, 1.0, f.size) * (f / f1) ** (bright / 6.02)
    return strike(f, a, damp(f, *t), dur, rng, ms, noise, 0.006, (400, 6000))


def metal_hit(rng, f1=900, count=18, spread=9.0, t=(0.7, 0.08), ms=0.12, dur=1.0, noise=0.1, tilt=-1.5, clusters=True):
    """Small irregular metal part (latch, key, hinge, coin)."""
    r = np.sort(np.exp(rng.uniform(0, np.log(spread), count)))
    r[0] = 1
    f = f1 * r
    a = rng.uniform(0.2, 1, count) * r ** (tilt / 6.02)
    d = damp(f, *t, f_ref=max(200, f1)) * rng.uniform(0.6, 1.3, count)
    if clusters:  # doublets make small metal shimmer
        f = np.concatenate([f, f * (1 + rng.uniform(0.001, 0.006, count))])
        a = np.concatenate([a, a * 0.6])
        d = np.concatenate([d, d])
    return strike(f, a, d, dur, rng, ms, noise, 0.002, (2500, 14000))


def thump(rng, f0=70, f1=45, dur=0.35, t60=0.25, click=0.0, body=0.25):
    """Mass landing: short falling pitch, soft skin and a little body noise."""
    n = N(dur)
    t = T(n)
    f = f1 + (f0 - f1) * np.exp(-t / 0.025)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * edecay(n, t60, 0.003)
    x += 0.35 * np.sin(2 * np.pi * np.cumsum(f * 1.93) / SR + 1) * edecay(n, t60 * 0.5, 0.002)
    if body:
        x += body * lp(rng.normal(size=n), 260, 2) * edecay(n, t60 * 0.6, 0.004) * 8
    if click:
        x += click * bp(rng.normal(size=n), 900, 4000) * edecay(n, 0.02, 0.0005)
    return fade(x, 0.0005, 0.02)


# ---------------------------------------------------------------------- bells
BELLS = {
    # (ratio to strike note, level dB, T60 s, doublet split Hz)
    "vigil": [(0.5015, -5, 17.0, .23), (1.0, 0, 12.0, .41), (1.1885, -4, 13.0, .33), (1.506, -13, 5.5, .7), (2.0, -1.5, 8.5, .56),
              (2.517, -15, 4.0, .9), (2.664, -11, 4.2, 1.1), (3.011, -3, 7.6, .8), (4.17, -5, 5.4, 1.1), (5.43, -7, 4.0, 1.5),
              (6.79, -9, 2.9, 1.9), (8.22, -11, 2.1, 2.4), (9.71, -14, 1.5, 3.0), (11.24, -16, 1.1, 3.6), (12.8, -19, .8, 4.5),
              (14.4, -22, .6, 5.5)],
    "church": [(0.5, -3, 16.0, .12), (1.0, -3, 9.0, .22), (1.183, 0, 10.0, .3), (1.506, -11, 4.0, .5), (2.0, 0, 6.0, .4),
               (2.514, -13, 2.6, .8), (2.662, -10, 2.4, 1.0), (3.011, -7, 2.6, .9), (4.166, -11, 1.5, 1.4), (5.433, -14, 1.0, 1.9),
               (6.796, -18, .7, 2.4), (8.215, -22, .5, 3.0)],
    "funeral": [(0.482, -1, 22.0, .07), (1.0, -4, 12.0, .16), (1.196, 0, 13.0, .21), (1.52, -9, 6.0, .35), (2.0, -1, 7.0, .3),
                (2.53, -11, 3.4, .5), (2.69, -9, 3.0, .7), (3.03, -8, 2.8, .8), (4.2, -12, 1.7, 1.1), (5.5, -16, 1.1, 1.6),
                (6.9, -20, .7, 2.0)],
}


def bell(rng, f, dur, kind="vigil", hard=0.6, t_scale=1.0, strike_noise=0.5, damping=1.0):
    """Struck bell: tuned-but-imperfect partials, each split into a beating pair.

    hard 0..1 is clapper hardness; it sets contact time and upper-partial level.
    """
    P = BELLS[kind]
    fs, am, td, ph = [], [], [], []
    for r, lv, t60, sp in P:
        fp = f * r
        sp = sp * rng.uniform(0.75, 1.3)
        g = db(lv - (1 - hard) * 6 * max(0.0, np.log2(max(r, 1))) + rng.normal() * 1.2)
        w = rng.uniform(0.42, 0.85)
        p0 = rng.uniform(-0.4, 0.4)
        for s, a in ((-0.5, 1.0), (0.5, w)):
            fs.append(fp + s * sp)
            am.append(g * a)
            td.append(t60 * t_scale * damping * rng.uniform(0.9, 1.1))
            ph.append(p0 + (0.25 if s > 0 else 0))
    x = conv(modal(fs, am, td, dur, phases=ph), contact(0.06 + (1 - hard) * 0.36))[:N(dur)]
    if strike_noise:
        c = np.sort(rng.uniform(5.5, 22, 34)) * f  # dense shell modes: the 'clank'
        k = modal(c, rng.uniform(0.2, 1, c.size) * (c / c[0]) ** -0.8, rng.uniform(0.05, 0.28, c.size), 0.5, rng)
        k = conv(k, contact(0.1 + 0.5 * (1 - hard)))[:N(0.5)]
        x[:k.size] += strike_noise * hard * 0.05 * np.max(np.abs(x)) * k / np.max(np.abs(k)) * 4
    return fade(x, 0.0004, min(1.5, dur * 0.2))


# --------------------------------------------------------------- struck string
def piano(rng, f, dur, vel=0.5, prep="none", damp_at=None):
    """Inharmonic piano string trio with two-stage decay.

    prep: none | felt (muted) | bolt (metal between strings: extra inharmonic
    partials and an amplitude-dependent rattle) | rubber (short, gong-like).
    """
    n = N(dur)
    B = 1.2e-4 * (1 + (110 / f) ** 1.2) if f < 110 else 1.8e-4 * (f / 110) ** 0.9
    k = np.arange(1, max(4, min(70, int(11000 / f))) + 1)
    fk = k * f * np.sqrt(1 + B * k * k)
    hit = np.abs(np.sin(np.pi * k * 0.121)) + 0.05
    roll = -(4.5 + 7.5 * (1 - vel)) * np.log2(1 + fk / (900 * (0.5 + vel)))
    a = hit * db(roll) / k ** 0.35
    t1 = np.clip(9.0 * (130 / f) ** 0.45, 0.8, 16) / (1 + (fk / 1500) ** 1.1)
    if prep == "felt":
        a *= 1 / (1 + (k / 4.0) ** 2)
        t1 *= 0.22
    elif prep == "rubber":
        t1 *= 0.1
        fk = fk * (1 + 0.035 * np.sin(k * 2.1))
        a *= 1 / (1 + (k / 7.0) ** 2)
    elif prep == "bolt":
        fk = fk * (1 + 0.028 * np.sin(k * 1.37 + 0.6) * (k > 1))
        t1 *= 0.45
        a[1::3] *= 1.9
    fs, am, td = [], [], []
    for det, w, ts in ((0.0, 1.0, 0.42), (rng.uniform(0.2, 0.5), 0.55, 1.0), (-rng.uniform(0.15, 0.45), 0.4, 0.8)):
        fs.append(fk * 2 ** (det / 1200 * 2.2))
        am.append(a * w)
        td.append(np.maximum(t1 * ts, 0.05))
    x = modal(np.concatenate(fs), np.concatenate(am), np.concatenate(td), dur, rng)
    x = conv(x, contact(0.2 + 0.9 * (1 - vel)))[:n]
    e = np.max(np.abs(x))
    kn = modal(rng.uniform(70, 520, 14), rng.uniform(.3, 1, 14), rng.uniform(.04, .14, 14), 0.4, rng)  # key/soundboard knock
    m = min(n, kn.size)
    x[:m] += (0.10 + 0.1 * vel) * e * unit(kn)[:m]
    if prep == "bolt":
        env = smooth(np.abs(x), 0.01) / (e + 1e-9)
        per = int(SR / f)
        imp = np.zeros(n)
        i = 0
        while i < n:
            if env[i] > 0.06:
                imp[i] = (env[i] - 0.06) * rng.uniform(0.3, 1)
            i += max(20, int(per * rng.normal(1, 0.05)))
        mf = rng.uniform(1700, 7800, 9)
        rat = conv(imp, modal(mf, rng.uniform(.3, 1, 9), rng.uniform(.02, .09, 9), 0.12, rng))[:n]
        x += 0.22 * e * rat / (np.max(np.abs(rat)) + 1e-9)
    if damp_at is not None and damp_at < dur:
        g = np.ones(n)
        i = N(damp_at)
        g[i:] = edecay(n - i, 0.35)
        x *= g
    return fade(x, 0.0004, min(0.6, dur * 0.2))


# --------------------------------------------------------------- bowed strings
def bowed(rng, f, dur, players=1, vel=0.12, press=0.45, beta=0.12, vib=(5.2, 6.0), det=6.0, env=None, body="cello", noise=0.012,
          bright=0.5, glide=None, tremolo=0.0):
    """Digital-waveguide bowed string (friction curve at the bow point).

    `players` strings are simulated together with independent bow and pitch
    drift and returned as an array (players, n). f may be a scalar or curve.
    """
    n = N(dur)
    P = players
    t = T(n)
    f = np.broadcast_to(np.asarray(f, float), (n,)).copy()
    if glide is not None:
        f = f * 2 ** (glide / 12)
    cents = rng.normal(size=(P, 1)) * det
    drift = np.stack([lfo(n, rng, 0.6, -1, 1) for _ in range(P)]) * det * 0.8
    vr, vd = vib
    vibr = np.stack([np.sin(2 * np.pi * np.cumsum(vr * rng.uniform(.9, 1.1) * (1 + .08 * lfo(n, rng, 1, -1, 1))) / SR + rng.uniform(0, 6)) for _ in
                     range(P)]) * vd * np.clip(t / 0.8, 0, 1) ** 1.5
    fr = f[None] * 2 ** ((cents + drift + vibr) / 1200)
    e = np.ones(n) if env is None else env
    vb = vel * e[None] * np.stack([1 + 0.12 * lfo(n, rng, 3, -1, 1) for _ in range(P)])
    if tremolo:  # unmeasured tremolo: bow direction flips
        vb = vb * np.stack([np.tanh(3 * np.sin(2 * np.pi * np.cumsum(tremolo * rng.uniform(.85, 1.15) * (1 + .15 * lfo(n, rng, 2, -1, 1))) / SR + rng.uniform(0, 6)))
                            for _ in range(P)])
    vb = vb + noise * np.stack([lp(rng.normal(size=n), 4500, 1) for _ in range(P)]) * np.sqrt(np.clip(e, 0, 1))[None]
    slope = 5.0 - 4.0 * np.clip(press * np.stack([1 + 0.15 * lfo(n, rng, 2, -1, 1) for _ in range(P)]), 0, 1)
    fmax = fr.max()
    pole = np.clip(0.72 - 0.35 * bright - 0.00008 * fmax, 0.12, 0.8)  # bridge loss filter
    g = 0.955
    b0, a1 = g * (1 - pole), -pole
    w = 2 * np.pi * f.mean() / SR
    H = 1 / (1 - pole * np.exp(-1j * w))
    pd = -np.angle(H) / w
    per = SR / fr - pd
    db_ = np.maximum(per * beta, 5.0)
    dn = per - db_
    B = max(4, int(min(db_.min(), dn.min())) - 2)
    off = int(np.ceil(max(db_.max(), dn.max()))) + 4
    toN = np.zeros((P, n + off + B))
    toB = np.zeros((P, n + off + B))
    out = np.zeros((P, n))
    zi = np.zeros((P, 1))
    row = np.arange(P)[:, None]
    ti = np.arange(n)
    pB = ti + off - db_
    pN = ti + off - dn
    iB, iN = pB.astype(np.int64), pN.astype(np.int64)
    fB, fN = pB - iB, pN - iN
    for s in range(0, n, B):
        q = slice(s, min(n, s + B))
        x = toB[row, iB[:, q]] * (1 - fB[:, q]) + toB[row, iB[:, q] + 1] * fB[:, q]
        y, zi = signal.lfilter([b0], [1.0, a1], x, axis=-1, zi=zi)
        out[:, q] = y
        br = -y
        nr = -(toN[row, iN[:, q]] * (1 - fN[:, q]) + toN[row, iN[:, q] + 1] * fN[:, q])
        dv = vb[:, q] - (br + nr)
        tb = np.minimum(1.0, (np.abs((dv + 0.001) * slope[:, q]) + 0.75) ** -4)
        nv = dv * tb
        d = slice(s + off, s + off + (q.stop - q.start))
        toN[:, d] = br + nv
        toB[:, d] = nr + nv
    irb = body_ir(body)
    wet = conv(out, irb)[:, :n]
    y = 0.35 * out + 0.9 * wet
    y = hp(y, 40, 1)
    y *= np.clip(e, 0, 1)[None] ** 0.35
    return fade(y, 0.01, min(0.25, dur * 0.2))


@functools.lru_cache(maxsize=8)
def body_ir(kind):
    rng = rng_for("body_" + kind)
    base = {"bass": [58, 98, 116, 165, 210], "cello": [98, 176, 203, 285, 390], "viola": [220, 350, 430, 580, 700], "violin": [275, 460, 540, 700, 1000]}[kind]
    hill = {"bass": 900, "cello": 1500, "viola": 2100, "violin": 2700}[kind]
    f = np.concatenate([base, np.sort(np.exp(rng.uniform(np.log(base[-1]), np.log(9000), 90)))])
    a = np.concatenate([[1, 1.2, 1.0, .8, .8], rng.uniform(.2, 1, 90)])
    a = a * np.where(f > base[-1], 0.55 * np.exp(-0.5 * (np.log2(f / hill) / 1.1) ** 2) + 0.12, 1.0)
    d = np.clip(28.0 / f, 0.012, 0.16)
    x = modal(f, a * np.sqrt(f / 100) * 0.5, d, 0.2, rng)
    return x / np.sqrt(np.sum(x * x))


def spread(mix, parts, t=0.0, g=0.0, pan=0.0, width=0.5, bus="dry"):
    """Seat a bowed section across the stereo field."""
    P = parts.shape[0]
    for i, x in enumerate(parts):
        p = pan + (0 if P == 1 else width * (2 * i / (P - 1) - 1))
        mix.add(x, t, g - 10 * np.log10(P), p, bus)


def bowed_metal(rng, freqs, dur, env, t60=6.0, rough=0.35, loss=0.0):
    """Bowed bell / rod / cymbal edge: slowly varying friction noise in high-Q modes."""
    n = N(dur)
    out = np.zeros(n)
    exc = rng.normal(size=n)
    for i, f in enumerate(np.atleast_1d(freqs)):
        a = env * lfo(n, rng, 1.5, 1 - rough, 1.0)
        r = 10 ** (-3 / (t60 * SR) * np.clip(600 / f, 0.25, 2))
        w = 2 * np.pi * f / SR
        y = signal.lfilter([1 - r], [1, -2 * r * np.cos(w), r * r], exc * a)
        y = rms1(y) * np.sqrt(np.mean(a * a))
        out += y * 0.8 ** i
    return fade(out, 0.02, 0.1)


# --------------------------------------------------------- friction and cloth
def stickslip(n, rate, amp, rng, jitter=0.12, soft_ms=0.25):
    """Impulses of a stick-slip contact. rate, amp: curves of length n."""
    rate = np.broadcast_to(rate, (n,))
    amp = np.broadcast_to(amp, (n,))
    imp = np.zeros(n)
    i = float(rng.uniform(0, 200))
    prev = 1.0
    while i < n - 1:
        j = int(i)
        r = max(rate[j], 1.0)
        prev = 0.6 * prev + 0.4 * rng.lognormal(0, 0.35)
        imp[j] += amp[j] * prev * (1 if rng.random() > 0.08 else 1.7)
        i += SR / r * np.clip(rng.normal(1, jitter), 0.3, 2.2)
    return conv(imp, contact(soft_ms))[:n]


def creak(rng, dur, rate_pts, body_f, body_t=(0.05, 0.02), amp=None, jitter=0.1, bright=0.0, count=40, squeal=0.0):
    """Wood/iron creak: stick-slip exciting a short-ringing body."""
    n = N(dur)
    rate = seg(rate_pts, n, "exp") * lfo(n, rng, 7, 0.86, 1.14)
    a = hump(n, 0.4, 0.5) if amp is None else amp
    x = stickslip(n, rate, a, rng, jitter)
    f = np.sort(body_f * np.exp(rng.uniform(0, np.log(max(26, 10500 / body_f)), count)))
    f[0] = body_f
    am = rng.uniform(0.3, 1, count) * (f / body_f) ** (-0.35 + bright)
    y = conv(x, modal(f, am, damp(f, *body_t), 0.25, rng))[:n]
    ns = conv(np.abs(x), np.exp(-np.arange(N(.004)) / N(.0009)))[:n] * rng.normal(size=n)
    y = unit(y) + 0.1 * unit(bp(x, 1500, 9000)) + 0.12 * unit(bp(ns, 900, 11000, 1))
    if squeal:
        y += squeal * unit(tvbp(x, np.clip(rate * 6, 300, 5000), 120))
    return fade(y, 0.005, 0.03)


def scrape(rng, dur, env, freqs, t60=0.03, grit=1200, gritcurve=None, dark=3500):
    """Rough sliding contact: irregular asperity impacts into a resonant body."""
    n = N(dur)
    e = env if isinstance(env, np.ndarray) else hump(n, 0.4)
    p = np.clip(grit * e / SR, 0, 0.5)
    imp = (rng.random(n) < p) * rng.lognormal(0, 0.9, n) * rng.choice([-1, 1], n) * e
    f = np.atleast_1d(freqs)
    y = conv(imp, modal(f, rng.uniform(0.3, 1, f.size) * (f / f[0]) ** -0.4, t60 * rng.uniform(0.5, 1.6, f.size), t60 * 4, rng))[:n]
    nz = lp(rng.normal(size=n), dark, 2) * e ** 1.5
    return unit(y) + 0.25 * unit(nz)


def cloth(rng, dur, env=None, bright=1.0, wet=0.0, density=900):
    """Fabric: many tiny soft fibre slips; wet = heavier, darker, clinging."""
    n = N(dur)
    e = hump(n, 0.35, 0.8) if env is None else env
    e = e * lfo(n, rng, 14, 0.25, 1.0, 0.2)
    sp = (rng.random(n) < np.clip(density * (0.2 + e) / SR, 0, .5)) * rng.lognormal(0, 0.8, n)
    g = conv(sp, hump(N(0.006), 0.2))[:n]
    nz = rng.normal(size=n) * (0.35 * e + 0.65 * e * g / (np.percentile(g, 98) + 1e-9))
    hi = 7000 * bright * (1 - 0.65 * wet)
    x = bp(nz, 350 * (1 - 0.5 * wet), hi, 1)
    x = eq(x, [(100, -14), (300, -4), (900, 0), (2500, -3), (6000, -9), (16000, -28)])
    if wet:
        s = bubbles(rng, n, 55 * e, (380, 2400), t60=0.025)
        x = rms1(x) + wet * 0.8 * unit(s) * 2.5
    return fade(unit(x), 0.01, 0.03)


def grit(rng, n, density, band=(1500, 9000), t60=0.006, sigma=0.9):
    """Poisson field of tiny impacts, density in events/s (curve or scalar)."""
    d = np.broadcast_to(density, (n,))
    out = np.zeros(n)
    for k in range(3):
        lo = band[0] * (band[1] / band[0]) ** (k / 3)
        hi = band[0] * (band[1] / band[0]) ** ((k + 1) / 3)
        imp = (rng.random(n) < d / 3 / SR) * rng.lognormal(0, sigma, n) * rng.choice([-1, 1], n)
        f = np.exp(rng.uniform(np.log(lo), np.log(hi), 5))
        ir = modal(f, 1.0, t60 * rng.uniform(.6, 1.6, 5) * (band[0] / lo) ** 0.4, t60 * 5, rng)
        out += conv(imp, ir)[:n]
    return out


# ---------------------------------------------------------------- water, fire
def drop(rng, f=None, depth=1.0, dur=0.25):
    """Water drop: impact tick then an air bubble whose pitch rises as it closes."""
    n = N(dur)
    f = f or rng.uniform(500, 1900)
    t = T(n)
    d = rng.uniform(0.012, 0.035)
    lag = N(rng.uniform(0.004, 0.018))
    fr = f * (1 + depth * 0.45 * np.clip(t / 0.05, 0, 1.4))
    b = np.sin(2 * np.pi * np.cumsum(fr) / SR) * edecay(n, d * 3.2, 0.0008)
    x = np.zeros(n)
    x[lag:] = b[:n - lag]
    k = bp(rng.normal(size=N(0.01)), 2000, 9000) * edecay(N(0.01), 0.004, 0.0003)
    x[:k.size] += 0.10 * k
    return fade(x, 0.0003, 0.01)


def bubbles(rng, n, rate, band=(400, 2500), t60=0.03):
    """Many overlapping drops, rate per second (curve or scalar)."""
    r = np.broadcast_to(rate, (n,))
    out = np.zeros(n + N(0.2))
    ev = np.flatnonzero(rng.random(n) < r / SR)
    for i in ev:
        f = np.exp(rng.uniform(*np.log(band)))
        m = N(min(0.18, t60 * 3))
        t = np.arange(m) / SR
        a = rng.lognormal(-0.5, 0.7) * np.sqrt(band[0] / f)
        out[i:i + m] += a * np.sin(2 * np.pi * f * t * (1 + 1.6 * t)) * np.exp(-6.9 * t / t60 / rng.uniform(.6, 1.4)) * np.clip(t / 0.0006, 0, 1)
    return out[:n]


def crackle(rng, n, density, big=0.03):
    """Burning wick or wood: broad tiny pops with a few resinous snaps."""
    d = np.broadcast_to(density, (n,))
    out = np.zeros(n + N(0.1))
    for i in np.flatnonzero(rng.random(n) < d / SR):
        L = rng.random() < big
        m = N(rng.uniform(0.004, 0.02) if L else rng.uniform(0.0007, 0.006))
        fc = np.exp(rng.uniform(np.log(500), np.log(6500)))
        k = rng.normal(size=m) * np.exp(-5 * np.arange(m) / m)
        k += np.sin(2 * np.pi * fc * np.arange(m) / SR) * np.exp(-6 * np.arange(m) / m) * 1.5
        out[i:i + m] += k * rng.lognormal(-1.2, 0.8) * (3.0 if L else 1)
    return out[:n]


def flame(rng, n, circ=True, size=1.0):
    """Turbulent burning: low flutter plus hiss modulated by the same puffs."""
    puff = lfo(n, rng, 11, 0.1, 1.0, 0.45)
    low = shaped_noise(n, rng, [(20, -6), (60, 0), (160, -4), (500, -20), (3000, -46)])
    hiss = shaped_noise(n, rng, [(200, -40), (900, -12), (3500, -2), (7000, 0), (14000, -8)])
    return low * puff * size + 0.10 * hiss * (0.4 + 0.6 * puff)


def nwave_thunder(rng, dist=900, dur=9.0, rumble=1.0):
    """Thunder from a random-walk lightning channel: every segment sends an
    N-wave that arrives later the further it is (Ribner & Roy style)."""
    n = N(dur)
    x = np.zeros(n)
    p = np.array([dist, 0.0, 0.0])
    pts, st = [], []
    v = np.array([0.0, 0, 1.0])
    for _ in range(900):
        v = v * 0.8 + rng.normal(size=3) * np.array([1.0, 1.0, 0.45]) * 0.6
        v[2] = abs(v[2]) * 0.9 + 0.05
        p = p + v / np.linalg.norm(v) * 5.5
        pts.append(p.copy())
        st.append(rng.lognormal(0, 0.5))
    pts = np.array(pts)
    d = np.linalg.norm(pts, axis=1)
    d0 = d.min()
    for s, dd in zip(st, d):
        i = N((dd - d0) / 340.0 + 0.02)
        L = max(8, int(SR * 0.0035 * s * (dd / 500) ** 0.4))
        if i + L < n:
            x[i:i + L] += s * np.linspace(1, -1, L) * (d0 / dd)
    air = 5200 * np.exp(-dist / 900) + 160
    x = lp(x, air, 1)
    e = np.zeros(n)  # terrain echoes
    ir = np.zeros(N(5.0))
    for _ in range(60):
        k = N(rng.uniform(0.08, 4.6))
        ir[k] += rng.normal() * np.exp(-k / SR / 1.7)
    e = lp(conv(x, ir)[:n], 260, 1)
    y = unit(x) + 0.55 * rumble * unit(e)
    y += 0.10 * rumble * unit(smooth(np.abs(y), 0.25)) * shaped_noise(n, rng, [(20, 0), (70, 0), (200, -14), (900, -40)])
    return fade(y, 0.003, 1.5)
