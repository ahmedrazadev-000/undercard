"""Puts the title picture together: skin and armour from the game's renderer (dev/title.mjs), single hairs from hair_layers.py, one cold and one crimson layer, and a patch with the eyes shut. Prints where the eyes are, for src/ui/stage.ts. usage: python title_layers.py <pose dir> [preview.jpg]"""
import sys, os, re, json, glob, numpy as np, cv2; from PIL import Image
D = sys.argv[1] + "/"; HERE = os.path.dirname(os.path.abspath(__file__)); O = HERE + "/../public/art/"; J = json.load(open(D + "pose.json")); P = J["preset"]; EY = 1 / (2 * np.linalg.norm(np.subtract(P["cam"], P["look"])) * np.tan(np.radians(P["fov"] / 2))) / 2.2; [e.__setitem__(1, e[1] - .0105 * EY) for e in J["eyes"]]; P.update(json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}); W, H = P.get("out", P["size"]); S = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
fit = lambda a, s=(W, H): cv2.resize(a, s, interpolation=cv2.INTER_AREA) if a.shape[1::-1] != s else a; rd = lambda f: S(cv2.imread(f).astype(np.float32) / 255); lum = lambda a: (a @ np.array([.11, .59, .30], np.float32))[..., None]
al = 1 - fit(rd(D + "on1.png") - rd(D + "on0.png")).mean(2, keepdims=True).clip(0, 1); box = P.get("shutBox"); k = P.get("weights", [1] * len(P["lights"])); B = np.zeros((H, W, 3), np.float32); Rr = B.copy(); shut = [None, None]; HA = 0; hot = P["red"]
if box: q = W / P["size"][0]; bx = [round(v * q) for v in box]; SB = [np.zeros((bx[3], bx[2], 3), np.float32) for _ in "br"]
for i in range(len(P["lights"])):
    f = glob.glob(D + f"L{i}_*.png"); L = fit(sum(rd(x) for x in f) / len(f)) * k[i]; L = np.maximum(L + (L - cv2.GaussianBlur(L, (0, 0), 1.7 * H / 1000)) * .55, 0); h = cv2.imread(D + f"H{i}.png", -1); h = (np.zeros((*L.shape[:2], 4), np.float32) if h is None else h.astype(np.float32) / 65535); h = fit(np.dstack([S(h[..., :3]) * h[..., 3:], h[..., 3]])); HA = h[..., 3:]; hl = h[..., :3] * k[i] * P.get("hair", 1); (Rr if i in hot else B).__iadd__(L * (1 - HA) + hl)
    if box: s = fit(rd(D + f"S{i}.png"), (bx[2], bx[3])) * k[i]; s = np.maximum(s + (s - cv2.GaussianBlur(s, (0, 0), 1.7 * H / 1000)) * .55, 0); c = (slice(bx[1], bx[1] + bx[3]), slice(bx[0], bx[0] + bx[2])); SB[i in hot] += s * (1 - HA[c]) + hl[c]
al = np.maximum(al, HA)
def shine(a, red, open_=True):      # the lamp mirrored in each eye
    if not open_ or P.get('glint', 1) == 0: return a
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u = H / 1000 * EY
    for n, (ex, ey) in enumerate(J["eyes"]):
        cx, cy = ex * W, (1 - ey) * H; near = np.exp(-(((xx - cx) / (26 * u)) ** 2 + ((yy - cy) / (13 * u)) ** 2) ** 2)[..., None]; a = a * (1 + near * (.0 if red else P.get("eye", .7)))
        for dx, dy, r, g, c in ([(5, -2, 2.0, .55, (.12, .10, 1.0))] if red else [(-4, -4, 2.2, 1.0, (1.0, .95, .85)), (1, 4, 5, .05, (.6, .8, 1))]): a = a + (np.exp(-(((xx - cx - dx * u) / (r * u)) ** 2 + ((yy - cy - dy * u) / (r * u)) ** 2)) * g)[..., None] * np.array(c, np.float32)
    return a
def grade(a, red):
    l = lum(a); a = l + (a - l) * (1.0 if red else P.get("sat", 1.25)); a = np.maximum(a, 0) * P.get("gain", 1.5); a = a * (.42 + .58 * np.clip(lum(a) / .22, 0, 1) ** .8) if not red else a; return a * (1 + a / 6) / (1 + a * .75) if not red else a / (1 + a * .45)
fall = 1 if P.get("art") else np.interp(np.arange(H) / H, [0, .74, .86, 1], [1, 1, .62, .34]).astype(np.float32)[:, None, None]      # the chest sinks into the dark, the face does not
B, Rr = B * fall, Rr * (fall * .5 + .5); B2, R2 = grade(shine(B, 0), 0), grade(shine(Rr, 1), 1)
def put(a, n, q=91, alpha=None): im = (np.clip(a, 0, 1) ** .5 * 255 + .5).astype(np.uint8)[..., ::-1]; im = im if alpha is None else np.dstack([im, (np.clip(alpha, 0, 1) * 255 + .5).astype(np.uint8)]); Image.fromarray(im).save(O + n, quality=q, method=6, exact=True); print(n, im.shape, os.path.getsize(O + n) // 1024, "KB")
if P.get("art"):      # a portrait for the select screen: both layers in one picture
    im = B2 + R2; al = al * (1 if P["id"] == "ahmed" else np.interp(np.arange(H) / H, [0, .82, .96] if not P.get("out_dir") else [0, .90, 1], [1, 1, 0]).astype(np.float32)[:, None, None]); O = HERE + "/../public/" + P.get("out_dir", "art") + "/"; os.makedirs(O, exist_ok=True); put(im, f"{P.get('out_name', P['id'])}.webp", 88 if P.get("out_dir") else 92, al[..., 0]); (len(sys.argv) > 2) and cv2.imwrite(sys.argv[2], (np.clip(im * al + .02 * (1 - al), 0, 1) ** .5 * 255).astype(np.uint8), [1, 93]); sys.exit()
put(B2, "title_blue.webp", alpha=al[..., 0]); put(R2, "title_red.webp"); E = [round(float(v), 4) for e in J["eyes"] for v in e]; X = [0, 0, 1, 1]
if box: put(np.vstack([grade(SB[0], 0), grade(SB[1], 1)]), "title_shut.webp"); X = [round(v, 5) for v in (bx[0] / W, 1 - (bx[1] + bx[3]) / H, bx[2] / W, bx[3] / H)]
f = HERE + "/../src/ui/stage.ts"; t = open(f).read(); t = re.sub(r"export const EYES = .*?;", f"export const EYES = {E}, BOX = {X}, SIZE = [{W}, {H}];", t, count=1); open(f, "w").write(t); print("eyes", E, "box", X)
if len(sys.argv) > 2: h = cv2.resize(cv2.imread(O + "title_hall.webp"), (round(H * 1.78), H)).astype(np.float32) / 255; h = h[:, :W] ** 2; cv2.imwrite(sys.argv[2], (np.clip(h * (1 - al) + (B2 + R2) * al, 0, 1) ** .5 * 255).astype(np.uint8), [1, 93])
