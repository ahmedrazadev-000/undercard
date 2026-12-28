"""What the boss shouts from the sky (event "reign"). Added at the end of his voice file; needs the same first five arguments as make_cast.py."""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); src = open(HERE + "/make_cast.py").read().split("from cast import CAST")[0]; __file__ = HERE + "/make_cast.py"; exec(src)
from cast import CAST; from voicelab import beast
LP = HERE + "/../src/characters/lines.json"; LINES = json.load(open(LP)); c = CAST["ahmed"]; V = voice(c); ident = who(V["shout"]); f = f"{OUT}/voice_ahmed"; x = rd(f + ".mp3"); idx = json.load(open(f + ".json")); out = [x]; t = len(x) / SR; idx["reign"] = []; LINES["ahmed"]["reign"] = []
for text in ("There is nowhere to hide!", "The sky belongs to me now!", "You cannot run from me!", "Do not look away from me!"):
    best = None
    for q in range(8):
        y = speak(text, V["shout"], 700 + q * 23); d = len(y) / SR
        if not .3 < d < 3: continue
        sc = close(hear(y), text) * 2.4 + float(who(y) @ ident) * .9
        if best is None or sc > best[0]: best = (sc, y)
        if sc > 2.95: break
    if close(hear(best[1]), text) < .8: print('left out:', text); continue
    y = beast(shape(best[1], "shout", c["af"], 1.1).astype("f8")).astype("f4"); print(text, "|", hear(y), round(len(y) / SR, 2)); idx["reign"].append([round(t, 4), round(len(y) / SR, 4)]); LINES["ahmed"]["reign"].append(text); g = np.zeros(int(.12 * SR), "f4"); out += [y, g]; t += (len(y) + len(g)) / SR
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "112k", f + ".mp3"], input=np.concatenate(out).astype("<f4").tobytes(), check=True); json.dump(idx, open(f + ".json", "w"), separators=(",", ":")); json.dump(LINES, open(LP, "w"), indent=1, ensure_ascii=False)
