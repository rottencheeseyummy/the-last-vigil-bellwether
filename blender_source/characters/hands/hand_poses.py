"""Hold definitions, automatic finger wrapping against the real relic meshes, and animation timelines.
Everything is expressed in camera space, Blender axes: +X right, +Y forward (Godot -Z), +Z up, metres."""
import os, sys, json, math, numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from handrig import *
REL = os.path.normpath(HERE + '/../../relics'); C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])   # Blender -> Godot
D = np.load(HERE + '/hand_mesh.npz'); V0 = D['V'] / 1000; F0 = D['F']; BN = ['arm'] + [str(b) for b in D['bones']]
_w = D['W']; _y = D['V'][:, 1]; _t = np.clip((14 - _y) / 32, 0, 1); _t = _t * _t * (3 - 2 * _t); W0 = np.c_[_w[:, 0] * _t, _w]; W0[:, 1] *= 1 - _t      # wrist blend hand -> forearm
RR, LEN = skeleton(HERE + '/skeleton.json'); RL = mirror(RR); REST_M = {'r': RR, 'l': RL}; MX = np.diag([-1, 1, 1, 1.0])
def basis(h1, h2, w1, w2):
    """rotation taking hand vectors h1,h2 to world w1,w2 (w1 exact)"""
    f = lambda a, b: np.array([unit(a), unit(np.cross(np.cross(a, b), a)), unit(np.cross(a, b))]).T
    return f(w1, w2) @ f(h1, h2).T
def M4(R, p): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p; return M
def hv(side, v): return np.array(v, float) * ([1, 1, 1] if side == 'r' else [-1, 1, 1])                                                             # canonical right-hand vector -> side
# ------------------------------------------------------------------ relic meshes
_cache = {}
def relic_mesh(name, only=None, near=None):
    k = (name, only)
    if k not in _cache:
        with bpy.data.libraries.load(f'{REL}/{name}.blend') as (a, b): b.objects = [o for o in a.objects if only is None or o in only]
        VV, FF = [], []
        for o in b.objects:
            if o is None or o.type != 'MESH': continue
            p = np.eye(4); q = o
            while q: p = np.array(q.matrix_basis) @ p; q = q.parent
            v = np.array([x.co[:] for x in o.data.vertices]); b0 = len(VV); VV += (v @ p[:3, :3].T + p[:3, 3]).tolist(); FF += [[b0 + i for i in f.vertices] for f in o.data.polygons]
        for o in b.objects:
            if o: bpy.data.objects.remove(o)
        _cache[k] = (np.array(VV), FF)
    return _cache[k]
def proxy_box(s): h = np.array(s) / 2; v = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * h; return v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def proxy_ball(r, n=16):
    v = [(r * math.sin(math.pi * j / n) * math.cos(math.tau * i / n), r * math.sin(math.pi * j / n) * math.sin(math.tau * i / n), r * math.cos(math.pi * j / n)) for j in range(n + 1) for i in range(n)]; return np.array(v), [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(n) for i in range(n)]
def proxy_rod(r, L, ax=2, n=20):
    v = []
    for s in (-1, 1): v += [np.roll((r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), s * L / 2), ax + 1) for i in range(n)]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]; v = np.array(v); p = v[list(f[0])]; nn = np.cross(p[1] - p[0], p[2] - p[0]); return v, f if np.dot(nn, p.mean(0)) > 0 else [q[::-1] for q in f]
# ------------------------------------------------------------------ wrapping solver (always in right-hand space)
LIM = {'f': (88, 104, 66), 't': (30, 50, 62)}; dom = W0.argmax(1); OPEN = dict(thumb=(-6, -6, 0, -4, -4), index=(4, 8, 6, 0), middle=(4, 8, 6, 0), ring=(4, 8, 6, 0), little=(4, 8, 6, 0))
def sdist(bvh, P):
    out = np.full(len(P), .05)
    for i, p in enumerate(P):
        h = bvh.find_nearest(Vector(p), .05)
        if h[0] is not None: d = Vector(p) - h[0]; out[i] = math.copysign(d.length, d.dot(h[1]))
    return out
def wrap(mesh, Mh, start=None, tol=.0010, slide=True, thumb=None, order=(1.0, 1.05, .75), lim=None, palm_tol=.0008, max_slide=.03, step=1.6, gap=0):
    """mesh in relic space, Mh: relic -> right-hand space. returns finger pose and corrected Mh"""
    v, f = mesh; Mh = Mh.copy(); build = lambda: BVHTree.FromPolygons([Vector(p) for p in (v @ Mh[:3, :3].T + Mh[:3, 3])], f)
    if slide:                                          # push the object into the palm
        pv = V0[(dom == BN.index('hand')) & (V0[:, 2] < 0) & (V0[:, 1] > .035)]; Mh[2, 3] -= max_slide
        bv = build(); t = 0
        for _ in range(60):
            s = sdist(bv, pv + [0, 0, -t]).min()
            if s < -palm_tol: break
            t += max(.0004, s * .6)
        Mh[2, 3] += t - gap
    bv = build(); fp = {k: list(x) for k, x in {**OPEN, **(start or {})}.items()}; lim = {**{d: LIM['f'] for d in FINGERS}, **(lim or {})}
    for d in FINGERS:
        fr = [False] * 3; ix = [np.nonzero((dom == BN.index(f'{d}_{i+1}')))[0][::2] for i in range(3)]
        for _ in range(110):
            if all(fr): break
            for i in range(3):
                if not fr[i]:
                    fp[d][i] += step * order[i]
                    if fp[d][i] >= lim[d][i]: fp[d][i] = lim[d][i]; fr[i] = True
            Wm = fk(RR, np.eye(4), {**OPEN, **fp}, 'r')
            for i in (2, 1, 0):
                if len(ix[i]) and sdist(bv, skin(V0[ix[i]], W0[ix[i]], BN, RR, Wm)).min() < -tol:
                    for j in range(i + 1): fr[j] = True
    if thumb:                                          # thumb = dict(base=(flex,abd,twist,mcp,ip), rate=(..), lim=(..))
        Wf = fk(RR, np.eye(4), {**OPEN, **fp}, 'r'); PF = skin(V0, W0, BN, RR, Wf); fb = [BN.index(f'{d}_{i}') for d in ('index', 'middle') for i in (1, 2, 3)]; ff = [tuple(q) for q in F0.tolist() if all(dom[i] in fb for i in q)]; ov = v @ Mh[:3, :3].T + Mh[:3, 3]; bv = BVHTree.FromPolygons([Vector(p) for p in np.r_[ov, PF]], [tuple(q) for q in f] + ([tuple(len(ov) + i for i in q) for q in ff] if thumb.get('over', True) else []))
        t = list(thumb['base']); rate = thumb.get('rate', (0.5, 0, 0, 1.0, 1.0)); tl = thumb.get('lim', LIM['t']); fr = [rate[0] == 0, False, False]; ix = [np.nonzero(dom == BN.index(f'thumb_{i+1}'))[0][::2] for i in range(3)]; mp = (0, 3, 4)
        for _ in range(110):
            if all(fr): break
            for i in range(3):
                if not fr[i]:
                    t[mp[i]] += step * rate[mp[i]]
                    if t[mp[i]] >= tl[i]: t[mp[i]] = tl[i]; fr[i] = True
            Wm = fk(RR, np.eye(4), {**fp, 'thumb': t}, 'r')
            for i in (2, 1, 0):
                if sdist(bv, skin(V0[ix[i]], W0[ix[i]], BN, RR, Wm)).min() < -tol:
                    for j in range(i + 1): fr[j] = True
        fp['thumb'] = t
    return {k: tuple(round(float(a), 2) for a in x) for k, x in fp.items()}, Mh
# ------------------------------------------------------------------ states
class St:
    """pose of one arm: hand rotation, attach position, elbow, finger pose"""
    def __init__(s, R, p, elbow, fp): s.R, s.p, s.e, s.f = np.asarray(R, float), np.asarray(p, float), np.asarray(elbow, float), fp
    def mv(s, d=(0, 0, 0), rot_=None, e=(0, 0, 0), f=None):
        """offset copy; rot_ = list of (camera axis, degrees) about the grip"""
        R = s.R
        for ax, a in rot_ or (): R = rot(ax, a)[:3, :3] @ R
        return St(R, s.p + d, s.e + e, f or s.f)
def hand_world(st, side): g = REST_M[side]['attach'][:3, 3]; return M4(st.R, st.p - st.R @ g)
def solve(side, st):
    H = hand_world(st, side); w = H[:3, 3]; y = unit(w - st.e); A = frame(y, H[:3, 2], w - y * ELBOW); return fk(REST_M[side], H, st.f, side, A)
def wrist_angles(side, st):
    W = solve(side, st); r = np.linalg.inv(W['arm'])[:3, :3] @ W['hand'][:3, :3]; return round(math.degrees(math.asin(np.clip(r[2, 1], -1, 1)))), round(math.degrees(math.atan2(-r[0, 1], r[1, 1])))
HOLDS = {}
def hold(name, side, h1, w1, h2, w2, p, elbow, relic, Rrel, off=(0, 0, 0), only=None, mesh=None, fixed=False, **kw):
    """solve one hold. off: extra displacement of the relic origin in right-hand space (metres)"""
    R = basis(hv(side, h1), hv(side, h2), w1, w2); st = St(R, p, elbow, None); H = hand_world(st, side); ob = mesh if mesh is not None else relic_mesh(relic, only)
    Mw = M4(np.asarray(Rrel, float), p); Mh = np.linalg.inv(H) @ Mw                                         # relic -> hand
    if side == 'l': Mh = MX @ Mh; ob = (ob[0], [tuple(q[::-1]) for q in ob[1]])                             # solve mirrored
    Mh[:3, 3] += off; fp, Mh = wrap(ob, Mh, **kw)
    if side == 'l': Mh = MX @ Mh
    A = np.linalg.inv(REST_M[side]['attach']) @ Mh; st.f = fp
    if fixed: st.p = ((Mw @ np.linalg.inv(Mh)) @ REST_M[side]['attach'])[:3, 3]          # object stays put in the world, the hand moves to it
    HOLDS[name] = dict(side=side, st=st, relic=relic, A=A, ob=mesh); print('HOLD', name, 'wrist flex/dev', wrist_angles(side, st), {k: tuple(int(a) for a in v) for k, v in fp.items()}); return HOLDS[name]
def rx(*seq):
    R = np.eye(3)
    for ax, a in seq: R = rot(ax, a)[:3, :3] @ R
    return R
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); G = GRIP_UP; DOR = (0, 0, 1); DIS = (0, 1, 0)
ER, EL = np.array([.31, -.02, -.36]), np.array([-.31, -.02, -.36])
RELAX = dict(thumb=(4, 0, -4, 6, 10), index=(22, 30, 16, 0), middle=(28, 36, 18, 0), ring=(32, 40, 20, 0), little=(34, 40, 20, -2))
def mir(st):
    """mirror an arm pose to the other side"""
    m = np.array([-1, 1, 1.]); y, z = st.R[:, 1] * m, st.R[:, 2] * m; return St(np.array([np.cross(y, z), y, z]).T, st.p * m, st.e * m, st.f)
def hidden(side, st=None):
    s = 1 if side == 'r' else -1
    if st is None: R = basis(DIS, DOR, (-.25 * s, .9, .35), (.35 * s, -.2, .9)); return St(R, (.24 * s, .22, -.56), (.30 * s, -.10, -.72), RELAX)
    return st.mv((.05 * s, -.10, -.44), [(X, -28), (Y, 10 * s)], (.02 * s, -.06, -.30))
def define():
    th = lambda base, **k: dict(base=base, **k)
    # flashlight: diagonal power grip, thumb along the barrel towards the switch (left hand)
    yaw = rx((X, 2.5), (Z, 5)); fwd = yaw @ (0, 1, 0)
    hold('flashlight', 'r', (-.52, .855, 0), fwd, DOR, (.80, 0, -.52), (.170, .42, -.190), (.42, .00, -.42), 'flashlight', yaw @ rx((Y, -22)), off=(0, 0, 0), thumb=th((8, 2, -18, 2, 0), rate=(.35, 0, 0, .8, .5), lim=(24, 26, 24)), start=dict(index=(4, 8, 6, 2), little=(4, 8, 6, -8)))
    up = unit((-.14, -.34, .93)); br = basis(Z, X, up, X)
    hold('bell', 'r', G, up, DOR, (.86, .46, 0), (.145, .40, -.085), ER, 'relic_bell', br @ rx((Z, -58)), thumb=th((12, 8, -24, 4, 2), rate=(.45, 0, 0, 1, 1.1)), start=dict(index=(4, 8, 6, 2), little=(4, 8, 6, -6)))
    up2 = unit((-.10, -.42, .90))
    hold('seal', 'r', G, up2, DOR, (.88, .42, 0), (.135, .375, -.105), ER, 'relic_seal', basis(Z, X, up2, X) @ rx((Z, -12)), thumb=th((14, -8, -22, 4, 2), rate=(.45, 0, 0, 1, 1.1)), start=dict(index=(4, 8, 6, 2), little=(4, 8, 6, -6)))
    # hanging relics hook over the finger roots
    tl = unit((-.95, .16, .16)); EH = np.array([.40, .10, -.50])
    hold('censer', 'r', G, tl, DOR, (.18, -.62, .74), (.105, .43, .040), EH, 'relic_censer', rx((Z, -13)), off=(0, .021, -.004), slide=False, thumb=th((12, 6, -22, 8, 6), rate=(.5, 0, 0, 1, 1)), order=(1, 1.3, .8), start=dict(index=(10, 14, 6, 3), little=(18, 20, 10, -6)), lim=dict(ring=(80, 88, 48), little=(84, 90, 48)))
    hold('lantern', 'r', G, tl, DOR, (.18, -.62, .74), (.130, .48, .060), EH, 'relic_lantern', rx((Z, -13)), off=(-.003, .010, 0), thumb=th((12, 6, -22, 8, 6), rate=(.5, 0, 0, 1, 1)), order=(1, 1.15, .8), start=dict(little=(6, 10, 6, -6)))
    # ledger lies open on the left palm, right hand steadies the page block
    n = unit((0, -.70, .71)); bp = np.array([-.005, .44, -.150]); BR = np.array([X, -n, np.cross(X, -n)]).T; BOOK = M4(BR, bp - 0 * n)
    vis = open_book(); u = BR[:, 2]
    hL = hold('ledger', 'l', DOR, -n, DIS, .52 * np.array(X) + .85 * u, bp - n * .012 - u * .035, (-.30, .04, -.42), 'relic_ledger', BR, off=(0, 0, 0), mesh=vis, thumb=th((-14, -16, 0, -6, -6), rate=(0, 0, 0, .4, .4), lim=(0, 14, 14)), start={d: (-14, 2, 1, s) for d, s in zip(FINGERS, (2, 0, -2, -5))}, max_slide=.045)
    H = hand_world(hL['st'], 'l'); BW = H @ RL['attach'] @ hL['A']; hL['world'] = BW
    pr = BW[:3, 3] + BR @ np.array([.146, -.012, .002])
    hold('ledger_r', 'r', DOR, -n, DIS, -.88 * np.array(X) + .42 * u, pr + BR @ np.array([.012, .014, 0]), (.40, .10, -.36), None, np.eye(3), mesh=(np.c_[vis[0], np.ones(len(vis[0]))] @ (np.linalg.inv(M4(np.eye(3), pr + BR @ np.array([.012, .014, 0]))) @ BW).T[:, :3], vis[1]), fixed=True, slide=True, max_slide=.02, thumb=th((-4, 0, -8, 0, 0), rate=(.8, 0, 0, .7, .6), lim=(34, 30, 40)), start={d: (2, 4, 3, s) for d, s in zip(FINGERS, (2, 0, -2, -5))}, lim={d: (44, 40, 24) for d in FINGERS})
    thumb_over('ledger_r', (BW @ np.array([.186, -.0245, 0, 1]))[:3], n, -np.array(X), reach=.016)
    # writing hand
    pen_pose(BW, BR, n)
    # reading: a sheet or thin book between thumb and fingers of both hands
    c = np.array([0, .385, -.085]); n = unit((0, -.92, .39)); PR = np.array([X, -n, np.cross(X, -n)]).T; sheet = proxy_box((.21, .004, .28)); HOLDS['document'] = dict(world=M4(PR, c)); u = PR[:, 2]
    for s, sg in (('l', -1), ('r', 1)):
        p = c + PR @ np.array([sg * .070, .016, -.040]); hold('read_' + s, s, DOR, -n, DIS, -.62 * sg * np.array(X) + .78 * u, p, (.30 * sg, .10, -.44), None, np.eye(3), mesh=(np.c_[sheet[0], np.ones(8)] @ (np.linalg.inv(M4(np.eye(3), p)) @ M4(PR, c)).T[:, :3], sheet[1]), fixed=True, max_slide=.02, gap=.011, thumb=th((-2, -14, -6, 0, 0), rate=(1.0, 0, 0, .7, .5), lim=(34, 30, 34)), start={d: (6, 6, 4, q) for d, q in zip(FINGERS, (3, 0, -3, -7))}, lim={d: (46, 40, 24) for d in FINGERS})
        behind_slab('read_' + s, c + PR @ np.array([0, .002, 0]), -n)
        thumb_over('read_' + s, c + PR @ np.array([sg * .105, -.002, -.02]), n, -sg * np.array(X))
    # small object resting in the half-closed, upturned hand
    hold('inspect', 'r', DOR, unit((.30, .30, -.90)), DIS, unit((-.55, .80, .25)), (.060, .36, -.105), ER, None, np.eye(3), mesh=proxy_ball(.026), off=(0, .022, 0), max_slide=.03, thumb=th((2, -10, -10, 0, 0), rate=(.8, 0, 0, .8, .8), lim=(30, 34, 40)), start=dict(index=(8, 14, 8, 2)))
    hold('lever', 'r', G, unit((-.97, .1, .12)), DOR, unit((.05, -.45, .9)), (.10, .56, .04), ER, None, np.eye(3), mesh=proxy_rod(.0135, .16, 0), thumb=th((12, 6, -22, 6, 4), rate=(.5, 0, 0, 1, 1)))
    for h in HOLDS.values():
        if 'A' in h: h['T'] = h['A'] @ np.linalg.inv(C)
    return HOLDS
def open_book():
    """the ledger as delivered: open"""
    return relic_mesh('relic_ledger', ('relic_ledger', 'cover_front', 'spine'))
def pads(fp, W=None):
    """finger-pad points of index, middle and thumb in right-hand space"""
    W = W or fk(RR, np.eye(4), fp, 'r'); f = lambda b, y, z: (W[b] @ np.array([0, y, z, 1]))[:3]; return f('index_3', .0150, -.0078), f('middle_3', .0120, -.0040), f('thumb_3', .0190, -.0090), W
def pen_pose(BW, BR, n):
    """dynamic tripod: search the thumb so its pad meets the index pad across the pen"""
    rng = np.random.default_rng(3); base = dict(index=(46, 42, 12, 3), middle=(56, 58, 22, 1), ring=(66, 72, 30, -1), little=(70, 72, 30, -5)); best = (9, None)
    for k in range(1500):
        t = (rng.uniform(4, 34), rng.uniform(-22, 10), rng.uniform(-40, 0), rng.uniform(0, 45), rng.uniform(0, 45)); i, m, th, W = pads({**base, 'thumb': t}); d = np.linalg.norm(th - i); face = np.dot((W['thumb_3'][:3, 2]), unit(th - i)); c = abs(d - .0085) * 100 + .25 * (1 - face) + .002 * (abs(t[3] - 15) + abs(t[4] - 15)) * .3
        if c < best[0]: best = (c, t)
    fp = {**base, 'thumb': best[1]}; i, m, th, W = pads(fp); pinch = .5 * (i + th); web = W['index_1'][:3, 3] + np.array([-.012, .006, .016]); ax = unit(web - pinch)              # shaft leans on the index knuckle
    # hand: pen shaft in camera space leans back towards the writer; outer edge of the hand on the page
    page_pt = BW @ np.array([.080, -.0235, -.005, 1]); nib = page_pt[:3]; shaft = unit(.74 * n + np.array([.46, 0, 0]) + BR[:, 2] * -.48); Rh = basis(ax, (0, 0, 1), shaft, unit(.55 * n + np.array([.50, 0, 0]) + .55 * BR[:, 2])); pw = nib + shaft * .040; H = M4(Rh, pw - Rh @ pinch); g = RR['attach'][:3, 3]; st = St(Rh, (H @ np.r_[g, 1])[:3], (.36, .06, -.38), fp)
    Pr = M4(basis(Z, Y, shaft, -n), pw); A = np.linalg.inv(H @ RR['attach']) @ Pr; HOLDS['pen'] = dict(side='r', st=st, relic='relic_pen', A=A); print('PEN cost', round(best[0], 3), 'wrist', wrist_angles('r', st))
def thumb_over(name, p0, nf, w, reach=.024, seed=4, n=2600):
    """place the thumb on the front of a flat slab held in the hand: p0 = point on the front edge, nf = front normal, w = inward direction (all camera space)"""
    h = HOLDS[name]; sd = h['side']; H = hand_world(h['st'], sd); inv = np.linalg.inv(H); q = lambda v, k: (inv @ np.r_[v, k])[:3] * ([1, 1, 1] if sd == 'r' else [-1, 1, 1]); p0, nf, w = q(p0, 1), q(nf, 0), q(w, 0)
    ix = np.nonzero(np.isin(dom, [BN.index(f'thumb_{i}') for i in (2, 3)]))[0][::4]; rng = np.random.default_rng(seed); best = (1e9, None); fp = dict(h['st'].f); Vt, Wt = V0[ix], W0[ix]; lo, hi = np.array([-22, -34, -72, -4, -6.]), np.array([48, 30, 12, 48, 55.])
    for k in range(n):
        t = rng.uniform(lo, hi) if k < n * .5 else np.clip(best[1] + rng.normal(0, 1, 5) * (hi - lo) * .10 * (1 - k / n) * 2, lo, hi); W = fk(RR, np.eye(4), {**fp, 'thumb': t}, 'r'); pad = (W['thumb_3'] @ np.array([0, .0170, -.0088, 1]))[:3]; P_ = skin(Vt, Wt, BN, RR, W) - p0; s, i_ = P_ @ nf, P_ @ w; pen = np.clip(-.0008 - s[i_ > 0], 0, .02).sum()
        c = 60 * abs((pad - p0) @ nf) * 10 + 25 * abs((pad - p0) @ w - reach) * 4 + 300 * pen + .25 * max(0, .45 - W['thumb_3'][:3, 2] @ nf) * 10 + .00030 * ((t - [4, 0, -12, 10, 14]) ** 2 * [1, 1, .4, .6, .5]).sum()
        if c < best[0]: best = (c, t)
    h['st'].f = {**fp, 'thumb': tuple(round(float(x), 2) for x in best[1])}; W = fk(RR, np.eye(4), h['st'].f, 'r'); pad = (W['thumb_3'] @ np.array([0, .0170, -.0088, 1]))[:3]; print('THUMB', name, round(best[0], 3), h['st'].f['thumb'], 'pad above page mm', round(1000 * (pad - p0) @ nf, 1), 'inside mm', round(1000 * (pad - p0) @ w, 1), 'facing', round(W['thumb_3'][:3, 2] @ nf, 2))
def behind_slab(name, p0, nb, gap=.0006):
    """lay the fingers flat on the back of a sheet: p0 = point on the back face, nb = its outward normal (camera space).  Each finger gets the largest flexion that keeps it out of the sheet"""
    h = HOLDS[name]; sd = h['side']; H = hand_world(h['st'], sd); inv = np.linalg.inv(H); q = lambda v, k: (inv @ np.r_[v, k])[:3] * ([1, 1, 1] if sd == 'r' else [-1, 1, 1]); p0, nb = q(p0, 1), q(nb, 0); fp = dict(h['st'].f)
    for d in FINGERS:
        ix = np.nonzero(np.isin(dom, [BN.index(f'{d}_{i}') for i in (1, 2, 3)]))[0]; spread = fp[d][3]
        for m in np.arange(40, -26, -.5):
            t = (m, 5 + max(0, m) * .5, 4 + max(0, m) * .3, spread); W = fk(RR, np.eye(4), {**fp, d: t}, 'r'); s = (skin(V0[ix], W0[ix], BN, RR, W) - p0) @ nb
            if s.min() >= gap: break
        fp[d] = t; print('BEHIND', name, d, tuple(round(float(a), 1) for a in t), 'closest mm', round(1000 * s.min(), 1))
    h['st'].f = fp
# ------------------------------------------------------------------ animation
def pchip(x, y, q):
    x = np.asarray(x, float); y = np.asarray(y, float); h = np.diff(x); d = np.diff(y, axis=0) / h.reshape(-1, *[1] * (y.ndim - 1)); m = np.zeros_like(y)
    for i in range(1, len(x) - 1): a, b = d[i - 1], d[i]; w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = np.where(a * b > 0, (w1 + w2) / (w1 / np.where(a == 0, 1, a) + w2 / np.where(b == 0, 1, b)), 0)
    i = np.clip(np.searchsorted(x, q, side='right') - 1, 0, len(x) - 2); t = ((q - x[i]) / h[i]).reshape(-1, *[1] * (y.ndim - 1)); H = h[i].reshape(t.shape); return (2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * H * m[i] + (-2 * t ** 3 + 3 * t ** 2) * y[i + 1] + (t ** 3 - t ** 2) * H * m[i + 1]
def r2q(R): 
    from mathutils import Matrix
    return np.array(Matrix(R.tolist()).to_quaternion())
def q2r(q):
    from mathutils import Quaternion
    return np.array(Quaternion(q / np.linalg.norm(q)).to_matrix())
def track(keys, n):
    """keys: [(t, St)] -> n sampled St at 30 fps"""
    if len(keys) == 1: return [keys[0][1]] * n
    t = [k[0] for k in keys]; q = np.arange(n) / 30.0; q = np.clip(q, t[0], t[-1]); P = pchip(t, [k[1].p for k in keys], q); E = pchip(t, [k[1].e for k in keys], q); Q = [r2q(k[1].R) for k in keys]
    for i in range(1, len(Q)):
        if np.dot(Q[i], Q[i - 1]) < 0: Q[i] = -Q[i]
    Q = pchip(t, Q, q); names = ['thumb'] + FINGERS; pad = lambda f: np.concatenate([np.r_[np.array(f[k], float), np.zeros(5 - len(f[k]))] for k in names]); Fg = pchip(t, [pad(k[1].f) for k in keys], q); return [St(q2r(Q[i]), P[i], E[i], {k: tuple(Fg[i][5 * j:5 * j + 5]) for j, k in enumerate(names)}) for i in range(n)]
def live(sts, amp=1.0, seed=0, loop=True):
    """breathing, micro sway and finger tension; periodic so idles loop and start exactly on the hold pose"""
    n = len(sts); out = []; rg = np.random.default_rng(seed); ph = rg.uniform(.6, 1.4, 12) * rg.choice([-1, 1], 12)
    for i, s in enumerate(sts):
        w = 2 * math.pi * i / max(n - 1, 1); a = math.sin(w); b = math.sin(2 * w); c = math.sin(3 * w); d = np.array([.0014 * ph[0] * a + .0006 * b, .0012 * ph[1] * b, .0036 * a + .0008 * ph[2] * b + .0004 * c]) * amp
        r = [(X, amp * (.75 * a + .22 * ph[3] * c)), (Y, amp * (.45 * ph[4] * a + .22 * b)), (Z, amp * (.35 * ph[5] * b + .18 * c))]; f = {k: tuple(np.array(v, float) + (np.array([.5, .8, .5, 0, 0] if len(v) == 5 else [.5, .8, .5, 0]) * amp * math.sin(w * (1 + j % 2)) * ph[6 + j] if k != 'thumb' else np.array([.4, 0, 0, .5, .6]) * amp * a)) for j, (k, v) in enumerate(s.f.items())}; out.append(s.mv(d, r, d * .4, f))
    return out
def blendf(a, b, t): return {k: tuple(np.array(a[k][:4] if k != 'thumb' else a[k], float) * (1 - t) + np.array(b[k][:4] if k != 'thumb' else b[k], float) * t) for k in a}
def timelines():
    """name -> dict(len, r=[St], l=[St], loop, key, hands, extra)"""
    H = {k: v['st'] for k, v in HOLDS.items() if 'st' in v}; hr, hl = hidden('r'), hidden('l'); A = {}
    def put(name, T, r=None, l=None, loop=False, key=None, hands='', live_=0, **ex):
        n = round(T * 30) + 1; R_ = track(r, n) if r else [hr] * n; L_ = track(l, n) if l else [hl] * n
        if live_:
            if 'r' in hands: R_ = live(R_, live_, 1)
            if 'l' in hands: L_ = live(L_, live_, 2)
        A[name] = dict(n=n, r=R_, l=L_, loop=loop, key=key, hands=hands, **ex)
    ease = lambda st, side, f0=.45: hidden(side, st.mv(f=blendf(st.f, RELAX, f0)))
    put('idle_empty', 3.5, loop=True, live_=.5, hands='rl')
    f = H['flashlight']; hf = hidden('r', f); put('raise_flashlight', .8, r=[(0, hf), (.42, f.mv((.004, .012, .012), [(X, 5)])), (.62, f.mv((0, 0, -.003), [(X, -1.2)])), (.8, f)], hands='r', key=.42); put('idle_flashlight', 3.6, r=[(0, f)], loop=True, live_=1, hands='r')
    # --- single relics
    for nm in ('bell', 'censer', 'seal', 'lantern'):
        s = H[nm]; hd = hidden('r', s); put(nm + '_raise', .9, r=[(0, hd), (.48, s.mv((0, .010, .014), [(X, 6)])), (.70, s.mv((0, 0, -.004), [(X, -1.5)])), (.9, s)], hands='r', key=.48); put(nm + '_idle', 3.6, r=[(0, s)], loop=True, live_=1 if nm in ('bell', 'seal') else .8, hands='r')
    b = H['bell']; put('bell_ring', 2.0, r=[(0, b), (.24, b.mv((.015, -.035, .050), [(X, 24), (Y, 8)])), (.42, b.mv((-.012, .060, -.012), [(X, -34), (Y, -6)])), (.60, b.mv((.004, .010, .022), [(X, 12), (Y, 4)])), (.80, b.mv((-.006, .046, -.004), [(X, -26), (Y, -4)])), (1.05, b.mv((.002, .008, .010), [(X, 5)])), (1.45, b.mv((0, 0, -.003), [(X, -1.5)])), (2.0, b)], hands='r', key=.44)
    c = H['censer']; put('censer_swing', 3.0, r=[(0, c), (.35, c.mv((.050, -.020, .010), [(Y, 9)])), (.85, c.mv((-.110, .050, .022), [(Y, -12), (Z, 6)])), (1.40, c.mv((.045, .015, .012), [(Y, 9)])), (1.95, c.mv((-.080, .040, .014), [(Y, -9), (Z, 4)])), (2.5, c.mv((.010, 0, .002), [(Y, 2)])), (3.0, c)], hands='r', key=.85)
    s = H['seal']; press = lambda d, extra=0: St(basis(hv('r', G), hv('r', DOR), unit((.02, -.97, .22)), unit((.72, .12, .66))), np.array([.030, .46 + d, -.035]), (.40, .04, -.32), s.f)
    put('seal_press', 1.8, r=[(0, s), (.34, press(-.055)), (.52, press(.050)), (.58, press(.053)), (.80, press(.055).mv(rot_=[(Y, 5)])), (1.02, press(.054).mv(rot_=[(Y, -5)])), (1.18, press(.050)), (1.36, press(-.030)), (1.8, s)], hands='r', key=.56)
    l = H['lantern']; up = l.mv((-.045, .020, .080), [(X, 6)], (.01, -.12, .03)); put('lantern_lift', 2.6, r=[(0, l), (.16, l.mv((.004, -.008, -.012))), (.80, up.mv((0, .004, .006))), (1.05, up), (1.75, up.mv((.012, 0, -.002), [(Z, 4)])), (2.6, l)], hands='r', key=.80)
    # --- ledger (left hand carries, right hand opens / steadies / writes)
    L, R_ = H['ledger'], H['ledger_r']; hL = hidden('l', L); hR = hidden('r', R_); BW = HOLDS['ledger']['world']; BR = BW[:3, :3]; n = -BR[:, 1]; hinge = (BW @ np.array([0, -.023, 0, 1]))[:3]; grab = St(basis(DIS, DOR, unit(-.75 * np.array(X) + .45 * BR[:, 2] - .35 * n), unit(.62 * n + .55 * np.array(X) + .25 * BR[:, 2])), (0, 0, 0), (.30, .02, -.34), dict(thumb=(16, -8, -20, 14, 16), index=(34, 34, 18, 1), middle=(38, 38, 20, 0), ring=(42, 42, 22, 0), little=(46, 44, 22, -2)))
    def on(a, r=.186, off=.020): a = math.radians(a); d = np.array(X) * math.cos(a) + n * math.sin(a); nn = -np.array(X) * math.sin(a) + n * math.cos(a); return St(rot(BR[:, 2], 0)[:3, :3] @ grab.R, hinge + d * r + nn * (off + .023) * max(0, math.cos(a)) + np.array(X) * .030 + n * .020 * math.sin(a) - BR[:, 2] * .040, grab.e + np.array([-.10, 0, .02]) * (a / math.pi), grab.f)
    put('ledger_open', 2.2, l=[(0, hL), (.52, L.mv((0, .006, .010), [(X, 3)])), (.72, L.mv((0, 0, -.003))), (.90, L)], r=[(0, hR), (.38, hR), (.80, on(4)), (1.05, on(8, .150)), (1.30, on(14, .100)), (1.45, on(10, .110)), (1.82, R_.mv(n * .060 + np.array([.020, -.01, 0]), f=blendf(R_.f, RELAX, .35))), (2.2, R_)], hands='rl', key=1.05)
    put('ledger_idle', 3.6, l=[(0, L)], r=[(0, R_)], loop=True, live_=0, hands='rl'); lv = live([L] * 109, .7, 2); d = [x.p - L.p for x in lv]; A['ledger_idle']['l'] = [L.mv(q, e=q * .4) for q in d]; A['ledger_idle']['r'] = [St(R_.R, R_.p + q, R_.e + q * .4, {**R_.f, 'thumb': tuple(np.array(R_.f['thumb']) + np.array([0, 1.6, 0, 0, 0]) * math.sin(2 * math.pi * i / 108) ** 2)}) for i, q in enumerate(d)]
    pn = H['pen']; hp = hidden('r', pn); u = BR[:, 2]; W = []; t0, t1 = .95, 2.75; k = 46; rg = np.random.default_rng(5)
    for i in range(k + 1): q = i / k; W.append((t0 + (t1 - t0) * q, pn.mv(np.array(X) * (-.004 + .046 * q) + u * (.0016 * (1 if i % 2 else -1) * rg.uniform(.5, 1.5)) + n * (.0035 if i in (13, 14, 29, 30) else 0), f={**pn.f, 'index': tuple(np.array(pn.f['index'][:4]) + ([1.6, -2.2, 0, 0] if i % 2 else [0, 0, 0, 0]))})))
    put('ledger_write', 3.7, l=[(0, L)], r=[(0, R_), (.12, R_.mv(n * .035)), (.45, hR), (.50, hp), (.84, pn.mv(n * .030))] + W + [(2.95, pn.mv(n * .035 + np.array(X) * .045)), (3.25, hp), (3.30, hR), (3.7, R_)], hands='rl', key=t0, pen_visible=[.47, 3.27])
    # --- empty-hand actions
    flat = dict(thumb=(-4, -6, 0, 0, 2), index=(4, 9, 6, 1), middle=(2, 8, 6, 0), ring=(3, 9, 6, -1), little=(4, 10, 6, -3)); pu = lambda d: St(basis(DIS, DOR, unit((-.16, .10, .97)), unit((.10, -.98, .12))), np.array([.115, .43 + d, -.075]), (.27, -.02, -.33), flat)
    put('door_push', 1.3, r=[(0, hr), (.32, pu(-.03).mv(f=blendf(flat, RELAX, .5))), (.46, pu(.035)), (.52, pu(.037)), (.88, pu(.150).mv((0, 0, .01))), (1.3, hr)], hands='r', key=.48)
    g0 = dict(thumb=(2, -14, -10, 0, 4), index=(18, 24, 12, 3), middle=(18, 26, 12, 0), ring=(22, 28, 14, -2), little=(24, 28, 14, -6)); g1 = dict(thumb=(20, -6, -22, 14, 18), index=(48, 46, 22, 2), middle=(50, 50, 24, 0), ring=(54, 54, 26, -2), little=(56, 54, 26, -5)); rc = lambda d, f: St(basis(DIS, DOR, unit((-.22, .86, -.42)), unit((.30, .42, .84))), np.array(d, float), (.28, .02, -.30), f)
    put('pickup', 1.2, r=[(0, hr), (.34, rc((.10, .46, -.16), g0)), (.50, rc((.075, .54, -.205), g0)), (.64, rc((.075, .545, -.208), g1)), (.86, rc((.09, .42, -.17), g1)), (1.2, hidden('r', rc((.12, .38, -.20), g1)))], hands='r', key=.64)
    pt = dict(thumb=(18, -4, -22, 16, 24), index=(12, 12, 8, 0), middle=(52, 62, 30, 0), ring=(60, 70, 34, -1), little=(62, 70, 34, -4)); po = lambda d: St(basis(DIS, DOR, unit((-.24, .94, .10)), unit((.42, .02, .90))), np.array([.105, .40 + d, -.120]), (.29, -.02, -.32), pt)
    put('use_generic', .9, r=[(0, hr), (.28, po(-.02)), (.42, po(.055)), (.50, po(.056)), (.62, po(0)), (.9, hr)], hands='r', key=.43)
    v = H['lever']; op = blendf(v.f, RELAX, .75); put('lever_pull', 1.7, r=[(0, hr), (.36, v.mv((0, -.035, .012), f=op)), (.50, v), (.62, v.mv((0, 0, .002))), (.95, v.mv((0, -.030, -.130), [(X, -26)], (0, -.02, -.04))), (1.10, v.mv((0, -.034, -.138), [(X, -29)], (0, -.02, -.04))), (1.25, v.mv((0, -.060, -.120), [(X, -24)], f=op)), (1.7, hr)], hands='r', key=1.02)
    v = H['inspect']; put('inspect_hold', 3.6, r=[(0, v)], loop=True, live_=1, hands='r')
    Lr, Rr = H['read_l'], H['read_r']; put('read_hold', 3.6, l=[(0, Lr)], r=[(0, Rr)], loop=True, hands='rl'); d = [x.p - Lr.p for x in live([Lr] * 109, .8, 2)]
    for sd, st in (('l', Lr), ('r', Rr)): A['read_hold'][sd] = [St(st.R, st.p + q, st.e + q * .4, {**st.f, 'thumb': tuple(np.array(st.f['thumb']) + np.array([0, 1.2, 0, .4, 0]) * math.sin(2 * math.pi * i / 108) ** 2)}) for i, q in enumerate(d)]
    put('lower', .55, r=[(0, H['bell']), (.10, H['bell'].mv((0, .004, .008))), (.55, hidden('r', H['bell']))], hands='r', key=.5)
    for nm in ('door_push', 'pickup', 'use_generic', 'lever_pull'): a = A[nm]; a['l'], a['r'], a['hands'] = [mir(x) for x in a['r']], [hr] * a['n'], 'l'
    return A
