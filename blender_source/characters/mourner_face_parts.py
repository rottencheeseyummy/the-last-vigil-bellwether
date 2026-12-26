"""Eyes, corneas, tear lines, teeth, tongue, ears, lashes and all facial shape keys. Produces mourner_build/head.pkl
(units: cm, head space). Every part: name, material, v, q, t, uv (per corner, or None = unwrap later), keys{name: delta}, jaw weight, eye flag."""
import numpy as np, pickle, sys
import mourner_head as H
from mourner_sdf import *
v0, Q, T, QM, TM, RG, EX = pickle.load(open('mourner_build/head_base.pkl', 'rb'))
N = len(v0); HINGE = V(0, 0.3, -1.9); CORNER = V(0, 8.0, -7.45)
KEYS = 'blink_l blink_r lids_wide jaw_open jaw_offset mouth_smile_wrong mouth_distort mouth_extreme brow_grief cheek_suck face_twitch face_scare'.split()

def jaw_pos_weight(p):
    d = CORNER-HINGE; d = d/np.linalg.norm(d); nrm = V(0, -d[2], d[1])            # upward normal of the hinge-corner line
    s = (p-HINGE)@nrm; w = smooth(1.3, -2.1, s)
    w = w*smooth(-18.5, -12.8, p[:, 2])*smooth(-1.2, 1.6, p[:, 1])
    return w
JW = jaw_pos_weight(v0)
m = RG['mouth']; seq = m['seq']; n = len(seq[0]); k = np.arange(n); top = k < m['ntop']; tt = np.abs(m['t'])
ringw = np.where(top, .47*tt**7, 1-.53*tt**7)
for i, rr in enumerate(seq):
    b = [0, .3, .62, .88][i] if i < 4 else 1.0
    if i >= len(seq)-2: JW[rr] = ringw*.5+.25
    else: JW[rr] = JW[rr]*(1-b)+ringw*b
JW[T[-1][1]] = .5
# smooth the weights over the surface a little, except on the lips
E = np.vstack([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]); hold = np.zeros(N, bool); hold[sum([list(r) for r in seq[3:]], [])] = True
for _ in range(12):
    s = np.zeros(N); c = np.zeros(N)
    for a, b in ((0, 1), (1, 0)): np.add.at(s, E[:, a], JW[E[:, b]]); np.add.at(c, E[:, a], 1)
    JW = np.where(hold, JW, .5*JW+.5*s/np.maximum(c, 1))

def rotjaw(p, w, deg, drop=0.0, shift=0.0, fwd=0.0, yaw=0.0):
    a = np.radians(deg)*w; q = p-HINGE; f, z = q[:, 1], q[:, 2]; o = p.copy()
    o[:, 1] = HINGE[1]+f*np.cos(a)+z*np.sin(a); o[:, 2] = HINGE[2]-f*np.sin(a)+z*np.cos(a)
    front = smooth(0, 6, p[:, 1]); o[:, 2] -= drop*w*front; o[:, 0] += shift*w*front; o[:, 1] += fwd*w*front
    y = np.radians(yaw)*w; x, ff = o[:, 0], o[:, 1]; return np.stack([x*np.cos(y)+ff*np.sin(y), ff*np.cos(y)-x*np.sin(y), o[:, 2]], -1)
def bump(p, c, r, d):
    c = np.asarray(c, float); r = np.broadcast_to(np.asarray(r, float), 3); g = np.exp(-(((p-c)/r)**2).sum(-1)); return g[:, None]*np.asarray(d, float)
def both(p, c, r, d): return bump(p, c, r, d)+bump(p, np.asarray(c)*[-1, 1, 1], r, np.asarray(d)*[-1, 1, 1])

LIPTOP = np.zeros(N); LIPBOT = np.zeros(N)                    # lip handles
for i, rr in enumerate(seq):
    a = [0, .12, .32, .62, .85, 1, 1, 1, 1, 1, .9, .6, .2, 0, 0, 0][i] if i < 16 else 0; tp = (1-tt**3)
    LIPTOP[rr] = np.where(top, a*tp, 0); LIPBOT[rr] = np.where(top, 0, a*tp)
def lid_delta(side, up_close=0.0, up_open=0.0, lo_open=0.0, lo_raise=0.0):
    """moves the lid rings over the globe. up_close: 0..1 to the closing line; others in degrees"""
    name = 'eyeL' if side > 0 else 'eyeR'; r = RG[name]; nt = r['ntop']; d = np.zeros((N, 3)); ae = r['ae']; nn = len(ae)
    lo = ae[nt:][::-1]; lofull = np.vstack([ae[0], lo, ae[nt-1]]); target = np.interp(ae[:nt, 0], lofull[:, 0], lofull[:, 1])
    share = dict(l4=.10, l3=.34, l2=.66, l1=.9, m2=1, m1=1, m0=1, inner1=1, inner2=1); rad = dict(l4=H.LID_R, l3=H.LID_R, l2=H.LID_R, l1=H.LID_R, m2=H.LID_R, m1=H.EYE_R+.14, m0=H.EYE_R+.03, inner1=H.EYE_R+.015, inner2=H.EYE_R-.35)
    kk = np.arange(nn); arch = np.where(kk < nt, np.sin(np.clip(kk/(nt-1), 0, 1)*np.pi), np.sin(np.clip((kk-nt+1)/(nn-nt+1), 0, 1)*np.pi))**.7
    for ky, (ids, a) in r['lid'].items():
        b = a.copy(); s = share[ky]; base = ae[:nt, 1]
        b[:nt, 1] += s*up_close*(target-base)*.93+np.radians(up_open)*s*arch[:nt]*np.where(ky in ('l4', 'l3', 'l2'), .5, 1)
        b[nt:, 1] += s*(-np.radians(lo_open)+np.radians(lo_raise))*arch[nt:]
        # the lid bulges a little over the cornea while it travels
        d[ids] += (H.globe(b, rad[ky]+.05*up_close*(ky[0] in 'lm'))-H.globe(a, rad[ky]))*[side, 1, 1]
    return d

def furrow(p, pts, w, dp):
    P = H.fpts(pts); d, t = polyline_dist(p, P); g = grad(H.head_sdf, p); return g*(dp*gauss(d, w)*np.sin(np.clip(t, .03, .97)*np.pi)**.5)[:, None]
free = np.ones(N); 
for nm in ('eyeL', 'eyeR'):
    for rr in RG[nm]['seq'][3:]: free[rr] = 0
free[sum([list(r) for r in seq[8:]], [])] = 0

def expr(p, w, onface=True, **a):
    """expression as absolute positions. p points, w jaw weight. a: amounts"""
    g = a.get; o = p.copy(); LT = LIPTOP if onface else np.zeros(len(p)); LB = LIPBOT if onface else np.zeros(len(p))
    if onface:
        for s, nm in ((1, 'l'), (-1, 'r')):
            o += lid_delta(s, up_close=g('blink_'+nm, 0), up_open=g('wide_'+nm, g('wide', 0)), lo_open=g('low_'+nm, g('low', 0)), lo_raise=g('squint_'+nm, 0))
        b = g('grief', 0)
        if b:
            o += b*both(p, (1.1, 8.2, 2.1), (1.3, 2.5, 1.0), (-.12, .10, .62))+b*both(p, (4.4, 6.6, 1.9), (1.4, 2.5, 1.0), (.0, -.05, -.38))
            for pts, ww, dp in (([(-1.7, 2.75), (-.8, 3.3), (0, 3.4), (.8, 3.3), (1.7, 2.75)], .17, -.13), ([(-2.2, 3.6), (0, 4.2), (2.2, 3.6)], .17, -.10), ([(.35, 1.0), (.3, 1.8), (.5, 2.6)], .15, -.13), ([(-.35, 1.0), (-.3, 1.8), (-.5, 2.6)], .15, -.13)): o += b*furrow(p, pts, ww, dp)*free[:, None]
        b = g('brow_up', 0)
        if b: o += b*both(p, (2.8, 7.6, 2.0), (2.8, 2.5, 1.0), (0, .05, .5))
        c = g('cheek', 0)
        if c: o += c*both(p, (4.7, 4.6, -5.9), (1.7, 2.6, 2.0), (-.85, -.55, 0))*free[:, None]+c*both(p, (3.4, 7.0, -1.9), (1.4, 1.5, .7), (0, -.30, 0))*free[:, None]
        s = g('smile', 0)
        if s:
            o += s*both(p, (2.7, 7.4, -7.5), (1.25, 2.5, 1.0), (.95, -.75, .80))+s*both(p, (3.7, 6.6, -4.3), (1.5, 2, 1.3), (.10, .30, .40))
            o += s*furrow(p, [(1.8, -3.9), (2.9, -5.0), (3.8, -6.6), (4.0, -8.0)], .28, -.24)*free[:, None]+s*furrow(p, [(-1.8, -3.9), (-2.9, -5.0), (-3.8, -6.6), (-4.0, -8.0)], .28, -.24)*free[:, None]
            o[:, 2] += s*(.30*LT-.10*LB)*1.0; o[:, 1] -= s*.18*(LT+LB)
        for sd, nm in ((1, 'l'), (-1, 'r')):
            u = g('corner_'+nm, 0)
            if u: o += u*bump(p, (2.65*sd, 7.4, -7.5), (1.2, 2.5, 1.0), (.25*sd, -.15, .7))
            u = g('snarl_'+nm, 0)
            if u: o += u*bump(p, (1.4*sd, 8.8, -5.4), (1.0, 2, 1.7), (.08*sd, .05, .55))+u*bump(p, (1.1*sd, 9, -4.2), (.6, 1, .7), (.12*sd, 0, .15))
        o[:, 2] += g('lip_up', 0)*LT-g('lip_down', 0)*LB; o[:, 1] -= g('lip_back', 0)*(LT+LB)
        nr = g('narrow', 0)
        if nr: mm = np.exp(-(((p-V(0, 8, -7.4))/V(3.6, 4, 2.8))**2).sum(-1)); o[:, 0] *= 1-nr*mm; o[:, 1] += nr*.8*mm*np.abs(p[:, 0]/2.6)
    if any(k in a for k in ('jaw', 'drop', 'shift', 'yaw')): o = rotjaw(o, w, g('jaw', 0), g('drop', 0), g('shift', 0), g('fwd', 0), g('yaw', 0))
    return o
EXPR = dict(
 blink_l=dict(blink_l=1), blink_r=dict(blink_r=1), lids_wide=dict(wide=15, low=7, brow_up=.35),
 jaw_open=dict(jaw=20, drop=.15, narrow=.05), jaw_offset=dict(shift=.95, yaw=4, jaw=2.5),
 mouth_smile_wrong=dict(smile=1.0, squint_l=0, lip_up=.05), mouth_distort=dict(corner_l=1.0, corner_r=-1.2, snarl_l=.9, shift=-.55, yaw=-3, jaw=5, lip_down=.10),
 mouth_extreme=dict(jaw=33, drop=1.5, narrow=.16, lip_up=.28, lip_down=.12, lip_back=.12, cheek=.75),
 brow_grief=dict(grief=1.0, wide=-2), cheek_suck=dict(cheek=1.0, narrow=.07),
 face_twitch=dict(corner_l=.8, snarl_l=.55, squint_l=7, blink_l=.28, shift=.15),
 face_scare=dict(jaw=39, drop=2.6, shift=.75, yaw=4, narrow=.20, lip_up=.42, lip_down=.16, lip_back=.18, cheek=1.35, grief=.85, brow_up=.7, wide=21, low=13))
def keys_for(p, w, onface):
    base = H.asym(p); out = {}
    for kname, a in EXPR.items():
        d = H.asym(expr(p, w, onface, **a))-base; out[kname] = d.astype(np.float32)
    return base, out

parts = []
def add(name, mat, v, q, t, uv=None, w=None, onface=False, eye=0, keys=True, **kw):
    v = np.asarray(v, float); w = np.zeros(len(v)) if w is None else np.broadcast_to(np.asarray(w, float), len(v)).copy()
    if eye: 
        base = v; K = {}
    else: base, K = keys_for(v, w, onface) if keys else (H.asym(v), {})
    parts.append(dict(name=name, mat=mat, v=base, q=np.asarray(q, int).reshape(-1, 4), t=np.asarray(t, int).reshape(-1, 3), uv=uv, keys=K, jaw=w, eye=eye, raw=v, **kw))
def grid_faces(nu, nv, wrap=False, base=0):
    F = []
    for j in range(nv-1):
        for i in range(nu if wrap else nu-1): F.append((base+j*nu+i, base+j*nu+(i+1) % nu, base+(j+1)*nu+(i+1) % nu, base+(j+1)*nu+i))
    return np.array(F)

# face skin + mouth lining (one welded mesh, two materials)
add('face', 'mourner_face', v0, Q, T, w=JW, onface=True, qm=QM, tm=TM)

# eyes
IR = np.radians(29.5)
def eye_center(s): return H.asym((H.EYE_C*[s, 1, 1]+[0, 1.0, 0])[None])[0]-[0, 1.0, 0]
EYEC = {1: eye_center(1), -1: eye_center(-1)}
def eyeball(s, cornea):
    nu = 28; rings_ = list(np.radians([0, 9, 11, 18, 25, 28.5, 30.5, 36, 46, 60, 78, 100, 125, 150, 180])) if not cornea else list(np.radians([0, 7, 14, 21, 27, 31, 36, 45, 58, 72]))
    P, UV = [], []
    for a in rings_:
        for i in range(nu):
            ph = 2*np.pi*i/nu; sd = V(np.cos(ph), 0, np.sin(ph)); R = H.EYE_R
            if not cornea:
                if a < IR: p = V(0, R*np.cos(IR)-.035-.03*(1-a/IR), 0)+sd*R*np.sin(a)
                else: p = V(0, R*np.cos(a), 0)+sd*R*np.sin(a)
            else:
                r = R+.018+.105*np.clip(1-(a/np.radians(36))**2, 0, 1); p = V(0, r*np.cos(a), 0)+sd*r*np.sin(a)
            P.append(EYEC[s]+p); UV.append((.5+a/np.pi*.98*np.cos(ph)*.5*s*1.0, .5+a/np.pi*.98*np.sin(ph)*.5))
    F = grid_faces(nu, len(rings_), True); return np.array(P), F, np.array(UV)
for s in (1, -1):
    nm = 'l' if s > 0 else 'r'
    P, F, UV = eyeball(s, False); add('eye_'+nm, 'mourner_eye', P, F, [], uv=UV[F], eye=s)
    P, F, UV = eyeball(s, True); add('cornea_'+nm, 'mourner_cornea', P, F, [], uv=UV[F], eye=s)
    # tear line: a wet bead between the lower lid margin and the globe; follows the lid keys through the margin ring
    r = RG['eyeL' if s > 0 else 'eyeR']; nt = r['ntop']; nn = len(r['ae']); idx = [nt-1]+list(range(nt, nn))+[0]; m0 = np.array(r['lid']['m0'][0])[idx]
    c = v0[m0]; ce = H.EYE_C*[s, 1, 1]; d = c-ce; d /= np.linalg.norm(d, axis=1, keepdims=True); up = V(0, 0, 1); L = len(idx); P = []
    tap = np.sin(np.linspace(.03, .97, L)*np.pi)**.5
    for o_, u_ in ((.05, -.02), (.055, .025), (.02, .06), (-.03, .075)): P.append(c+d*o_*tap[:, None]+up*u_*tap[:, None])
    P = np.vstack(P); F = grid_faces(L, 4); u = np.tile(np.linspace(0, 1, L), 4); vv = np.repeat(np.linspace(0, 1, 4), L)
    base, _ = H.asym(P), 0; K = {}
    for kn, a in EXPR.items():
        dl = (H.asym(expr(v0, JW, True, **a))-H.asym(v0))[m0]; K[kn] = np.tile(dl, (4, 1)).astype(np.float32)
    parts.append(dict(name='tear_'+nm, mat='mourner_cornea', v=base, q=F, t=np.zeros((0, 3), int), uv=np.stack([.5+0*u, .04+0*vv], -1)[F], keys=K, jaw=np.zeros(len(P)), eye=0, raw=P))
    # caruncle in the inner corner
    c = np.array(v0[r['lid']['m0'][0][0]]); cc = c+V(.20*s, -.16, -.01); th = np.linspace(0, np.pi, 6); P = [cc+V(.20*np.sin(a)*np.cos(b), .17*np.cos(a), .13*np.sin(a)*np.sin(b)) for a in th for b in np.linspace(0, 2*np.pi, 9)[:-1]]
    F = grid_faces(8, 6, True); add('caruncle_'+nm, 'mourner_mouth', P, F, [], uv=np.full((len(F), 4, 2), .9))
    # lashes: one alpha strip on each upper lid, sparse, clumped by water
    ids = np.array(r['lid']['m1'][0])[1:nt-1]; root = v0[ids]; u = np.linspace(0, 1, len(ids)); d = root-ce; d[:, 0] *= .55; d /= np.linalg.norm(d, axis=1, keepdims=True)
    ln = .62*np.sin(np.clip(u*.8+.2, 0, 1)*np.pi)**.5+.12; tip = root+d*ln[:, None]*.92+V(0, 0, -1)*ln[:, None]*.18; mid_ = root+d*ln[:, None]*.5+V(0, 0, -1)*ln[:, None]*.20
    P = np.vstack([root, mid_, tip]); L = len(ids); F = grid_faces(L, 3); uu = np.tile(u, 3); vv = np.repeat([0, .5, 1], L); K = {}
    for kn, a in EXPR.items():
        dl = (H.asym(expr(v0, JW, True, **a))-H.asym(v0))[ids]; rot = np.zeros((3*L, 3)); amt = a.get('blink_'+nm, 0); rot[L:2*L, 2] = -.35*ln*amt; rot[2*L:, 2] = -.8*ln*amt; K[kn] = (np.tile(dl, (3, 1))+rot).astype(np.float32)
    parts.append(dict(name='lash_'+nm, mat='mourner_hair', v=H.asym(P), q=F, t=np.zeros((0, 3), int), uv=np.stack([.76+.235*uu, .01+.11*vv], -1)[F], keys=K, jaw=np.zeros(len(P)), eye=0, raw=P))

# teeth: two real arches, a little long, worn, crowded on one side
def arch_pt(s, f0, k): return V(s, f0-k*s*s, 0)
def tooth(cx, f0, kf, wd, dp, z_gum, z_tip, rng, molar):
    nx = 10; P = []; tang = V(1, -2*kf*cx, 0); tang /= np.linalg.norm(tang); nor = V(-tang[1], tang[0], 0); nor = nor if nor[1] > 0 else -nor
    ang = rng.normal(0, 4)*np.pi/180; tl = rng.normal(0, .03); c = V(cx, f0-kf*cx*cx, 0)+nor*rng.normal(0, .035)
    ct, st = np.cos(ang), np.sin(ang); tang, nor = tang*ct+nor*st, nor*ct-tang*st
    H_ = z_tip-z_gum
    prof = [(0, .62, .78), (.18, .76, .95), (.45, .95, .98), (.75, 1.0, .80 if not molar else 1), (.95, .93, .42 if not molar else .9), (1.0, .72, .22 if not molar else .7)]
    for h, a, b in prof:
        for i in range(nx):
            t = 2*np.pi*i/nx; cc, ss = np.cos(t), np.sin(t); e = .72
            P.append(c+tang*(np.sign(cc)*abs(cc)**e*wd/2*a+tl*h)+nor*(np.sign(ss)*abs(ss)**e*dp/2*b-(.10*h*h if not molar else 0))+V(0, 0, z_gum+H_*h))
    F = [tuple(x) for x in grid_faces(nx, len(prof), True)]; UV = {}
    P.append(c+V(0, 0, z_tip)+nor*(-.10 if not molar else 0)); T_ = [((len(prof)-1)*nx+i, (len(prof)-1)*nx+(i+1) % nx, len(P)-1) for i in range(nx)]
    vv = np.array([p[0] for p in prof for _ in range(nx)]+[1.]); uu = np.array([i/nx for _ in prof for i in range(nx)]+[.5]); return np.array(P), F, T_, uu, vv
rng = np.random.default_rng(1918)
for jaw_, f0, zg, zt, sgn in ((0, 7.55, -6.55, -7.72, 1), (1, 7.25, -8.75, -7.60, -1)):
    P_, F_, T_, UQ, UT = [], [], [], [], []; base = 0; count = 0
    for s in (1, -1):
        x = 0.0
        for i, (wd, dp, ln, mo) in enumerate([(.84, .62, 1.0, 0), (.66, .55, .90, 0), (.74, .72, 1.06, 0), (.66, .82, .85, 1), (.64, .86, .80, 1), (.95, 1.0, .74, 1), (.92, 1.0, .70, 1)] if jaw_ == 0 else [(.54, .55, .95, 0), (.58, .56, .97, 0), (.66, .72, 1.03, 0), (.66, .8, .85, 1), (.68, .85, .8, 1), (1.0, .95, .74, 1), (1.0, .95, .72, 1)]):
            kf = .50; slope = np.sqrt(1+(2*kf*x)**2); cx = x+wd/2/slope; x += wd*1.02/slope
            ln_ = ln+rng.normal(0, .045)-(0.18 if (jaw_ == 0 and s < 0 and i == 1) else 0)
            P, F, Tt, uu, vv = tooth(cx*s, f0, kf, wd, dp, zg, zg+(zt-zg)*ln_, rng, mo)
            if abs(cx) > 2.02: count += 1; continue        # back teeth are never seen and pierce the sucked-in cheeks
            cell = count % 14; u0 = cell/14; vb = .5*jaw_; uvp = np.stack([u0+uu/14, vb+vv*.5], -1); count += 1
            for q in F:
                q = list(q); uq = uvp[q].copy(); 
                if uq[:, 0].max()-uq[:, 0].min() > .5/14: uq[uq[:, 0] < u0+.25/14, 0] += 1/14
                F_.append([a+base for a in q]); UQ.append(uq)
            for q in Tt: T_.append([a+base for a in q]); UT.append(uvp[list(q)])
            P_.append(P); base += len(P)
    add('teeth_low' if jaw_ else 'teeth_up', 'mourner_teeth', np.vstack(P_), F_, T_, uv=(np.array(UQ), np.array(UT)), w=float(jaw_))
    # gum: a swept ridge that swallows the necks of the teeth, receded
    xs = np.sin(np.linspace(-1, 1, 41)*np.pi/2)*2.15; P = []; nr = 9
    for x in xs:
        c = V(x, f0-.50*x*x, 0); tg = V(1, -1.0*x, 0); tg /= np.linalg.norm(tg); nor = V(-tg[1], tg[0], 0); nor = nor if nor[1] > 0 else -nor
        sc = .032*np.sin(x*2*np.pi/.75)
        for i in range(nr):
            t = np.pi*i/(nr-1); P.append(c+nor*np.cos(t)*(.50+.10*abs(np.cos(t)))+V(0, 0, zg+sgn*(.95-(1.18+sc)*np.sin(t)**.6)+sgn*.02))
    F = grid_faces(nr, len(xs)); u = np.tile(np.linspace(0, .45, nr), len(xs)); vv = np.repeat(np.linspace(0, 1, len(xs)), nr)
    add('gum_low' if jaw_ else 'gum_up', 'mourner_mouth', P, F, [], uv=np.stack([u, vv], -1)[F], w=float(jaw_))
# tongue
P = []; nu, nvv = 16, 13
for j in range(nvv):
    s = j/(nvv-1); wd = 1.75*np.sqrt(max(1-(max(s-.55, 0)/.45)**2.4, 0))*(.8+.2*s); hh = .62*np.sqrt(max(1-(max(s-.6, 0)/.4)**2.4, 0)); c = V(0, 1.2+5.35*s, -8.95+.75*np.sin(s*np.pi*.9))
    for i in range(nu):
        t = 2*np.pi*i/nu; x = wd*np.cos(t); P.append(c+V(x, 0, hh*np.sin(t)*(1 if np.sin(t) < 0 else .8)-(.16*np.exp(-(x/.25)**2) if np.sin(t) > .3 else 0)))
F = grid_faces(nu, nvv, True); u = np.tile(.5+.38*np.arange(nu)/nu, nvv); vv = np.repeat(np.linspace(0, 1, nvv), nu); uvp = np.stack([u, vv], -1); UV = uvp[F].copy()
bad = UV[..., 0].max(1)-UV[..., 0].min(1) > .2
for a in np.where(bad)[0]: UV[a, UV[a, :, 0] < .6, 0] += .38
add('tongue', 'mourner_mouth', P, F, [], uv=UV, w=.92)

# ears: polar relief on a tilted plane
def ear(s):
    ns, nr = 36, 13; cx = V(6.15, -.9, -1.75); ax = V(-.30, -.95, 0.10); ax /= np.linalg.norm(ax); az = V(.10, -.18, 1.); az -= ax*(az@ax); az /= np.linalg.norm(az); no = np.cross(az, ax); no = no if no[0] > 0 else -no
    P = []; prof_r = [0, .12, .24, .36, .46, .56, .66, .76, .85, .93, 1.0, 1.02, .93]
    for r in prof_r:
        for i in range(ns):
            t = 2*np.pi*i/ns; c, sn = np.cos(t), np.sin(t)
            a = 1.85*(1+.10*sn+.06*np.cos(2*t)); b = 3.25*(1-.02*c) if sn > 0 else 3.05; a *= 1-.36*np.clip(-sn-.45, 0, 1)
            x, y = r*a*c, r*b*sn; back = smooth(-.75, -.2, c); lobe = smooth(-.45, -.8, sn)
            h = .35+.55*r*max(c+.35, 0)
            h += (.30*gauss(r-.97, .10)-.30*gauss(r-.80, .10)*(1-lobe))*(back*.8+.2)*(1-.6*lobe)
            h += .30*gauss(r-.60, .12)*smooth(-.45, 0, c)*(1-lobe)
            h -= 1.0*gauss(r-.20, .26)*(1-.3*lobe)
            h += .32*gauss(np.hypot(x+1.25, y+.25), .42)+.2*gauss(np.hypot(x+.75, y+1.35), .35)
            if r == 1.02: h -= .28
            if r == .93 and len(P) >= ns*12: h -= .75
            P.append(cx+(ax*x+az*y+no*h)*.86)
    P = np.array(P)*[s, 1, 1]; F = grid_faces(ns, nr, True); return P, F
for s in (1, -1):
    P, F = ear(s); add('ear_'+('l' if s > 0 else 'r'), 'mourner_face', P, F, [], keys=False, ear=s)

pickle.dump(dict(parts=parts, eyec=EYEC, hinge=H.asym(HINGE[None])[0], keys=list(EXPR), v0=v0), open('mourner_build/head.pkl', 'wb'))
print({p['name']: (len(p['v']), len(p['q'])*2+len(p['t'])) for p in parts}); print('tris', sum(len(p['q'])*2+len(p['t']) for p in parts))
