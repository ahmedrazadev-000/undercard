"""Puts an outfit together: cuts the garments, removes the body under them, paints, and writes mesh and pictures."""
from gear import *; import cloth as K, json, struct, types
import os; TEX = os.environ.get("TEX", "/home/claude/work/tex"); S = 1536
def spread(a, m, n=26):
    a, have = a.copy(), (m > 0).astype(np.uint8); k = np.ones((5, 5), np.float32)
    for _ in range(n // 2): w = cv2.filter2D(have.astype(np.float32), -1, k); b = cv2.filter2D(a * have[..., None], -1, k) / np.maximum(w, 1e-6)[..., None]; new = (have == 0) & (w > 0); a[new] = b[new]; have[new] = 1
    return a, have
_skin = {}
class Outfit(Gear):
    def __init__(s, who): super().__init__(who); s.looks = {}; s.glow = None
    def wear(s, name, paint, f, **k): s.looks[name] = paint; return s.shell(name, f, **k)
    # ---------- the cut ----------
    def cut(s, g, later):
        f = g["f"][s.w]; F0 = s.F; hid = np.zeros(s.m, bool)
        for o in later: hid |= o["f"] > o["hide"]
        hid |= s.veil
        inside = f[F0] > 0; use = F0[inside.any(1) & ~hid[s.w][F0].all(1)]; off_ = np.linalg.norm(g["P"] - s.P, axis=1); soft_ = 0. if (g.get("plate") or g["bevel"] or g["name"] in ("boots", "tabi", "sandal", "sandals", "waraji", "shoes")) else 1.; loose = soft_ * np.clip((off_ - .006) / .030, 0, 1); cols = np.c_[g["P"][s.w], g["Nb"][s.w], s.UV, s.W[s.w], loose[s.w], f]; rows, faces, rim, memo = [], [], [], {}
        full = inside[inside.any(1) & ~hid[s.w][F0].all(1)].all(1); whole = use[full]; ids, inv = np.unique(whole, return_inverse=True); rows = list(cols[ids]); faces = list(map(tuple, inv.reshape(-1, 3))); memo = {(int(i), int(i)): k for k, i in enumerate(ids)}
        def vert(i, j=None):
            k = (i, i) if j is None else (min(i, j), max(i, j))
            if k not in memo: a, b = k; t = 0 if a == b else f[a] / (f[a] - f[b]); rows.append(cols[a] * (1 - t) + cols[b] * t); memo[k] = len(rows) - 1
            return memo[k]
        for tri in use[~full]:
            poly, cut = [], []
            for e in range(3):
                a, b = int(tri[e]), int(tri[(e + 1) % 3])
                if f[a] > 0: poly.append(vert(a))
                if (f[a] > 0) != (f[b] > 0): v_ = vert(a, b); poly.append(v_); cut.append((v_, f[a] > 0))
            faces += [(poly[0], poly[i], poly[i + 1]) for i in range(1, len(poly) - 1)]
            if len(cut) == 2: rim.append((cut[0][0], cut[1][0]) if cut[0][1] else (cut[1][0], cut[0][0]))
        R = np.array(rows); P, Nb, UV, W, lo_, ff = R[:, :3], L2(R[:, 3:6]), R[:, 6:8], R[:, 8:-2], R[:, -2], np.maximum(R[:, -1], 0); hv = float(np.clip((th_ := g["thick"]) - .0028, 0, .007) / .007); Fc = np.array(faces); th = g["thick"]
        if g["bevel"]: b = np.sqrt(np.clip(1 - (1 - np.clip(ff / .007, 0, 1)) ** 2, 0, 1)); P = P + Nb * (g["bevel"] * (b - 1))[:, None]
        on = s.norm(P, Fc, Nb); out_ = [(P, on, UV, W, Fc)]; two_ = lambda a: np.c_[a, np.full(len(a), hv)]; s.lo.append(two_(lo_))
        if len(rim):      # the hem: an edge as thick as the cloth and a strip of lining, so that nobody sees through a sleeve
            near = (ff[Fc] < g["lining"]).any(1); L = Fc[near]; ids, inv = np.unique(L, return_inverse=True); Pi = P[ids] - Nb[ids] * th; out_.append((Pi, -on[ids], UV[ids], W[ids], inv.reshape(-1, 3)[:, ::-1])); s.lo.append(two_(lo_[ids])); ed = np.array(rim); back = {int(i): k for k, i in enumerate(ids)}; ed = ed[[int(a) in back and int(b) in back for a, b in ed]]; a, b = P[ed[:, 0]], P[ed[:, 1]]; ia, ib = np.array([back[int(i)] for i in ed[:, 0]]), np.array([back[int(i)] for i in ed[:, 1]]); sn = L2(np.cross(b - a, Nb[ed[:, 0]])); acc = np.zeros_like(P); np.add.at(acc, ed[:, 0], sn); np.add.at(acc, ed[:, 1], sn); acc = L2(acc); top, k = np.unique(ed, return_inverse=True); k = k.reshape(-1, 2); n = len(top); Pr = np.concatenate([P[top], Pi[[back[int(i)] for i in top]]]); q = np.c_[k[:, 0], k[:, 0] + n, k[:, 1], k[:, 1], k[:, 0] + n, k[:, 1] + n].reshape(-1, 3); Nr = np.concatenate([acc[top], acc[top]]); fc = np.cross(Pr[q[:, 1]] - Pr[q[:, 0]], Pr[q[:, 2]] - Pr[q[:, 0]]); q = np.where(((fc * Nr[q[:, 0]]).sum(1) < 0)[:, None], q[:, ::-1], q); out_.append((Pr, Nr, np.concatenate([UV[top]] * 2), np.concatenate([W[top]] * 2), q)); s.lo.append(two_(np.concatenate([lo_[top]] * 2)))
        return out_
    def norm(s, P, F, like=None):
        k = np.unique(np.round(P * 30000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); a = np.zeros((k.max() + 1, 3)); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        for i in range(3): np.add.at(a, k[F[:, i]], n)
        return L2(a[k])
    # ---------- paint ----------
    def skin(s):
        """Skin for the whole body. Where the fighter's own picture shows skin it is kept; under his first clothes it is filled in from the rest."""
        if s.who in _skin: return _skin[s.who]
        rd = lambda n, z: cv2.resize(cv2.imread(f"{TEX}/{s.who}_{n}.png"), (z, z), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; c, o, n = rd("body", S), rd("body_orm", S), rd("body_n", S); d = np.load(f"{W_}/{s.who}_detail.npz"); have = cv2.resize(d["mask"], (S, S)) > 128; sk = (o[..., 2] > .82) & (o[..., 0] < .1) & have; sk = cv2.erode(sk.astype(np.uint8), np.ones((9, 9))) > 0; tone_ = np.median(c[sk], 0); up = lambda a, b: cv2.GaussianBlur(cv2.resize(a.astype(np.float32), (S, S)), (0, 0), b)
        h = d["h"]; cav = np.clip(1 + (h - cv2.GaussianBlur(h.astype(np.float32), (0, 0), 14)) / .0040 * .42, .6, 1.12); r = np.random.default_rng(3); mott = cv2.GaussianBlur(r.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 7) * .55 + cv2.GaussianBlur(r.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 1.2) * .10; fill = tone_ * (up(cav, 1)[..., None] ** np.array([1.35, 1.15, 1.])) * (1 + mott[..., None]); k = cv2.GaussianBlur(sk.astype(np.float32), (0, 0), 5)[..., None]; k = np.clip(k * 1.6 - .5, 0, 1)
        if s.who == "vikram": arm = (up(d["pos"][..., 0] * 1.0, .1) < -.225) & (up(d["pos"][..., 1], .1) > .70); k = np.maximum(k, cv2.GaussianBlur(cv2.dilate(arm.astype(np.uint8), np.ones((15, 15))).astype(np.float32), (0, 0), 2)[..., None])      # the alloy arm is part of him
        gx = np.gradient(cv2.GaussianBlur(up(h, 1), (0, 0), 1.5), axis=1); gy = np.gradient(cv2.GaussianBlur(up(h, 1), (0, 0), 1.5), axis=0); fn = np.stack([np.ones_like(gx), gy / .0009, -gx / .0009], -1); fn /= np.linalg.norm(fn, axis=2, keepdims=True); fn = fn * .5 + .5; ro = np.dstack([np.zeros((S, S)), np.full((S, S), np.median(o[..., 1][sk])), np.ones((S, S))]); pad = lambda im, v: np.concatenate([cv2.resize(im.astype(np.float32), (S, int(S * s.cutv)), interpolation=cv2.INTER_AREA), np.broadcast_to(np.asarray(v, np.float32), (S - int(S * s.cutv), S, 3))]); _skin.clear(); _skin[s.who] = (pad(c * k + fill * (1 - k), tone_), pad(o * k + ro * (1 - k), ro[0, 0]), pad(n * k + fn * (1 - k), (1, .5, .5))); return _skin[s.who]
    def picture(s):
        sk, orm, nrm = (a.copy() for a in s.skin()); w = s.w; ch = np.c_[s.P[w], *[np.minimum(g["f"][w], .3) for g in s.shells], *[s.wa[q][w] for q in "LR"], *[s.wl[q][w] for q in "LR"]]; px, m = raster(s.UV, ch, s.F, S); px, have = spread(px, m); on = have > 0; q = px[on].astype(np.float64); P = q[:, :3]; n = len(s.shells); fs = q[:, 3:3 + n]; wa, wl = {"L": q[:, 3 + n], "R": q[:, 4 + n]}, {"L": q[:, 5 + n], "R": q[:, 6 + n]}; c = s.coords(P); arm = np.maximum(wa["L"], wa["R"]) > .5; leg = np.maximum(wl["L"], wl["R"]) > .5; sd = np.where(P[:, 0] > 0, "L", "R")
        t, a, X, Y = np.zeros(len(P)), c["ta"].copy(), np.radians(c["ta"]) * .15, P[:, 1].copy()
        for z in "LR":
            for on_, C, r_ in ((arm & (sd == z), c["arm"][z], .055), (leg & (sd == z), c["leg"][z], .085)): t[on_] = C["t"][on_]; a[on_] = C["a"][on_]; X[on_] = np.radians(C["a"][on_]) * r_; Y[on_] = -np.where(C["t"] < 1, C["t"] * C["l"][0], C["l"][0] + (C["t"] - 1) * C["l"][1])[on_]
        base = types.SimpleNamespace(v=c["v"], ta=c["ta"], x=P[:, 0], y=P[:, 1], z=P[:, 2], cz=c["cz"], t=t, a=a, X=X, Y=Y, arm=arm, leg=leg, trunk=~arm & ~leg, left=P[:, 0] > 0, ax=np.abs(P[:, 0]), foot=leg & (t > 1.9), hand=arm & (t > 1.97), back=P[:, 2] < c["cz"])
        col, ro, me, hg, ck = sk[on][:, ::-1].copy(), orm[on][:, 1].copy(), orm[on][:, 0].copy(), np.zeros(len(P)), np.zeros(len(P)); skinny = orm[on][:, 2].copy(); alloy = me > .4
        for i, g in enumerate(s.shells):
            f = fs[:, i]; k = f > -.006; sh = np.exp(np.minimum(f, 0) / .011) * (f <= 0) * .42; col *= (1 - sh)[:, None]
            if not k.any(): continue
            p = types.SimpleNamespace(**{a_: (v_[k] if isinstance(v_, np.ndarray) else v_) for a_, v_ in vars(base).items()}, f=f[k]); o = s.looks[g["name"]](p); al = np.clip((f[k] + .006) / .003, 0, 1); col[k] = col[k] * (1 - al[:, None]) + np.clip(o[0], 0, 1) * al[:, None]; ro[k] = ro[k] * (1 - al) + o[1] * al; me[k] = me[k] * (1 - al) + o[2] * al; hg[k] = hg[k] * (1 - al) + (o[3] + .0012 * np.clip(f[k] / .003, 0, 1)) * al; ck[k] = np.maximum(ck[k], al)
        H = np.zeros((S, S), np.float32); H[on] = hg; y_ = int(s.cutv * S); H[y_:] = cv2.GaussianBlur(H[y_:], (0, 0), 2.4);      # the strip for neck and chest is coarse: the weave would turn into ribs there
        Pm = np.zeros((S, S, 3), np.float32); Pm[on] = P; tx = lambda ax_: np.clip(np.linalg.norm(np.gradient(cv2.GaussianBlur(Pm, (0, 0), 1), axis=ax_), axis=2), .0003, .004); blurH = cv2.GaussianBlur(H, (0, 0), .7); gx, gy = np.gradient(blurH, axis=1) / tx(1), np.gradient(blurH, axis=0) / tx(0); N = np.stack([np.ones_like(gx), np.clip(gy, -1.2, 1.2), np.clip(-gx, -1.2, 1.2)], -1); N /= np.linalg.norm(N, axis=2, keepdims=True); full = lambda v, d: (lambda A: (A.__setitem__(on, v), A)[1])(np.full((S, S) + np.shape(v)[1:], d, np.float32)); kk = full(ck, 0)[..., None]; cavity = np.clip(1 + (H - cv2.GaussianBlur(H, (0, 0), 5)) * 90, .7, 1.15)[..., None]; colr = full(col[:, ::-1], .3) * (1 - kk + kk * cavity)
        s.pic = dict(body=colr, body_n=nrm * (1 - kk) + (N * .5 + .5) * kk, body_orm=np.dstack([full(me, 0), full(ro, .8), full(skinny * (1 - ck), 0)]))
    def atlas(s):
        """Packs the patches of all loose pieces into one picture."""
        g = s.gear; A = 1024; k = 1.0; first = {}; same = {i: first.setdefault(p["share"], i) for i, p in enumerate(g) if "share" in p}
        while True:
            x = y = row = 0; ok = True; spot = {}
            for i in sorted([i for i in range(len(g)) if same.get(i, i) == i], key=lambda i: -g[i]["size"][1]):
                w, h = max(12, int(g[i]["size"][0] * k)), max(12, int(g[i]["size"][1] * k)); w = min(w, A - 8)
                if x + w + 6 > A: x, y, row = 0, y + row + 6, 0
                if y + h + 6 > A: ok = False; break
                spot[i] = (x + 3, y + 3, w, h); x += w + 6; row = max(row, h)
            if ok: break
            k *= .94
        col, ro, me, hg = np.full((A, A, 3), .3, np.float32), np.full((A, A), .8, np.float32), np.zeros((A, A), np.float32), np.zeros((A, A), np.float32); nor = np.zeros((A, A, 3), np.float32); nor[..., 0] = 1
        for i, (x, y, w, h) in spot.items():
            P = g[i]["P"]; wm = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1).max(); hm = np.linalg.norm(np.diff(P, axis=0), axis=2).sum(0).max(); u, v = np.meshgrid((np.arange(-3, w + 3) + .5) / w, (np.arange(-3, h + 3) + .5) / h); o = g[i]["paint"](np.clip(u, 0, 1).ravel(), np.clip(v, 0, 1).ravel(), wm, hm); sh = (h + 6, w + 6); c_, r_, m_, h_ = o[0].reshape(sh + (3,)), *(np.broadcast_to(q, (sh[0] * sh[1],)).reshape(sh) for q in o[1:]); sl = np.s_[y - 3:y + h + 3, x - 3:x + w + 3]; H = cv2.GaussianBlur(h_.astype(np.float32), (0, 0), .7); gx, gy = np.gradient(H, axis=1) / (wm / w), np.gradient(H, axis=0) / (hm / h); n = np.stack([np.ones_like(gx), np.clip(gy, -1.2, 1.2), np.clip(-gx, -1.2, 1.2)], -1); nor[sl] = n / np.linalg.norm(n, axis=2, keepdims=True); col[sl] = np.clip(c_, 0, 1)[..., ::-1]; ro[sl] = r_; me[sl] = m_
        s.pic.update(gear=col, gear_n=nor * .5 + .5, gear_orm=np.dstack([me, ro, np.zeros((A, A))])); at = {i: (x / A, y / A, w / A, h / A) for i, (x, y, w, h) in spot.items()}; return {i: at[same.get(i, i)] for i in range(len(g))}
    # ---------- the mesh ----------
    def build(s, path):
        parts = []; s.lo = []; hid = np.zeros(s.m, bool)
        for g in s.shells: hid |= g["f"] > g["hide"]
        hid |= s.veil
        keep = s.F[:s.nskin]; keep = keep[~hid[s.w][keep].all(1)]
        if len(keep): ids, inv = np.unique(keep, return_inverse=True); Fk = inv.reshape(-1, 3); parts.append((s.bare()[ids], s.N[s.w][ids], s.UV[ids], s.W[s.w][ids], Fk)); s.lo.append(np.zeros((len(ids), 2)))
        for i, g in enumerate(s.shells): parts += s.cut(g, s.shells[i + 1:])
        s.picture(); body = s.join(parts); prims = [("body", *body, np.concatenate(s.lo))]
        if s.gear:
            at = s.atlas(); parts, sway, cnt = [], [], []
            for i, g in enumerate(s.gear):
                was_ = len(sway)
                P, W = g["P"], g["W"]; nr, nc = P.shape[:2]; du = np.gradient(P, axis=1); 
                if g["closed"]: du[:, 0] = du[:, -1] = (P[:, 1] - P[:, -2]) / 2
                dv = np.gradient(P, axis=0); N = L2(np.cross(dv, du)); x, y, w, h = at[i]; u, v = np.meshgrid(np.linspace(0, 1, nc), np.linspace(0, 1, nr)) if "uv" not in g else (g["uv"][..., 0], g["uv"][..., 1]); UV = np.stack([x + u * w, y + v * h], -1); k = np.arange(nr * nc).reshape(nr, nc); q = np.stack([k[:-1, :-1], k[1:, :-1], k[:-1, 1:], k[:-1, 1:], k[1:, :-1], k[1:, 1:]], -1).reshape(-1, 3); r = lambda a: a.reshape(nr * nc, -1); P1, N1 = r(P), r(N); fc = np.cross(P1[q[:, 1]] - P1[q[:, 0]], P1[q[:, 2]] - P1[q[:, 0]]); q = np.where(((fc * N1[q[:, 0]]).sum(1) < 0)[:, None], q[:, ::-1], q)
                if g["flip"]: 
                    c = P1.reshape(nr, nc, 3).mean(0); d = np.sign(((P1 - np.tile(c, (nr, 1))) * N1).sum()); N1 = N1 * d; q = q if d > 0 else q[:, ::-1]
                elif "uv" in g: d = np.sign(((P1 - P1.mean(0)) * N1).sum()); N1 = N1 * d; q = q if d > 0 else q[:, ::-1]
                elif g["name"].startswith("sole"): d = np.sign(((P1 - P1.mean(0)) * N1).sum()); N1 = N1 * d; q = q if d > 0 else q[:, ::-1]
                else:      # outside faces away from the body
                    d = np.sign(((P1 - s.axis(P1)) * N1).sum()); N1 = N1 * d; q = q if d > 0 else q[:, ::-1]
                parts.append((P1, N1, r(UV), r(W), q)); sway.append(r(g["sway"])[:, 0])
                if g["two"]:
                    P2 = P1 - N1 * g["thick"]; parts.append((P2, -N1, r(UV), r(W), q[:, ::-1])); sway.append(r(g["sway"])[:, 0]); lo = ([k[0], k[-1]] if g["closed"] else [np.concatenate([k[0], k[1:, -1], k[-1, ::-1][1:], k[::-1, 0][1:]])])
                    for e in lo: n = len(e); Pe = np.concatenate([P1[e], P2[e]]); i_ = np.arange(n - 1); qe = np.concatenate([np.c_[i_, i_ + n, i_ + 1], np.c_[i_ + 1, i_ + n, i_ + n + 1]]); c = P1.mean(0); mid = L2(P1[e] - np.where(True, P1.reshape(nr, nc, 3)[np.clip(e // nc, 1, nr - 2), np.clip(e % nc, 1, nc - 2)], 0)); Ne = np.concatenate([mid, mid]); fc = np.cross(Pe[qe[:, 1]] - Pe[qe[:, 0]], Pe[qe[:, 2]] - Pe[qe[:, 0]]); qe = np.where(((fc * Ne[qe[:, 0]]).sum(1) < 0)[:, None], qe[:, ::-1], qe); parts.append((Pe, Ne, np.concatenate([r(UV)[e]] * 2), np.concatenate([r(W)[e]] * 2), qe)); sway.append(np.concatenate([r(g["sway"])[e, 0]] * 2))
                cnt.append(sway[was_:])
            hv_ = []; [hv_.append(np.full(len(a), np.clip((g["thick"] - .0028) / .007, 0, 1))) for g, n_ in zip(s.gear, cnt) for a in n_]; prims.append(("gear", *s.join(parts), np.c_[np.concatenate(sway), np.concatenate(hv_)]))
        s.write(path, prims); return {n: len(F) for n, _, _, _, _, F, _ in prims}
    def axis(s, P):
        """The nearest point on the skeleton's middle lines."""
        J = s.jt; seg = [("Pelvis", "Spine2"), ("Spine2", "Head")] + [(f"{q} {a}", f"{q} {b}") for q in "LR" for a, b in (("UpperArm", "Forearm"), ("Forearm", "Hand"), ("Thigh", "Calf"), ("Calf", "Foot"), ("Foot", "Toe0"))]; best = np.full(len(P), 9.); o = np.zeros_like(P)
        if len(P) > 300 and np.ptp(P[:, 0]) > .22: return np.c_[0 * P[:, 0], P[:, 1], np.full(len(P), J["Pelvis"][2])]
        for a, b in seg: d = J[b] - J[a]; t = np.clip((P - J[a]) @ d / (d @ d), 0, 1); q = J[a] + np.outer(t, d); r = np.linalg.norm(P - q, axis=1); k = r < best; best[k] = r[k]; o[k] = q[k]
        return o
    def join(s, parts):
        o = 0; F = []
        for p in parts: F.append(p[4] + o); o += len(p[0])
        return (*[np.concatenate([p[i] for p in parts]) for i in range(4)], np.concatenate(F))
    def write(s, path, prims):
        buf = bytearray(); views, accs = [], []
        def put(a, typ, ct="<f4", mm=False):
            a = np.ascontiguousarray(a, ct)
            while len(buf) % 4: buf.append(0)
            views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes)); buf.extend(a.tobytes()); r = dict(bufferView=len(views) - 1, componentType={"<f4": 5126, "<u2": 5123, "<u4": 5125}[ct], count=len(a), type=typ)
            if mm: r.update(min=a.min(0).tolist(), max=a.max(0).tolist())
            accs.append(r); return len(accs) - 1
        meshes, mats = [], []
        for i, (n, P, N, UV, W, F, sw) in enumerate(prims):
            o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); w = w / w.sum(1, keepdims=True); at = dict(POSITION=put(P * s.scale, "VEC3", mm=True), NORMAL=put(N, "VEC3"), TEXCOORD_0=put(UV, "VEC2"), JOINTS_0=put(o, "VEC4", "<u2"), WEIGHTS_0=put(w, "VEC4"))
            if sw is not None: at["TEXCOORD_1"] = put(sw, "VEC2")
            meshes.append(dict(name=n, primitives=[dict(attributes=at, indices=put(F.reshape(-1, 1), "SCALAR", "<u4"), material=i)])); mats.append(dict(name=n, pbrMetallicRoughness={}))
        nb = len(s.jn); W = np.linalg.inv(s.ibm); nodes = [dict(name="Bip01 " + a if a != "Bip01" else a, matrix=W[i].T.reshape(-1).tolist()) for i, a in enumerate(s.jn)] + [dict(name=m["name"], mesh=i, skin=0) for i, m in enumerate(meshes)]; g = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, skins=[dict(joints=list(range(nb)), inverseBindMatrices=put(s.ibm.transpose(0, 2, 1).reshape(-1, 16), "MAT4"))], accessors=accs, bufferViews=views)
        g["buffers"] = [dict(byteLength=len(buf))]; js = json.dumps(g, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4); buf += b"\0" * (-len(buf) % 4); open(path + ".glb", "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(buf)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(buf), 0x004E4942) + bytes(buf))
        for n, a in s.pic.items(): cv2.imwrite(f"{path}_{n}.png", (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
