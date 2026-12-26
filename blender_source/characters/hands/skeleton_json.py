"""writes skeleton.json (mm) from the implicit hand definition"""
import json, sys, numpy as np
from hand_sdf import *
o = {}
for n in ORDER:
    p, lat, d = finger_joints(n); o[n] = dict(joints=p.tolist(), lat=[lat.tolist()] * 3)
p, lats, d, L = thumb_joints(); o['thumb'] = dict(joints=p.tolist(), lat=lats.tolist())
json.dump(o, open('skeleton.json', 'w'), indent=1)
