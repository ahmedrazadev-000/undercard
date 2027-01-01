"""Photographed skies (Poly Haven, CC0) + computed landscapes → public/scenery/pano_<place>.webp and sky_<place>.webp.  python3 tools/scenery/pano.py <folder with .hdr> [place…]"""
import cv2, numpy as np, subprocess, sys, os, json
SRC = sys.argv[1]; BIN = '/tmp/pano/pano'; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/scenery'); PRE = os.environ.get('PREVIEW')
# az: where the photograph's sun should stand in the game, in degrees (−90 = straight behind the ring as the camera first sees it)
P = {
 'beach': dict(kind='beach', sky='kloofendal_48d_partly_cloudy_puresky_2k', gain=.62, az=-62, haze=12000, sat=1.3, sun=(3.8,3.4,2.8), amb=(.55,.75,1.05), sy=.62, eye=2.5),
 'snow': dict(kind='snow', sky='table_mountain_2_4k', gain=.62, az=-38, haze=15000, sat=1.0, sun=(3.6,2.9,2.2), amb=(.40,.54,.82), sy=.34, eye=3),
 'desert': dict(kind='desert', sky='belfast_sunset_puresky_2k', gain=.62, az=-135, haze=8500, sat=1.5, tint=(1.5,.95,.55), sun=(3.6,1.9,.85), amb=(.52,.37,.31), sy=.17, eye=2.5),
 'forest': dict(kind='forest', sky='table_mountain_2_4k', gain=.7, az=-62, haze=1100, sat=.9, sun=(4.5,3.8,2.6), amb=(.6,.75,.8), sy=.45, eye=2.5),
 'volcano': dict(kind='volcano', sky='belfast_sunset_puresky_2k', gain=.17, az=-108, haze=14000, sat=.75, tint=(1.5,.62,.42), sun=(1.7,.62,.30), amb=(.55,.24,.19), sy=.30, eye=2.5, hazek=.42),
 'lahore': dict(kind='none', sky='belfast_sunset_puresky_2k', gain=.150, az=-48, sat=1.0, tint=(1.10,.97,.96)),
 'temple': dict(kind='none', sky='kloppenheim_06_puresky_2k', gain=.15, az=-112, sat=.75, tint=(.80,1.02,1.02)),
 'dojo': dict(kind='none', sky='kloppenheim_02_puresky_2k', gain=.050, az=-62, sat=.9, tint=(.62,.84,1.45)),
 'jungle': dict(kind='none', sky='kloofendal_48d_partly_cloudy_puresky_2k', gain=.60, az=20, sat=1.15),
 'palace': dict(kind='none', sky='belfast_sunset_puresky_2k', gain=.50, az=-150, sat=1.15, tint=(1.16,.98,.90)),
 'ruin': dict(kind='none', sky='kloofendal_48d_partly_cloudy_puresky_2k', gain=.24, az=-100, sat=.22, tint=(1.28,.96,.70)),
 'newyork': dict(kind='none', sky='kloppenheim_06_puresky_2k', gain=.034, az=60, sat=.6, tint=(1.0,.86,.92)),
}
def enc(x): x = np.clip(x, 0, None); return np.sqrt(x / (1 + x))
for n in (sys.argv[2:] or P):
    o = P[n]; s = cv2.imread(f"{SRC}/{o['sky']}.hdr", -1)[:, :, ::-1].astype('f4'); h, w = s.shape[:2]; up = s[: h // 2]
    lum = up.mean(2); b = cv2.GaussianBlur(lum, (0, 0), 3); sy_, sx_ = np.unravel_index(np.argmax(b), b.shape); med = float(np.median(lum[h // 6:])); az0 = (sx_ + .5) / w * 360; rot = az0 - (o['az'] % 360)
    s = s * (o['gain'] * .62 / med); g = s.mean(2, keepdims=True); s = np.clip(g + (s - g) * o['sat'], 0, None) * np.array(o.get('tint', (1, 1, 1)), 'f4'); s = np.minimum(s, 14)
    if n == 'snow' or n == 'forest':  # the photograph's own hills reach a little over the horizon: carry the sky down over them
        k = int(h * (.5 - 2.2 / 180)); s[k:] = cv2.GaussianBlur(s[k - 2:k + 1].mean(0, keepdims=True), (0, 0), 12)
    if n in ('newyork',): yy = (np.arange(h) / h - .5)[:, None, None]; s += np.array((.30, .13, .07), 'f4') * np.exp(yy * 14) * .55 * (yy < 0)
    s.astype('f4').tofile('/tmp/pano/sky.f32'); W, R = (2048, 384) if PRE else (8192, 1536); a = np.radians(o['az']); el = o.get('sy', .3); c = np.sqrt(1 - el * el)
    kv = dict(w=W, h=R, rot=rot, sx=c * np.cos(a), sy=el, sz=c * np.sin(a), haze=o.get('haze', 9000), eye=o.get('eye', 3), hazek=o.get('hazek', 1)); kv.update(zip(('sr', 'sg', 'sb'), o.get('sun', (1, 1, 1)))); kv.update(zip(('ar', 'ag', 'ab'), o.get('amb', (1, 1, 1))))
    subprocess.run([BIN, o['kind'], '/tmp/pano/sky.f32', str(w), str(h), '/tmp/pano/out.f32'] + [f'{k}={v}' for k, v in kv.items()], check=True); p = np.fromfile('/tmp/pano/out.f32', 'f4').reshape(R, W, 3)
    rim = np.fromfile('/tmp/pano/rim.f32', 'f4').reshape(512, -1).max(1); RIM = '/tmp/pano/rims.json'; J = json.load(open(RIM)) if os.path.exists(RIM) else {}; J[n] = ''.join(chr(48 + int(np.clip(v * 2 + 1, 0, 70))) for v in rim); json.dump(J, open(RIM, 'w'))
    if n == 'volcano':  # ash rising from the crater, lit from below
        yy, xx = np.mgrid[0:R // 4, 0:W // 4].astype('f4'); el_ = 63.5 - yy * 4 * 360 / W; az_ = xx * 4 * 360 / W; ca = (np.degrees(np.arctan2(-5400, -1750))) % 360; t = np.clip((el_ - 18.2) / 42, 0, 1); cen = ca + 26 * t ** 1.4; wid = 2.4 + 17 * t ** .75; rng = np.random.default_rng(4); f = np.zeros_like(xx)
        for q in range(8): z = rng.random((4 * 2 ** q + 3, 20 * 2 ** q + 3)).astype('f4'); f += cv2.resize(z, (xx.shape[1], xx.shape[0]), interpolation=cv2.INTER_CUBIC) * .55 ** q
        f /= sum(.55 ** q for q in range(8)); d = np.abs(((az_ - cen + 180) % 360) - 180) / wid + (f - .5) * (1.0 + 5 * t); m = np.clip(1.45 - d, 0, 1) ** .8 * np.clip((el_ - 17.8 + (f - .5) * 3) / 2.2, 0, 1); lit = np.exp(-(el_ - 18) / 5); C = np.stack([.055 + 2.3 * lit * (.35 + f), .034 + .50 * lit * (.35 + f), .032 + .08 * lit], 2) * (.45 + 1.1 * f)[..., None]; m = cv2.resize(m, (W, R))[..., None]; p = p * (1 - m * .93) + cv2.resize(C.astype('f4'), (W, R)) * m * .93
    img = np.clip(enc(p) * 255 + .5, 0, 255).astype('u1'); os.makedirs(OUT, exist_ok=True)
    if PRE: cv2.imwrite(f'/tmp/pano/{n}.png', img[:, :, ::-1]); continue
    # the whole dome at low resolution, for straight up and for reflections; same turn as the strip
    d = cv2.resize(np.roll(s, -int(round(rot / 360 * w)), 1), (2048, 1024), interpolation=cv2.INTER_AREA); e = cv2.resize(p, (2048, R * 2048 // W), interpolation=cv2.INTER_AREA); y0 = int(round((90 - 63.5) / 180 * 1024)); d[y0:y0 + e.shape[0]] = e; di = np.clip(enc(d) * 255 + .5, 0, 255).astype('u1')
    from PIL import Image
    Image.fromarray(img).save(f'{OUT}/pano_{n}.webp', quality=90, method=6); Image.fromarray(di).save(f'{OUT}/sky_{n}.webp', quality=84, method=6); print(n, os.path.getsize(f'{OUT}/pano_{n}.webp') // 1000, 'KB', os.path.getsize(f'{OUT}/sky_{n}.webp') // 1000, 'KB')

R_ = json.load(open('/tmp/pano/rims.json')); open(os.path.join(OUT, '../../src/arenas/rims.ts'), 'w').write('/** How high the land reaches around each far view, in half degrees from character 48 up, 512 steps. Clouds above it drift, the land stays. Written by tools/scenery/pano.py */\nexport const RIMS: Record<string, string> = ' + json.dumps(R_) + ';\n')
