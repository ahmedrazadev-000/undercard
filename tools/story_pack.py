"""Joins the finished lines of each chapter into one file: public/audio/story_<chapter>.mp3 and .json ({clips: [[start, length] or null, ...]}).
usage: python story_pack.py <list.json> <cache dir> <out dir>"""
import sys, json, hashlib, os, subprocess, numpy as np
from voicelab import beast, master
LIST, CACHE, OUT = sys.argv[1:4]; SR = 44100; miss = 0; secs = 0
for ch, lines in json.load(open(LIST)).items():
    t = .05; out = [np.zeros(int(.05 * SR), "f4")]; clips = []
    for w, mood, text in lines:
        f = f"{CACHE}/{hashlib.md5(f'{w}|{mood}|{text}'.encode()).hexdigest()[:14]}.npy"
        if not os.path.exists(f): clips.append(None); miss += 1; continue
        y = np.load(f).astype("f8"); y = beast(y, .985) if w == "ahmed" else y; y = master(y, "announcer" if w == "narrator" else w, {"angry": -14.5, "roar": -14.0}.get(mood, -15.5), 3).astype("f4"); clips.append([round(t, 4), round(len(y) / SR, 4)]); g = np.zeros(int(.1 * SR), "f4"); out += [y, g]; t += (len(y) + len(g)) / SR
    if not any(clips): continue
    secs += t; subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-ar", "32000", "-c:a", "libmp3lame", "-b:a", "64k", f"{OUT}/story_{ch}.mp3"], input=np.concatenate(out).tobytes(), check=True); json.dump(dict(clips=clips), open(f"{OUT}/story_{ch}.json", "w"), separators=(",", ":")); print(ch, len(clips), "lines", round(t), "s", os.path.getsize(f"{OUT}/story_{ch}.mp3") // 1024, "KB")
print("missing", miss, "of", sum(len(v) for v in json.load(open(LIST)).values()), "|", round(secs / 60, 1), "minutes")
