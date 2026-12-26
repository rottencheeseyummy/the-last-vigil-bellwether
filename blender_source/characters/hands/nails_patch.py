"""replace only the nail plates inside hand_mesh.npz (same packing as uvmap.py).  args: nails.npz"""
import sys, numpy as np
d = dict(np.load('hand_mesh.npz')); n = np.load(sys.argv[1]); U = n['UV'].copy(); S = float(d['S'])
for k in range(5): U[n['D'] == k] += (12 + k * 20.0, 2.0)
d.update(nV=n['V'], nF=n['F'], nUV=(U + 2.0) / S, nD=n['D']); np.savez('hand_mesh.npz', **d)
