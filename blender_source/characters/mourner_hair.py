"""Hair of the Mourner: combed scalp shell, long wet locks, tangled strands that cling to the face. Head space (cm). -> mourner_build/hair.pkl
UV: u across the card, v along it. Atlas: u 0-.24 dense scalp hair, .25-.75 four lock variants, .76-1 stray strands (upper part), lashes in the lowest strip."""
import numpy as np, pickle
from mourner_sdf import *
from mourner_dims import HEAD_S, HEAD_O, hairline
from mourner_head import head_sdf, asym
from mourner_bodysdf import body_sdf
rng = np.random.default_rng(77); PART = .55
def obst(p, off):      # head (inflated by off) united with the clothed torso, in head space
    if p[..., 2].min() > -12: return head_sdf(p)-off
    b = (body_sdf(p*HEAD_S+HEAD_O, True)-2.6)/HEAD_S; return smin(head_sdf(p)-off, b, 1.2)
def surf(d, o=V(0, -1.2, 2.2)):
    t = np.full(len(d), 14.0)
    for _ in range(50): t = t-np.clip(head_sdf(o+d*t[:, None]), -1, 1)*.9
    return o+d*t[:, None]
cards = []
def card(P, width, u0, u1, v0, v1, layer, chain_w=None, flip=False):
    """ribbon along the path, facing away from the head"""
    P = np.asarray(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)+1e-9; N = grad(lambda q: obst(q, 0), P)
    for _ in range(3): N[1:-1] = (N[:-2]+N[1:-1]*2+N[2:])/4
    N -= T*(N*T).sum(1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True)+1e-9; S = np.cross(T, N); w = np.broadcast_to(width, len(P))[:, None]/2
    n = len(P); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); vv = v0+(v1-v0)*L/L[-1]
    v = np.stack([P-S*w, P+N*w*.35, P+S*w], 1).reshape(-1, 3); uv = np.stack([np.tile([u0, (u0+u1)/2, u1], n), np.repeat(vv, 3)], -1)
    nr = np.stack([N-S*.55, N, N+S*.55], 1).reshape(-1, 3); nr /= np.linalg.norm(nr, axis=1, keepdims=True)
    F = [(i*3+k, i*3+k+1, i*3+k+4, i*3+k+3) for i in range(n-1) for k in range(2)]
    cards.append(dict(v=v, n=nr, uv=uv, f=np.array(F), layer=layer, t=np.repeat(L/L[-1], 3), L=L[-1]))

# ---- 1. scalp shell: a fitted cap in strips that run from the parting outward (opaque, combed flat, wet)
def cap():
    na, nr = 40, 12
    for s in (1, -1):
        V_, U_ = [], []
        # roots along the parting (front hairline -> crown -> nape), ends along the lower hairline of that side
        for i in range(na+1):
            t = i/na; e = np.radians(np.interp(t, [0, .5, .78, 1], [28, 95, 140, 208])); d0 = V(PART/8*max(np.sin(e), 0)*(1-t), np.cos(e), np.sin(e)); az = np.interp(t, [0, .25, .55, 1], [4, 52, 95, 180])*s
            z = hairline(az)-.35; a = np.radians(az); d1 = None
            tgt = surf(np.array([[np.sin(a)*np.cos(k), np.cos(a)*np.cos(k), np.sin(k)] for k in np.radians(np.linspace(-65, 40, 80))])); d1 = tgt[np.argmin(np.abs(tgt[:, 2]-z))]-V(0, -1.2, 2.2); d1 /= np.linalg.norm(d1); d0 /= np.linalg.norm(d0)
            D = np.array([d0*(1-k)+d1*k+V(s*.45, 0, .12)*np.sin(k*np.pi)*(1-t)**.3*(np.dot(d0, d1) < .6) for k in np.linspace(0, 1, nr+1)]); D /= np.linalg.norm(D, axis=1, keepdims=True); P = surf(D)
            k = np.linspace(0, 1, nr+1); n = grad(head_sdf, P); th = .12+.55*np.sin(np.clip(k*1.2, 0, 1)*np.pi)**.7*(.7+.3*np.sin(i*2.1))+.10*np.sin(i*1.35+k*3)
            V_.append(P+n*th[:, None]*np.clip(1.15-k*1.0, .12, 1)[:, None]**.35); U_.append(np.stack([np.full(nr+1, (t*3.0*.24) % 1e9), k*.9+.05], -1))
        V_ = np.array(V_); F, UV = [], []
        for i in range(na):
            for j in range(nr):
                F.append((i*(nr+1)+j, (i+1)*(nr+1)+j, (i+1)*(nr+1)+j+1, i*(nr+1)+j+1)); c = i % 13; 
                ua, ub = c/13*.24, (c+1)/13*.24; UV.append([(ua, U_[i][j][1]), (ub, U_[i][j][1]), (ub, U_[i][j+1][1]), (ua, U_[i][j+1][1])])
        cards.append(dict(v=V_.reshape(-1, 3), n=None, uvq=np.array(UV), f=np.array(F), layer='cap', t=np.zeros((na+1)*(nr+1)), L=1))
cap()

# ---- 2. locks
def grow(root, d0, length, off, step=1.35, grav=.42, wander=.10, stick=1.0, seed=0, aim=None):
    r = np.random.default_rng(seed); p = np.array(root, float); d = np.array(d0, float); d /= np.linalg.norm(d); P = [p.copy()]; ph = r.uniform(0, 6.28, 3); fr = r.uniform(.12, .34, 3); l = 0
    while l < length:
        w = np.sin(l*fr+ph)*wander; g = V(0, 0, -1)*grav*(1+.05*l); d = d*.92+g+w+(aim*.05 if aim is not None else 0); d /= np.linalg.norm(d); q = p+d*step; o = off*(1-.0*l)
        for _ in range(3):
            s = float(obst(q[None], o)[0])
            if s < 0 or (stick and s < 1.0 and q[2] > -9): q = q-grad(lambda x: obst(x, o), q[None])[0]*np.clip(s, -1, .35*stick)
        d = q-p; d /= np.linalg.norm(d); p = q; P.append(p.copy()); l += step
    P = np.array(P); 
    for _ in range(2): P[1:-1] = (P[:-2]+2*P[1:-1]+P[2:])/4
    n = int(np.clip(round(length/5.2), 6, 13)); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); u = np.linspace(0, 1, n+1)**1.12*L[-1]; return np.stack([np.interp(u, L, P[:, k]) for k in range(3)], -1)
def at(az, z):
    a = np.radians(az); D = np.array([[np.sin(a)*np.cos(k), np.cos(a)*np.cos(k), np.sin(k)] for k in np.radians(np.linspace(-60, 89, 150))]); P = surf(D); return P[np.argmin(np.abs(P[:, 2]-z))]
def lock(az, z, width, length, off, d0, layer, var=None, **k):
    r = at(az, z); n = grad(head_sdf, r[None])[0]; P = grow(r+n*off*.6, d0, length, off, seed=int(rng.integers(1e6)), **k)
    m = len(P); t = np.linspace(0, 1, m); w = width*(np.clip(t/.12, .35, 1))*(1-.65*np.clip((t-.45)/.55, 0, 1)); var = rng.integers(4) if var is None else var; u = .25+var*.125
    if rng.random() < .5: card(P, w, u+.004, u+.121, .13, .995, layer)
    else: card(P, w, u+.121, u+.004, .13, .995, layer)
for s in (1, -1):
    for i in range(24):          # front curtains, from the hairline and the side of the head, falling in front of the shoulders
        az = s*rng.uniform(34, 92); z = hairline(az)+rng.uniform(-.2, 3.4); lock(az, z, rng.uniform(1.5, 2.8), rng.uniform(38, 66), rng.uniform(.45, 1.15), V(s*.6, rng.uniform(-.6, -.1), -.6), 'front', aim=V(s*.10, .30, 0), wander=.07)
    for i in range(9):           # thin tangled ones crossing the others
        az = s*rng.uniform(30, 75); z = hairline(az)+rng.uniform(0, 1.6); lock(az, z, rng.uniform(.6, 1.1), rng.uniform(26, 58), rng.uniform(.7, 1.2), V(s*.4, .0, -.8), 'front', var=3, aim=V(0, .30, 0), wander=.16)
    for i in range(20):          # back, under the veil
        az = s*rng.uniform(88, 178); z = rng.uniform(-6, 5); lock(az, z, rng.uniform(2.2, 3.4), rng.uniform(36, 60), rng.uniform(.5, 1.0), V(s*.3, -.4, -.7), 'back', wander=.08)
# ---- 3. wet strands stuck to the face
for az, z, L, w, d in [(16, 6.8, 13, .55, (.45, .2, -1)), (-10, 6.9, 17, .5, (-.35, .2, -1)), (-22, 6.7, 24, .7, (-.30, .1, -1)), (33, 6.2, 26, .7, (-.05, .3, -1)), (40, 5.4, 30, .8, (-.05, .3, -1)), (-38, 5.6, 21, .6, (.12, .3, -1)), (-47, 4.0, 30, .8, (.05, .4, -1)), (52, 2.6, 24, .6, (-.10, .5, -1)), (4, 6.9, 9, .4, (.2, .3, -1))]:
    r = at(az, z+.4); P = grow(r, V(*d), L, .10, step=.8, grav=.10, wander=.10, stick=1.0, seed=int(rng.integers(1e6))); t = np.linspace(0, 1, len(P)); card(P, w*(1-.6*t), .765, .985, .15, .99, 'stray')
for c in cards:      # follow the facial asymmetry
    c['v'] = asym(c['v'])
pickle.dump(cards, open('mourner_build/hair.pkl', 'wb')); print(len(cards), 'cards', sum(len(c['f'])*2 for c in cards), 'tris')
