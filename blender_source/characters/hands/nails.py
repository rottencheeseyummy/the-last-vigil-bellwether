"""Nail plates as separate thin geometry following each digit.  -> nails.npz (mm, uv in mm)"""
import sys, numpy as np, torch
from hand_sdf import *
H = Hand(); NU, NV = 9, 8
V, F, UV, D = [], [], [], []
g = lambda lut, s: lut(torch.tensor(np.atleast_1d(s), dtype=F32)).numpy()
for di, n in enumerate(['thumb'] + ORDER):
    d = H.d[n]; nl = d.nail; k = nl['w'] / 6.15; sc = d.sn[-1]; over = 0.15 * k
    base = len(V); rows = []
    us = np.sin(np.linspace(-1, 1, NU) * np.pi / 2 * 0.92) / np.sin(np.pi / 2 * 0.92)
    for j in range(NV + 2):
        v = min(j, NV - 1) / (NV - 1)
        for u in us:
            s0 = nl['s0'] - 0.9 + 2.6 * k * u * u; s1 = nl['s1'] + over - 2.6 * k * abs(u) ** 2.4; s = s0 + (s1 - s0) * v
            wn = nl['w'] * (0.95 + 0.05 * min(1, max(0, (s - nl['s0']) / 5))); a = u * wn
            under = 0.
            if j == NV: under = 0.55; 
            if j == NV + 1: under = 0.75; s -= 1.6
            se = min(s, sc - 1.0); T = d.pn[-1] - d.pn[-3]; T = T / np.linalg.norm(T)
            P = np.array([np.interp(se, d.sn, d.pn[:, i]) for i in range(3)]) + T * (s - se)
            lat = np.array([np.interp(se, d.sn, d.LA.numpy()[:, i]) for i in range(3)]); i0 = min(np.searchsorted(d.sn, se), len(d.sn) - 1)
            tg = d.pn[i0] - d.pn[i0 - 1]; tg /= np.linalg.norm(tg); dors = np.cross(lat, tg); dors /= np.linalg.norm(dors)
            w, hd = g(d.w, se)[0], g(d.hd, se)[0]; e = 2.4
            b = hd * (1 - min(.97, abs(a) / w) ** e) ** (1 / e)
            # slight longitudinal curvature, sides tucked into the lateral folds, base under the cuticle
            lift = 0.42 - 0.55 * abs(u) ** 5 - 0.75 * (1 - min(1, (s - s0) / 1.6)) ** 2 - 0.10 * max(0, s - sc) 
            V.append(P + lat * a + dors * (b + lift - under)); UV.append((a, s - nl['s0'] - (0 if j < NV else -(j - NV + 1) * .5))); D.append(di)
    for j in range(NV + 1):
        for i in range(NU - 1):
            q = base + j * NU + i; F.append((q, q + 1, q + 1 + NU, q + NU))
np.savez(sys.argv[1], V=np.array(V), F=np.array(F), UV=np.array(UV), D=np.array(D)); print(len(V), len(F))
