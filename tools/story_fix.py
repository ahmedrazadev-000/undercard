"""Reads the unclear story lines again. Numbers written as digits count as heard; a line also has to begin and end with its own words.
usage: python story_fix.py <same arguments as story_voice.py>"""
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); __file__ = HERE + "/story_voice.py"; exec(open(__file__).read().split("data = json.load")[0]); __import__("builtins"); import hashlib
data = json.load(open(LIST)); log = CACHE + "/log.json"; L_ = json.load(open(log)) if os.path.exists(log) else {}
UK = {"kilometres": "kilometers", "metres": "meters", "practised": "practiced", "cheque": "check", "licence": "license", "realise": "realize"}
ONE = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TEN = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()
def num(n): return ONE[n] if n < 20 else (TEN[n // 10] + (" " + ONE[n % 10] if n % 10 else "")) if n < 100 else (ONE[n // 100] + " hundred" + (" and " + num(n % 100) if n % 100 else "")) if n < 1000 else num(n // 1000) + " thousand" + (" " + num(n % 1000) if n % 1000 else "")
def norm(t):
    t = t.lower().replace("$", "").replace("i'm", "i am").replace("it's", "it is").replace("she's", "she is").replace("that's", "that is"); t = re.sub(r"(\d),(\d)", r"\1\2", t); t = re.sub(r"\d+", lambda m: num(int(m[0])) if int(m[0]) < 10 ** 6 else m[0], t)
    for a, b in UK.items(): t = t.replace(a, b)
    return re.sub(r"[^a-z ]", " ", t).split()
def judge(h, want):
    a, b = norm(h), norm(want); s = difflib.SequenceMatcher(None, "".join(a), "".join(b)).ratio(); ends = [difflib.SequenceMatcher(None, "".join(a[:2]), "".join(b[:2])).ratio(), difflib.SequenceMatcher(None, "".join(a[-2:]), "".join(b[-2:])).ratio()] if a and b else [0, 0]; return s + .12 * min(ends) - .12
todo = [(ch, w, m, t) for ch, L in data.items() for w, m, t in L if not (f"{w}|{m}|{t}" in L_ and judge(L_[f"{w}|{m}|{t}"][1], spoken(t)) > .90)]
print(len(todo), "to read again", flush=True); bad = []
for n, (ch, w, mood, text) in enumerate(todo):
    key = f"{w}|{mood}|{text}"; f = f"{CACHE}/{hashlib.md5(key.encode()).hexdigest()[:14]}.npy"; c = CAST["announcer" if w == "narrator" else w]; kind = "shout" if mood in ("roar", "angry") and w != "narrator" else "talk"; V = refs(w); say = spoken(text); k = len(words(say).replace(" ", "")); best = (judge(L_[key][1], say), None, L_[key][1]) if key in L_ and os.path.exists(f) else (-1, None, "")
    for q in range(7):
        y = speak(say, V[kind if q < 4 else "talk"], 700 + q * 37 + n); d = len(y) / SR
        if not .03 * k < d < .16 * k + 1.4: continue
        h = hear(y); s = judge(h, say)
        if s > best[0]: best = (s, y, h)
        if s > .95: break
    if best[1] is not None: np.save(f, shape(best[1], kind, c.get("af", "") if w != "narrator" else "", c.get("drive", 1) if w != "narrator" else 1).astype("f4")); L_[key] = [round(best[0], 2), best[2], round(len(best[1]) / SR, 2), ch]; json.dump(L_, open(log, "w"), ensure_ascii=False)
    if best[0] < .86: bad.append((round(best[0], 2), ch, w, text, best[2]))
    if n % 10 == 9: print(n + 1, "/", len(todo), flush=True)
for b in sorted(bad): print("still unclear", *b, sep=" | ")
print("DONE")
