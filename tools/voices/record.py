"""Records everything a fighter says and shouts: public/audio/voice_<name>.mp3 and .json ({event: [[start, length]...], lip: {event: [mouth track...]}}).
usage: python record.py <out dir> [name ...]      Finished takes are kept in $CACHE, so it can be stopped and started."""
import sys, os, json, re, difflib, hashlib, random; from desk import *; from cast import V; from extra import *; import align
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; NAMES = list(V); CACHE = os.environ.get("CACHE", "/home/claude/work/v3"); LP = HERE + "/../../src/characters/lines.json"; CR = HERE + "/../../assets-src/cries"; say = singer([V[n]["mix"] for n in NAMES], CACHE + "/cast22.bin")
SAY = {"Seo-yeon": "Suh yun", "Ji-won": "Jee won", "Saqqara": "Sakkara", "Giulia": "Julia", "Mei": "May", "Hina": "Heena", "Kade": "Cade", "Noiret": "Nwahray"}
def spoken(t):
    for a, b in SAY.items(): t = re.sub(r"\b" + re.escape(a) + r"\b", b, t)
    return t
words = lambda t: re.sub(r"[^a-z]", "", t.lower())
near = lambda a, b: difflib.SequenceMatcher(None, words(a), words(b)).ratio()
def take(n, text, kind, tries=None):
    """The best of several readings: first the words must be clear, then the one with the most force (a shout) or the most life (speech)."""
    c = V[n]; t = spoken(text); key = hashlib.md5(f"{n}|{sorted(c['mix'].items())}|{c['size']}|{c[kind]}|{kind}|{t}".encode()).hexdigest()[:16]; f = f"{CACHE}/{key}.npy"; g = f[:-4] + ".json"
    if os.path.exists(f) and os.path.exists(g): return np.load(f).astype("f8"), json.load(open(g))
    best = None; N = tries or (5 if kind == "shout" else 3); L = max(1, len(words(t)))
    for q in range(N):
        x = trim(say(NAMES.index(n), t, c[kind], 3 + q * 17)); d = len(x) / SR; h = hear(x); s = near(h, t); p = f0s(x); hi, mid, lo = np.percentile(p, [90, 50, 10]); st = lambda a, b: 12 * np.log2(a / b)
        life = min(9, st(hi, lo)) / 9; e = np.sqrt(np.convolve(x ** 2, np.ones(882) / 882, "same")); punch = 20 * np.log10(e.max() / (np.sqrt((x ** 2).mean()) + 1e-9)) / 10; ref = 85 if n in ("ahmed", "dorian", "matteo", "titan", "vorga", "drakor", "magnar", "iron", "beast", "rime") else 105 if n in ("zaryab", "vikram", "thiago", "volt", "announcer", "narrator") else 165
        sc = (4 if s > .88 else 4 * s) + (1.3 * np.clip(st(mid, ref) / 9, 0, 1) + .7 * life + .3 * punch if kind == "shout" else .6 * life) - (2 if d < .022 * L or d > .2 * L + 1.2 else 0)
        if best is None or sc > best[0]: best = (sc, x, s, h, q)
    x = body(best[1], c["size"]); ph = None
    try: ph = align.phones(best[1], t)
    except Exception as e: print("   no alignment:", t, e)
    J = dict(ph=ph, ok=round(best[2], 2), heard=best[3], text=text, seed=best[4]); np.save(f, x.astype("f4")); json.dump(J, open(g, "w")); return x, J
def color(n):
    """The voice's filter, learned once from its own lines."""
    f = f"{CACHE}/fir_{n}_{hashlib.md5(str(V[n]).encode()).hexdigest()[:8]}.npy"
    if os.path.exists(f): return np.load(f)
    T = json.load(open(LP)).get(n); T = [t for L in T.values() for t in L][:14] if T else ["Under every great city there is a line that nobody voted for.", "Here comes a new challenger!", "Ladies and gentlemen, there can be only one winner tonight.", "Nine fighters stand in your way.", "We have a new champion!"]
    r, g = match([take(n, t, kindof(t))[0] for t in T], V[n]); print(n, "colour", np.round(g).astype(int).tolist(), flush=True); np.save(f, r); return r
kindof = lambda t: "shout" if t.rstrip().endswith("!") else "talk"
def finish(n, text, kind, goal=None):
    x, J = take(n, text, kind); c = V[n]; y = master(x, c, color(n), goal if goal is not None else c.get("goal", -12.8) + (.6 if kind == "shout" else 0), .7 if kind == "shout" else 0, under(x, c["under"]) if c.get("under") else None); return y, align.track(x, SR, J["ph"]), J
# ---- wordless
def stretch(x, k): n = int(len(x) * k); return fit(ff(np.r_[x, np.zeros(9000)], f"rubberband=tempo={1 / k:.4f}:transients=crisp:pitchq=quality"), n)
def onset(x): e = np.sqrt(np.convolve(x ** 2, np.ones(220) / 220, "same")); k = int(np.argmax(e[:int(.7 * SR)])); a = np.where(e[:k] < e[k] * .14)[0]; return x[max(0, (a[-1] if len(a) else 0) - 200):]
def tail(x, most, fade=.4): n = int(most * SR); x = x[:n].copy(); f = int(len(x) * fade); x[-f:] *= np.linspace(1, 0, f) ** 1.5; return x
def own(n, texts, most, least=.3, want=1):
    """The fighter's own throat: the strongest readings of a wordless shout."""
    f = f"{CACHE}/own_{n}_{hashlib.md5((str(texts) + str(V[n]['mix']) + str(V[n]['size'])).encode()).hexdigest()[:10]}.npy"
    if os.path.exists(f): return [a.astype("f8") for a in np.load(f, allow_pickle=True)][:want]
    C = []
    for t in texts:
        for q in range(4):
            x = trim(say(NAMES.index(n), t, 1.0, 40 + q * 13), .01, .05); x = onset(x); p = f0s(x); e = np.sqrt(np.convolve(x ** 2, np.ones(882) / 882, "same")); d = (e > e.max() * .25).sum() / SR
            if d < least or d > most * 1.8: continue
            C.append((np.log2(np.median(p) / 90) + .5 * min(d, most) / most - 1.2 * (np.argmax(e) / max(1, len(e))) + len(p) * 200 / 11025 / max(d, .1) * .5, body(x, V[n]["size"])))
    C.sort(key=lambda z: -z[0]); L = [c[1].astype("f4") for c in C[:4]]; o = np.empty(len(L), object); o[:] = L; np.save(f, o, allow_pickle=True); return [a.astype("f8") for a in L][:want]
def layer(*L): n = max(len(a) for a, _ in L); return sum(k * fit(a, n) / (np.sqrt((a[np.abs(a) > .05 * np.abs(a).max()] ** 2).mean()) + 1e-9) * .15 for a, k in L)
def cries(n):
    a, b, to = CRY[n]; c = dict(V[n], eq=(V[n]["eq"][0], 0, 1, 0)); R = lambda k: [onset(rd(f"{CR}/{f}_{k}_{i}.mp3")) for f in (a, b) for i in (1, 2, 3)]; tune = lambda x, d=0: body(x, float(np.clip(to * 2 ** (d / 12) / np.median(f0s(x)), .62, 1.18))); EF, HU = R("effort"), R("hurt"); big = n in ("ahmed", "dorian", "zaryab", "vikram", "matteo", "nadia", "titan", "vorga", "drakor", "magnar", "iron", "beast", "rime"); man = not n in ("aya", "seoyeon", "camille", "lin", "nadia", "star")
    roar = own(n, ["Raaaaaah!", "Haaaaaah!", "Aaaaaargh!"] if man else ["Haaaaaah!", "Hyaaaaah!", "Aaaaaah!"], 1.3, .45, 4); yell = own(n, ["Hrah!", "Hah!", "Rah!"] if man else ["Hah!", "Hyah!", "Hah!"], .6, .16, 4); pain = own(n, ["Aaargh!", "Gaah!", "Uuugh!"] if man else ["Aaah!", "Aagh!", "Ugh!"], .8, .22, 4); g = lambda L, i: L[i % len(L)] if L else np.zeros(400)
    lay = lambda x, L, i, k: layer((x, 1.0), (g(L, i), k)) if L else x
    S = dict(attack=[(tail(tune(x), .36), -14.5) for x in EF], heavy=[(tail(lay(stretch(tune(EF[i], -1), 1.3), yell, i, .75), .72), -12) for i in (1, 2, 4, 5)],
      hurtLight=[(tail(tune(x, 1), .27), -15.5) for x in HU], hurt=[(tail(tune(x), .46), -13.5) for x in HU], hurtHeavy=[(tail(lay(stretch(tune(HU[i], -1), 1.35), pain, i, .7), .85), -11.8) for i in (0, 1, 2, 4, 5)],
      hurtSpecial=[(tail(lay(stretch(tune(HU[i], -.5), 1.6), roar, i, .9), 1.25), -11.2) for i in (1, 2, 4)], down=[(tail(tune(HU[i], -2.5), .42), -14) for i in (0, 3, 5)], fall=[(tail(lay(stretch(tune(HU[i], -2), 1.9), roar, i + 1, .8), 1.7, .6), -11.5) for i in (2, 4)],
      rise=[(tail(stretch(tune(EF[i], -3), 1.7), .95, .5), -15) for i in (0, 3)], block=[(tail(tune(EF[i], -2), .26), -17.5) for i in (0, 2, 4)], power=[(tail(lay(stretch(tune(EF[i], -1.5), 1.5), roar, i, 1.4), 1.45, .35), -11) for i in (0, 1, 3)])
    r, _ = match([x for L in S.values() for x, _ in L if len(x) > 5000], c); return {e: [master(x, c, r, lv + (.8 if n == "ahmed" else 0), .5 if big else .2, under(x, .5 if n == "ahmed" else c.get("under", 0)) if c.get("under") else None) for x, lv in L] for e, L in S.items()}
def main():
    LINES = json.load(open(LP)); random.seed(4)
    for n, more in MORE.items():
        for ev, L in more.items(): LINES[n][ev] = LINES[n].get(ev, []) + [t for t in L if t not in LINES[n].get(ev, [])]
    json.dump(LINES, open(LP, "w"), indent=1, ensure_ascii=False)
    for n in sys.argv[2:] or [k for k in NAMES if k != "narrator"]:
        out, idx, lip, t, bad = [np.zeros(int(.05 * SR))], {}, {}, .05, []
        def add(ev, y, track):
            nonlocal t; idx.setdefault(ev, []).append([round(t, 4), round(len(y) / SR, 4)]); lip.setdefault(ev, []).append(track); out.extend([y, np.zeros(int(.12 * SR))]); t += (len(y) + int(.12 * SR)) / SR
        for ev, L in (ANNOUNCER if n == "announcer" else LINES[n]).items():
            for text in L:
                y, tr, J = finish(n, text, "shout" if n == "announcer" and ev not in ("title", "lineup", "unlocked") else kindof(text)); add(ev, y, tr); bad += [f"{text} -> {J['heard']}"] if J["ok"] < .8 else []
        if n in CRY:
            for ev, L in cries(n).items():
                for y in L: add(ev, y, align.track(y, SR, None))
        x = np.concatenate(out).astype("<f4"); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "128k", f"{OUT}/voice_{n}.mp3"], input=x.tobytes(), check=True); idx["lip"] = lip; json.dump(idx, open(f"{OUT}/voice_{n}.json", "w"), separators=(",", ":")); print(n, round(t), "s", os.path.getsize(f"{OUT}/voice_{n}.mp3") // 1024, "KB", "| unclear:", bad, flush=True)
if __name__ == "__main__": main()
