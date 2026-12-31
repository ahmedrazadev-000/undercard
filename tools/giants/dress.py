"""What Drakor and Vorga wear: made with the wardrobe, then handed to the giants' own files."""
import sys, os; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../wardrobe"); sys.argv = sys.argv[:1]
from outfits import *; import numpy as np
RED = "#ff1008"
def forged(p_X, p_Y, f=None, col="#1b1a20", r=.40, line_=None):
    """Black plate, hammered, with bright scratches where it has been hit and a cut groove along the rim."""
    o = metal(p_X, p_Y, col, r=r, worn=.8); h = nz(p_X, p_Y, .016, 4); s = np.clip(nz(p_X * .25, p_Y, .0035, 7) - 1.7, 0, 1) * np.clip(nz(p_X, p_Y, .05, 8), 0, 1); o[0] = o[0] * (1 + .16 * h)[:, None]; o = tint(o, "#8f8c94", s * .8); o[2] = np.clip(o[2] - .02 * h, .2, .9); o[3] = o[3] + .0009 * h
    if f is not None: o = tint(o, "#6d6972", line(f - .003, .0022) * .75); o = seam(o, f - .012, .0018, .0016, .7)
    if line_ is not None: o = tint(seam(o, line_, .0045, .0022, .8), RED, line(line_, .0016))
    return o
def spike(s, name, c, n, length, rad, W, up=(0, 1, 0), bend=.25, size=(64, 96)):
    """A forged thorn: straight out of the plate, then curving up."""
    n = L2(np.asarray(n, float)[None])[0]; u = np.asarray(up, float); t = np.linspace(0, 1, 9)[:, None]; P = np.asarray(c) - n * .012 + n * length * t + u * length * bend * t ** 2; s.roll(name, P, rad, lambda a, b, w, h: forged(a * w, b * h, None, "#2a2830", .30), np.broadcast_to(W, (9, len(s.jn))), size, M=9, taper=[(0, 1.25), (.10, 1.0), (.5, .62), (.85, .22), (1, .02)])
def plated(s, name, limb, q, t0, t1, a0, w, ease, pointy=0, glow=True, **k):
    f = patch(s, limb, q, t0, t1, a0, w, pointy); plate(s, name + q, lambda p: forged(p.X, p.Y, p.f, line_=(p.f - .026) if glow else None), f, ease=ease, bevel=.008, thick=.009, **{"stiff": 34, **k})
def drakor():
    s = Outfit("drakor"); z = np.array([0, 0, 1.])
    trousers(s, lambda p: seam(leather(p.X, p.Y, "#17151a", r=.58, worn=.2), np.where(p.leg, ((p.t * 7) % 1 - .5) * .06, 9), .002, .0014, .5), [(0, .128), (.45, .124), (.85, .100), (1.1, .090), (1.5, .080)], hem=1.9, fold=.005)
    shoes(s, "boots", lambda p: seam(leather(p.X, p.Y, "#121015", r=.42), np.where(p.y > .1, ((p.y / .05) % 1 - .5) * .05, 9), .002, .0015, .6), top=1.42, sole_col="#0b0a0c", h=.034, ease=.012, stiff=26, outw=.014)
    for q, sg in (("L", 1), ("R", -1)):
        plated(s, "greave", "leg", q, 1.10, 1.84, 0, .088, .022, .25, layer=4); plated(s, "calfplate", "leg", q, 1.14, 1.66, 180, .070, .018, .4, layer=4, glow=False)
        plated(s, "thighplate", "leg", q, .16, .74, 60, .105, .020, .45, layer=4); pad(s, f"knee{q}", "leg", q, 1.0, 0, (.125, .135, .050), lambda u, v, w, h: forged(u * w, v * h, np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h)), dome=.8, round_=.7, px=(128, 128), out_=.012)
        c, n, W = s.at(s.jt[f"{q} Calf"] + [0, .0, .14]); spike(s, f"kneethorn{q}", s.jt[f"{q} Calf"] + [0, .01, c[2] - s.jt[f"{q} Calf"][2] + .050], z, .085, .019, s.weights(c[None], [f"{q} Calf"])[0], bend=.35)
        # forearms
        s.wear(f"brace{q}", lambda p: forged(p.X, p.Y, p.f, line_=np.where((np.abs(((p.a - 60 + 180) % 360) - 180) < 60) & (p.t > 1.16) & (p.t < 1.76), ((p.a - 60 + 180) % 360 - 180) * .00085 + .010 * np.sin(p.t * 26), 9)), s.region(arms=(1.10, 1.86), sides=q, soft=3), ease=.018, stiff=22, bevel=.008, thick=.010, fold=0, layer=4, plate=True); hands(s, f"glove{q}", lambda p: seam(leather(p.X, p.Y, "#131116", r=.5), ((p.t * 16) % 1 - .5) * .01, .0011, .0008, .5), sides=q, ease=.004, frm=1.80)
        for i, (t, a, L, r_) in enumerate(((1.24, 90, .105, .017), (1.42, 90, .125, .019), (1.60, 90, .100, .016), (1.33, 150, .080, .014), (1.52, 150, .080, .014))):
            C = s.c["arm"][q]; k = (s.wa[q] > .5) & (np.abs(C["t"] - t) < .05) & (np.abs((C["a"] - a + 180) % 360 - 180) < 22); c = s.out[k].mean(0); n = L2(s.N[k].mean(0)[None])[0]; spike(s, f"armthorn{q}{i}", c, n, L, r_, s.W[k].mean(0), up=L2((s.jt[f"{q} Forearm"] - s.jt[f"{q} Hand"])[None])[0], bend=.55)
        # shoulders: three plates that slide over each other, the top one with thorns
        for i, (t0, t1, e, a0, w) in enumerate(((.34, .80, .032, 85, .145), (.10, .56, .056, 85, .165), (-.34, .32, .084, 84, .185))): f = patch(s, "arm", q, t0, t1, a0, w, .12); s.wear(f"pauldron{q}{i}", lambda p: forged(p.X, p.Y, p.f, line_=p.f - .030), f, ease=e, stiff=46, bevel=.010, thick=.012, fold=0, layer=5 + i, plate=True)
        Wc = s.weights(s.jt[f"{q} UpperArm"][None], [f"{q} Clavicle", f"{q} UpperArm"])[0]
        for i, (t, a, L, r_, b) in enumerate(((-.05, 88, .165, .040, .55), (.10, 40, .110, .031, .45), (.10, 132, .120, .031, .5), (.26, 88, .115, .031, .35), (.44, 60, .065, .021, .3), (.44, 112, .065, .021, .3))):
            C = s.c["arm"][q]; k = (s.wa[q] + s.ws([f"{q} Clavicle"]) > .4) & (np.abs(C["t"] - t) < .07) & (np.abs((C["a"] - a + 180) % 360 - 180) < 24); k = k if k.sum() > 4 else np.argsort(np.linalg.norm(s.out - s.jt[f"{q} UpperArm"] - [sg * .1, .1, 0], axis=1))[:30]; c = s.out[k].mean(0); n = L2((s.N[k].mean(0) + [0, .25, 0])[None])[0]; spike(s, f"thorn{q}{i}", c, n, L, r_, s.W[k].mean(0), bend=b)
    s.belt("belt", .09, .105, lambda u, v, w, h: tint(seam(leather(u * w, v * h, "#1a1518", r=.42), (np.abs(v - .5) - .40) * h, .0016, .0012), "#7c7881", (np.hypot((u * 44 % 1 - .5) * w / 44, (np.abs(v - .5) - .27) * h) < .0062) * .9), ease=.016, thick=.010, bulge=.006, size=(1024, 96))
    s.box("buckle", s.front + z * .004, z, (0, 1, 0), (.150, .125, .030), lambda u, v, w, h: (lambda x, y: tint(forged(u * w, v * h, .062 - np.maximum(np.abs(x) * .85, np.abs(y))), RED, line(np.abs(x) * 1.1 + np.abs(y) - .030, .0024) + (np.abs(x) * 1.1 + np.abs(y) < .011)))((u - .5) * w, (v - .5) * h), s.weights(s.front[None], ("Pelvis", "Spine"))[0], (192, 160), .35, .25)
    edge = lambda u, v, w, h: np.minimum(np.minimum(u, 1 - u) * w, (1 - v) * h)
    s.skirt("tasset", .02, .60, lambda u, v, w, h: tint(seam(leather(u * w, v * h, "#141115", r=.72, worn=.05), edge(u, v, w, h) - .014, .0016, .0012), "#8a8790", line(edge(u, v, w, h) - .004, .0026) * .8), arcs=((22, 62), (68, 112), (118, 160), (200, 242), (248, 292), (298, 338)), flare=.030, ease=.020, folds=.003, waves=5, follow=.86, thick=.008, sway=.45)
    s.skirt("loin", .02, .42, lambda u, v, w, h: tint(seam(linen(u * w, v * h, "#4a0d10"), edge(u, v, w, h) - .010, .0016, .0008), "#1b0a0b", np.clip(v * 1.3 - .4 + .25 * nz(u * w, v * h, .03), 0, .85)), arcs=((-17, 17), (163, 197)), flare=.05, ease=.030, folds=.008, waves=14, follow=.6, sway=1.1)
    s.cape("cape", .62, lambda u, v, w, h: tint(tint(wool(u * w, v * h, "#3c0a0d"), "#120708", np.clip(v * 1.5 - .55 + .35 * nz(u * w, v * h, .06), 0, .95)), "#0b0809", line(np.minimum(u, 1 - u) * w - .010, .008) * .8), half=61, flare=.10, folds=.022, waves=6, rows=18, sway=1.25, off=.050, hang=.8)
    g = s.gear[-1]; r = np.random.default_rng(6); n = g["P"].shape[1]; tear = np.abs(np.interp(np.arange(n), np.arange(0, n + 2, 2), r.uniform(0, 1, len(np.arange(0, n + 2, 2))))) * .16; m = g["P"].shape[0]; v = np.clip((np.arange(m) - m * .62) / (m * .38), 0, 1)[:, None]; g["P"][..., 1] += v * tear
    return s
def vorga():
    s = Outfit("vorga"); z = np.array([0, 0, 1.]); hide_ = lambda X, Y, c="#4a3a30": suede(X, Y, c)
    s.wear("shorts", lambda p: tint(suede(p.X, p.Y, "#4b3b31"), "#241a15", np.clip(.30 + .4 * nz(p.X, p.Y, .05), 0, .8)), s.region(torso=(-1, .06), legs=(0, .62)), ease=.010, stiff=50, trouser=[(0, .150), (.4, .150), (.7, .150)], fold=.008)
    s.belt("girdle", .10, .125, lambda u, v, w, h: stitch(seam(leather(u * w, v * h, "#33231a", r=.62, worn=.6), (np.abs(v - .5) - .33) * h, .003, .002), (np.abs(v - .5) - .42) * h, u * w, "#cbbd9c", at=0, w=.0024, step=.022), ease=.016, thick=.012, bulge=.012, size=(1024, 112))
    bone = lambda u, v, w, h: tint(rubber(u * w, v * h, "#cfc3a6", r=.55), "#6e5a3e", np.clip(.22 + .35 * nz(u * w, v * h, .02) + .5 * (v > .8), 0, .8))
    s.box("plaque", s.front + z * .004, z, (0, 1, 0), (.190, .150, .045), lambda u, v, w, h: seam(bone(u, v, w, h), np.abs(np.abs(u - .5) * w - .040) + np.abs(np.abs(v - .55) * h - .02) * .4, .006, .006, .8), s.weights(s.front[None], ("Pelvis", "Spine"))[0], (160, 128), .6, .5)
    s.skirt("hide", .02, .52, lambda u, v, w, h: tint(fur(u * w, v * h, "#2f2621", "#6d5d50"), "#171210", np.clip(v - .55, 0, .5)), arcs=((-24, 24), (156, 204)), flare=.07, ease=.022, folds=.012, waves=10, follow=.7, sway=.9, thick=.010)
    for q, sg in (("L", 1), ("R", -1)):
        s.wear(f"wrap{q}", lambda p: tint(wrap("#5a4636", w=.040, slope=.3, dirt=.3)(p), "#1d1511", .25 + 0 * p.t), s.region(arms=(1.42, 1.90), sides=q, soft=3), ease=.010, stiff=8, fold=.002, thick=.006, layer=2); s.wear(f"legwrap{q}", wrap("#574434", w=.050, slope=.3, dirt=.3), s.region(legs=(1.30, 1.90), sides=q, soft=3), ease=.010, stiff=12, fold=.002, thick=.006, layer=2)
        for i, t in enumerate((1.50, 1.72)):      # bone teeth on the wraps
            C = s.c["arm"][q]
            for j, a in enumerate((70, 105, 140)): k = (s.wa[q] > .5) & (np.abs(C["t"] - t) < .05) & (np.abs((C["a"] - a + 180) % 360 - 180) < 20); c = s.out[k].mean(0); n = L2(s.N[k].mean(0)[None])[0]; P = c - n * .01 + n * .075 * np.linspace(0, 1, 7)[:, None] + L2((s.jt[f"{q} Forearm"] - s.jt[f"{q} Hand"])[None])[0] * .035 * np.linspace(0, 1, 7)[:, None] ** 2; s.roll(f"tooth{q}{i}{j}", P, .013, bone, np.broadcast_to(s.W[k].mean(0), (7, len(s.jn))), (32, 64), M=8, taper=[(0, 1.1), (.5, .7), (1, .04)])
    P = s.over([(.21, 1.02, 0), (.15, .80, 1), (.02, .50, 1), (-.14, .22, 1)], off=.008, n=26); s.band("baldric", P, .062, lambda u, v, w, h: stitch(leather(u * w, v * h, "#36261c", r=.6, worn=.5), (np.abs(v - .5) - .40) * h, u * w, "#cbbd9c", at=0, w=.002, step=.02), s.last_w, thick=.008, size=(512, 64))
    for i, x in enumerate(np.linspace(.12, .88, 7)): j = int(x * 25); s.box(f"trophy{i}", P[j] + z * .012, z + [0, .2, 0], (0, 1, 0), (.026, .058, .020), bone, s.last_w[j], (32, 64), .8, .6)
    return s
def build(who):
    fit = os.environ.get("FIT", "")
    if fit: import closet; s = getattr(closet, who + fit)()
    else: s = {"drakor": drakor, "vorga": vorga}[who]()
    print(who + fit, s.build(f"/home/claude/work/{who}_wear{fit}")); return s
if __name__ == "__main__": build(os.environ["WHO"])
