"""The voices' studio. Speech: Supertonic 3 (code MIT, model OpenRAIL-M), 44.1 kHz, in voices blended from several of its speaker styles, so no real person is copied.
Chain: body size (pitch and throat together) > spectrum matched to loud, close, produced speech plus the character's own colour > weight and grit beside the clean voice > two gentle compressors > de-esser > look-ahead limiter. Nothing is clipped, and nothing shifts in time, because the mouth follows it."""
import os, subprocess, numpy as np, sherpa_onnx as so
from scipy.signal import resample_poly, butter, sosfilt, sosfiltfilt, lfilter, firwin2, fftconvolve
SR = 44100; DL = os.environ.get("DL", "/home/claude/dl"); M = DL + "/sup/sherpa-onnx-supertonic-3-tts-int8-2026-05-11"; W = DL + "/asr/sherpa-onnx-whisper-small.en/small.en-"
RAW = open(M + "/voice.bin", "rb").read(); STY = np.frombuffer(RAW[48:48 + 10 * 50 * 256 * 4], "<f4").reshape(10, 50, 256); DUR = np.frombuffer(RAW[48 + 10 * 50 * 256 * 4:], "<f4").reshape(10, 8, 16); TH = int(os.environ.get("TH", 2))
def ff(x, af, ch=1): return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", af, "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"], input=np.asarray(x, "<f4").tobytes(), capture_output=True, check=True).stdout, "<f4").astype("f8")
def rd(f): return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, "<f4").astype("f8")
def fit(x, n): x = x[:n]; return np.r_[x, np.zeros(n - len(x))]
def singer(mixes, f):
    """One model that speaks with all the blended voices; returns say(index, text, speed, seed)."""
    a = np.stack([sum(w * STY[i] for i, w in m.items()) for m in mixes]); b = np.stack([sum(w * DUR[i] for i, w in m.items()) for m in mixes]); open(f, "wb").write(np.array([len(mixes), 50, 256, len(mixes), 8, 16], "<i8").tobytes() + a.astype("<f4").tobytes() + b.astype("<f4").tobytes())
    T = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=so.OfflineTtsSupertonicModelConfig(duration_predictor=M + "/duration_predictor.int8.onnx", text_encoder=M + "/text_encoder.int8.onnx", vector_estimator=M + "/vector_estimator.int8.onnx", vocoder=M + "/vocoder.int8.onnx", tts_json=M + "/tts.json", unicode_indexer=M + "/unicode_indexer.bin", voice_style=f), num_threads=TH)))
    def say(i, text, speed=1.0, seed=1, steps=16): g = so.GenerationConfig(); g.sid = i; g.speed = speed; g.num_steps = steps; g.extra = {"lang": "en", "seed": str(seed)}; return np.array(T.generate(text, g).samples, "f8")
    return say
_e = None
def hear(x):
    global _e
    if _e is None: _e = so.OfflineRecognizer.from_whisper(encoder=W + "encoder.int8.onnx", decoder=W + "decoder.int8.onnx", tokens=W + "tokens.txt", num_threads=TH)
    s = _e.create_stream(); s.accept_waveform(16000, np.concatenate([np.zeros(4800), resample_poly(x, 160, 441), np.zeros(8000)]).astype("f4")); _e.decode_stream(s); return s.result.text.strip()
def trim(x, pre=.04, post=.10, th=.012):
    e = np.sqrt(np.convolve(x ** 2, np.ones(441) / 441, "same")); i = np.where(e > max(th * .5, e.max() * .02))[0]
    return x[max(0, i[0] - int(pre * SR)):i[-1] + int(post * SR)] if len(i) else x
def f0s(x):
    y = sosfilt(butter(3, 900, fs=SR, output="sos"), x)[::4]; o = []; sr = SR / 4
    for i in range(0, len(y) - 700, 200):
        w = y[i:i + 700] * np.hanning(700)
        if np.sqrt((w ** 2).mean()) < .01: continue
        a = np.fft.irfft(np.abs(np.fft.rfft(w, 2048)) ** 2)[:300]; k = 24 + int(np.argmax(a[24:200])); o += [sr / k] if a[k] > .4 * a[0] else []
    return np.array(o) if len(o) > 3 else np.array([110.] * 4)
def loud(x):
    """K-weighted level where somebody is speaking, in dB."""
    b, a = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585]; c, d = [1, -2, 1], [1, -1.99004745483398, .99007225036621]; y = lfilter(c, d, lfilter(b, a, x)); n = 1764
    if len(y) < n: return 10 * np.log10((y ** 2).mean() + 1e-9) - .7
    e = np.array([(y[i:i + n] ** 2).mean() for i in range(0, len(y) - n + 1, n // 2)]); e = e[e > e.max() * .02]; return 10 * np.log10(e.mean() + 1e-9) - .7
# ---- the spectrum of loud, close speech (Byrne et al. 1994, third octaves), and how each character differs from it
OCT = np.array([63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000.]); LTASS = np.array([38.6, 43.5, 54.4, 57.7, 56.8, 60.2, 60.3, 59.0, 62.1, 62.1, 60.5, 56.8, 53.7, 53.0, 52.0, 48.7, 48.1, 46.8, 45.6, 44.5, 44.3, 43.7, 43.4, 41.3, 38.0])
def bands(x):
    n = 4096; P = np.zeros(n // 2 + 1); k = 0; E = [];
    for i in range(0, len(x) - n, n // 2): E.append((x[i:i + n] ** 2).mean())
    if not E: x = fit(x, n + 1); E = [(x[:n] ** 2).mean()]
    t = max(E) * .03
    for j, e in enumerate(E):
        if e >= t: P += np.abs(np.fft.rfft(x[j * n // 2:j * n // 2 + n] * np.hanning(n))) ** 2; k += 1
    f = np.fft.rfftfreq(n, 1 / SR); return np.array([P[(f >= o / 1.122) & (f < o * 1.122)].sum() / max(1, k) + 1e-12 for o in OCT])
def match(clips, c):
    """A filter that brings this voice to its own place in the target spectrum."""
    L = 10 * np.log10(np.mean([bands(x) / (bands(x).sum()) for x in clips], 0)); chest, body, pres, air = c["eq"]; t = LTASS + 7.0 * np.exp(-(np.log2(OCT / 2700) / 1.25) ** 2)      # every produced voice sits a little forward
    t = t + chest * np.exp(-(np.log2(OCT / 125) / .75) ** 2) + body * np.exp(-(np.log2(OCT / 330) / .7) ** 2) + pres * np.exp(-(np.log2(OCT / 3000) / .7) ** 2) + air * (1 / (1 + (9000 / OCT) ** 4)); lo = c["low"]; w = OCT > lo; g = t - L; g -= np.average(g[w], weights=10 ** (t[w] / 20)); g = np.convolve(np.r_[g[0], g, g[-1]], [.25, .5, .25], "valid"); g = np.clip(g, -11, 13); g[OCT < lo] = -14
    f = np.r_[0, 40, OCT, 19000, SR / 2] / (SR / 2); return firwin2(2049, f, 10 ** (np.r_[-40, -24, g, g[-1] - 4, -30] / 20)), g
def lag(a, b):
    """How many samples `b` is behind `a`, from their outlines."""
    h = lambda x: resample_poly(np.sqrt(np.convolve(x ** 2, np.ones(200) / 200, "same") + 1e-12), 1, 20); p, q = h(a), h(b); p -= p.mean(); q -= q.mean(); r = fftconvolve(q, p[::-1]); m = len(p) - 1; w = 200; s = r[m - w:m + w + 1]; return (int(np.argmax(s)) - w) * 20 if len(s) == 2 * w + 1 else 0
def body(x, r):
    if abs(r - 1) < .004: return x
    n = len(x); y = ff(np.r_[x, np.zeros(9000)], f"rubberband=pitch={r:.4f}:formant=shifted:transients=crisp:window=standard:pitchq=quality"); k = lag(x, y); y = y[k:] if k > 0 else np.r_[np.zeros(-k), y]; return fit(y, n)
bp = lambda x, a, b: sosfiltfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
def master(x, c, fir, goal, push=0.0, sub=None):
    """x: the voice at its own size. Same length out."""
    n = len(x); x = fftconvolve(np.r_[x, np.zeros(2048)], fir)[1024:1024 + n]; x = x / (np.sqrt((x[np.abs(x) > .02 * np.abs(x).max()] ** 2).mean()) + 1e-9) * .16
    y = x + (c["weight"] + .12 * push) * np.tanh(bp(x, 70, 320) * 5) * .10      # overtones of the chest: heard even on small speakers
    g = c["grit"] * (1 + push); y = y + g * bp(np.tanh(bp(x, 350, 2600) * 7 + .25) - np.tanh(.25), 500, 5200) * .10 if g else y      # the throat tightens, next to the clean voice
    if sub is not None: y = y + sub
    if c.get("metal"): d = int(.0061 * SR); z = np.r_[np.zeros(d), y[:-d]]; y = y + c["metal"] * bp(z, 900, 5200)      # a voice through a helmet
    if c.get("robot"):      # a machine: the pitch locked to a hum, with the short echo of a steel box round it
        t = np.arange(n) / SR; car = np.sign(np.sin(2 * np.pi * 54 * t)) * .5 + np.sin(2 * np.pi * 108 * t) * .5; z = y * (.35 + .65 * car); e = y.copy()
        for d_, g_ in ((.0032, .55), (.0071, .42), (.0118, .30), (.0190, .20)): d = int(d_ * SR); e[d:] += g_ * y[:-d]
        y = (1 - c["robot"] * .5) * y + c["robot"] * (bp(z, 90, 5200) * .75 + bp(e, 200, 7000) * .40)
    if c.get("rumble"):      # stone grinding under every word, only while he speaks
        r_ = np.random.default_rng(len(x)); env = np.sqrt(np.convolve(y ** 2, np.ones(1764) / 1764, "same")); nz = bp(r_.normal(0, 1, n), 45, 420); g2 = np.repeat(np.clip(r_.normal(.6, .7, n // 700 + 2), 0, 2.4), 700)[:n]; g2 = np.convolve(g2, np.ones(500) / 500, "same"); y = y + c["rumble"] * nz * g2 * env * 1.5
    pad = 6000; y = ff(np.r_[y, np.zeros(pad)], "acompressor=threshold=-24dB:ratio=2.6:attack=12:release=180:knee=6:detection=rms,acompressor=threshold=-15dB:ratio=3.5:attack=2:release=70:knee=4,deesser=i=0.35:m=0.5:f=0.45:s=o"); k = lag(np.r_[x, np.zeros(pad)], y); y = fit(y[k:] if k > 0 else np.r_[np.zeros(-k), y], n)
    for _ in range(3):
        y = y * 10 ** (min(26, goal - loud(y)) / 20); y = fit(ff(np.r_[y, np.zeros(pad)], "alimiter=limit=0.86:attack=4:release=60:level=disabled:latency=1:asc=1"), n)
    a = min(180, n // 8); y[:a] *= np.linspace(0, 1, a); y[-a * 4:] *= np.linspace(1, 0, a * 4) ** 1.3; return y
def under(x, k, cut=1500):
    """The same words growled an octave below, for the boss: a second, larger throat that flutters."""
    y = body(x, .5); t = np.arange(len(x)) / SR; r = np.random.default_rng(5); w = np.interp(np.arange(len(x)) / 3000, np.arange(len(x) // 3000 + 4), r.normal(0, 1, len(x) // 3000 + 4)); y = sosfilt(butter(2, cut, fs=SR, output="sos"), y); y = np.tanh(y / (np.sqrt((y ** 2).mean()) + 1e-9) * .8) * .16; return k * y * (.55 + .45 * (.5 + .5 * np.sin(2 * np.pi * 31 * t + 2 * w)) ** 1.3)
