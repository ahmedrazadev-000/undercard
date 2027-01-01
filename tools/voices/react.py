"""How the women sound when something happens to them, by what it is: light, hard and heavy blows, a kick to the body, being grabbed, thrown, hit by lightning, fire, ice or an explosion, landing on the floor, getting up, guarding, striking.
Three sources for every fighter: her own two families of CC0 recordings of real people, one she shares for small efforts, and her own designed voice saying short hard words. Each sound is built for its situation, then measured. Whatever swells, is held like a note, rises, is mostly breath, is too high for her or wanders is thrown away. No two takes of one situation come from the same source.
usage: python react.py <audio dir> [--measure] [name ...]      --measure only prints what is there"""
import sys, os, json, subprocess; sys.argv, A = [sys.argv[0], sys.argv[1]], sys.argv[1:]; from record import *
OUT = A[0]; ONLY = '--measure' in A; WHO = [a for a in A[1:] if a[0] != '-'] or ['aya', 'seoyeon', 'camille', 'lin', 'nadia', 'star']
# fam: recordings. words: what her throat does, hard and short. up: cry over speech. hard: how dry and clipped. grit: how tight the throat gets. slow: a big body takes longer.
ID = dict(
  aya=dict(fam=("necromancer", "druid", "templar"), up=1.30, hard=1.25, grit=.08, slow=.92, hit=["Kuh!", "Tch!", "Guh!", "Ngh!"], big=["Gah!", "Kaah!", "Guaah!"], go=["Hup!", "Sei!", "Hah!", "Toh!"]),          # exact and cold: she gives nothing away
  seoyeon=dict(fam=("rogue", "cleric", "warrior"), up=1.26, hard=1.1, grit=.0, slow=.88, hit=["Ack!", "Oof!", "Ugh!", "Tsk!"], big=["Agh!", "Gaah!", "Yagh!"], go=["Hat!", "Yah!", "Hey!", "Tah!"]),               # quick, more annoyed than hurt
  camille=dict(fam=("templar", "shaman", "druid"), up=1.24, hard=1.35, grit=.05, slow=.95, hit=["Tss!", "Hmph!", "Khh!", "Ugh!"], big=["Argh!", "Gah!", "Raah!"], go=["Hup!", "Ha!", "Hoh!", "Tah!"]),             # low and controlled, through the teeth
  lin=dict(fam=("warrior", "templar", "cleric"), up=1.30, hard=1.0, grit=.04, slow=1.05, hit=["Hoh!", "Ugh!", "Hmf!", "Uh!"], big=["Hoagh!", "Gah!", "Haagh!"], go=["Hai!", "Hah!", "Hoh!", "Ho!"]),                 # from the belly, like a teacher
  nadia=dict(fam=("shaman", "warrior", "necromancer"), up=1.34, hard=1.15, grit=.30, slow=1.10, hit=["Gruh!", "Argh!", "Ruh!", "Ugh!"], big=["Raagh!", "Graah!", "Aargh!"], go=["Rah!", "Hrah!", "Gah!", "Hah!"]),  # heavy and angry
  star=dict(fam=("pyromancer", "rogue", "shaman"), up=1.32, hard=1.0, grit=.06, slow=1.0, hit=["Oof!", "Agh!", "Uh!", "Hey!"], big=["Waagh!", "Gaah!", "Aagh!"], go=["Oy!", "Hah!", "Oss!", "Yah!"]))                  # open, loud, a fighter of the ring
# seconds at most, how many, loudness, pitch over her own cry, where it comes from, stretch
SIT = dict(hurtLight=(.22, 8, -16.0, 1.0, 'hit', .85), hurt=(.32, 8, -14.0, 1.03, 'hit', 1.0), hurtHeavy=(.52, 6, -12.2, 1.08, 'big', 1.15), hurtBody=(.34, 6, -13.6, .88, 'body', 1.0), hurtSpecial=(.75, 4, -11.8, 1.10, 'big', 1.4),
  shock=(.62, 4, -12.2, 1.10, 'big', 1.2), burn=(.58, 4, -12.2, 1.12, 'big', 1.1), freeze=(.36, 4, -13.5, 1.06, 'hit', 1.0), blast=(.66, 4, -11.8, 1.05, 'big', 1.25), grabbed=(.30, 4, -15.0, .95, 'strain', 1.0), thrown=(.46, 4, -13.2, 1.12, 'big', 1.0),
  down=(.34, 5, -14.2, .84, 'body', 1.0), rise=(.46, 4, -15.5, .90, 'strain', 1.25), block=(.20, 5, -17.5, .94, 'strain', .8), attack=(.28, 8, -15.0, 1.04, 'go', .9), heavy=(.50, 6, -12.4, 1.10, 'go', 1.2), fall=(1.05, 3, -11.8, 1.06, 'big', 1.9))
env = lambda x, n=220: np.sqrt(np.convolve(x ** 2, np.ones(n) / n, "same") + 1e-12)
def pitch_track(x):
    y = sosfilt(butter(3, 1100, fs=SR, output="sos"), x)[::4]; sr = SR / 4; T_ = []; e = env(x, 882)[::4]
    for i in range(0, len(y) - 420, 80):
        if e[i + 210] < .16 * e.max(): continue
        w = y[i:i + 420] * np.hanning(420); a = np.fft.irfft(np.abs(np.fft.rfft(w, 1024)) ** 2)[:160]; a = a / np.correlate(np.hanning(420), np.hanning(420), 'full')[419:579] * np.sum(np.hanning(420) ** 2) / (a[0] + 1e-12); k = 20 + int(np.argmax(a[20:118])); T_.append((sr / k, a[k]))
    return np.array(T_) if T_ else np.zeros((0, 2))
def measure(x):
    e = env(x); k = int(np.argmax(e)); on = np.where(e > e[k] * .15)[0]; t = pitch_track(x); v = t[t[:, 1] > .55] if len(t) else t; n = len(v); S = np.abs(np.fft.rfft(x * np.hanning(len(x)), max(8192, len(x)))) ** 2; q = np.fft.rfftfreq(max(8192, len(x)), 1 / SR); tot = S[(q > 80) & (q < 12000)].sum() + 1e-12
    st = 12 * np.log2(v[:, 0] / np.median(v[:, 0])) if n else np.zeros(1); run = best = 0
    for a, b in zip(st[:-1], st[1:]): run = run + 1 if abs(b - a) < .22 else 0; best = max(best, run)
    p = float(np.median(v[:, 0])) if n > 2 else 0; third = max(1, n // 3); return dict(len=(on[-1] - on[0]) / SR, peak=(k - on[0]) / SR, pitch=p, top=float(np.percentile(v[:, 0], 92)) if n > 2 else 0, rise=float(12 * np.log2(np.median(v[-third:, 0]) / np.median(v[:third, 0]))) if n > 5 else 0, held=best * 80 * 4 / SR, voice=n / max(1, len(t)), air=float(S[q > 5000].sum() / tot), body=float(S[(q > 150) & (q < 900)].sum() / tot))
def wrong(m, ev, base):
    most = SIT[ev][0]; w = []; long_ = ev in ('hurtHeavy', 'hurtSpecial', 'fall', 'burn', 'blast', 'heavy')
    if m['peak'] > (.10 if not long_ else .16): w.append('swells')
    if m['held'] > (.11 if not long_ else .17): w.append('held note')
    if m['rise'] > 2.2: w.append('rises')
    if m['voice'] < .30 and not (ev in ('hurtLight', 'block', 'freeze') and m['len'] < .12): w.append('breath')
    if m['air'] > .34: w.append('hiss')
    if m['pitch'] and m['pitch'] > min(415, base * 1.75): w.append('too high')
    if m['pitch'] and m['pitch'] < base * .62: w.append('not hers')
    if m['len'] < (.05 if not long_ else .13): w.append('blip')
    if m['len'] > most * 1.25: w.append('lingers')
    return w
def dry(x, most, hard):
    """Pain starts at once, drops and stops: from its own attack, with a falling end."""
    x = onset(x); n = min(len(x), int(most * SR)); x = x[:n].copy(); e = env(x); k = int(np.argmax(e)); t = np.arange(n) / SR; x *= np.exp(-np.maximum(0, t - k / SR - .03) * 2.2 * hard / most * .9); f = max(200, int(n * .32)); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 1.5; x[:60] *= np.linspace(0, 1, 60); return x
def bend(x, semis):
    """The pitch falls through the sound by this much: nobody holds a note when they are hit."""
    n = len(x); r = 2 ** (np.linspace(semis * .35, -semis * .65, n) / 12); p = np.cumsum(r); p = p / p[-1] * (n - 1); return np.interp(p, np.arange(n), x)
def situ(ev, x, rng):
    """What the thing that hit her does to the voice."""
    n = len(x); t = np.arange(n) / SR
    if ev == 'shock': a = np.interp(t, np.arange(0, t[-1] + .03, .024), rng.uniform(.25, 1, len(np.arange(0, t[-1] + .03, .024)))) if n > 2000 else 1; g = .5 + .5 * np.sign(np.sin(2 * np.pi * rng.uniform(21, 26) * t + .6 * np.sin(2 * np.pi * 7 * t))); g = np.convolve(g, np.ones(260) / 260, 'same'); return x * (.30 + .70 * g) * a      # the muscles lock and let go
    if ev == 'freeze': g = np.exp(-np.maximum(0, t - .09) * 9); return x * (g + .30 * (.5 + .5 * np.sin(2 * np.pi * 13 * t)) * (t > .09) * np.exp(-np.maximum(0, t - .09) * 5))        # cut short, then a shiver
    if ev == 'burn': return x * (.86 + .14 * np.sin(2 * np.pi * 9 * t + 1))
    if ev in ('blast', 'thrown'): return x * (1 + .5 * np.exp(-t * 26))
    if ev in ('hurtBody', 'down'): y = sosfilt(butter(2, 2600, fs=SR, output='sos'), x); k = np.exp(-t * 9)[:n]; return y * (.55 + .45 * k) + x * .30      # the air goes out
    if ev in ('grabbed', 'rise', 'block'): return np.tanh(x / (np.abs(x).max() + 1e-9) * 1.8) * .5
    return x
def words(n, L, top):
    o = []
    for w in L:
        for q in range(7):
            f = f"{CACHE}/re_{hashlib.md5(f'{n}{w}{q}{V[n]}'.encode()).hexdigest()[:12]}.npy"
            if os.path.exists(f): x = np.load(f).astype('f8')
            else: x = trim(say(NAMES.index(n), w, 1.06 + .05 * (q % 3), 700 + q * 31), .01, .05); np.save(f, x.astype('f4'))
            if .05 * SR < len(x) < top * SR: o.append((f'{w}{q}', body(x, V[n]['size'])))
    return o
def report(n, idx, x, base):
    """What is heard now, in numbers."""
    R = {}
    for ev in SIT:
        if ev not in idx: continue
        M = [measure(x[int(s * SR):int((s + d) * SR)]) for s, d in idx[ev]]; L = [loud(x[int(s * SR):int((s + d) * SR)]) for s, d in idx[ev]]; W = [wrong(m, ev, base) for m in M]; R[ev] = dict(n=len(M), pitch=round(float(np.median([m['pitch'] for m in M if m['pitch']] or [0]))), len=round(float(np.mean([m['len'] for m in M])), 2), spread=round(float(np.ptp(L)), 1), bad=sum(bool(w) for w in W), why=sorted({z for w in W for z in w}))
    return R
ALL = {}
for n in WHO:
    c = V[n]; I = ID[n]; idx = json.load(open(f"{OUT}/voice_{n}.json")); X = rd(f"{OUT}/voice_{n}.mp3"); talk = [X[int(s * SR):int((s + d) * SR)] for ev in ('intro', 'counter', 'win') for s, d in idx[ev]]; base = float(np.median([np.median(f0s(t)) for t in talk])); before = report(n, idx, X, base)
    if ONLY: print(n, round(base), 'Hz', 'takes', sum(r['n'] for r in before.values()), 'faults', sum(r['bad'] for r in before.values()), {k: (r['n'], r['pitch'], r['len'], r['spread'], r['bad'], r['why']) for k, r in before.items()}, flush=True); ALL[n] = before; continue
    rng = np.random.default_rng(len(n) * 7 + ord(n[0])); REC = {k: [(f"{f}_{k}_{i}", onset(rd(f"{CR}/female_{f}_{k}_{i}.mp3"))) for f in I['fam'] for i in (1, 2, 3)] for k in ('hurt', 'effort')}; OWN = {k: words(n, I[k], .9) for k in ('hit', 'big', 'go')}; raw = dict(c, eq=(c['eq'][0], 0, 1, 0), grit=c['grit'] + I['grit']); cry = base * I['up']
    fir, _ = match([body(x, float(np.clip(cry / np.median(f0s(x)), .7, 1.25))) for k in REC.values() for _, x in k if len(x) > 5000] + [x for k in OWN.values() for _, x in k if len(x) > 5000][:12], raw); new = {}; why = {}; used = {}
    for ev, (most, many, lv, up, src, st) in SIT.items():
        most *= I['slow']; pool = []; S = {'hit': REC['hurt'] + OWN['hit'], 'big': REC['hurt'] + OWN['big'], 'body': REC['hurt'] + OWN['hit'], 'strain': REC['effort'] + OWN['hit'], 'go': REC['effort'] + OWN['go']}[src]
        for tag, x in S:
            p = float(np.median(f0s(x))); r = float(np.clip(cry * up / p, .66, 1.26)) * 2 ** (rng.uniform(-.7, .7) / 12); y = body(x, r); y = stretch(y, st * I['slow'] * rng.uniform(.92, 1.08)) if abs(st - 1) > .06 and len(y) > 3000 else y; y = situ(ev, bend(dry(y, most, I['hard']), rng.uniform(1.2, 3.2)), rng)
            if len(y) < 1800: continue
            y = master(y, raw, fir, lv, .55 if src == 'big' or ev == 'heavy' else .2); m = measure(y); w = wrong(m, ev, base)
            for z in w: why[z] = why.get(z, 0) + 1
            hers = abs(12 * np.log2((m['pitch'] or cry) / (cry * up))); pool.append((-len(w) * 6 - hers * .25 - abs(m['len'] - most * .62) * 3 - m['held'] * 6 - max(0, m['rise']) * .3 + m['body'] * .8 - used.get(tag, 0) * 1.1 - (.0 if tag[0].islower() else .5), tag, y, w))
        pool.sort(key=lambda z: -z[0]); got = [z for z in pool if not z[3]][:many]
        if len(got) < min(3, many): got = pool[:min(3, many)]; print('   short of', n, ev, [z[3] for z in got])
        for z in got: used[z[1]] = used.get(z[1], 0) + 1
        new[ev] = got
    # the old cries go, every spoken line stays as it is
    out, J, lip, t = [np.zeros(int(.05 * SR))], {}, {}, .05
    def add(ev, y, track): global t; J.setdefault(ev, []).append([round(t, 4), round(len(y) / SR, 4)]); lip.setdefault(ev, []).append(track); out.extend([y, np.zeros(int(.12 * SR))]); t += (len(y) + int(.12 * SR)) / SR
    for ev in idx:
        if ev == 'lip' or ev in SIT: continue
        for i, (s, d) in enumerate(idx[ev]): add(ev, X[int(s * SR):int((s + d) * SR)], idx['lip'][ev][i])
    for ev, L in new.items():
        for _, _, y, _ in L: add(ev, y, align.track(y, SR, None))
    z = np.concatenate(out).astype('<f4'); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "144k", f"{OUT}/voice_{n}.mp3"], input=z.tobytes(), check=True); J['lip'] = lip; json.dump(J, open(f"{OUT}/voice_{n}.json", "w"), separators=(",", ":")); Y = rd(f"{OUT}/voice_{n}.mp3"); after = report(n, J, Y, base); ALL[n] = dict(base=round(base), before=before, after=after, thrown=why)
    print(n, round(base), 'Hz | before', sum(r['n'] for r in before.values()), 'takes', sum(r['bad'] for r in before.values()), 'faulty | after', sum(r['n'] for r in after.values()), 'takes', sum(r['bad'] for r in after.values()), 'faulty', {k: (r['n'], r['pitch'], r['len'], r['spread'], r['bad'], r['why']) for k, r in after.items()}, '| thrown away', why, flush=True)
json.dump(ALL, open('/tmp/react.json' if not ONLY else '/tmp/react_m.json', 'w'), indent=1)
