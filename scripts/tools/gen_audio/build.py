"""Render every sound in parallel, master it, encode OGG Vorbis and write index.json.

usage: python build.py [--workers 2] [--only substring ...] [--index]
Each file is a pure function of its name (seeded), so any one can be rebuilt alone.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import traceback

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "audio")

import numpy as np  # noqa: E402

from scipy.ndimage import uniform_filter1d  # noqa: E402
from dsp import N, SR, block_loudness, conv, db, fade, hp, limiter, lufs, momentary_max, rng_for  # noqa: E402
from registry import load_all  # noqa: E402
from specview import decode  # noqa: E402

BODY = {"voice", "music", "ambience"}


def loudness(x, s):
    return lufs(x, True) if s.loop or s.path.split("/")[0] in ("voice", "music") else momentary_max(x)


def trim(x, floor=-66):
    a = np.max(np.abs(np.atleast_2d(x)), axis=0)
    ok = np.flatnonzero(a > a.max() * db(floor))
    if ok.size == 0:
        return x
    i, j = max(0, ok[0] - N(.001)), min(a.size, ok[-1] + N(.02))
    return x[..., i:j]


def master(x, s):
    if not np.all(np.isfinite(x)):
        raise ValueError("non-finite samples")
    x = hp(x, s.hp, 2, circ=s.loop)
    if s.loop:
        x = x - x.mean(axis=-1, keepdims=True)
    else:
        x = fade(x if s.keep else trim(x), .0008, min(.04, x.shape[-1] / SR * .1))
        x = np.concatenate([x, np.zeros(x.shape[:-1] + (160,))], axis=-1)  # single-page Ogg files lose their last 128 samples
    for _ in range(3):  # limiting changes loudness a little: iterate
        x = x * db(s.level - loudness(x, s))
        x = limiter(x, s.peak, s.loop)
    return x


def encode(x, path, q):
    ch = 1 if x.ndim == 1 else 2
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = np.atleast_2d(x).T.astype("<f4").tobytes()
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(ch), "-i", "-", "-map_metadata", "-1",
                        "-c:a", "libvorbis", "-q:a", str(q), path], input=raw, capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode())


def seam(x):
    """Loop-point check: worst sample step at the join against the steps inside."""
    a = np.atleast_2d(x)
    d = np.abs(np.diff(a, axis=-1))
    j = np.abs(a[:, 0] - a[:, -1]).max()
    k = N(.004)
    w = np.concatenate([a[:, -k:], a[:, :k]], axis=1)
    j2 = np.abs(np.diff(w, 2, axis=-1)).max()
    d2 = np.abs(np.diff(a, 2, axis=-1)).max(0)
    return float(j / (np.percentile(d, 99.9) + 1e-9)), float(j2 / (np.percentile(d2, 99.95) + 1e-9))


def quiet_joins(x, k=5):
    """Candidate loop points where every channel is smooth and near zero."""
    a = np.atleast_2d(x)
    act = np.sum(np.abs(np.diff(a, 2, axis=-1, append=a[:, :2])), axis=0)
    act = uniform_filter1d(act, N(.012), mode="wrap") + .02 * np.sum(np.abs(a), axis=0) + np.sum(np.abs(a - np.roll(a, 1, axis=-1)), axis=0)
    out = []
    act = act.copy()
    for _ in range(k):
        i = int(np.argmin(act))
        out.append(i)
        act[max(0, i - N(.5)):i + N(.5)] = np.inf
    return out


def render(path):
    s = load_all()[path]
    t0 = time.time()
    try:
        rng = rng_for(path)
        x = s.fn(rng) if s.index is None else s.fn(rng, s.index)
        x = np.asarray(x, float)
        if s.ch == 1 and x.ndim == 2:
            x = x.mean(0)
        x = master(x, s)
        f = os.path.join(OUT, path + ".ogg")
        if s.loop and not s.turn:
            x = np.roll(x, N(.08), axis=-1)  # join just before the downbeat, not on it
        turns = quiet_joins(x) if s.loop and s.turn else [0]
        best = None
        for i in turns:  # the codec adds its own error at the ends: keep the cleanest decoded join
            encode(np.roll(x, -i, axis=-1), f, s.q)
            y = decode(f)
            r = max(seam(y)) if s.loop else 0
            if best is None or r < best[0]:
                best = (r, i)
            if r < .6:
                break
        x = np.roll(x, -best[1], axis=-1)
        encode(x, f, s.q)
        y = decode(f)
        pk = np.abs(y).max()
        if pk > db(-1.0) - 1e-4:  # codec overshoot
            x = x * db(-1.15) / pk
            encode(x, f, s.q)
            y = decode(f)
        e = describe(path, s, y, os.path.getsize(f))
        e["samples_ok"] = y.shape[-1] == x.shape[-1] or (not s.loop and 0 < x.shape[-1] - y.shape[-1] <= 160)
        e["secs"] = round(time.time() - t0, 1)
        return e
    except Exception:
        return {"id": os.path.basename(path), "path": path, "error": traceback.format_exc()}


def describe(path, s, y, size):
    a = np.abs(y)
    pk = a.max()
    e = {"id": os.path.basename(path), "path": f"res://assets/audio/{path}.ogg", "category": path.split("/")[0],
         "duration": round(y.shape[-1] / SR, 4), "loop": s.loop, "channels": 1 if y.ndim == 1 else 2,
         "loudness_lufs": round(lufs(y, s.loop), 1), "momentary_max_lufs": round(momentary_max(y), 1),
         "peak_dbfs": round(float(20 * np.log10(pk + 1e-9)), 2),
         "crest_db": round(float(20 * np.log10(pk / (np.sqrt(np.mean(y * y)) + 1e-12) + 1e-12)), 1),
         "dc": round(float(np.max(np.abs(np.mean(np.atleast_2d(y), axis=-1)))), 6), "bytes": size, "generator": s.module + ".py", "method": s.method}
    if s.loop:
        j, j2 = seam(y)
        e["seam_step_ratio"], e["seam_curv_ratio"] = round(j, 3), round(j2, 3)
    return e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    S = load_all()
    todo = [p for p in S if not a.only or any(o in p for o in a.only)]
    todo.sort(key=lambda p: (not p.startswith("music"), not S[p].loop))
    from concurrent.futures import ProcessPoolExecutor, as_completed
    db_path = os.path.join(OUT, "index.json")
    old = {}
    if os.path.exists(db_path):
        old = {e["path"]: e for e in json.load(open(db_path, encoding="utf-8"))["sounds"]}
    bad = 0
    with ProcessPoolExecutor(min(2, a.workers)) as ex:
        for f in as_completed([ex.submit(render, p) for p in todo]):
            e = f.result()
            if "error" in e:
                bad += 1
                print("FAIL", e["path"], e["error"][-700:], flush=True)
                continue
            w = "" if e["samples_ok"] else " LENGTH!"
            if e["loop"] and (e["seam_step_ratio"] > 1.0 or e["seam_curv_ratio"] > 1.3):
                w += " SEAM"
            print(f'{e["id"]:28s} {e["secs"]:6.1f}s dur {e["duration"]:7.2f} I {e["loudness_lufs"]:6.1f} M {e["momentary_max_lufs"]:6.1f} '
                  f'pk {e["peak_dbfs"]:6.1f} cr {e["crest_db"]:5.1f} {e["bytes"] // 1024:5d}k ' + (f'seam {e["seam_step_ratio"]:.2f}/{e["seam_curv_ratio"]:.2f}' if e["loop"] else "") + w, flush=True)
            e.pop("secs"), e.pop("samples_ok")
            old[e["path"]] = e
    keep = {f"res://assets/audio/{p}.ogg" for p in S}
    L = sorted((e for k, e in old.items() if k in keep), key=lambda e: e["path"])
    json.dump({"format": 1, "sample_rate": SR, "note": "Procedural synthesis; see documentation/AUDIO_CREDITS.md. Set loop on the stream where loop is true.",
               "count": len(L), "total_bytes": sum(e["bytes"] for e in L), "sounds": L}, open(db_path, "w", encoding="utf-8", newline="\n"), indent=1)
    print(f"{len(todo) - bad} ok, {bad} failed; index {len(L)}/{len(S)}; {sum(e['bytes'] for e in L) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
