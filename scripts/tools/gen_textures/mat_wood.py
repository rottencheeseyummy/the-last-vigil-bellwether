"""Woods. Grain runs along V. Boards are cut from virtual logs, so figure (cathedrals, straight grain) is real geometry."""
from texlib import *


def boards(seed, nb, ring_mm=(2.2, 4.5), knots=0.35, wob=26.0, tile_mm=2000.0):
    """returns ring phase field and per-pixel board data. Board edges sit on U = k / nb exactly."""
    rng = np.random.default_rng(seed)
    x, y = grid()
    b = np.minimum((x * nb).astype(int), nb - 1)
    bw = tile_mm / nb
    fx = x * nb - b
    lx = (fx - 0.5) * bw                                     # mm across the board
    ly = y * tile_mm
    R = lambda lo, hi: rng.uniform(lo, hi, nb).astype(F)[b]
    oy = rng.integers(0, N, nb)[b]
    ox = rng.integers(0, N, nb)[b]
    # slow meander of the pith along the log, periodic
    t = np.arange(N) / N * 2 * np.pi
    curve = np.stack([sum(rng.normal(0, 1) / k ** 1.3 * np.sin(k * t + rng.uniform(0, 7)) for k in range(1, 6)) for _ in range(nb * 2)]).astype(F)
    yi = np.minimum((y * N).astype(int), N - 1)
    pith_x = R(-0.7, 0.7) * bw + curve[b, yi] * wob * 0.5
    depth = R(14, 95) + curve[b + nb, yi] * wob
    n1 = shift(spec(seed + 1, 2, 60, 1.35, ax=1.0, ay=5.0), ox, oy)
    n2 = shift(spec(seed + 2, 10, 200, 1.0, ax=1.0, ay=9.0), ox, oy)
    r = np.sqrt((lx - pith_x + n1 * 5) ** 2 + (depth + n1 * 4) ** 2) + n2 * 0.55
    rw = R(*ring_mm)
    knot = np.zeros_like(x)
    kd = np.full_like(x, 1e3)
    for k in range(int(nb * knots * 3)):
        kb = rng.integers(0, nb)
        kx, ky, kr = rng.uniform(-0.33, 0.33) * bw, rng.uniform(0, tile_mm), rng.uniform(5, min(17, bw * 0.13))
        dy = (ly - ky + tile_mm / 2) % tile_mm - tile_mm / 2
        d = np.sqrt((lx - kx) ** 2 + (dy / 1.5) ** 2) * (1 + 0.10 * n1)
        d = np.where(b == kb, d, 1e3)
        # rings flow around the knot
        r = r + np.sign(lx - kx) * 0 + kr * 2.2 * np.exp(-(d / (kr * 2.1)) ** 2)
        kd = np.minimum(kd, d / kr)
    phase = r / rw + 0.5 * n1
    return dict(b=b, fx=fx, lx=lx, bw=bw, phase=phase, kd=kd, n1=n1, n2=n2, ox=ox, oy=oy, rng=rng, R=R, nb=nb, x=x, y=y, r=r, rw=rw)


def ring_profile(p, sharp=0.86):
    f = p - np.floor(p)
    lvl = f ** 2.2 * (1 - sm(sharp, 1.0, f))                 # slow darkening to latewood, then an abrupt edge
    return lvl


def fibres(B, seed, lo=90, hi=1000, ay=38):
    return shift(spec(seed, lo, hi, 0.35, ax=1, ay=ay), B["ox"], B["oy"])


def pores(B, seed, cover=0.05, ay=22, lo=140, hi=520):
    g = U(shift(spec(seed, lo, hi, 0.15, ax=1, ay=ay), B["ox"], B["oy"]))
    return sm(1 - cover, 1 - cover * 0.35, g)


def wood_oak():
    s = 1100
    B = boards(s, 8, (2.6, 5.2), 0.10, 30)
    ring = ring_profile(B["phase"])
    ring2 = shift(ring, B["ox"] * 0, B["oy"] * 0)
    fib, por = fibres(B, s + 1), pores(B, s + 2, 0.10)
    early = 1 - sm(0.10, 0.35, B["phase"] - np.floor(B["phase"]))
    por = np.clip(por * (0.35 + 1.0 * early), 0, 1)
    fig = shift(spec(s + 3, 3, 40, 1.2, ax=1, ay=2.5), B["ox"], B["oy"])
    # medullary ray fleck: short silvery flakes across the grain on quarter-sawn boards
    fl = shift(spec(s + 4, 22, 120, 0.6, ax=0.8, ay=1.6), B["ox"], B["oy"])
    fleck = sm(1.25, 1.9, fl) * (B["R"](0, 1) > 0.45) * sm(-0.3, 1.0, fig)
    knot = np.exp(-np.maximum(B["kd"] - 0.6, 0) * 2.5)
    t = np.clip(0.50 - 0.34 * ring + 0.055 * fib + 0.05 * fig + (B["R"](-1, 1)) * 0.07, 0, 1)
    a = ramp(t, [(0, "#2c1b10"), (0.3, "#4a2f1b"), (0.55, "#6a4627"), (0.8, "#83592f"), (1, "#99703f")])
    a = mix(a, col("#a47c4a"), fleck * 0.35)
    a = mix(a, col("#1c110a"), np.clip(por * 0.62 + knot * 0.7, 0, 1))
    ed = np.minimum(B["fx"], 1 - B["fx"]) * B["bw"]
    seam = np.exp(-(ed / 0.7) ** 2)
    a = mix(a, col("#1a100a"), seam * 0.55)
    # old shellac: darkened, worn through and lightly scratched
    worn = sm(0.9, 1.9, blotch(s + 5, 2, 30, 1.2, ax=1, ay=2.5))
    a = mix(a, a * 1.25 + 0.03, worn * 0.7)
    grime = sm(0.2, 2.2, blotch(s + 6, 2, 40, 1.2))
    a = mul(a, 1 - 0.30 * grime)
    scr = scratches(s + 7, 420, (25, 260), 1, ang=np.pi / 2, spread=1.6, amp=(0.1, 0.9))
    a = mix(a, col("#8d6a42"), scr * 0.28)
    dent = sm(2.2, 3.0, spec(s + 8, 14, 90, 0.9))
    h = 2 - por * 0.28 - ring * 0.05 + fib * 0.018 + fig * 0.05 - seam * 0.35 - scr * 0.05 - dent * 0.35 - knot * 0.10
    rough = 0.40 + 0.24 * worn + 0.10 * por + 0.15 * grime + 0.03 * fib + 0.10 * scr + 0.03 * fig
    write_set("wood_oak", a, h, rough)


def wood_panel():
    s = 1200
    B = boards(s, 4, (3.0, 6.0), 0.0, 60)
    ring = ring_profile(B["phase"], 0.8)
    fib, por = fibres(B, s + 1, 80, 1000, 30), pores(B, s + 2, 0.06, 26)
    fig = shift(spec(s + 3, 3, 30, 1.1, ax=2.8, ay=1), B["ox"], B["oy"])                 # curl across the grain
    curl = shift(spec(s + 9, 14, 40, 0.5, ax=3.5, ay=1), B["ox"], B["oy"]) * sm(-0.2, 1.3, fig)
    streak = shift(spec(s + 4, 3, 60, 1.0, ax=1, ay=9), B["ox"], B["oy"])
    t = np.clip(0.50 - 0.26 * ring + 0.07 * fib + 0.035 * curl + 0.09 * streak + B["R"](-1, 1) * 0.05, 0, 1)
    a = ramp(t, [(0, "#17100c"), (0.3, "#2a1b13"), (0.55, "#3e2a1d"), (0.8, "#523a28"), (1, "#665036")])
    a = mix(a, col("#120a06"), por * 0.55)
    ed = np.minimum(B["fx"], 1 - B["fx"]) * B["bw"]
    seam = np.exp(-(ed / 0.6) ** 2)
    a = mix(a, col("#120a06"), seam * 0.45)
    bloom = sm(0.6, 2.2, blotch(s + 5, 2, 30, 1.3))                                        # blanched varnish from damp
    a = mix(a, col("#6d6258"), bloom * 0.09)
    grime = sm(0.0, 2.2, blotch(s + 6, 2, 40, 1.2, ax=1, ay=2))
    a = mul(a, 1 - 0.30 * grime)
    craq, _, _ = ridge_cracks(s + 7, 6000, 0.8, 0.02)
    craq *= sm(0.3, 1.4, spec(s + 8, 2, 9, 1.1))
    scr = scratches(s + 10, 260, (20, 200), 1, ang=np.pi / 2, spread=2.0, amp=(0.1, 0.8))
    a = mix(a, col("#6b4b30"), scr * 0.30)
    h = 2 - por * 0.16 - ring * 0.03 + fib * 0.012 + curl * 0.02 + fig * 0.03 - seam * 0.3 - craq * 0.10 - scr * 0.05
    rough = 0.33 + 0.30 * bloom + 0.10 * por + 0.16 * grime + 0.08 * craq + 0.02 * fib + 0.09 * scr
    write_set("wood_panel", a, h, rough)


def wood_floor():
    s = 1300
    nb = 16                                                                                  # 125 mm boards
    B = boards(s, nb, (2.4, 5.0), 0.16, 20)
    ring = ring_profile(B["phase"])
    fib, por = fibres(B, s + 1), pores(B, s + 2, 0.07)
    # butt joints: 1 or 2 per board
    ends = np.zeros(nb)                                                                      # every board ends at v = 0 (segment swap in the shader)
    ly = B["y"] * 2000
    j = np.abs((ly - ends[B["b"]].astype(F) * 2000 + 1000) % 2000 - 1000)
    j2 = np.abs((ly - ((ends[B["b"]] + B["rng"].uniform(0.38, 0.62, nb)[B["b"]]) % 1).astype(F) * 2000 + 1000) % 2000 - 1000)
    second = (((B["y"] - ends[B["b"]]) % 1) > ((ends[B["b"]] * 0 + 0.5))).astype(F)
    j = np.minimum(j, np.where(B["b"] % 3 == 0, 1e3, j2))
    wobble = shift(spec(s + 3, 4, 200, 1.0, ax=1, ay=2), B["ox"], B["oy"]) * 0.35
    ed = np.minimum(B["fx"], 1 - B["fx"]) * B["bw"] + wobble
    ej = np.minimum(ed, j + wobble)
    gap = sm(1.7, 0.7, ej)
    ease = np.exp(-(np.maximum(ej - 1, 0) / 2.6) ** 1.3)
    fig = shift(spec(s + 4, 3, 30, 1.2, ax=1, ay=2.5), B["ox"], B["oy"])
    knot = np.exp(-np.maximum(B["kd"] - 0.6, 0) * 2.5)
    traffic = np.clip(0.5 + 0.38 * blotch(s + 5, 1, 8, 1.4), 0, 1)
    t = np.clip(0.50 - 0.30 * ring + 0.06 * fib + 0.05 * fig + B["R"](-1, 1) * 0.15 + 0.10 * traffic, 0, 1)
    a = ramp(t, [(0, "#271a11"), (0.3, "#44301f"), (0.55, "#62482f"), (0.8, "#7b5f41"), (1, "#8f7352")])
    grey = sm(-0.2, 1.4, blotch(s + 6, 1, 20, 1.3)) * traffic
    a = mix(a, a.mean(-1, keepdims=True) * col("#f2eade") * 1.05, grey * 0.55)
    a = mix(a, col("#160e08"), np.clip(por * 0.55 + knot * 0.72, 0, 1))
    grime = sm(0.0, 1.8, blotch(s + 7, 2, 50, 1.2) + 0.9 * np.exp(-ej / 7) - 0.4)
    a = mul(a, 1 - 0.38 * grime)
    scr = scratches(s + 8, 700, (30, 380), 1, ang=np.pi / 2, spread=2.4, amp=(0.1, 0.9))
    a = mix(a, col("#8a7255"), scr * 0.25)
    # cut nails, two at every end joint
    nail = np.zeros((N, N), F)
    for off in (14, -14):
        for fxp in (0.22, 0.78):
            for je in (ends, ):
                dy = (ly - je[B["b"]].astype(F) * 2000 - off + 1000) % 2000 - 1000
                nail = np.maximum(nail, sm(3.2, 2.0, np.sqrt((B["lx"] - (fxp - 0.5) * B["bw"]) ** 2 + dy ** 2)))
    a = mix(a, col("#1b1512"), nail * 0.85)
    a = mix(a, col("#0e0a07"), gap * 0.95)
    cup = (B["fx"] - 0.5) ** 2 * B["R"](-1.6, 3.2)
    split = pores(B, s + 9, 0.006, 60, 30, 140)
    a = mix(a, col("#120b07"), split * 0.7)
    h = 5 + B["R"](-0.6, 0.6) + cup * 1.0 - gap * 4.0 - ease * 0.8 - por * 0.22 - ring * 0.12 * traffic + fib * 0.03 + fig * 0.07 \
        - scr * 0.08 - nail * 0.5 - split * 1.0
    rough = 0.50 + 0.20 * traffic + 0.18 * grime + 0.03 * fib + 0.08 * por + 0.07 * scr
    rough = mix(rough, 0.95, gap)
    write_set("wood_floor", a, h, rough, save_height=True)


def timber_rot():
    s = 1400
    B = boards(s, 1, (4.0, 4.0), 0.0, 60)
    x, y = B["x"], B["y"]
    # one wide face: rings replaced by a periodic straight-grain phase
    g = spec(s + 1, 2, 30, 1.4, ax=1, ay=5)
    phase = x * 34 + g * 1.6 + spec(s + 2, 20, 200, 1.0, ax=1, ay=10) * 0.22
    ring = ring_profile(phase)
    fib = spec(s + 3, 80, 1000, 0.4, ax=1, ay=30)
    coarse = spec(s + 4, 25, 260, 0.6, ax=1, ay=14)
    chk = spec(s + 5, 7, 80, 0.8, ax=1, ay=11)                                             # drying checks
    check = sm(0.055, 0.0, np.abs(chk)) * sm(0.2, 1.2, spec(s + 6, 2, 14, 1.0, ax=1, ay=3))
    chk2 = spec(s + 7, 24, 200, 0.7, ax=1, ay=12)
    check2 = sm(0.10, 0.0, np.abs(chk2)) * sm(-0.2, 1.4, spec(s + 8, 3, 20, 1.0, ax=1, ay=2)) * 0.6
    rotf = blotch(s + 9, 1, 24, 1.35, ax=1, ay=1.8)
    rot = sm(0.55, 1.2, rotf)
    # cubical brown rot
    f1, f2, ci = voronoi(s + 10, 44, None, (spec(s + 11, 6, 60, 1) * 0.005, spec(s + 12, 6, 60, 1) * 0.004), jitter=0.65, ax=1.0)
    cube = sm(4.5, 0.5, (f2 - f1) * N * 0.5)
    cubeh = np.random.default_rng(s).uniform(-1, 1, ci.max() + 1).astype(F)[ci]
    worm = sm(2.6, 1.6, voronoi(s + 13, 900)[0] * N) * sm(0.2, 1.0, spec(s + 14, 2, 10, 1))
    adze = spec(s + 15, 5, 26, 0.8, ax=0.8, ay=1.2)
    h = 8 + adze * 0.55 - ring * 1.0 + coarse * 0.38 + fib * 0.10 - check * 6.0 - check2 * 1.8 - rot * (2.6 + cube * 3.2 - cubeh * 0.8) - worm * 2.2
    t = np.clip(0.48 - ring * 0.20 + coarse * 0.10 + fib * 0.10 + adze * 0.05, 0, 1)
    a = ramp(t, [(0, "#2a241d"), (0.35, "#453c31"), (0.6, "#5f5547"), (1, "#7f7462")])
    br = ramp(np.clip(0.5 + cubeh * 0.18 + fib * 0.06, 0, 1), [(0, "#1c130d"), (0.5, "#35241a"), (1, "#4c3727")])
    a = mix(a, br, rot * 0.88)
    a = mix(a, col("#0f0b08"), np.clip(check * 0.9 + check2 * 0.55 + cube * rot * 0.8 + worm * 0.8, 0, 1))
    mould = sm(0.9, 2.0, spec(s + 16, 5, 200, 0.95))
    a = mix(a, col("#6d7061"), mould * 0.32)
    wet = sm(0.4, 1.8, blotch(s + 17, 1, 20, 1.3, ax=1, ay=3))
    a = mul(a, 1 - 0.35 * wet)
    rough = 0.90 + 0.03 * fib - 0.24 * wet
    write_set("timber_rot", a, h, rough, save_height=True)


JOBS = [wood_oak, wood_panel, wood_floor, timber_rot]
