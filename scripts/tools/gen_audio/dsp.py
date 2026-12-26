"""Core DSP for THE LAST VIGIL audio generators (numpy / scipy only).

Conventions
  * 48 kHz, float64. Mono = shape (n,), stereo = shape (2, n).
  * Everything meant to loop is rendered on a *circle*: noise is drawn in the
    frequency domain (periodic by construction), slow modulation is a random
    Fourier series with the loop as its period, events wrap around the end and
    reverbs use circular convolution. No crossfade is needed at the loop point.
"""
from __future__ import annotations

import functools
import zlib

import numpy as np
from scipy import fft as sfft
from scipy import ndimage, signal

SR = 48000


def N(sec: float) -> int:
    return int(round(sec * SR))


def T(n: int) -> np.ndarray:
    return np.arange(n) / SR


def rng_for(name: str, salt: int = 0) -> np.random.Generator:
    return np.random.default_rng([zlib.crc32(name.encode()), salt])


def db(x: float) -> float:
    return 10.0 ** (x / 20.0)


def unit(x: np.ndarray) -> np.ndarray:
    """Peak-normalise."""
    m = np.max(np.abs(x)) if x.size else 0.0
    return x / m if m > 1e-12 else x


def rms1(x: np.ndarray) -> np.ndarray:
    s = np.sqrt(np.mean(x * x))
    return x / s if s > 1e-12 else x


# ------------------------------------------------------------------ envelopes
def seg(points, n: int, curve: str = "lin") -> np.ndarray:
    """Breakpoint envelope, points = [(seconds, value), ...]."""
    p = np.asarray(points, float)
    t = T(n)
    if curve == "exp":
        return np.exp(np.interp(t, p[:, 0], np.log(np.maximum(p[:, 1], 1e-5))))
    if curve == "cos":
        idx = np.clip(np.searchsorted(p[:, 0], t, side="right") - 1, 0, len(p) - 2)
        t0, t1 = p[idx, 0], p[idx + 1, 0]
        u = np.clip((t - t0) / np.maximum(t1 - t0, 1e-9), 0, 1)
        u = 0.5 - 0.5 * np.cos(np.pi * u)
        return p[idx, 1] * (1 - u) + p[idx + 1, 1] * u
    return np.interp(t, p[:, 0], p[:, 1])


def edecay(n: int, t60: float, attack: float = 0.0) -> np.ndarray:
    e = np.exp(-6.9078 * T(n) / t60)
    if attack > 0:
        a = max(2, N(attack))
        a = min(a, n)
        e[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    return e


def hump(n: int, peak: float = 0.4, power: float = 1.0) -> np.ndarray:
    """Smooth 0-1-0 gesture with its peak at fraction `peak`."""
    u = np.linspace(0, 1, n)
    w = np.where(u < peak, 0.5 * u / peak, 0.5 + 0.5 * (u - peak) / (1 - peak))
    return np.sin(np.pi * w) ** (2 * power)


def fade(x: np.ndarray, fin: float = 0.002, fout: float = 0.01) -> np.ndarray:
    x = x.copy()
    n = x.shape[-1]
    a, b = min(N(fin), n // 2), min(N(fout), n // 2)
    if a > 1:
        x[..., :a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    if b > 1:
        x[..., -b:] *= 0.5 + 0.5 * np.cos(np.pi * (np.arange(b) + 1) / b)
    return x


def pad(x: np.ndarray, n: int) -> np.ndarray:
    m = x.shape[-1]
    if m >= n:
        return x[..., :n]
    w = [(0, 0)] * (x.ndim - 1) + [(0, n - m)]
    return np.pad(x, w)


def mixdown(*parts) -> np.ndarray:
    """Sum arrays given as (signal, start seconds, gain dB)."""
    n = max(N(max(t, 0)) + p.shape[-1] for p, t, _ in parts)
    out = np.zeros(n)
    for p, t, g in parts:
        i = N(max(t, 0))
        out[i:i + p.shape[-1]] += p * db(g)
    return out


# ------------------------------------------------------------- spectral tools
def curve(points):
    """Log-frequency / dB breakpoint magnitude curve -> function of Hz."""
    p = np.asarray(points, float)
    lf, d = np.log2(np.maximum(p[:, 0], 1.0)), p[:, 1]

    def f(hz):
        return 10 ** (np.interp(np.log2(np.maximum(hz, 1.0)), lf, d) / 20.0)
    return f


def shaped_noise(n: int, rng, points) -> np.ndarray:
    """Gaussian noise with an arbitrary spectrum; periodic in n. RMS = 1."""
    f = sfft.rfftfreq(n, 1 / SR)
    fn = points if callable(points) else curve(points)
    s = (rng.normal(size=f.size) + 1j * rng.normal(size=f.size)) * fn(f)
    s[0] = 0
    s[f < 12] = 0
    return rms1(sfft.irfft(s, n))


def pink(n, rng):
    return shaped_noise(n, rng, lambda f: 1 / np.sqrt(np.maximum(f, 20)))


def white(n, rng):
    return rng.normal(size=n)


def eq(x: np.ndarray, points, circ: bool = False) -> np.ndarray:
    """Zero-phase magnitude shaping."""
    fn = points if callable(points) else curve(points)
    n = x.shape[-1]
    m = n if circ else sfft.next_fast_len(n + 8192, real=True)
    X = sfft.rfft(x, m, axis=-1)
    y = sfft.irfft(X * fn(sfft.rfftfreq(m, 1 / SR)), m, axis=-1)
    return y[..., :n]


def _run(sos, x, circ):
    if not circ:
        return signal.sosfilt(sos, x, axis=-1)
    n = x.shape[-1]
    p = min(n, N(2.0))
    y = signal.sosfilt(sos, np.concatenate([x[..., -p:], x], axis=-1), axis=-1)
    return y[..., p:]


def lp(x, fc, order=2, circ=False):
    return _run(signal.butter(order, min(fc, SR * 0.49), "low", fs=SR, output="sos"), x, circ)


def hp(x, fc, order=2, circ=False):
    return _run(signal.butter(order, fc, "high", fs=SR, output="sos"), x, circ)


def bp(x, lo, hi, order=2, circ=False):
    return _run(signal.butter(order, [lo, min(hi, SR * 0.49)], "band", fs=SR, output="sos"), x, circ)


def peak_eq(x, fc, q, gain_db, circ=False):
    A = 10 ** (gain_db / 40)
    w = 2 * np.pi * fc / SR
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A])
    a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return _run(np.concatenate([b / a[0], a / a[0]])[None, :], x, circ)


def conv(x, ir, circ=False, n=None):
    """Convolve. circ -> circular with the period of x."""
    L = x.shape[-1]
    if circ:
        k = ir.shape[-1]
        if k > L:  # fold the tail around the circle
            m = int(np.ceil(k / L)) * L
            ir = pad(ir, m).reshape(ir.shape[:-1] + (-1, L)).sum(axis=-2)
        return sfft.irfft(sfft.rfft(x, L, axis=-1) * sfft.rfft(ir, L, axis=-1), L, axis=-1)
    m = L + ir.shape[-1] - 1
    f = sfft.next_fast_len(m, real=True)
    y = sfft.irfft(sfft.rfft(x, f, axis=-1) * sfft.rfft(ir, f, axis=-1), f, axis=-1)[..., :m]
    return y if n is None else pad(y, n)


def lfo(n: int, rng, rate: float, lo: float = 0.0, hi: float = 1.0, tilt: float = 0.5) -> np.ndarray:
    """Smooth random modulation, periodic in n, highest component ~ rate Hz."""
    k = max(2, int(round(rate * n / SR)))
    h = np.arange(1, k + 1)
    s = np.zeros(n // 2 + 1, complex)
    k = min(k, s.size - 1)
    h = h[:k]
    s[1:k + 1] = rng.normal(size=k) + 1j * rng.normal(size=k)
    s[1:k + 1] *= h ** (-tilt)
    x = sfft.irfft(s, n)
    x = 0.5 + 0.5 * np.tanh(0.9 * x / (x.std() + 1e-12))
    return lo + (hi - lo) * x


def smooth(x, sec, circ=False):
    if sec * SR > 60:  # three box passes ~ gaussian, cost independent of width
        w = max(3, int(sec * SR * 2.0)) | 1
        for _ in range(3):
            x = ndimage.uniform_filter1d(x, w, mode="wrap" if circ else "nearest")
        return x
    return ndimage.gaussian_filter1d(x, sec * SR, mode="wrap" if circ else "nearest", truncate=3)


def tvres(x, fc, bw, block: int = 64, circ: bool = False):
    """Time-varying two-pole resonator with unity gain at DC (formant style)."""
    n = x.shape[-1]
    fc = np.broadcast_to(np.asarray(fc, float), (n,))
    bw = np.broadcast_to(np.asarray(bw, float), (n,))
    pre = 0
    if circ:
        pre = N(1.0) // block * block
        x, fc, bw = (np.concatenate([v[-pre:], v]) for v in (x, fc, bw))
    m = x.size
    c = np.arange(0, m, block)
    r = np.exp(-np.pi * bw[c] / SR)
    a1 = -2 * r * np.cos(2 * np.pi * fc[c] / SR)
    a2 = r * r
    g = 1 + a1 + a2
    y = np.empty(m)
    zi = np.zeros(2)
    for i, s in enumerate(c):
        y[s:s + block], zi = signal.lfilter([g[i]], [1.0, a1[i], a2[i]], x[s:s + block], zi=zi)
    return y[pre:]


def tvbp(x, fc, bw, block: int = 64, circ: bool = False):
    """Time-varying band-pass (unity gain at centre)."""
    n = x.shape[-1]
    fc = np.broadcast_to(np.asarray(fc, float), (n,))
    bw = np.broadcast_to(np.asarray(bw, float), (n,))
    pre = 0
    if circ:
        pre = N(1.0) // block * block
        x, fc, bw = (np.concatenate([v[-pre:], v]) for v in (x, fc, bw))
    m = x.size
    c = np.arange(0, m, block)
    w = 2 * np.pi * np.clip(fc[c], 10, SR * 0.47) / SR
    al = np.sin(w) * np.sinh(np.clip(bw[c] / np.maximum(fc[c], 10), 0.002, 3) * 0.5)
    a0 = 1 + al
    y = np.empty(m)
    zi = np.zeros(2)
    for i, s in enumerate(c):
        b = al[i] / a0[i]
        y[s:s + block], zi = signal.lfilter(
            [b, 0.0, -b], [1.0, -2 * np.cos(w[i]) / a0[i], (1 - al[i]) / a0[i]], x[s:s + block], zi=zi)
    return y[pre:]


def warp(x, ratio, circ=False):
    """Read x at a variable speed; ratio is an array (same length as output)."""
    pos = np.cumsum(ratio) - ratio[0]
    if circ:
        pos = pos * (x.size / (pos[-1] + ratio[-1]))
        i = np.floor(pos).astype(int)
        f = pos - i
        g = lambda k: x[(i + k) % x.size]
    else:
        pos = np.minimum(pos, x.size - 3)
        i = np.floor(pos).astype(int)
        f = pos - i
        g = lambda k: x[np.clip(i + k, 0, x.size - 1)]
    a, b, c, d = g(-1), g(0), g(1), g(2)  # Catmull-Rom
    return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))


def sat(x, drive=1.0, asym=0.0):
    y = np.tanh(drive * x + asym) - np.tanh(asym)
    return y / np.tanh(drive)


def limiter(x, ceil_db=-1.0, circ=False, look=0.004):
    c = db(ceil_db)
    a = np.max(np.abs(np.atleast_2d(x)), axis=0)
    if a.max() <= c:
        return x
    g = np.minimum(1.0, c / np.maximum(a, 1e-9))
    w = N(look) | 1
    m = "wrap" if circ else "nearest"
    g = ndimage.minimum_filter1d(g, w * 2 + 1, mode=m)
    g = ndimage.uniform_filter1d(g, w, mode=m)
    g = ndimage.uniform_filter1d(g, w, mode=m)
    return x * g


# -------------------------------------------------------------------- rooms
def _decay_noise(n, rng, t60s, chans):
    """Late tail: octave-band noise with a separate decay per band."""
    bands = [(20, 125), (125, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 18000)]
    t = T(n)
    cen = [70, 180, 360, 720, 1450, 2900, 5700, 11000]
    tt = np.interp(np.log2(cen), np.log2([70, 700, 7000]), t60s)
    out = np.zeros((chans, n))
    f = sfft.rfftfreq(n, 1 / SR)
    lf = np.log2(np.maximum(f, 1))
    for (lo, hi), rt in zip(bands, tt):
        w = np.clip((lf - np.log2(lo)) * 3 + 0.5, 0, 1) * np.clip((np.log2(hi) - lf) * 3 + 0.5, 0, 1)
        e = np.exp(-6.9078 * t / rt)
        for c in range(chans):
            s = (rng.normal(size=f.size) + 1j * rng.normal(size=f.size)) * w
            out[c] += sfft.irfft(s, n) * np.sqrt(n) * e
    return out


@functools.lru_cache(maxsize=16)
def room(name: str, stereo: bool = False) -> np.ndarray:
    """Synthetic room impulse responses: image-source early part + diffuse tail.

    Wet only (direct sound excluded), energy-normalised to 1.
    """
    P = {  # dims (m), t60 low/mid/high, late start, early weight, brightness dB/oct of tail
        "small": ((4.0, 3.2, 2.7), (0.5, 0.35, 0.2), 0.012, 1.0, -2.0),
        "office": ((6.0, 5.0, 3.2), (0.7, 0.5, 0.3), 0.016, 0.9, -2.0),
        "corridor": ((14.0, 2.2, 3.0), (1.1, 0.9, 0.45), 0.018, 1.0, -1.5),
        "hall": ((18.0, 13.0, 9.0), (3.4, 2.9, 1.2), 0.045, 0.5, -1.5),
        "crypt": ((16.0, 9.0, 4.2), (3.0, 2.3, 0.9), 0.028, 0.7, -2.5),
        "stairs": ((3.0, 3.0, 11.0), (2.6, 2.0, 0.9), 0.02, 0.8, -2.0),
        "sealed": ((5.0, 5.0, 3.0), (2.2, 1.1, 0.4), 0.014, 0.9, -4.0),
        "cathedral": ((40.0, 22.0, 18.0), (7.0, 5.2, 1.7), 0.07, 0.25, -2.0),
        "score": ((26.0, 18.0, 12.0), (3.6, 2.9, 1.3), 0.05, 0.35, -1.5),
        "outside": ((90.0, 70.0, 60.0), (2.4, 1.6, 0.5), 0.12, 0.6, -3.0),
    }[name]
    dims, t60, late0, early, tilt = P
    ch = 2 if stereo else 1
    rng = rng_for("room_" + name, ch)
    n = N(max(t60) * 1.15)
    tail = _decay_noise(n, rng, t60, ch)
    k = N(late0)
    ramp = np.clip((np.arange(n) - k * 0.4) / (k * 1.6), 0, 1) ** 2
    tail *= ramp
    tail = eq(tail, lambda f: (np.maximum(f, 125) / 125) ** (tilt / 6.02))
    tail /= np.sqrt(np.sum(tail ** 2) / ch)
    er = np.zeros((ch, n))
    L = np.array(dims)
    src = L * np.array([0.37, 0.62, 0.45])
    rec = L * np.array([0.58, 0.41, 0.5])
    absorb = 0.72
    d0 = np.linalg.norm(src - rec)
    for ix in range(-3, 4):
        for iy in range(-3, 4):
            for iz in range(-3, 4):
                o = abs(ix) + abs(iy) + abs(iz)
                if o == 0 or o > 5:
                    continue
                im = np.array([ix, iy, iz]) * L + np.where(np.array([ix, iy, iz]) % 2, L - src, src)
                v = im - rec
                d = np.linalg.norm(v)
                i = N((d - d0) / 343.0) + int(rng.integers(0, 9))
                if 0 < i < n - 1:
                    a = absorb ** o * d0 / d * rng.choice([-1, 1], p=[0.3, 0.7])
                    if ch == 2:
                        p = np.clip(v[0] / d * 0.8, -1, 1)
                        er[0, i] += a * np.sqrt(0.5 * (1 - p))
                        er[1, min(n - 1, i + int(8 * p) + 8)] += a * np.sqrt(0.5 * (1 + p))
                    else:
                        er[0, i] += a
    er = lp(er, 5500, 1)
    er /= np.sqrt(np.sum(er ** 2) / ch) + 1e-12
    ir = early * er + tail
    ir = hp(ir, 35, 1)
    ir /= np.sqrt(np.sum(ir ** 2) / ch)
    return ir if stereo else ir[0]


def verb(x, name, wet_db=-12.0, dry_db=0.0, circ=False, stereo=None, tail=True, pre=0.0):
    """Mix x with a synthetic room. Mono stays mono unless stereo=True."""
    st = (x.ndim == 2) if stereo is None else stereo
    ir = room(name, st)
    if pre:
        ir = np.concatenate([np.zeros(ir.shape[:-1] + (N(pre),)), ir], axis=-1)
    if st and x.ndim == 1:
        x = np.stack([x, x])
    if circ:
        return db(dry_db) * x + db(wet_db) * conv(x, ir, True)
    w = conv(x, ir)
    if not tail:
        w = w[..., :x.shape[-1]]
    return db(dry_db) * pad(x, w.shape[-1]) + db(wet_db) * w


# --------------------------------------------------------------------- mixer
class Mix:
    """Event canvas with buses; wraps events around when loop=True."""

    def __init__(self, dur: float, ch: int = 2, loop: bool = True):
        self.n, self.ch, self.loop = N(dur), ch, loop
        self.dur = dur
        self.bus: dict[str, np.ndarray] = {}

    def b(self, name):
        if name not in self.bus:
            self.bus[name] = np.zeros((self.ch, self.n))
        return self.bus[name]

    def _put(self, row, x, i):
        n = self.n
        if self.loop:
            i %= n
            k = 0
            while k < x.size:
                m = min(n - i, x.size - k)
                row[i:i + m] += x[k:k + m]
                k += m
                i = 0
        elif i < n:
            if i < 0:
                x, i = x[-i:], 0
            m = min(n - i, x.size)
            if m > 0:
                row[i:i + m] += x[:m]

    def add(self, x, t=0.0, g=0.0, pan=0.0, bus="dry"):
        B, i, a = self.b(bus), N(t), db(g)
        if self.ch == 1:
            self._put(B[0], (x if x.ndim == 1 else x.mean(0)) * a, i)
            return
        if x.ndim == 2:
            self._put(B[0], x[0] * a, i)
            self._put(B[1], x[1] * a, i)
            return
        th = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        itd = int(round(abs(pan) * 0.00035 * SR))
        self._put(B[0], x * a * np.cos(th) * 1.189, i + (itd if pan > 0 else 0))
        self._put(B[1], x * a * np.sin(th) * 1.189, i + (itd if pan < 0 else 0))

    def out(self, sends=None):
        """sends = {bus: (room, wet dB, dry dB)}; other buses are summed dry."""
        y = np.zeros((self.ch, self.n))
        sends = sends or {}
        for k, x in self.bus.items():
            if k in sends:
                r, w, d = sends[k]
                y += db(d) * x + db(w) * conv(x, np.atleast_2d(room(r, self.ch == 2)), self.loop, self.n)
            else:
                y += x
        return y if self.ch == 2 else y[0]


# ----------------------------------------------------------------- loudness
def _kweight(x, circ=False):
    s1 = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, 0.73248077421585]])
    s2 = np.array([[1.0, -2.0, 1.0, 1, -1.99004745483398, 0.99007225036621]])
    return _run(s2, _run(s1, x, circ), circ)


def block_loudness(x, circ=False):
    x = np.atleast_2d(x)
    k = _kweight(x, circ)
    p = np.sum(k * k, axis=0)
    w, h = N(0.4), N(0.1)
    if p.size < w:
        p = np.pad(p, (0, w - p.size))
    c = np.concatenate([[0], np.cumsum(p)])
    s = np.arange(0, p.size - w + 1, h)
    e = (c[s + w] - c[s]) / w
    return -0.691 + 10 * np.log10(np.maximum(e, 1e-14))


def lufs(x, circ=False):
    l = block_loudness(x, circ)
    g = l[l > -70]
    if g.size == 0:
        return -120.0
    m = lambda v: 10 * np.log10(np.mean(10 ** ((v + 0.691) / 10))) - 0.691
    g2 = g[g > m(g) - 10]
    return float(m(g2))


def momentary_max(x):
    return float(block_loudness(x).max())
