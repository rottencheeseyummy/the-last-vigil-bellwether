"""Alpha decals, 1024 px (straight alpha, colour bled under the transparent part)."""
from texlib import *
D = 1024


def _dec(name, rgb, alpha, normal=None, h=D, w=D):
    os.makedirs(OUT_ENV, exist_ok=True)
    rgb = np.broadcast_to(np.asarray(rgb, F), (h, w, 3))
    p = os.path.join(OUT_ENV, name + ".png")
    save(p, np.concatenate([rgb, np.clip(alpha, 0, 1)[..., None]], -1))
    write_import(p, "alpha")
    if normal is not None:
        q = os.path.join(OUT_ENV, name + "_normal.png")
        save(q, normal_from_height(normal, .5, 1.0, wrap=False))
        write_import(q, "normal")


sp = lambda s, lo, hi, b=1.0, ax=1, ay=1: spec(s, lo, hi, b, ax, ay, size=D)


def _rim(m=.06):
    x, y = grid(D)
    e = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    return sm(.0, m, e)


def decal_water_stain():
    x, y = grid(D)
    s = 7100
    r = np.sqrt(((x - .5) / .40) ** 2 + ((y - .36) / .30) ** 2) + sp(s, 1.5, 16, 1.5) * .13 + sp(s + 1, 10, 120, 1.1) * .022
    runs = sm(.1, 1.5, sp(s + 2, 5, 50, 1.0, 1, 16)) * sm(.42, .15, np.abs(x - .5)) * sm(.30, .42, y) * sm(1.0, .5, y)
    body = sm(1.02, .86, r)
    tide = sum(k * np.exp(-((r - c) / w) ** 2) for c, w, k in ((.93, .020, 1.0), (.76, .015, .55), (.60, .018, .45), (.41, .014, .30)))
    al = np.clip(body * (.20 + .10 * sp(s + 3, 3, 60, 1.2)) + tide * .62 * (.7 + .3 * sp(s + 4, 6, 80, 1)) + runs * .34, 0, .9)
    c = ramp(np.clip(tide * .7 + runs * .4, 0, 1), [(0, "#7a6038"), (1, "#3a2814")])
    _dec("decal_water_stain", c, al * _rim())


def decal_crack():
    s = 7200
    rng = np.random.default_rng(s)
    im = Image.new("L", (D * 2, D * 2), 0)
    d = ImageDraw.Draw(im)

    def grow(x, y, a, L, w, depth):
        while L > 0 and 0 < x < 1 and 0 < y < 1:
            st = rng.uniform(.008, .026)
            a2 = a + rng.normal(0, .38)
            x2, y2 = x + np.cos(a2) * st, y + np.sin(a2) * st
            d.line([(x * D * 2, y * D * 2), (x2 * D * 2, y2 * D * 2)], fill=255, width=max(1, int(w * rng.uniform(.6, 1.3))))
            if depth and rng.random() < .13:
                grow(x2, y2, a + rng.choice([-1, 1]) * rng.uniform(.5, 1.2), L * rng.uniform(.25, .55), w * .55, depth - 1)
            x, y, L = x2, y2, L - st
            w *= .985
    grow(.50, .05, np.pi / 2 + .05, .95, 11, 3)
    grow(.49, .42, 2.6, .5, 7, 2)
    grow(.52, .55, .4, .42, 7, 2)
    m = np.asarray(im.resize((D, D), Image.BOX), F) / 255
    m = np.clip(warp(m, sp(s + 1, 40, 200, .8) * .9, sp(s + 2, 40, 200, .8) * .9, mode="constant"), 0, 1)
    halo = np.clip(blur(m, 9) * 2.2, 0, 1)
    chipf = sm(.55, .75, blur(m, 5) * 2.0 + sp(s + 3, 14, 120, .9) * .16 - .05) * (1 - m)
    c = mix(np.broadcast_to(col("#8d8473"), (D, D, 3)) * 1.0, col("#0d0b09"), np.clip(m * 1.2, 0, 1))
    al = np.clip(m * 1.1 + chipf * .55 + halo * .12, 0, 1)
    _dec("decal_crack", c, al, normal=-(m * 3.0 + chipf * .9))


def decal_dirt():
    s = 7300
    x, y = grid(D)
    r = np.sqrt((x - .5) ** 2 + (y - .5) ** 2) / .5
    b = blotch(s, 2, 40, 1.1) if N == D else (sp(s, 2, 40, 1.1) + .45 * sp(s + 1, 40, 500, .6))
    al = sm(.05, 1.6, b + .9 - r * 1.8) * sm(1.0, .55, r) * (.75 + .1 * sp(s + 2, 150, 500, .1))
    c = ramp(np.clip(.5 + .15 * sp(s + 3, 4, 90, 1), 0, 1), [(0, "#1c1711"), (.6, "#362d21"), (1, "#54483a")])
    _dec("decal_dirt", c, al * .82)


def _cap(X, Y, a, b, ra, rb):
    ax, ay, bx, by = *a, *b
    px, py, dx, dy = X - ax, Y - ay, bx - ax, by - ay
    t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(px - t * dx, py - t * dy) - (ra + (rb - ra) * t)


def _su(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def decal_handprint():
    """long-fingered, dusty, dragged slightly downwards"""
    s = 7400
    x, y = grid(D)
    X, Y = x + sp(s, 3, 20, 1.2) * .004, y + sp(s + 1, 3, 20, 1.2) * .004
    pads = []
    d = _su(_cap(X, Y, (.42, .66), (.44, .80), .075, .060), _cap(X, Y, (.60, .64), (.575, .80), .070, .062), .05)
    d = _su(d, _cap(X, Y, (.40, .585), (.63, .575), .045, .042), .04)
    fingers = [((.385, .55), (.325, .37), (.285, .20)), ((.465, .54), (.445, .33), (.432, .125)), ((.545, .54), (.560, .34), (.572, .145)), ((.620, .56), (.665, .41), (.700, .27))]
    for a, b, c in fingers:
        for p, q, r0, r1 in ((a, b, .031, .027), (b, c, .027, .023)):
            L = np.hypot(q[0] - p[0], q[1] - p[1])
            u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            d = np.minimum(d, _cap(X, Y, (p[0] + u[0] * .018, p[1] + u[1] * .018), (q[0] - u[0] * .030, q[1] - u[1] * .030), r0, r1))
        d = np.minimum(d, _cap(X, Y, c, (c[0], c[1] + .012), .0255, .026))
    d = np.minimum(d, _cap(X, Y, (.365, .70), (.255, .585), .036, .030))
    d = np.minimum(d, _cap(X, Y, (.230, .555), (.215, .530), .029, .027))
    hollow = np.exp(-(((X - .505) / .062) ** 2 + ((Y - .69) / .075) ** 2))
    m = sm(.006, -.016, d)
    press = np.clip(.62 + .28 * sm(-.035, -.004, d) + .22 * sp(s + 2, 6, 120, .9) - hollow * .75, 0, 1)
    ridge = .5 + .5 * np.sin((np.hypot(X - .5, (Y - .5) * .8) * 430 + sp(s + 3, 3, 30, 1.2) * 3))
    drag = np.zeros((D, D), F)
    for k in range(1, 9):
        drag = np.maximum(drag, np.roll(m, k * 9, 0) * (1 - k / 9) * .45)
    drag *= sm(-.4, 1.2, sp(s + 4, 10, 200, .6, 1, 12))
    al = np.maximum(m * press * (.70 + .30 * ridge), drag * .7)
    al *= .85 + .12 * sp(s + 5, 80, 500, .2)
    _dec("decal_handprint", ramp(np.clip(.5 + .1 * sp(s + 6, 5, 80, 1), 0, 1), [(0, "#17130f"), (1, "#3b332a")]), np.clip(al, 0, 1) * _rim(.04))


def decal_footprint_ash():
    """narrow bare foot, toes up; pale ash with a darker damp centre"""
    s = 7500
    x, y = grid(D)
    X, Y = x + sp(s, 3, 24, 1.2) * .004, y + sp(s + 1, 3, 24, 1.2) * .004
    d = _su(_cap(X, Y, (.52, .80), (.52, .84), .085, .080), _cap(X, Y, (.470, .36), (.585, .42), .078, .072), .02)
    d = _su(d, _cap(X, Y, (.585, .46), (.565, .76), .050, .045), .06)
    for (tx, ty, r, L) in ((.415, .205, .040, .030), (.497, .175, .027, .024), (.557, .195, .024, .020), (.608, .232, .022, .016), (.650, .285, .020, .012)):
        d = np.minimum(d, _cap(X, Y, (tx, ty), (tx + .008, ty + L), r, r * .92))
    m = sm(.008, -.014, d + sp(s + 2, 30, 200, .7) * .004)
    arch = np.exp(-(((X - .47) / .06) ** 2 + ((Y - .61) / .11) ** 2))
    grain = sm(-1.1, 1.0, sp(s + 3, 60, 500, .3))
    dust = sm(1.6, 2.6, sp(s + 4, 50, 400, .3)) * sm(.13, .0, d) * .6
    al = np.clip(m * (.50 + .45 * grain) * (1 - .4 * arch) * (.9 + .15 * sp(s + 5, 3, 40, 1)) + dust, 0, 1)
    rim = np.exp(-(d / .012) ** 2)
    c = ramp(np.clip(.45 + .30 * rim + .13 * sp(s + 6, 40, 400, .4), 0, 1), [(0, "#57534c"), (.5, "#8a857b"), (1, "#c2bdb1")])
    _dec("decal_footprint_ash", c, al, normal=al * .8)


def decal_scratch_tally():
    """six groups of vigil strokes: seven scratches each, the last one unfinished"""
    s = 7600
    rng = np.random.default_rng(s)
    im = Image.new("L", (D * 2, D * 2), 0)
    d = ImageDraw.Draw(im)

    def stroke(x0, y0, x1, y1, w):
        n = 14
        xs = np.linspace(x0, x1, n) + np.cumsum(rng.normal(0, .0007, n))
        ys = np.linspace(y0, y1, n)
        for k in range(3):
            o = rng.normal(0, .0016, 2)
            pts = [((a + o[0]) * D * 2, (b + o[1]) * D * 2) for a, b in zip(xs, ys)]
            t0 = rng.integers(0, 3)
            d.line(pts[t0:n - rng.integers(0, 3)], fill=int(rng.uniform(150, 255)), width=max(1, int(w * rng.uniform(.5, 1.2))))
    for g in range(6):
        gx, gy = .09 + (g % 3) * .30, .14 + (g // 3) * .40
        k = 7 if g < 5 else 6
        for i in range(k - 1):
            x = gx + i * .033 + rng.normal(0, .003)
            stroke(x, gy + rng.normal(0, .010), x + rng.normal(0, .010), gy + .235 + rng.normal(0, .016), 9)
        if k == 7:
            stroke(gx - .022, gy + .19 + rng.normal(0, .01), gx + .192, gy + .05 + rng.normal(0, .01), 9)
    m = np.asarray(im.resize((D, D), Image.BOX), F) / 255
    m = np.clip(warp(m, sp(s + 1, 60, 400, .4) * .8, sp(s + 2, 60, 400, .4) * .8, mode="constant"), 0, 1)
    burr = np.clip(blur(m, 2.6) * 1.7, 0, 1) * sm(-.2, 1.2, sp(s + 3, 50, 400, .3)) * (1 - m)
    c = mix(np.broadcast_to(col("#b8ad97"), (D, D, 3)) * 1.0, col("#4a4236"), np.clip(m * m, 0, 1) * .75)
    _dec("decal_scratch_tally", c, np.clip(m * .95 + burr * .5, 0, 1), normal=-m * 1.4 + burr * .3)


def decal_soot():
    s = 7700
    x, y = grid(D)
    # plume of smoke above a sconce: narrow at the bottom, billowing at the top
    wv = sp(s, 1.5, 10, 1.4) * .05
    wd = .055 + .33 * (1 - y) ** .9
    r = np.abs(x - .5 + wv * (1.2 - y)) / wd
    al = np.exp(-(r * 1.35) ** 2.2) * sm(.98, .84, y) * (1 - .75 * sm(.55, .02, y)) * sm(.0, .30, y)
    al *= np.clip(.86 + .15 * sp(s + 1, 2, 30, 1.2, 1, 2) + .07 * sp(s + 2, 40, 500, .5), 0, 1.3)
    al = np.maximum(al, np.exp(-(((x - .5) / .055) ** 2 + ((y - .88) / .07) ** 2)) * .85)
    _dec("decal_soot", col("#0d0b0a"), np.clip(al, 0, .92) * _rim(.05))


def decal_sigil_hidden():
    """The mourner's mark: an open bell without a clapper inside a broken ring, seven tears of ash falling from it. White, tinted by the shader."""
    s = 7800
    x, y = grid(D)
    X, Y = x + sp(s, 2, 14, 1.3) * .0045, y + sp(s + 1, 2, 14, 1.3) * .0045
    a = np.arctan2(Y - .5, X - .5)
    R = np.hypot(X - .5, Y - .5)
    brush = lambda d, w: sm(w, w * .35, np.abs(d) + sp(s + 2, 20, 200, .8) * w * .16)
    gapm = 1 - np.exp(-((np.abs(a - np.pi / 2) / .24) ** 4))
    m = brush(R - .415, .0135) * gapm
    m = np.maximum(m, brush(R - .385, .0050) * gapm)
    prof = np.interp(Y, [.225, .24, .28, .36, .45, .53, .575, .60], [.0, .045, .072, .088, .108, .148, .190, .205])
    inside = (Y > .225) & (Y < .60)
    side = brush((np.abs(X - .5) - prof) * .85, .0115) * inside
    m = np.maximum(m, side)
    lipc = brush(Y - .602 - .012 * np.cos((X - .5) * 14), .0105) * (np.abs(X - .5) < .213)
    m = np.maximum(m, lipc)
    m = np.maximum(m, brush(Y - .535, .0045) * (np.abs(X - .5) < .146))
    m = np.maximum(m, brush(np.hypot(X - .5, Y - .198) - .024, .0085))
    for k in range(7):
        tx = .5 + (k - 3) * .056
        ln = .060 + .050 * np.cos((k - 3) * .5)
        y0 = .660
        t = np.clip((Y - y0) / ln, 0, 1)
        w = .0105 * np.sin(np.pi * np.clip(t, .02, .98)) ** .6 * (.4 + .9 * t)
        m = np.maximum(m, sm(1.0, .5, np.abs(X - tx) / (w + 1e-4)) * (Y > y0) * (Y < y0 + ln) * 1.0)
    dry = sm(-1.5, .3, sp(s + 3, 30, 400, .5, 1.6, 1))
    m = np.clip(m * (.35 + .65 * dry), 0, 1)
    glow = np.clip(blur(m, 7) * .55 + blur(m, 24) * .45, 0, 1) * .30
    _dec("decal_sigil_hidden", (1.0, 1.0, 1.0), np.clip(m + glow, 0, 1) * _rim(.04))


JOBS = [decal_water_stain, decal_crack, decal_dirt, decal_handprint, decal_footprint_ash, decal_scratch_tally, decal_soot, decal_sigil_hidden]
