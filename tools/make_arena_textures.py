"""Original PBR textures for the Lahore rooftop. usage: python make_arena_textures.py <out dir>"""
import sys, numpy as np, cv2
OUT = sys.argv[1]; rng = np.random.default_rng(3)
def fbm(S, o=6, base=4, p=.55, seed=0):
    r = np.random.default_rng(seed); y = np.zeros((S, S), np.float32); a = 1
    for k in range(o): n = min(S, base * 2 ** k); g = r.random((n, n)).astype(np.float32); g = np.pad(g, 2, "wrap"); b = cv2.resize(g, None, fx=S / n, fy=S / n, interpolation=cv2.INTER_CUBIC); q = int(2 * S / n); y += a * b[q:q + S, q:q + S]; a *= p
    return (y - y.min()) / np.ptp(y)
def nrm(h, k): gx = np.roll(h, -1, 1) - np.roll(h, 1, 1); gy = np.roll(h, -1, 0) - np.roll(h, 1, 0); n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); return n * .5 + .5
def w(name, rgb, q=86): cv2.imwrite(f"{OUT}/{name}.webp", (np.clip(rgb[..., ::-1], 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, q])
def orm(name, r, ao, S): w(name, cv2.resize(np.stack([ao, r, np.zeros_like(r)], -1).astype(np.float32), (S, S), interpolation=cv2.INTER_AREA), 84)
C = lambda *a: np.array(a, np.float32); sm = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
# thin Lahori brick
S = 1024; yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); rows, cols = 24, 8; r = yy / S * rows; ri = r.astype(int); c = (xx / S * cols + .5 * (ri % 2)); ci = c.astype(int) % cols; wob = (fbm(S, 5, 8, .6, 1) - .5) * .10; fy, fx = r % 1 + wob, c % 1 + wob * .4; e = np.minimum(np.minimum(fy, 1 - fy) / .10, np.minimum(fx, 1 - fx) / .035); m = sm(e, .35, 1.15)
idr = rng.random((rows, cols))[ri, ci].astype(np.float32); f1, f2 = fbm(S, 7, 6, .62, 2), fbm(S, 7, 24, .7, 3); col = (C(.52, .25, .16) * (1 - idr[..., None]) + C(.40, .17, .11) * idr[..., None]) * (.62 + .62 * f2[..., None]); col = col * m[..., None] + C(.46, .40, .33) * (.6 + .5 * f1[..., None]) * (1 - m[..., None]); stain = sm(fbm(S, 5, 3, .6, 4), .58, .82)[..., None]; col = col * (1 - .45 * stain); plast = sm(fbm(S, 6, 3, .55, 5), .66, .70)[..., None]; col = col * (1 - plast) + C(.60, .52, .42) * (.75 + .4 * f1[..., None]) * plast; h = m * (.8 + .3 * f2 + .15 * idr) * (1 - plast[..., 0]) + plast[..., 0] * (1.12 + .06 * f2); w("brick", col); w("brick_n", nrm(h, 3.4)); orm("brick_orm", .80 + .16 * f2, .55 + .45 * m, 512)
# aged lime plaster, warm, with damp and hairline cracks
p1, p2, p3 = fbm(S, 7, 3, .6, 11), fbm(S, 7, 16, .65, 12), fbm(S, 5, 4, .6, 13); rid = np.abs(fbm(S, 6, 5, .6, 14) - .5); crack = 1 - sm(rid, .0, .010); col = (C(.66, .53, .38) * (.72 + .4 * p1[..., None])) * (.88 + .22 * p2[..., None]); col *= 1 - .42 * sm(p3, .55, .85)[..., None] * C(.8, .9, 1); col *= 1 - .5 * (crack * sm(p1, .4, .6))[..., None]; w("plaster", col); w("plaster_n", nrm(p2 * .5 + p1 * .4 - crack * .3, 2.6)); orm("plaster_orm", .84 + .12 * p2, 1 - .3 * crack, 512)
# red sandstone blocks
r = yy / S * 6; ri = r.astype(int); c = xx / S * 3 + .5 * (ri % 2); ci = c.astype(int) % 3; e = np.minimum(np.minimum(r % 1, 1 - r % 1) / .025, np.minimum(c % 1, 1 - c % 1) / .012); m = sm(e, .3, 1.2); idr = rng.random((6, 3))[ri, ci].astype(np.float32); s1, s2 = fbm(S, 7, 8, .66, 21), fbm(S, 4, 2, .5, 22); bed = .5 + .5 * np.sin(yy * .09 + s1 * 9 + idr * 40); col = C(.50, .235, .165) * (.70 + .30 * s1 + .10 * bed + .14 * idr)[..., None]; col = col * m[..., None] + C(.24, .13, .10) * (1 - m[..., None]); w("sandstone", col); w("sandstone_n", nrm(m * .8 + s1 * .35, 2.8)); orm("sandstone_orm", .74 + .2 * s1, .6 + .4 * m, 512)
# fighting floor, 16 m across: slabs, inlaid eight-fold star, ring, wear and rainwater
S = 2048; M = 16.0; yy, xx = (np.mgrid[0:S, 0:S].astype(np.float32) + .5) / S * M - M / 2; R = np.hypot(xx, yy); A = np.arctan2(yy, xx); g1, g2, g3 = fbm(S, 8, 5, .62, 31), fbm(S, 8, 40, .7, 32), fbm(S, 4, 5, .5, 33)
t = .8; gx, gy = xx / t, yy / t; e = np.minimum(np.minimum(gx % 1, 1 - gx % 1), np.minimum(gy % 1, 1 - gy % 1)) * t; m = sm(e, .004, .016); n = int(M / t) + 2; idr = rng.random((n, n))[(gy + n / 2).astype(int) % n, (gx + n / 2).astype(int) % n].astype(np.float32); base = C(.47, .30, .22) * (1 - idr[..., None] * .45) + C(.40, .33, .27) * (idr[..., None] * .45); base = base * (.66 + .42 * g1[..., None]) * (.86 + .24 * g2[..., None])
def star(k, r0, r1): a = np.abs((A + np.pi / k) % (2 * np.pi / k) - np.pi / k); return R * np.cos(a) , R * np.cos(np.pi / k - a)
def poly(k, rr, rot=0): a = (A + rot) % (2 * np.pi / k) - np.pi / k; return R * np.cos(a) - rr
line = lambda d, wd: 1 - sm(np.abs(d), wd * .6, wd)
ink, pale, blue = C(.12, .085, .075), C(.74, .62, .46), C(.08, .23, .27); inlay = np.zeros((S, S), np.float32); q1, q2 = poly(4, 1.55), poly(4, 1.55, np.pi / 4); st = np.minimum(q1, q2) < 0; sec = np.maximum(q1, q2) < 0; col = base.copy()
def lay(mask, c, k=.88): global col; wear = np.clip(k - .45 * sm(g1, .55, .85) - .25 * sm(g2, .6, .9), 0, 1) * mask; col = col * (1 - wear[..., None]) + c * (.72 + .45 * g2[..., None]) * wear[..., None]
lay(sm(-np.minimum(q1, q2), 0, .02), blue, .80); lay(sm(-np.maximum(q1, q2), 0, .02), C(.42, .15, .10), .82); lay(np.maximum.reduce([line(q1, .035) * (R < 2.3), line(q2, .035) * (R < 2.3)]), pale); lay(line(poly(8, .62, np.pi / 8), .03), pale); lay((poly(8, .5, np.pi / 8) < 0).astype(np.float32), pale, .8)
s16 = np.abs((A * 16 / (2 * np.pi)) % 1 - .5); lay(sm(.5 - np.abs(R - 3.05) / .28 - s16, 0, .06) * (np.abs(R - 3.05) < .3), C(.42, .15, .10), .75)
for rr, wd in ((2.70, .03), (3.40, .03), (6.05, .035), (6.62, .05)): lay(line(R - rr, wd), pale)
bd = (R > 6.10) & (R < 6.57); u = A * 48 / (2 * np.pi); tri = np.abs(u % 1 - .5) * 2; v = (R - 6.10) / .47; lay((bd & (np.abs(v - .5) * 2 < tri)).astype(np.float32), blue, .8); lay((bd & (np.abs(v - .5) * 2 < tri - .45)).astype(np.float32), pale, .8)
col = col * (.35 + .65 * m[..., None]); scuff = sm(fbm(S, 7, 30, .75, 35), .70, .82) * sm(6.3 - R, 0, 3); col = col * (1 - .28 * scuff[..., None]); wet = sm(g3 + .12 * (1 - m) + .05 * g1, .66, .74) * sm(R, 1.4, 2.6); col = col * (1 - .42 * wet[..., None]); hgt = m * .7 + g2 * .10 + g1 * .10; hgt = hgt * (1 - wet) + .55 * wet; w("floor", col, 84); w("floor_n", cv2.resize(nrm(hgt, 2.2), (1024, 1024), interpolation=cv2.INTER_AREA)); orm("floor_orm", np.clip(.80 + .14 * g2 - .16 * sm(5 - R, 0, 5) * .5, 0, 1) * (1 - wet) + .06 * wet, .7 + .3 * m, 1024)
# city windows, emissive grid
S = 512; img = np.zeros((S, S, 3), np.float32); wn = np.zeros_like(img); n = 16
for i in range(n):
    for j in range(n): x, y = j * 32, i * 32; on = rng.random() < .34; c = [C(1, .62, .28), C(1, .78, .46), C(.75, .86, 1)][rng.choice(3, p=[.55, .35, .10])] * rng.uniform(.35, 1); ww, hh = rng.integers(9, 15), rng.integers(13, 20); wn[y + 7:y + 7 + hh, x + 9:x + 9 + ww] = c if on else 0
g = fbm(S, 6, 8, .6, 41)[..., None]; w("city_e", cv2.GaussianBlur(wn, (0, 0), .8)); w("city", C(.30, .24, .20) * (.6 + .6 * g) * (1 - .55 * (cv2.GaussianBlur((wn.sum(2) > 0).astype(np.float32), (0, 0), 1)[..., None])))
