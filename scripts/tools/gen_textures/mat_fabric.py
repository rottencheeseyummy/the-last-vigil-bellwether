"""Wallpaper, carpet, velvet, book cloth, rope, leather."""
from texlib import *


def _poly_layer(w, h, items, ss=3):
    im = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    for pts, v in items:
        d.polygon([tuple(p) for p in np.asarray(pts) * [w * ss, h * ss]], fill=int(v))
    return im


def _scroll(cx, cy, r0, turns, start, direction, width, n=60):
    t = np.linspace(0, 1, n)
    a = start + direction * turns * 2 * np.pi * t
    r = r0 * (1 - t) ** 0.8 + r0 * 0.10
    c = np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)
    d = np.gradient(c, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    nr = np.stack([-d[:, 1], d[:, 0]], 1)
    w = width * (0.35 + 0.65 * np.sin(np.pi * np.clip(t * 0.85 + 0.12, 0, 1)))
    out = np.concatenate([c + nr * w[:, None], (c - nr * w[:, None])[::-1]])
    ball = np.stack([c[-1, 0] + width * 1.5 * np.cos(np.linspace(0, 7, 24)), c[-1, 1] + width * 1.5 * np.sin(np.linspace(0, 7, 24))], 1)
    return [out, ball]


def damask_motif(W, H):
    """Original 'bell and lily' damask. Units: x in half widths (mirrored about 0), cell is 1 x 1.333. Returns 0..1 mask, seamless half drop."""
    asp = H / W
    polys = []
    L = lambda *a, **k: polys.append(leaf_poly(*a, **k))
    # bell body
    y0 = 0.40
    bell = np.array([[0, y0], [.035, y0 + .005], [.052, y0 + .03], [.060, y0 + .075], [.072, y0 + .115], [.098, y0 + .150], [.106, y0 + .166],
                     [.098, y0 + .176], [0, y0 + .180]])
    polys.append(np.concatenate([bell, [[0, y0]]]))
    polys.append(np.array([[0, y0 + .19], [.02, y0 + .195], [.024, y0 + .213], [.012, y0 + .232], [0, y0 + .236]]))
    # lily crowning the bell
    L((0, .385), (.01, .33), (.012, .27), (0, .215), .024, taper=(.8, 1.2))
    L((.008, .385), (.04, .34), (.06, .30), (.115, .265), .019, taper=(.7, 1.2))
    L((.010, .390), (.075, .375), (.115, .345), (.150, .355), .014, taper=(.7, 1.2))
    # big acanthus sweeping round the bell
    L((.02, .70), (.17, .69), (.215, .56), (.150, .44), .040, taper=(.6, 1.2), serr=7, serr_amp=.42)
    L((.03, .72), (.27, .74), (.315, .60), (.250, .475), .030, taper=(.6, 1.2), serr=8, serr_amp=.42)
    L((.15, .45), (.13, .39), (.17, .33), (.215, .335), .017, taper=(.7, 1.2), serr=4, serr_amp=.3)
    L((.25, .48), (.235, .42), (.28, .37), (.335, .395), .015, taper=(.7, 1.2), serr=4, serr_amp=.3)
    # lower palmette
    L((0, .745), (.012, .80), (.012, .86), (0, .93), .026, taper=(.8, 1.2))
    L((.012, .745), (.05, .79), (.065, .84), (.050, .895), .020, taper=(.8, 1.2))
    L((.018, .740), (.10, .77), (.125, .81), (.120, .865), .017, taper=(.8, 1.2))
    L((.022, .735), (.15, .745), (.185, .775), (.190, .825), .014, taper=(.8, 1.2))
    for q in _scroll(.265, .705, .055, 1.25, -2.4, 1, .0085):
        polys.append(q)
    for q in _scroll(.175, .275, .043, 1.2, 1.9, -1, .0070):
        polys.append(q)
    # ogee frame made of a stem with buds
    for k in range(7):
        t = k / 6
        cx, cy = .245 + .165 * np.sin(np.pi * t * .98), .80 + .33 * t
        a = np.linspace(0, 2 * np.pi, 16)
        r = .010 + .006 * np.sin(np.pi * t)
        polys.append(np.stack([cx + r * np.cos(a), cy + r * 1.25 * np.sin(a)], 1))
    s = np.linspace(0, 1, 50)
    fr = np.stack([.235 + .165 * np.sin(np.pi * s * .98), .78 + .37 * s], 1)
    fr2 = np.stack([.248 + .185 * np.sin(np.pi * s * .98), .775 + .38 * s], 1)
    polys.append(np.concatenate([fr, (fr - [.006, 0])[::-1]]))
    polys.append(np.concatenate([fr2 + [.012, 0], (fr2 + [.007, 0])[::-1]]))
    ss = 3
    im = Image.new("L", (W * ss, H * ss), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        p = np.asarray(p, float)
        for mir in (1, -1):
            for (ox, oy) in [(0.5, 0), (0, .5), (1, .5), (0.5, 1), (.5, -1), (0, -.5), (1, -.5), (0, 1.5), (1, 1.5)]:
                q = np.stack([(ox + mir * p[:, 0]) * W * ss, (oy + p[:, 1] - 0.08) * H * ss], 1)
                d.polygon([tuple(v) for v in q], fill=255)
    m = np.asarray(im.resize((W, H), Image.BOX), F) / 255
    # veins cut out of the leaves by a thin inner line
    return m


def wallpaper_damask():
    s = 3100
    W, H = 512, 0
    # strips are 500 mm wide; three vertical repeats in 2 m
    reps = 3
    from math import gcd
    H = 2049 // reps + 1                                                         # 683 px, resized exactly below
    big = damask_motif(512, 683)
    col1 = np.concatenate([big] * reps, 0)
    col1 = np.asarray(Image.fromarray((col1 * 255).astype(np.uint8)).resize((N // 4, N), Image.LANCZOS), F) / 255
    m = np.concatenate([col1] * 4, 1)
    x, y = grid()
    st = np.minimum((x * 4).astype(int), 3)
    fx = x * 4 - st
    ed = np.minimum(fx, 1 - fx) * 500
    low, mid, fine = spec(s, 1, 9, 1.5), spec(s + 1, 8, 160, 1.0), spec(s + 2, 160, 1000, 0.3)
    m = np.clip(warp(m, spec(s + 3, 30, 200, 1) * 0.5, spec(s + 4, 30, 200, 1) * 0.5), 0, 1)
    inner = np.clip(blur(m, 3.0) * 2 - 1, 0, 1)
    wear_print = sm(0.4, 2.0, blotch(s + 5, 2, 80, 1.0))
    mm = m * (1 - 0.65 * wear_print)
    rib = 0.5 + 0.5 * np.sin(y * 2 * np.pi * 512)                               # silk-like horizontal rib of the ground
    ground = ramp(np.clip(0.5 + 0.10 * low + 0.04 * mid + 0.03 * rib, 0, 1), [(0, "#232b26"), (0.5, "#303a33"), (1, "#404a40")])
    fig = ramp(np.clip(0.5 + 0.10 * low + 0.05 * mid, 0, 1), [(0, "#535c41"), (0.5, "#6b7150"), (1, "#868a63")])
    a = mix(ground, fig, mm * 0.88)
    a = mix(a, col("#8f8a5c"), (m - inner).clip(0, 1) * 0.22 * (1 - wear_print))
    # fading and damp
    wf = blotch(s + 6, 1, 14, 1.4, ax=1, ay=2.2, brk=0.18)
    stn = sm(0.35, 1.7, wf)
    a = mix(a, a * col("#b79a63") + col("#2a1f10") * 0.55, stn * 0.72)
    tide = np.exp(-((wf - 0.55) / 0.05) ** 2) + 0.7 * np.exp(-((wf - 1.15) / 0.05) ** 2)
    a = mix(a, col("#4b3920"), np.clip(tide, 0, 1) * 0.42)
    a = mix(a, a.mean(-1, keepdims=True) * col("#fff2d8"), sm(0, 2, -low) * 0.35)
    soot = sm(0.2, 2.2, blotch(s + 7, 1, 40, 1.2, ax=1, ay=2.5))
    a = mul(a, 1 - 0.30 * soot)
    # peeling: starts from the seams and from the damp
    pf = spec(s + 8, 2, 120, 1.25, ax=1, ay=1.8) + 1.35 * np.exp(-ed / 26) * sm(-0.2, 1.4, spec(s + 9, 1, 8, 1, ax=1, ay=1)) + 0.45 * stn
    peel = sm(2.12, 2.17, pf)
    curl = sm(1.72, 2.12, pf) * (1 - peel)
    under = blotch(s + 10, 4, 120, 0.9)
    plaster = ramp(np.clip(0.5 + 0.15 * under, 0, 1), [(0, "#5f5544"), (0.5, "#786d58"), (1, "#8e846e")])
    backing = sm(2.17, 2.42, pf + 0.12 * under)
    torn = mix(np.broadcast_to(col("#857759"), a.shape) * (1 + 0.05 * under[..., None]), plaster, backing)   # paper backing, then plaster
    a = mix(a, torn, peel)
    a = mix(a, a * 1.18, curl * 0.6)
    # seams, bubbles, scuffs
    seam = np.exp(-(ed / 0.8) ** 2)
    a = mix(a, col("#1d1a13"), seam * 0.55 * (1 - peel))
    bub = sm(0.9, 2.2, spec(s + 11, 8, 40, 0.9))
    crease = sm(0.96, 1.0, 1 - np.abs(spec(s + 12, 3, 24, 1.0, ax=1, ay=2.5))) * sm(0.4, 1.3, spec(s + 13, 2, 9, 1))
    fly = sm(0.994, 0.998, U(spec(s + 14, 90, 200, 0.3)))
    a = mix(a, col("#1a140c"), fly * 0.8)
    h = 3 + m * 0.16 * (1 - peel) + rib * 0.012 * (1 - m) + low * 0.25 + bub * 0.7 * (1 - peel) + crease * 0.45 + curl * 1.8 - peel * 0.9 \
        - backing * peel * 0.35 + under * 0.12 * peel + fine * 0.02 - seam * 0.25
    rough = 0.80 - 0.20 * mm * (1 - peel) + 0.04 * mid + 0.10 * peel - 0.10 * stn + 0.03 * fine + 0.06 * soot
    write_set("wallpaper_damask", a, h, rough, save_height=True)


def carpet_runner():
    """1 m per tile (uv_scale 2): 512 x 512 knots of about 2 mm."""
    s = 3200
    K = 512
    # pattern: quarter-symmetric medallion lattice, drawn at knot resolution so that every line steps like a woven one
    y, x = np.mgrid[0:K, 0:K].astype(F)
    P = 256                                                                         # repeat of the lattice, half drop
    def tri(v, p):
        return np.abs((v / p + 0.5) % 1 - 0.5) * 2                                   # 0 at centre, 1 at edge
    idx = np.zeros((K, K), int)                                                     # 0 red ground
    for (ox, oy) in ((0, 0), (P / 2, P / 2)):
        u, v = tri(x - P / 2 + ox, P), tri(y - P / 2 + oy, P)
        d = u + v                                                                   # stepped diamond metric
        ang = np.arctan2(v, u + 1e-6)
        lob = d + 0.050 * np.cos(ang * 8)
        idx = np.where(np.abs(d - 0.945) < 0.018, 1, idx)
        idx = np.where(lob < 0.62, 2, idx)
        idx = np.where(np.abs(lob - 0.62) < 0.022, 3, idx)
        idx = np.where(lob < 0.47, 0, idx)
        idx = np.where(np.abs(lob - 0.47) < 0.014, 1, idx)
        r = np.sqrt(u * u + v * v)
        pet = r - 0.24 * np.abs(np.cos(ang * 2)) ** 0.6 - 0.05
        idx = np.where(pet < 0, 3, idx)
        idx = np.where(pet < -0.045, 4, idx)
        idx = np.where(r < 0.085, 1, idx)
        idx = np.where(r < 0.045, 2, idx)
        # small bells between the medallions
        bu, bv = tri(x + ox, P / 2), ((y + oy) % (P / 2)) / (P / 2) - 0.5
        body = (bu < 0.10 + 0.22 * np.clip(bv + 0.16, 0, 1) ** 1.4) & (bv > -0.16) & (bv < 0.16)
        idx = np.where(body & (d > 0.66) & (d < 0.90), 3, idx)
        dots = (tri(x + ox, 32) + tri(y + oy, 32)) < 0.26
        idx = np.where(dots & (d > 0.64) & (idx == 0), 4, idx)
    pal = np.stack([col(c) for c in ("#48201d", "#8c7a5a", "#1f222a", "#75624a", "#5c3828")])
    rng = np.random.default_rng(s)
    knot = pal[idx] * (1 + rng.normal(0, 0.075, (K, K, 1)).astype(F))
    abrash = 1 + 0.09 * spec(s + 1, 2, 60, 0.8, ax=0.12, ay=1, size=K)                    # dye lots, in bands
    knot = knot * abrash[..., None]
    f = N // K
    up = np.repeat(np.repeat(knot, f, 0), f, 1)
    X, Y = np.mgrid[0:N, 0:N][1].astype(F), np.mgrid[0:N, 0:N][0].astype(F)
    jx, jy = spec(s + 2, 80, 500, 0.4) * 0.9, spec(s + 3, 80, 500, 0.4) * 0.9
    up = warp(up, jx, jy)
    tuft = np.cos((X + jx + 0.5) / f * 2 * np.pi - np.pi) * 0.5 + np.cos((Y + jy + 0.5) / f * 2 * np.pi - np.pi) * 0.5
    fine = spec(s + 4, 250, 1000, 0.1)
    wearf = blotch(s + 5, 1, 24, 1.3)
    wear = sm(0.75, 1.9, wearf)
    thread = 0.5 + 0.5 * np.cos(Y * 2 * np.pi / 4)
    base = ramp(np.clip(0.4 + thread * 0.35 + fine * 0.08, 0, 1), [(0, "#4f412f"), (1, "#8d7b5e")])
    a = up * (1 + 0.10 * tuft + 0.07 * fine)[..., None]
    pile_dir = spec(s + 6, 2, 40, 1.2)
    a = a * (1 + 0.09 * pile_dir)[..., None]
    a = mix(a, a.mean(-1, keepdims=True) * col("#e9d9c0") * 1.10, 0.20)
    a = mix(a, base, wear * 0.62 * sm(-0.6, 0.8, fine + tuft))
    dirt = sm(0, 2, blotch(s + 7, 1, 50, 1.2))
    a = mix(mul(a, 1 - 0.36 * dirt), col("#3a3228"), dirt * 0.24)
    h = 3 + tuft * 0.32 * (1 - wear * 0.6) + fine * 0.14 + pile_dir * 0.30 - wear * 1.0 + thread * 0.15 * wear
    rough = 0.94 - 0.03 * tuft + 0.02 * fine
    write_set("carpet_runner", a, h, rough, 0.0, 1000.0, bake_ao=0.4)


def velvet_black():
    s = 3300
    low, mid, fine = spec(s, 1, 10, 1.4), spec(s + 1, 8, 120, 1.0), spec(s + 2, 250, 1000, 0.0)
    crush = warp(spec(s + 3, 3, 40, 1.1, ax=1.0, ay=1.6), mid * 30, low * 30)
    line = sm(0.93, 1.0, 1 - np.abs(crush)) * sm(0.0, 1.2, spec(s + 4, 2, 9, 1))
    pile = np.clip(0.5 + 0.16 * crush + 0.05 * mid, 0, 1)
    a = ramp(np.clip(pile + 0.04 * fine, 0, 1), [(0, "#0b0a0b"), (0.5, "#141215"), (1, "#242026")])
    lint = scratches(s + 5, 260, (10, 50), 1, curve=1.8, amp=(0.2, 0.8))
    dust = sm(0.6, 2.2, blotch(s + 6, 1, 60, 1.1))
    a = mix(a, col("#4d4842"), np.clip(lint * 0.4 + dust * 0.20, 0, 1))
    h = 2 + crush * 0.18 + mid * 0.04 + fine * 0.030 - line * 0.10
    rough = 0.90 - 0.10 * pile + 0.02 * fine
    # red channel AO, roughness, and the metallic channel stays 0 (sheen comes from fabric.gdshader)
    write_set("velvet_black", a, h, rough, 0.0, 500.0, bake_ao=0.2)


def _weave(p, seed, jitter=0.6, under=0.55):
    """plain weave; p px per thread. returns height 0..1, warp mask, thread ids"""
    X, Y = np.mgrid[0:N, 0:N][1].astype(F), np.mgrid[0:N, 0:N][0].astype(F)
    X = X + spec(seed, 4, 120, 0.9) * jitter
    Y = Y + spec(seed + 1, 4, 120, 0.9) * jitter
    u, v = X / p, Y / p
    iu, iv = np.floor(u), np.floor(v)
    fu, fv = u - iu - 0.5, v - iv - 0.5
    over = ((iu + iv) % 2) == 0
    ht = lambda f, g: np.sqrt(np.clip(1 - (f * 2.0) ** 2, 0, 1)) * (under + (1 - under) * np.cos(g * np.pi))
    hw = ht(fu, fv)
    hh = ht(fv, fu)
    n = int(N / p)
    return np.where(over, hw, hh).astype(F), over, (iu.astype(int) % n), (iv.astype(int) % n), np.where(over, fu, fv)


def book_cloth():
    """0.25 m per tile (uv_scale 8): 0.5 mm buckram thread."""
    s = 3400
    w, over, iu, iv, _ = _weave(4, s, 0.5)
    rng = np.random.default_rng(s)
    tu, tv = rng.normal(0, 1, N).astype(F)[iu], rng.normal(0, 1, N).astype(F)[iv]
    th = np.where(over, tu, tv)
    low, mid, fine = blotch(s + 2, 1, 14, 1.3), spec(s + 3, 8, 200, 0.9), spec(s + 4, 300, 1000, 0)
    a = ramp(np.clip(0.42 + 0.22 * w + 0.05 * th + 0.06 * low, 0, 1), [(0, "#1d1413"), (0.4, "#39201e"), (0.75, "#54302b"), (1, "#6c4438")])
    fade = sm(-0.4, 2.0, low)
    a = mix(a, a.mean(-1, keepdims=True) * col("#f0d9bd") * 1.2, fade * 0.45)
    rub = sm(0.9, 2.0, spec(s + 5, 2, 120, 1.0)) * sm(0.55, 0.95, w)
    a = mix(a, col("#8d7a62"), rub * 0.50)
    stain = sm(1.0, 1.9, blotch(s + 6, 1, 20, 1.4))
    a = mul(a, 1 - 0.28 * stain)
    h = w * 0.11 + th * 0.012 + low * 0.03 + fine * 0.006
    rough = 0.82 + 0.05 * (1 - w) + 0.03 * mid - 0.10 * stain
    write_set("book_cloth", a, h, rough, 0.0, 250.0, bake_ao=0.5)


def rope():
    """0.25 m per tile (uv_scale 8): three-strand hemp seen as a flat wrap; strands run diagonally and close in both directions."""
    s = 3500
    x, y = grid()
    ns = 14
    jit = spec(s, 2, 30, 1.2) * 0.10
    p = (x * 9 + y * ns) + jit
    i = np.floor(p)
    f = p - i - 0.5
    strand = np.sqrt(np.clip(1 - (f * 2) ** 2, 0, 1))
    yarnp = (x * 9 * 9 - y * ns * 4 + f * 2.2) + spec(s + 1, 10, 120, 0.9) * 0.16
    yf = yarnp - np.floor(yarnp) - 0.5
    yarn = np.sqrt(np.clip(1 - (yf * 2) ** 2, 0, 1))
    fib = spec(s + 2, 200, 1000, 0.1)
    fuzz = scratches(s + 3, 2600, (14, 70), 1, ang=0.9, spread=1.7, curve=1.0, amp=(0.15, 0.8))
    low = blotch(s + 4, 1, 14, 1.3)
    t = np.clip(0.18 + 0.38 * strand + 0.22 * yarn + 0.06 * fib + 0.06 * low, 0, 1)
    a = ramp(t, [(0, "#1f160d"), (0.35, "#4b3922"), (0.7, "#7b623e"), (1, "#a08758")])
    a = mix(a, col("#b39c70"), fuzz * 0.42)
    dirt = sm(-0.3, 1.8, low)
    a = mul(a, 1 - 0.32 * dirt)
    h = strand * 3.2 + yarn * strand * 0.55 + fib * 0.05 + fuzz * 0.14
    write_set("rope", a, h, 0.92 + 0.02 * fib, 0.0, 250.0, ao_strength=0.9)


def leather_old():
    """0.5 m per tile (uv_scale 4)."""
    s = 3600
    wv = (spec(s, 20, 120, 1.0) * 0.0025, spec(s + 1, 20, 120, 1.0) * 0.0025)
    f1, f2, i = voronoi(s + 2, 16000, None, wv)
    e = (f2 - f1) * N * 0.5
    grain = sm(0.0, 3.4, e)
    f1b, f2b, i2 = voronoi(s + 3, 1500, None, (wv[0] * 3, wv[1] * 3))
    crease = sm(2.6, 0.0, (f2b - f1b) * N * 0.5) * sm(-0.1, 1.3, spec(s + 4, 2, 14, 1.1))
    ck, _, _ = ridge_cracks(s + 5, 260, 2.0, 0.05)
    ck *= sm(0.5, 1.3, spec(s + 6, 2, 12, 1.0))
    low, mid, fine = blotch(s + 7, 1, 14, 1.3), spec(s + 8, 8, 160, 1.0), spec(s + 9, 250, 1000, 0.1)
    rub = sm(0.5, 1.8, spec(s + 10, 1, 60, 1.2)) * (0.45 + 0.55 * grain)
    a = ramp(np.clip(0.42 + 0.13 * low + 0.05 * mid + 0.10 * (grain - 0.7), 0, 1), [(0, "#170d08"), (0.4, "#2e1a10"), (0.7, "#45291a"), (1, "#5e3b25")])
    a = mix(a, col("#80583a"), rub * 0.50)
    a = mix(a, col("#120a06"), np.clip((1 - grain) * 0.35 + crease * 0.5, 0, 1))
    a = mix(a, col("#8e6f4d"), ck * 0.55)                                            # fibres showing in the cracks
    h = 1 + grain * 0.075 + low * 0.06 + mid * 0.02 - crease * 0.10 - ck * 0.24 + fine * 0.004
    rough = 0.47 + 0.10 * (1 - grain) + 0.10 * crease + 0.28 * ck - 0.09 * rub + 0.04 * mid + 0.07 * low
    write_set("leather_old", a, h, np.clip(rough, 0.3, 0.95), 0.0, 500.0)


JOBS = [wallpaper_damask, carpet_runner, velvet_black, book_cloth, rope, leather_old]
