"""Age and anger: a height map of frown lines, crow's feet and an old scar, in the head's texture layout. usage: python wrinkles.py out.png"""
import sys, numpy as np, cv2
S = 2048; h = np.zeros((S, S), np.float32)
def line(pts, w, d):
    m = np.zeros((S, S), np.float32); p = np.array(pts, float); t = np.linspace(0, 1, 60); k = np.linspace(0, 1, len(p)); x, y = np.interp(t, k, p[:, 0]), np.interp(t, k, p[:, 1]); x = np.convolve(np.pad(x, 4, "edge"), np.ones(9) / 9, "valid"); y = np.convolve(np.pad(y, 4, "edge"), np.ones(9) / 9, "valid")
    for i in range(59): a = np.sin(np.pi * (i + .5) / 59) ** .6; cv2.line(m, (int(x[i] * S * 16), int(y[i] * S * 16)), (int(x[i + 1] * S * 16), int(y[i + 1] * S * 16)), float(a), max(1, int(w * S)), cv2.LINE_AA, 4)
    core = cv2.GaussianBlur(m, (0, 0), w * S * .45); lip = cv2.GaussianBlur(m, (0, 0), w * S * 1.8); return d * (-core + lip * .75)
for s in (-1, 1):
    u = lambda x: .5 + s * x
    h += line([(u(.013), .262), (u(.010), .238), (u(.015), .212)], .0032, 1.0); h += line([(u(.027), .250), (u(.024), .232), (u(.030), .212)], .0026, .55)
    for a, b in ((-.018, .5), (0, .6), (.018, .5)): h += line([(u(.128), .283 + a * .4), (u(.152), .283 + a * 1.3), (u(.168), .286 + a * 2)], .0022, b)
    h += line([(u(.047), .350), (u(.062), .372), (u(.074), .398), (u(.078), .420)], .0040, .8); h += line([(u(.045), .306), (u(.070), .318), (u(.100), .312)], .0032, .55); h += line([(u(.050), .322), (u(.072), .334), (u(.096), .330)], .0026, .30)
r = np.random.default_rng(2)
for y, d in ((.142, .55), (.163, .8), (.184, .7)): x = np.linspace(.395, .605, 12); h += line(np.c_[x, y + .006 * np.sin(np.linspace(0, 2 * np.pi, 12)) - .010 * np.abs(x - .5) / .1 + r.normal(0, .0012, 12)], .0028, d)
sc = line([(.428, .205), (.424, .235), (.417, .262)], .0040, -.9) + line([(.411, .312), (.405, .336), (.398, .362)], .0040, -.9); h += sc
np.save(sys.argv[1] + ".npy", h); cv2.imwrite(sys.argv[1], (np.clip(h * .5 + .5, 0, 1) * 65535).astype(np.uint16)); cv2.imwrite(sys.argv[1].replace(".png", "_scar.png"), (np.clip(cv2.GaussianBlur(np.abs(sc), (0, 0), 3), 0, 1) * 255).astype(np.uint8))
