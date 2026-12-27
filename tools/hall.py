"""The place behind the champion: a low concrete hall under the city, stage lights far away, a little neon, all out of focus. usage: python hall.py <out.webp>"""
import sys, cv2, numpy as np; from PIL import Image
W, H = 1600, 900; r = np.random.default_rng(12); im = np.zeros((H, W, 3), np.float32); C = lambda *v: np.array(v[::-1], np.float32); vp = np.array([1010., 470.]); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
im += C(.010, .013, .019); im += (np.exp(-(((xx - vp[0]) / 420) ** 2 + ((yy - vp[1]) / 210) ** 2)) * .4)[..., None] * C(.05, .08, .13); im += (np.exp(-(((xx - 1250) / 380) ** 2 + ((yy - 520) / 260) ** 2)) * .4)[..., None] * C(.20, .010, .02)
def quad(p, c, a=1.0): global im; m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.array(p, np.int32)], 255, cv2.LINE_AA); m = m[..., None] / 255 * a; im = im * (1 - m) + np.asarray(c, np.float32) * m
P = lambda x, y, z: vp + (np.array([x, y]) - vp) / z
for z in (5.2, 3.9, 2.9, 2.1, 1.5):      # rows of pillars and beams, nearer ones darker
    for sx in (-520, 260, 1760, 2540): a, b = P(sx, -400, z), P(sx + 210, 1400, z); sh = .018 + .030 / z ** .5 * (z > 2); quad([a, (b[0], a[1]), b, (a[0], b[1])], C(.6, .75, 1) * sh * .7); e = 14 / z + 2; quad([(b[0] - e, a[1]), (b[0], a[1]), b, (b[0] - e, b[1])], C(.9, .06, .10) * .11 / z ** .6, .8); quad([(a[0], a[1]), (a[0] + e, a[1]), (a[0] + e, b[1]), (a[0], b[1])], C(.35, .6, 1) * .10 / z ** .6, .7)
    a, b = P(-1500, -120, z), P(3500, 10, z); quad([a, (b[0], a[1]), b, (a[0], b[1])], C(.6, .75, 1) * .016)
cone = np.zeros_like(im)
for x, col, k in ((560, C(.55, .75, 1), .34), (800, C(.6, .8, 1), .30), (1130, C(1, .12, .12), .34), (1390, C(1, .16, .12), .30), (1540, C(.6, .8, 1), .18)):      # stage lights hanging far back
    d = xx - x - (vp[0] - x) * .25 * (yy / H); cone += (np.exp(-(d / (16 + yy * .17)) ** 2) * np.clip(1 - yy / 760, 0, 1) * np.clip(yy / 60, 0, 1) * k * .24)[..., None] * col; cv2.circle(im, (x, 78), 17, (col * 2.4).tolist(), -1, cv2.LINE_AA)
im += cone
for p, q, col, w in (((880, 330), (1010, 322), C(1.6, .10, .14), 5), ((1180, 560), (1180, 430), C(.15, .75, 1.3), 4), ((700, 600), (700, 450), C(1.5, .08, .16), 4)): cv2.line(im, p, q, col.tolist(), w, cv2.LINE_AA)
for _ in range(120): x, y = int(r.normal(1050, 330)), int(r.normal(640, 42)); cv2.circle(im, (x, y), int(r.integers(6, 15)), (C(.03, .035, .05) * r.uniform(.2, 1)).tolist(), -1, cv2.LINE_AA)      # a crowd, only heads
fl = np.clip((yy - 640) / 260, 0, 1); im = im * (1 - fl[..., None] * .35) + (cv2.GaussianBlur(im[::-1], (0, 0), 30, sigmaY=60) * fl[..., None] * .7)
lens = np.zeros((31, 31), np.float32); cv2.circle(lens, (15, 15), 13, 1, -1, cv2.LINE_AA); lens /= lens.sum(); im = cv2.filter2D(im, -1, lens); im = im + cv2.GaussianBlur(im, (0, 0), 40) * .5; g = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 5); im *= (1 + g / g.std() * .05)[..., None]
o = np.clip(im * .85 - .006, 0, 1) ** .5; Image.fromarray((o[..., ::-1] * 255 + .5).astype(np.uint8)).save(sys.argv[1], quality=82, method=6)
