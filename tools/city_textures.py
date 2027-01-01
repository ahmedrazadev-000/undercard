"""Materials of the old city, from photo scans (Poly Haven, CC0), plus the pictures made from them: windows, far houses, the fighting floor. usage: python tools/city_textures.py <folder with the scans> [name ...]"""
import sys, os, numpy as np, cv2
S, only = sys.argv[1], sys.argv[2:]; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../public/textures'); rng = np.random.default_rng(11)
def rd(f): a = cv2.imread(f'{S}/{f}.jpg'); a = cv2.resize(a, (2048, 2048), interpolation=cv2.INTER_AREA) if a.shape[0] > 2048 else a; return a[..., ::-1].astype('f4') / 255
fit = lambda a, s: cv2.resize(a, (s, s), interpolation=cv2.INTER_AREA)
def w(n, a, q=84): cv2.imwrite(f'{O}/{n}.webp', (np.clip(a, 0, 1)[..., ::-1] * 255).round().astype('u1'), [cv2.IMWRITE_WEBP_QUALITY, q]); print(n, os.path.getsize(f'{O}/{n}.webp') // 1024, 'KB')
def even(a, k=.8):   # even out large light and dark areas, so repeats do not show
    g = a.mean(2); q = cv2.resize(g, (128, 128), interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(cv2.copyMakeBorder(q, 64, 64, 64, 64, cv2.BORDER_WRAP), (0, 0), 21)[64:-64, 64:-64]; b = cv2.resize(b, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_CUBIC); return a * (g.mean() / b)[..., None] ** k
def runs(r, n, sx, sy): a = np.tile(r.random((n, n)).astype('f4'), (3, 1)); return cv2.GaussianBlur(a, (0, 0), sigmaX=sx, sigmaY=sy)[n:2 * n]   # streaks of rain
lum = lambda a: (a @ np.array([.3, .59, .11], 'f4'))[..., None]
def tone(a, target, sat=1., con=1.): l = lum(a); a = l + (a - l) * sat; m = a.reshape(-1, 3).mean(0); a = (a / m - 1) * con + 1; return a * np.array(target, 'f4')
def material(n, diff, nor, arm, s=1024, ns=512, q=82): w(n, fit(diff, s), q); N = fit(rd(nor), ns) * 2 - 1; N /= np.linalg.norm(N, axis=2, keepdims=True); w(n + '_n', N * .5 + .5, 86); A = fit(rd(arm), ns); w(n + '_orm', np.dstack([A[..., 0], A[..., 1], np.zeros_like(A[..., 0])]), 82)
want = lambda n: not only or n in only
if want('brick'): material('brick', tone(even(rd('red_brick_03_2k' if os.path.exists(S + '/red_brick_03_2k.jpg') else 'red_brick_032k_diff')), (.42, .285, .225), .62, 1.1), 'red_brick_032k_nor', 'red_brick_03_arm', 1024, 1024)
if want('plaster'): material('plaster', tone(even(rd('painted_plaster_wall_diff'), .5) * (.88 + .12 * lum(even(rd('worn_plaster_wall_diff'))) / .5), (.70, .67, .61), .7, 1.5), 'painted_plaster_wall_nor', 'painted_plaster_wall_arm')
if want('concrete'): material('concrete', tone(even(rd('dirty_concrete2k_diff'), .5), (.44, .42, .39), .9), 'dirty_concrete2k_nor', 'concrete_wall_008_arm')
if want('tiles'): material('tiles', tone(even(rd('grey_tiles_diff')), (.42, .325, .265), .7, 1.35), 'grey_tiles_nor', 'grey_tiles_arm', 1024, 1024)
if want('shutter'): material('shutter', tone(even(rd('painted_metal_shutter_diff'), .4), (.52, .54, .56), .8, 1.3), 'painted_metal_shutter_nor', 'painted_metal_shutter_arm', 512)
if want('planks'): material('planks', tone(even(rd('dark_wooden_planks_diff')), (.56, .46, .37), .7, 1.0), 'dark_wooden_planks_nor', 'dark_wooden_planks_arm')
if want('road'): material('road', tone(even(rd('asphalt_06_diff'), .6), (.20, .195, .19), .7, 1.2), 'asphalt_06_nor', 'asphalt_06_arm', 512)
if want('grime'):   # red: large damp and dirt, green: runs of rain, blue: fine dust
    a = lum(fit(rd('concrete_wall_003_diff'), 512))[..., 0]; b = lum(fit(rd('concrete_wall_006_diff'), 512))[..., 0]; c = lum(fit(rd('dirty_concrete2k_diff'), 512))[..., 0]; r = runs(rng, 512, 2.2, 70); nz = lambda x, lo=2, hi=98: np.clip((x - np.percentile(x, lo)) / (np.percentile(x, hi) - np.percentile(x, lo)), 0, 1); w('grime', np.dstack([nz(a), nz(r) * .45 + nz(b) * .55, nz(c)]), 80)
# ---- materials of the built places: palace, dojo, temple, factory, pit, ruins
if want('marble'): material('marble', tone(even(rd('marble_01_diff'), .6), (.80, .74, .64), .6, 1.0), 'marble_01_nor', 'marble_01_arm', 1024, 1024)
if want('wood'): material('wood', tone(even(rd('dark_wood_diff'), .6), (.40, .235, .135), .75, 1.0), 'dark_wood_nor', 'dark_wood_arm', 1024, 512)
if want('pavers'): material('pavers', tone(even(rd('stone_pavers_diff'), .7), (.40, .385, .345), .8, 1.25), 'stone_pavers_nor', 'stone_pavers_arm', 1024, 1024)
if want('block'): material('block', tone(even(rd('rough_block_wall_diff'), .7), (.46, .43, .36), .7, 1.15), 'rough_block_wall_nor', 'rough_block_wall_arm', 1024, 1024)
if want('cobble'): material('cobble', tone(even(rd('cobblestone_floor_04_diff'), .7), (.40, .39, .34), .8, 1.1), 'cobblestone_floor_04_nor', 'cobblestone_floor_04_arm', 1024, 1024)
if want('corr'): material('corr', tone(even(rd('corrugated_iron_02_diff'), .5), (.42, .43, .43), .6, 1.1), 'corrugated_iron_02_nor', 'corrugated_iron_02_arm', 512, 512)
if want('rust'): material('rust', tone(even(rd('rusty_painted_metal_diff'), .5), (.44, .30, .24), .85, 1.15), 'rusty_painted_metal_nor', 'rusty_painted_metal_arm', 1024, 512)
if want('cracked'): material('cracked', tone(even(rd('cracked_concrete2k_diff'), .6), (.34, .33, .315), .5, 1.2), 'cracked_concrete2k_nor', 'concrete_wall_008_arm', 1024, 1024)
if want('worn'): material('worn', tone(even(rd('worn_plaster_wall_diff'), .5), (.50, .49, .45), .7, 1.2), 'worn_plaster_wall_nor', 'worn_plaster_wall_arm', 1024, 512)
# ---- windows: eight lit or dark windows seen from outside, 1.2 x 1.5 m each
def window(k, h=320, wd=256):
    y, x = np.mgrid[0:h, 0:wd].astype('f4'); u, v = x / wd, y / h; im = np.zeros((h, wd, 3), 'f4'); em = np.zeros_like(im); warm = np.array([[1, .66, .34], [1, .74, .45], [.86, .95, 1.], [1, .60, .28]][k % 4], 'f4'); lit = k in (0, 1, 2, 4, 6)
    if lit:
        bulb = np.exp(-(((u - [.5, .3, .6, .4, .7, .5, .35, .5][k]) / .55) ** 2 + ((v - .22) / .6) ** 2)); em[:] = (warm * (.20 + .95 * bulb[..., None])) * .8
        if k in (0, 4, 6): f = .78 + .22 * np.sin(u * 46 + np.sin(v * 3 + k) * 1.4) * (.5 + .5 * np.sin(u * 17 + k)); col = np.array([[.95, .62, .42], [1, 1, 1], [1, 1, 1], [1, 1, 1], [.72, .85, .62], [1, 1, 1], [.95, .80, .62]][k], 'f4'); open_ = np.ones_like(u) if k != 6 else ((np.abs(u - .5) > .17) * 1.); em = em * np.where(open_[..., None] > 0, col * f[..., None] * .72, 1.12)   # curtains
        if k in (1, 2):   # a shelf, a cupboard, someone's shadow
            for a, b, c, d in ((.06, .46, .34, .49), (.06, .62, .34, .65), (.62, .34, .94, 1.)): em[int(b * h):int(d * h), int(a * wd):int(c * wd)] *= .32
            for i in range(9): a = .07 + i * .03; em[int((.40 + .02 * (i % 3)) * h):int(.46 * h), int(a * wd):int((a + .022) * wd)] *= np.array([.5, .35 + .07 * (i % 4), .3])
    else: g = .5 + .5 * np.sin(u * 9 + v * 5); im[:] = np.array([.045, .055, .075]) * (1.4 - v[..., None]) * (.7 + .5 * g[..., None]); im += np.exp(-((u - v * .5 - .2) / .09) ** 2)[..., None] * np.array([.05, .06, .08])
    im = im * .6 + em * .25; frame = np.array([[.16, .24, .22], [.30, .20, .13], [.34, .32, .28], [.14, .20, .27], [.24, .15, .10], [.20, .27, .24], [.32, .24, .17], [.18, .18, .19]][k], 'f4')
    def bar(a, b, c, d): X = slice(max(0, int(b * h)), int(d * h)), slice(max(0, int(a * wd)), int(c * wd)); im[X] = frame * (1 + .25 * rng.random()); em[X] = 0
    for a in ((0, 0, 1, .035), (0, .965, 1, 1), (0, 0, .05, 1), (.95, 0, 1, 1), (.48, 0, .52, 1), (0, .27, 1, .295)): bar(*a)
    if k in (1, 3, 4, 7):   # iron bars
        for i in range(1, 9): em[:, int(i / 9 * wd):int(i / 9 * wd) + 3] *= .10; im[:, int(i / 9 * wd):int(i / 9 * wd) + 3] = .03
    return im, em
if want('windows'): W = [window(k) for k in range(8)]; w('windows', np.vstack([np.hstack([a[0] for a in W[:4]]), np.hstack([a[0] for a in W[4:]])]), 84); w('windows_e', np.vstack([np.hstack([a[1] for a in W[:4]]), np.hstack([a[1] for a in W[4:]])]), 84)
# ---- far houses: eight fronts of 10 x 10 m, three floors each
def house(k, n=1024):
    M = n / 10; base = [('red_brick_032k_diff', (.37, .25, .195)), ('painted_plaster_wall_diff', (.56, .50, .40)), ('concrete_wall_003_diff', (.50, .40, .30)), ('dirty_concrete2k_diff', (.38, .365, .335)), ('painted_plaster_wall_diff', (.44, .50, .46)), ('red_brick_032k_diff', (.42, .30, .235)), ('painted_plaster_wall_diff', (.60, .47, .38)), ('concrete_wall_003_diff', (.46, .44, .38))][k]; t = fit(even(rd(base[0])), n // (4 if 'brick' in base[0] else 2)); t = np.tile(t, (n // t.shape[0], n // t.shape[1], 1)); im = tone(t, base[1], .9, .9); em = np.zeros_like(im); r = np.random.default_rng(40 + k)
    sh = np.ones((n, n), 'f4')
    def R(x0, y0, x1, y1): return slice(int(max(0, y0) * M), int(min(10, y1) * M)), slice(int(max(0, x0) * M), int(min(10, x1) * M))
    def shade(x0, y0, x1, y1, d): a, b = R(x0, y0, x1, y1); m = a.stop - a.start; m = max(0, m); sh[a, b] *= 1 if not m else (d + (1 - d) * np.linspace(0, 1, m) ** .7)[:, None]
    fl = 10 / 3
    for f in range(3):
        y = f * fl; im[R(0, y - .12, 10, y + .14)] = im[R(0, y - .12, 10, y + .14)] * .5 + np.array([.34, .32, .29]) * .5; shade(0, y + .14, 10, y + .75, .55); bays = [3, 4, 3, 2, 4, 3, 3, 4][k]; bw = 10 / bays; door = r.integers(0, bays)
        for b in range(bays):
            cx = (b + .5) * bw; ww, hh = (1.15, 1.5) if (k + f) % 3 else (.95, 1.75); sill = y + fl - .95; a = R(cx - ww / 2, sill - hh, cx + ww / 2, sill); im[R(cx - ww / 2 - .13, sill - hh - .13, cx + ww / 2 + .13, sill + .10)] *= .72 if k % 2 else 1.25; wi, we = window(int(r.integers(0, 8)) if r.random() < .55 else int(r.choice([3, 5, 7]))); H, Wd = a[0].stop - a[0].start, a[1].stop - a[1].start; im[a] = cv2.resize(wi, (Wd, H), interpolation=cv2.INTER_AREA); em[a] = cv2.resize(we, (Wd, H), interpolation=cv2.INTER_AREA)
            if r.random() < .6:   # a ledge, and its shadow on the glass
                im[R(cx - ww / 2 - .22, sill - hh - .30, cx + ww / 2 + .22, sill - hh - .17)] = np.array(base[1]) * 1.15; shade(cx - ww / 2 - .22, sill - hh - .17, cx + ww / 2 + .22, sill - hh + .55, .35)
            if r.random() < .30: q = R(cx + ww / 2 + .15, sill - .55, cx + ww / 2 + .85, sill); im[q] = np.array([.50, .50, .48]); im[R(cx + ww / 2 + .30, sill - .48, cx + ww / 2 + .72, sill - .08)] = .16; shade(cx + ww / 2 + .15, sill, cx + ww / 2 + .85, sill + .5, .5)
        if r.random() < .55:   # a balcony along the floor
            x0 = r.choice([0, bw]) ; x1 = min(10, x0 + bw * r.integers(1, bays)); c = np.array([[.20, .30, .28], [.30, .19, .12], [.42, .40, .36]][r.integers(0, 3)]); top, bot = y + fl - 1.08, y + fl - .10; q = R(x0, top, x1, bot); im[q] = im[q] * .45; em[q] *= .25
            for p in np.arange(x0, x1, .16): im[R(p, top, p + .05, bot)] = c
            im[R(x0, top - .06, x1, top + .04)] = c * 1.2; im[R(x0, bot - .02, x1, bot + .16)] = np.array([.40, .38, .34]); shade(x0, bot + .16, x1, bot + 1.0, .4); shade(x0, y + .2, x1, y + 1.3, .6)
    for x in r.uniform(.3, 9.7, 2): im[:, int(x * M):int((x + .09) * M)] = np.array([.24, .24, .22])
    g = fit(rd('concrete_wall_003_diff'), n).mean(2); im = im * sh[..., None] * (.62 + .55 * g[..., None]); run = runs(r, n, 3, 90); run = (run - run.min()) / np.ptp(run); im *= (.70 + .42 * run)[..., None]; return fit(im, 512), fit(em, 256)
if want('city'): H = [house(k) for k in range(8)]; w('city', np.vstack([np.hstack([a[0] for a in H[:4]]), np.hstack([a[0] for a in H[4:]])]), 82); w('city_e', np.vstack([np.hstack([a[1] for a in H[:4]]), np.hstack([a[1] for a in H[4:]])]), 82)
# ---- a big city by night: eight fronts of 16 x 16 m, five floors each
def tower(k, n=1024):
    M = n / 16; r = np.random.default_rng(90 + k); src, col = [('red_brick_032k_diff', (.20, .115, .09)), ('concrete_wall_008_diff', (.30, .275, .235)), (None, (.035, .05, .065)), ('concrete_wall_008_diff', (.215, .21, .205)), ('red_brick_032k_diff', (.13, .085, .075)), ('painted_plaster_wall_diff', (.36, .34, .30)), ('concrete_wall_006_diff', (.17, .17, .18)), ('concrete_wall_008_diff', (.25, .215, .17))][k]
    if src: t = fit(even(rd(src)), n // (8 if 'brick' in src else 4)); im = tone(np.tile(t, (n // t.shape[0], n // t.shape[1], 1)), col, .8)
    else: im = np.ones((n, n, 3), 'f4') * np.array(col, 'f4')
    em = np.zeros_like(im); R = lambda a, b, c, d: (slice(int(max(0, b) * M), int(min(16, d) * M)), slice(int(max(0, a) * M), int(min(16, c) * M))); fh = 3.2
    def glass(a, b, c, d, p):
        s = R(a, b, c, d); h, w_ = s[0].stop - s[0].start, s[1].stop - s[1].start; y = np.linspace(0, 1, h)[:, None]; sky = np.array([.05, .06, .085]) * (1.3 - y)[..., None]; im[s] = np.broadcast_to(sky, (h, w_, 3)) * r.uniform(.6, 1.2)
        if r.random() < p:
            c_ = np.array([[1, .72, .42], [1, .80, .55], [.80, .90, 1.], [1, .62, .32], [.95, .88, .72]][r.integers(0, 5)]) * r.uniform(.25, .85); g = (.55 + .6 * np.exp(-((y - .15) / .35) ** 2)) * np.ones((h, w_)); blind = r.random(); g = g * np.where(y < blind * .8, .55 if r.random() < .6 else 1, 1); x = np.linspace(0, 1, w_)[None]
            if r.random() < .5: q0 = r.uniform(.1, .7); g = g * np.where((y > r.uniform(.45, .7)) & (x > q0) & (x < q0 + r.uniform(.15, .35)), .25, 1)
            em[s] = g[..., None] * c_
    def frame(a, b, c, d, w_, col_):
        for q in ((a - w_, b - w_, c + w_, b), (a - w_, d, c + w_, d + w_), (a - w_, b, a, d), (c, b, c + w_, d)): im[R(*q)] = np.array(col_)
    def dark(a, b, c, d, f): s = R(a, b, c, d); im[s] = im[s] * f
    for f in range(5):
        y = f * fh
        if k in (0, 4, 5):
            m = 5 if k != 5 else 6; bw = 16 / m
            for i in range(m): cx = (i + .5) * bw; ww = .62 if k != 5 else .8; glass(cx - ww, y + .75, cx + ww, y + 2.5, .38); frame(cx - ww, y + .75, cx + ww, y + 2.5, .07, np.array(col) * .45); im[R(cx - ww - .15, y + 2.5, cx + ww + .15, y + 2.66)] = np.array([.34, .32, .29]); im[R(cx - ww - .1, y + .5, cx + ww + .1, y + .72)] = np.array([.30, .27, .24]) if k == 0 else np.array(col) * 1.3; im[R(cx - .03, y + .75, cx + .03, y + 2.5)] *= .4; em[R(cx - .03, y + .75, cx + .03, y + 2.5)] = 0; im[R(cx - ww, y + 1.6, cx + ww, y + 1.67)] = np.array(col) * .5; em[R(cx - ww, y + 1.6, cx + ww, y + 1.67)] = 0; dark(cx - ww - .15, y + 2.66, cx + ww + .15, y + 2.95, .7)
            if k == 4:   # fire escape
                x0 = 6.6; im[R(x0, y + 2.7, x0 + 5.6, y + 2.82)] = .03; em[R(x0, y + 2.7, x0 + 5.6, y + 2.82)] = 0
                for p in np.arange(x0, x0 + 5.6, .2): im[R(p, y + 1.75, p + .04, y + 2.7)] = .03; em[R(p, y + 1.75, p + .04, y + 2.7)] *= .1
                for q in np.linspace(0, 1, 60): im[R(x0 + .8 + q * 3.4, y + 2.7 - q * 2.9, x0 + 1.0 + q * 3.4, y + 2.8 - q * 2.9)] = .03
        elif k in (1, 7):
            m = 8 if k == 7 else 6; bw = 16 / m
            for i in range(m): cx = (i + .5) * bw; ww = bw * .28; glass(cx - ww, y + .45, cx + ww, y + 2.45, .42); dark(cx - ww, y + .45, cx + ww, y + .62, .4); im[R(cx - ww, y + 2.45, cx + ww, y + 3.2)] *= .62 if k == 7 else .8
            for i in range(m + 1): x = i * bw; im[R(x - bw * .13, y, x + bw * .13, y + fh)] *= 1.3; dark(x + bw * .13, y, x + bw * .2, y + fh, .6)
        elif k == 2:
            for i in range(10): glass(i * 1.6 + .04, y + .05, i * 1.6 + 1.56, y + 2.5, .34 if (f * 3 + i // 3) % 4 else .8); im[R(i * 1.6 + .04, y + 2.55, i * 1.6 + 1.56, y + 3.15)] = np.array([.045, .06, .075])
        elif k == 3:
            for i in range(5): glass(i * 3.2 + .45, y + .6, i * 3.2 + 2.75, y + 2.55, .45); dark(i * 3.2 + .45, y + .6, i * 3.2 + 2.75, y + .95, .35); em[R(i * 3.2 + 1.55, y + .6, i * 3.2 + 1.65, y + 2.55)] = 0; im[R(i * 3.2 + 1.55, y + .6, i * 3.2 + 1.65, y + 2.55)] = .08
        else:
            lit = r.random() < .45
            for i in range(12): glass(i * 1.334 + .03, y + .8, i * 1.334 + 1.30, y + 2.4, .75 if lit else .12)
            dark(0, y + 2.4, 16, y + 2.7, .7)
    g = fit(rd('concrete_wall_003_diff'), n).mean(2); im *= (.72 + .5 * g)[..., None]; return fit(im, 512), fit(em, 256)
if want('tower'): H = [tower(k) for k in range(8)]; w('tower', np.vstack([np.hstack([a[0] for a in H[:4]]), np.hstack([a[0] for a in H[4:]])]), 82); w('tower_e', np.vstack([np.hstack([a[1] for a in H[:4]]), np.hstack([a[1] for a in H[4:]])]), 84)
if want('ashlar'): material('ashlar', tone(even(rd('marble_01_diff')) * (.55 + .45 * lum(even(rd('dirty_concrete2k_diff'))) / .55), (.47, .395, .31), .8, 1.5), 'marble_01_nor', 'marble_01_arm', 1024, 1024)
# ---- the fighting floor, 16 m across: sun-baked roof tiles, an old painted star, a worn ring, footmarks
if want('floor'):
    n = 2048; M = 16.; t = fit(tone(even(rd('grey_tiles_diff')), (.45, .35, .285), .72, 1.5), n // 4); t = np.tile(t, (4, 4, 1)); nr = np.tile(fit(rd('grey_tiles_nor'), n // 4), (4, 4, 1)); ar = np.tile(fit(rd('grey_tiles_arm'), n // 4), (4, 4, 1)); yy, xx = (np.mgrid[0:n, 0:n].astype('f4') + .5) / n * M - M / 2; rr = np.hypot(xx, yy); an = np.arctan2(yy, xx)
    d = fit(lum(rd('dirty_concrete2k_diff')), n); c = fit(lum(rd('concrete_wall_003_diff')), n); pc = fit(lum(rd('painted_concrete_diff')), n); pc = (pc - pc.min()) / np.ptp(pc); nz = lambda a: (a - np.percentile(a, 2)) / (np.percentile(a, 98) - np.percentile(a, 2)); wear = np.clip(nz(pc) * .55 + nz(c) * .45, 0, 1)
    tile = rng.random((32, 32)).astype('f4'); idx = np.clip(((yy + 8) * 2).astype(int), 0, 31), np.clip(((xx + 8) * 2).astype(int), 0, 31); col = t * (.91 + .17 * tile[idx])[..., None]
    sq = lambda a, r: np.maximum(np.abs(xx * np.cos(a) + yy * np.sin(a)), np.abs(-xx * np.sin(a) + yy * np.cos(a))) - r; line = lambda f, wd: np.clip((wd / 2 - np.abs(f)) / .012 + .5, 0, 1); star = np.minimum(sq(0, 2.35), sq(np.pi / 4, 2.35)); inner = np.minimum(sq(0, 1.55), sq(np.pi / 4, 1.55)); paint = np.zeros((n, n, 3), 'f4'); al = np.zeros((n, n), 'f4')
    def put(m, c_): m_ = m[..., None]; paint[:] = paint * (1 - m_) + np.array(c_, 'f4') * m_; al[:] = np.maximum(al, m)
    put(np.clip(-star / .012 + .5, 0, 1) * np.clip(inner / .012 + .5, 0, 1), (.52, .47, .38)); put(np.clip(-inner / .012 + .5, 0, 1), (.13, .25, .27)); put(line(star, .10), (.60, .54, .43)); put(line(inner, .08), (.60, .54, .43)); put(line(rr - .62, .09), (.60, .54, .43)); put(line(rr - 7.25, .22), (.60, .55, .46)); put(line(rr - 6.92, .06), (.46, .17, .12)); petal = np.clip((.62 - rr) / .01, 0, 1) * (np.cos(an * 8) > .2); put(petal, (.50, .22, .14))
    keep = al * np.clip((wear - .30) / .25, 0, 1) * np.clip(1.15 - .42 * np.exp(-((rr - 1.5) / 2.2) ** 2), 0, 1) * .88; grout = np.clip(1 - np.minimum(np.abs((xx * 2 + .5) % 1 - .5), np.abs((yy * 2 + .5) % 1 - .5)) / .02, 0, 1); keep *= 1 - .8 * grout; col = col * (1 - keep[..., None]) + paint * (.72 + .5 * d[..., None]) * keep[..., None]; col *= (1 - .45 * grout)[..., None]; dust = np.clip(nz(c[..., None]) if c.ndim == 2 else nz(c), 0, 1); dust = dust[..., 0] if dust.ndim == 3 else dust; d0 = d if d.ndim == 2 else d[..., 0]
    col *= (.66 + .42 * nz(d0).clip(0, 1))[..., None]; edge = np.clip((rr - 5.5) / 2.5, 0, 1); col = col * (1 - .22 * edge[..., None]) ; w('floor', col, 84); w('floor_n', cv2.resize(nr, (1024, 1024), interpolation=cv2.INTER_AREA), 88); w('floor_orm', cv2.resize(np.dstack([ar[..., 0] * (1 - .4 * grout), np.clip(.62 + .28 * nz(d0).clip(0, 1) + .08 * keep, 0, 1), np.zeros_like(rr)]).astype('f4'), (1024, 1024), interpolation=cv2.INTER_AREA), 84)
