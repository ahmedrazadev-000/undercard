"""Re-reads single lines that came out unclear and splices them into a finished voice file, without redoing the whole cast.
usage: python fix_lines.py <same first five arguments as make_cast.py>      (edit FIX first; the new words must already be in cast.py)"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); src = open(HERE + "/make_cast.py").read().split("from cast import CAST")[0]; ARGS = sys.argv; __file__ = HERE + "/make_cast.py"; exec(src)
from cast import CAST
FIX = [("zaryab", "combo", 1), ("zaryab", "special2", 0), ("seoyeon", "counter", 0), ("seoyeon", "counter", 1), ("seoyeon", "combo", 0), ("seoyeon", "low", 1), ("seoyeon", "win", 0), ("matteo", "combo", 0), ("matteo", "low", 0), ("camille", "rage", 0), ("vikram", "low", 1), ("thiago", "lose", 0), ("ahmed", "special1", 0), ("ahmed", "intro", 2)]
for name in dict.fromkeys(f[0] for f in FIX):
    c = CAST[name]; V = voice(c); ident = {k: who(V[k]) for k in V}; x = rd(f"{OUT}/voice_{name}.mp3"); idx = json.load(open(f"{OUT}/voice_{name}.json"))
    for _, ev, i in [f for f in FIX if f[0] == name]:
        l = c["lines"][ev][i]; text, kind = (l, "talk") if isinstance(l, str) else (l[0], l[1]); n = len(words(text).replace(" ", "")); best = None
        for t in range(16):
            y = speak(text, V[kind if t % 3 else "talk"], 900 + t * 13); d = len(y) / SR
            if not .035 * n < d < .13 * n + 1.1: continue
            h = hear(y); sc = close(h, text) * 2 + float(who(y) @ ident[kind]) * .6
            if best is None or sc > best[0]: best = (sc, y, h)
            if close(h, text) > .97 and t > 5: break
        y = shape(best[1], kind, c.get("af", ""), c.get("drive", 1)).astype("f4"); at = len(x) / SR; idx[ev][i] = [round(at + .04, 4), round(len(y) / SR, 4)]; x = np.concatenate([x, np.zeros(int(.04 * SR), "f4"), y, np.zeros(int(.12 * SR), "f4")]); print(name, ev, "|", text, "|", best[2], "|", round(len(y) / SR, 2), flush=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "88k", f"{OUT}/voice_{name}.mp3"], input=x.astype("<f4").tobytes(), check=True); json.dump(idx, open(f"{OUT}/voice_{name}.json", "w"), separators=(",", ":"))
