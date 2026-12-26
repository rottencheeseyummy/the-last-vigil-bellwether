"""Pure-numpy skeleton, forward kinematics and skinning shared by the pose solver,
the Blender rig builder and the exporter.  Hand space in metres (right hand palm down,
+Y fingers, +Z back of hand, thumb at -X)."""
import math, numpy as np
FINGERS = ['index', 'middle', 'ring', 'little']; DIGITS = ['thumb'] + FINGERS
CHAIN = [('arm', None), ('hand', 'arm')]
for _d in DIGITS:
    for _i in (1, 2, 3): CHAIN.append((f'{_d}_{_i}', 'hand' if _i == 1 else f'{_d}_{_i-1}'))
CHAIN.append(('attach', 'hand'))
ELBOW = 0.265
GRIP = np.array([0.001, 0.0765, -0.0335]); GRIP_UP = np.array([-0.955, 0.285, 0.02])

def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def frame(y, z, o):
    """4x4 with Y axis y and Z axis as close as possible to z"""
    y = unit(y); x = unit(np.cross(y, z)); z = np.cross(x, y); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o; return M
def rot(axis, deg):
    a = unit(axis); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    M = np.eye(4); M[:3, :3] = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K; return M
RX = lambda d: rot((1, 0, 0), d); RY = lambda d: rot((0, 1, 0), d); RZ = lambda d: rot((0, 0, 1), d)
def T(x, y, z): M = np.eye(4); M[:3, 3] = (x, y, z); return M

# rest flexion of the modelled hand (must match hand_sdf.FINGERS)
REST = {'index': (16, 20, 11), 'middle': (15, 22, 12), 'ring': (17, 24, 12), 'little': (18, 22, 12)}

def skeleton(path):
    """rest matrices (hand space, metres) for the right hand from skeleton.json"""
    import json; S = json.load(open(path)); R = {}
    R['arm'] = frame((0, 1, 0), (0, 0, 1), (0, -ELBOW, 0)); R['hand'] = frame((0, 1, 0), (0, 0, 1), (0, 0, 0))
    L = {'arm': ELBOW, 'hand': 0.075, 'attach': 0.04}
    for d in DIGITS:
        J = np.array(S[d]['joints']) / 1000; lat = np.array(S[d]['lat'])
        for i in range(3):
            y = J[i + 1] - J[i]; z = np.cross(lat[i], unit(y)); R[f'{d}_{i+1}'] = frame(y, z, J[i]); L[f'{d}_{i+1}'] = float(np.linalg.norm(y))
    fwd = np.array([0, 1, 0.]); R['attach'] = frame(GRIP_UP, -fwd, GRIP)
    return R, L

def mirror(R):
    """left hand: mirror X, keep Y along the bone and Z dorsal"""
    out = {}
    for k, M in R.items():
        m = np.array([-1, 1, 1.]); 
        if k == 'attach': out[k] = frame(M[:3, 1] * m, M[:3, 2] * m, M[:3, 3] * m)
        else: out[k] = frame(M[:3, 1] * m, M[:3, 2] * m, M[:3, 3] * m)
    return out

def local_rots(fp, side):
    """fp: finger pose dict. fingers: (mcp, pip, dip, spread[, twist]) absolute flexion in degrees,
    spread + = away from the thumb side (relative to rest).  thumb: deltas (cmc flex, cmc abduct, cmc twist, mcp flex, ip flex)"""
    sg = 1 if side == 'r' else -1; out = {}
    for d in FINGERS:
        a = list(fp[d]) + [0] * (5 - len(fp[d])); r = REST[d]
        out[d + '_1'] = RZ(-sg * a[3]) @ RX(-(a[0] - r[0])) @ RY(sg * a[4]); out[d + '_2'] = RX(-(a[1] - r[1])); out[d + '_3'] = RX(-(a[2] - r[2]))
    t = fp['thumb']; out['thumb_1'] = RZ(-sg * t[1]) @ RX(-t[0]) @ RY(sg * t[2]); out['thumb_2'] = RX(-t[3]); out['thumb_3'] = RX(-t[4])
    return out

def fk(R, hand_world, fp, side, arm_world=None):
    """world matrix per bone given the world matrix of the hand bone"""
    lr = local_rots(fp, side); W = {'hand': hand_world}
    for b, p in CHAIN[2:]:
        rel = np.linalg.inv(R[p]) @ R[b]; W[b] = W[p] @ rel @ lr.get(b, np.eye(4))
    W['arm'] = arm_world if arm_world is not None else hand_world @ np.linalg.inv(R['hand']) @ R['arm']
    return W

def skin(V, Wt, bones, R, W):
    """linear blend skinning; V in hand space"""
    out = np.zeros_like(V); Vh = np.c_[V, np.ones(len(V))]
    for i, b in enumerate(bones):
        w = Wt[:, i]; k = w > 1e-5
        if k.any(): M = W[b] @ np.linalg.inv(R[b]); out[k] += (Vh[k] @ M.T)[:, :3] * w[k, None]
    return out
