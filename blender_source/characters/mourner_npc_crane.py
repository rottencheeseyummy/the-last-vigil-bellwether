# Mrs. Edith Crane: neat 1994 wool coat over a skirt. Executed inside mourner_npc_build.py
import mourner_npc_head as CH
def cut_sdf(p):      # the V of the lapels, filled with an ivory blouse that closes round the neck
    f, z = p[..., 1], p[..., 2]; k = smin(4.6+.16*(132.5-z)-f, 132.5-z, .5); return smax(smin(ell(p, (0, 4.6, 137.0), (5.9, 7.2, 15.0)), ell(p, (0, -1.2, 141), (6.4, 5.4, 8.5)), .8), k, .4)
def lapel(p):      # >0 inside; front view outline with a notch
    X, f, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; v = 5.9*np.sqrt(np.clip(1-((z-137)/27.)**2, 0, 1))*np.clip((z-107.5)/16, 0, 1); xo = v+np.interp(z, [107.5, 112, 126.4, 126.9, 127.6, 128.2, 134], [0, 2.4, 5.6, 3.0, 3.0, 4.9, 3.6]); return np.where(f > 0, np.minimum(xo-X, (z-107.5)*.5), -5.)
def coat_sdf(p):
    q = p.copy(); q[..., 0] = np.sqrt(p[..., 0]**2+.05); z = p[..., 2]; f = p[..., 1]
    d = ell(q, (0, -1.6, 121), (15.6, 10.6, 14)); d = smin(d, ell(q, (6.2, 5.2, 119), (6.6, 5.6, 6.5)), 4); d = smin(d, ell(q, (0, -1.0, 106), (14.3, 10.2, 13)), 5); d = smin(d, ell(q, (0, -1.6, 92), (18.2, 13.2, 15)), 5)
    th = np.arctan2(p[..., 0], p[..., 1]); fold = .55*np.sin(th*7+.6*np.sin(th*3))*smooth(92, 60, z); k_ = smax(smax(cone(p, 46, 94, (21.5, 16.8), (17.6, 12.7), (0, -1.6))-fold, 50.5-z, .4), z-92, 8); d = smin(d, k_, 5)
    d = smin(d, cap(q, (4.5, -2.4, 131.0), (14.0, -2.4, 128.6), 4.6, 4.9), 3)
    a, b, c = J['upperarm'], J['forearm'], J['hand']; arm_ = chain(q, [a+V(-.6, 0, -.4), a*.5+b*.5, b, b*.45+c*.55, c-D._b*1.2], [5.4, 5.0, 4.7, 4.4, 4.3], 2)
    arm_ = arm_-.22*np.sin(((q-b)@D._a)*.95+np.sin(q[..., 1]*.5))*np.exp(-(((q-b)@D._a)/7)**2); arm_ = smax(arm_, (q-(c-D._b*2.6))@D._b, .5); arm_ = smax(arm_, -cap(q, c-D._b*5.5, c+D._b*4, 3.05), .4); d = smin(d, arm_, 2.2)
    d = smax(d, -cut_sdf(p), .5); col_ = ecap(q, V(0, -8.0, 134.6), V(4.6, -7.0, 134.4), 2.7, 2.5, (0, 1, .2), .42)
    col_ = smin(col_, chain(q, [(4.6, -7.0, 135.0), (7.4, -3.2, 133.8), (7.4, 2.6, 130.6), (6.4, 5.6, 127.0)], [1.35, 1.35, 1.6, 1.2], .8), .6); d = smin(d, col_, .5)
    d = d-.42*smooth(1.6, 1.9, p[..., 0]*-1+4.2)*smooth(0, 3, f)*smooth(115, 110, z)*smooth(1.0, .6, np.abs(p[..., 0]+0)/26)      # the right front laps over the left
    pk = np.maximum(np.abs(q[..., 0]-11.2)-5.0, np.abs(z-(90.5+.12*(q[..., 0]-11)))-2.2); d = d-.38*smooth(.35, -.35, pk)*smooth(0, 4, f)       # pocket flaps
    return d-.55*smooth(-.35, .35, lapel(p))
def skirt_sdf(p): z = p[..., 2]; th = np.arctan2(p[..., 0], p[..., 1]); d = smax(cone(p, 40, 62, (17.2, 13.6), (17.6, 13.0), (0, -1.4))-.35*np.sin(th*5), np.abs(z-53)-11.5, .4); return smax(d, -smax(cone(p, 40, 62, (15.8, 12.2), (15.8, 11.4), (0, -1.4)), z-50, .5), .3)
def leg_sdf(p):
    k, a, b, t = J['knee'], J['ankle'], J['ball'], J['toe']; d = chain(p, [V(8.1, .2, 62), k+V(0, .6, 0), k*.68+a*.32+V(0, -1.3, 0), k*.3+a*.7, a+V(0, 0, 0)], [6.4, 5.0, 5.1, 3.5, 2.7], 1.6); sh = chain(p, [a+V(.1, -3.4, -4.0), a+V(.2, 3, -4.2), b+V(0, 0, 1.0), t+V(-.2, .4, .5)], [2.7, 2.6, 2.7, 1.9], 2.0); d = smin(d, chain(p, [a, b+V(0, -2, 1.6)], [2.6, 2.1], 1), 1.4); d = smin(d, sh-.1, .3)
    z = p[..., 2]; foot = np.minimum(cap(p*[1, 1, 0], V(b[0], b[1], 0), V(t[0]-.2, t[1]+.1, 0), 3.2, 2.2), cap(p*[1, 1, 0], V(a[0], -4.6, 0), V(b[0], b[1], 0), 2.5, 3.0)); lift = np.interp(p[..., 1], [-6, 0, 7, 11], [3.4, 2.9, .6, 0]); d = smin(d, smax(foot, np.abs(z-.5-lift)-.42, .12), .35); d = smin(d, smax(cap(p*[1, 1, 0], V(a[0], -4.9, 0), V(a[0], -3.0, 0), 2.1), np.abs(z-1.7)-1.7, .15), .3); return smax(d, -z, .1)
coat = clay(coat_sdf, (-62, -24, 42), (62, 22, 142), .8, 7600); coat = (coat[0], np.zeros((0, 4), int), np.vstack([coat[1][:, [0, 1, 2]], coat[1][:, [0, 2, 3]], coat[2]]));      # triangles: bent quads at the lapels would fold over in UV space
sk_ = clay(skirt_sdf, (-22, -19, 38), (22, 16, 68), .7, 1100); lg = clay(leg_sdf, (-1, -11, -1), (18, 21, 66), .35, 1500)
bw = lambda v, f: W(v, ('hips', 'spine1', 'spine2', 'spine3', 'clavicle', 'upperarm', 'forearm', 'thigh', 'neck'), f, skirt=lambda p: (np.abs(p[:, 0]) < 27).astype(float))
def W_leg(x): return lambda v, f: W(v, ('thigh', 'shin', 'foot', 'toe'), f, it=4)
cc = [simple(coat, 'crane_coat', 'coat', 'coat', bw, (0, 0, .78, 1)), simple(sk_, 'crane_coat', 'coat', 'skirt', lambda v, f: W(v, ('hips', 'thigh'), f, skirt=lambda p: np.ones(len(p))), (.785, .5, 1, 1))]
for z in (109, 98.5, 88):      # big covered buttons
    c = project(coat_sdf, np.array([[1.2, 15, z]]), 30)[0]; P, Qq = [c+V(0, .55, 0)], []
    for r, h in ((.9, .52), (1.35, .30), (1.4, -.1)): P += [c+V(np.cos(t)*r, h, np.sin(t)*r) for t in np.linspace(0, 2*np.pi, 14, endpoint=False)]
    P = np.array(P); Q = np.array([(1+k*14+i, 1+(k+1)*14+i, 1+(k+1)*14+(i+1) % 14, 1+k*14+(i+1) % 14) for k in range(2) for i in range(14)]); T = np.array([(0, 1+i, 1+(i+1) % 14) for i in range(14)]); g = np.tile(V(0, 1, 0), (len(P), 1))
    if (vnormals(P, [Q, T])*g).sum(1).mean() < 0: Q, T = Q[:, ::-1], T[:, ::-1]
    uv = (P[:, [0, 2]]-c[[0, 2]])/3*.05+[.83, .06]; topaint('coat', 'button', P, Q, T, uv[Q], uv[T]); w = W(np.repeat(c[None], len(P), 0), ('hips', 'spine1', 'spine2', 'thigh'), [Q], it=0); cc.append(dict(v=P, q=Q, t=T, mat='crane_coat', uq=uv[Q], ut=uv[T], w=w))
emit('Crane_Coat', cc)
v, q, t = lg; uq, ut = unwrap(v, q, t); topaint('shoes', 'leg', v, q, t, uq, ut); emit('Crane_Legs', [dict(v=v*[s, 1, 1], q=q if s > 0 else q[:, ::-1], t=t if s > 0 else t[:, ::-1], mat='crane_shoes', uq=uq if s > 0 else uq[:, ::-1], ut=ut if s > 0 else ut[:, ::-1], w=W(v*[s, 1, 1], ('thigh', 'shin', 'foot', 'toe'), [q, t], it=4)) for s in (1, -1)])
hc = hands()
# the keys she hands over: a ring held in the curled right hand
c0 = np.array(BI['keys_r'][2]); dn = V(0, 0, -1); sd = u_((V(0, 1, 0)@HM)*[-1, 1, 0]); P, Q = torus(c0+dn*1.5, sd, 1.9, .13, 22, 6); KW = lambda P: {'keys_r': np.ones(len(P))}; kk = [dict(v=P, q=Q, t=[], mat='mourner_metal', uq=np.full((len(Q), 4, 2), .75), w=KW(P))]
for i, (a, ln) in enumerate(((-.5, 5.2), (-.1, 6.2), (.35, 4.6), (.8, 5.6))):
    top = c0+dn*1.5+(dn*np.cos(a)+np.cross(sd, dn)*np.sin(a))*1.9; e = u_(V(0, 0, -1)+sd*.10*(i-1.5)+np.cross(sd, dn)*(-.24+.16*i)); s2 = u_(np.cross(e, sd+V(.2*i, 0, 0))); P, Q = torus(top+e*.7, np.cross(e, s2), .72, .13, 12, 5); kk.append(dict(v=P, q=Q, t=[], mat='mourner_metal', uq=np.full((len(Q), 4, 2), .75), w=KW(P)))
    for (y0, y1, x0, x1) in ((1.3, 1.3+ln, -.16, .16), (ln*.86, ln*.98+.3, .1, .85), (ln*.66, ln*.76, .1, .62)):
        o = np.cross(e, s2); P = np.array([top+e*y+s2*x+o*w for y in (y0, y1) for x in (x0, x1) for w in (-.10, .10)]); Q = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); Q = Q if (vnormals(P, [Q])*(P-P.mean(0))).sum() > 0 else Q[:, ::-1]; kk.append(dict(v=P, q=Q, t=[], mat='mourner_metal', uq=np.full((6, 4, 2), .75), w=KW(P)))
emit('Crane_Hands', hc); emit('Crane_Keys', kk)
# ---- head
ch = []; KEYS = ['blink', 'jaw_open']; MM = dict(mourner_face='crane_face', mourner_mouth='mourner_mouth', mourner_eye='crane_eye', mourner_cornea='mourner_cornea', mourner_teeth='crane_teeth', mourner_hair='mourner_hair')
for i, p in enumerate(HD['parts']):
    rel = .22*p['keys']['blink'] if 'blink' in p['keys'] else 0; v = p['v']+HO+rel; q, t = p['q'], p['t']      # lids at rest sit a little lower than on the open cage
    nm = p['name']; s = p['eye']; p['keys'].update({k: d*.78 for k, d in p['keys'].items() if k == 'blink'})
    if nm == 'face': o = v-HO-V(0, 0, -3); o[:, 2] *= .2
    elif s or nm.startswith(('caruncle', 'tongue')): o = v-v.mean(0)
    elif nm.startswith('teeth'): o = v-np.repeat(v.reshape(-1, 61, 3).mean(1), 61, 0)
    elif nm.startswith('gum'): o = np.tile(V(0, 0, 1 if 'low' in nm else -1), (len(v), 1))
    elif nm.startswith('ear'): o = np.tile(V(1 if nm.endswith('l') else -1, 0, 0), (len(v), 1))
    else: o = np.tile(V(0, 1, .3), (len(v), 1))
    fl = (vnormals(v, [q, t])*o).sum(1).mean() < 0; uv = p['uv']; uq, ut = uv if isinstance(uv, tuple) else (uv, None)
    if fl: q, t = q[:, ::-1], t[:, ::-1]; uq = None if uq is None else uq[:, ::-1]; ut = None if ut is None else ut[:, ::-1]
    jw = p['jaw']; w = {'eye_'+('l' if s > 0 else 'r'): np.ones(len(v))} if s else dict(jaw=jw, head=1-jw); c = dict(v=v, q=q, t=t, keys=p['keys'], w=w)
    if nm == 'face':
        raw = p['raw']; low = raw[:, 2] < -22.0; sq, st = p['qm'] == 0, p['tm'] == 0; a, b = pack(unwrap(v, q[sq], t[st], .004), (0, .13, 1, 1)); UQ = np.full((len(q), 4, 2), .9); UT = np.full((len(t), 3, 2), .9); pl = lambda f: np.stack([.02+np.clip((raw[f][..., 1]-2)/8, 0, 1)*.44, np.clip((raw[f][..., 2]+12)/9, 0, 1)], -1); UQ[sq] = a; UT[st] = b; UQ[~sq] = pl(q[~sq]); UT[~st] = pl(t[~st]); topaint('face', 'face', v, q[sq], t[st], a, b, raw=raw)
        z = raw[:, 2]-np.clip(-raw[:, 1], 0, 6)*.35; hw = smooth(-17.5, -8.5, z); c.update(uq=UQ, ut=UT, mq=np.where(sq, 'crane_face', 'mourner_mouth').tolist(), mt=np.where(st, 'crane_face', 'mourner_mouth').tolist(), w=dict(jaw=jw, head=(1-jw)*hw, neck=(1-jw)*(1-hw)*(1-smooth(-18.5, -22, raw[:, 2])), spine3=(1-jw)*(1-hw)*smooth(-18.5, -22, raw[:, 2])))
    elif nm.startswith('ear'): a, b = pack(unwrap(v, q, t), (0, 0, .12, .12) if nm.endswith('l') else (.13, 0, .25, .12)); c.update(uq=a, ut=b, mat='crane_face'); topaint('face', nm, v, q, t, a, b, raw=p['raw'])
    else:
        if nm.startswith('eye'): uq = .5+(uq-.5)*2; uq = .5+(uq-.5)*np.minimum(1, .49/np.maximum(np.linalg.norm(uq-.5, axis=-1, keepdims=True), 1e-6))
        c.update(uq=uq, ut=ut, mat=MM[p['mat']])
    ch.append(c)
# hair: swept back from the forehead into a low knot; ears stay free
def hair_sdf(p):
    q = p-HO; q0 = q.copy(); q0[..., 0] = np.sqrt(q[..., 0]**2+.01); x, f, z = q0[..., 0], q0[..., 1], q0[..., 2]; az = np.degrees(np.arctan2(x, f+1.2)); hl = CH.hairline(az, q[..., 0])
    vol = -.16+.62*smooth(-.1, 1.5, z-hl)+.75*smooth(.8, 5, z-hl)+.55*smooth(3, 8, z)*smooth(-4, 5, f); ang = np.arctan2(q[..., 0], z-1.0)      # starts under the skin: hair grows out of the scalp, no rim
    wv = 2.2*np.sin(f*.33+q[..., 0]*.2); lk = .5*np.sin(ang*11+wv*.6)+.32*np.sin(ang*23+wv+1.3*np.sin(f*.5))+.2*np.sin(ang*41-wv*1.3); vol = vol+.17*lk*smooth(.1, 2.2, z-hl)*(.65+.35*np.sin(ang*3.7+f*.25)); d = smax(CH.head_sdf(q)-vol, (hl-.7-z)*.75, .5)
    r = q-V(0, -11.0, -1.2); k = np.arctan2(r[..., 0], r[..., 2]); bun = ell(q, (0, -10.8, -1.2), (4.2, 3.0, 3.7))-.16*np.sin(k*3+np.linalg.norm(r, axis=-1)*2.6); return smin(d, bun, .7)
hm = clay(hair_sdf, HO+V(-10, -16, -11), HO+V(10, 11, 13), .32, 3200); hair = simple(hm, 'crane_hair', 'hair', 'hair', dict(head=1.0))
# loose strands: they cross the hairline, hang at the temples and the nape, and stand off crown and knot
def strands():
    g = np.random.default_rng(11); skin = lambda p: np.minimum(CH.head_sdf(p-HO), hair_sdf(p)); BUN = V(0, -10.8, -1.2)+HO; cen = hair['v'][hair['q']].mean(1); cuv = hair['uq'].mean(1); S = []
    U = lambda a: a/(np.linalg.norm(a, axis=-1, keepdims=True)+1e-9); un = lambda a, b, n: g.uniform(a, b, n)
    def start(az, dz): a = np.radians(az); return project(skin, HO+np.stack([np.sin(a)*9, np.cos(a)*9-1.2, CH.hairline(np.abs(az), az)+dz], -1), 30)      # all strands of a kind advance together
    def comb(p, ln, lift, r, n=9, wob=.12):      # follows the head towards the knot, rising a little in the middle
        N = len(p); w = g.normal(0, wob, N); w0 = un(0, 6, N); P = []
        for i in range(n):
            t = i/(n-1); nn = grad(skin, p); P.append(p+nn*(.02+lift*np.sin(np.pi*t)**1.3)[:, None]); k = smooth(-1, 5, p[:, 1]-HO[1])[:, None]; d = U(BUN-p)*(1-k)+U(V(0, -.7, 1))*k; d = U(d-nn*(d*nn).sum(1, keepdims=True)); d = U(d+np.cross(nn, d)*(w+.10*np.sin(w0+t*5))[:, None]); p = project(skin, p+d*(ln/(n-1))[:, None], 4)
        S.extend(zip(np.stack(P, 1), r))
    def hang(p, ln, r, out, back, n=10):      # falls under its own weight, with a slight curl
        N = len(p); nn = grad(skin, p); c = un(0, 6, N); P = []
        for t in np.linspace(0, 1, n):
            o = p+nn*(.03+out*np.sin(np.pi*min(t*.8, .5)))[:, None]+np.stack([np.sin(c+t*4.5)*.18*t, back*t+np.cos(c+t*4)*.22*t, -ln*t], -1); d = skin(o); P.append(o+grad(skin, o)*np.maximum(.05-d, 0)[:, None])
        S.extend(zip(np.stack(P, 1), r))
    az = np.concatenate([np.linspace(-84, 84, 250)+g.normal(0, .5, 250), un(-60, 60, 90)]); N = len(az); comb(start(az, un(-.42, .35, N)), un(2.2, 6, N), np.abs(g.normal(0, .07, N)), un(.020, .040, N))
    comb(start(un(-75, 75, 46), un(1, 5, 46)), un(3, 7, 46), un(.12, .42, 46), un(.014, .024, 46), 11, .25)
    for s_ in (1, -1):
        hang(start(s_*un(66, 80, 9), un(-.1, .7, 9)), un(2.5, 6.8, 9), un(.016, .030, 9), un(.15, .45, 9), un(-1.4, .2, 9)); hang(start(s_*un(132, 172, 8), un(-.1, .5, 8)), un(1.2, 3.4, 8), un(.016, .028, 8), un(.1, .35, 8), un(-.7, .1, 8))
    d = U(g.normal(0, 1, (22, 3))*[1, .6, 1]+V(0, -.5, 0)); p = project(skin, BUN+d*4.5, 20); e = U(np.cross(d, g.normal(0, 1, (22, 3)))); L = un(1.2, 3, 22)[:, None]      # ends that slip out of the knot
    S.extend(zip(np.stack([p+e*L*t+d*(.02+.45*np.sin(t*2.2))+V(0, 0, -.5*t*t) for t in np.linspace(0, 1, 8)], 1), un(.014, .024, 22)))
    vs, qs, uqs, n0 = [], [], [], 0
    for P, r in S:
        n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; A = np.cross(T, V(.3, .2, 1)); A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(T, A); rr = r*np.sin(np.clip(np.linspace(.12, 1.0, n)*np.pi, 0, np.pi*.97))**.5
        vs.append((P[:, None]+rr[:, None, None]*(A[:, None]*np.cos(TH := np.arange(3)*2*np.pi/3)[None, :, None]+B[:, None]*np.sin(TH)[None, :, None])).reshape(-1, 3)); Q = np.array([(i*3+j, i*3+(j+1) % 3, (i+1)*3+(j+1) % 3, (i+1)*3+j) for i in range(n-1) for j in range(3)]); c = vs[-1].reshape(n, 3, 3).mean(1)
        fc = np.repeat((c[:-1]+c[1:])/2, 3, 0); nn = np.cross(vs[-1][Q[:, 1]]-vs[-1][Q[:, 0]], vs[-1][Q[:, 2]]-vs[-1][Q[:, 0]]); Q = Q if (nn*(vs[-1][Q].mean(1)-fc)).sum() > 0 else Q[:, ::-1]
        u0 = cuv[np.argmin(((cen-P[n//2])**2).sum(1))]; uv = np.array([u0+[.0006*(j-1), .002*(i/(n-1)-.5)] for i in range(n) for j in range(3)]); qs.append(Q+n0); uqs.append(uv[Q]); n0 += n*3
    v = np.vstack(vs); print(' strands', len(S)); return dict(v=v, q=np.vstack(qs), t=[], mat='crane_hair', uq=np.concatenate(uqs), w=dict(head=np.ones(len(v))))
emit('Crane_Head', ch, KEYS); emit('Crane_Hair', [hair, strands()])
