"""The sound of "The Final Confrontation", written to the cuts of dev/battle.mjs. Two files, so that the volume settings hold: the score, and everything with a voice or a body.
usage: python tools/make_film_sound.py <Ahmed's lines .mp3 with .json> -> dev/_film/assemble_music.mp3 (dev/battle.sh puts it into the film), public/film/assemble_voice.mp3"""
import sys, json, os, subprocess, re; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from orchestra import *; ROOT_ = H + "/.."; FL = 24
src = open(ROOT_ + "/dev/battle.mjs").read(); src = src[src.index("export const SHOTS"):]; CUT = [0]; ON = []
for m in re.finditer(r"\{ n: (\d+), cast: .*?(on: '(\w+)'|cam:)", src): CUT.append(CUT[-1] + int(m[1])); ON.append(m[3])
CUT = [c / FL for c in CUT]; END = CUT[-1]; near = lambda n, lo: lo + (n - lo) % 12; D, C = 38, 37
s = Song(60, 40, beats=1, tail=3); s.fold = False
def hit(t, m, d=.5, v=1.):
    for i, x, w, lo in (("tubaS", -12, 1.1, 26), ("tbnS", 0, 1, 38), ("tbnS", 7, .8, 38), ("hornS", 12, .8, 50), ("vcsS", 0, .8, 36)): s.n("hit", i, near(m + x, lo), t, d, v * w, 0, 0, .3)
    s.o("BDrumNewhit_v7*", t, .8 * v); s.o("Timpani/Timpani[12]_Hit*", t, .45 * v)
def pad(t, d, r, tri, v=.5, choir=True, high=False):
    s.n("padL", "cb", near(r, 28), t, d, v * .9, 0, .25, .5); s.n("padL", "vcs", near(r, 36), t, d, v, .35, .25, .5)
    for k, x in enumerate(tri):
        s.n("pad", "vla", near(r + x, 55), t, d, v * .62, .15 - .1 * k, .3, .6); s.n("pad", "vln", near(r + x, 62 + 7 * high), t, d, v * .5, -.45 + .1 * k, .35, .6)
        if choir: s.n("padC", "choir_aahs", near(r + x, 57), t, d, v * .55, -.3 + .3 * k, .4, .8)
M, J = (0, 3, 7), (0, 4, 7); r_ = np.random.default_rng(2)
# 1. the field: a low breath, far thunder, one drum
pad(0, CUT[1] + .3, D, (0, 7, 12), .30, False); s.put("perc", subhit(3, 36), .1, .7); s.o("BDrumNewhit_v5*", .1, .7); s.o("BDrumNewhit_v5*", 1.9, .5); s.n("lead", "horn", 50, 1.3, 1.1, .5, -.2, .3, .4); s.n("lead", "horn", 57, 2.3, 1.3, .55, -.2, .2, .4); s.put("fx", riser(2.2), CUT[1] - 2.2, .5)
# 2. they are all here: the pulse begins and the game's own melody climbs
a, b = CUT[1], CUT[2]; q = (b - a) / 8; hit(a, D, .6, .9)
for k in range(8): r = D + (0, 0, -4, -4, 3, 3, -2, -2)[k]; t = a + k * q; s.o("BDrumNewhit_v6*", t, .7); [s.n("spic", "vcsS", near(r + x, 36), t + j * q / 4, .2, .34 + .02 * k, .3, 0, .15) for j, x in enumerate((0, 0, 7, 0))]; [s.n("spic", "vlaS", near(r + x, 55), t + j * q / 4, .2, .22 + .03 * k, -.2, 0, .15) for j, x in enumerate((0, 7, 12, 7))]
for k, (r, tri) in enumerate(((D, M), (D - 4, J), (D + 3, J), (D - 2, J))): pad(a + k * 2 * q, 2 * q + .1, r, tri, .40 + .07 * k, k > 0)
for t, d, n in ((0, 2, 62), (2, 1, 65), (3, 1, 67), (4, 2.2, 69), (6.2, .8, 70), (7, 1, 72)): s.n("lead", "horn", n - 12, a + t * q, d * q, .85, -.2, .04, .25); s.n("lead", "tpt", n, a + t * q, d * q, .28 + .03 * t, .2, .06, .2)
s.put("fx", riser(1.8), b - 1.8, .7); [s.o("Snare2-rollSN*", b - 1.7, .20)]
# 3. one after another: a blow on every cut, the strings never stop
hits = CUT[2:17]; prog = [(D, M), (D, M), (D + 3, J), (D - 4, J), (D + 5, M), (D + 5, M), (D, M), (D - 2, J), (D - 4, J), (D + 3, J), (D + 5, M), (D - 5, J), (D - 5, J), (D + 1, J)]
for i, t in enumerate(hits[:-1]):
    r, tri = prog[i]; d = hits[i + 1] - t; g = i / 13; hit(t, r, .5, .85 + .25 * g); s.put("perc", subhit(1.4, 42), t, .5); pad(t, d + .05, r, tri, .50 + .25 * g, True, i > 6); n = max(4, int(round(d / .145))); st = d / n
    for k in range(n): x = (0, 0, tri[1], 0, 7, 0, 12, 7)[k % 8]; s.n("spic", "vlaS", near(r + x, 55), t + k * st, .16, (.44 if k % 4 == 0 else .28) + .1 * g, -.2, 0, .12); s.n("spic", "vlnS", near(r + x, 67), t + k * st, .16, (.30 if k % 4 == 0 else .18) + .14 * g, -.45, 0, .12); (k % 4 in (0, 3)) and s.n("spic", "vcsS", near(r, 36), t + k * st, .2, .5, .35, 0, .15)
    [s.d(k_, t + f * d, v_, p_) for k_, f, v_, p_ in (("tom3", .25, .5, -.3), ("tom3", .5, .7, -.3), ("tom2", .75, .6, .3), ("tom1", .88, .45, .3))]; s.d("crash", t, .16 + .18 * g, -.4)
    tone = near(r + tri[(1, 2, 2, 0)[i % 4]], 60 + (i > 6) * 5); s.n("lead", "horn", tone - 12, t, d, .85, -.2, .03, .2); s.n("lead", "tbn", near(r, 45), t, d * .9, .7, .3, .03, .2); i > 5 and s.n("lead", "tpt", tone, t, d, .4 + .2 * g, .2, .04, .2)
x = CUT[16]; s.put("fx", riser(2.4), x - 2.4, .9); s.o("Snare2-rollSN*", x - 1.9, .34)
# 4. him: everything stops. A bell, a step, a second step, and then the whole weight
y, z = CUT[17], CUT[18]; s.put("perc", subhit(3, 34), x, 1); s.o("BDrumNewhit_v7*", x, .9); [s.n("bell", "tubular_bells", C + o, x, 5, v, 0, 0, 3) for o, v in ((24, 1), (12, .9), (30, .25))]; s.n("padL", "cb", near(C, 25), x, y - x + .2, .8, 0, .6, .4); s.n("pad", "vlaT", 56, x, y - x, .24, -.2, .8, .4); s.n("pad", "vlnT", 68, x + .4, y - x - .4, .16, -.4, .8, .3); s.put("fx", riser(1.0), y - 1.0, .6)
hit(y, C, 1.4, 1.15); s.put("perc", subhit(3.4, 34), y, 1); s.n("bell", "tubular_bells", C + 12, y, 5, .9, 0, 0, 3); [s.n("padC", "choir_aahs", near(C + o, 49), y, z - y, .85, p, .1, .8) for o, p in ((0, -.4), (1, .3), (7, 0))]; [s.n("lead", "tbn", C + o, y, 2.2, .7, p, .03, .6) for o, p in ((12, -.2), (13, .3))]; s.n("padL", "cb", near(C, 25), y, z - y, 1, 0, .1, .4); s.n("padL", "vcs", 37, y, z - y, .8, .3, .1, .4)
for k in range(3): t = y + (k + 1) * (z - y) / 4; hit(t, C + (0, 1, 0)[k], .25, .55 + .1 * k)
s.put("fx", riser(1.3), z - 1.3, .7)
# 5. both sides, both musics on top of each other, and the title
T_ = z + 3.05; hit(z, D, .8, 1.1); s.d("crash", z, .4, -.4); q = (T_ - z) / 8; s.put("perc", subhit(2, 38), z, .8)
for k in range(8): r = (D, D, C, C, D, D, C, C)[k]; t = z + k * q; hit(t, r, .22, .55 + .05 * k); [s.n("spic", "vlaS", near(r + o, 55), t + j * q / 3, .14, .4, -.2, 0, .12) for j, o in enumerate((0, 7, 3))]; [s.n("spic", "vlnS", near(r + o, 67), t + j * q / 3, .14, .34, -.45, 0, .12) for j, o in enumerate((0, 7, 3))]; s.d("tom3", t + q / 2, .6, -.3)
pad(z, T_ - z, D, M, .66, True, True); s.put("fx", riser(1.6), T_ - 1.6, .9); s.o("Snare2-rollSN*", T_ - 1.6, .3)
hit(T_, D, 1.8, 1.3); s.put("perc", subhit(3.4, 34), T_, 1.1); s.d("crash", T_, .5, .3); s.n("bell", "tubular_bells", D + 24, T_, 5, .8, 0, 0, 3); pad(T_, END - T_ + 1.2, D, (0, 7, 12), .85, True, True); [s.n("lead", i, n, T_, END - T_ + .6, v, p, .03, .8) for i, n, v, p in (("horn", 62, .9, -.2), ("horn", 57, .8, .2), ("tpt", 74, .5, .2), ("tbn", 50, .9, .3))]
P = dict(low=dict(v=1, hall=.22), lead=dict(v=2, hall=.36), spic=dict(v=2, hall=.24), hit=dict(v=5, hall=.36), perc=dict(v=-2, hall=.28), pad=dict(v=-1, hall=.4), padL=dict(v=0, hall=.24), padC=dict(v=-1, hall=.55), fx=dict(v=-9, hall=.3), bell=dict(v=2, hall=.6), drums=dict(v=-1, fx=drumbus, room=.16))
def out(name, x, br): k = int(.5 * SR); x = x[:int(END * SR)].copy(); x[-k:] *= (np.linspace(1, 0, k) ** .8)[:, None]; subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", *(["-ac", "1"] if "voice" in name else []), "-c:a", "libmp3lame", "-b:a", br, f"{ROOT_}/public/film/{name}.mp3"], input=np.clip(x, -1, 1).astype("<f4").tobytes(), check=True); print(name, round(len(x) / SR, 2), "s", os.path.getsize(f"{ROOT_}/public/film/{name}.mp3") // 1000, "KB")
music = master([s.mix(P)], -15.5)[0]; N = int(END * SR)
# ---------- voices and bodies ----------
A = ROOT_ + "/public/audio/"; J_ = lambda f: json.load(open(f)); snd = {}
def take(f, c): snd.setdefault(f, load(f)); X = snd[f]; X = X if X.ndim == 2 else np.stack([X, X], 1); y = X[int(c[0] * SR):int((c[0] + c[1]) * SR)].astype("f4").copy(); k = min(300, len(y) // 4); y[-k:] *= np.linspace(1, 0, k)[:, None]; return y
SFX = J_(A + "sfx.json"); fx = lambda n, i=0: take(A + "sfx.mp3", SFX[n][i % len(SFX[n])]); vo = lambda w, n, i=0: take(A + f"voice_{w}.mp3", J_(A + f"voice_{w}.json")[n][i])
V = np.zeros((N + 3 * SR, 2)); B = np.zeros_like(V)
def lay(bus, x, t, g, pan=0.): i = int(t * SR); k = min(len(x), len(bus) - i); bus[i:i + k] += x[:k] * g * np.array([min(1, 1 - pan), min(1, 1 + pan)])
def bolt(shot, f, g, i=0): lay(B, fx("thunder", i), CUT[shot] + f / FL, g)
for i in range(4): lay(B, fx("wind"), i * 9.4, .5 * (1 if i else 1.2))
bolt(0, 30, .8); bolt(0, 60, .55, 1); bolt(1, 70, .5); bolt(18, 52, .5); bolt(18, 84, .6, 1)
at = {w: CUT[i] for i, w in enumerate(ON) if w}
lay(B, fx("fireCast"), at["zaryab"] + .2, .8); lay(B, fx("shockCast"), at["titan"] + .2, .7); lay(B, fx("charge"), at["titan"] + .35, .8); lay(B, fx("growl", 1), at["vorga"] + .2, 1.1); lay(B, fx("wingpass"), at["vorga"] - .1, .6); lay(V, vo("drakor", "power"), at["drakor"] + .35, .55); lay(B, fx("swordClick"), at["matteo"] + .1, .7); lay(B, fx("lava"), at["magnar"], .9); lay(B, fx("giantstep"), at["magnar"] + .2, .9); lay(V, vo("dorian", "block"), at["dorian"] + .4, .6); lay(B, fx("iceCast"), at["aya"] + .1, .45); lay(B, fx("shockCast", 1), at["seoyeon"] + .1, .4); lay(V, vo("thiago", "block"), at["thiago"] + .3, .6)
B[int((at["lin"]) * SR):] *= 1; lay(B, fx("lava"), x, .8, .2); lay(B, fx("giantstep", 1), x + .15, 1.4); lay(B, fx("giantstep", 2), x + .95, 1.5); lay(B, fx("quake"), y - .1, .8); lay(B, fx("lava"), y + .2, .6)
L = J_(sys.argv[1].replace(".mp3", ".json"))["clips"]; SAY = [(17, 22, 0), (17, 54, 1), (18, 30, 2)]
for sh, f, i in SAY: c = L[i]; v = take(sys.argv[1], c); lay(V, v, CUT[sh] + f / FL, 1.25)
wetV = V + wet(V, HALL) * .16 + wet(V, ROOM) * .10; talk = np.zeros(len(V))
for sh, f, i in SAY: a_ = int((CUT[sh] + f / FL - .08) * SR); talk[a_:a_ + int((L[i][1] + .16) * SR)] = 1
k = int(.12 * SR); talk = np.convolve(talk, np.ones(k) / k, "same")[:, None]; music = music[:N] * (1 - .52 * talk[:N]); B *= 1 - .4 * talk; body = B + wet(B, HALL) * .10
nrm = lambda x, r: x * (r / (np.sqrt((x[np.abs(x).max(1) > 1e-3] ** 2).mean()) + 1e-9)); mixv = nrm(wetV, .16) + nrm(body, .055); pk = np.abs(mixv).max(); mixv = np.tanh(mixv * 1.1) / 1.1
os.makedirs(ROOT_ + "/public/film", exist_ok=True); out("../../dev/_film/assemble_music", music, "160k"); out("assemble_voice", mixv, "64k"); json.dump(dict(fps=FL, len=END, cuts=[round(c, 4) for c in CUT], title=round(T_, 3), lines=[dict(at=round(CUT[a] + f / FL, 2), len=round(L[i][1], 2), text=t) for (a, f, i), t in zip(SAY, ("Fourteen of you.", "And still, not enough!", "Come. All of you, together."))]), open(ROOT_ + "/src/ui/assemble.json", "w")); print("title at", T_, "cuts", [round(c, 2) for c in CUT])
