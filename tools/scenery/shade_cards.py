"""Gives the pictures of the distant trees light and shade inside the crown. Run once after cards.mjs.  python shade_cards.py public/scenery/trees.webp public/scenery/trees_snow.webp"""
import sys, cv2, numpy as np
from PIL import Image
G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
for f in sys.argv[1:]:
    im = cv2.imread(f, -1).astype(np.float32); c, al = im[..., :3], im[..., 3] / 255; w = (al > .4).astype(np.float32); L = c.mean(2); B = G(L * w, 26) / (G(w, 26) + 1e-3)
    g = np.clip(L / np.maximum(B, 1), .3, 2.2) ** (1.5 if 'snow' in f else 2.2); l = G(w, 7); s = np.clip((cv2.Sobel(l, 5, 1, 0, ksize=5) * .7 + cv2.Sobel(l, 5, 0, 1, ksize=5)) * .35, -.45, .6)
    o = c * (np.clip(g, .25, 2) * (1 + s) * (1.12 - .35 * np.clip(G(w, 9), 0, 1)))[..., None]; o *= c[w > 0].mean() / o[w > 0].mean()
    Image.fromarray(np.dstack([np.clip(o, 0, 255)[..., ::-1], im[..., 3]]).astype(np.uint8)).save(f, quality=84, alpha_quality=80, exact=True)
