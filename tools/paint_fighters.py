"""Original outfits, wraps, beard and PBR packing for the prototype models. usage: python paint_fighters.py <rocketbox Professions dir> <out dir> <detail dir>"""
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
def orm(rough): z = np.zeros_like(rough); o = np.ones_like(rough); return np.stack([z, rough, o], -1)  # BGR: metal, rough, ao
def normal(src, dst, extra=None):
    n = F(src); cv2.imwrite(f"{OUT}/{dst}.png", (cv2.resize(n, (1024, 1024), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8))

DET = sys.argv[3]
def detail(who):
    z = np.load(f"{DET}/{who}_detail.npz"); h, m, p = z["h"], z["mask"] > 0, z["pos"]; h = cv2.GaussianBlur(h, (0, 0), 1.2); m = cv2.erode(m.astype(np.uint8), np.ones((3, 3))).astype(np.float32)
    du = np.linalg.norm(np.gradient(cv2.GaussianBlur(p, (0, 0), 2), axis=1), axis=2) + 4e-4; dv = np.linalg.norm(np.gradient(cv2.GaussianBlur(p, (0, 0), 2), axis=0), axis=2) + 4e-4; gx = np.clip(np.gradient(h, axis=1) / du, -.9, .9) * m; gy = np.clip(np.gradient(h, axis=0) / dv, -.9, .9) * m
    cav = np.clip(1 + (h - cv2.GaussianBlur(h, (0, 0), 14)) / .0040 * .42, .60, 1.12) * m + (1 - m); up = lambda x: cv2.resize(x.astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC); return dict(nx=-gx, ny=gy, cav=up(cav), pos=up(p), m=up(m))
def shade(base, d, mask, k=1.0): c = 1 + (d["cav"] - 1) * mask * k; return base * np.stack([c ** 1.35, c ** 1.15, c], -1)
def body_normal(src, dst, d, mask, k=1.0, flat=None):
    n = cv2.resize(F(src), (1024, 1024), interpolation=cv2.INTER_AREA) * 2 - 1
    if flat is not None: fl = cv2.resize(flat, (1024, 1024))[..., None]; n = n * (1 - .85 * fl) + np.array([1, 0, 0], np.float32) * .85 * fl
    mk = cv2.resize(mask.astype(np.float32), (1024, 1024)); n[..., 2] += d["nx"] * mk * k; n[..., 1] += d["ny"] * mk * k; n /= np.linalg.norm(n, axis=2, keepdims=True); cv2.imwrite(f"{OUT}/{dst}.png", ((n * .5 + .5) * 255).astype(np.uint8))

# ---- Zaryab Malik ----
P = f"{SRC}/Sports_Male_01/Textures/m021_"; a = F(P + "body_color.tga"); sk = np.clip(skin(a) + box(0, 118, 820, 820, 2) * (lum(a) > .15), 0, 1).astype(np.float32); tone = rgb(.86, .74, .64); d = detail("zaryab")
base = a * tone; legs = np.clip(box(0, 0, 249, 380, 1) + box(571, 0, 820, 380, 1), 0, 1); cols = np.clip(box(0, 31, 249, 193, 1) + box(571, 31, 820, 193, 1), 0, 1); base = shade(base, d, 1 - cols)
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / U; fold = np.clip(.92 + .10 * np.sin(xx * .34 + 1.6 * np.sin(yy * .055)) * np.clip((yy - 60) / 80, 0, 1) + .05 * np.sin(xx * .9 + yy * .12), .7, 1.1) * (1 + rng.normal(0, .045, (S, S)).astype(np.float32)); base = mix(base, rgb(.42, .110, .070) * fold[..., None], cols)
for x in (0, 571): base = mix(base, rgb(.055, .055, .062) * fold[..., None], box(x, 31, x + 249, 46, 1)); base = mix(base, rgb(.66, .50, .25) * fold[..., None], box(x, 184, x + 249, 190, 1)); base = mix(base, rgb(.055, .055, .062) * fold[..., None], box(x + (96 if x == 0 else 128), 46, x + (122 if x == 0 else 154), 184, 1))
w, f = wraps(a, True); wm = np.clip(box(0, 590, 200, 728, 2) + box(620, 590, 820, 728, 2), 0, 1) * (lum(a) > .12) * (1 - box(196, 560, 624, 820, 1)); wm = cv2.GaussianBlur(wm.astype(np.float32), (0, 0), 1); base = mix(base, w, wm); save("zaryab_body", base)
spec = lum(F(P + "body_specular.tga")); r = .50 - spec * .9 + (1 - d["cav"]) * .25; r = r * (1 - cols) + .86 * cols; r = r * (1 - wm) + .92 * wm; save("zaryab_body_orm", orm(np.clip(r, .30, 1).astype(np.float32)), 1024); body_normal(P + "body_normal.tga", "zaryab_body_n", d, (1 - cols) * (1 - wm), 1.15)
P = f"{SRC}/Sports_Male_01/Textures/m021_"; h = F(P + "head_color.tga"); sk = skin(h); top = box(0, 0, 820, 500, 2); hair = np.clip((.40 - lum(h)) / .15, 0, 1) * top * (1 - box(318, 205, 505, 255, 4)); H = mix(h, h * tone, box(0, 0, 820, 500, 1) + box(160, 500, 820, 820, 1)); H = mix(H, H * rgb(.40, .36, .34), hair)
jaw = poly([(243, 285), (262, 285), (292, 352), (335, 352), (362, 322), (386, 308), (410, 311), (434, 308), (458, 322), (485, 352), (528, 352), (558, 285), (577, 285), (570, 390), (520, 440), (410, 458), (300, 440), (250, 390)], 9)
lips = np.zeros((S, S), np.float32); cv2.ellipse(lips, (int(410 * U), int(333 * U)), (int(44 * U), int(13 * U)), 0, 0, 360, 1, -1, cv2.LINE_AA); lips = cv2.GaussianBlur(lips, (0, 0), 5)
st = rng.random((S, S)).astype(np.float32); st = cv2.GaussianBlur(st, (0, 0), sigmaX=1.0, sigmaY=4.5); st = (st - st.mean()) / st.std(); bd = np.clip(jaw * (1 - lips) * (.80 + .22 * st), 0, .97)
H = mix(H, np.clip(rgb(.060, .043, .034) * (1 + .5 * st[..., None]), 0, 1), bd); brows = box(322, 192, 500, 216, 5) * np.clip((.55 - lum(h)) / .2, 0, 1); H = mix(H, H * .5, brows); save("zaryab_head", H)
spec = lum(F(P + "head_specular.tga")); r = np.clip(.60 - spec * .7, .36, .8); r = r * (1 - bd) + .75 * bd; r = np.where(hair > .4, .62, r); r[int(690 * U):, int(170 * U):int(290 * U)] = .12; save("zaryab_head_orm", orm(r.astype(np.float32)), 1024); normal(P + "head_normal.tga", "zaryab_head_n")

# ---- Aya Morikawa ----
P = f"{SRC}/Sports_Female_02/Textures/f013_"; a = F(P + "body_color.tga"); sk = skin(a); d = detail("aya"); gray = ((np.ptp(a, axis=2) < .06) & (lum(a) > .13)).astype(np.float32); gray = cv2.GaussianBlur(gray, (0, 0), 1.2)
torso = np.clip(box(272, 0, 548, 250, 1) + box(272, 380, 548, 668, 1) + box(335, 250, 485, 440, 1), 0, 1) * gray; base = a.copy(); fabric = cloth(a, rgb(.105, .150, .185), 1.3)
strap = np.clip((lum(a) - .72) / .08, 0, 1); fabric = mix(fabric, np.broadcast_to(rgb(.46, .74, .86), a.shape), strap); base = mix(base, fabric, torso)
Y = d["pos"][..., 1]; crop = float(sys.argv[4]) if len(sys.argv) > 4 else 1.165; tw = np.clip(box(272, 0, 548, 250, 1) + box(272, 380, 548, 668, 1), 0, 1); mid = np.clip((crop - Y) / .004, 0, 1) * (d["m"] > .5) * tw; mid = mid.astype(np.float32); grow = cv2.dilate(mid, np.ones((41, 41))) * tw * (d["m"] < .5); mid = cv2.GaussianBlur(np.maximum(mid, grow), (0, 0), 1.2)
sc = a[(sk > .9) & (box(150, 260, 280, 390, 1) > .5)].mean(0); wr = cv2.GaussianBlur(lum(a), (0, 0), 14); wr = np.clip(.90 + .10 * wr / .62, .8, 1.05); noise = 1 + cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 3) * .10; base = mix(base, np.clip(sc * (wr * noise)[..., None], 0, 1), mid)
trim = np.exp(-((Y - crop - .006) / .0045) ** 2) * (d["m"] > .5) * tw; base = mix(base, np.broadcast_to(rgb(.42, .70, .82), a.shape), trim.astype(np.float32)); skinm = np.clip(sk + mid, 0, 1); base = shade(base, d, np.clip(skinm + .35 * torso, 0, 1), 1.0)
pants = np.clip(box(0, 425, 264, 820, 1) + box(556, 425, 820, 820, 1), 0, 1); base = mix(base, base * rgb(1.05, 1.0, 1.05) * 1.25, pants); shoes = np.clip(box(95, 100, 275, 245, 1) + box(545, 100, 725, 245, 1), 0, 1) * gray; base = mix(base, base * .5, shoes)
w, f = wraps(a, False); wm = np.clip(box(0, 235, 118, 405, 2) + box(702, 235, 820, 405, 2), 0, 1) * (lum(a) > .12); wm = cv2.GaussianBlur(wm.astype(np.float32), (0, 0), 1); base = mix(base, w * 1.08, wm); save("aya_body", base)
spec = lum(F(P + "body_specular.tga")); r = np.where(sk > .5, .54 - spec * .9, .84); r = r * (1 - wm) + .92 * wm; r = r * (1 - mid) + .50 * mid; save("aya_body_orm", orm(np.clip(r, .3, 1).astype(np.float32)), 1024); body_normal(P + "body_normal.tga", "aya_body_n", d, np.clip(skinm + .5 * torso, 0, 1) * (1 - wm), 1.0, mid)
h = F(P + "head_color.tga"); scar = np.zeros((S, S), np.float32); cv2.polylines(scar, [(np.array([[487, 172], [481, 196], [484, 214], [478, 250], [480, 262]]) * U).astype(np.int32)], False, 1, 5, cv2.LINE_AA); scar = cv2.GaussianBlur(scar, (0, 0), 1.8); H = mix(h, rgb(.86, .64, .54) * np.ones_like(h), scar * .62); save("aya_head", H)
spec = lum(F(P + "head_specular.tga")); r = np.clip(.56 - spec * .7, .36, .8); r = np.where((lum(h) < .22), .46, r); r[int(690 * U):, int(170 * U):int(290 * U)] = .12; save("aya_head_orm", orm(r.astype(np.float32)), 1024); normal(P + "head_normal.tga", "aya_head_n")
o = np.asarray(Image.open(P + "opacity_color.tga").convert("RGBA"))[..., [2, 1, 0, 3]].copy(); o[..., :3] = np.clip(o[..., :3].astype(np.float32) * 1.9 + 12, 0, 255).astype(np.uint8); cv2.imwrite(f"{OUT}/aya_hair.png", cv2.resize(o, (1024, 1024), interpolation=cv2.INTER_AREA)); print("alpha", o.shape)
