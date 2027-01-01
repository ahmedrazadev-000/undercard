"""The announcer of the big moments: K.O., You win, rounds, Ready, Fight. A designed voice (no real person, no recording of another game), read many times and the strongest clear reading kept; then built the way film trailers are: the voice, the same voice a fifth lower under it, two late doubles for width, grit, a short dark hall, and an impact of our own below it.
And two more victory lines for every fighter, in their own voice, each after a breath of their own.
usage: python announce.py <audio dir> [lines]"""
import sys, os, json, subprocess; sys.argv, A = [sys.argv[0], sys.argv[1]], sys.argv[1:]; from record import *; from scipy.signal import fftconvolve; OUT = A[0]; rng = np.random.default_rng(8)
T_ = lambda d: np.arange(int(d * SR)) / SR; lo = lambda x, f: sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x); hi_ = lambda x, f: sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x)
def mixd(*p): n = max(len(x) + int(o * SR) for x, o in p); y = np.zeros(n); [y.__setitem__(slice(int(o * SR), int(o * SR) + len(x)), y[int(o * SR):int(o * SR) + len(x)] + x) for x, o in p]; return y
rms = lambda x: np.sqrt((x[np.abs(x) > .05 * np.abs(x).max()] ** 2).mean()) + 1e-9; unit = lambda x: x / rms(x) * .16
def best(text, heard, speeds=(.82, .9, 1.0), who='announcer'):
    """Clear first, then deep, falling and forceful."""
    top = None
    for sp in speeds:
        for q in range(6):
            f = f"{CACHE}/an_{hashlib.md5(f'{text}{sp}{q}{who}'.encode()).hexdigest()[:12]}.npy"
            if os.path.exists(f): x = np.load(f).astype('f8')
            else: x = trim(say(NAMES.index(who), text, sp, 60 + q * 19), .01, .12); np.save(f, x.astype('f4'))
            s = near(hear(x), heard); p = f0s(x); e = np.sqrt(np.convolve(x ** 2, np.ones(882) / 882, 'same')); fall = 12 * np.log2(np.median(p[:max(2, len(p) // 3)]) / np.median(p[-max(2, len(p) // 3):])); sc = 4 * min(s, .9) + .10 * np.clip(fall, -6, 8) + .25 * np.log2(140 / np.median(p)) * 2 + .6 * (np.argmax(e) < len(e) * .6) + .3 * np.clip(len(x) / SR, .3, 1.1)
            if top is None or sc > top[0]: top = (sc, x, s, sp, q)
    print('  ', text, 'heard', round(top[2], 2), 'speed', top[3], round(len(top[1]) / SR, 2), 's', flush=True); return top[1]
def boom(d, f, r, k=1.0): t = T_(d); ph = 2 * np.pi * np.cumsum(f * (1 + 1.1 * np.exp(-t / .03))) / SR; x = np.sin(ph) * np.exp(-t / r) * np.minimum(1, t / .004); return k * (.8 * x + .5 * (np.tanh(3.2 * x + .3) - np.tanh(.3)) * np.exp(-t / (r * .6)))
def crash(d, r): n = rng.standard_normal(int(d * SR)); return lo(hi_(n, 180), 2600) * np.exp(-T_(d) / r) * np.minimum(1, T_(d) / .003)
def hall(x, d, g, dark=2600): ir = rng.standard_normal(int(d * SR)) * np.exp(-T_(d) / (d * .26)); ir[:int(.018 * SR)] = 0; ir = lo(hi_(ir, 160), dark); ir /= np.sqrt((ir ** 2).sum()); w = fftconvolve(x, ir); return np.r_[x, np.zeros(len(w) - len(x))] + g * w
C = dict(V['announcer'], size=.80, eq=(5, 0, 4.0, 1), weight=1.25, grit=.34, low=52); fir = None
def voice_(x, size=.80, push=.8):
    global fir; y = body(x, size); fir = fir if fir is not None else match([body(best(t, h), .80) for t, h in (("Round one!", "round one"), ("Fight!", "fight"), ("You win!", "you win"))], C)[0]; main = master(y, C, fir, -13.5, push); low = lo(body(x, size * .70), 1500); l = fit(body(x, size * .985), len(main)); r = fit(body(x, size * 1.015), len(main)); out = mixd((unit(main), 0), (unit(low) * .42, .004), (unit(hi_(l, 300)) * .20, .017), (unit(hi_(r, 300)) * .20, .029)); return np.tanh(out / np.abs(out).max() * 1.5) / np.tanh(1.5)
def done(y, goal, tail_=.22):
    y = hi_(y, 34); f = int(tail_ * SR); y = y[:len(y) - int(np.argmax(np.abs(y[::-1]) > np.abs(y).max() * .006))]; f = min(f, len(y) // 3); y[-f:] *= np.linspace(1, 0, f) ** 1.5; y = y * 10 ** ((goal - loud(y)) / 20); pad = 6000
    return fit(ff(np.r_[y, np.zeros(pad)], "acompressor=threshold=-16dB:ratio=3:attack=4:release=120:knee=5,alimiter=limit=0.84:attack=4:release=80:level=disabled:latency=1:asc=1"), len(y))
call = lambda text, heard, big=.35, speeds=(.9, 1.0), goal=-12.5, h=.7: done(hall(mixd((voice_(best(text, heard, speeds)), 0), (boom(.9, 58, .20, big), 0), (crash(.5, .09) * big * .30, 0)), h, .20), goal)
def put(name, new, cut=(), lips=None):
    """Replaces or adds sounds in a voice file and leaves the others as they are."""
    f = f"{OUT}/voice_{name}"; J = json.load(open(f + '.json')); X = rd(f + '.mp3'); o, I, L, t = [np.zeros(int(.05 * SR))], {}, {}, .05
    for ev in [k for k in J if k != 'lip' and k not in cut] + [k for k in new if k not in J]:
        R = new.get(ev) if ev in new and not (lips and ev in lips) else [X[int(s * SR):int((s + d) * SR)] for s, d in J.get(ev, [])] + (new.get(ev, []) if lips else []); K = (J.get('lip', {}).get(ev) or []) + ((lips or {}).get(ev) or [])
        for i, y in enumerate(R): I.setdefault(ev, []).append([round(t, 4), round(len(y) / SR, 4)]); o += [y, np.zeros(int(.12 * SR))]; t += (len(y) + int(.12 * SR)) / SR; L.setdefault(ev, []).append(K[i] if i < len(K) else align.track(y, SR, None))
    z = np.concatenate(o).astype('<f4'); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "144k", f + '.mp3'], input=z.tobytes(), check=True); I['lip'] = L; json.dump(I, open(f + '.json', 'w'), separators=(',', ':')); print(name, round(t, 1), 's', {k: len(v) for k, v in I.items() if k in new}, 'peak', round(float(np.abs(z).max()), 2), flush=True)
if 'lines' not in A:
    N = dict(round1=[call("Round one!", "round one")], round2=[call("Round two!", "round two")], round3=[call("Round three!", "round three")], final=[call("Final round!", "final round", .55, (.82, .9), -12, .9)], ready=[call("Ready?", "ready", .18, (.95, 1.05), -14, .4)], fight=[call("Fight!", "fight", .9, (.8, .9), -11, .9)],
      youwin=[call("You win!", "you win", .9, (.78, .86), -11.3, 1.3)], youlose=[call("You lose.", "you lose", .6, (.78, .86), -12.8, 1.3)], time=[call("Time up!", "time up", .5)], draw=[call("Draw!", "draw", .5)], perfect=[call("Perfect!", "perfect", .7, (.82, .9), -11.8, 1.0)])
    put('announcer', N, cut=('round3',) if False else ())
    # K.O.: the two letters strike with the two on the screen (.42 and 1.22 s in, see .banner.ko in style.css)
    k, o = voice_(best("Kay!", "kay", (.75, .85, .95)), .74, 1.0), voice_(best("Oh!", "oh", (.6, .7, .8)), .72, 1.0); k = k[:int(.62 * SR)]; k[-4000:] *= np.linspace(1, 0, 4000); O = int(1.15 * SR); o = fit(stretch(o, max(1.0, 1.0 / (len(o) / SR))), O); o[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR)) ** 1.3
    suck = lo(hi_(rng.standard_normal(int(.42 * SR)), 260), 3800) * np.linspace(0, 1, int(.42 * SR)) ** 3.2 * .22; hit = lambda g: mixd((boom(1.9, 46, .50, 1.1 * g), 0), (boom(.8, 92, .16, .7 * g), 0), (crash(1.1, .20) * .42 * g, 0)); drone = np.sin(2 * np.pi * 55 * T_(3.4)) * .10 * np.minimum(1, T_(3.4) / .8) * np.exp(-np.maximum(0, T_(3.4) - 1.4) / .8)
    KO = done(hall(mixd((suck, 0), (hit(.55), .42), (k * 1.05, .425), (hit(1.0), 1.22), (o * 1.15, 1.225), (drone, .42)), 1.8, .26, 2300), -10.8, 1.2); WIN = None
    f = f"{OUT}/sfx"; J = json.load(open(f + '.json')); X = rd(f + '.mp3'); o_, I, t = [np.zeros(int(.05 * SR))], {}, .05
    for g in J:
        for y in ([KO] if g == 'ko' else [X[int(s * SR):int((s + d) * SR)] for s, d in J[g]]): I.setdefault(g, []).append([round(t, 4), round(len(y) / SR, 4)]); o_ += [y, np.zeros(int(.08 * SR))]; t += (len(y) + int(.08 * SR)) / SR
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-q:a", "1", f + '.mp3'], input=np.concatenate(o_).astype('<f4').tobytes(), check=True); json.dump(I, open(f + '.json', 'w'), separators=(',', ':')); e = np.sqrt(np.convolve(KO ** 2, np.ones(441) / 441, 'same')); print('KO', round(len(KO) / SR, 2), 's peak', round(float(np.abs(KO).max()), 2), 'K at', round(float(np.argmax(e[:int(1.1 * SR)] > e.max() * .5) / SR), 2), 'O at', round(1.1 + float(np.argmax(e[int(1.1 * SR):] > e.max() * .75) / SR), 2)); sys.exit()
# ---- two more victory lines each
WIN = dict(zaryab=["One more round in me. Always one more.", "You hit hard. I have been hit harder."], aya=["Breathe out. It is finished.", "You were warm. That was your mistake."], dorian=["Ha! Still got it!", "My knees hate me. My fists do not."], seoyeon=["Too slow! Even the replay will miss it!", "Okay, who is next?"], matteo=["Count the cuts later.", "Silence. That is how I sign my work."], camille=["Too easy, darling.", "Save me a dance next time."], vikram=["Target down. Area secure.", "You fought well. You lost better."], thiago=["Hear that? That is the whole street singing!", "Ha ha! Now that was a dance!"], lin=["Thank you for the lesson.", "Strong roots. Weak balance."], nadia=["Sleep under the sand.", "My sister would be proud of this one."], ahmed=["Kneel. You have earned that much.", "Is that all this city has?"], titan=["Resistance ended.", "Damage taken: acceptable."], vorga=["I have eaten storms. You were a breeze.", "Run and tell the others."], drakor=["On your knees. That is where empires end.", "Write his name small."], magnar=["Mountains do not celebrate.", "You broke. Stone does not."], volt=["Blink, and you missed it!", "Still charged. Who is next?"], iron=["I have held this gate for forty winters.", "Strong arms, boy. Come back with a plan."], star=["Ha! Shake hands! Good heart!", "That is how we finish a class!"], rime=["Cold, is it not?", "Lie still. The snow does the rest."], beast=["Run next time.", "Good bones."])
LN = json.load(open(LP))
for n, W_ in WIN.items():
    have = LN[n]['win']; W_ = [w for w in W_ if w not in have]
    if not W_: continue
    a = CRY[n][0]; Y, K = [], []
    for i, w in enumerate(W_):
        y, tr, J = finish(n, w, kindof(w)); br = tail(onset(rd(f"{CR}/{a}_effort_{1 + i}.mp3")), .34, .6); br = hi_(lo(br, 3800), 220); br = br / (np.abs(br).max() + 1e-9) * .10; gap = int(.10 * SR); z = np.r_[br, np.zeros(gap), y]; Y.append(z); K.append('_0' * round(len(br) / SR / .02 + gap / SR / .02) + tr); print('  ', n, w, '| heard', J['heard'], J['ok'], flush=True)
        L_ = round(len(z) / SR / .02) * 2; K[-1] = (K[-1] + '_0' * 99)[:L_]
    LN[n]['win'] = have + W_; put(n, dict(win=Y), lips=dict(win=K))
json.dump(LN, open(LP, 'w'), indent=1, ensure_ascii=False)
