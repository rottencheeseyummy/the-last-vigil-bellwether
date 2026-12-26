"""Spectrogram + waveform contact sheets for visual checking (needs Pillow).

usage: python specview.py OUT.png file1.ogg file2.ogg ...   (or call sheet())
"""
from __future__ import annotations

import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import signal

SR = 48000
_C = np.array([[0, 0, 4], [30, 12, 70], [87, 16, 110], [136, 34, 106], [187, 55, 84], [227, 89, 51], [249, 140, 10], [249, 201, 50], [252, 255, 164]], float)


def cmap(u):
    u = np.clip(u, 0, 1) * (len(_C) - 1)
    i = np.minimum(u.astype(int), len(_C) - 2)
    f = (u - i)[..., None]
    return (_C[i] * (1 - f) + _C[i + 1] * f).astype(np.uint8)


def decode(path, ch=None):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=channels", "-of", "csv=p=0", path], capture_output=True, text=True)
    c = int(p.stdout.strip().split(",")[0])
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ar", str(SR), "-"], capture_output=True)
    x = np.frombuffer(r.stdout, np.float32).astype(float).reshape(-1, c).T
    return x if c > 1 else x[0]


def panel(x, title, w=460, h=230, floor=-95, fmin=30):
    m = x.mean(0) if x.ndim == 2 else x
    m = np.asarray(m)
    nper = 2048 if m.size > SR else 1024
    if m.size < nper:
        m = np.pad(m, (0, nper - m.size))
    hop = max(1, min(nper, (m.size - nper) // w))
    f, t, S = signal.stft(m, SR, nperseg=nper, noverlap=nper - hop, nfft=4096, boundary=None)
    P = np.abs(S) ** 2
    k = P.shape[1]
    if k > w:  # max-pool so short events stay visible in long files
        e = np.linspace(0, k, w + 1).astype(int)
        P = np.maximum.reduceat(P, e[:-1], axis=1)
    D = 10 * np.log10(P + 1e-18)
    ys = np.exp(np.linspace(np.log(20000), np.log(fmin), h))
    yi = np.clip(np.searchsorted(f, ys), 0, f.size - 1)
    xi = np.linspace(0, D.shape[1] - 1, w).astype(int)
    img = cmap((D[yi][:, xi] - floor) / (-floor - 10))
    im = Image.new("RGB", (w, h + 62), (12, 12, 14))
    im.paste(Image.fromarray(img), (0, 14))
    d = ImageDraw.Draw(im)
    for hz in (100, 1000, 10000):
        y = 14 + int(np.interp(np.log(hz), [np.log(fmin), np.log(20000)], [h, 0]))
        d.line([(0, y), (6, y)], fill=(255, 255, 255))
        d.text((8, y - 5), {100: "100", 1000: "1k", 10000: "10k"}[hz], fill=(200, 200, 200))
    d.text((3, 1), f"{title}  {m.size / SR:.2f}s pk{20 * np.log10(np.max(np.abs(x)) + 1e-9):.1f}", fill=(255, 230, 160))
    seg_ = np.array_split(m, w)
    mx = np.array([s.max() if s.size else 0 for s in seg_])
    mn = np.array([s.min() if s.size else 0 for s in seg_])
    g = 22 / max(1e-6, np.abs(m).max())
    for i in range(w):
        d.line([(i, h + 38 - mx[i] * g), (i, h + 38 - mn[i] * g)], fill=(110, 190, 170))
    return im


def sheet(items, out, cols=4, **kw):
    ims = [panel(x, t, **kw) for t, x in items]
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (cols * (w + 6), rows * (h + 6)), (40, 40, 44))
    for i, im in enumerate(ims):
        S.paste(im, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    S.save(out)


if __name__ == "__main__":
    import os
    sheet([(os.path.basename(p)[:-4], decode(p)) for p in sys.argv[2:]], sys.argv[1])
