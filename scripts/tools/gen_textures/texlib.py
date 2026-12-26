"""Shared helpers for the procedural texture generators (THE LAST VIGIL).

Every field is periodic, so every tiling set is seamless by construction.
Colours are sRGB floats 0..1, heights are millimetres, image row 0 is V = 0.
"""
import os
import numpy as np
import scipy.fft as sfft
from scipy.ndimage import map_coordinates
from scipy.special import erf
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw

F = np.float32
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT_MAT = os.environ.get("TEX_OUT_MAT", os.path.join(ROOT, "assets", "textures", "materials"))
OUT_ENV = os.environ.get("TEX_OUT_ENV", os.path.join(ROOT, "assets", "textures", "environment"))
N = int(os.environ.get("TEX_SIZE", "2048"))
WORKERS = 3


# ---------------------------------------------------------------- basics
def grid(h=None, w=None):
    """x, y in 0..1 (pixel centres)."""
    h = h or N
    w = w or h
    y, x = np.mgrid[0:h, 0:w].astype(F)
    return (x + 0.5) / w, (y + 0.5) / h


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    if isinstance(a, np.ndarray) and a.ndim == 3 or isinstance(b, np.ndarray) and b.ndim == 3:
        if isinstance(t, np.ndarray) and t.ndim == 2:
            t = t[..., None]
    elif isinstance(t, np.ndarray) and t.ndim == 2 and (np.ndim(a) == 1 or np.ndim(b) == 1):
        t = t[..., None]
    return a + (b - a) * t


def col(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def ramp(t, stops):
    p = [s[0] for s in stops]
    c = np.stack([col(s[1]) for s in stops])
    return np.stack([np.interp(t, p, c[:, i]) for i in range(3)], -1).astype(F)


def mul(c, f):
    return c * (f[..., None] if isinstance(f, np.ndarray) and f.ndim == 2 else f)


def spec(seed, lo, hi, beta=1.0, ax=1.0, ay=1.0, size=None):
    """Periodic gaussian field, mean 0 std 1. lo/hi = cycles per tile, amplitude ~ f^-beta.
    ax/ay > 1 stretch the features along that axis. size = N or (h, w)."""
    h, w = (size, size) if isinstance(size, int) else (size or (N, N))
    rng = np.random.default_rng(seed)
    fy = np.abs(np.fft.fftfreq(h, 1.0 / h)).astype(F)[:, None] * ay
    fx = np.arange(w // 2 + 1, dtype=F)[None] * ax
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1
    amp = f ** (-beta - 0.5) * sm(lo * 0.6, lo * 1.1, f) * (1 - sm(hi * 0.8, hi * 1.3, f))
    amp[0, 0] = 0
    sp = (rng.standard_normal(f.shape, F) + 1j * rng.standard_normal(f.shape, F)) * amp
    g = sfft.irfft2(sp.astype(np.complex64), s=(h, w), workers=WORKERS)
    return ((g - g.mean()) / (g.std() + 1e-9)).astype(F)


def U(g):
    """gaussian field -> uniform 0..1 (so a threshold equals a coverage)."""
    return (0.5 * (1 + erf(g * 0.70710678))).astype(F)


def blur(img, s, sy=None):
    if s <= 0:
        return img
    if img.ndim == 3:
        return np.stack([blur(img[..., i], s, sy) for i in range(img.shape[2])], -1)
    sy = s if sy is None else sy
    h, w = img.shape
    fy = np.fft.fftfreq(h).astype(F)[:, None]
    fx = np.fft.rfftfreq(w).astype(F)[None]
    k = np.exp(-2 * np.pi ** 2 * ((fx * s) ** 2 + (fy * sy) ** 2))
    return sfft.irfft2(sfft.rfft2(img.astype(F), workers=WORKERS) * k, s=(h, w), workers=WORKERS).astype(F)


def warp(img, dx, dy, order=1, mode="grid-wrap"):
    """sample img at (x+dx, y+dy), pixels."""
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(F)
    c = [y + dy, x + dx]
    if img.ndim == 3:
        return np.stack([map_coordinates(img[..., i], c, order=order, mode=mode, output=F) for i in range(img.shape[2])], -1)
    return map_coordinates(img, c, order=order, mode=mode, output=F)


def shift(img, ox, oy):
    """per-pixel integer offsets (e.g. looked up from a block id) -> breaks noise up per block."""
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    return img[(y + oy.astype(np.int64)) % h, (x + ox.astype(np.int64)) % w]


def voronoi(seed, n, size=None, warpf=None, jitter=None, ax=1.0):
    """F1, F2 distances (tile units) and cell id. jitter: None random, else jittered grid of n x n. ax: x stretch"""
    s = size or N
    rng = np.random.default_rng(seed)
    if jitter is None:
        p = rng.random((n, 2))
    else:
        gy, gx = np.mgrid[0:n, 0:n]
        p = (np.stack([gx, gy], -1).reshape(-1, 2) + 0.5 + (rng.random((n * n, 2)) - 0.5) * jitter) / n
    p = (p % 1.0) * [ax, 1]
    x, y = grid(s)
    x = x * ax
    if warpf is not None:
        x = (x + warpf[0]) % ax
        y = (y + warpf[1]) % 1.0
    x = np.minimum(x, np.nextafter(F(ax), F(0)))
    y = np.minimum(y, np.nextafter(F(1), F(0)))
    d, i = cKDTree(p, boxsize=[ax, 1]).query(np.stack([x.ravel(), y.ravel()], -1), k=2, workers=WORKERS)
    return d[:, 0].reshape(s, s).astype(F), d[:, 1].reshape(s, s).astype(F), i[:, 0].reshape(s, s)


def scratches(seed, n, length, width=1, ang=None, spread=np.pi, size=None, curve=0.15, amp=(0.3, 1.0), ss=1):
    """anti-aliased wrapped scratch mask 0..1. length px range."""
    s = size or N
    rng = np.random.default_rng(seed)
    im = Image.new("L", (s * ss, s * ss), 0)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = rng.random(2) * s
        a = (0 if ang is None else ang) + (rng.random() - 0.5) * spread
        L = rng.uniform(*length)
        k = rng.normal(0, curve) / max(L, 1)
        pts = []
        for t in np.linspace(0, L, 9):
            aa = a + k * t
            pts.append((x + np.cos(aa) * t, y + np.sin(aa) * t))
        v = int(255 * rng.uniform(*amp))
        pts = np.array(pts)
        for ox in (-s, 0, s):
            for oy in (-s, 0, s):
                q = pts + [ox, oy]
                if q[:, 0].max() < 0 or q[:, 0].min() > s or q[:, 1].max() < 0 or q[:, 1].min() > s:
                    continue
                d.line([tuple(p * ss) for p in q], fill=v, width=max(1, int(width * ss)))
    if ss > 1:
        im = im.resize((s, s), Image.BOX)
    return np.asarray(im, F) / 255


def ridge_cracks(seed, cells, w, wander=0.02, size=None, lo=3, hi=80):
    """thin angular crack network: 1 on the crack, w = half width in px, wander scales the bending.
    The warp gradient stays below 1, otherwise cracks fold into closed loops."""
    s = size or N
    c = max(np.sqrt(cells), 1.5)
    k = min(wander * 4, 1.0)
    ws = []
    for j in (1, 2):
        ws.append(k * (0.10 / c * spec(seed + j, c * 0.8, c * 3, 1.2, size=s)
                       + 0.016 / c * spec(seed + j + 50, c * 4, c * 20, 1.1, size=s)) + 0.0004 * spec(seed + j + 70, 60, 300, 0.6, size=s))
    f1, f2, i = voronoi(seed, cells, s, ws)
    e = (f2 - f1) * s * 0.5
    var = 0.35 + 0.75 * sm(-1.2, 1.4, spec(seed + 90, c * 1.5, c * 16, 0.9, size=s))      # width changes along the run
    return np.clip(1.25 - e / (w * var), 0, 1), e, i


def blotch(seed, lo, hi, beta=1.2, ax=1.0, ay=1.0, brk=0.42):
    """stain field: large shapes whose edges are broken up by grain, so nothing looks airbrushed."""
    g = spec(seed, lo, hi, beta, ax, ay) + brk * spec(seed + 500, hi, 700, 0.75, ax ** 0.5, ay ** 0.5) \
        + 0.3 * spec(seed + 501, lo * 4, hi * 6, 0.8, ax, ay)
    return g / np.sqrt(1 + brk * brk + 0.09)


# ---------------------------------------------------------------- map derivation
def normal_from_height(h, mm_per_px, strength=1.0, wrap=True):
    k = strength / mm_per_px
    if wrap:
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * k
        dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * k
    else:
        dy, dx = np.gradient(h)
        dx, dy = dx * k, dy * k
    n = np.stack([-dx, dy, np.ones_like(h)], -1)          # OpenGL: +Y (green) points up the image
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def ao_from_height(h, scales=(3, 9, 28), depth=(0.7, 1.6, 3.5), strength=0.8):
    ao = np.ones_like(h)
    for s, d in zip(scales, depth):
        ao *= 1 - strength * np.clip((blur(h, s) - h) / (d * 2.2), 0, 0.85) * 0.75
    return np.clip(ao, 0, 1)


def save(path, a, quant=None):
    a = np.clip(a, 0, 1)
    im = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
    im.save(path, compress_level=4)


def write_import(path, kind, size_limit=0):
    """Godot import side-car so that a headless import picks the right compression the first time."""
    normal = 1 if kind == "normal" else 2
    params = f"""[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://{os.path.relpath(path, ROOT).replace(os.sep, '/') if path.startswith(ROOT) else 'tex/' + os.path.basename(path)}"

[params]

compress/mode={0 if kind == 'ui' else 2}
compress/high_quality={'true' if kind in ('albedo', 'alpha') else 'false'}
compress/lossy_quality=0.7
compress/hdr_compression=1
compress/normal_map={normal}
compress/channel_pack=0
mipmaps/generate={'false' if kind == 'ui' else 'true'}
mipmaps/limit=-1
roughness/mode=1
roughness/src_normal=""
process/fix_alpha_border={'true' if kind == 'alpha' else 'false'}
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit={size_limit}
detect_3d/compress_to=0
"""
    if not os.path.exists(path + ".import"):
        with open(path + ".import", "w", newline="\n") as f:
            f.write(params)


def write_set(name, albedo, height, rough, metal=0.0, tile_mm=2000.0, nstrength=1.0, ao=None,
              ao_strength=0.8, save_height=False, extra_normal=None, out=None, wrap=True, bake_ao=0.25):
    out = out or OUT_MAT
    os.makedirs(out, exist_ok=True)
    h, w = height.shape
    if ao is None:
        ao = ao_from_height(height, strength=ao_strength)
    n = normal_from_height(height, tile_mm / w, nstrength, wrap)
    r = np.broadcast_to(np.asarray(rough, F), (h, w))
    m = np.broadcast_to(np.asarray(metal, F), (h, w))
    p = os.path.join(out, name + "_")
    alb = albedo * (1 - bake_ao * (1 - ao))[..., None] if bake_ao else albedo
    save(p + "albedo.png", alb)
    save(p + "normal.png", n)
    save(p + "orm.png", np.stack([ao, np.clip(r, 0.03, 1), m], -1))
    write_import(p + "albedo.png", "albedo")
    write_import(p + "normal.png", "normal")
    write_import(p + "orm.png", "orm")
    if save_height:
        lo, hi = np.percentile(height, [0.05, 99.95])
        save(p + "height.png", (height - lo) / (hi - lo + 1e-6))
        write_import(p + "height.png", "orm")


# ---------------------------------------------------------------- vector drawing
def leaf_poly(p0, p1, p2, p3, width, n=28, taper=(0.55, 1.4), serr=0, serr_amp=0.0):
    """leaf / stroke outline around a cubic bezier. width in the same unit as the points."""
    t = np.linspace(0, 1, n)[:, None]
    P = [np.asarray(p, float) for p in (p0, p1, p2, p3)]
    c = (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3]
    d = np.gradient(c, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    w = width * np.sin(np.pi * t[:, 0] ** taper[0]) ** (1 / taper[1])
    if serr:
        w = w * (1 - serr_amp * np.abs(np.sin(np.pi * serr * t[:, 0])))
    return np.concatenate([c + nrm * w[:, None], (c - nrm * w[:, None])[::-1]])
