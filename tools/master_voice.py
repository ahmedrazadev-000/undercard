"""Puts every fight voice through the desk in voicelab.py, clip by clip. Run it once on fresh recordings, never twice on the same file (it keeps a list).
usage: python master_voice.py <out dir> [--deeper-boss] [name ...]"""
import sys, json, subprocess, os, numpy as np; from voicelab import *
OUT = sys.argv[1]; NAMES = [a for a in sys.argv[2:] if a[0] != "-"]; DEEP = "--deeper-boss" in sys.argv
GOAL = dict(attack=-17.5, heavy=-15, hurtLight=-19, hurt=-17, hurtHeavy=-15, hurtSpecial=-14.5, down=-18, rise=-16, block=-21, fall=-15)   # everything else is speech
for w in NAMES or list(TONE):
    f = f"{OUT}/voice_{w}"; J = json.load(open(f + ".json")); x = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f + ".mp3", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, "<f4").astype("f8"); y = np.zeros(len(x)); a0, a1 = [], []
    for ev, L in J.items():
        for s, d in L:
            i, k = int(s * SR), int((s + d) * SR); c = x[i:k]
            if len(c) < 200: continue
            if ev not in GOAL: a0.append(loud(c))
            if w == "ahmed" and DEEP: c = c + .5 * lp(beast(c, .94), 300)      # weight from an even bigger body, below the words
            c = master(c, w, GOAL.get(ev, -13.2 if w == "ahmed" else -14.0), 4 if ev not in GOAL else 3); y[i:i + len(c)] = c
            if ev not in GOAL: a1.append(loud(c))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "112k", f + ".mp3"], input=y.astype("<f4").tobytes(), check=True); print(f"{w:10s} speech {np.mean(a0):6.1f} dB (spread {np.std(a0):.1f}) -> {np.mean(a1):6.1f} dB (spread {np.std(a1):.1f})", flush=True)
