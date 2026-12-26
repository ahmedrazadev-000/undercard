"""Joins the black and the white pass of each portrait into one picture with a clean edge. usage: python art_cut.py <dir> [ids]"""
import sys, os, glob, numpy as np, cv2; D = sys.argv[1]; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../public/art/")
for f in sorted(glob.glob(D + "/*_0.png")):
    w = os.path.basename(f)[:-6]
    if sys.argv[2:] and w not in sys.argv[2:]: continue
    b, c = (cv2.imread(f"{D}/{w}_{k}.png").astype(np.float32) / 255 for k in (0, 1)); a = np.clip(1 - (c - b).mean(-1, keepdims=True), 0, 1); a = np.where(a > .985, 1, np.where(a < .015, 0, a)); im = np.concatenate([b, a], -1); im = cv2.resize(im, (1200, 1470), interpolation=cv2.INTER_AREA); al = im[..., 3:]; x = np.linspace(0, 1, 1200)[None, :, None]; y = np.linspace(0, 1, 1470)[:, None, None]; fade = np.clip(np.minimum(x, 1 - x) / .07, 0, 1) * np.clip((1 - y) / .10, 0, 1); al2 = al * (fade * fade * (3 - 2 * fade)); rgb = np.where(al > .003, im[..., :3] / np.maximum(al, .003), 0)
    bl = cv2.GaussianBlur(rgb, (0, 0), 1.1); rgb = np.clip(rgb + (rgb - bl) * .35, 0, 1); cv2.imwrite(O + w + ".webp", (np.concatenate([rgb, al2], -1) * 255 + .5).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90]); print(w, os.path.getsize(O + w + ".webp") // 1024, "KB")
