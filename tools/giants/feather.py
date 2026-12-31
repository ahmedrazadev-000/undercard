"""Long separate feathers: the picture of four of them, and the way they stand on a body."""
from lib import *; from scipy.spatial import cKDTree
def picture(name, S=1024):
    """Four feathers side by side: two long ones, one ragged, one of down. Root at the top."""
    out = np.zeros((S, S, 4), np.float32); nrm = np.zeros((S, S, 3), np.float32); nrm[..., 0] = 1; W = S // 4; Y, X = np.meshgrid((np.arange(S) + .5) / S, (np.arange(W) + .5) / W * 2 - 1, indexing="ij")
    for q in range(4):
        r = np.random.default_rng(40 + q); bend = .10 * np.sin(Y * 2.6 + q); x = X - bend * Y; ax = np.abs(x); sd = np.sign(x); down = q == 3; wide = np.interp(Y, [0, .06, .20, .55, .82, .95, 1], [.05, .16, .62, .86, .74, .40, .02] if not down else [.1, .4, .8, .9, .8, .5, .05]); asym = np.where(sd > 0, 1., .84 if q % 2 else 1.); s = Y - ax * (.34 if not down else .22) * asym      # how far along the stem this barb begins
        line = lambda f, seed, n=2048: np.interp(np.clip(s, -.4, 1) * f % n, np.arange(n), np.random.default_rng(seed).normal(0, 1, n)); side = np.where(sd > 0, 1000, 0); lk = lambda f, sd_: np.where(sd > 0, line(f, sd_), line(f, sd_ + 500)); clump = lk(26, 7 * q + 1); fine = lk(190, 7 * q + 2); hair = lk(420, 7 * q + 3); edge = wide * asym * (1 + (.10 if q != 2 else .22) * clump + .05 * fine + (.22 * hair if down else .03 * hair)); a = np.clip((edge - ax) * 26 * (1 if not down else .4), 0, 1)
        gap = np.clip((np.where(sd > 0, line(9, 60 + q), line(9, 80 + q)) - (1.55 if q != 2 else 1.0)) * 5, 0, 1) * sm(ax, .10, .45); a = a * (1 - gap); 
        if down: a = a * np.clip(.65 + .5 * hair - ax * .5 + .3, 0, 1)
        stem = np.clip((np.interp(Y, [0, .5, 1], [.052, .030, .008]) - ax) * 60, 0, 1) * (Y < .97); a = np.maximum(a, stem); tone = .60 + .07 * clump + .055 * fine + .03 * hair; tone = tone * np.interp(Y, [0, .12, .6, 1], [.42, .72, 1.02, 1.10]); bar = .5 + .5 * np.sin(s * 34 + q * 2) ; tone = tone * (1 - (.16 if q == 0 else .05) * bar * sm(Y, .2, .4)); tip = sm(Y + .25 * clump * .1, .80, .92) * (.62 if q == 1 else .25); tone = tone * (1 - tip); c = np.dstack([tone * .93, tone * .97, tone * 1.0]); c = c * (1 - stem)[..., None] + np.array([.52, .60, .66]) * (np.interp(Y, [0, 1], [.75, 1.0]) * stem)[..., None]; z = (slice(None), slice(q * W, q * W + W)); out[z] = np.dstack([c, a]); hh = .5 * fine + .5 * hair + 2.2 * stem; gx = np.gradient(hh, axis=1) * .10 - sd * (1 - stem) * .22; nrm[z] = np.dstack([np.ones_like(gx), np.gradient(hh, axis=0) * .10, -gx * 1.0])
    al = out[..., 3]; rgb = fill(out[..., :3], (al > .4).astype(np.float32)); cv2.imwrite(f"{TEX}/{name}.png", (np.clip(np.dstack([rgb, al]), 0, 1) * 255 + .5).astype(np.uint8)); save(name + "_n", nrm / np.linalg.norm(nrm, axis=2, keepdims=True) * .5 + .5, 512)
class Coat:
    def __init__(s, body, *skins, W): s.b = body; s.V = np.concatenate([m.P for m in skins]); s.N = np.concatenate([m.N for m in skins]); s.W = np.concatenate([m.W for m in skins]); s.t = cKDTree(s.V); s.parts = []; s.n = 0; s.r = np.random.default_rng(17)
    def row(s, p, n, w, d, ln, wide, lift, fall, kind=0, rows=7, heavy=.25, loose=1., gap=.012, stiff=0.):
        """One feather: from p, first along d with a lift off the skin, then bending down. Never inside the body."""
        if s.b.__dict__.get("under") and s.b.under(p): return      # nothing grows through a coat
        t = np.linspace(0, 1, rows); st = ln / (rows - 1); Q = [p - n * .006]; dr = L2(d + n * lift)
        for i in range(1, rows): dn = L2(dr + np.array([0, -1, 0]) * fall * t[i] ** 1.2 + n * stiff * (1 - t[i])); q = Q[-1] + dn * st; _, j = s.t.query(q, k=3); h = ((q - s.V[j]) * s.N[j]).sum(1).mean(); g = gap * (.4 + t[i]); q = q + L2(s.N[j].mean(0)) * np.clip(g - h, 0, .10) * (np.linalg.norm(q - s.V[j[0]]) < .16); Q.append(q); dr = L2(q - Q[-2])
        Q = np.array(Q); T = L2(np.gradient(Q, axis=0)); side = L2(np.cross(T, n + .001)); tw = s.r.normal(0, .22) + s.r.normal(0, .25) * t; up = np.cross(side, T); side, up = side * np.cos(tw)[:, None] + up * np.sin(tw)[:, None], up * np.cos(tw)[:, None] - side * np.sin(tw)[:, None]; up = up * np.sign((up * n).sum(1).mean() + 1e-9); prof = np.interp(t, [0, .15, .5, 1], [.55, .95, 1, .92]) * wide / 2; P, N, U = [], [], []; u0 = kind * .25
        for k, x in enumerate((-1, 0, 1)): P.append(Q + side * (x * prof)[:, None] - up * (abs(x) * prof * .34)[:, None]); N.append(L2(up + side * x * .5 + n * .6)); U.append(np.c_[np.full(rows, u0 + (.5 + x * .49) * .25), .004 + t * .99])
        o = s.n; a = np.arange(rows - 1); F = []
        for k in range(2): A = o + k * rows + a; F += [np.c_[A, A + 1, A + rows], np.c_[A + 1, A + rows + 1, A + rows]]
        sw = np.tile(np.clip(t ** 1.25 * loose, 0, 1.), 3); s.parts.append((np.concatenate(P), np.concatenate(N), np.concatenate(U), np.repeat(w[None], 3 * rows, 0), np.concatenate(F), np.c_[sw, np.full(3 * rows, heavy)])); s.n += 3 * rows
    def mesh(s): c = lambda i: np.concatenate([p[i] for p in s.parts]); print("  feathers", len(s.parts)); return Mesh("feather", c(0), c(1), c(2), c(3), c(4), None, c(5))
def spread(P, w, gap, seed=1):
    """Evenly spread indices where w allows it."""
    r = np.random.default_rng(seed); o = r.permutation(np.where(w > 0)[0]); keep, pts = [], []; cell = {}
    for i in o:
        k = tuple((P[i] // gap).astype(int)); g = gap
        if any(np.linalg.norm(q - P[i]) < g for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) for q in cell.get((k[0] + a, k[1] + b, k[2] + c), ())): continue
        cell.setdefault(k, []).append(P[i]); keep.append(i)
    return np.array(keep, int)

def scattered(m, n, *more, seed=1):
    """Points anywhere on the surface, not only on its corners: place, direction, weights and whatever else belongs to the corners."""
    r = np.random.default_rng(seed); F = m.F; A = np.linalg.norm(np.cross(m.P[F[:, 1]] - m.P[F[:, 0]], m.P[F[:, 2]] - m.P[F[:, 0]]), axis=1); t = F[r.choice(len(F), n, p=A / A.sum())]; w = r.dirichlet([1, 1, 1], n); g = lambda a: (np.asarray(a)[t] * w.reshape(n, 3, *([1] * (np.ndim(a) - 1)))).sum(1); return [g(m.P), L2(g(m.N)), g(m.W), *[g(a) for a in more]]
