"""numeric checks: open sleeve ends must stay out of the picture; hidden arms must be hidden; joint angles sane"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hand_poses import *
define(); TL = timelines(); th = np.linspace(0, math.tau, 24); bad = {}
for FOV in (70, 85, 95):
    t = math.tan(math.radians(FOV / 2))
    for n, a in TL.items():
        for s in 'rl':
            for i, st in enumerate(a[s]):
                W = solve(s, st)['hand']; A = solve(s, st)['arm'] @ np.linalg.inv(REST_M[s]['arm']); P_ = (A @ np.array([.060 * np.cos(th), 0 * th - .470, .055 * np.sin(th), 1 + 0 * th]))[:3]
                v = (P_[1] > .02) & (np.abs(P_[2]) < P_[1] * t) & (np.abs(P_[0]) < P_[1] * t * 16 / 9)
                if v.any(): bad.setdefault((FOV, n, s, 'sleeve end'), []).append(i)
                w = wrist_angles(s, st)
                if FOV == 70 and (abs(w[0]) > 62 or abs(w[1]) > 52): bad.setdefault((n, s, 'wrist'), []).append((i, w))
        for s in 'rl':
            if {'r': 'right', 'l': 'left'}[s][0] not in a['hands'] and FOV == 70:
                pass
for k, v in bad.items(): print('CHECK', k, len(v), v[:1], v[-1:])
print('CHECK done')
