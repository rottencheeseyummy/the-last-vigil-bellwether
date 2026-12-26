"""blender -b mourner_npc_<who>_mesh.blend -P mourner_npc_anim.py -- crane|bearer [--export]     clips of the two supporting characters"""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mourner_animlib import *
HERE = os.path.dirname(os.path.abspath(__file__)); argv = sys.argv[sys.argv.index('--')+1:]; WHO = argv[0]; rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
bones = [(b.name, b.parent.name if b.parent else None, np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones]; real = [b[0] for b in bones]; hp = np.array(rig.data.bones['head'].head_local)
for n, o in (('jaw', (0, 0, -.02)), ('eye_l', (.03, -.08, .06)), ('eye_r', (-.03, -.08, .06))):      # the solver expects a face; the Bearer has none
    if n not in real: bones.append((n, 'head', hp+o, hp+np.array(o)+[0, -.03, 0]))
S = Solver(bones); H = S.h; FEET = {x: S.h['toe_'+x][:2] for x in 'lr'}
SX = lambda x: 1 if x == 'l' else -1
def cy(t, n, ph=0, h=1): return math.sin(2*math.pi*(h*t/n+ph))
def add(a, b): return tuple(np.asarray(a, float)+np.asarray(b, float))
def gait(t, n, step, lift, duty, width, heel, toeoff, drag=None):
    out = {}
    for x, ph in (('l', 0.), ('r', .5)):
        u = (t/n+ph) % 1; k = .4 if drag == x else 1.; sw = 2*step*duty; a = -sw/2*.94; b = a+sw
        if u < duty: q = u/duty; y = a+sw*q; pitch = K(q, (0, -heel*k), (.16, 0), (.58, 0), (1, toeoff*(.7+.3*k), 'slow')); z = 0
        else: q = (u-duty)/(1-duty); e = q*q*(3-2*q)*.75+q*.25; y = b+(a-b)*e; pitch = K(q, (0, toeoff*(.7+.3*k)), (.45, 20*k+8*(1-k)), (.82, -heel*.7*k), (1, -heel*k)); z = lift*k*math.sin(math.pi*min(q*1.05, 1))**1.3
        out['foot_'+x] = dict(p=(-SX(x)*width, y, z), pitch=pitch, yaw=SX(x)*6, toe=None if duty*.55 <= u < duty else (-8 if u > duty else 0))
    return out
def turned(yaw, x, lift=0., splay=6, extra=(0, 0)):
    c, s = math.cos(R_(yaw)), math.sin(R_(yaw)); b = FEET[x]; q = np.array([c*b[0]-s*b[1], s*b[0]+c*b[1]])-b; return dict(p=(q[0]+extra[0], q[1]+extra[1], lift), yaw=yaw+SX(x)*splay, pitch=lift*220, toe=0)
A = {}
def action(name, n, loop, speed=0., **meta):
    def deco(f): A[name] = dict(n=n, loop=loop, speed=speed, f=f, meta=meta); return f
    return deco
if WHO == 'crane':
    # upright, contained, a woman who has given this speech before; the hands rest on each other in front of the coat
    def base(): 
        p = dict(hips_p=(0, 0, -.008), hips_r=(1, 0, 0), spine=(2, 0, 0), neck=(6, 0, 0), head=(-6, 0, 0), eyes=(0, 0), arm_l=(10, 7, 10, 20), arm_r=(10, 7, 10, 20), clav_l=(-1, 2), clav_r=(-1, 2), curl_l=dict(thumb=14, index=20, middle=24, ring=27, pinky=30), curl_r=dict(thumb=22, index=42, middle=50, ring=54, pinky=56), foot_l=dict(p=(-.01, 0, 0), yaw=8), foot_r=dict(p=(.01, .03, 0), yaw=-10))
        p['ik_r'] = ((-.125, -.205, .925), (-.9, .5, -.35), 1.); p['handabs_r'] = ((.80, -.42, -.32), (.30, .92, -.10), 1.); p['ik_l'] = ((.135, -.225, .955), (.9, .5, -.35), 1.); p['handabs_l'] = ((-.80, -.40, -.34), (-.30, .92, -.10), 1.); return p
    def shift(p, x, d):
        i = p['ik_'+x]; p['ik_'+x] = (add(i[0], d), i[1], i[2])
    def live(p, t, n):
        s = cy(t, n); b = .5+.5*cy(t, n/2, -.1); p['hips_p'] = (.010*s, 0, -.008-.002*abs(s)); p['hips_r'] = (1, 0, .8*s); p['spine'] = (2-.4*b, 0, -1.4*s); p['spine3'] = (-.8*b, 0, 0); p['neck'] = (6+.6*b, 0, 0); p['clav_l'] = (-1+1.0*b, 2); p['clav_r'] = (-1+1.0*b, 2)
        for x in 'lr': shift(p, x, (.006*s, -.004*b, .004*b))
        return p
    @action('idle', 151, True)
    def idle(t, n):
        m = n-1; p = live(base(), t, m); look = K(t, (0, 0), (48, 0), (62, 1), (92, 1), (108, 0)); p['head'] = (-6+1.5*cy(t, m, .2), 7*look+1.5*cy(t, m, .4), 1.5*cy(t, m)); p['eyes'] = (6*K(t, (44, 0), (48, 1), (88, 1), (94, 0)), 0); p['curl_l'] = {k: v+5*K(t, (110, 0), (116, 1), (126, 0)) for k, v in p['curl_l'].items()}; return p
    @action('talk', 181, True)
    def talk(t, n):
        m = n-1; p = live(base(), t, m); g = K(t, (0, 0), (22, 0), (38, 1), (66, .8), (84, 0)); g2 = K(t, (0, 0), (104, 0), (118, 1), (134, .7), (156, 0)); nod = 3.2*max(0, cy(t, m, 0, 5))**2+2*max(0, cy(t, m, .3, 3))**2; p['head'] = (-7+nod, 3*cy(t, m, .1, 2)-4*g2, 2.2*cy(t, m, .4)+2*g); p['spine'] = (3+1.5*g, 2*g-2*g2, p['spine'][2])
        # the left hand leaves the other one twice, palm turning up, small and dry
        q = g+.8*g2; i = p['ik_l']; h = p['handabs_l']; p['ik_l'] = (add(i[0], (.085*q, -.075*q, .055*q-.02*g2)), i[1], 1.); p['handabs_l'] = (add(np.array(h[0])*(1-.75*q), (.10*q, -.85*q, .10*q)), add(np.array(h[1])*(1-.95*q), (-.45*q, 0, .80*q)), 1.); p['curl_l'] = {k: v*(1-.45*q) for k, v in p['curl_l'].items()}; return p
    @action('gesture_keys', 120, False, key_moments={'keys_offered': 1.1, 'hand_returns': 2.6})
    def gesture_keys(t, n):
        p = live(base(), t, 151 if t < 0 else 150); a = K(t, (0, 0), (8, 0), (33, 1), (76, 1), (108, 0), (119, 0)); lift = math.sin(math.pi*np.clip((t-8)/28, 0, 1))*.03; jig = .007*math.sin(t*1.5)*K(t, (30, 0), (36, 1), (50, 0)); i = p['ik_r']; h = p['handabs_r']
        p['ik_r'] = (np.array(i[0])*(1-a)+np.array((-.17, -.44, 1.09))*a+np.array([0, 0, lift+jig]), (-.8, .5, -.6), 1.); p['handabs_r'] = (np.array(h[0])*(1-a)+np.array((.12, -1, .05))*a, np.array(h[1])*(1-a)+np.array((.75, .0, -.62))*a, 1.); p['curl_r'] = {k: v*(1-.12*a) for k, v in p['curl_r'].items()}; p['spine'] = add(p['spine'], (4*a, 5*a, 0)); p['head'] = (-6+7*K(t, (4, 0), (18, 1), (34, 1), (46, 0)), -4*a, 2*a); p['eyes'] = (0, 8*K(t, (2, 0), (10, 1), (34, 1), (40, 0))); shift(p, 'l', (.01*a, 0, -.01*a)); return p
    STEP = .62
    @action('walk', 31, True, 2*STEP/1.0, steps=[0., .5])
    def walk(t, n):
        m = n-1; p = base(); w = 2*math.pi*t/m; p.update(gait(t, m, STEP, .055, .60, .025, 15, 42)); del p['ik_l'], p['ik_r'], p['handabs_l'], p['handabs_r']; p['hips_p'] = (.020*math.sin(w+.1), 0, -.036+.014*-math.cos(2*w+.3)); p['hips_r'] = (3, -6*math.cos(w), 2.6*math.sin(w)); p['spine'] = (3, 9*math.cos(w-.2), -3*math.sin(w-.1)); p['neck'] = (6, -2*math.cos(w-.3), 0); p['head'] = (-7+.8*math.cos(2*w), -1.5*math.cos(w-.4), 0)
        p['arm_l'] = (4-19*math.cos(w-.15), 8, 8, 17-8*math.cos(w-.4)); p['arm_r'] = (5+14*math.cos(w-.15), 8, 8, 20+6*math.cos(w-.4)); p['wrist_l'] = (6+4*math.cos(w-.8), 0, 4); p['wrist_r'] = (6-4*math.cos(w-.8), 0, 4); return p
else:
    # it has been carrying for a long time: the back never comes up again, the right shoulder hangs from a weight that is not there
    GR = dict(thumb=34, index=62, middle=66, ring=68, pinky=66)
    def base():
        return dict(hips_p=(0, .045, -.040), hips_r=(9, 0, 0), spine=(27, 0, 0), neck=(16, 0, 0), head=(-14, 0, 0), arm_space='world', arm_l=(12, 5, 20, 16), arm_r=(10, 4, 18, 12), clav_l=(-4, 12), clav_r=(-6, 12), wrist_l=(12, 0, 0), wrist_r=(10, 0, 0), curl_l=dict(thumb=14, index=20, middle=26, ring=30, pinky=34), curl_r=dict(thumb=18, index=26, middle=30, ring=34, pinky=36), foot_l=dict(p=(0, -.03, 0), yaw=9), foot_r=dict(p=(0, .03, 0), yaw=-12))
    @action('idle', 181, True)
    def idle(t, n):
        m = n-1; s = cy(t, m); b = .5+.5*cy(t, m, -.1, 2); p = base(); p['hips_p'] = (.014*s, .06, -.050-.004*b); p['hips_r'] = (9, 0, 1.2*s); p['spine'] = (27-1.6*b, 0, -2.4*s); p['spine3'] = (-1.2*b, 0, 0); p['head'] = (-14+1.5*cy(t, m, .2), 3*cy(t, m, .4), 5+2*cy(t, m, .3)); p['arm_l'] = (12+1.5*s, 5, 20, 16); p['arm_r'] = (10-1.5*cy(t, m, .1), 4, 18, 12); return p
    STEP = .475
    @action('walk', 39, True, 2*STEP/(38/30), steps=[0., .5])
    def walk(t, n):
        # the pace of a funeral: each step waits before it takes the weight; carries at arm's length on the right
        m = n-1; w = 2*math.pi*t/m; p = base(); p.update(gait(t, m, STEP, .045, .68, .03, 8, 30, 'r')); p['hips_p'] = (.042*math.sin(w+.1)+.01, .05, -.085+.016*-math.cos(2*w+.4)); p['hips_r'] = (10, -6*math.cos(w), 3.5*math.sin(w)+1); p['spine'] = (27+1.8*math.cos(2*w), 8*math.cos(w-.4), 5-4.5*math.sin(w-.3)); p['head'] = (-14+2*math.cos(2*w-1.2), -2*math.cos(w-.8), -4+2.5*math.sin(w-1)); p['arm_l'] = (14-9*math.cos(w-.5), 6, 20, 18+3*math.cos(w-1)); p['arm_r'] = (6+2.5*math.cos(w-.6), 4, 10, 4); p['clav_r'] = (-11-1.5*math.cos(2*w-.6), 9); p['curl_r'] = GR; p['wrist_r'] = (2, 0, -20); p['wrist_l'] = (12+4*math.cos(w-1.2), 0, 0); return p
    @action('stand_carry', 151, True)
    def stand_carry(t, n):
        m = n-1; s = cy(t, m); b = .5+.5*cy(t, m, -.1, 2); tr = .35*noise(0, 1)*0; p = base(); p['hips_p'] = (.034+.006*s, .06, -.060-.005*b); p['hips_r'] = (9, 0, 3+.8*s); p['spine'] = (25-1.5*b, 4, 7-1.2*s); p['head'] = (-10+1.2*cy(t, m, .2), -3, -7+1.4*cy(t, m, .35)); p['arm_r'] = (7+.6*s, 4, 10, 4); p['clav_r'] = (-12+1.5*b, 8); p['clav_l'] = (3, 9); p['curl_r'] = GR; p['wrist_r'] = (2, 0, -20); p['arm_l'] = (4, 13, 20, 22+1.5*s); return p
    @action('turn', 76, False, yaw_total=180, key_moments={'body_follows': .6})
    def turn(t, n):
        y = K(t, (0, 0), (14, 0), (60, 180), (75, 180)); sh = K(t, (0, 0), (6, 0), (50, 180), (75, 180)); hd = K(t, (0, 0), (18, 0), (68, 180), (75, 180)); p = base(); q = math.sin(math.pi*np.clip(t/75, 0, 1)); p['hips_p'] = (.02*q, .06*math.cos(R_(y)), -.050-.025*q); p['hips_p'] = (.06*math.sin(R_(y))*-1+.0, .06*math.cos(R_(y)), -.050-.025*q); p['hips_r'] = (9, y, 0); p['spine'] = (27, sh-y, 0); p['neck'] = (16, (hd-sh)*.45, 0); p['head'] = (-14, (hd-sh)*.55, 5*q)
        for x, st in (('l', (10, 32, 58)), ('r', (20, 44, 70))):      # two dragging steps with each foot
            a, b_, c = st; f1 = K(t, (a, 0), (a+11, 95)); f2 = K(t, (b_, 0), (b_+12, 85)); l = .022*(math.sin(math.pi*np.clip((t-a)/11, 0, 1))+math.sin(math.pi*np.clip((t-b_)/12, 0, 1))); ex = -.03 if x == 'l' else .03; yy = f1+f2; p['foot_'+x] = turned(float(yy), x, l, 9, (-ex*math.sin(R_(yy)), ex*math.cos(R_(yy)))); p['arm_'+x] = (12+5*q, 6+5*q, 20, 16)
        p['arm_space'] = 'chest'; p['arm_l'] = (44, 6, 20, 14); p['arm_r'] = (42, 5, 18, 12); return p
for act in list(bpy.data.actions): bpy.data.actions.remove(act)
order = [b for b in S.order]
for name, a in A.items():
    n = a['n']; S.order = order; fr = [a['f'](float(i), n) for i in range(n)]
    for x in 'lr':
        c = np.array([[p['curl_'+x][f] for f in FING] for p in fr]); c = lagged(c, .8, a['loop']); 
        for i in range(n): fr[i]['curl_'+x] = dict(zip(FING, c[i]))
    S.stretch = 0; sol = [S.solve(p) for p in fr]
    if 'keys_r' in real:      # pendulum: hangs vertically, turns with the hand, swings when the hand is moved
        g0 = np.array(rig.data.bones['keys_r'].head_local)-np.array(rig.data.bones['hand_r'].head_local); ax = np.array(rig.data.bones['middle_1_r'].head_local)-np.array(rig.data.bones['hand_r'].head_local); G = np.array([p['hand_r']+D['hand_r']@g0 for D, p in sol]); m = n-1 if a['loop'] else n; dt = 1/30; h = 16
        vel = np.array([(G[(i+1) % m]-G[(i-1) % m])*15 if a['loop'] else (G[min(i+1, n-1)]-G[max(i-1, 0)])*15 for i in range(m)]); acc = np.array([(vel[(i+1) % m]-vel[(i-1) % m])*15 if a['loop'] else (vel[min(i+1, n-1)]-vel[max(i-1, 0)])*15 for i in range(m)]); x = np.zeros(2); v = np.zeros(2); X = np.zeros((n, 2)); w = 12.
        for lap in range(5 if a['loop'] else 1):
            for i in range(m):
                X[i] = x
                for _ in range(h): v = v+(-w*w*x-2*.22*w*v-acc[i, :2])*dt/h; x = x+v*dt/h
        for i, (D, p) in enumerate(sol):
            d = D['hand_r']@ax; yw = math.atan2(d[1], d[0])-math.atan2(ax[1], ax[0]); t = np.clip(X[i % m]/.07, -.5, .5); cz, sz = math.cos(yw), math.sin(yw); rx, ry = t[1], -t[0]; Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]]); Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]]); D['keys_r'] = Rx@Ry@np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    if a['loop']: sol[-1] = sol[0]
    S.order = [b for b in order if b in real]; bake(name, S, sol, rig); lo = min(min(p['toe_l'][2], p['toe_r'][2]) for _, p in sol); print(f'{name:14s} {n:4d} fr  leg overreach {S.stretch*100:.1f} cm  toe joint min {lo*100:.1f} cm (rest {H["toe_l"][2]*100:.1f})')
ad = rig.animation_data or rig.animation_data_create(); act = bpy.data.actions['idle']; ad.action = act; ad.action_slot = act.slots[0]; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, f'mourner_npc_{WHO}.blend'))
if '--export' in argv: import mourner_export; mourner_export.export(WHO, rig, A, list(A))
