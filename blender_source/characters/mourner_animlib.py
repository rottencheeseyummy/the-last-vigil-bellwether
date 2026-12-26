"""Procedural keyframe animation: FK/IK pose solver in armature space + verlet cloth/hair chains, baked to Blender actions.
Armature space = Blender (metres, z up, character faces -Y, her left is +X). A pose is a dict of parameters, angles in degrees:
pitch + bends forward, yaw + turns to her left, roll + leans to her left."""
import numpy as np, math
R_ = math.radians
def Rx(a): c, s = math.cos(R_(a)), math.sin(R_(a)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): c, s = math.cos(R_(a)), math.sin(R_(a)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(a): c, s = math.cos(R_(a)), math.sin(R_(a)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def E(pyr): return Rz(pyr[1])@Ry(pyr[2])@Rx(pyr[0])
def nz(v): v = np.asarray(v, float); return v/(np.linalg.norm(v)+1e-12)
def axis(ax, a): x, y, z = nz(ax); c, s = math.cos(R_(a)), math.sin(R_(a)); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3)+s*K+(1-c)*K@K
def minrot(a, b):
    a, b = nz(a), nz(b); v = np.cross(a, b); c = a@b
    if c < -.9999: return axis(np.cross(a, [1, 0, .1]), 180)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3)+K+K@K/(1+c)
def frame(u, h): u = nz(u); h = nz(np.asarray(h)-u*(np.asarray(h)@u)); return np.stack([u, h, np.cross(u, h)], 1)
def quat(m):
    t = np.trace(m)
    if t > 0: s = math.sqrt(t+1)*2; return np.array([s/4, (m[2, 1]-m[1, 2])/s, (m[0, 2]-m[2, 0])/s, (m[1, 0]-m[0, 1])/s])
    i = int(np.argmax(np.diag(m))); j, k = (i+1) % 3, (i+2) % 3; s = math.sqrt(max(1+m[i, i]-m[j, j]-m[k, k], 1e-12))*2; q = np.zeros(4); q[0] = (m[k, j]-m[j, k])/s; q[i+1] = s/4; q[j+1] = (m[j, i]+m[i, j])/s; q[k+1] = (m[k, i]+m[i, k])/s; return q
def ease(t): t = np.clip(t, 0, 1); return t*t*(3-2*t)
def K(t, *keys, e=None):
    """smooth keys (frame, value[, 'snap'|'slow'|'lin'])"""
    if t <= keys[0][0]: return np.asarray(keys[0][1], float)
    for a, b in zip(keys[:-1], keys[1:]):
        if t <= b[0]:
            u = (t-a[0])/(b[0]-a[0]); m = b[2] if len(b) > 2 else 's'; u = {'s': ease(u), 'snap': 1-(1-u)**3.2, 'slow': u**2.4, 'lin': u, 'over': 1-(1-u)**2.2*math.cos(u*4.2)}[m]; return np.asarray(a[1], float)*(1-u)+np.asarray(b[1], float)*u
    return np.asarray(keys[-1][1], float)
def noise(t, seed, f=1.0):
    r = np.random.default_rng(seed); p = r.uniform(0, 6.28, 3); return (math.sin(t*f*.21+p[0])+.6*math.sin(t*f*.47+p[1])+.35*math.sin(t*f*.93+p[2]))/1.95
FING = ['thumb', 'index', 'middle', 'ring', 'pinky']

class Solver:
    def __init__(s, bones, gravity_chains=()):
        """bones: list (name, parent, head, tail) in armature space"""
        s.order = [b[0] for b in bones]; s.par = {b[0]: b[1] for b in bones}; s.h = {b[0]: np.array(b[2], float) for b in bones}; s.t = {b[0]: np.array(b[3], float) for b in bones}; H = s.h
        s.u = {n: nz(s.t[n]-s.h[n]) for n in s.order}; s.palm = {}
        for x in 'lr':
            sg = 1 if x == 'l' else -1; f = nz(H['middle_1_'+x]-H['hand_'+x]); side = nz(H['index_1_'+x]-H['pinky_1_'+x]); side = nz(side-f*(side@f)); n = np.cross(f, side)*(1 if x == 'l' else -1); 
            down = np.array([-sg*.8, 0, -.6]); n = n if n@down > 0 else -n; s.palm[x] = (f, side, n)
        s.chains = {}
        for n in s.order:
            p = n.split('_')
            if p[0] in ('skirt', 'veil', 'hair', 'coat') and p[-1].isdigit(): s.chains.setdefault('_'.join(p[:2]), []).append(n)
    def solve(s, P):
        D, pos = {}, {}; H = s.h; g = P.get
        def place(n, d): p = s.par[n]; D[n] = d; pos[n] = pos[p]+D[p]@(H[n]-H[p])
        D['hips'] = E(g('hips_r', (0, 0, 0))); pos['hips'] = H['hips']+np.asarray(g('hips_p', (0, 0, 0)), float)
        sp = np.asarray(g('spine', (0, 0, 0)), float); 
        for n, k in (('spine1', .28), ('spine2', .36), ('spine3', .36)): place(n, D[s.par[n]]@E(sp*k+np.asarray(g(n, (0, 0, 0)), float)))
        place('neck', D['spine3']@E(g('neck', (0, 0, 0)))); place('head', D['neck']@E(g('head', (0, 0, 0)))); place('jaw', D['head']@Rz(g('jaw_side', 0))@Rx(g('jaw', 0)))
        ey = g('eyes', (0, 0))
        for x in 'lr': place('eye_'+x, D['head']@Rz(ey[0])@Rx(ey[1]))
        for x, sg in (('l', 1), ('r', -1)):
            c = g('clav_'+x, (0, 0)); place('clavicle_'+x, D['spine3']@Rz(-sg*c[1])@Ry(-sg*c[0])); ua, fa, ha = 'upperarm_'+x, 'forearm_'+x, 'hand_'+x; ur, fr = nz(H[fa]-H[ua]), nz(H[ha]-H[fa]); hr = nz(np.array([-1., 0, 0])-ur*(-ur[0])); par = D['clavicle_'+x]; S = pos['clavicle_'+x]+par@(H[ua]-H['clavicle_'+x]); L1, L2 = np.linalg.norm(H[fa]-H[ua]), np.linalg.norm(H[ha]-H[fa]); ik = g('ik_'+x)
            a = g('arm_'+x, (10, 5, 0, 15)); ch = D['spine3'] if g('arm_space', 'chest') == 'chest' else np.eye(3); d = ch@np.array([sg*math.sin(R_(a[1])), -math.sin(R_(a[0]))*math.cos(R_(a[1])), -math.cos(R_(a[0]))*math.cos(R_(a[1]))]); w = 0 if ik is None else ik[2]
            base = axis(d, -sg*a[2])@minrot(ch@ur, d)@ch; Du = base; Df = Du@axis(hr, a[3]-6)
            if w > 0:
                T = np.asarray(ik[0], float); pole = nz(ik[1]); v = T-S; L = np.clip(np.linalg.norm(v), abs(L1-L2)+.01, (L1+L2)*.9985); v = nz(v); ca = (L1*L1+L*L-L2*L2)/(2*L1*L); pl = nz(pole-v*(pole@v)); El = S+v*L1*ca+pl*L1*math.sqrt(max(1-ca*ca, 0)); u = nz(El-S); f = nz(S+v*L-El); h = np.cross(u, f); h = nz(h) if np.linalg.norm(h) > 1e-3 else nz(np.cross(u, -pl))
                Iu = frame(u, h)@frame(ur, hr).T; If = frame(f, h)@frame(fr, hr).T
                if w < 1: Iu = slerp(Du, Iu, w); If = slerp(Df, If, w)
                Du, Df = Iu, If
            wr = g('wrist_'+x, (0, 0, 0)); f0, sd, pn = s.palm[x]      # flex (+ to the palm), deviation (+ to the thumb), twist (+ palm turns up/forward)
            Rw = axis(fr, sg*wr[2])@axis(np.cross(f0, pn), wr[0])@axis(np.cross(f0, sd), wr[1]); Dh = Df@Rw; ab = g('handabs_'+x)
            if ab is not None and ab[2] > 0: fd, nn = nz(ab[0]), np.asarray(ab[1], float); Dabs = frame(fd, nn)@frame(f0, pn).T; Dh = slerp(Dh, Dabs, ab[2])
            # share the forearm twist
            loc = Df.T@Dh; tw = twist_angle(loc, fr); Df2 = Df@axis(fr, tw*.30); place(ua, Du); place('upperarm_twist_'+x, Du) if 'upperarm_twist_'+x in H else None; place(fa, Df); 
            if 'forearm_twist_'+x in H: place('forearm_twist_'+x, Df@axis(fr, tw*.55))
            place(ha, Dh); cu = g('curl_'+x, 18); cu = {f: cu for f in FING} if np.isscalar(cu) else (dict(zip(FING, cu)) if not isinstance(cu, dict) else cu); spd = g('spread_'+x, 0); cax = np.cross(f0, pn)
            for i, f in enumerate(FING):
                c = cu[f]; c = (c*.8, c*1.1, c*.7) if np.isscalar(c) else c; ax = cax if f != 'thumb' else nz(cax*.45+pn*-.0+np.cross(nz(H['thumb_2_'+x]-H['thumb_1_'+x]), pn)*.55); k = 1 if f != 'thumb' else .55; sp_ = 0 if f == 'thumb' else (2.2-i)*spd
                for q in range(3): n = f'{f}_{q+1}_{x}'; place(n, D[s.par[n]]@(axis(np.cross(f0, sd), sp_) if q == 0 else np.eye(3))@axis(ax, c[q]*k))
        for x, sg in (('l', 1), ('r', -1)):
            th, sh, ft, to = 'thigh_'+x, 'shin_'+x, 'foot_'+x, 'toe_'+x; S = pos['hips']+D['hips']@(H[th]-H['hips']); an, ba = H[ft], H[to]; f = g('foot_'+x, None); f = dict(p=(0, 0, 0), pitch=0, yaw=0, toe=0) if f is None else f; Dft = Rz(f.get('yaw', 0))@Ry(f.get('roll', 0))@Rx(f.get('pitch', 0)); heel = np.array([an[0], an[1]+.04, 0.]); ball = np.array([ba[0], ba[1], 0.]); pv = ball if f.get('pitch', 0) >= 0 else heel
            T = pv+np.asarray(f['p'], float)+Dft@(an-pv); L1, L2 = np.linalg.norm(H[sh]-H[th]), np.linalg.norm(an-H[sh]); v = T-S; dist = np.linalg.norm(v); L = np.clip(dist, .2, (L1+L2)*.9988); v = nz(v); pole = nz(np.asarray(f.get('pole', D['hips']@Rz(f.get('yaw', 0)*.6)@np.array([sg*.10, -1, 0])), float)); ca = (L1*L1+L*L-L2*L2)/(2*L1*L); pl = nz(pole-v*(pole@v)); Kn = S+v*L1*ca+pl*L1*math.sqrt(max(1-ca*ca, 0)); u = nz(Kn-S); w = nz(S+v*L-Kn); ur, wr_ = nz(H[sh]-H[th]), nz(an-H[sh]); hr = nz(np.array([1., 0, 0])-ur*ur[0]); h = np.cross(u, w); h = nz(h) if np.linalg.norm(h) > 1e-3 else nz(np.cross(pl, -v)*-1); h = h if h@np.cross(v, pl) < 0 else h
            hh = nz(np.cross(pl, v)*-1); hh = hh if hh@h >= 0 else h; D_t = frame(u, h)@frame(ur, hr).T; D_s = frame(w, h)@frame(wr_, hr).T; place(th, D_t); place(sh, D_s); place(ft, Dft); toe = f.get('toe', None); toe = -max(f.get('pitch', 0), 0) if toe is None else toe; place(to, Dft@Rx(max(toe, -62))); s.stretch = max(getattr(s, 'stretch', 0), dist-(L1+L2))
        return D, pos
def slerp(A, B, t): 
    R = A.T@B; c = np.clip((np.trace(R)-1)/2, -1, 1); an = math.degrees(math.acos(c))
    if an < .01: return B
    if an > 179: ax = np.array([1., 0, 0])
    else: ax = np.array([R[2, 1]-R[1, 2], R[0, 2]-R[2, 0], R[1, 0]-R[0, 1]])
    return A@axis(ax, an*t)
def twist_angle(R, ax):
    q = quat(R); p = q[1:]@nz(ax); return math.degrees(2*math.atan2(p, q[0])+math.pi) % 360-180 if False else ((math.degrees(2*math.atan2(p, q[0]))+180) % 360)-180

PHYS = dict(skirt=dict(k=.045, drag=.10, g=5.5, r=.105, hull=.026, follow=.35, vmax=.030), veil=dict(k=.004, drag=.16, g=8.0, r=.025, follow=.72, vmax=.022), hair=dict(k=.006, drag=.18, g=9.0, r=.012, follow=.80, vmax=.020), coat=dict(k=.10, drag=.14, g=4.0, r=.07, hull=.03))
def seg_push(p, a, b, r):
    ab = b-a; t = np.clip(((p-a)@ab)/(ab@ab+1e-9), 0, 1); d = p-(a+t[:, None]*ab); l = np.linalg.norm(d, axis=1)+1e-9; m = l < r; p = p.copy(); p[m] += (d[m]/l[m][:, None])*(r-l[m])[:, None]; return p
def simulate(sol, frames, loop, fps=30, sub=4, colliders=None, floor=.012, wind=None):
    """adds the chain bones to every solved frame. Rest shape pull + gravity + collisions, all chains of one kind at once"""
    n = len(frames); groups = {}
    for c, bs in sol.chains.items(): groups.setdefault(c.split('_')[0], []).append(bs)
    seq = list(range(n)) if not loop else list(range(n-1))*3; warm = 70
    for kind, chs in groups.items():
        ph = PHYS[kind]; nb = len(chs[0]); root = sol.par[chs[0][0]]; J = np.array([[sol.h[b] for b in ch]+[sol.t[ch[-1]]] for ch in chs]); L = np.linalg.norm(np.diff(J, axis=1), axis=2); X = None; out = [None]*n; dt = 1/fps/sub
        def targets(D, pos): return pos[root]+(J-sol.h[root])@D[root].T
        def step(X, V_, D, pos, D1, pos1, a):
            Dr = D[root] if a >= 1 else slerp(D[root], D1[root], a) if D1 is not D else D[root]; pr = pos[root]*(1-a)+pos1[root]*a; T = pr+(J-sol.h[root])@Dr.T; Xo = X.copy(); carry = (pos1[root]-pos[root])/sub*ph.get('follow', .3); X = X+carry; V_ = V_+carry; Xo = X.copy(); vel = (X-V_)*(1-ph['drag']); vel *= np.minimum(1, ph.get('vmax', .05)/(np.linalg.norm(vel, axis=-1, keepdims=True)+1e-9)); X = X+vel; X[..., 2] -= ph['g']*dt*dt; 
            # pull towards the shape the parent segment asks for
            X[:, 0] = T[:, 0]
            for j in range(1, nb+1):
                if j == 1: want = X[:, 0]+(T[:, 1]-T[:, 0])
                else:
                    want = X[:, j-1]+(T[:, j]-T[:, j-1]); d0 = X[:, j-1]-X[:, j-2]; r0 = T[:, j-1]-T[:, j-2]
                    want = want+.5*(d0/np.linalg.norm(d0, axis=1, keepdims=True)-r0/np.linalg.norm(r0, axis=1, keepdims=True))*L[:, j-1:j]
                X[:, j] += (want-X[:, j])*ph['k']*(1.6 if j == 1 else 1)
            hull = None
            if kind in ('skirt', 'coat'):      # the cloth is stretched around the convex hull of both legs
                Dh = Dr; ax_ = Dh@np.array([0, 0, -1.]); er = J[:, -1]-sol.h[root]; er = er*[1, 1, 0]; er = er/np.linalg.norm(er, axis=1, keepdims=True); er = er@Dh.T; c0 = pr; Q = []
                for x in 'lr':
                    q = {b: pos[b+'_'+x]*(1-a)+pos1[b+'_'+x]*a for b in ('thigh', 'shin', 'foot', 'toe')}; tp = q['toe']+(D1['toe_'+x]@(sol.t['toe_'+x]-sol.h['toe_'+x])); Q += [(q['thigh']*(1-t)+q['shin']*t, .085-.02*t) for t in (.35, .6, .85, 1)]+[(q['shin']*(1-t)+q['foot']*t, .065) for t in (.25, .5, .75, 1)]+[(q['toe'], .06), (tp, .045)]
                Qp = np.array([q for q, _ in Q])-c0; Qr = np.array([r for _, r in Q])+ph.get('hull', .035); qs_ = Qp@er.T; hull = (Qp@ax_, np.where(qs_ > 0, qs_*1.05, qs_)+Qr[:, None], ax_, er, c0)      # 1.05: chord of the 10-sided ring
            for it in range(2):
                for j in range(1, nb+1):
                    p = X[:, j]
                    for (na, ta, nb_, tb, r) in (colliders or {}).get(kind, ()):
                        A = pos[na]*(1-a)+pos1[na]*a+D[na]@np.asarray(ta); B = pos[nb_]*(1-a)+pos1[nb_]*a+D[nb_]@np.asarray(tb); p = seg_push(p, A, B, r+ph['r'])
                    if hull is not None:
                        qh, qs, ax_, er, c0 = hull; ph_ = (p-c0)@ax_; win = L[:, j-1]*.62; pen = np.maximum(np.abs(qh[:, None]-ph_[None])-win[None], 0); need = (qs-pen*3.0).max(0); sd = ((p-c0)*er).sum(1); p = p+er*np.maximum(need-sd, 0)[:, None]
                    lo = floor+(.0 if kind == 'skirt' else .02); under = p[:, 2] < lo; p[under, 2] = lo; Xo[under, j, :2] += (X[under, j, :2]-Xo[under, j, :2])*.0; d = p-X[:, j-1]; X[:, j] = X[:, j-1]+d/(np.linalg.norm(d, axis=1, keepdims=True)+1e-9)*L[:, j-1:j]
            return X, Xo
        D, pos = frames[0][:2]; X = targets(D, pos)
        if kind in ('veil', 'hair'):       # start hanging, not in the direction the skull happens to point
            for j in range(1, nb+1): d = (X[:, j]-X[:, j-1])*0+np.array([0, 0, -1.])+.35*(D['hips']@np.array([0, 1., 0]) if kind == 'veil' else 0); X[:, j] = X[:, j-1]+d/np.linalg.norm(d, axis=1, keepdims=True)*L[:, j-1:j]
        V_ = X.copy()
        for _ in range(warm*sub): X, V_ = step(X, V_, D, pos, D, pos, 0)
        for q, i in enumerate(seq):
            D0, p0 = frames[seq[q-1]][:2] if q else frames[i][:2]; D1, p1 = frames[i][:2]
            for k in range(sub): X, V_ = step(X, V_, D0, p0, D1, p1, (k+1)/sub)
            out[i] = X.copy()
        if loop:
            out[n-1] = out[0].copy(); m = min(8, n//4)
            for k in range(m): w = (k+1)/(m+1)*.5; out[n-1-m+k+0] = out[n-1-m+k]  # third lap is periodic already
        for i in range(n):
            D, pos = frames[i][:2]
            for c, ch in enumerate(chs):
                Dp = D[root]
                for j, b in enumerate(ch):
                    want = nz(out[i][c, j+1]-out[i][c, j]); Db = minrot(Dp@sol.u[b], want)@Dp; D[b] = Db; pos[b] = out[i][c, j]; Dp = Db
    return frames

def bake(name, sol, frames, rig, fps=30, skip=()):
    """write one action; frames: list of (D, pos); skip: bones that get no keys (runtime springs own them)"""
    import bpy
    act = bpy.data.actions.new(name); act.use_fake_user = True; slot = act.slots.new(id_type='OBJECT', name=rig.name); cb = act.layers.new('L').strips.new(type='KEYFRAME').channelbag(slot, ensure=True); n = len(frames); T = np.arange(n, dtype=np.float32)
    rest = {b: np.array(rig.data.bones[b].matrix_local.to_3x3()) for b in sol.order}
    def curve(path, i, vals, grp):
        fc = cb.fcurves.new(path, index=i, group_name=grp) if True else None; fc.keyframe_points.add(n); co = np.empty(n*2, np.float32); co[0::2] = T; co[1::2] = vals; fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', np.full(n, 1, np.int32)); fc.update()
    for b in sol.order:
        if b in skip: continue
        R = rest[b]; p = sol.par[b]; Q = np.array([quat(R.T@((D[p].T@D[b]) if p else D[b])@R) for D, _ in frames])
        for i in range(1, n):
            if Q[i]@Q[i-1] < 0: Q[i] = -Q[i]
        for k in range(4): curve(f'pose.bones["{b}"].rotation_quaternion', k, Q[:, k], b)
        if p is None:
            loc = np.array([R.T@(pos[b]-sol.h[b]) for _, pos in frames])
            for k in range(3): curve(f'pose.bones["{b}"].location', k, loc[:, k], b)
    act.use_frame_range = True; act.frame_start = 0; act.frame_end = n-1; return act
def lagged(series, tau, loop):
    """critically damped follow-through on a parameter series (frames x k)"""
    a = np.asarray(series, float); n = len(a); x = a[0].copy(); v = np.zeros_like(x); o = np.empty_like(a); laps = 3 if loop else 1; w = 1/max(tau, 1e-3); m = n-1 if loop else n
    for l in range(laps):
        for i in range(m): 
            for _ in range(4): v = v+(w*w*(a[i]-x)-2*w*v)*.25; x = x+v*.25
            o[i] = x
    if loop: o[-1] = o[0]
    return o
