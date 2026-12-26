"""Grades the painted light layers of the title and packs them. usage: python title_layers.py <render dir>"""
import sys, os, numpy as np; from PIL import Image
D = sys.argv[1]; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../public/art/")
def L(f): a = np.asarray(Image.open(f"{D}/{f}.png")).astype(np.float32) / 255; return (a[..., :3] * a[..., 3:]) ** 2.0
lum = lambda a: (a @ np.array([.3, .59, .11], np.float32))[..., None]
def cold(a): l = lum(a); a = a * .32 + l * np.array([.46, .86, 1.42]) * .68; return a * (.18 + 2.6 * l ** .5) * 1.22
def hot(a): l = lum(a); a = a * .6 + l * np.array([2.5, .08, .15]) * .4; return a * (.45 + 1.7 * l ** .5) * 1.1
def put(a, n, q=90): Image.fromarray((np.clip(a, 0, 1) ** .5 * 255 + .5).astype(np.uint8)).save(O + n, quality=q, method=6); print(n, os.path.getsize(O + n) // 1024, "KB")
put(cold(L("blue")), "title_blue.webp"); put(hot(L("red")), "title_red.webp"); put(np.vstack([cold(L("blue_shut")), hot(L("red_shut"))]), "title_shut.webp")
