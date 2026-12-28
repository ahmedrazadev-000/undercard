"""Layered combat and ambience sounds, synthesised from scratch (no samples). usage: python make_sfx.py <out dir> <kokoro dir>"""
import sys, os, json, subprocess, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
OUT = sys.argv[1]; SR = 44100; rng = np.random.default_rng(11)
T = lambda d: np.arange(int(d * SR)) / SR; N = lambda d: rng.standard_normal(int(d * SR))
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
def env(d, a, r): t = T(d); return np.clip(t / a, 0, 1) * np.exp(-np.maximum(t - a, 0) / r)
def thump(d, f0, f1, r, k=30): t = T(d); return np.sin(2 * np.pi * (f1 * t + (f0 - f1) / k * (1 - np.exp(-k * t)))) * env(d, .0015, r)
def mix(*p): n = max(len(x) + int(o * SR) for x, o in p); y = np.zeros(n); [y.__setitem__(slice(int(o * SR), int(o * SR) + len(x)), y[int(o * SR):int(o * SR) + len(x)] + x) for x, o in p]; return y
def room(x, r=.16, g=.22, d=.4): ir = N(d) * np.exp(-T(d) / r); ir = lp(ir, 5200); ir /= np.sqrt((ir ** 2).sum()); w = fftconvolve(x, ir); y = np.r_[x, np.zeros(len(w) - len(x))]; return y + g * w
def sat(x, k): x = x / (np.abs(x).max() + 1e-9); return np.tanh(k * x) / np.tanh(k)
u = lambda a, b: rng.uniform(a, b)
def whoosh(d, lo, hi, pk=.45): t = T(d) / d; n = N(d); c = np.exp(-((t - pk) / .20) ** 2); y = bp(n, lo, hi) * c + .5 * bp(n, hi * .8, min(hi * 2.4, 15000)) * c ** 3; return y / np.abs(y).max()
def hit(heavy, kick=False):
    d = .42 if heavy else .26; f = u(150, 185) if not kick else u(118, 145); body = thump(d, f * (1.5 if heavy else 1.3), f * (.38 if heavy else .52), .075 if heavy else .038, 34); slap = bp(N(.07), u(900, 1300), u(3600, 5200)) * env(.07, .0006, u(.009, .014)); meat = lp(N(.16), u(500, 800)) * env(.16, .001, .030 if not heavy else .05); crack = hp(N(.03), 3800) * env(.03, .0003, .004)
    parts = [(body * 1.0, 0), (slap * (.62 if heavy else .8), .001), (meat * 1.1, .001), (crack * (.35 if heavy else .22), 0)]
    if heavy: parts += [(thump(.5, 82, 38, .13, 12) * .85, .004), (bp(N(.12), 300, 1500) * env(.12, .002, .03) * .5, .018)]
    if kick: parts += [(bp(N(.10), 1500, 4000) * env(.10, .001, .02) * .45, .008)]
    return room(sat(mix(*parts), 2.6 if heavy else 1.9), .10, .16, .25)
def block(h): t = T(.2); w = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / r) for f, r in ((u(210, 250), .035), (u(420, 520), .018))); return room(sat(mix((w * .9, 0), (bp(N(.09), 500, 2200) * env(.09, .0008, .018) * 1.2, 0), *([(thump(.3, 120, 55, .08), 0)] if h else [])), 1.8), .09, .15, .22)
def step(): return sat(mix((thump(.12, u(120, 150), 60, .022), 0), (bp(N(.08), u(700, 1000), u(2600, 3800)) * env(.08, .002, .012) * .55, .004), (hp(N(.10), 4500) * env(.10, .01, .022) * .10, .012)), 1.2)
def crackle(d, rate, lo, hi): y = np.zeros(int(d * SR)); 
def pops(d, rate, lo, hi, r=.004):
    y = np.zeros(int(d * SR) + 2000)
    for _ in range(int(d * rate)): i = int(u(0, d) * SR); g = bp(N(.03), lo, hi) * env(.03, .0004, u(r * .5, r * 1.8)) * u(.2, 1) ** 2; y[i:i + len(g)] += g
    return y[:int(d * SR)]
def fire(d, a, r): t = T(d); return (lp(N(d), 900) * 1.4 + bp(N(d), 200, 2400) * .5 * (1 + .6 * np.sin(2 * np.pi * 11 * t + 3 * np.sin(17 * t)))) * env(d, a, r) + pops(d, 60, 1500, 7000) * env(d, a, r * 1.3) * 1.5
def glass(d, n, lo=1800, hi=7800, r=.16): 
    y = np.zeros(int((d + .6) * SR))
    for _ in range(n): f = u(lo, hi); i = int(u(0, d) ** 1.6 / d ** .6 * SR); t = T(.6); g = np.sin(2 * np.pi * f * t + u(0, 6)) * np.exp(-t / u(r * .3, r)) * u(.2, 1); y[i:i + len(g)] += g[:len(y) - i]
    return y / np.abs(y).max()
S = {}
S["whooshLight"] = [whoosh(u(.15, .19), 500, u(1700, 2300)) * .55 for _ in range(4)]; S["whooshHeavy"] = [whoosh(u(.26, .32), 220, u(1100, 1500)) * .8 for _ in range(4)]
S["punchLight"] = [hit(0) * .8 for _ in range(5)]; S["punchHeavy"] = [hit(1) for _ in range(5)]; S["kickLight"] = [hit(0, 1) * .9 for _ in range(4)]; S["kickHeavy"] = [hit(1, 1) for _ in range(5)]
S["counter"] = [room(sat(mix((hit(1), 0), (hp(N(.05), 2500) * env(.05, .0004, .008) * 2, 0), (glass(.05, 6, 1200, 3200, .09) * .5, .01)), 2.4), .2, .3) for _ in range(2)]
S["block"] = [block(0) * .8 for _ in range(3)]; S["blockHeavy"] = [block(1) for _ in range(3)]; S["step"] = [step() * .5 for _ in range(6)]; S["jump"] = [mix((whoosh(.24, 260, 1200, .3) * .5, 0), (step() * .6, 0)) for _ in range(2)]; S["land"] = [mix((thump(.2, 120, 50, .045), 0), (step() * .8, .006)) * .7 for _ in range(2)]
S["fall"] = [room(sat(mix((thump(.5, 95, 40, .12, 14), 0), (lp(N(.2), 700) * env(.2, .002, .05) * 1.3, 0), (step(), .07), (bp(N(.25), 1500, 5000) * env(.25, .02, .06) * .25, .02)), 2.2), .15, .25) for _ in range(3)]; S["wall"] = [room(sat(mix((hit(1), 0), (pops(.5, 90, 700, 4500, .012) * 1.6, .03)), 2), .2, .3)]
def ring_(d, fs, r): t = T(d); return sum(a * np.sin(2 * np.pi * f * t + p) * np.exp(-t / (r * k)) for f, a, k, p in fs)
def steel(d, base, r, bright=1): return ring_(d, [(base * m * u(.995, 1.005), a, k, u(0, 6)) for m, a, k in ((1, .7, 1), (1.52, .55, .8), (2.31, .5, .65), (3.17, .45 * bright, .5), (4.4, .32 * bright, .36), (5.9, .22 * bright, .25), (7.3, .14 * bright, .2))], r)
def scrape(d, lo, hi, up=True): t = T(d) / d; n = N(d); c = np.clip(t / .12, 0, 1) * np.clip((1 - t) / .15, 0, 1); f = lo + (hi - lo) * (t if up else 1 - t); ph = 2 * np.pi * np.cumsum(f) / SR; return (bp(n, 2600, 9500) * .8 * (.6 + .4 * np.sin(ph * .02)) + np.sin(ph + 2.2 * lp(n, 400)) * .30 + np.sin(ph * 1.51) * .14) * c
S["swordDraw"] = [room(mix((scrape(.30, 2100, 3900) * .8, 0), (steel(1.1, u(2150, 2350), .30) * .42, .24), (thump(.1, 160, 90, .02) * .4, 0)), .25, .3, .6) for _ in range(2)]
S["swordSheath"] = [room(mix((scrape(.34, 1500, 3200, False) * .55, 0), (steel(.5, 1700, .10) * .22, .28), (thump(.14, 240, 110, .03) * .9, .36), (bp(N(.05), 1200, 4200) * env(.05, .0005, .008) * 1.2, .36)), .16, .25, .4) for _ in range(2)]
S["swordClick"] = [room(mix((bp(N(.05), 1500, 5200) * env(.05, .0004, .007) * 1.4, 0), (thump(.12, 300, 140, .02) * .8, 0), (steel(1.6, 1980, .45, .5) * .20, .01)), .5, .45, 1.1)]
S["swordSwing"] = [mix((whoosh(u(.20, .25), 1400, u(4200, 5600), .5) * .8, 0), (whoosh(.22, 400, 1600, .5) * .35, 0), (steel(.35, u(3000, 3400), .07) * .05, .08)) for _ in range(4)]
S["swordHit"] = [room(sat(mix((bp(N(.10), 1800, 8000) * env(.10, .0005, .018) * 1.1, 0), (thump(.3, 170, 60, .05, 26) * .9, 0), (bp(N(.16), 500, 2400) * env(.16, .004, .04) * .8, .012), (steel(.6, u(2300, 2700), .10) * .20, .004)), 2.1), .12, .2, .3) for _ in range(4)]
S["swordClash"] = [room(sat(mix((bp(N(.04), 2500, 12000) * env(.04, .0003, .006) * 1.6, 0), (steel(1.3, u(1750, 2150), .34) * .75, 0), (steel(1.0, u(2700, 3100), .22) * .45, .006), (thump(.12, 260, 120, .02) * .5, 0)), 1.5), .3, .3, .7) for _ in range(3)]
S["smoke"] = [room(sat(mix((thump(.35, 130, 45, .06, 20) * .9, 0), (lp(N(.9), 1100) * env(.9, .01, .22) * 1.5, 0), (hp(N(.9), 3500) * env(.9, .03, .25) * .25, .02), (pops(.3, 50, 1500, 6000) * .5, 0)), 1.5), .2, .25, .5) for _ in range(2)]
S["rubble"] = [room(sat(mix((thump(.6, 90, 34, .12, 14) * .8, 0), *[(lp(N(.12), u(500, 1600)) * env(.12, .001, u(.02, .05)) * u(.6, 1.8), u(0, .55) ** 1.4) for _ in range(16)], (pops(.9, 70, 900, 4200, .006) * .9, .05)), 1.8), .2, .25, .5) for _ in range(3)]
S["thunder"] = [room(sat(mix((bp(N(.10), 800, 7000) * env(.10, .0005, .02) * 1.4, 0), *[(lp(N(1.4), u(120, 420)) * env(1.4, u(.01, .08), u(.25, .5)) * u(1.2, 3), d) for d in (0, .12, .34, .62)]), 1.7), .5, .4, 1.4) for _ in range(2)]
S["wingpass"] = [room(mix((whoosh(1.15, 90, 520, .5) * 1.0, 0), (whoosh(1.0, 400, 1500, .52) * .35, .06), (lp(N(1.2), 110) * np.exp(-((T(1.2) - .6) / .25) ** 2) * 1.6, 0)), .35, .35, .8) for _ in range(2)]
S["drum"] = [room(sat(mix((thump(.5, u(170, 190), 72, .11, 22), 0), (bp(N(.05), 900, 4200) * env(.05, .0005, .009) * .6, 0)), 1.8), .14, .22, .3) for _ in range(3)]
S["throw"] = [mix((whoosh(.34, 200, 1200, .55), 0), (bp(N(.12), 900, 3000) * env(.12, .02, .03) * .4, .02))]
S["fireCast"] = [sat(mix((fire(.9, .22, .22), 0), (whoosh(.5, 150, 900, .7), .1)), 1.7), sat(mix((fire(.8, .16, .24), 0), (whoosh(.4, 180, 1000, .6), .05)), 1.7)]
S["fireBurst"] = [room(sat(mix((thump(1.0, 90, 30, .3, 9) * 1.3, 0), (fire(1.3, .004, .30) * 1.0, 0), (hp(N(.06), 2500) * env(.06, .0005, .012), 0)), 2.6), .3, .35, .8) for _ in range(2)]
t = T(3.6); S["firestorm"] = [room(sat(mix((fire(3.6, .7, .95) * 1.2, 0), (thump(1.6, 70, 26, .5, 5) * 1.8, .72), (fire(1.6, .01, .4), .72), (whoosh(1.2, 90, 600, .6) * 1.2, .1)), 2.2), .4, .35, 1.0)]
S["iceCast"] = [mix((glass(.5, 26, 2600, 9000, .22) * .5, 0), (hp(N(.7), 5200) * env(.7, .25, .14) * .30, 0), (whoosh(.5, 700, 3000, .6) * .3, .05)) for _ in range(2)]
S["iceBurst"] = [room(sat(mix((thump(.6, 140, 45, .13, 16), 0), (hp(N(.12), 1800) * env(.12, .0006, .022) * 1.5, 0), (glass(.35, 60, 1500, 8800, .15) * 1.1, .004), (pops(.6, 160, 2000, 9000) * 2, .02)), 2.0), .3, .35, .8) for _ in range(2)]
S["winter"] = [room(sat(mix((whoosh(1.0, 1200, 5200, .7) * .7, 0), (glass(1.2, 40, 2200, 7000, .5) * .4, .1), (pops(1.4, 220, 1200, 7000, .007) * 2.4 * np.linspace(0, 1, int(1.4 * SR)), .75), (thump(1.4, 95, 28, .4, 7) * 1.7, 1.55), (glass(.5, 90, 1300, 8800, .24) * 1.4, 1.55), (hp(N(.2), 1500) * env(.2, .0006, .05) * 1.6, 1.55)), 2.0), .4, .4, 1.0)]
t = T(1.0); S["charge"] = [np.sin(2 * np.pi * (70 * t + 150 * t ** 3)) * (t / 1.0) ** 1.4 * .5 + bp(N(1.0), 300, 3000) * (t ** 2.2) * .5]; S["slam"] = [room(sat(mix((thump(1.6, 75, 27, .5, 6) * 1.6, 0), (lp(N(.5), 400) * env(.5, .002, .12) * 1.6, 0)), 2.2), .5, .4, 1.2)]
def beat(o): return mix((thump(.25, 68, 42, .06), 0), (thump(.25, 60, 38, .05) * .7, .26))
S["heart"] = [lp(beat(0), 220) * 1.2]
def bell(f, d=1.6): t = T(d); return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / r) for k, a, r in ((1, 1, .7), (2.0, .6, .5), (2.76, .45, .32), (5.4, .25, .16), (.5, .5, .9)))
S["bell"] = [room(mix((bell(590), 0), (hp(N(.02), 3000) * env(.02, .0003, .004) * 2, 0)), .4, .3, .9)]; t = T(.06); S["uiMove"] = [np.sin(2 * np.pi * 1150 * t) * np.exp(-t / .010) * .35 + bp(N(.06), 1800, 5000) * env(.06, .0005, .006) * .25]
S["uiOk"] = [mix((thump(.18, 190, 85, .045), 0), (bp(N(.07), 1500, 5200) * env(.07, .0006, .012) * .7, 0), (bell(880, .5) * .10, .01))]; S["uiBack"] = [thump(.16, 130, 70, .04) * .7]
def loop(x, f=.6): n = int(f * SR); w = np.linspace(0, 1, n); y = x[:-n].copy(); y[:n] = x[:n] * np.sqrt(w) + x[-n:] * np.sqrt(1 - w); return y
t = T(10.6); wind = lp(N(10.6), 420) * (1 + .5 * np.sin(2 * np.pi * t / 5.0)) * .9 + bp(N(10.6), 500, 1200) * .12 * (1 + np.sin(2 * np.pi * t / 3.3)); S["wind"] = [loop(wind) * .5]
# A crowd made from many overlapping local voices, so it sounds like people and not noise
def crowd():
    import sherpa_onnx as so; D = sys.argv[2].rstrip("/") + "/"; tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=D + "model.onnx", voices=D + "voices.bin", tokens=D + "tokens.txt", data_dir=D + "espeak-ng-data", dict_dir=D + "dict", lexicon=D + "lexicon-us-en.txt," + os.path.join(os.path.dirname(os.path.abspath(__file__)), "extra-lexicon.txt"), lang="en-us"), num_threads=2))); v, w = [], []
    from scipy.signal import resample
    for k in range(26):
        for lst, txt in ((v, ["Yeah!", "Come on!", "Woooh!", "Yes!", "Go go go!", "Heeey!"][k % 6]), (w, ["Look at that footwork, he has done this before.", "Who is she? I have never seen her here.", "Move back a little, I cannot see anything.", "He trains up here every single night."][k % 4])): a = tts.generate(txt, sid=int(rng.integers(0, 50)), speed=u(.8, 1.1)); x = np.array(a.samples); lst.append(resample(x, int(len(x) * SR / a.sample_rate * u(.88, 1.14))))
    def lay(src, d, cnt, e): 
        y = np.zeros(int(d * SR) + SR * 6)
        for _ in range(cnt): x = src[rng.integers(len(src))]; i = int(e() * SR); y[i:i + len(x)] += x[:len(y) - i] * u(.2, 1)
        return y[:int(d * SR)]
    rev = lambda x: lp(room(x, .5, 1.6, 1.4), 4200)[:len(x)]
    ch = [rev(lay(v, 2.8, 150, lambda: abs(rng.normal(0, .55)) % 2) * np.exp(-np.maximum(T(2.8) - .9, 0) / .7)) for _ in range(2)]; gasp = [rev(lay(v, 1.4, 60, lambda: u(0, .25)) * env(1.4, .05, .35))]; mur = loop(rev(lay(w, 12.6, 150, lambda: u(0, 11.5)) + .35 * lay(v, 12.6, 26, lambda: u(0, 11.5))), 1.6); return ch, gasp, mur
c, gs, mu = crowd(); S["cheer"], S["gasp"], S["murmur"] = c, gs, [mu]
def zap(d, r, dens=90): t = T(d); buzz = np.sign(np.sin(2 * np.pi * 118 * t + 5 * np.sin(2 * np.pi * 31 * t))) * bp(N(d), 1200, 9000); return bp(buzz, 900, 9500) * env(d, .002, r) * (.55 + .45 * (lp(N(d), 55) > 0)) + pops(d, dens, 2500, 11000, .002) * env(d, .001, r * 1.4) * 2.2
def rip(d): t = T(d); return hp(N(d), 1100) * env(d, .0004, .035) * 2.4 + bp(N(d), 300, 4200) * env(d, .001, .12) * (1 + .8 * np.sin(2 * np.pi * 57 * t)) + thump(d, 120, 30, .26, 9) * 1.5
S["shockCast"] = [mix((thump(.9, 40, 74, .30, 4) * 1.1, 0), (lp(N(.8), 500) * env(.8, .35, .12) * .8, 0), (whoosh(.5, 120, 700, .75) * .7, .15)) for _ in range(2)]
S["shockBurst"] = [room(sat(mix((thump(1.1, 105, 28, .30, 10) * 1.5, 0), (lp(N(.3), 900) * env(.3, .0008, .05) * 1.4, 0), (hp(N(.05), 2200) * env(.05, .0004, .009), 0), (whoosh(.45, 90, 500, .2) * .6, .03)), 2.6), .28, .3, .7) for _ in range(2)]
S["quake"] = [room(sat(mix((thump(1.7, 88, 25, .5, 6) * 1.7, 0), (pops(1.1, 130, 500, 3200, .012) * 1.8, .04), (lp(N(1.4), 260) * env(1.4, .02, .42) * 1.5, .02), (bell(196, 1.4) * .35, 0)), 2.2), .4, .35, 1.0)]
S["zapCast"] = [mix((zap(.55, .22, 60) * .8, 0), (whoosh(.4, 1500, 6000, .7) * .3, 0)) for _ in range(2)]; S["zapBurst"] = [room(sat(mix((rip(.5) * .7, 0), (zap(.5, .10, 140), .01)), 2.2), .16, .25, .5) for _ in range(3)]
S["strike"] = [room(sat(mix((rip(1.0), 0), (zap(.6, .14, 160) * .8, .01), (thump(1.4, 70, 26, .45, 5) * 1.4, .03), (lp(N(1.3), 340) * env(1.3, .03, .35) * 1.2, .05)), 2.4), .45, .4, 1.1) for _ in range(3)]
S["thunder"] = [lp(room(mix((lp(N(4.5), 190) * env(4.5, .25, 1.1) * (1 + .7 * lp(N(4.5), 5) / .02), 0), (thump(2.2, 48, 24, .8, 3) * .6, .1)), .9, .9, 1.6), 420) for _ in range(2)]
rn = N(10.6); S["rain"] = [loop(bp(rn, 1400, 9000) * .55 + lp(N(10.6), 900) * .30 + pops(10.6, 420, 1800, 7000, .0016) * .9)]
# ---------- bone and flesh ----------
# The way fight films do it: a snapped stick of celery (many tiny breaks, each ringing for a few thousandths of a second), a handful of wet gravel, a whip crack on top and a deep body thud underneath.
def snap(n, span, lo, hi, first=1.0):
    """A bone going: one main break, then smaller splinters that come faster and weaker."""
    y = np.zeros(int((span + .06) * SR)); at = np.r_[0, np.sort(u(.004, 1) ** 1.35 * 0 + rng.uniform(.006, span, n - 1))]
    for k, a0 in enumerate(at):
        d = .035; t = T(d); amp = first if k == 0 else u(.22, .75) * (1 - .55 * a0 / span); f = np.exp(u(np.log(lo), np.log(hi))); dry = N(d) * np.exp(-t / u(.0006, .0016)); ring = sum(np.sin(2 * np.pi * f * m * t + u(0, 6)) * np.exp(-t / (u(.002, .0052) / m ** .5)) * g for m, g in ((1, 1), (1.62, .7), (2.71, .5))); g = (hp(dry, 900) * 1.2 + ring * .8) * amp; i = int(a0 * SR); y[i:i + len(g)] += g
    return y / np.abs(y).max()
def squelch(d, r): t = T(d); gr = lp(np.abs(N(d)), 70); gr = np.clip(gr / gr.mean() - .75, 0, 2); return bp(N(d), 260, 1500) * gr * env(d, .004, r) + bp(N(d), 1800, 4200) * gr * env(d, .003, r * .6) * .35
def whip(): return hp(N(.02), 3000) * env(.02, .0002, .0022)
def bone(level, kick=False):
    """0 a jab, 1 a hard blow, 2 the kind that ends a round."""
    n, span = ((5, .038), (11, .085), (20, .17))[level]; f = u(135, 165) * (.86 if kick else 1); d = (.24, .42, .75)[level]
    parts = [(thump(d, f * 1.5, f * .42, (.040, .078, .15)[level], 34) * (1.0, 1.1, 1.25)[level], 0), (whip() * (1.0, 1.3, 1.6)[level], 0), (bp(N(.06), 900, 4200) * env(.06, .0005, .010) * .8, .0005), (squelch((.10, .20, .38)[level], (.025, .05, .10)[level]) * (.5, .9, 1.2)[level], .010)]
    if level: parts += [(thump(.5, 80, 36, .14, 12) * .8, .004)]
    if level == 2: parts += [(thump(1.3, 62, 25, .42, 6) * 1.2, .0)]
    # The break sits on top of the finished thud, not inside it, so it stays sharp on small laptop speakers.
    br = [(snap(n, span, 1100, 4200) * (.95, 1.15, 1.2)[level], .003)]
    if level: br += [(snap(7, .055, 550, 1700) * .75, .010)]
    if level == 2: br += [(snap(16, .13, 700, 3200) * 1.0, .115), (snap(9, .08, 1500, 5200) * .7, .27)]
    crack = np.tanh(mix(*br) * 2.6) * (.62, .72, .78)[level]
    return room(mix((sat(mix(*parts), (1.7, 2.2, 2.6)[level]) * (.55, .62, .66)[level], 0), (crack, 0)), (.08, .13, .30)[level], (.12, .18, .28)[level], (.22, .35, .8)[level])
S["punchLight"] = [bone(0) for _ in range(7)]; S["punchHeavy"] = [bone(1) for _ in range(7)]; S["kickLight"] = [bone(0, 1) for _ in range(6)]; S["kickHeavy"] = [bone(1, 1) for _ in range(7)]; S["counter"] = [room(sat(mix((bone(1), 0), (np.tanh(snap(16, .13, 900, 3600) * 2.4) * .8, .03)), 1.3), .2, .25) for _ in range(3)]; S["finish"] = [bone(2) for _ in range(3)]
# ---------- the knock-out ----------
def ko_call():
    import sherpa_onnx as so; from scipy.signal import resample; D = sys.argv[2].rstrip("/") + "/"; tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=D + "model.onnx", voices=D + "voices.bin", tokens=D + "tokens.txt", data_dir=D + "espeak-ng-data", dict_dir=D + "dict", lexicon=D + "lexicon-us-en.txt", lang="en-us"), num_threads=2)))
    def say(txt, sid, sp, pitch): a = tts.generate(txt, sid=sid, speed=sp); x = np.array(a.samples, float); x = resample(x, int(len(x) * SR / a.sample_rate * pitch)); on = np.where(np.abs(x) > .04 * np.abs(x).max())[0]; return x[max(0, on[0] - 300):on[-1] + 2500] / np.abs(x).max()
    def shout(txt, sp): # one voice, doubled lower and slightly late, then pushed hard
        a, b, c = say(txt, 16, sp, 1.12), say(txt, 14, sp, 1.20), say(txt, 16, sp, 1.12 * 1.5); v = mix((a, 0), (b * .8, .012), (lp(c, 700) * .55, .0)); return sat(hp(v, 70), 3.2)
    k, o = shout("Kay!", .95), shout("Oh!", .62); k = k[:int(.60 * SR)]; k *= np.minimum(1, np.linspace(5, 0, len(k))); return k, o
kk, oo = ko_call(); gap = .80; big = lambda g: mix((thump(1.5, 72, 25, .5, 6) * 1.5 * g, 0), (lp(N(.4), 500) * env(.4, .001, .08) * g, 0), (hp(N(.05), 2500) * env(.05, .0003, .006) * g, 0)); suck = (lambda w: w * np.linspace(0, 1, len(w)) ** 3)(bp(N(.42), 300, 5000)) * .7
S["ko"] = [room(sat(mix((suck, 0), (big(.45), .42), (kk * 1.5, .43), (big(.75), .42 + gap), (oo * 1.7, .43 + gap), (bell(98, 2.4) * .22, .42 + gap)), 1.25), .55, .34, 1.6)]
print("KO: K", round(len(kk) / SR, 2), "O", round(len(oo) / SR, 2), "gap", round(gap, 2))
# ---------- places ----------
for x in ("rain",): S.pop(x, None)
def birds(d=11.0):
    y = lp(N(d), 700) * .05
    for _ in range(26):
        f = u(2300, 5200); n = rng.integers(2, 7); at = u(0, d - 1.2); g = u(.05, .4); rate = u(.07, .15); sl = u(-900, 900)
        for k in range(n): q = u(.04, .09); t = T(q); c = np.sin(2 * np.pi * (f * t + sl * t * t * 4 + 60 * np.sin(2 * np.pi * u(18, 34) * t) / 30)) * np.sin(np.pi * t / q) ** 1.5 * g; i = int((at + k * rate) * SR); y[i:i + len(c)] += c[:max(0, len(y) - i)]
    return loop(room(y, .5, .5, 1.2)[:int(d * SR)], 1)
def waves(d=13.0): t = T(d); s = np.clip(np.sin(2 * np.pi * t / 6.0) * .5 + .5, 0, 1) ** 2.2; s2 = np.clip(np.sin(2 * np.pi * t / 4.0 + 1) * .5 + .5, 0, 1) ** 3; return loop(lp(N(d), 380) * (.5 + s) + bp(N(d), 700, 5200) * s * .30 + bp(N(d), 2000, 8000) * s2 * .10, 1)
def lava(d=9.0): return loop(lp(N(d), 95) * 2.4 + bp(N(d), 60, 260) * .5 * (1 + lp(N(d), 2) * 12) + pops(d, 9, 160, 900, .02) * 1.6 + pops(d, 16, 900, 4200, .003) * .5, 1)
def traffic(d=11.0):
    y = lp(N(d), 210) * 1.1 + bp(N(d), 300, 900) * .05
    for _ in range(7): at, q = u(0, d - 3), u(1.6, 3); t = T(q); c = bp(N(q), 180, u(700, 1300)) * np.sin(np.pi * t / q) ** 2 * u(.1, .3); i = int(at * SR); y[i:i + len(c)] += c
    for f0, at in ((392, 2.2), (330, 7.4)): t = T(.5); c = lp(np.sign(np.sin(2 * np.pi * f0 * t)) + np.sign(np.sin(2 * np.pi * f0 * 1.26 * t)), 900) * np.sin(np.pi * t / .5) ** .4 * .025; i = int(at * SR); y[i:i + len(c)] += c
    return loop(room(y, .6, .4, 1.2)[:int(d * SR)], 1)
S["birds"], S["waves"], S["lava"], S["traffic"] = [birds()], [waves()], [lava()], [traffic()]
gain = dict(finish=1.0, ko=1.0, birds=.5, waves=.6, lava=.6, traffic=.5, uiMove=.5, uiBack=.6, step=.45, wind=.6, murmur=.6, whooshLight=.55, whooshHeavy=.75, land=.7, jump=.6, block=.75)
out, idx, t = [np.zeros(int(.05 * SR))], {}, .05
for k, vs in S.items():
    for x in vs: x = np.asarray(x, float); x = x / (np.abs(x).max() + 1e-9) * .92 * gain.get(k, 1); n = min(300, len(x) // 8); 
    for x in vs:
        x = np.asarray(x, float); x = x / (np.abs(x).max() + 1e-9) * .92 * gain.get(k, 1); lp_ = k in ("wind", "murmur", "birds", "waves", "lava", "traffic"); n = min(400, len(x) // 8)
        if not lp_: x[-n:] *= np.linspace(1, 0, n)
        idx.setdefault(k, []).append([round(t, 4), round(len(x) / SR, 4)]); pad = np.zeros(int(.08 * SR)); out += [x, pad]; t += (len(x) + len(pad)) / SR
y = np.concatenate(out); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "112k", f"{OUT}/sfx.mp3"], input=y.astype("<f4").tobytes(), check=True); json.dump(idx, open(f"{OUT}/sfx.json", "w"), separators=(",", ":")); print("sfx", round(t, 1), "s", sum(map(len, idx.values())), "sounds in", len(idx), "groups")
