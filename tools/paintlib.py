"""Shared painting helpers for fighter textures."""
import sys, numpy as np, cv2
from PIL import Image
SRC, OUT = sys.argv[1:3]; S = 2048; U = S / 820
rng = np.random.default_rng(7)
load = lambda p: np.asarray(Image.open(p).convert("RGB"))[..., ::-1]
def F(p): return load(p).astype(np.float32) / 255
lum = lambda a: a @ np.array([.114, .587, .299], np.float32)
def box(x0, y0, x1, y1, soft=3):
    m = np.zeros((S, S), np.float32); cv2.rectangle(m, (int(x0 * U), int(y0 * U)), (int(x1 * U), int(y1 * U)), 1, -1); return cv2.GaussianBlur(m, (0, 0), soft)
def poly(pts, soft):
    m = np.zeros((S, S), np.float32); cv2.fillPoly(m, [(np.array(pts) * U).astype(np.int32)], 1, cv2.LINE_AA); return cv2.GaussianBlur(m, (0, 0), soft)
def skin(a):
    b, g, r = a[..., 0], a[..., 1], a[..., 2]; m = ((r > g * 1.12) & (g > b * 1.03) & (r > .26)).astype(np.float32); return cv2.GaussianBlur(m, (0, 0), 1.5)
mix = lambda a, b, m: a * (1 - m[..., None]) + b * m[..., None]
rgb = lambda r, g, b: np.array([b, g, r], np.float32)
def cloth(a, col, gain, weave=.05):
    l = lum(a)[..., None]; l = l / max(float(np.median(l[l > .05])), 1e-3); n = rng.normal(0, weave, (S, S, 1)).astype(np.float32); return np.clip(col * (l ** gain) * (1 + n), 0, 1)
def wraps(a, vertical, period=13):
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / U; t = (yy + .30 * xx if vertical else xx + .30 * yy) / period; f = t % 1
    shade = .80 + .20 * np.clip(f * 5, 0, 1) - .28 * np.exp(-((f) / .05) ** 2) + rng.normal(0, .035, (S, S)).astype(np.float32); l = lum(a); l = l / np.median(l[l > .2])
    return np.clip(rgb(.78, .73, .64) * shade[..., None] * (.6 + .4 * l[..., None]), 0, 1), f
def save(name, img, size=None):
    if size: img = cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f"{OUT}/{name}.png", (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8))
def orm(rough, skin_=None): z = np.zeros_like(rough); o = np.zeros_like(rough) if skin_ is None else np.clip(skin_, 0, 1).astype(np.float32); return np.stack([z, rough, o], -1)  # BGR: metal, rough, skin mask (1 = living skin)
def normal(src, dst, extra=None):
    n = F(src); cv2.imwrite(f"{OUT}/{dst}.png", (n * 255).astype(np.uint8))

DET = sys.argv[3]
def grow(p, m, n=6):
    """Carries positions a few texels past the texture islands, so their edges are not blended with emptiness."""
    p, have = p.astype(np.float32) * m[..., None], m.astype(np.uint8); k = np.ones((3, 3), np.float32)
    for _ in range(n): w = cv2.filter2D(have.astype(np.float32), -1, k); q = cv2.filter2D(p, -1, k) / np.maximum(w, 1e-6)[..., None]; new = (have == 0) & (w > 0); p[new] = q[new]; have[new] = 1
    return p
def detail(who):
    z = np.load(f"{DET}/{who}_detail.npz"); h, m, p = z["h"], z["mask"] > 0, z["pos"]; p = grow(p, m); h = cv2.GaussianBlur(h, (0, 0), 1.2); m = cv2.erode(m.astype(np.uint8), np.ones((3, 3))).astype(np.float32)
    du = np.linalg.norm(np.gradient(cv2.GaussianBlur(p, (0, 0), 2), axis=1), axis=2) + 4e-4; dv = np.linalg.norm(np.gradient(cv2.GaussianBlur(p, (0, 0), 2), axis=0), axis=2) + 4e-4; gx = np.clip(np.gradient(h, axis=1) / du, -.9, .9) * m; gy = np.clip(np.gradient(h, axis=0) / dv, -.9, .9) * m
    cav = np.clip(1 + (h - cv2.GaussianBlur(h, (0, 0), 14)) / .0040 * .42, .60, 1.12) * m + (1 - m); up = lambda x: cv2.resize(x.astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC); return dict(nx=-gx, ny=gy, cav=up(cav), pos=up(p), m=up(m))
def shade(base, d, mask, k=1.0): c = 1 + (d["cav"] - 1) * mask * k; return base * np.stack([c ** 1.35, c ** 1.15, c], -1)
def groom(name, dens, length, cx, cy):
    """Hair map: how dense, how long, and which way it is combed in texture space. The game grows strands from it."""
    dens = cv2.GaussianBlur(np.clip(dens, 0, 1).astype(np.float32), (0, 0), 9); dens = np.clip(dens * 1.12 - .06 + cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 6) * 1.1 * dens * (1 - dens) * 4, 0, 1); length = cv2.GaussianBlur(length.astype(np.float32), (0, 0), 7) * np.clip(dens * 1.4, .25, 1)
    m = np.stack([np.clip(cy * .5 + .5, 0, 1), np.clip(cx * .5 + .5, 0, 1), np.clip(length, 0, 1), np.clip(dens, 0, 1)], -1).astype(np.float32); a = cv2.resize(m, (512, 512), interpolation=cv2.INTER_AREA); cv2.imwrite(f"{OUT}/{name}_groom.png", (np.dstack([a[..., 1][..., None], a[..., 2][..., None], a[..., 3][..., None]]) * 255).astype(np.uint8)); cv2.imwrite(f"{OUT}/{name}_comb.png", (np.dstack([np.zeros((512, 512, 1), np.float32), a[..., 0][..., None], a[..., 1][..., None]]) * 255).astype(np.uint8))
def body_normal(src, dst, d, mask, k=1.0, flat=None):
    n = cv2.resize(F(src), (S, S), interpolation=cv2.INTER_AREA) * 2 - 1; d = dict(d, nx=cv2.resize(d["nx"], (S, S), interpolation=cv2.INTER_CUBIC), ny=cv2.resize(d["ny"], (S, S), interpolation=cv2.INTER_CUBIC))
    if flat is not None: fl = cv2.resize(flat, (S, S))[..., None]; n = n * (1 - .85 * fl) + np.array([1, 0, 0], np.float32) * .85 * fl
    mk = cv2.resize(mask.astype(np.float32), (S, S)); n[..., 2] += d["nx"] * mk * k; n[..., 1] += d["ny"] * mk * k; n /= np.linalg.norm(n, axis=2, keepdims=True); cv2.imwrite(f"{OUT}/{dst}.png", ((n * .5 + .5) * 255).astype(np.uint8))
