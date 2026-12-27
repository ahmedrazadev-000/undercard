"""The boss is not a man any more. Roars and growls built from CC0 human cries slowed, dropped and torn; his heavy footstep; and his whole voice pushed lower with a growl under it.
usage: python monster.py sfx | voice"""
import sys, os, json, subprocess, numpy as np; from scipy.signal import butter, sosfilt, resample_poly
H = os.path.dirname(os.path.abspath(__file__)); CRY, OUT = H + "/../assets-src/cries", H + "/../public/audio"; SR = 44100; r = np.random.default_rng(7)
def rd(f, af=None): return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, *(["-af", af] if af else []), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, "<f4").astype("f8")
def wr(f, x, br): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", br, f], input=x.astype("<f4").tobytes(), check=True)
bp = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x); lp = lambda x, f: sosfilt(butter(3, f, fs=SR, output="sos"), x); hp = lambda x, f: sosfilt(butter(2, f, "high", fs=SR, output="sos"), x)
def fit(x, n): x = x[:n]; return np.r_[x, np.zeros(n - len(x))]
def smooth(n, k): v = r.normal(0, 1, n // k + 4); return np.interp(np.arange(n) / k, np.arange(len(v)), v)
def roar(sec, srcs, env, deep=1.0):
    n = int(sec * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for f, pit, g in srcs:
        d = len(rd(f"{CRY}/{f}.mp3")) / SR; s = rd(f"{CRY}/{f}.mp3", f"silenceremove=start_periods=1:start_threshold=-38dB,rubberband=tempo={d / sec * .92:.4f}:pitch={pit * deep:.4f}:formant=shifted:transients=smooth"); s = fit(s, n); loud = np.sqrt(lp(s * s, 9).clip(1e-7)); y += g * s / (loud + .04) * .25      # evened out: a roar is held, a cry is not
    e = np.interp(t / sec, *zip(*env)); jit = 1 + .10 * smooth(n, 900); ph = np.cumsum(2 * np.pi * 31 * jit * (1 + .25 * e) / SR); tear = (.5 + .5 * np.sin(ph)) ** 1.6      # the vocal folds of something large flap about thirty times a second
    y = y * (.35 + .85 * tear); breath = r.normal(0, 1, n); breath = bp(breath, 260, 900) * .55 + bp(breath, 1200, 2600) * .22; sub = np.sin(np.cumsum(2 * np.pi * (46 + 10 * e) * jit / SR)) * .32
    y = (y + breath * (.3 + .7 * tear) * .42 + sub) * e; y = np.tanh(y * 2.3); y = bp(y, 38, 5200) + .5 * bp(y, 60, 240); out = y.copy()
    for d, g in ((.047, .30), (.091, .22), (.163, .15), (.27, .10)): k = int(d * SR); out[k:] += lp(y, 1900)[:-k] * g
    f = int(.05 * SR); out[-f:] *= np.linspace(1, 0, f); return out / np.abs(out).max() * .92
def step(big):
    n = int(.55 * SR); t = np.arange(n) / SR; y = np.sin(2 * np.pi * np.cumsum(38 + 42 * np.exp(-t * 26)) / SR) * np.exp(-t * 11) + lp(r.normal(0, 1, n), 420) * np.exp(-t * 26) * 2.2 + hp(r.normal(0, 1, n), 1500) * np.exp(-t * 60) * .10; return np.tanh(y * 1.7) * big
if sys.argv[1] == "sfx":
    idx = json.load(open(f"{OUT}/sfx.json")); x = rd(f"{OUT}/sfx.mp3"); new = ("roar", "roarfinal", "growl", "giantstep"); end = min([s for k in new if k in idx for s, _ in idx[k]] or [len(x) / SR]); x = x[:int(end * SR)]; out = [x]; t = len(x) / SR
    long = [(0, 0), (.05, .8), (.16, 1), (.62, .9), (.85, .45), (1, 0)]; D, S_, W, N_ = "male_druid_hurt_1", "male_shaman_effort_3", "male_warrior_effort_1", "male_necromancer_hurt_1"
    made = dict(roar=[roar(1.75, [(D, .46, .7), (W, .60, .5)], long), roar(1.5, [(N_, .50, .7), (S_, .42, .6)], long)], roarfinal=[roar(3.6, [(D, .42, .7), (N_, .55, .6), (W, .36, .6)], [(0, 0), (.04, .5), (.10, .75), (.22, 1), (.55, 1), (.75, .7), (.90, .3), (1, 0)])],
        growl=[roar(.75, [(f, p, .7)], [(0, 0), (.12, .8), (.5, 1), (1, 0)]) * .8 for f, p in ((S_, .40), (D, .36), (W, .42), (N_, .38))], giantstep=[step(.9), step(.85), step(.8)])
    for k, L in made.items():
        idx[k] = []
        for y in L: idx[k].append([round(t, 4), round(len(y) / SR, 4)]); g = np.zeros(int(.08 * SR)); out += [y, g]; t += (len(y) + len(g)) / SR
    wr(f"{OUT}/sfx.mp3", np.concatenate(out), "112k"); json.dump(idx, open(f"{OUT}/sfx.json", "w"), separators=(",", ":")); print({k: idx[k] for k in new}, round(t, 1), "s")
else:
    def beast(x):
        """Same length, so every line keeps its place: lower by three semitones with the throat of a bigger body, and the same words growled an octave down underneath."""
        n = len(x); p = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-filter_complex", "[0]asplit[a][b];[a]rubberband=pitch=0.87:formant=shifted[c];[b]rubberband=pitch=0.5:formant=shifted[d];[c][d]amerge=inputs=2", "-f", "f32le", "-ac", "2", "-"], input=x.astype("<f4").tobytes(), capture_output=True, check=True).stdout; z = np.frombuffer(p, "<f4").reshape(-1, 2).astype("f8"); a, b = fit(z[:, 0], n), fit(z[:, 1], n)
        t = np.arange(n) / SR; tear = (.5 + .5 * np.sin(2 * np.pi * 34 * t + 2 * smooth(n, 3000))) ** 1.4; y = a + np.tanh(lp(b, 1600) * 3.2) * .21 * (.4 + .8 * tear); y = y + .35 * bp(y, 70, 190); y = np.tanh(y * 1.12); return y * (np.sqrt((x ** 2).mean()) / (np.sqrt((y ** 2).mean()) + 1e-9)) * 1.05
    F = f"{OUT}/voice_ahmed.mp3"; wr(F, beast(rd(F)), "96k"); print("voice_ahmed", round(len(rd(F)) / SR, 1))
    st = json.load(open(H + "/../src/story/story.json"))
    def lines(o):
        if isinstance(o, dict):
            if o.get("w") == "ahmed" and isinstance(o.get("v"), int): yield o["v"]
            for v in o.values(): yield from lines(v)
        elif isinstance(o, list):
            for v in o: yield from lines(v)
    jobs = {"opening": st["opening"], **{c["id"]: c for c in (st["chapters"] if isinstance(st["chapters"], list) else st["chapters"].values())}}
    for k, o in jobs.items():
        ids = sorted(set(lines(o))); f = f"{OUT}/story_{k}"
        if not ids or not os.path.exists(f + ".json"): continue
        J = json.load(open(f + ".json"))["clips"]; x = rd(f + ".mp3").copy(); br = "64k"
        for i in ids: a, b = int(J[i][0] * SR), int((J[i][0] + J[i][1]) * SR); y = beast(x[a:b]); e = min(400, (b - a) // 4); w = np.ones(len(y)); w[:e] = np.linspace(0, 1, e); w[-e:] = np.linspace(1, 0, e); x[a:b] = y * w
        size = os.path.getsize(f + ".mp3") * 8 / (len(x) / SR) / 1000; wr(f + ".mp3", x, f"{round(size)}k"); print(k, len(ids), "lines", round(size), "k")
