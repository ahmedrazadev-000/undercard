"""Every blow in the game, made again from scratch. The old ones had two thirds of their strength below 200 Hz, which small speakers cannot play, and a click on top, so what was left was a tick.
Here a blow is what a microphone beside a boxer hears: the hand arrives over some milliseconds instead of in one, flesh gives way, air is pushed out, the frame behind it booms, and the weight is audible between 120 and 900 Hz, where every speaker works. Bone is a dull crunch inside the blow, never a snap on top of it.
Groups are replaced under their old names, so every mode, film and hold that uses them changes with them; new ones are added for head, body and for what the other one is made of. usage: python impacts.py <audio dir> [--measure]"""
import sys, json, subprocess, numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, lfilter
A = sys.argv[1]; SR = 44100; rng = np.random.default_rng(2027); T = lambda d: np.arange(int(d * SR)) / SR; N = lambda d: rng.standard_normal(int(d * SR)); u = lambda a, b: rng.uniform(a, b); pick = lambda *L: L[rng.integers(len(L))]
flt = lambda x, f, k, o=2: sosfilt(butter(o, f, k, fs=SR, output="sos"), x); lp = lambda x, f, o=2: flt(x, f, "low", o); hp = lambda x, f, o=2: flt(x, f, "high", o); bp = lambda x, a, b, o=2: flt(x, [a, b], "band", o)
def mix(*p): n = max(len(x) + int(o * SR) for x, o in p); y = np.zeros(n); [y.__setitem__(slice(int(o * SR), int(o * SR) + len(x)), y[int(o * SR):int(o * SR) + len(x)] + x) for x, o in p]; return y
unit = lambda x: x / (np.abs(x).max() + 1e-9); sat = lambda x, k: np.tanh(k * unit(x)) / np.tanh(k)
def swell(d, a, r, p=1.0): t = T(d); return np.sin(np.clip(t / a, 0, 1) * np.pi / 2) ** 2 * np.exp(-(np.maximum(t - a, 0) / r) ** p)
def rough(n, hz): k = int(SR / hz); v = np.repeat(rng.uniform(.3, 1, n // k + 3), k)[:n]; return np.convolve(v, np.ones(k) / k, "same")
def boom(f, drop, r, d, a=.004):
    """The frame behind the flesh. Driven so that its overtones carry it where the deep tone cannot be heard."""
    t = T(d); ph = 2 * np.pi * np.cumsum(f * (1 + drop * np.exp(-t / .018))) / SR; x = np.sin(ph + u(0, .6)) * swell(d, a, r); return .62 * x + .55 * np.tanh(x * 3.2 + .35) * np.exp(-t / (r * 1.3)) - .55 * np.tanh(.35) * np.exp(-t / (r * 1.3)) + .30 * np.sin(2.31 * ph + 1) * swell(d, a, r * .5)
def flesh(d, a, r, lo, hi): n = int(d * SR); x = bp(N(d), lo, hi) * swell(d, a, r, .9) * rough(n, u(90, 160)); return x
def slap(d, f, w, a, r): return bp(N(d), f / w, f * w, 1) * swell(d, a, r)
def crunch_(d, span, lo, hi, dens):
    """Bone and gristle: so many small breaks that none of them is heard alone, and none of them bright."""
    y = np.zeros(int((d + .1) * SR)); k = int(dens * span)
    for _ in range(k): at = u(0, 1) ** 1.5 * span; L = u(.006, .016); g = bp(N(.03), lo, hi, 1) * swell(.03, u(.0012, .003), L) * u(.25, 1) * (1 - .6 * at / span); i = int(at * SR); y[i:i + len(g)] += g
    return lp(y[:int(d * SR)], hi * 1.1, 3)
def air(d, r): return bp(N(d), 300, 1500, 1) * swell(d, .010, r)      # what is pushed out from between them
def space(x, d, g, dark=3000):
    ir = N(d) * np.exp(-T(d) / (d * .28)); ir[:int(.006 * SR)] = 0; ir = lp(ir, dark); ir /= np.sqrt((ir ** 2).sum()) + 1e-9; w = fftconvolve(x, ir); return np.r_[x, np.zeros(len(w) - len(x))] + g * w
def blow(force, where="fist", size=1.0):
    """force 0 a jab, 1 hard, 2 the end of a round. where: fist, kick, body, head."""
    F = dict(fist=(178, 1), kick=(142, 1.15), body=(128, 1.2), head=(212, .85))[where]; f = F[0] * u(.90, 1.10) / size; d = (.30, .46, .80)[force]; r = (.030, .052, .095)[force] * F[1]; a = (.0028, .0036, .0045)[force]
    P = [(boom(f, (.35, .55, .8)[force], r, d, a) * (.85, 1.0, 1.1)[force], 0), (unit(flesh(d * .8, a, r * .85, 190, 950)) * (.80, .85, .85)[force], u(0, .0015)), (unit(slap(.09, dict(fist=1350, kick=1000, body=720, head=1650)[where] * u(.85, 1.15), 1.7, .0018, u(.009, .015) * F[1])) * dict(fist=.70, kick=.72, body=.46, head=.70)[where], u(0, .002)), (unit(bp(N(.10), 1700, 4200, 1) * swell(.10, .0022, u(.010, .018))) * dict(fist=.26, kick=.24, body=.13, head=.24)[where] * (1, 1.25, 1.5)[force], u(.0005, .003)), (unit(air(.16, .035 * F[1])) * dict(fist=.16, kick=.26, body=.40, head=.10)[where], .008)]
    if force: P += [(boom(f * .52, .35, r * 1.5, d, .007) * (.55, .9)[force - 1], .004), (unit(crunch_(.20, (.045, .11)[force - 1], 380, 1500, 620)) * (dict(fist=.34, kick=.34, body=.26, head=.46)[where] + (force - 1) * .16), .007)]
    if force == 2: P += [(boom(46, .5, .26, d, .010) * .9, .002), (unit(flesh(.4, .02, .12, 120, 500)) * .5, .035), (unit(crunch_(.35, .16, 260, 950, 420)) * .45, .07)]
    return space(sat(mix(*P), (1.5, 1.9, 2.3)[force]), (.12, .20, .55)[force], (.10, .15, .24)[force])
modes = lambda d, L, r: sum(a * np.sin(2 * np.pi * f * u(.985, 1.015) * T(d) + u(0, 6)) * np.exp(-T(d) / (r * k)) for f, a, k in L) * swell(d, .0016, 9)
def metal(h, f):  # a fist on plate: dull and heavy, damped by the body inside it
    d = .34 + .22 * h; return space(sat(mix((modes(d, [(f, 1, 1), (f * 1.47, .7, .8), (f * 2.09, .5, .55), (f * 2.93, .30, .35), (f * 4.1, .14, .2)], .050 + .05 * h), 0), (boom(f * .55, .4, .05 + .03 * h, d), 0), (unit(slap(.07, 1100, 1.8, .0015, .010)) * .35, 0), (lp(modes(d, [(f * 1.9, .3, 1), (f * 2.6, .2, .8)], .03), 1800), .022)), 1.6), .22, .16, 3600)
def stone(h, f): return space(sat(mix((boom(f, .3, .045 + .03 * h, .45), 0), (modes(.3, [(f * 2.6, .6, 1), (f * 4.3, .4, .7), (f * 6.9, .22, .5)], .016), 0), (unit(crunch_(.3, .07 + .08 * h, 320, 1900, 500)) * .55, .006), *[(lp(bp(N(.05), 300, 1400, 1) * swell(.05, .002, u(.008, .02)), 1700) * u(.2, .6), u(.06, .26)) for _ in range(2 + 4 * h)]), 1.7), .25, .16)
def hide(h, f): return space(sat(mix((boom(f, .35, .06 + .03 * h, .42, .006), 0), (unit(flesh(.3, .006, .05, 130, 620)) * .9, 0), (lp(unit(bp(N(.22), 900, 2600, 1) * swell(.22, .012, .045) * rough(int(.22 * SR), 60)), 2600) * .22, .01)), 1.5), .14, .10, 2200)
def guard(h, f): return space(sat(mix((boom(f, .25, .030 + .022 * h, .30), 0), (unit(flesh(.2, .003, .024 + .012 * h, 240, 1100)) * .8, .001), (unit(slap(.06, 900 * u(.85, 1.2), 1.6, .002, .010)) * .34, 0), *([(boom(f * .5, .3, .07, .3, .008) * .6, .004)] if h else [])), 1.6), .14, .12)
def body_down(h): f = u(74, 92); return space(sat(mix((boom(f, .6, .10 + .05 * h, .7, .008), 0), (unit(flesh(.45, .010, .08, 110, 620)) * .95, .002), (boom(f * 1.5, .3, .05, .4, .008) * .5, u(.07, .11)), (unit(flesh(.25, .006, .045, 160, 800)) * .45, u(.08, .12)), (unit(bp(N(.35), 500, 1900, 1) * swell(.35, .05, .07)) * .16, .05)), 1.7), .32, .18, 2400)
def slam_(): return space(sat(mix((boom(52, .8, .34, 1.5, .008) * 1.1, 0), (boom(96, .5, .14, .9, .006), .002), (unit(flesh(.7, .010, .14, 90, 520)) * .9, .003), (unit(crunch_(.6, .30, 200, 1100, 190)) * .35, .03)), 2.0), .9, .30, 2000)
def wall_(): return space(sat(mix((body_down(1), 0), (unit(crunch_(.5, .26, 220, 1500, 260)) * .5, .02), *[(lp(N(.06) * swell(.06, .003, .018), 1100) * u(.1, .4), u(.15, .5)) for _ in range(7)]), 1.4), .30, .2, 2600)
S = dict(punchLight=[blow(0, "fist", u(.94, 1.06)) for _ in range(9)], punchHeavy=[blow(1, "fist", u(.94, 1.06)) for _ in range(8)], kickLight=[blow(0, "kick", u(.94, 1.06)) for _ in range(8)], kickHeavy=[blow(1, "kick", u(.94, 1.06)) for _ in range(8)],
  bodyLight=[blow(0, "body") for _ in range(6)], bodyHeavy=[blow(1, "body") for _ in range(6)], headLight=[blow(0, "head") for _ in range(6)], headHeavy=[blow(1, "head") for _ in range(6)], counter=[mix((blow(1, "head"), 0), (blow(1, "body") * .7, .012)) for _ in range(4)], finish=[blow(2, pick("head", "body", "fist"), 1.05) for _ in range(4)],
  crunch=[space(sat(mix((unit(crunch_(.3, .13, 260, 1300, 520)), 0), (boom(112 * u(.9, 1.1), .4, .06, .35) * .8, 0), (unit(flesh(.22, .008, .05, 180, 800)) * .6, .01)), 1.6), .16, .12) for _ in range(5)],
  hitMetal=[metal(h, u(205, 320)) for h in (0, 0, 0, 1, 1, 1)], hitStone=[stone(h, u(105, 150)) for h in (0, 0, 0, 1, 1, 1)], hitHide=[hide(h, u(100, 140)) for h in (0, 0, 0, 1, 1, 1)],
  block=[guard(0, u(190, 260)) for _ in range(7)], blockHeavy=[guard(1, u(140, 180)) for _ in range(6)], blockMetal=[metal(h, u(290, 400)) for h in (0, 0, 1, 1)], blockStone=[stone(0, u(140, 180)) for _ in range(4)],
  fall=[body_down(i % 2) for i in range(5)], slam=[slam_() for _ in range(3)], wall=[wall_() for _ in range(3)])
GOAL = dict(punchLight=-16.5, kickLight=-16, bodyLight=-16.5, headLight=-16.5, punchHeavy=-13, kickHeavy=-12.7, bodyHeavy=-13, headHeavy=-13, counter=-12.4, finish=-12, crunch=-17, hitMetal=-18, hitStone=-18, hitHide=-18, block=-21, blockHeavy=-17, blockMetal=-21, blockStone=-19, fall=-16, slam=-13.5, wall=-15)
def heard(y):
    """Loudest 50 ms, weighted like an ear (K)."""
    z = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y)); return 10 * np.log10(np.convolve(z ** 2, np.ones(2205) / 2205, "same").max() + 1e-12)
def table(get, names):
    for k in names:
        R = []; Z = []
        for y in get(k): F = np.abs(np.fft.rfft(y, 1 << 17)) ** 2; q = np.fft.rfftfreq(1 << 17, 1 / SR); s = F.sum(); w = y[:int(.1 * SR)]; e = np.abs(y); R.append((F[q < 150].sum() / s, F[(q >= 150) & (q < 1200)].sum() / s, F[q > 2500].sum() / s, np.abs(y).max() / np.sqrt((w ** 2).mean() + 1e-12), np.argmax(e > e.max() * .5) / SR * 1000, heard(y))); Z.append(np.log(np.add.reduceat(F, np.searchsorted(q, np.geomspace(60, 9000, 24))) + 1e-9))
        R = np.array(R); print(f"{k:11} x{len(R)}  below150 {R[:,0].mean():.2f}  150-1200 {R[:,1].mean():.2f}  above2500 {R[:,2].mean():.3f}  crest {R[:,3].mean():.1f}  attack {R[:,4].mean():.1f} ms  loud {R[:,5].mean():.1f} +-{R[:,5].std():.1f}")
J = json.load(open(f"{A}/sfx.json")); x = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f"{A}/sfx.mp3", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"], capture_output=True, check=True).stdout, "<f4").astype(float); old = lambda k: [x[int(s * SR):int((s + d) * SR)] for s, d in J[k]]
print("BEFORE"); table(old, [k for k in S if k in J])
if "--measure" in sys.argv: sys.exit()
def done(k, y):
    y = hp(np.r_[y], 38); y = y * np.r_[np.ones(len(y) - 900), np.linspace(1, 0, 900)]; y = y[:len(y) - int(np.argmax(np.abs(y[::-1]) > np.abs(y).max() * .004))]; f = min(900, len(y) // 5); y[-f:] *= np.linspace(1, 0, f); g = 10 ** ((GOAL[k] - heard(y)) / 20); y = y * g; m = np.abs(y).max()
    return y if m < .88 else np.tanh(y / m * 1.15) / np.tanh(1.15) * .88
S = {k: [done(k, y) for y in L] for k, L in S.items()}; print("AFTER"); table(lambda k: S[k], S)
out, I, t = [np.zeros(int(.05 * SR))], {}, .05
for k in list(J) + [k for k in S if k not in J]:
    for y in S.get(k) or old(k): I.setdefault(k, []).append([round(t, 4), round(len(y) / SR, 4)]); pad = np.zeros(int(.08 * SR)); out += [y, pad]; t += (len(y) + len(pad)) / SR
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "128k", f"{A}/sfx.mp3"], input=np.concatenate(out).astype("<f4").tobytes(), check=True); json.dump(I, open(f"{A}/sfx.json", "w"), separators=(",", ":")); print(round(t, 1), "s", len(I), "groups")
