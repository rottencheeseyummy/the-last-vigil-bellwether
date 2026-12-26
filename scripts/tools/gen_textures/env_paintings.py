"""Six original dim oil paintings: four Bellwether portraits, the bell foundry, the Memorial House. 1536 x 2048 (landscapes 2048 x 1536)."""
from texlib import *
from sdf import *

SKIN, EYE, HAIR, COAT, LINEN, LIP, METAL, GLOW, STONE, WOOD, GROUND, WINDOW, DARK = range(13)


# ------------------------------------------------------------------ painter
def lic(noise, ang, L=14):
    c, s = np.cos(ang), np.sin(ang)
    out, wsum = noise.copy(), 1.0
    for sg in (-1, 1):
        ox, oy = np.zeros_like(ang), np.zeros_like(ang)
        for i in range(1, L + 1):
            ox, oy = ox + sg * c, oy + sg * s
            out += warp(noise, ox, oy, mode="reflect")
            wsum += 1
    return out / wsum


def paint(ref, seed, w, h, detail=None, radii=(34, 17, 9, 5), jitter=0.05):
    """re-paint `ref` (h0,w0,3) with layered curved strokes; detail map 0..1 asks for smaller strokes."""
    rng = np.random.default_rng(seed)
    H, W = 1366 if h > w else 1024, 1024 if h > w else 1366
    im = np.asarray(Image.fromarray((np.clip(ref, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), F) / 255
    dt = np.asarray(Image.fromarray((np.clip(detail, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), F) / 255 if detail is not None else np.zeros((H, W), F)
    lum = blur(im.mean(-1), 5)
    gy, gx = np.gradient(lum)
    cx = spec(seed, 1, 6, 1.5, size=(H, W)) * 0.006
    cy = spec(seed + 1, 1, 6, 1.5, size=(H, W)) * 0.006
    ang = np.arctan2(gx + cx, -(gy + cy))                          # along the contours
    can = Image.new("RGB", (W, H), tuple(int(v * 255) for v in im.mean((0, 1)) * 0.7))
    d = ImageDraw.Draw(can)
    ht = Image.new("L", (W, H), 128)
    dh = ImageDraw.Draw(ht)
    for li, r in enumerate(radii):
        src = np.stack([blur(im[..., i], r * 0.45) for i in range(3)], -1)
        step = max(2, r * 0.85)
        yy, xx = np.mgrid[0:H:step, 0:W:step]
        pts = np.stack([xx.ravel(), yy.ravel()], -1) + rng.normal(0, r * 0.45, (xx.size, 2))
        pts = pts[(pts[:, 0] >= 0) & (pts[:, 0] < W) & (pts[:, 1] >= 0) & (pts[:, 1] < H)]
        ii = pts.astype(int)
        if li > 0:
            cur = np.asarray(can, F) / 255
            err = blur(np.abs(cur - src).sum(-1), r * 0.5)[ii[:, 1], ii[:, 0]]
            dd = dt[ii[:, 1], ii[:, 0]]
            keep = err > (0.055 - 0.040 * dd)
            if r <= 5:
                keep &= (dd > 0.25) | (err > 0.12)
            pts = pts[keep]
        rng.shuffle(pts)
        for (x, y) in pts:
            c = src[int(y), int(x)]
            jit = 1 + rng.normal(0, jitter)
            c = np.clip(c * jit + rng.normal(0, 0.008, 3), 0, 1)
            n = 6
            q = [(x, y)]
            px, py, pa = x, y, None
            L = r * rng.uniform(1.6, 4.2)
            for _k in range(n):
                xi, yi = int(np.clip(px, 0, W - 1)), int(np.clip(py, 0, H - 1))
                a = ang[yi, xi]
                if pa is not None and np.cos(a - pa) < 0:
                    a += np.pi
                pa = a
                px, py = px + np.cos(a) * L / n, py + np.sin(a) * L / n
                q.append((px, py))
            ww = max(1, int(r * rng.uniform(0.7, 1.25)))
            col_ = tuple(int(v * 255) for v in c)
            d.line(q, fill=col_, width=ww, joint="curve")
            hv = int(np.clip(rng.normal(130, 34) + (c.mean() - 0.3) * 90, 0, 255))
            dh.line(q, fill=hv, width=ww, joint="curve")
    can = can.resize((w, h), Image.BICUBIC)
    ht = np.asarray(ht.resize((w, h), Image.BICUBIC), F) / 255
    A2 = np.asarray(Image.fromarray(ang.astype(F)).resize((w, h), Image.NEAREST), F)
    nz = np.random.default_rng(seed + 5).standard_normal((h, w)).astype(F)
    br = lic(blur(nz, 0.8), A2, 13)
    br = br / br.std()
    a = np.asarray(can, F) / 255
    lumi = a.mean(-1)
    a = a * (1 + 0.055 * br)[..., None]
    height = ht * 0.30 + br * 0.035 * (0.5 + lumi) + blur(lumi, 1.0) * 0.25          # impasto in the lights
    return a, height


def age(a, h_, seed, w, h, dark_masks=(), yellow=0.62, name=""):
    """varnish, craquelure, dirt; writes the set."""
    S = max(w, h)
    crop = lambda f: f[:h, :w]
    crk, e, _ = ridge_cracks(seed + 20, 2600, 1.2, 0.05, size=S)
    crk2, _, _ = ridge_cracks(seed + 21, 420, 1.5, 0.06, size=S)
    gate = crop(sm(-0.3, 1.3, spec(seed + 22, 1, 7, 1.2, size=S)))
    crk = np.clip(crop(crk) * gate * 0.75 + crop(crk2) * 0.8 * crop(sm(-0.6, 0.9, spec(seed + 27, 1, 5, 1.2, size=S))), 0, 1)
    var = crop(blotch_s(seed + 23, 1, 12, S))
    a = a * mix(np.ones(3, F), col("#d9b877"), yellow) * (1 - 0.10 * sm(-0.5, 2, var))[..., None]
    a = a + col("#1a1206") * 0.10
    dk = np.zeros((h, w), F)
    for m in dark_masks:
        dk = np.maximum(dk, m)
    a = mix(a, col("#120c06") + a * 0.10, dk)
    bloom = crop(sm(1.0, 2.6, blotch_s(seed + 24, 2, 24, S))) * 0.14
    a = mix(a, col("#6f6b5f"), bloom)
    a = mix(a, a * 0.32, crk * 0.62)
    loss = crop(sm(3.0, 3.1, blotch_s(seed + 25, 5, 60, S)))
    a = mix(a, col("#7d6f58"), loss * 0.9)
    x, y = grid(h, w)
    ed = np.minimum(np.minimum(x, 1 - x) * w, np.minimum(y, 1 - y) * h)
    a = mul(a, 1 - 0.45 * np.exp(-ed / 55))
    X = np.mgrid[0:h, 0:w]
    canvas = (np.sin(X[1] * 2 * np.pi / 4) * np.sin(X[0] * 2 * np.pi / 4)).astype(F)
    H = h_ + canvas * 0.012 - crk * 0.16 - loss * 0.22 + crop(spec(seed + 26, 1, 5, 1.4, size=S)) * 0.3
    H = mix(H, blur(H, 2.0) , dk * 0.7)
    rough = 0.36 + 0.10 * sm(-1, 2, var) + 0.28 * crk + 0.35 * loss + 0.9 * bloom - 0.10 * dk
    p = os.path.join(OUT_ENV, name)
    os.makedirs(OUT_ENV, exist_ok=True)
    ao = 1 - 0.4 * crk
    save(p + ".png", a)
    save(p + "_normal.png", normal_from_height(H, 0.42, 1.0, wrap=False))
    save(p + "_orm.png", np.stack([ao, np.clip(rough, 0, 1), np.zeros_like(ao)], -1))
    write_import(p + ".png", "albedo"); write_import(p + "_normal.png", "normal"); write_import(p + "_orm.png", "orm")


def blotch_s(seed, lo, hi, S):
    return (spec(seed, lo, hi, 1.3, size=S) + 0.35 * spec(seed + 7, hi, 500, 0.8, size=S)) / 1.06


# ------------------------------------------------------------------ portraits
def head_scene(o):
    yaw, pitch = o["yaw"], o.get("pitch", 0.0)
    fem, old = o["fem"], o["old"]
    jw, jl = o.get("jaw", 0.47), o.get("jawlen", 0.62)

    def scene(p):
        q = rot(rot(p, yaw, "y"), pitch, "x")
        s = q.copy(); s[:, 0] = np.abs(s[:, 0])
        d = ell(q, (0, .28, -.10), (.60, .70, .74))
        d = su(d, ell(q, (0, -.24, .10), (jw, jl, .55)), .18)
        d = su(d, ell(q, (0, -.72 - .04 * (1 - fem), .40), (.16, .13, .15)), .16)
        d = su(d, ell(s, (.30, -.09, .43), (.17, .13, .17)), .14)
        if old:                                                         # hollow cheeks
            d = ss(d, ell(s, (.42, -.36, .52), (.13, .20, .12)), .16)
        d = su(d, cap(s, (.08, .235, .635), (.36, .22, .50), .055 + .02 * (1 - fem)), .09)
        d = ss(d, ell(s, (.235, .075, .70), (.15, .10, .12)), .10)
        n = cap(q, (0, .16, .64), (0, -.15, .84 + .03 * (1 - fem)), .050, .078)
        n = su(n, ell(s, (.070, -.185, .74), (.060, .048, .075)), .05)
        d = su(d, n, .07)
        d = su(d, ell(q, (0, -.40, .56), (.20, .13, .12)), .10)
        lip = np.minimum(ell(q, (0, -.365, .675), (.135, .030, .045)), ell(q, (0, -.425, .665), (.115, .036, .050)))
        d2 = su(d, lip, .03)
        d2 = ss(d2, ell(q, (0, -.394, .73), (.16, .0085, .09)), .018)
        # ears and neck
        d2 = su(d2, ell(s, (.60, .00, -.04), (.055, .17, .10)), .04)
        d2 = su(d2, cap(q, (0, -.6, -.05), (0, -1.35, -.12), .30 if fem else .36), .12)
        eye = ell(s, (.235, .070, .560), (.115, .115, .115))
        lid = ell(s, (.235, .070, .560), (.130, .130, .130))
        ap = np.maximum(np.abs(s[:, 1] - .062 + (s[:, 0] - .235) ** 2 * 2.2) - (.034 if not old else .026), .57 - s[:, 2])
        lid = np.maximum(lid, -ap)
        d2 = su(d2, lid, .035)
        lipm = (np.abs(lip - d2) < .012)
        mats = np.where(lipm, LIP, SKIN)
        # hair
        hr = ell(q, (0, .34, -.14), (.665, .735, .785))
        front = q[:, 2] * .86 + (.52 - q[:, 1]) * .95 - o.get('hairline', .25 if fem else .20) - 1.25 * q[:, 0] ** 2
        thin = .075 * sm(-.34, .02, front)                             # hair thins out towards the hairline
        if not o.get('bald'):
            hr = hr + thin
        if fem:
            hr = np.maximum(hr, front * .7)
            hr = su(hr, np.maximum(ell(s, (.44, .26, .04), (.24, .34, .42)), front), .10) + .035 * np.exp(-(q[:, 0] / .035) ** 2) * (q[:, 2] > -.2)
            hr = np.maximum(hr, -ell(q, (0, -.05, .72), (.47, .52, .5)))
            hr = np.minimum(hr, ell(q, (0, .82 if o["bun"] == "top" else .25, -.25 if o["bun"] == "top" else -.92), (.30, .22, .30)))
        elif o.get("bald"):
            hr = np.maximum(ell(q, (0, .10, -.18), (.665, .50, .74)), q[:, 2] - .12)
        else:
            hr = np.maximum(hr, front * .7)
            hr = np.minimum(hr, np.maximum(ell(s, (.56, -.02, .10), (.10, .32, .16)), q[:, 2] - .24))      # side whiskers
        strands = .0045 * np.sin(q[:, 0] * 60 + 6 * np.sin(q[:, 1] * 4 + q[:, 2] * 3)) + .003 * np.sin(q[:, 2] * 90 + q[:, 1] * 35)
        hr = hr + strands
        if o.get("beard"):
            b = ell(q, (0, -.72, .34), (.44, .52 if o["beard"] == 1 else .82, .36))
            b = su(b, ell(s, (.40, -.40, .22), (.17, .34, .28)), .10)
            b = np.maximum(b, -ell(q, (0, -.36, .80), (.17, .075, .22)))
            b = b + .012 * np.sin(q[:, 0] * 40 + 6 * np.sin(q[:, 1] * 5)) + strands
            hr = np.minimum(hr, b)
        if o.get("moust"):
            hr = np.minimum(hr, cap(s, (.03, -.285, .74), (.25, -.37, .58), .055, .030) + strands)
        # clothes: shoulders, coat, collar
        p = p - A(0, .26, 0)
        s = p.copy(); s[:, 0] = np.abs(s[:, 0])
        sh = ell(p, (0, -2.45, -.22), (1.62, 1.18, .72)) + .012 * np.sin(p[:, 0] * 9 + p[:, 1] * 5)
        sh = su(sh, ell(s * [1, 1, 1], (0, -1.45, -.15), (.55, .35, .45)), .2)
        coat = sh
        if fem:
            c2 = cap(p, (0, -1.38, -.08), (0, -1.00, -.05), .43, .385) + .010 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 40)
            col_ = (c2, LINEN if o.get("lace") else COAT)
            br = ell(p, (0, -1.35, .42), (.085, .11, .06))
            return un((d2, mats), (eye, EYE), (hr, HAIR), (coat, COAT), col_, (br, METAL))
        lin = np.maximum(ell(p, (0, -2.42, -.18), (1.62, 1.18, .74)), np.abs(p[:, 0]) - (-1.25 - p[:, 1]) * .34 - .16)
        cl = np.maximum(cap(p, (0, -1.32, -.08), (0, -1.02, -.05), .44, .42), -((p[:, 2]) - np.abs(p[:, 0]) * .8 + 1.3) )
        tie = np.minimum(ell(s, (.13, -1.38, .40), (.15, .075, .07)), ell(p, (0, -1.38, .43), (.05, .055, .06)))
        lap = np.minimum(1e3, cap(s, (.20, -1.45, .30), (.42, -2.6, .62), .10, .15))
        lap = np.maximum(lap, -9)
        return un((d2, mats), (eye, EYE), (hr, HAIR), (coat, COAT), (lin, LINEN), (cl, LINEN), (tie, DARK), (lap, COAT))
    return scene


def portrait(o):
    w, h = 1536, 2048
    rw, rh = 510, 680
    sc = head_scene(o)
    p, n, m, hit, rd, t = march(sc, rw, rh, (0, -.40, 6.2), (0, -.70, 0), 34.5, steps=52, tmax=9)
    H = np.where(hit)[0]
    P, Nn = p[H], n[H]
    lp = o.get("light", (-3.2, 3.0, 4.2))
    s, l, _ = shadow(sc, P, Nn, lp)
    ao = occl(sc, P, Nn)
    M = m[H]
    pal = {SKIN: o["skin"], LIP: o["lip"], EYE: "#b7ab95", HAIR: o["hair"], COAT: o["coat"], LINEN: "#cfc3a4", METAL: "#8b6a34", DARK: "#0e0b0a"}
    alb = np.zeros((len(H), 3), F)
    for k, c in pal.items():
        alb[M == k] = col(c) ** 2.2
    q = rot(rot(P, o["yaw"], "y"), o.get("pitch", 0), "x")
    # painted eyes, flush, brows
    ex = np.abs(q[:, 0]) - .235
    gaze = o.get("gaze", 0.0)
    er = np.sqrt((q[:, 0] - np.sign(q[:, 0]) * .235 - gaze) ** 2 + (q[:, 1] - .066) ** 2)
    iris = sm(.056, .048, er) * (M == EYE)
    alb = mix(alb, (col(o["iris"]) ** 2.2)[None], iris[:, None])
    alb = mix(alb, (col("#060505") ** 2.2)[None], (sm(.026, .020, er) * (M == EYE))[:, None])
    cheek = np.exp(-((np.abs(q[:, 0]) - .30) ** 2 + (q[:, 1] + .16) ** 2) / .03) + np.exp(-(q[:, 0] ** 2 + (q[:, 1] + .17) ** 2) / .012) * .7
    alb = mix(alb, alb * col("#e08468") * 1.1, (np.clip(cheek, 0, 1) * (M == SKIN) * .55)[:, None])
    brow = np.exp(-((q[:, 1] - .245 - .05 * np.sin((np.abs(q[:, 0]) - .1) * 6)) / .030) ** 2) * sm(.07, .12, np.abs(q[:, 0])) * sm(.42, .34, np.abs(q[:, 0])) * (q[:, 2] > .3)
    alb = mix(alb, (col(o["hair"]) ** 2.2)[None] * .8, (brow * (M == SKIN) * .75)[:, None])
    sock = np.exp(-((np.abs(q[:, 0]) - .235) ** 2 / .018 + (q[:, 1] - .03) ** 2 / .012)) * (M == SKIN)
    alb = mix(alb, alb * col("#a5806b"), (sock * (.5 + .4 * o["old"]))[:, None])
    if o["old"]:
        wr = np.sin(q[:, 1] * 62 + 4 * np.sin(q[:, 0] * 5)) * np.exp(-((q[:, 1] - .46) / .13) ** 2) + np.sin((np.abs(q[:, 0]) * .6 + q[:, 1]) * 70) * np.exp(-((np.abs(q[:, 0]) - .44) ** 2 + (q[:, 1] - .03) ** 2) / .012)
        alb = alb * (1 - .16 * np.clip(wr, 0, 1) * (M == SKIN))[:, None]
    nl = np.clip((Nn * l).sum(-1), 0, 1)
    sss = np.clip(((Nn * l).sum(-1) + .25) / 1.25, 0, 1) ** 1.5
    dif = np.where((M == SKIN) | (M == LIP), sss * .6 + nl * .4, nl) * (0.12 + 0.88 * s)
    vdir = -rd[H]
    hv = l + vdir; hv /= L_(hv)[:, None]
    sp = np.clip((Nn * hv).sum(-1), 0, 1)
    gloss = np.where(M == EYE, 160, np.where(M == METAL, 60, np.where(M == HAIR, 24, 18)))
    sk = np.where(M == EYE, 1.4, np.where(M == METAL, .9, np.where(M == HAIR, .07, np.where(M == SKIN, .06, .015))))
    warm, cool = A(1.0, .86, .64), A(.42, .46, .52)
    c = alb * (dif[:, None] * warm * 1.30 + (ao * (.10 + .05 * Nn[:, 1]))[:, None] * cool * 1.0 + (np.clip(Nn[:, 0], 0, 1) ** 2 * .10 * ao)[:, None] * A(.8, .5, .3))
    c += ((sp ** gloss) * sk * s)[:, None] * warm
    # background: brown scumble, lighter behind the shadow side
    X, Y = grid(rh, rw)
    bgk = .5 + .5 * np.exp(-(((X - .72) / .42) ** 2 + ((Y - .36) / .45) ** 2))
    bgn = spec(o["seed"], 1, 20, 1.2, size=(rh, rw)) * .12
    bg = (col(o["bg"]) ** 2.2)[None, None] * (bgk + bgn)[..., None] * .95
    img = bg.reshape(-1, 3).astype(F)
    img[H] = c
    img = np.clip(img, 0, 1) ** (1 / 2.2)
    img = img.reshape(rh, rw, 3)
    det = np.zeros(rw * rh, F)
    det[H] = np.where(np.isin(M, (SKIN, EYE, LIP)), 1.0, np.where(M == HAIR, .55, .22)) * np.clip(1.25 - np.abs(q[:, 1] + .15) * .55, .2, 1)
    det = blur(det.reshape(rh, rw), 3)
    a, hh = paint(img, o["seed"], w, h, det, radii=(36, 18, 9, 4, 3))
    a, hh = a, hh
    # dark varnish: runs and blooms that swallow part of the face
    fx, fy = grid(h, w)
    S = h
    g = spec(o["seed"] + 31, 2, 30, 1.25, size=S)[:h, :w] * .10 + spec(o["seed"] + 32, 3, 120, 1.0, ax=1, ay=7, size=S)[:h, :w] * .065 + spec(o["seed"] + 33, 40, 500, .6, size=S)[:h, :w] * .018
    ms = []
    for (cx, cy, rx, ry, k) in o["dark"]:
        r = np.sqrt(((fx - cx) / rx) ** 2 + ((fy - cy) / ry) ** 2)
        ms.append(sm(1.12, .72, r + g * 1.8) * k)
        drip = sm(.25, .9, spec(o["seed"] + 34, 6, 60, 1.0, ax=1, ay=14, size=S)[:h, :w]) * sm(rx * 1.05, rx * .5, np.abs(fx - cx)) * sm(cy, cy + .1, fy) * sm(cy + ry * 2.6, cy + ry * 1.0, fy + g)
        ms.append(drip * k * .72)
    age(a * o.get("gain", 1.0), hh, o["seed"], w, h, ms, name=o["name"])


BASE = dict(skin="#a98a70", lip="#855345", iris="#4a3b28", bg="#4a3a26")


def painting_01():       # Josiah: patriarch, white beard; the eyes and brow are gone
    portrait(dict(BASE, name="painting_01", seed=5101, yaw=.50, fem=0, old=1, hair="#b3aa98", coat="#1c1916", beard=2, moust=1, bald=1,
                  jaw=.48, dark=[(.47, .315, .19, .085, .97), (.80, .15, .2, .16, .6)]))


def painting_02():       # Temperance: high black collar, bun; half of the face lost
    portrait(dict(BASE, name="painting_02", seed=5201, yaw=-.42, pitch=.02, fem=1, old=1, bun="top", hair="#7f7565", coat="#141216", skin="#a99078",
                  jaw=.43, light=(2.8, 3.0, 4.4), bg="#3d3a2b", dark=[(.46, .37, .15, .17, .97), (.2, .75, .2, .2, .5)]))


def painting_05():       # Alden: moustache, middle-aged; darkness rises over mouth and jaw
    portrait(dict(BASE, name="painting_05", seed=5301, yaw=.30, fem=0, old=0, hair="#33241a", coat="#201c1c", moust=1, skin="#a78468", bg="#453428",
                  gaze=.012, dark=[(.53, .325, .20, .085, .965), (.18, .2, .14, .2, .5)]))


def painting_04():       # Constance: young, lace collar, looks away; varnish has taken almost the entire face
    portrait(dict(BASE, name="painting_04", seed=5401, yaw=.72, pitch=-.04, fem=1, old=0, bun="low", lace=1, hair="#4c2f1d", coat="#26202a", skin="#b39880",
                  jaw=.415, gaze=.02, bg="#3f3d30", dark=[(.55, .35, .17, .165, .985)]))


# ------------------------------------------------------------------ foundry
def painting_03():       # the bell foundry (the only landscape frame)
    w, h, rw, rh = 2048, 1536, 600, 450

    def bell(p, c, k):
        q = (p - A(*c)) / k
        r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
        prof = np.interp(q[:, 1], [-1.0, -.9, -.7, -.3, .2, .55, .75, .86], [1.0, .97, .80, .62, .54, .50, .38, .10]).astype(F)
        d = np.maximum((r - prof) * .72, np.abs(q[:, 1] + .07) - .93)
        d = np.minimum(d, np.maximum(np.abs(r - prof) - .025, np.abs(q[:, 1] + .82) - .02) * .8)
        d = np.minimum(d, np.maximum(np.abs(r - prof) - .018, np.abs(q[:, 1] - .42) - .015) * .8)
        d = np.minimum(d, cap(q, (-.16, .82, 0), (.16, 1.02, 0), .06))
        d = np.minimum(d, cap(q, (.16, .82, 0), (-.16, 1.02, 0), .06))
        return d * k

    def man(p, c, s=1.0, lean=0.0):
        q = rot((p - A(*c)) / s, lean, "z")
        d = cap(q, (0, 1.42, 0), (0, .95, 0), .20, .19)
        d = su(d, ell(q, (0, 1.72, 0), (.11, .14, .12)), .05)
        d = np.minimum(d, np.maximum(ell(q, (0, 1.80, 0), (.20, .05, .20)), -9))
        d = np.minimum(d, cap(q, (-.09, .95, 0), (-.13, .05, .05), .11, .075))
        d = np.minimum(d, cap(q, (.09, .95, 0), (.15, .05, -.05), .11, .075))
        d = np.minimum(d, cap(q, (.20, 1.38, 0), (.55, 1.05, .15), .065, .05))
        d = np.minimum(d, cap(q, (-.20, 1.38, 0), (.42, 1.00, .2), .065, .05))
        return d * s

    def scene(p):
        fl = p[:, 1] + .015 * np.sin(p[:, 0] * 3) * np.sin(p[:, 2] * 2.3)
        bk = p[:, 2] + 6.0 + .05 * np.sin(p[:, 0] * 11) * np.sin(p[:, 1] * 8)
        sd = 6.5 - np.abs(p[:, 0])
        b1 = bell(p, (-1.1, 2.55, -1.2), 1.35)
        b2 = bell(p, (-4.3, .95, -3.6), .95)
        b3 = bell(p, (-3.0, .60, .6), .60)
        fur = ss(box(p, (3.9, 1.6, -4.4), (1.5, 1.7, 1.2), .05), box(p, (3.7, .95, -3.2), (.55, .62, .9), .10), .05)
        fur = np.minimum(fur, box(p, (3.9, 5.0, -4.6), (.75, 2.0, .7), .03))
        px = p.copy(); px[:, 0] = (p[:, 0] + 9) % 4.5 - 2.25
        beams = np.minimum(box(p, (0, 5.0, -1.2), (6.6, .17, .17)), box(px, (0, 3, -5.5), (.17, 3.2, .17)))
        beams = np.minimum(beams, cap(px, (0, 3.6, -5.5), (1.4, 5.0, -5.5), .10))
        chain = cap(p, (-1.1, 4.0, -1.2), (-1.1, 5.0, -1.2), .05)
        glow = box(p, (3.7, .62, -3.9), (.50, .30, .35), .02)
        run = np.maximum(cap(p, (3.6, .02, -2.9), (.6, .02, -1.0), .10), p[:, 1] - .05)
        men = np.minimum(man(p, (2.2, 0, -2.0), 1.0, .12), man(p, (.95, 0, -2.9), 1.02, -.08))
        lad = man(p, (4.9, 0, -.3), 1.05, 0)
        return un((fl, GROUND), (bk, STONE), (sd, STONE), (b1, METAL), (b2, METAL), (b3, METAL), (fur, STONE), (beams, WOOD), (chain, DARK), (glow, GLOW),
                  (run, GLOW), (men, DARK), (lad, DARK))
    p, n, m, hit, rd, t = march(scene, rw, rh, (.3, 1.75, 6.4), (.1, 2.05, 0), 50, steps=80, tmax=25)
    H = np.where(hit)[0]; P, Nn, M = p[H], n[H], m[H]
    alb = np.zeros((len(H), 3), F)
    for k, c in {GROUND: "#5b4a37", STONE: "#6b5641", METAL: "#8d6a3b", WOOD: "#4b3624", DARK: "#2c231c", GLOW: "#ffffff"}.items():
        alb[M == k] = col(c) ** 2.2
    br = (np.abs(np.sin(P[:, 1] * 12)) > .12) * .25 + .75
    alb = np.where((M == STONE)[:, None], alb * br[:, None], alb)
    c = np.zeros_like(alb)
    for lp, lc, pw in (((3.6, .95, -2.8), (1.0, .45, .13), 5.2), ((1.8, .45, -1.7), (1.0, .42, .10), 1.5), ((-4.5, 7.0, 3.0), (.35, .42, .50), 7.0)):
        s, l, dist = shadow(scene, P, Nn, lp, k=7, steps=18)
        nl = np.clip((Nn * l).sum(-1), 0, 1)
        hv = l - rd[H]; hv /= L_(hv)[:, None]
        sp = np.clip((Nn * hv).sum(-1), 0, 1) ** 40 * (M == METAL) * 2.2
        c += alb * (nl * s * pw / (.6 + dist ** 2 * .35))[:, None] * A(*lc) * 2.0 + (sp * s * pw / (1 + dist ** 2 * .3))[:, None] * A(*lc) * .4
    c += alb * (occl(scene, P, Nn) * .055)[:, None] * A(.8, .75, .7)
    c = np.where((M == GLOW)[:, None], A(1.0, .62, .18) * 1.0, c)
    img = np.tile((col("#120d08") ** 2.2)[None], (rw * rh, 1)).astype(F)
    img[H] = c
    img = img.reshape(rh, rw, 3)
    gl = np.stack([blur(np.where((m.reshape(rh, rw) == GLOW), 1.0, 0).astype(F), s) for s in (14, 45, 110)], 0)
    smoke = .6 + .4 * sm(-1, 1.5, spec(5501, 2, 30, 1.2, size=(rh, rw)))
    img += (gl[0] * .8 + gl[1] * 1.3 + gl[2] * 1.6)[..., None] * A(1.0, .42, .12) * .55 * smoke[..., None]
    img = np.clip(img, 0, 1) ** (1 / 2.2)
    det = blur(np.isin(m.reshape(rh, rw), (METAL, DARK, GLOW)).astype(F), 3) * .9
    a, hh = paint(img, 5502, w, h, det, radii=(34, 17, 8, 4))
    x, y = grid(h, w)
    age(a, hh, 5503, w, h, [sm(.25, .0, x + spec(5504, 1, 20, 1.2, size=w)[:h, :w] * .05) * .55], name="painting_03")


# ------------------------------------------------------------------ house
def house_scene(p):
    hill = p[:, 1] + .02 * (p[:, 0] ** 2 + p[:, 2] ** 2) * .35 - .10 * np.sin(p[:, 0] * .7) * np.cos(p[:, 2] * .6)
    b = box(p, (0, 1.7, 0), (3.0, 1.9, 1.7))
    def gable(q, c, hw, hh, hd):
        z = q - A(*c)
        return np.maximum(np.maximum((np.abs(z[:, 0]) * hh + z[:, 1] * hw - hh * hw) / np.hypot(hh, hw), -z[:, 1]), np.abs(z[:, 2]) - hd)
    r = np.maximum(np.maximum((np.abs(p[:, 2]) * 1.5 + (p[:, 1] - 3.55) * 1.95 - 1.5 * 1.95) / 2.46, 3.55 - p[:, 1]), np.abs(p[:, 0]) - 3.2)
    wing = box(p, (-2.1, 1.7, 1.2), (.95, 1.9, 1.3))
    wr = gable(p, (-2.1, 3.55, 1.2), 1.12, 1.5, 1.45)
    tw = box(p, (2.15, 2.9, 1.1), (.72, 3.2, .72))
    q = np.abs(p - A(2.15, 6.1, 1.1))
    spire = np.maximum((np.maximum(q[:, 0], q[:, 2]) * 2.4 + (p[:, 1] - 6.1) * .9 - 2.16) / 2.56, 6.1 - p[:, 1])
    porch = box(p, (.15, 1.35, 2.15), (.95, .07, .55))
    cx = p.copy(); cx[:, 0] = np.abs(np.abs(p[:, 0] - .15) - .55) 
    cols_ = np.minimum(cap(cx, (.28, 0, 2.6), (.28, 1.3, 2.6), .06), 9)
    ch = np.minimum(box(p, (-.9, 5.3, -.3), (.22, .9, .22)), box(p, (1.0, 5.3, -.4), (.22, .9, .22)))
    path = np.maximum(np.abs(p[:, 0] - .15 - .5 * np.sin(p[:, 2] * .35)) - .35 - p[:, 2] * .03, hill - .012)
    return un((hill, GROUND), (b, STONE), (r, DARK), (wing, STONE), (wr, DARK), (tw, STONE), (spire, DARK), (porch, STONE), (cols_, STONE), (ch, STONE), (path, LINEN))


def house_windows(P, Nn, M):
    """1 where a window pane is, lit flag for a single lit one"""
    fr = (M == STONE) & (Nn[:, 2] > .8)
    x, y = P[:, 0], P[:, 1]
    win = np.zeros(len(P), bool); lit = win.copy()
    for (cx, cy) in [(-1.0 + .0, 1.0), (.15, 2.75), (-.55, 2.75), (.95, 2.75), (-.55, 1.0), (.95, 1.0), (-2.45, 1.0), (-1.75, 1.0), (-2.45, 2.7), (-1.75, 2.7), (2.15, 1.0), (2.15, 2.7), (2.15, 4.2), (2.15, 5.3)]:
        w = (np.abs(x - cx) < .17) & (y - cy < .36 - np.abs(x - cx) * .6) & (y - cy > -.36)
        w &= (np.abs(x - cx) > .018) & (np.abs(y - cy) > .015)
        win |= w
        if (cx, cy) == (2.15, 5.3):
            lit |= w
    door = (np.abs(x - .15) < .26) & (y < 1.05) & (y > 0)
    return fr & win, fr & lit, fr & door


def trees(w, h, seed, specs_):
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)

    def br(x, y, a, L, wd, k):
        if k == 0 or L < 3:
            return
        x2, y2 = x + np.cos(a) * L, y - np.sin(a) * L
        mx, my = (x + x2) / 2 + rng.normal(0, L * .07), (y + y2) / 2 + rng.normal(0, L * .07)
        d.line([(x, y), (mx, my), (x2, y2)], fill=255, width=max(1, int(wd)))
        for _ in range(rng.integers(2, 4)):
            br(x2, y2, a + rng.normal(0, .48), L * rng.uniform(.62, .86), wd * .66, k - 1)
    for (x, y, L, wd) in specs_:
        br(x * w, y * h, np.pi / 2 + rng.normal(0, .08), L * h, wd, 8)
    return np.asarray(im, F) / 255


def render_house(rw, rh, moon=(-4, 6.5, 5), fov=44, eye=(-1.2, 1.25, 12.5), target=(-.1, 2.75, 0)):
    p, n, m, hit, rd, t = march(house_scene, rw, rh, eye, target, fov, steps=80, tmax=60)
    H = np.where(hit)[0]; P, Nn, M = p[H], n[H], m[H]
    alb = np.zeros((len(H), 3), F)
    for k, c in {GROUND: "#4c4a36", STONE: "#8b8474", DARK: "#3c3d42", LINEN: "#8d8269"}.items():
        alb[M == k] = col(c) ** 2.2
    alb *= (1 - .25 * ((M == STONE) & (np.abs(np.sin(P[:, 1] * 16)) < .16)))[:, None]
    win, lit, door = house_windows(P, Nn, M)
    alb[win | door] = col("#0c0e12") ** 2.2
    s, l, _ = shadow(house_scene, P, Nn, moon, k=12, directional=True)
    nl = np.clip((Nn * l).sum(-1), 0, 1) * s
    ao = occl(house_scene, P, Nn)
    return dict(P=P, n=Nn, m=M, H=H, alb=alb, nl=nl, ao=ao, lit=lit, hit=hit.reshape(rh, rw), rd=rd.reshape(rh, rw, 3), t=t)


def painting_06():
    w, h, rw, rh = 1536, 2048, 570, 760
    R = render_house(rw, rh, fov=46, eye=(-2.4, 1.0, 14.5), target=(-.1, 3.4, 0))
    c = R["alb"] * (R["nl"][:, None] * A(.62, .72, .80) * .95 + (R["ao"] * (.13 + .08 * R["n"][:, 1]))[:, None] * A(.50, .56, .62))
    c[R["lit"]] = A(1.0, .62, .22) * .95
    x, y = grid(rh, rw)
    cl = spec(5601, 1, 60, 1.25, ax=1, ay=2.6, size=(rh, rw))
    md = np.sqrt((x - .28) ** 2 * (rw / rh) ** 2 + (y - .15) ** 2)
    sky = mix(col("#2b3236") ** 2.2, col("#6d6a58") ** 2.2, sm(.05, .85, y))
    sky = sky * (1 + .33 * cl)[..., None] + (np.exp(-md / .10) * .30 * (.8 + .3 * cl))[..., None] * A(.85, .85, .70)
    sky = mix(sky, A(.80, .78, .62), sm(.043, .038, md) * sm(1.2, -.2, cl) * .95)
    img = sky.reshape(-1, 3).astype(F)
    img[R["H"]] = c
    fog = np.clip(1 - np.exp(-np.clip(R["t"] - 11, 0, 40) * .035), 0, 1)[R["H"]]
    img[R["H"]] = c + ((col("#555a55") ** 2.2)[None] - c) * fog[:, None] * .8
    img = img.reshape(rh, rw, 3)
    tr = trees(rw, rh, 5602, [(.05, .93, .16, 9), (.95, .95, .20, 11), (.84, .80, .07, 4), (.13, .80, .06, 3)])
    img = mix(img, col("#15130f") ** 2.2, tr * .92)
    img = np.clip(img * 1.15, 0, 1) ** (1 / 2.2)
    det = np.clip(blur(R["hit"].astype(F) * 0 + (np.bincount(R["H"][R["m"] != GROUND], minlength=rw * rh).reshape(rh, rw) > 0), 3) * .8 + tr * .7, 0, 1)
    a, hh = paint(img, 5603, w, h, det, radii=(30, 15, 8, 4, 3))
    X, Y = grid(h, w)
    age(a, hh, 5604, w, h, [sm(.80, 1.08, Y + spec(5605, 1, 30, 1.2, size=h)[:h, :w] * .05) * .6], yellow=.5, name="painting_06")


JOBS = [painting_01, painting_02, painting_03, painting_04, painting_05, painting_06]
