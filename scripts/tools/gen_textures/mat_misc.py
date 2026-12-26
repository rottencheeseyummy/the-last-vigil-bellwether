"""Paper, wax, ceramic, glass, and the shared helper maps of the master shader."""
from texlib import *


def paper_old():
    """0.5 m per tile."""
    s = 4100
    low, mid, fine = blotch(s, 1, 12, 1.4, brk=0.2), spec(s + 1, 8, 200, 0.9), spec(s + 2, 200, 1000, 0.2)
    fib = scratches(s + 3, 5200, (8, 40), 1, curve=1.6, amp=(0.1, 0.6))
    a = ramp(np.clip(0.55 + 0.11 * low + 0.03 * mid + 0.03 * fine, 0, 1), [(0, "#8d7850"), (0.4, "#b09c72"), (0.7, "#c6b58c"), (1, "#d6c8a3")])
    fox = sm(1.75, 2.6, spec(s + 4, 14, 120, 0.7)) * sm(-0.4, 1.2, spec(s + 5, 2, 8, 1))
    a = mix(a, col("#8a5c30"), fox * 0.62)
    wf = blotch(s + 6, 1, 10, 1.5, brk=0.12)
    tide = np.exp(-((wf - 0.9) / 0.04) ** 2)
    a = mix(a, col("#7d5f35"), np.clip(tide * 0.5 + sm(0.9, 2, wf) * 0.22, 0, 1))
    a = mix(a, col("#7f6a45"), fib * 0.22)
    cr = 1 - np.abs(spec(s + 7, 2, 16, 1.1))
    crease = sm(0.965, 1.0, cr) * sm(0.2, 1.2, spec(s + 8, 1, 6, 1))
    a = mix(a, col("#92794d"), crease * 0.40)
    h = 1 + low * 0.10 + mid * 0.02 + fine * 0.008 + fib * 0.010 + crease * 0.10
    write_set("paper_old", a, h, 0.86 + 0.03 * mid - 0.05 * fox, 0.0, 500.0)


def wax():
    """0.25 m per tile. Low relief; thickness look comes from the shader."""
    s = 4200
    low, mid, fine = spec(s, 1, 8, 1.4), spec(s + 1, 5, 60, 1.2), spec(s + 2, 160, 900, 0.3)
    run = spec(s + 3, 5, 50, 1.0, ax=1, ay=6)
    drip = sm(0.4, 1.7, run)
    a = ramp(np.clip(0.55 + 0.10 * low + 0.05 * mid + 0.10 * drip, 0, 1), [(0, "#a88d5e"), (0.5, "#c9b486"), (1, "#e0d1ab")])
    dust = sm(0.4, 2.2, blotch(s + 4, 1, 70, 1.0))
    a = mix(a, col("#80705a"), dust * 0.28)
    soot = sm(0.9975, 0.9995, U(spec(s + 5, 60, 260, 0.4)))
    a = mix(a, col("#2d251c"), soot * 0.65)
    scr = scratches(s + 6, 160, (20, 160), 1, amp=(0.1, 0.6))
    h = 2 + drip * 0.95 + low * 0.25 + mid * 0.08 + fine * 0.004 - scr * 0.03
    write_set("wax", a, h, 0.42 + 0.05 * mid + 0.25 * dust + 0.10 * scr, 0.0, 250.0, ao_strength=0.4)


def ceramic():
    """0.5 m per tile: ivory glaze with crazing."""
    s = 4300
    low, mid, fine = spec(s, 1, 10, 1.4), spec(s + 1, 8, 90, 1.1), spec(s + 2, 200, 1000, 0.2)
    c1, _, _ = ridge_cracks(s + 3, 1500, 1.0, 0.04)
    c2, _, _ = ridge_cracks(s + 4, 9000, 0.8, 0.03)
    m = sm(-0.8, 0.8, spec(s + 5, 1, 8, 1.1))
    craze = np.clip(c1 * m + c2 * 0.45 * sm(0.0, 1.2, spec(s + 6, 2, 9, 1)), 0, 1)
    a = ramp(np.clip(0.55 + 0.10 * low + 0.03 * mid, 0, 1), [(0, "#a39c89"), (0.5, "#bdb6a2"), (1, "#cfc9b6")])
    tea = blur(craze, 3.5) * sm(-0.2, 1.4, blotch(s + 7, 1, 12, 1.3))
    a = mix(a, col("#7b6240"), np.clip(craze * 0.42 + tea * 0.85, 0, 1))
    pin = sm(0.9975, 0.9995, U(spec(s + 8, 80, 260, 0.3)))
    a = mix(a, col("#4b3d2a"), pin * 0.7)
    chip = sm(2.6, 2.68, spec(s + 9, 5, 200, 0.9))
    a = mix(a, col("#93806a"), chip * 0.9)
    grime = sm(0.6, 2.2, blotch(s + 10, 1, 50, 1.2))
    a = mul(a, 1 - 0.22 * grime)
    h = 1 + low * 0.05 + mid * 0.012 - craze * 0.025 - pin * 0.05 - chip * 0.35
    write_set("ceramic", a, h, 0.12 + 0.02 * mid + 0.20 * grime + 0.6 * chip + 0.15 * craze + 0.1 * pin, 0.0, 500.0, bake_ao=0.15)


def glass_frosted():
    """0.5 m per tile: acid-etched pebble with hand grease. orm.g = roughness, albedo.a not used."""
    s = 4400
    f1, f2, _ = voronoi(s, 5200, None, (spec(s + 1, 20, 90, 1) * 0.003, spec(s + 2, 20, 90, 1) * 0.003))
    peb = sm(0, 0.012, f2 - f1)
    low, mid, fine = blotch(s + 3, 1, 16, 1.2), spec(s + 4, 20, 260, 0.8), spec(s + 5, 200, 1000, 0.1)
    dirt = sm(0.1, 2.0, low)
    a = ramp(np.clip(0.62 + 0.05 * mid - 0.25 * dirt, 0, 1), [(0, "#5d5a4c"), (0.6, "#a3a698"), (1, "#c2c7bb")])
    h = peb * 0.14 + mid * 0.02 + fine * 0.006
    write_set("glass_frosted", a, h, 0.38 + 0.25 * dirt + 0.04 * mid, 0.0, 500.0, ao_strength=0.3, bake_ao=0)


def glass_smudge():
    s = 4450
    x, y = grid()
    low, mid = blotch(s, 1, 24, 1.2), spec(s + 1, 6, 200, 0.9)
    wipe = spec(s + 2, 4, 200, 0.7, ax=5, ay=1)
    scr = scratches(s + 3, 200, (30, 300), 1, amp=(0.1, 0.6))
    dirt = np.clip(sm(-0.2, 2.0, low) * 0.7 + 0.12 * sm(0, 2, wipe) + scr * 0.35, 0, 1)
    a = np.broadcast_to(col("#8e8a7c"), (N, N, 3)) * 1.0
    write_set("glass_clear", a, 1 + mid * 0.004 - scr * 0.01, 0.05 + 0.5 * dirt, 0.0, 500.0, ao=np.ones((N, N), F), bake_ao=0)
    im = np.concatenate([np.asarray(a, F), (0.02 + 0.15 * dirt)[..., None]], -1)
    save(os.path.join(OUT_MAT, "glass_clear_albedo.png"), im)


def helper_maps():
    """_macro_noise: 4 independent periodic fields (RGBA) for macro variation, dirt break-up, wet break-up, ripples.
    _detail_mineral_normal / _detail_fibre_normal / _detail_brushed_normal: sub-millimetre relief."""
    os.makedirs(OUT_MAT, exist_ok=True)
    z = 512
    ch = [spec(4500, 2, 24, 1.3, size=z), spec(4501, 3, 200, 1.0, size=z), spec(4502, 2, 90, 1.25, size=z), spec(4503, 6, 60, 0.9, size=z)]
    save(os.path.join(OUT_MAT, "_macro_noise.png"), np.stack([U(c) for c in ch], -1))
    write_import(os.path.join(OUT_MAT, "_macro_noise.png"), "orm")
    d = 1024
    pores = sm(0.93, 0.99, U(spec(4510, 60, 240, 0.2, size=d)))
    m = spec(4511, 30, 500, 0.5, size=d) * 0.06 - pores * 0.35 + spec(4512, 8, 60, 0.9, size=d) * 0.05
    b = spec(4520, 40, 500, 0.4, ax=1, ay=14, size=d) * 0.07
    X, Y = np.mgrid[0:d, 0:d][1].astype(F), np.mgrid[0:d, 0:d][0].astype(F)
    j = spec(4530, 4, 60, 1, size=d) * 0.5
    p = 8
    u, v = (X + j) / p, (Y + j) / p
    over = ((np.floor(u) + np.floor(v)) % 2) == 0
    fu, fv = u % 1 - .5, v % 1 - .5
    w = np.where(over, np.sqrt(np.clip(1 - 4 * fu * fu, 0, 1)) * (.5 + .5 * np.cos(fv * np.pi)), np.sqrt(np.clip(1 - 4 * fv * fv, 0, 1)) * (.5 + .5 * np.cos(fu * np.pi)))
    w = w * 0.9 + spec(4531, 100, 500, 0.1, size=d) * 0.06
    for nm, h, k in (("mineral", m, 5.0), ("fibre", b, 5.0), ("weave", w, 1.4)):
        q = os.path.join(OUT_MAT, f"_detail_{nm}_normal.png")
        save(q, normal_from_height(h, 1.0, k * 0.8))
        write_import(q, "normal")


JOBS = [paper_old, wax, ceramic, glass_frosted, glass_smudge, helper_maps]
