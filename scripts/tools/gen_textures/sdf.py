"""Tiny numpy SDF ray-marcher: gives the paintings and the old photograph real form, light and shadow before they are painted over."""
from texlib import *

L_ = lambda p: np.sqrt((p * p).sum(-1))
A = lambda *v: np.array(v, F)


def ell(p, c, r):
    q = (p - A(*c))
    r = A(*r)
    k0, k1 = L_(q / r), L_(q / (r * r))
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def cap(p, a, b, ra, rb=None):
    a, b = A(*a), A(*b)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return L_(pa - h[:, None] * ba) - (ra + ((rb if rb is not None else ra) - ra) * h)


def box(p, c, b, r=0.0):
    q = np.abs(p - A(*c)) - A(*b)
    return L_(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r


def rot(p, ang, axis="y", c=(0, 0, 0)):
    q = p - A(*c)
    s, k = np.sin(ang), np.cos(ang)
    x, y, z = q[:, 0], q[:, 1], q[:, 2]
    if axis == "y":
        q = np.stack([k * x - s * z, y, s * x + k * z], -1)
    elif axis == "x":
        q = np.stack([x, k * y - s * z, s * y + k * z], -1)
    else:
        q = np.stack([k * x - s * y, s * x + k * y, z], -1)
    return (q + A(*c)).astype(F)


def su(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def ss(a, b, k):                                         # a minus b
    h = np.clip(0.5 - 0.5 * (a + b) / k, 0, 1)
    return a + (-b - a) * h + k * h * (1 - h)


def un(*dm):
    d, m = dm[0]
    m = np.full(d.shape, m) if np.isscalar(m) else m
    for d2, m2 in dm[1:]:
        m = np.where(d2 < d, m2, m)
        d = np.minimum(d, d2)
    return d, m


def march(scene, w, h, eye, target, fov, steps=70, tmax=30.0):
    eye, target = A(*eye), A(*target)
    f = target - eye; f /= np.linalg.norm(f)
    r = np.cross(f, A(0, 1, 0)); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    y, x = np.mgrid[0:h, 0:w].astype(F)
    k = np.tan(np.radians(fov) / 2)
    px, py = ((x + .5) / w - .5) * 2 * k * w / h, (.5 - (y + .5) / h) * 2 * k
    rd = (f + px[..., None] * r + py[..., None] * u).reshape(-1, 3).astype(F)
    rd /= L_(rd)[:, None]
    t = np.full(w * h, 0.05, F)
    act = np.arange(w * h)
    hit = np.zeros(w * h, bool)
    for _ in range(steps):
        d = scene(eye + rd[act] * t[act][:, None])[0]
        t[act] += d * 0.85
        done = d < 0.0015 * np.maximum(t[act], 1)
        hit[act[done]] = True
        act = act[(~done) & (t[act] < tmax)]
        if len(act) == 0:
            break
    p = eye + rd * t[:, None]
    H = np.where(hit)[0]
    n = np.zeros((w * h, 3), F)
    e = 0.004
    ph = p[H]
    n[H] = np.stack([scene(ph + A(*[e if i == j else 0 for j in range(3)]))[0] - scene(ph - A(*[e if i == j else 0 for j in range(3)]))[0] for i in range(3)], -1)
    n[H] /= L_(n[H])[:, None] + 1e-9
    m = np.full(w * h, -1)
    m[H] = scene(ph)[1]
    return p, n, m, hit, rd, t


def shadow(scene, p, n, lp, steps=26, k=9.0, directional=False):
    if directional:
        l = np.broadcast_to(A(*lp) / np.linalg.norm(lp), p.shape); dist = np.full(len(p), 12.0, F)
    else:
        l = A(*lp) - p; dist = L_(l); l = l / dist[:, None]
    s, t = np.ones(len(p), F), np.full(len(p), 0.03, F)
    o = p + n * 0.02
    for _ in range(steps):
        d = scene(o + l * t[:, None])[0]
        s = np.minimum(s, np.clip(k * d / t, 0, 1))
        t = np.minimum(t + np.clip(d, 0.02, 0.6), dist)
    return s, l, dist


def occl(scene, p, n):
    o = np.zeros(len(p), F)
    for i, w in ((0.06, 1.0), (0.18, 0.7), (0.45, 0.4)):
        o += w * np.clip(i - scene(p + n * i)[0], 0, i) / i
    return np.clip(1 - o * 0.55, 0, 1)
