"""The cast. Spoken lines: Kyutai Pocket TTS (CC BY 4.0) reading in a voice first designed with Kokoro (Apache 2.0) and re-pitched, so no real person's voice is copied.
Several takes are made of every line; one is kept if a speech recogniser hears the right words, and among those the liveliest wins.
Shouts, grunts and cries of pain are real people: CC0 recordings published on OpenGameArt (see assets-src/cries/CREDITS.md).
usage: python make_cast.py <kokoro dir> <pocket dir> <whisper prefix> <speaker model> <out dir> [fighter ...]"""
import sys, os, re, json, subprocess, difflib, numpy as np, sherpa_onnx as so
from scipy.signal import resample_poly
KOK, PK, WH, SPK, OUT = [a.rstrip("/") for a in sys.argv[1:6]]; ONLY = sys.argv[6:]; SR = 44100; HERE = os.path.dirname(os.path.abspath(__file__)); CRY = HERE + "/../assets-src/cries"; TAKES = int(os.environ.get("TAKES", 4))
def ff(x, sr, af): p = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", af, "-ar", str(SR), "-ac", "1", "-f", "f32le", "-"], input=np.asarray(x, "<f4").tobytes(), capture_output=True, check=True); return np.frombuffer(p.stdout, "<f4").copy()
def rd(f): return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, "<f4").copy()
kokoro = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=KOK + "/model.onnx", voices=KOK + "/voices.bin", tokens=KOK + "/tokens.txt", data_dir=KOK + "/espeak-ng-data", dict_dir=KOK + "/dict", lexicon=KOK + "/lexicon-us-en.txt", lang="en-us"), num_threads=2), max_num_sentences=1))
pocket = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(pocket=so.OfflineTtsPocketModelConfig(lm_flow=PK + "/lm_flow.int8.onnx", lm_main=PK + "/lm_main.int8.onnx", encoder=PK + "/encoder.onnx", decoder=PK + "/decoder.int8.onnx", text_conditioner=PK + "/text_conditioner.onnx", vocab_json=PK + "/vocab.json", token_scores_json=PK + "/token_scores.json"), num_threads=2)))
ear = so.OfflineRecognizer.from_whisper(encoder=WH + "encoder.int8.onnx", decoder=WH + "decoder.int8.onnx", tokens=WH + "tokens.txt", num_threads=2); spk = so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=SPK, num_threads=2))
def hear(x): s = ear.create_stream(); y = resample_poly(x, 160, 441); s.accept_waveform(16000, np.concatenate([np.zeros(4800), y, np.zeros(8000)]).astype("f4")); ear.decode_stream(s); return s.result.text.strip()
def who(x): s = spk.create_stream(); s.accept_waveform(16000, resample_poly(x, 160, 441).astype("f4")); s.input_finished(); e = np.array(spk.compute(s)); return e / np.linalg.norm(e)
def pitch(x):
    y = resample_poly(x, 160, 441); o = []
    for i in range(0, len(y) - 1024, 256):
        w = y[i:i + 1024] * np.hanning(1024)
        if np.sqrt((w ** 2).mean()) < .012: continue
        a = np.fft.irfft(np.abs(np.fft.rfft(w, 2048)) ** 2)[:400]; k = 32 + int(np.argmax(a[32:260])); o += [16000 / k] if a[k] > .35 * a[0] else []
    return np.array(o) if len(o) > 3 else np.array([100., 100.])
words = lambda t: re.sub(r"[^a-z ]", "", t.lower().replace("-", " ").replace("...", " "))
def close(a, b): return difflib.SequenceMatcher(None, words(a).replace(" ", ""), words(b).replace(" ", "")).ratio()
def trim(x): i = np.where(np.abs(x) > .018)[0]; return x[max(0, i[0] - 300):i[-1] + 2600] if len(i) else x
def shape(x, kind, af="", drive=1.0):
    """Voice channel: rumble out, body and bite in, levelled. A shout is pushed harder than speech."""
    sh = kind == "shout"; y = ff(trim(x), SR, f"highpass=f=80,equalizer=f=220:t=q:w=1:g=1.5,equalizer=f=420:t=q:w=1.2:g=-2,equalizer=f=3100:t=q:w=1:g={4.5 if sh else 3},treble=g=2:f=8000,acompressor=threshold={-24 if sh else -20}dB:ratio={5 if sh else 3}:attack=4:release=90:makeup={4 if sh else 2}" + af)
    y = np.tanh(y / (np.abs(y).max() + 1e-9) * (1.9 if sh else 1.25) * drive); r = np.sqrt(np.mean(y[np.abs(y) > .03] ** 2)); y = y / r * (.23 if sh else .185); y = np.tanh(y * 1.05) / 1.05; n = 200; y[:n] *= np.linspace(0, 1, n); y[-1500:] *= np.linspace(1, 0, 1500); return y * min(1, .95 / np.abs(y).max())
def semis(x, st, tempo=1.0): r = 2 ** (st / 12); return ff(x, SR, f"asetrate={int(SR * r)},aresample={SR},atempo={max(.5, min(2, tempo / r)):.4f}")
def voice(c):
    """Designs the voice, then keeps the liveliest natural reading of it as the model to follow: one for speech, one for shouting."""
    def ref(text, speed): a = kokoro.generate(text, sid=c["sid"], speed=speed); x = resample_poly(np.array(a.samples), SR // 300, a.sample_rate // 300); return semis(x, c["st"], 1 / speed * c.get("pace", 1))
    base = {k: ref(c["say"][k], s) for k, s in (("talk", 1.0), ("shout", 1.08))}; out = {}
    for k in base:
        best = None
        for t in range(6):
            x = speak(c["say"][k], base[k], t + 11); p = pitch(x); ok = close(hear(x), c["say"][k]) > .85; sc = ok * 3 + min(1.2, np.percentile(p, 90) / np.percentile(p, 10) - 1) + float(who(x) @ who(base[k]))
            if best is None or sc > best[0]: best = (sc, x)
        out[k] = best[1]
    return out
def speak(text, ref, seed):
    g = so.GenerationConfig(); g.reference_audio = ref.astype("f4").tolist(); g.reference_sample_rate = SR; g.num_steps = 5; g.extra = {"temperature": "0.78", "seed": str(seed)}; o = pocket.generate(text, g); x = np.array(o.samples); return trim(resample_poly(x, 147, 80)) if o.sample_rate == 24000 else x
def line(text, ref, id_, kind, want=None):
    c = []
    for t in range(TAKES * 2):
        x = speak(text, ref, 100 + t * 7); d = len(x) / SR; n = len(words(text).replace(" ", "")); sane = .028 * n < d < .17 * n + 1.0; p = pitch(x); c.append(((np.percentile(p, 90) / np.percentile(p, 10) - 1) * .8 + float(who(x) @ id_) * 1.2 + (0 if sane else -2) + (.25 * np.median(p) / 150 if kind == "shout" else 0), x))
        if t >= TAKES - 1:
            for sc, y in sorted(c, key=lambda z: -z[0]):
                h = hear(y)
                if close(h, want or text) > .82: return y, h, True
            if t >= TAKES * 2 - 1: break
            if t == TAKES - 1: continue
    c.sort(key=lambda z: -close(hear(z[1]), want or text)); return c[0][1], hear(c[0][1]), False
from cast import CAST
report = {}; RF = "/tmp/cast_report.json"
for name, c in CAST.items():
    if ONLY and name not in ONLY: continue
    V = voice(c); ident = {k: who(V[k]) for k in V}; out, idx, t = [np.zeros(int(.05 * SR), "f4")], {}, .05; rep = []
    def add(ev, y):
        global t
        idx.setdefault(ev, []).append([round(t, 4), round(len(y) / SR, 4)]); gap = np.zeros(int(.12 * SR), "f4"); out.extend([y.astype("f4"), gap]); t += (len(y) + len(gap)) / SR
    for ev, L in c["lines"].items():
        for l in L:
            text, kind = (l, "talk") if isinstance(l, str) else (l[0], l[1]); want = l[2] if not isinstance(l, str) and len(l) > 2 else None; x, h, ok = line(text, V[kind], ident[kind], kind, want); y = shape(x, kind, c.get("af", ""), c.get("drive", 1)); add(ev, y); rep.append((ev, text, h, ok, round(len(y) / SR, 2), int(np.median(pitch(x)))))
    if c.get("cries"):
        g, st = c["cries"]; E_ = [rd(f"{CRY}/{g}_effort_{i}.mp3") for i in (1, 2, 3)]; H_ = [rd(f"{CRY}/{g}_hurt_{i}.mp3") for i in (1, 2, 3)]; cut = lambda x, s: (lambda y: y * np.r_[np.ones(len(y) - len(y) // 3), np.linspace(1, 0, len(y) // 3) ** 1.5])(trim(x)[:int(s * SR)])
        for x in E_: add("attack", shape(cut(semis(x, st + .4, 1.15), .34), "talk", c.get("af", ""), 1.2)); add("attack", shape(cut(semis(x, st - .8, 1.25), .30), "talk", c.get("af", ""), 1.2)); add("heavy", shape(cut(semis(x, st, .95), .75), "shout", c.get("af", ""), 1.3))
        for x in H_: add("hurt", shape(cut(semis(x, st + .5, 1.2), .36), "talk", c.get("af", ""), 1.1)); add("hurt", shape(cut(semis(x, st - .6, 1.3), .30), "talk", c.get("af", ""), 1.1)); add("hurtHeavy", shape(cut(semis(x, st, .92), .95), "shout", c.get("af", ""), 1.2)); add("block", shape(cut(semis(x, st - 1.5, 1.4), .20), "talk", c.get("af", ""), 1) * .7)
        k = max(H_, key=len); add("fall", shape(cut(semis(k, st - .8, .72), 1.6), "shout", c.get("af", "") + ",aecho=0.8:0.6:60|130:0.25|0.15", 1.3))
    x = np.concatenate(out); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "80k", f"{OUT}/voice_{name}.mp3"], input=x.astype("<f4").tobytes(), check=True); json.dump(idx, open(f"{OUT}/voice_{name}.json", "w"), separators=(",", ":"))
    R_ = json.load(open(RF)) if os.path.exists(RF) else {}; R_[name] = dict(lines=rep, id=[float(v) for v in ident["talk"]]); json.dump(R_, open(RF, "w")); bad = [r for r in rep if not r[3]]; print(name, round(t, 1), "s", len(rep), "lines,", len(bad), "unclear", [(b[1], b[2]) for b in bad], flush=True)
