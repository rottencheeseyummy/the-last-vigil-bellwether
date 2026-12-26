"""UI paper backgrounds, 1400 x 1800, with a transparent deckled outline."""
from texlib import *
W_, H_ = 1400, 1800
S_ = 1800
n = lambda s, lo, hi, b=1.0, ax=1, ay=1: spec(s, lo, hi, b, ax, ay, size=S_)[:H_, :W_]


def _paper(seed, stops, age, rough_edge=5.0, corner=0.0):
    x, y = grid(H_, W_)
    low, mid, fine = n(seed, 1, 9, 1.5), n(seed + 1, 8, 200, .9), n(seed + 2, 250, 900, .2)
    a = ramp(np.clip(.58 + .10 * low + .025 * mid + .022 * fine, 0, 1), stops)
    fib = scratches(seed + 3, 3000, (10, 46), 1, size=S_, curve=1.6, amp=(.1, .5))[:H_, :W_]
    a = mix(a, a * .80, fib * .45)
    ex, ey = np.minimum(x, 1 - x) * W_, np.minimum(y, 1 - y) * H_
    e = np.minimum(ex, ey) + n(seed + 4, 3, 160, 1.0) * rough_edge
    a = mix(a, a * col("#a07a45"), np.exp(-np.maximum(e - 8, 0) / (30 + 60 * age)) * (.30 + .55 * age))
    lgt = 1 + .030 * low
    return a * lgt[..., None], sm(9, 11, e), e, x, y


def _fold(a, pos, axis, seed, k):
    x, y = grid(H_, W_)
    c = (x if axis == 0 else y) - pos + n(seed, 2, 90, 1.1) * .0009
    px = c * (W_ if axis == 0 else H_)
    a = a * (1 - k * .20 * np.exp(-(np.maximum(px, 0) / 16)) * (px > 0) + k * .07 * np.exp(-(np.maximum(-px, 0) / 14)) * (px <= 0))[..., None]
    wear = np.exp(-(px / 1.4) ** 2) * sm(-.6, 1.0, n(seed + 1, 10, 300, .7))
    return mix(a, a * 1.25 + .06, wear * k)


def _out(name, a, al):
    os.makedirs(OUT_ENV, exist_ok=True)
    p = os.path.join(OUT_ENV, name + ".png")
    save(p, np.concatenate([np.clip(a, 0, 1), al[..., None]], -1))
    write_import(p, "ui")


CLEAN = [(0, "#c9bfa6"), (.5, "#dcd4be"), (1, "#e9e3d1")]
AGED = [(0, "#a48c5f"), (.4, "#c3ad7f"), (.7, "#d3c198"), (1, "#e0d2ae")]


def ui_paper_clean():
    a, al, e, x, y = _paper(8100, CLEAN, .12, 1.2)
    a = _fold(_fold(a, 1 / 3, 1, 8110, .55), 2 / 3, 1, 8112, .55)
    _out("ui_paper_clean", a, al)


def ui_paper_aged():
    a, al, e, x, y = _paper(8200, AGED, .85, 6.0)
    a = _fold(_fold(a, .5, 1, 8210, 1.0), .5, 0, 8212, .9)
    wf = np.hypot((x - .84) * W_, (y - .13) * H_) / 330 + n(8214, 1.5, 40, 1.4) * .10
    tide = np.exp(-((wf - 1) / .012) ** 2) + .4 * np.exp(-((wf - .86) / .02) ** 2)
    a = mix(a, col("#74562c"), np.clip(tide * .38 + sm(1.0, .4, wf) * .13, 0, 1))
    fox = sm(2.1, 3.0, n(8215, 12, 110, .7))
    a = mix(a, col("#80521f"), fox * .42)
    _out("ui_paper_aged", a, al)


def ui_paper_register():
    a, al, e, x, y = _paper(8300, [(0, "#b3a27b"), (.5, "#cdbf99"), (1, "#ded3b3")], .55, 2.5)
    X, Y = x * W_, y * H_
    jit = n(8310, 3, 60, 1.1) * .35
    ink = .72 + .22 * n(8311, 8, 200, .8)
    ln = np.zeros((H_, W_), F)
    top, step = 250, 46
    k = np.abs((Y + jit - top + step / 2) % step - step / 2)
    ln = sm(1.3, .4, k) * (Y > top - 10) * (Y < 1700)
    a = mix(a, col("#6d7f8a"), np.clip(ln * ink * .55, 0, 1))
    red = np.zeros((H_, W_), F)
    for c in (150, 158, 640, 860, 1120, 1300):
        red = np.maximum(red, sm(1.4, .5, np.abs(X + jit - c)))
    red *= (Y > 150)
    a = mix(a, col("#9a4a3c"), np.clip(red * ink * .60, 0, 1))
    hd = np.maximum(sm(1.8, .8, np.abs(Y + jit - 150)), sm(1.0, .4, np.abs(Y + jit - 157)))
    hd = np.maximum(hd, sm(1.6, .7, np.abs(Y + jit - 238)))
    a = mix(a, col("#4a3a2c"), np.clip(hd * ink * .7, 0, 1))
    gut = np.exp(-X / 70)                                             # shadow and stitching of the gutter
    a = a * (1 - .55 * gut)[..., None]
    thumb = np.exp(-(((x - .97) / .10) ** 2 + ((y - .93) / .07) ** 2)) * (.8 + .2 * n(8312, 4, 120, 1))
    a = mix(a, a * col("#8f7a55"), np.clip(thumb, 0, 1) * .55)
    _out("ui_paper_register", a, al)


def ui_card_black_border():
    a, al, e, x, y = _paper(8400, [(0, "#bfb59d"), (.5, "#d6cdb6"), (1, "#e6dfca")], .30, .8)
    X, Y = x * W_, y * H_
    d = np.minimum(np.minimum(X, W_ - X), np.minimum(Y, H_ - Y))
    # heavy mourning border with a rounded inner corner, plus a hairline
    def rr(m, r):
        qx, qy = np.abs(X - W_ / 2) - (W_ / 2 - m - r), np.abs(Y - H_ / 2) - (H_ / 2 - m - r)
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    j = n(8410, 6, 300, .9) * .5
    b = sm(-1.2, 1.2, rr(92, 26) + j)
    ink = np.clip(.93 + .05 * n(8411, 100, 700, .2) - .55 * sm(2.0, 3.0, n(8412, 20, 400, .6)), 0, 1)
    a = mix(a, col("#121011"), b * ink)
    hl = sm(2.2, 1.0, np.abs(rr(112, 18) + j))
    a = mix(a, col("#1a1718"), hl * .85)
    # small original device: a bell between two lily sprigs, printed at the head
    im = Image.new("L", (W_ * 2, H_ * 2), 0)
    dr = ImageDraw.Draw(im)
    cx, cy, k = W_ / 2, 262, 330.
    P = lambda px, py: ((cx + px * k) * 2, (cy + py * k) * 2)
    prof = [(0, -.20), (.035, -.195), (.055, -.17), (.064, -.09), (.078, -.02), (.108, .04), (.126, .065), (.126, .085)]
    dr.polygon([P(p, q) for p, q in prof] + [P(-p, q) for p, q in prof[::-1]], fill=255)
    dr.ellipse([*P(-.026, .092), *P(.026, .145)], fill=255)
    dr.ellipse([*P(-.022, -.245), *P(.022, -.20)], outline=255, width=9)
    dr.line([P(-.105, .046), P(.105, .046)], fill=0, width=6)
    for m in (-1, 1):
        for q in (leaf_poly((m * .17, .10), (m * .32, .10), (m * .46, .03), (m * .56, -.07), .007), leaf_poly((m * .30, .085), (m * .33, .0), (m * .37, -.05), (m * .44, -.08), .020),
                  leaf_poly((m * .24, .10), (m * .33, .15), (m * .40, .15), (m * .47, .10), .020), leaf_poly((m * .55, -.06), (m * .57, -.12), (m * .60, -.15), (m * .66, -.17), .022),
                  leaf_poly((m * .55, -.06), (m * .60, -.08), (m * .65, -.08), (m * .70, -.05), .019), leaf_poly((m * .55, -.06), (m * .54, -.12), (m * .53, -.17), (m * .55, -.22), .019)):
            dr.polygon([P(p, r) for p, r in q], fill=255)
    dev = np.asarray(im.resize((W_, H_), Image.BOX), F) / 255
    a = mix(a, col("#1b1819"), dev * ink * .92)
    a = _fold(a, .5, 1, 8415, .35)
    _out("ui_card_black_border", a, al)


JOBS = [ui_paper_clean, ui_paper_aged, ui_paper_register, ui_card_black_border]
