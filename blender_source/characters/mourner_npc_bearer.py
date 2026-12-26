# The Bearer: stooped faceless pallbearer, rotted 1918 sack suit, gloves, head wound in cloth. Executed inside mourner_npc_build.py
def tatter(th, s, amp): return amp*(.5+.5*np.sin(th*5+s))*(.5+.5*np.sin(th*11.3+2*s))+amp*.55*np.maximum(0, np.sin(th*23+s*3))**3+amp*1.5*np.exp(-((np.mod(th+s, 6.283)-3.6)/.10)**2)
def coat_sdf(p):
    q = p.copy(); q[..., 0] = np.sqrt(p[..., 0]**2+.05); z = p[..., 2]; f = p[..., 1]; th = np.arctan2(p[..., 0], p[..., 1])
    d = ell(q, (0, -2.6, 136), (17.6, 11.2, 17)); d = smin(d, ell(q, (0, -5.4, 142), (13.5, 8.0, 10)), 4); d = smin(d, ell(q, (0, -1.4, 117), (16.6, 11.4, 16)), 6); d = smin(d, ell(q, (0, -1.4, 102), (18.0, 12.4, 15)), 6)
    sk = cone(p, 76, 104, (20.6, 15.0), (18.2, 12.6), (0, -1.4))-.7*np.sin(th*6+.8*np.sin(th*2))*smooth(108, 80, z); d = smin(d, smax(smax(sk, (77+tatter(th, .7, 7.0))-z, .3), z-103, 7), 5)
    d = smin(d, cap(q, (5, -3.6, 148.5), (18.2, -3.0, 147.0), 5.0, 5.6), 3.2)
    a, b, c = J['upperarm'], J['forearm'], J['hand']; t1 = (q-b)@D._a; A = chain(q, [a+V(-.6, 0, -.5), a*.5+b*.5, b, b*.45+c*.55, c-D._b*1.0], [6.4, 5.8, 5.5, 5.2, 5.0], 2)-.38*np.sin(t1*.78+np.sin(q[..., 1]*.4))*np.exp(-(t1/10)**2)-.25*np.sin(((q-a)@D._a)*.9+q[..., 1]*.3)*np.exp(-(((q-a)@D._a)/8)**2)
    fray = .9*np.sin(np.arctan2((q-c)[..., 1], (q-c)[..., 0]-(q-c)[..., 2])*5+p[..., 0]*.01)+.6*np.sin(np.arctan2((q-c)[..., 1], (q-c)[..., 0]-(q-c)[..., 2])*13); A = smax(A, (q-(c-D._b*3.2))@D._b+fray, .35); A = smax(A, -cap(q, c-D._b*7.5, c+D._b*4, 3.9), .35); d = smin(d, A, 2.4)
    d = smax(d, -ell(p, (0, 6.0, 157), (5.4, 7.6, 17.5)), .5); d = smax(d, -ell(p, (0, -1.8, 158), (6.8, 5.8, 9)), .5); L = smin(ecap(q, V(0, -9.4, 152.6), V(5.0, -8.0, 152.4), 2.9, 2.6, (0, 1, .2), .42), chain(q, [(5.0, -8.0, 153.0), (8.0, -2.6, 151.0), (7.4, 4.2, 146.0), (6.0, 7.2, 138), (2.4, 8.4, 126)], [1.3, 1.4, 1.6, 1.9, .9], .8), .6); d = smin(d, L, .5)
    d = d-.42*smooth(1.6, 1.9, p[..., 0]+3.4)*smooth(0, 3, f)*smooth(131, 126, z)*smooth(1.0, .6, np.abs(p[..., 0])/26); pk = np.maximum(np.abs(q[..., 0]-11.5)-5.4, np.abs(z-101)-2.4); d = d-.40*smooth(.35, -.35, pk)*smooth(0, 4, f); d = d+.35*noise3(p, .22, 1)+.12*noise3(p, .6, 2)
    h1 = smax(sk+1.0, -(sk+3.4), .3); return smax(d, -smax(cone(p, 60, 104, (18.6, 13.0), (15.4, 10.0), (0, -1.4)), z-93, .8), .4)      # hollow under the skirts of the coat
def leg_sdf(p):
    h, k, a, b, t = J['hip'], J['knee'], J['ankle'], J['ball'], J['toe']; z = p[..., 2]; f = p[..., 1]; l = chain(p, [h+V(-.6, 0, 5), h*.5+k*.5+V(0, .4, 0), k, k*.45+a*.55, a+V(.2, .2, 3)], [8.8, 7.9, 6.5, 6.2, 6.6], 3)-.45*np.sin(z*.62+f*.25)*np.exp(-((z-18)/9)**2)-.35*np.sin(z*.55+p[..., 0]*.2)*np.exp(-((z-52)/7)**2)+.28*noise3(p, .3, 3)
    th = np.arctan2(p[..., 0]-a[0], f-a[1]); l = smax(l, (6.0+tatter(th, 2.1, 5.0))-z, .3); l = smax(l, -smax(cap(p, a+V(0, 0, -6), a+V(0, .4, 9), 5.4, 5.0), z-18, .6), .3)
    s = chain(p, [a+V(0, -3.0, -6.2), a+V(.2, 3.8, -5.8), b+V(0, 0, 1.5), t+V(-.2, .3, .9)], [3.6, 3.7, 3.7, 2.5], 2.2); s = smin(s, chain(p, [a+V(0, -1.0, -3), a+V(0, 0, 9)], [4.0, 3.7], 2), 2); s = s+.12*np.sin(f*2.1+p[..., 0]*.4)*np.exp(-((f-8.5)/2.4)**2)*smooth(3, 6, z); s = smax(s, 1.0-z, .25)
    foot = np.minimum(cap(p*[1, 1, 0], V(b[0], b[1], 0), V(t[0]-.2, t[1]+.2, 0), 4.2, 2.9), cap(p*[1, 1, 0], V(a[0], -4.8, 0), V(b[0], b[1], 0), 3.5, 3.9)); s = smin(s, smax(foot, np.abs(z-1.1)-.5, .12), .3); s = smin(s, smax(cap(p*[1, 1, 0], V(a[0], -5.0, 0), V(a[0], -2.4, 0), 3.2), np.abs(z-.8)-.9, .15), .3); return np.minimum(l, s)
def head0(p):
    q = p-V(0, 1.4, 172.5); q[..., 0] = np.sqrt(q[..., 0]**2+.01); d = ell(q, (0, -1.4, 3.2), (7.9, 9.8, 9.0)); d = smin(d, ell(q, (0, 2.0, -4.0), (6.2, 6.6, 7.2)), 2.6); d = smin(d, ell(q, (0, 6.6, -9.0), (2.4, 2.4, 2.2)), 2.4); d = smin(d, chain(q, [(0, 7.6, .5), (0, 8.7, -2.6)], [.9, 1.1], .6), 2.6)
    d = smax(d, -ell(q, (3.2, 10.6, .2), (2.1, 2.2, 1.6)), 2.0); d = smax(d, -ell(q, (0, 10.6, -6.6), (2.6, 1.8, 1.0)), 1.6); return smin(d, chain(q, [(0, -1.8, -6), (0, -3.4, -14), (0, -4.6, -25)], [6.0, 5.4, 5.0], 2), 2.2)
BANDS = [((.30, .28, 1.0), 3.3, 0), ((-.52, .16, 1.0), 3.9, .6), ((.95, -.10, .75), 4.6, 1.3)]
def band(p):      # overlapping windings: a saw profile along three tilted axes, the later ones lying on top
    o = 0
    for i, (n, w, ph) in enumerate(BANDS):
        n = u_(V(*n)); s = (p@n)/w+ph+.10*np.sin(p[..., 0]*.35+p[..., 1]*.22+i); k = s-np.floor(s); m = smooth(-.15, .25, np.sin((p@u_(V(.4*(i-1), 1, .3*i)))*.21+i*2.0)+(.6 if i == 0 else -.1)); pr = .34*(1-k)*smooth(0, .07, k)+.055*np.sin(k*21+p[..., 0]*.6+2*np.sin(p[..., 1]*.4)); o = np.where(m > .5, np.maximum(pr, o*(1-m)+pr*m), o)
    return o
def wrap_sdf(p):
    z = p[..., 2]; d = head0(p)-.45-band(p-V(0, 1.4, 172.5)); r = 158.0; d = smin(d, chain(p, [(6.6*np.sin(a), -2.0+6.8*np.cos(a), r-.8*np.cos(a)) for a in np.linspace(0, 6.283, 13)], [.75]*13, .3), .3)      # a cord ties it at the neck
    tail = ecap(p, V(-3.2, 5.2, 157.4), V(-4.6, 9.0, 142.5), 1.5, 1.9, (0, 1, .25), .22); return smin(d, tail, .5)
coat = clay(coat_sdf, (-70, -26, 68), (70, 22, 162), .8, 5600); lg = clay(leg_sdf, (-1, -14, -1), (22, 24, 110), .55, 3200); hd = clay(wrap_sdf, (-11, -15, 146), (11, 14, 187), .3, 5200)
emit('Bearer_Coat', [simple(coat, 'bearer_suit', 'suit', 'coat', lambda v, f: W(v, ('hips', 'spine1', 'spine2', 'spine3', 'clavicle', 'upperarm', 'forearm', 'thigh', 'neck'), f, skirt=lambda p: (np.abs(p[:, 0]) < 27).astype(float)), (0, 0, .64, 1))])
v, q, t = lg; uq, ut = pack(unwrap(v, q, t), (.645, 0, 1, 1)); topaint('suit', 'leg', v, q, t, uq, ut)
emit('Bearer_Legs', [dict(v=v*[s, 1, 1], q=q if s > 0 else q[:, ::-1], t=t if s > 0 else t[:, ::-1], mat='bearer_suit', uq=uq if s > 0 else uq[:, ::-1], ut=ut if s > 0 else ut[:, ::-1], w=W(v*[s, 1, 1], ('hips', 'thigh', 'shin', 'foot', 'toe'), [q, t], it=4)) for s in (1, -1)])
emit('Bearer_Hands', hands(True)); emit('Bearer_Head', [simple(hd, 'bearer_wrap', 'wrap', 'head', lambda v, f: (lambda h, s: dict(head=h*(1-s), neck=(1-h)*(1-s)*.75, spine3=(1-h)*(1-s)*.25+s))(smooth(156, 165, v[:, 2]), smooth(155, 147, v[:, 2])))])
