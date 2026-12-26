"""Tiling close-up skin: pores, fine creases and tiny bumps. RG = normal, B = cavity. usage: python make_skin_detail.py <out dir>"""
import sys, numpy as np, cv2
from scipy.spatial import cKDTree
S = 512; r = np.random.default_rng(9); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); P = np.stack([xx.ravel(), yy.ravel()], 1)
def cells(n, seed):
    q = np.random.default_rng(seed); g = int(np.sqrt(n)); c = (np.stack(np.meshgrid(np.arange(g), np.arange(g)), -1).reshape(-1, 2) + q.uniform(.1, .9, (g * g, 2))) * S / g; al = np.concatenate([c + [i * S, j * S] for i in (-1, 0, 1) for j in (-1, 0, 1)]); d, i = cKDTree(al).query(P, k=2); return d[:, 0].reshape(S, S), d[:, 1].reshape(S, S), (i[:, 0] % (g * g)).reshape(S, S), g * g
d1, d2, idx, n = cells(1500, 1); size = r.uniform(.5, 1.25, n)[idx]; pore = np.exp(-(d1 / (2.1 * size)) ** 2) * (r.random(n)[idx] > .25)
e1, e2, _, _ = cells(2600, 2); crease = np.exp(-((e2 - e1) / 1.3) ** 2); f1, f2, _, _ = cells(420, 3); fold = np.exp(-((f2 - f1) / 1.9) ** 2)
def noise(o): z = r.random((o, o)).astype(np.float32); z = np.pad(z, 2, "wrap"); b = cv2.resize(z, None, fx=S / o, fy=S / o, interpolation=cv2.INTER_CUBIC); q = 2 * S // o; return b[q:q + S, q:q + S] - .5
h = -pore * 1.0 - crease * .34 - fold * .30 + noise(64) * .7 + noise(128) * .35; h = cv2.GaussianBlur(np.pad(h, 8, "wrap"), (0, 0), .8)[8:-8, 8:-8]; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)); nx, ny = -gx * 1.5, gy * 1.5; l = np.sqrt(nx ** 2 + ny ** 2 + 1); cav = np.clip(1 - pore * .8 - crease * .25 - fold * .2, 0, 1)
cv2.imwrite(sys.argv[1] + "/skin_detail.png", (np.clip(np.stack([cav, ny / l * .5 + .5, nx / l * .5 + .5], -1), 0, 1) * 255).astype(np.uint8))
from PIL import Image; im = Image.open(sys.argv[1] + "/skin_detail.png"); im.save(sys.argv[1] + "/skin_detail.webp", quality=88)
