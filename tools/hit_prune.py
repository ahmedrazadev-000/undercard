"""Drops blips too short to be heard as a voice from what hit_voice.py made, and prints a table of what is left. usage: python hit_prune.py <hits.json> <audio dir>"""
import json, os, sys, subprocess, numpy as np
R = json.load(open(sys.argv[1])); A = sys.argv[2]; SR = 44100
for n, r in R.items():
    p = f"{A}/voice_{n}.json"; J = json.load(open(p)); cut = 0
    for ev, L in r.items():
        if not isinstance(L, list) or len(J[ev]) != len(L): continue
        keep = [i for i, x in enumerate(L) if x["dur"] >= .07 or x["src"].startswith("Tch")]
        if len(keep) >= 2: cut += len(L) - len(keep); J[ev] = [J[ev][i] for i in keep]
    json.dump(J, open(p, "w"), separators=(",", ":")); x = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", p[:-4] + "mp3", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout, "<f4"); db = lambda s, d: 20 * np.log10(np.sqrt(np.mean(np.sort(x[int(s * SR):int((s + d) * SR)] ** 2)[-int(.05 * SR):])) + 1e-9)
    print(f"{n:8} -{cut}", " ".join(f"{e}:{len(J[e])}x{np.mean([d for _, d in J[e]]):.2f}s/{np.mean([db(*c) for c in J[e]]):.0f}dB" for e in ("attack", "heavy", "hurtLight", "hurt", "hurtHeavy", "hurtSpecial", "down", "rise", "fall", "intro")))
