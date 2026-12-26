"""python preview.py out.png name [name ...]   relit contact sheet (raking light) for a quick look."""
import sys
from texlib import *


def lit(name, crop=None, light=(-0.55, 0.45, 0.6), spec_p=True):
    p = os.path.join(OUT_MAT, name + "_")
    a, n, o = [np.asarray(Image.open(p + k + ".png").convert("RGB"), F) / 255 for k in ("albedo", "normal", "orm")]
    if crop:
        y, x, s = crop
        a, n, o = a[y:y + s, x:x + s], n[y:y + s, x:x + s], o[y:y + s, x:x + s]
    n = n * 2 - 1
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    l = np.array(light, F); l /= np.linalg.norm(l)
    hv = l + np.array([0, 0, 1], F); hv /= np.linalg.norm(hv)
    nl, nh = np.clip(n @ l, 0, 1), np.clip(n @ hv, 0, 1)
    r = o[..., 1] ** 2 + 1e-3
    D = r * r / (np.pi * ((nh * nh) * (r * r - 1) + 1) ** 2)
    lin = a ** 2.2
    f0 = 0.04 * (1 - o[..., 2:]) + lin * o[..., 2:]
    c = lin * (1 - o[..., 2:]) * (nl * 1.5 + 0.18 * o[..., 0])[..., None] + f0 * (np.clip(D, 0, 12) * nl * 0.9 + 0.5 * o[..., 2])[..., None]
    return np.clip(c * 1.6, 0, 1) ** (1 / 2.2)


if __name__ == "__main__":
    out, names = sys.argv[1], sys.argv[2:]
    rows = []
    for nm in names:
        full = Image.fromarray((lit(nm) * 255).astype(np.uint8)).resize((700, 700), Image.LANCZOS)
        cr = Image.fromarray((lit(nm, (300, 300, 700)) * 255).astype(np.uint8))
        rows.append(np.concatenate([np.asarray(full), np.asarray(cr)], 1))
    k = 2 if len(rows) > 1 else 1
    if len(rows) % k:
        rows.append(np.zeros_like(rows[0]))
    g = np.concatenate([np.concatenate(rows[i:i + k], 1) for i in range(0, len(rows), k)], 0)
    Image.fromarray(g).save(out)
