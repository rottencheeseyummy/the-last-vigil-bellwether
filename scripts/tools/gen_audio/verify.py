"""Numerical checks on the encoded files: presence, peak, DC, loop join, length, bell partial decay."""
import json
import os
import sys

import numpy as np
from scipy import signal

from build import OUT, seam
from dsp import SR, db, momentary_max
from registry import load_all
from specview import decode


def check(p):
    s = load_all()[p]
    f = os.path.join(OUT, p + ".ogg")
    if not os.path.exists(f):
        return p, ["missing"], {}
    x = decode(f)
    a = np.atleast_2d(x)
    bad = []
    pk = 20 * np.log10(np.abs(a).max() + 1e-12)
    if pk > -0.95:
        bad.append(f"peak {pk:.2f}")
    m = momentary_max(a)
    if m < -50:
        bad.append(f"near silent {m:.0f} LUFS")
    dc = np.abs(a.mean(1)).max()
    if dc > 1e-3:
        bad.append(f"dc {dc:.5f}")
    if (a.shape[0] == 2) != (s.ch == 2):
        bad.append("channels")
    if s.loop:
        j, c = seam(x)
        if j > 1 or c > 1.3:
            bad.append(f"seam {j:.2f}/{c:.2f}")
        k = int(.05 * SR)  # level either side of the join against the rest of the file
        e = np.sqrt(np.mean(np.concatenate([a[:, -k:], a[:, :k]], 1) ** 2))
        if e < 1e-5 and "ring" not in p and "breath" not in p and "weep" not in p and "heart" not in p:
            bad.append("silent join")
    else:
        q = np.abs(a[:, -24:]).max()  # a cut tail clicks; an attack at sample 0 does not
        if q > db(-50):
            bad.append(f"tail {20 * np.log10(q):.0f} dB")
        if np.abs(a[:, 0]).max() > db(-24):
            bad.append("starts mid-wave")
    flat = np.mean(np.abs(a) > .985 * np.abs(a).max())
    if flat > 2e-3:
        bad.append(f"flat tops {flat:.4f}")
    return p, bad, {}


def bell_decay():
    x = decode(os.path.join(OUT, "interactions/bell_ring_1.ogg"))
    f, t, S = signal.stft(x, SR, nperseg=8192, noverlap=8192 - 1024)
    M = 20 * np.log10(np.abs(S) + 1e-9)
    print("Vigil Bell partials: Hz, ratio to strike note, level, T60 from the slope, beat rate")
    for r in (.5015, 1, 1.1885, 1.506, 2, 2.664, 3.011, 4.17, 5.43, 6.79, 8.22):
        i = int(round(587.33 * r / (SR / 8192)))
        y = M[i - 1:i + 2].max(0)
        k = int(np.argmax(y))
        end = k + int(np.argmax(y[k:] < y[k] - 42)) if np.any(y[k:] < y[k] - 42) else y.size
        c = np.polyfit(t[k:end], y[k:end], 1)
        res = signal.detrend(y[k:end])
        z = np.abs(np.fft.rfft(res * np.hanning(res.size), 4096))
        fr = np.fft.rfftfreq(4096, t[1] - t[0])
        z[fr < .12] = 0
        print(f"  {587.33 * r:7.0f}  {r:5.2f}  {y[k]:6.1f} dB  T60 {-60 / c[0]:5.1f} s  beat {fr[np.argmax(z)]:.2f} Hz")


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    S = load_all()
    n = 0
    with ProcessPoolExecutor(2) as ex:
        for p, bad, info in ex.map(check, S):
            if bad:
                n += 1
                print("!!", p, "; ".join(bad))
    print(len(S), "files checked,", n, "flagged")
    print("size MB", round(sum(e["bytes"] for e in json.load(open(os.path.join(OUT, "index.json"), encoding="utf-8"))["sounds"]) / 1e6, 1))
    bell_decay()
    sys.exit(n > 0)
