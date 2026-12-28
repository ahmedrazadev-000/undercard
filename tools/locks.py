"""Spiky hair made of real locks: tapered bundles that stand off the skull. `locks(...)` returns a mesh for the game and saves the guide curves, so a painting can grow single hairs along the very same locks.
Run as a program it paints the strand texture: python locks.py <out.png>"""
import sys, numpy as np
L2 = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
K = 8
def _roots(r, P, N, F, R0, weight, gap, many=40000):
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1) * weight; cell, pts, nor, q0 = {}, [], [], []; g = gap      # evenly spread: throw many, keep those that are not crowded
    for t, w in zip(r.choice(len(F), many, p=area / area.sum()), r.dirichlet([1, 1, 1], many)):
        p = w @ P[F[t]]; k = tuple((p // g).astype(int))
        if any(np.linalg.norm(o - p) < g for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) for o in cell.get((k[0] + x, k[1] + y, k[2] + z), ())): continue
        cell.setdefault(k, []).append(p); pts.append(p); nor.append(w @ N[F[t]]); q0.append(w @ R0[F[t]])
    return np.array(pts), L2(np.array(nor)), np.array(q0)
def _grow(p0, n0, d0, end, ln, k, pw=1.4):
    t = np.linspace(0, 1, K); step = np.stack([L2(d0 * (1 - x ** pw) + end * x ** pw) for x in t], 1); G = np.zeros((len(p0), K, 3)); G[:, 0] = p0 - n0 * .004 * k
    for i in range(1, K): G[:, i] = G[:, i - 1] + (step[:, i - 1] + step[:, i]) / 2 * (ln / (K - 1))[:, None]
    return G
def _clear(G, tree, V, Nv, gap, rounds=3):
    """Keeps every lock outside the skin of the face, neck, chest and shoulders."""
    for _ in range(rounds):
        for i in range(1, K):
            _, q = tree.query(G[:, i]); h = ((G[:, i] - V[q]) * Nv[q]).sum(1); push = np.clip(gap * (.4 + .6 * i / (K - 1)) - h, 0, .05); G[:, i:] += (Nv[q] * push[:, None])[:, None]
        G[:, 2:-1] = G[:, 2:-1] * .6 + .2 * (G[:, 1:-2] + G[:, 3:])
    return G
def locks(P, N, UV, F, R0, k=1.0, seed=11, save=None, body=None):
    """Three parts: a thick, textured top swept up and back; a short, sharp mullet that ends at the collar; a full beard trimmed to a taper under the chin. P, N: the finished head. R0: the head before sculpting, which decides where hair grows. k: body scale."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); ctr, uv = R0[F].mean(1), UV[F].mean(1); u, v = np.abs(uv[:, 0] - .5), uv[:, 1]; X0, Y0, Z0 = np.abs(ctr[:, 0]), ctr[:, 1], ctr[:, 2]; outer = v < .56
    V, Nv = np.concatenate([P, body[0]]), np.concatenate([N, body[1]]); tree = cKDTree(V); parts = []
    # ---- the top: structured, short, combed back
    line = np.interp(Z0, [-.10, -.05, .02, .06, .10], [1.742, 1.742, 1.738, 1.744, 1.748]); s = (Y0 - line) / .040; ok = (v < .40) & ~((u < .185) & (v > .126)) & (s > 0) & (Z0 > -.055)
    p0, n0, q0 = _roots(r, P, N, F, R0, ok * (.8 + .6 * np.clip(s, 0, 1)), .0090 * k); n = len(p0); front = np.clip((q0[:, 2] - .02) / .07, 0, 1); hs = np.clip((q0[:, 1] - 1.744) / .040, .25, 1); lead = r.random(n) < .42
    seeds = p0[r.choice(n, 26, replace=False)]; big = r.normal(0, 1, (26, 3)) * [.22, .08, .18]; lean = big[np.argmin(np.linalg.norm(p0[:, None] - seeds[None], axis=2), 1)]
    flow = np.c_[q0[:, 0] * 3.0, .12 + .60 * front, -.95 + .35 * front]; flow = L2(flow - n0 * (flow * n0).sum(1, keepdims=True)); d0 = L2(flow * .85 + n0 * (.42 + .40 * front)[:, None] + lean * .60 + r.normal(0, .06, (n, 3))); over = np.c_[q0[:, 0] * 1.6, -.06 - .16 * front, 0 * front - 1]; end = L2(over + n0 * (.02 + .05 * front)[:, None] + lean * .62 + r.normal(0, .06, (n, 3)))      # rises off the forehead, then falls over backwards
    ln = (.038 + .018 * hs + .024 * front) * np.where(lead, r.uniform(1.0, 1.25, n), r.uniform(.72, .98, n)) * k; wd = np.where(lead, r.uniform(.0098, .0132, n), r.uniform(.0072, .0096, n)) * k; parts.append((_grow(p0, n0, d0, end, ln, k, 1.0), wd, lead, n0, 0, [.90, 1.0, .92, .66, .16]))
    # ---- the mullet
    ok = outer & (Z0 < -.006) & (Y0 > 1.592) & (Y0 < 1.772) & ((X0 < .050) | (Z0 < -.036)); p0, n0, q0 = _roots(r, P, N, F, R0, ok * 1.0, .0092 * k); n = len(p0); lead = r.random(n) < .5; x, y, z = q0.T
    ln = np.clip(.088 + (y - 1.60) * .34, .080, .135) * np.where(lead, r.uniform(.95, 1.10, n), r.uniform(.70, .98, n)) * k; down = np.c_[x * 1.2, 0 * x - 1, 0 * x - .10]; tang = L2(down - n0 * (down * n0).sum(1, keepdims=True)); seeds = p0[r.choice(n, 24, replace=False)]; big = r.normal(0, 1, (24, 3)) * [.10, .02, .07]; lean = big[np.argmin(np.linalg.norm(p0[:, None] - seeds[None], axis=2), 1)]
    d0 = L2(tang + n0 * (.08 + .20 * np.clip((y - 1.68) / .08, 0, 1))[:, None] + r.normal(0, .05, (n, 3))); end = L2(np.c_[x * 2.4, 0 * x - 1, 0 * x + .02] + lean * 1.6 + r.normal(0, .06, (n, 3))); G = _grow(p0, n0, d0, end, ln, k, 1.0)
    t = np.linspace(0, 1, K); ph = lean[:, :1] * 40 + r.uniform(-.5, .5, (n, 1)); wave = np.sin(t[None] * 7.0 + ph) * .0055 * t[None] * k; G[:, :, 0] += wave; G[:, :, 2] += np.cos(t[None] * 6.0 + ph) * .006 * t[None] * k; G[:, -2:, 2] -= np.array([.003, .010]) * k; G[:, -1, 1] += .006 * k      # a loose wave, tips turned out
    parts.append((_clear(G, tree, V, Nv, .006 * k), np.where(lead, r.uniform(.0095, .0130, n), r.uniform(.0070, .0098, n)) * k, lead, n0, 2, [.80, 1.0, .95, .66, .06]))
    # ---- the beard: a thin moustache strictly above the lip line, corners that run down beside the mouth, a clear gap under the lower lip, then the trimmed beard. The mouth is found on the texture, so it is always left free
    UL = lambda d: np.interp(d, [0, .010, .022, .036, .050, .060], [.3905, .3885, .3895, .3945, .4020, .4080]); BL = lambda d: np.interp(d, [0, .009, .013, .034, .050, .058, .062], [.4300, .4300, .4430, .4400, .4240, .4060, .3960])      # upper lip line, and where the beard may begin under the lower lip
    lt = UL(u); mous = (u < .056) & (v < lt - .0065) & (v > lt - .0180) & (v > .3665); side_ = (u >= .054) & (u < .074) & (v > .3850) & (v < .4450)
    cheek = np.interp(Z0, [.018, .05, .08, .10, .125], [1.668, 1.650, 1.632, 1.620, 1.6135]); chin_ = outer & (v > BL(u) + .001) & (u < .074) & (v > .40); ok = outer & (((Y0 < cheek) & (Y0 > 1.556) & (Z0 > .018) & (u >= .074)) | (chin_ & (Y0 > 1.556)) | side_ | mous) & ~((Z0 < .034) & (X0 > .070)) & (Y0 > np.interp(Z0, [.018, .05, .10], [1.604, 1.580, 1.556]))
    fine = mous | side_; parts_ = [_roots(r, P, N, F, np.c_[R0, UV[:, :2]], fine * 1.0, .0025 * k), _roots(r, P, N, F, np.c_[R0, UV[:, :2]], (ok & ~fine) * 1.0, .0062 * k)]; p0, n0, q0 = (np.concatenate([a, b]) for a, b in zip(*parts_)); n = len(p0); x, y, z, U_, V_ = q0.T; ax = np.abs(x); du = np.abs(U_ - .5); is_ = np.arange(n) < len(parts_[0][0]); mo = is_ & (du < .055); co = is_ & ~mo
    lead = r.random(n) < .45; chin = np.exp(-(ax / .040) ** 2) * np.clip((z - .045) / .05, 0, 1); side = np.clip((.09 - z) / .07, 0, 1); low = np.clip((V_ - .430) / .05, 0, 1)
    ln = np.where(mo, .0085 + .16 * ax, np.where(co, .013, .017 + .031 * chin * low + .014 * (1 - side))) * np.where(lead, r.uniform(1.0, 1.10, n), r.uniform(.74, 1.0, n)); ln = np.where(~mo, ln - np.clip(1.60 - y, 0, .05) * .5 * chin, ln) * np.where((y > 1.628) & ~mo, .72, 1) * k
    sg = np.sign(x); fall = np.interp(ax, [0, .012, .022, .030], [.10, .16, .40, .80]); down = np.where(mo[:, None], np.c_[sg * 1.0, -fall, 0 * x], np.where(co[:, None], np.c_[sg * .16, 0 * x - 1, 0 * x], np.c_[-sg * .10 * side + x * .8, 0 * x - 1, .16 * (1 - side)])); tang = L2(down - n0 * (down * n0).sum(1, keepdims=True)); d0 = L2(tang * 1.0 + n0 * np.where(mo | co, .05, .16)[:, None] + r.normal(0, .05, (n, 3)) * np.where(mo, .6, 1)[:, None])
    end = L2(np.where(mo[:, None], down + np.c_[0 * x, 0 * x, -ax * 14], np.c_[np.where(co, sg * .04, -x * 7.0), 0 * x - 1, 0 * x - .05]) + r.normal(0, .05, (n, 3)) * np.where(mo, .5, 1)[:, None]); G = _grow(p0, n0, d0, end, ln, k, .8); ph = np.round(x * 90) * 1.7 + r.uniform(-.4, .4, n); fr = np.where(mo | co, 0, 1)[:, None]; G[:, :, 0] += np.sin(t[None] * 6.5 + ph[:, None]) * (.0030 * t[None] * k * fr); G[:, :, 2] += np.cos(t[None] * 5.5 + ph[:, None]) * (.0036 * t[None] * k * fr)
    G = _clear(G, tree, V, Nv, .0045 * k); tight = mo | co; H_ = G[tight]
    for i in range(1, K): _, q = tree.query(H_[:, i]); h = ((H_[:, i] - V[q]) * Nv[q]).sum(1); H_[:, i] -= Nv[q] * np.clip(h - .0022 * k, 0, .05)[:, None]      # hugs the skin: no block of hair standing off the lip
    G[tight] = H_; Q = cKDTree(P[outer_v := UV[:, 1] < .56]); Uo = UV[outer_v]; bad = np.zeros(n, bool)
    for i in range(2, K): dq, q = Q.query(G[:, i]); a_, b_ = np.abs(Uo[q, 0] - .5), Uo[q, 1]; bad |= (dq < .012 * k) & (a_ < .0545) & (b_ > UL(a_) + .0005) & (b_ < BL(a_) - .003)      # any lock that still lies over a lip is taken out
    g_ = ~bad; G, lead, n0, mo, co = G[g_], lead[g_], n0[g_], mo[g_], co[g_]; n = len(G); print("  removed from the lips", bad.sum()); parts.append((G, np.where(mo, r.uniform(.0026, .0036, n), np.where(co, r.uniform(.0036, .0050, n), np.where(lead, r.uniform(.0072, .0096, n), r.uniform(.0052, .0072, n)))) * k, lead, n0, 1, [.85, 1.0, .92, .62, .05])); print("  moustache", mo.sum(), "corners", co.sum())
    X, Y, U, I, o = [], [], [], [], 0; t = np.linspace(0, 1, K)
    for G, wd, leader, n0, grp, pr in parts:
        prof = np.interp(t, [0, .25, .55, .8, 1], pr); soft = .5 if grp else .25
        for i in range(len(G)):
            T = L2(np.gradient(G[i], axis=0)); e = L2(np.cross(T, [0, 0, 1] if abs(T[0, 2]) < .8 else [1, 0, 0])); g = L2(np.cross(e, T)); spin = r.uniform(0, np.pi); m = 3 if leader[i] and not grp else 2
            for j in range(m):
                an = spin + j * np.pi / m + t * r.normal(0, soft); side = e * np.cos(an)[:, None] + g * np.sin(an)[:, None]; bow = L2(np.cross(side, T)); cu = r.integers(0, 8) / 8; off = bow * (prof * wd[i] * .22 * r.normal())[:, None]
                for q, sg in ((0, -1), (1, 0), (2, 1)): X.append(G[i] + off + side * (sg * prof * wd[i] * .62)[:, None] + bow * (prof * wd[i] * (.26 if sg == 0 else -.10))[:, None]); Y.append(L2(bow * np.sign((bow * n0[i]).sum(1, keepdims=True) + 1e-9) * .25 + n0[i] * .55 + side * sg * .55 + L2(G[i] - G[i, 0] + n0[i] * .01) * .25)); U.append(np.c_[np.full(K, grp + cu + (q * .5) * .125 * .96 + .0025), t * .985 + .008])      # the whole number in U tells the game which part this is: 0 top, 1 beard, 2 mullet
                q_ = np.arange(K - 1); A = o + q_; I += [np.c_[A, A + K, A + 1], np.c_[A + 1, A + K, A + K + 1], np.c_[A + K, A + 2 * K, A + K + 1], np.c_[A + K + 1, A + 2 * K, A + 2 * K + 1]]; o += 3 * K
    out = np.concatenate(X), np.concatenate(Y), np.concatenate(U), np.concatenate(I)
    if save: np.savez_compressed(save, G=np.concatenate([p[0] for p in parts]).astype("f4"), w=np.concatenate([p[1] for p in parts]).astype("f4"), prof=np.interp(t, [0, .25, .55, .8, 1], [.82, 1, .90, .60, .06]), leader=np.concatenate([p[2] for p in parts]), n0=np.concatenate([p[3] for p in parts]).astype("f4"), part=np.concatenate([np.full(len(p[0]), p[4]) for p in parts]), mesh=out[0].astype("f4"))
    print("  locks top, mullet, beard:", [len(p[0]) for p in parts], "triangles", len(out[3])); return out
if __name__ == "__main__":
    import cv2; W, H, r = 2048, 1024, np.random.default_rng(4); a = np.zeros((H, W), np.float32); c = np.zeros((H, W), np.float32)      # eight bundles side by side, root at the top
    for b in range(8):
        for q in range(150):
            x = r.uniform(.04, .96); ln = np.clip(r.normal(.90, .12), .45, .995) if q > 26 else r.uniform(.93, 1.0); w = r.uniform(1.6, 3.4); g = r.uniform(.45, 1.0); y = np.linspace(0, ln, 40); xs = x + .035 * np.sin(y * r.uniform(2, 6) + r.uniform(0, 6)) * y + r.normal(0, .05) * y ** 2; P = np.c_[(b + np.clip(xs, .02, .98)) * W / 8, y * H]
            for i in range(39): th = max(1, w * (1 - (y[i] / ln) ** 3 * .75)); l = np.zeros_like; p, z = P[i], P[i + 1]; cv2.line(a, tuple(int(v * 16) for v in p), tuple(int(v * 16) for v in z), 1.0, int(round(th)), cv2.LINE_AA, 4); cv2.line(c, tuple(int(v * 16) for v in p), tuple(int(v * 16) for v in z), g, int(round(th)), cv2.LINE_AA, 4)
    yy = np.linspace(0, 1, H)[:, None]; a = np.maximum(a, np.clip(1.25 - yy * 2.6, 0, 1)); c = np.maximum(c, .30); a = cv2.GaussianBlur(a, (0, 0), .8); col = np.dstack([c * .9, c * .95, c]) ; cv2.imwrite(sys.argv[1], (np.dstack([col, a]) * 255).clip(0, 255).astype(np.uint8))
