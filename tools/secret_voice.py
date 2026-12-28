"""Adds the short calls for hidden moves (and the boss's last words) to each fighter's voice. Existing recordings stay as they are; new ones go at the end.
usage: python secret_voice.py <same first five arguments as make_cast.py> [fighter ...]"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); PICK = sys.argv[6:]; sys.argv = sys.argv[:6]; src = open(HERE + "/make_cast.py").read().split("from cast import CAST")[0]; __file__ = HERE + "/make_cast.py"; exec(src)
from cast import CAST
SAY = dict(zaryab=(["Too hot for you!"], ["This is for my brother!"]), aya=(["You are too slow."], ["Be still."]), dorian=(["Good night!"], ["That is the bell!"]), seoyeon=(["Lights out!"], ["Catch me if you can!"]), matteo=(["One cut."], ["Fall like a shadow."]), camille=(["Surprise!"], ["Look behind you!"]), vikram=(["Target down!"], ["Full power!"]), thiago=(["Dance with me!"], ["Feel the rhythm!"]), lin=(["Let it go."], ["Back to the earth."]), nadia=(["The storm is here!"], ["The desert wins!"]), ahmed=(["Kneel before me!"], ["You are nothing!"]))
LP = HERE + "/../src/characters/lines.json"; LINES = json.load(open(LP))
for name, (a, b) in SAY.items():
    if PICK and name not in PICK: continue
    c = CAST[name]; af = c.get("af", ""); V = voice(c); ident = who(V["shout"]); x = rd(f"{OUT}/voice_{name}.mp3"); idx = json.load(open(f"{OUT}/voice_{name}.json")); out = [x]; t = len(x) / SR
    for ev, text in [("secret1", a[0]), ("secret2", b[0])] + (([("defeat", "No! Nobody finishes me!"), ("notover", "This is not over.")] if name == "ahmed" and "defeat" not in idx else [])):
        best = None
        for q in range(6):
            y = speak(text, V["shout"], 900 + q * 23); d = len(y) / SR
            if not .3 < d < 3: continue
            sc = close(hear(y), text) * 2.4 + float(who(y) @ ident) * .9 - max(0, d - 1.5) * .8
            if best is None or sc > best[0]: best = (sc, y)
            if best[0] > 2.85: break
        y = shape(semis(best[1], 0, 1.06), "shout", af, 1.1).astype("f4"); idx[ev] = [[round(t, 4), round(len(y) / SR, 4)]]; g = np.zeros(int(.12 * SR), "f4"); out += [y, g]; t += (len(y) + len(g)) / SR; LINES[name][ev] = [text]; print(name, ev, text, "|", hear(y), "|", round(len(y) / SR, 2), flush=True)
    x = np.concatenate(out); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "88k", f"{OUT}/voice_{name}.mp3"], input=x.astype("<f4").tobytes(), check=True); json.dump(idx, open(f"{OUT}/voice_{name}.json", "w"), separators=(",", ":")); json.dump(LINES, open(LP, "w"), indent=1, ensure_ascii=False)
