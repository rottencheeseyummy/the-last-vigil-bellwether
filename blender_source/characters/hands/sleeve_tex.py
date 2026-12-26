"""hands_sleeve_* : charcoal wool coat cloth (v 0.16-1), shirt linen (v 0.05-0.15) and horn buttons (v 0-0.045).  args: outdir"""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
R = 2048; rg = np.random.default_rng(11); U, Vv = np.meshgrid((np.arange(R) + .5) / R, 1 - (np.arange(R) + .5) / R)
def nz(s, sx=None): return (lambda a: (a - a.mean()) / a.std())(gaussian_filter(rg.standard_normal((R, R)), (s, sx or s), mode='wrap'))
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); mix = lambda c, t, k: c * (1 - k[..., None]) + np.array(t, float) * k[..., None]
x, y = U * 270, (Vv - .16) / .84 * 316                                       # millimetres on the cloth, y = 0 at the cuff
w = 1.1 * nz(26) + .5 * nz(9); tw = np.sin(2 * np.pi * ((x + y) / 1.35 + .10 * w)); yarn = np.sin(2 * np.pi * (x - y) / 1.0 + 1.2 * nz(3)); nap = .55 * nz(1.0) + .45 * nz(2.2, .8); wool = .055 * tw + .03 * yarn + .05 * nap
crumple = .55 * nz(46, 70) + .30 * nz(22, 34); h = wool + .55 * np.maximum(crumple, -1.2) * .8
stitch = lambda d, along, p=3.1: np.exp(-.5 * (d / .42) ** 2) * (np.mod(along, p) < p * .68)
hem = -.35 * np.exp(-.5 * ((y - 9.5) / .55) ** 2); st = stitch(y - 9.5, x) * (y > 0); h += hem + .30 * st                                           # top stitching along the cuff
seam = np.minimum(np.abs(x - 202), 99); sv = np.exp(-.5 * (seam / .7) ** 2) * (y > 0); h -= .5 * sv; h += .28 * ss(203.5, 203, x) * ss(196, 200, x) * (y > 0)       # back seam
C = np.zeros((R, R, 3)) + [34, 33, 36]; C += (nap * 3.0 + tw * 1.6 + 2.2 * nz(40))[..., None] * [1, 1, 1.05]; C = mix(C, [23, 21, 22], .55 * np.clip(st + sv, 0, 1)); dust = np.clip(nz(60) * .5 + nz(14) * .35 - .55, 0, 1); C = mix(C, [84, 79, 73], .30 * dust); edge = np.exp(-np.clip(y, 0, None) / 2.4) * (y > -2); C = mix(C, [66, 62, 60], .45 * edge * (.6 + .4 * np.clip(nz(5), -1, 1)))
fib = np.zeros((R, R))                                                        # pale lint fibres
for _ in range(620):
    a = rg.uniform(0, 6.28); L = rg.uniform(8, 34); k = rg.uniform(-.06, .06); X0, Y0 = rg.uniform(0, R, 2); t = np.arange(0, L, .7); aa = a + k * t; fx = (X0 + np.cumsum(np.cos(aa)) * .7) % R; fy = (Y0 + np.cumsum(np.sin(aa)) * .7) % R; fib[fy.astype(int), fx.astype(int)] = rg.uniform(.3, 1)
fib = gaussian_filter(fib, .55) * 1.5; C = mix(C, [128, 122, 114], np.clip(fib, 0, 1) * .42); ro = .93 - .05 * nap * .3 - .04 * edge; ao = np.clip(1 - .35 * sv - .12 * np.clip(-tw, 0, 1) - .2 * np.clip(-crumple * .5, 0, 1), 0, 1)
# shirt linen
m = (Vv < .155); yy = Vv * 376; lin = .035 * np.sin(2 * np.pi * x / .62) * (1 + .3 * nz(2, 12)) + .035 * np.sin(2 * np.pi * yy / .62) * (1 + .3 * nz(12, 2)); hs = lin + .20 * nz(18, 30); sts = stitch(yy - 53.5, x, 2.4); hs += .16 * sts - .14 * np.exp(-.5 * ((yy - 53.5) / .5) ** 2)
Cs = np.zeros((R, R, 3)) + [196, 188, 170]; Cs += (lin * 90 + nz(3) * 2.0 + nz(50) * 4)[..., None]; Cs = mix(Cs, [150, 134, 108], .5 * ss(50.5, 57.5, yy) * np.clip(.7 + .5 * nz(16), 0, 1)); Cs = mix(Cs, [160, 150, 128], .4 * sts); h = np.where(m, hs, h); C = np.where(m[..., None], Cs, C); ro = np.where(m, .86, ro); ao = np.where(m, .97, ao)
# horn buttons
b = Vv < .045; hb = .02 * nz(8, 40); Cb = np.zeros((R, R, 3)) + [38, 26, 19]; Cb += (nz(5, 44) * 7 + nz(12, 60) * 6)[..., None] * [1, .8, .55]; h = np.where(b, hb, h); C = np.where(b[..., None], Cb, C); ro = np.where(b, .36 + .04 * nz(4), ro); ao = np.where(b, 1, ao)
px = 270 / R; py = 376 / R; gy, gx = np.gradient(h); n = np.stack([-gx / px, gy / py, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); sv_ = lambda A, f: Image.fromarray(np.clip(A + .5, 0, 255).astype(np.uint8)).save(f'{sys.argv[1]}/{f}')
sv_(C, 'hands_sleeve_albedo.png'); sv_((n * .5 + .5) * 255, 'hands_sleeve_normal.png'); sv_(np.stack([ao, ro, 0 * ao], -1) * 255, 'hands_sleeve_orm.png')
