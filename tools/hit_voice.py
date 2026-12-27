"""How a fighter sounds when they are hit, by how hard: hurtLight, hurt, hurtHeavy, hurtSpecial (a power), down (hitting the floor), rise (getting up), and fall (knocked out). Attacks and speech stay as they are.
Two sources, mixed: CC0 recordings of real people, and pain words ("Agh!", "Oof!") read in the fighter's own designed voice, so that each one still sounds like themselves.
Every candidate is measured, and anything that swells, lingers, rises in pitch or is mostly breath is thrown away: pain starts at once, drops, and stops.
usage: python hit_voice.py <same first five arguments as make_cast.py> <cache of designed voices> [fighter ...]"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); src = open(HERE + "/make_cast.py").read().split("from cast import CAST")[0]; __file__ = HERE + "/make_cast.py"; CACHE = sys.argv[6]; WANT = sys.argv[7:]; exec(src)
from cast import CAST, RISE
EV = ("hurtLight", "hurt", "hurtHeavy", "hurtSpecial", "down", "rise", "fall"); OLD = ("attack", "heavy", "hurt", "hurtHeavy", "block", "fall") + EV
# longest seconds, latest peak, how many, pitch over the speaking voice, how loud
BAND = dict(hurtLight=(.24, .07, 6, 1.10, .62), hurt=(.34, .08, 6, 1.25, .80), hurtHeavy=(.52, .10, 5, 1.45, 1.0), hurtSpecial=(.72, .12, 3, 1.55, 1.0), down=(.30, .08, 3, 1.05, .85), fall=(.95, .14, 2, 1.45, 1.0))
STRIKE = dict(attack=(.26, .07, 6, 1.15, .62), heavy=(.44, .09, 4, 1.35, .95))      # striking out, for those whose old shouts were too drawn out
SAY = dict(hurtLight=["Tch!", "Ugh!", "Hngh!", "Ngh!"], hurt=["Ugh!", "Agh!", "Gah!", "Urgh!"], hurtHeavy=["Argh!", "Aagh!", "Gaah!", "Aargh!"], hurtSpecial=["Aaargh!", "Raaagh!"], down=["Oof!", "Ugh!"], fall=["Aaargh!", "Nooo!"], attack=["Hup!", "Tss!", "Hya!", "Ha!"], heavy=["Hyah!", "Rah!", "Haa!"])
def env(x, n=220): return np.sqrt(np.convolve(x ** 2, np.ones(n) / n, "same") + 1e-12)
def cut(x, most):
    """From the attack of the sound to its own end, faded if it runs past `most` seconds."""
    x = trim(x); e = env(x); k = int(np.argmax(e[:int(.5 * SR)])); a = np.where(e[:k] < e[k] * .12)[0]; x = x[max(0, (a[-1] if len(a) else 0) - 180):]; e = env(x); k = int(np.argmax(e[:int(.5 * SR)])); z = np.where(e[k:] < e[k] * .07)[0]; n = min(int(most * SR), k + (z[0] if len(z) else len(x)) + 900); x = x[:n].copy(); f = min(len(x) // 2, int(.10 * SR)); x[-f:] *= np.linspace(1, 0, f) ** 1.4; return x
def f0(x):
    y = resample_poly(x, 160, 441); o = []
    for i in range(0, max(1, len(y) - 640), 128):
        w = y[i:i + 640]; w = w * np.hanning(len(w)); a = np.fft.irfft(np.abs(np.fft.rfft(w, 2048)) ** 2)[:240]
        if np.sqrt((w ** 2).mean()) < .01: continue
        k = 26 + int(np.argmax(a[26:200])); o.append((16000 / k, a[k] / (a[0] + 1e-9)))
    return np.array(o) if o else np.zeros((0, 2))
def measure(x):
    e = env(x); k = int(np.argmax(e)); d = len(np.where(e > e[k] * .18)[0]) / SR; t = f0(x); v = t[t[:, 1] > .42] if len(t) else t; h = float(np.median(t[:, 1])) if len(t) else 0
    m = float(np.median(v[:, 0])) if len(v) > 1 else 0; n = max(1, len(v) // 3); slope = float(np.median(v[-n:, 0]) / np.median(v[:n, 0])) if len(v) > 4 else .9; wob = float(np.std(np.log2(v[:, 0])) * 12) if len(v) > 4 else 3
    S = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2; q = np.fft.rfftfreq(len(x), 1 / SR); bite = float(S[(q > 1500) & (q < 6000)].sum() / (S[(q > 120) & (q < 1500)].sum() + 1e-9))
    held = len(v) * 128 / 16000 if wob < .8 else 0; return dict(peak=k / SR, dur=d, pitch=m, slope=slope, voiced=len(v) / max(1, len(t)), harm=h, bite=bite, held=held)
def bands(x): y = resample_poly(x, 160, 441); y = np.r_[y, np.zeros(max(0, 4096 - len(y)))][:9000]; F = np.abs(np.fft.rfft(y, 16384)); b = np.geomspace(12, 7000, 25).astype(int); v = np.log(np.array([F[b[i]:b[i + 1] + 1].mean() for i in range(24)]) + 1e-5); return (v - v.mean()) / (v.std() + 1e-6)
def ok(m, ev, base):
    most, late, _, up, _ = {**BAND, **STRIKE}[ev]; why = []
    if m["peak"] > late: why.append("swells")
    if m["dur"] < max(.045, most * .28 if ev in ("hurtHeavy", "hurtSpecial", "fall") else 0): why.append("too short")
    if m["slope"] > 1.10: why.append("rises")
    if m["held"] > (.16 if ev not in ("hurtSpecial", "fall") else .30): why.append("held note")
    if m["voiced"] < .22 and not (m["dur"] < .11 and m["bite"] > .3): why.append("only breath")
    if m["pitch"] and not base * .75 < m["pitch"] < base * 2.0: why.append("not her pitch")
    if m["bite"] < .035: why.append("soft")
    return why
rec = {}
def recording(f):
    if f not in rec: rec[f] = trim(rd(f"{CRY}/{f}.mp3"))
    return rec[f]
FAM = dict(aya=("templar", "warrior", "rogue"), seoyeon=("rogue", "warrior"), camille=("templar", "rogue"), lin=("warrior", "templar"), nadia=("warrior", "templar"), zaryab=("shaman", "rogue"), dorian=("templar", "warrior"), matteo=("druid", "templar"), vikram=("necromancer", "warrior"), thiago=("rogue", "shaman"), ahmed=("warrior", "templar"))
report = {}
for name in WANT or list(FAM):
    c = CAST[name]; af = c.get("af", ""); rf = f"{CACHE}/ref_{name}.npz"
    if not os.path.exists(rf): np.savez(rf, **voice(c))
    V = {k: v for k, v in np.load(rf).items()}; base = float(np.median(pitch(V["talk"]))); sex = c["cries"][0].split("_")[0]; mine = who(V["shout"])
    idx = json.load(open(f"{OUT}/voice_{name}.json")); x = rd(f"{OUT}/voice_{name}.mp3"); todo = {**(STRIKE if name in ('aya', 'seoyeon', 'camille', 'lin') else {}), **BAND}; keep = [k for k in idx if k not in EV and k not in todo]; end = max(s + d for ev in keep for s, d in idx[ev]) if name else 0
    for ev in ("hurtLight", "hurtSpecial", "down", "rise"): idx.pop(ev, None)
    out = []; t = 0.0; new = {}
    def add(ev, y): global t; y = y.astype("f4"); g = np.zeros(int(.10 * SR), "f4"); new.setdefault(ev, []).append([round(t, 4), round(len(y) / SR, 4)]); out.extend([y, g]); t += (len(y) + len(g)) / SR
    for ev in keep:                                     # speech, attacks and blocks are carried over untouched
        for s, d in idx[ev]: add(ev, x[int(s * SR):int((s + d) * SR)])
    used = set(); report[name] = dict(base=round(base))
    for ev, (most, late, many, up, loud) in todo.items():
        pool = []; thrown = {}
        def offer(y, src, tag):
            if len(y) < .04 * SR: return
            y = shape(y, "shout" if ev not in ("hurtLight", "down", "attack") else "talk", af, 1.1); y = cut(y, most); m = measure(y); why = ok(m, ev, base)
            for w in why: thrown[w] = thrown.get(w, 0) + 1
            sc = -abs(np.log2(max(60, m["pitch"] or base) / (base * up))) * 1.1 - max(0, m["peak"] - .03) * 6 - max(0, m["slope"] - .97) * 2 + min(.5, m["bite"]) * .8 - abs(m["dur"] - most * .55) * 1.5 - len(why) * 3; pool.append((sc, y, src, tag, m, why))
        for fam in FAM[name]:
            for kind in (("effort",) if ev in STRIKE else ("hurt",) if ev != "down" else ("hurt", "effort")):
                for i in (1, 2, 3):
                    f = f"{sex}_{fam}_{kind}_{i}"; r = recording(f); p = pitch(cut(r, .5)); st0 = 12 * np.log2(base * up / max(60, np.median(p))); st0 = float(np.clip(st0, -5, 4))
                    for j, tp in enumerate((1.0, 1.18) if ev in ("hurtLight", "hurt", "down", "attack") else (.88, 1.0)): offer(semis(r, st0 + (-.6, .7)[j], tp), f, "rec")
        for w in SAY[ev]:
            for q in range(9):
                y = speak(w, V["shout"], 900 + q * 23 + len(w)); d = len(y) / SR
                if d > 1.5: continue
                offer(semis(y, 1.0 if up > 1.3 else .3, 1.28 if ev in ("hurtLight", "hurt", "down", "attack") else 1.08), f"{w}{q}", "tts")
        pool.sort(key=lambda z: -z[0]); got = []; nt = 0
        for lap in (0, 1, 2):
            for sc, y, src, tag, m, why in pool:
                if len(got) >= many: break
                if why and (lap < 2 or set(why) - {"soft", "not her pitch", "too short"}): continue      # never one that swells, lingers, rises or breathes
                if (src, ev) in used or (lap == 0 and src in {u for u, _ in used}): continue
                if tag == "rec" and sum(g[3] == "rec" for g in got) >= (many + 1) // 2 and lap == 0: continue
                if tag == "tts" and sum(g[2][:-1] == src[:-1] for g in got) >= 2 and lap == 0: continue
                b = bands(y)
                if got and min(np.sqrt(((b - g[6]) ** 2).mean()) for g in got) < (.42 if lap == 0 else .28): continue
                got.append((sc, y, src, tag, m, why, b)); used.add((src, ev))
        for g in got: add(ev, g[1] * loud)
        report[name][ev] = [dict(src=g[2], **{k: round(v, 2) for k, v in g[4].items()}, bad=g[5]) for g in got]; report[name][ev + "_thrown"] = thrown
        print(name, ev, f"{len(got)}/{many}", [(g[2], round(g[4]["dur"], 2), round(g[4]["pitch"]), g[5]) for g in got], "thrown", thrown, flush=True)
    for text in RISE[name]:                             # getting up: a word or two, through the teeth
        best = max(((close(hear(y), text) * 2 + float(who(y) @ mine) - len(y) / SR * .25, y) for y in (speak(text, V["shout"], 300 + q * 19) for q in range(5))), key=lambda z: z[0])[1]; add("rise", shape(best, "talk", af, 1.1) * .9)
    x = np.concatenate(out); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "88k", f"{OUT}/voice_{name}.mp3"], input=x.astype("<f4").tobytes(), check=True); json.dump(new, open(f"{OUT}/voice_{name}.json", "w"), separators=(",", ":"))
json.dump(report, open(CACHE + "/hits.json", "w"), indent=1)
