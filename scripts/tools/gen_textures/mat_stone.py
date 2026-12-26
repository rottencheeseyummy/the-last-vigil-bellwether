"""Stone, marble, plaster, concrete, tile."""
from texlib import *


# ------------------------------------------------------------ block layouts
def layout_rows(seed, rows, wmin, wmax, warp_mm=2.0, corner=4.0, tile_mm=2000.0):
    """equal-height courses with random joints. Returns dict: d (mm to block edge, >0 inside), id, rnd[id] lookups."""
    rng = np.random.default_rng(seed)
    x, y = grid()
    # the edge wobble fades to zero at the course line, so courses may be re-shuffled in the shader
    wx = spec(seed + 11, 6, 90, 1.2) * warp_mm / tile_mm
    wy = spec(seed + 12, 6, 90, 1.2) * warp_mm / tile_mm
    r = np.minimum((y * rows).astype(int), rows - 1)
    fy = y * rows - r
    ytop = (fy / rows + wy * sm(0, 0.12, fy) * sm(1, 0.88, fy) * 0 + np.abs(wy) * 0.6) * tile_mm
    ybot = ((1 - fy) / rows + np.abs(np.roll(wy, 300, 1)) * -0.6 + 0) * tile_mm
    dy = np.minimum(ytop - np.abs(wy) * tile_mm * 0.9, ybot)
    dx = np.zeros_like(x)
    ids = np.zeros(x.shape, int)
    cx = np.zeros_like(x)
    bid = 0
    prev = np.array([])
    for k in range(rows):
        for _ in range(400):                         # joints that do not line up with the course below
            js, p = [], 0.0                           # every course has a joint at u = 0: the shader may swap whole 2 m segments
            start = p
            while True:
                js.append(p % 1)
                p += rng.uniform(wmin, wmax)
                if p > start + 1 - wmin:
                    break
            js = np.sort(np.array(js))
            gaps = np.diff(np.append(js, js[0] + 1))
            if gaps.max() > wmax * 1.25 or gaps.min() < wmin * 0.8:
                continue
            break
        prev = js
        m = r == k
        xx = (x[m] + wx[m]) % 1
        i = np.searchsorted(js, xx, side="right") - 1          # -1 -> last block
        i = i % len(js)
        left = js[i]
        right = js[(i + 1) % len(js)]
        dl = (xx - left) % 1
        dr = (right - xx) % 1
        dx[m] = np.minimum(dl, dr) * tile_mm
        cx[m] = dl / (dl + dr)
        ids[m] = bid + i
        bid += len(js)
    # rounded-box distance
    a, b = corner - np.minimum(dx, corner), corner - np.minimum(dy, corner)
    d = np.where((dx < corner) & (dy < corner), corner - np.sqrt(a * a + b * b), np.minimum(dx, dy))
    return dict(d=d.astype(F), id=ids, n=bid, fx=cx, fy=fy, rng=rng)


def layout_grid(n, gap_seed=0):
    x, y = grid()
    ix, iy = np.minimum((x * n).astype(int), n - 1), np.minimum((y * n).astype(int), n - 1)
    fx, fy = x * n - ix, y * n - iy
    d = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) * 2000.0 / n
    return dict(d=d.astype(F), id=iy * n + ix, n=n * n, ix=ix, iy=iy, fx=fx, fy=fy, rng=np.random.default_rng(gap_seed))


def per(L, lo=0.0, hi=1.0):
    return L["rng"].uniform(lo, hi, L["n"]).astype(F)[L["id"]]


def bshift(L, img):
    ox = L["rng"].integers(0, N, L["n"])[L["id"]]
    oy = L["rng"].integers(0, N, L["n"])[L["id"]]
    return shift(img, ox, oy)


# ------------------------------------------------------------ materials
def stone_wall():
    s = 100
    L = layout_rows(s, 5, 0.24, 0.44, warp_mm=2.2, corner=9)
    d = L["d"]
    lowf = bshift(L, spec(s + 1, 2, 24, 1.6))
    midf = bshift(L, spec(s + 2, 12, 200, 1.0))
    fine = spec(s + 3, 120, 900, 0.6)
    # bedding planes in the limestone, tilted a little per block
    bed = bshift(L, spec(s + 4, 3, 140, 1.0, ax=7, ay=1))
    tool = bshift(L, spec(s + 5, 60, 380, 0.4, ax=1, ay=7))          # drove-chisel marks
    toolmask = (per(L) > 0.45).astype(F) * sm(-0.6, 0.9, bshift(L, spec(s + 6, 2, 9, 1.5)))
    chipn = spec(s + 7, 8, 160, 1.15)
    edge = 6.5 + 2.2 * spec(s + 8, 4, 40, 1.0) * 0.5
    chip = np.maximum(0, chipn - 0.75) * 11 * per(L, 0.4, 1.3)
    inside = d - edge - chip * np.exp(-np.maximum(d - edge, 0) / 14)
    face = sm(-1.5, 7.0, inside)
    pores = sm(0.93, 0.985, U(spec(s + 9, 70, 260, 0.2))) * sm(-0.2, 1.0, bshift(L, spec(s + 10, 3, 18, 1.2)))
    pores2 = sm(0.965, 0.99, U(spec(s + 13, 28, 90, 0.4))) * sm(0.0, 1.2, bshift(L, spec(s + 14, 2, 9, 1.2)))
    fossils = sm(0.6, 0.85, 1 - np.abs(bshift(L, spec(s + 15, 30, 90, 0.6))) * 6) * sm(0.8, 1.5, bshift(L, spec(s + 16, 4, 16, 1)))
    mortar_miss = sm(0.6, 1.5, spec(s + 17, 4, 40, 1.0))
    sand = spec(s + 18, 200, 1000, 0.1)
    h_face = 6.0 + per(L, -1.2, 1.2) + lowf * 0.85 + midf * 0.32 + bed * 0.25 + tool * 0.16 * toolmask + fine * 0.055 \
        - pores * 1.1 - pores2 * 2.4 - fossils * 0.35
    h_mort = 1.6 + spec(s + 19, 10, 200, 0.9) * 0.45 + sand * 0.10 - mortar_miss * 4.2
    h = mix(h_mort, h_face, face)

    tone = per(L, 0.0, 1.0)
    t = np.clip(0.5 + (tone - 0.5) * 0.75 + lowf * 0.10 + bed * 0.09 + midf * 0.05, 0, 1)
    a = ramp(t, [(0, "#6b665b"), (0.3, "#7d776a"), (0.55, "#8f887a"), (0.8, "#9c9483"), (1, "#a79d88")])
    a = mix(a, col("#8a7354"), (sm(0.5, 2.0, bshift(L, blotch(s + 20, 2, 30, 1.3))) * 0.42))       # iron bleeding
    a = mix(a, col("#5b5d5a"), (sm(0.6, 2.2, bshift(L, blotch(s + 21, 2, 40, 1.2))) * 0.45))
    a = mul(a, 1 + 0.045 * fine + 0.05 * midf)
    a = mix(a, col("#3d382f"), np.clip(pores * 0.55 + pores2 * 0.6 + fossils * 0.25, 0, 1))
    chipped = sm(0.2, 3.0, chip * np.exp(-np.maximum(d - edge, 0) / 10)) * face
    a = mix(a, col("#b3aa97"), chipped * 0.35)                                 # fresher stone where chipped
    m = ramp(np.clip(0.5 + 0.2 * spec(s + 22, 4, 90, 1), 0, 1), [(0, "#4b463c"), (0.5, "#6d675a"), (1, "#837c6c")])
    m = mul(m, 1 + 0.10 * sand - 0.45 * mortar_miss)
    alb = mix(m, a, face)
    # damp creeping out of the joints, soot film and salt bloom
    damp = sm(0.1, 1.6, blotch(s + 23, 2, 40, 1.4) + 1.1 * np.exp(-np.maximum(d, 0) / 60) - 0.3)
    alb = mul(alb, 1 - 0.40 * damp)
    salt = sm(0.9, 1.9, spec(s + 24, 5, 260, 0.9) + 1.0 * np.exp(-np.maximum(d, 0) / 30) - 0.35) * (1 - damp * 0.6)
    alb = mix(alb, col("#b9b4a6"), salt * 0.38)
    rough = 0.86 + 0.03 * fine + 0.04 * midf - 0.20 * damp + 0.06 * salt - 0.05 * toolmask
    write_set("stone_wall", alb, h, rough, save_height=True)


def stone_floor():
    s = 200
    L = layout_rows(s, 3, 0.28, 0.52, warp_mm=2.0, corner=12)
    d = L["d"]
    lowf = bshift(L, spec(s + 1, 1, 14, 1.8))
    midf = bshift(L, spec(s + 2, 10, 160, 1.0))
    fine = spec(s + 3, 150, 1000, 0.5)
    bed = bshift(L, spec(s + 4, 2, 90, 1.1, ax=1.6, ay=1))
    chipn = spec(s + 5, 7, 150, 1.2)
    chip = np.maximum(0, chipn - 0.9) * 13 * per(L, 0.3, 1.4)
    edge = 5.0 + spec(s + 6, 4, 40, 1.0) * 0.9
    ins = d - edge - chip * np.exp(-np.maximum(d - edge, 0) / 16)
    face = sm(-1.0, 9.0, ins)
    pit = sm(0.955, 0.99, U(spec(s + 7, 45, 200, 0.4))) * sm(-0.3, 1.0, lowf)
    wear = np.clip(sm(0, 160, d) * 0.6 + 0.4 * sm(-1, 1.2, spec(s + 8, 1, 5, 1.5)), 0, 1)      # polished by feet
    crk, ce, _ = ridge_cracks(s + 9, 7, 1.7, 0.09)
    crk = crk * (per(L) > 0.68) * sm(-0.4, 0.4, spec(s + 10, 2, 6, 1))
    scr = scratches(s + 11, 260, (40, 420), 1, spread=np.pi) * 0.8
    tilt = (L["fx"] - 0.5) * per(L, -2.2, 2.2) + (L["fy"] - 0.5) * per(L, -2.2, 2.2)
    hf = 9 + per(L, -1.2, 1.2) + tilt + lowf * 0.75 + midf * (0.30 - 0.17 * wear) + fine * (0.06 - 0.035 * wear) - 1.3 * wear \
        - pit * 1.5 - crk * 2.6 - scr * 0.12
    dirt_joint = spec(s + 12, 30, 500, 0.7)
    hj = 2.5 + dirt_joint * 0.55
    h = mix(hj, hf, face)
    tone = per(L)
    t = np.clip(0.5 + (tone - 0.5) * 0.7 + lowf * 0.09 + bed * 0.10, 0, 1)
    a = ramp(t, [(0, "#54524c"), (0.35, "#67635a"), (0.6, "#777166"), (0.85, "#857d6e"), (1, "#8d8371")])
    warm = (per(L) > 0.6).astype(F)
    a = mix(a, col("#7d6a52"), warm * 0.22 + sm(0.7, 2, bshift(L, blotch(s + 13, 2, 30, 1.2))) * 0.25)
    a = mul(a, 1 + 0.05 * fine * (1 - wear * 0.5) + 0.06 * midf)
    a = mul(a, 1 + 0.10 * (wear - 0.5))
    a = mix(a, col("#2b2823"), np.clip(pit * 0.55 + crk * 0.75, 0, 1))
    a = mix(a, col("#a39a88"), scr * 0.16)
    grime = sm(0.0, 1.8, blotch(s + 14, 2, 60, 1.2) + 1.2 * np.exp(-np.maximum(d, 0) / 45) - 0.4)
    a = mul(a, 1 - 0.36 * grime)
    j = mul(ramp(np.clip(0.5 + 0.22 * dirt_joint, 0, 1), [(0, "#231f1a"), (0.6, "#3b352c"), (1, "#5a5144")]), 1.0)
    alb = mix(j, a, face)
    stain = sm(0.9, 1.9, blotch(s + 15, 2, 20, 1.6)) * 0.22
    alb = mul(alb, 1 - stain)
    rough = 0.80 - 0.26 * wear * (1 - grime * 0.7) + 0.03 * fine + 0.05 * midf + 0.12 * grime + 0.05 * scr
    rough = mix(0.95, rough, face)
    write_set("stone_floor", alb, h, rough, save_height=True)


def stone_carved():
    s = 300
    low, mid, fine = spec(s, 1, 10, 1.6), spec(s + 1, 10, 180, 1.0), spec(s + 2, 160, 1000, 0.4)
    bed = spec(s + 3, 2, 120, 1.0, ax=5, ay=1)
    rub = spec(s + 4, 50, 330, 0.5, ax=6, ay=1.0) * sm(-0.5, 1, spec(s + 5, 2, 8, 1))   # rubbing-stone marks
    pores = sm(0.95, 0.99, U(spec(s + 6, 90, 300, 0.3))) * sm(-0.5, 1.2, spec(s + 7, 3, 20, 1))
    chips = sm(1.9, 2.7, spec(s + 8, 9, 120, 1.0))
    crk, _, _ = ridge_cracks(s + 9, 5, 1.3, 0.12)
    crk *= sm(0.5, 1.2, spec(s + 10, 2, 7, 1))
    h = 5 + low * 0.35 + mid * 0.16 + rub * 0.07 + fine * 0.04 - pores * 0.7 - chips * 1.4 - crk * 1.3
    t = np.clip(0.55 + low * 0.10 + bed * 0.12 + mid * 0.05, 0, 1)
    a = ramp(t, [(0, "#7a7465"), (0.4, "#968e7d"), (0.7, "#a89f8c"), (1, "#b7ad98")])
    a = mul(a, 1 + 0.03 * fine)
    streak = sm(0.2, 2.0, spec(s + 11, 2, 60, 1.1, ax=1, ay=6))
    a = mix(a, col("#5a564c"), streak * 0.45)
    a = mix(a, col("#8b7450"), sm(0.8, 2.2, blotch(s + 12, 2, 30, 1.2)) * 0.3)
    a = mix(a, col("#3a362d"), np.clip(pores * 0.55 + crk * 0.7 + chips * 0.12, 0, 1))
    rough = 0.80 + 0.03 * fine + 0.04 * mid - 0.06 * low + 0.06 * streak
    write_set("stone_carved", a, h, rough)


def engraving_dark():
    s = 350
    mid, fine = spec(s, 6, 160, 1.0), spec(s + 1, 160, 1000, 0.4)
    flake = sm(0.9, 1.3, spec(s + 2, 10, 220, 0.9))
    h = 2 + mid * 0.12 + fine * 0.05 - flake * 0.4
    a = ramp(np.clip(0.4 + mid * 0.12, 0, 1), [(0, "#0e0d0c"), (0.5, "#191715"), (1, "#28241f")])
    a = mix(a, col("#4d473c"), flake * 0.6)
    write_set("engraving_dark", a, h, 0.72 + 0.05 * mid + 0.15 * flake)


def concrete_damp():
    s = 400
    x, y = grid()
    low, mid, fine = spec(s, 1, 9, 1.7), spec(s + 1, 9, 160, 1.1), spec(s + 2, 150, 1000, 0.3)
    bug = np.zeros((N, N), F)                                                      # air bubbles against the form
    f1, _, i = voronoi(s + 3, 1100)
    rr = np.random.default_rng(s).pareto(2.6, 1100)[i] * 1.3 + 0.8
    bug = sm(rr + 1.2, rr - 0.3, f1 * N) * (np.random.default_rng(s + 1).random(1100)[i] > 0.45)
    # board marks of the shuttering: 10 boards, horizontal
    nb = 10
    bi = (y * nb).astype(int)
    bf = y * nb - bi
    boardh = np.random.default_rng(s + 5).uniform(-0.5, 0.5, nb).astype(F)[bi]
    grain = shift(spec(s + 6, 12, 420, 0.7, ax=22, ay=1), np.random.default_rng(s + 7).integers(0, N, nb)[bi], np.zeros_like(bi))
    fin = np.exp(-((np.minimum(bf, 1 - bf) * 200 + mid * 0.5) / 1.6) ** 2) * sm(-0.8, 0.8, spec(s + 8, 3, 30, 1, ax=3))
    crk, _, _ = ridge_cracks(s + 9, 6, 1.6, 0.10)
    crk *= sm(0.1, 0.8, spec(s + 10, 1, 5, 1))
    sp = spec(s + 11, 5, 120, 1.0)
    spall = sm(2.0, 2.25, sp)
    _f, _g, _i = voronoi(s + 12, 26000)
    agg = np.random.default_rng(s + 60).normal(0, 1, 26000).astype(F)[_i] + sm(0, 5, (_g - _f) * N) * 1.6 - 1.0
    h = 5 + boardh + low * 0.5 + mid * 0.22 + grain * 0.10 + fine * 0.05 + fin * 1.1 - bug * 2.0 - crk * 2.2 \
        - spall * (3.0 - agg * 0.7)
    t = np.clip(0.5 + low * 0.11 + mid * 0.07 + boardh * 0.18 + grain * 0.03, 0, 1)
    a = ramp(t, [(0, "#5f5f5b"), (0.4, "#76756f"), (0.7, "#888680"), (1, "#9a978e")])
    a = mul(a, 1 + 0.035 * fine)
    a = mix(a, mul(ramp(np.clip(0.5 + agg * 0.25, 0, 1), [(0, "#4c4842"), (0.5, "#6f695f"), (1, "#8f877a")]), 1.0), spall)
    run = spec(s + 13, 2, 70, 1.1, ax=1, ay=9)
    damp = 0.55 * sm(0.5, 2.0, blotch(s + 14, 3, 24, 1.2) * 0.8 + run * 0.55 + crk * 1.2)
    a = mix(a, a * col("#8f8f86") * 0.86, damp * 0.95)
    a = mix(a, col("#77603f"), sm(1.4, 2.6, run) * 0.22)                            # rust runs
    lime = sm(1.25, 2.3, spec(s + 15, 3, 120, 0.9, ax=1, ay=3) + 0.8 * blur(crk, 6) * 3)
    a = mix(a, col("#c3c1b7"), lime * 0.45)
    mould = sm(0.6, 1.8, spec(s + 16, 10, 300, 0.8)) * damp
    a = mix(a, col("#33362d"), mould * 0.5)
    a = mix(a, col("#2b2925"), np.clip(bug * 0.55 + crk * 0.7, 0, 1))
    rough = 0.88 + 0.03 * fine - 0.30 * damp + 0.06 * lime
    write_set("concrete_damp", a, h, rough, save_height=True)


def slate_ancient():
    s = 500
    L = layout_rows(s, 4, 0.22, 0.48, warp_mm=5.5, corner=16)
    d = L["d"]
    # cleft: terraces cut out of a smooth field
    base = bshift(L, spec(s + 1, 1.5, 12, 1.5)) + 0.10 * bshift(L, spec(s + 2, 14, 220, 1.1, ax=1.6))
    k = base * 1.55 + 0.35 * bshift(L, spec(s + 30, 3, 30, 1.0, ax=2.2))
    fl = np.floor(k)
    fr = k - fl
    terr = fl + sm(0.80, 1.0, fr)
    ripple = bshift(L, spec(s + 3, 14, 150, 0.8, ax=3, ay=1))
    fine = spec(s + 4, 160, 1000, 0.4)
    chipn = spec(s + 5, 7, 150, 1.1)
    chip = np.maximum(0, chipn - 0.35) * 14
    edge = 7 + spec(s + 6, 5, 60, 1) * 2.5
    ins = d - edge - chip * np.exp(-np.maximum(d - edge, 0) / 18)
    face = sm(-1, 11, ins)
    crk, _, _ = ridge_cracks(s + 7, 9, 1.5, 0.07)
    crk *= (per(L) > 0.6)
    hf = 11 + per(L, -2, 2) + terr * 1.25 + base * 0.5 + ripple * 0.16 + fine * 0.05 - crk * 2.4
    dj = spec(s + 8, 25, 400, 0.7)
    h = mix(1.5 + dj * 0.7, hf, face)
    hue = per(L)
    lv = np.random.default_rng(s + 9).uniform(-1, 1, 64).astype(F)[(fl.astype(int) + 7 * L["id"]) % 64]
    t = np.clip(0.45 + lv * 0.10 + base * 0.05 + (per(L) - 0.5) * 0.45, 0, 1)
    a = ramp(t, [(0, "#2f3133"), (0.35, "#3d4042"), (0.65, "#4b4d4c"), (1, "#5e5e59")])
    a = mix(a, a * col("#f4e9ec") * 1.02, (hue > 0.72).astype(F) * 0.8)              # purple beds
    a = mix(a, a * col("#ecf3e6") * 1.02, (hue < 0.22).astype(F) * 0.8)             # green beds
    stepedge = sm(0.72, 0.9, fr) * sm(1.0, 0.96, fr)
    a = mix(a, col("#7c7f7d"), stepedge * 0.05)
    a = mul(a, 1 + 0.05 * fine + 0.05 * ripple)
    ox = sm(0.9, 2.1, bshift(L, blotch(s + 10, 2, 60, 1.1)))
    a = mix(a, col("#6d5135"), ox * 0.42)                                            # iron oxide on the cleft
    lime = sm(1.2, 2.2, spec(s + 11, 3, 160, 0.9) + 0.9 * np.exp(-np.maximum(d, 0) / 22) - 0.2)
    a = mix(a, col("#a5a59c"), lime * 0.42)
    j = ramp(np.clip(0.5 + dj * 0.2, 0, 1), [(0, "#17150f"), (0.6, "#2c2820"), (1, "#454033")])
    a = mix(a, col("#15161a"), crk * 0.8)
    alb = mix(j, a, face)
    rough = mix(0.95, 0.62 + 0.05 * ripple + 0.04 * fine + 0.18 * lime + 0.12 * ox + 0.08 * (per(L) - 0.5), face)
    write_set("slate_ancient", alb, h, rough, save_height=True)


def _veins(seed, ang_k, warp_amp, freq, w, lo=1, hi=60):
    """directional zero-crossing veins; ang_k integer wave vector keeps it periodic."""
    x, y = grid()
    g1 = 0.62 * spec(seed, lo, 5, 1.6) + 0.055 * spec(seed + 7, 6, 28, 1.3) + 0.010 * spec(seed + 8, 30, 200, 1.0)
    warp_amp = min(warp_amp, 0.55) * 0.8
    phase = (ang_k[0] * x + ang_k[1] * y) * freq + g1 * warp_amp
    d = np.abs((phase + 0.5) % 1 - 0.5)                      # distance to the vein in phase
    gy, gx = np.gradient(phase)
    gy[np.abs(gy) > 0.3] = 0
    gx[np.abs(gx) > 0.3] = 0
    slope = np.sqrt(gx * gx + gy * gy) + 0.0015
    px = d / slope                                          # distance in pixels
    width = w * np.exp(0.95 * spec(seed + 1, 2, 24, 1.0) + 0.25 * spec(seed + 9, 40, 300, 0.8))
    return np.exp(-(px / width) ** 1.3), np.exp(-(px / (width * 7)) ** 1.1)


def marble_dark_floor():
    s = 600
    L = layout_grid(2, s)
    vs = [(s + 1, (2, 1), 0.55, 1, 2.2), (s + 11, (-1, 2), 0.7, 1, 1.3), (s + 21, (1, 3), 0.8, 1, 0.8), (s + 31, (3, -2), 0.6, 1, 0.6)]
    core, halo = np.zeros((N, N), F), np.zeros((N, N), F)
    ox, oy = np.array([0, 700, 1300, 350])[L["id"]], np.array([0, 430, 900, 1600])[L["id"]]
    for sd, k, wa, fr, w in vs:
        c, hl = _veins(sd, k, wa, fr, w)
        gate = sm(-0.7, 0.8, spec(sd + 5, 1, 8, 1.2))
        core = np.maximum(core, c * gate)
        halo = np.maximum(halo, hl * gate)
    web, _, _ = ridge_cracks(s + 41, 60, 2.2, 0.16, lo=2, hi=50)
    web = web * sm(0.1, 1.2, spec(s + 42, 1, 8, 1.2)) * 0.6
    core, halo, web = shift(core, ox, oy), shift(halo, ox, oy), shift(web, ox, oy)
    cloud = shift(spec(s + 43, 1, 60, 1.35), ox, oy)
    brec = shift(spec(s + 44, 4, 200, 1.0), ox, oy)
    fine = spec(s + 45, 200, 1000, 0.3)
    t = np.clip(0.42 + 0.13 * cloud + 0.06 * brec + (per(L) - 0.5) * 0.12, 0, 1)
    a = ramp(t, [(0, "#121413"), (0.4, "#1d211f"), (0.7, "#2a302c"), (1, "#3c423c")])
    a = mix(a, col("#56605a"), halo * 0.30)
    a = mix(a, col("#a9a797"), np.clip(core * 0.82 + web * 0.42, 0, 1))
    a = mix(a, col("#7c5f3c"), sm(0.5, 1.8, shift(spec(s + 46, 2, 30, 1.2), ox, oy)) * np.clip(core + web, 0, 1) * 0.6)
    a = mul(a, 1 + 0.03 * fine)
    d = L["d"]
    chip = np.maximum(0, spec(s + 47, 10, 180, 1.0) - 1.3) * 6
    joint = sm(2.6, 1.2, d - chip * np.exp(-d / 6))
    bevel = sm(5.0, 1.0, d)
    a = mix(a, col("#2d2922"), joint * 0.9)
    scr = scratches(s + 48, 900, (30, 500), 1, amp=(0.1, 0.8))
    traffic = np.clip(0.5 + 0.35 * spec(s + 49, 1, 6, 1.5), 0, 1)
    smear = spec(s + 50, 3, 130, 1.0, ax=2.0)
    pit = sm(0.985, 0.998, U(spec(s + 51, 90, 320, 0.3)))
    rough = 0.16 + 0.17 * traffic + 0.05 * smear + 0.10 * scr * traffic + 0.03 * fine + 0.35 * joint + 0.2 * pit + 0.05 * core
    rough = np.clip(rough, 0.10, 0.9)
    a = mix(a, a * 1.25 + 0.02, traffic * 0.35)                                     # lost polish greys the stone
    h = 4 + cloud * 0.05 + (per(L) - 0.5) * 0.5 - joint * 1.8 - bevel * 0.5 - scr * 0.05 - pit * 0.4 - core * 0.05 + fine * 0.008
    write_set("marble_dark_floor", a, h, rough, save_height=True)


def marble_white():
    s = 700
    cloud, mid, fine = spec(s, 1, 40, 1.5), spec(s + 1, 6, 180, 1.0), spec(s + 2, 200, 1000, 0.3)
    core, halo = np.zeros((N, N), F), np.zeros((N, N), F)
    for sd, k, wa, w, g in [(s + 3, (1, 2), 0.6, 1.9, 0.9), (s + 13, (2, 3), 0.8, 1.1, 0.7), (s + 23, (-1, 3), 0.9, 0.7, 0.5)]:
        c, hl = _veins(sd, k, wa, 1, w)
        gate = sm(-0.6, 1.0, spec(sd + 5, 1, 7, 1.2)) * g
        core, halo = np.maximum(core, c * gate), np.maximum(halo, hl * gate)
    smoke = sm(-0.2, 2.0, warp(spec(s + 33, 1, 50, 1.3, ax=2.4), mid * 14, cloud * 40))
    a = ramp(np.clip(0.6 + 0.12 * cloud + 0.05 * mid, 0, 1), [(0, "#9f9c94"), (0.5, "#b3afa5"), (1, "#c4bfb2")])
    a = mix(a, col("#8a8d8d"), smoke * 0.42)
    a = mix(a, col("#80858a"), halo * 0.40)
    a = mix(a, col("#585d62"), core * 0.62)
    yellow = sm(0.0, 1.8, blotch(s + 34, 1, 24, 1.4))
    a = mix(a, a * col("#efe0c0"), yellow * 0.55)
    crk, _, _ = ridge_cracks(s + 35, 4, 1.1, 0.14)
    crk *= sm(0.6, 1.2, spec(s + 36, 1, 6, 1))
    grime = sm(0.5, 2.0, spec(s + 37, 2, 90, 1.1, ax=1, ay=4))
    a = mix(a, col("#6b6352"), grime * 0.32)
    a = mix(a, col("#4b4538"), crk * 0.7)
    a = mul(a, 1 + 0.018 * fine)
    scr = scratches(s + 38, 350, (30, 300), 1, amp=(0.1, 0.7))
    sugar = sm(0.7, 1.8, spec(s + 39, 2, 50, 1.2))                                   # weathered, sugary grain
    h = 3 + cloud * 0.12 + mid * 0.05 + fine * (0.012 + 0.05 * sugar) - crk * 1.2 - scr * 0.05 - core * 0.05
    rough = 0.30 + 0.06 * mid + 0.25 * sugar + 0.22 * grime + 0.08 * scr + 0.03 * fine
    write_set("marble_white", a, h, rough)


def plaster_aged():
    s = 800
    low, mid, fine = spec(s, 1, 10, 1.6), spec(s + 1, 8, 150, 1.0), spec(s + 2, 150, 1000, 0.3)
    trowel = spec(s + 3, 5, 120, 1.0, ax=3.0, ay=1.0)
    brush = spec(s + 4, 60, 500, 0.4, ax=1, ay=9)
    crk1, _, ci = ridge_cracks(s + 5, 9, 1.5, 0.10)
    crk1 *= sm(-0.3, 0.5, spec(s + 6, 1, 7, 1))
    crk2, _, _ = ridge_cracks(s + 7, 420, 1.2, 0.03)
    crk2 *= sm(0.2, 1.4, spec(s + 8, 2, 9, 1.1))
    lossf = spec(s + 9, 2, 160, 1.25) + 0.5 * blur(crk1, 8) * 4
    loss = sm(2.05, 2.11, lossf)                      # finish coat gone: brown coat visible
    lip = sm(1.85, 2.07, lossf) * (1 - loss)
    brown = spec(s + 10, 30, 600, 0.5)
    paintloss = sm(0.95, 1.02, spec(s + 11, 3, 220, 1.0) + 0.3 * lip) * (1 - loss)
    h = 5 + low * 0.8 + trowel * 0.28 + brush * 0.03 + fine * 0.02 + lip * 0.6 - crk1 * 1.8 - crk2 * 0.5 - paintloss * 0.28 \
        - loss * (3.4 - brown * 0.38)
    paint = ramp(np.clip(0.55 + 0.10 * low + 0.05 * trowel, 0, 1), [(0, "#8d8b78"), (0.5, "#a3a08b"), (1, "#b5b19b")])
    bare = ramp(np.clip(0.55 + 0.12 * mid, 0, 1), [(0, "#a39b8a"), (1, "#c4bdac")])
    a = mix(paint, bare, paintloss * 0.85)
    a = mix(a, ramp(np.clip(0.5 + 0.17 * brown + 0.08 * mid, 0, 1), [(0, "#4d4335"), (0.5, "#75674f"), (1, "#94846a")]), loss)
    a = mul(a, 1 + 0.02 * fine + 0.02 * brush)
    # water stains with tide lines
    wf = spec(s + 12, 1, 60, 1.45)
    st = sm(1.25, 2.3, wf) * 0.8                          # large stains live in the shader (world space), only small ones here
    tide = np.exp(-((wf - 1.35) / 0.05) ** 2) + 0.5 * np.exp(-((wf - 1.75) / 0.05) ** 2)
    a = mix(a, a * col("#c2a77c"), st * 0.75)
    a = mix(a, col("#6b5334"), np.clip(tide, 0, 1) * 0.42)
    soot = sm(0.0, 2.2, spec(s + 13, 1, 60, 1.3, ax=1, ay=3))
    a = mix(a, col("#4c483e"), soot * 0.34)
    a = mix(a, col("#2f2a22"), np.clip(crk1 * 0.75 + crk2 * 0.42, 0, 1))
    mould = sm(1.0, 2.2, spec(s + 14, 20, 300, 0.7) + st * 0.7)
    a = mix(a, col("#3a3a2f"), mould * st * 0.55)
    rough = 0.74 + 0.05 * mid + 0.16 * paintloss + 0.2 * loss + 0.03 * fine - 0.12 * st + 0.05 * brush
    write_set("plaster_aged", a, h, rough, save_height=True)


def tile_checker():
    s = 900
    n = 10                                                 # 200 mm encaustic tiles
    L = layout_grid(n, s)
    black = ((L["ix"] + L["iy"]) % 2 == 1)
    d = L["d"]
    mid, fine = bshift(L, spec(s + 1, 5, 160, 1.0)), spec(s + 2, 150, 1000, 0.3)
    cloud = bshift(L, spec(s + 3, 2, 40, 1.4))
    chipn = spec(s + 4, 14, 220, 0.9)
    chip = np.maximum(0, chipn - 1.05) * 7 * per(L, 0.1, 1.4)
    ins = d - 1.7 - chip * np.exp(-d / 7)
    face = sm(-0.3, 1.4, ins)
    broken = (per(L) > 0.90)
    crk, _, _ = ridge_cracks(s + 5, 60, 1.1, 0.05)
    crk = crk * broken
    craze, _, _ = ridge_cracks(s + 6, 9000, 0.8, 0.01, lo=10, hi=200)
    craze *= (~black) * sm(0, 1, cloud) * 0.5
    wear = np.clip(0.5 + 0.35 * spec(s + 7, 1, 7, 1.4), 0, 1)
    w = ramp(np.clip(0.55 + 0.1 * cloud + 0.05 * mid + (per(L) - 0.5) * 0.5, 0, 1), [(0, "#9d9580"), (0.5, "#b4ab95"), (1, "#c6bea9")])
    b = ramp(np.clip(0.45 + 0.1 * cloud + 0.06 * mid + (per(L) - 0.5) * 0.5, 0, 1), [(0, "#17181a"), (0.5, "#232425"), (1, "#36362f")])
    a = np.where(black[..., None], b, w)
    a = mix(a, np.where(black[..., None], a * 1.6 + 0.03, a * 0.86), wear * 0.55)
    speck = sm(0.975, 0.99, U(spec(s + 8, 120, 420, 0.2)))
    a = mix(a, np.where(black[..., None], col("#5a584f"), col("#6d6555")), speck * 0.5)
    a = mix(a, col("#2a251d"), np.clip(crk * 0.85 + craze * 0.28, 0, 1))
    chipped = sm(0.1, 2.2, chip * np.exp(-d / 5)) * face
    a = mix(a, col("#8c7f69"), chipped * 0.6)
    g = ramp(np.clip(0.45 + 0.18 * spec(s + 9, 20, 500, 0.6), 0, 1), [(0, "#2b261f"), (0.6, "#4b4438"), (1, "#6c6353")])
    grime = sm(0.0, 1.8, blotch(s + 10, 2, 70, 1.2) + 1.3 * np.exp(-d / 12) - 0.45)
    a = mul(a, 1 - 0.26 * grime)
    a = mix(g, a, face)
    scr = scratches(s + 11, 700, (30, 350), 1, amp=(0.1, 0.8))
    tilt = (L["fx"] - 0.5) * per(L, -0.9, 0.9) + (L["fy"] - 0.5) * per(L, -0.9, 0.9)
    h = mix(2.3 + 0.25 * spec(s + 12, 40, 600, 0.5), 4 + per(L, -0.35, 0.35) + tilt + cloud * 0.08 + mid * 0.02 + fine * 0.012
            - crk * 1.0 - scr * 0.05 - craze * 0.05, face)
    rough = 0.30 + 0.24 * wear + 0.05 * mid + 0.28 * grime + 0.10 * scr + 0.02 * fine
    rough = mix(0.92, rough, face)
    write_set("tile_checker", a, h, rough, save_height=True)


JOBS = [stone_wall, stone_floor, stone_carved, engraving_dark, concrete_damp, slate_ancient, marble_dark_floor, marble_white,
        plaster_aged, tile_checker]
