"""Turns the story scripts (src/story/*.txt) into src/story/story.json, and refuses anything incomplete: a fight without a reason, a stake, words before, during and after it, a fighter without a file or a bond.
How to write one: `@ep who | title`, `@f foe place [rivalry|final|friendly] | title`, then why:, stake:, lines, mid, win (wina/winb where either side can be played), lost, `> what happens next`, and for an ending `% place who [who]`.
A line is a letter for the speaker, a mood and the words. = calm, ! angry, * roaring, ~ sad, ^ smiling. A full stop as the speaker is the narrator."""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)) + "/../src/story/"; WHO = dict(Z="zaryab", A="aya", D="dorian", S="seoyeon", M="matteo", C="camille", V="vikram", T="thiago", L="lin", N="nadia", R="ahmed"); MOOD = {"=": "calm", "!": "angry", "*": "roar", "~": "sad", "^": "smile"}; IDS = list(WHO.values()); PLACES = "lahore newyork forest desert snow volcano beach final".split(); bad = []
def line(s, pack):
    if s[0] == ".": who, mood, text = "narrator", "calm", s[1:].strip()
    else:
        m = re.match(r"([ZADSMCVTLNR])([=!*~^]?) (.+)", s)
        if not m: raise SystemExit("cannot read: " + s)
        who, mood, text = WHO[m[1]], MOOD[m[2] or "!"], m[3]
    pack.append((who, mood, text)); return dict(w=who, m=mood, t=text, v=len(pack) - 1)
def parse(name, chap):
    out, cur, F, pack = [], None, None, None
    for s in (x.strip() for x in open(H + name)):
        if not s: continue
        h = [x.strip() for x in s.split("|")]
        if s.startswith("@ep"): who = h[0].split()[1]; pack = []; cur = dict(id="ep_" + who, who=who, title=h[1], open=[], fights=[], end=None); cur["_p"] = pack; out.append(cur); F = None
        elif s[0] == "@":
            w = h[0].split(); k = w[0][1:]
            if k == "f": a, b, place, tags = cur["who"], w[1], w[2], w[3:]
            else:
                a, b, place, tags = w[1], w[2], w[3], w[4:]
                if k == "main" or not out: 
                    if not out: pack = []; cur = dict(id=chap, fights=[], end=None, _p=pack); out.append(cur)
            F = dict(id=f"{cur['id']}_{len(cur['fights']) + 1}", a=a, b=b, place=place, kind=k if k != "f" else "ep", tone=next((t for t in tags if t in ("rivalry", "final", "friendly")), "plain"), title=h[1], why="", stake="", pre=[], mid=[], win=[], winb=[], lost=[], then=""); cur["fights"].append(F)
            if place not in PLACES or a not in IDS or b not in IDS: bad.append(("place or name", F["id"], s))
        elif s[0] == "%": w = s.split(); F = None; cur["end"] = dict(place=w[1], cast=w[2:], beats=[])
        elif s.startswith("why:"): F["why"] = s[4:].strip()
        elif s.startswith("stake:"): F["stake"] = s[6:].strip()
        elif s[0] == ">": F["then"] = s[1:].strip()
        elif cur.get("end"): cur["end"]["beats"].append(line(s, pack))
        elif F is None: cur["open"].append(line(s, pack))
        else:
            m = re.match(r"(mid|wina|winb|win|lost) (.+)", s); k = m[1] if m else "pre"; k = "win" if k == "wina" else k; F[k].append(line(m[2] if m else s, pack))
    return out
chapters = parse("main.txt", "main") + parse("ep1.txt", "") + parse("ep2.txt", "") + parse("ep3.txt", "") + parse("rivals.txt", "rivals")
opening, bonds, files, sec, cur = [], [], {}, "", ""; op = []
for s in (x.strip() for x in open(H + "world.txt")):
    if not s: continue
    if s.startswith("=="): sec = s[2:].strip(); continue
    if sec == "opening": a, t = [x.strip() for x in s.split("|", 1)]; op.append(("narrator", "calm", t)); opening.append(dict(art=a, t=t, v=len(op) - 1))
    elif sec == "bonds": p, k, t = [x.strip() for x in s.split("|", 2)]; a, b = p.split(); bonds.append(dict(a=a, b=b, kind=k, t=t))
    elif s in IDS: cur = s; files[s] = {}
    else: k, t = s.split(":", 1); files[cur][k] = t.strip()
for i in IDS:
    miss = [k for k in "past wants fears why goal".split() if not files.get(i, {}).get(k)]; n = sum(i in (b["a"], b["b"]) for b in bonds)
    if miss: bad.append(("file", i, miss))
    if n < 3: bad.append(("too few bonds", i, n))
    if not any(c["id"] == "ep_" + i and c["end"] and len(c["end"]["beats"]) > 2 and len(c["fights"]) >= 4 and len(c["open"]) > 1 for c in chapters): bad.append(("episode", i))
pairs = {frozenset((b["a"], b["b"])) for b in bonds}; F_ = [f for c in chapters for f in c["fights"]]
for f in F_:
    for k in ("why", "stake", "title"): f[k] or bad.append((k, f["id"]))
    if len({x["w"] for x in f["pre"]} & {f["a"], f["b"]}) < 2 or len(f["mid"]) < 2 or not f["win"] or not ((f["lost"] and f["then"]) or f["winb"]): bad.append(("words", f["id"]))
    if {x["w"] for k in ("pre", "mid", "win", "winb", "lost") for x in f[k]} - {f["a"], f["b"], "narrator"}: bad.append(("a stranger speaks", f["id"]))
    if frozenset((f["a"], f["b"])) not in pairs: bad.append(("no bond", f["id"], f["a"], f["b"]))
    if any(len(x["t"]) > 190 for k in ("pre", "mid", "win", "lost", "winb") for x in f[k]): bad.append(("too long", f["id"]))
if bad: print(*bad, sep="\n"); sys.exit(1)
voice = {"opening": op}
for c in chapters: voice[c["id"]] = c.pop("_p")
json.dump(dict(opening=opening, bonds=bonds, files=files, chapters=chapters), open(H + "story.json", "w"), ensure_ascii=False, separators=(",", ":")); json.dump(voice, open("/home/claude/work/story_voice.json" if len(sys.argv) < 2 else sys.argv[1], "w"), ensure_ascii=False)
print(len(chapters), "chapters,", len(F_), "fights,", sum(len(v) for v in voice.values()), "voiced lines,", round(sum(len(t[2].split()) for v in voice.values() for t in v)), "words,", len(bonds), "bonds")
