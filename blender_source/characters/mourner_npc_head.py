"""python mourner_npc_head.py     head of Mrs. Crane: the Mourner's loop topology on a different clay (a living woman of about sixty).
The Mourner's modules are patched from outside, her own files are not touched. Writes mourner_build/crane_head.pkl"""
import numpy as np, pickle, re, sys, types, os
def _own_head():      # a private copy of the topology module: her lips rest closed and thin, the Mourner's stay parted
    s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mourner_head.py'), encoding='utf-8').read()
    for a, b in (('gap = np.where(top, .05, -.07)*taper', 'gap = np.where(top, .004, -.004)*taper'), ('hu = (.56+bow)*taper**.75; hl = .80*taper**.8', 'hu = (.36+bow*.7)*taper**.75; hl = .52*taper**.8'), ('fulU, fulL = .30, .42', 'fulU, fulL = .13, .20')):
        assert s.count(a) == 1, a; s = s.replace(a, b)
    m = types.ModuleType('mourner_head'); m.__file__ = __file__; sys.modules['mourner_head'] = m; exec(compile(s, 'crane_topology', 'exec'), m.__dict__); return m
H = _own_head()
from mourner_sdf import *
H.WX = 1.22; H.LID_RX = H.EYE_R*H.WX+.18
def head_sdf(p):
    q = p.copy(); q[..., 0] = np.sqrt(p[..., 0]**2+0.01); x, f, z = q[..., 0], q[..., 1], q[..., 2]
    d = ell(q, (0, -1.3, 2.6), (7.1, 8.8, 7.9)); d = smin(d, ell(q, (0, 3.6, 3.0), (6.0, 4.6, 4.8)), 1.8); d = smin(d, ell(q, (0, 2.9, -3.6), (5.5, 5.1, 5.6)), 1.8)
    jaw = chain(q, [(5.3, -.2, -2.0), (4.45, .6, -6.4), (2.95, 4.8, -9.0), (.7, 6.9, -10.2)], [1.1, 1.1, 1.1, 1.2], .8); jaw = smin(jaw, ell(q, (0, 7.05, -10.15), (1.65, 1.7, 1.35)), 1.2); jaw = smin(jaw, ell(q, (0, 2.6, -8.0), (4.0, 6.0, 2.8)), 1.6); jaw = smin(jaw, cap(q, (4.7, 2.8, -3.2), (4.1, 1.9, -6.6), 1.35, 1.2), 1.2)
    jaw = smin(jaw, ell(q, (3.4, 4.6, -8.4), (1.25, 1.6, 1.15)), 1.6)       # soft jowl
    d = smin(d, jaw, 1.8); d = smin(d, chain(q, [(2.3, 7.0, -3.1), (3.9, 6.2, -2.9), (5.0, 4.4, -2.5), (5.6, 2.0, -2.1), (5.8, .2, -1.6)], [.9, 1.2, 1.1, .8, .7], .8), 1.6)
    d = smin(d, ell(q, (3.75, 5.35, -5.4), (2.25, 2.25, 2.9)), 1.8)            # cheek
    d = smin(d, chain(q, [(.6, 7.5, 1.9), (2.3, 7.45, 2.2), (4.2, 6.6, 1.9), (5.1, 5.2, 1.0), (5.0, 4.8, -.4)], [.7, .72, .75, .7, .6], .5), 1.5)
    d = smax(d, -ell(q, (7.7, 3.9, 2.4), (1.6, 3.2, 3.0)), 1.9); d = smax(d, -ell(q, (3.05, 8.6, -.1), (1.95, 1.95, 1.35)), 1.0)
    d = smin(d, ell(q, (0, 5.75, -7.0), (2.8, 2.6, 2.8)), 1.7)
    nose = chain(q, [(0, 7.7, 1.0), (0, 8.35, -1.2), (0, 9.15, -3.0)], [.62, .55, .55], .5); nose = smin(nose, chain(q, [(0, 7.0, .6), (0, 7.4, -2.2), (0, 7.7, -3.8)], [.9, 1.1, 1.35], .6), 1.0)
    nose = smin(nose, sph(q, (.10, 9.4, -3.65), .70), .6); nose = smin(nose, ell(q, (1.02, 8.5, -4.1), (.52, 1.0, .58)), .55); nose = smin(nose, cap(q, (0, 9.4, -4.2), (0, 8.3, -4.8), .32, .45), .4); d = smin(d, nose, .6)
    d = d+.09*gauss(x, .28)*smooth(-6.9, -6.0, z)*smooth(-4.6, -5.2, z)*smooth(7, 8, f); d = smin(d, ell(q, H.EYE_C, (H.LID_RX, H.LID_R-.02, H.LID_R-.02)), .42)
    nk = chain(q, [(0, -1.6, -6), (0, -2.4, -13), (0, -3.6, -24)], [5.0, 4.7, 5.6], 2); nk = smin(nk, chain(q, [(4.9, -2.2, -5), (3.6, -.4, -13), (1.3, 1.6, -23.5)], [.9, .85, .8], .8), 1.2); nk = smin(nk, chain(q, [(2.8, -4.4, -9), (5.0, -5.0, -17), (10, -5, -22.5)], [1.6, 2.2, 2.8], 2), 2.5)
    return smin(d, nk, 1.8)
H.head_sdf = head_sdf
H.STROKES = [
 ([(1.55, -3.8), (2.1, -4.8), (2.75, -6.2), (3.0, -7.4)], .26, -.21, 0), ([(2.0, -3.8), (2.7, -4.8), (3.4, -6.2)], .6, .08, 0), ([(1.6, -1.0), (2.3, -1.6), (3.1, -1.85), (4.0, -1.6)], .26, -.13, 0), ([(2.1, -1.2), (3.1, -1.38), (4.0, -1.15)], .30, .11, 0),
 ([(2.7, -7.8), (2.95, -8.8), (2.6, -9.4)], .34, -.10, 0), ([(-1.5, -9.0), (0, -8.8), (1.5, -9.0)], .42, -.14, 9), ([(1.75, .30), (2.4, .78), (3.2, .95), (4.1, .74), (4.75, .05)], .12, -.13, 0), ([(1.6, .8), (2.4, 1.35), (3.4, 1.45), (4.4, 1.05)], .42, -.10, 0),
 ([(.50, .9), (.42, 1.7), (.6, 2.5)], .13, -.05, 0), ([(-2.6, 3.0), (-1.2, 3.4), (0, 3.5), (1.2, 3.4), (2.6, 3.0)], .16, -.035, 9), ([(-2.9, 4.1), (-1.2, 4.5), (0, 4.6), (1.2, 4.5), (2.9, 4.1)], .16, -.03, 9)]
def asym(p):      # nobody is symmetrical, but this is a well face
    x, f, z = p[..., 0], p[..., 1], p[..., 2]; o = p.copy(); fr = smooth(0, 5, f); j = smooth(-4.5, -11.5, z)*smooth(-3, 5, f); o[..., 0] += .08*j; m = gauss(np.sqrt(((x-2.6)/2.2)**2+((z+7.4)/1.6)**2), 1)*fr; o[..., 2] += .07*m; er = gauss(np.sqrt((x+3.2)**2+((z-.3)/1.3)**2), 2.6)*fr; o[..., 2] -= .05*er; return o
H.asym = asym
def lip_line(t): x = 2.45*np.sin(t*np.pi/2*.96)/np.sin(np.pi/2*.96); return x, -7.05-.20*np.abs(t)**2.4-.05*np.exp(-(x/.42)**2)+.04*np.exp(-((np.abs(x)-.9)/.55)**2)
H.lip_line = lip_line
def hairline(az, x):      # height of the hairline over the azimuth in degrees: a soft peak, receding temples, a wisp of sideburn; never ruler-straight
    h = np.interp(az, [0, 9, 22, 36, 48, 60, 72, 80, 88, 100, 125, 180], [5.55, 5.75, 6.1, 5.75, 4.3, 2.3, .2, -.1, 1.6, -.6, -6.2, -7.2]); return h+(.16*np.sin(az*.31+.8*np.sign(x))+.10*np.sin(az*.83+2*np.sign(x))+.07*np.sin(az*1.9))*smooth(0, 8, az)
if __name__ == '__main__':
    r = H.build(); pickle.dump(r, open('mourner_build/crane_head_base.pkl', 'wb'))
    s = open('mourner_face_parts.py').read(); s = s.replace('mourner_build/head_base.pkl', 'mourner_build/crane_head_base.pkl').replace('mourner_build/head.pkl', 'mourner_build/crane_head.pkl')
    s = s.replace('(0, 7.55, -6.55, -7.72, 1), (1, 7.25, -8.75, -7.60, -1)', '(0, 6.85, -6.30, -7.34, 1), (1, 6.60, -8.45, -7.34, -1)')
    for a, b in (('rng.normal(0, .045)-(0.18 if (jaw_ == 0 and s < 0 and i == 1) else 0)', 'rng.normal(0, .012)'), ('(.74, .72, 1.06, 0)', '(.74, .72, .98, 0)'), ('if abs(cx) > 2.02', 'if abs(cx) > 2.5'), ('kf = .50; slope', 'kf = .27; slope'), ('f0-.50*x*x, 0); tg = V(1, -1.0*x, 0)', 'f0-.27*x*x, 0); tg = V(1, -.54*x, 0)'), ('np.pi/2)*2.15', 'np.pi/2)*2.6')): assert s.count(a) == 1, a; s = s.replace(a, b)      # she has all her teeth
    s = s.replace('def keys_for(', 'EXPR = dict(blink=dict(blink_l=1, blink_r=1), jaw_open=dict(jaw=12, drop=.08, narrow=.03))\ndef keys_for(', 1); exec(compile(s, 'crane_parts', 'exec'), dict(__name__='crane_parts'))
