"""python run_all.py [name ...]   regenerates every texture (or the named ones) with 6 worker processes."""
import os
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
import sys, time, importlib, traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

MODULES = ["mat_stone", "mat_wood", "mat_fabric", "mat_metal", "mat_misc", "env_paintings", "env_unique", "env_decals", "env_paper"]


def jobs():
    here = os.path.dirname(os.path.abspath(__file__))
    out = []
    for m in MODULES:
        if os.path.exists(os.path.join(here, m + ".py")):
            out += [(m, f.__name__) for f in importlib.import_module(m).JOBS]
    return out


def run(m, f):
    t = time.time()
    try:
        getattr(importlib.import_module(m), f)()
        return f, time.time() - t, None
    except Exception:
        return f, time.time() - t, traceback.format_exc()


if __name__ == "__main__":
    want = set(sys.argv[1:])
    js = [j for j in jobs() if not want or j[1] in want or j[0] in want]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=int(os.environ.get("TEX_WORKERS", "6"))) as ex:
        for fu in as_completed([ex.submit(run, *j) for j in js]):
            f, t, err = fu.result()
            print(f"{f:22s} {t:6.1f}s {'ok' if not err else err}", flush=True)
    print(f"total {time.time() - t0:.1f}s")
