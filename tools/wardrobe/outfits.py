"""Every outfit of every fighter. usage: python outfits.py <out dir> <fighter-n ...>"""
import sys, os, types; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make import *; from cloth import *
# ---------- small helpers for painting ----------
def plain(fab, col, hem=.016, **k):
    def go(p): o = fab(p.X, p.Y, col, **k); return stitch(o, p.f - hem, p.X, col=C(col) * .6 + .3, at=0) if hem else o
    return go
def G2(fab, col, edge=.0, **k):
    """The same for a loose piece."""
    def go(u, v, w, h): o = fab(u * w, v * h, col, **k); d = np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h); return stitch(o, d - edge, u * w + v * h, col=C(col) * .6 + .3, at=0) if edge else o
    return go
def side(p, at=90): return (np.abs(p.a) - at) * np.pi / 180 * np.where(p.arm, .055, np.where(p.leg, .085, .15))
RUBBER = lambda c="#e8e4da": G2(rubber, c)
W = {}
def outfit(key, name):
    def deco(fn): W[key] = (name, fn); return fn
    return deco
def shoes(s, name, col_paint, top=1.90, sole_col="#e8e4da", h=.022, stiff=14, ease=.0045, fold=0, outw=.006, **k):
    """A shoe or boot reaching `top` along the leg."""
    s.wear(name, col_paint, s.region(legs=(top, 9)), ease=ease, stiff=stiff, fold=fold, **k)
    for q in "LR": s.sole(q, G2(rubber, sole_col), h=h, out=outw)
def trousers(s, paint, prof, top=.20, hem=1.93, ease=((-.3, .009), (.08, .009), (.20, .004)), fold=.0055, stiff=60, name="trousers", **k): return s.wear(name, paint, s.region(torso=(-1, top), legs=(0, hem)), ease=list(ease), stiff=stiff, trouser=prof, fold=fold, **k)
BARE_ARM = .06
def slim(a): return {k: slim(v) for k, v in a.items()} if isinstance(a, dict) else [(t, r * .72 + .018) for t, r in a] if a else a      # sleeves follow the arm in them
def upper(s, name, paint, v=(.0, 1.4), arms=None, neck=(.03, .008, .085, 2.2), armhole=BARE_ARM, ease=.006, stiff=40, hang=0, sleeve=None, fold=.0045, layer=2, front=None, cut=None, **k): return s.wear(name, paint, s.region(torso=v, arms=arms, neck=neck, armhole=armhole, front=front, cut=cut), ease=ease, stiff=stiff, hang=hang, sleeve=slim(sleeve), fold=fold, layer=layer, **k)
def mask(s):
    """Vikram's mask, worn with everything: two plates over the whole face, shut everywhere but at the eyes. It follows the head only, so a shout never moves it."""
    from scipy.interpolate import LinearNDInterpolator; from scipy.ndimage import gaussian_filter, map_coordinates
    U0, U1, V0, V1, nu, nv = .25, .75, .08, .60, 151, 157; k = (s.hUV[:, 0] > .2) & (s.hUV[:, 0] < .8) & (s.hUV[:, 1] > .04) & (s.hUV[:, 1] < .66); q, i = np.unique(np.round(s.hUV[k], 5), axis=0, return_index=True); f = LinearNDInterpolator(q, s.hP[k][i]); uu, vv = np.meshgrid(np.linspace(U0, U1, nu), np.linspace(V0, V1, nv)); G0 = f(np.c_[uu.ravel(), vv.ravel()]).reshape(nv, nu, 3); G0 = (G0 + G0[:, ::-1] * [-1, 1, 1]) / 2
    sg = lambda A, z: np.stack([gaussian_filter(A[..., c], z, mode="nearest") for c in range(A.shape[-1])], -1); S1 = sg(G0, 5); n = L2(np.cross(np.gradient(S1, axis=1), np.gradient(S1, axis=0))); n = n * np.sign((n * (S1 - s.jt["Head"] - [0, .06, -.01])).sum(-1).mean()); n = L2(sg(n, 4)); out = gaussian_filter(np.maximum(((G0 - S1) * n).sum(-1), 0), 3); P0 = sg(S1 + n * (.0085 + out * 1.25)[..., None], 1.5)
    r0, r1 = (int((x - V0) / (V1 - V0) * (nv - 1)) for x in (.262, .505))      # from the brow to the chin it is one clean muzzle, not a cast of the nose
    for c in range(nu):
        y, z = P0[r0:r1, c, 1], P0[r0:r1, c, 2]; o = np.argsort(y); h = []
        for i in o:
            while len(h) > 1 and (z[h[-1]] - z[h[-2]]) * (y[i] - y[h[-2]]) <= (z[i] - z[h[-2]]) * (y[h[-1]] - y[h[-2]]): h.pop()
            h.append(i)
        P0[r0:r1, c, 2] = np.maximum(z, np.interp(y, y[h], z[h]))
    P0 = P0 * .15 + sg(P0, 3.2) * .85; P0[..., 2] += .0015
    at = lambda u, v: np.stack([map_coordinates(P0[..., c], [(v - V0) / (V1 - V0) * (nv - 1), (u - U0) / (U1 - U0) * (nu - 1)], order=1, mode="nearest") for c in range(3)], -1)
    d = np.unique(np.r_[np.linspace(0, .205, 36), np.linspace(.024, .036, 7), np.linspace(.106, .120, 7)]); cu = .5 + np.r_[-d[::-1], d[1:]]; a = np.abs(cu - .5); inn = sm(a, .025, .034) * (1 - sm(a, .108, .119)); top = .122 + .10 * (a / .205) ** 2; low = .535 - .035 * (a / .205) ** 2; mid = .283; et = mid - inn * (.015 - .011 * (1 - sm(a, .03, .10))) ; eb = mid + inn * (.013 - .003 * sm(a, .07, .115)); W = s.weights(s.jt["Head"][None], ["Head"])[0]
    def look(upper_):
        def go(u, v, w, h):
            x = np.interp(u, np.linspace(0, 1, len(cu)), cu) - .5; t = np.interp(u, np.linspace(0, 1, len(cu)), top if upper_ else eb); b = np.interp(u, np.linspace(0, 1, len(cu)), et if upper_ else low); y = t + (b - t) * v; X, Y, ax = x * .42, y * .38, np.abs(x); o = metal(X, Y, "#3a3f47", r=.36); g = nz(X, Y, .02, 5) * .5 + .5; o[0] = o[0] * (.80 + .25 * g)[:, None]; hg = o[3].copy()
            dark = np.zeros_like(x); hot = np.zeros_like(x); groove = np.zeros_like(x); ln = lambda e, k_: np.exp(-(e / k_) ** 2)
            if upper_: groove += ln(ax - .012 - (.283 - y) * .16, .0022) + ln(y - (.190 + .22 * ax ** 1.3), .0022) * (ax > .03); hot += ln(ax - .012 - (.283 - y) * .16, .0009) * .9; edge = np.minimum((y - t) , (b - y))
            else:
                groove += ln(ax - (.030 + (y - .30) * .22), .0022) * (y < .40) + ln(y - (.405 - .30 * (ax - .05)), .0022) * (ax > .052) + ln(ax - .052, .0022) * (y > .385); dark += ((ax < .050) & (y > .388) & (y < .470)) * .55
                for i in range(5): dark += ln(ax - (.006 + .0095 * i), .0026) * (y > .400) * (y < .458); hot += ln(ax - (.006 + .0095 * i), .0012) * (y > .404) * (y < .454) * .75
                for i in range(3): e = (y - (.335 + .017 * i)) + (ax - .10) * .28; m_ = (ax > .074) * (ax < .150 - .012 * i); dark += ln(e, .0030) * m_; hot += ln(e, .0013) * m_ * .9
                edge = np.minimum(y - t, b - y)
            rim = np.exp(-(np.maximum(edge, 0) / .006) ** 2) + np.exp(-((.205 - ax) / .006) ** 2); bolt = sum(np.exp(-((np.hypot((ax - bx) * 1.1, y - by)) / .0042) ** 4) for bx, by in (((.165, .205), (.165, .262)) if upper_ else ((.185, .315), (.175, .455), (.075, .500)))); col = o[0]; col = col * (1 - .75 * np.clip(dark, 0, 1))[:, None] * (1 - .55 * np.clip(groove, 0, 1))[:, None]; col = col * (1 - .5 * np.clip(rim, 0, 1))[:, None] + np.array(hexc("#8d939c")) * (.5 * np.clip(rim, 0, 1) + .35 * np.clip(bolt, 0, 1))[:, None]; hh = np.clip(hot, 0, 1)[:, None]; col = col * (1 - hh) + np.array([1., .34, .06]) * hh
            return [col, np.clip(o[1] + .25 * dark - .12 * rim, .15, .9), o[2] * (1 - np.clip(hot, 0, 1)), hg * .5 - .0016 * np.clip(groove + dark, 0, 1) + .0014 * np.clip(rim, 0, 1) + .0018 * bolt]
        return go
    for nm, t, b, nr in (("maskT", top, et, 16), ("maskB", eb, low, 24)): r_ = np.linspace(0, 1, nr)[:, None]; v = t + (b - t) * r_; s.piece(nm, at(np.broadcast_to(cu, v.shape), v), W, look(nm == "maskT"), (768, 512), thick=.0045)
    wrapu = np.r_[np.linspace(.695, 1, 30), np.linspace(.0, .305, 30)[1:]]; tree = cKDTree(s.hUV[(s.hUV[:, 1] > .1) & (s.hUV[:, 1] < .4)]); HP = s.hP[(s.hUV[:, 1] > .1) & (s.hUV[:, 1] < .4)]; ctr = np.array([0, 1.70 * 0 + s.jt["LEye"][1], 0.])
    rows = []
    for v in (.205, .222, .240): q_ = HP[tree.query(np.c_[wrapu, np.full(len(wrapu), v)], k=6)[1]].mean(1); rows.append(q_)
    B = np.array(rows); B = np.stack([gaussian_filter(B[..., c], (0, 2), mode="nearest") for c in range(3)], -1); r_ = B - [0, 0, .0]; r_ = L2(r_ * [1, 0, 1] - [0, 0, s.jt["Head"][2]]); s.piece("maskS", B + r_ * .0165, W, lambda u, v, w, h: leather(u * w, v * h, "#1c1a19", r=.5), (512, 32), thick=.004)
def buckle(s, col="#c9a24a", size=(.062, .048, .010), v=None, r=.32, dark="#1c1a18", out_=0):
    c = s.front; n = np.array([0, 0, 1.]); W = s.weights(c[None], ("Pelvis", "Spine"))[0]
    def go(u, v, w, h): o = metal(u * w, v * h, col, r=r); d = np.maximum(np.abs(u - .5) * w, np.abs(v - .5) * h + (w - h) / 2); return tint(seam(o, d - w * .30, .0014, .0012), dark, (d < w * .22) * .85)
    s.box("buckle", c + n * (out_ + .001), n, (0, 1, 0), size, go, W, (96, 72), .3)
def button_row(s, x, v0, v1, n, paint, size=.013):
    for i, v in enumerate(np.linspace(v0, v1, n)): s.pin(f"button{x:.2f}{i}", (x, s.hip + v * s.T, .24), (size, size, .006), paint, px=(24, 24), round_=.95, dome=.35)
def hands(s, name, paint, frm=1.86, ease=.0025, sides="LR", **k): s.wear(name, paint, s.region(arms=(frm, 9), sides=sides, soft=3), ease=ease, stiff=k.pop("stiff", 3), fold=k.pop("fold", 0), **k)
def wrap(col="#cfc4ad", w=.022, slope=.35, dirt=.12):
    def go(p): k = (p.Y / w + p.X / w * slope); f = k % 1; o = linen(p.X, p.Y, col); o[0] = o[0] * (1 - .35 * np.exp(-(f / .07) ** 2) + .06 * f)[:, None] * (1 - dirt * np.clip(nz(p.X, p.Y, .05, 3), 0, 1))[:, None]; o[3] = o[3] + .0014 * np.minimum(f * 3, 1); return o
    return go
def pad(s, name, limb, q, t, a, size, paint, W=None, out_=.0, dome=.25, round_=.3, px=(96, 96)):
    """A hard block strapped on a limb at t, facing direction a."""
    C = {"arm": ("UpperArm", "Forearm", "Hand"), "leg": ("Thigh", "Calf", "Foot")}[limb]; A, B, D = (s.jt[f"{q} {b}"] for b in C); c, d = (A + (B - A) * t, B - A) if t < 1 else (B + (D - B) * (t - 1), D - B); d = L2(d[None])[0]; z = np.array([0, 0, 1.]); e0 = L2((z - (d @ z) * d)[None])[0]; e1 = np.cross(d, e0); sg = 1 if q == "L" else -1; e1 = e1 * np.sign(e1 @ np.array([sg, .4, 0])); r = np.radians(a); n = np.cos(r) * e0 + np.sin(r) * e1; V = s.out[(s.wa if limb == "arm" else s.wl)[q] > .5]; k = (np.abs((V - c) @ d) < size[1] * .4) & (np.abs((V - c) @ np.cross(d, n)) < size[0] * .4); R = np.percentile((V[k] - c) @ n, 80); W = (s.at(c + n * R)[2] if limb == "arm" and t < .15 else s.weights((c + n * R)[None], [f"{q} {b}" for b in C])[0]) if W is None else W; s.box(name, c + n * (R - size[2] * .25 + out_), n, -d if d[1] < 0 else d, size, paint, W, px, round_, dome); return c + n * R
def plate(s, name, paint, f, ease=.010, stiff=30, bevel=.006, thick=.006, layer=3, **k): return s.wear(name, paint, f, ease=ease, stiff=stiff, bevel=bevel, thick=thick, fold=0, layer=layer, plate=True, **k)
def patch(s, limb, q, t0, t1, a0, w, pointy=0):
    """A shield-shaped field on a limb: from t0 to t1, w metres to each side of direction a0."""
    C = s.c[limb][q]; d = ((C["a"] - a0 + 180) % 360 - 180) * np.pi / 180 * C["R"]; m, h = (t0 + t1) / 2, (t1 - t0) / 2; y = (C["t"] - m) * C["L"]; H = h * C["L"]; f = np.minimum(w * (1 - pointy * sm(y / H, .1, 1)) - np.abs(d), H - np.abs(y)); f = np.where((s.wa if limb == "arm" else s.wl)[q] > .3, f, -.06); return s.smooth(np.clip(f, -.06, .3), 4)
def coat_tail(s, paint, y1, gap=20, v0=.10, flare=.10, name="tail", back_split=True, folds=.012, waves=8, **k):
    arcs = ((gap, 178), (182, 360 - gap)) if back_split else ((gap, 360 - gap),); return s.skirt(name, v0, y1, paint, arcs=arcs, flare=flare, folds=folds, waves=waves, **k)
def tee(p, d): return seam(d[0], d[1])
def lace_up(o, p, col="#e9e2d2", x0=.022, top_=.115): return tint(o, col, (np.abs(p.ax - np.interp(p.y, [0, .1, .4], [.140, .118, .110])) < x0) * (~p.back | (p.y < .1)) * (p.z > p.cz * 0 + .005) * (np.sin(p.y * 330) > .35) * (p.y > .055) * (p.y < top_) * .92)
def gold_edge(paint, col="#d9b253", w=.007, r=.4, m=.9):
    def go(p): o = paint(p); k = line(p.f - w * .5, w * .5) ; g = metal(p.X, p.Y, col, r=r); g[2][:] = m; return mix(o, g, k)
    return go
def G_edge(paint, col="#d9b253", w=.008, sides=("u", "v"), only=None):
    def go(u, v, W_, H_):
        o = paint(u, v, W_, H_); d = np.full_like(u, 9.)
        if "u" in sides: d = np.minimum(d, np.minimum(u, 1 - u) * W_)
        if "v" in sides: d = np.minimum(d, (1 - v) * H_)
        g = metal(u * W_, v * H_, col, r=.42); g[2][:] = .85; return mix(o, g, above(w - d))
    return go
SOLE_DARK = "#17161a"
def boot_paint(col, r=.5, toe=None, laces="#1a1a1a", strap=None):
    def go(p):
        o = leather(p.X, p.Y, col, r=r); o = seam(o, p.y - .078); o = seam(o, np.where(p.y < .078, p.z - .055, 9)); o = lace_up(o, p, laces, top_=.40) if laces else o
        if toe: o = mix(o, leather(p.X, p.Y, toe, r=r), (p.z > .075) * (p.y < .07))
        if strap: o = mix(o, leather(p.X, p.Y, strap, r=.4), line(p.y - .125, .010) + line(p.y - .24, .010))
        return stitch(o, p.f - .012, p.X, C(col) * .5 + .3, at=0)
    return go

# ==================== Zaryab: a Lahore kickboxer who teaches on a roof ====================
def shorts_paint(main, trim, black="#15151a"):
    def go(p):
        o = satin(p.X, p.Y, main, r=.46); d = np.abs(np.abs(p.a) - 90) * np.pi / 180 * .1; o = tint(o, black, line(d, .022) * p.leg); sc = scroll(p.X, p.Y, .045) * line(p.f - .028, .014); g = satin(p.X, p.Y, trim, r=.35); o = mix(o, g, np.clip(line(p.f - .008, .007) + sc * .9 + line(d - .022, .0022) * p.leg, 0, 1) * (p.leg)); w = above(p.v - .115) * p.trunk; o = mix(o, knit(p.X, p.Y, black, .009), w); return tint(o, trim, line(p.v - .118, .005) * p.trunk)
    return go
@outfit("zaryab-1", "Rooftop")
def z1(s):
    trousers(s, shorts_paint("#8f1b16", "#d9a93f"), [(0, .104), (.4, .122), (.72, .138)], top=.20, hem=.72, fold=.0075, stiff=70)
    for q in "LR": s.wear(f"wrap{q}", wrap(), s.region(arms=(1.36, 2.18), sides=q), ease=.0025, stiff=6, fold=0); s.cuff(f"anklet{q}", "leg", q, 1.86, .014, G2(knit, "#c9a040", rib=.005))
    s.cuff("prajiad", "arm", "L", .42, .016, lambda u, v, w, h: knit(v * h * 0 + u * w, v * h, "#b9271c", .009), bulge=.004)
    s.belt("band", .165, .052, G2(knit, "#15151a", rib=.009), ease=.003)
@outfit("zaryab-2", "Walled City")
def z2(s):
    s.foot(); cream, night, thread = "#cfc2a4", "#26304a", "#c9983f"
    trousers(s, plain(linen, cream), [(0, .125), (.5, .150), (1.1, .140), (1.6, .105), (1.86, .066), (1.93, .058)], fold=.011, stiff=80)
    def khussa(p): o = leather(p.X, p.Y, "#7a4a22", r=.5); return tint(o, "#e0b04c", np.clip(scroll(p.X, p.Y, .03) * .8 + line(p.f - .006, .004), 0, 1))
    shoes(s, "shoes", khussa, top=1.97, sole_col="#3a2415", h=.012, outw=.003)
    def kameez(p): o = linen(p.X, p.Y, cream); pl = line(p.ax, .018) * p.trunk * ~p.back * (p.v > .45); o = seam(o, np.where(p.trunk & ~p.back & (p.v > .45), p.ax - .018, 9)); o = tint(o, "#b9a77c", scroll(p.X, p.Y, .028) * pl * .7); return stitch(o, p.f - .012, p.X, "#a08e66", at=0)
    upper(s, "kameez", kameez, v=(.0, 1.4), arms=(0, 1.32), neck=(.055, .006, .070, 1.2), ease=.010, stiff=70, hang=.8, sleeve=[(0, .098), (.8, .092), (1.3, .088)], fold=.008); s.skirt("hem", .10, .50, G2(linen, cream, .014), arcs=((-82, 82), (98, 262)), flare=.055, folds=.014, waves=11, follow=.88, round_=.10)
    for q in "LR": s.cuff(f"roll{q}", "arm", q, 1.27, .050, G2(linen, "#d8cbb0", .010), ease=.012, bulge=.006, thick=.008)
    def vest(p): o = suede(p.X, p.Y, night); e = scroll(p.X, p.Y, .040); o = tint(o, thread, np.clip(e * above(.050 - p.f) + line(p.f - .006, .003) + line(p.f - .052, .0016), 0, 1) * .9); return o
    upper(s, "waistcoat", vest, v=(.04, 1.4), neck=(.0, .004, .075, 2), armhole=.0, ease=.017, stiff=70, hang=.85, front=[(0, .055), (.6, .045), (.9, .055), (1.15, .075)], layer=3, fold=.004)
    s.neck_piece("collar", [(0, 0), (.004, .030)], G2(linen, cream, .006), gap=26, thick=.004)
@outfit("zaryab-3", "Foundry")
def z3(s):
    s.foot(); hide, canvas_ = "#6b4226", "#4a4438"
    def tr(p): o = canvas(p.X, p.Y, canvas_); o = seam(o, side(p)); kn = p.leg * (np.abs(p.t - .98) < .22) * (np.abs(p.a) < 62); o = tint(o, "#5d5546", kn * .8); e = np.minimum(.22 - np.abs(p.t - .98), (62 - np.abs(p.a)) / 200); o = stitch(o, np.where(p.leg, e * .4, 9), p.X + p.Y, "#a39a80", at=.004); return o[:0] or [o[0] * (1 - .35 * np.clip(nz(p.X, p.Y, .06, 4), 0, 1))[:, None], *o[1:]]
    trousers(s, tr, [(0, .106), (.5, .102), (1, .090), (1.5, .086), (1.8, .080)], hem=1.80, fold=.008)
    shoes(s, "boots", boot_paint("#3b2a1c", toe="#8c8578", laces="#1a1410"), top=1.58, sole_col=SOLE_DARK, h=.030, ease=.007)
    def ap(p): o = leather(p.X, p.Y, hide, r=.62, worn=.7); b = np.clip(nz(p.X, p.Y, .045, 6) - 1.0, 0, 1); o = tint(o, "#20140c", b * .8); return stitch(o, p.f - .010, p.X + p.Y, "#c79a5e", at=0)
    f = s.region(torso=(.02, .90), armhole=-.20); f = np.minimum(f, np.interp(s.c["v"], [0, .35, .6, .9], [.17, .165, .13, .085]) - np.abs(s.P[:, 0])); f = np.where(s.P[:, 2] > s.c["cz"] - .02, f, -.06); s.wear("bib", ap, s.smooth(f, 4), ease=.013, stiff=90, hang=.6, fold=.003, layer=2, thick=.005)
    s.skirt("apron", .14, .42, G2(leather, hide, .010, r=.62, worn=.7), arcs=((-68, 68),), flare=.060, ease=.018, folds=.006, waves=5, follow=.9, thick=.005)
    for x in (-1, 1): s.roll(f"strap{x}", s.over([(x * .075, .88, 1), (x * .085, 1.02, 1), (x * .085, 1.10, 0), (x * .07, 1.0, -1), (-x * .02, .62, -1), (-x * .11, .22, -1)]), .0085, G2(leather, "#3e2716"), s.last_w, size=(512, 24))
    s.belt("tie", .20, .030, G2(leather, "#3e2716"), ease=.012, thick=.005); buckle(s, "#8d877c", (.045, .038, .009))
    def gl(p): o = suede(p.X, p.Y, "#a8794a"); o = seam(o, np.where(p.t < 1.75, side(p), 9)); return tint(o, "#4b2e18", np.clip(nz(p.X, p.Y, .05, 5) - .7, 0, 1) * .7)
    hands(s, "gauntlets", gl, frm=1.28, ease=[(0, .004), (1, .004)][0][1], stiff=12, sleeve=[(1.2, .092), (1.6, .070), (1.85, .052), (1.95, .0)], fold=.004)
@outfit("zaryab-4", "Night Shift")
def z4(s):
    s.foot();
    def shoe(p):
        o = leather(p.X, p.Y, "#d9d4c8", r=.55); k = above(p.y - .075) * 1.; o = mix(o, suede(p.X, p.Y, char), k); o = tint(o, ember, line(p.y - .072, .004)); lace = (np.abs(p.ax - np.interp(p.y, [0, .1], [.135, .118])) < .022) * (p.z > .0) * (p.y > .05) * (p.y < .11); return tint(o, "#a8a294", lace * (np.sin(p.y * 420) > .2) * .9)
    shoes(s, "shoes", shoe, top=1.80, sole_col="#f0ece2", h=.028)
    char, ash, ember = "#2b2c30", "#8d8a84", "#d8531f"
    def jog(p):
        o = cotton(p.X, p.Y, char); d = side(p); o = tint(o, "#46474c", line(d, .010) * p.leg); o = seam(o, np.abs(d) - .010); k = above(p.t - 1.86) * p.leg; return mix(o, knit(p.X, p.Y, "#222327"), k)
    s.wear("trousers", jog, s.region(torso=(-1, .20), arms=None, legs=(0, 1.93)), ease=[(-.3, .010), (.10, .010), (.20, .004)], stiff=60, trouser=[(0, .098), (.5, .094), (1, .076), (1.6, .070), (1.84, .062), (1.90, .050)], fold=.0055)
    def hood_(p):
        o = cotton(p.X, p.Y, ash, r=.93); o = seam(o, p.f - .0) if False else o; k = above(.20 * 0 + .115 - p.v) * p.trunk; o = mix(o, knit(p.X, p.Y, "#7d7a74"), k); w = above(p.t - 1.78) * p.arm; o = mix(o, knit(p.X, p.Y, "#7d7a74"), w); pk = p.trunk * (~p.back) * (p.v > .13) * (p.v < .36); e = np.maximum(np.abs(p.ax) - .105 + np.maximum(0, p.v - .22) * .35, 0 * p.v); o = seam(o, np.where(pk, e, 9)) ; o = seam(o, np.where(p.trunk & ~p.back, p.v - .36, 9) * .5 + np.where(p.ax < .07, 0, 9)); flame = line(p.v - .66 - .05 * np.sin(p.x * 34) - .035 * np.sin(p.x * 71 + 1), .020 * (1 - np.clip(p.ax / .15, 0, 1)) + .002) * p.trunk * (~p.back) * (p.ax < .14); return tint(o, ember, flame)
    s.wear("hoodie", hood_, s.region(torso=(.0, 1.3), arms=(0, 1.90), neck=(.012, .004, .085, 2.2)), ease=.012, stiff=70, hang=.85, sleeve=[(-.2, .0), (.2, .078), (.9, .072), (1.4, .064), (1.74, .056), (1.84, .046)], fold=.0065, layer=2)
    s.hood(G2(cotton, "#8d8a84", .012, r=.93))
    for q in (-1, 1): s.strip(f"cord{q}", (q * .040, s.hip + 1.08 * s.T, .10), .15, .008, G2(cotton, "#e8e2d4"), size=(16, 128), W=s.weights(np.array([[0, s.hip + .85 * s.T, .1]]), ["Spine2"])[0], sway=.35, off=.008, wave=.002)

@outfit("zaryab-5", "Ember Guard")
def z5(s):
    s.foot(); iron, cord, coal = "#6d665c", "#8d2417", "#ff7a26"
    trousers(s, plain(suede, "#2a2220"), [(0, .110), (.5, .112), (1, .092), (1.5, .072), (1.9, .06)], hem=1.93, fold=.007)
    shoes(s, "boots", boot_paint("#2b211b", laces=None, strap="#6a4a2a"), top=1.70, sole_col=SOLE_DARK, h=.022)
    def scale(p): o = scales(p.X, p.Y, iron, .034, .030, r=.40); g = np.clip(nz(p.X, p.Y, .03, 7) - 1.15, 0, 1); return tint(o, coal, g * 0 + (np.abs((p.Y / .030) % 1 - .02) < .05) * .35)
    upper(s, "harness", gold_edge(scale, "#b98a3a", .008), v=(.10, 1.4), neck=(.10, .02, .085, 1.6), armhole=-.06, ease=.012, stiff=70, fold=0, layer=2, thick=.006)
    for q in "LR":
        plate(s, f"shoulder{q}", gold_edge(lambda p: metal(p.X, p.Y, iron, r=.42), "#b98a3a", .006), s.region(arms=(-.02, .50), sides=q) * 1.0, ease=.020, stiff=60)
        plate(s, f"greave{q}", gold_edge(lambda p: tint(metal(p.X, p.Y, iron, r=.42), coal, line(p.a * .0011, .0022) * (np.sin(p.t * 40) > -.3)), "#b98a3a", .006), patch(s, "leg", q, 1.10, 1.80, 0, .088), ease=.012); plate(s, f"knee{q}", gold_edge(lambda p: metal(p.X, p.Y, iron, r=.40), "#b98a3a", .005), patch(s, "leg", q, .84, 1.10, 0, .068), ease=.020, stiff=40); s.cuff(f"gs{q}", "leg", q, 1.62, .018, G2(leather, "#5a3a20"))
        plate(s, f"bracer{q}", gold_edge(lambda p: metal(p.X, p.Y, iron, r=.42), "#b98a3a", .005), patch(s, "arm", q, 1.22, 1.88, 80, .070), ease=.010); s.wear(f"wrap{q}", wrap("#6b2a1c"), s.region(arms=(1.14, 2.14), sides=q), ease=.0025, stiff=6, fold=0, layer=1)
    cl = G_edge(G2(wool, cord), "#c9983f", .008); s.skirt("panel", .14, .40, cl, arcs=((-24, 24), (156, 204)), flare=.03, folds=.006, waves=6, follow=.9); s.skirt("tassets", .14, .66, G_edge(lambda u, v, w, h: scales(u * w, v * h, iron, .034, .030, r=.40), "#b98a3a", .007), arcs=((32, 84), (92, 140), (220, 268), (276, 328)), flare=.045, folds=0, waves=1, follow=.9, thick=.006)
    s.belt("sash", .20, .085, lambda u, v, w, h: tint(wool(u * w, v * h, cord), "#5a150e", (np.sin(v * 40 + 2 * np.sin(u * 60)) > .5) * .5), ease=.010, thick=.008, bulge=.008); s.strip("tail", (.09, s.hip + .20 * s.T, .2), .34, .060, cl, sway=1.1)
# ==================== Dorian: a boxer out of New York ====================
@outfit("dorian-1", "Title Night")
def d1(s):
    s.foot(); trousers(s, lambda p: (lambda o, d: mix(mix(o, satin(p.X, p.Y, "#d8a63c", r=.34), np.clip(line(d, .020) * p.leg + line(p.f - .014, .013) * p.leg, 0, 1)), satin(p.X, p.Y, "#0d0d11", r=.36), line(d, .005) * p.leg))(satin(p.X, p.Y, "#0d0d11", r=.36), side(p)), [(0, .112), (.4, .132), (.80, .150)], top=.22, hem=.80, fold=.009, stiff=80)
    s.belt("waistband", .20, .085, lambda u, v, w, h: tint(satin(u * w, v * h, "#d8a63c", r=.36), "#0d0d11", line(v - .5, .17) * (np.abs(((u + .5) % 1) - .5) < .085) + line(v - .08, .03) + line(v - .92, .03)), ease=.006, thick=.006)
    def b(p): o = leather(p.X, p.Y, "#101014", r=.34); o = lace_up(o, p, top_=.40); return tint(o, "#d8a63c", line(p.f - .008, .007) + line(p.y - .055, .004))
    shoes(s, "boots", b, top=1.48, sole_col="#cfc7b4", h=.014, outw=.004)
    for q in "LR": s.wear(f"wrap{q}", wrap("#d9cfba"), s.region(arms=(1.42, 2.22), sides=q), ease=.003, stiff=6, fold=0); s.wear(f"sock{q}", lambda p: knit(p.X, p.Y, "#e7e1d4", .007), s.region(legs=(1.40, 1.60), sides=q), ease=.0025, stiff=8, fold=0, layer=0)
@outfit("dorian-2", "Ring Walk")
def d2(s):
    s.foot(); wine, gold = "#5c0f1c", "#d8a63c"; d1_short = lambda p: satin(p.X, p.Y, "#1b1416", r=.4)
    trousers(s, d1_short, [(0, .112), (.4, .126), (.78, .138)], top=.2, hem=.78, fold=.008, stiff=70); shoes(s, "boots", lambda p: tint(lace_up(leather(p.X, p.Y, "#ece4d4", r=.36), p, wine, top_=.40), gold, line(p.f - .008, .007)), top=1.48, sole_col=wine, h=.014, outw=.004)
    def robe(p): o = satin(p.X, p.Y, wine, r=.30); o = tint(o, "#ffffff", 0 * p.f); o = mix(o, satin(p.X, p.Y, gold, r=.32), line(p.f - .012, .012) * (p.arm | p.trunk)); crest = p.back & p.trunk & (np.hypot(p.x, (p.v - .78) * s.T) < .105); r = np.hypot(p.x, (p.v - .78) * s.T); o = mix(o, satin(p.X, p.Y, gold, r=.32), crest * np.clip(line(r - .098, .006) + line(r - .080, .0018) + (np.cos(np.arctan2(p.v - .78, p.x) * 5 + 1.57) > (r / .036 - 1.05)) * (r < .070), 0, 1)); return o
    upper(s, "robe", robe, v=(.05, 1.4), arms=(0, 1.62), neck=(.0, .0, .09, 2), ease=.014, stiff=90, hang=.9, front=[(0, .015), (.3, .020), (.6, .050), (.9, .070), (1.15, .080)], sleeve=[(0, .104), (.6, .106), (1.1, .114), (1.62, .124)], droop=.030, fold=.010, layer=3)
    coat_tail(s, G_edge(G2(satin, wine, r=.30), gold, .022, ("u",)), .40, gap=8, v0=.16, ease=.024, flare=.12, back_split=False, waves=13, folds=.020, size=(1024, 384)); s.hood(G2(satin, wine, r=.32), big=1.15)
    s.belt("sash", .21, .060, lambda u, v, w, h: satin(u * w, v * h, gold, r=.32), ease=.012, bulge=.006); s.strip("sashA", (.05, s.hip + .2 * s.T, .22), .42, .050, G2(satin, gold, .006, r=.32)); s.strip("sashB", (.085, s.hip + .2 * s.T, .22), .34, .050, G2(satin, gold, .006, r=.32))
    for q in "LR": s.wear(f"wrap{q}", wrap("#d9cfba"), s.region(arms=(1.5, 2.22), sides=q), ease=.003, stiff=6, fold=0, layer=1)
@outfit("dorian-3", "Sunday Best")
def d3(s):
    s.foot(); shoes(s, "shoes", lambda p: seam(lace_up(leather(p.X, p.Y, "#2a1710", r=.24, worn=.05), p, "#160c08", .014), p.z - .070), top=1.90, sole_col="#120c0a", h=.020, outw=.004); wool_, shirt, tie = "#33363f", "#e9e6de", "#7d1f2a"; pin = lambda X, k=.016: line(((X / k) % 1 - .5) * k, .0006)
    upper(s, "shirt", lambda p: seam(cotton(p.X, p.Y, shirt), np.where(p.trunk & ~p.back, p.ax - .014, 9)), v=(.05, 1.4), arms=(0, 1.22), neck=(.0, .0, .08, 2), ease=.007, stiff=60, sleeve=[(0, .100), (.8, .096), (1.2, .092)], fold=.007, layer=1)
    for q in "LR": s.cuff(f"roll{q}", "arm", q, 1.17, .055, G2(cotton, shirt, .008), ease=.010, bulge=.006, thick=.007)
    trousers(s, lambda p: tint(seam(wool(p.X, p.Y, wool_), np.where(p.leg, np.abs(p.a) * .0016, 9), .0012, .0010, .25), "#8a8f9c", pin(p.X) * .35), [(0, .112), (.5, .108), (1, .096), (1.5, .090), (1.93, .086)], hem=1.93, fold=.006)
   
    def vest(p): o = tint(wool(p.X, p.Y, wool_), "#8a8f9c", pin(p.X) * .35); o = mix(o, satin(p.X, p.Y, "#1d1f27", r=.4), p.back * p.trunk); o = seam(o, np.where(p.trunk & ~p.back, p.x, 9)); po = p.trunk & ~p.back & (p.ax > .075) & (p.ax < .155); o = seam(o, np.where(po, (p.v - .30) * s.T, 9), .002); return stitch(o, p.f - .006, p.X, "#585d6a", at=0)
    upper(s, "waistcoat", vest, v=(.05, 1.4), neck=(.30, .03, .10, 1.05), armhole=-.02, ease=.013, stiff=60, hang=.35, fold=.002, layer=2, thick=.004); button_row(s, .0, .16, .66, 5, G2(rubber, "#15161b"), .014)
    s.neck_piece("collar", [(.0, .0), (.002, .034), (.010, .038), (.022, .002)], G2(cotton, shirt, .005), gap=14, tips=.020, open_=.010); s.strip("tie", (0, s.hip + 1.09 * s.T, .16), .24, .040, G2(satin, tie, r=.42), W=s.weights(np.array([[0, s.hip + .8 * s.T, .12]]), ["Spine2"])[0], taper=1.7, sway=.05, off=.004, wave=0); s.pin("knot", (0, s.hip + 1.10 * s.T, .16), (.036, .030, .022), G2(satin, tie, r=.42), dome=.3, out=.004)
    s.wear("watch", lambda p: leather(p.X, p.Y, "#2a1710"), s.region(arms=(1.86, 1.95), sides="L"), ease=.003, stiff=5, fold=0, thick=.003); pad(s, "dial", "arm", "L", 1.905, 85, (.030, .030, .010), lambda u, v, w, h: tint(metal(u * w, v * h, "#d8c48a", r=.25), "#f2efe6", np.hypot(u - .5, v - .5) < .36), round_=.95, px=(48, 48))
@outfit("dorian-4", "Roadwork")
def d4(s):
    s.foot(); shoes(s, "shoes", lambda p: tint(tint(lace_up(cotton(p.X, p.Y, "#2f3f66"), p), "#f08a2a", line(p.y - .020 - (p.z + .06) * .22, .007) * (p.y < .08)), "#e9e6de", line(p.y - .012, .006)), top=1.88, sole_col="#efece4", h=.030, outw=.008); grey = "#8b8d90"
    def j(p): o = cotton(p.X, p.Y, "#767a7e", r=.93); o = mix(o, knit(p.X, p.Y, "#6a6d71"), above(p.t - 1.86) * p.leg + above(p.v - .13) * p.trunk); return tint(seam(o, side(p)), "#565a5e", np.clip(nz(p.X, p.Y, .10, 2) - .8, 0, 1) * .3)
    trousers(s, j, [(0, .122), (.5, .122), (1.1, .108), (1.6, .094), (1.84, .080), (1.93, .058)], fold=.010, stiff=90)
   
    def sw(p): o = cotton(p.X, p.Y, grey, r=.94); sweat = np.clip(1.1 - np.hypot(p.x / .10, (p.v - .85) / .30) + .15 * nz(p.X, p.Y, .03, 4), 0, 1) * p.trunk; o = tint(o, "#5b5d60", sweat * .75); t = (~p.back) * p.trunk * (np.abs(p.v - .72) < .055) * (p.ax < .13); bl = (np.sin(p.x * 150) > -.45) * (np.abs(p.v - .72) < .045); o = tint(o, "#22252b", t * bl * .85); o = mix(o, knit(p.X, p.Y, "#7e8083"), above(.10 - p.v) * p.trunk); return tint(o, "#c9cacc", line(p.f, .004) * p.arm * .8)
    upper(s, "sweatshirt", sw, v=(-.02, 1.4), neck=(.050, .012, .100, 1.8), armhole=.20, arms=(0, .20), ease=.013, stiff=90, hang=.9, sleeve=[(-.2, .0), (.0, .100), (.22, .104)], fold=.008)
    s.scarf(lambda u, v, w, h: tint(fur(u * w, v * h, "#ddd8cc", "#ffffff"), "#28406e", line(v * 0 + ((u * w) % 9 - .06), .010) + line(((1 - u) * w) - .06, .010)), rad=.024, tails=.34)
    for q in "LR": s.wear(f"wrap{q}", wrap("#b9322c"), s.region(arms=(1.55, 2.22), sides=q), ease=.003, stiff=6, fold=0)
@outfit("dorian-5", "Heavyweight")
def d5(s):
    s.foot(); shoes(s, "boots", boot_paint("#a5692f", laces="#3a2415"), top=1.66, sole_col="#d9cfb8", h=.034, ease=.007, layer=1); trousers(s, lambda p: stitch(seam(denim(p.X, p.Y, "#2a3852", .35), side(p)), side(p), p.Y, "#c98f3a", at=.005), [(0, .112), (.5, .108), (1, .094), (1.5, .088), (1.86, .084)], hem=1.88, fold=.007, layer=2);
    upper(s, "tee", lambda p: cotton(p.X, p.Y, "#e8e5dd"), v=(.05, 1.4), arms=(0, .5), neck=(.030, .010, .085, 2.2), ease=.005, stiff=45, fold=.004, layer=1)
    def bom(p): o = leather(p.X, p.Y, "#4a2417", r=.36, worn=.5); rib = np.clip(above(p.t - 1.72) * p.arm + above(.20 - p.v) * p.trunk, 0, 1); o = mix(o, knit(p.X, p.Y, "#1b1a1e", .008), rib); o = seam(o, np.where(p.trunk, (p.v - .80) * s.T, 9) + np.where(p.back, 0, 9)); po = p.trunk & ~p.back & (p.ax > .09); o = seam(o, np.where(po, (p.v - .42) * s.T + (p.ax - .13) * .7, 9), .0025); return tint(o, "#c9a24a", line(p.f - .004, .0025) * p.trunk * ~p.back * (p.v > .2))
    upper(s, "bomber", bom, v=(.08, 1.4), arms=(0, 1.90), neck=(.0, .0, .09, 2), ease=.018, stiff=90, hang=.8, front=[(0, .065), (.5, .055), (.9, .065), (1.15, .075)], sleeve=[(0, .104), (.7, .102), (1.3, .096), (1.66, .088), (1.74, .066), (1.9, .056)], fold=.009, layer=3, thick=.006); s.neck_piece("collar", [(.004, .0), (.014, .040)], G2(knit, "#1b1a1e", rib=.008), gap=60, thick=.007, ease=.010)
    def belt_(u, v, w, h): a = ((u + .5) % 1 - .5) * w; o = leather(u * w, v * h, "#141014", r=.4); y = (v - .5) * h; g = metal(a, y, "#e0b24a", r=.22); r = np.hypot(a, y * 1.15); eng = scroll(a, y, .022); g[0] = g[0] * (1 - .55 * eng)[:, None]; g[3] = g[3] - .0012 * eng; k = (r < .066) | (np.hypot(np.abs(a) - .118, y * 1.1) < .040) | (np.hypot(np.abs(a) - .19, y * 1.1) < .030); return mix(o, g, k.astype(float))
    P = s.belt("title", .20, .125, belt_, ease=.016, thick=.008, bulge=.004, size=(1024, 128)); s.box("gold", s.front + np.array([0, 0, .001]), (0, 0, 1), (0, 1, 0), (.135, .118, .014), lambda u, v, w, h: (lambda g, e: [g[0] * (1 - .55 * e)[:, None], g[1], g[2], g[3] - .0015 * e])(metal(u * w, v * h, "#e6ba52", r=.20), np.clip(scroll((u - .5) * w, (v - .5) * h, .026) * (np.hypot(u - .5, v - .5) > .20) + (np.cos(np.arctan2(v - .5, u - .5) * 5 + 1.57) > (np.hypot(u - .5, v - .5) / .075 - 1.05)) * (np.hypot(u - .5, v - .5) < .16), 0, 1)), s.weights(s.front[None], ("Pelvis", "Spine"))[0], (192, 168), .5, .25)
# ==================== Matteo: a ninja of a school without a name. Hood, mask and gloves with everything; the katana is added by the game ====================
def fill_(a): k = np.isfinite(a); return np.interp(np.arange(len(a)), np.where(k)[0], a[k])
def shroud(s, cloth, veil, ease=.013, peak=.016, brow=.030, open_=68, base=-.055, size=(768, 512), hood=True, top=-.024, low=-.100, over=.0045):
    """A hood that frames the eyes and a cloth mask from the bridge of the nose to the throat. Both are laid over his own head."""
    from scipy.ndimage import gaussian_filter, maximum_filter; ey = s.jt["LEye"][1]; C = np.array([0, ey, .018]); nk = s.jt["Neck"][1]; HV = np.concatenate([s.hP, s.neckP]); HV = HV[HV[:, 1] > nk - .05]; near = HV[np.linalg.norm((HV - C) * [1, .4, 1], axis=1) < .17]; na = 73; ph = np.linspace(-np.pi, np.pi, na)
    def rad(D, V, cone): d = V - C; l = np.linalg.norm(d, axis=1); u = d / l[:, None]; o = np.zeros(D.shape[:-1]); [o.__setitem__(ix, max(l[(u @ D[ix]) > cone] @ np.ones(1) if False else (l[(u @ D[ix]) > cone]).max(initial=.10), .06)) for ix in np.ndindex(o.shape)]; return o
    yb = nk + base; ys = np.linspace(ey, yb, 14); cyl = []
    for y in ys:
        q = near[np.abs(near[:, 1] - y) < .012]; a = np.arctan2(q[:, 0], q[:, 2] - C[2]); r = np.hypot(q[:, 0], q[:, 2] - C[2]); cyl.append([r[np.abs(np.angle(np.exp(1j * (a - p)))) < .13].max(initial=0) for p in ph])
    cyl = np.array(cyl); cyl = np.where(cyl > .03, cyl, np.nan); med = fill_(np.array([np.nanmedian(r_) if np.isfinite(r_).any() else np.nan for r_ in cyl])); cyl = np.where(np.isnan(cyl), med[:, None], cyl); hw = lambda P: np.stack([sm(P[..., 1], nk + .015, nk + .085)], 0)[0]
    def weigh(P): k = hw(P); lo = s.weights(P, ["Neck", "Spine2", "L Clavicle", "R Clavicle"], k=20); return lo * (1 - k)[..., None] + s.bone(P, {"Head": np.ones(P.shape[:-1])}) * k[..., None]
    if hood:
        th = np.radians(np.linspace(0, 90, 15)); D = np.stack([np.sin(th)[:, None] * np.sin(ph), np.cos(th)[:, None] * np.ones(na), np.sin(th)[:, None] * np.cos(ph)], -1); r = rad(D, near, .985); r = gaussian_filter(r, (1.2, 1.6), mode=("nearest", "wrap")); r[0] = r[0].mean(); cap = C + D * (r + ease)[..., None]; rr = gaussian_filter(np.maximum.accumulate(cyl * .35 + cyl.max(0) * .65, 0), (1.5, 2.2), mode=("nearest", "wrap")); fl = sm(np.linspace(0, 1, len(ys)), .55, 1)[:, None]; wall = np.stack([np.sin(ph) * (rr + ease + fl * .012), np.repeat(ys[:, None], na, 1), C[2] + np.cos(ph) * (rr + ease + fl * .012)], -1); full = np.concatenate([cap, wall[1:]])
        full = np.stack([gaussian_filter(full[..., c], (1.4, 0), mode="nearest") for c in range(3)], -1); n0 = len(full) - 1; front = np.abs(np.degrees(ph)); yf = ey + brow; col = np.argmin(np.abs(np.where(np.arange(len(full))[:, None] > 4, full[..., 1], 9) - yf), 0); end = col + (n0 - col) * sm(front, open_ - 14, open_ + 30); R = 30; G = np.zeros((R, na, 3))
        for j_ in range(na): t = np.linspace(0, end[j_], R); a = np.floor(t).astype(int).clip(0, n0 - 1); f = (t - a)[:, None]; G[:, j_] = full[a, j_] * (1 - f) + full[a + 1, j_] * f
        lip = np.exp(-(front / 46) ** 2)[None] * (np.linspace(0, 1, R)[:, None] ** 2.5); G[..., 2] += lip * peak; G[..., 1] += np.exp(-(front / 30) ** 2)[None] * np.exp(-((np.linspace(0, 1, R)[:, None] - .62) / .22) ** 2) * .006; cr = .0022 * np.sin(np.linspace(0, 26, R)[:, None] + 4 * np.sin(ph * 2)) * sm(front, 80, 130)[None]; G += L2(G - C) * cr[..., None]; lo_ = sm(np.linspace(0, 1, R), .55, 1)[:, None] * sm(front, 70, 120)[None]
        s.piece("hood", G, weigh(G), cloth, size, sway=lo_ * .16, thick=.0055, closed=True)
    am = np.radians(np.linspace(-122, 122, 61)); yt = ey + top + .010 * sm(np.abs(am), .10, .34) * (1 - sm(np.abs(am), .5, .9)) * -1 + .034 * sm(np.abs(am), .9, 1.7); nv = 22; M = np.zeros((nv, 61, 3)); fine = np.linspace(ey + .03, yb - .02, 60); tab = []
    for y in fine: q = near[np.abs(near[:, 1] - y) < .006]; a = np.arctan2(q[:, 0], q[:, 2] - C[2]); r = np.hypot(q[:, 0], q[:, 2] - C[2]); tab.append([r[np.abs(np.angle(np.exp(1j * (a - p)))) < .09].max(initial=0) for p in am])
    tab = np.array(tab); tab = np.where(tab > .03, tab, np.nan); tab = np.where(np.isnan(tab), fill_(np.array([np.nanmedian(r_) if np.isfinite(r_).any() else np.nan for r_ in tab]))[:, None], tab)
    for j_ in range(61):      # stretched cloth goes straight from the nose to the chin and does not dip between them
        k = fine > ey + low; y, z = fine[k][::-1], tab[k, j_][::-1]; h = []
        for i in range(len(y)):
            while len(h) > 1 and (z[h[-1]] - z[h[-2]]) * (y[i] - y[h[-2]]) <= (z[i] - z[h[-2]]) * (y[h[-1]] - y[h[-2]]): h.pop()
            h.append(i)
        tab[k, j_] = np.interp(y, y[h], z[h])[::-1]
    tab = gaussian_filter(tab, (1.3, 1.6), mode="nearest") + over
    for i in range(nv): u = i / (nv - 1); y = yt + (yb + .006 - yt) * u; rm = np.array([np.interp(-y[c], -fine, tab[:, c]) for c in range(61)]); rm = rm + .0012 * np.sin(u * 40 + 3 * np.abs(am)) * sm(u, .45, .7); M[i] = np.c_[np.sin(am) * rm, y, C[2] + np.cos(am) * rm]
    # over the chin the cloth belongs to the head alone, or the chin comes through it when he looks down
    kv = sm(M[..., 1], nk - .022, nk + .026); lo = s.weights(M, ["Neck", "Spine2", "L Clavicle", "R Clavicle"], k=20); WM = lo * (1 - kv)[..., None] + s.bone(M, {"Head": np.ones(M.shape[:-1])}) * kv[..., None]; M += np.stack([np.sin(am), 0 * am, np.cos(am)], -1)[None] * (.0032 * sm(np.linspace(0, 1, nv), .40, .62) * (1 - sm(np.linspace(0, 1, nv), .82, 1)))[:, None, None]
    s.piece("veil", M, WM, veil, (512, 320), thick=.0030); return ey
def sling(s, paint, rad=.013):
    """The cord or strap that carries the sheath: over the right shoulder, across the chest, round under the left arm."""
    P = s.over([(.14, .34, 1), (.05, .66, 1), (-.075, 1.02, 1), (-.10, 1.09, 0), (-.05, .92, -1), (.06, .62, -1), (.14, .34, -1)], off=.006, n=54); s.roll("sling", P, rad, paint, s.last_w, size=(768, 40)); return P
def shins(s, col, cord, frm=1.05, to=1.86, plates=None, w=.030):
    for q in "LR":
        s.wear(f"kya{q}", wrap(col, w, dirt=.2), s.region(legs=(frm, to), sides=q), ease=.0055, stiff=12, fold=0, layer=2)
        for i, t in enumerate(np.linspace(frm + .10, to - .10, 3)): s.cuff(f"kc{q}{i}", "leg", q, t, .010, G2(cotton, cord), ease=.006, bulge=.004, thick=.004)
        if plates: plate(s, f"sg{q}", plates, patch(s, "leg", q, frm + .04, to - .10, 0, .050, .20), ease=.013, stiff=30)
def kote(s, cloth, plates, cord, glove, frm=1.02):
    """Forearm guards: cloth sleeve, narrow plates sewn on, laced; and gloves."""
    for q in "LR":
        s.wear(f"kote{q}", lambda p: cloth(p.X, p.Y), s.region(arms=(frm, 1.94), sides=q), ease=.005, stiff=10, fold=.001, layer=2)
        if plates: plate(s, f"kp{q}", plates, patch(s, "arm", q, frm + .12, 1.80, 170, .034, .15), ease=.012, stiff=20)
        for i, t in enumerate((frm + .08, 1.45, 1.84)): s.cuff(f"ac{q}{i}", "arm", q, t, .012, G2(cotton, cord), ease=.006, bulge=.003, thick=.004)
        hands(s, f"gl{q}", glove, frm=1.86, sides=q)
def tabi(s, col, sole="#17181b", top=1.84): shoes(s, "tabi", lambda p: seam(cotton(p.X, p.Y, col, r=.8), np.where((p.y < .10) & (p.z > .10), np.abs(p.ax - .112), 9), .0022, .0016, .7), top=top, sole_col=sole, h=.012, outw=.003)
def gi(s, paint, band, v=(.10, 1.4), sleeve=((0, .098), (.8, .096), (1.10, .090)), end=1.10, ease=.011, w=.036, **k):
    upper(s, "gi", paint, v=v, arms=(0, end), neck=(.085, .0, .072, 1.0), ease=ease, stiff=60, hang=.35, sleeve=list(sleeve), fold=.008, layer=2, thick=.004, **k)
    for sg, off in ((1, .009), (-1, .004)): P = s.over([(-sg * .055, .34, 1), (sg * .012, .74, 1), (sg * .060, 1.06, 1), (sg * .064, 1.13, 0)], off=off, n=26); s.band(f"lapel{sg}", P, w, band, s.last_w)
@outfit("matteo-1", "Shadow Assassin")
def m1(s):
    blk, coal, steel_ = "#101116", "#1d2027", "#6d7580"; s.foot(); tabi(s, blk); cl = lambda p, c=coal: stitch(linen(p.X, p.Y, c, r=.86), p.f - .012, p.X, "#3a414d", at=0)
    trousers(s, lambda p: seam(linen(p.X, p.Y, blk), side(p)), [(0, .106), (.5, .112), (.95, .098), (1.12, .072)], hem=1.14, top=.26, fold=.010, stiff=70)
    shins(s, "#20232b", "#4b535f", plates=lambda p: metal(p.X, p.Y, "#4a505a", r=.42, worn=.9))
    gi(s, cl, G2(cotton, "#2b303a", .005)); kote(s, lambda X, Y: canvas(X, Y, blk), lambda p: seam(metal(p.X, p.Y, "#59616c", r=.38, worn=.9), ((p.t * 7) % 1 - .5) * .03, .002, .0016, .6), "#4b535f", lambda p: seam(leather(p.X, p.Y, "#141519", r=.55), np.where(p.t < 1.95, (p.t - 1.88) * .2, 9)))
    s.skirt("coat", .24, .50, G_edge(G2(linen, coal), "#454d59", .006), arcs=((10, 78), (102, 176), (184, 258), (282, 350)), flare=.050, folds=.010, waves=10, follow=.84, sway=1.0)
    s.belt("obi", .29, .085, lambda u, v, w, h: tint(linen(u * w, v * h, "#0c0d10"), "#59616c", line(np.abs(v - .5) - .40, .025)), ease=.012, thick=.007, only=("Pelvis", "Spine", "Spine1")); s.pin("knot", (.10, s.hip + .27 * s.T, .22), (.055, .046, .028), G2(linen, "#0c0d10"), dome=.4, round_=.6, only=("Spine",))
    for x, l in ((.085, .40), (.12, .31)): s.strip(f"end{x}", (x, s.hip + .25 * s.T, .22), l, .042, G_edge(G2(linen, "#15161b"), steel_, .004), sway=1.25)
    s.cape("mantle", 1.25, G_edge(G2(cotton, "#15171c", .012), "#2f3540", .008), half=118, flare=.004, folds=.010, waves=10, rows=10, sway=.40, off=.011, round_=.12, size=(768, 220)); sling(s, G2(leather, "#22252b", .004))
    for i, x in enumerate((-.155, -.172, -.187)): s.pin(f"kunai{i}", (x, s.hip - .02 * s.T, .10 - .05 * i), (.020, .105, .012), lambda u, v, w, h: tint(metal(u * w, v * h, "#59616c", r=.35), "#101116", (v < .42) * 1.), px=(24, 96), round_=.4, only=("R Thigh",))
    shroud(s, G2(cotton, "#121318", .010, r=.9), lambda u, v, w, h: tint(knit(u * w, v * h, "#0c0d11", .005, r=.88), "#2b303a", line(v * h - .006, .003)))
@outfit("matteo-2", "Samurai Ronin")
def m2(s):
    red, blk, lace, gold = "#4a1210", "#17120f", "#a8803a", "#b98a3e"; s.foot(); shoes(s, "waraji", lambda p: mix(cotton(p.X, p.Y, "#cfc3a6"), canvas(p.X, p.Y, "#8d7040"), ((np.sin(p.z * 150 + p.ax * 60) > .35) & (p.y < .085)) * 1.), top=1.88, sole_col="#8d7040", h=.018, outw=.006)
    trousers(s, plain(linen, "#2b2622"), [(0, .116), (.5, .124), (1.0, .112), (1.18, .078)], hem=1.20, top=.28, fold=.011, stiff=80); shins(s, "#4b4238", lace, frm=1.10, plates=lambda p: seam(metal(p.X, p.Y, red, r=.30, worn=.4), ((p.X / .022) % 1 - .5) * .022, .0016, .0014, .5))
    gi(s, lambda p: stitch(tint(linen(p.X, p.Y, "#574a3e"), "#2e2721", np.clip(nz(p.X, p.Y, .12, 4) - .4, 0, 1) * .6), p.f - .014, p.X, "#8f7f68", at=0), G2(linen, "#2b2622", .005), sleeve=((0, .100), (.8, .112), (1.25, .128)), end=1.25)
    lam = lambda X, Y, c=red: (lambda k, j_: tint([metal(X, Y, c, r=.28, worn=.35)[0] * (.62 + .5 * k)[:, None], .26 + .25 * (1 - k), np.full_like(X, .55), .0035 * k], lace, (np.abs(j_ - .5) < .16) * (k > .62) * (k < .92) * .95))((Y / .034) % 1, (X / .026) % 1)
    plate(s, "do", gold_edge(lambda p: lam(p.X, p.Y), gold, .006), s.region(torso=(.30, 1.02), neck=(.16, .10, .115, 2.4), armhole=-.18), ease=.020, stiff=70, thick=.007)
    kus = lambda u, v, w, h: tint(lam(u * w, v * h), gold, line(np.minimum(np.minimum(u, 1 - u) * w, (1 - v) * h) - .004, .004)); a_ = np.linspace(-180, 180, 8); s.skirt("kusazuri", .22, .62, kus, arcs=tuple((a_[i] + 2, a_[i + 1] - 2) for i in range(7)), flare=.070, folds=0, waves=1, follow=.86, thick=.007, sway=.30, size=(1024, 220), ease=.020)
    for q, sg in (("L", 1), ("R", -1)): plate(s, f"sode{q}", gold_edge(lambda p: lam(p.X, p.Y), gold, .007), patch(s, "arm", q, .02, .74, 95, .078), ease=.026, stiff=40, thick=.007)
    kote(s, lambda X, Y: linen(X, Y, "#2b2622"), lambda p: lam(p.X, p.Y, "#2a1a14"), lace, lambda p: leather(p.X, p.Y, "#2a1d15", r=.55), frm=1.12); s.belt("obi", .25, .060, lambda u, v, w, h: tint(satin(u * w, v * h, "#171310"), lace, line(np.abs(v - .5) - .38, .05)), ease=.018, thick=.008, only=("Pelvis", "Spine", "Spine1"))
    for x, l in ((-.02, .30), (.02, .26)): s.strip(f"cord{x}", (x, s.hip + .24 * s.T, .25), l, .018, G2(cotton, gold), sway=1.3, size=(24, 200), thick=.010)
    sling(s, G2(cotton, "#7b5a26", .0)); ey = shroud(s, G2(linen, "#231d19", .010), lambda u, v, w, h: tint(metal(u * w, v * h, "#33100e", r=.34, worn=.6), gold, line(np.abs(u - .5) * w - (.018 + .05 * v), .0016) * (v < .55) + line(v * h - .005, .0025)), peak=.004, brow=.034, over=.007)
    n = 49; a = np.linspace(-np.pi, np.pi, n); rr = np.array([.004, .03, .07, .12, .17, .212, .216]); hh = np.array([.190, .182, .160, .128, .098, .074, .068]); P = np.array([np.c_[np.sin(a) * r, np.full(n, ey - .008 + h), .010 + np.cos(a) * r] for r, h in zip(rr, hh)]); s.piece("jingasa", P, s.bone(P, {"Head": np.ones(P.shape[:-1])}), lambda u, v, w, h: tint(tint(tint(satin(u * w, v * h, "#1a0f0c", r=.20), gold, line(v - .955, .018)), "#0c0806", line(((u * 16) % 1 - .5) * .1, .004) * .8), gold, (np.hypot((np.abs(u - .5) * w - .0) , (v - .55) * h) < .030) * .95), (1024, 256), thick=.005, closed=True)
    for sg in (-1, 1): s.roll(f"chin{sg}", np.array([[sg * .098, ey + .055, .02], [sg * .092, ey - .01, .035], [sg * .072, ey - .075, .055], [sg * .030, ey - .118, .085], [0, ey - .124, .092]]), .0045, G2(cotton, "#8a1f1a"), s.bone(np.zeros((5, 3)), {"Head": np.ones(5)}), size=(128, 16))
@outfit("matteo-3", "Tactical Ninja")
def m3(s):
    g0, g1, g2_ = "#181a1d", "#2a2d31", "#3c4038"; s.foot(); shoes(s, "boots", boot_paint("#1b1c1f", laces="#0d0e10", toe="#101113"), top=1.52, sole_col="#0d0e10", h=.030, ease=.007)
    def cargo(p): o = canvas(p.X, p.Y, g1); o = seam(o, side(p)); gr = np.maximum(line(((p.X / .008) % 1 - .5) * .008, .0004), line(((p.Y / .008) % 1 - .5) * .008, .0004)); return tint(o, "#4a4e54", gr * .35)
    trousers(s, cargo, [(0, .108), (.5, .106), (1, .098), (1.4, .088), (1.56, .076)], hem=1.58, top=.26, fold=.009, stiff=60)
    for q in "LR": pad(s, f"knee{q}", "leg", q, 1.0, 0, (.115, .150, .028), lambda u, v, w, h: seam(seam(rubber(u * w, v * h, "#101113", r=.5), (v - .33) * h), (v - .66) * h), px=(96, 128), dome=.45); s.cuff(f"kb{q}", "leg", q, .90, .020, G2(rubber, "#101113")); s.cuff(f"kc{q}", "leg", q, 1.12, .020, G2(rubber, "#101113"))
    pad(s, "holster", "leg", "R", .52, 92, (.085, .175, .040), lambda u, v, w, h: seam(canvas(u * w, v * h, g2_), (v - .30) * h), px=(80, 144), dome=.12); s.cuff("hs", "leg", "R", .50, .030, G2(canvas, "#101113")); pad(s, "pouchL", "leg", "L", .50, 92, (.10, .13, .035), lambda u, v, w, h: seam(canvas(u * w, v * h, g2_), (v - .28) * h), px=(96, 112), dome=.12)
    upper(s, "shirt", lambda p: tint(knit(p.X, p.Y, g0, .004, r=.80), "#33373d", line(np.where(p.arm, side(p), 9), .012)), v=(.05, 1.4), arms=(0, 1.92), neck=(.0, .0, .075, 2.4), ease=.006, stiff=26, sleeve=[(0, .080), (.9, .068), (1.5, .058), (1.92, .046)], fold=.004, layer=1)
    def rig(p): o = canvas(p.X, p.Y, g2_); mol = line(((p.Y / .038) % 1 - .5) * .038, .012) * p.trunk * (p.v > .38) * (p.v < .78); o = tint(o, "#2c2f29", mol * .9); o[3] = o[3] + .0014 * mol; return stitch(seam(o, ((p.X / .036) % 1 - .5) * .036 + 9 * (mol < .5)), p.f - .010, p.X, "#5b6153", at=0)
    plate(s, "carrier", rig, s.region(torso=(.26, 1.10), neck=(.11, .06, .100, 2.4), armhole=-.16), ease=.024, stiff=80, thick=.010)
    for i, x in enumerate((-.085, 0, .085)): s.pin(f"mag{i}", (x, s.hip + .47 * s.T, .25), (.066, .105, .030), lambda u, v, w, h: seam(canvas(u * w, v * h, "#33372f"), (v - .30) * h), px=(64, 96), dome=.18, round_=.2, only=("Spine1", "Spine2"))
    s.pin("radio", (.105, s.hip + .86 * s.T, .25), (.038, .080, .026), lambda u, v, w, h: tint(rubber(u * w, v * h, "#111214"), "#c23a2a", (np.hypot(u - .3, v - .2) < .08) * 1.), px=(40, 80), round_=.2, only=("Spine2",)); s.belt("belt", .20, .048, G2(canvas, "#141517", .006), ease=.010, thick=.006); buckle(s, "#4a4e54", (.060, .046, .012))
    for q in "LR": s.wear(f"arm{q}", lambda p: seam(rubber(p.X, p.Y, "#17181b", r=.45), ((p.t * 6) % 1 - .5) * .04, .002, .0018, .5), patch(s, "arm", q, 1.14, 1.80, 170, .040, .1), ease=.014, stiff=20, bevel=.004, thick=.005, layer=3, plate=True); pad(s, f"elbow{q}", "arm", q, 1.0, 180, (.075, .095, .022), lambda u, v, w, h: seam(rubber(u * w, v * h, "#101113", r=.5), (v - .5) * h), px=(64, 80), dome=.5); hands(s, f"gl{q}", lambda p: tint(leather(p.X, p.Y, "#17181b", r=.6), "#2f3330", (p.back * 1.) * .5), frm=1.84, sides=q)
    sling(s, G2(canvas, "#101113", .003), .015); s.strip("shemagh", (.05, s.hip + 1.02 * s.T, .2), .20, .110, lambda u, v, w, h: tint(cotton(u * w, v * h, "#3f443a"), "#1b1d19", (((u * w / .018) % 1 > .5) ^ ((v * h / .018) % 1 > .5)) * .55), W=s.weights(np.array([[0, s.hip + .85 * s.T, .12]]), ["Spine2"])[0], sway=.7, taper=.5, off=.030)
    ck = lambda u, v, w, h: tint(cotton(u * w, v * h, "#3f443a"), "#1b1d19", (((u * w / .018) % 1 > .5) ^ ((v * h / .018) % 1 > .5)) * .55); s.scarf(ck, rad=.021, tails=.04, big=.008)
    shroud(s, lambda u, v, w, h: stitch(tint(canvas(u * w, v * h, g1), "#4a4e54", np.maximum(line(((u * w / .010) % 1 - .5) * .010, .0004), line(((v * h / .010) % 1 - .5) * .010, .0004)) * .4), (1 - v) * h - .012, u * w, "#5b6153", at=0), lambda u, v, w, h: tint(tint(rubber(u * w, v * h, "#141518", r=.55), "#33373d", line(np.abs(u - .5) * w - .040, .003) * (v < .6)), "#08090a", sum(line(v * h - .035 - .008 * i, .0018) for i in range(4)) * (np.abs(np.abs(u - .5) * w - .062) < .014) * 1.), peak=.010)
@outfit("matteo-4", "Crimson Phantom")
def m4(s):
    red, deep, blk = "#560b10", "#2e0609", "#0d0b0e"; s.foot(); tabi(s, blk, "#1a0a0c"); sk = lambda p: tint(knit(p.X, p.Y, blk, .004, r=.62), red, line(side(p), .0040) * (p.leg | p.arm) + line(p.f - .004, .003))
    trousers(s, sk, [(0, 0), (2, 0)], top=.30, ease=((-.3, .003), (.30, .003)), fold=.0012, stiff=10, hem=1.86); upper(s, "suit", sk, v=(.25, 1.4), arms=(0, 1.92), neck=(.0, .0, .075, 2.4), ease=.004, stiff=14, fold=.0015, layer=1)
    for q in "LR": s.wear(f"rib{q}", wrap("#5a1013", .034, .8, .3), s.region(legs=(.55, 1.05), sides=q), ease=.0045, stiff=8, fold=0); plate(s, f"claw{q}", gold_edge(lambda p: seam(metal(p.X, p.Y, "#2a1c20", r=.30, worn=.8), ((p.t * 9) % 1 - .5) * .03, .002, .0018, .6), red, .004), s.region(arms=(1.06, 1.92), sides=q), ease=.009, stiff=20); plate(s, f"grv{q}", gold_edge(lambda p: metal(p.X, p.Y, "#2a1c20", r=.30, worn=.8), red, .004), patch(s, "leg", q, 1.06, 1.80, 0, .060, .5), ease=.012, stiff=24); hands(s, f"gl{q}", lambda p: leather(p.X, p.Y, "#170f11", r=.45), frm=1.88, sides=q)
    plate(s, "breast", gold_edge(lambda p: seam(leather(p.X, p.Y, "#1b1013", r=.38, worn=.3), np.where(p.back, 9, np.abs(p.ax - .055 - .10 * np.abs(p.v - .8)))), red, .005), s.region(torso=(.34, .98), neck=(.14, .05, .120, 1.2), armhole=-.20), ease=.012, stiff=50, thick=.006)
    tear = lambda u, v, w, h, c=red: tint(tint(wool(u * w, v * h, c, r=.86), "#2a0507", np.clip((v - .55) * 1.6, 0, 1) * .8), "#8a2222", line((1 - v) * h - .010, .003) * .4)
    k = 9; a = np.linspace(28, 332, k + 1); r_ = np.random.default_rng(4)
    for i in range(k): s.skirt(f"rag{i}_", .20, .28 + .16 * r_.random(), tear, arcs=((a[i] + 1, a[i + 1] - 1),), flare=.055, folds=.006, waves=6, follow=.72, sway=1.25, size=(1024, 400), round_=-.05)
    s.belt("sash", .24, .075, lambda u, v, w, h: tint(satin(u * w, v * h, deep), "#1b0305", (np.sin(v * 34 + 2 * np.sin(u * 50)) > .5) * .5), ease=.010, bulge=.008, thick=.007); s.strip("fall", (-.09, s.hip + .20 * s.T, .2), .52, .080, tear, sway=1.35, round_=0) if False else s.strip("fall", (-.09, s.hip + .20 * s.T, .2), .52, .080, tear, sway=1.35)
    s.cape("phantom", .34, lambda u, v, w, h: tint(tear(u, v, w, h), "#120304", (np.sin(u * 40) * .5 + .5) * np.clip(v * 1.2 - .2, 0, 1) * .35), half=92, flare=.085, folds=.020, waves=11, rows=20, round_=.10, sway=1.15, off=.014, size=(1024, 640)); s.scarf(lambda u, v, w, h: tint(wool(u * w, v * h, red), "#4a090d", (np.sin(u * 70) > .4) * .5), rad=.024, tails=.02, big=.010); sling(s, G2(leather, "#1a0d0f", .003))
    shroud(s, lambda u, v, w, h: tint(wool(u * w, v * h, "#3a080c", r=.85), "#0c0405", np.clip(1 - v * 1.6, 0, 1) * .75), lambda u, v, w, h: (lambda x, y: tint(tint(metal(u * w, v * h, "#241317", r=.32, worn=.7), "#07050a", np.clip(line(y - .052 - .010 * np.cos(x * 60), .0030) * (np.abs(x) < .048), 0, 1)), "#d9cdb8", ((np.abs((np.abs(x) - .020)) < .0038 * np.clip(1 - np.abs(y - .046) / .012, 0, 1)) + (np.abs((np.abs(x) - .034)) < .0030 * np.clip(1 - np.abs(y - .060) / .010, 0, 1)) > 0) * 1.))((u - .5) * w, v * h), peak=.024, brow=.026, open_=74, over=.007)
@outfit("matteo-5", "Ancient Shinobi")
def m5(s):
    ind, pale, straw = "#161f30", "#b3a88c", "#8c7244"; s.foot(); shoes(s, "waraji", lambda p: mix(linen(p.X, p.Y, ind), canvas(p.X, p.Y, "#96783f"), ((np.sin(p.z * 150 + p.ax * 60) > .3) & (p.y < .085)) * 1.), top=1.88, sole_col="#96783f", h=.018, outw=.007); rope = lambda u, v, w, h: tint(canvas(u * w, v * h, straw), "#6d5528", (np.sin((u * w / .014 + v) * 6.283) > .3) * .6)
    dye = lambda p, c=ind: tint(stitch(linen(p.X, p.Y, c), p.f - .012, p.X, "#7d8fae", at=0), "#3a4965", np.clip(nz(p.X, p.Y, .10, 6) - .5, 0, 1) * .5)
    trousers(s, dye, [(0, .116), (.5, .126), (.95, .110), (1.10, .080)], hem=1.12, top=.28, fold=.013, stiff=90); shins(s, "#b9ab8b", "#5d4a28", frm=1.04, w=.036)
    gi(s, dye, lambda u, v, w, h: tint(linen(u * w, v * h, pale), ind, (np.abs(((u * w / .020) % 1) - .5) < .14) * (np.abs(((v * h / .010) % 1) - .5) < .25) * .8), sleeve=((0, .102), (.8, .110), (1.40, .108)), end=1.42, w=.040); s.skirt("giskirt", .22, .60, G2(linen, ind, .010), arcs=((-10, 82), (98, 176), (184, 262), (278, 350)), flare=.045, folds=.010, waves=11, follow=.84)
    kote(s, lambda X, Y: linen(X, Y, "#b9ab8b"), None, "#5d4a28", lambda p: linen(p.X, p.Y, "#2e2a24"), frm=1.36)
    thatch = lambda u, v, w, h: (lambda k, l: [C(straw)[None] * (.45 + .55 * k + .25 * l)[:, None], np.full_like(u, .95), np.zeros_like(u), .004 * k])(np.abs(np.sin(u * w * 520 + 3 * np.sin(v * 9 + u * 30))), np.clip(nz(u * w, v * h * .2, .010, 3) * .5 + .5, 0, 1))
    for i, (y, h_) in enumerate(((.92, 112), (1.10, 124))): s.cape(f"mino{i}", y, thatch, half=h_, flare=.050 + .01 * i, folds=.006, waves=22, rows=12, sway=.65, off=.012 + .010 * i, round_=.02, size=(1024, 300), v0=.985)
    s.belt("rope", .27, .022, rope, ease=.012, bulge=.012, thick=.006); s.belt("rope2", .21, .022, rope, ease=.012, bulge=.012, thick=.006)
    for x, l in ((-.045, .28), (-.075, .22)): s.strip(f"re{x}", (x, s.hip + .24 * s.T, .25), l, .018, lambda u, v, w, h: rope(v, u, h, w), sway=1.25, size=(24, 160), thick=.012)
    s.pin("gourd", (.155, s.hip + .10 * s.T, .05), (.070, .115, .068), lambda u, v, w, h: tint(rubber(u * w, v * h, "#9a6a2c", r=.35), "#5d2a1a", line(v - .36, .05) * 1.), px=(80, 128), round_=.95, dome=.6, only=("Pelvis", "L Thigh")); sling(s, rope, .011)
    s.scarf(lambda u, v, w, h: tint(linen(u * w, v * h, "#7a8197"), ind, (np.sin(u * 80) > .5) * .5), rad=.018, tails=.12, big=.006, sway=.8); ey = shroud(s, lambda u, v, w, h: (lambda f: (lambda o: [o[0] * (1 - .32 * np.exp(-((f % 1) / .08) ** 2))[:, None], o[1], o[2], o[3] + .0018 * np.minimum((f % 1) * 3, 1)])(linen(u * w, v * h, ind)))(v * h / .040 + .35 * np.sin(u * 6.283)), lambda u, v, w, h: (lambda f: (lambda o: [o[0] * (1 - .30 * np.exp(-((f % 1) / .08) ** 2))[:, None], o[1], o[2], o[3] + .0014 * np.minimum((f % 1) * 3, 1)])(linen(u * w, v * h, "#121929")))(v * h / .030 + .8 * (u - .5)), peak=.002, brow=.026, ease=.010)
    a = np.radians(np.linspace(-66, 66, 25)); V = s.hP; rows = []
    for dy in np.linspace(.060, .030, 5): q = V[np.abs(V[:, 1] - (ey + dy)) < .010]; A_ = np.arctan2(q[:, 0], q[:, 2] - .018); R_ = np.hypot(q[:, 0], q[:, 2] - .018); rows.append(np.c_[np.sin(a) * (r := np.array([R_[np.abs(A_ - p) < .16].max(initial=.09) for p in a]) + .017), np.full(25, ey + dy), .018 + np.cos(a) * r])
    B = np.array(rows); B[..., 0] = gaussian_filter1d(B[..., 0], 2, axis=1, mode="nearest"); B[..., 2] = gaussian_filter1d(B[..., 2], 2, axis=1, mode="nearest"); s.piece("brow", B, s.bone(B, {"Head": np.ones(B.shape[:-1])}), lambda u, v, w, h: tint(metal(u * w, v * h, "#6a6f78", r=.40, worn=1.), "#2e2a24", (np.hypot((np.abs(u - .5) - .44) * w, (v - .5) * h) < .005) + line(np.minimum(v, 1 - v) * h - .002, .0012) > .3), (256, 48), thick=.004)
# ==================== Vikram: an army engineer with an alloy arm. His right sleeve is always open ====================
AR = {"L": 1.9, "R": -.02}
@outfit("vikram-1", "Fieldwork")
def v1(s):
    mask(s)
    s.foot(); shoes(s, "boots", boot_paint("#141518", laces="#34363c"), top=1.42, sole_col=SOLE_DARK, h=.026); 
    trousers(s, lambda p: stitch(seam(canvas(p.X, p.Y, "#24262b"), side(p)), side(p), p.Y, "#4a4e57", at=.004), [(0, .112), (.5, .110), (1, .096), (1.35, .088), (1.46, .076)], hem=1.46, fold=.008)
    def top_(p): o = knit(p.X, p.Y, "#1a1c20", .0045, r=.82); o = seam(o, np.where(p.trunk, np.abs(p.ax - np.interp(p.v, [0, .5, 1], [.09, .115, .06])), 9)); return tint(o, "#5b7ea6", line(p.f - .003, .0022) * p.trunk * .8)
    upper(s, "top", top_, v=(.05, 1.4), neck=(.012, .004, .085, 2.4), armhole=-.02, ease=.004, stiff=26, fold=.002, layer=1)
    s.belt("belt", .19, .046, G2(canvas, "#3b3f36", .006), ease=.008, thick=.005); buckle(s, "#7f858e", (.060, .044, .010))
    hands(s, "glove", lambda p: mix(suede(p.X, p.Y, "#23252a"), rubber(p.X, p.Y, "#0f1012"), (np.abs(p.t - 2.35) < .06).astype(float)), frm=1.80, sides="L"); s.wear("strapR", lambda p: leather(p.X, p.Y, "#2a2018"), s.region(torso=(.60, 1.5), neck=(.10, .02, .06, 2), armhole=.0, cut=lambda b, P: .030 - np.abs((P[:, 1] - b.hip - .84 * b.T) - P[:, 0] * .15) + 0), ease=.008, stiff=30, fold=0, thick=.005)
@outfit("vikram-2", "Ordnance")
def v2(s):
    mask(s)
    s.foot(); cm = ["#5d5f43", "#3b3f2c", "#7c7455", "#4b4d37"]; tan = "#6f6a50"
    ca = lambda p: (lambda o: [camo(p.X, p.Y, cm) * (o[0].mean(1) / o[0].mean())[:, None], *o[1:]])(canvas(p.X, p.Y, "#808080"))
    shoes(s, "boots", boot_paint("#8a7350", laces="#5a4a32"), top=1.44, sole_col="#3a3226", h=.030); trousers(s, lambda p: seam(ca(p), side(p)), [(0, .118), (.5, .116), (1, .102), (1.35, .094), (1.48, .076)], hem=1.48, fold=.009)
    upper(s, "shirt", lambda p: seam(ca(p), np.where(p.trunk & ~p.back, p.ax - .012, 9)), v=(.05, 1.4), arms=(0, {"L": 1.20, "R": -.02}), neck=(.02, .004, .08, 2), ease=.006, stiff=50, sleeve={"L": [(0, .096), (1.2, .094)], "R": None}, fold=.006, layer=1); s.cuff("rollL", "arm", "L", 1.14, .050, G2(canvas, "#6b6a4c", .008), ease=.010, bulge=.006, thick=.008)
    mol = lambda p: (lambda o, k: stitch([o[0] * (1 - .28 * k)[:, None], o[1], o[2], o[3] + .0016 * (1 - k)], np.abs(((p.Y / .042) % 1) - .5) * .042 - .012, p.X, "#a39d7c", at=0))(canvas(p.X, p.Y, tan), line(np.abs(((p.Y / .042) % 1) - .5) * .042 - .013, .0018))
    f = s.region(torso=(.26, 1.03), armhole=-.18, neck=(.10, .05, .085, 1.6)); f = np.minimum(f, .155 - np.abs(s.P[:, 0]) + .0); s.wear("carrier", mol, s.smooth(f, 4), ease=.030, stiff=110, fold=0, layer=3, thick=.022, hang=.4, bevel=.010); s.belt("cummer", .46, .14, lambda u, v, w, h: mol(types.SimpleNamespace(X=u * w, Y=v * h)), part="trunk", ease=.012, thick=.010, only=("Spine", "Spine1", "Spine2"))
    po = lambda u, v, w, h: seam(canvas(u * w, v * h, "#5f5b43"), (v - .30) * h, .002)
    for i, x in enumerate((-.085, 0, .085)): s.pin(f"mag{i}", (x, s.hip + .44 * s.T, .3), (.072, .125, .034), po, px=(72, 128), dome=.10, out=.002, only=("Spine1", "Spine"))
    s.pin("radio", (.10, s.hip + .84 * s.T, .3), (.050, .095, .034), G2(rubber, "#1c1d1c"), px=(48, 96)); s.pin("admin", (-.055, s.hip + .80 * s.T, .3), (.085, .062, .020), po, px=(72, 56)); 
    for q in "LR": pad(s, f"knee{q}", "leg", q, 1.0, 2, (.115, .150, .034), lambda u, v, w, h: seam(rubber(u * w, v * h, "#2c2d2a"), np.abs(v - .5) * h - .030, .002), dome=.35, px=(96, 128)); s.cuff(f"ks{q}", "leg", q, .90, .018, G2(canvas, "#2c2d2a")); s.cuff(f"kt{q}", "leg", q, 1.12, .018, G2(canvas, "#2c2d2a"))
    s.belt("belt", .18, .050, G2(canvas, "#4c4a36", .006), ease=.012, thick=.006); pad(s, "holster", "leg", "R", .42, 95, (.085, .19, .045), po, px=(80, 160)); s.cuff("hs", "leg", "R", .50, .020, G2(canvas, "#2c2d2a")); hands(s, "glove", lambda p: suede(p.X, p.Y, "#6f6a50"), frm=1.84, sides="L")
@outfit("vikram-3", "Regiment")
def v3(s):
    mask(s)
    s.foot(); navy, gold, red = "#1c2440", "#d0a547", "#8d1f27"
    trousers(s, lambda p: tint(wool(p.X, p.Y, "#d9d3c3"), red, line(side(p), .012) * p.leg), [(0, .122), (.45, .126), (.85, .094), (1.1, .078), (1.4, .072)], hem=1.5, fold=.005)
    shoes(s, "boots", lambda p: leather(p.X, p.Y, "#15100e", r=.20, worn=.05), top=1.02, sole_col="#0e0b0a", h=.022, ease=.008, stiff=30)
    def jk(p):
        o = wool(p.X, p.Y, navy); g = lambda k: mix(o, metal(p.X, p.Y, gold, r=.42), k); fr = p.trunk & ~p.back; bars = fr & (p.v > .28) & (p.v < 1.0) & (p.ax < np.interp(p.v, [.28, 1.0], [.055, .125])); o = g(np.clip(line(((p.v * s.T / .038) % 1 - .5) * .038, .0055) * bars + line(p.f - .006, .004) * ~p.arm + line(p.f - .010, .006) * p.arm + (scroll(p.X, p.Y, .034) * above(.075 - p.f) * p.arm), 0, 1)); return seam(o, np.where(fr, p.x, 9))
    upper(s, "jacket", jk, v=(.02, 1.4), arms=(0, AR), neck=(.0, .0, .08, 2), ease=.012, stiff=70, hang=.3, sleeve={"L": [(0, .092), (.9, .084), (1.5, .070), (1.9, .062)], "R": None}, fold=.003, layer=2, thick=.004); button_row(s, 0, .20, 1.02, 8, G2(metal, gold), .015)
    s.neck_piece("collar", [(0, 0), (.003, .040)], G_edge(G2(wool, red), gold, .005, ("v", "u")), gap=16, thick=.005)
    s.skirt("peplum", .10, .70, G_edge(G2(wool, navy), gold, .006), arcs=((10, 176), (184, 350)), flare=.085, ease=.018, folds=.004, waves=6, follow=.85)
    s.belt("sash", .20, .070, lambda u, v, w, h: tint(satin(u * w, v * h, red), gold, line(np.abs(v - .5) - .42, .035)), ease=.014, thick=.006, bulge=.004); s.strip("sashend", (.12, s.hip + .2 * s.T, .2), .36, .062, G_edge(G2(satin, red), gold, .006)); 
    for q in "LR": pad(s, f"epaul{q}", "arm", q, .02, 95, (.105, .10, .022), lambda u, v, w, h: tint(metal(u * w, v * h, gold, r=.38), navy, (np.hypot(u - .5, v - .45) < .22) * .9), dome=.5, round_=.6, out_=.002); 
    P = s.over([(-.14, 1.0, 1), (-.08, .80, 1), (.0, .88, 1)], off=.008, n=24); s.roll("cord", P, .0055, lambda u, v, w, h: tint(satin(u * w, v * h, gold), "#7a5a1c", (np.sin(u * 160 + v * 6) > .3) * .5), s.last_w, size=(256, 24)); hands(s, "glove", lambda p: leather(p.X, p.Y, "#ece6d8", r=.5), frm=1.70, sides="L")
@outfit("vikram-4", "Workshop")
def v4(s):
    mask(s)
    s.foot(); blue = "#2f5275"; gr = lambda o, X, Y: tint(o, "#16171a", np.clip(nz(X, Y, .035, 5) - 1.3, 0, 1) * .55)
    shoes(s, "boots", boot_paint("#30241b", toe="#4c443a", laces="#c4b48e"), top=1.60, sole_col=SOLE_DARK, h=.030); 
    def ov(p): o = gr(canvas(p.X, p.Y, blue), p.X, p.Y); o = seam(o, side(p)); kn = p.leg * (np.abs(p.t - 1.0) < .2) * (np.abs(p.a) < 60); return tint(o, "#24425f", kn * .7)
    trousers(s, ov, [(0, .130), (.5, .126), (1, .112), (1.5, .108), (1.84, .104)], hem=1.84, fold=.011, stiff=80)
    upper(s, "vest", lambda p: gr(knit(p.X, p.Y, "#b9b6ab", .005, r=.9), p.X, p.Y), v=(.05, 1.4), neck=(.115, .06, .085, 1.8), armhole=-.12, ease=.004, stiff=26, fold=.0035, layer=1)
    s.belt("rolltop", .205, .090, lambda u, v, w, h: gr(seam(canvas(u * w, v * h, "#2a4a6a"), (v - .5 + .12 * np.sin(u * 40)) * h, .004, .003), u * w, v * h), ease=.012, bulge=.022, thick=.006, size=(1024, 96)); 
    for sg in (-1, 1): s.strip(f"sleeve{sg}", (sg * .035, s.hip + .20 * s.T, .22), .36, .085, lambda u, v, w, h: gr(tint(canvas(u * w, v * h, blue), "#e5e0d0", above(v - .90) * .0), u * w, v * h), taper=.8, thick=.016, sway=1.0, wave=.010)
    s.pin("knotW", (0, s.hip + .20 * s.T, .25), (.075, .062, .045), G2(canvas, blue), dome=.5, round_=.7, out=.006, only=("Pelvis",)); hands(s, "glove", lambda p: gr(suede(p.X, p.Y, "#c08a3c"), p.X, p.Y), frm=1.76, sides="L", sleeve=[(1.7, .062), (1.9, .05), (1.95, 0)])
    s.strip("rag", (-.15, s.hip + .12 * s.T, -.12), .26, .10, lambda u, v, w, h: tint(cotton(u * w, v * h, "#b5342a"), "#f0e8d8", (np.hypot((u * w / .025) % 1 - .5, (v * h / .025) % 1 - .5) < .18) * .8), sway=.9)
@outfit("vikram-5", "Meridian Frame")
def v5(s):
    mask(s)
    s.foot(); al, dk, vol = "#8a929c", "#1b1d22", "#7fd8ff"; alm = lambda p: seam(metal(p.X, p.Y, al, r=.32), np.where(p.leg | p.arm, ((p.t * 5) % 1 - .5) * .06, 9)); under = lambda p: quilt(p.X, p.Y, dk, .035, .035, base=rubber, puff=.003)
    trousers(s, under, [(0, 0), (2, 0)], top=.25, ease=((-.3, .003), (.2, .003)), fold=.0008, stiff=10, hem=1.7); upper(s, "suit", under, v=(.05, 1.4), arms=(0, {"L": 1.95, "R": -.02}), neck=(.0, .0, .09, 2), ease=.003, stiff=12, fold=.0008, layer=1)
    shoes(s, "boots", lambda p: tint(metal(p.X, p.Y, "#5a616b", r=.38), dk, (np.abs(p.y - .085) < .012).astype(float)), top=1.55, sole_col=dk, h=.030, ease=.010, stiff=30)
    E = gold_edge(alm, "#c08a3c", .005)
    f = s.region(torso=(.50, 1.02), armhole=-.12, neck=(.09, .04, .085, 1.6)); f = np.minimum(f, np.where(s.c["cz"] < s.P[:, 2], np.abs(s.P[:, 0]) - .006, BIG)); plate(s, "chest", E, s.smooth(np.clip(f, -.06, .3), 3), ease=.020, stiff=70)
    for i, v in enumerate((.18, .30, .42)): plate(s, f"ab{i}", E, s.region(torso=(v, v + .11), armhole=-.3, cut=lambda b, P: np.interp(np.abs(P[:, 0]), [0, .3], [.3, .3]) + 0), ease=.013, stiff=50, bevel=.004)
    s.pin("core", (0, s.hip + .86 * s.T, .3), (.085, .085, .024), lambda u, v, w, h: tint(tint(metal(u * w, v * h, "#c08a3c", r=.3), dk, (np.hypot(u - .5, v - .5) < .40).astype(float)), vol, line(np.hypot(u - .5, v - .5) - .22, .055, .02) + (np.hypot(u - .5, v - .5) < .09)), round_=.95, dome=.25, px=(128, 128), out=.006)
    for i in range(6): s.pin(f"spine{i}", (0, s.hip + (.20 + i * .15) * s.T, -.3), (.070, .060, .034), lambda u, v, w, h: tint(metal(u * w, v * h, al, r=.35), vol, line(np.abs(u - .5) - .22, .04, .02)), dome=.2, out=.004)
    for q in "LR":
        plate(s, f"th{q}", E, patch(s, "leg", q, .22, .80, 40, .105, .15), ease=.016, stiff=50); plate(s, f"kn{q}", E, patch(s, "leg", q, .86, 1.12, 0, .070, .3), ease=.026, stiff=40); plate(s, f"sh{q}", E, patch(s, "leg", q, 1.16, 1.80, 0, .090, .1), ease=.016, stiff=40)
        for t_, a_ in ((.18, 95), (.98, 95), (1.86, 95)): pad(s, f"hub{q}{t_}", "leg", q, t_, a_, (.062, .062, .030), lambda u, v, w, h: tint(metal(u * w, v * h, "#5a616b", r=.3), "#c08a3c", line(np.hypot(u - .5, v - .5) - .30, .05, .02)), round_=.95, px=(64, 64), out_=.008)
    plate(s, "paulL", E, s.region(arms=(-.15, .45), sides="L"), ease=.022, stiff=60); plate(s, "foreL", E, patch(s, "arm", "L", 1.12, 1.85, 80, .085), ease=.013); s.belt("hipring", .13, .060, G2(metal, "#5a616b", r=.36), ease=.016, thick=.012, bulge=.003); hands(s, "glove", lambda p: rubber(p.X, p.Y, dk), frm=1.85, sides="L")
# ==================== Thiago: capoeira on the Rio seafront ====================
@outfit("thiago-1", "Roda")
def t1(s):
    def ab(p): o = cotton(p.X, p.Y, "#ddd8ca"); d = side(p); o = tint(o, "#1f8a4c", line(d - .010, .004) * p.leg); return tint(o, "#e2b52e", line(d + .004, .004) * p.leg)
    trousers(s, ab, [(0, .112), (.5, .116), (1, .108), (1.5, .108), (1.9, .112)], hem=1.90, fold=.010, stiff=70, top=.18)
    cord = lambda u, v, w, h: (lambda k: tint(tint(cotton(u * w, v * h, "#e2b52e"), "#1f8a4c", (k < .33).astype(float)), "#2b5fae", ((k > .33) & (k < .5)).astype(float)))((u * w / .05 + v) % 1)
    P = s.belt("cordbelt", .165, .024, cord, ease=.006, bulge=.010, thick=.004); 
    for i, (x, l) in enumerate(((.11, .40), (.135, .33))): s.strip(f"cord{i}", (x, s.hip + .165 * s.T, .15), l, .020, lambda u, v, w, h: cord(v * h / .05 * .05, u, 1, 1) if False else cord(v, u, h, w), sway=1.3, size=(32, 256), thick=.014)
    for q, c in (("L", "#1f8a4c"), ("R", "#e2b52e")): s.cuff(f"arm{q}", "arm", q, .50, .022, G2(knit, c, rib=.004), bulge=.004); s.cuff(f"wr{q}", "arm", q, 1.86, .030, G2(knit, c, rib=.004), bulge=.004)
    s.neck_piece("beads", [(.0, .0), (.007, .004), (.0, .008)], lambda u, v, w, h: tint(leather(u * w, v * h, "#6b3e20"), "#e7dcc0", ((u * w / .012) % 1 < .5) * .9), drop=.028, ease=.010, tilt=.55, size=(512, 16))
@outfit("thiago-2", "Carnaval")
def t2(s):
    s.foot(); teal, gold, pink = "#0f6e78", "#e0b040", "#d62f6b"
    shoes(s, "shoes", lambda p: tint(leather(p.X, p.Y, "#f0ead9", r=.3), pink, line(p.f - .006, .005)), top=1.86, sole_col=gold, h=.018, outw=.004)
    trousers(s, lambda p: mix(satin(p.X, p.Y, teal), metal(p.X, p.Y, gold, r=.4), np.clip(line(side(p), .010) + scroll(p.X, p.Y, .05) * line(side(p), .034), 0, 1) * p.leg), [(0, .108), (.5, .102), (1, .100), (1.2, .110)], hem=1.22, fold=.006, stiff=60, top=.24)
    for q in "LR":
        for i, (t_, c) in enumerate(((1.16, pink), (1.36, gold), (1.56, teal))): s.ruffle(f"ruf{q}{i}", q, t_, .115, G_edge(G2(satin, c), "#f4e8c8", .005, ("v",)), flare=.040 + .012 * i)
    s.belt("sash", .22, .085, lambda u, v, w, h: tint(satin(u * w, v * h, pink), "#8a1540", (np.sin(v * 34 + 2 * np.sin(u * 50)) > .5) * .4), ease=.010, bulge=.008); s.strip("sashend", (.12, s.hip + .2 * s.T, .2), .40, .075, G_edge(G2(satin, pink), gold, .008), sway=1.2)
    upper(s, "vest", lambda p: mix(satin(p.X, p.Y, "#14264a"), metal(p.X, p.Y, gold, r=.38), np.clip(scroll(p.X, p.Y, .055) * .95 + line(p.f - .008, .007), 0, 1)), v=(.18, 1.4), neck=(.0, .0, .09, 2), armhole=.0, ease=.012, stiff=50, front=[(0, .10), (.5, .085), (.9, .085), (1.15, .09)], fold=.002, layer=2, thick=.005)
    s.feathers([(pink, .20), (gold, .17), (teal, .14)]); 
    for q in "LR": s.wear(f"cuff{q}", lambda p: mix(satin(p.X, p.Y, teal), metal(p.X, p.Y, gold, r=.35), np.clip(scroll(p.X, p.Y, .035) + line(p.f - .008, .007), 0, 1)), s.region(arms=(1.42, 1.93), sides=q), ease=.006, stiff=14, fold=0, thick=.005)
@outfit("thiago-3", "Beach Day")
def t3(s):
    def bs(p): o = satin(p.X, p.Y, "#f08a24", r=.62); m, ve = leaves(p.X, p.Y, .14, 4); o = tint(o, "#fbe2b0", m * .9); o = tint(o, "#1d6fa3", line(p.f - .030, .008) * p.leg + line(p.f - .012, .003) * p.leg); return o
    trousers(s, bs, [(0, .114), (.4, .120), (.80, .126)], hem=.80, top=.17, fold=.007, stiff=60); s.belt("band", .15, .036, G2(cotton, "#1d6fa3"), ease=.001, thick=.002); 
    for x in (-.012, .014): s.strip(f"lace{x}", (x, s.hip + .14 * s.T, .2), .10, .007, G2(cotton, "#f6f0e0"), size=(12, 96), sway=.6)
    def sh(p): o = cotton(p.X, p.Y, "#0f5b52", r=.7); m, ve = leaves(p.X, p.Y, .085, 1); o = tint(o, "#e8dfc2", m); o = tint(o, "#4a9a78", ve); m2, v2_ = leaves(p.X + .3, p.Y + .11, .075, 9); o = tint(o, "#e2586a", m2 * .95); return tint(o, "#7a1f35", v2_ * m2)
    upper(s, "shirt", sh, v=(-.02, 1.4), arms=(0, .62), neck=(.0, .0, .09, 2), ease=.024, stiff=80, hang=.95, front=[(-.1, .085), (.3, .070), (.7, .062), (1.0, .070), (1.15, .085)], sleeve=[(0, .098), (.62, .106)], fold=.007, layer=2); s.neck_piece("collar", [(.0, .0), (.010, .028), (.034, .020), (.052, -.008)], lambda u, v, w, h: sh(types.SimpleNamespace(X=u * w, Y=v * h)), gap=64, ease=.012, tips=.030)
    s.neck_piece("shells", [(.0, .0), (.006, .004), (.0, .008)], lambda u, v, w, h: tint(leather(u * w, v * h, "#7a4d2a"), "#fff6e2", ((u * w / .020) % 1 < .62) * 1.), drop=.030, ease=.006, tilt=.6, size=(512, 20)); s.pin("tooth", (0, s.hip + .98 * s.T, .2), (.018, .040, .010), G2(rubber, "#f7edd4", r=.3), px=(24, 48), dome=.5)
    for i, c in enumerate(("#e2586a", "#e2b52e", "#1d6fa3")): s.cuff(f"b{i}", "arm", "L", 1.78 + i * .06, .010, G2(knit, c, rib=.004), bulge=.003); 
    s.cuff("anklet", "leg", "R", 1.86, .012, G2(knit, "#e2b52e", rib=.004), bulge=.003)
@outfit("thiago-4", "Sunday League")
def t4(s):
    s.foot(); y, g = "#e8c52c", "#14703c"
    def bt(p): o = leather(p.X, p.Y, "#12131a", r=.32); o = lace_up(o, p, "#f2f2ea", .018); return tint(o, "#f2f2ea", (line(p.y - .055 - p.z * .3, .006) + line(p.y - .075 - p.z * .3, .006)) * (p.z > -.03) * (p.z < .08))
    shoes(s, "boots", bt, top=1.94, sole_col="#d8d8d0", h=.018, outw=.003)
    for q in "LR": s.wear(f"sock{q}", lambda p: tint(knit(p.X, p.Y, "#f2efe4", .005), g, line(p.t - 1.13, .030) + line(p.t - 1.24, .012)), s.region(legs=(1.02, 1.97), sides=q), ease=.008, stiff=26, fold=.002, layer=1); 
    trousers(s, lambda p: tint(satin(p.X, p.Y, "#1c4f9c", r=.6), "#f2efe4", line(side(p), .010) * p.leg + line(p.f - .008, .005) * p.leg), [(0, .116), (.4, .124), (.66, .132)], hem=.66, top=.2, fold=.008, stiff=70)
    seg = {"1": [(0, 1, 0, -1)]}
    def je(p):
        o = satin(p.X, p.Y, y, r=.72); o = tint(o, g, line(p.f - .010, .010) * (p.arm | (p.v > .7)) + line(p.f - .006, .004) * (p.v < .3) * p.trunk); o = tint(o, "#d9b31f", (np.sin(p.y * 190) > .6) * .35 * p.trunk); one = lambda x, y_: ((np.abs(x) < .017) & (np.abs(y_) < .085)) | ((np.abs(y_ - .070 - (x + .017) * .7) < .011) & (x > -.045) & (x < 0)); sc = np.where(p.back, 1, .42); xx = np.where(p.back, -p.x, p.x - 0) / sc; yy = (p.v - np.where(p.back, .62, .86)) * s.T / sc; xx = np.where(p.back, xx, (p.x + .075) / sc); n = (one(xx + .042, yy) | one(xx - .042, yy)) & p.trunk; return tint(o, g, n * 1.)
    upper(s, "jersey", je, v=(-.02, 1.4), arms=(0, .58), neck=(.045, .008, .085, 1.15), ease=.009, stiff=60, hang=.8, sleeve=[(0, .094), (.58, .100)], fold=.006, layer=2); s.wear("captain", lambda p: tint(knit(p.X, p.Y, "#c4252c"), "#ffffff", line(p.f - .006, .003)), s.region(arms=(.66, .86), sides="L"), ease=.003, stiff=8, fold=0)
@outfit("thiago-5", "Sertão")
def t5(s):
    s.foot(); hide, dk, br = "#a06a38", "#5a3318", "#d8b05a"
    shoes(s, "sandal", lambda p: leather(p.X, p.Y, dk, r=.5), top=1.88, sole_col="#3a2010", h=.016, outw=.004)
    trousers(s, lambda p: tint(canvas(p.X, p.Y, "#b7a27a"), "#8c7850", line(((p.X / .03) % 1 - .5) * .03, .0016) * .5), [(0, .108), (.5, .102), (1, .090), (1.3, .08)], hem=1.4, fold=.006)
    lt = lambda p: stitch(leather(p.X, p.Y, hide, r=.58, worn=.5), p.f - .012, p.X + p.Y, "#ecd9a8", at=0); star = lambda p, s_=.075: (lambda x, y_: (np.cos(np.arctan2(y_, x) * 8) * .3 + .7 > np.hypot(x, y_) / .30) * (np.hypot(x, y_) < .34))((p.X / s_) % 1 - .5, (p.Y / s_) % 1 - .5)
    for q in "LR": s.wear(f"gaiter{q}", lambda p: tint(lt(p), dk, star(p) * line(p.a * .0011, .035) * .9), s.region(legs=(.94, 1.90), sides=q), ease=.010, stiff=36, trouser=[(.94, .088), (1.2, .092), (1.6, .074), (1.8, .068), (1.9, .078)], fold=.001, thick=.006, layer=2); s.cuff(f"gs{q}", "leg", q, 1.14, .014, G2(leather, dk)); s.cuff(f"gt{q}", "leg", q, 1.62, .014, G2(leather, dk))
    upper(s, "shirt", lambda p: seam(cotton(p.X, p.Y, "#ece4cc"), np.where(p.trunk & ~p.back, p.ax, 9)), v=(.05, 1.4), arms=(0, 1.93), neck=(.05, .004, .08, 1.3), ease=.006, stiff=50, sleeve=[(0, .088), (.9, .084), (1.6, .070), (1.86, .056), (1.93, .048)], fold=.007, layer=1)
    upper(s, "gibao", lambda p: tint(lt(p), dk, star(p, .085) * ((p.v > .55) | p.arm) * .85), v=(.14, 1.4), arms=(0, 1.10), neck=(.0, .0, .09, 2), ease=.017, stiff=70, hang=.6, front=[(0, .080), (.5, .065), (1.15, .080)], sleeve=[(0, .100), (1.1, .096)], fold=.003, layer=3, thick=.006)
    stud = lambda u, v, w, h: tint(leather(u * w, v * h, dk, r=.45), br, ((u * w / .026) % 1 < .5) * (np.abs(v - .25) < .13) * 1.)
    for sg in (-1, 1): P = s.over([(sg * .16, .20, 1), (sg * .02, .60, 1), (-sg * .09, 1.02, 1), (-sg * .10, 1.09, 0), (-sg * .04, .80, -1), (sg * .14, .20, -1)], off=.006); s.roll(f"bando{sg}", P, .015, stud, s.last_w, size=(1024, 48))
    s.belt("belt", .20, .056, G2(leather, dk, .008), ease=.014, thick=.007); buckle(s, br, (.075, .058, .010)); s.scarf(lambda u, v, w, h: tint(cotton(u * w, v * h, "#b5342a"), "#f0e4c8", paisley(u * w, v * h, .022) * .8), rad=.013, tails=.13, big=.004)
# ==================== Aya: karate, cold air, and an engineering firm she walked out of ====================
@outfit("aya-1", "Frostline")
def a1(s):
    s.foot(); shoes(s, "boots", boot_paint("#23272e", laces="#6fb4cf"), top=1.62, sole_col="#14161a", h=.024)
    def cg(p): o = canvas(p.X, p.Y, "#262b34"); o = seam(o, side(p)); kn = p.leg * (np.abs(p.t - 1.0) < .20) * (np.abs(p.a) < 60); return tint(o, "#1b1f26", kn * .8)
    trousers(s, cg, [(0, .110), (.5, .112), (1, .108), (1.5, .100), (1.88, .092)], hem=1.88, fold=.010)
    for q in "LR": pad(s, f"pk{q}", "leg", q, .66, 92, (.10, .14, .026), lambda u, v, w, h: seam(canvas(u * w, v * h, "#2f3640"), (v - .28) * h), px=(80, 112), dome=.12)
    upper(s, "crop", lambda p: tint(knit(p.X, p.Y, "#1d2a35", .004, r=.7), "#79bfd8", line(p.f - .006, .004) + line(np.where(p.trunk & p.back, p.ax, 9), .006)), v=(.46, 1.4), neck=(.075, .10, .080, 1.8), armhole=-.12, ease=.006, stiff=20, fold=.001)
    s.belt("belt", .19, .040, G2(canvas, "#5d6a74", .005), ease=.008, thick=.005); buckle(s, "#a9bcc6", (.048, .036, .009))
    for q in "LR": s.wear(f"wrap{q}", wrap("#cdd3d6", dirt=.05), s.region(arms=(1.42, 2.16), sides=q), ease=.0025, stiff=5, fold=0)
@outfit("aya-2", "Boardroom")
def a2(s):
    s.foot(); shoes(s, "boots", lambda p: leather(p.X, p.Y, "#0f1014", r=.2, worn=.03), top=1.55, sole_col="#0a0a0c", h=.034, outw=.002); st = "#3c4656"
    trousers(s, lambda p: seam(wool(p.X, p.Y, st), np.where(p.leg, np.abs(p.a) * .0016, 9), .0012, .0010, .25), [(0, .104), (.5, .098), (1, .088), (1.5, .084), (1.90, .084)], hem=1.90, fold=.005, top=.32)
    upper(s, "blouse", lambda p: satin(p.X, p.Y, "#e6ebee", r=.42), v=(.2, 1.4), arms=(0, 1.94), neck=(.11, .006, .070, 1.0), ease=.004, stiff=36, sleeve=[(0, .076), (1, .070), (1.94, .046)], fold=.004, layer=1)
    def bz(p): o = wool(p.X, p.Y, st); po = p.trunk & ~p.back & (p.ax > .055) & (p.ax < .13); o = seam(o, np.where(po, (p.v - .24) * s.T, 9), .002); return seam(o, np.where(p.back & p.trunk, p.ax, 9))
    op = [(-.1, .030), (.25, .004), (.42, .004), (.8, .055), (1.0, .075), (1.15, .080)]; upper(s, "blazer", bz, v=(.02, 1.4), arms=(0, 1.88), neck=(.0, .0, .08, 2), ease=.012, stiff=60, hang=.10, front=op, sleeve=[(0, .092), (.9, .084), (1.88, .066)], fold=.003, layer=3, thick=.005)
    s.skirt("tail", .10, .80, G2(wool, st, .006), arcs=((7, 353),), flare=.028, folds=.002, waves=4, follow=.75, ease=.016, sway=.4)
    f = s.region(torso=(.40, 1.12), arms=None, armhole=-.2); w = np.interp(s.c["v"], *zip(*op)); lw = np.interp(s.c["v"], [.40, .82, .86, 1.1], [.0, .058, .046, .040]); x = np.abs(s.P[:, 0]); f = np.where(s.P[:, 2] > s.c["cz"], np.minimum(f, np.minimum(x - w, w + lw - x)), -.06); s.wear("lapel", lambda p: satin(p.X, p.Y, "#262d39", r=.5), s.smooth(np.clip(f, -.06, .3), 3), ease=.019, stiff=60, hang=.10, fold=0, layer=3, thick=.003)
    s.neck_piece("collar", [(.0, .0), (.010, .028), (.034, .010)], G2(satin, "#262d39", r=.5), gap=100, ease=.010); s.pin("button", (0, s.hip + .33 * s.T, .25), (.017, .017, .007), G2(rubber, "#14161b"), px=(24, 24), round_=.95); s.pin("brooch", (-.085, s.hip + .84 * s.T, .25), (.030, .030, .008), lambda u, v, w, h: tint(metal(u * w, v * h, "#cfe6ef", r=.15), "#4f8fae", (np.abs(np.cos(np.arctan2(v - .5, u - .5) * 3)) < .25) * .9), px=(48, 48), dome=.3, round_=.95)
@outfit("aya-3", "Winter Dojo")
def a3(s):
    ink = "#1c2433"; gi = lambda p: (lambda o, k: [o[0] * (1 - .10 * k)[:, None], o[1], o[2], o[3] + .0011 * (1 - k)])(cotton(p.X, p.Y, "#dfe3e4", r=.94), np.clip(np.cos(p.X * 420) * np.cos(p.Y * 420) + .4, 0, 1))
    s.foot(); shoes(s, "tabi", lambda p: seam(cotton(p.X, p.Y, "#e8eaea"), p.z - .06), top=1.72, sole_col="#b8a57c", h=.010, outw=.002)
    trousers(s, plain(linen, ink), [(0, .11), (.5, .115), (1.2, .115)], hem=1.25, top=.30, fold=.004)
    hk = lambda u, v, w, h: (lambda o, k: [o[0] * (1 - .45 * np.exp(-(k / .05) ** 2))[:, None], o[1], o[2], o[3] + .004 * np.minimum(k * 4, 1)])(linen(u * w, v * h, ink), (u * 15) % 1)
    s.skirt("hakama", .26, .10, hk, flare=.15, folds=.026, waves=16, follow=.95, calf=.62, rows=20, size=(1024, 512), ease=.010, sway=.8)
    upper(s, "jacket", gi, v=(.12, 1.4), arms=(0, 1.55), neck=(.10, .0, .075, 1.0), ease=.012, stiff=70, hang=.45, sleeve=[(0, .100), (.8, .108), (1.55, .122)], droop=.018, fold=.007, layer=2, thick=.005)
    for sg, off in ((1, .009), (-1, .004)): P = s.over([(-sg * .055, .36, 1), (sg * .012, .74, 1), (sg * .062, 1.06, 1), (sg * .066, 1.13, 0)], off=off, n=26); s.band(f"lapel{sg}", P, .042, G2(cotton, "#cfd5d8", .005), s.last_w)
    s.belt("obi", .30, .080, lambda u, v, w, h: tint(linen(u * w, v * h, ink), "#7fb6cc", line(np.abs(v - .5) - .38, .03)), ease=.012, thick=.007, only=("Pelvis", "Spine", "Spine1")); s.pin("knot", (0, s.hip + .28 * s.T, .25), (.060, .048, .030), G2(linen, ink), dome=.4, round_=.6, only=("Spine",)); 
    for x in (-.02, .02): s.strip(f"himo{x}", (x, s.hip + .27 * s.T, .25), .30, .026, G2(linen, ink), sway=1.0)
@outfit("aya-4", "Polar Survey")
def a4(s):
    s.foot(); shoes(s, "boots", lambda p: mix(rubber(p.X, p.Y, "#2a2d33"), quilt(p.X, p.Y, "#c9ced2", .9, .055, False, base=satin, r=.55), above(p.y - .14)), top=1.30, sole_col="#1d1f24", h=.040, ease=.016, stiff=30); ora, ice = "#d9622b", "#cfd8dd"
    for q in "LR": s.cuff(f"cf{q}", "leg", q, 1.33, .045, G2(fur, "#d9d2c4"), bulge=.014)
    trousers(s, lambda p: tint(quilt(p.X, p.Y, "#2b3340", .9, .075, False, base=canvas, puff=.006), "#7d8790", line(side(p), .004) * p.leg), [(0, .118), (.5, .116), (1, .108), (1.30, .094)], hem=1.32, fold=.005)
    def pk(p): o = quilt(p.X, p.Y, ora, .9, .082, False, base=satin, r=.52, puff=.010); o = tint(o, "#20242c", above(p.v - .84) * (p.trunk | (p.t < .5)) * .95); o = tint(o, "#e9edf0", line(np.where(p.arm, (p.t - .95) * .22, 9), .010) + line((p.v - .84) * s.T, .004) * p.trunk); return seam(o, np.where(p.trunk & ~p.back, p.x, 9), .003, .003)
    upper(s, "parka", pk, v=(.0, 1.4), arms=(0, 1.88), neck=(.0, .0, .09, 2), ease=.026, stiff=100, hang=.8, sleeve=[(0, .116), (.8, .110), (1.4, .098), (1.80, .084), (1.88, .062)], fold=.004, layer=3, thick=.008); s.skirt("hem", .08, .72, lambda u, v, w, h: quilt(u * w, v * h, ora, .9, .082, False, base=satin, r=.52, puff=.010), arcs=((3, 357),), flare=.030, folds=.003, waves=5, follow=.8, ease=.024, thick=.012, sway=.4)
    s.hood(lambda u, v, w, h: satin(u * w, v * h, "#20242c", r=.55), big=1.05, fur=G2(fur, "#cdbfa6")); s.belt("waist", .25, .030, G2(canvas, "#20242c"), ease=.004, thick=.005, part="trunk"); 
    for sg in (-1, 1): s.pin(f"pocket{sg}", (sg * .105, s.hip + .10 * s.T, .3), (.095, .110, .022), lambda u, v, w, h: seam(satin(u * w, v * h, "#20242c", r=.55), (v - .30) * h, .002), px=(80, 96), dome=.2, only=("Pelvis", "L Thigh", "R Thigh"))
    for q in "LR": hands(s, f"mitt{q}", lambda p: suede(p.X, p.Y, "#20242c"), frm=1.80, sides=q, ease=.006, stiff=6)
    s.wear("badge", lambda p: tint(cotton(p.X, p.Y, "#e9edf0"), "#2f7fa3", (np.sin(p.a * .5) > 0) * .8), patch(s, "arm", "L", .36, .60, 80, .030), ease=.050, stiff=100, fold=0, sleeve=[(0, .119), (.8, .113)], layer=4, thick=.002)
@outfit("aya-5", "Icebreaker")
def a5(s):
    s.foot(); under = lambda p: quilt(p.X, p.Y, "#172230", .030, .030, base=rubber, puff=.0025)
    def ice(p): c = shatter(p.X, p.Y, .060, 2); o = metal(p.X, p.Y, "#8fc4d8", r=.20, worn=.6); f_ = nz(p.X, p.Y, .06, 8); o[0] = o[0] * (.72 + .30 * np.clip(f_, -1, 1))[:, None]; o = tint(o, "#eafaff", line(c, .0016) * .9); o[2][:] = .55; o[3] = o[3] - .0016 * line(c, .0016); return o
    E = gold_edge(ice, "#e8f6fb", .005, r=.25)
    trousers(s, under, [(0, 0), (2, 0)], top=.4, ease=((-.3, .003), (.3, .003)), fold=.0008, stiff=8, hem=1.8); upper(s, "suit", under, v=(.2, 1.4), arms=(0, 1.96), neck=(.0, .0, .08, 2), ease=.0062, stiff=10, fold=.0006, layer=1); shoes(s, "boots", ice, top=1.52, sole_col="#172230", h=.026, ease=.009, stiff=24)
    f = s.region(torso=(.42, 1.0), armhole=-.12, neck=(.075, .04, .08, 1.3)); plate(s, "cuirass", E, f, ease=.014, stiff=46, bevel=.007); 
    for i, v in enumerate((.16, .29)): plate(s, f"fauld{i}", E, s.region(torso=(v, v + .15), armhole=-.4), ease=.017 - .004 * i, stiff=40, bevel=.005)
    for q in "LR":
        plate(s, f"paul{q}", E, s.region(arms=(-.22, .40), sides=q), ease=.022, stiff=50); plate(s, f"rere{q}", E, s.region(arms=(.44, .74), sides=q), ease=.012, stiff=30); plate(s, f"vam{q}", E, patch(s, "arm", q, 1.10, 1.88, 85, .060), ease=.012)
        plate(s, f"cuis{q}", E, patch(s, "leg", q, .16, .80, 25, .095, .2), ease=.014, stiff=40); plate(s, f"pole{q}", E, patch(s, "leg", q, .84, 1.14, 0, .062, .4), ease=.024, stiff=30); plate(s, f"grv{q}", E, patch(s, "leg", q, 1.16, 1.84, 0, .080, .2), ease=.013, stiff=30)
        sg = 1 if q == "L" else -1
        for j, (h_, x_, z_) in enumerate(((.125, .030, .0), (.095, .020, -.040), (.085, .024, .040))): c, n, w = s.at(s.jt[f"{q} UpperArm"] + np.array([sg * x_, .11, z_])); d_ = L2((n + np.array([sg * .35, .55, z_ * 6]))[None])[0]; b = c - d_ * .022; s.roll(f"shard{q}{j}", np.linspace(b, b + d_ * (h_ + .022), 7), .021, lambda u, v, w, h: tint(metal(u * w, v * h, "#bfe6f3", r=.12), "#f4fdff", (np.abs(((v * 5) % 1) - .5) < .08) * .8), w, size=(64, 48), M=6, taper=[(0, 1), (.3, 1), (.75, .55), (1, .04)])      # they grow out of the plate: rooted in it, and moving with it
# ==================== Seo-yeon: taekwondo and lightning ====================
@outfit("seoyeon-1", "Live Wire")
def y1(s):
    s.foot(); vio, ink, sil = "#9a78ff", "#15132a", "#b9bfd0"; zig = lambda p: line(side(p) - .010 * (np.abs(((p.t * 9) % 1) - .5) * 4 - 1), .0045) * p.leg
    def su(p): o = satin(p.X, p.Y, ink, r=.42); o = mix(o, rubber(p.X, p.Y, "#0b0a14"), np.where(p.trunk, p.ax > np.interp(p.v, [0, .4, .8], [.09, .075, .10]), False) * 1. + p.leg * (np.abs(p.t - .98) < .16) * (np.abs(p.a) < 70)); return tint(o, vio, np.clip(zig(p) + line(np.where(p.trunk, p.ax - np.interp(p.v, [0, .4, .8], [.09, .075, .10]), 9), .0025) + line(p.f - .005, .003), 0, 1))
    trousers(s, su, [(0, 0), (2, 0)], top=.26, ease=((-.3, .0022), (.2, .0022)), fold=.001, stiff=6, hem=1.92); upper(s, "vest", su, v=(.18, 1.4), neck=(.0, .02, .08, 2), armhole=-.10, ease=.005, stiff=20, fold=.0015); s.neck_piece("collar", [(0, 0), (.003, .034)], G2(rubber, "#0b0a14"), gap=0, ease=.004, thick=.004)
    shoes(s, "shoes", lambda p: tint(tint(leather(p.X, p.Y, "#dfe1ea", r=.4), vio, line(p.y - .055 - .25 * p.z, .006) + line(p.f - .006, .004)), ink, (p.z > .10) * 1.), top=1.78, sole_col=vio, h=.022, outw=.005)
    s.belt("ring", .22, .055, lambda u, v, w, h: tint(metal(u * w, v * h, sil, r=.35), vio, line(v - .5, .10)), ease=.007, thick=.007)
    for q in "LR": s.wear(f"wrap{q}", wrap("#4a4378", dirt=0), s.region(arms=(1.34, 2.14), sides=q), ease=.0028, stiff=5, fold=0); pad(s, f"node{q}", "arm", q, 1.62, 88, (.034, .070, .014), lambda u, v, w, h: tint(metal(u * w, v * h, sil, r=.3), vio, line(u - .5, .14)), px=(48, 80), dome=.4)
@outfit("seoyeon-2", "National Team")
def y2(s):
    wh, bk = "#e6e6e2", "#17171b"; rb = lambda p: (lambda o, a: [o[0] * (.98 + .02 * a)[:, None], o[1], o[2], o[3] + .0001 * a])(cotton(p.X, p.Y, wh, r=.92), np.cos(p.X * 600))
    trousers(s, lambda p: tint(rb(p), bk, line(side(p), .006) * p.leg), [(0, .112), (.5, .112), (1, .104), (1.5, .100), (1.86, .102)], hem=1.86, fold=.009, stiff=70)
    def jk(p): o = rb(p); y_ = (p.v - .72) * s.T; o = tint(o, bk, above(.032 - p.f) * (p.v > .55) * p.trunk); band = p.back & p.trunk & (np.abs(y_) < .024) & (p.ax < .13); o = tint(o, "#23408f", band * (np.sin(p.x * 210 + 1.5 * np.sin(p.y * 400)) > -.3) * 1.); return tint(o, "#b9232f", (np.hypot(p.x - .072, y_ - .035) < .022) * ~p.back * p.trunk * 1.)
    upper(s, "jacket", jk, v=(-.03, 1.4), arms=(0, 1.72), neck=(.105, .006, .080, 1.05), ease=.012, stiff=80, hang=.7, sleeve=[(0, .096), (.8, .096), (1.72, .100)], fold=.009, layer=2, thick=.004); s.skirt("hem", .06, .74, G2(cotton, wh, .010), arcs=((-86, 86), (94, 266)), flare=.030, folds=.005, waves=7, follow=.8)
    s.belt("belt", .22, .044, lambda u, v, w, h: tint(satin(u * w, v * h, bk, r=.5), "#d9b253", (np.abs(((u + .5) % 1) - .60) < .020) * 1.), ease=.010, thick=.007); s.pin("knot", (0, s.hip + .21 * s.T, .25), (.062, .044, .030), G2(satin, bk, r=.5), dome=.4, round_=.6)
    for x in (-.03, .035): s.strip(f"end{x}", (x, s.hip + .20 * s.T, .25), .26, .040, lambda u, v, w, h: tint(satin(u * w, v * h, bk, r=.5), "#d9b253", line(v - .84, .015) + line(v - .90, .015)), sway=.9)
    s.neck_piece("cord", [(.0, .0), (.003, .003), (.0, .006)], G2(satin, "#b9232f"), drop=.024, tilt=.6, ease=.004, size=(256, 12))
@outfit("seoyeon-3", "Hongdae")
def y3(s):
    s.foot(); shoes(s, "shoes", lambda p: tint(lace_up(leather(p.X, p.Y, "#f1efe9", r=.45), p, "#ff7ab8"), "#7a5cff", (line(p.y - .05, .006) * (p.z < .02)) + (p.z > .10) * .0), top=1.76, sole_col="#f4f1ea", h=.050, outw=.008)
    for q in "LR": s.wear(f"sock{q}", lambda p: tint(knit(p.X, p.Y, "#16151b", .006), "#ff7ab8", line(p.t - .70, .020) + line(p.t - .80, .008)), s.region(legs=(.60, 1.86), sides=q), ease=.0028, stiff=7, fold=.0008, layer=1)
    trousers(s, lambda p: rubber(p.X, p.Y, "#17161c"), [(0, 0), (.4, 0)], top=.25, hem=.30, ease=((-.3, .002), (.2, .002)), fold=0, stiff=6)
    def pl(u, v, w, h): X, Y = u * w, v * h; o = wool(X, Y, "#6a4bd6"); a = (np.abs(((X / .062) % 1) - .5) < .16) * .45 + (np.abs(((Y / .062) % 1) - .5) < .16) * .45; o = tint(o, "#17162a", a); o = tint(o, "#ffb3d6", (line(((X / .062) % 1 - .5) * .062, .0012) + line(((Y / .062) % 1 - .5) * .062, .0012)) * .8); k = (u * 26) % 1; o[0] = o[0] * (1 - .4 * np.exp(-(k / .08) ** 2))[:, None]; return o
    s.skirt("pleats", .27, .74, pl, flare=.115, folds=.012, waves=26, follow=.72, rows=10, size=(1024, 220), ease=.006, power=.9); s.belt("chain", .27, .040, G2(leather, "#17161c", .004), ease=.008, thick=.006); buckle(s, "#d7dbe6", (.052, .040, .009))
    upper(s, "tee", lambda p: tint(cotton(p.X, p.Y, "#f3f1ec"), "#7a5cff", (np.abs((p.v - .74) * s.T - .012 * np.sign(np.sin(p.x * 90))) < .008) * (p.ax < .085) * ~p.back * p.trunk), v=(.42, 1.4), arms=(0, .5), neck=(.030, .010, .080, 2.2), ease=.006, stiff=40, hang=.2, fold=.004, layer=1)
    def bm(p): o = satin(p.X, p.Y, "#ff8cc0", r=.38); rib = np.clip(above(p.t - 1.70) * p.arm + above(.50 - p.v) * p.trunk, 0, 1); o = mix(o, knit(p.X, p.Y, "#17161c", .007), rib); o = tint(o, "#17161c", (p.arm & (np.abs(side(p)) < .016)) * .0); r = np.hypot(p.x, (p.v - .80) * s.T); bolt = p.back & p.trunk & (np.abs(p.x + .35 * (p.v - .80) * s.T * np.sign((p.v - .80)) - .012 * np.sign(p.v - .80)) < .016) & (np.abs(p.v - .80) < .16); return tint(o, "#f7e45a", bolt * 1.)
    upper(s, "bomber", bm, v=(.44, 1.4), arms=(0, 1.86), neck=(.0, .0, .08, 2), ease=.018, stiff=90, hang=.5, front=[(.4, .060), (.8, .060), (1.0, .070), (1.15, .078)], sleeve=[(0, .110), (.8, .110), (1.4, .100), (1.66, .088), (1.72, .058), (1.86, .050)], fold=.008, layer=3, thick=.006); s.neck_piece("rib", [(.004, 0), (.012, .034)], G2(knit, "#17161c", rib=.007), gap=64, ease=.009, thick=.006)
    s.strip("keys", (.10, s.hip + .24 * s.T, .12), .15, .014, G2(metal, "#d7dbe6"), sway=1.4, size=(16, 96)); s.cuff("bangle", "arm", "R", 1.93, .012, G2(rubber, "#f7e45a"))
@outfit("seoyeon-4", "Storm Hanbok")
def y4(s):
    s.foot(); plum, sky, rib_ = "#4a2a66", "#dfe6f2", "#d6365e"
    shoes(s, "shoes", lambda p: tint(satin(p.X, p.Y, "#efe9dc", r=.5), rib_, line(p.f - .005, .004) + scroll(p.X, p.Y, .03) * (p.z > .04) * .8), top=1.90, sole_col="#e6dcc6", h=.018, outw=.003)
    trousers(s, lambda p: satin(p.X, p.Y, "#26203a", r=.5), [(0, .094), (.5, .092), (1, .080), (1.5, .068), (1.85, .052)], hem=1.90, fold=.005, top=.3)
    def ch(u, v, w, h): X, Y = u * w, v * h; o = satin(X, Y, plum, r=.40); o[0] = o[0] * (1 + .25 * v)[:, None]; b = above(v - .80, .01) * above(.95 - v, .01); wv = np.sin(X * 38) * .010; return tint(o, "#c9b4e8", np.clip(b * scroll(X, Y, .06) * .9 + line((v - .79) * h, .002) + line((v - .96) * h, .002) + line((v - .72) * h + wv, .0016) * .7, 0, 1))
    s.skirt("chima", .66, .34, ch, arcs=((14, 176), (184, 346)), flare=.215, power=.85, folds=.018, waves=17, follow=.86, rows=20, size=(1024, 480), ease=.006, calf=.35); s.belt("band", .64, .055, G2(satin, sky, .005, r=.45), ease=.006, part="trunk", only=("Spine1", "Spine2")) 
    def jg(p): o = satin(p.X, p.Y, sky, r=.48); o = tint(o, "#b9c7e0", scroll(p.X, p.Y, .06) * .35); o = tint(o, plum, above(p.t - 1.62) * p.arm); return tint(o, rib_, line(np.where(p.arm, (p.t - 1.61) * .24, 9), .003))
    upper(s, "jeogori", jg, v=(.62, 1.4), arms=(0, 1.86), neck=(.085, .004, .072, 1.0), ease=.011, stiff=60, sleeve=[(0, .090), (.7, .104), (1.2, .118), (1.6, .092), (1.86, .064)], droop=.030, fold=.005, layer=3)
    for sg, off in ((1, .009), (-1, .005)): P = s.over([(-sg * .018, .72, 1), (sg * .030, .95, 1), (sg * .060, 1.08, 1), (sg * .062, 1.13, 0)], off=off, n=22); s.band(f"git{sg}", P, .026, G2(cotton, "#ffffff"), s.last_w)
    s.pin("knot", (.03, s.hip + .80 * s.T, .25), (.042, .034, .018), G2(satin, rib_), dome=.5, round_=.6); W2 = s.weights(np.array([[.03, s.hip + .8 * s.T, .1]]), ["Spine2", "Spine1"])[0]
    for x, l in ((.022, .44), (.045, .36)): s.strip(f"goreum{x}", (x, s.hip + .79 * s.T, .25), l, .036, G2(satin, rib_, .004), W=W2, sway=.8, off=.012, wave=.008); 
@outfit("seoyeon-5", "Grid Runner")
def y5(s):
    s.foot(); blk, wht, vio, hot = "#17181d", "#e4e6ea", "#6b4dff", "#ff4d7a"
    def lz(p): o = leather(p.X, p.Y, blk, r=.34, worn=.1); k = np.where(p.trunk, p.ax < np.interp(p.v, [.1, .5, .9, 1.1], [.10, .055, .075, .12]), np.where(p.arm, np.abs(p.a - 90) < 46, np.abs(np.abs(p.a) - 90) < 34)); d = np.where(p.trunk, p.ax - np.interp(p.v, [.1, .5, .9, 1.1], [.10, .055, .075, .12]), np.where(p.arm, (np.abs(p.a - 90) - 46) * .001, (np.abs(np.abs(p.a) - 90) - 34) * .0015)); o = mix(o, leather(p.X, p.Y, wht, r=.34, worn=.05), k * 1.); o = tint(o, vio, line(d, .006)); knee = p.leg * (np.abs(p.t - .98) < .16) * (np.abs(p.a) < 80); arm_ = np.where(knee, ((p.t * 22) % 1 - .5) * .02, 9); o = seam(o, arm_, .002, .0025); return seam(o, np.where(p.trunk & ~p.back, p.x, 9), .0016)
    s.wear("suit", lz, s.region(torso=(-1, 1.4), arms=(0, 1.9), legs=(0, 1.6), neck=(.0, .0, .08, 2)), ease=.0045, stiff=16, fold=.0022, layer=1)
    shoes(s, "boots", lambda p: tint(mix(leather(p.X, p.Y, wht, r=.3), rubber(p.X, p.Y, blk), np.clip((p.y < .05) * 1. + (np.abs(p.a) > 120) * p.leg * (p.y > .1), 0, 1)), hot, line(p.y - .17, .006) + line(p.y - .27, .006)), top=1.36, sole_col=blk, h=.024, ease=.010, stiff=26)
    hp = lambda c=wht: gold_edge(lambda p: tint(metal(p.X, p.Y, c, r=.28, worn=.05), vio, 0 * p.f), blk, .004, r=.6, m=0)
    for q in "LR": plate(s, f"sh{q}", hp(), patch(s, "arm", q, .02, .44, 85, .070, .25), ease=.016, stiff=40); plate(s, f"el{q}", hp(blk), patch(s, "arm", q, .84, 1.30, 150, .046, .3), ease=.013, stiff=30); plate(s, f"kn{q}", hp(), patch(s, "leg", q, .84, 1.30, 0, .060, .3), ease=.016, stiff=30); plate(s, f"sl{q}", lambda p: rubber(p.X, p.Y, hot, r=.4), patch(s, "leg", q, .92, 1.14, 78, .032), ease=.020, stiff=30); hands(s, f"glove{q}", lambda p: mix(leather(p.X, p.Y, blk, r=.4), leather(p.X, p.Y, wht, r=.35), ((p.t > 2.05) & (p.t < 2.3) & (np.abs(p.a - 60) < 60)) * 1.), frm=1.62, sides=q, ease=.005, stiff=6)
    P = np.array([[0, s.hip + v * s.T, 0] for v in np.linspace(.82, 1.12, 9)]); V = s.out; zb = np.array([V[(np.abs(V[:, 1] - q[1]) < .02) & (np.abs(V[:, 0]) < .03)][:, 2].min() for q in P]); P[:, 2] = zb - .004; s.roll("hump", P, .034, lambda u, v, w, h: tint(leather(u * w, v * h, wht, r=.32), vio, line(((v * 2) % 1) - .5, .06)), s.weights(P, ("Spine2", "Spine1"), k=30), size=(128, 96), M=13, taper=[(0, .10), (.25, .75), (.6, 1.25), (.85, 1.1), (1, .15)]); s.neck_piece("collar", [(0, 0), (.004, .036)], G2(leather, blk, r=.4), gap=18, thick=.006, ease=.005); s.belt("belt", .28, .030, G2(rubber, hot), ease=.005)
# ==================== Camille: savate, art and other people's houses ====================
@outfit("camille-1", "Nightwork")
def c1(s):
    s.foot(); bk, red = "#121216", "#8a1a2c"
    def cs(p): o = leather(p.X, p.Y, bk, r=.46, worn=.05); d = np.where(p.trunk, np.abs(p.ax - np.interp(p.v, [0, .4, .8, 1.1], [.085, .055, .085, .05])), np.where(p.leg, np.abs(side(p)), 9)); o = tint(o, red, line(d, .0022)); return seam(o, d, .003, .0014, .3)
    s.wear("suit", cs, s.region(torso=(-1, 1.4), arms=(0, .26), legs=(0, 1.7), neck=(.115, .0, .040, 1.3)), ease=.0028, stiff=10, fold=.0014, layer=1)
    shoes(s, "boots", lambda p: tint(leather(p.X, p.Y, "#0d0d10", r=.28), red, line(p.f - .006, .003)), top=.86, sole_col="#0a0a0c", h=.026, ease=.0055, stiff=14, outw=.002, fold=.0012)
    for q in "LR": hands(s, f"glove{q}", lambda p: tint(leather(p.X, p.Y, "#0f0f13", r=.36), red, line(p.f - .005, .003)), frm=.86, sides=q, ease=.0035); s.cuff(f"strap{q}", "leg", q, .55, .020, G2(leather, "#0a0a0c"), bulge=.002); 
    s.neck_piece("collar", [(0, 0), (.006, .046)], G2(leather, bk, .004), gap=34, ease=.005, thick=.004); s.belt("belt", .22, .040, G2(leather, "#0a0a0c", .005), ease=.006, tilt=.10); buckle(s, "#b9bcc6", (.044, .034, .008)); pad(s, "tools", "leg", "R", .55, 88, (.060, .105, .024), G2(leather, "#1b1a20", .006), px=(64, 96))
@outfit("camille-2", "Vernissage")
def c2(s):
    s.foot(); wine = "#4d0f2e"; shoes(s, "shoes", lambda p: satin(p.X, p.Y, "#1a0c12", r=.25), top=1.92, sole_col="#8a1a2c", h=.026, outw=.001); 
    for q in "LR": s.cuff(f"ankle{q}", "leg", q, 1.86, .012, G2(satin, "#1a0c12")); 
    trousers(s, lambda p: tint(satin(p.X, p.Y, "#17121a", r=.5), "#000000", 0 * p.f), [(0, 0), (2, 0)], top=.2, ease=((-.3, .0015), (.2, .0015)), hem=1.95, fold=0, stiff=4, name="stockings")
    vel = lambda X, Y: (lambda o: tint(o, "#7d2450", np.clip(nz(X, Y, .05, 2) * .25 + .1, 0, .4)))(suede(X, Y, wine)); leaf = lambda p: np.clip(scroll(p.X, p.Y, .05), 0, 1) * np.clip(sm(p.v, .35, .8) * 1.2, 0, 1)
    f = s.region(torso=(.02, 1.4), armhole=-.12, neck=(.13, .30, .085, 1.15)); f = np.minimum(f, np.where(s.P[:, 0] < 0, 9, 9)); s.wear("bodice", lambda p: tint(vel(p.X, p.Y), "#d9b98a", leaf(p) * .8 + line(p.f - .004, .002)), f, ease=.0045, stiff=16, fold=.0015, layer=1)
    s.skirt("gown", .20, .15, lambda u, v, w, h: tint(vel(u * w, v * h), "#d9b98a", np.clip(scroll(u * w, v * h, .07) * above(v - .86, .02) + line((1 - v) * h - .006, .003), 0, 1) * .8), arcs=((38, 380),), flare=.16, power=1.15, folds=.016, waves=11, follow=.86, calf=.45, rows=22, size=(1024, 512), ease=.012); 
    for q in "LR": hands(s, f"glove{q}", lambda p: satin(p.X, p.Y, "#171018", r=.34), frm=.62, sides=q, ease=.0022, stiff=4, fold=.0012); s.cuff(f"brace{q}", "arm", q, 1.80, .016, G2(metal, "#e2c890", r=.2))
    s.belt("waist", .30, .022, G2(metal, "#e2c890", r=.25), ease=.004, thick=.004, tilt=.0, dip=.15); s.neck_piece("choker", [(.0, .0), (.002, .014)], lambda u, v, w, h: tint(satin(u * w, v * h, "#171018"), "#f6ead0", (np.hypot(((u * w / .012) % 1 - .5), v - .5) < .30) * 1.), drop=-.018, ease=.0025, thick=.002, size=(512, 24))
@outfit("camille-3", "Rive Gauche")
def c3(s):
    s.foot(); tr, dk = "#b89a6c", "#17181c"; shoes(s, "boots", lambda p: leather(p.X, p.Y, "#3a1a14", r=.24, worn=.05), top=1.50, sole_col="#1a0e0b", h=.034, outw=.002, ease=.005); trousers(s, lambda p: wool(p.X, p.Y, dk), [(0, .090), (.5, .086), (1, .074), (1.5, .066), (1.62, .066)], hem=1.62, fold=.004, top=.3)
    upper(s, "roll", lambda p: knit(p.X, p.Y, "#23242a", .006), v=(.2, 1.4), arms=(0, 1.0), neck=(.0, .0, .09, 2), ease=.004, stiff=26, fold=.002, layer=1); s.neck_piece("poloneck", [(0, -.005), (.004, .020), (.007, .042), (.002, .048)], G2(knit, "#23242a", rib=.007), ease=.003, thick=.003)
    ga = lambda p: canvas(p.X, p.Y, tr); op = [(0, .012), (.35, .012), (.7, .040), (1.0, .070), (1.15, .080)]
    def tc(p): o = seam(ga(p), np.where(p.trunk & p.back, (p.v - .72) * s.T + .06 * p.ax, 9), .003); o = stitch(o, p.f - .009, p.X + p.Y, "#8f7345", at=0); return tint(o, "#9d8055", line(np.where(p.arm, (p.t - 1.70) * .24, 9), .014) * .7)
    upper(s, "trench", tc, v=(.10, 1.4), arms=(0, 1.90), neck=(.0, .0, .08, 2), ease=.015, stiff=70, hang=.35, front=op, sleeve=[(0, .096), (.9, .090), (1.9, .078)], fold=.006, layer=3, thick=.004); s.skirt("skirt", .20, .42, G2(canvas, tr, .009), arcs=((4, 177), (183, 356)), flare=.105, folds=.014, waves=9, follow=.82, ease=.018, size=(1024, 384))
    plate(s, "stormflap", lambda p: stitch(ga(p), p.f - .008, p.X, "#8f7345", at=0), s.region(torso=(.74, 1.12), armhole=-.02, cut=lambda b, P: np.where(P[:, 0] < -.02, -P[:, 0] - .055, np.where(P[:, 2] < b.c["cz"], 9, -.06))), ease=.024, stiff=70, bevel=0, thick=.003, hang=.3); s.neck_piece("collar", [(.0, .0), (.012, .036), (.040, .030), (.070, -.010)], G2(canvas, tr, .007), gap=78, ease=.010, tips=.030, thick=.004, size=(512, 128))
    s.belt("belt", .26, .046, G2(canvas, tr, .006), ease=.012, thick=.006); buckle(s, "#3a2414", (.062, .056, .008), dark="#b89a6c"); s.strip("beltend", (.06, s.hip + .25 * s.T, .25), .20, .042, G2(canvas, tr, .006), sway=.9)
    for i, (x, v) in enumerate(((-.06, .36), (.06, .36), (-.075, .56), (.075, .56))): s.pin(f"bt{i}", (x, s.hip + v * s.T, .25), (.020, .020, .008), G2(rubber, "#3a2414"), px=(24, 24), round_=.95, dome=.3)
    for q in "LR": s.cuff(f"cs{q}", "arm", q, 1.68, .024, G2(canvas, "#a88a5c", .005), ease=.003); hands(s, f"glove{q}", lambda p: leather(p.X, p.Y, "#3a1a14", r=.36), frm=1.86, sides=q)
@outfit("camille-4", "Salle d’Armes")
def c4(s):
    s.foot(); wh, lam = "#e9e7e0", "#a9adb8"; shoes(s, "shoes", lambda p: tint(lace_up(leather(p.X, p.Y, "#f0eee8", r=.45), p, "#23408f"), "#23408f", line(p.y - .05 - .3 * p.z, .005)), top=1.86, sole_col="#c9a067", h=.018, outw=.004)
    for q in "LR": s.wear(f"sock{q}", lambda p: tint(knit(p.X, p.Y, "#f2f0ea", .006), "#23408f", line(p.t - 1.14, .022)), s.region(legs=(.98, 1.92), sides=q), ease=.0028, stiff=8, fold=.0008, layer=1)
    trousers(s, lambda p: seam(canvas(p.X, p.Y, wh), side(p)), [(0, .098), (.5, .098), (.9, .080), (1.08, .066)], hem=1.08, fold=.005, top=.42); 
    def jk(p): o = quilt(p.X, p.Y, wh, .9, .055, False, base=canvas, puff=.0015); o = seam(o, np.where(p.trunk & ~p.back, p.x + .060, 9), .003); la = p.trunk * 1.; g = metal(p.X, p.Y, lam, r=.42); g[0] = g[0] * (.9 + .12 * np.cos(p.X * 700) * np.cos(p.Y * 700))[:, None]; g[2][:] = .8; return mix(o, g, la * (p.v > .30))
    upper(s, "jacket", jk, v=(.04, 1.4), arms=(0, 1.90), neck=(.0, .0, .08, 2), ease=.009, stiff=40, sleeve=[(0, .080), (.9, .074), (1.9, .056)], fold=.003, layer=2, thick=.004); f = s.region(torso=(-.06, .14)); 
    s.neck_piece("collar", [(0, 0), (.004, .040)], G2(canvas, wh, .006), gap=0, ease=.004, thick=.005); button_row(s, -.060, .16, .98, 7, G2(metal, "#8f939d"), .012)
    s.wear("plastron", lambda p: seam(canvas(p.X, p.Y, "#d8d5cb"), side(p) * 1.), s.region(arms=(-.2, .55), sides="R"), ease=.013, stiff=30, fold=0, layer=3, thick=.004); hands(s, "gauntlet", lambda p: stitch(suede(p.X, p.Y, "#b8a486"), p.f - .008, p.X, "#6b5a40", at=0), frm=1.22, sides="R", ease=.005, stiff=14, sleeve=[(1.2, .074), (1.6, .062), (1.88, .046), (1.95, 0)]); s.belt("sash", .30, .036, lambda u, v, w, h: tint(tint(satin(u * w, v * h, "#f0eee8"), "#23408f", (v < .34) * 1.), "#b9232f", (v > .66) * 1.), ease=.006)
@outfit("camille-5", "Phantom")
def c5(s):
    s.foot(); bk, mau = "#131218", "#3a2350"; shoes(s, "boots", lambda p: lace_up(leather(p.X, p.Y, "#0e0d12", r=.26), p, "#6a4a86", .018, top_=.52), top=.98, sole_col="#0a0a0c", h=.030, ease=.005, stiff=14, outw=.002); trousers(s, lambda p: tint(wool(p.X, p.Y, "#1c1b22"), "#2c2a36", line(((p.X / .018) % 1 - .5) * .018, .0010)), [(0, 0), (2, 0)], top=.3, ease=((-.3, .003), (.2, .003)), hem=1.2, fold=.0015, stiff=10)
    upper(s, "shirt", lambda p: satin(p.X, p.Y, "#e8e4ee", r=.5), v=(.3, 1.4), arms=(0, 1.96), neck=(.02, .004, .08, 2), ease=.004, stiff=30, sleeve=[(0, .080), (1.2, .074), (1.7, .072), (1.96, .080)], fold=.005, layer=1)
    def cor(p): o = satin(p.X, p.Y, mau, r=.40); o = tint(o, "#8a6ab0", scroll(p.X, p.Y, .035) * .45); d = ((np.abs(p.ta) + 9) % 18 - 9) * .0022; o = seam(o, d, .0022, -.0018, .25); return tint(o, "#c9b0e0", line(p.f - .004, .0025))
    f = s.region(torso=(.08, .74), armhole=-.3); f = np.minimum(f, (np.interp(np.abs(s.P[:, 0]), [0, .06, .12], [.68, .75, .72]) - s.c["v"]) * s.T); s.wear("corset", cor, f, ease=.008, stiff=26, fold=0, layer=2, thick=.005); 
    for i in range(6): s.pin(f"busk{i}", (0, s.hip + (.16 + i * .085) * s.T, .25), (.018, .012, .006), G2(metal, "#b9bcc6"), px=(24, 16))
    upper(s, "tailcoat", lambda p: tint(wool(p.X, p.Y, bk), "#2a2338", 0 * p.f), v=(.24, 1.4), arms=(0, 1.72), neck=(.0, .0, .08, 2), ease=.015, stiff=50, front=[(.2, .100), (.5, .085), (.9, .085), (1.15, .085)], sleeve=[(0, .092), (.9, .082), (1.72, .074)], fold=.003, layer=3, thick=.005); s.skirt("tails", .30, .40, G_edge(G2(wool, bk), "#8a6ab0", .004), arcs=((104, 176), (184, 256)), flare=.055, folds=.006, waves=8, follow=.45, ease=.016, sway=1.5)
    s.neck_piece("high", [(.0, .0), (.020, .050), (.040, .085)], G_edge(G2(satin, mau, r=.4), "#c9b0e0", .004), gap=110, ease=.010, thick=.004, back=.25); s.jabot(G2(satin, "#f0ecf6", r=.5)); s.cape("cape", .74, lambda u, v, w, h: tint(satin(u * w, v * h, "#1a1626", r=.42), "#8a6ab0", line((1 - v) * h - .010, .003) + line(np.minimum(u, 1 - u) * w - .008, .003)), half=104, flare=.050, folds=.010, waves=8, round_=.10, sway=1.3)
    for q in "LR": hands(s, f"glove{q}", lambda p: leather(p.X, p.Y, "#15131a", r=.4), frm=1.96, sides=q, ease=.002)
# ==================== Lin: Baguazhang, keeper of a mountain school ====================
FROG = lambda c: (lambda u, v, w, h: tint(satin(u * w, v * h, c, r=.5), "#000000", line(v - .5, .10) * .3))
def frogs(s, x, vs, c):
    for i, v in enumerate(vs): s.pin(f"frog{i}", (x, s.hip + v * s.T, .25), (.075, .012, .007), FROG(c), px=(72, 16), round_=.9); s.pin(f"fk{i}", (x, s.hip + v * s.T, .25), (.016, .016, .012), FROG(c), px=(20, 20), round_=.95, dome=.4, out=.003)
@outfit("lin-1", "Pine Gate")
def l1(s):
    s.foot(); pine, gold = "#14463a", "#c9a24a"; shoes(s, "shoes", lambda p: cotton(p.X, p.Y, "#16171b"), top=1.86, sole_col="#e6dfcd", h=.014, outw=.003)
    trousers(s, plain(linen, "#1a2027"), [(0, .104), (.5, .108), (1, .102), (1.5, .096), (1.76, .070)], hem=1.80, fold=.008, stiff=70); 
    for q in "LR": s.wear(f"bind{q}", wrap("#b79c58", dirt=0), s.region(legs=(1.70, 1.93), sides=q), ease=.006, stiff=12, fold=0)
    def tu(p): o = satin(p.X, p.Y, pine, r=.52); o = tint(o, "#1d5a4a", scroll(p.X, p.Y, .07) * .6); return tint(o, gold, line(p.f - .006, .004) + line(p.f - .016, .0014))
    upper(s, "tunic", tu, v=(.05, 1.4), neck=(.0, .0, .07, 2), armhole=-.06, ease=.007, stiff=36, hang=.15, fold=.003); ge = G_edge(lambda u, v, w, h: tint(satin(u * w, v * h, pine, r=.52), "#1d5a4a", scroll(u * w, v * h, .07) * .6), gold, .008); s.skirt("panels", .12, .46, ge, arcs=((-60, 60), (120, 240)), flare=.055, folds=.006, waves=6, follow=.86, round_=.05)
    s.neck_piece("collar", [(0, 0), (.003, .034)], G_edge(G2(satin, pine, r=.52), gold, .004), gap=16, thick=.004); frogs(s, .0, (.99, .82, .65), gold); s.belt("sash", .24, .070, lambda u, v, w, h: tint(satin(u * w, v * h, "#1a2027", r=.5), gold, line(np.abs(v - .5) - .42, .03)), ease=.010, bulge=.004)
    for q in "LR": s.wear(f"brac{q}", lambda p: tint(leather(p.X, p.Y, "#1b1d20", r=.45), gold, line(p.f - .006, .003) + line(((p.t * 12) % 1 - .5) * .02, .0012) * .6), s.region(arms=(1.18, 1.94), sides=q), ease=.0045, stiff=10, fold=0, thick=.004)
@outfit("lin-2", "Morning Practice")
def l2(s):
    s.foot(); oat, ink = "#cfc6b0", "#3a4650"; shoes(s, "shoes", lambda p: tint(cotton(p.X, p.Y, "#26282c"), "#e6dfcd", line(p.f - .004, .003)), top=1.95, sole_col="#e6dfcd", h=.012, outw=.003)
    trousers(s, plain(linen, ink), [(0, .118), (.5, .126), (1, .130), (1.5, .134), (1.84, .140)], hem=1.84, fold=.013, stiff=100); upper(s, "shirt", lambda p: tint(linen(p.X, p.Y, oat), "#8f8a78", (nz(p.X * .4, p.Y, .05, 6) > 1.5) * above(.5 - p.v) * .35), v=(-.04, 1.4), arms=(0, 1.66), neck=(.0, .0, .07, 2), ease=.018, stiff=110, hang=.95, sleeve=[(0, .110), (.7, .118), (1.66, .138)], droop=.030, fold=.013, layer=2)
    s.skirt("hem", .04, .66, G2(linen, oat, .010), arcs=((-84, 84), (96, 264)), flare=.045, folds=.010, waves=9, follow=.8, ease=.018); s.neck_piece("collar", [(0, 0), (.003, .030)], G2(linen, oat, .004), gap=12, thick=.004); frogs(s, 0, (.98, .80, .62, .44, .26, .08), "#5a5346"); 
    for q in "LR": s.cuff(f"turn{q}", "arm", q, 1.60, .045, G2(linen, "#efe9da", .008), ease=.006, bulge=.003)
    s.beads("mala", [(-.05, 1.10, 1), (-.055, .78, 1), (0, .60, 1), (.055, .78, 1), (.05, 1.10, 1)], .0075, "#6b3a22", 46)
@outfit("lin-3", "Lantern Night")
def l3(s):
    s.foot(); red, gold = "#9c1c26", "#e0b85a"; shoes(s, "shoes", lambda p: tint(satin(p.X, p.Y, "#7d141d", r=.45), gold, scroll(p.X, p.Y, .03) * (p.z > .0) * .9 + line(p.f - .004, .003)), top=1.94, sole_col="#f0e6d0", h=.016, outw=.002)
    trousers(s, lambda p: tint(satin(p.X, p.Y, "#15151b", r=.45), gold, line(p.f - .008, .003)), [(0, .088), (.5, .086), (1, .076), (1.5, .068), (1.76, .068)], hem=1.76, fold=.004, top=.2); br = lambda X, Y: (lambda o, m, ve: tint(tint(o, "#c8404a", m * .55), gold, ve * m * .9))(satin(X, Y, red, r=.36), *leaves(X, Y, .10, 5))
    upper(s, "qipao", lambda p: tint(br(p.X, p.Y), gold, line(p.f - .005, .0035)), v=(.02, 1.4), arms=(0, .22), neck=(.0, .0, .07, 2), ease=.0055, stiff=22, fold=.0018); s.skirt("skirt", .12, .30, G_edge(lambda u, v, w, h: br(u * w, v * h), gold, .007), arcs=((-80, 80), (100, 260)), flare=.050, folds=.007, waves=8, follow=.88, calf=.4, rows=18, ease=.006, size=(1024, 480))
    s.neck_piece("collar", [(0, 0), (.002, .044)], G_edge(G2(satin, red, r=.36), gold, .004), gap=14, thick=.004, ease=.004); d = s.over([(.0, 1.04, 1), (.055, .92, 1), (.10, .82, 1)], off=.004, n=14); s.roll("piping", d, .0032, G2(satin, gold), s.last_w, size=(128, 16)); 
    for i, (x, v) in enumerate(((.0, 1.03), (.055, .92), (.10, .82))): s.pin(f"fr{i}", (x, s.hip + v * s.T, .25), (.050, .014, .008), FROG(gold), px=(48, 16), round_=.9, up=(.5, 1, 0))
    for q in "LR": s.cuff(f"jade{q}", "arm", q, 1.90, .016, G2(rubber, "#4fae86", r=.18), bulge=.004); s.wear(f"silk{q}", lambda p: tint(satin(p.X, p.Y, "#15151b", r=.45), gold, line(p.f - .006, .003)), s.region(arms=(1.20, 1.84), sides=q), ease=.003, stiff=8, fold=.001)
    s.strip("tassel", (.12, s.hip + .30 * s.T, .15), .22, .018, lambda u, v, w, h: tint(satin(u * w, v * h, red), gold, (v < .3) * 1.), sway=1.4, size=(24, 160)); s.pin("jadeP", (.12, s.hip + .30 * s.T, .15), (.036, .036, .010), lambda u, v, w, h: tint(rubber(u * w, v * h, "#4fae86", r=.18), "#15151b", (np.hypot(u - .5, v - .5) < .16) * .9), px=(48, 48), round_=.95)
@outfit("lin-4", "Stone Warden")
def l4(s):
    s.foot(); st, jade, red = "#77827f", "#2f6f5e", "#6e1f22"; sc = lambda p: scales(p.X, p.Y, st, .026, .024, r=.36); shoes(s, "boots", lambda p: tint(leather(p.X, p.Y, "#2a2622", r=.45), "#b7a062", line(p.f - .008, .005) + scroll(p.X, p.Y, .05) * above(p.y - .20) * .7), top=1.10, sole_col="#17140f", h=.028, ease=.007, stiff=26)
    trousers(s, plain(suede, "#33302c"), [(0, .106), (.5, .104), (1, .094)], hem=1.25, fold=.005, top=.3); upper(s, "robe", lambda p: tint(cotton(p.X, p.Y, red), "#b7a062", line(p.f - .008, .004)), v=(.1, 1.4), arms=(0, 1.5), neck=(.02, .0, .07, 1.5), ease=.006, stiff=40, sleeve=[(0, .088), (.8, .090), (1.45, .084), (1.5, .070)], fold=.005, layer=1); s.skirt("robeskirt", .22, .40, G_edge(G2(cotton, red), "#b7a062", .010), arcs=((30, 176), (184, 330)), flare=.10, folds=.012, waves=9, follow=.84)
    upper(s, "scale", gold_edge(sc, "#b7a062", .007), v=(.16, 1.4), neck=(.05, .02, .078, 1.8), armhole=-.06, ease=.014, stiff=50, fold=0, layer=2, thick=.006); s.skirt("tasset", .24, .62, G_edge(lambda u, v, w, h: scales(u * w, v * h, st, .026, .024, r=.36), "#b7a062", .008), arcs=((-26, 26), (40, 100), (260, 320)), flare=.050, folds=0, waves=1, follow=.88, thick=.007, ease=.020)
    mir = lambda u, v, w, h: (lambda o, r: tint([o[0] * (1 - .5 * line(r - .40, .03, .03) - .4 * line(r - .28, .015, .02))[:, None], *o[1:]], jade, (r < .20) * .9))(metal(u * w, v * h, "#cfd6d2", r=.16), np.hypot(u - .5, v - .5))
    s.pin("mirror", (0, s.hip + .60 * s.T, .3), (.125, .125, .014), mir, px=(128, 128), round_=.95, dome=.35, out=.002)
    s.pin("backmirror", (0, s.hip + .72 * s.T, -.3), (.15, .15, .014), mir, px=(128, 128), round_=.95, dome=.3)
    for q in "LR":
        plate(s, f"paul{q}", gold_edge(lambda p: (lambda k: [metal(p.X, p.Y, st, r=.34)[0] * (.6 + .5 * k)[:, None], .32 + .2 * (1 - k), np.ones_like(k), .004 * k])((p.t * 9) % 1), "#b7a062", .007), s.region(arms=(-.24, .58), sides=q), ease=.026, stiff=60); W1 = s.weights(s.jt[f"{q} UpperArm"][None], [f"{q} UpperArm"])[0]; sg = 1 if q == "L" else -1; b, _, W1 = s.at(s.jt[f"{q} UpperArm"] + np.array([sg * .050, .07, .070])); s.box(f"lion{q}", b - L2(np.array([[sg * .55, .35, .75]]))[0] * .006, (sg * .55, .35, .75), (0, 1, 0), (.080, .080, .034), lambda u, v, w, h: tint(tint(metal(u * w, v * h, "#b7a062", r=.3), "#2a2210", (np.hypot(np.abs(u - .5) - .17, v - .38) < .07) * 1. + line(np.hypot(u - .5, v - .55) - .22, .02, .02) * (v > .55)), "#2a2210", (np.cos(np.arctan2(v - .5, u - .5) * 16) > .5) * (np.hypot(u - .5, v - .5) > .36) * .6), W1, (96, 96), .8, .5)
        plate(s, f"bra{q}", gold_edge(sc, "#b7a062", .006), patch(s, "arm", q, 1.16, 1.90, 85, .062), ease=.011)
    s.belt("belt", .26, .066, lambda u, v, w, h: tint(leather(u * w, v * h, "#2a2622"), "#b7a062", (np.hypot(((u * w / .055) % 1 - .5) * .055, (v - .5) * h) < .018) * 1.), ease=.016, thick=.009); buckle(s, "#b7a062", (.080, .072, .014))
@outfit("lin-5", "Long Road")
def l5(s):
    s.foot(); moss, straw, dun = "#56603f", "#c2a566", "#8a7a5e"; shoes(s, "shoes", lambda p: mix(linen(p.X, p.Y, "#d8cfb8"), canvas(p.X, p.Y, "#9a7c45"), ((np.sin(p.z * 150 + p.ax * 60) > .3) & (p.y < .09)) * 1.), top=1.90, sole_col="#9a7c45", h=.016, outw=.006)
    trousers(s, plain(linen, "#4a4238"), [(0, .110), (.5, .114), (1, .100), (1.14, .080)], hem=1.18, fold=.009, stiff=80); 
    for q in "LR": s.wear(f"wrap{q}", wrap("#cbbd9c", .030), s.region(legs=(1.08, 1.95), sides=q), ease=.0045, stiff=10, fold=0); s.cuff(f"tie{q}", "leg", q, 1.16, .012, G2(cotton, "#7d2f22"), bulge=.004)
    upper(s, "robe", plain(linen, dun), v=(.12, 1.4), arms=(0, 1.82), neck=(.11, .0, .070, 1.0), ease=.011, stiff=70, hang=.4, sleeve=[(0, .094), (.9, .090), (1.5, .078), (1.82, .058)], fold=.010, layer=2); s.skirt("robehem", .20, .58, G2(linen, dun, .010), arcs=((-10, 176), (184, 350)), flare=.075, folds=.012, waves=11, follow=.84)
    for sg, off in ((1, .008), (-1, .004)): P = s.over([(-sg * .045, .40, 1), (sg * .012, .74, 1), (sg * .058, 1.06, 1), (sg * .062, 1.13, 0)], off=off, n=24); s.band(f"col{sg}", P, .032, G2(linen, "#5a4f3c"), s.last_w)
    rope = lambda u, v, w, h: tint(canvas(u * w, v * h, straw), "#7a6030", (np.sin((u * w / .014 + v) * 6.283) > .3) * .6)
    s.belt("rope", .26, .020, rope, ease=.012, bulge=.012, thick=.006); s.belt("rope2", .20, .020, rope, ease=.012, bulge=.012, thick=.006); s.strip("ropeend", (-.05, s.hip + .24 * s.T, .25), .26, .016, lambda u, v, w, h: rope(v, u, h, w), sway=1.2, size=(24, 160), thick=.012)
    s.pin("gourd", (.155, s.hip + .10 * s.T, .05), (.072, .120, .070), lambda u, v, w, h: tint(rubber(u * w, v * h, "#a8662c", r=.3), "#7d2f22", line(v - .36, .05) * 1.), px=(80, 128), round_=.95, dome=.6, only=("Pelvis", "L Thigh"))
    s.cape("cape", .62, lambda u, v, w, h: tint(tint(wool(u * w, v * h, moss), "#3a4229", line((1 - v) * h - .030, .010)), "#a9a06a", (np.abs(((v * h / .05) % 1) - .5) < .04) * .25), half=122, flare=.060, folds=.014, waves=9, round_=.05, sway=1.0, size=(1024, 512)); s.scarf(lambda u, v, w, h: tint(wool(u * w, v * h, "#7d2f22"), "#a54a36", (np.sin(u * 90) > .6) * .5), rad=.020, tails=.10, big=.006)
def ple_(p): o = linen(p.X, p.Y, "#f0e9d8"); k = (p.X * 60) % 1; o[0] = o[0] * (1 - .28 * np.exp(-(k / .14) ** 2))[:, None]; o[3] = o[3] + .0018 * np.minimum(k * 3, 1); return o
# ==================== Nadia: tahtib, Saqqara, sand ====================
@outfit("nadia-1", "Dune Guard")
def n1(s):
    s.foot(); lin_, red = "#d6c39a", "#a3231f"; shoes(s, "boots", lambda p: suede(p.X, p.Y, "#4a3222"), top=1.88, sole_col="#2a1c12", h=.016, outw=.004)
    trousers(s, plain(canvas, "#5a4330"), [(0, .104), (.5, .110), (1, .098), (1.45, .084), (1.55, .064)], hem=1.58, fold=.009, stiff=70)
    for q in "LR": s.wear(f"wrap{q}", wrap(lin_, .026), s.region(legs=(1.46, 1.94), sides=q), ease=.005, stiff=10, fold=0); s.wear(f"brac{q}", lambda p: tint(leather(p.X, p.Y, "#2f2018", r=.5), "#b98a3a", line(p.f - .006, .003) + (np.hypot((p.t * 6) % 1 - .5, p.a / 60 % 1 - .5) < .12) * 1.), s.region(arms=(1.12, 1.92), sides=q), ease=.005, stiff=12, fold=0, thick=.004)
    upper(s, "bandeau", wrap(lin_, .030, .55), v=(.44, 1.4), neck=(.085, .10, .075, 1.3), armhole=-.13, ease=.005, stiff=16, fold=.001, thick=.004)
    s.belt("sash", .20, .085, lambda u, v, w, h: tint(tint(wool(u * w, v * h, red), "#6b1210", (np.sin(v * 38 + 2 * np.sin(u * 44)) > .55) * .5), "#d9b253", line(np.abs(v - .5) - .43, .02)), ease=.009, bulge=.010, thick=.006); s.strip("fall", (.10, s.hip + .18 * s.T, .15), .44, .095, G_edge(G2(wool, red), "#d9b253", .007), sway=1.1); s.pin("disc", (.07, s.hip + .20 * s.T, .2), (.050, .050, .012), lambda u, v, w, h: tint(metal(u * w, v * h, "#c99a3e", r=.3), "#5a3a12", line(np.hypot(u - .5, v - .5) - .3, .03, .02)), px=(56, 56), round_=.95, dome=.4)
    for x in (.0,): s.neck_piece("cord", [(.0, .0), (.003, .003), (.0, .006)], G2(leather, "#2f2018"), drop=.020, tilt=.6, ease=.004, size=(256, 12)); s.pin("ankh", (0, s.hip + 1.00 * s.T, .2), (.024, .038, .007), G2(metal, "#c99a3e", r=.3), px=(32, 48), dome=.3)
@outfit("nadia-2", "Excavation")
def n2(s):
    s.foot(); shoes(s, "boots", boot_paint("#8a5a32", laces="#d8c9a0"), top=1.52, sole_col="#3a2616", h=.030, ease=.006)
    for q in "LR": s.wear(f"sock{q}", lambda p: knit(p.X, p.Y, "#d9cfb6", .007), s.region(legs=(1.30, 1.6), sides=q), ease=.007, stiff=10, fold=.003, layer=1); s.cuff(f"slouch{q}", "leg", q, 1.33, .030, G2(knit, "#d9cfb6", rib=.007), ease=.002, bulge=.007)
    trousers(s, lambda p: stitch(seam(canvas(p.X, p.Y, "#a08a5c"), side(p)), side(p), p.Y, "#d8c79a", at=.005), [(0, .104), (.42, .118)], hem=.46, fold=.006, top=.28, stiff=50); 
    for q in "LR": pad(s, f"pk{q}", "leg", q, .28, 92, (.090, .095, .020), lambda u, v, w, h: seam(canvas(u * w, v * h, "#96804f"), (v - .30) * h), px=(72, 80), dome=.12)
    def sh(p): o = cotton(p.X, p.Y, "#c8b98f"); o = tint(o, "#a8966a", (np.clip(nz(p.X, p.Y, .06, 4) - 1.0, 0, 1)) * .6); po = p.trunk & ~p.back & (np.abs(p.ax - .078) < .034) & (np.abs(p.v - .82) < .075); e = np.minimum(.034 - np.abs(p.ax - .078), (.075 - np.abs(p.v - .82)) * s.T); return seam(o, np.where(po | (e > -.01), e, 9))
    upper(s, "shirt", sh, v=(.36, 1.4), arms=(0, 1.02), neck=(.085, .004, .075, 1.1), ease=.011, stiff=60, hang=.35, sleeve=[(0, .092), (1.02, .088)], fold=.008, layer=2); s.neck_piece("collar", [(.0, .0), (.006, .030), (.030, .018), (.044, -.008)], G2(cotton, "#c8b98f", .005), gap=70, ease=.008, tips=.024)
    for q in "LR": s.cuff(f"roll{q}", "arm", q, .98, .040, G2(cotton, "#b8a97f", .007), ease=.007, bulge=.006, thick=.007)
    s.pin("knot", (0, s.hip + .40 * s.T, .25), (.060, .044, .034), G2(cotton, "#c8b98f"), dome=.5, round_=.7); W2 = s.weights(np.array([[0, s.hip + .4 * s.T, .1]]), ["Spine1", "Spine"])[0]
    for x in (-.03, .03): s.strip(f"tie{x}", (x, s.hip + .39 * s.T, .25), .11, .042, G2(cotton, "#c8b98f", .004), W=W2, dirs=(x * 8, -1, 0), sway=.4, taper=.6)
    s.belt("belt", .23, .038, G2(leather, "#5a3318", .005), ease=.007, thick=.005); buckle(s, "#b8a06a", (.046, .038, .008)); P = s.over([(.155, .20, 1), (.06, .62, 1), (-.045, 1.04, 1), (-.055, 1.11, 0), (.0, .80, -1), (.14, .22, -1)], off=.006); s.roll("satchelstrap", P, .011, G2(leather, "#5a3318"), s.last_w, size=(512, 24)); s.pin("satchel", (.19, s.hip + .02 * s.T, -.03), (.17, .15, .060), lambda u, v, w, h: tint(seam(leather(u * w, v * h, "#7a4a26", r=.5, worn=.8), (v - .55 + .10 * np.cos((u - .5) * 6)) * h, .002), "#c9a55a", (np.hypot((u - .5) * w, (v - .56) * h) < .010) * 1.), px=(160, 144), dome=.10, only=("Pelvis", "L Thigh"))
    s.scarf(lambda u, v, w, h: tint(cotton(u * w, v * h, "#b5532e"), "#f0dfb8", (np.abs(((u * w / .03) % 1) - .5) < .10) * .7), rad=.012, tails=.10, big=.003); hands(s, "gloveL", lambda p: suede(p.X, p.Y, "#7a5a36"), frm=1.88, sides="L"); s.cuff("watch", "arm", "R", 1.92, .016, G2(leather, "#2a1a10"))
@outfit("nadia-3", "Desert Rider")
def n3(s):
    s.foot(); ind, sand, thread = "#23365c", "#cdb68a", "#d9a545"; shoes(s, "boots", lambda p: tint(leather(p.X, p.Y, "#6b3a1f", r=.36), thread, line(p.f - .010, .004) + scroll(p.X, p.Y, .05) * above(p.y - .24) * .5), top=1.02, sole_col="#2a170c", h=.026, ease=.008, stiff=26)
    trousers(s, plain(linen, sand), [(0, .124), (.4, .140), (.8, .120), (1.0, .084)], hem=1.2, fold=.013, stiff=100, top=.28); upper(s, "shirt", lambda p: linen(p.X, p.Y, "#efe5cc"), v=(.2, 1.4), arms=(0, 1.80), neck=(.09, .0, .070, 1.1), ease=.008, stiff=50, sleeve=[(0, .086), (.9, .092), (1.6, .086), (1.80, .050)], fold=.008, layer=1)
    def co(X, Y, e): o = wool(X, Y, ind); return tint(o, thread, np.clip(line(e - .006, .003) + line(e - .030, .0016) + scroll(X, Y, .024) * above(.027 - e) * above(e - .010), 0, 1))
    upper(s, "coat", lambda p: co(p.X, p.Y, np.where(p.v < .2, 9, p.f)), v=(.05, 1.4), neck=(.0, .0, .08, 2), armhole=.10, arms=(0, .10), ease=.016, stiff=70, hang=.25, front=[(0, .070), (.5, .060), (.9, .062), (1.15, .075)], fold=.004, layer=3, thick=.005); s.skirt("tails", .14, .26, lambda u, v, w, h: co(u * w, v * h, np.minimum(np.minimum(u, 1 - u) * w, (1 - v) * h)), arcs=((36, 176), (184, 324)), flare=.13, folds=.016, waves=10, follow=.86, calf=.30, rows=20, size=(1024, 512), sway=1.4, ease=.030, veil=.17)
    s.belt("belt", .26, .060, lambda u, v, w, h: tint(leather(u * w, v * h, "#6b3a1f", r=.42), "#d9a545", (np.hypot(((u * w / .035) % 1 - .5) * .035, (v - .5) * h) < .008) * 1.), ease=.006, thick=.007, part="hips"); buckle(s, "#d9a545", (.066, .060, .010)); s.cowl(lambda u, v, w, h: tint(linen(u * w, v * h, "#c9793a"), "#8f4a1e", (np.sin(v * 26 + 1.5 * np.sin(u * 30)) > .6) * .45))
    for q in "LR": s.wear(f"brac{q}", lambda p: tint(leather(p.X, p.Y, "#6b3a1f", r=.42), "#d9a545", line(p.f - .006, .003) + scroll(p.X, p.Y, .03) * .7), s.region(arms=(1.36, 1.92), sides=q), ease=.008, stiff=16, fold=0, thick=.004, layer=2)
@outfit("nadia-4", "Gilded")
def n4(s):
    s.foot(); gold, laz, car = "#d9a83e", "#1f4f8f", "#b5432a"; shoes(s, "sandals", lambda p: mix(leather(p.X, p.Y, "#7a4a22", r=.4), metal(p.X, p.Y, gold, r=.3), ((np.abs(p.ax - .13) < .010) | (np.abs(p.y - .075) < .008) | (np.sin(p.y * 90) > .75)) * 1.), top=1.60, sole_col="#5a3416", h=.016, outw=.004)
    trousers(s, lambda p: linen(p.X, p.Y, "#efe8d6"), [(0, 0), (.3, 0)], top=.24, hem=.28, ease=((-.3, .0025), (.2, .0025)), fold=0, stiff=8); ple = lambda u, v, w, h, n=34: (lambda o, k: [o[0] * (1 - .30 * np.exp(-(k / .12) ** 2))[:, None], o[1], o[2], o[3] + .0022 * np.minimum(k * 3, 1)])(linen(u * w, v * h, "#f0e9d8"), (u * n * w) % 1)
    s.skirt("shendyt", .22, .54, G_edge(lambda u, v, w, h: ple(u, v, w, h), gold, .009, ("v",)), arcs=((16, 344),), flare=.075, folds=.008, waves=22, follow=.84, size=(1024, 300)); bars = lambda y: np.array([hexc(c) for c in (gold, laz, gold, car, gold, "#2f8f7a")])[np.floor(y * 14).astype(int) % 6]
    s.skirt("apron", .24, .40, lambda u, v, w, h: (lambda o: [bars(v), np.full_like(u, .4), np.full_like(u, .75), .0012 * np.abs(np.sin(v * 44))])(0), arcs=((-15, 15),), flare=.050, folds=0, waves=1, follow=.85, size=(2400, 256), ease=.014, thick=.005); 
    upper(s, "bodice", lambda p: tint(ple_(p), gold, line(p.f - .006, .005)), v=(.40, 1.4), neck=(.10, .16, .080, 1.4), armhole=-.13, ease=.005, stiff=16, fold=.001); s.belt("belt", .24, .060, lambda u, v, w, h: tint(tint(metal(u * w, v * h, gold, r=.28), laz, (np.abs(((u * w / .05) % 1) - .5) < .22) * (np.abs(v - .5) < .26)), car, (np.abs(((u * w / .05) % 1) - .5) < .08) * (np.abs(v - .5) < .12)), ease=.009, thick=.007); buckle(s, gold, (.090, .066, .012), dark=laz)
    s.usekh(gold, laz, car)
    for q in "LR": s.wear(f"cuffs{q}", lambda p: tint(tint(metal(p.X, p.Y, gold, r=.26), laz, line(p.f - .022, .006)), car, line(p.f - .036, .003)), s.region(arms=(1.42, 1.94), sides=q), ease=.004, stiff=10, fold=0, thick=.004); s.cuff(f"arm{q}", "arm", q, .46, .028, lambda u, v, w, h: tint(metal(u * w, v * h, gold, r=.26), laz, line(v - .5, .14)), bulge=.003); s.cuff(f"ank{q}", "leg", q, 1.62, .030, lambda u, v, w, h: tint(metal(u * w, v * h, gold, r=.26), laz, line(v - .5, .14)), bulge=.003)
@outfit("nadia-5", "Cairo Nights")
def n5(s):
    s.foot(); shoes(s, "boots", lambda p: lace_up(leather(p.X, p.Y, "#17151a", r=.30), p, "#c9a24a", top_=.32), top=1.42, sole_col="#17151a", h=.046, outw=.006, ease=.007); trousers(s, lambda p: stitch(seam(denim(p.X, p.Y, "#5c7fae", .6), side(p)), side(p), p.Y, "#d8a24a", at=.005), [(0, .098), (.5, .094), (1, .082), (1.30, .074), (1.46, .080)], hem=1.48, fold=.006, top=.40)
    for q in "LR": s.cuff(f"turn{q}", "leg", q, 1.45, .030, G2(denim, "#a9bfd8"), ease=.005, bulge=.003, thick=.006)
    upper(s, "tank", lambda p: knit(p.X, p.Y, "#e9e0cd", .006), v=(.3, 1.4), neck=(.085, .06, .075, 1.8), armhole=-.12, ease=.0035, stiff=12, fold=.0012, layer=1)
    def lj(p): o = leather(p.X, p.Y, "#7d1f1c", r=.34, worn=.35); o = seam(o, np.where(p.trunk & p.back, (p.v - .84) * s.T, 9)); o = tint(o, "#c9a24a", line(p.f - .005, .0025) * p.trunk * ~p.back + (p.trunk * (np.hypot(((p.X / .022) % 1 - .5) * .022, (p.v - 1.02) * s.T) < .0035) * p.back)); return mix(o, quilt(p.X, p.Y, "#7d1f1c", .9, .022, False, base=leather, r=.34), (p.arm * (p.t < .42)) * 1.)
    upper(s, "jacket", lj, v=(.42, 1.4), arms=(0, 1.86), neck=(.0, .0, .08, 2), ease=.014, stiff=60, hang=.2, front=[(.4, .070), (.8, .060), (1.0, .068), (1.15, .078)], sleeve=[(0, .092), (.9, .084), (1.86, .062)], fold=.006, layer=3, thick=.005); s.neck_piece("collar", [(.0, .0), (.010, .030), (.036, .022), (.060, -.012)], G2(leather, "#7d1f1c", .006, r=.34), gap=78, ease=.010, tips=.040, thick=.005)
    s.belt("belt", .38, .038, lambda u, v, w, h: tint(leather(u * w, v * h, "#17151a"), "#c9a24a", (np.hypot(((u * w / .03) % 1 - .5) * .03, (v - .5) * h) < .006) * 1.), ease=.006, thick=.005, part="trunk"); buckle(s, "#c9a24a", (.055, .042, .009)); s.neck_piece("chain", [(.0, .0), (.003, .003), (.0, .006)], G2(metal, "#e0b85a", r=.2), drop=.030, tilt=.65, ease=.005, size=(256, 12)); s.pin("eye", (0, s.hip + .96 * s.T, .2), (.036, .024, .007), lambda u, v, w, h: tint(metal(u * w, v * h, "#e0b85a", r=.2), "#1f4f8f", (np.hypot((u - .5) * 1.5, v - .5) < .22) * 1.), px=(48, 32), dome=.3)
    for i in range(3): s.cuff(f"bg{i}", "arm", "L", 1.90 + i * .035, .006, G2(metal, "#e0b85a", r=.2), ease=.004)
if __name__ == "__main__":
    import time; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); ids = sys.argv[2:] or list(W)
    for key in ids: t = time.time(); s = Outfit(key.split("-")[0]); W[key][1](s); print(key, W[key][0], s.build(f"{OUT}/{key}"), round(time.time() - t, 1), "s", flush=True)
