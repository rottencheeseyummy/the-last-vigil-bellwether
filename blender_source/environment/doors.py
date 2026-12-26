"""Door leaves. Local Blender frame: hinge line at x=0, leaf runs to +x, thickness centred on y, front = -y (Godot +Z)."""
from parts import *
from envlib import finish, gltf


def both(fn, w):
    """call fn(M) for the front and the back face"""
    fn(ID, 1); fn(T(w, 0, 0) @ Rz(pi), -1)


def hinges(g, h, zs, mat='brass_aged', r=.012, l=.11, y=0.):
    for z in zs:
        lathe(g, [(0, -l / 2 - .012), (r * .8, -l / 2 - .006), (r, -l / 2), (r, l / 2), (r * .8, l / 2 + .006), (0, l / 2 + .012)], mat, 10, T(0, y, z))
        box(g, (0, y - .004, z - l / 2), (.035, y + .004, z + l / 2), mat, .001)


def straps(g, w, zs, y, mat='iron_black', M=ID, L=.8):
    for z in zs:
        lp = [(.01, z - .03), (.01, z + .03), (w * L * .8, z + .02), (w * L * .84, z + .055), (w * L * .9, z + .03), (w * L, z), (w * L * .9, z - .03), (w * L * .84, z - .055), (w * L * .8, z - .02)]
        prism(g, lp, y - .009, y, mat, .003, M)
        for i in range(5): lathe(g, [(.013, 0), (.009, .007), (0, .009)], mat, 6, M @ T(.07 + i * w * L * .17, y - .009, z) @ Rx(pi / 2))


def double_oak(g, w=1.2, h=3.2):
    t = .07; ok = 'wood_oak'
    door_leaf_panels(g, ID, w, h, ok, t, True, rows=[(.26, .86), (1.02, 1.12 + .02), (1.26, h - .16)])
    def f(M, s):
        y = -t / 2
        for q in (0, 1):   # tracery heads in the tall panels
            x0, x1 = (.115, w / 2 - .05) if q == 0 else (w / 2 + .05, w - .115); c, pw = (x0 + x1) / 2, x1 - x0
            frame_path(g, [(c - pw / 2 + .035, 1.32)] + [(c + a, 2.45 + b) for a, b in arch_curve(pw - .07, .42, 6)] + [(c + pw / 2 - .035, 1.32)], [(-.012, 0), (-.006, .02), (.012, .024), (.022, 0)], ok, (c, 2), M, y + .004, caps=False)
            frame_loop(g, foil_loop(c, 2.58, .085, 3, 5, pi / 2), [(-.01, 0), (0, .018), (.01, .018), (.018, 0)], ok, M, y + .004)
        xk = w - .075 if s > 0 else .075
        MK = M @ T(xk, y, 1.18); box(g, (-.035, -.006, -.2), (.035, .002, .16), 'brass_aged', .004, '+y', M=MK); prism(g, [(-.006, -.12), (.006, -.12), (.004, -.085), (-.004, -.085)], -.0075, 0, 'engraving_dark', 0, MK, sides=False)
        ring_pull(g, MK @ T(0, -.006, .06), .055, 'brass_aged', .009, 14, sides=6)
        box(g, (.03, y - .012, .02), (w - .03, y + .002, .2), 'brass_aged', .004, '+y', M=M)   # kick plate
    both(f, w)
    box(g, (w - .03, -t / 2 - .012, .01), (w + .012, -t / 2 + .002, h - .01), ok, .006)        # meeting bead
    hinges(g, h, (.35, 1.6, 2.85), l=.16, r=.015)


def double_iron(g, w=1.2, h=3.2):
    t = .06; ir = 'iron_black'
    box(g, (.02, -.012, .02), (w - .02, .012, h - .02), 'iron_rust', .002)
    for x0, x1, z0, z1 in ((.004, .11, .004, h - .004), (w - .11, w - .004, .004, h - .004), (.11, w - .11, .004, .2), (.11, w - .11, 1.06, 1.2), (.11, w - .11, h - .14, h - .004)): box(g, (x0, -t / 2, z0), (x1, t / 2, z1), ir, .006)
    def f(M, s):
        y = -.012
        for i in range(6): x = .11 + (w - .22) * (i + .5) / 6; box(g, (x - .011, y - .014, 1.2), (x + .011, y + .002, h - .14), ir, .004, '+y', M=M)
        c = w / 2
        frame_path(g, [(c - .47, 2.1)] + [(c + a, 2.35 + b) for a, b in arch_curve(.94, .62, 8)] + [(c + .47, 2.1)], prof_bar(.045, .022), ir, (c, 2.2), M, y)
        frame_loop(g, circle_loop(c, 2.02, .27, 20), prof_bar(.04, .024), ir, M, y); frame_loop(g, foil_loop(c, 2.02, .235, 4, 6), prof_bar(.026, .02), ir, M, y)
        frame_loop(g, foil_loop(c, .63, .3, 4, 6), prof_bar(.04, .02), ir, M, y); frame_loop(g, rect_loop(.17, .26, w - .17, 1.0), prof_bar(.03, .018), ir, M, y)
        for z in [.12 + .17 * i for i in range(18)]:
            for x in (.056, w - .056): lathe(g, [(.014, 0), (.011, .008), (0, .012)], ir, 6, M @ T(x, -t / 2, z) @ Rx(pi / 2))
        for x in [.2 + .16 * i for i in range(6)]:
            for z in (.1, 1.13, h - .07): lathe(g, [(.014, 0), (.011, .008), (0, .012)], ir, 6, M @ T(x, -t / 2, z) @ Rx(pi / 2))
        xk = w - .15 if s > 0 else .15; MK = M @ T(xk, -t / 2, 1.32)
        box(g, (-.05, .0, -.32), (.05, .03, .12), ir, .005, '+y', M=MK); ring_pull(g, MK, .075, 'iron_rust', .013, 14, sides=6); prism(g, [(-.008, -.27), (.008, -.27), (.006, -.21), (-.006, -.21)], -.0015, 0, 'engraving_dark', 0, MK, sides=False)
    both(f, w); hinges(g, h, (.4, 1.6, 2.8), ir, .02, .2)


def panel_leaf(g, w=1.1, h=2.3):
    door_leaf_panels(g, ID, w, h, 'wood_oak', .05, True)
    knob(g, T(w - .065, -.025, 1.02)); knob(g, T(w - .065, .025, 1.02) @ Rz(pi)); hinges(g, h, (.25, 1.15, 2.05))
    box(g, (w - .006, -.012, .93), (w - .0025, .012, 1.13), 'brass_aged', .001)


def frosted_leaf(g, w=1.1, h=2.3):
    door_leaf_panels(g, ID, w, h, 'wood_oak', .05, True, rows=[(.22, .94), (1.13, 2.17)], glass='glass_frosted')
    for s in (-1, 1):   # glazing bars
        for x in (w / 2,): box(g, (x - .012, s * .012 - .008, 1.13), (x + .012, s * .012 + .008, 2.17), 'wood_oak', .003)
        box(g, (.115, s * .012 - .008, 1.8), (w - .115, s * .012 + .008, 1.824), 'wood_oak', .003, grain=0)
    knob(g, T(w - .065, -.025, 1.02)); knob(g, T(w - .065, .025, 1.02) @ Rz(pi)); hinges(g, h, (.25, 1.15, 2.05))


def iron_leaf(g, w=1.1, h=2.3):
    t = .05; mp = 'metal_painted'; box(g, (.004, -.018, .004), (w - .004, .018, h - .004), mp, .004)
    def f(M, s):
        for x0, x1, z0, z1 in ((.01, .1, .01, h - .01), (w - .1, w - .01, .01, h - .01), (.1, w - .1, .01, .11), (.1, w - .1, 1.1, 1.2), (.1, w - .1, h - .11, h - .01)): box(g, (x0, -t / 2, z0), (x1, -.016, z1), mp, .004, '+y', M=M)
        for z in [.06 + .1475 * i for i in range(16)]:
            for x in (.055, w - .055): lathe(g, [(.012, 0), (.009, .006), (0, .009)], mp, 6, M @ T(x, -t / 2, z) @ Rx(pi / 2))
        for x in [.19 + .145 * i for i in range(6)]:
            for z in (.06, 1.15, h - .06): lathe(g, [(.012, 0), (.009, .006), (0, .009)], mp, 6, M @ T(x, -t / 2, z) @ Rx(pi / 2))
        # louvres
        for i in range(6): box(g, (.3, -.03, 1.55 + i * .07), (w - .3, -.016, 1.575 + i * .07), mp, .003, '+y', M=M)
        xk = w - .16 if s > 0 else .16; d = -1 if s > 0 else 1; MK = M @ T(xk, -t / 2, 1.0)
        box(g, (-.03, -.008, -.12), (.03, .012, .1), 'iron_black', .004, '+y', M=MK); tube(g, bend([(0, 0, .04), (0, -.055, .04), (d * .13, -.055, .035)], .02), .011, 'iron_black', 8, MK)
        prism(g, [(-.006, -.085), (.006, -.085), (.004, -.055), (-.004, -.055)], -.0095, 0, 'engraving_dark', 0, MK, sides=False)
        box(g, (.12, -.034, .55), (w - .12, -.018, .6), 'iron_rust', .004, '+y', M=M)
    both(f, w); hinges(g, h, (.3, 1.15, 2.0), 'iron_black', .016, .15)


def stone_hidden(g, w=1.1, h=2.3):
    """front (-y): same coursing as the blind recesses in the crypt; back: iron-framed core"""
    rnd = random.Random(1918); t = .2
    ashlar(g, ID, .006, .008, w - .006, h - .006, y=-t / 2, d=.08, w=.55, row=.3835, rnd=rnd)
    box(g, (.004, -.03, .006), (w - .004, .055, h - .004), 'stone_wall', .006)
    M = T(w, 0, 0) @ Rz(pi)
    for x0, x1, z0, z1 in ((.02, .1, .02, h - .02), (w - .1, w - .02, .02, h - .02), (.1, w - .1, .02, .1), (.1, w - .1, 1.05, 1.13), (.1, w - .1, h - .1, h - .02)): box(g, (x0, -t / 2 + .012, z0), (x1, -.05, z1), 'iron_rust', .005, '+y', M=M)
    sweep(g, [(.1, -.05, .1), (w - .1, -.05, 1.05)], [(-.03, 0), (-.03, .03), (.03, .03), (.03, 0)], (0, -1, 0), 'iron_rust', M=M)
    ring_pull(g, M @ T(.2, -t / 2 + .012, 1.12), .07, 'iron_black', .012, 14, sides=6)
    for z in (.25, 2.0): lathe(g, [(0, -.1), (.022, -.09), (.022, .09), (0, .1)], 'iron_rust', 10, T(0, .06, z))


def stone_slab(g, w=1.6, h=2.6):
    t = .16; st = 'stone_carved'; box(g, (.006, -t / 2, .008), (w - .006, t / 2, h - .006), st, .02)
    def f(M, s):
        y = -t / 2; c = w / 2
        frame_loop(g, rect_loop(.1, .12, w - .1, h - .12), [(-.015, 0), (-.01, .02), (.02, .028), (.045, .0)], st, M, y)
        for q in (-1, 1):
            cx = c + q * .33; frame_path(g, [(cx - .27, .3)] + [(cx + a, 1.45 + b) for a, b in arch_curve(.54, .42, 7)] + [(cx + .27, .3), (cx - .27, .3)], [(-.02, 0), (-.012, .028), (.02, .036), (.045, 0)], st, (cx, 1.0), M, y, caps=False)
            frame_loop(g, foil_loop(cx, 1.55, .13, 3, 6, pi / 2), prof_bar(.03, .024), st, M, y)
        frame_loop(g, circle_loop(c, 2.1, .235, 24), prof_bar(.05, .035), st, M, y); frame_loop(g, foil_loop(c, 2.1, .2, 6, 5, pi / 2), prof_bar(.03, .026), st, M, y); prism(g, foil_loop(c, 2.1, .07, 4, 5), y - .02, y, st, .008, M)
        for q in (-1, 1): prism(g, foil_loop(c + q * .52, 2.27, .08, 3, 5, pi / 2), y - .014, y, st, .006, M)
        xk = w - .2 if s > 0 else .2
        for z in (1.12,):
            MK = M @ T(xk, y - .002, z); prism(g, foil_loop(0, 0, .085, 4, 5), -.014, 0, 'iron_black', .004, MK); ring_pull(g, MK @ T(0, -.012, .0), .095, 'iron_rust', .015, 16, sides=7)
    both(f, w)
    for z in (.3, 2.3): lathe(g, [(0, -.12), (.03, -.11), (.03, .11), (0, .12)], 'iron_rust', 10, T(0, 0, z))


LEAVES = {'door_double_oak_leaf': (double_oak, 1.2, 3.2, .07, .5), 'door_double_iron_leaf': (double_iron, 1.2, 3.2, .06, .8), 'door_panel_leaf': (panel_leaf, 1.1, 2.3, .05, .6), 'door_frosted_leaf': (frosted_leaf, 1.1, 2.3, .05, .6),
          'door_iron_leaf': (iron_leaf, 1.1, 2.3, .05, .9), 'door_stone_hidden_leaf': (stone_hidden, 1.1, 2.3, .2, 1.1), 'door_stone_slab_leaf': (stone_slab, 1.6, 2.6, .16, 1.0)}


def build():
    for nm, (fn, w, h, t, d) in LEAVES.items():
        R = Room(nm, dirt=d, wet=.1 if 'stone' not in nm else .5, wear=1.2, seed=5); R.fname = nm; R.floor = lambda x, y: 0
        g = R.g('mesh', sharp=48); fn(g, w, h); R.col('mesh', (0, -t / 2, 0), (w, t / 2, h))
        R.lights = [[-.3, -1.6, 2.3, 60, (1, .9, .75), .2], [2.2, 1.8, 2.3, 60, (1, .9, .75), .2]]
        R.cams = [['f', (w * .5 - .5, -h * 1.0, 1.5), (w / 2, 0, h / 2), 60, 0], ['b', (w * .5 + .7, h * 1.0, 1.4), (w / 2, 0, h / 2), 60, 0]]
        finish(R)
