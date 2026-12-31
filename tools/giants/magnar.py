"""Magnar, the Earth Destroyer: a sculpted body broken into fitted boulders, with lava in the gaps."""
from lib import *
import feather; S = 2048; SC = 1.24; b = Body("magnar"); h, d = b.mesh["head"], b.mesh["body"]
# a slab of a face: a ledge for a brow, no softness anywhere, a jaw as wide as the skull
push(h, b, [(.028, 1.727, .118, .036, .012, .05, (0, -.004, .019)), (0, 1.722, .13, .020, .014, .05, (0, -.003, .011)), (.060, 1.682, .085, .022, .016, .04, (.010, 0, .010)), (.052, 1.645, .09, .018, .016, .035, (-.006, 0, -.008)), (.068, 1.612, .045, .026, .028, .05, (.021, -.006, .004)), (0, 1.588, .125, .034, .022, .05, (0, -.007, .015)), (.030, 1.588, .112, .018, .020, .05, (.011, -.004, .008)), (0, 1.690, .150, .015, .020, .03, (0, 0, -.006)), (.017, 1.676, .135, .012, .010, .03, (.007, 0, .001)), (.050, 1.79, .05, .035, .035, .08, (.006, .002, .004)), (0, 1.62, .13, .05, .05, .05, (0, 0, .006))], SC)
grow_head(h, b, .13, SC, 1.25)
pull(h, b, dict(BrowDownLeft=1.1, BrowDownRight=1.1, NoseSneerLeft=.7, NoseSneerRight=.7, EyeSquintLeft=.5, EyeSquintRight=.5, MouthFrownLeft=.7, MouthFrownRight=.7, MouthPressLeft=.4, MouthPressRight=.4, JawForward=.8))
edge_ = seal(h, d); u = union(h, d); nh = len(h.P); P = u.P.copy(); V0 = P[u.first]; ey = np.r_[eyes(b, h), np.zeros(len(d.P), bool)]; inn = np.r_[(h.UV[:, 1] > .60) & (h.P[:, 1] / SC > 1.585), np.zeros(len(d.P), bool)] | ey; fixed = np.zeros(u.nw, bool); fixed[u.weld[inn]] = True
hd0 = np.zeros(u.nw); hd0[u.weld[:len(h.P)]] = 1; fz = hd0 * sm(V0[:, 1], b.J['Neck'][1] + .02, b.J['Neck'][1] + .10); smooth_ = u.smooth(V0, 10) * (1 - fz[:, None]) + u.smooth(V0, 1) * fz[:, None]; smooth_ = np.where(fixed[:, None], V0, smooth_); wh = lambda names: np.bincount(u.weld, u.W[:, [k for k, a in enumerate(b.jn) if any(x in a for x in names)]].sum(1), u.nw) / np.bincount(u.weld, minlength=u.nw)
hand, finger, fore, foot, headw = wh(["Hand"]), wh(["Finger"]), wh(["Forearm"]), wh(["Foot", "Toe"]), np.zeros(u.nw); headw[u.weld[:nh]] = 1; y = V0[:, 1] / SC; eyeC = np.array([b.J["LEye"], b.J["REye"]]); de = np.linalg.norm(V0[:, None] - eyeC[None], axis=2).min(1); lip = np.array([0, 1.638, .118]) * SC; hk = b.J["Head"]
lipc = h.P[(np.abs(h.UV[:, 0] - .5) < .03) & (np.abs(h.UV[:, 1] - .405) < .012)].mean(0); dl = np.sqrt((V0[:, 0] / 1.7) ** 2 + (V0[:, 1] - lipc[1]) ** 2 + ((V0[:, 2] - lipc[2]) / 1.5) ** 2); face = headw * sm(V0[:, 1], b.J["Neck"][1] + .02, b.J["Neck"][1] + .09)
GLASS, WOOD = FIT == "2", FIT == "3"
if FIT:      # obsidian burns violet, the old forest glows green
    save_ = save
    def save(n, im, *a):
        if n.endswith("_e"): B, G_, R_ = np.moveaxis(np.asarray(im), 2, 0); im = np.dstack([.95 * R_, .34 * G_, .60 * R_]) if GLASS else np.dstack([.22 * G_, .82 * R_ * (.55 + .45 * G_), .50 * G_])
        save_(n, im, *a)
# the stones: large on the trunk, small on the hands; in the face they follow the bones
sp = np.full(u.nw, .185); limb = np.clip(wh(["UpperArm", "Forearm", "Calf"]) * 1.2, 0, 1); sp = sp * (1 - limb) + .145 * limb; sp = np.where(foot > .5, .10, sp); sp = np.where(hand > .5, .085, sp); sp = np.where(finger > .4, .052, sp); sp = np.where(face > .3, .075, sp); ok = ~fixed & (face < .5)
sp = sp * (1.28 if GLASS else 1); seeds = scatter(smooth_[ok], sp[ok], 23 if GLASS else 11); fs = np.array([(.034, 1.733, .128), (.071, 1.728, .075), (0, 1.775, .115), (.048, 1.785, .085), (0, 1.700, .145), (.062, 1.672, .092), (.024, 1.655, .125), (0, 1.590, .130), (.045, 1.600, .100), (.082, 1.630, .035), (.086, 1.700, .015), (0, 1.835, .04), (.055, 1.825, -.01), (.03, 1.80, -.09), (.075, 1.735, -.06), (.03, 1.69, -.10)]); fs = np.concatenate([fs, fs[fs[:, 0] > 0] * [-1, 1, 1]]) * SC; fs = fs + (fs - (hk + [0, 0, .02])) * [.20, .15, .15]
seeds = np.concatenate([seeds, fs]); r = np.random.default_rng(4); n_ = len(seeds); tilt = r.normal(0, .34 if GLASS else .17, (n_, 3)); lift = r.uniform(-.35, .6, n_); isf = np.arange(n_) >= n_ - len(fs); tilt[isf] *= .5; lift[isf] *= .5
def field(p, big, f_):
    """Which stone, how far from its edge, and how far it stands out (0..1.3)."""
    w = p + np.stack([noise(p, 11, 1), noise(p, 11, 2), noise(p, 11, 3)], -1) * (.020 - .013 * f_)[:, None]; i, e = cells(w, seeds); q = p - seeds[i]; soft = (.0042 + .006 * big) if GLASS else .010 + .018 * big; rise = 1 - np.exp(-(e / soft) ** 1.25); top = rise * (1 + lift[i] * .55 + (q * tilt[i]).sum(1) / (.055 + .05 * big)); return i, e, top
big = np.clip((sp - .05) / .13, 0, 1); i, e, top = field(smooth_, big, face); amp = (.006 + .034 * big) * (1 - .38 * face) * np.where(finger > .4, .55, 1); amp = amp * np.where(headw > 0, sm(de, .022, .052) * sm(dl, .020, .060), 1) * ~fixed; N0 = np.zeros((u.nw, 3)); u.P = smooth_[u.weld]; N0[u.weld] = u.normals(); Nn = u.smooth(N0, 3); Nn = L2(Nn); V = smooth_ + Nn * ((top - .30) * amp)[:, None]; V = np.where(fixed[:, None], V0, V); V[:, 1] = np.maximum(V[:, 1], .004); u.P = V[u.weld]; u.normals(); split(u, h, d); close(h, d, edge_)
# ---------- pictures ----------
def paint(m, part, offs):
    ch = np.c_[smooth_[u.weld[offs:offs + len(m.P)]], big[u.weld[offs:offs + len(m.P)]], face[u.weld[offs:offs + len(m.P)]], de[u.weld[offs:offs + len(m.P)]], dl[u.weld[offs:offs + len(m.P)]], (hand + finger + .55 * fore)[u.weld[offs:offs + len(m.P)]], inn[offs:offs + len(m.P)], ey[offs:offs + len(m.P)]]; px, mk = raster(m.UV % 1, ch, m.F, S); on = mk > 0; p = px[on][:, :3].astype(float); bg, fc, de_, dl_, hd_, in_, ey_ = px[on][:, 3:].T
    i, e, top = field(p, bg, fc); g1 = fbm(p, 9, 4, 3); g2 = fbm(p, 45, 4, 9); g3 = noise(p, 260, 5) * .6 + noise(p, 520, 6) * .4; rid = fbm(p, 16, 4, 21, True); i2, e2 = cells(p + .006 * noise(p, 60, 8)[:, None], sub); chip = np.exp(-(e2 / .0016) ** 2) * sm(noise(p, 7, 31), -.1, .35)
    tone = .30 + .10 * r2[i] + .085 * g1 + .11 * g2 + .06 * g3; hue = r3[i] + .5 * g1; col = np.stack([tone * (.80 - .06 * hue), tone * (.90 - .01 * hue), tone * (1.0 + .10 * hue)], -1); worn = np.exp(-((e - .012) / .008) ** 2) * sm(g2, -.2, .4); col = col * (1 + .55 * worn)[:, None]; col = col * (1 - .62 * chip)[:, None] * (.40 + .60 * sm(e, .001, .020))[:, None]
    calm_ = np.where(m is h, sm(de_, .012, .040) * sm(dl_, .012, .045), 1.) if m is h else np.ones(len(p)); heat = np.clip(.62 + 1.0 * noise(p, 3.1, 41) + .5 * noise(p, 9, 44) + .55 * hd_ + .30 * np.exp(-((p[:, 1] / SC - 1.36) / .22) ** 2) - .35 * sm(-p[:, 1], -.75, -.2) + .22 * fc, 0, 1.25); w = (.0042 + .0085 * bg + .006 * np.clip(hd_, 0, 1)) * (1 - .30 * fc) * (.55 + .75 * heat) * (1 + .5 * noise(p, 30, 51)); hot = np.clip(1 - e / np.maximum(w, 1e-4), 0, 1) * sm(heat, .12, .55) * calm_; vein = np.exp(-(e2 / .0011) ** 2) * sm(noise(p, 6, 61) + .5 * np.clip(hd_, 0, 1), .18, .5) * calm_ * .8; hot = np.maximum(hot, vein); glow = np.exp(-e / (w * 1.7 + .002)) * sm(heat, .2, .8) * calm_
    lava = lambda t: np.stack([np.interp(t, [0, .3, .62, 1], [.0, .008, .05, .42]), np.interp(t, [0, .3, .62, 1], [.0, .11, .44, .90]), np.interp(t, [0, .3, .62, 1], [.0, .78, 1, 1])], -1); fl = np.clip(hot * (.78 + .5 * fbm(p, 55, 3, 71)), 0, 1); em = lava(fl) * (hot > 0)[:, None] + np.array([.004, .030, .16]) * (glow * .8)[:, None]; col = col * (1 - .85 * np.clip(hot * 2, 0, 1))[:, None] * (1 - .35 * np.clip(glow, 0, 1))[:, None]
    rough = np.clip(.86 + .10 * g2 - .12 * worn, .5, 1); ht = (.55 * (1 - np.exp(-(e / .007) ** 1.2)) * .006 + .0034 * g2 + .0016 * g3 + .0030 * rid - .0040 * chip) * np.where(m is h, .35 + .65 * calm_, 1)
    if GLASS: fr_ = np.abs(np.sin(e * 520 + 3 * g1)) * sm(e, .004, .05); col = np.stack([.050 + .040 * fr_, .030 + .016 * fr_, .036 + .026 * fr_], -1) * (1 + .5 * r2[i])[:, None] + (.16 * worn)[:, None]; rough = np.clip(.13 + .10 * np.abs(g2) + .25 * chip, .08, .6); ht = ht * .18 + .0006 * fr_
    if WOOD: mo = sm(fbm(p, 6, 3, 81) + .55 * fbm(p, 32, 3, 82) + .35 * sm(p[:, 1] / SC, .9, 1.6), .02, .42) * (1 - np.clip(hot * 2, 0, 1)) * calm_; bl = .5 + .5 * noise(p, 300, 83); col = col * np.array([.62, .82, .95]) * 1.05; col = col * (1 - mo)[:, None] + np.stack([.030 + .030 * bl, .15 + .15 * bl, .085 + .085 * bl], -1) * (1 + .35 * g2)[:, None] * mo[:, None]; rough = np.clip(rough + .1 * mo, 0, 1); ht = ht + .0050 * mo * (.6 + .4 * bl)
    if m is h:      # two coals for eyes, and a throat full of fire
        k = in_ > .5; col[k] = np.array([.05, .06, .075]) * (1 + .6 * g2[k])[:, None]; em[k] = np.array([.01, .10, .55]) * (.5 + .5 * np.clip(g2[k] + .3, 0, 1))[:, None]; rough[k] = .7; ht[k] *= .3; k = ey_ > .5; uvp = np.argwhere(on)[k][:, ::-1] / S; rr = np.hypot(uvp[:, 0] - .2634, uvp[:, 1] - .9329); t = np.clip(1 - rr / .034, 0, 1); em[k] = lava(np.clip(.30 + .62 * t ** .9, 0, .86)); col[k] = .02
        s_ = (de_ < .035) & (in_ < .5); em[s_] += np.array([.006, .10, .62]) * np.exp(-(de_[s_] / .022) ** 2)[:, None]
    full = lambda a: (lambda z: (z.__setitem__(on, a), z)[1])(np.zeros((S, S) + a.shape[1:], np.float32)); pic = lambda a: fill(full(a.astype(np.float32)), on.astype(np.float32))
    Pm = full(p.astype(np.float32)); save(f"magnar_{part}", pic(col)); save(f"magnar_{part}_e", pic(em), 1024 if part == "head" else 2048); save(f"magnar_{part}_orm", orm(pic(rough)), 1024); save(f"magnar_{part}_n", normal_of(full(ht.astype(np.float32)), Pm, on.astype(np.float32)))
r2, r3 = r.uniform(-1, 1, n_), r.uniform(-1, 1, n_); sub = scatter(smooth_[~fixed], .050, 13)
paint(h, "head", 0); paint(d, "body", nh)
# ---------- loose boulders on shoulders, back, arms and knees ----------
A = 1024; atlas = {k: np.zeros((A, A) + s_, np.float32) for k, s_ in (("c", (3,)), ("e", (3,)), ("r", ()), ("h", ()), ("p", (3,)))}; kinds = []
for q in range(8):
    rq = np.random.default_rng(90 + q); pl = L2(rq.normal(0, 1, (15, 3))); ds = rq.uniform(.62, 1.0, 15)
    def rad(D, pl=pl, ds=ds): c = np.maximum(D @ pl.T, 1e-3); t = ds / c; m = t.min(1); return -np.log(np.exp(-(t - m[:, None]) * 26).sum(1)) / 26 + m
    kinds.append(rad); cx, cy = q % 2, q // 2; X, Y = np.meshgrid((np.arange(512) + .5) / 512, (np.arange(256) + .5) / 256); th, ph = Y * np.pi, X * 2 * np.pi; D = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], -1).reshape(-1, 3); R_ = np.minimum(rad(D), 1.25); p = D * R_[:, None] * .11 + q; t2 = np.sort(ds / np.maximum(D @ pl.T, 1e-3), 1); edge = t2[:, 1] - t2[:, 0]; g1, g2, g3 = fbm(p, 9, 4, 3), fbm(p, 45, 4, 9), noise(p, 260, 5); sd = scatter(p[::37], .05, 3); i2, e2 = cells(p, sd); chip = np.exp(-(e2 / .0018) ** 2) * sm(noise(p, 8, 31), -.05, .3)
    tone = .29 + .04 * rq.normal() + .08 * g1 + .11 * g2 + .06 * g3; col = np.stack([tone * .82, tone * .91, tone * 1.02], -1) * (1 + .7 * np.exp(-(edge / .05) ** 2) * sm(g2, -.3, .3))[:, None] * (1 - .6 * chip)[:, None]; low = sm(-D[:, 1], .55, .95); em = np.array([.01, .16, .85]) * (low * np.clip(.4 + g2, 0, 1) + chip * sm(noise(p, 6, 61), .05, .4))[:, None]; mo = sm(D[:, 1] + .5 * g1 + .4 * g2, .05, .55) if WOOD else 0 * edge; bl = .5 + .5 * noise(p, 200, 83)
    if GLASS: st = np.abs(np.sin(D[:, 1] * 30 + 4 * g1)); col = np.stack([.060 + .05 * st, .034 + .02 * st, .044 + .03 * st], -1) + (.22 * np.exp(-(edge / .03) ** 2))[:, None]; em = np.array([.01, .16, .85]) * (.55 * sm(-D[:, 1], .1, .9) + .25 * np.exp(-(edge / .02) ** 2))[:, None]
    if WOOD: col = col * np.array([.62, .82, .95]) * 1.05 * (1 - mo)[:, None] + np.stack([.030 + .030 * bl, .15 + .15 * bl, .085 + .085 * bl], -1) * mo[:, None]
    z = (slice(cy * 256, cy * 256 + 256), slice(cx * 512, cx * 512 + 512)); atlas["c"][z] = col.reshape(256, 512, 3); atlas["e"][z] = em.reshape(256, 512, 3); atlas["r"][z] = np.clip(.14 + .1 * np.abs(g2) if GLASS else .88 + .1 * g2, 0, 1).reshape(256, 512); atlas["h"][z] = ((.0036 * g2 + .0016 * g3 - .004 * chip) * (.12 if GLASS else 1)).reshape(256, 512); atlas["p"][z] = p.reshape(256, 512, 3)
save("magnar_gear", atlas["c"]); save("magnar_gear_e", atlas["e"], 512); save("magnar_gear_orm", orm(atlas["r"]), 512); hv = np.ones((A, A), np.float32); du = np.gradient(atlas["h"], axis=1) / .0013; dv = np.gradient(atlas["h"], axis=0) / .0013; nn = np.dstack([np.ones_like(du), np.clip(dv, -1, 1), np.clip(-du, -1, 1)]); save("magnar_gear_n", nn / np.linalg.norm(nn, axis=2, keepdims=True) * .5 + .5)
t3 = cKDTree(d.P); parts = []
def rock(c, size, bone=None, q=0, seed=0, lv=2, out=.25):
    """A boulder half sunk into the place nearest to c."""
    ix = t3.query(c, k=12)[1]; pt, nr = d.P[ix].mean(0), L2(d.N[ix].mean(0)); w = d.W[ix].mean(0)
    if bone: w = np.zeros(len(b.jn)); w[b.jn.index(bone)] = 1
    D, F = sphere(lv); rq = np.random.default_rng(seed); Rm = np.linalg.qr(rq.normal(0, 1, (3, 3)))[0]; Rm *= np.sign(np.linalg.det(Rm)); up = nr; ax_ = L2(np.cross(up, [.3, .2, 1])); B_ = np.stack([ax_, up, np.cross(ax_, up)], 1); a = rq.uniform(0, 6.28); Ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); rr = np.minimum(kinds[q](D), 1.25); L = D * rr[:, None] * np.array(size); Pw = pt + nr * size[1] * out + L @ (B_ @ Ry).T; cx, cy = q % 2, q // 2; ph = np.arctan2(D[:, 2], D[:, 0]) / (2 * np.pi) % 1; th = np.arccos(np.clip(D[:, 1], -1, 1)) / np.pi
    f = F.copy(); extra, base = [], len(Pw); ph2 = list(ph); th2 = list(th); src = list(range(base)); memo = {}      # the seam of the picture: points on it exist twice
    for t in range(len(f)):
        pp = ph[f[t]]
        if pp.max() - pp.min() > .5:
            for k in range(3):
                if ph[f[t, k]] < .5:
                    v = f[t, k]
                    if v not in memo: memo[v] = len(ph2); ph2.append(ph[v] + 1); th2.append(th[v]); src.append(v)
                    f[t, k] = memo[v]
    src = np.array(src); uv = np.c_[(cx + np.clip(np.array(ph2), .004, .996)) * .5, (cy + np.clip(np.array(th2), .01, .99)) * .25]; m = Mesh("gear", Pw[src], None, uv, np.repeat(w[None], len(src), 0), f); m.normals(); s_ = np.sign(((m.P - m.P.mean(0)) * m.N).sum(1).mean())
    if s_ < 0: m.F = m.F[:, ::-1]; m.N = -m.N
    parts.append(m)
J = b.J; mid = lambda a, c, t: J[a] * (1 - t) + J[c] * t; n = 0
if GLASS:      # no boulders: splinters, long ones out of the back and shoulders, short ones down the arms and shins
    whole = rock; rg = np.random.default_rng(31)
    def rock(c, z, bone, q, seed, lv=2, out=.25):
        k = max(z); m_ = 3 if k > .10 else 2
        for i in range(m_): L = k * (2.3 if i == 0 else rg.uniform(1.1, 1.8)); w_ = k * rg.uniform(.24, .36); whole(np.asarray(c) + (rg.normal(0, .5 * k, 3) if i else 0), (w_, L, w_ * rg.uniform(.7, 1.1)), bone, (q + i) % 8, seed + 50 * i, 2, rg.uniform(.42, .60))
for s, sg in (("L", 1), ("R", -1)):
    ua, fa, ha, th, ca, ft = (J[f"{s} {x}"] for x in ("UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Foot"))
    for c, z, bone, lv in ((ua + [sg * .06, .20, -.01], (.155, .115, .145), f"{s} Clavicle", 3), (ua + [sg * .20, .06, .05], (.120, .095, .115), f"{s} UpperArm", 3), (ua + [sg * .10, .16, .17], (.090, .070, .090), f"{s} Clavicle", 2), (ua + [sg * .08, .12, -.19], (.110, .085, .110), f"{s} Clavicle", 2), (ua + [-sg * .12, .22, -.10], (.095, .080, .095), "Spine2", 2),
                           (mid(f"{s} UpperArm", f"{s} Forearm", .62) + [sg * .15, .1, -.02], (.075, .055, .075), f"{s} UpperArm", 2), (mid(f"{s} UpperArm", f"{s} Forearm", .97) + [sg * .05, .02, -.16], (.078, .066, .070), f"{s} Forearm", 2), (mid(f"{s} Forearm", f"{s} Hand", .35) + [sg * .1, .14, .02], (.105, .080, .090), f"{s} Forearm", 3), (mid(f"{s} Forearm", f"{s} Hand", .72) + [sg * .1, .12, .05], (.090, .070, .080), f"{s} Forearm", 2), (mid(f"{s} Forearm", f"{s} Hand", .62) + [sg * .05, .05, -.15], (.085, .060, .080), f"{s} Forearm", 2),
                           (ca + [0, .02, .16], (.088, .075, .085), f"{s} Calf", 2), (mid(f"{s} Thigh", f"{s} Calf", .55) + [sg * .10, 0, .12], (.085, .045, .095), f"{s} Thigh", 2), (mid(f"{s} Calf", f"{s} Foot", .45) + [sg * .1, 0, .08], (.075, .055, .095), f"{s} Calf", 2)): rock(c, z, bone, n % 8, 200 + n, lv); n += 1
for c, z, bone in (((0, J["Neck"][1] - .06, J["Spine2"][2] - .25), (.120, .100, .115), "Spine2"), ((.09, J["Spine2"][1] + .02, J["Spine2"][2] - .3), (.110, .080, .110), "Spine2"), ((-.11, J["Spine2"][1] - .03, J["Spine2"][2] - .3), (.105, .080, .105), "Spine2"), ((0, J["Spine1"][1] - .06, J["Spine1"][2] - .3), (.095, .065, .095), "Spine1")): rock(np.array(c), z, bone, n % 8, 200 + n, 2, .1); n += 1
o = 0; Fs = []
for m in parts: Fs.append(m.F + o); o += len(m.P)
cat = lambda a: np.concatenate([getattr(m, a) for m in parts]); b.mesh["gear"] = Mesh("gear", cat("P"), cat("N"), cat("UV"), cat("W"), np.concatenate(Fs)); 
if WOOD:      # ferns and long grass where the rain collects: shoulders, back, crown, forearms
    feather.picture("magnar_feather"); f_ = cv2.imread(f"{TEX}/magnar_feather.png", -1).astype(np.float32) / 255; l_ = f_[..., :3].mean(2, keepdims=True); l_ = l_ / max(np.percentile(l_[f_[..., 3] > .5], 90), .05); hue = np.repeat(np.array([[.10, .42, .24], [.08, .34, .20], [.12, .46, .36], [.07, .28, .14]], np.float32), f_.shape[1] // 4, 0)[None]; f_[..., :3] = np.clip(l_, 0, 1.2) * hue; cv2.imwrite(f"{TEX}/magnar_feather.png", (np.clip(f_, 0, 1) * 255).astype(np.uint8))
    C = feather.Coat(b, h, d, W=None); rr = C.r; Pb, Nb, Wb = feather.scattered(d, 90000, seed=4); y_ = Pb[:, 1]; arm_ = lambda *a: b.wsum(Mesh("s", Pb, Nb, None, Wb, [[0, 0, 0]]), [f"{q} {n}" for q in "LR" for n in a]); sh = J["L UpperArm"]; cz = J["Spine2"][2]; trk = 1 - np.clip(arm_("UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Foot", "Toe0"), 0, 1)
    def fern(k, gap, seed, ln, wd, lift, fall, dr):
        for i in feather.spread(Pb, k, gap, seed): C.row(Pb[i], Nb[i], Wb[i], L2(dr(i) + rr.normal(0, .25, 3)), ln * rr.uniform(.6, 1.2), wd * rr.uniform(.8, 1.2), lift, fall, rr.integers(0, 4), 6, .30, .7, .012)
    fern((trk > .4) & (y_ > sh[1] - .02) & (Nb[:, 1] > .15), .062, 5, .24, .060, .9, .9, lambda i: np.array([np.sign(Pb[i, 0]) * .8, .4, -.5])); fern((arm_("UpperArm") > .5) & (Nb[:, 1] > .25), .066, 6, .22, .055, .8, 1.0, lambda i: np.array([np.sign(Pb[i, 0]) * .9, .2, -.2])); fern((trk > .5) & (Nb[:, 2] < -.35) & (y_ > J["Spine1"][1]), .085, 7, .34, .062, .5, .9, lambda i: np.array([Pb[i, 0], -.9, -.2])); fern((arm_("Forearm") > .5) & (Nb[:, 1] > .35), .070, 8, .17, .045, .7, .9, lambda i: np.array([np.sign(Pb[i, 0]) * .7, -.2, -.2])); fern((np.abs(y_ - J["Pelvis"][1] - .02) < .05) & (trk > .4), .060, 9, .36, .060, .3, .7, lambda i: Nb[i] * .4 + [0, -1., 0])
    Ph, Nh, Wh = feather.scattered(h, 40000, seed=3)[:3]
    for i in feather.spread(Ph, (Ph[:, 1] > J["Head"][1] + .19) & (Ph[:, 2] < J["Head"][2] + .09) & (Nh[:, 1] > .1), .042, 10): C.row(Ph[i], Nh[i], Wh[i], L2(np.array([Ph[i, 0] * 3, .5, -.7]) + rr.normal(0, .2, 3)), rr.uniform(.14, .26), rr.uniform(.040, .055), .8, .7, rr.integers(0, 4), 6, .30, .6, .012)
    b.mesh["feather"] = C.mesh()
b.write(); print("stones", n_, "boulders", len(parts))
