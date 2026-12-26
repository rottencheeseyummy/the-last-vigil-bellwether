"""Small signed-distance toolkit used as the 'clay' for the Mourner. Units: centimetres.
Head space: x = character's left, f = forward, z = up, origin between the eyes."""
import numpy as np

def V(*a): return np.array(a, float)
def smin(a, b, k):
    h = np.clip(0.5 + 0.5*(b-a)/k, 0, 1); return b*(1-h)+a*h - k*h*(1-h)
def smax(a, b, k): return -smin(-a, -b, k)
def ell(p, c, r):
    q = p-np.asarray(c, float); r = np.asarray(r, float)
    k0 = np.sqrt(((q/r)**2).sum(-1))+1e-9; k1 = np.sqrt(((q/r**2)**2).sum(-1))+1e-9
    return k0*(k0-1)/k1
def sph(p, c, r): return np.sqrt(((p-np.asarray(c, float))**2).sum(-1))-r
def cap(p, a, b, ra, rb=None):
    if rb is None: rb = ra
    a = np.asarray(a, float); b = np.asarray(b, float); ab = b-a
    t = np.clip(((p-a)@ab)/(ab@ab), 0, 1)
    return np.sqrt((((p-a)-t[..., None]*ab)**2).sum(-1))-(ra+(rb-ra)*t)
def chain(p, pts, rs, k=0.4):
    d = None
    for i in range(len(pts)-1):
        c = cap(p, pts[i], pts[i+1], rs[i], rs[i+1]); d = c if d is None else smin(d, c, k)
    return d
def ecap(p, a, b, ra, rb, flat_axis, flat):
    """capsule squashed along flat_axis by factor flat (<1 = thinner)"""
    n = np.asarray(flat_axis, float); n = n/np.linalg.norm(n); a = np.asarray(a, float); b = np.asarray(b, float)
    s = 1/flat
    def w(q): return q+((q-a)@n)[..., None]*n*(s-1)
    d = cap(w(p), a, w(b), ra, rb); return d*(0.5+0.5*flat)
def rotx(p, c, ang):
    """rotate in the f-z plane around c"""
    q = p-np.asarray(c, float); ca, sa = np.cos(ang), np.sin(ang)
    return np.stack([q[..., 0], ca*q[..., 1]-sa*q[..., 2], sa*q[..., 1]+ca*q[..., 2]], -1)+np.asarray(c, float)
def grad(fn, p, e=0.03):
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], float)
    g = sum(ki*fn(p+ki*e)[..., None] for ki in k)
    return g/(np.linalg.norm(g, axis=-1, keepdims=True)+1e-12)
def project(fn, p, n=3, e=0.03):
    for _ in range(n):
        g = grad(fn, p, e); p = p-np.clip(fn(p), -1, 1)[..., None]*g
    return p
def smooth(e0, e1, x):
    t = np.clip((x-e0)/(e1-e0), 0, 1); return t*t*(3-2*t)
def gauss(d, w): return np.exp(-(d/w)**2)
def polyline_dist(p, pts):
    """distance to polyline and arclength fraction of the nearest point"""
    pts = np.asarray(pts, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = seg.sum(); acc = 0
    best = np.full(p.shape[:-1], 1e9); tt = np.zeros(p.shape[:-1])
    for i in range(len(pts)-1):
        a, b = pts[i], pts[i+1]; ab = b-a; t = np.clip(((p-a)@ab)/(ab@ab+1e-12), 0, 1)
        d = np.sqrt((((p-a)-t[..., None]*ab)**2).sum(-1)); m = d < best
        best = np.where(m, d, best); tt = np.where(m, (acc+t*seg[i])/L, tt); acc += seg[i]
    return best, tt
def spline(pts, n):
    """Catmull-Rom resample"""
    pts = np.asarray(pts, float); P = np.vstack([2*pts[0]-pts[1], pts, 2*pts[-1]-pts[-2]])
    u = np.linspace(0, len(pts)-1-1e-9, n); i = u.astype(int); t = (u-i)[:, None]
    a, b, c, d = P[i], P[i+1], P[i+2], P[i+3]
    return 0.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3)
def vnormals(v, faces):
    n = np.zeros_like(v)
    for f in faces:
        f = np.asarray(f)
        if len(f) == 0: continue
        a = v[f[:, 0]]; m = np.cross(v[f[:, 1]]-a, v[f[:, 2]]-a)
        if f.shape[1] == 4: m = m+np.cross(v[f[:, 2]]-a, v[f[:, 3]]-a)
        for k in range(f.shape[1]): np.add.at(n, f[:, k], m)
    return n/(np.linalg.norm(n, axis=1, keepdims=True)+1e-12)
