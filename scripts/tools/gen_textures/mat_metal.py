"""Metals. All of these are authored for 0.5 m per tile (material uv_scale = 4)."""
from texlib import *
T = 500.0


def brass_aged():
    s = 2100
    low, mid, fine = spec(s, 1, 9, 1.5), spec(s + 1, 8, 160, 1.0), spec(s + 2, 160, 1000, 0.3)
    tarn = blotch(s + 3, 1, 30, 1.25)
    t = sm(-1.4, 1.8, tarn)
    # metal reflectance colours: bright brass -> brown oxide
    a = ramp(np.clip(t * 0.85 + 0.05 * mid, 0, 1), [(0, "#c9a765"), (0.35, "#ab8849"), (0.65, "#7d6034"), (1, "#4a3a24")])
    # finger marks: smears of arcs with papillary ridges
    x, y = grid()
    rng = np.random.default_rng(s + 4)
    fp = np.zeros((N, N), F)
    prints = np.zeros((N, N), F)
    for _ in range(26):
        cx, cy, an, r = rng.random(), rng.random(), rng.uniform(0, np.pi), rng.uniform(32, 46)
        dx, dy = ((x - cx + 0.5) % 1 - 0.5) * N, ((y - cy + 0.5) % 1 - 0.5) * N
        u, v = dx * np.cos(an) + dy * np.sin(an), -dx * np.sin(an) + dy * np.cos(an)
        L = rng.uniform(1.2, 3.2)                                                     # length: some are smears
        e = np.sqrt((u / r) ** 2 + (v / (r * L)) ** 2)
        m = sm(1.05, 0.55, e)
        whorl = np.sqrt((u + 6 * np.sin(v * 0.05)) ** 2 + ((v - r * 0.4) * 0.72) ** 2)
        ridg = 0.5 + 0.5 * np.sin(whorl * 2 * np.pi / 2.6 * 0.62)
        keep = rng.uniform(0.35, 1.0)
        prints = np.maximum(prints, m * keep * (0.45 + 0.55 * ridg if L < 2.0 else 0.75))
        fp = np.maximum(fp, m * keep)
    prints *= sm(-1.6, 0.4, spec(s + 5, 6, 200, 0.8))
    a = mix(a, col("#5b4426"), prints * 0.55)
    verd = 0.7 * sm(2.0, 3.3, spec(s + 6, 4, 260, 0.95) + 0.35 * tarn)
    a = mix(a, col("#4d6152"), verd * 0.70)
    spot = sm(0.994, 0.999, U(spec(s + 7, 40, 260, 0.5)))
    a = mix(a, col("#241b10"), spot * 0.75)
    pol = scratches(s + 8, 1500, (20, 260), 1, amp=(0.05, 0.55), spread=np.pi) * (1 - t * 0.6)
    a = mix(a, col("#d9ba7c"), pol * 0.30)
    h = 1 + low * 0.03 + mid * 0.012 + fine * 0.0015 - spot * 0.05 + verd * 0.05 - pol * 0.012
    rough = 0.24 + 0.27 * t + 0.13 * prints + 0.35 * verd + 0.03 * mid + 0.02 * fine + 0.10 * pol + 0.2 * spot
    metal = np.clip(1 - verd * 0.9 - spot * 0.4 - 0.34 * t, 0, 1)
    write_set("brass_aged", a, h, rough, metal, T, bake_ao=0.1)


def iron_black():
    s = 2200
    low, mid, fine = spec(s, 2, 18, 1.2), spec(s + 1, 10, 200, 0.9), spec(s + 2, 180, 1000, 0.2)
    f1, f2, i = voronoi(s + 3, 260)                                                 # hammer facets
    ham = sm(0, 0.05, f1)
    orange = spec(s + 4, 70, 260, 0.4)
    worn = sm(1.6, 2.3, spec(s + 5, 3, 260, 0.9))
    rust = sm(1.2, 2.6, spec(s + 6, 3, 200, 0.95))
    t = np.clip(0.45 + 0.09 * low + 0.05 * mid, 0, 1)
    a = ramp(t, [(0, "#121212"), (0.5, "#1e1d1c"), (1, "#2d2b29")])
    a = mix(a, col("#63605b"), worn * 0.75)
    a = mix(a, ramp(np.clip(0.5 + 0.2 * mid, 0, 1), [(0, "#36190d"), (1, "#6d3b1f")]), rust * 0.62)
    a = mul(a, 1 + 0.05 * fine)
    h = 1 + ham * 0.55 + low * 0.10 + orange * 0.03 + mid * 0.03 + fine * 0.005 - worn * 0.10 + rust * (0.05 + 0.05 * fine)
    rough = 0.56 + 0.05 * orange + 0.05 * mid - 0.16 * worn + 0.30 * rust + 0.03 * fine
    metal = np.clip(0.25 + worn * 0.75 - rust * 0.6, 0, 1)
    write_set("iron_black", a, h, rough, metal, T)


def iron_rust():
    s = 2300
    low, mid, fine = blotch(s, 1, 16, 1.4), spec(s + 1, 8, 200, 0.9), spec(s + 2, 150, 1000, 0.2)
    pit = sm(0.90, 0.985, U(spec(s + 3, 35, 220, 0.6))) * sm(-0.8, 0.9, spec(s + 4, 2, 24, 1.0))
    bigpit = sm(1.5, 2.3, spec(s + 5, 12, 90, 0.8))
    lay = spec(s + 6, 2, 160, 1.15)
    scale_ = sm(0.55, 0.62, lay)                                                     # lifting scale, two layers
    scale2 = sm(1.25, 1.31, lay)
    f = np.clip(0.5 + low * 0.15 + mid * 0.08 + fine * 0.05, 0, 1)
    a = ramp(f, [(0, "#21130e"), (0.3, "#3a2118"), (0.55, "#563322"), (0.8, "#704930"), (1, "#8b6545")])
    dark = ramp(np.clip(0.5 + mid * 0.16, 0, 1), [(0, "#1d1512"), (0.6, "#33241d"), (1, "#4d382c")])
    a = mix(a, dark, scale_ * 0.72)
    a = mix(a, col("#5a5049"), scale2 * 0.6)
    a = mix(a, col("#1c0c07"), np.clip(pit * 0.62 + bigpit * 0.35, 0, 1))
    run = sm(0.7, 2.2, spec(s + 7, 4, 120, 0.9, ax=1, ay=7))
    a = mix(a, col("#8a5a34"), run * 0.25)
    h = 2 + low * 0.08 + mid * 0.09 + fine * 0.035 - pit * 0.42 - bigpit * 0.55 + scale_ * 0.30 + scale2 * 0.22
    rough = 0.90 + 0.05 * fine - 0.20 * scale2 - 0.08 * scale_
    metal = np.clip(0.08 + 0.45 * scale2 + 0.12 * scale_, 0, 1)
    write_set("iron_rust", a, h, rough, metal, T)


def gold_leaf():
    s = 2400
    # 80 mm leaves laid with overlaps, bole and gesso showing in the breaks
    n = 6
    x, y = grid()
    j = spec(s, 4, 60, 1.0) * 0.004
    X, Y = (x + j) % 1, (y + np.roll(j, 500, 0)) % 1
    ix, iy = np.minimum((X * n).astype(int), n - 1), np.minimum((Y * n).astype(int), n - 1)
    fx, fy = X * n - ix, Y * n - iy
    idd = iy * n + ix
    tone = np.random.default_rng(s).uniform(-1, 1, n * n).astype(F)[idd]
    lap = np.exp(-(np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) * T / n / 1.6) ** 2)
    low, mid, fine = spec(s + 1, 1, 12, 1.4), spec(s + 2, 10, 220, 0.9), spec(s + 3, 200, 1000, 0.2)
    wr = 1 - np.abs(spec(s + 4, 12, 120, 0.8))                                       # wrinkles in the leaf
    wr = sm(0.93, 1.0, wr) * sm(0, 1.2, spec(s + 5, 3, 20, 1))
    lossf = spec(s + 6, 4, 300, 0.95) + lap * 0.55
    loss = sm(1.75, 1.9, lossf)
    gesso = sm(2.55, 2.65, lossf)
    a = ramp(np.clip(0.55 + 0.10 * low + 0.07 * tone + 0.04 * mid, 0, 1), [(0, "#a9803a"), (0.5, "#cba052"), (1, "#e6c27a")])
    a = mix(a, col("#6f3222"), loss * 0.95)
    a = mix(a, col("#b9ae98"), gesso * 0.95)
    grime = sm(0.0, 2.0, blotch(s + 7, 1, 30, 1.2))
    a = mix(a, a * col("#8a7350"), grime * 0.75)
    craq, _, _ = ridge_cracks(s + 8, 1600, 1.0, 0.02)
    craq *= sm(-0.2, 1.2, spec(s + 9, 2, 10, 1))
    a = mix(a, col("#33200f"), craq * 0.6)
    h = 1 + low * 0.04 + mid * 0.02 + wr * 0.05 + lap * 0.015 - loss * 0.07 - gesso * 0.05 - craq * 0.12 + fine * 0.002
    rough = 0.27 + 0.05 * mid + 0.22 * grime + 0.35 * loss + 0.10 * wr + 0.02 * fine
    metal = np.clip(1 - loss - 0.35 * grime, 0, 1)
    write_set("gold_leaf", a, h, rough, metal, T, bake_ao=0.1)


def metal_painted():
    s = 2500
    low, mid, fine = spec(s, 1, 10, 1.4), spec(s + 1, 10, 200, 0.9), spec(s + 2, 180, 1000, 0.2)
    orange = spec(s + 3, 60, 200, 0.4)
    ch = spec(s + 4, 3, 320, 0.9)
    chip = sm(1.62, 1.68, ch)
    primer = sm(1.48, 1.54, ch) * (1 - chip)
    rustbleed = sm(1.0, 1.9, blur(ch, 5) + 0.25 * mid)
    drip = sm(0.9, 2.2, spec(s + 5, 6, 160, 0.9, ax=1, ay=9))
    a = ramp(np.clip(0.5 + 0.10 * low + 0.03 * mid, 0, 1), [(0, "#4a5449"), (0.5, "#5b6658"), (1, "#6d7766")])   # institutional green enamel
    a = mix(a, col("#8a4a2c"), primer * 0.85)
    a = mix(a, col("#7a4e2b"), np.clip(rustbleed * 0.42 + drip * 0.25, 0, 1))
    a = mix(a, ramp(np.clip(0.5 + 0.2 * mid, 0, 1), [(0, "#2c1710"), (1, "#6a3b20")]), chip * 0.95)
    grime = sm(0.0, 2.2, blotch(s + 6, 1, 40, 1.2))
    a = mul(a, 1 - 0.30 * grime)
    scr = scratches(s + 7, 260, (15, 260), 1.0, amp=(0.2, 1.0))
    a = mix(a, col("#96998c"), scr * 0.35)
    h = 1 + low * 0.03 + orange * 0.012 + mid * 0.006 - primer * 0.05 - chip * (0.13 - fine * 0.02) - scr * 0.03
    rough = 0.38 + 0.03 * orange + 0.20 * grime + 0.45 * chip + 0.25 * primer + 0.10 * scr + 0.15 * rustbleed
    write_set("metal_painted", a, h, rough, chip * 0.15, T)


JOBS = [brass_aged, iron_black, iron_rust, gold_leaf, metal_painted]
