"""Records the story (story_build.py writes the list). Every line is read in the fighter's own designed voice, checked by a speech recogniser, and read again if the words are not clear. Finished lines are kept, so it can be stopped and started.
usage: python story_voice.py <same first five arguments as make_cast.py> <list.json> <cache dir> [chapter ...]"""
import sys, os, json, time; HERE = os.path.dirname(os.path.abspath(__file__)); src = open(HERE + "/make_cast.py").read().split("from cast import CAST")[0]; __file__ = HERE + "/make_cast.py"; LIST, CACHE = sys.argv[6:8]; ONLY_ = sys.argv[8:]; exec(src)
from cast import CAST
def trim(x): i = np.where(np.abs(x) > .010)[0]; return x[max(0, i[0] - 2200):i[-1] + 3500] if len(i) else x      # a softer cut than the shouts need: first consonants stay
os.makedirs(CACHE, exist_ok=True); SAY = {"Seo-yeon": "Suh yun", "Ji-won": "Jee won", "Saqqara": "Sakkara", "Giulia": "Julia", "Mei": "May", "Hina": "Heena", "Zaryab": "Zaryab", "Kade": "Cade", "...": ".", "Noiret": "Nwahray"}
def spoken(t):
    for a, b in SAY.items(): t = re.sub(r"\b" + re.escape(a) + r"\b", b, t)
    return t
REF = {}
def refs(w):
    if w not in REF:
        f = f"{CACHE}/ref_{w}.npz"
        if not os.path.exists(f): V = voice(CAST["announcer" if w == "narrator" else w]); np.savez(f, **V)
        z = np.load(f); REF[w] = {k: z[k] for k in z}
    return REF[w]
data = json.load(open(LIST)); log = CACHE + "/log.json"; L_ = json.load(open(log)) if os.path.exists(log) else {}; t0 = time.time(); done = 0; tot = sum(len(v) for v in data.values())
for ch, lines in data.items():
    if ONLY_ and ch not in ONLY_: continue
    for i, (w, mood, text) in enumerate(lines):
        key = f"{w}|{mood}|{text}"; import hashlib; f = f"{CACHE}/{hashlib.md5(key.encode()).hexdigest()[:14]}.npy"; done += 1
        if os.path.exists(f): continue
        c = CAST["announcer" if w == "narrator" else w]; kind = "shout" if mood in ("roar", "angry") and w != "narrator" else "talk"; V = refs(w); say = spoken(text); n = len(words(say).replace(" ", "")); best = None
        for q in range(5):
            y = speak(say, V[kind if q < 3 else "talk"], 40 + q * 31 + i); d = len(y) / SR
            if not .03 * n < d < .16 * n + 1.4: continue
            h = hear(y); s = close(h, say)
            if best is None or s > best[0]: best = (s, y, h)
            if s > .90: break
        if best is None: best = (0, y, "?")
        np.save(f, shape(best[1], kind, c.get("af", "") if w != "narrator" else "", c.get("drive", 1) if w != "narrator" else 1).astype("f4")); L_[key] = [round(best[0], 2), best[2], round(len(best[1]) / SR, 2), ch]; json.dump(L_, open(log, "w"), ensure_ascii=False)
        if done % 10 == 0: print(f"{done}/{tot} {ch} {round(time.time() - t0)}s", flush=True)
print("DONE", flush=True)
