import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proplib import *
from parts import *
from office import rr, rloftr
C = 'crypt'; B = 'brass_aged'; K = 'iron_black'; W = 'wood_oak'; S = 'stone_carved'; V = 'velvet_black'


def poff(poly, d):
    """Offset a CCW polygon outward by d (mitred)."""
    P = np.array(poly, float); e = np.roll(P, -1, 0) - P; e /= np.linalg.norm(e, axis=1, keepdims=True); n = np.stack([e[:, 1], -e[:, 0]], 1); q = np.roll(n, 1, 0)
    return P + (n + q) / (1 + (n * q).sum(1))[:, None] * d


CO = [(-1.02, -.185), (-.50, -.335), (1.02, -.170), (1.02, .170), (-.50, .335), (-1.02, .185)]


def coffin_handle():
    g = Geo()
    for s in (-1, 1): g += plate(foil(4, .032, 6, 45, (s * .085, 0)), .005, B, .0015) + rosette(.016, .010, B, 6, 12, at=(s * .085, 0, .004)) + tube([(s * .085, 0, .010), (s * .085, 0, .034), (s * .085, -.030, .044)], [.007, .0065, .007], B, 7, smooth=3)
    return g + tube([(-.115, -.032, .045), (-.10, -.032, .045), (-.085, -.032, .045), (-.04, -.032, .045), (0, -.032, .045), (.04, -.032, .045), (.085, -.032, .045), (.10, -.032, .045), (.115, -.032, .045)], [.004, .010, .007, .009, .0115, .009, .007, .010, .004], B, 10, smooth=2)


@prop('coffin_oak', C, dirt=.4, wear=.5)
def coffin_oak(P):
    g = P.g; h = .40; t = .024
    g += sweep(CO, prof([('p', .030), ('l', .032, .020), ('o', .010, .030), ('b', .008, .006, .012), ('l', 0, .003), ('l', 0, .235), ('b', .002, .006, .012), ('c', .018, .022), ('b', .018, .007, .014), ('l', .012, h - .358 - .012 + .010)]), W, back=t - .006)
    top = max(g.v[:, 2]); g += plate([tuple(p) for p in poff(CO, .010)], .018, W, .002, grain=0).mv(z=.004)
    # corner posts and long-side panels
    for (x0, y0), (x1, y1), n in ((CO[1], CO[2], 2), (CO[0], CO[1], 1), (CO[3], CO[4], 2), (CO[4], CO[5], 1), (CO[2], CO[3], 0), (CO[5], CO[0], 0)):
        a = math.atan2(y1 - y0, x1 - x0); L = math.hypot(x1 - x0, y1 - y0); m = max(1, n)
        for i in range(m):
            c = (i + .5) / m; pw = L / m - .06; f = Geo(); ph = .20
            out = [[(-pw / 2, 0), (pw / 2, 0), (pw / 2, ph), (-pw / 2, ph)]]
            if pw > .5: k = int(pw / .14); out += [cusped(.085, ph - .035, -pw / 2 + pw * (j + .5) / k, .018, 4) for j in range(k) if n < 2 or abs(j + .5 - k / 2) > 1.1]
            else: out += [foil(4, min(.07, pw * .32), 7, 45, (0, ph / 2))]
            f += plate(out, .008, W, .0025)
            if n == 2: f += plate([[(-.125, .012), (.125, .012), (.125, ph - .012), (-.125, ph - .012)]], .0095, 'wood_panel', .002); f += coffin_handle().mv(0, ph * .56, .009)
            g += f.stand().rot('Z', math.degrees(a)).mv(x0 + (x1 - x0) * c, y0 + (y1 - y0) * c, .080)
    # quilted lining: padded walls, mattress, pillow
    inn = poff(CO, -t + .004); per = dens(inn, .045, True); m = len(per); cen = np.zeros(2); rings = []
    nrm = np.roll(per, -1, 0) - np.roll(per, 1, 0); nrm = np.stack([-nrm[:, 1], nrm[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    for q in np.linspace(0, 1, 8):
        z = .06 + (top - .066) * q; rings.append([(per[i][0] + nrm[i][0] * (.004 + .020 * abs(sin(pi * (i / 4 + q * 1.5)) * sin(pi * (i / 4 - q * 1.5))) ** .5 * min(1, (1 - q) * 6)), per[i][1] + nrm[i][1] * (.004 + .020 * abs(sin(pi * (i / 4 + q * 1.5)) * sin(pi * (i / 4 - q * 1.5))) ** .5 * min(1, (1 - q) * 6)), z) for i in range(m)])
    li = skin(rings, V, caps=(False, False), fix=False); li.flip(); g += li
    def bed(u, v):
        x = -1.0 + 2.0 * u; hw = np.interp(x, [-1.02, -.5, 1.02], [.185, .335, .170]) - .022; y = (2 * v - 1) * hw
        return (x * .985, y, .085 + .020 * (1 - abs(2 * v - 1) ** 4) - .014 * math.exp(-((x + .2) / .5) ** 2 - (y / .16) ** 2) + .004 * noise.noise((x * 6, y * 9, 1)))
    g += grid(26, 9, bed, V); g += cushion(.27, .34, .11, V, .025, 12, seed=4).rot('Z', 3).mv(-.80, 0, .088)
    # lid
    zl = top + .001; lp = [(.018, 0), (.024, .004), (.024, .016), (.018, .024), (.008, .026), (.004, .034), (-.030, .040), (-.075, .082), (-.082, .083), (-.082, .094), (-.090, .099)]
    lid = skin([[(x, y, zl + z) for x, y in poff(CO, o)] for o, z in lp], W); lid.box_uv(0)
    lid += sweep([tuple(p) for p in poff(CO, -.115)], [(-.006, .0985), (-.004, .104), (.002, .105), (.006, .0985)], W, back=.005, z=zl)
    zt = zl + .099
    pl = [(-.17, -.055), (.17, -.055), (.19, -.03), (.19, .03), (.17, .055), (-.17, .055), (-.19, .03), (-.19, -.03)]
    lid += (plate(pl, .004, B, .0012) + sweep(pl, [(-.012, .0035), (-.010, .0055), (-.006, .0035)], B, back=.013) + letters('E. BELLWETHER', .026).mv(0, .004, .0042) + letters('1893 - 1918', .016).mv(0, -.030, .0042)).rot('Z', 90).mv(.02, 0, zt)
    lid += (plate(foil(4, .085, 8, 0), .005, B, .002) + plate(foil(4, .050, 7, 45), .004, B, .0015).mv(z=.0045) + rosette(.022, .014, B, 8, at=(0, 0, .008))).mv(-.46, 0, zt)
    lid += plate([(-.012, -.30), (.012, -.30), (.012, .30), (-.012, .30)], .004, B, .0012).rot('Z', 90).mv(.55, 0, zt); lid += plate(foil(3, .032, 6, 0), .004, B, .0012).mv(.86, 0, zt) + plate(foil(3, .032, 6, 180), .004, B, .0012).mv(.24, 0, zt)
    for (x0, y0), (x1, y1), n in ((CO[1], CO[2], 3), (CO[0], CO[1], 1), (CO[3], CO[4], 3), (CO[4], CO[5], 1)):
        for i in range(n):
            c = (i + .5) / n; x, y = x0 + (x1 - x0) * c, y0 + (y1 - y0) * c; a = math.atan2(y1 - y0, x1 - x0); nx, ny = -sin(a) * .018, cos(a) * .018
            q = lathe(prof([('p', .013), ('l', .013, .003), ('c', .005, .007), ('l', .004, .004)]), B, 12) + plate(foil(2, .013, 5, 0, d=.007), .004, B, .001).stand().mv(0, .002, .016); lid += q.rot('Z', 20 + i * 47).mv(x + nx, y + ny, zl + .0365)
    P.sub('lid', lid, (0, .335, zl), 'pivot on the back long edge at lid underside: hinge about local X (Godot) or slide freely; closed as modelled')
    P.col(-1.04, 1.04, -.35, .35, 0, top + .10); P.note = {'opening': 'padded interior is modelled; head end is at -X'}


@prop('coffin_bier', C, dirt=.45, wear=.6)
def coffin_bier(P):
    g = P.g; L, w, h = 1.90, .60, .62
    for s in (-1, 1):
        g += sweep([(-L / 2, s * w / 2 - .02), (L / 2, s * w / 2 - .02)], [(.040, h - .085), (.044, h - .080), (.044, h - .02), (.036, h - .010), (.036, h)], W, closed=False, back=0) ; 
        for e in (-1, 1):
            g += tube([(e * L / 2, s * (w / 2 - .0), h - .05), (e * (L / 2 + .07), s * w / 2, h - .05), (e * (L / 2 + .12), s * w / 2, h - .048), (e * (L / 2 + .16), s * w / 2, h - .05), (e * (L / 2 + .17), s * w / 2, h - .05)], [.018, .014, .019, .016, .008], W, 10, smooth=3)
            x = e * (L / 2 - .20); y = s * (w / 2 - .0); g += turned_leg(h - .20, .032, W, 14).mv(x, y, .13)
            g += (plate([(0, 0), (.14, 0)] + [(.14 * cos(t) ** 1.6, -.14 * sin(t) ** 1.6) for t in np.linspace(.1, pi / 2 - .1, 6)] + [(0, -.14)], .020, W, .003).mv(z=-.01).stand().sc(-e, 1, 1)).mv(x - e * .028, y, h - .085)
            wh = lathe([(.040, -.012), (.052, -.012), (.056, -.009), (.056, .009), (.052, .012), (.040, .012)], K, 24, caps=(False, False)); wh += torus(.045, .009, K, 24, 6).sc(1, 1, 1.2)
            for k in range(6): wh += tube([(.010, 0, 0), (.042, 0, 0)], .0045, K, 5).rot('Z', 60 * k)
            wh += lathe([(.014, -.018), (.014, .018)], B, 12); g += wh.rot('X', 90).rot('Z', 14 * e * s).mv(x + e * .02, y, .057)
            g += (bx(-.012, .012, -.026, -.020, .045, .125, K, .002) + bx(-.012, .012, .020, .026, .045, .125, K, .002) + bx(-.024, .024, -.026, .026, .118, .138, K, .003) + tube([(0, -.030, .057), (0, .030, .057)], .006, K, 8)).rot('Z', 14 * e * s).mv(x + e * .02, y, 0)
    for i in range(7):
        x = -L / 2 + .10 + i * (L - .20) / 6; g += bx(x - .040, x + .040, -w / 2 - .02, w / 2 + .02, h - .055, h - .030, W, .003, 1)
    for x in (-.60, -.2, .2, .60): g += lathe(prof([('p', .012), ('b', .014, .006, .01), ('l', .018, .004), ('l', .018, .48), ('l', .014, .004), ('b', .012, .006, .01)]), 'wood_panel', 12).mv(z=-.254).rot('X', 90).mv(x, 0, h - .012)
    for s in (-1, 1): g += bx(-L / 2 + .22, L / 2 - .22, s * (w / 2) - .012, s * w / 2 + .012, .235, .265, W, .004, 0); g += bx(s * (L / 2 - .20) - .012, s * (L / 2 - .20) + .012, -w / 2, w / 2, .235, .265, W, .004, 1)
    P.col(-L / 2 - .02, L / 2 + .02, -.33, .33, 0, h); P.note = {'coffin_rest_height': h}


@prop('candle_stand_iron', C, dirt=.5, wear=.4, wet=.1)
def candle_stand_iron(P):
    g = P.g
    from entrance import iron_foot
    g += iron_foot(.19, .20, K); tw = lambda t, z, r: r * (1 + .16 * cos(4 * t + z * 34) * (.10 < z < .36 or .52 < z < .78))
    g += lathe([(r, z) for r, z in zip(np.interp(np.linspace(0, 1, 60), [0, .03, .06, .42, .45, .48, .92, .96, 1], [.010, .020, .0125, .0125, .026, .0125, .0115, .020, .010]), np.linspace(.17, 1.04, 60))], K, 12, rfn=tw)
    pan = prof([('p', .012), ('c', .070, .030), ('l', .085, .010), ('l', .082, .003), ('l', .066, -.006), ('l', .014, -.008)]); g += lathe(pan, K, 24, at=(0, 0, 1.03), caps=(True, True))
    for i in range(8): a = i * 45; g += (lathe([(.004, 0), (.007, .012), (0, .042)], K, 6) + ball(.006, K, 6)).rot('X', 12).mv(0, -.082, 1.072).rot('Z', a)
    for i in range(3): g += volute(.05, K, 1.5, .14, 6, 18, a0=20, dirn=1).rot('X', 90).mv(.072, 0, .965).rot('Z', i * 120 + 30)
    g += wax_pool(.062, .012, 4, 28).mv(0, 0, 1.055); c, w = candle(.032, .23, 24, 16, 9, seed=6); g += c.rot('X', 1.2).mv(0, 0, 1.056); P.flame((.002, -.004, 1.054 + w), .06); P.light((0, 0, 1.36))
    for i, (a, l) in enumerate(((20, .10), (75, .05), (200, .14), (310, .07))): g += tube([(.078, 0, 1.066), (.090, 0, 1.066), (.091, 0, 1.06 - l * .5), (.088, 0, 1.06 - l)], [.005, .006, .004, .0055], 'wax', 6, smooth=3).rot('Z', a)
    P.col(-.10, .10, -.10, .10, 0, 1.3)


def spear(h=.13):
    return lathe(prof([('p', .010), ('b', .010, .006, .012), ('l', .007, .008), ('v', [(.022, .03), (.012, .045), (0, .05)])]), K, 8).sc(1, .55, h / .145)


@prop('iron_gate_leaf', C, 'floor', dirt=.45, wear=.35, wet=.15)
def iron_gate_leaf(P):
    g = P.g; w, h = 1.10, 2.30; R_ = 'iron_rust'
    top = lambda x: 1.86 + .30 * sin(pi / 2 * x / w) ** 1.4
    g += bx(.0, .034, -.017, .017, .02, top(.02) + .10, K, .004, 2); g += bx(w - .036, w - .004, -.016, .016, .03, top(w) + .02, K, .004, 2)
    for z in (.10, .72, .86, 1.52, 1.64): g += bx(.03, w - .03, -.008, .008, z - .016, z + .016, K, .003, 0)
    P_ = [(x, 0, top(x)) for x in np.linspace(.02, w - .02, 14)]; g += tube(P_, 1, K, up=(0, 1, 0), sec=[(.008, -.018), (.008, .018), (-.008, .018), (-.008, -.018)])
    n = 8
    for i in range(1, n):
        x = .017 + i * (w - .037) / n; b = tube([(x, 0, .05), (x, 0, top(x) + .05)], .0085, K, 6 if i % 2 else 4); g += b; g += spear().mv(x, 0, top(x) + .04)
        g += lathe(prof([('p', .009), ('b', .010, .008, .02), ('l', .009, .0)]), K, 8, at=(x, 0, 1.10 + .12 * (i % 2)))
        if i < n:  # dog bars
            xm = x - (w - .037) / n / 2; g += tube([(xm, 0, .10), (xm, 0, .56)], .007, K, 5) + spear(.10).mv(xm, 0, .55)
    xm = w - .02 - (w - .037) / n / 2; g += tube([(xm, 0, .10), (xm, 0, .56)], .007, K, 5) + spear(.10).mv(xm, 0, .55)
    for i in range(n):
        x = .017 + (i + .5) * (w - .037) / n; q = plate([foil(4, .052, 6, 0), foil(4, .036, 5, 0)], .008, K, .002).mv(z=-.004); g += q.stand().mv(x, 0, .79)
        q = volute(.040, K, 1.35, .13, 5, 13, a0=270, dirn=1).mv(-.0, 0) ; g += q.stand().mv(x, 0, 1.58)
    s_ = (w / 2, 1.245); q = plate([foil(4, .135, 8, 0), foil(4, .108, 8, 0)], .010, K, .003).mv(z=-.005) + plate([circ(.055, 18), circ(.040, 16)], .012, K, .003).mv(z=-.006); g += q.stand().mv(s_[0], 0, s_[1])
    q = lathe(prof([('p', .034), ('l', .035, .003), ('c', .020, .028), ('l', .016, .018), ('c', 0, .012)]), B, 16).mv(z=-.03).rot('X', -90) .sc(1, 1, .5).mv(z=.0); g += q.stand().mv(s_[0], -.004, s_[1])
    g += bx(w - .135, w - .02, -.028, .028, 1.02, 1.20, R_, .005); g += (escutcheon(.05, B)).stand().mv(w - .078, -.028, 1.11) + escutcheon(.05, B).stand().rot('Z', 180).mv(w - .078, .028, 1.11)
    for s in (-1, 1): g += (torus(.034, .006, K, 18, 7).mv(0, -.034, .0) + ball(.010, K, 8)).stand().mv(w - .16 + .02, s * .036, 1.145) if s < 0 else (torus(.034, .006, K, 18, 7).mv(0, -.034, .0) + ball(.010, K, 8)).stand().mv(w - .14, s * .036, 1.145)
    for z in (.30, 1.75): g += lathe([(.024, 0), (.026, .004), (.026, .066), (.024, .07)], R_, 12, at=(0.004, 0, z - .035)); g += bx(.0, .30, -.012, -.009, z - .018, z + .018, R_, .001) + bx(.0, .30, .009, .012, z - .018, z + .018, R_, .001); g += plate(foil(3, .04, 5, 0), .003, R_).stand().mv(.315, -.009, z)
    P.col(0, w, -.03, .03, 0, 2.1); P.note = {'hinge': 'origin on the hinge line at floor level, leaf extends along +X; 1.10 x 2.30 m, mirror it for a pair'}


@prop('offering_bowl', C, dirt=.5, wear=.4, floor_dirt=0)
def offering_bowl(P):
    g = P.g; f = lambda t, z, r: r * (1 + .014 * cos(4 * t) + (.03 * abs(cos(8 * t)) if .05 < z < .10 else 0))
    g += lathe(prof([('p', .062), ('l', .064, .006), ('c', .036, .020), ('b', .034, .007, .012), ('c', .085, .018), ('v', [(.125, .028), (.142, .034)]), ('b', .142, .006, .012), ('l', .138, .002), ('l', .130, -.012), ('v', [(.112, -.030), (.070, -.020), (0, -.006)])]), B, 40, rfn=f, caps=(True, False))
    a = grid(26, 7, lambda u, v: ((lambda r, t: (r * cos(t), r * sin(t), .096 + .012 * (1 - r / .118) + .004 * noise.noise((r * 30 * cos(t), r * 30 * sin(t), 0))))(.123 * v, tau * u)), 'concrete_damp'); a = a if a.normals()[:, 2].mean() > 0 else a.flip(); g += a
    rn = random.Random(3)
    for i in range(7): t = rn.random() * tau; r = rn.uniform(.02, .09); g += lathe([(.0095, 0), (.0100, .0006), (.0100, .0013), (.0092, .0018)], B if i % 3 else 'iron_rust', 14).rot('X', rn.uniform(-25, 25)).rot('Y', rn.uniform(-20, 20)).mv(r * cos(t), r * sin(t), .108)
    for i in range(6): t = rn.random() * tau; r = rn.uniform(.02, .10); g += dead_leaf(rn.uniform(.03, .05), i).rot('Z', rn.uniform(0, 360)).mv(r * cos(t), r * sin(t), .114)
    b = dead_bloom(.034, 3, 'leather_old'); g += b.rot('X', 35).mv(.035, -.02, .108); g += tube([(.035, -.02, .110), (.09, .03, .125), (.15, .06, .138)], .0022, 'timber_rot', 5, smooth=3)
    c, w = candle(.012, .035, 14, 8, 5, seed=2); g += wax_pool(.024, .006, 2).mv(-.045, .025, .104) + c.mv(-.045, .025, .104)


def rock(r, seed, mat='stone_wall', sq=(1, .8, .6)):
    """Broken block: bevelled convex hull of jittered box corners."""
    rn = random.Random(seed); bm = bmesh.new()
    for i in range(12):
        p = Vector((rn.uniform(-1, 1), rn.uniform(-1, 1), rn.uniform(-1, 1))); k = max(abs(c) for c in p); p = p / k * rn.uniform(.8, 1); bm.verts.new((p.x * r * sq[0], p.y * r * sq[1], p.z * r * sq[2]))
    bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bmesh.ops.dissolve_limit(bm, angle_limit=.30, verts=bm.verts, edges=bm.edges)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r * .07, segments=1, affect='EDGES', profile=.5, clamp_overlap=True); bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > r * .55], cuts=1, use_grid_fill=False); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('r'); bm.to_mesh(me); bm.free(); g = from_mesh(me, mat); bpy.data.meshes.remove(me)
    g.v = np.array([Vector(p) + Vector(p).normalized() * noise.noise(Vector(p) * (3 / r) + Vector((seed, 0, 0))) * r * .07 for p in g.v]); return g.rot('X', rn.uniform(-40, 40)).rot('Y', rn.uniform(-40, 40)).rot('Z', rn.uniform(0, 360))


@prop('stone_rubble_pile', C, dirt=.55, wear=.45, wet=.25, angle=30)
def stone_rubble_pile(P):
    g = P.g; rn = random.Random(12); hf = lambda x, y: .30 * math.exp(-((x / .42) ** 2 + ((y - .08) / .34) ** 2)) - .02
    def du(u, v):   # irregular skirt of dust that dies into the floor
        t = tau * u; q = v ** .8 * (.72 + .13 * sin(2 * t + 1) + .09 * sin(3 * t) + .06 * sin(7 * t + 2)); x, y = q * cos(t), q * sin(t) * .82
        return (x, y, (max(.004, hf(x, y) + .012) + .022 * abs(noise.noise((x * 9, y * 9, 2)))) * (1 - v ** 6) - .004 * v ** 6)
    d = grid(36, 9, du, 'concrete_damp'); d = d if d.normals()[:, 2].mean() > 0 else d.flip(); d.box_uv(1); g += d
    pl = [(.25, .0, .05, (1, .75, .5)), (.21, -.28, .12, (1, .8, .55)), (.20, .30, .10, (1, .7, .6)), (.17, .05, -.26, (1, .8, .6)), (.18, -.10, .28, (1, .8, .6)), (.14, .32, -.18, (1, .8, .7)), (.13, -.36, -.16, (1, .9, .6))]
    for i, (r, x, y, sq) in enumerate(pl): g += rock(r, i + 3, 'stone_wall' if i % 3 else S, sq).mv(x, y, hf(x, y) + r * .10)
    for i in range(24):
        a = rn.random() * tau; q = rn.uniform(.25, .72); r = rn.uniform(.025, .075); x, y = q * cos(a), q * sin(a) * .8; g += rock(r, i + 30, rn.choice(('stone_wall', 'stone_wall', S))).mv(x, y, max(0, hf(x, y)) + r * .35)
    c = plinth_piece(); g += c.rot('X', 62).rot('Z', 35).mv(.20, -.13, .33)      # a broken moulded piece
    P.col(-.45, .45, -.32, .42, 0, .28); P.col(-.25, .25, -.15, .25, .28, .45)


def plinth_piece():
    f = lambda Q: np.maximum(np.minimum(s_box(Q, (0, 0, 0), (.17, .06, .05), .008), s_box(Q, (0, -.02, .02), (.17, .06, .018), .008)), (Q[:, 0] * .8 + Q[:, 2] * .35 + Q[:, 1] * .3 - .10 + .03 * vnoise(Q, 16, 2)))
    return sdf_geo(f, (-.2, -.1, -.08), (.2, .1, .08), .009, S, 700)


@prop('wreath_dead', C, 'wall', dirt=.5, wear=.2, angle=60)
def wreath_dead(P):
    g = Geo(); rn = random.Random(21); Rr = .205
    for k in range(6):
        ph = k * 1.05; pts = [((Rr + .020 * cos(5 * a + ph)) * cos(a), (Rr + .020 * cos(5 * a + ph)) * sin(a), .035 + .018 * sin(5 * a + ph)) for a in np.linspace(0, tau, 44, endpoint=False)]; g += tube(pts, .0055, 'timber_rot', 5, closed=True)
    for i in range(86):
        a = i / 86 * tau + rn.uniform(-.05, .05)
        if 1.35 < a < 1.62 and rn.random() < .6: continue
        l = dead_leaf(rn.uniform(.075, .125), i, 'timber_rot' if rn.random() < .7 else 'leather_old'); l.rot('X', rn.uniform(5, 55)).rot('Z', math.degrees(a) + rn.uniform(-30, 5) + (0 if i % 3 else -45)); r = Rr + rn.uniform(-.040, .040); g += l.mv(r * cos(a), r * sin(a), .045 + rn.uniform(-.015, .022))
    for i, a in enumerate((225, 243, 262, 281, 300, 318)): g += dead_bloom(rn.uniform(.034, .048), i, 'paper_old' if i % 2 else 'leather_old', 10).rot('X', rn.uniform(-20, 20)).rot('Y', rn.uniform(-20, 20)).mv(Rr * cos(radians(a)), Rr * sin(radians(a)), .068)
    for i in range(12): a = rn.random() * tau; g += tube([(Rr * cos(a), Rr * sin(a), .04), ((Rr + .05) * cos(a + .2), (Rr + .05) * sin(a + .2), .05), ((Rr + rn.uniform(.07, .11)) * cos(a + .35), (Rr + .09) * sin(a + .35), .045)], [.003, .002, .001], 'timber_rot', 4, smooth=2)
    # black ribbon with a tired bow
    for s in (-1, 1):
        g += shell(grid(3, 12, lambda u, v: (s * (.012 + .085 * sin(pi * v) ** .8), -Rr - .01 + (.040 * sin(tau * v)) - .015 * sin(pi * v) + (u - .5) * .002, .078 + (u - .5) * .040 + .010 * sin(pi * v)), V), .0014)
        g += shell(grid(3, 12, lambda u, v: (s * (.008 + .060 * v + .010 * sin(v * 7)) + (u - .5) * .038, -Rr - .015 - v * (.24 if s > 0 else .20) + (abs(u - .5) * .03 if v > .99 else 0), .082 - .055 * v + .008 * sin(v * 9 + u * 2)), V), .0014)
    g += ball(.017, V, 10, at=(0, -Rr - .010, .082), sz=.8); P.g += g.stand(); P.note = {'use': 'hangs on a wall or lies flat when rotated -90 degrees about X'}


@prop('bier_cloth', C, dirt=.4, wear=0, angle=180, floor_dirt=.5)
def bier_cloth(P):
    L, w, h = 1.92, .62, .66; nx, ny = 84, 52; cw, cd = 2.86, 1.72
    col = bx(-L / 2, L / 2, -w / 2, w / 2, 0, h, W, .02)
    sh = grid(nx, ny, lambda u, v: ((u - .5) * cw + .05, (v - .5) * cd - .02, h + .03 + .003 * sin(u * 41) * sin(v * 29)), V)
    fl = bx(-3, 3, -3, 3, -.2, 0, W, .01)
    c = cloth(sh, [col, fl], 110, quality=8, bend=.6, tension=18, mass=.45, thick=.008, friction=40, air=1.2); c = smooth_hem(relax(c, 2, .4), 5)
    n = 0
    for j in range(ny):
        for i in range(nx):
            e = min(i, j, nx - 1 - i, ny - 1 - j)
            if e == 0 or e == 3: c.m[n] = 'gold_leaf'
            n += 1
    P.g += shell(c, .004)
    for sx in (-1, 1):
        for sy in (-1, 1): P.g += cbx(.06, .06, h - .02, 'timber_rot', .004, (sx * (L / 2 - .10), sy * (w / 2 - .06), 0))
    P.g.v[:, 2] = np.maximum(P.g.v[:, 2], 0); P.col(-L / 2, L / 2, -w / 2, w / 2, 0, h + .02); P.note = {'top_height': round(h + .01, 3), 'fits': 'sized to replace or cover coffin_bier; coffin_oak stands on it at this height'}


@prop('curtain_mourning', C, dirt=.4, wear=0, angle=180, floor_dirt=.5)
def curtain_mourning(P):
    g = P.g; H = 2.62; nx, ny = 56, 36; W0 = 1.75; Wg = .86
    fl = bx(-3, 3, -2, 2, -.2, 0, W, .01)
    def pin(x, y, z): return 1.0 if z > H - .03 else 0
    out = Geo()
    for s in (-1, 1):
        k = 9 if s < 0 else 8
        sh = grid(nx, ny, lambda u, v: (lambda z: (s * (.02 + u * W0), .035 * sin(u * k * tau) + .004 * sin(u * 57 + v * 11) - max(0, .012 - z), max(.012, z)))(H - (1 - v) * (H + .05)), V, flip=s < 0)
        def mv_(x, y, z): u = (abs(x) - .02) / W0; return Vector((s * (.03 + u * Wg), .062 * sin(u * k * tau) , z)) if z > H - .03 else Vector((x, y, z))
        c = cloth(sh, fl, 120, pin=pin, quality=8, bend=.8, tension=18, mass=.45, thick=.007, friction=30, move=mv_, air=1.5); c = smooth_hem(c, 3)
        n = 0
        for j in range(ny):
            for i in range(nx):
                if (i == 0) or (j == 2): c.m[n] = 'gold_leaf' if j == 2 else V
                n += 1
        g += shell(c, .004)
        for i in range(k + 1): u = (i + .25) / (k + .3); g += torus(.028, .0030, B, 16, 5).rot('Y', 90).mv(s * (.03 + u * Wg), 0, H + .010) + tube([(s * (.03 + u * Wg), 0, H - .018), (s * (.03 + u * Wg), .03, H - .03)], .002, B, 4)
    r = lathe(prof([('p', .013), ('l', .013, 2.0)]), B, 12).rot('Y', 90).mv(-1.0, 0, H + .030); g += r
    for s in (-1, 1): g += lathe(prof([('p', .014), ('b', .014, .010, .016), ('l', .010, .006), ('v', [(.030, .03), (.026, .03), (.008, .035), (0, .015)])]), B, 14).rot('Y', 90 * s).mv(s * 1.0, 0, H + .030); g += tube([(s * .95, .0, H + .030), (s * .95, .06, H + .025), (s * .95, .10, H - .01)], .009, B, 7, smooth=3) + lathe([(.03, 0), (.03, .006), (.02, .010)], B, 14).rot('X', 90).mv(s * .95, .112, H - .01)
    P.note = {'width_total': 2.13, 'rod_height': H + .03, 'gap': 'pair meets in the middle; each half gathered to about 0.86 m'}; P.col(-.92, .92, -.06, .06, 0, H)


def cheval_glass(w, h):
    return [(a, b - h / 2) for a, b in lancet(w, h, 0, 0, 10, .85)]


@prop('mirror_large', C, dirt=.4, wear=.45)
def mirror_large(P):
    g = P.g; w, h = .62, 1.42; zc = .98; o = cheval_glass(w, h); M_ = 'wood_panel'; f = Geo()
    f += sweep(o, [(-.012, .004), (-.012, .014), (-.004, .020), (.006, .020), (.014, .030), (.030, .034), (.044, .028), (.048, .016), (.048, -.014)], M_, back=.0); f += plate([(a * 1.03, b * 1.015) for a, b in o], .008, 'timber_rot').mv(z=-.014); f += plate(o, .002, 'engraving_dark').mv(z=-.004)
    f += rosette(.030, .02, M_, 8, at=(0, h / 2 + .045, .018)) + leaf(.13, .055, M_, .25).rot('Z', 125).mv(-.01, h / 2 + .045, .020) + leaf(.13, .055, M_, .25).rot('Z', -125).mv(.01, h / 2 + .045, .020) + leaf(.10, .07, M_, .3).mv(0, h / 2 + .05, .010)
    tl = -7; g += f.stand().rot('X', tl).mv(0, 0, zc)
    gl = plate([(a * .985, b * .99) for a, b in o], .003, 'glass_clear', .0008).mv(z=.004); P.sub('glass', gl.stand().rot('X', tl).mv(0, 0, zc), (0, 0, zc), 'separate pane; tilted %d degrees with the frame' % tl)
    for s in (-1, 1):
        x = s * (w / 2 + .085)
        g += lathe(prof([('p', .020), ('b', .020, .010, .02), ('l', .018, .01), ('v', [(.026, .12), (.017, .16), (.022, .10)]), ('b', .020, .010, .018), ('l', .018, .06), ('b', .020, .012, .02), ('v', [(.024, .10), (.015, .22), (.019, .08)]), ('b', .016, .010, .018), ('l', .013, .012), ('v', [(.026, .04), (.010, .05), (0, .02)])]), M_, 14, at=(x, 0, .14))
        q = plate(spline([(.0, .20), (.035, .19), (.09, .12), (.17, .05), (.235, .035), (.25, .012), (.235, 0), (.18, .004), (.10, .05), (.04, .085), (0, .09)], 4), .034, M_, .006).mv(z=-.017).rot('X', 90)
        g += q.copy().rot('Z', -90).mv(x, 0, 0) + q.rot('Z', 90).mv(x, 0, 0); g += lathe(prof([('p', .008), ('l', .008, .045), ('b', .012, .008, .01), ('l', .018, .003), ('l', .012, .010)]), B, 14).rot('Y', 90 * s).mv(s * (w / 2 + .035), 0, zc)
    g += lathe(prof([('p', .012), ('v', [(.020, .2), (.030, .17), (.020, .17), (.012, .2)])]), M_, 12).rot('Y', 90).mv(-.37, 0, .22)
    P.col(-.42, .42, -.10, .10, .0, 1.75); P.note = {'glass_plane': 'director can put a mirror/viewport material on "glass"; the board behind it is engraving_dark'}


@prop('mirror_wall', C, 'wall', dirt=.5, wear=.4, angle=50)
def mirror_wall(P):
    w, h = .56, .80; o = [(w / 2 * cos(a), h / 2 * sin(a)) for a in np.linspace(0, tau, 56, endpoint=False)]; G = 'gold_leaf'; d = .012
    md = carve('leaf', .070, .010, {5, 6, 7}); f = sweep(dens(o, .012, True), [(-.012, d + .004), (-.006, d + .010), (.004, d + .008), (.014, d + .016), (.030, d + .030), (.048, d + .032), (.060, d + .018), (.066, d + .014), (.066, 0)], G, mod=md, back=.004)
    f += plate(o, .004, 'engraving_dark').mv(z=.004)
    for a in (90, 270, 0, 180):
        x, y = (w / 2 + .036) * cos(radians(a)), (h / 2 + .036) * sin(radians(a)); c = rosette(.026, .020, G, 8, at=(0, 0, .020))
        for r_, l in ((62, .13), (-62, .13), (25, .10), (-25, .10), (0, .09)): c += leaf(l, .050, G, .3, 4, 4, 8).rot('Z', r_)
        c.rot('Z', a - 90); f += c.mv(x, y, d + .010)
    P.g += f.stand(); P.sub('glass', plate([(a * .99, b * .99) for a, b in o], .003, 'glass_clear', .0008).mv(z=.011).stand(), (0, -.012, 0), 'separate pane')


@prop('prayer_kneeler', C, dirt=.45, wear=.65)
def prayer_kneeler(P):
    g = P.g; w = .60
    side = spline([(-.27, 0), (-.27, .055), (-.25, .10), (-.10, .13), (.02, .20), (.055, .40), (.045, .62), (-.02, .74), (-.055, .80), (-.04, .835)], 4).tolist() + spline([(.10, .90), (.215, .90), (.225, .80), (.20, .5), (.225, .10), (.235, 0)], 3).tolist()
    for s in (-1, 1): g += plate([side, foil(4, .045, 6, 45, (.120, .74)), cusped(.075, .34, .130, .24, 4)], .034, W, .005).mv(z=-.017).stand().rot('Z', 90).mv(s * (w / 2 - .017))
    g += bx(-w / 2 + .03, w / 2 - .03, -.235, .20, .095, .118, W, .004, 0); g += bx(-w / 2 + .034, w / 2 - .034, -.262, -.242, .02, .118, W, .003, 0); g += cushion(w - .085, .27, .075, V, .014, 14, seed=6, tuft=[(-.14, 0), (0, 0), (.14, 0)]).mv(0, -.105, .112)
    bk = plate(tracery(w - .068, .62, 4, .05, .026), .018, W, .004) + bx(-w / 2 + .034, w / 2 - .034, .0, .62, -.008, .001, 'wood_panel', 0, 1); g += bk.stand().mv(0, .165, .20)
    a = 17; t = bx(-w / 2 - .02, w / 2 + .02, -.15, .16, 0, .024, W, .007, 0) + bx(-w / 2 - .015, w / 2 + .015, -.15, -.132, .022, .040, W, .004, 0); g += t.rot('X', a).mv(0, .075, .862)
    from documents import book
    g += book(.13, .19, .030, 'leather_old', 3, 3).rot('Z', 86).mv(.03, .02, .0245).rot('X', a).mv(0, .075, .862)
    P.col(-w / 2, w / 2, -.27, .22, 0, .19); P.col(-w / 2, w / 2, -.07, .23, .19, .92)


if __name__ == '__main__': main(C)
