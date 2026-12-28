"""Hair, beards and manes of real locks for any head: say where it grows, which way it leaves the skin and which way it falls."""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/.."); from scipy.spatial import cKDTree; from locks import _roots, _grow, _clear, L2, K
def grow(head, R0, groups, k=1.0, body=None, seed=3):
    """groups: dicts with where(X, Y, Z, u, v) -> 0..1 on the man the head was measured on; gap; and lay(q, n, x, y, z, r) -> first direction, last direction, length, width. part: 0 stands by itself, 1 swings with the beard, 2 with the mane. Returns points, directions, texture places, triangles."""
    r = np.random.default_rng(seed); P, N, F, UV = head.P, head.N, head.F, head.UV; c, uv = R0[F].mean(1), UV[F].mean(1); u, v = np.abs(uv[:, 0] - .5), uv[:, 1]; V, Nv = (P, N) if body is None else (np.concatenate([P, body.P]), np.concatenate([N, body.N])); o_ = np.ones(len(V), bool); o_[:len(P)] = UV[:, 1] < .56; V, Nv = V[o_], Nv[o_]; tree = cKDTree(V); X, Y, U, I, o = [], [], [], [], 0; t = np.linspace(0, 1, K); own = []
    for g in groups:
        w = g["where"](c[:, 0], c[:, 1], c[:, 2], u, v).astype(float) * (v < .56); 
        if w.sum() == 0: print("nothing grows for", g.get("name")); continue
        p0, n0, q0 = _roots(r, P, N, F, R0, w, g["gap"] * k); n = len(p0); d0, d1, ln, wd = g["lay"](q0, n0, *q0.T, r); G = _grow(p0, n0, L2(d0), L2(d1), np.broadcast_to(ln, n) * k, k, g.get("pw", 1.2)); wv = g.get("wave", 0)
        if wv: ph = np.round(q0[:, :1] * 60) * 1.7 + r.uniform(-.6, .6, (n, 1)); fr = g.get("curls", 6.5); G[:, :, 0] += np.sin(t[None] * fr + ph) * wv * t[None] * k; G[:, :, 2] += np.cos(t[None] * fr * .9 + ph) * wv * t[None] * k
        if g.get("clear", .005): G = _clear(G, tree, V, Nv, g.get("clear", .005) * k, g.get("rounds", 3))
        if "after" in g: G = g["after"](G, q0, t)
        prof = np.interp(t, [0, .25, .55, .8, 1], g.get("prof", [.85, 1, .92, .66, .10])); sheets = g.get("sheets", 2)
        for i in range(n):
            T = L2(np.gradient(G[i], axis=0)); e = L2(np.cross(T, [0, 0, 1] if abs(T[0, 2]) < .8 else [1, 0, 0])); b = L2(np.cross(e, T)); flat = L2(np.cross(T, n0[i])) if g.get("flat") else None; spin = r.uniform(0, np.pi)
            for j in range(sheets):
                an = spin + j * np.pi / sheets + t * r.normal(0, .3); side = e * np.cos(an)[:, None] + b * np.sin(an)[:, None]
                if flat is not None: an = r.normal(0, .35) + j * .9; m = np.cross(T, flat); side = L2(flat * np.cos(an) + m * np.sin(an))
                bow = L2(np.cross(side, T)); w_ = np.broadcast_to(wd, n)[i] * k; cu = r.integers(0, 8) / 8; out = n0[i] * .55 + L2(G[i] - G[i, 0] + n0[i] * .01) * .25; sg0 = np.sign((bow * n0[i]).sum(1, keepdims=True) + 1e-9)
                for q, sg in ((0, -1), (1, 0), (2, 1)): X.append(G[i] + side * (sg * prof * w_ * .62)[:, None] + bow * sg0 * (prof * w_ * (.22 if sg == 0 else -.08))[:, None]); Y.append(L2(bow * sg0 * .35 + out + side * sg * .45)); U.append(np.c_[np.full(K, g.get("part", 0) + cu + (q * .5) * .125 * .96 + .0025), t * .985 + .008])
                q_ = np.arange(K - 1); A = o + q_; I += [np.c_[A, A + K, A + 1], np.c_[A + 1, A + K, A + K + 1], np.c_[A + K, A + 2 * K, A + K + 1], np.c_[A + K + 1, A + 2 * K, A + 2 * K + 1]]; o += 3 * K; own.append(np.full(3 * K, g.get("pin", -1)))
        print("  ", g.get("name"), n, "locks")
    return np.concatenate(X), np.concatenate(Y), np.concatenate(U), np.concatenate(I)
