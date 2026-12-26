"""The soundtrack, written for this game and played by tools/orchestra.py. usage: python make_score.py <out dir> [track ...]
One melody runs through everything (menu, line-up, victory, ending). The final boss has his own music, which nobody else shares."""
import sys, json, os, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orchestra import *
OUT, ONLY = sys.argv[1], sys.argv[2:]; MF = f"{OUT}/music.json"; META = json.load(open(MF)) if os.path.exists(MF) else {}
def write(name, x, loop=True, br="112k"):
    pad = int(.15 * SR); y = np.concatenate([x[-pad:], x, x[:pad]]) if loop else x
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "libmp3lame", "-b:a", br, f"{OUT}/{name}.mp3"], input=np.clip(y, -1, 1).astype("<f4").tobytes(), check=True); META[name] = dict(start=.15, len=round(len(x) / SR, 5)) if loop else dict(start=0, len=round(len(x) / SR, 3)); json.dump(META, open(MF, "w")); print(f"{name:14s} {len(x) / SR:5.1f} s  {os.path.getsize(f'{OUT}/{name}.mp3') // 1000} KB", flush=True)
D = 38      # D2
# the melody: eight bars of (beat, length, note above D4=62), with its chords
THEME = [(0, 2, 0), (2, 1, 3), (3, 1, 5), (4, 3, 7), (7, .5, 8), (7.5, .5, 7), (8, 2, 5), (10, 1, 3), (11, 1, 2), (12, 4, 0), (16, 2, 0), (18, 1, 3), (19, 1, 5), (20, 2, 7), (22, 2, 12), (24, 1, 10), (25, 1, 8), (26, 1, 7), (27, 1, 5), (28, 4, 7)]
CH = [(0, "m"), (3, "M"), (-2, "M"), (0, "m"), (-4, "M"), (0, "m"), (5, "m"), (-5, "M")]
tri = lambda q: (0, 3, 7) if q == "m" else (0, 4, 7)
near = lambda n, lo: lo + (n - lo) % 12
def pad(s, bus, B, dur, r, q, v=.5, choir=True, high=False):
    s.n(bus + "L", "cb", near(D + r, 28), B, dur, v * .9, 0, .25, .5); s.n(bus + "L", "vcs", near(D + r, 36), B, dur, v, .35, .25, .5)
    for k, x in enumerate(tri(q)): s.n(bus, "vla", near(D + r + x, 55), B, dur, v * .62, .15 - .1 * k, .3, .6); s.n(bus, "vln", near(D + r + x, 62 + 7 * high), B, dur, v * .5, -.45 + .1 * k, .35, .6)
    if choir: [s.n(bus + "C", "choir_aahs", near(D + r + x, 57), B, dur, v * .5, -.3 + .3 * k, .5, .9) for k, x in enumerate(tri(q))]
def lead(s, bus, inst, B, notes=THEME, up=0, v=.7, pan=0., att=.05, rel=.25): [s.n(bus, inst, 62 + up + m, B + t, d, v, pan, att, rel) for t, d, m in notes]
def tutti(s, B, m, dur=.5, v=1.):
    for i, x, w in (("tubaS", -12, 1.1), ("tbnS", 0, 1), ("tbnS", 7, .8), ("hornS", 12, .8), ("vcsS", 0, .8)): s.n("hit", i, near(m + x, {"tubaS": 26, "tbnS": 38, "hornS": 50, "vcsS": 36}[i]), B, dur, v * w, 0, 0, .3)
    s.o("BDrumNewhit_v7*", B, .8 * v); s.o("Timpani/Timpani[12]_Hit*", B, .4 * v)
def rock(s, B, pat, fill=False, crash=False, half=False, ride=False):
    k, sn = pat
    for t in k: s.d("kick", B + t, .95)
    for t in sn: s.d("snare", B + t, .92 if t == int(t) else .30, .05)
    if crash: s.d("crash", B, .42, -.4)
    for i in range(8): s.d("ride" if ride else ("open" if half and i % 2 == 0 else "hat"), B + i / 2, (.20 if ride else .26) * (1 if i % 2 == 0 else .7), .35)
    if fill: [s.d(("snare", "tom1", "tom2", "tom3")[min(3, i // 2)], B + 2 + i / 4, .60 + .05 * i, -.4 + .1 * i) for i in range(8)]
GTR = dict(gL=dict(v=-4, hard=-.92, fx=lambda x: amp(x, 30, 4700), room=.10), gR=dict(v=-4, hard=.92, fx=lambda x: amp(x, 26, 4300), room=.10))
BASS = lambda v=-3: dict(v=v, fx=lambda x: comp(np.tanh((lp(x, 2600) + lp(x, 160) * .8) * 5) / 3.2, -14, 5, .008, .1))
DR = lambda v=0: dict(v=v, fx=drumbus, room=.16)
ORCH = dict(low=dict(v=1, hall=.22), lead=dict(v=2, hall=.34), spic=dict(v=2, hall=.24), hit=dict(v=5, hall=.36), perc=dict(v=-3, hall=.26), pad=dict(v=-1, hall=.40), padL=dict(v=-1, hall=.24), padC=dict(v=-2, hall=.55), fx=dict(v=-9, hall=.3), solo=dict(v=1, hall=.36))
P = lambda *names, **x: {**{k: ORCH[k] for k in names}, **x}
want = lambda *n: not ONLY or any(k in ONLY for k in n)

# ---------- main menu: the theme, slow and wide ----------
if want("lobby"):
    s = Song(76, 32, tail=7)
    for b in range(32):
        B, (r, q), sec = b * 4, CH[b % 8], b // 8; pad(s, "pad", B, 4.2, r, q, (.26, .44, .72, .30)[sec], sec > 0, sec == 2)
        if sec in (1, 2): [s.n("spic", "vcsS", near(D + r + x, 38), B + k / 2, .4, .34 + .10 * (k % 4 == 0), .35, 0, .25) for k, x in enumerate((0, 7, 12, 7, tri(q)[1] + 12, 7, 12, 7))]
        if sec == 2: [s.n("spic", "vlaS", near(D + r + x, 55), B + k / 4, .2, .26 + .10 * (k % 4 == 0), -.2, 0, .2) for k, x in enumerate((0, 0, 7, 0, 12, 0, 7, 0) * 2)]
        if b % 2 == 0: s.put("perc", subhit(), B, .30); s.o("BDrumNewhit_v5*", B, .55)
        if sec == 2: [s.o("BDrumNewhit_v6*", B + t, .5) for t in (2.5, 3, 3.5)]; s.o("Timpani/Timpani1_Hit*", B, .35)
        if sec in (0, 3) and b % 2 == 0: [s.n("solo", "harp", near(D + r + x, 50 + 12 * (k > 2)), B + k * .5, 3, .30, -.3 + k * .1, 0, .8) for k, x in enumerate((0, 7, 12, tri(q)[1] + 12, 19))]
        if b % 8 == 7: s.put("fx", riser(4 * s.b), B, .28); s.o("Snare2-rollSN*", B, .12)
    lead(s, "lead", "horn", 32, up=-12, v=.72); lead(s, "lead", "solo", 0, up=12, v=.34, pan=-.2, att=.15); lead(s, "lead", "horn", 64, v=.60, up=-12); lead(s, "lead", "vln", 64, up=12, v=.55, pan=-.4); lead(s, "lead", "tpt", 64, v=.34, pan=.2); lead(s, "lead", "sitar", 96, v=.34, pan=.25); [s.d("crash", b * 4, .3) for b in (16,)]
    write("lobby", master([s.mix(P("pad", "padL", "padC", "lead", "spic", "perc", "solo", "fx", drums=DR(-6)))], -17)[0])

# ---------- choosing a fighter: a strut that keeps climbing ----------
if want("select"):
    s = Song(116, 16)
    for b in range(16):
        B, r = b * 4, (0, 0, 3, -2)[b % 4]; rock(s, B, ((0, .75, 1.5, 2.5), (1, 3, 3.75)), fill=b % 8 == 7, crash=b % 8 == 0)
        for t, x, d in ((0, 0, .4), (.75, 0, .2), (1, 12, .2), (1.5, 0, .4), (2.25, 10, .2), (2.5, 7, .4), (3.25, 5, .2), (3.5, 3, .4)): s.n("bass", "bass", near(D + r, 26) + x, B + t, d, .9, 0, 0, .05)
        [s.g(D + r, B + t, .3, .8, True) for t in (0, .75, 2.5)]; [s.n("spic", "vlaS", near(D + r + x, 55), B + k / 4, .2, .40 if k % 4 == 0 else .24, -.3, 0, .15) for k, x in enumerate((0, 7, 12, 7, 0, 7, 10, 7, 0, 7, 12, 7, 3, 7, 5, 7))]
        if b >= 8: [s.n("lead", "hornS", near(D + r + 12, 50), B + t, .3, .7) for t in (0, .75, 1.5)]; s.g(D + r, B, 3.8, .55)
        if b % 4 == 3: s.put("fx", riser(2 * s.b), B + 2, .3)
    lead(s, "lead", "tptS", 32, [(t, d, m) for t, d, m in THEME], v=.55); lead(s, "lead", "vln", 32, up=12, v=.42, pan=-.4)
    write("select", master([s.mix(P("spic", "lead", "fx", drums=DR(-1), bass=BASS(-2), **GTR))], -16)[0])

# ---------- the line-up and the card before a fight: cool, heavy, half-time ----------
if want("lineup"):
    s = Song(92, 16)
    for b in range(16):
        B, r = b * 4, (0, 0, -4, 1)[b % 4]; rock(s, B, ((0, 1.5, 2.75), (2,)), fill=b == 15, crash=b == 8, half=False, ride=b >= 8)
        for t, x, d in ((0, 0, 1.3), (1.5, 0, .5), (2.25, 12, .4), (2.75, 7, .5), (3.5, 1 if b % 4 == 1 else 3, .4)): s.n("bass", "bass", near(D + r, 26) + x, B + t, d, .9, 0, 0, .08)
        pad(s, "pad", B, 4.2, r, "m" if r != -4 else "M", .34, b >= 8); [s.n("solo", "harp", near(D + r + x, 62), B + t, 1.5, .34, .3, 0, .6) for t, x in ((.5, 12), (1.25, 7), (2.5, 10), (3.25, 3))]
        s.o("BrakeDrum1*", B + 2, .16, .3); s.o("BDrumNewhit_v5*", B, .35)
        if b >= 8: [s.g(D + r, B + t, d, .5) for t, d in ((0, 1.4), (1.5, 2.3))]
        if b % 8 >= 4: [s.n("lead", "oud" if False else "sitar", 62 + m, B + t, d, .40, -.2, 0, .5) for t, d, m in ((0, .75, 12), (.75, .5, 13), (1.25, .75, 12), (2, .5, 10), (2.5, 1.5, 7))]
    write("lineup", master([s.mix(P("pad", "padL", "padC", "solo", "lead", "perc", drums=DR(-2), bass=BASS(-2), gL={**GTR["gL"], "v": -10}, gR={**GTR["gR"], "v": -10}))], -17)[0])

def fight(name, bpm, riffs, roots, kicks, theme_at, up=0, swing=0, colour="shanai", lufs=-14.5, bars=32):
    """Three layers that share one clock: drums and bass; guitars, strings and brass; and a third that only enters when someone is about to fall."""
    a, m, c = Song(bpm, bars), Song(bpm, bars), Song(bpm, bars)
    for b in range(bars):
        B, r, half = b * 4, roots[b % len(roots)], b // 8; rf = riffs[(b // 8) % len(riffs)]; rock(a, B, kicks[(b // 8) % len(kicks)], fill=b % 8 == 7, crash=b % 8 == 0, ride=half == 3); a.o("BDrumNewhit_v7*", B, .45)
        if b % 4 == 3: [a.o("Timpani/Timpani2_Hit*", B + 3 + k / 4, .22 + .06 * k) for k in range(4)]
        for t, d, x, mute in rf[b % len(rf)]:
            root = D + r + x; a.n("bass", "bassS" if mute else "bass", near(root, 26), B + t, d, .95, 0, 0, .04); m.g(root, B + t, d, .95, mute)
            if not mute: m.n("low", "tbnS", near(root, 38), B + t, d, .6, .2, 0, .2)
        [m.n("spic", i, near(D + r + x, lo), B + k / 4, .2, (.46 if k % 4 == 0 else .28), p, 0, .15) for i, lo, p in (("vlaS", 55, -.15), ("vcsS", 38, .4)) for k, x in enumerate((0, 0, 12, 0, 0, 12, 0, 7, 0, 0, 12, 0, 13 if b % 4 == 2 else 10, 0, 7, 0))]
        if half in (1, 3): pad(m, "pad", B, 4.1, r, "m" if r % 12 not in (1, 8, 10, 3) else "M", .42, half == 3)
        # third layer
        [c.n("spic", "vlnS", near(D + r + x, 74), B + k / 4, .2, .52 if k % 4 == 0 else .34, -.4, 0, .15) for k, x in enumerate((0, 1, 0, 7) * 4)]; [c.n("padC", "choir_aahs", near(D + r + x, 62), B, 4, .5, -.3 + .3 * k, .2, .5) for k, x in enumerate((0, 7, 12))]
        [c.d("tom3", B + t, .5, -.3) for t in (0, .75, 1.5, 2.25, 3)]; [c.d("tom2", B + t, .4, .3) for t in (.5, 1.25, 2, 2.75, 3.5)]
        if b % 2 == 0: tutti(c, B, D + r, .5, .55)
        c.n("pad", "vlnT", near(D + r + 12, 74), B, 4, .42, -.3, .1, .3); c.n("pad", "vlaT", near(D + r + 7, 60), B, 4, .42, .2, .1, .3)
    for k, at in enumerate(theme_at): lead(m, "lead", "horn", at * 4, up=up - (12 if up > 0 else 0), v=.78); lead(m, "lead", colour if k == 0 else "tpt", at * 4, up=up, v=.40, pan=.2); lead(m, "lead", "vln", at * 4, up=up + 12, v=.40, pan=-.4)
    A = a.mix(P("perc", drums=DR(5), bass=BASS(1))); M_ = m.mix(P("spic", "lead", "low", "pad", "padL", "padC", **GTR)); C = c.mix(P("spic", "padC", "pad", "hit", "perc", drums=DR(-5))); L = master([A, M_, C * db(-2)], lufs + 1.2); [write(f"{name}_{n}", x, br="104k") for n, x in zip(("drums", "melody", "critical"), L)]
x = 0; c16 = lambda *hits: [(t, .22, 0, True) for t in hits]
R1 = [c16(0, .25, .5, 1, 1.25, 1.5, 2, 2.25) + [(2.5, .45, 1, False), (3, .45, 4, False), (3.5, .45, 1, False)], c16(0, .25, .5, 1, 1.25, 1.5, 2, 2.25, 2.5) + [(3, .9, 5, False)]]
R2 = [[(0, .95, 0, False)] + c16(1, 1.25, 1.5) + [(1.75, .7, 3, False), (2.5, .45, 5, False), (3, .9, 3, False)], [(0, .95, 0, False)] + c16(1, 1.25, 1.5) + [(1.75, .7, 1, False), (2.5, 1.4, 0, False)]]
if want("battle"): fight("battle", 150, [R1, R2, R1, R2], [0, 0, 1, 0, 0, 0, -2, 1, *(-4, 0, 3, -2, -4, 0, 5, -5)], [((0, .5, 1.5, 2, 2.75), (1, 3)), ((0, 1.5, 2.5, 3.5), (1, 3, 3.75)), ((0, .25, .5, 1.5, 2, 2.25, 2.5, 3.5), (1, 3)), ((0, .5, 1.5, 2, 2.5), (1, 3))], (8, 24))
S1 = [[(0, .4, 0, False), (.75, .2, 0, True), (1, .4, 3, False), (1.75, .2, 0, True), (2, .7, 5, False), (2.75, .2, 6, False), (3, .45, 5, False), (3.5, .45, 3, False)], [(0, .4, 0, False), (.75, .2, 0, True), (1, .4, 3, False), (1.75, .2, 0, True), (2, 1.4, 0, False), (3.5, .45, -2, False)]]
S2 = [[(0, 1.4, 0, False), (1.5, 1.4, 0, False), (3, .9, -2, False)], [(0, 1.4, 0, False), (1.5, .45, 3, False), (2, 1.9, 1, False)]]
if want("ny"): fight("ny", 126, [S1, S2, S1, S2], [0, 0, 0, 0, 5, 5, 3, 1, *(-4, -4, -2, -2, 0, 0, 1, 1)], [((0, .75, 2, 2.75), (1, 3)), ((0, 1.5, 2.25), (1, 3)), ((0, .75, 1.75, 2.5, 3.5), (1, 3, 1.75)), ((0, 1.5, 2.25, 2.5), (1, 3))], (8, 24), colour="tpt")

# ---------- a rival or a boss: orchestra only, dark ----------
if want("rival"):
    a, m, c = Song(138, 24), Song(138, 24), Song(138, 24); rt = (0, 0, 1, 1, -4, -4, -5, -5)
    for b in range(24):
        B, r = b * 4, rt[b % 8]; [a.o("BDrumNewhit_v7*", B + t, .7) for t in (0, 1.5, 3)]; [a.o("Timpani/Timpani1_Hit*", B + t, .34) for t in (0, 3)]; [a.d("tom3", B + t, .5, -.3) for t in (.5, 1, 2, 2.5, 3.5)]; a.put("perc", subhit(1.2), B, .3); [a.o("BrakeDrum1*", B + t, .12, .4) for t in (1, 3)]
        [a.n("spic", "vcsS", near(D + r + x, 36), B + k / 2, .35, .62 if k in (0, 3, 6) else .4, .4, 0, .2) for k, x in enumerate((0, 0, 0, 1, 0, 0, 3, 0))]; [a.n("low", "cb", near(D + r, 28), B + t, .45, .7, 0, 0, .15) for t in (0, 1.5, 3)]
        for t, w in ((0, 1), (1.5, .7), (3, .8)): m.n("hit", "tubaS", near(D + r, 26), B + t, .5, w, 0, 0, .3); m.n("hit", "tbnS", near(D + r, 38), B + t, .5, w * .9, .2, 0, .3); m.n("hit", "tbnS", near(D + r + 7, 45), B + t, .5, w * .7, .3, 0, .3)
        [m.n("spic", "vlaS", near(D + r + x, 55), B + k / 4, .2, .42 if k % 4 == 0 else .26, -.1, 0, .15) for k, x in enumerate((0, 3, 7, 3) * 4)]; pad(m, "pad", B, 4.1, r, "m" if r in (0, 1) else "M", .40, True)
        [c.n("spic", "vlnS", near(D + r + x, 74), B + k / 4, .2, .5 if k % 4 == 0 else .32, -.4, 0, .15) for k, x in enumerate((12, 13, 12, 7) * 4)]; [c.n("padC", "choir_aahs", near(D + r + x, 62), B + t, 1.4, .7, -.3 + .3 * k, .05, .4) for t in (0, 1.5) for k, x in enumerate((0, 7, 12))]; c.o("Anvil_Hit*", B, .10, .3); c.d("crash", B, .22) if b % 4 == 0 else None; [c.o("BDrumNewhit_v6*", B + t, .4) for t in (.5, 1, 2, 2.5)]
    line = [(0, 3, 0), (3, 1, 1), (4, 3, 0), (7, 1, -2), (8, 3, 1), (11, 1, 5), (12, 4, 3), (16, 3, 8), (19, 1, 7), (20, 3, 3), (23, 1, 5), (24, 4, 7), (28, 4, 6)]
    for at in (32, 64): lead(m, "lead", "horn", at, line, v=.85); lead(m, "lead", "tbn", at, line, up=-12, v=.6, pan=.3); lead(c, "lead", "tpt", at, line, up=12, v=.45); lead(c, "lead", "vln", at, line, up=24, v=.45, pan=-.4)
    L = master([a.mix(P("perc", "spic", "low", drums=DR(2))) * db(3), m.mix(P("spic", "hit", "lead", "pad", "padL", "padC")), c.mix(P("spic", "padC", "lead", "perc", drums=DR(-6))) * db(-1)], -14); [write(f"rival_{n}", y, br="104k") for n, y in zip(("drums", "melody", "critical"), L)]

# ---------- the final boss: his own key, his own metre, his own bell. One layer for each phase of the fight ----------
if want("final"):
    BPM, BARS, E = 112, 24, 40 - 3; a, m, c = Song(BPM, BARS), Song(BPM, BARS), Song(BPM, BARS); rt = (0, 0, 0, 1, 0, 0, -4, -1); n3 = near      # C sharp minor with a flattened second
    call = [(0, 1.5, 0), (1.5, 1.5, 1), (3, 5, -5), (8, 1.5, 0), (9.5, 1.5, 1), (11, 5, 6), (16, 1.5, 7), (17.5, 1.5, 8), (19, 5, 0), (24, 2, 3), (26, 2, 1), (28, 4, 0)]
    for b in range(BARS):
        B, r = b * 4, rt[b % 8]; root = E + r
        # one: he is only watching. A low pulse in threes and twos, a bell, voices under the floor
        [a.n("low", "vcsS", n3(root, 36), B + t, .4, .75, .3, 0, .25) for t in (0, 1.5, 3)]; [a.n("low", "cb", n3(root, 28), B + t, .5, .9, 0, 0, .3) for t in (0, 1.5, 3)]; [a.n("low", "vcsS", n3(root + (1 if t > 3 else 0), 36), B + t, .3, .36, .4, 0, .2) for t in (.5, 1, 2, 2.5, 3.5)]
        [a.o("BDrumNewhit_v7*", B + t, w) for t, w in ((0, .95), (1.5, .55), (3, .7))]; a.put("perc", subhit(2.0, 40), B, .42); [a.n("padC", "choir_aahs", n3(root + x, 45), B, 4.2, .62, p, .5, .8) for x, p in ((0, -.4), (7, .4))]
        if b % 2 == 0: [a.n("bell", "tubular_bells", E + 24 + x, B, 6, w, 0, 0, 2) for x, w in ((0, 1), (-12, .9), (6, .28))]
        a.n("pad", "vlaT", n3(root + 1, 56), B, 4, .22, -.2, .6, .5)
        # two: he has learned you. Brass, war drums, full strings
        for t, w in ((0, 1), (1.5, .8), (3, .9)): [m.n("hit", i, n3(root + x, lo), B + t, .7, w * g_, p, 0, .4) for i, x, lo, g_, p in (("tubaS", 0, 26, 1.1, 0), ("tbnS", 0, 38, 1, .3), ("tbnS", 7, 45, .8, .35), ("hornS", 12, 50, .8, -.3))]
        [m.d("tom3", B + t, w, -.25) for t, w in ((0, .9), (.5, .4), (1.5, .8), (2, .4), (2.5, .5), (3, .9), (3.5, .6))]; [m.d("tom2", B + t, .45, .35) for t in (.75, 1.25, 2.25, 3.25, 3.75)]; [m.n("spic", i, n3(root + x, lo), B + k / 4, .2, .5 if k in (0, 6, 12) else .30, p, 0, .15) for i, lo, p in (("vlaS", 55, -.15), ("vlnS", 73, -.45)) for k, x in enumerate((0, 0, 1, 0, 7, 0, 0, 0, 1, 0, 6, 0, 0, 1, 7, 6))]
        # three: main event. Guitars, kit and the whole choir
        [c.g(root, B + t, d, 1.0) for t, d in ((0, 1.4), (1.5, 1.4), (3, .95))] if b % 8 < 6 else [c.g(root, B + k / 4, .2, .95, True) for k in range(16)]; rock(c, B, ((0, .25, .5, 1.5, 1.75, 2, 3, 3.25, 3.5), (1, 2.5) if b % 2 else (1, 3)), fill=b % 8 == 7, crash=b % 4 == 0); [c.n("bass", "bass", n3(root, 25), B + t, d, 1, 0, 0, .05) for t, d in ((0, 1.4), (1.5, 1.4), (3, .9))]
        [c.n("padC", "choir_aahs", n3(root + x, 61), B + t, 1.45, .9, p, .04, .4) for t in (0, 1.5) for x, p in ((0, -.4), (3 if r in (0, 1) else 4, 0), (7, .4), (12, .1))]; c.d("china", B + 1.5, .22, .5)
    for at in (0, 32, 64): lead(m, "lead", "horn", at, [(t, d, n + E - 50 + 12) for t, d, n in call], v=.9); lead(m, "lead", "tbn", at, [(t, d, n + E - 62 + 12) for t, d, n in call], v=.7, pan=.3); lead(c, "lead", "tpt", at, [(t, d, n + E - 50 + 24) for t, d, n in call], v=.5); lead(c, "lead", "vln", at, [(t, d, n + E - 50 + 36) for t, d, n in call], v=.5, pan=-.4)
    A = a.mix(P("low", "perc", "pad", padC=dict(v=1, hall=.7), bell=dict(v=3, hall=.6))) * db(2); M_ = m.mix(P("hit", "spic", "lead", drums=DR(1))); C = c.mix(P("padC", "lead", drums=DR(1), bass=BASS(-2), gL={**GTR["gL"], "v": -2}, gR={**GTR["gR"], "v": -2})); L = master([A, M_ * db(-1), C * db(-1)], -12.8); [write(f"final_{n}", y, br="112k") for n, y in zip(("drums", "melody", "critical"), L)]

# ---------- endings and stings ----------
def sting(name, s, plan, sec, lufs=-15, fade=.4, br="112k"):
    s.fold = False; x = s.mix(plan)[:int(sec * SR)]; k = int(fade * sec * SR); x[-k:] *= (np.linspace(1, 0, k) ** 1.5)[:, None]; write(name, master([x], lufs)[0], False, br)
FULL = P("pad", "padL", "padC", "lead", "spic", "hit", "perc", "solo", "fx", drums=DR(0), bass=BASS(-2), **GTR)
if want("victory"):
    s = Song(126, 10); [tutti(s, t, D + r, d, 1) for t, r, d in ((0, 0, .5), (.75, 0, .5), (1.5, 3, .6), (2.25, 5, .5), (3, 8, .8))]; [s.d(k, t, .9) for k, t in (("kick", 0), ("kick", .75), ("snare", 1.5), ("kick", 2.25), ("snare", 3), ("snare", 3.25), ("snare", 3.5), ("tom2", 3.75))]
    for k, (r, q) in enumerate(((0, "M"), (-4, "M"), (-2, "M"), (0, "M"), (0, "M"))): B = 4 + 4 * k; pad(s, "pad", B, 4.2 + 8 * (k == 4), r, q, .7, True, True); s.g(D + r, B, 3.9, .6); rock(s, B, ((0, 1.5, 2, 2.5), (1, 3)), crash=True) if k < 4 else (s.d("crash", B, .6), tutti(s, B, D, 2, 1)); [s.n("bass", "bass", near(D + r, 26), B + t, .45, .8) for t in range(4)]
    lead(s, "lead", "tpt", 4, [(0, 2, 0), (2, 1, 4), (3, 1, 5), (4, 3, 7), (7, 1, 8), (8, 2, 10), (10, 1, 8), (11, 1, 7), (12, 4, 12), (16, 6, 12)], v=.62); lead(s, "lead", "horn", 4, [(0, 2, 0), (2, 1, 4), (3, 1, 5), (4, 3, 7), (7, 1, 8), (8, 2, 10), (10, 1, 8), (11, 1, 7), (12, 4, 12), (16, 6, 7)], v=.8, up=-12); lead(s, "lead", "vln", 4, [(0, 2, 0), (2, 1, 4), (3, 1, 5), (4, 3, 7), (7, 1, 8), (8, 2, 10), (10, 1, 8), (11, 1, 7), (12, 4, 12), (16, 6, 16)], v=.5, up=12, pan=-.4); sting("victory", s, FULL, 14.5)
if want("defeat"):
    s = Song(60, 6); [pad(s, "pad", t, d, r, q, .55, True) for t, d, r, q in ((0, 2.2, 0, "m"), (2, 2.2, -4, "M"), (4, 2.2, 5, "m"), (6, 7, 0, "m"))]; lead(s, "lead", "solo", 0, [(.5, 1.5, 12), (2, 1, 10), (3, 1, 8), (4, 1.5, 7), (5.5, .5, 5), (6, 5, 3)], v=.62, att=.1, rel=.6); lead(s, "lead", "vcs", 0, [(0, 2, 0), (2, 2, -4), (4, 2, -7), (6, 5, -12)], v=.5); s.put("perc", subhit(2.4, 40), 0, .5); s.o("BDrumNewhit_v5*", 0, .6); s.o("BDrumNewhit_v5*", 6, .5); s.n("solo", "tubular_bells", 62, 6, 5, .30, 0, 0, 2); sting("defeat", s, FULL, 12, -17)
if want("finalWin"):      # what plays when the boss wins, or when he is finally beaten
    E = 37; s = Song(80, 6); s.n("bell", "tubular_bells", E + 24, 0, 8, 1, 0, 0, 3); s.n("bell", "tubular_bells", E + 12, 0, 8, .9, 0, 0, 3); [tutti(s, t, E + r, 1.2, 1) for t, r in ((0, 0), (1.5, 1), (3, -5))]; pad(s, "pad", 3, 9, -1, "m", .75, True); lead(s, "lead", "horn", 0, [(0, 1.5, E - 38), (1.5, 1.5, E - 37), (3, 7, E - 43)], v=1); s.put("perc", subhit(3, 36), 3, .8); sting("bosswin", s, {**FULL, "bell": dict(v=3, hall=.6)}, 11, -14.5)
if want("reveal"):
    E = 37; s = Song(80, 4); s.put("fx", riser(3 * s.b), 0, .7); s.n("bell", "tubular_bells", E + 24, 3, 6, 1, 0, 0, 3); s.n("bell", "tubular_bells", E + 12, 3, 6, .9, 0, 0, 3); tutti(s, 3, E, 1.6, 1.1); s.put("perc", subhit(3, 36), 3, 1); [s.n("padC", "choir_aahs", near(E + r, 49), 3, 6, .9, p, .1, 1) for r, p in ((0, -.4), (1, .3), (7, 0))]; [s.n("lead", "tbn", E + x, 3, 4, .8, p, .02, .8) for x, p in ((12, -.2), (13, .3))]; sting("reveal", s, {**FULL, "bell": dict(v=2, hall=.6), "fx": dict(v=-6, hall=.2)}, 8.5, -14.5)
