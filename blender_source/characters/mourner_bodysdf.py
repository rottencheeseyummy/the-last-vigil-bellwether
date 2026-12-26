"""clay of the body (cm, body space)"""
from mourner_sdf import *
from mourner_dims import *
def body_sdf(p, arms=True):
    q = p.copy(); q[..., 0] = np.sqrt(p[..., 0]**2+.05); g = lambda k: J[k]
    d = ell(q, (0, -1.5, 121), (12.3, 8.6, 12)); d = smin(d, ell(q, (5.6, -5.4, 113), (6.0, 5.8, 8)), 4)      # pelvis, seat
    d = smin(d, ecap(q, (0, -1.2, 124), (0, -2.6, 146), 9.6, 9.0, (0, 1, 0), .82), 5)                           # waist
    d = smin(d, ell(q, (0, -3.0, 163), (12.2, 9.2, 19)), 5); d = smin(d, ell(q, (0, -4.6, 180), (12.8, 6.4, 7)), 5)  # rib cage, shoulder girdle
    d = smin(d, ell(q, (5.6, 4.0, 164), (4.6, 3.9, 5.2)), 3)                                                  # bust, small
    d = smin(d, chain(q, [(1.6, 1.2, 186.3), (8, .2, 187.6), (14.5, -3.4, 186.6)], [.9, .85, 1.0], .5), 1.3)     # clavicle
    d = smin(d, cap(q, (6, -9.6, 178), (6.4, -9.2, 166), 2.2, 1.4), 3)                                         # scapula
    d = smin(d, chain(q, [(0, -3.4, 182), (0, -2.0, 196)], [5.0, 4.5], 1), 3); d = smin(d, chain(q, [(3, -4, 193), (9, -5, 188)], [2.3, 2.5], 1), 3)
    d = smin(d, chain(q, [g('hip')+V(1.0, 0, 0), g('hip')*.55+g('knee')*.45+V(0, 1.2, 0), g('knee')], [7.2, 6.1, 4.6], 3), 3.5)
    d = smin(d, chain(q, [g('knee')+V(0, .3, 0), g('knee')*.7+g('ankle')*.3+V(0, -1.4, 0), g('knee')*.35+g('ankle')*.65, g('ankle')], [4.5, 5.0, 3.6, 2.9], 2), 2)
    if arms:
        a, b, c = g('upperarm'), g('forearm'), g('hand'); m = lambda s, t, k: s*(1-k)+t*k
        d = smin(d, chain(q, [a+V(-1, 0, -.6), m(a, b, .3), m(a, b, .7), b, m(b, c, .25), m(b, c, .7), c], [4.0, 3.5, 3.0, 2.7, 3.0, 2.2, 1.9], 1.5), 2.6)
    return d
