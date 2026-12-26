"""Original score. Notes are written here and played with FluidR3 GM samples (CC-BY 3.0) plus synthesised drums. usage: python make_music.py <samples dir> <out dir>"""
import sys, re, json, base64, subprocess, os, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SF, OUT = sys.argv[1:3]; SR = 44100; rng = np.random.default_rng(5); bank, notes = {}, {}
NM = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]; name = lambda m: f"{NM[m % 12]}{m // 12 - 1}"
def sample(inst, m):
    if (inst, m) in notes: return notes[inst, m]
    if inst not in bank: t = open(f"{SF}/{inst}.js").read(); bank[inst] = dict(re.findall(r'"([A-G]b?\d)":\s*"data:audio/mp3;base64,([^"]+)"', t))
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], input=base64.b64decode(bank[inst][name(m)]), capture_output=True); x = np.frombuffer(p.stdout, "<f4").reshape(-1, 2).astype(float); i = np.argmax(np.abs(x).max(1) > .003); notes[inst, m] = x[i:]; return x[i:]
class Song:
    def __init__(s, bpm, bars, beats=4): s.b = 60 / bpm; s.L = int(round(bars * beats * s.b * SR)); s.bars = bars; s.beats = beats; s.buf = np.zeros((s.L + SR * 8, 2))
    def put(s, x, beat, gain=1, pan=0): i = int(round(beat * s.b * SR)); n = min(len(x), len(s.buf) - i); l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414; s.buf[i:i + n] += x[:n] * gain * np.array([l, r])
    def note(s, inst, m, beat, dur, vel=1., pan=0, rel=.18, att=0):
        x = sample(inst, m); n = min(len(x), int((dur * s.b + rel) * SR)); y = x[:n].copy(); k = min(n, int(rel * SR)); y[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
        if att: k = min(n, int(att * SR)); y[:k] *= np.linspace(0, 1, k)[:, None]
        s.put(y, beat, vel, pan)
    def done(s, loop=True, wet=.18, lowcut=32):
        ir = rng.standard_normal((int(1.6 * SR), 2)) * np.exp(-np.arange(int(1.6 * SR)) / SR / .42)[:, None]; ir = sosfilt(butter(2, [250, 5200], "band", fs=SR, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0)); x = s.buf; w = np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1); x = sosfilt(butter(2, lowcut, "high", fs=SR, output="sos"), x + wet * w, axis=0)
        if loop: y = x[:s.L].copy(); t = x[s.L:]; y[:len(t)] += t[:s.L]; return y                    # wrap the tails so the loop has no seam
        return x
def drum(f0, f1, r, d=.6, click=.5, k=26): t = np.arange(int(d * SR)) / SR; y = np.sin(2 * np.pi * (f1 * t + (f0 - f1) / k * (1 - np.exp(-k * t)))) * np.exp(-t / r); y[:900] += rng.standard_normal(900) * np.exp(-np.arange(900) / 130) * click; return np.stack([y, y], 1)
def tick(f, r, d=.12): t = np.arange(int(d * SR)) / SR; y = sosfilt(butter(2, f, "high", fs=SR, output="sos"), rng.standard_normal(len(t))) * np.exp(-t / r); return np.stack([y, y], 1) * .5
def riser(d): t = np.arange(int(d * SR)) / SR; y = sosfilt(butter(2, [600, 7000], "band", fs=SR, output="sos"), rng.standard_normal(len(t))) * (t / d) ** 3; return np.stack([y, y], 1)
DHA = [drum(120 * rng.uniform(.98, 1.02), 62, .20, .7, .35) for _ in range(3)]; TIN = [drum(420 * rng.uniform(.98, 1.02), 330, .055, .25, .8) for _ in range(4)]; KICK = drum(150, 44, .16, .5, .6); HAT = tick(7000, .018); OPEN = tick(5200, .07, .3); SNARE = drum(230, 170, .07, .3, .9) * .7 + np.pad(tick(1800, .06, .25), ((0, int(.3 * SR) - int(.25 * SR)), (0, 0))) * 1.6
def norm(x, peak=.9, drive=1.0): x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * .16; x = np.tanh(x * drive * 1.6) / 1.6; return x * min(1, peak / np.abs(x).max()) if np.abs(x).max() > 0 else x
def save(fn, x, br="112k", loop=True):
    pad = int(.15 * SR); y = np.concatenate([x[-pad:], x, x[:pad]]) if loop else x; subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "libmp3lame", "-b:a", br, f"{OUT}/{fn}.mp3"], input=np.clip(y, -1, 1).astype("<f4").tobytes(), check=True); META[fn] = dict(start=.15, len=round(len(x) / SR, 5)) if loop else dict(start=0, len=round(len(x) / SR, 3)); print(fn, META[fn])
META = {}; D3 = 50
hijaz = lambda deg, o=0: D3 + 12 * (o + deg // 7) + [0, 1, 4, 5, 7, 8, 10][deg % 7]       # D E-flat F-sharp G A B-flat C
# ---------- battle: Lahore rooftop, 142 bpm, three synced layers ----------
BPM, BARS = 142, 16; roots = [0, 0, 1, 0, 3, 3, 1, 0, 0, 0, 1, 0, 5, 3, 1, 0]
dr = Song(BPM, BARS)
for b in range(BARS):
    B = b * 4
    for t, v in ((0, 1), (.75, .55), (1.5, .8), (2, .95), (2.75, .5), (3.5, .75)): dr.put(DHA[rng.integers(3)], B + t, .85 * v, -.12)
    for t, v in ((.5, .7), (1, .9), (1.25, .5), (1.75, .6), (2.5, .75), (3, .95), (3.25, .55), (3.75, .7)): dr.put(TIN[rng.integers(4)], B + t, .42 * v, .22)
    for t in (0, 2): dr.put(KICK, B + t, .95)
    for t in (1, 3): dr.put(SNARE, B + t, .50, .05)
    for k in range(8): dr.put(HAT if k % 4 != 3 else OPEN, B + k / 2, .28 + .10 * (k % 2), .3)
    if b % 4 == 3: [dr.note("taiko_drum", 45 + (k % 3) * 2, B + 2 + k * .25, .5, .5 + .06 * k, -.3 + .08 * k) for k in range(8)]
    if b % 8 == 0: dr.note("taiko_drum", 38, B, 2, 1.1)
save("battle_drums", norm(dr.done(wet=.12), drive=1.5))
me = Song(BPM, BARS); hook = [(0, 1.5, 4), (1.5, .5, 5), (2, 1, 4), (3, .5, 3), (3.5, .5, 2)], [(0, 1, 3), (1, 1, 2), (2, 1.5, 1), (3.5, .5, 2)], [(0, .75, 7), (.75, .75, 8), (1.5, 1, 7), (2.5, .5, 6), (3, 1, 5)], [(0, 1, 4), (1, .5, 3), (1.5, .5, 2), (2, 2, 0)]
for b in range(BARS):
    B, r = b * 4, roots[b]; m = hijaz(r)
    for k in range(8): me.note("synth_bass_1", m - 12 + (12 if k in (3, 6) else 0), B + k / 2, .42, .62 if k % 2 == 0 else .42, 0, .05); me.note("electric_guitar_muted", m, B + k / 2, .3, .42 if k % 4 == 0 else .28, -.45, .05); me.note("electric_guitar_muted", m + 7, B + k / 2, .3, .24, .45, .05)
    for iv in (0, 7, 12): me.note("string_ensemble_1", m + iv, B, 4, .26, -.2 + iv / 30, .5, .12)
    if b % 8 < 4: [me.note("shanai", hijaz(d, 1), B + t, l, .50, .10, .15) for t, l, d in hook[b % 4]]
    else: [me.note("sitar", hijaz(d, 1), B + t + g, l, .60 - g, -.15, .6) for t, l, d in hook[b % 4] for g in ((0,) if l < 1 else (0, .5))]; [me.note("trombone", m - 12 * (i == 0) + iv, B, 1.5, .34, .2) for i, iv in enumerate((0, 7))]
    if b >= 8: [me.note("french_horn", hijaz(d, 0), B + t, l, .36, -.3, .3) for t, l, d in hook[b % 4]]
save("battle_melody", norm(me.done(wet=.2)))
cr = Song(BPM, BARS)
for b in range(BARS):
    B, m = b * 4, hijaz(roots[b]); [cr.note("tremolo_strings", m + iv, B, 4, .42, iv / 24 - .4, .4, .05) for iv in (12, 13 if b % 4 == 2 else 19, 24)]; [cr.note("choir_aahs", m + iv, B, 4, .34, .3 - iv / 24, .5, .1) for iv in (0, 12)]
    for k in range(16): cr.put(TIN[k % 4], B + k / 4, .30 + .16 * (k % 4 == 0), -.35 + .7 * (k % 2)); 
    for t in (0, 1.5, 3): cr.note("timpani", 38 + (2 if t == 3 else 0), B + t, 1, .75); cr.note("taiko_drum", 40, B + t, 1, .6, .2)
    [cr.note("brass_section", m + iv, B + t, .4, .40, .15) for t in (0, 2.5) for iv in (0, 7)]
save("battle_critical", norm(cr.done(wet=.2)))
# ---------- lobby: slow, wide, a promise of trouble ----------
lo = Song(84, 16); ch = [(0, 3, 7), (0, 3, 7), (-4, 0, 3), (-4, 0, 3), (-2, 2, 5), (-2, 2, 5), (0, 3, 7), (-5, -1, 2)] * 2; mel = [(0, 3, 74), (3, 1, 72), (4, 4, 69), (8, 2, 70), (10, 1, 69), (11, 1, 67), (12, 4, 69), (16, 3, 65), (19, 1, 67), (20, 3, 69), (23, 1, 70), (24, 6, 69), (30, 2, 73)]
for b in range(16):
    B, c = b * 4, ch[b]; [lo.note("string_ensemble_1", 50 + x + o, B, 4, .30, (x + o) / 20 - .3, .9, .35) for x in c for o in (0, 12)]; lo.note("contrabass", 38 + c[0], B, 4, .7, 0, .5, .05); [lo.note("choir_aahs", 62 + x, B, 4, .16 + .10 * (b >= 8), .2, 1, .5) for x in c[:2]]
    lo.put(DHA[0], B, .75); lo.put(DHA[1], B + 2.5, .45)
    if b >= 4: lo.note("taiko_drum", 41, B, 2, .8); lo.note("taiko_drum", 45, B + 3, 1, .45, .3); lo.note("taiko_drum", 45, B + 3.5, 1, .55, -.3)
    if b >= 8: [lo.put(HAT, B + k / 2, .16 + .1 * (k % 2), .25) for k in range(8)]; [lo.note("cello", 50 + c[0] + (12 if k % 4 == 2 else 0), B + k / 2, .45, .34, -.35, .08) for k in range(8)]
    if b % 8 == 7: lo.put(riser(4 * lo.b), B, .16)
for rep, inst, v in ((0, "sitar", .75), (1, "french_horn", .62)): [lo.note(inst, m - (12 if rep else 0), t + rep * 32, d, v, .1 - .2 * rep, .7, .04 * rep) for t, d, m in mel]
[lo.note("shanai", m, t + 32, d, .22, .3, .5, .06) for t, d, m in mel]; save("lobby", norm(lo.done(wet=.34)), "112k")
# ---------- character select ----------
se = Song(112, 8)
for b in range(8):
    B, r = b * 4, [0, 0, -4, -2][b % 4]; [se.note("synth_bass_1", 38 + r + (12 if k in (5, 13) else 0), B + k / 4, .2, .5 if k % 4 == 0 else .30, 0, .04) for k in range(16) if k % 4 != 1]; [se.put(KICK, B + t, .75) for t in (0, 1, 2, 3)]; [se.put(HAT, B + .5 + k, .34, .2) for k in range(4)]; [se.put(TIN[k % 4], B + t, .26, .35) for k, t in enumerate((.75, 1.5, 2.25, 2.75, 3.5))]; [se.put(SNARE, B + t, .30) for t in (1, 3)]
    [se.note("koto" if b % 4 > 1 else "sitar", 62 + r + x, B + t, .8, .46, -.25 + t / 8, .5) for t, x in ((0, 0), (.75, 7), (1.5, 12), (2.25, 10), (3, 7))]; [se.note("string_ensemble_1", 50 + r + x, B, 4, .16, .2, .5, .3) for x in (0, 7, 15 if r == 0 else 16)]
save("select", norm(se.done(wet=.2)), "96k")
# ---------- stings ----------
v = Song(120, 6); [v.note(i, m, t, d, g, p, .8) for i, p, g in (("brass_section", -.2, .6), ("french_horn", .2, .5), ("string_ensemble_1", 0, .5)) for t, d, ms in ((0, 1, (50, 57, 62)), (1, .5, (53, 60, 65)), (1.5, .5, (55, 62, 67)), (2, 6, (50, 57, 62, 66, 69))) for m in ms]; [v.note("taiko_drum", 40, t, 2, 1) for t in (0, 1, 1.5, 2)]; [v.put(DHA[0], 2 + k * .5, .7 - k * .05) for k in range(10)]; [v.note("sitar", m, 3 + k * .33, 1.5, .5, .2, .8) for k, m in enumerate((62, 66, 69, 74, 78, 74))]; v.note("timpani", 38, 2, 4, 1); save("victory", norm(v.done(False, .35), .9)[:int(7.2 * SR)] * np.linspace(1, 0, int(7.2 * SR))[:, None] ** .35, "112k", False)
l = Song(66, 4); [l.note(i, m, t, d, g, p, 1, .15) for i, p, g in (("cello", -.2, .7), ("string_ensemble_1", .1, .45)) for t, d, ms in ((0, 2, (50, 57, 65)), (2, 2, (48, 55, 63)), (4, 4, (46, 53, 62))) for m in ms]; [l.note("shakuhachi", m, t, d, .5, .2, .8, .08) for t, d, m in ((.5, 1.5, 77), (2, 1.5, 75), (4, 3, 74))]; l.note("taiko_drum", 36, 0, 3, .9); l.note("taiko_drum", 36, 4, 3, .7); save("defeat", norm(l.done(False, .4), .85)[:int(8 * SR)] * np.linspace(1, 0, int(8 * SR))[:, None] ** .4, "112k", False)
for fn, inst, ms in (("accent_fire", "shanai", (62, 63, 66)), ("accent_ice", "shakuhachi", (74, 75, 81))):
    a = Song(120, 2); a.put(riser(1.1), 0, .5); a.note("orchestra_hit", 50, 2.2, 1.5, .9); [a.note("brass_section", m, 2.2, 1.4, .6) for m in (38, 50, 57)]; a.note("timpani", 38, 2.2, 3, 1); a.note("taiko_drum", 38, 2.2, 3, 1.1); [a.note(inst, m, .2 + k * .55, .6, .6, .2, .4) for k, m in enumerate(ms)]; a.note("choir_aahs", 62, 2.2, 2.5, .6, 0, .8); save(fn, norm(a.done(False, .4), .95)[:int(3.4 * SR)] * np.linspace(1, 0, int(3.4 * SR))[:, None] ** .3, "112k", False)
for fn, inst, ms in (("accent_shock", "trombone", (50, 53, 56)), ("accent_bolt", "koto", (74, 77, 81))):
    a = Song(120, 2); a.put(riser(1.1), 0, .5); a.note("orchestra_hit", 50, 2.2, 1.5, .9); [a.note("brass_section", m, 2.2, 1.4, .6) for m in (38, 50, 57)]; a.note("timpani", 38, 2.2, 3, 1); a.note("taiko_drum", 38, 2.2, 3, 1.1); [a.note(inst, m, .2 + k * .55, .6, .75, .2, .4) for k, m in enumerate(ms)]; a.note("choir_aahs", 62, 2.2, 2.5, .6, 0, .8); save(fn, norm(a.done(False, .4), .95)[:int(3.4 * SR)] * np.linspace(1, 0, int(3.4 * SR))[:, None] ** .3, "112k", False)
# ---------- battle: New York rooftop, boom-bap at 96 bpm with swing, three synced layers ----------
BPM, BARS = 96, 12; sw = .085; rt = [0, 0, -4, -2] * 3; Cm = lambda d, o=0: 48 + 12 * (o + d // 7) + [0, 2, 3, 5, 7, 8, 10][d % 7]
BIG = drum(135, 41, .22, .7, .7); CRK = drum(210, 165, .06, .3, 1.2) * .9 + np.pad(tick(1300, .085, .28), ((0, int(.3 * SR) - int(.28 * SR)), (0, 0))) * 2.3
dr = Song(BPM, BARS)
for b in range(BARS):
    B = b * 4
    for t, v in ((0, 1), (.75 + sw, .55), (2.25 + sw, .9), (2.5, .7)) + (((3.75 + sw, .6),) if b % 2 else ()): dr.put(BIG, B + t, 1.05 * v)
    for t in (1, 3): dr.put(CRK, B + t, .85, .04)
    if b % 4 == 3: dr.put(CRK, B + 3.75 + sw, .4, .04); dr.put(CRK, B + 3.5, .28, .04)
    for k in range(8): dr.put(HAT if k != 5 else OPEN, B + k / 2 + (sw if k % 2 else 0), .34 if k % 2 == 0 else .24, .25)
    for k in (3, 11, 14): dr.put(HAT, B + k / 4 + sw, .13, .3)
save("ny_drums", norm(dr.done(wet=.10), drive=1.6))
me = Song(BPM, BARS); riff = [[(0, .7, 0), (.75 + sw, .4, 2), (1.5, .4, 4), (2.25 + sw, .9, 3)], [(0, .7, 0), (.75 + sw, .4, 2), (1.5, .4, 6), (2.5, 1.2, 4)], [(0, .7, 5), (1, .4, 4), (1.75 + sw, .4, 2), (2.5, 1.2, 3)], [(0, .9, 1), (1.25 + sw, .4, 2), (2, 1.6, 0)]]
for b in range(BARS):
    B, r = b * 4, 48 + rt[b]; [me.note("contrabass", r - 12 + x, B + t, l, 1.0, 0, .12) for t, l, x in ((0, .7, 0), (.75 + sw, .3, 0), (1.5, .5, 7), (2.25 + sw, .4, 12), (2.5, .5, 10), (3.5, .4, 7))]; [me.note("pizzicato_strings", r + 12 + x, B + t, .4, .42, -.35 + t / 6, .2) for t, x in ((.5 + sw, 7), (1.5, 12), (2.5 + sw, 10), (3.5, 7))]
    for x in (0, 3 if rt[b] == 0 else 4, 7): me.note("string_ensemble_1", r + 12 + x, B, 4, .17, .2 - x / 20, .5, .3)
    if b % 12 >= 4: [me.note("trombone", Cm(d, 0) + 12 * (b >= 8), B + t, l, .50, .18, .12, .02) for t, l, d in riff[b % 4]]
    else: [me.note("brass_section", Cm(d, 0), B + t, l * .6, .34, .18, .1) for t, l, d in riff[b % 4][:2]]
    if b >= 8: [me.note("electric_guitar_muted", r + 12 + x, B + k / 4 + (sw if k % 2 else 0), .2, .26, -.45, .05) for k, x in enumerate((0, 0, 7, 0, 10, 0, 7, 0, 0, 0, 7, 0, 12, 10, 7, 0))]
save("ny_melody", norm(me.done(wet=.16)))
cr = Song(BPM, BARS)
for b in range(BARS):
    B, r = b * 4, 48 + rt[b]; [cr.note("tremolo_strings", r + x, B, 4, .42, x / 26 - .4, .4, .05) for x in (12, 19, 24, 25 if b % 4 == 3 else 27)]; [cr.note("brass_section", r + x, B + t, .35, .52, .15) for t in (0, .75 + sw, 2.5) for x in (0, 7, 12)]; [cr.put(HAT, B + k / 4 + (sw if k % 2 else 0), .30 + .14 * (k % 4 == 0), -.3 + .6 * (k % 2)) for k in range(16)]; [cr.note("timpani", 36 + (3 if t == 3 else 0), B + t, 1, .8) for t in (0, 1.5, 3)]; cr.note("tubular_bells", 60, B, 4, .30, .3, .8) if b % 2 == 0 else None
save("ny_critical", norm(cr.done(wet=.2)))
json.dump(META, open(f"{OUT}/music.json", "w"))
