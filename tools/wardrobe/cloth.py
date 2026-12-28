"""Fabrics. Every one takes coordinates in metres and gives colour, roughness, metal and relief."""
import numpy as np, cv2
_r = np.random.default_rng(11); _N = {}
def _tex(o):
    if o not in _N: a = _r.normal(0, 1, (512, 512)).astype(np.float32); a = cv2.GaussianBlur(np.tile(a, (3, 3)), (0, 0), 1.4)[512:1024, 512:1024]; _N[o] = a / a.std()
    return _N[o]
def nz(X, Y, size, o=0):
    """Soft noise whose grains are `size` metres wide."""
    k = 3.2 / size; u, v = np.asarray(X) * k, np.asarray(Y) * k; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; T = _tex(o); g = lambda p, q: T[q & 511, p & 511]; return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b
def hexc(h): h = h.lstrip("#"); c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]); return c      # colours as painted, sRGB
C = lambda c: hexc(c) if isinstance(c, str) else np.asarray(c, float)
def out(c, r, m=0., h=0.):
    n = np.shape(c)[0]; f = lambda x: np.broadcast_to(np.asarray(x, float), (n,)).copy(); return [np.array(c, float), f(r), f(m), f(h)]
def tone(col, k): return C(col)[None] * np.clip(np.asarray(k), .2, 1.8)[:, None]
def cotton(X, Y, col, r=.88): return out(tone(col, 1 + .022 * nz(X, Y, .0045) + .035 * nz(X, Y, .06, 1)), r, 0, .00006 * nz(X, Y, .004))
def linen(X, Y, col, r=.90): a, b = nz(X * .15, Y, .0035, 2), nz(X, Y * .15, .0035, 3); return out(tone(col, 1 + .022 * a + .022 * b + .035 * nz(X, Y, .08, 1)), r, 0, .00007 * (a + b))
def canvas(X, Y, col, r=.90): return out(tone(col, 1 + .03 * nz(X, Y, .004) + .05 * nz(X, Y, .05, 1) + .05 * nz(X, Y, .14, 2)), r, 0, .00009 * nz(X, Y, .003))
def denim(X, Y, col, wear=.25): t = nz(X + Y * .5, Y * .2, .0032, 2); w = np.clip(nz(X, Y, .16, 1) * .35 + .35, 0, 1) * wear; c = tone(col, 1 + .02 * t); return out(c * (1 - w[:, None]) + (c * .45 + .42) * w[:, None], .87, 0, .00004 * t)
def leather(X, Y, col, r=.44, worn=.25): g = nz(X, Y, .0045); b = nz(X, Y, .022, 1); w = np.clip(nz(X, Y, .05, 3) - .6, 0, 1) * worn; return out(tone(col, 1 + .025 * g + .05 * b + w * .5), np.clip(r + .05 * g + .07 * b + w * .3, .25, .95), 0, .00012 * g + .0003 * b)
def suede(X, Y, col): return out(tone(col, 1 + .04 * nz(X, Y, .012) + .06 * nz(X, Y, .06, 1)), .96, 0, .00008 * nz(X, Y, .003))
def satin(X, Y, col, r=.34): return out(tone(col, 1 + .025 * nz(X, Y, .003) + .08 * nz(X * .4, Y, .05, 1)), np.clip(r + .03 * nz(X, Y, .02), .2, 1), 0, .0004 * nz(X * .5, Y * .2, .02, 2))
def knit(X, Y, col, rib=.006, r=.94): a = np.cos(2 * np.pi * X / rib); return out(tone(col, np.where(rib < .006, 1, .95 + .08 * a) + .03 * nz(X, Y, .004)), r, 0, np.where(rib < .006, .0002, .0008) * a)
def wool(X, Y, col, r=.95): return out(tone(col, 1 + .035 * nz(X, Y, .005) + .035 * nz(X, Y, .05, 1)), r, 0, .0001 * nz(X, Y, .0035))
def fur(X, Y, col, tip="#f4ead8"): a = nz(X, Y * .35, .010) * .6 + nz(X, Y * .4, .005, 1) * .5; k = np.clip(.5 + .4 * a, 0, 1)[:, None]; return out(C(col)[None] * (1 - k) + C(tip)[None] * k, .97, 0, .0035 * a)
def metal(X, Y, col, r=.36, worn=.4): s = nz(X * .2, Y, .003, 2); b = nz(X, Y, .05, 1); return out(tone(col, 1 + .05 * s + .10 * b * worn), np.clip(r + .05 * s + .10 * b * worn, .15, .9), 1, .00006 * s + .0002 * b * worn)
def rubber(X, Y, col, r=.62): return out(tone(col, 1 + .04 * nz(X, Y, .004)), r, 0, .0001 * nz(X, Y, .003))
def quilt(X, Y, col, w=.05, h=.05, diamond=True, base=satin, puff=.0055, **k):
    o = base(X, Y, col, **k); a, b = (X / w + Y / h, X / w - Y / h) if diamond else (np.zeros_like(X), Y / h); d = np.minimum(np.abs(((a + .5) % 1) - .5) if diamond else 9, np.abs(((b + .5) % 1) - .5)); p = np.clip(d * 2, 0, 1) ** .55; o[0] = o[0] * (.70 + .32 * p)[:, None]; o[3] = o[3] + puff * p; return o
def scales(X, Y, col, w=.030, h=.026, metal_=1., r=.34, edge="#00000000"[:7], gap=.16):
    """Lamellae: rows of small overlapping plates."""
    row = np.floor(Y / h); u = (X / w + .5 * (row % 2)) % 1 - .5; v = (Y / h) % 1; rim = np.maximum(np.abs(u) * 2, 1 - v * 1.0 - (1 - (np.abs(u) * 2) ** 2) * .25); id_ = np.sin(np.floor(X / w + .5 * (row % 2)) * 12.98 + row * 78.2) * 43758.5; id_ = id_ - np.floor(id_); g = np.clip((rim - (1 - gap)) / gap, 0, 1); o = out(tone(col, (.86 + .26 * id_) * (1 - .72 * g ** 2) * (1 + .06 * nz(X, Y, .012))), np.clip(r + .10 * id_ + .3 * g, .2, .9), metal_, .0026 * (v * .8 + .2) * (1 - g ** 3)); rv = np.hypot(u * w, (v - .72) * h) < .0024; o[0][rv] *= .55; return o
def carbon(X, Y, col="#17181c"): a = (np.floor(X / .006) + np.floor(Y / .006)) % 2; return out(tone(col, .85 + .35 * a), .32 + .10 * a, .1, .0002 * a)
def mix(a, b, k): k = np.clip(k, 0, 1); return [a[0] * (1 - k)[:, None] + b[0] * k[:, None]] + [a[i] * (1 - k) + b[i] * k for i in (1, 2, 3)]
def tint(o, col, k): k = np.clip(k, 0, 1)[:, None]; o[0] = o[0] * (1 - k) + C(col)[None] * k; return o
def seam(o, d, w=.0016, deep=.0010, dark=.45): g = np.exp(-(d / w) ** 2); o[0] = o[0] * (1 - dark * g)[:, None]; o[3] = o[3] - deep * g; return o
def stitch(o, d, along, col="#d8c9a0", at=.006, w=.0009, step=.006): k = np.exp(-((np.abs(d) - at) / w) ** 2) * ((along / step) % 1 < .62); o = tint(o, col, k * .85); o[3] = o[3] + .0003 * k; return o
def line(d, w, soft=.0012): return 1 - np.clip((np.abs(d) - w) / soft, 0, 1)
def above(d, soft=.0012): return np.clip(d / soft + .5, 0, 1)
# ---------- drawings ----------
def scroll(X, Y, s=.05): x, y = X / s, Y / s; u, v = (x % 1) - .5, (y % 1) - .5; r = np.hypot(u, v); a = np.arctan2(v, u) * np.where((np.floor(x) + np.floor(y)) % 2 > .5, 1, -1); return np.clip(np.cos(r * 24 - a * 2) * 2.2 - .7, 0, 1) * (r < .47) + np.clip(np.cos((u + v) * 25) * np.cos((u - v) * 25) * 3 - 1.8, 0, 1) * (r > .5)
def paisley(X, Y, s=.04): x, y = X / s, Y / s; k = np.floor(y); u, v = ((x + .5 * (k % 2)) % 1) - .5, (y % 1) - .5; d = np.hypot(u + .18 * np.sin(v * 4), v * .72); return np.clip(np.cos(d * 38) * 2 - .4, 0, 1) * (d < .36)
def leaves(X, Y, s=.085, seed=0):
    """Broad tropical leaves, scattered. Gives a mask and a vein mask."""
    i, j = np.floor(X / s), np.floor(Y / s); m, ve = np.zeros_like(X), np.zeros_like(X); 
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            I, J = i + a, j + b; h = np.sin(I * 127.1 + J * 311.7 + seed) * 43758.5453; h = h - np.floor(h); h2 = (h * 97.3) % 1; cx, cy = (I + .2 + .6 * h) * s, (J + .2 + .6 * h2) * s; t = h * 6.283; dx, dy = X - cx, Y - cy; p, q = dx * np.cos(t) + dy * np.sin(t), -dx * np.sin(t) + dy * np.cos(t); L = s * (.62 + .3 * h2); z = p / L; w = L * .42 * np.clip(1 - z * z, 0, 1) * (1 + .22 * np.cos(p / L * 26)); k = (np.abs(z) < 1) & (np.abs(q) < w); m = np.where(k, 1 + .0 * m, m); ve = np.where(k, np.maximum(line(q, .0011), line(np.abs(q) - np.abs(((p / L * 5) % 1) - .0) * L * .2, .0008) * .6), ve)
    return m, ve
def camo(X, Y, cols, s=.07): a, b = nz(X, Y, s, 4), nz(X, Y, s * .8, 5); k = np.where(a > .55, 0, np.where(b > .45, 1, np.where(a < -.75, 2, 3))); return np.array([C(c) for c in cols])[k]
def shatter(X, Y, s=.05, seed=0):
    """Distance to the nearest crack of a broken pattern."""
    i, j = np.floor(X / s), np.floor(Y / s); d1, d2 = np.full_like(X, 9.), np.full_like(X, 9.)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): I, J = i + a, j + b; h = np.sin(I * 127.1 + J * 311.7 + seed) * 43758.5453; h = h - np.floor(h); h2 = np.sin(I * 269.5 + J * 183.3 + seed) * 43758.5453; h2 = h2 - np.floor(h2); d = np.hypot(X - (I + h) * s, Y - (J + h2) * s); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    return (d2 - d1) / 2
