"""Original ground, rock, bark and plant textures for the outdoor arenas. usage: python make_nature_textures.py <out dir>"""
import sys, numpy as np, cv2, cairocffi as cairo, math
from scipy.spatial import cKDTree
OUT = sys.argv[1]; rng = np.random.default_rng(71); S = 1024
def fbm(S, o=6, base=4, p=.55, seed=0):
    r = np.random.default_rng(seed); y = np.zeros((S, S), np.float32); a = 1
    for k in range(o): n = min(S, base * 2 ** k); g = r.random((n, n)).astype(np.float32); g = np.pad(g, 2, "wrap"); b = cv2.resize(g, None, fx=S / n, fy=S / n, interpolation=cv2.INTER_CUBIC); q = int(2 * S / n); y += a * b[q:q + S, q:q + S]; a *= p
    return (y - y.min()) / np.ptp(y)
def nrm(h, k): gx = np.roll(h, -1, 1) - np.roll(h, 1, 1); gy = np.roll(h, -1, 0) - np.roll(h, 1, 0); n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); return n * .5 + .5
def w(name, rgb, q=84): cv2.imwrite(f"{OUT}/{name}.webp", (np.clip(rgb[..., ::-1], 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, q])
def orm(name, r, ao, b=None, s=512): w(name, cv2.resize(np.stack([ao, r, np.zeros_like(r) if b is None else b], -1).astype(np.float32), (s, s), interpolation=cv2.INTER_AREA), 84)
C = lambda *a: np.array(a, np.float32); sm = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1)); mix = lambda a, b, t: a * (1 - t[..., None]) + b * t[..., None]
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
def scatter(n, draw, ss=2):
    """Paint n small things that wrap round the edges. Returns colour, coverage."""
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S * ss, S * ss); x = cairo.Context(sf); x.scale(ss, ss); x.set_line_cap(cairo.LINE_CAP_ROUND)
    for _ in range(n):
        px, py = rng.uniform(0, S, 2); st = rng.bit_generator.state
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                if -80 < px + ox < S + 80 and -80 < py + oy < S + 80: rng.bit_generator.state = st; x.save(); x.translate(px + ox, py + oy); draw(x); x.restore()
    b = np.frombuffer(bytes(sf.get_data()), np.uint8).reshape(S * ss, S * ss, 4).astype(np.float32) / 255; b = cv2.resize(b, (S, S), interpolation=cv2.INTER_AREA); a = b[..., 3]; return np.where(a[..., None] > 1e-3, b[..., 2::-1] / np.maximum(a[..., None], 1e-3), 0), a
u = rng.uniform
# ---- forest floor: trodden earth, moss, fallen leaves, short grass
g1, g2, g3 = fbm(S, 7, 4, .6, 1), fbm(S, 7, 24, .7, 2), fbm(S, 5, 3, .55, 3); col = mix(C(.20, .145, .095) * (.6 + .7 * g2[..., None]), C(.30, .23, .15) * (.6 + .6 * g2[..., None]), g1); moss = sm(g3, .45, .66); col = mix(col, C(.16, .25, .075) * (.55 + .8 * g2[..., None]), moss * .85)
def leaf(x):
    c = [(.46, .25, .08), (.55, .36, .10), (.34, .17, .07), (.40, .34, .12), (.26, .30, .09)][rng.integers(5)]; k = u(.7, 1.2); x.rotate(u(0, 6.28)); l = u(9, 19); x.move_to(-l, 0); x.curve_to(-l * .3, -l * .55, l * .5, -l * .45, l, 0); x.curve_to(l * .5, l * .45, -l * .3, l * .55, -l, 0); x.set_source_rgba(*(min(1, v * k) for v in c), 1); x.fill_preserve(); x.set_source_rgba(.08, .05, .02, .5); x.set_line_width(.8); x.stroke(); x.move_to(-l, 0); x.line_to(l * .9, 0); x.set_source_rgba(.1, .06, .02, .55); x.stroke()
def blade(x): c = u(.6, 1.25); h = u(12, 30); a = u(0, 6.28); x.rotate(a); x.move_to(0, 0); x.curve_to(u(-3, 3), -h * .4, u(-6, 6), -h * .8, u(-11, 11), -h); x.set_line_width(u(1.2, 2.6)); x.set_source_rgba(.20 * c, .33 * c, .09 * c, .95); x.stroke()
gc, ga = scatter(5200, blade); ga = ga * sm(g3 + .15 * g1, .42, .62); lc, la = scatter(620, leaf); col = mix(col, gc, ga * .9); sh = cv2.GaussianBlur(la, (0, 0), 3); col *= (1 - .35 * sh * (1 - la))[..., None]; col = mix(col, lc, la); h = g2 * .35 + g1 * .5 + ga * .25 + la * .3 + moss * .15; w("forest", col); w("forest_n", nrm(h, 2.6)); orm("forest_orm", .86 + .1 * g2 - .12 * la, 1 - .3 * sh)
# ---- sand: wind ripples, grains, a few pebbles
g1, g2, g3 = fbm(S, 7, 4, .55, 11), fbm(S, 8, 64, .8, 12), fbm(S, 4, 2, .5, 13); ph = (yy + 46 * (g3 - .5) * 2 + 10 * g1) / S * 26; rp = .5 + .5 * np.sin(2 * np.pi * ph); rp = rp ** 1.6; col = C(.74, .55, .34) * (.80 + .16 * rp + .16 * g1 + .12 * (g2 - .5))[..., None]
def peb(x): k = u(.5, 1.1); r = u(1.5, 5); x.scale(1, u(.6, 1)); x.arc(0, 0, r, 0, 6.29); x.set_source_rgba(.52 * k, .42 * k, .32 * k, 1); x.fill()
pc, pa = scatter(260, peb); col = mix(col, pc, pa); w("sand", col); w("sand_n", nrm(rp * .55 + g2 * .10 + g1 * .5 + pa * .3, 3.2)); orm("sand_orm", .84 + .1 * g2, .8 + .2 * rp)
# ---- snow: packed and wind-cut, blue in the hollows
g1, g2, g3 = fbm(S, 7, 4, .55, 21), fbm(S, 8, 48, .75, 22), fbm(S, 5, 6, .5, 23); hol = sm(g1, .60, .30); col = mix(C(.90, .93, .97) * (.92 + .10 * g2[..., None]), C(.60, .70, .84) * (.92 + .1 * g2[..., None]), hol * .55); spark = (np.random.default_rng(24).random((S, S)) > .9985).astype(np.float32); col += cv2.GaussianBlur(spark, (0, 0), .7)[..., None] * .6; w("snow", col); w("snow_n", nrm(g1 * .9 + g2 * .16 + g3 * .3, 3.0)); orm("snow_orm", .62 + .2 * g2 - .2 * cv2.GaussianBlur(spark, (0, 0), .8), 1 - .25 * hol)
# ---- basalt: cooled plates with fire still in some of the cracks (blue channel)
pts = rng.uniform(0, S, (150, 2)); P = np.concatenate([pts + (a * S, b * S) for a in (-1, 0, 1) for b in (-1, 0, 1)]); wx, wy = xx + 26 * (fbm(S, 5, 8, .6, 31) - .5) * 2, yy + 26 * (fbm(S, 5, 8, .6, 32) - .5) * 2; d, i = cKDTree(P).query(np.stack([wx, wy], -1).reshape(-1, 2), 2); d = d.reshape(S, S, 2).astype(np.float32); pid = (i[:, 0] % 150).reshape(S, S); e = d[..., 1] - d[..., 0]; g1, g2 = fbm(S, 7, 6, .62, 33), fbm(S, 8, 40, .75, 34); tone = rng.random(150).astype(np.float32)[pid]
crack = 1 - sm(e, 2, 11); hot = sm(fbm(S, 4, 3, .5, 35), .50, .66) * (1 - sm(e, 1, 9)); col = C(.105, .095, .10) * (.55 + .8 * g2 + .5 * tone + .2 * g1)[..., None]; col = mix(col, C(.16, .10, .085), sm(g1, .6, .8) * .5) * (1 - .75 * crack[..., None]); w("basalt", col); w("basalt_n", nrm(sm(e, 0, 14) * 1.0 + g2 * .30 + tone * .12, 3.2)); orm("basalt_orm", .60 + .30 * g2, 1 - .6 * crack, hot, 1024)
# ---- rock and bark
g1, g2 = fbm(S, 7, 5, .62, 41), fbm(S, 8, 32, .72, 42); st = .5 + .5 * np.sin((yy * .045 + 7 * g1) * 2); rid = np.abs(fbm(S, 6, 6, .6, 43) - .5); ck = (1 - sm(rid, 0, .016)) * sm(g2, .5, .8) * .5; col = C(.44, .41, .37) * (.55 + .45 * g1 + .25 * g2 + .10 * st)[..., None] * (1 - .55 * ck[..., None]); w("rock", col); w("rock_n", nrm(g1 * .9 + g2 * .4 + st * .12 - ck * .4, 3.0)); orm("rock_orm", .82 + .14 * g2, 1 - .5 * ck)
sx = xx + 40 * (fbm(S, 5, 5, .55, 51) - .5); ridge = np.abs(np.sin(sx / S * np.pi * 14 + 5 * fbm(S, 5, 4, .6, 52))) ** .6; g2 = fbm(S, 8, 28, .74, 53); col = C(.27, .195, .135) * (.35 + .75 * ridge + .35 * g2)[..., None]; col = mix(col, C(.20, .26, .12), sm(fbm(S, 5, 4, .55, 54), .60, .78) * .6); w("bark", col); w("bark_n", nrm(ridge + g2 * .3, 3.6)); orm("bark_orm", .88 + .08 * g2, .5 + .5 * ridge)
# ---- plants on one sheet: leaf cluster | fern | palm frond | pine
A = 1024; sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, A * 2, A * 2); x = cairo.Context(sf); x.scale(2, 2); x.set_line_cap(cairo.LINE_CAP_ROUND)
def lf(x, l, wd, c, k=1): x.move_to(0, 0); x.curve_to(l * .25, -wd, l * .7, -wd * .8, l, 0); x.curve_to(l * .7, wd * .8, l * .25, wd, 0, 0); x.set_source_rgba(*(min(1, v * k) for v in c), 1); x.fill_preserve(); x.set_source_rgba(0, .05, 0, .28); x.set_line_width(.8); x.stroke(); x.move_to(0, 0); x.line_to(l * .9, 0); x.set_source_rgba(.75, .85, .4, .22); x.stroke()
x.save(); x.rectangle(4, 4, 504, 504); x.clip()
for k in range(1500):
    an, r = u(0, 6.283), 225 * math.sqrt(u(0, 1)) * (.82 + .18 * math.sin(3 * u(0, 6.28))); d = 1 - k / 1500; x.save(); x.translate(256 + math.cos(an) * r, 256 + math.sin(an) * r * .92); x.rotate(an + u(-1, 1)); g = (.45 + .75 * (1 - d)) * u(.8, 1.2); lf(x, u(18, 34), u(6, 10), (.20, .36, .085) if u(0, 1) < .8 else (.33, .42, .10), g); x.restore()
x.restore()
def fern(x, L, n, c):
    for i in range(n):
        t = i / n; s = math.sin(math.pi * min(1, t * 1.05 + .08)) ** .7; 
        for sd in (-1, 1): x.save(); x.translate(0, -L * t); x.rotate(-math.pi / 2 + sd * (1.15 - .35 * t)); lf(x, L * .34 * s, 5.2, c, .7 + .5 * t + u(-.1, .1)); x.restore()
    x.move_to(0, 0); x.line_to(0, -L); x.set_line_width(3); x.set_source_rgba(.22, .26, .08, 1); x.stroke()
x.save(); x.rectangle(516, 4, 504, 504); x.clip()
for a in (-1.15, 1.15, -.8, .8, -.45, .45, 0): x.save(); x.translate(768 + a * 24, 506); x.rotate(a); fern(x, 330 + 130 * (1 - abs(a)), 34, (.20, .40, .10)); x.restore()
x.restore(); x.save(); x.rectangle(4, 516, 504, 504); x.clip(); x.translate(20, 768)
for i in range(62):
    t = i / 62; X = 470 * t; L = 215 * math.sin(math.pi * min(1, .10 + t * .92)) ** .75 + 12
    for sd in (-1, 1): x.save(); x.translate(X, 0); x.rotate(sd * (1.12 - .72 * t + u(-.05, .05))); lf(x, L, 6.5, (.24, .40, .10), .62 + .6 * u(.3, 1)); x.restore()
x.move_to(0, 0); x.line_to(478, 0); x.set_line_width(7); x.set_source_rgba(.42, .40, .16, 1); x.stroke(); x.restore(); x.save(); x.rectangle(516, 516, 504, 504); x.clip()
x.rectangle(760, 930, 16, 90); x.set_source_rgba(.20, .13, .09, 1); x.fill()
for j in range(30):
    t = j / 29; Y = 545 + 430 * t; W = 16 + 205 * t ** .92
    for k in range(int(26 + 80 * t)):
        X = u(-1, 1) * W; x.save(); x.translate(768 + X * .55, Y + abs(X) * .10); x.rotate((.42 + u(-.2, .25)) if X > 0 else math.pi - .42 + u(-.25, .2)); l = (18 + 52 * t) * u(.6, 1.1); g = (.5 + .5 * u(0, 1)) * (.75 + .35 * abs(X) / W); x.move_to(0, 0); x.line_to(l, 0); x.set_line_width(3.4); x.set_source_rgba(.085 * g * 1.4, .20 * g * 1.4, .13 * g * 1.4, 1); x.stroke(); x.restore()
    for k in range(int(4 + 18 * t)): X = u(-.95, .95) * W; x.save(); x.translate(768 + X * .95, Y + abs(X) * .30 - 4); x.rotate(.28 if X > 0 else -.28); x.scale(1, .36); r = u(7, 12 + 13 * t); x.arc(0, 0, r, 0, 6.29); b = u(.82, 1); x.set_source_rgba(.88 * b, .93 * b, 1 * b, 1); x.fill(); x.restore()
x.restore(); b = np.frombuffer(bytes(sf.get_data()), np.uint8).reshape(A * 2, A * 2, 4).astype(np.float32) / 255; b = cv2.resize(b, (A, A), interpolation=cv2.INTER_AREA); a = b[..., 3:]; rgb = b[..., :3] / np.maximum(a, 1e-3)
m = (a[..., 0] > .5).astype(np.uint8); _, lab = cv2.distanceTransformWithLabels(1 - m, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.where(m); look = np.zeros((lab.max() + 1, 3), np.float32); look[lab[ys, xs]] = rgb[ys, xs]; rgb = np.where(m[..., None], rgb, look[lab])  # bleed colour outwards so distant leaves get no dark fringe
cv2.imwrite(f"{OUT}/flora.webp", (np.clip(np.concatenate([rgb, a], -1), 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88]); print("nature textures written")
