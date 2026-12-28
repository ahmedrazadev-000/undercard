"""Records the story in the same voices and through the same desk as the fights: public/audio/story_<chapter>.mp3 and .json ({clips: [[start, length]...], lip: [mouth track...]}).
usage: python story.py <list.json from story_build.py> <out dir> [chapter ...]"""
import sys, json, os; ARGS = sys.argv[1:]; sys.argv = [sys.argv[0], ARGS[1]]; from record import *
GOAL = dict(calm=-14.2, sad=-14.8, smile=-14.0, angry=-12.9, roar=-12.2)
for ch, lines in json.load(open(ARGS[0])).items():
    if ARGS[2:] and ch not in ARGS[2:]: continue
    out, clips, lip, t, bad = [np.zeros(int(.05 * SR))], [], [], .05, []
    for w, mood, text in lines:
        kind = "shout" if mood in ("roar", "angry") and w != "narrator" else "talk"; x, J = take(w, text, kind, 3 if kind == "shout" else 2); c = V[w]; y = master(x, c, color(w), GOAL.get(mood, -14.2) + (.8 if w == "ahmed" else 0), .5 if mood == "roar" else .2 if mood == "angry" else 0, under(x, c["under"] * .8) if c.get("under") else None)
        clips.append([round(t, 4), round(len(y) / SR, 4)]); lip.append(align.track(x, SR, J["ph"])); out += [y, np.zeros(int(.1 * SR))]; t += (len(y) + int(.1 * SR)) / SR; bad += [f"{text} -> {J['heard']}"] if J["ok"] < .8 else []
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "80k", f"{ARGS[1]}/story_{ch}.mp3"], input=np.concatenate(out).astype("<f4").tobytes(), check=True); json.dump(dict(clips=clips, lip=lip), open(f"{ARGS[1]}/story_{ch}.json", "w"), separators=(",", ":")); print(ch, len(clips), "lines", round(t), "s", os.path.getsize(f"{ARGS[1]}/story_{ch}.mp3") // 1024, "KB | unclear:", bad, flush=True)
