"""Hard surfaces: bent plates with bevelled edges, boxy tubes, pistons and joints, each with its own patch of paint."""
from lib import *
class Kit:
    def __init__(s, body, A=2048, px=1500): s.b, s.A, s.px = body, A, px; s.parts = []; s.patches = {}; s.mirror = False
    def wt(s, w, P):
        """Weights: a bone, a dict of bones, or a function of the points."""
        W = np.zeros((len(P), len(s.b.jn)))
        w = w(P) if callable(w) else w; w = {w: 1.} if isinstance(w, str) else w
        for k, v in w.items(): W[:, s.b.jn.index(k)] += v
        return W / W.sum(1, keepdims=True)
    def add(s, P, F, uv, size, w, paint, key, to="body", moves=0.):
        """uv: 0..1 on the patch, size: metres it covers."""
        P = np.asarray(P, float); F = np.asarray(F, int); W = s.wt(w, P); both = s.mirror
        if key not in s.patches: s.patches[key] = dict(size=size, paint=paint)
        s.parts.append(dict(P=P, F=F, uv=uv, W=W, key=key, to=to, moves=np.broadcast_to(moves, len(P)).copy()))
        if both:
            Q = P * [-1, 1, 1]; W2 = np.zeros_like(W)
            for i, a in enumerate(s.b.jn): W2[:, s.b.jn.index("R" + a[1:] if a.startswith("L ") else "L" + a[1:] if a.startswith("R ") else a)] = W[:, i]
            s.parts.append(dict(P=Q, F=F[:, ::-1], uv=uv, W=W2, key=key, to=to, moves=np.broadcast_to(moves, len(P)).copy()))
    def slab(s, O, X, Y, line, th, w, paint, key, bevel=.006, rx=0, ry=0, step=.03, foot=.0, closed=False, **k):
        """A plate: outline in its own plane (metres), bent about both axes, th thick."""
        X, Y = L2(np.asarray(X, float)), np.asarray(Y, float); Y = L2(Y - X * (X @ Y)); Z = np.cross(X, Y); L = []; line = np.array(line, float)
        if closed: foot = 0.
        a2 = (line[:, 0] * np.roll(line[:, 1], -1) - np.roll(line[:, 0], -1) * line[:, 1]).sum(); line = line if a2 > 0 else line[::-1]
        for a, c in zip(line, np.roll(line, -1, 0)): n = max(1, int(np.ceil(np.linalg.norm(c - a) / step))); L += [a + (c - a) * i / n for i in range(n)]
        L = np.array(L); m = len(L); c = line.mean(0); lo, hi = L.min(0), L.max(0); sz = hi - lo; r = np.linalg.norm(L - c, axis=1, keepdims=True); ins = lambda q: L - (L - c) / r * np.minimum(q * 1.25, r * .9); rows = [(L, -foot), (L, th - bevel), (ins(bevel * .35), th - bevel * .32), (ins(bevel), th)]; e = ins(bevel)
        for f in (.72, .42, .16): rows.append((c + (e - c) * f, th))
        nt = len(rows)
        if closed: rows += [(L, 0.)] + [(c + (L - c) * f, 0.) for f in (.92, .55, .15)]
        P, uv, F = [], [], []
        for q, z in rows: x, y = q.T; z = np.full(m, float(z)); (x, z) = ((rx + z) * np.sin(x / rx), (rx + z) * np.cos(x / rx) - rx) if rx else (x, z); (y, z) = ((ry + z) * np.sin(y / ry), (ry + z) * np.cos(y / ry) - ry) if ry else (y, z); P.append(np.asarray(O) + x[:, None] * X + y[:, None] * Y + z[:, None] * Z); uv.append((q - lo) / sz)
        cc = np.array([[c[0], c[1]]]); x, y, z = cc[0, 0], cc[0, 1], th; (x, z) = ((rx + z) * np.sin(x / rx), (rx + z) * np.cos(x / rx) - rx) if rx else (x, z); (y, z) = ((ry + z) * np.sin(y / ry), (ry + z) * np.cos(y / ry) - ry) if ry else (y, z); P.append((np.asarray(O) + x * X + y * Y + z * Z)[None]); uv.append((cc - lo) / sz); i = np.arange(m); j = (i + 1) % m
        for a in [a for a in range(len(rows) - 1) if a != nt - 1]: sg_ = 1 if a < nt else -1; F += [np.c_[a * m + i, a * m + j, (a + 1) * m + i][:, ::sg_], np.c_[a * m + j, (a + 1) * m + j, (a + 1) * m + i][:, ::sg_]]
        F.append(np.c_[(nt - 1) * m + i, (nt - 1) * m + j, np.full(m, len(rows) * m)]); s.add(np.concatenate(P), np.concatenate(F), np.concatenate(uv), tuple(sz), w, (paint, (line - lo) / sz), key, **k); return Z
    def tube(s, A, B, rows, w, paint, key, front=(0, 0, 1), M=20, n=2., cap=.35, **k):
        """Along A to B. rows: (place 0..1, half width across, half depth, shift across, shift in depth[, squareness])."""
        A, B = np.asarray(A, float), np.asarray(B, float); d = B - A; Ln = np.linalg.norm(d); d = d / Ln; f = np.asarray(front, float); f = L2(f - d * (d @ f)); r = np.cross(d, f); r = r if abs(r[0]) < 1e-6 or r[0] > 0 else -r; a = np.linspace(0, 2 * np.pi, M + 1); P, uv, F = [], [], []; per = 0; rows = [tuple(x) + (0,) * (5 - len(x)) if len(x) < 5 else tuple(x) for x in rows]; R = [(rows[0][0], rows[0][1] * cap, rows[0][2] * cap, *rows[0][3:])] + rows + [(rows[-1][0], rows[-1][1] * cap, rows[-1][2] * cap, *rows[-1][3:])] if cap else rows
        for t, hx, hz, ox, oz, *q in R: q = q[0] if q else n; c, z = np.sin(a), np.cos(a); x = np.sign(c) * np.abs(c) ** (2 / q) * hx + ox; y = np.sign(z) * np.abs(z) ** (2 / q) * hz + oz; P.append(A + d * t * Ln + x[:, None] * r + y[:, None] * f); per = max(per, 2 * np.pi * (hx + hz) / 2); uv.append(np.c_[a / (2 * np.pi), np.full(M + 1, t)])
        v = np.r_[0, np.cumsum([np.linalg.norm(P[i + 1] - P[i], axis=1).mean() for i in range(len(P) - 1)])]; v /= max(v[-1], 1e-6)
        for i in range(len(uv)): uv[i][:, 1] = v[i]
        i = np.arange(M)
        for j in range(len(R) - 1): F += [np.c_[j * (M + 1) + i, j * (M + 1) + i + 1, (j + 1) * (M + 1) + i], np.c_[j * (M + 1) + i + 1, (j + 1) * (M + 1) + i + 1, (j + 1) * (M + 1) + i]]
        P, F = np.concatenate(P), np.concatenate(F); fc = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); ctr = P[F].mean(1); ax = A + np.outer((ctr - A) @ d, d); 
        if ((fc * (ctr - ax)).sum(1)).sum() < 0: F = F[:, ::-1]
        s.add(P, F, np.concatenate(uv), (per, Ln * (v[-1] if False else 1)), w, (paint, None), key, **k)
    def cable(s, pts, rad, w, paint, key, M=8, **k):
        from scipy.interpolate import CubicSpline; pts = np.array(pts, float); t = np.linspace(0, 1, len(pts)); q = np.linspace(0, 1, 12); C = CubicSpline(t, pts)(q); T = L2(np.gradient(C, axis=0)); e = L2(np.cross(T, [.2, .3, 1.])); g = np.cross(e, T); a = np.linspace(0, 2 * np.pi, M + 1); P = C[:, None] + (np.cos(a)[None, :, None] * e[:, None] + np.sin(a)[None, :, None] * g[:, None]) * rad; i, j = np.meshgrid(np.arange(11), np.arange(M), indexing="ij"); A = (i * (M + 1) + j).ravel(); F = np.concatenate([np.c_[A, A + 1, A + M + 1], np.c_[A + 1, A + M + 2, A + M + 1]]); P = P.reshape(-1, 3); fc = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if (fc * (P[F].mean(1) - np.repeat(C[:-1], 1, 0)[i.ravel().repeat(1)][np.r_[np.arange(len(A)), np.arange(len(A))]])).sum() > 0 else F[:, ::-1]; uv = np.stack(np.meshgrid(np.linspace(0, 1, M + 1), q), -1).reshape(-1, 2); s.add(P, F, uv, (2 * np.pi * rad, np.linalg.norm(np.diff(C, axis=0), axis=1).sum()), w, (paint, None), key, **k)
    # ---------- pictures ----------
    def atlas(s):
        """Packs every patch into one picture and paints it."""
        K = list(s.patches); k = 1.0
        while True:
            x = y = row = 0; at = {}; ok = True
            for q in sorted(K, key=lambda q: -s.patches[q]["size"][1]):
                w, h = (int(np.clip(v * s.px * k, 14, s.A - 10)) for v in s.patches[q]["size"])
                if x + w + 8 > s.A: x, y, row = 0, y + row, 0
                if y + h + 8 > s.A: ok = False; break
                at[q] = (x + 4, y + 4, w, h); x += w + 8; row = max(row, h + 8)
            if ok: break
            k *= .95
        A = s.A; c, e, r, m, hh = np.zeros((A, A, 3), np.float32) + .05, np.zeros((A, A, 3), np.float32), np.full((A, A), .5, np.float32), np.ones((A, A), np.float32), np.zeros((A, A), np.float32); s.at = at; print("  patches", len(K), "scale", round(k, 2))
        for i, q in enumerate(K):
            x, y, w, h = at[q]; W_m, H_m = s.patches[q]["size"]; paint, line = s.patches[q]["paint"]; u, v = np.meshgrid((np.arange(-4, w + 4) + .5) / w, (np.arange(-4, h + 4) + .5) / h); X, Y = u * W_m, v * H_m
            if line is None: d = np.minimum(Y, H_m - Y)
            else: ms = np.zeros((h + 8, w + 8), np.uint8); cv2.fillPoly(ms, [np.round((line * [w, h] + 4) * 16).astype(np.int32)], 1, cv2.LINE_8, 4); d = cv2.distanceTransform(np.pad(ms, 1), cv2.DIST_L2, 5)[1:-1, 1:-1] * (W_m / w)
            o = paint(X.ravel(), Y.ravel(), d.ravel(), W_m, H_m, np.random.default_rng(i + 5), line); z = (slice(y - 4, y + h + 4), slice(x - 4, x + w + 4)); sh = (h + 8, w + 8); c[z], e[z], r[z], m[z], hh[z] = o[0].reshape(*sh, 3), o[1].reshape(*sh, 3), o[2].reshape(sh), o[3].reshape(sh), o[4].reshape(sh)
        px = 1 / (s.px * k); gx, gy = np.gradient(blur(hh, .7), axis=1) / px, np.gradient(blur(hh, .7), axis=0) / px; n = np.dstack([np.ones_like(gx), np.clip(gy, -1.5, 1.5), np.clip(-gx, -1.5, 1.5)]); return c, e, orm(r, m), n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
    def mesh(s, to, name, crease=36, targets=None):
        """Joins the pieces for one mesh. Edges sharper than `crease` degrees stay sharp."""
        L = [p for p in s.parts if p["to"] == to]; P, UV, W, mv, F, o = [], [], [], [], [], 0
        for p in L: x, y, w, h = s.at[p["key"]]; P.append(p["P"]); UV.append(np.c_[(x + p["uv"][:, 0] * w) / s.A, (y + p["uv"][:, 1] * h) / s.A]); W.append(p["W"]); mv.append(p["moves"]); F.append(p["F"] + o); o += len(p["P"])
        P, UV, W, mv, F = map(np.concatenate, (P, UV, W, mv, F)); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); ar = np.linalg.norm(fn, axis=1); ok = ar > 1e-10; F, fn = F[ok], fn[ok]; un = L2(fn); cr = F.ravel(); own = np.repeat(np.arange(len(F)), 3); part = np.repeat(np.arange(len(L)), [len(p["P"]) for p in L]); key = np.unique(np.c_[np.round(P * 20000).astype(np.int64), part], axis=0, return_inverse=True)[1].ravel()[cr]; od = np.argsort(key, kind="stable"); cut = np.r_[0, np.where(np.diff(key[od]))[0] + 1, len(od)]; N = np.zeros((len(cr), 3)); lim = np.cos(np.radians(crease))
        for a, b_ in zip(cut[:-1], cut[1:]): g = od[a:b_]; q = own[g]; k = (un[q] @ un[q].T) > lim; N[g] = k.astype(float) @ fn[q]
        N = L2(N); rows = np.c_[cr, np.round(N * 40).astype(int)]; u, first, inv = np.unique(rows, axis=0, return_index=True, return_inverse=True); v = cr[first]; m = Mesh(name, P[v], N[first], UV[v], W[v], inv.reshape(-1, 3)); m.mv = mv[v]; return m
