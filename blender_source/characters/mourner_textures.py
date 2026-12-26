"""python mourner_textures.py face|skin|dress|underskirt|veil|hair|small|all      paints every texture of the Mourner (system python: numpy, scipy, PIL)"""
import numpy as np, pickle, sys, os
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
from mourner_sdf import *
HERE = os.path.dirname(os.path.abspath(__file__)); BD = os.path.join(HERE, 'mourner_build'); OUT = os.path.normpath(os.path.join(HERE, '../../assets/textures/characters')); os.makedirs(OUT, exist_ok=True)
F32 = np.float32
def col(*c): return np.array(c, F32)/255
def save(name, a, mode=None):
    a = np.clip(a, 0, 1); a = (a*255+.5).astype(np.uint8); Image.fromarray(a).save(os.path.join(OUT, name), compress_level=6); print('wrote', name, a.shape, flush=True)
def lerp(a, b, t): return a+(b-a)*(t[..., None] if np.ndim(a) and np.ndim(t) == np.ndim(a)-1 or (np.ndim(b) == 1 and np.ndim(t) >= 1) else t)

class Noise:
    def __init__(s, seed): s.r = np.random.default_rng(seed); s.v = s.r.random((32, 32, 32)).astype(F32)
    def __call__(s, p, f):          # value noise in 3D, 0..1, smooth
        p = p*F32(f)+F32(1000); i = np.floor(p).astype(np.int32); t = (p-i).astype(F32); t = t*t*t*(t*(t*6-15)+10); i &= 31; j = (i+1) & 31; v = s.v; x, y, z = i[..., 0], i[..., 1], i[..., 2]; X, Y, Z = j[..., 0], j[..., 1], j[..., 2]; a, b, c = t[..., 0], t[..., 1], t[..., 2]
        c00 = v[x, y, z]*(1-a)+v[X, y, z]*a; c10 = v[x, Y, z]*(1-a)+v[X, Y, z]*a; c01 = v[x, y, Z]*(1-a)+v[X, y, Z]*a; c11 = v[x, Y, Z]*(1-a)+v[X, Y, Z]*a
        return (c00*(1-b)+c10*b)*(1-c)+(c01*(1-b)+c11*b)*c
    def fbm(s, p, f, o=4, g=.5):
        r = 0; a = 1; n = 0
        for k in range(o): r = r+a*s(p+k*7.3, f*2**k); n += a; a *= g
        return r/n
NZ = Noise(1)
def sm(a, b, x): return smooth(a, b, x).astype(F32) if isinstance(x, np.ndarray) else smooth(a, b, x)

def raster(parts, res, attrs):
    """rasterise uv triangles; returns mask, part index and interpolated vertex attributes, plus cm per texel"""
    idx = np.full((res, res), -1, np.int32); bary = np.zeros((res, res, 3), F32); off = 0; tris = []; 
    A = {k: [] for k in attrs}; sc = []; pid = []
    for pi, p in enumerate(parts):
        uv = p['uv']*[res, -res]+[0, res]; v = p['v']; e = np.linalg.norm(np.cross(v[p['tri'][:, 1]]-v[p['tri'][:, 0]], v[p['tri'][:, 2]]-v[p['tri'][:, 0]]), axis=1); d1 = uv[:, 1]-uv[:, 0]; d2 = uv[:, 2]-uv[:, 0]; ar = d1[:, 0]*d2[:, 1]-d1[:, 1]*d2[:, 0]; sc.append(np.sqrt(e/np.maximum(np.abs(ar), 1e-6)))
        for k in attrs: A[k].append(p[k][p['tri']].astype(F32))
        for n in range(len(uv)):
            a, b, c = uv[n]; lo = np.maximum(np.floor(uv[n].min(0)-1).astype(int), 0); hi = np.minimum(np.ceil(uv[n].max(0)+1).astype(int), res-1)
            if (hi < lo).any() or abs(ar[n]) < 1e-9: continue
            X, Y = np.meshgrid(np.arange(lo[0], hi[0]+1)+.5, np.arange(lo[1], hi[1]+1)+.5); w1 = ((X-a[0])*d2[n, 1]-(Y-a[1])*d2[n, 0])/ar[n]; w2 = ((Y-a[1])*d1[n, 0]-(X-a[0])*d1[n, 1])/ar[n]; w0 = 1-w1-w2; m = (w0 > -.001) & (w1 > -.001) & (w2 > -.001)
            if not m.any(): continue
            r, q = np.nonzero(m); r += lo[1]; q += lo[0]; idx[r, q] = off+n; bary[r, q] = np.stack([w0[m], w1[m], w2[m]], -1)
        off += len(uv); pid += [pi]*len(uv)
    mask = idx >= 0; ii = idx[mask]; bb = bary[mask]; out = {}
    for k in attrs:
        a = np.concatenate(A[k])[ii]; out[k] = (a*(bb[..., None] if a.ndim == 3 else bb)).sum(1).astype(F32)
    out['scale'] = np.concatenate(sc)[ii].astype(F32); out['pid'] = np.array(pid)[ii]; return mask, out
def fillimg(mask, vals, res, bg=0):
    im = np.full((res, res)+vals.shape[1:], bg, F32); im[mask] = vals; return im
def dilate(mask, *ims):
    i = ndi.distance_transform_edt(~mask, return_distances=False, return_indices=True); return [im[i[0], i[1]] for im in ims]
def normal_from_height(h, scale, strength=1.0):
    gy, gx = np.gradient(h); nx = -gx/scale*strength; ny = gy/scale*strength; n = np.stack([nx, ny, np.ones_like(nx)], -1); return n/np.linalg.norm(n, axis=-1, keepdims=True)
def pores(res, spacing, sigma, seed, jitter=.9):
    r = np.random.default_rng(seed); n = int(res/spacing); g = np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2)+.5+r.uniform(-.5, .5, (n*n, 2))*jitter; g = np.clip((g*spacing).astype(int), 0, res-1); im = np.zeros((res, res), F32); np.add.at(im, (g[:, 1], g[:, 0]), r.uniform(.35, 1, n*n).astype(F32)); im = ndi.gaussian_filter(im, sigma)*2*np.pi*sigma**2; return np.clip(im, 0, 1.4)

def sdf_ao(fn, p, n, hs=(.25, .6, 1.3, 2.6), k=1.0):
    occ = 0
    for h in hs: occ = occ+np.clip(1-np.clip(fn(p+n*h), 0, None)/h, 0, 1)*(.9 if h < 1 else .7)
    return np.clip(1-k*occ/len(hs), 0, 1)

# =====================================================================================================  FACE
def lines_field(P, strokes, base=None):
    """sum of fine grooves; strokes: (polyline 3D, width, depth)"""
    h = np.zeros(len(P), F32)
    for pts, w, dp in strokes:
        lo, hi = pts.min(0)-4*w, pts.max(0)+4*w; m = ((P > lo) & (P < hi)).all(1); i = np.nonzero(m)[0]
        if len(i) == 0: continue
        d, t = polyline_dist(P[i], pts); g = np.exp(-(d/w)**2)-.35*np.exp(-(d/(2.2*w))**2); h[i] += dp*g*np.sin(np.clip(t*.94+.03, 0, 1)*np.pi)**.5
    return h
def face():
    import mourner_head as H
    from mourner_dims import hairline
    res = 4096; parts = pickle.load(open(os.path.join(BD, 'paint.pkl'), 'rb'))['face']; rg = pickle.load(open(os.path.join(BD, 'head_base.pkl'), 'rb')); v0, RG = rg[0], rg[5]
    for p in parts:
        r = p['raw']; n = vnormals(r, [p['tri']]); n *= np.sign((n*(r-V(0, -1, 0))).sum(1).mean() if p['part'] == 'face' else 1)
        p['ao'] = sdf_ao(H.head_sdf, r, n if p['part'] == 'face' else n, k=1.15) if p['part'] == 'face' else np.clip(.35+.65*np.linalg.norm((r-r.mean(0))*[0, .5, .33], axis=1), .3, 1)
    mask, A = raster(parts, res, ['raw', 'ao']); print('raster', mask.mean(), flush=True); P = A['raw']; ao = A['ao']; sc = A['scale']; x, f, z = P.T; X = np.abs(x); isf = np.array([p['part'] == 'face' for p in parts])[A['pid']]; fr = sm(1.5, 4, f)*isf
    rng = np.random.default_rng(3)
    n1 = NZ.fbm(P, .35, 3); n2 = NZ.fbm(P+31, 1.1, 4); n3 = NZ.fbm(P+77, 3.5, 3); hi = NZ.fbm(P+11, 16, 2)
    # ---- colour
    c = np.broadcast_to(col(205, 196, 181), P.shape).copy()
    c = lerp(c, col(183, 180, 172), sm(.42, .68, n1)*.75); c = lerp(c, col(214, 200, 172), sm(.52, .74, n2)*.55); c = lerp(c, col(168, 166, 166), sm(.55, .80, n3)*.35)
    c *= (1+(hi-.5)*.10)[:, None]
    flush = gauss(np.sqrt((X/1.2)**2+((z+3.9)/1.1)**2), 1)*sm(8, 9.5, f)*.45+(~isf)*.45; c = lerp(c, col(176, 146, 138), flush.astype(F32)*.55)
    # sunken colour around the eyes, darkest at the inner corner and under the lid
    ex = X-3.15; e = np.sqrt((ex/2.0)**2+((z+.25)/1.5)**2); ring = gauss(e, 1.0)*fr; c = lerp(c, col(118, 100, 101), (ring*.72*(.75+.5*n2)).astype(F32)); inner = gauss(np.sqrt(((X-1.75)/.75)**2+((z+.45)/.95)**2), 1)*fr; c = lerp(c, col(88, 70, 76), (inner*.60).astype(F32))
    trough = gauss(np.abs(z+1.55-.18*(X-3.1)**2*-.5), .55)*gauss(ex, 1.9)*fr; c = lerp(c, col(120, 104, 110), (trough*.45).astype(F32)); hol = gauss(np.sqrt(((X-4.6)/1.7)**2+((z+6.2)/2.4)**2), 1)*fr; c = lerp(c, col(150, 146, 146), (hol*.42).astype(F32))
    # veins: thin, blue-grey, temples, lids, neck
    wp = P+(np.stack([NZ.fbm(P+5, .9, 2), NZ.fbm(P+9, .9, 2), NZ.fbm(P+13, .9, 2)], -1)-.5)*2.2; vn = np.exp(-((NZ(wp, .55)-.5)/.012)**2)+.6*np.exp(-((NZ(wp+50, 1.0)-.5)/.012)**2); vm = (gauss(np.sqrt(((X-5.2)/1.7)**2+((z-2.6)/2.4)**2), 1)*.9+ring*.55+sm(-12.5, -15, z)*.55+hol*.4+.10)*isf; c = lerp(c, col(120, 126, 142), np.clip(vn*vm*.42, 0, .6).astype(F32))
    # lips
    b0 = v0[RG['mouth']['seq'][5]]; poly = b0[:, [0, 2]]; sel = np.nonzero((X < 3.2) & (z > -9.3) & (z < -5.9) & (f > 5.5) & isf)[0]; q = np.stack([x[sel], z[sel]], 1); dd = polyline_dist(np.pad(q, ((0, 0), (0, 1))), np.pad(np.vstack([poly, poly[:1]]), ((0, 0), (0, 1))))[0]; ins = np.zeros(len(sel), bool); pj = np.roll(poly, -1, 0)
    for a, b in zip(poly, pj): cc = ((a[1] > q[:, 1]) != (b[1] > q[:, 1])) & (q[:, 0] < (b[0]-a[0])*(q[:, 1]-a[1])/(b[1]-a[1]+1e-12)+a[0]); ins ^= cc
    lip = np.zeros(len(P), F32); lip[sel] = sm(-.10, .14, np.where(ins, dd, -dd)+(n3[sel]-.5)*.18); midl = np.exp(-(np.abs(z+7.28+.36*np.clip(X/2.55, 0, 1)**2.4)/.13)**2)*lip
    c = lerp(c, col(142, 114, 112), lip*.72); c = lerp(c, col(74, 50, 52), (midl*.75).astype(F32)); crack = sm(.60, .78, NZ(P*np.array([1, .3, .22], F32), 7.0))*lip; c = lerp(c, col(98, 74, 74), crack*.45); c = lerp(c, col(188, 174, 162), sm(.66, .8, NZ.fbm(P+200, 5, 2))*lip*.35)
    corner = gauss(np.sqrt(((X-2.6)/.45)**2+((z+7.6)/.35)**2), 1)*fr; c = lerp(c, col(92, 74, 72), (corner*.6).astype(F32))
    # lid margins
    lid = np.zeros(len(P), F32)
    for nm in ('eyeL', 'eyeR'):
        r = RG[nm]; m0 = v0[r['lid']['m0'][0]]; s_ = np.nonzero((np.abs(x-m0[:, 0].mean()) < 2.3) & (np.abs(z) < 1.6) & (f > 4) & isf)[0]; d = polyline_dist(P[s_], np.vstack([m0, m0[:1]]))[0]; lid[s_] = np.maximum(lid[s_], np.exp(-(d/.13)**2))
        d2 = d; c[s_] = lerp(c[s_], col(150, 112, 108), (np.exp(-(d2/.16)**2)*.75).astype(F32)); c[s_] = lerp(c[s_], col(112, 86, 86), (np.exp(-(d2/.42)**2)*.32).astype(F32))
    # grief tracks: the dye of the veil, dissolved and dried on the cheeks
    wob = (NZ(np.stack([0*x, 0*x, z], -1).astype(F32), .5)-.5)*.5; tr = np.zeros(len(P), F32)
    for sx, xs, zl, w, a in ((1, 2.35, -8.5, .16, .8), (1, 3.35, -10.8, .22, .95), (1, 4.0, -6.0, .12, .55), (-1, 2.05, -6.8, .14, .7), (-1, 3.05, -11.8, .22, 1.0), (-1, 3.75, -9.0, .13, .6), (1, 2.8, -4.9, .10, .5), (-1, 2.6, -5.2, .10, .6)):
        cx = sx*(xs+.10*(-z-1)*(.4 if xs > 3 else -.12)+wob*1.3+.35*np.exp(-((z+4)/1.8)**2)*(xs-2.4)*.5); ww = w*(.7+.8*n2); t_ = np.exp(-((x-cx)/ww)**2)*.55+.8*np.exp(-((np.abs(x-cx)-ww*1.2)/(ww*.32))**2); tr = np.maximum(tr, (t_*a*sm(-.62, -1.2, z)*(1-sm(zl+2.5, zl, z)) if False else t_*a*sm(-.55, -1.1, z)*sm(zl, zl+2.2, z)).astype(F32))
    tr *= fr*(.45+.9*NZ.fbm(P+300, 2.2, 3)); c = lerp(c, col(70, 64, 66), np.clip(tr*.62, 0, .75).astype(F32))
    # eyebrows, sparse, drawn hair by hair in brow space
    br_ = (X-1.15)/3.9; bz = 1.75+.75*np.sin(np.clip(br_, 0, 1)*2.4)*.9-.35*np.clip(br_, 0, 1)**2+.0; bw = .36*(1-.65*np.clip(br_, 0, 1))*sm(-.06, .10, br_)*sm(1.05, .75, br_); dv = (z-bz)/np.maximum(bw, .02); hairp = np.stack([X*1.0-(z-bz)*(.35-1.6*np.clip(br_, 0, 1)), z*.16, X*0], -1).astype(F32); hh_ = NZ(hairp+20*(x < 0)[:, None], 26)*.6+NZ(hairp+90, 41)*.4; brow = sm(.50, .66, hh_)*np.exp(-dv**2*.9)*(bw > .02)*fr*sm(.30, .55, NZ.fbm(P+400, 1.6, 2)+.12); c = lerp(c, col(44, 36, 33), np.clip(brow*.85, 0, .9).astype(F32)); c = lerp(c, col(120, 108, 102), (np.exp(-dv**2)*(bw > .02)*fr*.22).astype(F32))
    # scalp and baby hair
    az = np.degrees(np.arctan2(x, f+1.2)); hl = hairline(az).astype(F32); st = NZ(np.stack([az*.22, z*.12, 0*z], -1).astype(F32), 5.0); sa = sm(-.9, .5, z-hl+(st-.5)*2.6)*isf; c = lerp(c, col(34, 28, 26), sa*.92)
    # dirt in the folds, water marks, darker neck base
    cav = np.clip(1-ao, 0, 1); c = lerp(c, col(92, 80, 74), np.clip((cav-.25)*.9, 0, .55)*(1-lip*.6)); wm = np.exp(-((NZ.fbm(P+500, .45, 3)-.52)/.010)**2); c = lerp(c, col(150, 138, 120), wm*.22*isf); c = lerp(c, col(120, 112, 104), sm(-15, -23, z)*.45*isf)
    # ---- height, cm
    h = np.zeros(len(P), F32); full = lambda a: fillimg(mask, a, res)
    pr = pores(res, 9.5, 1.9, 5)[mask]; pr2 = pores(res, 16, 3.0, 6)[mask]; pm = (.35+.9*gauss(np.sqrt((X/2.6)**2+((z+3)/2.4)**2), 1)+.5*gauss(np.sqrt((X/3.5)**2+((z-4)/2)**2), 1)+.35*gauss(np.sqrt((X/2)**2+((z+11)/1.5)**2), 1))*(1-lip)*(1-ring*.7); h -= .0062*pr*pm; h -= .0075*pr2*np.clip(pm-.45, 0, 1); c *= (1-.16*pr*np.clip(pm, 0, 1)*fr)[:, None]
    cp = NZ(P*np.array([1, 1, 2.2], F32), 9)+NZ(P*np.array([2.0, 1, .9], F32)+40, 11); h += .0050*(np.abs(cp-1)-.2)*(1+1.4*ring); h += .016*(NZ.fbm(P+60, 1.6, 2)-.5)+.007*(NZ.fbm(P+61, 4.0, 2)-.5)
    S = []; fp = H.fpts
    def add(pts, w, dp, mir=True, jit=.05):
        for s in ((1, -1) if mir else (1,)): Q = np.array([(s*a, b) for a, b in pts])+rng.normal(0, jit, (len(pts), 2)); S.append((fp(Q, 16), w*rng.uniform(.8, 1.25), dp*rng.uniform(.7, 1.2)))
    for i in range(6): z0 = 3.0+i*.72; add([(-3.6+.3*i, z0-.35), (-1.6, z0+.18+.12*i*.3), (0, z0+.02), (1.6, z0+.2), (3.7-.3*i, z0-.3)], .060, -.030, False, .10)
    for i in range(9): add([(rng.uniform(-3, .5), 3+i*.55), (rng.uniform(.6, 3), 3.1+i*.55)], .035, -.014, False, .12)
    for i in range(6): a = np.radians(28-i*14); add([(4.85, .05-.12*i), (4.85+.75*np.cos(a), .05-.10*i+.7*np.sin(a)), (4.95+1.35*np.cos(a), 1.35*np.sin(a)-.1*i)], .045, -.028)      # crow's feet
    for i in range(11): u = i/10; add([(1.7+.25*i, -.78-.05*np.sin(u*3)), (1.95+.26*i, -1.12-.18*np.sin(u*3)), (2.25+.25*i, -1.45-.3*np.sin(u*3))], .032, -.017)      # crepe under the eye
    for i in range(4): add([(1.75, -.72-.17*i), (3.0, -1.02-.22*i), (4.5, -.70-.2*i)], .035, -.020)
    for i in range(4): add([(1.9, .38+.10*i), (3.1, .72+.13*i), (4.5, .40+.12*i)], .028, -.016)
    for i in range(17): xx = -2.0+.25*i; add([(xx*1.06, -6.05), (xx, -6.55), (xx*.98, -7.0)], .034, -.020*(1 if abs(xx) > .3 else .3), False, .03); add([(xx*.98, -7.45), (xx, -7.9), (xx*1.05, -8.45)], .034, -.018, False, .03)     # lip lines
    for i in range(5): add([(3.2+.33*i, -4.2-.2*i), (3.6+.30*i, -6.0), (3.4+.22*i, -8.0)], .045, -.018)
    for i in range(3): add([(-.35+.3*i, .7), (-.30+.28*i, 1.6), (-.45+.42*i, 2.5)], .05, -.030, False)
    h += lines_field(P, S)
    for zz, dp in ((-14.6, .05), (-17.2, .06), (-19.6, .045), (-16.1, .025), (-18.4, .02)): h -= dp*np.exp(-((z-zz-.35*np.sin(x*.45+zz)-.10*X-(n2-.5)*.8)/.07)**2)*isf*sm(0, 2, f+X*.3)
    h += brow*.010; h -= crack*.012; h += tr*.004+wm*.003
    gr = np.clip(-ndi.gaussian_filter(full(h), 1.5)[mask]*14, 0, .5); c = lerp(c, col(120, 98, 92), gr.astype(F32)*.7)
    # ---- roughness / occlusion / sss
    ro = .56+.12*(n2-.5)+.10*(n3-.5)-.10*gauss(np.sqrt((X/2.6)**2+((z+2)/4)**2), 1)*fr-.24*lid-.13*lip+.12*crack-.10*np.clip(tr, 0, 1)-.07*ring+.10*sa+.05*(1-pr)*0
    ss = np.clip(.62+.30*(~isf)+.25*flush+.2*ring-.5*sa-.25*cav, 0, 1); oc = np.clip(ao*1.06, 0, 1)**1.15
    H_, SC = dilate(mask, full(h), full(sc)); nm = normal_from_height(H_, np.maximum(SC, 1e-3)); C, ORM, S_ = dilate(mask, full(c.astype(F32)), full(np.stack([oc, np.clip(ro, .12, .95), 0*ro], -1).astype(F32)), full(ss.astype(F32)))
    save('mourner_face_albedo.png', C); save('mourner_face_normal.png', nm*.5+.5); save('mourner_face_orm.png', ORM); save('mourner_face_sss.png', S_)

# =====================================================================================================  HANDS AND BODY
def skin():
    from mourner_dims import F, FR, FING
    res = 4096; parts = pickle.load(open(os.path.join(BD, 'paint.pkl'), 'rb'))['skin']; 
    for p in parts: p['nr'] = p['n']; p['hand'] = np.full(len(p['v']), float(p['part'] == 'hand'))
    mask, A = raster(parts, res, ['v', 'nr', 'hand']); P = A['v']; N = A['nr']; hd = A['hand'] > .5; sc = A['scale']; print('raster', mask.mean(), flush=True)
    n1 = NZ.fbm(P, .3, 3); n2 = NZ.fbm(P+31, .9, 4); n3 = NZ.fbm(P+7, 3, 3); hi = NZ.fbm(P+11, 14, 2); c = np.broadcast_to(col(202, 193, 179), P.shape).copy(); c = lerp(c, col(178, 176, 170), sm(.42, .66, n1)*.7); c = lerp(c, col(208, 192, 164), sm(.54, .76, n2)*.5); c = lerp(c, col(160, 156, 158), sm(.56, .8, n3)*.35); c *= (1+(hi-.5)*.10)[:, None]
    h = np.zeros(len(P), F32); ro = .55+.14*(n2-.5); oc = np.ones(len(P), F32); ss = np.full(len(P), .55, F32); back = np.where(hd, sm(-.35, .35, N[:, 2]), 0).astype(F32); I = np.nonzero(hd)[0]; p = P[I]
    D = np.full(len(I), 1e9); knu = np.zeros(len(I)); tip = np.zeros(len(I)); hh = np.zeros(len(I)); ndk = np.zeros(len(I))
    for f in FING:
        Q = np.array(F[f]); L = [np.linalg.norm(Q[i+1]-Q[i]) for i in range(3)]; d, t = polyline_dist(p, Q); s = t*sum(L); d = d/FR[f][1]; near = np.exp(-(d/1.25)**4); bk = back[I]; hw = near
        for j, sj in enumerate((0, L[0], L[0]+L[1])):
            if f == 'thumb' and j == 0: continue
            knu = np.maximum(knu, np.exp(-((s-sj)/.62)**2)*near*bk*(t > 0))
            if j:
                for k in range(-4, 5): hh -= .020*np.exp(-((s-sj-k*.17-.05*np.sin(p[:, 0]*5+k))/.042)**2)*near*bk*np.exp(-(k/3)**2)*(t > 0)
                for k in (-.10, .10): hh -= .035*np.exp(-((s-sj-k)/.055)**2)*near*(1-bk)*(t > 0)
        tp = np.maximum(tip, sm(sum(L)-2.6, sum(L)-.2, s)*near); tip = tp
        Ls = sum(L); hh += .010*np.sin(p@np.array([28., 6, 5])+2*np.sin(p[:, 1]*3))*np.exp(-((s-Ls+.8)/.9)**2)*near*(1-bk)     # finger prints
    ven = p*np.array([1, .45, 1])+(np.stack([NZ.fbm(p+5, .5, 2), NZ.fbm(p+9, .5, 2), 0*p[:, 0]], -1)-.5)*2.2; vn = np.exp(-((NZ(ven.astype(F32), .55)-.5)/.022)**2)*sm(-3, 1, p[:, 1])*sm(11, 7.5, p[:, 1])*back[I]; hh += .035*vn
    for pts in ([(3.3, 8.6), (1.2, 7.7), (-1.0, 7.9), (-3.0, 8.6)], [(3.4, 8.0), (1.0, 6.4), (-1.6, 5.2), (-3.2, 4.2)], [(3.2, 7.8), (.9, 6.0), (.4, 3.5), (.8, 1.4)], [(-.4, 7.9), (-.6, 5.0), (-.2, 2.2)]):
        Q = spline(np.array(pts), 20); d, t = polyline_dist(np.pad(p[:, :2], ((0, 0), (0, 1))), np.pad(Q, ((0, 0), (0, 1)))); hh -= .05*np.exp(-(d/.07)**2)*(1-back[I])
    for k, y in enumerate((-.9, -.5, .1)): hh -= .035*np.exp(-((p[:, 1]-y-.08*np.sin(p[:, 0]*2))/.05)**2)*(1-back[I]*.5)
    cI = c[I]; cI = lerp(cI, col(150, 118, 116), (knu*.55).astype(F32)); cI = lerp(cI, col(112, 118, 134), np.clip(vn*.45, 0, .5).astype(F32)); cI = lerp(cI, col(120, 98, 100), (tip*.45).astype(F32)); dirt = np.clip(tip*1.1+.15, 0, 1)*sm(.42, .72, NZ.fbm(p+90, 1.4, 4)); cI = lerp(cI, col(62, 52, 44), (dirt*.62).astype(F32)); c[I] = cI; ss[I] += (.35*tip).astype(F32); ro[I] += (dirt*.2).astype(F32)
    h[I] += hh.astype(F32); pr = pores(res, 11, 2.0, 5)[mask]; h -= .0045*pr; cp = NZ(P*np.array([1.6, .8, 1], F32), 7)+NZ(P*np.array([.8, 1.6, 1], F32)+40, 8); h += .010*(np.abs(cp-1)-.2); h += .012*(NZ.fbm(P+60, 1.4, 2)-.5)
    full = lambda a: fillimg(mask, a, res); gr = np.clip(-(h-0)*9, 0, .6); c = lerp(c, col(96, 78, 72), gr.astype(F32)*.6)
    H_, SC = dilate(mask, full(h), full(sc)); nm = normal_from_height(H_, np.maximum(SC, 1e-3)); C, ORM, S_ = dilate(mask, full(c.astype(F32)), full(np.stack([oc, np.clip(ro, .2, .95), 0*ro], -1).astype(F32)), full(ss))
    # nails: ten tiles along the top edge
    yy, xx = np.mgrid[0:res, 0:res].astype(F32)/res; vv = 1-yy; uu = xx; R = vv > .82
    nl = (uu-.02)/.07; k = np.floor(nl); lu = (nl-k)*.07/.045; lv = (vv-.83)/.15; m = R & (uu < .77); q = np.stack([uu*40, vv*8, uu*0], -1)[m]; rid = NZ(q*np.array([1, .12, 1], F32), 9.0); base = lerp(np.broadcast_to(col(166, 146, 128), q.shape).copy(), col(122, 100, 92), sm(.3, 0, lv[m])*.6); base = lerp(base, col(178, 166, 140), sm(.78, .86, lv[m])*.75); base = lerp(base, col(60, 50, 42), np.clip(sm(.80, 1.0, lv[m])*sm(.3, .7, NZ.fbm(q, 3, 3))*.95+sm(.12, .0, np.minimum(lu[m], 1-lu[m]))*.75, 0, 1)); base = lerp(base, col(105, 86, 80), sm(.55, .75, rid)*.25)
    C[m] = base; hn = np.zeros((res, res), F32); hn[m] = rid*.02; nn = normal_from_height(hn, np.full((res, res), .012, F32)); nm[m] = nn[m]; ORM[m] = np.stack([np.ones(m.sum()), .34+.2*rid, np.zeros(m.sum())], -1); S_[m] = .4
    r2 = 2048 if False else res; save('mourner_skin_albedo.png', C); save('mourner_skin_normal.png', nm*.5+.5); save('mourner_skin_orm.png', ORM); save('mourner_skin_sss.png', S_)

# =====================================================================================================  CLOTH
def up(G, h, w, wrap):
    """bicubic resample of a (rows, cols, k) grid to texels"""
    nr, nc = G.shape[:2]; r = (np.arange(h)+.5)/h*(nr-1); c = (np.arange(w)+.5)/w*(nc if wrap else nc-1); R, C = np.meshgrid(r, c, indexing='ij'); g = np.pad(G, ((3, 3), (3, 3), (0, 0)), 'edge')
    if wrap: g = np.concatenate([G[:, -3:], G, G[:, :3]], 1); g = np.pad(g, ((3, 3), (0, 0), (0, 0)), 'edge')
    return np.stack([ndi.map_coordinates(g[..., k], [R+3, C+3], order=3, mode='nearest') for k in range(G.shape[2])], -1).astype(F32)
def upl(G, h, w, wrap):
    nr, nc = G.shape[:2]; r = (np.arange(h)+.5)/h*(nr-1); c = (np.arange(w)+.5)/w*(nc if wrap else nc-1); R, C = np.meshgrid(r, c, indexing='ij'); g = np.concatenate([G, G[:, :1]], 1) if wrap else G; return np.stack([ndi.map_coordinates(g[..., k], [R, C], order=1, mode='nearest') for k in range(G.shape[2])], -1).astype(F32)
def gnormal(P, wrap):
    dc = np.roll(P, -1, 1)-np.roll(P, 1, 1) if wrap else np.gradient(P, axis=1)*2; dr = np.gradient(P, axis=0)*2; n = np.cross(dc, dr); return n/(np.linalg.norm(n, axis=-1, keepdims=True)+1e-9), dc, dr
def cloth_maps(G, h, w, wrap, extra_h=None, center=None):
    """tangent-space normal of the simulated high mesh relative to the game mesh (every 2nd row/col), plus cavity, position, cm/texel"""
    hi = up(G, h, w, wrap); lo_g = G[::2, ::2]; nlo, _, _ = gnormal(lo_g, wrap); nl = upl(nlo, h, w, wrap); nl /= np.linalg.norm(nl, axis=-1, keepdims=True)+1e-9; nh, dc, dr = gnormal(hi, wrap); du = np.linalg.norm(dc, axis=-1)/2; dv = np.linalg.norm(dr, axis=-1)/2; Tn = dc-nl*(dc*nl).sum(-1, keepdims=True); Tn /= np.linalg.norm(Tn, axis=-1, keepdims=True)+1e-9
    up_ = -dr; Bn = up_-nl*(up_*nl).sum(-1, keepdims=True); Bn -= Tn*(Bn*Tn).sum(-1, keepdims=True); Bn /= np.linalg.norm(Bn, axis=-1, keepdims=True)+1e-9
    if center is not None:
        o = np.sign(((nl*(hi-center)).sum(-1)).mean()); nl = nl*o; nh = nh*o
    n = np.stack([(nh*Tn).sum(-1), (nh*Bn).sum(-1), np.clip((nh*nl).sum(-1), .15, 1)], -1)
    if extra_h is not None: gy, gx = np.gradient(extra_h); n[..., 0] -= gx/np.maximum(du, 1e-3); n[..., 1] += gy/np.maximum(dv, 1e-3)
    n /= np.linalg.norm(n, axis=-1, keepdims=True); cav = 0
    for s in (6, 16, 34):
        sm_ = np.stack([ndi.gaussian_filter(hi[..., k], (s*.7, s), mode=('nearest', 'wrap' if wrap else 'nearest')) for k in range(3)], -1); cav = cav+np.clip(((sm_-hi)*nh).sum(-1)/(.05*s), -1, 1)/3
    return n, cav.astype(F32), hi, du, dv
def cloth_paint(P, cav, base, worn, dirtc, hem_d, seed, dirt_h=38., stain=1.0):
    """aged black crape: faded crests, tide marks, soil climbing from the hem"""
    P = P.astype(F32); a = NZ.fbm(P+seed, .10, 4); b = NZ.fbm(P+seed+9, .35, 4); g = NZ.fbm(P+seed+20, 2.2, 3); c = np.broadcast_to(base, P.shape).copy().astype(F32); c = lerp(c, worn, np.clip(sm(.05, -.35, cav)*.55+sm(.45, .75, a)*.40, 0, 1)*(.6+.6*b)); c *= (1+(g-.5)*.35)[..., None]; c = lerp(c, base*.55, sm(.05, .5, cav)*.6)
    t1 = NZ.fbm(P*np.array([1, 1, .55], F32)+seed+40, .085, 4); edge = np.exp(-((t1-.55)/.006)**2)+.7*np.exp(-((t1-.60)/.006)**2); wet = sm(.55, .66, t1); c = lerp(c, base*.62, wet*.55*stain); c = lerp(c, worn*1.55, np.clip(edge, 0, 1)*.42*stain*(.4+b)); streak = sm(.60, .80, NZ(P*np.array([.55, .55, .035], F32)+seed+3, 1.0)); c = lerp(c, worn*1.25, streak*.22*stain)
    dl = np.clip(1-hem_d/dirt_h+(b-.5)*.9+(a-.5)*.7, 0, 1); d = dl**1.6; c = lerp(c, dirtc, d*.72); c = lerp(c, dirtc*1.35, sm(.5, .72, NZ.fbm(P+seed+70, 1.3, 3))*d*.45); ro = .80+.10*(g-.5)-.16*wet*stain+.08*d; return c, np.clip(ro, .3, .97), wet, d
def hem_alpha(hd, u, circ, seed, deep=9., slit=22.):
    """1 inside; torn, frayed edge. hd = cm above the nominal hem, u = cm along it"""
    q = np.stack([u, 0*u, 0*u], -1).astype(F32); w = 2*np.pi*u/circ; q = np.stack([np.cos(w), np.sin(w), 0*w], -1).astype(F32)*circ/2/np.pi+seed; prof = .4+deep*np.clip(NZ.fbm(q, .07, 3)-.38, 0, 1)*1.8+2.2*NZ.fbm(q, .5, 3); s = np.exp(-((NZ(q, .16)-.5)/.012)**2)*slit*sm(.5, .75, NZ(q+40, .09)); prof = np.maximum(prof, s); thr = NZ(np.stack([u*1.0, hd*.10, 0*u], -1).astype(F32), 4.5); fray = 1.6+1.5*NZ(q, .3); a = np.where(hd > prof, 1., 0.); band = (hd <= prof) & (hd > prof-fray); a = np.where(band, (thr > .56).astype(float), a); return a.astype(F32), np.clip(1-(hd-prof)/2.5, 0, 1)*(hd > prof)
def rect_px(box, res): return (int(round(box[0]*res)), int(round((1-box[3])*res)), int(round(box[2]*res)), int(round((1-box[1])*res)))
def load(n): return pickle.load(open(os.path.join(BD, n), 'rb'))
def dress():
    res = 2048; BX = load('rig.pkl')['boxes']; SK, TP = load('cloth_skirts.pkl'), load('cloth_top.pkl'); C = np.zeros((res, res, 4), F32); C[..., :3] = col(20, 19, 21); C[..., 3] = 1; NM = np.zeros((res, res, 3), F32)+[0, 0, 1]; ORM = np.zeros((res, res, 3), F32)+[1, .8, 0]; BASE = col(23, 22, 25); WORN = col(52, 47, 43); DIRT = col(74, 63, 50)
    def put(box, G, wrap, center, hemd=None, extra=None, seed=0, alpha=None, dirt_h=38):
        x0, y0, x1, y1 = rect_px(box, res); h, w = y1-y0, x1-x0; vv, uu = np.mgrid[0:h, 0:w].astype(F32)+.5; vv /= h; uu /= w; P0 = up(G, h, w, wrap); fine = .035*(NZ.fbm(P0.astype(F32)+seed, .9, 3)-.5)+.02*(NZ.fbm(P0.astype(F32)*np.array([1, 1, .3], F32)+seed, 2.0, 2)-.5); ex = fine if extra is None else fine+extra(uu, vv, P0); n, cav, P, du, dv = cloth_maps(G, h, w, wrap, ex, center); hd = np.full((h, w), 999., F32) if hemd is None else hemd(P, vv, G); c, ro, wet, d = cloth_paint(P, cav, BASE, WORN, DIRT, hd, seed, dirt_h)
        a = np.ones((h, w), F32)
        if alpha: a, ed = alpha(P, uu, vv, G); c = lerp(c, col(96, 86, 74), ed.astype(F32)*.45)
        C[y0:y1, x0:x1, :3] = c; C[y0:y1, x0:x1, 3] = a; NM[y0:y1, x0:x1] = n; ORM[y0:y1, x0:x1] = np.stack([np.clip(1-np.clip(cav, 0, 1)*1.1, .25, 1), ro, 0*ro], -1); return cav
    over = SK['over']; hl = np.linalg.norm(np.diff(over, axis=0), axis=2).sum(0).mean(); cw = np.linalg.norm(np.diff(over[-1], axis=0), axis=1).sum()
    def al(P, uu, vv, G):
        a, e = hem_alpha((1-vv)*hl, uu*cw, cw, 3, 7., 20.); u, hd = uu*cw, (1-vv)*hl; hol = NZ.fbm(np.stack([u, hd, 0*u], -1).astype(F32), .55, 2); lim = .205-.16*np.clip(hd/38, 0, 1); a = np.where(hol < lim, 0, a); return a, np.maximum(e, np.clip(1-(hol-lim)/.02, 0, 1)*(hol >= lim))
    put(BX['over'], over, True, V(0, -1.6, 70), lambda P, vv, G: (1-vv)*hl+4, None, 100, al, 42)
    def tucks(uu, vv, P):
        x = P[..., 0]; f = P[..., 1]; m = sm(5.6, 5.2, np.abs(x))*(f > -1)*sm(131, 134, P[..., 2])*sm(184, 180, P[..., 2]); t = np.abs(x)-1.4; h = .10*(np.abs((t/.62) % 1-.5)*2)**.6*m*(np.abs(x) > 1.3); pl = -.10*np.exp(-((np.abs(x)-1.25)/.09)**2)*(f > -1); sx = 7.6+1.2*np.sin((P[..., 2]-131)/20); seam = -.09*np.exp(-((np.abs(x)-sx)/.10)**2)+.04*np.exp(-((np.abs(x)-sx-.35)/.12)**2); yoke = -.10*np.exp(-((P[..., 2]-176-.05*np.abs(x))/.12)**2)*(np.abs(x) > 5.4); return (h+pl+seam*sm(174, 168, P[..., 2])+yoke).astype(F32)
    put(BX['bodice'], TP['bodice'], True, V(0, -3, 155), None, tucks, 210); G = TP['sleeve']; put(BX['sleeve'], G, True, G.mean(1).mean(0), None, lambda u, v, P: (-.09*np.exp(-((u-.75)/.006)**2)-.08*np.exp(-((v-.965)/.004)**2)).astype(F32), 330)
    for k in ('collar', 'belt', 'cuff'):
        x0, y0, x1, y1 = rect_px(BX[k], res); h, w = y1-y0, x1-x0; vv, uu = np.mgrid[0:h, 0:w].astype(F32)+.5; vv /= h; uu /= w; P = np.stack([np.cos(uu*6.283)*8, np.sin(uu*6.283)*8, vv*12], -1).astype(F32); hh = .03*np.sin(vv*(60 if k == 'belt' else 40))*(1 if k == 'belt' else .3)+.05*(NZ.fbm(P, .8, 3)-.5)-.05*np.exp(-((vv-.12)/.02)**2)-.05*np.exp(-((vv-.88)/.02)**2); c, ro, _, _ = cloth_paint(P, 0*vv, BASE*(1.25 if k == 'belt' else 1), WORN, DIRT, 0*vv+999, 400); C[y0:y1, x0:x1, :3] = c; NM[y0:y1, x0:x1] = normal_from_height(hh.astype(F32), np.full(hh.shape, .1, F32)); ORM[y0:y1, x0:x1] = np.stack([1-.4*(np.exp(-((vv-.12)/.03)**2)+np.exp(-((vv-.88)/.03)**2)), ro-(.25 if k == 'belt' else 0), 0*ro], -1)
    save('mourner_dress_albedo.png', C); save('mourner_dress_normal.png', NM*.5+.5); save('mourner_dress_orm.png', ORM)
    # tiling crape weave for the detail slot (UV2, 1 tile = 4 cm)
    r = 512; yy, xx = np.mgrid[0:r, 0:r].astype(F32)/r; th = 34; rg = np.random.default_rng(1); jx = ndi.gaussian_filter(rg.normal(0, 1, (r, r)), 9, mode='wrap')*9*.9; jy = ndi.gaussian_filter(rg.normal(0, 1, (r, r)), 9, mode='wrap')*9*.9; wp = np.sin(2*np.pi*(xx*th)+jx); wf = np.sin(2*np.pi*(yy*th)+jy); chk = np.sign(np.sin(np.pi*(xx*th*2)+jx)*np.sin(np.pi*(yy*th*2)+jy)); h = np.maximum(np.abs(wp)*(1+.35*chk), np.abs(wf)*(1-.35*chk)); crape = ndi.gaussian_filter(rg.normal(0, 1, (r, r)), (3, 7), mode='wrap')*7; h = h*.6+crape*.55; hp = np.pad(h, 4, 'wrap'); n = normal_from_height(hp.astype(F32), np.full(hp.shape, 4.2, F32))[4:-4, 4:-4]; save('mourner_fabric_detail_normal.png', n*.5+.5); h = (h-h.min())/(np.ptp(h)); save('mourner_fabric_detail_albedo.png', np.repeat((.55+.45*h)[..., None], 3, -1))
def underskirt():
    res = 2048; G = load('cloth_skirts.pkl')['under']; hl = np.linalg.norm(np.diff(G, axis=0), axis=2).sum(0).mean(); cw = np.linalg.norm(np.diff(G[-1], axis=0), axis=1).sum(); vv, uu = np.mgrid[0:res, 0:res].astype(F32)+.5; vv /= res; uu /= res; P0 = up(G, res, res, True).astype(F32); hd = (1-vv)*hl; ex = .05*(NZ.fbm(P0+5, .7, 3)-.5)+.03*(NZ.fbm(P0*np.array([1, 1, .3], F32), 1.8, 2)-.5)
    for z in (9., 11.2, 24., 26.2): ex = ex+.10*np.exp(-((hd-z)/.25)**2)      # sewn tucks
    n, cav, P, du, dv = cloth_maps(G, res, res, True, ex.astype(F32), V(0, -1.6, 70)); c, ro, wet, d = cloth_paint(P, cav, col(22, 20, 21), col(44, 39, 35), col(66, 56, 44), hd, 600, 55); a, e = hem_alpha(hd, uu*cw, cw, 9, 8., 30.); u = uu*cw; hol = NZ.fbm(np.stack([u, hd, 0*u], -1).astype(F32)+60, .45, 2); lim = .25-.18*np.clip(hd/38, 0, 1); a = np.where(hol < lim, 0, a); c = lerp(c, col(112, 98, 80), np.maximum(e, np.clip(1-(hol-lim)/.02, 0, 1)*(hol >= lim)).astype(F32)*.5)
    save('mourner_underskirt_albedo.png', np.concatenate([c, a[..., None]], -1)); save('mourner_underskirt_normal.png', n*.5+.5); save('mourner_underskirt_orm.png', np.stack([np.clip(1-np.clip(cav, 0, 1)*1.1, .2, 1), ro, 0*ro], -1))

def lace_strip(w, h, seed, unit):
    """a run of handmade lace: scalloped edge at the bottom, sprigs, buds and a hexagonal ground. returns alpha 0..1"""
    S = 3; W, H_ = unit*S, h*S; im = Image.new('L', (W, H_), 0); d = ImageDraw.Draw(im); lw = max(2, int(h*.018*S)); r = np.random.default_rng(seed)
    hx = h*.085*S
    for row in range(-1, int(H_/(hx*1.5))+2):
        n = max(4, round(W/(hx*1.732))); sx = W/n
        for k in range(-1, n+1):
            cx = (k+(row % 2)*.5)*sx; cy = row*hx*1.5; pts = [(cx+sx/2*np.cos(a)*1.155, cy+hx*np.sin(a)) for a in np.radians([-90, -30, 30, 90])]; d.line(pts, fill=150, width=max(1, lw//2))
    m = Image.new('L', (W, H_), 0); md = ImageDraw.Draw(m); base = H_*.80; R = W/2*.98; pts = [(0, 0), (W, 0), (W, base)]+[(W/2+R*1.02*np.cos(a), base+H_*.17*np.sin(a)) for a in np.linspace(0, np.pi, 40)]+[(0, base)]; md.polygon(pts, fill=255); im = Image.composite(im, Image.new('L', im.size, 0), m); d = ImageDraw.Draw(im)
    for dy in (0, -H_*.05): d.line([(W/2+R*1.0*np.cos(a), base+dy+H_*.165*np.sin(a)) for a in np.linspace(0, np.pi, 40)], fill=255, width=int(lw*1.6))
    for a in np.linspace(.12, np.pi-.12, 11): x, y = W/2+R*.94*np.cos(a), base-H_*.028+H_*.165*np.sin(a); q = lw*1.6; d.ellipse([x-q, y-q, x+q, y+q], fill=255)
    def leaf(x, y, a, l, wd):
        p = [(x+l*t*np.cos(a)-wd*np.sin(np.pi*t)*s*np.sin(a), y+l*t*np.sin(a)+wd*np.sin(np.pi*t)*s*np.cos(a)) for s, ts in ((1, np.linspace(0, 1, 9)), (-1, np.linspace(1, 0, 9))) for t in ts]; d.polygon(p, fill=235); d.line([(x, y), (x+l*np.cos(a), y+l*np.sin(a))], fill=90, width=max(1, lw//2))
    cx, cy = W/2, H_*.52; stem = [(cx+W*.05*np.sin(t*4), H_*.12+H_*.68*t) for t in np.linspace(0, 1, 20)]; d.line(stem, fill=255, width=int(lw*1.4))
    for i, t in enumerate((.18, .36, .54, .72)):
        x, y = stem[int(t*19)]
        for s in (1, -1): leaf(x, y, np.pi/2+s*(1.15-.1*i)-np.pi*0, W*(.30-.02*i), H_*.032)
    for k in range(6): a = k*np.pi/3; leaf(cx, H_*.86, a, W*.13, H_*.03)
    for s in (0, W): 
        for k in range(8): a = k*np.pi/4+.2; leaf(s, H_*.42, a, W*.16, H_*.035)
        d.ellipse([s-lw*2, H_*.42-lw*2, s+lw*2, H_*.42+lw*2], fill=255)
    a = np.asarray(im.resize((unit, h), Image.LANCZOS)).astype(F32)/255; return np.tile(a, (1, w//unit+1))[:, :w]
def veil():
    res = 2048; G = load('cloth_veil.pkl')['veil']; hpx = int(round(.8*res)); vv, uu = np.mgrid[0:hpx, 0:res].astype(F32)+.5; vv /= hpx; uu /= res; P0 = up(G, hpx, res, False).astype(F32); n, cav, P, du, dv = cloth_maps(G, hpx, res, False, (.02*(NZ.fbm(P0, 1.2, 3)-.5)).astype(F32), V(0, 0, 150)); hl = np.linalg.norm(np.diff(G, axis=0), axis=2).sum(0).mean(); hd = (1-vv)*hl; q = np.stack([uu*160, vv*hl, 0*uu], -1).astype(F32)
    net = np.maximum(np.abs(np.sin(np.pi*(uu*res/5.0+vv*hpx/8.7))), np.abs(np.sin(np.pi*(uu*res/5.0-vv*hpx/8.7)))); a = .40+.20*(net-.6)+.20*(NZ.fbm(q, .12, 4)-.5)+.12*np.clip(cav, -1, 1); a = np.clip(a, .16, .8)
    # lace border: hem and the two front edges
    lh = 170; L_ = lace_strip(res, lh, 1, 128); y0 = hpx-lh; prof = np.zeros((hpx, res), F32); prof[y0:] = L_; edge = 116; Lv = lace_strip(hpx-lh//2, edge, 2, 88).T; m = np.zeros_like(prof); ln = Lv.shape[0]; prof[:ln, :edge] = np.maximum(prof[:ln, :edge]*(np.arange(edge)[None] > 60), Lv[:, ::-1]); prof[:ln, -edge:] = np.maximum(prof[:ln, -edge:], Lv); 
    border = np.zeros_like(prof); border[y0:] = 1; border[:ln, :edge] = 1; border[:ln, -edge:] = 1; a = np.where(border > 0, prof*.93, a); tq = NZ.fbm(q+20, .16, 4); lim = .235+.05*sm(.55, 1, vv); hole = sm(lim+.012, lim-.004, tq); a = a*(1-hole); a = np.minimum(1, a+np.exp(-((tq-lim-.012)/.006)**2)*.35*(border < 1)); torn = hem_alpha(hd, uu*300, 300., 21, 9., 26.)[0]; a *= torn
    c = np.broadcast_to(col(16, 15, 18), P.shape).copy(); c = lerp(c, col(50, 46, 43), sm(.45, .75, NZ.fbm(P, .12, 4))*.5); c = lerp(c, col(66, 58, 48), np.clip(1-hd/28, 0, 1)*NZ.fbm(P+9, .5, 3)); c = lerp(c, col(9, 9, 11), sm(0, .5, cav)*.5); tm = np.exp(-((NZ.fbm(P+70, .08, 3)-.54)/.006)**2); c = lerp(c, col(80, 74, 66), tm*.4)
    C = np.zeros((res, res, 4), F32); C[..., :3] = col(16, 15, 18); N = np.zeros((res, res, 3), F32)+[0, 0, 1]; hh = ndi.gaussian_filter(prof, 1.2)*border; gy, gx = np.gradient(hh); n[..., 0] -= gx*1.6; n[..., 1] += gy*1.6; n /= np.linalg.norm(n, axis=-1, keepdims=True); C[:hpx, :, :3] = c; C[:hpx, :, 3] = a; N[:hpx] = n
    for (v0, v1), sd in (((.10, .185), 5), ((0, .095), 6)):           # collar and cuff lace, tiling in u
        y0, y1 = int(round((1-v1)*res)), int(round((1-v0)*res)); L_ = lace_strip(res, y1-y0, sd, 128); L_ = L_ if sd == 6 else L_[::-1]; C[y0:y1, :, 3] = L_*.95; C[y0:y1, :, :3] = col(30, 27, 28)+(L_[..., None]*.05); C[y0:y1, :, :3] = lerp(C[y0:y1, :, :3], col(60, 53, 45), NZ.fbm(np.stack([uu[y0-0-(res-hpx):y1-(res-hpx)]*200, vv[:y1-y0]*30, 0*uu[:y1-y0]], -1).astype(F32), .2, 3)*.6 if False else np.full(L_.shape, .15, F32)); gy, gx = np.gradient(ndi.gaussian_filter(L_, 1.2)); k = np.stack([-gx*2, gy*2, np.ones_like(gx)], -1); N[y0:y1] = k/np.linalg.norm(k, axis=-1, keepdims=True)
    save('mourner_veil_albedo_alpha.png', C); save('mourner_veil_normal.png', N*.5+.5)

def hair():
    res = 2048; S = 2; W = res*S; rng = np.random.default_rng(8); cim = Image.new('RGB', (W, W), (24, 19, 17)); al = Image.new('L', (W, W), 0); hg = Image.new('L', (W, W), 0); dc, da, dh = ImageDraw.Draw(cim), ImageDraw.Draw(al), ImageDraw.Draw(hg)
    def strand(P, w0, w1, sh):
        P = np.asarray(P); n = len(P); g = int(np.clip(sh, 0, 1)*255); base = np.array([20, 16, 14])*(1-sh)+np.array([72, 58, 48])*sh
        for i in range(n-1): w = int(round((w0+(w1-w0)*i/(n-1))*S)); a, b = tuple(P[i]), tuple(P[i+1]); w = max(w, 1); dc.line([a, b], fill=tuple(int(k) for k in base), width=w+2); da.line([a, b], fill=255, width=w); dh.line([a, b], fill=int(40+215*sh), width=w)
    def region(u0, u1, v0, v1, n, spread, clump, tipfade, w=(2.4, 1.2), nclump=5, margin=.06):
        X0, X1 = u0*W, u1*W; Y = lambda v: (1-v)*W; cs = rng.uniform(.18, .82, nclump)
        order = rng.permutation(n)
        for k in order:
            r = (k+.5)/n; c = cs[rng.integers(nclump)]; ln = rng.uniform(tipfade, 1.0); t = np.linspace(0, 1, 26); ph, fr, am = rng.uniform(0, 6.28), rng.uniform(1.2, 3.5), rng.uniform(.004, .03)*spread; x = r*(1-clump*t**1.3)+c*clump*t**1.3; x = x+am*np.sin(ph+fr*t*3)*t; x = np.clip(margin+(1-2*margin)*x, .01, .99); strand(np.stack([X0+(X1-X0)*x, Y(v0+(v1-v0)*t*ln)], -1), w[0]*rng.uniform(.6, 1.3), w[1]*rng.uniform(.4, 1.1), rng.beta(1.6, 3.2))
    ImageDraw.Draw(al).rectangle([0, 0, .242*W, W], fill=255); region(-.004, .246, 0, 1, 620, .6, .10, .98, (3.2, 3.0), 14, 0)
    for i, (n, cl, tf) in enumerate(((120, .62, .55), (95, .72, .45), (80, .55, .40), (44, .80, .35))): region(.25+i*.125, .375+i*.125, .12, 1.0, n, 1.6, cl, tf, (2.6, 1.0), 4-i//2)
    region(.76, .995, .14, 1.0, 16, 3.0, .75, .5, (2.4, 1.0), 3)
    for i in range(46):         # lashes
        x = (.762+.232*(i+rng.uniform(-.3, .3))/45)*W; y0 = (1-.012)*W; L_ = rng.uniform(.05, .10)*W; lean = (i/45-.42)*.05*W+rng.normal(0, .004*W); t = np.linspace(0, 1, 10); strand(np.stack([x+lean*t**1.6, y0-L_*t], -1), 3.4, .8, .05)
    dn = lambda im: np.asarray(im.resize((res, res), Image.LANCZOS)).astype(F32)/255; C, A, H_ = dn(cim), dn(al), dn(hg); cb = np.stack([ndi.gaussian_filter(C[..., k], 6) for k in range(3)], -1); C = np.where(A[..., None] > .05, C, cb); dl = pickle; yy, xx = np.mgrid[0:res, 0:res]/res; q = np.stack([xx*30, (1-yy)*8, 0*xx], -1).astype(F32); C *= (.75+.5*NZ.fbm(q, 1, 3))[..., None]; C = C*(.72+.5*(1-yy)[..., None]*0+.0+.28*np.clip((1-yy)*1.2, 0, 1)[..., None]); dust = sm(.62, .8, NZ.fbm(q+9, .8, 4)); C = lerp(C, col(88, 80, 70), dust*.18)
    n = normal_from_height(ndi.gaussian_filter(H_, .8)*2.4, np.ones((res, res), F32)); save('mourner_hair_albedo_alpha.png', np.concatenate([C, np.clip(A*1.15, 0, 1)[..., None]], -1)); save('mourner_hair_normal.png', n*.5+.5); save('mourner_hair_orm.png', np.stack([.55+.45*H_, .42+.18*(1-H_), 0*H_], -1))

def small():
    # ---- eye
    res = 2048; yy, xx = np.mgrid[0:res, 0:res].astype(F32); u = (xx+.5)/res-.5; v = .5-(yy+.5)/res; r = np.hypot(u, v); a = np.degrees(r/.98*np.pi); th = np.arctan2(v, u); q = np.stack([np.cos(th)*a*.10, np.sin(th)*a*.10, 0*a], -1).astype(F32); IRD = 29.5
    c = np.broadcast_to(col(186, 178, 163), q.shape).copy(); c = lerp(c, col(168, 152, 128), sm(.45, .75, NZ.fbm(q, .8, 3))*.5); c = lerp(c, col(150, 120, 108), sm(52, 85, a)*.65); c = lerp(c, col(142, 138, 134), np.exp(-((a-33)/4)**2)*.55)
    rg = np.random.default_rng(4); im = Image.new('L', (res, res), 0); d = ImageDraw.Draw(im)
    for i in range(34):
        t = rg.uniform(0, 6.28); A = rg.uniform(80, 95); P = []; t2 = t; stop = rg.uniform(38, 58)
        if abs(np.sin(t)) > .75 and rg.random() < .7: continue
        while A > stop: P.append((res*(.5+A/180*.98*np.cos(t2)), res*(.5-A/180*.98*np.sin(t2)))); A -= 1.3; t2 += rg.normal(0, .028)
        for k in range(len(P)-1): d.line([P[k], P[k+1]], fill=int(150*(1-k/len(P))**.7), width=3 if k < len(P)*.4 else 2)
        if len(P) > 12:
            k = int(len(P)*.45); x, y = P[k]; an = t+rg.choice([-1, 1])*.7
            for m in range(9): x2, y2 = x-6*np.cos(an)+rg.normal(0, 2), y+6*np.sin(an)+rg.normal(0, 2); d.line([(x, y), (x2, y2)], fill=int(90*(1-m/9)), width=2); x, y = x2, y2
    ves = ndi.gaussian_filter(np.asarray(im).astype(F32)/255, .9); c = lerp(c, col(138, 62, 54), np.clip(ves*.75, 0, .6)); ir = a/IRD
    fib = NZ(np.stack([np.cos(th)*9, np.sin(th)*9, ir*.7], -1).astype(F32), 2.6)*.6+NZ(np.stack([np.cos(th)*9, np.sin(th)*9, ir*1.6], -1).astype(F32)+30, 5.2)*.4; ic = lerp(np.broadcast_to(col(104, 112, 114), c.shape).copy(), col(164, 168, 162), sm(.35, .7, fib)*.75); ic = lerp(ic, col(126, 118, 98), np.exp(-((ir-.46)/.14)**2)*.45); ic = lerp(ic, col(52, 56, 60), sm(.74, 1.0, ir)*.85); wob = 1+.05*np.sin(3*th+1)+.03*np.sin(5*th); pu = sm(.40, .33, ir/wob); ic = ic*(.58+.0*ir[..., None]); ic = lerp(ic, col(6, 6, 7), pu*.99); cl = sm(.40, .70, NZ.fbm(q*1.3+80, 1.1, 3)); ic = lerp(ic, col(150, 153, 150), np.clip(.05+.26*cl, 0, 1)*sm(1.1, .8, ir)); c = lerp(c, ic, sm(1.03, .97, ir)); save('mourner_eye_albedo.png', c)
    # ---- teeth: v 0 = gum .. .5 = edge (upper row), .5 .. 1 lower row
    r = 1024; yy, xx = np.mgrid[0:r, 0:r].astype(F32)/r; vv = 1-yy; vv = np.minimum((vv % .5)*2, 1); q = np.stack([xx*42, vv*3, np.floor((1-yy)*2)*9], -1).astype(F32); tone = NZ(np.stack([np.floor(xx*14), np.floor((1-yy)*2)*3, 0*xx], -1).astype(F32), .77); c = lerp(np.broadcast_to(col(178, 160, 122), q.shape).copy(), col(150, 124, 84), tone*.8); c = lerp(c, col(92, 66, 40), sm(.42, .05, vv)*.85); c = lerp(c, col(196, 184, 156), sm(.75, 1, vv)*.45); c = lerp(c, col(70, 50, 34), sm(.62, .82, NZ.fbm(q, 1.4, 4))*.5); crk = np.exp(-((NZ(q*np.array([1, .25, 1], F32), 2.2)-.5)/.012)**2); c = lerp(c, col(72, 52, 36), crk*.45); save('mourner_teeth_albedo.png', c)
    # ---- mouth lining, gums, tongue: bloodless, wet, dark
    r = 1024; yy, xx = np.mgrid[0:r, 0:r].astype(F32)/r; q = np.stack([xx*20, (1-yy)*20, 0*xx], -1).astype(F32); c = lerp(np.broadcast_to(col(66, 42, 42), q.shape).copy(), col(38, 24, 27), sm(.35, .7, NZ.fbm(q, .5, 3))); tg = sm(.49, .52, xx); c = lerp(c, col(108, 84, 80), tg*.7*sm(.05, .8, 1-yy)); c = lerp(c, col(140, 124, 108), tg*sm(.45, .75, NZ.fbm(q+9, .6, 4))*.45); h = .5*NZ.fbm(q, 2.0, 3)+tg*pores(r, 9, 2.4, 2)*.5; save('mourner_mouth_albedo.png', c); save('mourner_mouth_normal.png', normal_from_height(h*2.5, np.ones((r, r), F32))*.5+.5)
    # ---- boots
    r = 1024; p = load('paint.pkl')['boots']; mask, A = raster(p, r, ['v', 'n']); P = A['v']; z = P[:, 2]; full = lambda a: fillimg(mask, a, r); n1 = NZ.fbm(P, .4, 4); n2 = NZ.fbm(P+9, 1.6, 4); c = lerp(np.broadcast_to(col(26, 23, 22), P.shape).copy(), col(66, 55, 46), sm(.5, .75, n1)*.6); scf = sm(.56, .72, n2)*np.clip(sm(9, 2, z)+sm(14, 18, P[:, 1]), 0, 1); c = lerp(c, col(104, 88, 70), scf*.65); c = lerp(c, col(92, 78, 60), sm(6, .5, z)*(.4+.6*n1)); sole = sm(2.0, 1.6, z); c = lerp(c, col(48, 38, 30), sole*.7); cr = np.abs(NZ(P*np.array([1, 1, 2.4], F32), 1.6)-.5); h = -.05*np.exp(-(cr/.03)**2)+.02*NZ.fbm(P, 5, 3); seam = np.exp(-((P[:, 1]-(1.8+.06*z))/.07)**2)*(P[:, 0] > 10.4)*(z > 5); h -= .06*seam; c = lerp(c, col(12, 11, 11), seam*.7); ro = .52+.3*scf+.22*sm(6, .5, z)+.15*(n1-.5); C, ORM, H_, SC = dilate(mask, full(c.astype(F32)), full(np.stack([1-.5*seam, np.clip(ro, .3, .95), 0*ro], -1).astype(F32)), full(h.astype(F32)), full(A['scale'])); save('mourner_boots_albedo.png', C); save('mourner_boots_orm.png', ORM); save('mourner_boots_normal.png', normal_from_height(H_, np.maximum(SC, 1e-3))*.5+.5)
    # ---- jet (left half) and tarnished metal (right half)
    r = 512; yy, xx = np.mgrid[0:r, 0:r].astype(F32)/r; q = np.stack([xx*30, yy*30, 0*xx], -1).astype(F32); n = NZ.fbm(q, .5, 4); m = xx > .5; c = np.where(m[..., None], lerp(np.broadcast_to(col(98, 88, 70), q.shape).copy(), col(40, 38, 34), sm(.38, .62, n)), lerp(np.broadcast_to(col(10, 10, 12), q.shape).copy(), col(40, 38, 38), sm(.6, .8, n)*.5)); g = sm(.62, .74, NZ.fbm(q+40, .7, 4)); c = np.where(m[..., None], lerp(c, col(72, 88, 78), g*.6), c); save('mourner_metal_albedo.png', c); save('mourner_metal_orm.png', np.stack([1+0*n, np.where(m, .42+.35*sm(.38, .62, n), .16+.4*sm(.55, .8, n)), np.where(m, .95-.65*g, 0)], -1))
if __name__ == '__main__':
    for k in (sys.argv[1:] or ['all']): 
        for f in (['face', 'skin', 'dress', 'underskirt', 'veil', 'hair', 'small'] if k == 'all' else [k]): globals()[f]()
