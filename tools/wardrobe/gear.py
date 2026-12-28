"""Loose pieces: skirts, coat tails, collars, hoods, belts, buckles, pads, soles, ropes. Each is a small grid with its own patch of texture."""
from body import *
def tube_uv(n, m): return np.stack(np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, n)), -1)
class Gear(Body):
    def piece(s, name, P, W, paint, size=(128, 128), sway=None, thick=.003, closed=False, flip=False, two=True):
        """P: grid of points (rows, columns, 3), outside facing out. paint(u, v, w_m, h_m) gives the look. two: gives the cloth an inside and a rim."""
        P = np.asarray(P, float); nr, nc = P.shape[:2]; W = np.broadcast_to(W, (nr, nc, len(s.jn))); sw = np.zeros((nr, nc)) if sway is None else np.broadcast_to(sway, (nr, nc)); s.gear.append(dict(name=name, P=P, W=np.array(W), paint=paint, size=size, sway=np.array(sw), thick=thick, closed=closed, flip=flip, two=two)); return P
    # ---------- rings round the trunk or a limb ----------
    def ring(s, part, c, n, width, ease=.004, prof=None, gap=0, face=0, tilt=None, M=96, use=None, rows=5, span=.03, lean=0, squash=1, hug=.4):
        """A band whose middle lies in the plane through c with normal n. gap: opening in degrees, centred on the direction `face` (0 is the front). prof: [(across 0..1, extra radius)]. lean: how much wider the upper edge is, in metres."""
        n = L2(np.asarray(n, float)[None])[0]; e0 = L2((np.array([0, 0, 1.]) - n[2] * n)[None])[0]; e1 = np.cross(n, e0); e1 = e1 * np.sign(e1[0] + 1e-9); V, Wp = s.pts(part) if use is None else use; rows_ = np.linspace(-.5, .5, rows); out = []; cc = None
        for r_ in rows_:
            k = np.abs((V - c) @ n - r_ * width) < span / 2 + width / rows / 2
            if k.sum() < 8: k = np.argsort(np.abs((V - c) @ n - r_ * width))[:60]
            Q = V[k]; ctr = c + n * r_ * width; cc = Q.mean(0) if cc is None else cc; ctr = ctr + ((cc - ctr) @ e0) * e0 + ((cc - ctr) @ e1) * e1; h, ph = s.hull(Q, ctr, e0, e1, M); out.append((ctr, h))
        H = np.array([h for _, h in out]); H = H * hug + H.max(0) * (1 - hug) if not lean else H.max(0)[None].repeat(rows, 0); ex = ip(np.linspace(0, 1, rows), prof) if prof is not None else np.zeros(rows); g0 = np.radians(gap / 2); a = np.radians(face) + np.linspace(g0, 2 * np.pi - g0, M + 1 if not gap else M); per = np.concatenate([H, H[:, :1]], 1); hh = np.array([np.interp(a % (2 * np.pi), np.linspace(0, 2 * np.pi, H.shape[1] + 1), p) for p in per]); R = (hh + ease + ex[:, None] + lean * (np.linspace(0, 1, rows))[:, None]); D = np.cos(a)[:, None] * e0 + np.sin(a)[:, None] * e1; return np.array([out[i][0] + R[i][:, None] * D for i in range(rows)])[::-1]
    def belt(s, name, v, width, paint, ease=.004, tilt=0, dip=0, bulge=.003, size=(1024, 48), part="hips", buckle=None, thick=.006, only=("Pelvis", "Spine", "Spine1"), **k):
        c = np.array([0, s.hip + v * s.T, s.jt["Spine"][2]]); P = s.ring(part, c, [tilt, 1, dip], width, ease, [(0, 0), (.5, bulge), (1, 0)], **{**dict(hug=.92, span=.016), **k}); W = s.weights(P, only); s.piece(name, P, W, paint, size, thick=thick, closed=not k.get("gap")); M = P.shape[1]; s.front = P[P.shape[0] // 2, 0]; s.last = P; return P
    def cuff(s, name, limb, q, t, width, paint, ease=.004, bulge=.002, size=(256, 48), thick=.004, **k):
        """A band round one arm or leg at t along it."""
        C = {"arm": ("UpperArm", "Forearm", "Hand"), "leg": ("Thigh", "Calf", "Foot")}[limb]; A, B, D = (s.jt[f"{q} {a}"] for a in C); c, n = (A + (B - A) * t, B - A) if t < 1 else (B + (D - B) * (t - 1), D - B); P = s.ring(q + limb[0], c, -n if n[1] < 0 else n, width, ease, [(0, 0), (.5, bulge), (1, 0)], M=48, **k); s.piece(name, P, (s.weights(P, k=6) if limb == 'arm' and t < .9 else s.weights(P, [f"{q} {a}" for a in C] + ([f"{q} Toe0"] if limb == "leg" else [f"{q} Finger*"]))), paint, size, thick=thick, closed=True); s.last = P; return P
    def rest_on(s, P, off):
        """Lays a thin chain on whatever is under it."""
        V = np.concatenate([s.out, s.hP]); N = np.concatenate([s.N, s.hN]); d, i = cKDTree(V).query(P, k=5); q, nn = V[i].mean(-2), L2(N[i].mean(-2)); return P - nn * (((P - q) * nn).sum(-1) - off - np.linspace(0, .004, len(P))[:, None])[..., None]
    def neck_piece(s, name, prof, paint, gap=0, ease=.006, tips=0, size=(512, 128), thick=.004, tilt=.42, width=None, drop=0, M=72, only=("Neck", "Spine2", "L Clavicle", "R Clavicle"), swayk=0, back=0, open_=0):
        """A collar: prof is its cross section [(metres out, metres up)...] from the neck seam. gap: opening in front, in degrees. tips: how far the front ends drop, for shirt collars. open_: how far the front ends lean apart."""
        nk = s.jt["Neck"]; n = L2(np.array([[0, 1, tilt]]))[0]; c = nk + np.array([0, .012 - drop, .0]); e0 = L2((np.array([0, 0, 1.]) - n[2] * n)[None])[0]; e1 = np.array([1., 0, 0]); V = s.neckP if width is None else np.concatenate([s.neckP, s.out[s.cover > 0]]); k = np.abs((V - c) @ n) < .022; k &= np.linalg.norm(V - c, axis=1) < (.112 if width is None else .16); Q = V[k]; ctr = c + ((Q.mean(0) - c) @ e0) * e0; h, _ = s.hull(Q, ctr, e0, e1, M, 3);
        if width is None and tilt < .5:      # a collar stands close to the neck, whatever the shoulders do at that height
            up = np.abs((s.neckP - c - n * .040) @ n) < .012; up &= np.linalg.norm(s.neckP - c - n * .040, axis=1) < .11; hu, _ = s.hull(s.neckP[up], ctr + n * .040, e0, e1, M, 3); h = np.minimum(h, hu + .012)
        g = np.radians(gap / 2); a = np.linspace(g, 2 * np.pi - g, M + 1); r = np.interp(a % (2 * np.pi), np.linspace(0, 2 * np.pi, M + 1), np.r_[h, h[0]]); fr = np.exp(-(np.minimum(a, 2 * np.pi - a) / .55) ** 2); D = np.cos(a)[:, None] * e0 + np.sin(a)[:, None] * e1; prof = np.array(prof, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]; d /= d[-1]; nn = max(5, len(prof) * 2 - 1); u = np.linspace(0, 1, nn); px, py = np.interp(u, d, prof[:, 0]), np.interp(u, d, prof[:, 1])
        P = np.array([ctr + D * (r + ease + (width or 0) + px[i] * (1 + back * (1 - fr)))[:, None] + n * (py[i] * (1 + back * .6 * (1 - fr)))[:, None] - np.array([0, 1., 0]) * (tips * fr * sm(u[i], .45, 1))[:, None] + np.outer(np.sign(np.sin(a)), e1) * (open_ * fr * u[i])[:, None] for i in range(nn)]); P = s.rest_on(P, .004) if tilt >= .5 and np.abs(prof).max() < .02 else P; W = s.weights(P, only, k=16); s.piece(name, P[::-1], W, paint, size, sway=np.linspace(1, 0, nn)[:, None] * swayk, thick=thick, closed=not gap); s.last = P; return P
    # ---------- cloth that hangs ----------
    def skirt(s, name, v0, y1, paint, arcs=((-180, 180),), flare=.10, power=1.2, ease=.014, folds=.010, waves=9, rows=16, follow=.80, size=(1024, 384), sway=1.0, round_=0, high=None, thick=.003, slope=0, calf=.30, tight=0, seed=0, lift=None, veil=.34):
        """Hangs from height v0 of the trunk down to y1 metres above the floor. arcs: the panels, in degrees round the body (0 front, 90 his left). follow: how much the thighs carry it."""
        y0 = s.hip + v0 * s.T; hips = (sum(s.wa.values()) < .1); V = s.out[hips]; c0 = np.array([0, y0, s.jt["Pelvis"][2]]); M = 96; ys = np.linspace(y0, y1, rows); H = []
        for y in ys: k = np.abs(V[:, 1] - y) < .022; h, ph = s.hull(V[k], np.array([0, y, c0[2]]), np.array([0, 0, 1.]), np.array([1., 0, 0]), M); H.append(h)
        H = np.maximum.accumulate(np.array(H), 0); bin_ = lambda q: ((np.degrees(np.arctan2(q[:, 0], q[:, 2] - c0[2])) / 360 * M) % M).astype(int); flush = []
        for y in ys:      # at the top it lies on the cloth above it, lower down it falls free
            q = V[np.abs(V[:, 1] - y) < .016]; r_ = np.zeros(M); np.maximum.at(r_, bin_(q), np.hypot(q[:, 0], q[:, 2] - c0[2])); r_ = np.maximum(r_, np.maximum(np.roll(r_, 1), np.roll(r_, -1))); flush.append(gaussian_filter1d(np.where(r_ > 0, r_, H[len(flush)]), 1.6, mode="wrap"))
        mixr = sm(np.linspace(0, 1, rows), .04, .42)[:, None]; H = np.array(flush) * (1 - mixr) + H * mixr; easev = .004 + (ease - .004) * mixr[:, 0]

        for k_, (a0, a1) in enumerate(arcs):
            nc = max(6, int((a1 - a0) / 5)); a = np.radians(np.linspace(a0, a1, nc)); u = np.linspace(0, 1, rows); edge = np.minimum(np.linspace(0, 1, nc), np.linspace(1, 0, nc)) * (a1 - a0) / 30; G_ = []
            full = (a1 - a0) > 359; ed = 1 if full else np.clip(edge, 0, 1)
            for i in range(rows):
                h = np.interp(a % (2 * np.pi), np.linspace(0, 2 * np.pi, M + 1), np.r_[H[i], H[i][0]]); w = u[i] ** power; w_ = np.round(waves * (a1 - a0) / 360) if full else waves * (a1 - a0) / 360; R = h + easev[i] + flare * w + folds * (w ** .7) * np.cos((a - np.radians(a0)) * w_ * 360 / (a1 - a0) * (np.radians(a1 - a0) / (2 * np.pi)) + seed + .7 * np.sin(3 * a + seed) * (0 if full else 1)); y = ys[i] - (0 if not round_ else 0) + round_ * u[i] * (1 - np.clip(edge, 0, 1)) ** 2 * (0 if full else 1) + slope * u[i] * np.sin(a); y = np.minimum(y, y0); G_.append(np.c_[np.sin(a) * R, y, c0[2] + np.cos(a) * R])
            P = np.array(G_); t = (y0 - P[..., 1]) / max(1e-6, s.hip - s.jt["L Calf"][1]); th = follow * sm(t, .05, .75); lf = sm(P[..., 0], -.11, .11); kn = np.minimum(1, calf * 1.7) * sm(t, .85, 1.35) * th; mixb = {"Pelvis": 1 - th, "L Thigh": (th - kn) * lf, "R Thigh": (th - kn) * (1 - lf), "L Calf": kn * lf, "R Calf": kn * (1 - lf)}
            if v0 > .16: up = sm((P[..., 1] - s.hip) / s.T, .10, .35); mixb["Pelvis"] = mixb["Pelvis"] * (1 - up); mixb["Spine1"] = up * (1 - th)
            Wm = s.bone(P, mixb); nr_ = s.weights(P, k=18); kk = (sm(t, .30, .85) if v0 <= .45 else sm(t, .30, .85))[..., None]; Wm = nr_ * (1 - kk) + Wm * kk      # near the hips it moves exactly as the trousers under it do
            mid = (a0 + a1) / 2; dl = np.abs((s.c["ta"] - mid + 180) % 360 - 180); deep = min(veil, (y0 - y1) * .62); under = (dl < (a1 - a0) / 2 - (0 if full else 16)) & (s.P[:, 1] < y0 - .018) & (s.P[:, 1] > y0 - deep) & (sum(s.wa.values()) < .1); s.veil |= under      # and what it hides is left out, so nothing can come through
            s.piece(f"{name}{k_}", P, Wm, paint, (max(64, int(size[0] * (a1 - a0) / 360)), size[1]), sway=(u ** 1.6)[:, None] * sway * .9, thick=thick, closed=full)
        s.last = P; return P
    def cape(s, name, y1, paint, half=100, v0=.985, flare=.06, folds=.012, waves=7, rows=16, size=(768, 512), off=.012, wide=1.0, round_=0, sway=1.0, center=180, hang=.6):
        """Falls from the shoulders. half: how far round it reaches from the back, in degrees."""
        y0 = s.hip + v0 * s.T; arms = [f"{q} {a}" for q in "LR" for a in ("UpperArm",)]; k = (sum(s.wh.values()) < .2) & (np.maximum(s.c["arm"]["L"]["t"] * (s.wa["L"] > .5), s.c["arm"]["R"]["t"] * (s.wa["R"] > .5)) < (.55 if half > 60 else .0)); V = s.out[k]; cz = s.jt["Spine2"][2]; nc = max(10, int(half * 2 / 6)); a = np.radians(center + np.linspace(-half, half, nc)); ys = np.linspace(y0, y1, rows); u = np.linspace(0, 1, rows); Hs = []; M = 96
        for y in ys: kk = np.abs(V[:, 1] - y) < .03; h, _ = s.hull(V[kk], np.array([0, y, cz]), np.array([0, 0, 1.]), np.array([1., 0, 0]), M, 4); Hs.append(h)
        H = np.array(Hs); H = np.maximum.accumulate(H, 0) if hang else H; H = gaussian_filter1d(H, 1.0, axis=0, mode="nearest"); nk = s.jt["Neck"]; P = []
        A_ = np.concatenate([s.out[k], s.hP[s.hP[:, 1] < nk[1] + .06]]); A_ = A_[(A_[:, 1] < nk[1] + .06) & (A_[:, 1] > y0 - .06)]; kd = cKDTree(A_[:, [0, 2]]); h0 = np.interp(a % (2 * np.pi), np.linspace(0, 2 * np.pi, M + 1), np.r_[H[0], H[0][0]]) * wide + off; prev = np.full(nc, 9.); n3 = 7
        for q in np.linspace(0, .94, n3):      # lies on the shoulders, from the neck outwards, always sloping down
            R = .078 + (h0 - .078) * q; x_, z_ = np.sin(a) * R, cz + np.cos(a) * R; yy = np.array([A_[ix][:, 1].max() if len(ix) else np.nan for ix in kd.query_ball_point(np.c_[x_, z_], .022)]); bad = np.isnan(yy); yy[bad] = np.interp(np.where(bad)[0], np.where(~bad)[0], yy[~bad]) if (~bad).any() else y0; yy = np.maximum(gaussian_filter1d(yy + off, 1.5, mode="nearest"), y0 + .004); yy = np.minimum(yy, prev); prev = yy - .0005; P.append(np.c_[x_, yy, z_])
        for i in range(rows): h = np.interp(a % (2 * np.pi), np.linspace(0, 2 * np.pi, M + 1), np.r_[H[i], H[i][0]]); w = u[i]; R = h * wide + off + flare * w + folds * w ** .6 * np.cos(np.linspace(0, 1, nc) * waves * 2 * np.pi); P.append(np.c_[np.sin(a) * R, np.full(nc, ys[i]) + round_ * w * np.abs(np.linspace(-1, 1, nc)) ** 3, cz + np.cos(a) * R])
        P = np.array(P); near = s.weights(P[:n3 + 3], ["Spine2", "L Clavicle", "R Clavicle", "Neck", "L UpperArm", "R UpperArm", "Spine1"], k=24); t = np.r_[np.zeros(n3), u][:, None] * np.ones(nc); W = s.bone(P, {"Spine2": 1 - sm(t, .3, .8), "Spine1": sm(t, .3, .8) * .5, "Pelvis": sm(t, .3, .8) * .5}); b = np.clip(1 - (t - .0) / .35, 0, 1)[..., None] * (.85 if half > 60 else .5); W[:n3 + 3] = W[:n3 + 3] * (1 - b[:n3 + 3]) + near * b[:n3 + 3]; s.piece(name, P, W, paint, size, sway=np.r_[np.zeros(n3), u ** 1.5][:, None] * sway, thick=.003); s.last = P; return P
    def hood(s, paint, size=(512, 256), big=1.0, fur=None):
        """A hood lying on the back: a soft roll round the neck that sinks into a pocket behind."""
        nk = s.jt["Neck"]; m = 45; e = np.linspace(-1, 1, m); a = np.radians(e * 140); back = np.clip(np.cos(e * np.pi / 2), 0, 1); th = np.linspace(-.42 * np.pi, 1.30 * np.pi, 17); P = np.zeros((17, m, 3)); V = s.neckP; k = np.abs(V[:, 1] - (nk[1] + .045)) < .02; h, _ = s.hull(V[k], np.array([0, 0, nk[2]]), np.array([0, 0, 1.]), np.array([1., 0, 0]), 96, 4); ang = np.pi + a; r0 = np.interp(ang % (2 * np.pi), np.linspace(0, 2 * np.pi, 97), np.r_[h, h[0]]); tr = (.012 + .022 * back ** .8) * big; wide = 1 + .55 * back; O = np.concatenate([s.out[(s.cover > 0) & (sum(s.wa.values()) < .6)], s.neckP]); kd = cKDTree(O[:, [0, 2]])
        for i, t in enumerate(th): sag = np.clip(-np.sin(t), 0, 1); rr = r0 + .010 + tr * wide * (1 + np.cos(t)); yy = nk[1] + .062 - .040 * back - .030 * np.abs(e) ** 3 + tr * 1.35 * np.sin(t) - sag * .070 * back ** 1.5 * big + .004 * np.sin(a * 7 + t * 2) * back; P[i] = np.c_[np.sin(ang) * rr, yy, nk[2] + np.cos(ang) * rr]
        for i in range(17):      # rests on the shoulders and the back
            d, ix = kd.query(P[i][:, [0, 2]], k=6); near = O[ix]; ok = (near[..., 1] > P[i][:, None, 1] - .02) & (np.abs(near[..., 1] - nk[1]) < .16); lift = np.where(ok & (d < .02), near[..., 1] + .010 - P[i][:, None, 1], 0).max(1); P[i][:, 1] += np.clip(gaussian_filter1d(lift, 1.5), 0, .05) * (th[i] < .3)
        W = s.weights(P, ("Spine2", "Neck", "L Clavicle", "R Clavicle"), k=50); s.piece("hood", P[::-1], W, paint, size, thick=.004)
        if fur is not None: s.roll("hoodfur", P[12], .017 * big, fur, W[12], size=(512, 64))
        return P
    def over(s, marks, off=.004, n=40):
        """A path over the outermost cloth through points (x, v, side): side 1 front, 0 top of the shoulder, -1 back. Leaves its weights in last_w."""
        K = []; 
        for x, v, sd in marks:
            y = s.hip + v * s.T; trunk = sum(s.wa.values()) < .5; V = np.where((s.cover > 0)[:, None], s.out, s.P); k = trunk & (np.abs(V[:, 0] - x) < .02)
            if sd == 0: q = V[k]; i = np.argmax(q[:, 1]); K.append(q[i] + np.array([0, off, 0])); continue
            q = V[k & (np.abs(V[:, 1] - y) < .02) & ((V[:, 2] > s.c["cz"]) if sd > 0 else (V[:, 2] < s.c["cz"]))]; z = q[:, 2].max() if sd > 0 else q[:, 2].min(); K.append(np.array([x, y, z + sd * off]))
        K = np.array(K); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; from scipy.interpolate import PchipInterpolator as PI; P = PI(d, K)(np.linspace(0, d[-1], n)); V = np.where((s.cover > 0)[:, None], s.out, s.P); t = cKDTree(V); Nn = s.bed(40)[1]
        for _ in range(3): dd, i = t.query(P, k=6); nn = L2(Nn[i].mean(1)); h = ((P - V[i].mean(1)) * nn).sum(1); P = P + nn * np.maximum(0, off + .003 - h)[:, None]; P[1:-1] = .5 * P[1:-1] + .25 * (P[2:] + P[:-2])
        s.last_w = s.weights(P, k=24); return P
    def ruffle(s, name, q, t, length, paint, flare=.05, waves=11):
        """A frill round one leg."""
        A, B, D = (s.jt[f"{q} {a}"] for a in ("Thigh", "Calf", "Foot")); d = D - B; Ln = np.linalg.norm(d); d = d / Ln; c = B + d * (t - 1) * Ln; V = s.out[s.wl[q] > .5]; e0 = L2((np.array([0, 0, 1.]) - d[2] * d)[None])[0]; e1 = np.cross(d, e0); k = np.abs((V - c) @ d) < .025; h, _ = s.hull(V[k], c, e0, e1, 48, 2); a = np.linspace(0, 2 * np.pi, 97); r = np.interp(a % (2 * np.pi), np.linspace(0, 2 * np.pi, 49), np.r_[h, h[0]]); D_ = np.cos(a)[:, None] * e0 + np.sin(a)[:, None] * e1; P = np.array([c + d * u * length + D_ * (r + .004 + flare * u ** .8 + .013 * u * np.cos(a * waves))[:, None] for u in np.linspace(0, 1, 7)]); P[..., 1] = np.maximum(P[..., 1], .030); s.piece(name, P, s.weights(P * np.array([1, 1, 1]), [f"{q} Calf", f"{q} Thigh"], k=6), paint, (512, 64), sway=np.linspace(0, .5, 7)[:, None], closed=True); return P
    def feathers(s, rows, half=128):
        """A collar of feathers over both shoulders."""
        nk = s.jt["Neck"]; O = np.concatenate([s.out[s.out[:, 1] > s.sh - .10], s.hP[s.hP[:, 1] < nk[1] + .06]]); O = O[O[:, 1] > s.sh - .10]; kd = cKDTree(O[:, [0, 2]])
        for i, (col, ln) in enumerate(rows):
            n = 26 - i * 3
            for j, a in enumerate(np.linspace(-half, half, n)):
                an = np.radians(180 + a); d = np.array([np.sin(an), 0, np.cos(an)]); r0 = .085 + .008 * i; b = nk * [1, 0, 1] + d * r0; ix = kd.query(b[[0, 2]], k=8)[1]; q = O[ix]; b[1] = np.sort(q[:, 1])[-3:].mean() + .016 + .010 * i; u = np.linspace(0, 1, 7); sp = np.cross([0, 1., 0], d); L_ = ln * (1 + .10 * np.sin(j * 2.4)); P = np.array([b + d * L_ * t * (1 - .12 * t) + np.array([0, 1., 0]) * (.055 * np.sin(t * 2.2) - .075 * t * t + .012 * np.sin(j * 1.7)) + np.linspace(-1, 1, 3)[:, None] * sp * .5 * .052 * np.sin(np.pi * np.clip(t * .86 + .10, 0, 1)) ** .7 + np.array([0, -.006, 0]) * np.abs(np.linspace(-1, 1, 3))[:, None] for t in u])
                def go(u_, v_, w, h, c=col): import cloth as K_; o = K_.satin(u_ * w, v_ * h, c, r=.6); x = np.abs(u_ - .5); b_ = .5 + .5 * np.sin((v_ * 60 + x * 16) * 2); o[0] = o[0] * (.72 + .36 * b_ * (x > .03) + .3 * (x < .04))[:, None] * (.75 + .45 * v_)[:, None]; return o
                c0 = b; W = s.weights(c0[None], ("Spine2", "L Clavicle", "R Clavicle", "Neck"), k=30)[0]; s.piece(f"feather{i}", P, W, go, (28, 72), sway=(u ** 1.4)[:, None] * .5, thick=.0015); s.gear[-1]["share"] = f"f{i}"
    def band(s, name, path, width, paint, W, thick=.004, size=(256, 48)):
        """A flat strip that follows a path over the cloth, lying on it: the crossed edge of a robe."""
        n = L2(s.bed(40)[1][cKDTree(np.where((s.cover > 0)[:, None], s.out, s.P)).query(path, k=12)[1]].mean(1)); T = L2(np.gradient(path, axis=0)); r = L2(np.cross(n, T)); P = np.array([path + r * width * (k - .5) + n * (.0015 + .004 * (1 - (2 * k - 1) ** 2)) for k in np.linspace(0, 1, 5)]); V = np.where((s.cover > 0)[:, None], s.out, s.P); t = cKDTree(V); B = s.bed(40)[1]
        for i in range(5): d, ix = t.query(P[i], k=4); nn = L2(B[ix].mean(1)); h = ((P[i] - V[ix].mean(1)) * nn).sum(1); P[i] = P[i] + nn * np.maximum(0, .004 - h)[:, None]
        s.piece(name, P, np.broadcast_to(W[None], (5,) + W.shape), paint, size, thick=thick); return P
    def beads(s, name, marks, r, col, n):
        """A string of beads through points on the chest."""
        P = s.over(marks, off=r + .001, n=n); W = s.last_w; import cloth as K_
        for i in range(n):
            th = np.linspace(0, np.pi, 5); ph = np.linspace(0, 2 * np.pi, 8); R = r * (1.35 if i == n // 2 else 1); Q = P[i] + R * np.stack([np.outer(np.sin(th), np.cos(ph)), np.outer(np.cos(th), np.ones(8)), np.outer(np.sin(th), np.sin(ph))], -1); s.piece(name, Q, np.broadcast_to(W[i], (5, 8, len(s.jn))), lambda u, v, w, h: K_.rubber(u * w, v * h, col, r=.3), (16, 16), two=False); s.gear[-1]["share"] = name; s.gear[-1]["uv"] = np.clip(np.stack(np.meshgrid(np.linspace(0, 1, 8), np.linspace(0, 1, 5)), -1), .05, .95)
    def jabot(s, paint):
        """Three falls of lace at the throat."""
        W = s.weights(np.array([[0, s.hip + .9 * s.T, .1]]), ["Spine2"])[0]
        for i, (v, l, w) in enumerate(((.88, .075, .080), (.96, .075, .066), (1.04, .070, .052))): s.strip(f"jabot{i}", (0, s.hip + v * s.T, .25), l, w, paint, W=W, taper=1.5, sway=.25, off=.008 + .005 * i, wave=.012, size=(80, 64))
    def cowl(s, paint):
        """A headcloth pushed back: loose rings of cloth on neck and shoulders."""
        nk = s.jt["Neck"]; V = s.neckP; k = np.abs(V[:, 1] - (nk[1] + .04)) < .02; h, _ = s.hull(V[k], np.array([0, 0, nk[2]]), np.array([0, 0, 1.]), np.array([1., 0, 0]), 96, 4); a = np.linspace(0, 2 * np.pi, 61); r0 = np.interp(a, np.linspace(0, 2 * np.pi, 97), np.r_[h, h[0]]); fr = np.cos(a); O = np.concatenate([s.out[(s.cover > 0)], s.neckP]); kd = cKDTree(O[:, [0, 2]]); th = np.linspace(0, 1, 15); P = np.zeros((15, 61, 3))
        for i, t in enumerate(th): out = .008 + .085 * t + .012 * np.sin(t * 9 + .8 * np.sin(a * 2)); y = nk[1] + .070 - .015 * fr - t * .085 + .012 * np.sin(t * 9 + 1.3 + .8 * np.sin(a * 2)) - .05 * t * np.clip(fr, 0, 1); r = r0 + out; P[i] = np.c_[np.sin(a) * r, y, nk[2] + np.cos(a) * r]
        for i in range(15): d, ix = kd.query(P[i][:, [0, 2]], k=8); q = O[ix]; ok = (np.abs(q[..., 1] - P[i][:, None, 1]) < .10) & (d < .025); top = np.where(ok, q[..., 1], -9).max(1); P[i][:, 1] = np.maximum(P[i][:, 1], gaussian_filter1d(np.where(top > 0, top + .009, P[i][:, 1]), 1.5, mode="wrap"))
        s.piece("cowl", P[::-1] if False else P, s.weights(P, ("Spine2", "Neck", "L Clavicle", "R Clavicle"), k=50), paint, (512, 128), closed=True, thick=.004); return P
    def usekh(s, gold, laz, car):
        """The broad collar of beads."""
        nk = s.jt["Neck"]; V = np.concatenate([s.neckP, s.out[s.out[:, 1] > s.sh - .16]]); V = V[(V[:, 1] < nk[1] + .06)]; kd = cKDTree(V[:, [0, 2]]); a = np.linspace(0, 2 * np.pi, 73); fr = np.clip(np.cos(a), 0, 1); P = []; h = None; k = np.abs(s.neckP[:, 1] - (nk[1] + .03)) < .02; h, _ = s.hull(s.neckP[k], np.array([0, 0, nk[2]]), np.array([0, 0, 1.]), np.array([1., 0, 0]), 96, 4); r0 = np.interp(a, np.linspace(0, 2 * np.pi, 97), np.r_[h, h[0]]); Bn = s.bed(60)[1]; t3 = cKDTree(np.where((s.cover > 0)[:, None], s.out, s.P))
        import cloth as K_; cur = np.c_[np.sin(a) * (r0 + .004), np.full(73, nk[1] + .030) - .012 * fr, nk[2] + np.cos(a) * (r0 + .004)]; Vv = np.where((s.cover > 0)[:, None], s.out, s.P); allV = np.concatenate([Vv, s.hP]); allN = np.concatenate([Bn, s.hN]); t3 = cKDTree(allV); P = [cur]
        for i in range(13):      # walks outwards over the skin, one short step at a time
            d, ix = t3.query(cur, k=10); n = L2(allN[ix].mean(1)); o = np.c_[np.sin(a), -.75 - .55 * fr, np.cos(a)]; o = L2(o - n * (o * n).sum(1, keepdims=True)); cur = cur + o * .0088; d, ix = t3.query(cur, k=8); n = L2(allN[ix].mean(1)); hh = ((cur - allV[ix].mean(1)) * n).sum(1); cur = cur + n * (.0065 - hh)[:, None]; cur = np.stack([gaussian_filter1d(cur[:, j], 1.2, mode="wrap") for j in range(3)], 1); cur[-1] = cur[0]; P.append(cur)
        P = np.array(P)
        def go(u, v, w, hh): X = u * 210; o = K_.metal(u * w, v * hh, gold, r=.28); row = np.floor(v * 6); c = np.array([K_.hexc(q) for q in (gold, laz, gold, car, "#2f8f7a", laz)])[np.clip(row, 0, 5).astype(int)]; bead = (np.abs((X % 1) - .5) < .34); k = np.where(np.isin(row, (1, 3, 4, 5)), bead, 0.) * (np.abs((v * 6) % 1 - .5) < .42); o[0] = o[0] * (1 - k)[:, None] + c * k[:, None]; o[2] = o[2] * (1 - .8 * k); o[3] = o[3] + .0012 * np.abs(np.sin(X * np.pi)) + .001 * (np.abs((v * 6) % 1 - .5) < .42); return o
        s.piece("usekh", P, s.weights(P, k=16), go, (1024, 128), closed=True, thick=.004); return P
    def scarf(s, paint, rad=.022, tails=.3, turns=1, size=(1024, 64), drop=.0, side_=(-1, 1), flat=.8, big=.012, sway=.6):
        """Cloth laid round the neck, both ends hanging in front."""
        nk = s.jt["Neck"]; V = s.neckP; k = np.abs(V[:, 1] - (nk[1] + .035)) < .02; h, _ = s.hull(V[k], np.array([0, 0, nk[2]]), np.array([0, 0, 1.]), np.array([1., 0, 0]), 96, 4); a = np.radians(np.linspace(28, 332, 40)); r = np.interp(a, np.linspace(0, 2 * np.pi, 97), np.r_[h, h[0]]) + rad + big; fr = np.exp(-(np.minimum(a, 2 * np.pi - a) / .8) ** 2); R = np.c_[np.sin(a) * r, nk[1] + .040 - fr * .045 - drop, nk[2] + np.cos(a) * r]; m = max(2, int(tails / .02)); V2 = np.where((s.cover > 0)[:, None], s.out, s.P); tr = sum(s.wa.values()) < .3
        def tail(p, sg):
            o = []; 
            for i in range(1, m + 1): y = p[1] - i * tails / m; x = p[0] + sg * .012 * min(1, i / 4); q = V2[tr & (np.abs(V2[:, 0] - x) < .025) & (np.abs(V2[:, 1] - y) < .025) & (V2[:, 2] > s.c["cz"])]; o.append([x, y, max(p[2] - .02 if not len(q) else 0, (q[:, 2].max() if len(q) else p[2]) + rad * .55 + .004)])
            return np.array(o)
        P = np.concatenate([tail(R[0], 1)[::-1], R, tail(R[-1], -1)]); P = np.stack([gaussian_filter1d(P[:, i], 1.5, mode="nearest") for i in range(3)], 1); W = s.weights(P, ("Spine2", "Spine1", "Neck", "L Clavicle", "R Clavicle"), k=40); e = np.r_[np.linspace(1, 0, m), np.zeros(40), np.linspace(0, 1, m)]; s.roll("scarf", P, rad, paint, W, size, M=12, sway=e ** 1.5 * sway); return P
    # ---------- solid things ----------
    def roll(s, name, path, rad, paint, W, size=(512, 48), M=9, sway=None, taper=None):
        """A rope or roll along a path."""
        path = np.asarray(path, float); n = len(path); T = L2(np.gradient(path, axis=0)); up = np.array([0, 1., 0]) if abs(T[:, 1]).mean() < .7 else np.array([0, 0, 1.]); e = L2(np.cross(T, up)); b = np.cross(e, T); a = np.linspace(0, 2 * np.pi, M); r = np.broadcast_to(rad, n) * (1 if taper is None else ip(np.linspace(0, 1, n), taper)); P = path[None] + (np.cos(a)[:, None, None] * e[None] + np.sin(a)[:, None, None] * b[None]) * r[None, :, None]; W = np.broadcast_to(W, (n, len(s.jn))); s.piece(name, P, np.broadcast_to(W[None], (M, n, len(s.jn))), paint, size, sway=None if sway is None else np.broadcast_to(sway, (n,))[None], two=False, flip=True); return P
    def box(s, name, c, n, up, size, paint, W, px=(64, 64), round_=.25, dome=0):
        """A block with rounded edges, its back on the surface. size: width, height, depth in metres."""
        n = L2(np.asarray(n, float)[None])[0]; up = L2((np.asarray(up, float) - np.dot(up, n) * n)[None])[0]; r = np.cross(up, n); w, h, d = np.array(size) / 2; q = min(w, h) * round_; prof = [(0, 0.0), (0, .62), (q * .35, .9), (q, 1.0)]; M = 32; a = np.linspace(0, 2 * np.pi, M + 1); cs, sn = np.cos(a), np.sin(a); p = 5.0; k = (np.abs(cs) ** p + np.abs(sn) ** p) ** (-1 / p); ox, oy = cs * k, sn * k; rows = [np.c_[ox * (w - i), oy * (h - i), np.full(M + 1, z * d * 2)] for i, z in prof] + [np.c_[ox * (w - q) * f, oy * (h - q) * f, np.full(M + 1, d * 2 * (1 + dome * (1 - f * f)))] for f in (.66, .33, .001)]; P = np.array(rows); X = c + P[..., :1] * r + P[..., 1:2] * up + P[..., 2:] * n; uv = np.stack([P[..., 0] / (2 * w) + .5, .5 - P[..., 1] / (2 * h)], -1); s.piece(name, X, np.broadcast_to(W, X.shape[:2] + (len(s.jn),)), paint, px, two=False); s.gear[-1]["uv"] = np.clip(uv, .01, .99); return X
    def at(s, p, d=None):
        """The point of the outermost cloth nearest to p, with its direction and weights."""
        V = np.where((s.cover > 0)[:, None], s.out, s.P); i = np.argsort(np.linalg.norm(V - np.asarray(p), axis=1))[:14]; n = L2((s.bed(40)[1][i].mean(0))[None])[0]; return V[i].mean(0), n, s.W[i].mean(0)
    def pin(s, name, p, size, paint, up=(0, 1, 0), px=(64, 64), out=0, round_=.25, dome=0, only=None): c, n, W = s.at(p); W = W if only is None else s.weights(c[None], only)[0]; return s.box(name, c + n * (out - .002), n, up, size, paint, W, px, round_, dome)
    def strip(s, name, p, length, width, paint, sway=1.0, size=(96, 256), dirs=(0, -1, 0), curve=.0, W=None, follow=.55, twist=0, taper=1, off=.010, thick=.0035, wave=.006):
        """A hanging end of cloth: sash, tie, ribbon."""
        c, n, w = s.at(p); W0 = w if W is None else W; n = L2(np.array([[n[0], 0, n[2]]]))[0]; r = np.cross([0, 1., 0], n); m = 14; u = np.linspace(0, 1, m); d = L2(np.array([dirs], float))[0]; P = []
        hips = sum(s.wa.values()) < .1; V = s.out[hips]
        for i in range(m):
            q = c + d * length * u[i] + n * off; near = V[(np.abs(V[:, 1] - q[1]) < .02) & (np.abs((V - q) @ r) < width / 2 + .02) & ((V - q) @ n > -.12)]
            if len(near): q = q + n * max(0, ((near - q) @ n).max() + off)
            P.append(q[None] + np.linspace(-.5, .5, 5)[:, None] * width * (1 + (taper - 1) * u[i]) * r + n * wave * np.sin(u[i] * 7 + np.linspace(0, 1.6, 5))[:, None] * u[i])
        P = np.array(P); ax = [gaussian_filter1d(P[..., 2], 1.2, axis=0, mode="nearest")]; P[..., 2] = np.maximum(P[..., 2], ax[0]) if n[2] > 0 else np.minimum(P[..., 2], ax[0]); 
        if W is None: t = (s.hip - P[..., 1]) / (s.hip - s.jt["L Calf"][1]); th = follow * sm(t, .0, .7); lf = sm(P[..., 0], -.09, .09); W_ = s.bone(P, {"Pelvis": 1 - th, "L Thigh": th * lf, "R Thigh": th * (1 - lf)}); k = sm(P[..., 1], s.hip, s.hip + .10)[..., None]; W_ = W_ * (1 - k) + W0 * k
        else: W_ = np.broadcast_to(W, P.shape[:2] + (len(s.jn),))
        s.piece(name, P[:, ::-1], W_, paint, size, sway=(u ** 1.3)[:, None] * sway, thick=thick); s.last = P; return P
    def sole(s, q, paint, h=.020, out=.007, heel=0, size=(512, 64), lift=0, only=None):
        """The sole under a shoe, as wide as the shoe above it."""
        k = s.wft[q] > .5; V = s.out[k]; V = V[V[:, 1] < .055]; c = np.array([V[:, 0].mean(), 0, V[:, 2].mean()]); e0, e1 = np.array([0, 0, 1.]), np.array([1., 0, 0]); r, ph = s.hull(V, c, e0, e1, 64, 1); a = np.r_[ph, ph[0]]; r = np.r_[r, r[0]] + out; D = np.cos(a)[:, None] * e0 + np.sin(a)[:, None] * e1; y = lambda k_: np.array([0, 1., 0]) * k_; rows = [(1, h + .004), (1, h * .5), (.985, .0012), (.93, .0), (.5, .0), (.001, .0)]; rows = [(.93, h + .010)] + rows; P = np.array([c + D * (r * f)[:, None] + y(t) for f, t in rows]); tip = sm(P[..., 2], P[..., 2].max() - .065, P[..., 2].max() - .012); P[..., 1] = P[..., 1] * (1 - tip) + np.minimum(P[..., 1], .017) * tip; z = (P[..., 2] - s.jt[f"{q} Toe0"][2]); w = .3 * sm(z, -.02, .02); s.piece(f"sole{q}", P, s.bone(P, {f"{q} Foot": 1 - w, f"{q} Toe0": w}), paint, size, two=False); return P
    def foot(s, height=.045):
        """The bare foot turned into the inside of a shoe: toes closed into one round cap."""
        for q in "LR":
            f = s.wft[q] * (1 - sm(s.P[:, 1], s.jt[f"{q} Foot"][1] - .005, s.jt[f"{q} Foot"][1] + .05)); V = s.out.copy(); z0 = s.jt[f"{q} Toe0"][2] - .030; toe = f * sm(V[:, 2], z0 - .01, z0 + .03)
            for _ in range(45): V = V + toe[:, None] * .6 * ((s.adj @ V) - V)
            j = np.where(toe > .02)[0]; dx = V[j, 0]; xa, xb = np.percentile(dx, [1, 99]); xm, hw = (xa + xb) / 2, (xb - xa) / 2 + .003; zm = V[j, 2].max() - z0; hh = max(.026, np.percentile(V[j, 1][V[j, 2] < z0 + .02], 96) - .010); o = np.array([xm, .012, z0]); e = (V[j] - o) / [hw, hh, zm]; e[:, 1] = np.where(e[:, 1] < 0, e[:, 1] * 2.2, e[:, 1]); rho = (np.abs(e) ** 2.5).sum(1) ** (1 / 2.5) + 1e-6; tg = o + (V[j] - o) / rho[:, None]; k = sm(V[j, 2], z0, z0 + .03)[:, None] * .92; V[j] = V[j] * (1 - k) + tg * k; V[j, 1] = np.minimum(V[j, 1], np.interp(V[j, 2], [z0, z0 + .03, z0 + zm], [9, hh + .016, hh * .75 + .012])); V[:, 1] = np.where(f > .3, np.maximum(V[:, 1], .002), V[:, 1]); s.out = s.out + (V - s.out) * np.clip(f * 1.5, 0, 1)[:, None]
        s.P = s.out.copy(); s.beds = {}
        for q in "LR": i, j = s.jn.index(f"{q} Toe0"), s.jn.index(f"{q} Foot"); m_ = s.W[:, i] * .7; s.W[:, i] -= m_; s.W[:, j] += m_      # a shoe bends less than bare toes
