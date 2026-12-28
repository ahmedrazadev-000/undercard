"""The naked body of one fighter and everything needed to dress it: coordinates along the limbs, smooth beds for cloth, outlines, and the output mesh."""
import numpy as np, ctypes, cv2; from scipy import sparse; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter1d
W_ = "/home/claude/work"; L2 = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12); G = lambda x, s: np.exp(-(np.asarray(x) / s) ** 2); BIG = 9.0
sm = lambda x, a, b: np.clip((np.asarray(x) - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((np.asarray(x) - a) / (b - a), 0, 1)); ip = lambda x, a: np.interp(x, *zip(*a)) if isinstance(a, (list, tuple)) else np.full(np.shape(x), float(a))
LIB = ctypes.CDLL("/tmp/raster.so"); FP = np.ctypeslib.ndpointer(np.float32, flags="C"); LIB.raster.argtypes = [FP, FP, np.ctypeslib.ndpointer(np.int32, flags="C"), ctypes.c_int, ctypes.c_int, ctypes.c_int, FP, np.ctypeslib.ndpointer(np.uint8, flags="C")]
def raster(uv, ch, F, S): K = ch.shape[1]; o = np.zeros((S, S, K), np.float32); m = np.zeros((S, S), np.uint8); LIB.raster(np.ascontiguousarray(uv, np.float32), np.ascontiguousarray(ch, np.float32), np.ascontiguousarray(F, np.int32), len(F), K, S, o, m); return o, m
class Body:
    def __init__(s, who):
        z = np.load(f"{W_}/bare/{who}.npz"); s.who = who; s.scale = float(z["scale"]); s.jn = [str(a) for a in z["jn"]]; s.jt = {a: z["jt"][i] for i, a in enumerate(s.jn)}; s.ibm = z["ibm"]; s.UV, s.F, s.w = z["UV"][:, :2], z["F"], z["weld"]; m = s.w.max() + 1; s.m = m
        # the chest and neck belong to the head model: add them here as a place where cloth can lie, never as skin
        hP, hW, hUV, hF, J0 = z["hP"], z["hW"], z["hUV"], z["hF"], dict(zip(s.jn, z["jt"])); low = hW[:, [i for i, a in enumerate(s.jn) if a in ("Neck", "Spine2", "Spine1", "L Clavicle", "R Clavicle")]].sum(1); keep = (low[hF] > .12).all(1) & (hUV[hF][:, :, 1] > .40).all(1) & (hP[hF][:, :, 1] < J0["Head"][1] + .02).all(1) & ~((hUV[hF][:, :, 0] < .16) & (hUV[hF][:, :, 1] > .60)).any(1); hf = hF[keep]; ids, inv = np.unique(hf, return_inverse=True); hf = inv.reshape(-1, 3); p = hP[ids]; mh = np.unique(np.round(p * 20000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); Ph = np.zeros((mh.max() + 1, 3)); Ph[mh] = p; nb = len(s.UV); f0 = s.w[s.F]; ee, cc = np.unique(np.sort(np.concatenate([f0[:, [0, 1]], f0[:, [1, 2]], f0[:, [2, 0]]]), 1), axis=0, return_counts=True); rim = np.unique(ee[cc == 1]); Pb = np.zeros((m, 3)); Pb[s.w] = z["P"]; fh = mh[hf]; eh, ch_ = np.unique(np.sort(np.concatenate([fh[:, [0, 1]], fh[:, [1, 2]], fh[:, [2, 0]]]), 1), axis=0, return_counts=True); rh = np.unique(eh[ch_ == 1]); d, i = cKDTree(Pb[rim]).query(Ph[rh]); new = np.arange(len(Ph)) + m; ok = d < .0025; new[rh[ok]] = rim[i[ok]]; u, new = np.unique(np.r_[np.arange(m), new], return_inverse=True); new = new[m:]; a_ = np.arctan2(p[:, 0], p[:, 2] - J0["Neck"][2] + .02); y0, y1 = p[:, 1].min() - .003, p[:, 1].max() + .003; s.cutv = .875; uvh = np.c_[.5 + a_ / (2 * np.pi) * .98, s.cutv + .008 + (1 - (p[:, 1] - y0) / (y1 - y0)) * (1 - s.cutv - .012)]
        wrap = np.ptp(uvh[hf][:, :, 0], axis=1) > .5; hf = hf[~wrap] if wrap.sum() < 4 else hf      # the few triangles behind the neck that cross the seam of the unrolled strip
        s.split = None
        if wrap.sum() >= 4: q = hF[keep][wrap]; ex = inv.reshape(-1, 3)[wrap]; uu2, iv2 = np.unique(ex, return_inverse=True); add = uvh[uu2].copy(); add[:, 0] = np.where(add[:, 0] < .5, .999, add[:, 0]); hf = np.concatenate([inv.reshape(-1, 3)[~wrap], iv2.reshape(-1, 3) + len(ids)]); uvh = np.concatenate([uvh, add]); new = np.r_[new[mh], new[mh][uu2]]; src = np.r_[ids, ids[uu2]]
        else: new = new[mh]; src = ids
        s.nbody, s.nbib = nb, len(src); s.nskin = len(s.F); ext = {k: hh[src] for k, hh in (("P", hP), ("N", z["hN"]), ("R0", hP), ("W", hW))}; z = {**{k: z[k] for k in z.files}}; body_uv = s.UV.copy(); body_uv[:, 1] *= s.cutv; s.F = np.concatenate([s.F, hf + nb]); s.UV = np.concatenate([body_uv, uvh]); 
        for k in ext: z[k] = np.concatenate([ext[k], z[k]])[np.r_[np.arange(len(src), len(src) + nb), np.arange(len(src))]]
        s.w = np.r_[s.w, new]; m = s.w.max() + 1; s.m = m; order = np.r_[np.arange(nb, len(s.w)), np.arange(nb)]      # where both exist, the body's own point counts
        def weld(a): o = np.zeros((m, a.shape[1])); o[s.w[order]] = a[order]; return o
        s.P, s.N, s.R, s.W = weld(z["P"]), L2(weld(z["N"])), weld(z["R0"]), weld(z["W"]); s.W /= s.W.sum(1, keepdims=True);
        from scipy.sparse.csgraph import connected_components; f = s.w[s.F]; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); comp = connected_components(sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (m, m)), False)[1]; main = np.bincount(comp).argmax(); ok = comp[f[:, 0]] == main; s.nskin = int(ok[:s.nskin].sum()); s.F = s.F[ok]; s.close()
        f = s.w[s.F]; e = np.unique(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]], f[:, [1, 0]], f[:, [2, 1]], f[:, [0, 2]]]), axis=0); A = sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (m, m)); s.adj = sparse.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
        s.tee = np.zeros((0, 4))
        if who == 'aya': s.own_feet('lin')
        uu, cc = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0, return_counts=True); s.edge = np.zeros(m, bool); s.edge[uu[cc == 1].ravel()] = True; s.edge &= s.P[:, 1] > s.jt['Neck'][1] - .01; s.hP, s.hW, s.hUV, s.hF, s.hN = z["hP"], z["hW"], z["hUV"], z["hF"], z["hN"]
        ws = lambda n: s.W[:, [i for i, a in enumerate(s.jn) if a in n or any(a.startswith(q) for q in n if q.endswith("*"))]].sum(1); s.ws = ws; J = s.jt; s.sh = (J["L UpperArm"][1] + J["R UpperArm"][1]) / 2; s.hip = J["L Thigh"][1]; s.T = s.sh - s.hip
        fin = lambda q: [i for i, a in enumerate(s.jn) if a.startswith(q) and ("Finger" in a or "Hand" in a)]; toe = lambda q: [i for i, a in enumerate(s.jn) if a.startswith(q) and ("Foot" in a or "Toe" in a)]
        s.wh = {q: s.W[:, fin(q)].sum(1) for q in "LR"}; s.wft = {q: s.W[:, toe(q)].sum(1) for q in "LR"}; s.wa = {q: ws([f"{q} UpperArm", f"{q} Forearm"]) + s.wh[q] for q in "LR"}; s.wl = {q: ws([f"{q} Thigh", f"{q} Calf"]) + s.wft[q] for q in "LR"}; s.c = s.coords(s.P); s.beds = {}
        med = lambda C, w, lo, hi: float(np.median(np.concatenate([C[q]["R"][(w[q] > .8) & (C[q]["t"] > lo) & (C[q]["t"] < hi)] for q in "LR"]))); s.kl = .5 + .5 * (med(s.c["leg"], s.wl, .3, .5) / .0981 * .6 + med(s.c["leg"], s.wl, 1.2, 1.5) / .0673 * .4); s.ka = .4 + .6 * med(s.c["arm"], s.wa, .3, .7) / .0843
        s.out = s.calm().copy(); s.cover = np.full(m, -BIG); s.veil = np.zeros(m, bool); s.shells = []; s.gear = []; s.neckP = np.concatenate([s.P[s.P[:, 1] > s.sh - .05], s.hP[(s.hUV[:, 1] > .40) & (s.hP[:, 1] < J["Head"][1])]])
    def chain(s, P, a, b, c):
        """Position along two bones (0..1 the first, 1..2 the second, beyond 2 hand or foot), the nearest point on them, and the direction round them (0 front, 90 outside)."""
        A, B, C = s.jt[a], s.jt[b], s.jt[c]; d1, d2 = B - A, C - B; l1, l2 = np.linalg.norm(d1), np.linalg.norm(d2); d1, d2 = d1 / l1, d2 / l2; t1, t2 = (P - A) @ d1 / l1, (P - B) @ d2 / l2; mid = L2((d1 + d2)[None])[0]; low = (P - B) @ mid > 0; t = np.where(low, 1 + np.maximum(t2, 0), np.minimum(t1, 1)); ax = np.where(low[:, None], B + np.outer(np.clip(t2, -.3, 1.6) * l2, d2), A + np.outer(np.clip(t1, -.3, 1.2) * l1, d1)); d = np.where(low[:, None], d2, d1); r = P - ax; r = r - (r * d).sum(1, keepdims=True) * d
        fz = np.array([0, 0, 1.]); e0 = L2(fz - (d @ fz)[:, None] * d); e1 = np.cross(d, e0); sg = 1 if a[0] == "L" else -1; e1 = e1 * np.sign((e1 * np.array([sg, .4, 0])).sum(1, keepdims=True) + 1e-9); return dict(t=t, ax=ax, r=r, R=np.linalg.norm(r, axis=1), a=np.degrees(np.arctan2((r * e1).sum(1), (r * e0).sum(1))), L=np.where(low, l2, l1), d=d, e0=e0, e1=e1, l=(l1, l2))
    def coords(s, P):
        c = dict(v=(P[:, 1] - s.hip) / s.T, arm={q: s.chain(P, f"{q} UpperArm", f"{q} Forearm", f"{q} Hand") for q in "LR"}, leg={q: s.chain(P, f"{q} Thigh", f"{q} Calf", f"{q} Foot") for q in "LR"}); cz = np.interp(c["v"], [-.2, .2, .6, 1.0], [s.jt["Pelvis"][2], s.jt["Spine1"][2], s.jt["Spine2"][2] - .005, s.jt["Neck"][2]]); c["cz"] = cz; c["ta"] = np.degrees(np.arctan2(P[:, 0], P[:, 2] - cz)); return c
    def own_feet(s, other):
        """Her source model stands in long trousers over shoes, with no feet inside. The folded hem is pulled taut, then laid on the feet of a fighter with the same skeleton."""
        z = np.load(f"{W_}/bare/{other}.npz"); jn = [str(a) for a in z["jn"]]; f = z["F"]; P = z["P"]; leg = [i for i, a in enumerate(jn) if a.endswith(("Thigh", "Calf", "Foot", "Toe0"))]; low = (P[f][:, :, 1] < .84).all(1) & (z["W"][f][:, :, leg].sum(2) > .5).all(1); f = f[low]
        r = np.random.default_rng(1); k = np.repeat(np.arange(len(f)), 12); b = r.dirichlet((1, 1, 1), len(k)); pts = np.concatenate([(P[f[k]] * b[:, :, None]).sum(1), P[np.unique(f)]]); wts = np.concatenate([(z["W"][f[k]] * b[:, :, None]).sum(1), z["W"][np.unique(f)]]); tree = cKDTree(pts)
        mine = [i for i, a in enumerate(s.jn) if a.endswith(("Thigh", "Calf", "Foot", "Toe0"))]; armw = s.W[:, [i for i, a in enumerate(s.jn) if 'Arm' in a or 'arm' in a or 'Hand' in a or 'Finger' in a]].sum(1); k = (armw < .3) & (s.P[:, 1] < .82); hold = ~k | (s.P[:, 1] > .78) | (s.P[:, 1] < .022) | ((s.P[:, 2] > .045) & (s.P[:, 1] < .06)); V = s.P.copy()
        ys = np.arange(.05, .84, .01); ang = np.linspace(-np.pi, np.pi, 49); side = np.where(V[:, 0] > 0, 1, -1); C, R = {}, {}      # the other leg in level slices: its middle, and how far out it reaches all round
        for sg in (1, -1):
            c, r_ = [], []
            for y in ys: q = pts[(np.abs(pts[:, 1] - y) < .010) & (pts[:, 0] * sg > 0)]; m0 = (q.max(0) + q.min(0)) / 2; a = np.arctan2(q[:, 0] - m0[0], q[:, 2] - m0[2]); d = np.hypot(q[:, 0] - m0[0], q[:, 2] - m0[2]); h = np.array([d[np.abs((a - b + np.pi) % (2 * np.pi) - np.pi) < .16].mean() if (np.abs((a - b + np.pi) % (2 * np.pi) - np.pi) < .16).any() else np.nan for b in ang]); h = np.interp(ang, ang[~np.isnan(h)], h[~np.isnan(h)]); c.append(m0); r_.append(h)
            C[sg], R[sg] = np.array(c), np.array(r_)
        from scipy.ndimage import map_coordinates
        g = s.w[s.F]; e = np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]); link = np.zeros(s.m, bool); link[e[(side[e[:, 0]] != side[e[:, 1]]) & k[e].all(1)].ravel()] = True; j = np.where(link)[0]      # where the wide trousers joined the legs, far too low, goes up to where legs begin
        V[j, 0] = side[j] * .003; V[j, 1] = .815 + 3.2 * (V[j, 2] + .02) ** 2; hold = hold | link
        for n in range(16):
            for _ in range(60): V[~hold] = (s.adj @ V)[~hold]
            for sg in (1, -1):
                j = np.where(k & ~link & (side == sg) & (V[:, 1] > .085))[0]; y = V[j, 1]; b = ((y - .08) / .012).astype(int); cnt = np.maximum(np.bincount(b), 1); mx = np.array([np.bincount(b, V[j, a]) / cnt for a in (0, 2)]).T[b]
                near = 1 - sm(y, .74, .80); own = mx * 1.0; tgt = np.c_[np.interp(y, ys, C[sg][:, 0]), np.interp(y, ys, C[sg][:, 2])]; own = own * near[:, None] + tgt * (1 - near[:, None]); d = V[j][:, [0, 2]] - own; a = np.arctan2(d[:, 0], d[:, 1]); r_ = map_coordinates(R[sg], [np.clip((y - ys[0]) / .01, 0, len(ys) - 1), (a + np.pi) / (2 * np.pi) * 48], order=1, mode="nearest"); mixk = near * sm(y, .085, .12); V[j, 0] += (tgt[:, 0] + np.sin(a) * r_ - V[j, 0]) * mixk; V[j, 2] += (tgt[:, 1] + np.cos(a) * r_ - V[j, 2]) * mixk
        t = (1 - sm(V[:, 1], .70, .80)) * ~link
        for n in range(6):
            j = np.where(k)[0]; q = pts[tree.query(V[j], k=6)[1]].mean(1); V[j] += (q - V[j]) * t[j, None]
            if n < 5: U = V.copy(); U[j] = V[j] + .5 * ((s.adj @ V)[j] - V[j]) * t[j, None]; V = U
        j = np.where(k)[0]; ix = tree.query(V[j], k=6)[1]; W2 = np.zeros((len(j), len(s.jn)))
        for a, n in enumerate(jn):
            if n in s.jn: W2[:, s.jn.index(n)] = wts[ix][:, :, a].mean(1)
        W2 /= np.maximum(W2.sum(1, keepdims=True), 1e-6); s.W[j] = s.W[j] * (1 - t[j, None]) + W2 * t[j, None]; s.P = V; g = s.w[s.F]; n = np.cross(V[g[:, 1]] - V[g[:, 0]], V[g[:, 2]] - V[g[:, 0]]); N = np.zeros_like(V)
        for a in range(3): np.add.at(N, g[:, a], n)
        N = L2(N); N *= np.sign((N * s.N).sum(1).mean()) or 1; s.N[j] = L2(s.N[j] * (1 - t[j, None]) + N[j] * t[j, None])
    def bare(s):
        """Where the skin itself is drawn: as calm(), but along the seam with the head model exactly where it always was, so the two meet without a gap."""
        if getattr(s, "_bare", None) is None:
            z = np.load(f"{W_}/bare/{s.who}.npz"); P = z["P"]; r = np.unique(np.round(P * 20000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); f = r[z["F"]]; u, c = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0, return_counts=True); rim = np.isin(r, np.unique(u[c == 1])) & (P[:, 1] > s.hip + .5 * s.T)
            q = s.calm()[s.w].copy(); d = cKDTree(P[rim]).query(P)[0]; k = sm(d, .006, .045)[:, None]; q[:len(P)] = P * (1 - k) + q[:len(P)] * k; s._bare = q
        return s._bare
    def calm(s):
        """The body without the steps where its own old clothes began."""
        if getattr(s, "_calm", None) is None or s._calm[0] is not s.P:
            k = s.slit.astype(float) if hasattr(s, "slit") else np.zeros(s.m)
            for _ in range(15): k = np.maximum(k * .98, s.adj @ k)
            k = np.clip(k * 2.6, 0, 1); k = np.maximum(k, G(s.c['v'] - .56, .13) * np.clip(1 - sum(s.wa[q] + s.wl[q] for q in 'LR'), 0, 1) * .8 if s.who in ('aya', 'seoyeon', 'camille', 'lin', 'nadia') else 0); bib = np.zeros(s.m, bool); bib[s.w[s.nbody:s.nbody + s.nbib]] = True; k = s.smooth(np.where(bib, 0, k), 3); k = np.where(bib, 0, k)[:, None]; V = s.P.copy()
            for _ in range(60): V = V + k * .6 * ((s.adj @ V) - V) * ~s.edge[:, None]
            s._calm = (s.P, V)
        return s._calm[1]
    def bed(s, n):
        """The body with every hollow bridged, as cloth of a given stiffness sees it."""
        if n in s.beds: return s.beds[n]
        V, Ns = s.calm().copy(), s.N.copy(); P0 = V; lock = s.edge[:, None]
        for _ in range(n): V = np.where(lock, V, .4 * V + .6 * (s.adj @ V)); Ns = .4 * Ns + .6 * (s.adj @ Ns)
        Ns = L2(Ns); up = np.maximum(0, ((P0 - V) * Ns).sum(1)); lift = up
        for _ in range(max(8, n // 3)): lift = np.maximum(up, .5 * lift + .5 * (s.adj @ lift))
        s.beds[n] = V + Ns * lift[:, None], Ns; return s.beds[n]
    def close(s):
        """The source bodies are cut open along pocket flaps and garment edges. Every slit is sewn shut, so that cloth made from the body is one unbroken surface."""
        f = s.w[s.F]; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); S_ = set(map(tuple, e.tolist())); nx = {}
        for a, b in S_:
            if (b, a) not in S_: nx.setdefault(a, []).append(b)
        tris, loops = [], []
        while nx:
            a = next(iter(nx)); L = [a]
            while True:
                b = nx[L[-1]].pop()
                if not nx[L[-1]]: del nx[L[-1]]
                if b in L: k = L.index(b); loop = L[k:]; rest = L[:k + 1]; loops.append(loop); L = rest
                else: L.append(b)
                if L[-1] not in nx: break
        top = max(range(len(loops)), key=lambda i: s.P[loops[i]][:, 1].mean() * (len(loops[i]) > 30)); n = 0; s.slit = np.zeros(s.m, bool)      # the neck stays open
        for i, L in enumerate(loops):
            if i != top: n += s.sew(L, tris); s.slit[L] = True
        if not tris: return
        first = np.zeros(s.m, int); first[s.w[::-1]] = np.arange(len(s.w))[::-1]; T = np.array(tris); i0 = first[T]; base = len(s.UV); s.UV = np.concatenate([s.UV, np.repeat(s.UV[i0[:, 0]], 3, 0)]); s.w = np.r_[s.w, T.ravel()]; s.F = np.concatenate([s.F, np.arange(len(T) * 3).reshape(-1, 3) + base]); s.sewn = n
    def sew(s, L, tris, reach=.10):
        P = s.P; 
        if len(L) < 3: return 0
        L = list(L)
        while len(L) > 3:
            Q = P[L]; d = np.linalg.norm(np.roll(Q, -1, 0) - np.roll(Q, 1, 0), axis=1); i = int(d.argmin())
            if d[i] > reach: return 1
            a, b, c = L[i - 1], L[i], L[(i + 1) % len(L)]
            if a != c: tris.append((c, b, a))
            L.pop(i)
        tris.append((L[2], L[1], L[0])); return 1
    def knit(s, a):
        """Border points of the body follow the neck exactly, so no slit opens between the two."""
        i, p, q = (s.tee[:, k].astype(int) for k in range(3)); t = s.tee[:, 3]; a = a.copy(); a[i] = (a[p] * (1 - t[:, None]) + a[q] * t[:, None]) if a.ndim > 1 else a[p] * (1 - t) + a[q] * t; return a
    def smooth(s, a, n, k=.5, keep=None):
        a = a.astype(float); o = a
        for _ in range(n): a = (1 - k) * a + k * (s.adj @ a); a = a if keep is None else np.where(keep if a.ndim == 1 else keep[:, None], o, a)
        return a
    # ---------- where a garment lies: metres to its nearest edge, positive inside ----------
    def region(s, torso=None, arms=None, legs=None, neck=None, armhole=None, front=None, sides="LR", soft=6, cut=None):
        """torso=(low, high) in v, arms=(from, to), legs=(from, to) along the limb; neck=(drop front, drop back, half width); front=opening half width in metres as [(v, w)...]; armhole: where a sleeveless garment ends on the shoulder."""
        c = s.c; f = np.full(s.m, -BIG if torso is None else BIG); trunk = 1 - sum(s.wa[q] + s.wl[q] for q in "LR"); v = c["v"]; x = np.abs(s.P[:, 0]); L = lambda t, a, b, l: np.minimum((t - a) * l, (b - t) * l)
        if torso is not None: f = L(v, torso[0], torso[1], s.T)
        for q in "LR":
            on = q in sides; A, C = c["arm"][q], c["leg"][q]; wa, wl = s.wa[q], s.wl[q]
            if torso is not None:
                hi = (arms[1] if arms and on else (armhole if armhole is not None else .02)); hi = hi[q] if isinstance(hi, dict) else hi; fa = (hi - A["t"]) * A["L"]; k = sm(wa, .04, .30); tall = torso[1] > .9 or bool(arms and on); f = np.where(wa > .04, np.minimum(np.where((wa > .5) & tall, BIG, f), fa * k + .04 * (1 - k)), f)
            elif arms and on: f = np.where(wa > .35, L(A["t"], arms[0], arms[1], A["L"]), f)
            if legs and on:
                g = L(C["t"], legs[0] if torso is None else -9, legs[1], C["L"]); f = np.where(wl > (.12 if torso is not None else .30), np.minimum(np.where(wl > .5, BIG, np.maximum(f, .02)) if torso is not None else BIG, g), f)
            elif torso is not None: f = np.where(wl > .35, np.minimum(f, L(v, torso[0], torso[1], s.T)), f)
        if neck is not None and torso is not None:      # neck=(drop in front, drop behind, half width, shape: 1 a V, 2.5 round)
            nf, nb, nw, pw = (*neck, 2.2)[:4]; ny = s.jt["Neck"][1] + .035; fr = sm(s.P[:, 2] - s.jt["Neck"][2] + .01, -.02, .05); drop = nf * fr + nb * (1 - fr); u = np.clip(x / nw, 0, 1.5); lim = ny - drop * (1 - np.minimum(u, 1) ** pw) + np.maximum(0, u - 1) * .5; f = np.where(sum(s.wa.values()) < .6, np.minimum(f, (lim - s.P[:, 1]) * .8), f)
        if front is not None: w = ip(v, front); f = np.where((s.P[:, 2] > c["cz"]) & (trunk > .4), np.minimum(f, x - w), f)
        if cut is not None: f = np.minimum(f, cut(s, s.P))
        f = np.clip(f, -.06, .30); return s.smooth(f, soft) if soft else f
    # ---------- cloth cut out of the surface of the body, standing off it ----------
    def shell(s, name, f, ease=.004, stiff=30, sleeve=None, trouser=None, hang=0, fold=.004, layer=1, thick=.0028, bevel=.0, hide=.030, plate=False, droop=0, waist=None, nofoot=False, lining=.07):
        """ease: metres off the body; sleeve, trouser: least radius along the limb [(t, r)...]; hang: how much the cloth falls straight from the chest instead of following the waist; fold: depth of the folds."""
        c = s.c; base, Nb = s.bed(stiff); e = ip(c["v"], ease) if isinstance(ease, (list, tuple)) else np.full(s.m, float(ease)); P = base + Nb * e[:, None]; wa = {q: s.wa[q] for q in "LR"}; trunk = np.clip(1 - sum(s.wa[q] + s.wl[q] for q in "LR"), 0, 1)
        if hang:
            v, cz, ta = c["v"], c["cz"], c["ta"]; r = np.hypot(P[:, 0], P[:, 2] - cz); tr = trunk > .5; bins = np.linspace(-180, 180, 73); rc = np.zeros(73)
            for i, b in enumerate(bins): k = tr & (np.abs(((ta - b) + 180) % 360 - 180) < 9) & (v > .55) & (v < .82); rc[i] = np.percentile(r[k], 92) if k.any() else 0
            rc = gaussian_filter1d(rc, 1.5, mode="wrap"); want = np.interp(ta, bins, rc) * np.interp(v, [-.2, .1, .5, .7], [1.0, .98, .97, .93]); k = hang * tr * trunk * (1 - sm(v, .62, .80)); k = s.smooth(k, 4); rn = np.maximum(r, r + (want - r) * k); u = np.c_[P[:, 0], 0 * r, P[:, 2] - cz] / np.maximum(r, 1e-6)[:, None]; P = P + u * (rn - r)[:, None]
        gk = dict(arm=s.ka, leg=s.kl)
        for which, prof, W in (("arm", sleeve, s.wa), ("leg", trouser, s.wl)):
            if prof is None: continue
            for q in "LR":
                p_ = prof[q] if isinstance(prof, dict) else prof
                if p_ is None: continue
                C = c[which][q]; r = P - C["ax"]; r = r - (r * C["d"]).sum(1, keepdims=True) * C["d"]; R = np.linalg.norm(r, axis=1); want = ip(C["t"], p_) * gk[which]; k = sm(W[q], .35, .85); d = L2(r); grow = np.maximum(0, want - R) * k; P = P + d * grow[:, None]
                if droop and which == "arm": P[:, 1] -= droop * k * sm(C["t"], .9, 2.0) * np.clip(-d[:, 1], 0, 1) * 1.0 + 0
        fd = s.folds(fold * 1.35) if fold else 0; P = P + Nb * (fd[:, None] if fold else 0); P = s.smooth(P, 2, keep=s.edge)
        for q, sg in (("L", 1), ("R", -1)):      # one trouser leg never crosses into the other
            k = (s.wl[q] > .5) & (c["leg"][q]["t"] > .12); P[k, 0] = sg * np.maximum(sg * P[k, 0], .004)
        inside = f > -.02; h = ((P - s.out) * Nb).sum(1); need = np.where(s.cover > -.01, .0035, .0022) + (.0 if not plate else .001); P = P + Nb * np.maximum(0, need - h)[:, None] * inside[:, None]; P = s.smooth(P, 1, keep=s.edge | ~inside); h = ((P - s.out) * Nb).sum(1); P = P + Nb * np.maximum(0, need - h)[:, None] * inside[:, None]
        P, f = s.knit(P), s.knit(f); g = dict(name=name, f=f, P=P, Nb=Nb, thick=thick, bevel=bevel, hide=hide, lining=lining, plate=plate); s.shells.append(g); s.out = np.where((f > .004)[:, None], P, s.out); s.cover = np.maximum(s.cover, f); return g
    def folds(s, k):
        c = s.c; o = np.zeros(s.m); v = c["v"]
        for q in "LR":
            C = c["leg"][q]; t, a = C["t"], np.radians(C["a"]); o += s.wl[q] * (1.0 * np.sin(t * 17 + 2.2 * np.sin(a * 2 + t * 4)) * G(t - 1.0, .22) + 1.1 * np.sin(t * 24 + 2.0 * np.sin(a * 2 + 1 + t * 6)) * sm(t, 1.45, 1.8) + .75 * np.sin(a * 4 + t * 6) * G(t - .15, .25) + .5 * np.sin(a * 5 + t * 5) + .45 * np.sin(t * 9 + a * 1.5))
            C = c["arm"][q]; t, a = C["t"], np.radians(C["a"]); o += s.wa[q] * (1.0 * np.sin(t * 19 + 2.2 * np.sin(a * 2 + t * 4)) * G(t - 1.0, .25) + .9 * np.sin(t * 26 + 1.8 * np.sin(a * 2 + 1)) * sm(t, 1.5, 1.85) + .5 * np.sin(a * 4 + t * 5) + .4 * np.sin(t * 11 + a))
        tr = np.clip(1 - sum(s.wa[q] + s.wl[q] for q in "LR"), 0, 1); a = np.radians(c["ta"]); o += tr * (.8 * np.sin(v * 15 + 2.4 * np.sin(a * 2) + 1.3 * np.sin(a * 5)) * G(v - .22, .22) + .55 * np.sin(a * 7 + v * 8) * sm(-v, -.75, -.4) + .5 * np.sin(np.abs(s.P[:, 0]) * 38 - v * 14) * G(v - .74, .18)); return s.smooth(o, 1) * k
    # ---------- outlines ----------
    def pts(s, part, cover=True):
        k = {"trunk": lambda: sum(s.wa.values()) < .35, "hips": lambda: (sum(s.wa.values()) < .1)}.get(part, lambda: (s.wa if part[1] == "a" else s.wl)[part[0]] > .5)(); return s.out[k], s.W[k]
    def weights(s, P, only=None, k=10, src=None):
        """Bone weights copied from the nearest body points. only: names of bones that are allowed."""
        V, W = (s.P, s.W) if src is None else src
        if only is not None: ix = [i for i, a in enumerate(s.jn) if any(a == o or (o.endswith("*") and a.startswith(o[:-1])) for o in only)]; keep = W[:, ix].sum(1) > .55; V, Wk = V[keep], np.zeros_like(W[keep]); Wk[:, ix] = W[keep][:, ix]; W = Wk / Wk.sum(1, keepdims=True)
        d, i = cKDTree(V).query(P.reshape(-1, 3), k=k); w = 1 / (d + .012) ** 2; o = (W[i] * w[..., None]).sum(1) / w.sum(1, keepdims=True); return o.reshape(P.shape[:-1] + (-1,))
    def bone(s, P, mix):
        """The same few bones for every point: {'Pelvis': weight, ...}; a weight may be an array."""
        o = np.zeros(P.shape[:-1] + (len(s.jn),))
        for a, w in mix.items(): o[..., s.jn.index(a)] += w
        return o / np.maximum(o.sum(-1, keepdims=True), 1e-9)
    def hull(s, V, c, e0, e1, M=96, blur=2):
        """Smooth convex outline of points in a plane, as radius per direction."""
        ph = np.arange(M) / M * 2 * np.pi; D = np.c_[np.cos(ph), np.sin(ph)]; q = np.c_[(V - c) @ e0, (V - c) @ e1]; S = (q @ D.T).max(0); r = np.full(M, BIG)
        for t in range(-M // 4 + 1, M // 4): r = np.minimum(r, np.roll(S, -t) / np.cos(t / M * 2 * np.pi))
        return gaussian_filter1d(r, blur, mode="wrap"), ph
