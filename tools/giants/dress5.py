"""What the last five wear. Volt: a runner's suit with live wires. Iron: a siege wall. Star: the ring's own finery. Rime: armour that froze. Beast: scraps and chains."""
from dress import *
NEEDLE, HEAT, ICE = "#d4ff4a", "#ff7a1c", "#7fd4ff"
def bar(e, w): return line(e, w)
def volt():
    s = Outfit("volt"); s.foot(); ink, slate = "#121418", "#262b31"
    def suit(p):
        o = canvas(p.X, p.Y, ink); o = tint(o, slate, (p.leg & (np.abs(p.a) > 55) & (np.abs(p.a) < 125)) * .9); kn = p.leg & (np.abs(p.t - 1.0) < .17) & (np.abs(p.a) < 58); o = mix(o, rubber(p.X, p.Y, "#0c0d10", r=.5), kn * 1.); o = seam(o, np.where(kn, ((p.Y / .018) % 1 - .5) * .018, 9), .0022, .002, .6)
        z_ = p.a - 90 * np.sign(p.a) + 13 * (np.abs((p.t * 3.2) % 1 * 2 - 1) * 2 - 1); return tint(o, NEEDLE, line(np.where(p.leg & (p.t > .30) & (p.t < 1.72), z_ * .0016, 9), .0022))
    trousers(s, suit, [(0, .098), (.5, .092), (1, .078), (1.5, .066), (1.88, .058)], hem=1.88, fold=.004, ease=((-.3, .006), (.2, .004)))
    shoes(s, "boots", lambda p: tint(seam(rubber(p.X, p.Y, "#16181c", r=.45), np.where(p.y > .07, ((p.y / .030) % 1 - .5) * .03, 9), .002, .0014), NEEDLE, line(p.y - .040, .003) * (p.z < .10)), top=1.66, sole_col="#0a0b0c", h=.026, ease=.006, stiff=16)
    def vest(p):
        o = leather(p.X, p.Y, "#1a1d21", r=.38, worn=.1); o = seam(o, np.where(p.trunk, p.ax - .070 - .06 * (p.v - .6), 9), .002, .0018, .6); o = tint(o, "#2e343b", (p.trunk & (p.ax > .075 + .06 * (p.v - .6))) * .8); y = (p.v - .72) * s.T; zz = np.abs(p.x) * .8 + y + .018 * np.sign(np.sin(p.x * 70)); o = tint(o, NEEDLE, line(np.where(p.trunk & ~p.back & (p.ax < .15), zz - .02, 9), .0026)); sp = np.where(p.trunk & p.back, p.x + .012 * (np.abs((p.Y / .07) % 1 * 2 - 1) * 2 - 1), 9); return tint(o, NEEDLE, line(sp, .0030) + line(p.f - .005, .0014) * .8)
    upper(s, "vest", vest, v=(.14, 1.4), neck=(.030, .006, .066, 2.0), armhole=.02, ease=.005, stiff=26, fold=.002, layer=2, thick=.005); s.neck_piece("collar", [(0, 0), (.004, .030), (.012, .052)], lambda u, v, w, h: tint(leather(u * w, v * h, "#16181c", r=.4), NEEDLE, line((v - .9) * h, .0016)), gap=46, ease=.006, thick=.005)
    for q in "LR":      # copper coils round the forearms, on one arm up to the shoulder
        s.wear(f"sleeve{q}", lambda p: tint(seam(rubber(p.X, p.Y, "#101215", r=.5), ((p.t / .055) % 1 - .5) * .0155, .0025, .0022, .7), NEEDLE, line(np.where(np.abs(p.a - 90) < 60, (p.a - 90) * .0009 + .010 * (np.abs((p.t * 7) % 1 * 2 - 1) * 2 - 1), 9), .0020)), s.region(arms=(1.10 if q == "R" else .62, 1.90), sides=q), ease=.005, stiff=9, fold=0, layer=2, thick=.004)
        for i, t in enumerate((1.18, 1.27, 1.36, 1.45)): s.cuff(f"coil{q}{i}", "arm", q, t, .011, lambda u, v, w, h: metal(u * w, v * h, "#b0682c", r=.28), ease=.008, bulge=.005, thick=.004)
        hands(s, f"glove{q}", lambda p: tint(leather(p.X, p.Y, "#15171a", r=.5), NEEDLE, line(p.f - .004, .0016)), sides=q, ease=.0030, frm=1.84)
        pad(s, f"shin{q}", "leg", q, 1.42, 0, (.085, .20, .020), lambda u, v, w, h: tint(leather(u * w, v * h, "#23272d", r=.32), NEEDLE, line((u - .5) * w + .010 * (np.abs((v * 4) % 1 * 2 - 1) * 2 - 1), .0024) * (np.abs(v - .5) < .40)), dome=.5, round_=.4, px=(96, 192), out_=.004)
    s.belt("belt", .13, .045, G2(leather, "#0f1012", .005), ease=.008, thick=.006); s.box("cell", s.front + [0, 0, .004], [0, 0, 1.], (0, 1, 0), (.070, .052, .018), lambda u, v, w, h: tint(metal(u * w, v * h, "#3a3f46", r=.3), NEEDLE, line((u - .5) * w + .008 * (np.abs((v * 3) % 1 * 2 - 1) * 2 - 1), .0035) * (np.abs(v - .5) < .34)), s.weights(s.front[None], ("Pelvis", "Spine"))[0], (112, 84), .4, .3)
    for i, x in enumerate((-.10, .10)): s.strip(f"tail{i}", (x, s.hip + .11 * s.T, -.13), .52, .060, lambda u, v, w, h: tint(satin(u * w, v * h, "#1a1d22", r=.5), NEEDLE, line(np.minimum(u, 1 - u) * w - .006, .0018) + (v > .93) * 1.), sway=1.8, size=(96, 384))
    return s
def iron():
    s = Outfit("iron"); z = np.array([0, 0, 1.]); base = "#575c63"; br = "#8a6432"
    def slab(X, Y, f, studs=None, brass=.010, heat=None):
        o = forged(X, Y, None, base, .46); rust = np.clip(nz(X, Y, .05, 6) - .5, 0, 1) * .35; o = tint(o, "#5a3420", rust); o = tint(o, br, line(f - brass * .55, brass * .5) * .9); o = seam(o, f - brass * 1.6, .0020, .0022, .7)
        if studs is not None: o = tint(o, "#b98c4a", studs)
        if heat is not None: o = tint(seam(o, heat, .005, .003, .85), HEAT, line(heat, .0019))
        return o
    ed = lambda u, v, w, h: np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h)
    trousers(s, lambda p: scales(p.X, p.Y, "#4c5157", w=.020, h=.018, r=.4), [(0, .140), (.5, .130), (1, .096), (1.5, .080)], hem=1.9, fold=.004)
    shoes(s, "boots", lambda p: seam(forged(p.X, p.Y, None, base, .46), np.where(p.z > .02, ((p.z / .036) % 1 - .5) * .036, 9), .0028, .003, .75), top=1.55, sole_col="#15161a", h=.044, ease=.016, stiff=30, outw=.018)
    upper(s, "mail", lambda p: scales(p.X, p.Y, "#4c5157", w=.020, h=.018, r=.4), v=(-.05, 1.4), arms=(0, 1.30), neck=(.0, .0, .08, 2), ease=.010, stiff=50, fold=.003, layer=1)
    # one breast plate like a gate: a ridge down the middle, two bands, a furnace slit in the chest
    def gate(p): X, Y = p.x, (p.v - .5) * s.T; f = p.f; st = ((np.hypot((np.abs(p.ta) / 24 % 1 - .5) * .06, np.abs(Y - .16) - .012) < .0075) | (np.hypot((np.abs(p.ta) / 24 % 1 - .5) * .06, np.abs(Y + .05) - .012) < .0075)) * 1.; o = slab(p.X, p.Y, f, st * .9); o = seam(o, np.abs(Y - .16) - .026, .0024, .0026, .7); o = seam(o, np.abs(Y + .05) - .026, .0024, .0026, .7); fr = ~p.back; g = np.where(fr & (np.abs(X) < .115 - .0 * Y), np.minimum.reduce([np.abs(Y - .100), np.abs(Y - .075), np.abs(Y - .050)]), 9); return tint(seam(o, g, .0055, .004, .9), HEAT, line(g, .0028))
    plate(s, "gate", gate, s.region(torso=(.20, 1.10), neck=(.035, .02, .11, 2.2), armhole=-.10), ease=[(.2, .040), (.5, .046), (.8, .040), (1.1, .030)], stiff=90, bevel=.012, thick=.014)
    s.neck_piece("gorget", [(0, 0), (.022, .026), (.050, .052), (.058, .060)], lambda u, v, w, h: slab(u * w, v * h, ed(u, v, w, h), (np.hypot((u * 26 % 1 - .5) * w / 26, (v - .5) * h) < .006) * .9), ease=.014, thick=.012, width=None, drop=.004)
    for q, sg in (("L", 1), ("R", -1)):
        for i, (t0, t1, e, w) in enumerate(((.50, .98, .030, .16), (.22, .72, .056, .19), (-.42, .42, .092, .23))): f = patch(s, "arm", q, t0, t1, 84, w, .03); s.wear(f"wall{q}{i}", lambda p: slab(p.X, p.Y, p.f, brass=.014, heat=(np.where(np.abs(p.a - 84) < 26, np.abs(p.f - .060), 9) if i == 2 else None)), f, ease=e, stiff=70, bevel=.014, thick=.016, fold=0, layer=5 + i, plate=True)
        s.wear(f"brace{q}", lambda p: slab(p.X, p.Y, p.f, brass=.012), s.region(arms=(1.02, 1.90), sides=q, soft=3), ease=.034, stiff=30, bevel=.012, thick=.014, fold=0, layer=4, plate=True); hands(s, f"glove{q}", lambda p: seam(forged(p.X, p.Y, None, "#2c2f33", .5), ((p.t * 14) % 1 - .5) * .012, .0016, .0014, .65), sides=q, ease=.009, frm=1.82, stiff=6)
        for i in range(3): s.cuff(f"rib{q}{i}", "arm", q, 1.22 + .22 * i, .030, lambda u, v, w, h: tint(metal(u * w, v * h, br, r=.36), "#2a2119", line((np.abs(v - .5) - .42) * h, .002)), ease=.012, bulge=.012, thick=.010)
        for j in range(4): W = s.weights(s.jt[f"{q} Finger1"][None], [f"{q} Hand"])[0]; a, b_ = s.jt[f"{q} Finger1"], s.jt[f"{q} Finger4"]; c = a + (b_ - a) * j / 3; d = L2((c - s.jt[f"{q} Hand"])[None])[0]; n = L2(np.cross(d, b_ - a)[None])[0]; n = n * np.sign(n @ np.array([sg, .35, .1])); s.box(f"knuckle{q}{j}", c + n * .020 - d * .006, n, d, (.026, .036, .022), lambda u, v, w, h: metal(u * w, v * h, br, r=.32), W, (32, 40), .5, .6)
        plated(s, "greave", "leg", q, 1.08, 1.90, 0, .115, .030, .06, layer=4, glow=False); plated(s, "calfplate", "leg", q, 1.10, 1.80, 180, .095, .028, .1, layer=4, glow=False); plated(s, "thighplate", "leg", q, .10, .84, 40, .150, .028, .1, layer=4, glow=False)
        for n_ in ("greave", "calfplate", "thighplate"): s.looks[n_ + q] = lambda p: slab(p.X, p.Y, p.f, brass=.012)
        pad(s, f"knee{q}", "leg", q, 1.0, 0, (.17, .17, .070), lambda u, v, w, h: slab(u * w, v * h, ed(u, v, w, h), (np.hypot((u - .5) * w, (v - .5) * h) < .022) * 1.), dome=.7, round_=.5, px=(128, 128), out_=.012)
    s.belt("belt", .10, .135, lambda u, v, w, h: slab(u * w, v * h, np.minimum(v, 1 - v) * h, (np.hypot((u * 22 % 1 - .5) * w / 22, (v - .5) * h) < .013) * .9), ease=.034, thick=.016, bulge=.008, size=(1024, 128))
    s.box("lock", s.front + z * .006, z, (0, 1, 0), (.20, .17, .045), lambda u, v, w, h: (lambda x, y: tint(slab(u * w, v * h, ed(u, v, w, h)), HEAT, line(np.abs(x), .004) * (np.abs(y) < .05) + (np.hypot(x, y - .018) < .014)))((u - .5) * w, (v - .5) * h), s.weights(s.front[None], ("Pelvis", "Spine"))[0], (192, 160), .25, .2)
    s.skirt("tasset", .02, .66, lambda u, v, w, h: seam(slab(u * w, v * h, ed(u, v, w, h), (np.hypot((np.abs(u - .5) - .36) * w, (v * 4 % 1 - .5) * h / 4) < .007) * .9), ((v * 4) % 1 - .02) * h / 4, .003, .003, .8), arcs=((-26, 26), (32, 80), (86, 134), (140, 220), (226, 274), (280, 328)), flare=.060, ease=.040, folds=0, waves=1, follow=.72, thick=.014, sway=.18)
    return s
def star():
    s = Outfit("star"); wine, cream, gold = "#7a1230", "#efe6d6", "#d9b25a"
    flame = lambda X, Y, k=.05: line(np.abs((X / k) % 1 - .5) * k - .5 * k * (1 - np.abs((Y / (k * 1.4)) % 1 - .5) * 2) * .8, .0012)
    # Thai boxing shorts: satin, wide hems, gold flames along the sides
    def sh(p): o = satin(p.X, p.Y, wine, r=.36); low = .60 - p.t; o = tint(o, gold, (p.leg & (np.abs(np.abs(p.a) - 95) < 34)) * flame(p.X, p.Y) * .95); o = tint(o, cream, line(np.where(p.leg, low * .4 - .012, 9), .007)); return tint(o, gold, line(np.where(p.leg, low * .4 - .026, 9), .0022))
    s.wear("shorts", sh, s.region(torso=(-1, .26), legs=(0, .60)), ease=.010, stiff=50, trouser=[(0, .112), (.3, .122), (.6, .132)], fold=.007, layer=2)
    s.belt("band", .235, .060, lambda u, v, w, h: tint(tint(satin(u * w, v * h, cream, r=.4), wine, line((np.abs(v - .5) - .36) * h, .0025)), gold, flame(u * w, v * h, .030) * (np.abs(v - .5) < .28)), ease=.008, thick=.006, size=(1024, 80))
    def top_(p): o = satin(p.X, p.Y, "#5a0f2a", r=.40); o = tint(o, gold, flame(p.X, p.Y, .032) * p.trunk * np.clip(1.5 - np.abs(p.v - .62) * 9, 0, 1) * .9); o = seam(o, np.where(p.trunk & ~p.back, p.ax - .045 - .10 * np.abs(p.v - .72), 9), .0015, .0012, .4); e = p.f; o = tint(o, cream, line(e - .007, .006)); o = tint(o, gold, line(e - .016, .0018)); d = np.hypot(p.x * 1.0, (p.v - .845) * s.T); return tint(o, gold, (p.trunk & ~p.back) * (line(np.abs(p.x) + np.abs((p.v - .80) * s.T) - .022, .002)))
    upper(s, "top", top_, v=(.53, 1.4), neck=(.080, .110, .064, 1.7), armhole=-.13, ease=.005, stiff=18, fold=.001)
    s.neck_piece("nuam", [(0, 0), (.018, -.016), (.036, -.042)], lambda u, v, w, h: tint(tint(tint(satin(u * w, v * h, "#8a1636", r=.4), gold, line((v - .10) * h, .003) + line((v - .92) * h, .004) + line((v - .52) * h, .0016)), gold, (np.abs(((u * 44) % 1 - .5) * w / 44) + np.abs((v - .32) * h) < .0068) * 1.), cream, (np.hypot(((u * 44) % 1 - .5) * w / 44, (v - .74) * h) < .0050) * 1.), gap=0, ease=.001, thick=.005, tilt=.55, size=(1024, 96))
    for q, sg in (("L", 1), ("R", -1)):
        s.wear(f"rope{q}", lambda p: (lambda o, k: (o.__setitem__(3, o[3] + .0022 * np.abs(np.sin(np.pi * k))), tint(o, "#8d7a5a", .35 * (np.abs(np.sin(np.pi * k)) < .35)))[1])(linen(p.X, p.Y, "#e6d9bd"), p.Y / .0085 + p.X / .0085 * .35), s.region(arms=(1.38, 2.22), sides=q), ease=.0045, stiff=5, fold=0, thick=.004)
        s.cuff(f"arm{q}", "arm", q, .52, .020, lambda u, v, w, h: tint(satin(u * w, v * h, wine, r=.4), gold, line((np.abs(v - .5) - .33) * h, .0016)), ease=.004, thick=.004, bulge=.003); c, n, W = s.at(s.jt[f"{q} UpperArm"] * .48 + s.jt[f"{q} Forearm"] * .52 + [sg * .07, 0, .0])
        s.wear(f"ankle{q}", lambda p: tint(tint(knit(p.X, p.Y, wine, .004), cream, line((p.t - 1.62) * .4, .004)), gold, line((p.t - 1.86) * .4, .003)), s.region(legs=(1.56, 1.97), sides=q), ease=.0030, stiff=8, fold=.001, layer=1)
    for i, x in enumerate((-.105, .105)):
        s.strip(f"sash{i}", (x, s.hip + .20 * s.T, .10), .44 - .05 * i, .052, lambda u, v, w, h: tint(tint(satin(u * w, v * h, "#b01e48", r=.36), gold, line(np.minimum(u, 1 - u) * w - .005, .0018) + flame(u * w, v * h, .045) * (v > .55)), gold, (v > .95) * 1.), sway=1.7, size=(96, 320))
    # the headband of the ring, with two tassels behind
    J = s.jt; c = np.array([0, J["LEye"][1] + .073, J["Head"][2] + .014]); W = s.weights(J["Head"][None], ["Head"])[0]; k = (s.hUV[:, 1] < .5) & (np.abs(s.hP[:, 0]) < np.where(s.hP[:, 1] < J["LEye"][1] + .045, .066, 1)); P = s.ring(None, c, [0, 1, .30], .020, .0055, [(0, 0), (.5, .004), (1, 0)], use=(s.hP[k], s.hW[k]), M=64, hug=1.); s.piece("mongkol", P, W, lambda u, v, w, h: tint(tint(satin(u * w, v * h, wine, r=.4), gold, line(((u * w / .016 + v * 1.0) % 1 - .5) * .016, .0030)), cream, line((np.abs(v - .5) - .44) * h, .0012)), (768, 40), thick=.006, closed=True)
    bk = P[P.shape[0] // 2, P.shape[1] // 2]
    for i, sg in enumerate((-1, 1)): t = np.linspace(0, 1, 9)[:, None]; Q = bk + np.array([sg * .012, 0, -.006]) + t * np.array([sg * .03, -.17, -.045]); s.roll(f"tassel{i}", Q, .007, lambda v, u, h, w: tint(satin(u * w, v * h, wine, r=.5), gold, line((v % .5 - .25) * .1, .004)), np.broadcast_to(W, (9, len(s.jn))), (128, 32), M=7, sway=np.linspace(0, 1, 9) * 1.4, taper=[(0, .7), (.6, .7), (.72, 1.7), (1, 1.2)])
    return s
def shard(s, name, c, n, length, rad, W, up=(0, 1, 0), bend=0., faces=6):
    """A crystal: straight, six-sided, pointed."""
    n = L2(np.asarray(n, float)[None])[0]; t = np.linspace(0, 1, 6)[:, None]; P = np.asarray(c) - n * .015 + n * length * t + np.asarray(up, float) * length * bend * t ** 2
    def look(v, u, h, w): o = satin(u * w, v * h, "#9fc6e6", r=.10); fc = np.floor(u * faces); o[0] = o[0] * (.62 + .13 * ((fc * 7) % 4))[:, None]; o = tint(o, "#e9f7ff", line(((u * faces) % 1 - .5) * .02 + .01, .0014) * .9 + np.clip(v * 1.4 - .75, 0, .8)); return tint(o, "#17324f", np.clip(.55 - v * 1.6, 0, .55))
    s.roll(name, P, rad, look, np.broadcast_to(W, (6, len(s.jn))), (96, 48), M=faces, taper=[(0, 1.0), (.62, .92), (.80, .60), (1, .02)])
def rime():
    s = Outfit("rime"); z = np.array([0, 0, 1.]); r = np.random.default_rng(12); navy, silver = "#16243d", "#b9c6d4"
    def frost(X, Y, f=None, col=navy, r_=.30):
        o = metal(X, Y, col, r=r_, worn=.5); k = np.clip(nz(X, Y, .10, 4) * .5 + nz(X, Y, .0045, 5) * .35 - .42, 0, 1); vein = np.clip(1 - np.abs(nz(X, Y, .040, 9)) / .035, 0, 1) * .40
        if f is not None: k = np.maximum(k, np.clip(1 - (f - .004) / .026 + .55 * nz(X, Y, .005, 7), 0, 1) * .75); 
        o = tint(o, "#a9d3ee", k * .75); o = tint(o, "#4aa8e8", vein); o[1] = np.clip(o[1] + .25 * k, .1, .9); o[2] = o[2] * (1 - .8 * k); o[3] = o[3] + .0014 * k
        if f is not None: o = tint(o, silver, line(f - .005, .0040)); o = seam(o, f - .013, .0016, .0016, .6)
        return o
    trousers(s, lambda p: seam(leather(p.X, p.Y, "#101a2b", r=.5), np.where(p.leg, ((p.t * 8 + np.abs(p.a) / 120) % 1 - .5) * .05, 9), .002, .0014, .5), [(0, .122), (.5, .116), (1, .096), (1.5, .084)], hem=1.9, fold=.005)
    shoes(s, "boots", lambda p: frost(p.X, p.Y, np.where(p.z > .03, np.abs((p.z / .05) % 1 - .5) * .05, .1), r_=.34), top=1.5, sole_col="#0c121d", h=.032, ease=.012, stiff=26, outw=.010)
    upper(s, "under", lambda p: scales(p.X, p.Y, "#20304c", w=.026, h=.024, r=.32), v=(-.05, 1.4), arms=(0, 1.2), neck=(.0, .0, .08, 2), ease=.007, stiff=44, fold=.003, layer=1)
    def chest(p): o = frost(p.X, p.Y, p.f); y = (p.v - .74) * s.T; g = np.where(~p.back & p.trunk, np.minimum(np.abs(p.ax * 1.0 + y * .9), np.abs(p.ax * .8 - (y + .16))), 9); o = seam(o, g - .008, .002, .002, .7); o = tint(o, silver, line(g - .004, .003)); rn = np.where(~p.back & p.trunk, np.hypot(p.x, y - .012), 9); return tint(o, ICE, (rn < .017) * 1. + line(rn - .026, .002))
    plate(s, "chest", chest, s.region(torso=(.42, 1.08), neck=(.060, .02, .095, 1.6), armhole=-.12), ease=[(.4, .018), (.7, .026), (1.1, .018)], stiff=50, bevel=.009, thick=.010)
    plate(s, "waist", lambda p: seam(frost(p.X, p.Y, p.f), ((p.v / .10) % 1 - .5) * .10 * s.T, .0024, .0028, .75), s.region(torso=(.10, .46)), ease=.014, stiff=44, bevel=.006, thick=.008, layer=2)
    s.neck_piece("gorget", [(0, 0), (.014, .034), (.034, .072)], lambda u, v, w, h: frost(u * w, v * h, np.minimum(v, 1 - v) * h), gap=50, ease=.018, thick=.008)
    for q, sg in (("L", 1), ("R", -1)):
        for i, (t0, t1, e, w) in enumerate(((.36, .86, .024, .13), (-.34, .46, .056, .18))): f = patch(s, "arm", q, t0, t1, 86, w, .45); s.wear(f"pauldron{q}{i}", lambda p: frost(p.X, p.Y, p.f), f, ease=e, stiff=44, bevel=.010, thick=.011, fold=0, layer=5 + i, plate=True)
        s.wear(f"brace{q}", lambda p: seam(frost(p.X, p.Y, p.f), np.where(np.abs(p.a - 90) < 60, (p.a - 90) * .0012, 9), .0024, .002, .6), s.region(arms=(1.08, 1.88), sides=q, soft=3), ease=.020, stiff=22, bevel=.008, thick=.009, fold=0, layer=4, plate=True); hands(s, f"glove{q}", lambda p: seam(leather(p.X, p.Y, "#0f1828", r=.4), ((p.t * 15) % 1 - .5) * .011, .0012, .001, .5), sides=q, ease=.0045, frm=1.82)
        plated(s, "greave", "leg", q, 1.08, 1.86, 0, .092, .020, .3, layer=4, glow=False); s.shells[-1]["name"] = f"greave{q}"; s.looks[f"greave{q}"] = lambda p: frost(p.X, p.Y, p.f)
        plated(s, "thighplate", "leg", q, .14, .78, 55, .115, .018, .45, layer=4, glow=False); s.looks[f"thighplate{q}"] = lambda p: frost(p.X, p.Y, p.f)
        pad(s, f"knee{q}", "leg", q, 1.0, 0, (.125, .150, .050), lambda u, v, w, h: frost(u * w, v * h, np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h)), dome=.7, round_=.55, px=(128, 128), out_=.010)
        C = s.c["arm"][q]; on = (s.wa[q] + s.ws([f"{q} Clavicle"]) > .4)
        def spot(t, a): k = on & (np.abs(C["t"] - t) < .08) & (np.abs((C["a"] - a + 180) % 360 - 180) < 26); k = k if k.sum() > 4 else np.argsort(np.linalg.norm(s.out - s.jt[f"{q} UpperArm"] - [sg * .08, .12, 0], axis=1))[:30]; return s.out[k].mean(0), L2(s.N[k].mean(0)[None])[0], s.W[k].mean(0)
        big = 1.25 if q == "R" else .85      # ice has grown over his right side more than over his left
        for i in range(13): t, a = r.uniform(-.15, .34), r.uniform(45, 150); c, n, W_s = spot(t, a); shard(s, f"ice{q}{i}", c + r.normal(0, .014, 3), n + [sg * .15, .55, 0] + r.normal(0, .28, 3), r.uniform(.08, .22) * big, r.uniform(.013, .026) * big, W_s)
        for i in range(8): t, a = r.uniform(1.15, 1.7), r.uniform(60, 140); c, n, W_s = spot(t, a); shard(s, f"fi{q}{i}", c + r.normal(0, .010, 3), n + L2((s.jt[f"{q} Forearm"] - s.jt[f"{q} Hand"])[None])[0] * .8 + r.normal(0, .2, 3), r.uniform(.05, .13) * big, r.uniform(.009, .017) * big, W_s)
    s.belt("belt", .08, .075, lambda u, v, w, h: tint(leather(u * w, v * h, "#0d1522", r=.4), silver, line((np.abs(v - .5) - .42) * h, .002) + (np.abs((u * 36 % 1 - .5) * w / 36) + np.abs((v - .5) * h) < .010)), ease=.014, thick=.009, size=(1024, 80))
    e_ = lambda u, v, w, h: np.minimum(np.minimum(u, 1 - u) * w, (1 - v) * h)
    s.skirt("loin", .04, .44, lambda u, v, w, h: tint(tint(wool(u * w, v * h, "#1a2a48"), "#a9d3ee", np.clip(v * 1.5 - .75 + .3 * nz(u * w, v * h, .03), 0, .85)), silver, line(e_(u, v, w, h) - .008, .0025)), arcs=((-20, 20), (155, 205)), flare=.06, ease=.026, folds=.007, waves=12, follow=.6, sway=1.0)
    s.skirt("tasset", .04, .68, lambda u, v, w, h: frost(u * w, v * h, e_(u, v, w, h)), arcs=((26, 78), (84, 136), (224, 276), (282, 334)), flare=.045, ease=.026, folds=0, waves=2, follow=.80, thick=.009, sway=.25)
    return s
def beast():
    s = Outfit("beast"); z = np.array([0, 0, 1.]); bone = lambda v, u, h, w: tint(rubber(u * w, v * h, "#d8cba9", r=.5), "#5f4a30", np.clip(.18 + .35 * nz(u * w, v * h, .02) + .4 * (v < .2), 0, .8))
    s.wear("shorts", lambda p: tint(suede(p.X, p.Y, "#3a2a20"), "#15100c", np.clip(.30 + .4 * nz(p.X, p.Y, .05), 0, .8)), s.region(torso=(-1, .04), legs=(0, .52)), ease=.008, stiff=50, trouser=[(0, .140), (.6, .140)], fold=.008)
    s.belt("belt", .07, .085, lambda u, v, w, h: seam(leather(u * w, v * h, "#2a1a12", r=.6, worn=.6), (np.abs(v - .5) - .34) * h, .003, .002), ease=.014, thick=.010, size=(1024, 80))
    s.skirt("hide", .02, .60, lambda u, v, w, h: tint(suede(u * w, v * h, "#4a3323"), "#150e0a", np.clip(v * 1.2 - .45 + .3 * nz(u * w, v * h, .04), 0, .8)), arcs=((-30, 22), (30, 74), (150, 206), (290, 326)), flare=.05, ease=.020, folds=.010, waves=9, follow=.7, sway=.9, thick=.007)
    for q, sg in (("L", 1), ("R", -1)):      # what is left of the shackles
        s.cuff(f"iron{q}", "arm", q, 1.74, .060, lambda u, v, w, h: tint(forged(u * w, v * h, np.minimum(v, 1 - v) * h, "#3b3a3a", .5), "#5a3420", np.clip(nz(u * w, v * h, .03) * .5, 0, .6)), ease=.016, bulge=.004, thick=.012)
        a, b_ = s.jt[f"{q} Forearm"], s.jt[f"{q} Hand"]; c0 = a + (b_ - a) * .74 + np.array([sg * .02, -.055, 0]); W = s.weights(c0[None], [f"{q} Forearm"])[0]
        for i in range(5 if q == "R" else 3):
            c = c0 - [0, .036 * i, 0]; an = np.linspace(0, 2 * np.pi, 13); ax_ = np.array([1., 0, 0]) if i % 2 else z; P = c + np.cos(an)[:, None] * ax_ * .017 + np.sin(an)[:, None] * np.array([0, .026, 0]); s.roll(f"link{q}{i}", P, .0060, lambda u, v, w, h: metal(u * w, v * h, "#4a4542", r=.45), np.broadcast_to(W, (13, len(s.jn))), (24, 64), M=6, sway=np.full(13, .25 * i))
        for d in range(5):      # claws
            tip = f"{q} Finger{d}2"; pr = f"{q} Finger{d}1"; dr = L2((s.jt[tip] - s.jt[pr])[None])[0]; pal = L2(np.cross(s.jt[f"{q} Finger4"] - s.jt[f"{q} Finger1"], s.jt[f"{q} Finger2"] - s.jt[f"{q} Hand"])[None])[0]; pal = pal * np.sign(pal @ np.array([-sg, -.35, 0])); c = s.jt[tip] + dr * .018 - pal * .004; t = np.linspace(0, 1, 8)[:, None]; P = c + dr * .058 * t + pal * .026 * t ** 2; s.roll(f"claw{q}{d}", P, .0088, lambda v, u, h, w: tint(rubber(u * w, v * h, "#1a1512", r=.22), "#8a7352", np.clip(v * 1.3 - .5, 0, .8)), s.weights(np.broadcast_to(s.jt[tip][None], (8, 3)), [tip]), (96, 32), M=8, taper=[(0, 1.0), (.4, .85), (.8, .38), (1, .03)])
        for d in range(4):
            foot = s.jt[f"{q} Toe0"]; c = foot + np.array([sg * (-.030 + .024 * d), -.006, .055 - .007 * d]); t = np.linspace(0, 1, 7)[:, None]; P = c + z * .055 * t + np.array([0, -1, 0]) * .022 * t ** 2; s.roll(f"toe{q}{d}", P, .0100, lambda v, u, h, w: tint(rubber(u * w, v * h, "#1a1512", r=.22), "#8a7352", np.clip(v * 1.3 - .5, 0, .8)), np.broadcast_to(s.weights(foot[None], [f"{q} Toe0"])[0], (7, len(s.jn))), (80, 32), M=8, taper=[(0, 1.0), (.5, .8), (1, .04)])
    P = s.over([(.16, 1.03, 0), (.10, .86, 1), (0, .78, 1), (-.10, .86, 1), (-.16, 1.03, 0)], off=.010, n=30); 
    for i, x in enumerate(np.linspace(.18, .82, 9)): j = int(x * 29); L_ = .050 + .030 * (1 - abs(x - .5) * 2); t = np.linspace(0, 1, 7)[:, None]; Q = P[j] + z * .010 + np.array([0, -1, 0]) * L_ * t + z * .022 * np.sin(t * 2.6); s.roll(f"fang{i}", Q, .0095, bone, np.broadcast_to(s.last_w[j], (7, len(s.jn))), (72, 32), M=8, taper=[(0, 1), (.4, .85), (1, .05)])
    s.band("cord", P, .012, lambda u, v, w, h: leather(u * w, v * h, "#2a1a12", r=.6), s.last_w, thick=.008, size=(256, 16))
    return s
if __name__ == "__main__":
    who, fit = os.environ["WHO"], os.environ.get("FIT", "")
    if fit: import closet; s = getattr(closet, who + fit)()
    else: s = dict(volt=volt, iron=iron, star=star, rime=rime, beast=beast)[who]()
    print(who + fit, s.build(f"/home/claude/work/{who}_wear{fit}"))
