"""Shared dimensions of the Mourner. Units cm, body space (x = her left, f = forward, z = up from the floor)."""
import numpy as np
HEAD_S = 1.10; HEAD_O = np.array([0, 2.3, 217.2])      # head space -> body space: p*HEAD_S+HEAD_O
J = dict(hips=(0, -1, 118), spine1=(0, -1.2, 128), spine2=(0, -2.2, 143), spine3=(0, -4.2, 160), neck=(0, -3.6, 191), head=(0, .4, 208.0), crown=(0, 1.0, 229),
 clavicle=(2.0, .5, 186.5), upperarm=(15.5, -3.8, 184.0), hip=(8.6, 0, 116), knee=(9.8, 1.6, 63), ankle=(10.4, -1.4, 11), ball=(11.2, 10.5, 2.6), toe=(11.6, 17.5, 2.2))
J = {k: np.array(v, float) for k, v in J.items()}
def _u(v): v = np.array(v, float); return v/np.linalg.norm(v)
_a = _u((np.sin(np.radians(40)), -.03, -np.cos(np.radians(40)))); _b = _u((np.sin(np.radians(34)), .13, -np.cos(np.radians(34))))
J['forearm'] = J['upperarm']+_a*37.5; J['hand'] = J['forearm']+_b*37.0
HY = _b; HZ = _u(np.cross(HY, (0, 1, 0))); HZ = HZ if HZ[0] > 0 else -HZ; HX = np.cross(HY, HZ); HX = HX if HX[1] > 0 else -HX   # hand frame: X thumb side, Y fingers, Z back of the hand
HM = np.stack([HX, HY, HZ])      # rows
def hand2body(p): return np.asarray(p, float)@HM+J['hand']
def _finger(base, spread, lens, bend):
    P = [np.array(base, float)]; a = np.radians(spread); d = np.array([np.sin(a), np.cos(a), 0]); t = 0
    for l, b in zip(lens, bend):
        t += np.radians(b); P.append(P[-1]+l*(d*np.cos(t)+np.array([0, 0, -1])*np.sin(t)))
    return P
F = dict(index=_finger((2.85, 10.0, .25), 5, (6.0, 4.0, 3.0), (6, 9, 6)), middle=_finger((.85, 10.5, .45), 1, (6.9, 4.7, 3.2), (7, 10, 7)),
 ring=_finger((-1.15, 9.9, .30), -3.5, (6.4, 4.4, 3.1), (9, 12, 8)), pinky=_finger((-2.95, 8.8, -.05), -9, (5.0, 3.3, 2.7), (12, 14, 9)))
F['thumb'] = [np.array(p, float) for p in [(2.0, 2.0, -.7), (4.7, 6.1, -1.7), (6.0, 10.1, -2.3), (6.7, 13.4, -2.6)]]
FING = ['thumb', 'index', 'middle', 'ring', 'pinky']
FR = dict(index=(.92, .74, .60, .44), middle=(.95, .76, .62, .45), ring=(.90, .72, .58, .43), pinky=(.80, .62, .51, .38), thumb=(1.15, .92, .74, .55))
WAIST_Z = 131.0

def hairline(az):      # height of the hairline over the azimuth (degrees from the front)
    a = np.abs(az); return np.interp(a, [0, 14, 30, 42, 52, 62, 72, 84, 100, 125, 180], [6.7, 6.9, 6.7, 5.2, 2.6, .8, -1.2, -.2, -1.5, -6.0, -8.6])
