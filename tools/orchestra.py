"""Sampled players and a small mixing desk. Recorded instruments, all CC0: Versilian VSCO 2 Community Edition (strings, brass, timpani, organ, harp, percussion),
Karoryfer Big Rusty Drums, Black And Green Guitars and Growlybass. A few solo colours (choir, sitar, shanai, shakuhachi, oud) are FluidR3 GM (CC BY 3.0)."""
import os, re, glob, json, base64, subprocess, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
SR = 44100; ROOT = os.environ.get("INST", "/home/claude/dl/inst/s") + "/"; GM = os.environ.get("GM", "/home/claude/dl/sf"); CACHE = "/tmp/orch"; os.makedirs(CACHE, exist_ok=True); rng = np.random.default_rng(11)
NN = {"c": 0, "db": 1, "c#": 1, "d": 2, "eb": 3, "d#": 3, "e": 4, "f": 5, "gb": 6, "f#": 6, "g": 7, "ab": 8, "g#": 8, "a": 9, "bb": 10, "a#": 10, "b": 11}
sos = lambda t, f, n=2: butter(n, f, t, fs=SR, output="sos"); hp = lambda x, f, n=2: sosfilt(sos("high", f, n), x, axis=0); lp = lambda x, f, n=2: sosfilt(sos("low", f, n), x, axis=0); bp = lambda x, a, b: sosfilt(sos("band", [a, b]), x, axis=0)
db = lambda g: 10 ** (g / 20)
def load(f):
    x, r = sf.read(f, always_2d=True, dtype="float32"); x = x[:, :2] if x.shape[1] > 1 else np.repeat(x, 2, 1); x = resample_poly(x, SR, r, axis=0) if r != SR else x; a = np.abs(x).max(1); i = int(np.argmax(a > a.max() * .02)); i = max(0, i - 60); return x[i:].astype("f4")
def f0(x):
    y = x.mean(1); n = 16384; a = int(np.argmax(np.abs(y))) + 1500; w = y[a:a + n] if len(y) > a + n else y[:n]; w = np.pad(w, (0, n - len(w))) * np.hanning(n); c = np.fft.irfft(np.abs(np.fft.rfft(w, 2 * n)) ** 2)[:1500]; c = c / (c[0] + 1e-9); k = np.arange(1500); lo = 22; d = np.where(c[lo:] > .88 * c[lo:].max())[0]; return SR / (lo + (d[0] if len(d) else 0) + 0.0)
BANK = dict(
  vcs="VSCO-2-CE/Strings/Cello Section/susvib/*", vcsT="VSCO-2-CE/Strings/Cello Section/trem/*", vcsS="VSCO-2-CE/Strings/Cello Section/spic/*", vla="VSCO-2-CE/Strings/Viola Section/susvib/*", vlaT="VSCO-2-CE/Strings/Viola Section/trem/*", vlaS="VSCO-2-CE/Strings/Viola Section/spic/*",
  vln="VSCO-2-CE/Strings/Violin Section/susVib/*", vlnT="VSCO-2-CE/Strings/Violin Section/Trem/*", vlnS="VSCO-2-CE/Strings/Violin Section/Spic/*", cb="VSCO-2-CE/Strings/Solo Contrabass/SusVib/*", cbS="VSCO-2-CE/Strings/Solo Contrabass/Spic/*", solo="VSCO-2-CE/Strings/Solo Violin/Arco Vib/*",
  horn="VSCO-2-CE/Brass/F Horn/sus/*", hornS="VSCO-2-CE/Brass/F Horn/stac/*", tbn="VSCO-2-CE/Brass/Tenor Trombone/sus/*", tbnS="VSCO-2-CE/Brass/Tenor Trombone/stac/*", tuba="VSCO-2-CE/Brass/Tuba/sus/*", tubaS="VSCO-2-CE/Brass/Tuba/stac/*", tpt="VSCO-2-CE/Brass/Trumpet/sus/*", tptS="VSCO-2-CE/Brass/Trumpet/stac/*",
  organ="VSCO-2-CE/Keys/Organ/Loud/*", harp="VSCO-2-CE/Strings/Harp/*", gB="karoryfer.black-and-green-guitars/Samples/black/ord/*", gG="karoryfer.black-and-green-guitars/Samples/green/ord/*", mB="karoryfer.black-and-green-guitars/Samples/black/stac/*", mG="karoryfer.black-and-green-guitars/Samples/green/stac/*", bass="karoryfer.growlybass/sustain/*", bassS="karoryfer.growlybass/staccato/*")
RAN = dict(vcs=(36, 67), vcsT=(36, 67), vcsS=(36, 67), vla=(48, 79), vlaT=(48, 79), vlaS=(48, 79), vln=(55, 93), vlnT=(55, 93), vlnS=(55, 93), cb=(28, 55), cbS=(28, 55), solo=(55, 96), horn=(33, 72), hornS=(33, 72), tbn=(38, 72), tbnS=(38, 72), tuba=(25, 58), tubaS=(25, 58), tpt=(52, 84), tptS=(52, 84), organ=(24, 96), harp=(24, 100), gB=(36, 84), gG=(36, 84), mB=(36, 84), mG=(36, 84), bass=(24, 67), bassS=(24, 67))
def index(inst):
    fn = f"{CACHE}/{inst}.json"
    if os.path.exists(fn): return json.load(open(fn))
    out = []
    for f in sorted(glob.glob(glob.escape(ROOT) + BANK[inst])):
        m = re.search(r"(?:^|[_ ])([A-Ga-g][b#]?)-?(\d)(?=[_.])", os.path.basename(f))
        if not m: continue
        pc = NN[m[1].lower()]; x = load(f)
        if len(x) < 3000: continue
        d = 69 + 12 * np.log2(f0(x) / 440); lo, hi = RAN[inst]; c = [k for k in range(pc, 120, 12) if lo <= k <= hi]
        if not c: continue
        midi = min(c, key=lambda k: abs(k - d)); out.append([midi, f, float(np.sqrt((x[:SR] ** 2).mean())), int(m[2]), round(float(d), 1)])
    # one library names its octaves one way throughout: take the offset most files agree on
    if out: off = int(np.median([round((m - (12 * (o + 1) + m % 12)) / 12) for m, _, _, o, _ in out])); out = [[12 * (o + 1 + off) + m % 12, f, r, o, d] for m, f, r, o, d in out]
    json.dump(out, open(fn, "w")); return out
raw, IDX = {}, {}
def player(inst, m, rr=[0]):
    ix = IDX.setdefault(inst, index(inst)); best = min(abs(e[0] - m) for e in ix); c = [e for e in ix if abs(e[0] - m) == best]; rr[0] += 1; e = c[rr[0] % len(c)]; k = (e[1], m - e[0])
    if k not in raw:
        x = load(e[1])[:int(7 * SR)]; r = 2 ** ((m - e[0]) / 12)
        if m != e[0]: t = np.arange(0, len(x) - 1, r); i = t.astype(int); fr = (t - i)[:, None]; x = x[i] * (1 - fr) + x[i + 1] * fr
        raw[k] = (x / (np.sqrt((x[:int(.6 * SR)] ** 2).mean()) + 1e-6) * .10).astype("f4")
    return raw[k]
gmb = {}
NM = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
def gm(inst, m):
    if (inst, m) not in raw:
        if inst not in gmb: gmb[inst] = dict(re.findall(r'"([A-G]b?\d)":\s*"data:audio/mp3;base64,([^"]+)"', open(f"{GM}/{inst}.js").read()))
        p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], input=base64.b64decode(gmb[inst][f"{NM[m % 12]}{m // 12 - 1}"]), capture_output=True); x = np.frombuffer(p.stdout, "<f4").reshape(-1, 2); i = np.argmax(np.abs(x).max(1) > .003); x = x[i:]; raw[inst, m] = (x / (np.sqrt((x[:int(.6 * SR)] ** 2).mean()) + 1e-6) * .10).astype("f4")
    return raw[inst, m]
def kit(name, *globs):
    if name not in raw:
        out = []; G_ = [sorted(glob.glob(f"{ROOT}karoryfer.big-rusty-drums/Samples/{g}")) for g, _ in globs]
        for i in range(len(G_[0])):
            y = np.zeros((int(3.2 * SR), 2), "f4")
            for (g, v), L in zip(globs, G_): q = os.path.basename(G_[0][i]); f = next((z for z in L if os.path.basename(z) == q), L[i % len(L)]); x, r = sf.read(f, always_2d=True, dtype="float32"); x = np.repeat(x, 2, 1) if x.shape[1] == 1 else x; x = resample_poly(x, SR, r, axis=0) if r != SR else x; x = x[:len(y)]; y[:len(x)] += x * v
            a = np.abs(y).max(1); s = max(0, int(np.argmax(a > a.max() * .05)) - 40); out.append((y[s:] / a.max()).astype("f4"))
        raw[name] = out
    return raw[name]
KIT = dict(kick=[("kick_24/kick/kick/*vl[1-9]*", 1), ("kick_24/kick/oh/*", .5)], snare=[("snare_14/center/top/*vl[789]*", 1), ("snare_14/center/oh/*", 1.1)], hat=[("hihat_14/tc/cl/*", 1)], open=[("hihat_14/open/cl/*", 1)], crash=[("crash_17/cr/oh/*", 1)], china=[("china_18/cn/oh/*", 1)], ride=[("ride_22/bl/oh/*", 1)], tom1=[("tom_14/center/cl/*", 1), ("tom_14/center/oh/*", .8)], tom2=[("tom_18/center/cl/*", 1), ("tom_18/center/oh/*", .8)], tom3=[("tom_22/center/cl/*", 1), ("tom_22/center/oh/*", .8)])
def orchdrum(kind):
    if kind not in raw: L = sorted(glob.glob(glob.escape(ROOT) + "VSCO-2-CE/Percussion/" + kind)); raw[kind] = [(lambda x: (x / np.abs(x).max()).astype("f4"))(load(f)[:int(4 * SR)]) for f in L]
    return raw[kind]
def reverb(sec, dark=5200, pre=.018, seed=1):
    r = np.random.default_rng(seed); n = int(sec * SR); t = np.arange(n) / SR; w = r.standard_normal((n, 2)); hi = lp(w, dark) * np.exp(-t / sec * 5.2)[:, None]; low = lp(w, 700) * np.exp(-t / sec * 3.6)[:, None] * .9; ir = hp(hi + low, 130); k = int(.09 * SR); ir[:k] *= np.linspace(.15, 1, k)[:, None]
    for d, g in ((.011, .9), (.019, .7), (.027, .6), (.041, .5), (.057, .4)): i = int(d * SR); ir[i] += g * np.array([1, .7]) * 3; ir[i + 160] += g * np.array([.7, 1]) * 3
    ir = np.pad(ir, ((int(pre * SR), 0), (0, 0))); return ir / np.sqrt((ir ** 2).sum(0))
HALL, ROOM = reverb(3.0), reverb(.7, 7000, .004, 2)
wet = lambda x, ir: np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)
def comp(x, thr=-18, ratio=4, att=.004, rel=.12, makeup=0, key=None):
    """A bus compressor: envelope on 1 ms blocks, gain smoothed back to samples."""
    k = x if key is None else key; b = 44; n = len(k) // b + 1; e = np.pad(np.abs(k).max(1), (0, n * b - len(k))).reshape(n, b).max(1); L = 20 * np.log10(e + 1e-6); g = np.minimum(0, (thr - L) * (1 - 1 / ratio)); o = np.zeros(n); s = 0; a, r = np.exp(-b / SR / att), np.exp(-b / SR / rel)
    for i in range(n): c = a if g[i] < s else r; s = c * s + (1 - c) * g[i]; o[i] = s
    G = np.interp(np.arange(len(x)), np.arange(n) * b, o); return x * db(G + makeup)[:, None]
def amp(x, drive=26, tone=4600):
    """Tube preamp and a closed 4x12 cabinet, for guitars recorded straight from the pickup."""
    y = hp(x, 95) + bp(x, 600, 1900) * .9; y = np.tanh(y * drive); y = hp(y, 120); y = np.tanh(y * 3.2 + .16) - np.tanh(.16); y = lp(y, tone, 4); y = hp(y, 78, 2); y = y + bp(y, 1900, 3400) * .55 - bp(y, 380, 620) * .35; return y / (np.sqrt((y ** 2).mean()) + 1e-6) * .10
class Song:
    """Every bus is written dry, then mixed. Tails past the end are folded back so a loop has no seam."""
    def __init__(s, bpm, bars, beats=4, tail=5): s.b = 60 / bpm; s.beats = beats; s.L = int(round(bars * beats * s.b * SR)); s.N = s.L + tail * SR; s.bus = {}; s.fold = True
    def _b(s, k): return s.bus.setdefault(k, np.zeros((s.N, 2), "f4"))
    def put(s, bus, x, beat, g=1., pan=0.):
        i = int(round(beat * s.b * SR)); y = s._b(bus)
        if i < 0: x = x[-i:]; i = 0
        n = min(len(x), s.N - i)
        if n > 0: y[i:i + n] += x[:n] * (g * np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.414).astype("f4")
    def n(s, bus, inst, m, beat, dur, v=1., pan=0., att=0., rel=.12, hum=.006):
        x = player(inst, m) if inst in BANK else gm(inst, m); k = min(len(x), int((dur * s.b + rel) * SR)); y = x[:k].copy(); r = min(k, int(rel * SR)); y[-r:] *= (np.linspace(1, 0, r) ** 1.4)[:, None].astype("f4")
        if att: a = min(k, int(att * SR)); y[:a] *= np.linspace(0, 1, a)[:, None].astype("f4")
        s.put(bus, y, beat + rng.normal(0, hum) / s.b * (1 if beat > .1 else 0), v * rng.uniform(.93, 1.05), pan)
    def d(s, name, beat, v=1., pan=0., bus="drums"): L = kit(name, *KIT[name]); s.put(bus, L[rng.integers(len(L))], beat, v * rng.uniform(.92, 1.04), pan)
    def o(s, kind, beat, v=1., pan=0., bus="perc"): L = orchdrum(kind); s.put(bus, L[rng.integers(len(L))], beat, v * rng.uniform(.94, 1.04), pan)
    def g(s, m, beat, dur, v=1., mute=False, fifth=True):
        for bus, a, b, p in (("gL", "mB", "gB", 0), ("gR", "mG", "gG", 0)):
            for k, w in ((0, 1), (7, .8), (12, .55)) if fifth else ((0, 1),): s.n(bus, a if mute else b, m + k, beat, min(dur, .2 / s.b) if mute else dur, v * w, 0, 0, .03 if mute else .06, .004)
    def loop(s, x):
        if not s.fold: return x
        y = x[:s.L].copy(); t = x[s.L:]; y[:len(t)] += t[:s.L]; return y
    def mix(s, plan):
        """plan: bus -> dict(v=level dB, hall, room, fx=function, pan). Returns the folded stereo mix."""
        out = np.zeros((s.N, 2)); H = np.zeros_like(out); Rm = np.zeros_like(out)
        for k, p in plan.items():
            if k not in s.bus: continue
            x = s.bus[k].astype(float); x = p["fx"](x) if "fx" in p else x
            if "hard" in p: m = x.mean(1); a = (p["hard"] + 1) * np.pi / 4; x = np.stack([m * np.cos(a), m * np.sin(a)], 1) * 1.414
            x = x * db(p.get("v", 0)); out += x; H += x * p.get("hall", 0); Rm += x * p.get("room", 0)
        return s.loop(out + (wet(H, HALL) if H.any() else 0) + (wet(Rm, ROOM) if Rm.any() else 0))
def drumbus(x): y = comp(x, -14, 4, .012, .09, 2); sm = comp(hp(x, 60), -30, 12, .001, .06, 14); z = y + sm * .28; return np.tanh(z * 1.25) / 1.25
def subhit(sec=1.6, f=46): t = np.arange(int(sec * SR)) / SR; y = np.sin(2 * np.pi * (f * t + 34 / 22 * (1 - np.exp(-22 * t)))) * np.exp(-t / (sec * .28)); y = np.tanh(y * 1.8); return np.stack([y, y], 1).astype("f4")
def riser(sec): t = np.arange(int(sec * SR)) / SR; w = np.random.default_rng(4).standard_normal((len(t), 2)); y = bp(w, 500, 7000) * ((t / sec) ** 3)[:, None] + np.stack([np.sin(2 * np.pi * (110 * t + 220 * t ** 3 / sec ** 2 / 3))] * 2, 1) * ((t / sec) ** 2)[:, None] * .3; return (y / np.abs(y).max()).astype("f4")
def reverse(x, sec): k = int(sec * SR); return (x[:k][::-1] * np.linspace(0, 1, k)[:, None]).astype("f4")
def tilt(x, pts=((30, 0), (55, 2.5), (110, 2), (240, -1), (420, -3), (900, -2), (1800, 0), (3500, 2.5), (7000, 5), (11000, 7), (16000, 6))):
    """Final tone: warmth and weight below, less box in the middle, air on top. Done in one circular pass so loops stay seamless."""
    f = np.fft.rfftfreq(len(x), 1 / SR); g = db(np.interp(np.log2(np.maximum(f, 20)), np.log2([p[0] for p in pts]), [p[1] for p in pts])); return np.fft.irfft(np.fft.rfft(x, axis=0) * g[:, None], len(x), axis=0)
def master(layers, lufs=-15.0):
    """Glue, loudness and a limiter worked out on the whole mix, then applied to each layer, so layers can fade in without changing the others."""
    layers = [tilt(x) for x in layers]; full = sum(layers); G = np.ones(len(full)); f2 = comp(full, -16, 2, .02, .2); G *= (np.abs(f2).max(1) + 1e-9) / (np.abs(full).max(1) + 1e-9); k = np.ones(441) / 441; G = np.convolve(np.pad(G, 220, "edge"), k, "valid")[:len(full)]
    L = [x * G[:, None] for x in layers]; full = sum(L); cur = loud(full); g = db(lufs - cur); L = [x * g for x in L]; full = sum(L); pk = np.abs(full).max(1); need = np.minimum(1, .89 / np.maximum(pk, 1e-9)); b = 88; n = len(need) // b + 1; m = np.pad(need, (0, n * b - len(need)), constant_values=1).reshape(n, b).min(1); m = np.minimum.reduce([np.roll(m, i) for i in range(-3, 4)])
    for i in range(1, n): m[i] = min(m[i], m[i - 1] + .012)
    lim = np.interp(np.arange(len(full)), np.arange(n) * b + b / 2, m); return [x * lim[:, None] for x in L]
def loud(x):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128", "-f", "null", "-"], input=np.clip(x, -4, 4).astype("<f4").tobytes(), capture_output=True); return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr.decode())[-1])
