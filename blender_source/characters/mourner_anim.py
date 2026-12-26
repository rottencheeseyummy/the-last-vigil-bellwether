"""blender -b mourner_mesh.blend -P mourner_anim.py -- all|name,name  [--export]     bakes the actions, saves mourner.blend, exports the GLB and the manifest"""
import bpy, sys, os, json, pickle, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mourner_animlib import *
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.normpath(os.path.join(HERE, '../../assets/models/characters'))
rig = bpy.data.objects['MournerRig']; bones = [(b.name, b.parent.name if b.parent else None, np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones]
S = Solver(bones); H = S.h; EYE0 = (H['eye_l']+H['eye_r'])/2; S.h_eye = EYE0
COL = dict(skirt=[],
 veil=[('hips', (0, 0, 0), 'spine2', (0, 0, 0), .10), ('spine2', (0, 0, 0), 'spine3', (0, 0, .16), .095), ('clavicle_l', (0, 0, 0), 'upperarm_l', (0, 0, 0), .045), ('clavicle_r', (0, 0, 0), 'upperarm_r', (0, 0, 0), .045), ('head', (0, 0, .02), 'head', (0, .02, .10), .085), ('upperarm_l', (0, 0, 0), 'forearm_l', (0, 0, 0), .035), ('upperarm_r', (0, 0, 0), 'forearm_r', (0, 0, 0), .035), ('hips', (0, .03, 0), 'hips', (0, .03, -.25), .13)],
 hair=[('hips', (0, 0, 0), 'spine2', (0, 0, 0), .10), ('spine2', (0, 0, 0), 'spine3', (0, .0, .16), .10)])
SX = lambda x: 1 if x == 'l' else -1

# ---------------------------------------------------------------- her habitual stance
def base(**k):
    p = dict(hips_p=(0, 0, -.018), hips_r=(3, 0, 0), spine=(13, 0, 0), neck=(13, 0, 0), head=(-17, 0, 0), eyes=(0, 0), jaw=0, clav_l=(-3, 7), clav_r=(-4, 8), arm_l=(7, 3.5, 14, 8), arm_r=(9, 3, 16, 11), wrist_l=(5, 0, 6), wrist_r=(8, -3, 8), curl_l=dict(thumb=10, index=9, middle=14, ring=18, pinky=22), curl_r=dict(thumb=12, index=14, middle=17, ring=20, pinky=16), spread_l=.6, spread_r=.2)
    p.update(foot_l=dict(p=(-.012, -.02, 0), yaw=7), foot_r=dict(p=(.014, .035, 0), yaw=-9)); p.update(k); return p
def add(a, b): return tuple(np.asarray(a, float)+np.asarray(b, float))
def cy(t, n, ph=0, h=1): return math.sin(2*math.pi*(h*t/n+ph))
def fold(x, a, b):      # interpolate curls
    if isinstance(a, dict) and isinstance(b, dict): return {k: a[k]*(1-x)+b[k]*x for k in a}
def breath(t, n, amp=1.0, hold=.30):
    """asymmetric breath 0..1: in, a hold that lasts too long, out"""
    u = (t/n) % 1; a = .32; b = a+hold; return amp*(ease(u/a) if u < a else 1 if u < b else 1-ease((u-b)/(1-b)*1.0))
def breathing(p, b, k=1.0):
    p['spine2'] = add(p.get('spine2', (0, 0, 0)), (-1.5*b*k, 0, 0)); p['spine3'] = add(p.get('spine3', (0, 0, 0)), (-1.8*b*k, 0, 0)); p['neck'] = add(p['neck'], (1.6*b*k, 0, 0)); p['clav_l'] = add(p['clav_l'], (2.6*b*k, -1*b*k)); p['clav_r'] = add(p['clav_r'], (2.2*b*k, -1*b*k)); return p
A = {}
def action(name, n, loop, speed=0.0, lag=2.0, **meta):
    def deco(f): A[name] = dict(n=n, loop=loop, speed=speed, f=f, lag=lag, meta=meta); return f
    return deco

@action('idle', 150, True)
def idle(t, n):
    s = cy(t, n); p = base(); p['hips_p'] = (.016*s, .003*cy(t, n, .1), -.018-.003*abs(s)); p['hips_r'] = (3, 1.5*cy(t, n, .2), 1.3*s); p['spine'] = (13, -2.2*cy(t, n, .15), -2.6*s); breathing(p, breath(t, n/2)); tw = K(t, (0, 0), (52, 0), (57, 1, 'snap'), (96, 1), (118, 0))
    p['neck'] = add(p['neck'], (0, 1.5*cy(t, n, .5), 0)); p['head'] = (-17+1.5*cy(t, n, .3), 3*cy(t, n, .55), 2.0+5*tw); p['curl_l'] = {k: v+7*max(0, cy(t, n, .1*i))**4 for i, (k, v) in enumerate(p['curl_l'].items())}; p['curl_r'] = {k: v+(26 if k == 'ring' else 8 if k == 'pinky' else 0)*K(t, (88, 0), (92, 1, 'snap'), (99, 0)) for k, v in p['curl_r'].items()}; p['arm_l'] = add(p['arm_l'], (1.5*s, .8*s, 0, 1)); p['arm_r'] = add(p['arm_r'], (-1.2*s, .8*s, 0, 0)); return p

@action('breathe_slow', 180, True)
def breathe_slow(t, n):
    b = breath(t, n, 1, .26); p = base(); p['hips_p'] = (.008*cy(t, n), 0, -.02+.007*b); p['spine'] = (17-5*b, 0, .8*cy(t, n)); breathing(p, b, 2.1); p['neck'] = (17-3*b, 0, 0); p['head'] = (-19-2.5*b, 1.5*cy(t, n, .3), 3); p['jaw'] = 2.2*max(0, 1-b)*K(t, (100, 0), (130, 1), (165, 1), (180, 0)); p['arm_l'] = (7-2*b, 3.5+1.6*b, 14, 8); p['arm_r'] = (9-2*b, 3+1.6*b, 16, 11+2*b); p['curl_l'] = {k: v+5*b for k, v in p['curl_l'].items()}; p['curl_r'] = {k: v+6*b for k, v in p['curl_r'].items()}; return p

@action('observe', 210, True)
def observe(t, n):
    a = K(t, (0, 0), (38, 0), (92, 1), (150, 1), (190, 0), (210, 0)); y = K(t, (0, 0), (60, 1), (140, .7), (205, 0)); b = breath(t, 105); p = base(); p['hips_p'] = (-.020*a, 0, -.02); p['hips_r'] = (3, 2*a, -1.6*a); p['spine'] = (12-2*a, -5*y, 4*a); breathing(p, b, .8); p['neck'] = (11, -3*y, 5*a); p['head'] = (-14+2*a, 2*y, 15*K(t, (0, 0), (56, 0), (112, 1), (150, 1), (196, 0))); p['arm_r'] = (9+2*a, 3+a, 16, 11+3*a); p['wrist_r'] = (8+7*a, -3, 8+6*a); p['curl_r'] = {k: v+a*(10+6*i) for i, (k, v) in enumerate(p['curl_r'].items())}; return p

def gait(t, n, step, lift, duty=.62, width=.0, heel=14, toeoff=44, phase=0., drag=None, z0=0., uneven=0.):
    """feet of an in-place walk; body speed = 2*step/cycle. returns foot dicts and the phases"""
    out = {}
    for x, ph in (('l', 0.), ('r', .5+uneven)):
        u = (t/n+ph+phase) % 1; k = 1.0 if not drag or drag != x else .35; sw = 2*step*duty; a = -sw/2*.92; b = a+sw
        if u < duty:
            q = u/duty; y = a+sw*q; pitch = K(q, (0, -heel*k), (.16, 0), (.56, 0), (1, toeoff*(.75+.25*k), 'slow')); z = z0
        else:
            q = (u-duty)/(1-duty); e = q*q*(3-2*q)*.75+q*.25; y = b+(a-b)*e; pitch = K(q, (0, toeoff*(.75+.25*k)), (.45, 24*k+10*(1-k)), (.82, -heel*.7*k), (1, -heel*k)); z = z0+lift*k*math.sin(math.pi*min(q*1.05, 1))**1.3
        out['foot_'+x] = dict(p=(-SX(x)*width, y, z), pitch=pitch, yaw=SX(x)*6, toe=None if u >= duty*.55 and u < duty else (-8 if u > duty else 0)); out['u'+x] = u
    return out

STEP = .95
@action('walk_slow', 53, True, 2*.84/(52/30), steps=[.0, .5])
def walk_slow(t, n):
    # one long, weighted, delayed step after the other. The head stays level and arrives late.
    f = gait(t, n, .84, .07, .64, .045, 12, 40, 0); p = base(); c = cy(t, n, .0); w = 2*math.pi*t/n; side = math.sin(w-.35); p.update(foot_l=f['foot_l'], foot_r=f['foot_r']); sw = math.cos(w)       # +1: left foot in front
    p['hips_p'] = (.040*math.sin(w+.12), .010*math.cos(2*w), -.108+.026*-math.cos(2*w+.35)); p['hips_r'] = (5, -8.5*sw, 2.6*math.sin(w)); p['spine'] = (15+1.2*math.cos(2*w), 13*math.cos(w-.35), -4.0*math.sin(w-.2)); p['neck'] = (14-1.2*math.cos(2*w-.5), -2*math.cos(w-.5), -.5*side); p['head'] = (-18, -2.6*math.cos(w-.8), 1.8*math.sin(w-.9)+2)
    p['arm_l'] = (9-13*math.cos(w-.45), 6, 14, 14+5*max(0, -math.cos(w-.8))); p['arm_r'] = (10+9*math.cos(w-.6), 5.5, 16, 19+4*max(0, math.cos(w-.9))); p['wrist_l'] = (8+7*math.cos(w-1.3), 0, 6); p['wrist_r'] = (12-7*math.cos(w-1.4), -3, 8); p['clav_l'] = add(p['clav_l'], (0, 3*-math.cos(w-.35))); p['clav_r'] = add(p['clav_r'], (0, 3*math.cos(w-.35))); return p

@action('walk_disturbed', 49, True, 4*STEP/(48/30), steps=[.0, .23, .5, .73])
def walk_disturbed(t, n):
    # fast, lurching, two cycles that are not alike; the right leg is hauled after her
    m = (n-1)/2; k = 1 if t < m else 0; bl = .5-.5*math.cos(2*math.pi*t/(n-1)); f = gait(t, m, STEP, .13, .50, .03, 10, 46, 0, 'r', 0, .04); w = 2*math.pi*t/m; w1 = 2*math.pi*t/(n-1); p = base(); p.update(foot_l=f['foot_l'], foot_r=f['foot_r'])
    p['hips_p'] = (.050*math.sin(w+.1), -.02, -.125+.032*-math.cos(2*w+.3)-.018*math.sin(w)); p['hips_p'] = add(p['hips_p'], (0, 0, .02)); p['hips_r'] = (10, -11*math.cos(w), 5*math.sin(w)); p['spine'] = (17+3*math.cos(2*w)+3*math.sin(w1), 15*math.cos(w-.4), -8*math.sin(w-.25)+3*math.sin(w1+.6)); p['neck'] = (6+4*math.cos(2*w-.7), 0, 4*math.sin(w1)); p['head'] = (-22+3*math.cos(2*w-1.4), -5*math.cos(w-.9), 9*math.sin(w1+1.0)+6*math.sin(w-1.2)); p['jaw'] = 3+2*math.sin(w1)
    p['arm_l'] = (38-10*math.cos(w-.5), 13+4*math.sin(w), 24, 40+9*math.cos(w-1)); p['arm_r'] = (-6+10*math.cos(w-.8), 9, 8, 12+8*max(0, math.sin(w-1))); p['wrist_l'] = (30+12*math.cos(w-1.4), 0, 20); p['wrist_r'] = (16-14*math.cos(w-1.6), 0, 10); p['curl_l'] = dict(thumb=8, index=6+8*bl, middle=22, ring=30, pinky=12); p['curl_r'] = {q: v+6*math.sin(w-1.8) for q, v in p['curl_r'].items()}; p['clav_l'] = (7, 12); p['clav_r'] = (-6, 3); p['spread_l'] = 2.5; return p

@action('turn_sudden', 42, False, lag=1.2, key_moments={'turn_starts': .13, 'eyes_meet': .73})
def turn_sudden(t, n):
    # begins in the stand_back pose (back to the viewer, yaw 180): head first, too far; then the body snaps round under it
    y = K(t, (0, 180), (8, 178), (19, 8, 'snap'), (26, 0)); hd = K(t, (0, 0), (2, 0), (9, 72, 'snap'), (13, 72), (21, 0), (42, 0)); a = K(t, (0, 1), (8, 1), (17, 0)); up = K(t, (0, 0), (10, 0), (20, 1), (42, 1)); p = base(); st = STANDB(0); r = K(t, (0, 0), (15, 0), (19, 1), (26, 0)); p['hips_p'] = (0, .02*r, -.02-.05*r); p['hips_r'] = (3+4*r, y, 0); p['spine'] = (24*a+(9-6*r)*(1-a), -hd*.35-20*r, 7*r); p['neck'] = (22*a+9*(1-a), -hd*.45, -4*r); p['head'] = (6*a-15*(1-a), -hd*.75, 10*K(t, (0, 0), (20, 0), (26, 1, 'snap'), (42, 1)))
    for x in 'lr':
        p['arm_'+x] = tuple(np.array(st['arm_'+x])*a+np.array((14+12*r, 13+16*r, 12, 22+10*r))*(1-a)); p['curl_'+x] = 26*a+(12+8*r)*(1-a); p['wrist_'+x] = (8, 0, 6)
        hh = H['foot_'+x]; c, s = math.cos(R_(y)), math.sin(R_(y)); ba = H['toe_'+x][:2]; lf = .06*math.sin(math.pi*np.clip((t-(9 if x == 'l' else 12))/8, 0, 1)); q = np.array([c*ba[0]-s*ba[1], s*ba[0]+c*ba[1]])-ba; yaw = y+SX(x)*7; p['foot_'+x] = dict(p=(q[0], q[1], lf), yaw=yaw, pitch=14*lf/.06, toe=0)
    return p

@action('head_tilt', 135, False, lag=1.0)
def head_tilt(t, n):
    # the head goes over quickly, stays there far too long, comes back in two stages
    a = K(t, (0, 0), (10, 0), (19, 1, 'snap'), (58, 1), (62, 1.24, 'snap'), (100, 1.24), (124, .0), (135, 0)); p = base(); b = breath(t, 135); breathing(p, b*.6); p['neck'] = (13-2*a, 0, 11*a); p['head'] = (-17+3*a, -4*a, 23*a); p['spine'] = (13, 0, -2.5*a); p['hips_p'] = (-.006*a, 0, -.018); p['clav_l'] = add(p['clav_l'], (3*a, 0)); return p

@action('look_player', 150, True)
def look_player(t, n):
    p = base(); b = breath(t, n, 1, .35); p['spine'] = (6, 0, .6*cy(t, n)); breathing(p, b, .9); p['neck'] = (6, 0, 0); p['head'] = (-9, 0, 1.2*cy(t, n, .2)); p['hips_p'] = (.004*cy(t, n), 0, -.012); p['arm_l'] = (5, 3.5, 12, 7); p['arm_r'] = (6, 3.5, 12, 8); p['curl_l'] = p['curl_r'] = 12; return p

@action('reach', 110, False, lag=2.5, key_moments={'arms_out': 2.2})
def reach(t, n):
    # both hands held out, palms up, empty and heavy; the right one arrives late
    p = base(); al = K(t, (0, 0), (8, 0), (58, 1), (110, 1)); ar = K(t, (0, 0), (20, 0), (72, 1), (110, 1)); m = (al+ar)/2; tr = .004*noise(t, 3, 3.5)*m; p['hips_p'] = (0, -.035*m, -.03); p['hips_r'] = (6, 0, 0); p['spine'] = (13+5*m, 0, 1.5*m); p['neck'] = (13-1*m, 0, 0); p['head'] = (-19-4*m, 0, 5*ar); sag = .025*K(t, (72, 0), (110, 1))
    for x, a, z in (('l', al, 1.42), ('r', ar, 1.37)):
        sg = SX(x); arc = math.sin(math.pi*a)*.05; p['ik_'+x] = ((sg*(.23-.09*a), -.10-.66*a, 1.02+(z-1.02)*a-arc+tr*sg-sag), (sg*.55, .35, -.75), ease(a*3)); p['handabs_'+x] = ((-sg*.14, -1, .10-.10*a), (-sg*.22, -.05, .95), ease((a-.05)*1.3)); p['curl_'+x] = {k: 14+(1-a)*8+[4, 5, 9, 13, 17][i]*a*.8 for i, k in enumerate(FING)}; p['clav_'+x] = (3*a-3, 7+12*a); p['spread_'+x] = 2.0*a
    return p

@action('creep', 44, True, 2*STEP/(43/30), steps=[0., .5])
def creep(t, n):
    f = gait(t, n, STEP, .10, .60, .02, 4, 38); w = 2*math.pi*t/(n-1); f = gait(t, n-1, STEP, .10, .60, .02, 4, 38); p = base(); p.update(foot_l=f['foot_l'], foot_r=f['foot_r']); p['hips_p'] = (.045*math.sin(w+.1), .06, -.27+.022*-math.cos(2*w+.3)); p['hips_r'] = (22, -10*math.cos(w), 3.5*math.sin(w)); p['spine'] = (37+2*math.cos(2*w), 12*math.cos(w-.4), -4*math.sin(w-.3)); p['neck'] = (4, 0, 0); p['head'] = (-46+2*math.cos(2*w-1), -2.5*math.cos(w-.8), 8+3*math.sin(w-1))
    p['arm_space'] = 'world'
    for x in 'lr': sg = SX(x); s = sg*math.cos(w-.5); p['arm_'+x] = ((26 if x == 'l' else 8)-7*s, 9, 26, (96 if x == 'l' else 44)+6*s); p['wrist_'+x] = (52+7*math.sin(w-1+sg), 0, 14); p['curl_'+x] = {k: 14+[0, 0, 8, 14, 20][i]+6*math.sin(w-1.5-i*.4+sg) for i, k in enumerate(FING)}; p['spread_'+x] = 4; p['clav_'+x] = (13, 13)
    return p

@action('crawl', 60, True, 1.10/(59/30), steps=[0., .5])
def crawl(t, n):
    # hands and knees, spine sagging, head hanging back on its neck
    m = n-1; w = 2*math.pi*t/m; ST = .55; p = base(); p['hips_p'] = (.022*math.sin(w), .30, -.665+.012*math.cos(2*w)); p['hips_r'] = (76, -5*math.cos(w), 0); p['hips_r'] = (76, 0, 5*math.cos(w)); p['spine'] = (17, 3*math.sin(w), 8*math.cos(w-.4)); p['neck'] = (-26, 0, 0); p['head'] = (-46+3*math.cos(2*w-1), 4*math.sin(w-.8), 12+4*math.sin(w-1)); p['jaw'] = 4
    for x in 'lr':
        sg = SX(x); ph = 0 if x == 'l' else .5
        def tread(ph, duty, amp): 
            u = (t/m+ph) % 1; sw = 2*ST*duty
            if u < duty: return -sw/2+sw*u/duty, 0.
            q = (u-duty)/(1-duty); return sw/2-sw*ease(q), amp*math.sin(math.pi*q)**1.2
        hy, hz = tread(ph, .62, .11); ky, kz = tread(ph+.5, .62, .045); p['ik_'+x] = ((sg*.27, -.60+hy, .085+hz), (sg*.55, .6, .45), 1.0); p['handabs_'+x] = ((sg*.12, -1, -.05-1.6*hz), (0, -.2*hz, -1), 1); p['curl_'+x] = {k: (-3 if i else 4)+80*hz for i, k in enumerate(FING)}; p['spread_'+x] = 5; p['clav_'+x] = (12, 8)
        ank = H['foot_'+x]; ba = H['toe_'+x]; p['foot_'+x] = dict(p=(sg*.035, .30+.58+ky+.0-ba[1]-0.0, .035+kz*.6), pitch=82, yaw=sg*4, toe=-12, pole=(sg*.12, -.55, -1.))
    return p

@action('approach_sudden', 37, True, 4*STEP/(36/30), steps=[0., .22, .5, .72])
def approach_sudden(t, n):
    # a rush without anticipation; the head does not move with the body
    m = (n-1)/2; f = gait(t, m, STEP, .15, .44, .02, 6, 50, 0, None, 0, -.03); w = 2*math.pi*t/m; w1 = w/2; p = base(); p.update(foot_l=f['foot_l'], foot_r=f['foot_r']); p['hips_p'] = (.03*math.sin(w), -.03, -.13+.028*-math.cos(2*w+.3)); p['hips_r'] = (17, -10*math.cos(w), 3*math.sin(w)); p['spine'] = (21, 12*math.cos(w-.3), -3*math.sin(w-.2)); p['neck'] = (2, -1*math.cos(w), 0); p['head'] = (-31, -1.5*math.cos(w-.5), 7+3*math.sin(w1)); p['jaw'] = 5; p['arm_space'] = 'world'
    for x in 'lr': sg = SX(x); p['arm_'+x] = (52+6*math.sin(w1+sg)+5*math.cos(w)*-sg, 15, 22, 38+6*math.sin(w+sg)); p['wrist_'+x] = (-14+7*math.sin(w-1), 0, 30); p['curl_'+x] = {k: 16+[0, 0, 6, 10, 14][i]+4*math.sin(w-1-i*.5) for i, k in enumerate(FING)}; p['spread_'+x] = 5; p['clav_'+x] = (12, 14)
    return p

@action('attack_prepare', 45, False, lag=1.6, key_moments={'head_snaps_forward': 1.0})
def attack_prepare(t, n):
    # she fills up: rises to her full height, shoulders climb, head falls back, then drops on its target
    a = K(t, (0, 0), (24, 1), (45, 1)); s = K(t, (0, 0), (27, 0), (31, 1, 'snap'), (45, 1)); q = noise(t, 5, 6)*a; p = base(); p['hips_p'] = (0, .02*a-.05*s, -.018+.014*a-.05*s); p['hips_r'] = (3-3*a+7*s, 0, 0); p['spine'] = (13-19*a+27*s+.6*q, 0, 1.2*q); p['neck'] = (13-17*a+17*s, 0, 0); p['head'] = (-17-13*a+8*s, 0, 14*s+1.5*q); p['jaw'] = 6*a
    for x in 'lr': sg = SX(x); p['arm_'+x] = (9-14*a+26*s, 6+17*a, 14+24*a, 14+20*a+12*s); p['wrist_'+x] = (10-26*a, 0, 8+16*a); p['curl_'+x] = {k: 14*(1-a)+a*[6, 2, 6, 4, 10][i]+16*s*[1, .6, 1, 1.2, 1.4][i] for i, k in enumerate(FING)}; p['spread_'+x] = 6*a; p['clav_'+x] = (-3+17*a, 7+4*s)
    return p

HIT = 16.5
@action('jumpscare', 67, False, lag=.7, key_moments={'hit': .55, 'hands_close': 1.33}, eye_target=[0, -.08, 1.62])
def jumpscare(t, n):
    # upright, then the spine gives way and the face is simply there. After the hit: stillness, a wrong tilt, hands from both sides
    a = K(t, (0, 0), (3, .0), (HIT, 1, 'snap')); h = K(t, (0, 0), (27, 0), (31, 1, 'snap'), (44, 1), (47, -.55, 'snap'), (67, -.55)); c = K(t, (0, 0), (24, 0), (42, 1), (67, 1)); tr = K(t, (0, 0), (HIT, 0), (HIT+2, 1), (67, .8)); j1, j2, j3 = [noise(t, 11+i, 13)*tr for i in range(3)]; p = base(); p['arm_space'] = 'world'
    p['hips_p'] = (0, .33*a, -.018-.20*a); p['hips_r'] = (3+22*a, 0, 2*h); p['spine'] = (13+22*a+.7*j1, 1.2*j2, 5*h); p['neck'] = (13-18*a, 0, 6*h); p['head'] = (-17-31*a+1.1*j3, 1.3*j1, 15*h+1.0*j2); p['jaw'] = 3*a+2*j1*.5
    for x in 'lr': sg = SX(x); cl = c*(1 if x == 'l' else K(t, (24, 0), (30, .0), (47, 1))); p['arm_'+x] = (9+4*a, 6+10*a, 14, 13+12*a); p['ik_'+x] = ((sg*(.44-.20*cl), -.10-.26*cl, .98+.46*cl+.004*j2), (sg*1., .5, -.5), ease(cl*1.6)); p['handabs_'+x] = ((-sg*.18, -1, .42), (-sg*1., -.12, -.1), ease(cl*1.5)); p['curl_'+x] = {k: 12+cl*[6, 8, 12, 14, 18][i]+3*noise(t, 20+i+sg, 9)*tr for i, k in enumerate(FING)}; p['spread_'+x] = 6*cl; p['clav_'+x] = (-3+10*a, 7+8*cl)
    # keep the eyes exactly where the camera looks
    p['_eye'] = ((0+.008*h, -.08-.035*K(t, (HIT, 0), (60, 1)), 1.62), a); return p

@action('disrupted', 100, False, lag=1.0, key_moments={'recoil_peak': .27})
def disrupted(t, n):
    # the sound goes through her: thrown back from it, hands to the ears, then folded and shaking
    a = K(t, (0, 0), (8, 1, 'snap'), (22, .85), (48, .25), (100, .12)); d = K(t, (0, 0), (14, 0), (46, 1), (100, 1)); hd = K(t, (0, 0), (3, 0), (15, 1, 'snap'), (100, 1)); sh = K(t, (0, 0), (8, 1), (60, .8), (100, .45)); q1, q2, q3 = [noise(t, 31+i, 15)*sh for i in range(3)]; p = base(); p['hips_p'] = (-.03*a, .10*a+.03*d, -.02-.04*a-.13*d); p['hips_r'] = (3-9*a+13*d, 16*a+5*d, -3*a); p['spine'] = (13-28*a+26*d+1.3*q1, 20*a+7*d, 9*a+5*d+1.2*q2); p['neck'] = (13-9*a+13*d, 13*a+6*d, 8*a); p['head'] = (-17-4*a+17*d+1.8*q3, 26*a+10*d, 14*a+9*d+1.5*q1); p['jaw'] = 9*a+2*d; p['arm_space'] = 'chest'
    for x in 'lr': sg = SX(x); k = hd if x == 'l' else K(t, (0, 0), (7, 0), (20, 1, 'snap'), (100, 1)); p['clav_'+x] = (-3+16*k, 7+5*k); p['_ear_'+x] = k; p['curl_'+x] = {q: 14+k*[8, 12, 20, 24, 28][i]+2*q2 for i, q in enumerate(FING)}; p['spread_'+x] = 3*k
    p['foot_r'] = dict(p=(-.03, .035+.20*K(t, (2, 0), (11, 1)), .05*math.sin(math.pi*np.clip((t-2)/9, 0, 1))), yaw=-16, pitch=0); return p

@action('retreat', 60, False, lag=2.0)
def retreat(t, n):
    # her body withdraws first; the face is the last thing to leave
    a = K(t, (0, 0), (40, 1), (60, 1)); h = K(t, (0, 0), (30, 0), (56, 1)); p = base(); st = lambda s, e: ease((t-s)/(e-s)); p['hips_p'] = (.01*a, .17*a, -.02-.03*a); p['hips_r'] = (3-5*a, -10*a, 0); p['spine'] = (13+6*a, -18*a, -4*a); p['neck'] = (13+10*h, 13*a-8*h, 0); p['head'] = (-17-6*a+20*h, 14*a-6*h, 4*a); u = np.clip((t-6)/16, 0, 1); v = np.clip((t-24)/16, 0, 1); p['foot_l'] = dict(p=(-.012, -.02+.20*ease(v), .045*math.sin(math.pi*v)), yaw=3, pitch=16*math.sin(math.pi*v)); p['foot_r'] = dict(p=(.014, .035+.26*ease(u), .05*math.sin(math.pi*u)), yaw=-18, pitch=16*math.sin(math.pi*u))
    for x in 'lr': sg = SX(x); k = K(t, (0, 0), (10 if x == 'l' else 4, 0), (46, 1)); p['arm_'+x] = (9+22*k, 6-6*k, 14+42*k, 14+72*k); p['wrist_'+x] = (10+22*k, 0, 8); p['curl_'+x] = 14+22*k; p['clav_'+x] = (-3+6*k, 7+9*k)
    return p

@action('disappear', 42, False, lag=2.0)
def disappear(t, n):
    a = K(t, (0, 0), (34, 1), (42, 1)); b = K(t, (0, 0), (8, 0), (40, 1)); p = base(); p['hips_p'] = (0, .02*a, -.018-.07*b); p['hips_r'] = (3+3*a, 0, 0); p['spine'] = (13+17*b, 0, 2*b); p['neck'] = (13+13*a, 0, 0); p['head'] = (-17+30*a, 0, 5*a); p['clav_l'] = (-3-7*b, 7+6*b); p['clav_r'] = (-4-7*b, 8+6*b); p['arm_l'] = (9+14*b, 6, 14, 13-5*b); p['arm_r'] = (11+15*b, 5, 16, 17-7*b); p['curl_l'] = {k: v*(1-.55*b) for k, v in p['curl_l'].items()}; p['curl_r'] = {k: v*(1-.55*b) for k, v in p['curl_r'].items()}; return p

@action('emerge', 125, False, lag=3.0, key_moments={'head_up': 3.4})
def emerge(t, n):
    # folded on the floor; the hips rise first, the back uncurls, the arms are dragged up, the head comes last and stops
    a = K(t, (0, 0), (10, 0), (66, 1), (125, 1)); b = K(t, (0, 0), (30, 0), (90, 1), (125, 1)); h = K(t, (0, 0), (74, 0), (97, .8, 'snap'), (103, .8), (110, 1, 'snap'), (125, 1)); p = base(); c = 1-a; d = 1-b; p['hips_p'] = (.03*math.sin(a*math.pi), .10*c, -.018-.52*c); p['hips_r'] = (3+30*c, 6*math.sin(a*math.pi), 0); p['spine'] = (13+62*d, -5*math.sin(b*math.pi), 7*math.sin(b*math.pi)); p['neck'] = (13+22*(1-h), 0, 0); p['head'] = (-17+38*(1-h), 0, 8*(h if t < 104 else h-(h-.8)*5*.6)); p['arm_space'] = 'world'
    for x, dl in (('l', 0), ('r', 9)): sg = SX(x); q = 1-K(t, (0, 0), (38+dl, 0), (100+dl, 1), (125, 1)); p['arm_'+x] = (9+40*q, 6+4*q, 14, 14+22*q); p['wrist_'+x] = (8+18*q, 0, 6); p['curl_'+x] = 15+14*q; p['clav_'+x] = (-3, 7+12*q)
    p['foot_l'] = dict(p=(.01, -.10*c-.02, 0), yaw=9, pitch=10*c); p['foot_r'] = dict(p=(-.01, .10*c+.035, 0), yaw=-11, pitch=26*c); return p

def STANDB(t, n=120):
    w = 2*math.pi*t/n; sob = (max(0, math.sin(w*9))**2*(.5+.5*math.sin(w+1))+.35*max(0, math.sin(w*9+.8))**3)*(1 if True else 0); lng = ease(.5-.5*math.cos(w)); p = base(); p['hips_p'] = (.008*math.sin(w), 0, -.022); p['hips_r'] = (4, 180, .6*math.sin(w)); p['spine'] = (21+3.0*lng+2.4*sob, 0, 1.2*math.sin(w+.6)); p['neck'] = (21+2*sob, 0, 0); p['head'] = (7+3*lng+2.6*sob, 0, 3*math.sin(w+1)); p['clav_l'] = (1+7.5*sob+2*lng, 11); p['clav_r'] = (1+6.5*sob+2*lng, 11)
    for x in 'lr': p['arm_'+x] = (34+2*sob, 5, 42, 116+1.5*sob); p['wrist_'+x] = (20, 0, 6); p['curl_'+x] = dict(thumb=12, index=16, middle=20, ring=24, pinky=26); a = SX(x); y = 180; hh = H['toe_'+x]; p['foot_'+x] = dict(p=(-2*hh[0], -2*hh[1], 0), yaw=180+a*7)
    return p
action('stand_back', 121, True, lag=.8, facing='back turned: the body is rotated 180 degrees inside the clip')(lambda t, n: STANDB(t, n-1))

@action('glide', 120, True, 1.3, note='legs still; the speed is free (0.5 to 1.5 m/s)')
def glide(t, n):
    m = n-1; s = cy(t, m); p = base(); p['hips_p'] = (.014*s, -.035, -.004+.007*cy(t, m, .2)); p['hips_r'] = (7, 0, .8*s); p['spine'] = (10+1.5*cy(t, m, .3), 2*cy(t, m, .1), 1.5*s); p['neck'] = (6, 0, 0); p['head'] = (-20+1.5*cy(t, m, .5), 0, 2.5*cy(t, m, .35)); p['arm_space'] = 'world'
    for x in 'lr': sg = SX(x); p['arm_'+x] = (-13+3*cy(t, m, .2+.1*sg), 12+1.5*cy(t, m, .4), 6, 14); p['wrist_'+x] = (-10+5*cy(t, m, .1), 0, 4); p['curl_'+x] = {k: 10+3*i+3*cy(t, m, .1*i) for i, k in enumerate(FING)}; p['spread_'+x] = 2; p['foot_'+x] = dict(p=(-sg*.045, .03+(.02 if x == 'r' else 0), .022), pitch=24, yaw=sg*3, toe=-14)
    return p

@action('kneel_mourn', 180, True)
def kneel_mourn(t, n):
    # both knees on the ground, sitting on her heels, rocking; one hand on the earth, one at the brooch
    m = n-1; s = cy(t, m); sob = max(0, cy(t, m, .1, 12))**2*max(0, cy(t, m, -.12, 1))*1.0; p = base(); p['hips_p'] = (0, .27+.012*s, -.815); p['hips_r'] = (17+1.5*s, 0, 0); p['spine'] = (38+4*s+1.5*sob, 0, -4); p['neck'] = (20+2*sob, 0, 0); p['head'] = (2+3*cy(t, m, -.08)+2*sob, 5, 6); p['clav_l'] = (1+5*sob, 9); p['clav_r'] = (1+5*sob, 10)
    for x in 'lr': sg = SX(x); ba = H['toe_'+x]; p['foot_'+x] = dict(p=(-sg*.02, .50-ba[1], .03), pitch=84, yaw=-sg*5, toe=-20, pole=(sg*.10, -1., -.55))
    p['ik_r'] = ((-.13, -.50-.006*s, .085), (-.6, .4, .3), 1.); p['handabs_r'] = ((.12, -1, -.06), (0, 0, -1), 1.); p['curl_r'] = dict(thumb=6, index=6, middle=8, ring=9, pinky=10); p['spread_r'] = 3
    p['_chest_l'] = 1.; p['curl_l'] = dict(thumb=16, index=34, middle=38, ring=40, pinky=42); return p

@action('release', 225, False, lag=3.0, key_moments={'weight_leaves': 1.6, 'upright': 4.2, 'head_lowered': 6.6})
def release(t, n):
    # the weight goes: a breath that does not stop, the back becomes straight for the first time, hands open, the head bows
    i = K(t, (0, 0), (46, 1), (62, 1), (110, 0)); u = K(t, (0, 0), (40, 0), (126, 1), (225, 1)); hd = K(t, (0, 0), (142, 0), (200, 1), (225, 1)); o = K(t, (0, 0), (50, 0), (118, 1), (225, 1)); p = base(); p['hips_p'] = (0, 0, -.018-.012*i+.016*u); p['hips_r'] = (3-3*u, 0, 0); p['spine'] = (13+4*i-13*u, 0, 0); breathing(p, i, 1.5); p['neck'] = (13+3*i-9*u+7*hd, 0, 0); p['head'] = (-17+4*i+9*u+15*hd, 0, 4*(1-u)); p['clav_l'] = (-3+4*i-5*u, 7-8*u); p['clav_r'] = (-4+4*i-5*u, 8-9*u)
    for x in 'lr': p['arm_'+x] = (10+2*o, 6+7*o, 14-34*o, 15+2*o); p['wrist_'+x] = (8-6*o, 0, 6+26*o); p['curl_'+x] = {k: v*(1-.35*o) for k, v in p['curl_'+x].items()}
    p['foot_r'] = dict(p=(.014-.02*ease((t-70)/25), .035*(1-ease((t-70)/25)), .02*math.sin(math.pi*np.clip((t-70)/25, 0, 1))), yaw=-9+2*ease((t-70)/25)); return p

# ---------------------------------------------------------------- baking
SIM = '--sim' in sys.argv
LAGGED = [('head', 1.0), ('neck', .5), ('wrist_l', 1.3), ('wrist_r', 1.5)]
def make(name):
    a = A[name]; n = a['n']; N_ = n-1 if a['loop'] else n; Ps = [a['f'](float(i), (n if name in ('crawl', 'creep', 'approach_sudden', 'walk_disturbed', 'glide', 'kneel_mourn', 'stand_back') else n-1) if a['loop'] else n) for i in range(n)]
    for k, m in LAGGED:
        s = lagged([Ps[i][k] for i in range(n)], max(.05, a['lag']*m), a['loop'])
        for i in range(n): Ps[i][k] = tuple(s[i])
    for x in 'lr':
        c = [Ps[i]['curl_'+x] for i in range(n)]; c = np.array([[v[f] for f in FING] if isinstance(v, dict) else [v]*5 for v in c]); c = lagged(c, max(.05, a['lag']*.8), a['loop'])
        for i in range(n): Ps[i]['curl_'+x] = dict(zip(FING, c[i]))
    fr = []; S.stretch = 0
    for p in Ps:
        for x in 'lr':       # hands to the ears / to the brooch are solved relative to the posed head and chest
            if p.get('_ear_'+x, 0) > 0 or p.get('_chest_'+x, 0) > 0:
                D, pos = S.solve(p); sg = SX(x)
                if p.get('_ear_'+x, 0) > 0: q = D['head']; c = pos['head']+q@(EYE0-H['head']+np.array([sg*.135, .03, -.10])); p['ik_'+x] = (c, D['spine3']@np.array([sg*.9, -.25, -.55]), p['_ear_'+x]); p['handabs_'+x] = (q@np.array([-sg*.10, .30, 1.]), q@np.array([-sg*1., .0, -.05]), p['_ear_'+x])
                else: q = D['spine3']; c = pos['spine3']+q@np.array([.075, -.165, .10]); p['ik_'+x] = (c, q@np.array([sg*.9, -.1, -.6]), 1.); p['handabs_'+x] = (q@np.array([-sg*.75, .02, .62]), q@np.array([0, 1., 0]), 1.)
        if '_eye' in p:
            tg, w = p['_eye']; hp = np.array(p['hips_p'], float); 
            for _ in range(4): p['hips_p'] = hp; D, pos = S.solve(p); e = pos['head']+D['head']@(EYE0-H['head']); hp = hp+(np.array(tg)-e)*w
            p['hips_p'] = hp
        fr.append(S.solve(p))
    if a['loop']: fr[-1] = ({k: v.copy() for k, v in fr[0][0].items()}, {k: v.copy() for k, v in fr[0][1].items()})
    chains = [b for c in S.chains.values() for b in c]
    if SIM: simulate(S, fr, a['loop'], colliders=COL)      # baked secondary motion is only the fallback for an engine without springs; the game drives these bones itself
    mxz = min(min(f[1]['toe_l'][2], f[1]['toe_r'][2]) for f in fr); act = bake(name, S, fr, rig, skip=() if SIM else chains); a['frames'] = fr; print(f'{name:16s} {n:4d} fr  overreach {S.stretch*100:.1f} cm  eye z {fr[-1][1]["eye_l"][2]:.2f}', flush=True); return act
if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--')+1:]; names = list(A) if argv[0] == 'all' else argv[0].split(',')
    for act in list(bpy.data.actions): bpy.data.actions.remove(act)
    for n in names: make(n)
    ad = rig.animation_data or rig.animation_data_create(); ad.action = bpy.data.actions[names[0]]; ad.action_slot = ad.action.slots[0]
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'mourner.blend'))
    if '--export' in argv:
        import mourner_export; mourner_export.export('mourner', rig, A, names)
