"""Rebuilds how one fighter sounds in a fight (attack, heavy, hurt, hurtHeavy, block, fall) and leaves every spoken line alone.
Short, sharp recordings kept whole, at the pitch of the fighter's own voice, and short battle words read in that voice so she does not only grunt.
usage: python battle_voice.py <same first five arguments as make_cast.py>"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); src = open(HERE + "/make_cast.py").read().split("from cast import CAST")[0]; __file__ = HERE + "/make_cast.py"; exec(src)
from cast import CAST, BATTLE
def crisp(f, st, tempo, most):
    """Starts on the attack of the sound, keeps its own ending, and only fades what runs past `most` seconds."""
    x = trim(semis(rd(f"{CRY}/{f}.mp3"), st, tempo)); e = np.convolve(x ** 2, np.ones(400) / 400, "same"); k = int(np.argmax(e)); a = np.where(e[:k] < e[k] * .035)[0]; x = x[max(0, (a[-1] if len(a) else 0) - 250):]; n = int(most * SR)
    if len(x) > n: x = x[:n] * np.r_[np.ones(n - n // 2), np.linspace(1, 0, n // 2) ** 1.6]
    return x
for name, b in BATTLE.items():
    c = CAST[name]; af = c.get("af", "") + b.get("af", ""); V = voice(c); ident = who(V["shout"]); x = rd(f"{OUT}/voice_{name}.mp3"); idx = json.load(open(f"{OUT}/voice_{name}.json")); cries = ("attack", "heavy", "hurt", "hurtHeavy", "block", "fall"); end = min(s for ev in cries for s, _ in idx[ev]); spoken = max(s + d for ev in idx if ev not in cries for s, d in idx[ev]); assert spoken <= end; out = [x[:int(end * SR)]]; t = len(out[0]) / SR
    for ev in cries: idx[ev] = []
    def add(ev, y):
        global t
        y = y.astype("f4"); idx[ev].append([round(t, 4), round(len(y) / SR, 4)]); g = np.zeros(int(.12 * SR), "f4"); out.extend([y, g]); t += (len(y) + len(g)) / SR
    for ev, L in b["cries"].items():
        for f, st, tempo, most in L: add(ev, shape(crisp(f, st, tempo, most), "shout" if ev in ("heavy", "hurtHeavy", "fall") else "talk", af, 1.15) * (.7 if ev == "block" else 1))
    for ev, L in b["words"].items():
        for text in L:
            best = None
            for q in range(22):
                y = speak(text, V["shout"], 500 + q * 17); d = len(y) / SR
                if not .16 < d < 1.0: continue
                h = hear(y); p = pitch(y); sc = close(h, text) * 2.4 + float(who(y) @ ident) * .8 - max(0, d - .55) * 1.6 - .4 * (len(words(h).split()) != len(words(text).split())) + min(.5, np.percentile(p, 90) / np.percentile(p, 10) - 1) * .5
                if best is None or sc > best[0]: best = (sc, y, h, d)
            if close(best[2], text) < .7: print("  left out, unclear:", text, "|", best[2]); continue
            said = []
            for tp in (1.3, 1.2, 1.1, 1.0):      # as quick as it can be and still be understood
                y = shape(semis(best[1], 1.6, tp), "shout", af + ",highpass=f=150,equalizer=f=2200:t=q:w=.9:g=4,treble=g=3:f=5000", 1.05); said.append((close(hear(y), text), y))
                if said[-1][0] > .95: break
            y = max(said, key=lambda z: z[0])[1]
            add(ev, y); print("  ", ev, text, "|", best[2], "| after shaping:", hear(y), "|", round(len(y) / SR, 2), flush=True)
    x = np.concatenate(out); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "88k", f"{OUT}/voice_{name}.mp3"], input=x.astype("<f4").tobytes(), check=True); json.dump(idx, open(f"{OUT}/voice_{name}.json", "w"), separators=(",", ":")); print(name, round(len(x) / SR, 1), "s", {k: len(idx[k]) for k in cries})
