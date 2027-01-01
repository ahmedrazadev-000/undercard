"""Gives every clip real arms. The fists stay exactly where the choreography put them; how the arm gets there is worked out again the way a body does it:
the shoulder blade comes forward with a reach and up with a raised arm, the elbow is a hinge and bends only about its own axis, the forearm turns no further than a forearm can, the wrist follows a little late and is straight when a blow lands.
usage: python tools/anatomy.py <dir with *_body.glb and *_anim.glb> <tracks dir> [fighter ...]   -> <dir>/<id>_arms.bin + .json, put into the models by tools/anatomy.mjs"""
import sys, os, glob, json, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rig import *; from arm_audit import clips, measure, n_
from choreo import blade_points; from gait import walk; from scipy.ndimage import gaussian_filter1d, median_filter
N_BAD = [0, 0]; N_IN = [0, 0]
def trunk(path, rig):
    """How wide and deep the trunk of this very body is, at belly and chest: half width, front, back. Metres, from the line of the spine."""
    g, b = load_glb(path); V = []
    for i, nd in enumerate(g['nodes']):
        if 'mesh' not in nd: continue
        for pr in g['meshes'][nd['mesh']]['primitives']:
            a = g['accessors'][pr['attributes']['POSITION']]; v = g['bufferViews'][a['bufferView']]; n = a['count']; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 12); raw = np.frombuffer(b, 'u1', st * (n - 1) + 12, o); V.append(np.lib.stride_tricks.as_strided(raw, (n, 12), (st, 1)).copy().view('<f4').reshape(-1, 3))
    V = np.concatenate(V).astype(float); H = rig.P0('Head')[1]; top = V[:, 1].max()
    if top > 10: V = V / 100
    a, c = rig.P0('Pelvis'), rig.P0('Spine2'); sw = abs(rig.P0('L UpperArm')[0]); out = []
    for lo, hi in ((a[1] + .02, (a[1] + c[1]) / 2), ((a[1] + c[1]) / 2, c[1] + .08)):
        q = V[(V[:, 1] > lo) & (V[:, 1] < hi) & (np.abs(V[:, 0]) < sw * .92)]; m = q[np.abs(q[:, 0]) < sw * .4]; ax = (a[2] + c[2]) / 2; out.append((min(sw * .95, np.percentile(np.abs(q[:, 0]), 97)), np.percentile(m[:, 2], 96) - ax, ax - np.percentile(m[:, 2], 4)))
    return out
LOOP = {'idle', 'walkF', 'walkB', 'block', 'run'}; S01 = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); dot = lambda a, b: (a * b).sum(-1)
gs = lambda a, s, lp: gaussian_filter1d(a, s, axis=0, mode='wrap' if lp else 'nearest') if len(a) > 3 else a
def frame(u, h): return np.stack([u, h, np.cross(u, h)], -1)
def soft(x, lim, hard): a = np.abs(x); return np.where(a <= lim, x, np.sign(x) * (lim + (hard - lim) * np.tanh((a - lim) / (hard - lim))))
def twist_of(Q, ax):
    """Splits rotations into a turn about `ax` (degrees) and what is left over."""
    q = Rot.from_matrix(Q).as_quat(); t = 2 * np.degrees(np.arctan2(dot(q[:, :3], ax), q[:, 3])); return (t + 180) % 360 - 180
def measure_wrist(rig, R, s): iF, iH = rig.idx[s + ' Forearm'], rig.idx[s + ' Hand']; f, h = n_(rig.bindP[iH] - rig.bindP[iF]), n_(rig.bindP[rig.idx[s + ' Finger2']] - rig.bindP[iH]); return np.degrees(np.arccos(np.clip(dot(R[:, iF] @ rig.bindR[iF].T @ f, R[:, iH] @ rig.bindR[iH].T @ h), -1, 1))) - np.degrees(np.arccos(f @ h))
def arms(rig, Q, root, lp, curl, hits_by, steel, tk):
    hits = [h for h, _ in hits_by]
    p = Pose(rig, Q, root); n = len(p); ix = rig.idx
    if n < 2: return Q
    R, P = p.world(); R, P = R.copy(), P.copy(); t = np.arange(n); CH = R[:, ix['Spine2']] @ rig.bindR[ix['Spine2']].T; inv = np.swapaxes(CH, 1, 2); far = np.ones(n)
    for h in hits: far = np.minimum(far, 1 - np.exp(-((t - h) / 4.) ** 2))
    ch = {}; A0, A1 = P[:, ix['Pelvis']], P[:, ix['Neck']]; al_ = A1 - A0; ll_ = dot(al_, al_)
    def depth(pt, pad):
        """1 on the skin of the trunk, less inside. And the way out."""
        u_ = dot(pt - A0, al_) / ll_; q = np.einsum('nij,nj->ni', inv, pt - (A0 + al_ * np.clip(u_, 0, 1)[:, None])); k_ = np.clip((u_ - .25) / .45, 0, 1); wd, fr, bk = [tk[0][i] * (1 - k_) + tk[1][i] * k_ + pad for i in range(3)]; zz = np.where(q[:, 2] > 0, fr, bk); e_ = np.sqrt((q[:, 0] / wd) ** 2 + (q[:, 2] / zz) ** 2); e_ = np.where((u_ < -.06) | (u_ > .98), 2, e_); return e_, q, wd, fr
    for s, sg in (('L', 1), ('R', -1)):
        iC, iU, iF, iH, iK = [ix[f'{s} {b}'] for b in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Finger2')]; B = rig.bindR; bP = rig.bindP; bu, bf = n_(bP[iF] - bP[iU]), n_(bP[iH] - bP[iF]); hb = n_(np.cross(bu, bf)); b0 = np.arccos(bu @ bf); Cn, S, E, W = P[:, iC], P[:, iU], P[:, iF], P[:, iH].copy(); l1, l2 = np.linalg.norm(bP[iF] - bP[iU]), np.linalg.norm(bP[iH] - bP[iF]); l1, l2 = np.linalg.norm(E[0] - S[0]), np.linalg.norm(W[0] - E[0])
        keep = np.ones(n)      # the fist that lands is led by the blow itself
        for hit, limb in hits_by:
            if limb == s: keep = np.minimum(keep, S01((np.abs(t - hit) - 3) / 9.))
        # a raised arm cannot go behind the back: the hand stays where a shoulder lets it be (only right overhead may it pass a little behind)
        if not steel:
            L_ = l1 + l2; r_ = np.einsum('nij,nj->ni', inv, W - S) / L_; zl = np.interp(r_[:, 1], [-.95, -.6, -.15, .25, .55, .85], [-.30, -.34, .04, .20, .02, -.10]); need = np.maximum(0, zl - r_[:, 2]) * (P[:, iH][:, 1] > .3); need = np.maximum(need, gs(need, 2.5, lp)); N_BAD[0] += int((need > .06).sum()); N_BAD[1] += n; W = W + np.einsum('nij,nj->ni', CH, np.stack([0 * need, 0 * need, need * L_ * keep], 1))
        # no hand inside the body: it is brought out through the nearest side, in front when in doubt
        if not steel:
            e_, q_, wd, fr = depth(W, .055 * L_ / .55); N_IN[0] += int((e_ < .86).sum()); N_IN[1] += n; inn = np.maximum(0, 1 - e_); tx = np.where(np.abs(q_[:, 0]) > wd * .62, q_[:, 0] / np.maximum(e_, .2), q_[:, 0]); tz = np.where(np.abs(q_[:, 0]) > wd * .62, q_[:, 2] / np.maximum(e_, .2), fr * np.sqrt(np.maximum(.05, 1 - (q_[:, 0] / wd) ** 2))); mv = np.stack([tx - q_[:, 0], 0 * tx, tz - q_[:, 2]], 1) * (inn > 0)[:, None]; mv = np.where(np.abs(mv).sum(1, keepdims=True) > 0, np.sign(mv) * np.maximum(np.abs(mv), np.abs(gs(mv, 2, lp))), gs(mv, 2, lp)); W = W + np.einsum('nij,nj->ni', CH, mv * keep[:, None])
        # shoulder blade
        uc = np.einsum('nij,nj->ni', inv, n_(E - S)); rc = np.einsum('nij,nj->ni', inv, W - S) / (l1 + l2); uc = np.where((np.linalg.norm(W - P[:, iH], axis=1) > .02)[:, None], n_(uc + rc), uc); al = np.degrees(np.arccos(np.clip(-uc[:, 1], -1, 1))); up = np.clip(.20 * np.maximum(0, al - 45), 0, 20); fw = 19 * S01((rc[:, 2] - .38) / .58) + 6 * S01((-sg * rc[:, 0] - .05) / .5) * (rc[:, 2] > 0) - 13 * S01((-uc[:, 2] - .15) / .7); hang = -4 * S01((rc[:, 1] * -1 - .7) / .3); up, fw = gs(up + hang, 2.2, lp), gs(fw, 2.0, lp)
        D = Rot.from_rotvec(np.einsum('nij,nj->ni', CH, np.stack([0 * up, -sg * np.radians(fw), sg * np.radians(up)], 1))).as_matrix(); S1 = Cn + np.einsum('nij,nj->ni', D, S - Cn)
        # a raised blade must never make the fist come short
        L = l1 + l2; d0 = np.linalg.norm(W - S, axis=1); d1 = np.linalg.norm(W - S1, axis=1); over = (d1 > L * .997) & (d1 > d0); k = np.where(over, 0., 1.); k = np.minimum(k, gs(k, 2, lp)); D = Rot.from_rotvec(Rot.from_matrix(D).as_rotvec() * k[:, None]).as_matrix(); S1 = Cn + np.einsum('nij,nj->ni', D, S - Cn); ch[f'{s} Clavicle'] = D @ R[:, iC]
        # an arm that was stretched stays stretched: the fist travels with the shoulder
        if not steel: d1 = np.linalg.norm(W - S1, axis=1); go = np.maximum(0, d0 - d1) * S01((d0 / L - .86) / .10) * (W[:, 1] > .3); W = W + n_(W - S1) * gs(go, 1.2, lp)[:, None]
        v = W - S1; d = np.clip(np.linalg.norm(v, axis=1), abs(l1 - l2) + .01, L * .9985); w = n_(v); x = (l1 ** 2 - l2 ** 2 + d ** 2) / (2 * d); hh = np.sqrt(np.maximum(l1 ** 2 - x ** 2, 0)); W1 = S1 + w * d[:, None]
        pv = E - (S + W) / 2; pv = pv - dot(pv, w)[:, None] * w; weak = np.linalg.norm(pv, axis=1) < .004; out = np.einsum('nij,j->ni', CH, np.array([sg * .55, -1, -.25])); out = n_(out - dot(out, w)[:, None] * w); pv = np.where(weak[:, None], out, n_(pv))
        # the plane the arm bends in is an angle about the line from shoulder to fist. It is measured against a frame that is carried along that line without turning, so an elbow can move but never flip
        RH0 = R[:, iH]; bh = B[iH]; E1_ = np.zeros((n, 3)); e0 = out[0]; E1_[0] = e0
        for i in range(1, n): c_ = np.cross(w[i - 1], w[i]); sn = np.linalg.norm(c_); e0 = Rot.from_rotvec(c_ / max(sn, 1e-9) * np.arctan2(sn, w[i - 1] @ w[i])).apply(e0); e0 -= (e0 @ w[i]) * w[i]; e0 /= np.linalg.norm(e0); E1_[i] = e0
        E2_ = np.cross(w, E1_); old = np.arctan2(dot(pv, E2_), dot(pv, E1_)); sure = np.clip(hh / .06, .08, 1); grid = np.radians(np.arange(0, 360, 12)); cost = []; wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
        def solve(th):
            th = np.broadcast_to(th, (n,))[:, None]; q = E1_ * np.cos(th) + E2_ * np.sin(th); e = S1 + w * x[:, None] + q * hh[:, None]; u, f = n_(e - S1), n_(W1 - e); return e, u, f, np.cross(q, w)
        def upper(u, h): return frame(u, h) @ frame(bu[None], hb[None])[0].T
        def lower(f, h): return frame(f, h) @ frame(bf[None], hb[None])[0].T
        for dl in grid:
            e, u, f, h = solve(dl); RU = upper(u, h); loc = inv @ RU; sw = swing(np.broadcast_to(bu, u.shape), np.einsum('nij,nj->ni', inv, u)); rho = twist_of(loc @ np.swapaxes(sw, 1, 2), np.einsum('nij,nj->ni', inv, u)); RF = lower(f, h); phi = twist_of(RH0 @ np.swapaxes(RF @ bh, 1, 2), f); mid = depth(e, .035)[0]; mid2 = depth((e + W1) / 2, .03)[0]; cost.append((np.maximum(0, .97 - mid) / .22) ** 2 + (np.maximum(0, .97 - mid2) / .22) ** 2 + (np.maximum(0, np.abs(rho) - 88) / 22) ** 2 + (np.maximum(0, np.abs(phi) - 72) / (20 if steel else 42)) ** 2 + sure * np.minimum(3.2, (wrap(dl - old) / 1.05) ** 2) + (np.maximum(0, -np.einsum('nij,nj->ni', inv, u)[:, 2] - np.interp(np.einsum('nij,nj->ni', inv, u)[:, 1], [-.9, -.55, -.1], [.85, .6, .28])) / .12) ** 2)
        cost = np.array(cost); cost = gs(cost.T, 1.2, lp).T; J = (wrap(grid[:, None] - grid[None]) / np.radians(15)) ** 2 * .55 + 6 * (np.abs(wrap(grid[:, None] - grid[None])) > np.radians(40)); rep = 3 if lp else 1; C2 = np.tile(cost, (1, rep)); N2 = n * rep; m = np.zeros_like(C2); bk = np.zeros(C2.shape, int); m[:, 0] = C2[:, 0]
        for i in range(1, N2): c = m[:, i - 1][None] + J; bk[:, i] = c.argmin(1); m[:, i] = C2[:, i] + c.min(1)
        pth = np.zeros(N2, int); pth[-1] = m[:, -1].argmin()
        for i in range(N2 - 1, 0, -1): pth[i - 1] = bk[pth[i], i]
        th = np.unwrap(grid[pth]); th = gaussian_filter1d(th, 2.6, mode='nearest'); th = th[n:2 * n] if lp else th
        if lp: gap = wrap(th[0] - th[-1]); th = th + np.linspace(0, 1, n) * (gap if abs(gap) < .6 else 0) * 0
        e, u, f, h = solve(th); bend = np.arccos(np.clip(dot(u, f), -1, 1)); RU = upper(u, h); hf = n_(h - dot(h, f)[:, None] * f); RF = lower(f, hf); ch[f'{s} UpperArm'], ch[f'{s} Forearm'] = RU @ B[iU], RF @ B[iF]
        # hand
        mg = np.radians(measure_wrist(rig, R, s)); RN = RF @ bh; rel = RH0 @ np.swapaxes(RN, 1, 2); phi = np.degrees(np.unwrap(np.radians(twist_of(rel, f)))); phi -= 360 * np.round(np.median(phi) / 360); hard = steel
        if not hard:
            # the fist turns over on the way: palm down where a straight blow lands, palm towards oneself in an uppercut
            th = n_(bP[ix[f'{s} Finger1']] - bP[ix[f'{s} Finger4']]); th0 = np.einsum('nij,j->ni', RF, th); th0 = n_(th0 - dot(th0, f)[:, None] * f)
            for hit, limb in hits_by:
                if limb != s or not 0 <= hit < n: continue
                k = int(hit); b = np.degrees(bend[k]); fx = np.einsum('nij,nj->ni', inv, f)[k]; open_ = mg[k] > np.radians(24); want_ = None
                if b < 48 and f[k, 2] > .5 and not open_: want_ = np.array([-sg * .90, .42, 0.])
                elif b > 55 and f[k, 1] > .70: want_ = np.array([sg * .80, .1, -.55])
                if want_ is None: continue
                g_ = S01((t - (k - 8)) / 7.) * (1 - S01((t - (k + 4)) / 9.)); tv = np.broadcast_to(want_, f.shape); tv = n_(tv - dot(tv, f)[:, None] * f); ph = np.degrees(np.arctan2(dot(np.cross(th0, tv), f), dot(th0, tv))); ph = ph[k] + (np.degrees(np.unwrap(np.radians(ph))) - np.degrees(np.unwrap(np.radians(ph)))[k]); ph = np.clip(ph, -86, 86); phi = phi * (1 - g_) + ph * g_
            phi = soft(phi, 66, 88); from_ = np.concatenate([phi] * 3) if lp else phi; from_ = median_filter(from_, 5, mode='nearest'); sl = 13.
            def slew(a):
                o_ = a.copy()
                for i in range(1, len(o_)): o_[i] = np.clip(o_[i], o_[i - 1] - sl, o_[i - 1] + sl)
                return o_
            from_ = gaussian_filter1d((slew(from_) + slew(from_[::-1])[::-1]) / 2, 1.5, mode='nearest'); phi = from_[n:2 * n] if lp else from_
        tw = Rot.from_rotvec(f * np.radians(phi)[:, None]); sv = (Rot.from_matrix(rel) * Rot.from_rotvec(f * np.radians(twist_of(rel, f))[:, None]).inv()).as_rotvec(); mg = np.linalg.norm(sv, axis=1); sv = gs(sv, 1.2, lp) if not steel else sv; mg = np.linalg.norm(sv, axis=1); sv = sv * (np.radians(soft(np.degrees(mg), 48, 68)) / np.maximum(mg, 1e-6))[:, None]
        if not hard:
            dR = Rot.from_matrix(RF[1:] @ np.swapaxes(RF[:-1], 1, 2)).as_rotvec(); om = np.concatenate([dR[:1], dR]) * 60; om -= dot(om, f)[:, None] * f; lag = -gs(om, 2.0, lp) * .020; g = np.linalg.norm(lag, axis=1); lim = np.radians(9 if curl > .8 else 20); lag = lag * (lim * np.tanh(g / lim) / np.maximum(g, 1e-6))[:, None] * far[:, None]; sv = sv * (1 if curl < .8 else .6 + .4 * far)[:, None] if not np.isscalar(far) and curl >= .8 else sv; ch[f'{s} Hand'] = (Rot.from_rotvec(lag) * Rot.from_rotvec(sv) * tw).as_matrix() @ RN; h_ = ch[f'{s} Hand']; lo_ = np.swapaxes(ch[f'{s} Forearm'], 1, 2) @ h_; ch[f'{s} Hand'] = ch[f'{s} Forearm'] @ calm_all(lo_, 42) if steps_(lo_).max() > 60 else h_
        else:
            lim = np.radians(45 if s == 'R' else 30)
            def calm(Z):
                Z = Z.copy()
                for i in range(1, n):
                    r_ = Rot.from_matrix(Z[i] @ Z[i - 1].T).as_rotvec(); a_ = np.linalg.norm(r_)
                    if a_ > lim: Z[i] = Rot.from_rotvec(r_ / a_ * lim).as_matrix() @ Z[i - 1]
                return Z
            A_, B_ = calm(RH0), calm(RH0[::-1])[::-1]; r_ = Rot.from_matrix(B_ @ np.swapaxes(A_, 1, 2)).as_rotvec(); ch[f'{s} Hand'] = Rot.from_rotvec(r_ * .5).as_matrix() @ A_
    return p.set_world(ch).q
def calm_all(Z, lim):
    """Spreads a turn that happens between two pictures over the pictures around it."""
    lim = np.radians(lim)
    def one(Z):
        Z = Z.copy()
        for i in range(1, len(Z)):
            r = Rot.from_matrix(Z[i] @ Z[i - 1].T).as_rotvec(); a = np.linalg.norm(r)
            if a > lim: Z[i] = Rot.from_rotvec(r / a * lim).as_matrix() @ Z[i - 1]
        return Z
    a, b = one(Z), one(Z[::-1])[::-1]; r = Rot.from_matrix(b @ np.swapaxes(a, 1, 2)).as_rotvec(); return Rot.from_rotvec(r * .5).as_matrix() @ a
def steps_(Z): return np.degrees(np.linalg.norm(Rot.from_matrix(Z[1:] @ np.swapaxes(Z[:-1], 1, 2)).as_rotvec(), axis=1))
def legs(rig, Q, root, lp):
    """Hips, knees and ankles the same way: the knee is a hinge, looks roughly where the foot points, and never flips. Feet stay where they were."""
    p = Pose(rig, Q, root); n = len(p); ix = rig.idx
    if n < 4: return Q
    R0, P0 = p.world(); T = R0[:, 0]; a = steps_(T)
    if a.max() > 60 and np.median(a) < 30: p.set_world({rig.names[0]: calm_all(T, 30)})
    R, P = p.world(); HIP = R[:, ix['Pelvis']] @ rig.bindR[ix['Pelvis']].T; inv = np.swapaxes(HIP, 1, 2); ch = {}; wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
    for s, sg in (('L', 1), ('R', -1)):
        iU, iF, iH, iT = [ix[f'{s} {b}'] for b in ('Thigh', 'Calf', 'Foot', 'Toe0')]; B, bP = rig.bindR, rig.bindP; bu, bf = n_(bP[iF] - bP[iU]), n_(bP[iH] - bP[iF]); X = np.array([1., 0, 0]); hu0 = n_(X - (X @ bu) * bu); hf0 = n_(X - (X @ bf) * bf); S, E, W = P[:, iU], P0[:, iF], P0[:, iH]; l1, l2 = np.linalg.norm(P[0, iF] - P[0, iU]), np.linalg.norm(P[0, iH] - P[0, iF]); v = W - S; d = np.clip(np.linalg.norm(v, axis=1), abs(l1 - l2) + .01, (l1 + l2) * .9985); w = n_(v); x = (l1 ** 2 - l2 ** 2 + d ** 2) / (2 * d); hh = np.sqrt(np.maximum(l1 ** 2 - x ** 2, 0)); W1 = S + w * d[:, None]
        pv = E - (S + W) / 2; pv = pv - dot(pv, w)[:, None] * w; RH = R0[:, iH]; toe = np.einsum('nij,j->ni', RH @ B[iH].T, n_(np.array([bP[iT][0] - bP[iH][0], 0, bP[iT][2] - bP[iH][2]]))); fwd = n_(toe - dot(toe, w)[:, None] * w + 1e-6); hip = np.einsum('nij,j->ni', HIP, np.array([sg * .12, 0, 1.])); hip = n_(hip - dot(hip, w)[:, None] * w + 1e-6)
        E1_ = np.zeros((n, 3)); e0 = hip[0]; E1_[0] = e0
        for i in range(1, n): c_ = np.cross(w[i - 1], w[i]); sn = np.linalg.norm(c_); e0 = Rot.from_rotvec(c_ / max(sn, 1e-9) * np.arctan2(sn, w[i - 1] @ w[i])).apply(e0); e0 -= (e0 @ w[i]) * w[i]; e0 /= np.linalg.norm(e0); E1_[i] = e0
        E2_ = np.cross(w, E1_); A = lambda q: np.arctan2(dot(q, E2_), dot(q, E1_)); old, ft, hp = A(pv), A(fwd), A(hip); sure = np.clip(hh / .07, .05, 1); fl = np.clip(np.linalg.norm(toe - dot(toe, w)[:, None] * w, axis=1) / .5, 0, 1); grid = np.radians(np.arange(0, 360, 10))
        def solve(th): th = np.broadcast_to(th, (n,))[:, None]; q = E1_ * np.cos(th) + E2_ * np.sin(th); e = S + w * x[:, None] + q * hh[:, None]; u, f = n_(e - S), n_(W1 - e); return e, u, f, np.cross(q, w)
        cost = np.array([sure * np.minimum(3.5, (wrap(g - old) / .8) ** 2) + fl * np.maximum(0, np.abs(wrap(g - ft)) - .75) ** 2 * 3 + np.maximum(0, np.abs(wrap(g - hp)) - 1.25) ** 2 * 4 for g in grid]); cost = gs(cost.T, 1.0, lp).T; D_ = np.abs(wrap(grid[:, None] - grid[None])); J = (D_ / np.radians(14)) ** 2 * .6 + 6 * (D_ > np.radians(40)); rep = 3 if lp else 1; C2 = np.tile(cost, (1, rep)); N2 = n * rep; m = np.zeros_like(C2); bk = np.zeros(C2.shape, int); m[:, 0] = C2[:, 0]
        for i in range(1, N2): c = m[:, i - 1][None] + J; bk[:, i] = c.argmin(1); m[:, i] = C2[:, i] + c.min(1)
        pth = np.zeros(N2, int); pth[-1] = m[:, -1].argmin()
        for i in range(N2 - 1, 0, -1): pth[i - 1] = bk[pth[i], i]
        th = gaussian_filter1d(np.unwrap(grid[pth]), 2.2, mode='nearest'); th = th[n:2 * n] if lp else th; e, u, f, h = solve(th); M1 = frame(u, h) @ frame(bu[None], hu0[None])[0].T; M2 = frame(f, h) @ frame(bf[None], hf0[None])[0].T; ch[f'{s} Thigh'], ch[f'{s} Calf'] = M1 @ B[iU], M2 @ B[iF]
        # the ankle: what the foot did in the world, but no further than an ankle goes
        rel = (M2 @ B[iH] ); r = Rot.from_matrix(RH @ np.swapaxes(rel, 1, 2)).as_rotvec(); g = np.linalg.norm(r, axis=1); big = np.degrees(g) > 62; r = r * (np.radians(soft(np.degrees(g), 52, 78)) / np.maximum(g, 1e-6))[:, None]; ch[f'{s} Foot'] = calm_all(Rot.from_rotvec(r).as_matrix() @ rel, 34)
    return p.set_world(ch).q
CHAIN = {'LP': ['L Clavicle', 'L UpperArm', 'L Forearm', 'L Hand'], 'RP': ['R Clavicle', 'R UpperArm', 'R Forearm', 'R Hand'], 'LK': ['L Thigh', 'L Calf', 'L Foot'], 'RK': ['R Thigh', 'R Calf', 'R Foot']}; SNAPS = [0]
def unsnap(rig, q, root, m, width=5):
    """A limb that turns a long way between two pictures while it hardly moves before and after them has been pulled, not moved. The turn is shared out over the pictures around it. The limb that strikes keeps its moment of contact exactly."""
    q = q.copy(); n = len(q); hit = m.get('impact', -99)
    for limb, C in CHAIN.items():
        J = [rig.idx[c] for c in C]
        for lap in range(3):
            d = np.stack([np.degrees((Rot.from_quat(q[1:, j]) * Rot.from_quat(q[:-1, j]).inv()).magnitude()) for j in J], 1); w = d.max(1); todo = [f for f in np.argsort(-w) if w[f] > 42 and np.median(np.r_[w[max(0, f - 3):f], w[f + 1:f + 4], 0]) < w[f] * .34][:6]; done = []
            for f in todo:
                if any(abs(f - g) < 4 for g in done): continue
                done.append(f); a, b = min(width, f), min(width, n - 2 - f)
                if m.get('limb') == limb and hit >= 0:
                    if hit <= f: a = min(a, max(0, f - hit - 1))
                    else: b = min(b, max(0, hit - f - 2))
                if a + b < 2: continue
                SNAPS[0] += 1
                for j in J:
                    A, B = Rot.from_quat(q[f, j]), Rot.from_quat(q[f + 1, j]); D = (B * A.inv()).as_rotvec(); share = a / (a + b)
                    for i in range(a): t = (a - i) / a; t = t * t * (3 - 2 * t); q[f - i, j] = (Rot.from_rotvec(D * share * t) * Rot.from_quat(q[f - i, j])).as_quat()
                    for i in range(b): t = (b - i) / b; t = t * t * (3 - 2 * t); q[f + 1 + i, j] = (Rot.from_rotvec(-D * (1 - share) * t) * Rot.from_quat(q[f + 1 + i, j])).as_quat()
    return q
if __name__ == '__main__':
    D, TR = sys.argv[1:3]; who = sys.argv[3:] or sorted(os.path.basename(f)[:-9] for f in glob.glob(f'{D}/*_anim.glb')); CURL = dict(matteo=.92, camille=.8, thiago=.3, lin=.06, nadia=.18, vorga=.5, drakor=.55, volt=.55, star=.7, rime=.3, beast=.42, ahmed=.62); tot = []
    for id_ in who:
        rig = Rig(f'{D}/{id_}_body.glb'); whole = json.load(open(f'{TR}/{id_}_tracks.json')); meta = whole['clips']; bad = 0.; tk = trunk(f'{D}/{id_}_body.glb', rig); blob, head, A, off, was = b'', [], [], 0., []
        every = list(clips(rig, f'{D}/{id_}_anim.glb')); st = next(x for x in every if x[0] == 'idle')
        for name, Q, root in every:
            m = meta.get(name, {}); fresh = name in ('walkF', 'walkB')
            if fresh: Q, root = walk(rig, id_, st[1][0], st[2][0], m['frames'], m['speed'], 1 if name == 'walkF' else -1); Q = np.concatenate([Q, Q[:1]]); root = np.concatenate([root, root[:1]])
            sd = {'LP': 'L', 'RP': 'R'}.get(m.get('limb')); hits = ([(m['impact'], sd)] if 'impact' in m else []); Q1 = legs(rig, Q, root, name in LOOP); steel = id_ == 'matteo' and name not in LOOP - {'idle', 'block'}; q = arms(rig, Q1, root, name in LOOP, CURL.get(id_, 1), hits, steel, tk); _, P0 = rig.fk(Q, root); _, P1 = rig.fk(q, root); off = max(off, max(np.linalg.norm(P0[:, rig.idx[s + ' Hand']] - P1[:, rig.idx[s + ' Hand']], axis=1).max() for s in 'LR'))
            if not fresh: q = unsnap(rig, q, root, m)
            # a new walk moves everything
            if fresh:
                R1, P1 = rig.fk(q, root); N = m['frames']
                for k, b in dict(head='Head', chest='Spine2', hips='Pelvis', kneeL='L Calf', kneeR='R Calf', footL='L Foot', footR='R Foot').items():
                    x = P1[:, rig.idx[b]].copy()
                    if k == 'head': x += R1[:, rig.idx['Head']] @ (rig.bindR[rig.idx['Head']].T @ np.array([0, .10, .02]))
                    if k[:4] == 'foot': x = x * .4 + P1[:, rig.idx[b[:2] + 'Toe0']] * .6
                    m['points'][k] = np.round(x[:N, [2, 1, 0]], 3).reshape(-1).tolist()
            # the fight itself must know where knuckles and elbows are now
            if m.get('points'):
                R1, P1 = rig.fk(q, root); N = len(m['points']['head']) // 3
                for k, b in (('handL', 'L Finger2'), ('handR', 'R Finger2'), ('elbowL', 'L Forearm'), ('elbowR', 'R Forearm')): j = rig.idx[b]; old = np.array(m['points'][k]).reshape(-1, 3); bad = max(bad, np.abs(old - P0[:N, j][:, [2, 1, 0]]).max()) if not os.path.exists(f'{D}/{id_}_arms.json') else bad; m['points'][k] = np.round(P1[:N, j][:, [2, 1, 0]], 3).reshape(-1).tolist()
                if 'bladeB' in m['points']:
                    for k, x in zip(('bladeB', 'bladeT'), blade_points(rig, R1, P1)): m['points'][k] = np.round(x[:N][:, [2, 1, 0]], 3).reshape(-1).tolist()
            a = measure(rig, q, root); A += [[a[s][k] for k in ('bend', 'fold', 'roll', 'wrist', 'blade')] for s in 'LR']; b = ['Bip01' if 'Bip01' in rig.idx else rig.names[0], 'L Thigh', 'L Calf', 'L Foot', 'R Thigh', 'R Calf', 'R Foot', 'L Clavicle', 'L UpperArm', 'L Forearm', 'L Hand', 'R Clavicle', 'R UpperArm', 'R Forearm', 'R Hand']; b = b + (['Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] if fresh else []); z = q[:, [rig.idx[x] for x in b]].copy()
            for i in range(1, len(z)): z[i][dot(z[i], z[i - 1]) < 0] *= -1
            head.append(dict(name=name, n=len(z), at=len(blob), bones=[x.replace(' ', '_') for x in b], root=fresh)); blob += z.astype('<f4').tobytes() + (root.astype('<f4').tobytes() if fresh else b'')
        json.dump(whole, open(f'{TR}/{id_}_tracks.json', 'w'), separators=(',', ':')); open(f'{D}/{id_}_arms.bin', 'wb').write(blob); json.dump(head, open(f'{D}/{id_}_arms.json', 'w')); a = np.concatenate([np.array(x) for x in A], 1); tot.append(a); print(f"{id_:8s} fold mean {a[1].mean():4.1f} p95 {np.percentile(a[1],95):4.1f} over 30: {(a[1]>30).mean()*100:4.1f}%  roll p95 {np.percentile(abs(a[2]),95):4.0f} over 90: {(abs(a[2])>90).mean()*100:4.1f}%  wrist p95 {np.percentile(abs(a[3]),95):3.0f}  blade sd {a[4].std():4.1f} range {np.ptp(a[4]):4.1f}  fist moved at most {off*1000:.1f} mm  tracks agreed to {bad*1000:.0f} mm", flush=True)
    print('snaps shared out:', SNAPS[0]); print('hands that had been inside the body: %.1f%% of frames' % (100 * N_IN[0] / max(1, N_IN[1]))); print('hands that had been behind the shoulder: %.1f%% of frames' % (100 * N_BAD[0] / max(1, N_BAD[1]))); a = np.concatenate(tot, 1); print('ALL fold mean %.1f over 30 in %.2f%%; roll over 90 in %.2f%%; blade sd %.1f' % (a[1].mean(), (a[1] > 30).mean() * 100, (abs(a[2]) > 90).mean() * 100, a[4].std()))
