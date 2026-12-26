"""Fighter and announcer voices from Kokoro (Apache-2.0), run locally. usage: python make_voices.py <kokoro dir> <out dir> [fighter ...]"""
import sys, json, subprocess, os, numpy as np, sherpa_onnx as so
KOK, OUT = sys.argv[1].rstrip("/") + "/", sys.argv[2]; SR = 44100; cache = {}
def tts(lang):
    if lang not in cache: cache[lang] = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=KOK + "model.onnx", voices=KOK + "voices.bin", tokens=KOK + "tokens.txt", data_dir=KOK + "espeak-ng-data", dict_dir=KOK + "dict", lexicon=KOK + "lexicon-us-en.txt," + os.path.join(os.path.dirname(os.path.abspath(__file__)), "extra-lexicon.txt"), lang=lang), num_threads=2), max_num_sentences=1))
    return cache[lang]
def ff(x, sr, af):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", af, "-ar", str(SR), "-ac", "1", "-f", "f32le", "-"], input=np.asarray(x, "<f4").tobytes(), capture_output=True, check=True); return np.frombuffer(p.stdout, "<f4").copy()
def say(text, sid, speed, semis, lang="en-us", drive=1.6, af=""):
    a = tts(lang).generate(text, sid=sid, speed=speed); x = np.array(a.samples); r = 2 ** (semis / 12); i = np.where(np.abs(x) > .02)[0]
    if len(i): x = x[max(0, i[0] - 120):i[-1] + 900]
    y = ff(x, a.sample_rate, f"asetrate={int(a.sample_rate * r)},aresample={SR},atempo={1 / r:.4f},highpass=f=85,equalizer=f=2600:t=q:w=1.1:g=3,acompressor=threshold=-20dB:ratio=4:attack=3:release=90:makeup=2" + af)
    y = np.tanh(y / (np.abs(y).max() + 1e-9) * drive) / np.tanh(drive); n = 200; y[:n] *= np.linspace(0, 1, n); y[-n * 3:] *= np.linspace(1, 0, n * 3); return y * .9
# text, speed, semitones, drive, language
Z = dict(sid=33, base=-2.5, lines=dict(
    intro=[("Chalo! Shuroo kartay hain.", 1.0, 0, 1.5), ("My brother was taken. Who are you to stop me?", 1.0, 0, 1.5), ("This rooftop is my home. Fall somewhere else.", 1.0, 0, 1.5)],
    attack=[("Hah!", 1.5, .5, 2.6), ("Hyah!", 1.5, 0, 2.6), ("Huh!", 1.6, 1, 2.6), ("Tah!", 1.6, .5, 2.4)], heavy=[("Haaah!", 1.15, 1.5, 3.2), ("Yaaah!", 1.15, 1, 3.2), ("Raaah!", 1.1, 0, 3.4)],
    hurt=[("Ugh!", 1.6, 0, 2.2), ("Uh!", 1.7, 1, 2.2), ("Ngh!", 1.5, -.5, 2.2), ("Agh!", 1.5, 1, 2.4)], hurtHeavy=[("Aaargh!", 1.2, 1.5, 3.0), ("Gaaah!", 1.2, 1, 3.0), ("Ooof!", 1.2, -1, 2.6)],
    block=[("Hmph!", 1.4, 0, 1.8), ("No!", 1.5, 0, 1.8)], counter=[("Too slow!", 1.25, .5, 2.2), ("Read you!", 1.25, .5, 2.2)], combo=[("Keep up!", 1.2, .5, 2.2), ("Feel that?", 1.2, 0, 2.0)],
    special1=[("Burn!", 1.05, 1, 3.2), ("Ember, hook!", 1.2, 1, 3.0)], special2=[("Kiln, shot!", 1.15, 1, 3.0), ("Catch fire!", 1.15, 1, 3.0)], ultimate=[("Shahee, firestorm!", .92, 1.5, 3.4)], rage=[("Now... you made me angry!", 1.0, .5, 3.0)],
    low=[("Not here. Not on this roof.", 1.0, 0, 1.6), ("The fire is still lit.", 1.0, 0, 1.6)], win=[("Shabaash! Class is over.", 1.0, 0, 1.6), ("Go home. Tell them the fire is still here.", 1.0, 0, 1.6)], lose=[("Not yet...", .85, -1, 1.4), ("Brother...", .8, -1, 1.4)]))
A = dict(sid=38, base=-1.0, lines=dict(
    intro=[("Ikuyo.", .95, 0, 1.3), ("I read the warnings. You should have too.", .95, 0, 1.3), ("Breathe out. It will be over soon.", .92, 0, 1.3)],
    attack=[("Hah!", 1.5, 0, 2.2), ("Sei!", 1.5, .5, 2.2), ("Ya!", 1.6, 0, 2.2), ("Hut!", 1.6, .5, 2.2)], heavy=[("Seiyaah!", 1.15, 1, 2.8), ("Haaah!", 1.15, .5, 2.8), ("Toh!", 1.3, 0, 2.6)],
    hurt=[("Uh!", 1.6, 0, 2.0), ("Ah!", 1.7, .5, 2.0), ("Ngh!", 1.5, 0, 2.0), ("Kuh!", 1.6, 0, 2.0)], hurtHeavy=[("Aaah!", 1.2, 1, 2.6), ("Uaagh!", 1.2, 0, 2.6), ("Kyah!", 1.3, 0, 2.4)],
    block=[("Hmm.", 1.2, 0, 1.5), ("Fine.", 1.3, 0, 1.5)], counter=[("Predictable.", 1.15, 0, 1.6), ("There.", 1.2, 0, 1.6)], combo=[("One. Two. Three.", 1.45, 0, 1.6), ("Osoi.", 1.0, 0, 1.6)],
    special1=[("Freeze!", 1.1, .5, 2.6), ("Go numb.", 1.1, 0, 2.0)], special2=[("Black ice!", 1.15, .5, 2.4), ("Watch your step.", 1.15, 0, 1.8)], ultimate=[("Winter... count!", .9, .5, 2.8)], rage=[("Enough. No more mercy.", 1.0, 0, 2.2)],
    low=[("Stay calm. Stay cold.", .95, 0, 1.4), ("I have been colder than this.", .95, 0, 1.4)], win=[("Arigatou gozaimashita.", 1.0, 0, 1.3), ("You should have listened.", .92, 0, 1.3)], lose=[("So... this is warmth.", .82, -.5, 1.2), ("I misread it.", .85, -.5, 1.2)]))
D = dict(sid=16, base=-3.5, lines=dict(
    intro=[("Twelve rounds. You will not need them all.", .95, 0, 1.5), ("They took my licence. Not my hands.", .95, 0, 1.5), ("Keep your chin down, kid.", .95, 0, 1.5)],
    attack=[("Huh!", 1.6, 0, 2.6), ("Hut!", 1.6, .5, 2.6), ("Hah!", 1.6, -.5, 2.6), ("Tah!", 1.7, 0, 2.6)], heavy=[("Raaah!", 1.2, 0, 3.4), ("Haaah!", 1.2, .5, 3.4), ("Yaaah!", 1.2, -.5, 3.4)],
    hurt=[("Ugh!", 1.6, 0, 2.2), ("Uh!", 1.7, 0, 2.2), ("Hmph!", 1.5, 0, 2.2), ("Agh!", 1.6, 0, 2.4)], hurtHeavy=[("Gaaah!", 1.2, 0, 3.0), ("Aaargh!", 1.2, .5, 3.0), ("Ooof!", 1.2, 0, 2.8)],
    block=[("Hmph!", 1.4, 0, 1.8), ("Nice try.", 1.3, 0, 1.8)], counter=[("Walked right in.", 1.2, 0, 1.8), ("Bad habit.", 1.2, 0, 1.8)], combo=[("Stay down.", 1.1, 0, 1.8), ("Count it.", 1.1, 0, 1.8)],
    special1=[("Overpressure!", 1.15, .5, 3.0), ("Lights out!", 1.15, .5, 3.0)], special2=[("Ring the bell!", 1.15, .5, 3.0), ("Feel the floor!", 1.15, .5, 3.0)], ultimate=[("Twelve rounds! Right now!", 1.05, 1, 3.2)], rage=[("Alright. Gloves are off.", 1.0, 0, 2.6)],
    low=[("I have been down worse.", .95, 0, 1.6), ("Not on points. Not tonight.", .95, 0, 1.6)], win=[("Somebody wake the judges.", .95, 0, 1.6), ("Good fight. Go home and ice that.", .95, 0, 1.6)], lose=[("Huh. Good shot.", .85, -.5, 1.4), ("Do not... count.", .8, -.5, 1.4)]))
Y = dict(sid=7, base=1.0, lines=dict(
    intro=[("Kaja! Try to keep up.", 1.12, 0, 1.4), ("I will be done before the thunder.", 1.1, 0, 1.4), ("You blinked.", 1.1, 0, 1.4)],
    attack=[("Hah!", 1.6, 0, 2.2), ("Yah!", 1.6, .5, 2.2), ("Ha!", 1.7, .5, 2.2), ("Tah!", 1.7, 0, 2.2)], heavy=[("Yaaah!", 1.2, .5, 2.8), ("Hyah!", 1.3, .5, 2.8), ("Haaah!", 1.2, 0, 2.8)],
    hurt=[("Ah!", 1.7, 0, 2.0), ("Uh!", 1.7, .5, 2.0), ("Kuh!", 1.6, 0, 2.0), ("Agh!", 1.6, 0, 2.0)], hurtHeavy=[("Aaah!", 1.2, .5, 2.6), ("Kyah!", 1.3, .5, 2.4), ("Uaagh!", 1.2, 0, 2.6)],
    block=[("Nope.", 1.35, 0, 1.6), ("Boring.", 1.3, 0, 1.6)], counter=[("Too slow!", 1.3, .5, 1.8), ("Again?", 1.25, .5, 1.8)], combo=[("Still counting?", 1.25, 0, 1.6), ("Easy points!", 1.25, .5, 1.8)],
    special1=[("Arc step!", 1.25, .5, 2.4), ("Behind you!", 1.3, .5, 2.4)], special2=[("Live wire!", 1.25, .5, 2.4), ("Zap!", 1.2, .5, 2.4)], ultimate=[("Sky... breaker!", 1.0, 1, 2.8)], rage=[("Okay. Now I am awake.", 1.1, 0, 2.2)],
    low=[("That one actually hurt.", 1.1, 0, 1.4), ("Fine. Faster, then.", 1.1, 0, 1.4)], win=[("Was that it?", 1.1, 0, 1.4), ("Gomawo! That was fun.", 1.1, 0, 1.4)], lose=[("No way...", .95, 0, 1.2), ("I was not... ready.", .9, 0, 1.2)]))
R = dict(sid=17, base=-3, lines=dict(round1=[("Round one.", .95, 0, 2.2)], round2=[("Round two.", .95, 0, 2.2)], round3=[("Final round.", .92, 0, 2.2)], fight=[("Fight!", 1.0, .5, 1.8)], ko=[("Kayoh!", .9, .5, 2.2)], time=[("Time!", .9, 0, 2.6)], draw=[("Draw.", .9, 0, 2.2)],
    perfect=[("Flawless.", .95, 0, 1.8)], zaryab=[("Zaryab, Malik.", .92, 0, 2.2)], aya=[("Aya, Morikawa.", .92, 0, 2.2)], dorian=[("Dorian, Kade.", .92, 0, 2.2)], seoyeon=[("Seoyeon, Han.", .92, 0, 2.2)], wins=[("Wins.", .9, 0, 2.2)], title=[("Undercard.", .85, 0, 2.4)], choose=[("Choose your fighter.", .95, 0, 2.0)]))
def pack(name, spec, af=""):
    out, idx, t = [np.zeros(int(.05 * SR), "f4")], {}, .05
    for ev, lines in spec["lines"].items():
        for L in lines:
            y = say(L[0], spec["sid"], L[1], spec["base"] + L[2], L[4] if len(L) > 4 else "en-us", L[3], af); idx.setdefault(ev, []).append([round(t, 4), round(len(y) / SR, 4)]); pad = np.zeros(int(.12 * SR), "f4"); out += [y.astype("f4"), pad]; t += len(y) / SR + len(pad) / SR
    x = np.concatenate(out); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "80k", f"{OUT}/voice_{name}.mp3"], input=x.astype("<f4").tobytes(), check=True); json.dump(idx, open(f"{OUT}/voice_{name}.json", "w"), separators=(",", ":")); np.save(f"/tmp/voice_{name}.npy", x); print(name, round(t, 1), "s", sum(map(len, idx.values())), "lines")
only = sys.argv[3:]
for n, spec, af in (("zaryab", Z, ""), ("aya", A, ""), ("dorian", D, ""), ("seoyeon", Y, ""), ("announcer", R, ",aecho=0.8:0.6:38|71:0.32|0.2")):
    if not only or n in only: pack(n, spec, af)
