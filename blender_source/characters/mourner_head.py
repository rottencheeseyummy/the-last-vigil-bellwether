"""Head of the Hollow Mourner: anatomical SDF clay + a designed quad topology with concentric loops
around eyes, mouth and nostrils, relaxed on the clay. Units cm, head space (x, f, z). System python (numpy)."""
import numpy as np, sys, json
from mourner_sdf import *

EYE_C = V(3.15, 5.9, 0.0); EYE_R = 1.2; LID_R = EYE_R+0.20; WX = 1.36; LID_RX = EYE_R*WX+0.18

def head_sdf(p):
    q = p.copy(); q[..., 0] = np.sqrt(p[..., 0]**2+0.01)      # soft mirror
    x, f, z = q[..., 0], q[..., 1], q[..., 2]
    d = ell(q, (0, -1.4, 2.7), (6.9, 9.0, 8.1))                # cranium
    d = smin(d, ell(q, (0, 3.6, 3.1), (5.8, 4.65, 4.8)), 1.8)  # frontal bone
    d = smin(d, ell(q, (0, 2.9, -3.6), (5.0, 4.9, 5.6)), 1.8)  # maxilla + buccal mass
    jaw = chain(q, [(5.2, -0.2, -2.0), (4.45, 0.5, -7.2), (2.8, 4.8, -10.0), (0.7, 7.2, -11.4)], [1.1, 1.1, 1.0, 1.15], .8)
    jaw = smin(jaw, ell(q, (0, 7.55, -11.35), (1.55, 1.75, 1.45)), 1.1)   # chin: small, pointed
    jaw = smin(jaw, ell(q, (0, 2.6, -8.6), (4.0, 6.0, 3.1)), 1.6)    # floor of the mouth
    jaw = smin(jaw, cap(q, (4.55, 2.8, -3.2), (4.1, 1.7, -7.4), 1.3, 1.25), 1.2)   # masseter
    d = smin(d, jaw, 1.8)
    d = smin(d, chain(q, [(2.3, 7.0, -3.1), (3.9, 6.2, -2.95), (5.0, 4.4, -2.6), (5.5, 2.0, -2.1), (5.6, 0.2, -1.6)], [.7, 1.05, 1.0, .8, .7], .8), 1.6)  # zygoma
    d = smin(d, chain(q, [(0.6, 7.75, 2.0), (2.3, 7.8, 2.35), (4.2, 6.9, 1.95), (5.0, 5.5, 1.0), (4.95, 5.0, -0.4)], [.75, .85, .85, .75, .6], .5), 1.3)       # brow, orbital rim: overhanging
    d = smax(d, -ell(q, (7.3, 3.9, 2.4), (1.7, 3.2, 3.0)), 1.9)    # temple
    d = smax(d, -ell(q, (3.05, 8.7, -0.15), (2.05, 2.35, 1.6)), 1.0)  # socket
    d = smax(d, -ell(q, (6.0, 6.5, -6.5), (2.2, 3.3, 2.5)), 2.6)   # cheek hollow
    d = smin(d, ell(q, (0, 6.25, -7.2), (2.7, 2.75, 2.9)), 1.6)     # muzzle
    nose = chain(q, [(0, 7.8, 1.2), (0, 8.55, -1.2), (0, 9.55, -3.2)], [.6, .46, .46], .5)
    nose = smin(nose, chain(q, [(0, 7.0, 0.6), (0, 7.5, -2.2), (0, 7.8, -3.9)], [.85, 1.0, 1.25], .6), 1.0)
    nose = smin(nose, sph(q, (0.10, 9.85, -3.85), .56), .6)        # tip
    nose = smin(nose, ell(q, (0.96, 8.85, -4.15), (.46, 1.0, .54)), .55)  # ala
    nose = smin(nose, cap(q, (0, 9.8, -4.25), (0, 8.5, -4.9), .28, .42), .4)  # columella
    d = smin(d, nose, .55)
    d = d+0.12*gauss(x, .28)*smooth(-6.9, -6.0, z)*smooth(-4.6, -5.2, z)*smooth(7, 8, f)   # philtrum
    d = smin(d, ell(q, EYE_C, (LID_RX, LID_R-.02, LID_R-.02)), .38)     # eyelid plates over the globe
    nk = chain(q, [(0, -1.8, -6), (0, -2.6, -13), (0, -4.0, -24)], [4.4, 3.9, 4.6], 2)   # neck: thin, long, corded
    nk = smin(nk, chain(q, [(4.8, -2.4, -5), (3.4, -0.7, -13), (1.2, 0.8, -23.5)], [.95, .95, .75], .5), .7)  # sternomastoid
    nk = smin(nk, ell(q, (0, 1.15, -15.2), (1.0, 1.0, 1.8)), .9)    # larynx
    nk = smin(nk, chain(q, [(2.6, -4.6, -9), (4.4, -5.0, -18), (9.5, -5, -24.5)], [1.4, 1.9, 2.6], 2), 2.5)  # trapezius
    return smin(d, nk, 1.8)

# ---------------------------------------------------------------- meso sculpt: strokes given on the front view (x, z)
def fpts(pts, n=14):
    P = spline(pts, n) if len(pts) > 2 else np.array([np.array(pts[0])*(1-t)+np.array(pts[1])*t for t in np.linspace(0, 1, n)])
    return np.stack([P[:, 0], front_hit(P[:, 0], P[:, 1]), P[:, 1]], -1)
STROKES = [  # points, width, depth(+ out), side: 0 both, 1 left only, -1 right only
 ([(1.50, -3.7), (2.05, -4.7), (2.75, -6.2), (3.15, -7.7)], .26, -.17, 0), ([(1.95, -3.7), (2.65, -4.7), (3.35, -6.2), (3.65, -7.6)], .55, .13, 0),
 ([(1.55, -.75), (2.2, -1.40), (3.1, -1.72), (4.1, -1.50), (4.7, -.9)], .30, -.16, 0), ([(2.1, -.95), (3.1, -1.16), (4.1, -.92)], .22, .07, 0),
 ([(2.0, -1.6), (2.9, -2.5), (3.7, -3.7), (4.1, -5.2)], .40, -.13, 0),
 ([(2.72, -7.75), (3.0, -8.9), (2.75, -10.2)], .24, -.16, 0), ([(3.15, -7.9), (3.5, -9.0), (3.2, -10.2)], .4, .08, 0),
 ([(-1.5, -9.3), (0, -9.05), (1.5, -9.3)], .42, -.20, 9),
 ([(2.55, -7.55), (2.75, -7.62)], .24, -.18, 0),
 ([(1.75, .30), (2.4, .78), (3.2, .95), (4.1, .74), (4.85, .02)], .12, -.17, 0),
 ([(1.6, .7), (2.4, 1.30), (3.4, 1.42), (4.4, 1.0)], .42, -.30, 0),
 ([(.50, .9), (.42, 1.7), (.62, 2.7)], .13, -.09, 0), ([(.95, 1.6), (.85, 2.3)], .35, .10, 0),
 ([(-2.6, 3.0), (-1.2, 3.55), (0, 3.7), (1.2, 3.55), (2.6, 3.0)], .16, -.06, 9), ([(-2.9, 4.1), (-1.2, 4.6), (0, 4.7), (1.2, 4.6), (2.9, 4.1)], .16, -.05, 9),
 ([(-1.4, 6.4), (-.5, 5.8), (.2, 4.0)], .5, -.05, 9),
 ([(3.6, -7.0), (4.2, -8.4), (3.9, -9.8)], .35, -.08, 1), ([(4.6, -4.4), (4.5, -6.0), (4.0, -7.4)], .55, -.16, 1),
]
def sculpt(v, n, free):
    off = np.zeros(len(v)); fr = v[:, 1] > 2.0
    for pts, w, dp, side in STROKES:
        for s in ((1, -1) if side == 0 else (1,) if side in (1, 9) else (-1,)):
            P = fpts([(s*a, b) for a, b in pts]) if side != 9 else fpts(pts)
            d, t = polyline_dist(v, P); off += dp*gauss(d, w)*np.sin(np.clip(t*.92+.04, 0, 1)*np.pi)**.6*fr
    return v+n*(off*free)[:, None]
def asym(p):
    """the wrongness: right eye lower, jaw off its axis, left cheek more sunken. A smooth map of space."""
    x, f, z = p[..., 0], p[..., 1], p[..., 2]; o = p.copy(); fr = smooth(0, 5, f)
    er = gauss(np.sqrt((x+3.2)**2+((z-.3)/1.3)**2), 2.6)*fr; o[..., 2] -= .42*er; o[..., 0] -= .10*er; o[..., 1] -= .12*er
    j = smooth(-4.5, -11.5, z)*smooth(-3, 5, f); o[..., 0] += .62*j; o[..., 2] += .035*x*j
    m = gauss(np.sqrt(((x-2.6)/2.2)**2+((z+7.4)/1.6)**2), 1)*fr; o[..., 2] -= .16*m
    n = gauss(np.sqrt(x**2+((z+3.6)/2.2)**2), 1.6)*smooth(7.0, 9.5, f); o[..., 0] -= .16*n
    c = gauss(np.sqrt(((x-4.6)/1.6)**2+((z+5.6)/2.2)**2), 1)*fr; o[..., 0] -= .30*c; o[..., 1] -= .22*c
    b = gauss(np.sqrt(((x-1.6)/1.6)**2+((z-2.4)/1.0)**2), 1)*fr; o[..., 2] += .18*b
    return o

# ---------------------------------------------------------------- topology
NH = 44
def col_az():
    front = np.arange(0, 21)*1.9
    rest = np.cumsum(np.linspace(2.2, 9.6, NH-20)); rest = 38+rest*(180-38)/rest[-1]
    h = np.concatenate([front, rest]); return np.radians(np.concatenate([-h[::-1], h[1:]])[:-1])   # 88 columns, i=0 ≡ -180
AZ = col_az(); NC = len(AZ); C0 = NH      # column index of the midline
ROWS = [('phi', x) for x in np.linspace(85, 5, 17)]+[('z', x) for x in np.linspace(2.0, -2.0, 13)]
ROWS += [('z', x) for x in np.linspace(-2.0, -5.2, 11)[1:]]+[('z', x) for x in np.linspace(-5.2, -9.5, 13)[1:]]
ROWS += [('z', x) for x in np.linspace(-9.5, -13.2, 10)[1:]]+[('z', x) for x in np.linspace(-13.2, -23.0, 13)[1:]]
NR = len(ROWS); R_EYE = 17; R_NOSE = 29; R_MOUTH = 39
RECTS = {  # name: (col0, col1, row0, row1) inclusive perimeter columns relative to the midline
 'eyeL': (2, 16, R_EYE, R_EYE+12), 'eyeR': (-16, -2, R_EYE, R_EYE+12),
 'nosL': (1, 5, R_NOSE+5, R_NOSE+8), 'nosR': (-5, -1, R_NOSE+5, R_NOSE+8),
 'mouth': (-10, 10, R_MOUTH, R_MOUTH+12)}

def rect_loop(r):
    c0, c1, r0, r1 = r
    L = [(c, r0) for c in range(c0, c1)]+[(c1, j) for j in range(r0, r1)]
    L += [(c, r1) for c in range(c1, c0, -1)]+[(c0, j) for j in range(r1, r0, -1)]
    return L      # from the top-left (-x) corner, clockwise seen from the front with +x to the right

class Mesh:
    def __init__(s): s.v = []; s.q = []; s.t = []; s.tag = {}
    def add(s, p): s.v.append(np.asarray(p, float)); return len(s.v)-1

def almond(t, side_up, w0, w1, h_up, h_lo, peak_up, peak_lo, z_in, z_out):
    """not used directly: see lid_curve"""

def lid_curve(n_top, n_bot):
    """palpebral opening, medial -> lateral, as angles on the globe (az, el) radians. left eye."""
    # wide, heavy, tired: upper lid flattens laterally, lower lid sags and shows sclera
    def curve(ctrl, n):
        return spline(ctrl, n)
    def cm(pts):
        p = np.array(pts, float); e = np.arcsin(p[:, 1]/EYE_R); return np.stack([np.arcsin(np.clip(p[:, 0]/(EYE_R*WX*np.cos(e)), -1, 1)), e], -1)
    up = curve(cm([(-1.52, -.26), (-1.10, .10), (-.40, .40), (.35, .43), (1.02, .22), (1.50, -.12)]), 60)
    lo = curve(cm([(-1.52, -.26), (-1.05, -.45), (-.30, -.60), (.45, -.64), (1.08, -.47), (1.50, -.12)]), 60)
    def res(c, n):
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); u = np.linspace(0, L[-1], n)
        return np.stack([np.interp(u, L, c[:, k]) for k in range(2)], -1)
    return res(up, n_top), res(lo, n_bot)

def globe(ae, r, c=EYE_C):
    a, e = ae[..., 0], ae[..., 1]
    return c+np.stack([(EYE_R*WX+(r-EYE_R)*.9)*np.sin(a)*np.cos(e), r*np.cos(a)*np.cos(e), r*np.sin(e)], -1)

def front_hit(x, z, f0=14.0, f1=2.0, n=60):
    """first surface point seen from the front"""
    x = np.asarray(x, float); z = np.asarray(z, float); f = np.full(x.shape, f0)
    for _ in range(n):
        d = head_sdf(np.stack([x, f, z], -1)); f = f-np.clip(d, -.5, 1)*0.9
    return f

def lip_line(t):
    """t in [-1,1] across the mouth: x, z of the parting line. long, thin, corners weighed down"""
    x = 2.55*np.sin(t*np.pi/2*0.96)/np.sin(np.pi/2*0.96)
    return x, -7.25-0.36*np.abs(t)**2.4-0.05*np.exp(-(x/.42)**2)+0.03*np.exp(-((np.abs(x)-.9)/.55)**2)

def midline():
    """trace the profile curve in the plane x=0 from the crown down to the throat"""
    p = project(head_sdf, np.array([[0, 3.0, 11.0]]), 20); out = [p[0].copy()]
    for _ in range(1400):
        g = grad(head_sdf, p); g[:, 0] = 0; g /= np.linalg.norm(g); t = np.stack([g[:, 0], g[:, 2], -g[:, 1]], 1)
        p = project(head_sdf, p+t*.04, 2); p[:, 0] = 0; out.append(p[0].copy())
        if p[0, 2] < -23.2: break
    return np.array(out)

def build():
    M = Mesh(); gid = {}; pin = []; mid = []
    inside = set()
    for r in RECTS.values():
        for c in range(r[0]+1, r[1]):
            for j in range(r[2]+1, r[3]): inside.add((c, j))
    pole = M.add((0, -1, 12.0))
    P0 = []
    for j, (kind, val) in enumerate(ROWS):
        for i in range(NC):
            c = i-C0
            if (c, j) in inside: continue
            a = AZ[i]
            if kind == 'phi':
                e = np.radians(val); d = V(np.sin(a)*np.cos(e), np.cos(a)*np.cos(e), np.sin(e)); o = V(0, -1.0, 2.0); r = 8.5
            else:
                cy = -1.0 if val > -9 else -1.0-1.8*min(1, (-9-val)/6); o = V(0, cy, val); d = V(np.sin(a), np.cos(a), 0); r = 9 if val > -13 else 5
            gid[(c, j)] = M.add(o+d*r)
            if c == 0 or i == 0: mid.append(gid[(c, j)])
    def G(c, j):
        if c >= NC-C0: c -= NC
        if c < -C0: c += NC
        return gid[(c, j)]
    # initial projection along the rays
    vv = np.array(M.v)
    vv = project(head_sdf, vv, 40)
    M.v = list(vv)
    rect_cells = set()
    for r in RECTS.values():
        for c in range(r[0], r[1]):
            for j in range(r[2], r[3]): rect_cells.add((c, j))
    for j in range(NR-1):
        for i in range(NC):
            c = i-C0
            if (c, j) in rect_cells: continue
            M.q.append((G(c, j), G(c, j+1), G(c+1, j+1), G(c+1, j)))
    for i in range(NC): M.t.append((pole, G(i-C0, 0), G(i-C0+1, 0)))
    M.neck = [G(i-C0, NR-1) for i in range(NC)]
    rings = {}
    def ring_faces(outer, inner):
        n = len(outer)
        for k in range(n):
            k2 = (k+1) % n; M.q.append((outer[k], inner[k], inner[k2], outer[k2]))
    # --- eyes (left built, right mirrored)
    for name, s in (('eyeL', 1), ('eyeR', -1)):
        r = RECTS['eyeL']; loop = rect_loop(r); w = r[1]-r[0]; h = r[3]-r[2]; n = len(loop)
        # canthi sit at the middle of the vertical sides: rotate so that index 0 = medial canthus, going over the top
        st = n-h//2; loop = loop[st:]+loop[:st]
        ntop = h//2+w+h//2+1; nbot = n-ntop+2
        up, lo = lid_curve(ntop, nbot); ae = np.vstack([up, lo[::-1][1:-1]])       # clockwise from the front
        ctr = np.array([0., -0.06]); outer = [G(s*c, j) for c, j in loop]
        def mk(ae_, rad):
            P = globe(ae_, rad) if np.isscalar(rad) else np.stack([globe(ae_[k], rad[k]) for k in range(len(ae_))])
            P = P*V(s, 1, 1); return [M.add(p) for p in P]
        def grow(ae_, up_e, lo_e, side=0.0):
            o = ae_.copy(); nn = np.arange(n); top = np.sin(np.clip(nn/(ntop-1), 0, 1)*np.pi)*(nn < ntop)
            bot = np.sin(np.clip((nn-ntop+1)/(n-ntop+1), 0, 1)*np.pi)*(nn >= ntop)
            o[:, 1] += np.radians(up_e)*top**.6-np.radians(lo_e)*bot**.6
            cw = np.cos(np.where(nn < ntop, nn/(ntop-1), 1-(nn-ntop+1)/(n-ntop+1))*np.pi); o[:, 0] += -np.radians(side)*np.sign(cw)*np.abs(cw)**3
            return o
        def lift(k): return k
        inner2 = mk(grow(ae, -1, -1, 1.5), EYE_R-0.35); inner1 = mk(grow(ae, .5, .5, .5), EYE_R+0.015)
        m0 = mk(ae, EYE_R+0.03); m1 = mk(grow(ae, 1.2, 1.6, .8), EYE_R+0.14); m2 = mk(grow(ae, 4, 4, 2.0), LID_R+.01)
        l1 = mk(grow(ae, 10, 8.5, 4), LID_R+.03); l2 = mk(grow(ae, 17, 14, 7), LID_R+.01)
        l3 = mk(grow(ae, 24, 20, 11), LID_R-.03); l4 = mk(grow(ae, 32, 28, 16), LID_R)
        R = [outer]
        # two free transition rings between l4 and the rectangle
        A = np.array([M.v[i] for i in outer]); B = np.array([M.v[i] for i in l4])
        for t in (.35, .7): R.append([M.add(p) for p in A*(1-t)+B*t])
        seq = R+[l4, l3, l2, l1, m2, m1, m0, inner1, inner2]
        for a, b in zip(seq[:-1], seq[1:]):
            if s > 0: ring_faces(a, b)
            else: ring_faces(a[::-1], b[::-1])
        rings[name] = dict(seq=seq, ntop=ntop, ae=ae, lid=dict(l4=(l4, grow(ae, 32, 28, 16)), l3=(l3, grow(ae, 24, 20, 11)), l2=(l2, grow(ae, 17, 14, 7)), l1=(l1, grow(ae, 10, 8.5, 4)), m2=(m2, grow(ae, 4, 4, 2.0)), m1=(m1, grow(ae, 1.2, 1.6, .8)), m0=(m0, ae), inner1=(inner1, grow(ae, .5, .5, .5)), inner2=(inner2, grow(ae, -1, -1, 1.5))))
        for rr in (l3, l2, l1, m2, m1, m0, inner1, inner2): pin += rr
    # --- nostrils
    for name, s in (('nosL', 1), ('nosR', -1)):
        r = RECTS['nosL']; loop = rect_loop(r); n = len(loop); outer = [G(s*c, j) for c, j in loop]
        th = np.array([np.arctan2(-(j-(r[2]+r[3])/2)/(r[3]-r[2]), (c-(r[0]+r[1])/2)/(r[1]-r[0])) for c, j in loop])
        cen = V(.74, 9.25, -4.75); ex = V(.36, -.55, .0); ex /= np.linalg.norm(ex)          # x axis: out and backwards
        ey = V(.55, .75, .10); ey /= np.linalg.norm(ey); ey -= ex*(ex@ey); ey /= np.linalg.norm(ey)
        def el(a, b): return cen+np.outer(np.cos(th)*a, ex)+np.outer(np.sin(th)*b, ey)
        rim2 = project(head_sdf, el(.66, .50), 12); rim = project(head_sdf, el(.50, .34), 12)
        up = V(-.05, -.25, 1.)
        i1 = el(.44, .29)*1.0; i1 = (rim*0.35+i1*.65)+up*.22; i2 = el(.38, .25)+up*.65; i3 = el(.2, .13)+up*1.0
        seq = [outer]
        for P in (rim2, rim, i1, i2, i3): seq.append([M.add(p*V(s, 1, 1)) for p in P])
        ce = M.add((cen+up*1.1)*V(s, 1, 1))
        for a, b in zip(seq[:-1], seq[1:]):
            if s > 0: ring_faces(a, b)
            else: ring_faces(a[::-1], b[::-1])
        for k in range(n):
            a, b = seq[-1][k], seq[-1][(k+1) % n]; M.t.append((a, ce, b) if s > 0 else (b, ce, a))
        for rr in seq[2:]: pin += rr
        pin.append(ce); rings[name] = dict(seq=seq)
    # --- mouth
    r = RECTS['mouth']; loop = rect_loop(r); n = len(loop); h = r[3]-r[2]; w = r[1]-r[0]; st = n-h//2; loop = loop[st:]+loop[:st]
    outer = [G(c, j) for c, j in loop]; ntop = w+h+1; k = np.arange(n)
    t = np.where(k < ntop, -1+2*k/(ntop-1), 1-2*(k-ntop+1)/(n-ntop+1)); top = k < ntop
    cor = 1-np.abs(t)**6
    x, z = lip_line(t); taper = (1-np.abs(t)**2.4)
    bow = np.exp(-((np.abs(x)-.42)/.38)**2)*.10-np.exp(-(x/.20)**2)*.06
    hu = (.56+bow)*taper**.75; hl = .80*taper**.8
    hh = np.where(top, hu, -hl); gap = np.where(top, .05, -.07)*taper
    def lipring(frac, off, grow_x=0.0, extra=0.0):
        xx = x*(1+grow_x); zz = z+gap+hh*frac+np.where(top, 1, -1)*extra*(taper**.5)
        f = front_hit(xx, zz); f = f+off*np.maximum(taper, 0)**.55
        return [M.add(p) for p in np.stack([xx, f, zz], -1)]
    fulU, fulL = .30, .42; ful = np.where(top, fulU, fulL)
    b0 = lipring(1.0, .07, .012); b1 = lipring(.80, ful*.55, .008); b2 = lipring(.52, ful*1.0, .0); b3 = lipring(.24, ful*1.02); b4 = lipring(.05, ful*.55)
    s1 = lipring(1.0, .01, .045, .16)
    # inside
    def inner(back, zoff, sx):
        base = np.array([M.v[i] for i in b4]); q = base.copy(); q[:, 0] *= sx; q[:, 1] -= back; q[:, 2] += np.where(top, 1, -1)*zoff*taper**.5; return [M.add(p) for p in q]
    i1 = inner(.30, .02, .985); i2 = inner(.62, .25, .97); i3 = inner(1.0, .9, .99); i4 = inner(2.4, 1.3, .95); i5 = inner(4.2, 1.5, .8); i6 = inner(5.6, .9, .45)
    A = np.array([M.v[i] for i in outer]); B = np.array([M.v[i] for i in s1]); free = []
    for tt in (.25, .5, .75): free.append([M.add(p) for p in A*(1-tt)+B*tt])
    seq = [outer]+free+[s1, b0, b1, b2, b3, b4, i1, i2, i3, i4, i5, i6]
    for a, b in zip(seq[:-1], seq[1:]): ring_faces(a, b)
    ce = M.add(np.mean([M.v[i] for i in i6], 0))
    for q in range(n): M.t.append((i6[q], ce, i6[(q+1) % n]))
    for rr in seq[4:]: pin += rr
    pin.append(ce); rings['mouth'] = dict(seq=seq, ntop=ntop, t=t)
    # ------------------------------------------------------------ relax on the clay
    v = np.array(M.v); q = np.array(M.q); tr = np.array(M.t); N = len(v)
    E = np.vstack([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]], tr[:, [0, 1]], tr[:, [1, 2]], tr[:, [2, 0]]]); E = np.unique(np.sort(E, 1), axis=0)
    fixed = np.zeros(N, bool); fixed[pin] = True; fixed[M.neck] = True; fixed[pole] = True
    lipF = np.zeros(N)
    midm = np.zeros(N, bool); midm[mid] = True
    from scipy.sparse import coo_matrix
    # pin the facial profile on the midline so the net keeps the nose tip and the chin
    pr = midline(); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))])
    def at(cond): return L[np.argmax(cond)]
    iz = np.argmax(pr[:, 1]); tip = L[iz]; chin_i = np.argmin(np.where(pr[:, 1] > 6, pr[:, 2], 99)); after = np.arange(len(pr))
    sub_i = iz+np.argmax((pr[iz:, 2] < -4.95) & (pr[iz:, 1] < 9.3)); thr_i = chin_i+np.argmax(pr[chin_i:, 2] < pr[chin_i, 2]-1.0)
    lm = [(17, at(pr[:, 2] < 2.0)), (24, at(pr[:, 2] < -.2)), (33, tip), (37, L[sub_i]), (39, at(pr[:, 2] < -5.55)), (51, at(pr[:, 2] < -9.45)), (56, L[chin_i]), (61, L[thr_i]), (71, at((pr[:, 2] < -22.8)))]
    rr = np.array([a for a, b in lm]); ss = np.array([b for a, b in lm])
    for j in range(17, 72):
        if (0, j) in gid:
            l = np.interp(j, rr, ss); v[gid[(0, j)]] = [0]+[np.interp(l, L, pr[:, k]) for k in (1, 2)]
            if j < 71: fixed[gid[(0, j)]] = True
    m = ~fixed; I = np.concatenate([E[:, 0], E[:, 1]]); J = np.concatenate([E[:, 1], E[:, 0]])
    for it in range(260):
        L = np.linalg.norm(v[E[:, 0]]-v[E[:, 1]], axis=1); w = L**.5
        W = coo_matrix((np.concatenate([w, w]), (I, J)), shape=(N, N)).tocsr(); tgt = (W@v)/np.asarray(W.sum(1))
        dv = tgt-v
        if it > 25:
            if it % 5 == 1: nn = grad(head_sdf, v)
            dv = dv-(dv*nn).sum(1, keepdims=True)*nn
        nv = v+.42*dv; nv[midm, 0] = 0; nv[fixed] = v[fixed]
        nv[m] = project(head_sdf, nv[m], 1 if it < 250 else 4); nv[midm & m, 0] = 0; v = nv
    # free: how much of the stroke layer each vertex may take (nothing inside the mouth, nostrils and lid margins)
    free = np.ones(N); hard = set()
    for nm in ('eyeL', 'eyeR'):
        for rr in rings[nm]['seq'][-5:]: hard |= set(rr)
        for rr in rings[nm]['seq'][-6:-5]: free[rr] = .5
    for nm in ('nosL', 'nosR'):
        for rr in rings[nm]['seq'][2:]: hard |= set(rr)
    for rr in seq[6:]: hard |= set(rr)
    free[list(hard)] = 0
    v = sculpt(v, grad(head_sdf, v), free)
    # material per face: 0 face, 1 mouth
    nos_in = set(i for nm in ('nosL', 'nosR') for rr in rings[nm]['seq'][3:] for i in rr)
    mouth_in = nos_in | set(M.t[0][:0]) | set(i for rr in seq[11:] for i in rr); mouth_in.add(ce)
    for f in M.t[NC:NC+28]: mouth_in |= set(f)
    qm = np.array([1 if all(a in mouth_in for a in f) else 0 for f in q]); tm = np.array([1 if all(a in mouth_in for a in f) else 0 for f in tr])
    return v, q, tr, qm, tm, rings, dict(neck=M.neck, pole=pole, mid=mid, gid=gid)

if __name__ == '__main__':
    import pickle, time
    t0 = time.time(); r = build(); print('verts', len(r[0]), 'tris', len(r[1])*2+len(r[2]), time.time()-t0)
    pickle.dump(r, open('mourner_build/head_base.pkl', 'wb'))
