"""Room beds, threat layers, exteriors and distant one-shots."""
import numpy as np

import voicebox as V
from dsp import *
from phys import *
from registry import snd

A = "ambience/"


def st(n, rng, pts, corr=0.35):
    """Stereo periodic noise with some shared content."""
    c = shaped_noise(n, rng, pts)
    return np.stack([np.sqrt(corr) * c + np.sqrt(1 - corr) * shaped_noise(n, rng, pts) for _ in range(2)])


def tone(n, rng, modes, q=18, rough=0.5):
    """Room modes breathing under air noise (each mode a narrow periodic noise band)."""
    out = np.zeros((2, n))
    f = np.fft.rfftfreq(n, 1 / SR)
    for m, lv in modes:
        for c in range(2):
            w = m / q
            s = (rng.normal(size=f.size) + 1j * rng.normal(size=f.size)) * np.exp(-0.5 * ((f - m * (1 + 0.002 * c)) / w) ** 2)
            out[c] += rms1(np.fft.irfft(s, n)) * db(lv)
    return out * (1 - rough + rough * lfo(n, rng, 0.15))


def gapwind(n, rng, f=(420, 900), bw=60, rate=0.35, gust=2.0, circ=True):
    """Air through a crack: resonance and level both follow the gust."""
    g = lfo(n, rng, rate, 0, 1)
    fc = f[0] * (f[1] / f[0]) ** g
    x = tvbp(rng.normal(size=n), fc, bw * (0.7 + g), circ=circ)
    x = x + 0.35 * tvbp(rng.normal(size=n), fc * 2.03, bw * 2, circ=circ)
    return rms1(x * g ** gust)


def rain(n, rng, hiss=1.0, near=1.0, seedpan=0):
    """One channel of rain: far hiss, near drops, splashes."""
    m = lfo(n, rng, 0.25, 0.82, 1.0)
    h = shaped_noise(n, rng, [(100, -34), (400, -18), (1200, -7), (3500, 0), (7000, -1), (12000, -7), (18000, -16)]) * m
    d = rms1(wrapgen(lambda k: grit(rng, k, 900, (1800, 9000), 0.0035, 1.0), n))
    p = rms1(wrapgen(lambda k: bubbles(rng, k, 45, (700, 4200), 0.018), n))
    return hiss * h + near * (0.42 * d + 0.22 * p)


def wrapgen(fn, n, tail=0.3):
    """Turn a causal generator into a periodic one: fold its tail onto the start."""
    k = N(tail)
    x = fn(n + k)
    y = x[:n].copy()
    ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k)
    y[:k] = y[:k] * np.sqrt(ramp) + x[n:] * np.sqrt(1 - ramp)
    return y


EVENT_LIFT = 15.0  # dB: event peaks are quoted against RMS-normalised beds

BED = curve([(25, -13), (60, -8), (120, -3), (300, 0), (1000, 3), (4000, 5), (9000, 6), (16000, 2)])


def air_eq(y):
    """Take the sub weight out of a room bed so it survives small speakers."""
    return eq(y, BED, True)


def events(mix, rng, count, make, g=(-6, 0), pan=0.9, bus="ev", jitter=0.8):
    """Scatter events evenly but irregularly round the loop."""
    g = (g[0] + EVENT_LIFT, g[1] + EVENT_LIFT)
    for i in range(count):
        t = (i + 0.5 + rng.uniform(-0.5, 0.5) * jitter) * mix.dur / count
        mix.add(make(), t, rng.uniform(*g), rng.uniform(-pan, pan), bus)


@snd(A + "amb_entrance", "Shaped air, rain filtered through doors, door-gap wind resonance, loose glass", loop=True, ch=2, level=-28, q=6)
def amb_entrance(rng):
    m = Mix(72)
    n = m.n
    m.add(st(n, rng, [(30, -4), (80, 0), (200, -10), (600, -24), (2000, -40), (9000, -58)], 0.5), g=-16)
    m.add(tone(n, rng, [(48, 0), (73, -4), (96, -7), (142, -12)]), g=-22)
    r = np.stack([rain(n, rng, 1, .5) for _ in range(2)])
    m.add(eq(r, [(100, -6), (300, -3), (700, -12), (1500, -26), (4000, -40), (12000, -60)], True), g=-6)
    m.add(gapwind(n, rng, (380, 760), 55, 0.3), g=-31, pan=-0.5, bus="ev")
    m.add(gapwind(n, rng, (610, 1150), 80, 0.22, 3), g=-37, pan=0.6, bus="ev")
    def rattle():  # leaded light trembling in its cames
        L = N(rng.uniform(.4, 1.0))
        x = stickslip(L, rng.uniform(14, 24), hump(L, .4), rng, 0.25)
        f = np.array([1130, 1870, 2690, 3900]) * rng.uniform(.95, 1.05, 4)
        return unit(conv(x, modal(f, [1, .8, .5, .4], [.04, .03, .03, .02], .1, rng)))
    events(m, rng, 5, rattle, (-44, -38))
    return air_eq(m.out({"ev": ("hall", -5, -6)}))


@snd(A + "amb_hall", "Large-room mode noise, slow air, far crystal lustres, timber settling", loop=True, ch=2, level=-29, q=6)
def amb_hall(rng):
    m = Mix(90)
    n = m.n
    m.add(st(n, rng, [(25, -2), (55, 0), (120, -7), (350, -20), (1200, -35), (5000, -52), (14000, -62)], 0.3) * lfo(n, rng, .12, .7, 1), g=-14)
    m.add(tone(n, rng, [(34, 0), (51.5, -2), (68, -6), (103, -9), (137, -14), (206, -20)], 24), g=-17)
    m.add(gapwind(n, rng, (190, 330), 40, 0.15), g=-30, pan=0.3, bus="ev")
    m.add(eq(np.stack([rain(n, rng, 1, .2) for _ in range(2)]), [(150, -10), (500, -14), (1500, -30), (5000, -48)], True), g=-12, bus="ev")
    def lustre():
        f = rng.uniform(2300, 5200)
        x = np.zeros(N(1.4))
        for _ in range(rng.integers(2, 5)):
            s = modal(f * rng.uniform(.85, 1.2) * np.array([1, 2.32, 4.25]), [1, .5, .2], [.7, .35, .15], 1.0, rng)
            i = N(rng.uniform(0, .35))
            x[i:i + s.size] += s * rng.uniform(.3, 1)
        return unit(x)
    events(m, rng, 4, lustre, (-52, -46))
    events(m, rng, 5, lambda: unit(wood_hit(rng, rng.uniform(70, 130), ms=3, noise=.05)), (-42, -35))
    return air_eq(m.out({"ev": ("cathedral", -4, -14)}))


@snd(A + "amb_office", "Small-room tone, rain on a window pane, steam radiator ticks and hiss", loop=True, ch=2, level=-29, q=6)
def amb_office(rng):
    m = Mix(68)
    n = m.n
    m.add(st(n, rng, [(40, -6), (110, 0), (240, -8), (800, -24), (3000, -40), (10000, -56)], .6), g=-18)
    m.add(tone(n, rng, [(57, 0), (86, -5), (120, -8)], 30), g=-26)
    r = rain(n, rng, .7, 1.0)
    pane = eq(r, [(120, -18), (400, -8), (900, -5), (2200, -9), (5000, -22), (12000, -44)], True)
    m.add(pane, g=-14, pan=-.55, bus="ev")
    drops = conv(wrapgen(lambda k: (rng.random(k) < 7 / SR) * rng.lognormal(-.4, .7, k), n),
                 modal([540, 910, 1480, 2210, 3300], [1, .9, .7, .5, .3], [.03, .025, .02, .015, .01], .1, rng), True)
    m.add(unit(drops), g=-22, pan=-.5, bus="ev")
    m.add(shaped_noise(n, rng, [(500, -40), (2000, -12), (5000, 0), (9000, -5), (16000, -20)]) * lfo(n, rng, .2, .1, 1) ** 2, g=-42, pan=.6)
    events(m, rng, 14, lambda: unit(metal_hit(rng, rng.uniform(900, 1700), 8, 5, (.12, .03), .5, .3, .05)), (-46, -36), .6)
    return air_eq(m.out({"ev": ("office", -8, 0)}))


@snd(A + "amb_archive", "Duct rumble, 60 Hz mains harmonics, paper and shelf settling", loop=True, ch=2, level=-29, q=6)
def amb_archive(rng):
    m = Mix(76)
    n = m.n
    m.add(st(n, rng, [(30, -3), (62, 0), (130, -6), (300, -13), (700, -22), (1800, -30), (5000, -44), (12000, -56)], .5) * lfo(n, rng, .3, .85, 1), g=-15)
    m.add(tone(n, rng, [(41, 0), (59, -1), (88, -5), (117, -7), (176, -12)], 40, .3), g=-20)
    t = T(n)
    hum = sum(a * np.sin(2 * np.pi * 60 * h * t + p) for h, a, p in ((1, .5, 0), (2, 1, 1), (4, .35, 2), (6, .2, .4), (10, .06, 1), (14, .03, 2)))
    m.add(hum * lfo(n, rng, .1, .8, 1), g=-37, pan=.4)
    events(m, rng, 6, lambda: cloth(rng, rng.uniform(.15, .5), bright=1.3), (-50, -42))
    events(m, rng, 4, lambda: unit(wood_hit(rng, rng.uniform(140, 260), noise=.1)), (-42, -36))
    return air_eq(m.out({"ev": ("office", -6, 0)}))


@snd(A + "amb_corridor", "Tube-resonant air (comb of a 3 m wide passage), faint far door movement", loop=True, ch=2, level=-29, q=6)
def amb_corridor(rng):
    m = Mix(80)
    n = m.n
    b = st(n, rng, [(35, -3), (90, 0), (260, -10), (700, -20), (2000, -34), (8000, -52)], .4) * lfo(n, rng, .1, .7, 1)
    m.add(b, g=-16)
    m.add(tone(n, rng, [(54, -1), (107, 0), (161, -6), (214, -7), (268, -12), (428, -18)], 26), g=-20)
    m.add(gapwind(n, rng, (240, 410), 26, .18), g=-28, pan=-.7, bus="ev")
    m.add(gapwind(n, rng, (300, 520), 30, .14), g=-31, pan=.8, bus="ev")
    events(m, rng, 3, lambda: creak(rng, rng.uniform(.8, 1.8), [(0, 14), (.6, 45), (1.8, 9)], rng.uniform(210, 320)), (-46, -40))
    events(m, rng, 4, lambda: unit(wood_hit(rng, rng.uniform(80, 150), ms=2.5, noise=.03)), (-44, -36))
    return air_eq(m.out({"ev": ("corridor", -1, -10)}))


@snd(A + "amb_crypt", "Low stone modes, damp air, water drops through a modelled vault", loop=True, ch=2, level=-28, q=6)
def amb_crypt(rng):
    m = Mix(90)
    n = m.n
    m.add(st(n, rng, [(22, 0), (45, -1), (90, -8), (250, -20), (900, -33), (3000, -46), (10000, -60)], .25) * lfo(n, rng, .1, .7, 1), g=-13)
    m.add(tone(n, rng, [(21.5, 0), (38, 0), (43, -3), (57, -6), (81, -10), (114, -16)], 34, .7), g=-15)
    m.add(gapwind(n, rng, (95, 170), 18, .1, 1.5), g=-31, bus="ev")
    m.add(gapwind(n, rng, (330, 560), 24, .12, 3), g=-38, pan=.6, bus="ev")
    events(m, rng, 26, lambda: drop(rng, rng.uniform(520, 1500)), (-33, -20))
    f = rng.uniform(700, 900)
    t = 3.0
    while t < m.dur - 1:  # one regular leak keeps time badly
        m.add(drop(rng, f * rng.uniform(.96, 1.04)), t, rng.uniform(-25, -21) + EVENT_LIFT, -.55, "ev")
        t += rng.normal(5.6, .35)
    events(m, rng, 3, lambda: scrape(rng, rng.uniform(.6, 1.4), None, [170, 310, 520, 860], .05, 260), (-50, -46))
    return air_eq(m.out({"ev": ("crypt", -1, -9)}))


@snd(A + "amb_sealed", "Pressurised near-silence: beating sub partials, breathing air column, bowed stone tone", loop=True, ch=2, level=-29, q=6)
def amb_sealed(rng):
    m = Mix(84)
    n = m.n
    t = T(n)
    br = 0.5 + 0.5 * np.sin(2 * np.pi * 12 / m.dur * t - 1.2)  # 7-second swell: nearly breathing
    m.add(st(n, rng, [(24, 0), (50, -2), (100, -10), (300, -26), (1200, -42), (6000, -60)], .5) * (.55 + .45 * br ** 2), g=-13)
    for f, g, p in ((36.71, 0, 0), (36.93, -1, .3), (55.0, -7, -.3), (55.21, -8, .3), (73.4, -14, 0), (77.8, -19, .5), (116.5, -24, -.6)):
        k = round(f * m.dur) / m.dur  # whole number of cycles per loop
        m.add(np.sin(2 * np.pi * k * t + rng.uniform(0, 6)) * lfo(n, rng, .08, .3, 1), g=g - 13, pan=p)
    air = tvres(tvres(rng.normal(size=n), 480 + 120 * br, 130, circ=True), 1150 + 200 * br, 200, circ=True)
    m.add(rms1(air * br ** 3), g=-35, bus="ev")
    for i, f in enumerate((587.3, 698.5, 932.3)):
        e = hump(N(16), .55, 1.2)
        m.add(rms1(bowed_metal(rng, [f, f * 2.01], 16, e, 9, .5)) * e, 9 + i * 27, -41 - 2 * i, (-.6, .5, 0)[i], "ev")
    return m.out({"ev": ("cathedral", 0, -10)})


@snd(A + "amb_stairs", "Vertical shaft resonance: organ-pipe wind modes, drips, settling iron", loop=True, ch=2, level=-28, q=6)
def amb_stairs(rng):
    m = Mix(78)
    n = m.n
    g = lfo(n, rng, .13, 0, 1)
    m.add(st(n, rng, [(28, -1), (60, 0), (150, -8), (400, -18), (1200, -31), (5000, -50)], .4) * (.6 + .4 * g), g=-15)
    for k, lv in ((1, 0), (2, -3), (3, -6), (4, -12), (5, -15), (7, -21)):
        x = np.stack([tvbp(rng.normal(size=n), 31.2 * k * (1 + .012 * g), 2.2 + k, circ=True) for _ in range(2)])
        m.add(x / x.std() * g ** 1.4, g=lv - 17)
    m.add(gapwind(n, rng, (260, 640), 40, .2, 2.2), g=-28, pan=.3, bus="ev")
    events(m, rng, 9, lambda: drop(rng, rng.uniform(700, 1700)), (-36, -26))
    events(m, rng, 3, lambda: unit(metal_hit(rng, rng.uniform(240, 420), 14, 9, (1.0, .1), .9, .05, 1.4)), (-48, -42))
    return air_eq(m.out({"ev": ("stairs", 0, -8)}))


@snd(A + "amb_rain_exterior", "Granular rain (hiss, near drops, puddle bubbles), gutter, downspout, gusts in bare trees", loop=True, ch=2, level=-26, q=6)
def amb_rain_exterior(rng):
    m = Mix(84)
    n = m.n
    c = rain(n, rng, 1, .6)
    m.add(np.stack([.5 * c + rain(n, rng, 1, 1) for _ in range(2)]), g=-14)
    gt = conv(wrapgen(lambda k: (rng.random(k) < 16 / SR) * rng.lognormal(-.4, .8, k), n),
              modal([610, 1040, 1730, 2480, 3650, 5200], [1, .9, .8, .5, .4, .3], [.05, .045, .035, .03, .02, .015], .15, rng), True)
    m.add(unit(gt), g=-8, pan=.55, bus="ev")
    ds = wrapgen(lambda k: bubbles(rng, k, 130, (240, 1100), .035), n)
    m.add(rms1(ds) * lfo(n, rng, 1.5, .4, 1), g=-25, pan=-.7, bus="ev")
    g = lfo(n, rng, .14, 0, 1)
    for p in (-.8, 0, .8):
        w = tvbp(rng.normal(size=n), 170 + 330 * g, 260, circ=True)
        m.add(rms1(w * (.15 + g ** 1.8) * lfo(n, rng, 1.2, .6, 1)), g=-21, pan=p)
        tw = tvbp(rng.normal(size=n), 700 + 700 * g, 700, circ=True)
        m.add(rms1(tw * g ** 2.5), g=-29, pan=-p)
    return m.out({"ev": ("outside", -14, 0)})


@snd(A + "amb_rain_muffled", "The same rain model heard through slate, timber and plaster", loop=True, ch=2, level=-28, q=6)
def amb_rain_muffled(rng):
    m = Mix(76)
    n = m.n
    r = np.stack([rain(n, rng, 1, .8) for _ in range(2)])
    m.add(eq(r, [(60, 4), (150, 4), (400, 0), (900, -9), (2000, -24), (5000, -42), (12000, -64)], True), g=-10)
    roof = wrapgen(lambda k: (rng.random(k) < 70 / SR) * rng.lognormal(-.6, .7, k), n)
    f = plate_modes(120, 1.4, 22, rng)
    m.add(unit(conv(roof, modal(f, (f / 120) ** -.6, damp(f, .07, .015), .15, rng), True)), g=-6, bus="ev")
    m.add(st(n, rng, [(30, 0), (90, -3), (250, -16), (900, -38)], .5) * lfo(n, rng, .15, .5, 1), g=-20)
    return air_eq(m.out({"ev": ("office", -4, 0)}))


@snd(A + "amb_drone_low", "Threat layer: bowed double basses a quarter-tone apart, sub beating, iron groan", loop=True, ch=2, level=-26, q=6)
def amb_drone_low(rng):
    m = Mix(60)
    n = m.n
    t = T(n)
    for i, (f, g) in enumerate(((36.71, -2), (38.2, -5), (55.0, -4), (73.42, -9), (75.6, -11))):
        for h in range(4):  # four overlapping bow strokes tile the loop
            d = 19.0
            e = hump(N(d), .5, .6)
            x = bowed(rng, f, d, 2, .1, .7, .09, (4, 3), 9, e, "bass", .02, .35)
            spread(m, x / x.std(), h * 15 + i * 3.1, g - 21, (-.4, .4, 0, -.6, .6)[i], .2, "ev")
    for f, g in ((36.7, 0), (37.35, -1), (41.2, -7), (55.05, -5), (58.3, -10)):
        k = round(f * m.dur) / m.dur
        m.add(np.sin(2 * np.pi * k * t + rng.uniform(0, 6)) * lfo(n, rng, .15, .35, 1), g=g - 15)
    m.add(st(n, rng, [(24, 0), (60, 0), (140, -12), (400, -28), (1500, -50)], .3) * lfo(n, rng, .5, .4, 1), g=-17)
    gr = bowed_metal(rng, [146.8, 233.1, 311.1, 493.9], 22, hump(N(22), .6, 1.5), 3, .7)
    m.add(gr / gr.std(), 24, -32, .3, "ev")
    return m.out({"ev": ("crypt", -7, 0)})


@snd(A + "amb_drone_high", "Threat layer: sul ponticello violin cluster, bowed bell edges, glass", loop=True, ch=2, level=-28, q=6)
def amb_drone_high(rng):
    m = Mix(60)
    n = m.n
    for i, f in enumerate((1174.7, 1244.5, 1108.7, 1318.5)):
        for h in range(2):
            d = 26.0
            e = hump(N(d), .5, .8) * lfo(N(d), rng, 1.2, .5, 1)
            gl = lfo(N(d), rng, .25, -.35, .35)
            x = bowed(rng, f, d, 2, .07, .72, .12, (5.6, 10), 14, e, "violin", .02, .8, glide=gl)
            spread(m, x / x.std(), h * 30 + i * 7.3, -29 - 1.5 * i, (-.7, .7, -.2, .3)[i], .25, "ev")
    for i, f in enumerate((2349, 2793, 3322, 4434)):
        e = hump(N(18), .6, 1.4)
        x = bowed_metal(rng, [f, f * 1.0027], 18, e, 10, .4)
        m.add(x / x.std(), i * 15 + 4, -37 - 2 * i, (-.8, .8, .4, -.4)[i], "ev")
    m.add(st(n, rng, [(400, -40), (1500, -14), (3000, -4), (6000, 0), (11000, -12)], .2) * lfo(n, rng, .3, .2, 1), g=-44)
    return hp(m.out({"ev": ("cathedral", -3, -4)}), 250, 2, True)


@snd(A + "amb_voices_distant", "Eight formant-synthesised murmurers and one keening voice behind stone", loop=True, ch=2, level=-34, q=6)
def amb_voices_distant(rng):
    m = Mix(75)
    for i in range(8):
        fem = i % 2 == 0
        t = rng.uniform(0, 12)
        while t < m.dur - 4:
            d = rng.uniform(5, 9)
            x = V.speech(rng, d, rng.uniform(170, 215) if fem else rng.uniform(88, 118), .7, rng.uniform(3, 3.8), 1.17 if fem else 1.0, .3, .7, .01)
            m.add(rms1(x), t, rng.uniform(-32, -25), np.linspace(-.9, .9, 8)[i], "ev")
            t += d + rng.uniform(2, 11)
    for t in (14, 43, 61):
        d = rng.uniform(4, 6)
        n = N(d)
        f = seg([(0, 390), (d * .3, 466), (d * .7, 440), (d, 349)], n, "exp") * (1 + .012 * np.sin(2 * np.pi * 5.5 * T(n)))
        m.add(rms1(V.phonate(rng, d, f, hump(n, .4), "u", breathy=.8)), t, -31, rng.uniform(-.5, .5), "ev")
    y = m.out({"ev": ("cathedral", 0, -16)})
    y = eq(y, [(100, -8), (250, 0), (700, -3), (1500, -13), (3000, -28), (8000, -55)], True)
    return y + st(m.n, rng, [(40, 0), (120, -6), (500, -26), (2000, -48)], .4) * y.std() * .35


@snd(A + "amb_clock_tick", "Longcase clock: anchor escapement impacts in a wooden case, 60 beats a minute", loop=True, level=-30, peak=-6)
def amb_clock_tick(rng):
    m = Mix(60, 1)
    f = plate_modes(165, 2.4, 30, rng)
    for i in range(60):
        k = i % 2
        a = rng.uniform(.9, 1.05)
        tw = metal_hit(np.random.default_rng(50 + k), (2350, 1980)[k], 9, 4, (.05, .015), .08, .5, .12)
        body = strike(f, (f / 165) ** -.7 * (1 + .3 * k), damp(f, .11, .012), .3, np.random.default_rng(7 + k), (.5, .8)[k], .2, .003)
        t = .3 + i + (0.018 if k else 0) + rng.normal(0, .0012)
        m.add(unit(tw) * a, t, -7)
        m.add(unit(tw) * a, t + (.031 if k else .024) + rng.normal(0, .0006), -17)  # drop, then recoil
        m.add(unit(body) * a, t, -2)
        if k == 0:  # wheel train settles
            m.add(unit(metal_hit(rng, rng.uniform(3000, 4200), 5, 3, (.03, .01), .08, .5, .06)), t + .11, -30)
    x = m.out()
    x = verb(x, "small", -19, 0, True)
    return x + shaped_noise(m.n, rng, [(80, -20), (400, -14), (3000, -30)]) * db(-62)


@snd(A + "amb_electrical_hum", "Transformer: magnetostriction harmonics of 120 Hz, loose lamination buzz", loop=True, level=-28)
def amb_electrical_hum(rng):
    n = N(40)
    t = T(n)
    x = np.zeros(n)
    for h, a in ((1, .25), (2, 1), (3, .06), (4, .55), (6, .33), (8, .16), (10, .2), (12, .1), (14, .08), (18, .05), (24, .03), (30, .02)):
        x += a * np.sin(2 * np.pi * 60 * h * t + rng.uniform(0, 6)) * lfo(n, rng, .4, .75, 1)
    s = np.sin(2 * np.pi * 120 * t)
    bz = np.clip(s - .75, 0, 1) * rng.normal(size=n)
    bz = conv(bz, modal([1230, 2140, 3380, 4710], [1, .8, .6, .3], [.02, .015, .01, .01], .05, rng), True)
    return x + .35 * rms1(bz) * lfo(n, rng, .7, 0, 1) ** 2 + .02 * shaped_noise(n, rng, [(200, 0), (4000, -10)])


@snd(A + "amb_drip", "Bubble-resonance water drops into a shallow pool, stone vault reflections", loop=True, level=-30, peak=-6)
def amb_drip(rng):
    m = Mix(46, 1)
    t = .6
    f = 860
    while t < m.dur - 1.5:
        m.add(drop(rng, f * rng.uniform(.93, 1.08), rng.uniform(.6, 1.3)), t, rng.uniform(-5, 0))
        if rng.random() < .3:
            m.add(drop(rng, rng.uniform(1300, 2300)), t + rng.uniform(.06, .2), rng.uniform(-15, -8))
        t += max(.7, rng.normal(2.7, .7))
    for _ in range(9):
        m.add(drop(rng, rng.uniform(600, 2000)), rng.uniform(0, m.dur), rng.uniform(-22, -14))
    x = verb(m.out(), "crypt", -13, 0, True)
    return x + shaped_noise(m.n, rng, [(60, 0), (300, -14), (2000, -34)]) * db(-60)


@snd(A + "amb_fire_small", "Turbulent flame flutter, wick hiss, Poisson crackle with resin snaps", loop=True, level=-28, peak=-4)
def amb_fire_small(rng):
    n = N(44)
    x = flame(rng, n, size=.9) * .3
    c = wrapgen(lambda k: crackle(rng, k, 11 * lfo(k, rng, .6, .1, 1.6), .05), n)
    c2 = wrapgen(lambda k: crackle(rng, k, 90, 0), n)
    x += .75 * unit(c) * 2.2 + .25 * unit(c2)
    return peak_eq(x, 320, 1.2, 4, True)


# ------------------------------------------------------------------ one-shots
@snd(A + "oneshot_creak", "Stick-slip friction exciting timber modes, heard in a large house", 6, level=-26, peak=-6)
def oneshot_creak(rng, i):
    d = rng.uniform(1.2, 2.8)
    sh = [[(0, 11), (.5, 70), (1, 22)], [(0, 60), (.3, 24), (1, 9)], [(0, 18), (.7, 160), (1, 90)], [(0, 9), (.4, 30), (.6, 14), (1, 48)],
          [(0, 130), (.2, 210), (1, 60)], [(0, 7), (.8, 26), (1, 13)]][i]
    x = creak(rng, d, [(a * d, b) for a, b in sh], (190, 150, 260, 130, 330, 105)[i], jitter=(.12, .2, .08, .25, .07, .3)[i], bright=(0, -.2, .2, -.2, .3, -.3)[i])
    if i in (1, 3, 5):
        x = mixdown((x, 0, 0), (unit(wood_hit(rng, 95, ms=2)), d * .9, -9))
    return verb(lp(x, 4200, 1), "corridor", -9)


@snd(A + "oneshot_pipe", "Water hammer and thermal ticks in long iron pipe (bar modes, dispersed echoes)", 4, level=-26, peak=-6)
def oneshot_pipe(rng, i):
    f = np.array([(132, 98, 171, 110)[i]]) * np.array([1, 2.03, 2.72, 3.9, 5.35, 7.4, 8.9, 11.6, 14.2, 17.5])
    hits = [[(0, 0), (.21, -7), (.39, -13)], [(0, 0)], [(0, -3), (.13, -1), (.27, 0), (.44, -4), (.66, -9)], [(0, -6), (.9, 0), (1.02, -9)]][i]
    m = Mix(4.5, 1, False)
    for t, g in hits:
        h = strike(f * rng.normal(1, .002, f.size), rng.uniform(.4, 1, f.size) * np.arange(1, 11) ** -.5, damp(f, 1.1, .1), 2.2, rng, .7, .15, .004)
        for e in range(4):  # reflections from elbows
            m.add(lp(unit(h), 5000 / (1 + e), 1), t + e * (.047 + .003 * i), g - 5 * e)
    if i in (1, 3):
        n = N(1.6)
        m.add(rms1(bubbles(rng, n, 90 * hump(n), (180, 700), .04)) * hump(n), .15, -17)
    return verb(lp(m.out(), 3200, 1), "corridor", -8)


@snd(A + "oneshot_metal_distant", "Large iron parts moved far away: modal impact, slide and long vault tail", 4, level=-27, peak=-6)
def oneshot_metal_distant(rng, i):
    m = Mix(3.2, 1, False)
    f1 = (88, 141, 67, 190)[i]
    r = np.array([1, 1.58, 2.24, 2.92, 3.7, 4.6, 5.9, 7.2, 9.1, 11.4])
    m.add(unit(strike(f1 * r, r ** -.4, damp(f1 * r, 2.2, .2), 3, rng, 1.1, .1)), 0)
    if i in (0, 2):
        n = N(1.2)
        m.add(unit(conv(stickslip(n, seg([(0, 30), (1.2, 9)], n), hump(n), rng, .2), modal(f1 * r * 1.9, 1, .25, .5, rng))), .5, -6)
    if i in (1, 3):
        m.add(unit(strike(f1 * r * 1.22, r ** -.5, damp(f1 * r, 1.4, .15), 2, rng, .9)), .37, -5)
    x = lp(m.out(), 1500, 1)
    return verb(x, "cathedral", -1, -12, pre=.03)


@snd(A + "oneshot_wind_gap", "Edge-tone whistle through a gap, pitch tracking gust speed", 3, level=-28, peak=-8)
def oneshot_wind_gap(rng, i):
    d = (4.2, 5.5, 3.4)[i]
    n = N(d)
    g = hump(n, (.45, .6, .3)[i], 1.1) * lfo(n, rng, 2.2, .65, 1)
    lo, hi = ((310, 640), (190, 420), (520, 1180))[i]
    fc = lo * (hi / lo) ** g
    x = rms1(tvbp(rng.normal(size=n), fc, 28)) + .4 * rms1(tvbp(rng.normal(size=n), fc * 2.02, 60)) + .5 * rms1(tvbp(rng.normal(size=n), fc * .6, 300))
    return verb(fade(x * g ** 1.7, .2, .5), "corridor", -8)


@snd(A + "oneshot_thunder", "N-wave superposition from a random-walk lightning channel, terrain echoes", 3, ch=2, level=-20, peak=-3)
def oneshot_thunder(rng, i):
    dist, d = ((700, 10), (2200, 12), (4200, 12))[i]
    L = nwave_thunder(rng, dist, d)
    R = nwave_thunder(rng, dist * 1.03, d)
    M = nwave_thunder(rng, dist * 1.01, d)
    x = np.stack([.8 * M + .5 * L, .8 * M + .5 * R])
    return fade(x if i == 0 else lp(x, (0, 500, 260)[i], 1), .004 if i == 0 else .15, 2.5)


@snd(A + "oneshot_settle", "Building settling: deep beam release with dust and grit falling", 3, level=-26, peak=-6)
def oneshot_settle(rng, i):
    m = Mix(2.6, 1, False)
    m.add(unit(wood_hit(rng, (62, 48, 80)[i], 2.1, 30, (.35, .03), 3.5, .8, .05)), .02)
    m.add(thump(rng, 58, 38, .5, .4), .02, -5)
    if i != 1:
        m.add(unit(wood_hit(rng, (120, 0, 170)[i], ms=1.5)), .02 + (.16, 0, .31)[i], -8)
    n = N(1.8)
    e = seg([(0, 0), (.1, 1), (1.8, 0)], n)
    m.add(unit(grit(rng, n, 120 * e ** 2, (1200, 6000), .004)), .12, -21)
    return verb(m.out(), "hall", -9)


@snd(A + "oneshot_whisper", "Unvoiced formant speech, no words, close then lost in the room", 4, level=-32, peak=-8)
def oneshot_whisper(rng, i):
    d = (1.6, 2.4, 1.2, 3.0)[i]
    x = V.whisper(rng, d, (1.16, 1.12, 1.2, 1.1)[i], (3.0, 3.8, 2.4, 3.4)[i])
    if i in (1, 3):
        y = V.whisper(rng, d, 1.02, 2.8)
        x = x + .6 * y
    rv = conv(x[::-1], room("cathedral"))[::-1][-x.size - N(.5):]  # the room answers before the voice
    x = pad(np.concatenate([np.zeros(N(.5)), x]), rv.size) + .5 * unit(fade(rv, .4, .01))
    return verb(x, "crypt", -8)
