"""glass_stained (lancet), photo_old, screen_crt, candle_flame_ramp."""
from texlib import *
from PIL import ImageFont


def _wr(name, a, kind="albedo", quant=None):
    os.makedirs(OUT_ENV, exist_ok=True)
    p = os.path.join(OUT_ENV, name + ".png")
    save(p, a)
    write_import(p, kind)


def glass_stained():
    """1024 x 2048. RGB = transmitted colour, A = 1 glass / 0 lead. Laid out for the hall tracery: two lights (centres x .25/.75, springing
    y .43) and an oculus (.5, .19)."""
    W, H = 1024, 2048
    s = 6100
    rng = np.random.default_rng(s)
    x, y = grid(H, W)
    X, Y = x * 1.0, y * 2.0                                     # square units, 1 = width
    ids = Image.new("I", (W, H), 0)
    d = ImageDraw.Draw(ids)
    pal, paint_lines = {}, Image.new("L", (W, H), 0)
    dp = ImageDraw.Draw(paint_lines)
    cnt = [10]

    def reg(pts, c):
        cnt[0] += 1
        d.polygon([(p[0] * W, p[1] * W) for p in pts], fill=cnt[0])
        pal[cnt[0]] = c
        return cnt[0]

    def line(pts, w=3, v=200):
        dp.line([(p[0] * W, p[1] * W) for p in pts], fill=v, width=w, joint="curve")
    Lf = lambda *a, **k: leaf_poly(*a, **k)
    # --- ground: lozenge quarries, two alternating grisaille tones
    u, v = (X * 1.5 + Y) * 6.0, (X * 1.5 - Y) * 6.0
    qi = (np.floor(u).astype(int) * 57 + np.floor(v).astype(int) * 131) % 9973
    base = 100000 + qi
    # --- borders of every light: strips of ruby and blue
    lights = [(0.025, 0.475), (0.525, 0.975)]
    spring, bot = 0.86, 1.965
    RUBY, BLUE, PALE, GREEN, GOLD, WHITE, VIOL = "#7e1417", "#1d3f86", "#b9c0a2", "#2f5d33", "#c98d22", "#dcdcc4", "#4a2c66"
    region = base.copy()
    colours = {}
    im_id = np.zeros((H, W), int)
    for (a, b) in lights:
        inside = (X > a) & (X < b)
        for k, (l0, l1) in enumerate(((a, a + .052), (b - .052, b))):
            m = (X > l0) & (X < l1) & (Y > spring - .02)
            seg = np.floor(Y / .098).astype(int)
            region = np.where(m, 200000 + k * 500 + seg + int(a * 1000) * 5, region)
            for q in range(0, 24):
                colours[200000 + k * 500 + q + int(a * 1000) * 5] = [RUBY, BLUE, RUBY, GOLD][q % 4]
    bstrip = (Y > bot)
    region = np.where(bstrip, 300000 + np.floor(X / .083).astype(int), region)
    for q in range(14):
        colours[300000 + q] = [BLUE, RUBY][q % 2]
    # --- left light: the bell
    c = .25
    def mir(pts, cx):
        return [(2 * cx - p[0], p[1]) for p in pts]
    halo = [(c + .165 * np.cos(t), 1.13 + .165 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 48)]
    for k in range(10):
        t0, t1 = k * np.pi / 5, (k + 1) * np.pi / 5
        reg([(c, 1.13)] + [(c + .168 * np.cos(t), 1.13 + .168 * np.sin(t)) for t in np.linspace(t0, t1, 8)], BLUE if k % 2 else "#28559c")
    prof = [(.0, .985), (.030, .990), (.050, 1.010), (.058, 1.06), (.066, 1.11), (.084, 1.155), (.108, 1.19), (.112, 1.21)]
    full = [(c + a, b) for a, b in prof] + [(c - a, b) for a, b in prof[::-1]]
    reg(full, GOLD)
    reg([(c + .066, 1.11), (c + .084, 1.155), (c - .084, 1.155), (c - .066, 1.11)], "#a8701a")
    reg([(c + .108, 1.19), (c + .112, 1.212), (c - .112, 1.212), (c - .108, 1.19)], "#dba53a")
    reg([(c + .022 * np.cos(t), 1.236 + .026 * np.sin(t)) for t in np.linspace(0, 7, 20)], "#8a5a18")
    reg([(c + .026 * np.cos(t), .966 + .026 * np.sin(t)) for t in np.linspace(0, 7, 20)], RUBY)
    for k in range(4):
        line([(c - .03 + k * .02, 1.01), (c - .045 + k * .03, 1.14)], 3, 110)
    # scroll ribbon and lilies under the bell
    def lily(cx, cy, sc, lean=0.0):
        P = lambda px, py: (cx + (px + lean * -py) * sc, cy + py * sc)
        stem = Lf(P(.0, .62), P(.03, .40), P(-.02, .2), P(0, .05), .010 * sc)
        reg(stem, GREEN)
        for m in (-1, 1):
            reg(Lf(P(0, .55), P(m * .10, .50), P(m * .16, .36), P(m * .15, .20), .030 * sc, taper=(.8, 1.2)), GREEN if m > 0 else "#3c6e3a")
            reg(Lf(P(0, .06), P(m * .05, -.02), P(m * .10, -.08), P(m * .20, -.05), .036 * sc, taper=(.7, 1.2)), WHITE)
            reg(Lf(P(0, .06), P(m * .03, -.04), P(m * .05, -.13), P(m * .13, -.19), .036 * sc, taper=(.7, 1.2)), "#cfd2bd")
        reg(Lf(P(0, .06), P(.0, -.03), P(.0, -.12), P(0, -.23), .042 * sc, taper=(.7, 1.2)), "#e6e4cf")
        for m in (-1, 0, 1):
            line([P(0, .03), P(m * .045, -.07)], 3, 190)
            line([P(m * .02, .02), P(m * .115, -.055 - .1 * (m == 0))], 2, 120)
        reg([(P(0, 0)[0] + .016 * sc * np.cos(t), P(0, .055)[1] + .02 * sc * np.sin(t)) for t in np.linspace(0, 7, 14)], GOLD)
    lily(.25, 1.50, .62)
    lily(.155, 1.60, .50, .10)
    lily(.345, 1.60, .50, -.10)
    # --- right light: tall lily with the bell at its foot, violet medallion
    c = .75
    for k in range(12):
        t0, t1 = k * np.pi / 6, (k + 1) * np.pi / 6
        reg([(c + .075 * np.cos(t), 1.12 + .075 * np.sin(t)) for t in np.linspace(t0, t1, 6)] + [(c + .168 * np.cos(t), 1.12 + .168 * np.sin(t)) for t in np.linspace(t1, t0, 6)], VIOL if k % 2 else "#5c3b7c")
    lily(.75, 1.10, .86)
    lily(.655, 1.33, .55, .08)
    lily(.845, 1.33, .55, -.08)
    prof2 = [(a * .78, 1.80 + (b - 1.21) * .78) for a, b in prof]
    reg([(c + a, b) for a, b in prof2] + [(c - a, b) for a, b in prof2[::-1]], "#b57d1f")
    reg([(c + .080, 1.784), (c + .088, 1.802), (c - .088, 1.802), (c - .080, 1.784)], "#dba53a")
    reg([(c + .018 * np.cos(t), 1.82 + .02 * np.sin(t)) for t in np.linspace(0, 7, 18)], "#8a5a18")
    # --- oculus: seven strokes around a blank disc
    oc = (.5, .38)
    for k in range(14):
        t0, t1 = k * np.pi / 7 - np.pi / 2, (k + 1) * np.pi / 7 - np.pi / 2
        reg([(oc[0] + .10 * np.cos(t), oc[1] + .10 * np.sin(t)) for t in np.linspace(t0, t1, 6)] + [(oc[0] + .215 * np.cos(t), oc[1] + .215 * np.sin(t)) for t in np.linspace(t1, t0, 6)], RUBY if k % 2 else BLUE)
    reg([(oc[0] + .10 * np.cos(t), oc[1] + .10 * np.sin(t)) for t in np.linspace(0, 7, 40)], GOLD)
    reg([(oc[0] + .074 * np.cos(t), oc[1] + .074 * np.sin(t)) for t in np.linspace(0, 7, 40)], "#d9d6bc")
    drawn = np.asarray(ids)
    region = np.where(drawn > 0, drawn, region)
    # colour lookup
    uq, inv = np.unique(region, return_inverse=True)
    lut = np.zeros((len(uq), 3), F)
    for i, q in enumerate(uq):
        c_ = pal.get(int(q)) or colours.get(int(q))
        if c_ is None:
            c_ = PALE if q >= 100000 and rng.random() > .18 else rng.choice(["#a3b09a", "#b9b488", "#9fb0ac", "#7d94a3"])
        lut[i] = np.clip(col(c_) * rng.uniform(.80, 1.12) + rng.normal(0, .012, 3), 0, 1)
    a = lut[inv.reshape(H, W)]
    # leads
    e = np.zeros((H, W), bool)
    e[:, 1:] |= region[:, 1:] != region[:, :-1]
    e[1:, :] |= region[1:, :] != region[:-1, :]
    from scipy.ndimage import distance_transform_edt
    dist = distance_transform_edt(~e).astype(F) + spec(s + 1, 4, 60, 1, size=(H, W)) * .35
    lead = sm(5.4, 4.0, dist)
    # glass body: streaks, seeds, brush-painted shading, age
    st = spec(s + 2, 3, 80, 1.0, ax=1, ay=3.0, size=(H, W))
    seeds = sm(.990, .998, U(spec(s + 3, 60, 260, .4, size=(H, W))))
    a = a * (1 + .10 * st)[..., None] * (1 - .35 * seeds)[..., None]
    edge = np.exp(-np.maximum(dist - 4, 0) / 9)
    a = a * (1 - .42 * edge)[..., None]
    ln = blur(np.asarray(paint_lines, F) / 255, 1.0)
    a = a * (1 - .8 * ln)[..., None]
    grime = sm(-.2, 2.2, spec(s + 4, 1, 60, 1.2, size=(H, W)) + spec(s + 5, 2, 200, .9, ax=1, ay=5, size=(H, W)) * .5)
    a = a * (1 - .45 * grime)[..., None]
    crk, _, _ = ridge_cracks(s + 6, 14, 1.3, .06, size=2048)
    crk = crk[:H, :W] * (spec(s + 7, 1, 5, 1, size=(H, W)) > .8)
    a = mix(a, a * .35, crk * .8)
    leadc = mul(np.broadcast_to(col("#24241f"), a.shape), 1 + .15 * spec(s + 8, 20, 400, .7, size=(H, W)))
    a = mix(a, leadc, lead)
    _wr("glass_stained", np.concatenate([a, (1 - lead)[..., None]], -1), "alpha")
    wob = spec(s + 9, 3, 40, 1.2, size=(H, W)) * .35 + spec(s + 10, 40, 300, .7, size=(H, W)) * .03
    tilt = np.random.default_rng(s + 11).normal(0, .010, (len(uq), 2)).astype(F)[inv.reshape(H, W)]
    h_ = wob + tilt[..., 0] * np.mgrid[0:H, 0:W][1] + tilt[..., 1] * np.mgrid[0:H, 0:W][0]
    h_ = np.where(lead > .5, 0, blur(h_.astype(F), .8) * .02 + wob * .6) + np.sqrt(np.clip(1 - (dist / 5.5) ** 2, 0, 1)) * 2.4
    _wr("glass_stained_normal", normal_from_height(blur(h_, .7), 1.7, 1.0, wrap=False), "normal")
    ro = mix(.10 + .28 * grime + .1 * seeds, .55 + 0 * grime, lead)
    _wr("glass_stained_orm", np.stack([1 - .3 * edge * (1 - lead), ro, lead * .6], -1), "orm")


def photo_old():
    """4:3. The chamber in the autumn of 1918: six coffins, six candles, one woman in black standing at the end."""
    from sdf import march, shadow, occl, box, cap, ell, un, su, A, L_, rot
    w, h, rw, rh = 1600, 1200, 640, 480

    def scene(p):
        fl = p[:, 1]
        wall = np.minimum(p[:, 2] + 6.2, 3.4 - np.abs(p[:, 0]))
        arch = np.maximum(-(np.minimum(np.maximum(np.abs(p[:, 0]) - 1.0, p[:, 1] - 2.0), L_((p - A(0, 2.0, 0))[:, :2]) - 1.0)), p[:, 2] + 6.2 - .25)
        wall = np.minimum(np.maximum(wall, -np.maximum(-(-arch), 0) - 1e3), 9) if False else wall
        q = p.copy()
        q[:, 0] = np.abs(p[:, 0]) - 1.55
        k = np.clip(np.round((p[:, 2] + 2.6) / 1.9), -1, 1)
        q[:, 2] = p[:, 2] + 2.6 - k * 1.9
        q = rot(q, .22, "y")
        # hexagonal coffin on trestles
        tp = np.interp(q[:, 0], [-1.0, -.45, 1.0], [.20, .33, .17]).astype(F)
        cof = np.maximum(np.maximum((np.abs(q[:, 2]) - tp) * .92, np.abs(q[:, 1] - .78) - .20), np.abs(q[:, 0]) - 1.0)
        lid = np.maximum(np.maximum((np.abs(q[:, 2]) - tp - .03) * .92, np.abs(q[:, 1] - .99) - .022), np.abs(q[:, 0]) - 1.03)
        s = q.copy(); s[:, 0] = np.abs(q[:, 0]) - .62; s[:, 2] = np.abs(q[:, 2])
        tr = np.minimum(cap(s, (0, .56, 0), (0, 0, .30), .025), box(s, (0, .56, 0), (.03, .025, .28)))
        c = p.copy(); c[:, 0] = np.abs(p[:, 0]) - .62; c[:, 2] = q[:, 2] * 0 + p[:, 2] + 2.6 - k * 1.9
        cs = np.minimum(cap(c, (0, 0, 0), (0, 1.18, 0), .016), np.minimum(box(c, (0, .01, 0), (.10, .012, .10)), cap(c, (0, 1.2, 0), (0, 1.42, 0), .017)))
        fm = ell(c, (0, 1.475, 0), (.012, .036, .012))
        # the woman: long black dress, veil to the waist, hands folded
        m = p - A(0, 0, -4.75)
        r = np.sqrt(m[:, 0] ** 2 + (m[:, 2] * 1.25) ** 2)
        an = np.arctan2(m[:, 0], m[:, 2])
        prof = np.interp(m[:, 1], [0, .25, .8, 1.12, 1.35, 1.55, 1.64], [.42, .37, .25, .165, .215, .17, .06]).astype(F)
        dr = np.maximum((r - prof - .012 * np.sin(an * 11) * np.clip(1.1 - m[:, 1], 0, 1)) * .7, np.abs(m[:, 1] - .82) - .82)
        vl = ell(m, (0, 1.62, -.01), (.155, .24, .165))
        vl = su(vl, np.maximum(ell(m, (0, 1.30, 0), (.27, .52, .20)), 1.0 - m[:, 1]), .10) + .006 * np.sin(an * 17)
        hand = ell(m, (0, 1.02, .20), (.055, .045, .04))
        return un((fl, 0), (wall, 1), (cof, 2), (lid, 3), (tr, 2), (cs, 4), (fm, 5), (np.minimum(dr, vl), 6), (hand, 7))
    p, n, m, hit, rd, t = march(scene, rw, rh, (.12, 1.72, 2.6), (0, 1.12, -4.4), 50, steps=80, tmax=12)
    H = np.where(hit)[0]; P, Nn, M = p[H], n[H], m[H]
    alb = np.array([.30, .24, .13, .20, .40, 1.0, .018, .5], F)[M]
    jx = np.abs((P[:, 1] / .42) % 1 - .5) > .485
    jy = np.abs(((P[:, 0] + P[:, 2]) / .9 + .5 * (np.floor(P[:, 1] / .42) % 2)) % 1 - .5) > .492
    alb = np.where((M == 1) & (jx | jy), alb * .55, alb)
    fj = (np.abs((P[:, 0] / .7) % 1 - .5) > .485) | (np.abs((P[:, 2] / .7) % 1 - .5) > .485)
    alb = np.where((M == 0) & fj, alb * .5, alb)
    L = np.zeros(len(H), F)
    s, l, dist = shadow(scene, P, Nn, (1.4, 3.6, 3.0), k=6)
    L += np.clip((Nn * l).sum(-1), 0, 1) * s * 9 / (1 + dist ** 2 * .38)
    for sx in (-1, 1):
        for k in (-1, 0, 1):
            lp = A(sx * .62, 1.50, -2.6 + 1.9 * k)
            v = lp - P; r = L_(v)
            L += np.clip((Nn * v).sum(-1) / r, 0, 1) * .30 / (.12 + r ** 2)
    L += occl(scene, P, Nn) * .16
    g = np.zeros(rw * rh, F)
    g[H] = np.where(M == 5, 1.6, alb * L)
    g = g.reshape(rh, rw)
    fl = blur((np.where(m.reshape(rh, rw) == 5, 1.0, 0)).astype(F), 7) * 5 + blur((np.where(m.reshape(rh, rw) == 5, 1.0, 0)).astype(F), 28) * 9
    g = g + fl * .55
    g = np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC), F)
    g = blur(g, 1.3)
    x, y = grid(h, w)
    g = np.clip(g * 1.15, 0, 2) ** (1 / 2.2)
    g = np.clip(sm(-.05, 1.15, g), 0, 1)
    sd = 6200
    S = w
    n1 = lambda sdx, lo, hi, b: spec(sd + sdx, lo, hi, b, size=S)[:h, :w]
    rad = np.sqrt(((x - .5) / .62) ** 2 + ((y - .5) / .62) ** 2)
    g = g * (1 - .55 * sm(.55, 1.15, rad)) + .035 * n1(1, 150, 700, .1)
    fade = sm(-.4, 2.0, n1(2, 1, 8, 1.4))
    g = mix(g, .52 + g * .30, fade * .45)
    a = ramp(np.clip(g, 0, 1), [(0, "#1e140d"), (.25, "#4b3724"), (.55, "#8f7450"), (.8, "#c4aa7c"), (1, "#e2cfa4")])
    sil = sm(.55, 1.05, rad + n1(3, 2, 60, 1.1) * .10) * sm(.42, .05, g)                       # silver mirroring in the shadows
    a = mix(a, col("#7f8791"), sil * .55)
    fox = sm(2.2, 3.0, n1(4, 10, 90, .8))
    a = mix(a, col("#7a4b22"), fox * .55)
    scr = scratches(sd + 5, 90, (40, 700), 1, size=S, amp=(.1, .8))[:h, :w]
    a = mix(a, col("#e6d6b2"), scr * .5)
    crease = np.exp(-((x - .685 + (y - .5) * .23 + n1(6, 2, 60, 1.1) * .0025) * w / 2.2) ** 2)
    a = mix(a, col("#e0d0ab"), crease * .75 * sm(-1.2, .3, n1(7, 8, 120, .8)))
    dust = sm(.9975, .9995, U(n1(8, 60, 300, .4)))
    a = mix(a, col("#e9dcbd"), dust)
    # card border
    ed = np.minimum(np.minimum(x * w, (1 - x) * w), np.minimum(y * h, (1 - y) * h)) + n1(9, 6, 120, 1.0) * 1.6
    paper = ramp(np.clip(.5 + .14 * n1(10, 1, 60, 1.2), 0, 1), [(0, "#9b8560"), (.5, "#bda780"), (1, "#d3c199")])
    a = mix(paper, a, sm(44, 47, ed))
    a = mul(a, 1 - .55 * np.exp(-np.maximum(ed, 0) / 7))
    _wr("photo_old", a)
    hh = crease * .35 + n1(11, 1, 5, 1.4) * .5 - scr * .03 + sm(44, 47, ed) * .12
    _wr("photo_old_normal", normal_from_height(hh, .1, .35, wrap=False), "normal")
    _wr("photo_old_orm", np.stack([np.ones_like(g), np.clip(.34 + .3 * (1 - sm(44, 47, ed)) + .2 * crease + .2 * fade - .08 * sil, 0, 1), sil * .25], -1), "orm")


SCREEN = r"""
 BELLWETHER MEMORIAL HOUSE                PLANT & GROUNDS  REL 2.31
 ==================================================================
  NIGHT WATCH LOG             STATION 01            11/14/94  23:52

  SYS   ZONE                 STATUS        LAST SERVICE     BY
  ---   ------------------   -----------   ------------     ---
  01    ENTRANCE HALL        NORMAL        10/02/94         E.C.
  02    MEMORIAL HALL        NORMAL        10/02/94         E.C.
  03    ARCHIVE              NORMAL        08/19/93         E.C.
  04    EAST CORRIDOR        LAMP FAULT    03/11/92         E.C.
  05    MOURNING ROOM        NORMAL        06/30/87         W.P.
  06    CRYPT LEVEL          HUMIDITY 91%  06/30/87         W.P.
  07    ------------------   OPEN          --/--/18         O.

  BOILER    61 PSI     SUMP PUMP    RUNNING     BELL CIRCUIT   OFF

 ------------------------------------------------------------------
  CONTRACT NIGHT 1 OF 7          CARETAKER: NOT SIGNED IN

  F1 HELP   F2 LAMPS   F3 PUMPS   F5 REGISTER   F7 ROUNDS   F10 EXIT

  WATCH> _
"""


def screen_crt():
    """Emission colour of a green monochrome terminal, 4:3, plus a separate mask is not needed (use as emission and albedo)."""
    f = ImageFont.load_default_imagefont()
    lines = SCREEN.strip("\n").split("\n")
    cw, ch = 6, 11
    im = Image.new("L", (cw * 70, (ch + 2) * 24), 0)
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        for j, c in enumerate(l):
            if c != " ":
                d.text((j * cw + 4, i * (ch + 2) + 6), c, fill=255, font=f)
    # reverse-video title bar and fault field
    a0 = np.asarray(im, F) / 255
    a0[4:18, 2:-2] = 1 - a0[4:18, 2:-2]
    r = [i for i, l in enumerate(lines) if "LAMP FAULT" in l][0]
    y0 = r * (ch + 2) + 5
    x0 = lines[r].index("LAMP") * cw + 3
    a0[y0:y0 + 13, x0:x0 + 62] = 1 - a0[y0:y0 + 13, x0:x0 + 62]
    W, H = 1280, 960
    t = np.asarray(Image.fromarray((a0 * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS).filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(.7)), F) / 255
    x, y = grid(H, W)
    # barrel shape
    X, Y = (x - .5) * 2, (y - .5) * 2
    r2 = X * X + Y * Y
    k = 1 + .035 * r2
    t = warp(t, (X * k * 1.06 - X) * W / 2, (Y * k * 1.07 - Y) * H / 2, mode="constant")
    t = np.clip(t, 0, 1)
    glow = blur(t, 5) * .35 + blur(t, 24) * .30
    scan = .80 + .20 * np.cos(np.mgrid[0:H, 0:W][0] * 2 * np.pi / 3)
    v = np.clip(t * 1.0 * scan + glow, 0, 1.3)
    burn = blur(np.roll(t, 9, 0), 1.5) * .05                                       # phosphor burn-in of an older screen
    base = .030 + .02 * np.exp(-r2 * 1.3)
    a = v[..., None] * np.array([.42, 1.0, .55], F) + (burn + base)[..., None] * np.array([.35, .85, .6], F)
    a = a * (1 - .45 * sm(.8, 1.9, r2))[..., None]
    dust = sm(-.2, 2.2, spec(6301, 2, 200, 1.0, size=W)[:H, :W])
    a = a + dust[..., None] * .012
    _wr("screen_crt", a)
    sm_ = spec(6302, 1, 40, 1.2, size=W)[:H, :W]
    _wr("screen_crt_orm", np.stack([np.ones((H, W), F), np.clip(.10 + .22 * sm(-.3, 2, sm_) + .1 * dust, 0, 1), np.zeros((H, W), F)], -1), "orm")


def candle_flame_ramp():
    """x = temperature (0 cool edge .. 1 hot core), y = height in the flame (0 tip .. 1 wick). RGB colour, A opacity."""
    H, W = 128, 256
    x, y = grid(H, W)
    body = ramp(x, [(0, "#3a0f02"), (.18, "#8f2f06"), (.40, "#e07a16"), (.62, "#ffb541"), (.82, "#ffe08a"), (1, "#fff6d6")])
    low = ramp(x, [(0, "#06103a"), (.3, "#17348c"), (.6, "#5a4a5a"), (.85, "#a8672a"), (1, "#ffc869")])
    a = mix(body, low, sm(.74, .97, y) * .85)
    al = sm(.0, .42, x) * (1 - .35 * sm(.78, 1.0, y))
    _wr("candle_flame_ramp", np.concatenate([a, al[..., None]], -1), "ui")


JOBS = [glass_stained, photo_old, screen_crt, candle_flame_ramp]
