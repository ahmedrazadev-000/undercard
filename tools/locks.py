"""Spiky hair made of real locks: tapered bundles that stand off the skull. `locks(...)` returns a mesh for the game and saves the guide curves, so a painting can grow single hairs along the very same locks.
Run as a program it paints the strand texture: python locks.py <out.png>"""
import sys, numpy as np
L2 = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def locks(P, N, UV, F, R0, k=1.0, seed=11, save=None):
    """P, N: the finished head. R0: the head before sculpting, which decides where hair grows. k: body scale."""
    r = np.random.default_rng(seed); a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; ctr, uv = R0[F].mean(1), UV[F].mean(1); u, v = np.abs(uv[:, 0] - .5), uv[:, 1]
    line = np.interp(ctr[:, 2], [-.10, -.05, .02, .06, .10], [1.672, 1.688, 1.714, 1.734, 1.748]); s = (ctr[:, 1] - line) / .052; ok = (v < .40) & ~((u < .185) & (v > .126)) & (s > 0); area = np.linalg.norm(np.cross(b - a, c - a), axis=1) * ok * (.8 + .6 * np.clip(s, 0, 1))
    pts, nor, hs, z0, x0 = [], [], [], [], []      # evenly spread roots: throw many, keep those that are not crowded
    for t in r.choice(len(F), 40000, p=area / area.sum()):
        w = r.dirichlet([1, 1, 1]); p = w @ P[F[t]]; q0 = w @ R0[F[t]]; gap = (.0084 if s[t] > .8 else .0092) * k
        if pts and np.min(np.linalg.norm(np.array(pts) - p, axis=1)) < gap: continue
        pts.append(p); nor.append(w @ N[F[t]]); hs.append(np.clip(s[t], 0, 1)); z0.append(q0[2]); x0.append(q0[0])
    p0, n0, hs, z0, x0 = np.array(pts), L2(np.array(nor)), np.array(hs), np.array(z0), np.array(x0); n = len(p0); front = np.clip((z0 - .02) / .07, 0, 1); hs = np.maximum(hs, .50 * front); back = np.clip((-z0 - .02) / .06, 0, 1)
    # neighbouring locks lean together: a few big directions, then each its own
    seeds = p0[r.choice(n, 34, replace=False)]; big = r.normal(0, 1, (34, 3)) * [.36, .10, .30]; own = np.argmin(np.linalg.norm(p0[:, None] - seeds[None], axis=2), 1); lean = big[own]; leader = r.random(n) < .42
    # roots lie along the way he combs it (back, and a little to his left), the tips flick out: that is what makes it look like hair and not like quills
    flow = np.c_[.42 + x0 * 2.0, .10 + .55 * front, -.85 + .55 * front]; down = np.clip(1 - hs * 1.6, 0, 1)[:, None]; flow = flow * (1 - down) + np.c_[0 * x0, 0 * x0 - .75, 0 * x0 - .65] * down; flow = L2(flow - n0 * (flow * n0).sum(1, keepdims=True)); fall = (front > .50) & (hs < .80) & (r.random(n) < .46); flow[fall] = L2(np.c_[.45 + 0 * x0, 0 * x0 - .15, 0 * x0 + .9][fall] + lean[fall] * .4)
    d0 = L2(flow * .62 + n0 * (.42 + .42 * hs)[:, None] + lean * .55 + r.normal(0, .10, (n, 3))); end = L2(flow * (.62 - .30 * hs)[:, None] + n0 * (.30 + .62 * hs)[:, None] + lean * 1.0 + np.array([0, .18, 0]) * hs[:, None] + r.normal(0, .15, (n, 3))); end[fall] = L2(flow[fall] * .7 + np.array([.1, -.75, .25]) + r.normal(0, .12, (int(fall.sum()), 3)))
    ln = (.013 + .031 * hs + .012 * front * hs) * np.where(leader, r.uniform(1.0, 1.32, n), r.uniform(.66, .95, n)) * k; ln[fall] *= 1.62; wd = np.where(leader, r.uniform(.0080, .0112, n), r.uniform(.0058, .0082, n)) * (.72 + .28 * hs) * k
    K = 7; t = np.linspace(0, 1, K); step = np.stack([L2(d0 * (1 - x ** 1.4) + end * x ** 1.4) for x in t], 1); G = np.zeros((n, K, 3)); G[:, 0] = p0 - n0 * .004 * k
    for i in range(1, K): G[:, i] = G[:, i - 1] + (step[:, i - 1] + step[:, i]) / 2 * (ln / (K - 1))[:, None]
    prof = np.interp(t, [0, .25, .55, .8, 1], [.85, 1.0, .74, .40, .05])
    X, Y, U, I = [], [], [], []; o = 0
    for i in range(n):
        T = step[i]; e = L2(np.cross(T, [0, 0, 1] if abs(T[0, 2]) < .8 else [1, 0, 0])); g = L2(np.cross(e, T)); spin = r.uniform(0, np.pi)
        for j in range(3 if leader[i] else 2):
            an = spin + j * np.pi / (3 if leader[i] else 2) + t * r.normal(0, .5); side = e * np.cos(an)[:, None] + g * np.sin(an)[:, None]; bow = L2(np.cross(side, T)); cu = r.integers(0, 8) / 8; off = bow * (prof * wd[i] * .22 * r.normal())[:, None]
            for q, sg in ((0, -1), (1, 0), (2, 1)): X.append(G[i] + off + side * (sg * prof * wd[i] * .62)[:, None] + bow * (prof * wd[i] * (.26 if sg == 0 else -.10))[:, None]); Y.append(L2(bow * np.sign((bow * n0[i]).sum(1, keepdims=True) + 1e-9) * .25 + n0[i] * .55 + side * sg * .55 + L2(G[i] - G[i, 0] + n0[i] * .01) * .25)); U.append(np.c_[np.full(K, cu + (q * .5) * .125 * .96 + .0025), t * .985 + .008])
            q_ = np.arange(K - 1); A = o + q_; I += [np.c_[A, A + K, A + 1], np.c_[A + 1, A + K, A + K + 1], np.c_[A + K, A + 2 * K, A + K + 1], np.c_[A + K + 1, A + 2 * K, A + 2 * K + 1]]; o += 3 * K
    out = np.concatenate(X), np.concatenate(Y), np.concatenate(U), np.concatenate(I)
    if save: np.savez_compressed(save, G=G.astype("f4"), w=wd.astype("f4"), prof=prof, leader=leader, n0=n0.astype("f4"), mesh=out[0].astype("f4"))
    print("  locks", n, "triangles", len(out[3]), "length mm", (ln.min() * 1000).round(), (ln.max() * 1000).round()); return out
if __name__ == "__main__":
    import cv2; W, H, r = 2048, 1024, np.random.default_rng(4); a = np.zeros((H, W), np.float32); c = np.zeros((H, W), np.float32)      # eight bundles side by side, root at the top
    for b in range(8):
        for q in range(150):
            x = r.uniform(.04, .96); ln = np.clip(r.normal(.90, .12), .45, .995) if q > 26 else r.uniform(.93, 1.0); w = r.uniform(1.6, 3.4); g = r.uniform(.45, 1.0); y = np.linspace(0, ln, 40); xs = x + .035 * np.sin(y * r.uniform(2, 6) + r.uniform(0, 6)) * y + r.normal(0, .05) * y ** 2; P = np.c_[(b + np.clip(xs, .02, .98)) * W / 8, y * H]
            for i in range(39): th = max(1, w * (1 - (y[i] / ln) ** 3 * .75)); l = np.zeros_like; p, z = P[i], P[i + 1]; cv2.line(a, tuple(int(v * 16) for v in p), tuple(int(v * 16) for v in z), 1.0, int(round(th)), cv2.LINE_AA, 4); cv2.line(c, tuple(int(v * 16) for v in p), tuple(int(v * 16) for v in z), g, int(round(th)), cv2.LINE_AA, 4)
    yy = np.linspace(0, 1, H)[:, None]; a = np.maximum(a, np.clip(1.25 - yy * 2.6, 0, 1)); c = np.maximum(c, .30); a = cv2.GaussianBlur(a, (0, 0), .8); col = np.dstack([c * .9, c * .95, c]) ; cv2.imwrite(sys.argv[1], (np.dstack([col, a]) * 255).clip(0, 255).astype(np.uint8))
