"""Fight choreography: strikes keyed the way a coach teaches them. Hips lead, chest follows, the limb arrives last, then snaps back.
Every technique is a list of keys (frame, channels). Channels are smooth splines, so nothing stops dead between keys.
World axes: +Z at the opponent, +X the fighter's left, +Y up. Yaw + turns the right side forward. Lengths in metres for a .80 m leg, scaled by K."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from rig import *
E1 = lambda ax, a: Rot.from_euler(ax, np.asarray(a, float)[..., None], degrees=True)
Ry = lambda a: E1("y", a)
class Choreo:
    def __init__(s, rig, stance, K):
        s.rig, s.S, s.K = rig, stance, K; R, P = stance.world(); s.R0, s.P0 = R[0], P[0]; ix = rig.idx
        s.foot = {a: s.P0[ix[a + " Foot"]].copy() for a in "LR"}; s.hand = {a: s.P0[ix[a + " Hand"]].copy() for a in "LR"}; s.chest = s.P0[ix["Spine2"]].copy(); s.head = s.P0[ix["Head"]][1]; s.sh = {a: s.P0[ix[a + " UpperArm"]].copy() for a in "LR"}
        s.fR = {a: s.R0[ix[a + " Foot"]].copy() for a in "LR"}
    BASE = dict(P=(0, 0, 0), yaw=0, pitch=0, roll=0, tw=0, bend=0, side=0, head=.85, nod=0)
    def track(s, n, keys, name, dim, default):
        f, v = [], []
        for k, d in keys:
            if name in d: f.append(k); v.append(np.broadcast_to(np.asarray(d[name], float), (dim,)))
        if not f: return np.tile(np.asarray(default, float).reshape(1, -1), (n, 1)) if dim > 1 else np.full((n, 1), float(default))
        if f[0] > 0: f.insert(0, 0); v.insert(0, np.broadcast_to(np.asarray(default, float), (dim,)))
        if f[-1] < n - 1: f.append(n - 1); v.append(np.broadcast_to(np.asarray(default, float), (dim,)))
        return PchipInterpolator(f, np.array(v))(np.arange(n)) if len(f) > 1 else np.tile(v[0], (n, 1))
    def play(s, n, keys, lead=(2, 1), end_yaw=0):
        """lead: frames by which hips and chest run ahead of the limb. Keys may give for each hand: Lg/Rg offset from guard (moves with the chest) or Lw/Rw world point; elbows Lp/Rp;
        for each foot: Lf/Rf world offset from its stance spot, or Lk/Rk world point of a kicking foot; Lh/Rh (yaw, heel lift deg); La/Ra 1 = free in the air; Lx/Rx toe point deg; Lq/Rq knee direction."""
        K, rig, ix = s.K, s.rig, s.rig.idx; M_ = {}; [M_.setdefault(int(k), {}).update(d) for k, d in sorted(keys, key=lambda k: k[0])]; keys = sorted(M_.items()); t = np.arange(n); g = lambda nm, d, df: s.track(n, keys, nm, d, df)
        ahead = lambda a, m: a[np.clip(t + (m * np.abs(np.sin(np.pi * t / (n - 1))) ** .5).round().astype(int), 0, n - 1)] if m else a
        P = g("P", 3, (0, 0, 0)) * K; yaw, pitch, roll = (ahead(g(k, 1, 0), lead[0])[:, 0] for k in ("yaw", "pitch", "roll")); tw, bend, side = (ahead(g(k, 1, 0), lead[1])[:, 0] for k in ("tw", "bend", "side"))
        p = Pose(rig, np.repeat(s.S.q, n, 0), np.repeat(s.S.root, n, 0)); p.root = p.root + P; p.root[:, 1] = np.maximum(p.root[:, 1], .43 * K); B = E1("x", pitch) * E1("z", roll) * Ry(yaw)
        # hips swing the trunk about the pelvis
        p.set_world({"Bip01": B.as_matrix() @ s.R0[ix["Bip01"]]})
        latx = B.apply(np.array([1., 0, 0])); fwd = B.apply(np.array([0, 0, 1.])); up = B.apply(np.array([0, 1., 0]))
        for b, w in (("Spine", .30), ("Spine1", .36), ("Spine2", .34)): p.rotate(b, np.radians(tw * w)[:, None] * up + np.radians(bend * w)[:, None] * latx + np.radians(side * w)[:, None] * fwd)
        R, W = p.world(); C = W[:, ix["Spine2"]]; Rel = R[:, ix["Spine2"]] @ s.R0[ix["Spine2"]].T
        # legs
        for a, pole0, sg in (("L", (.12, 0, 1), 1), ("R", (-.55, 0, 1), -1)):
            f0 = s.foot[a]; fr, fv = [0], [np.zeros(3)]
            for k, d in keys:
                if a + "f" in d: q = np.asarray(d[a + "f"], float) * K
                elif a + "k" in d: q = np.asarray(d[a + "k"], float) * K - f0
                else: continue
                if k == 0: fv[0] = q
                else: fr.append(k); fv.append(q)
            if fr[-1] < n - 1: fr.append(n - 1); fv.append(np.zeros(3))
            tgt = f0 + PchipInterpolator(fr, np.array(fv))(t); q = g(a + "q", 3, pole0); air = np.clip(g(a + "a", 1, 0)[:, 0], 0, 1); hy = g(a + "h", 2, (0, 0)); fx = g(a + "x", 1, 0)[:, 0]
            p.ik(LEG[a], tgt, q, keep_end=False); R, W = p.world(); Rc = R[:, ix[a + " Calf"]]; loc = rig.bindR[ix[a + " Calf"]].T @ rig.bindR[ix[a + " Foot"]]; ax = np.einsum("nij,j->ni", Rc, rig.bindR[ix[a + " Calf"]].T @ np.array([1., 0, 0]))
            free = Rot.from_rotvec(ax * np.radians(fx)[:, None]) * Rot.from_matrix(Rc @ loc); flat = Rot.from_euler("yx", np.c_[hy[:, 0], hy[:, 1]], degrees=True) * Rot.from_matrix(np.broadcast_to(s.fR[a], Rc.shape))
            rel = (flat.inv() * free).as_rotvec(); p.set_world({a + " Foot": (flat * Rot.from_rotvec(rel * air[:, None])).as_matrix()})
        # eyes stay on the opponent
        R, _ = p.world(); tgtR = Rot.from_euler("yx", [-8, 4], degrees=True).as_matrix() @ rig.bindR[ix["Head"]]; cur = Rot.from_matrix(R[:, ix["Head"]]); rel = (cur.inv() * Rot.from_matrix(np.broadcast_to(tgtR, (n, 3, 3)))).as_rotvec(); w = g("head", 1, .85)[:, 0]
        mag = np.linalg.norm(rel, axis=1); lim = np.minimum(1, np.radians(78) / np.maximum(mag, 1e-6)); half = cur * Rot.from_rotvec(rel * (w * lim * .28)[:, None]); Rn = Rot.from_matrix(R[:, ix["Neck"]]); wn = (half * cur.inv()); p.set_world({"Neck": (Rot.from_rotvec(wn.as_rotvec() * .9) * Rn).as_matrix()})
        R, _ = p.world(); cur = Rot.from_matrix(R[:, ix["Head"]]); rel = (cur.inv() * Rot.from_matrix(np.broadcast_to(tgtR, (n, 3, 3)))).as_rotvec(); mag = np.linalg.norm(rel, axis=1); lim = np.minimum(1, np.radians(55) / np.maximum(mag, 1e-6)); p.set_world({"Head": (cur * Rot.from_rotvec(rel * (w * lim)[:, None])).as_matrix()})
        nod = g("nod", 1, 0)[:, 0]
        if np.abs(nod).max() > 0: p.rotate("Head", np.c_[np.radians(nod), 0 * nod, 0 * nod])
        # arms last: on this skeleton the shoulders hang from the neck, so the head must be settled first
        for a, pole0 in (("L", (.45, -1, .1)), ("R", (-.55, -1, -.1))):
            h0 = s.hand[a] - s.chest; fr, fv = [], []
            for k, d in keys:
                if a + "g" in d: fr.append(k); fv.append(h0 + np.asarray(d[a + "g"], float) * K)
                elif a + "w" in d: fr.append(k); fv.append(Rel[k].T @ (np.asarray(d[a + "w"], float) * [K, 1, K] - C[k]))
            if not fr: fr, fv = [0], [h0]
            if fr[0] > 0: fr.insert(0, 0); fv.insert(0, h0)
            if fr[-1] < n - 1: fr.append(n - 1); fv.append(h0)
            loc = PchipInterpolator(fr, np.array(fv))(t); q = np.einsum("nij,nj->ni", Rel, g(a + "p", 3, pole0)); p.ik(ARM[a], C + np.einsum("nij,nj->ni", Rel, loc), q, keep_end=False); r = g(a + "r", 1, 0)[:, 0]
            if np.abs(r).max() > 0: R, W = p.world(); ax = L2(W[:, ix[a + " Hand"]] - W[:, ix[a + " Forearm"]]); p.rotate(a + " Forearm", ax * np.radians(r * .5)[:, None]); p.rotate(a + " Hand", ax * np.radians(r * .5)[:, None])
            wb = g(a + "b", 1, 0)[:, 0]
            if np.abs(wb).max() > 0: R, W = p.world(); e = L2(np.cross(W[:, ix[a + " Hand"]] - W[:, ix[a + " Forearm"]], np.array([0, 1., 0]))); p.rotate(a + " Hand", e * np.radians(wb)[:, None])   # + bends the hand back: palm strikes
        # a sword: Bd is where the blade points (world, or turned with the chest when the key also says Bt=1), B2 how firmly the other hand holds the grip
        if any("Bd" in d for _, d in keys):
            fr, fv = [], []
            for k, d in keys:
                if "Bd" in d: v = np.asarray(d["Bd"], float); fr.append(k); fv.append(Rel[k] @ v if d.get("Bt") else v)
            df = s.blade0
            if fr[0] > 0: fr.insert(0, 0); fv.insert(0, df)
            if fr[-1] < n - 1: fr.append(n - 1); fv.append(df)
            hold_blade(p, L2(PchipInterpolator(fr, L2(np.array(fv)))(t)), np.clip(g("B2", 1, s.two)[:, 0], 0, 1), g("Lp", 3, (.45, -1, .1)))
        return p
    blade0 = np.array([.06, .62, .78]); two = 1.
def grip_axes(rig, a="R"):
    """In the hand's own frame: along the handle towards the blade (out of the fist on the thumb's side), and the way the knuckles look."""
    H = rig.idx[a + " Hand"]; f = lambda k: rig.bindP[rig.idx[a + " Finger" + k]]; u = L2(f("1") - f("4")); k = L2((f("2") + f("3")) / 2 - rig.bindP[H]); u = L2(u - k * (u @ k)); return rig.bindR[H].T @ u, rig.bindR[H].T @ k
def hold_blade(p, D, two, poleL=(.45, -1, .1)):
    """Turns the right hand so that the blade points along D and lays the left hand on the end of the handle."""
    rig, ix = p.rig, p.rig.idx; ub, kb = grip_axes(rig); R, W = p.world(); fore = L2(W[:, ix["R Hand"]] - W[:, ix["R Forearm"]]); k = fore - (fore * D).sum(1, keepdims=True) * D; side = L2(np.cross(D, np.array([0, 1., 0])) + 1e-6); m = np.linalg.norm(k, axis=1, keepdims=True); k = L2(k + side * np.clip(.25 - m, 0, 1) * .5)
    A = np.stack([ub, kb, np.cross(ub, kb)], 1); Rn = np.stack([D, k, np.cross(D, k)], 2) @ A.T; p.set_world({"R Hand": Rn}); two = np.broadcast_to(two, (len(p),))
    if two.max() > 0:
        R, W = p.world(); g = W[:, ix["R Hand"]] + np.einsum("nij,j->ni", R[:, ix["R Hand"]], kb) * .075; tgt = g - D * .155; ul, kl = grip_axes(rig, "L"); h = W[:, ix["L Hand"]].copy(); end = tgt - L2(tgt - W[:, ix["L UpperArm"]]) * .07; p.ik(ARM["L"], h * (1 - two[:, None]) + end * two[:, None], poleL, keep_end=False); R, W = p.world(); fl = L2(W[:, ix["L Hand"]] - W[:, ix["L Forearm"]]); kk = L2(fl - (fl * D).sum(1, keepdims=True) * D); Al = np.stack([ul, kl, np.cross(ul, kl)], 1); Rl = np.stack([D, kk, np.cross(D, kk)], 2) @ Al.T; cur = Rot.from_matrix(R[:, ix["L Hand"]]); rel = (cur.inv() * Rot.from_matrix(Rl)).as_rotvec(); p.set_world({"L Hand": (cur * Rot.from_rotvec(rel * two[:, None])).as_matrix()})
    return p
def blade_points(rig, R, P):
    """Where the guard and the tip are, for every frame."""
    ub, kb = grip_axes(rig); H = rig.idx["R Hand"]; u = R[:, H] @ ub; g = P[:, H] + R[:, H] @ kb * .075; return g + u * BLADE[0], g + u * BLADE[1]
BLADE = (.09, .80)      # guard and tip, metres from the middle of the right fist
L2 = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

# ---------- technique library. I = impact frame, r = frames after impact. Returns (frames, keys, impact) ----------
H = 1.45      # height of the opponent's chin
def jab(I=10, r=16, reach=1.02, h=H, s=1):
    n = I + r; return n, [(0, {}), (int(I * .4), dict(P=(0, -.02, -.02), yaw=5, tw=4, Lg=(.01, -.02, -.05), Lf=(0, .045, .06))), (I, dict(P=(0, -.05, .13), yaw=-13, tw=-26, bend=5, side=-3, Lw=(-.01, h, reach), Lp=(.75, -.6, 0), Lr=-70, Rg=(.03, .02, -.02), Rp=(-.35, -1, 0), Lf=(0, 0, .19), Rh=(8, 14), Rf=(0, .03, .03))),
        (I + 2, dict(P=(0, -.05, .14), yaw=-14, tw=-27, Lw=(-.02, h - .005, reach + .015), Lr=-70, Lp=(.75, -.6, 0), Lf=(0, 0, .19), Rf=(0, .03, .03))), (I + 7, dict(P=(0, -.03, .08), yaw=-4, tw=-8, Lg=(.0, -.05, .06), Lr=-15, Lf=(0, .02, .10))), (n - 1, {"P": (0, 0, 0), "yaw": 0, "tw": 0})], I
def cross(I=14, r=22, reach=1.06, h=H, dip=0, long=0):
    n = I + r; return n, [(0, {}), (int(I * .45), dict(P=(.01, -.035 - dip, -.03), yaw=-9, tw=-8, Rg=(-.02, .0, -.05), Lg=(0, .01, .02), Lf=(0, .04, .06 + long * .5))), (I - 3, dict(yaw=24, tw=8, Rg=(.0, .0, .04))),
        (I, dict(P=(.02, -.075 - dip, .17 + long), yaw=42, tw=34, bend=9, side=4, Rw=(.0, h, reach + long), Rp=(-.85, -.45, 0), Rr=75, Lg=(-.06, .06, -.12), Lp=(.25, -1, .2), Lf=(0, 0, .15 + long), Rh=(46, 34), Rf=(.01, .085, .05 + long * .5))),
        (I + 3, dict(P=(.02, -.08 - dip, .185 + long), yaw=46, tw=37, Rw=(.03, h - .02, reach + .02 + long), Rr=75, Rp=(-.85, -.45, 0), Lf=(0, 0, .15 + long), Rf=(.01, .085, .05 + long * .5), Rh=(48, 34))), (I + 10, dict(P=(.01, -.05, .10), yaw=16, tw=10, Rg=(.01, -.05, .05), Rr=20, Lf=(0, .01, .10 + long * .4), Rh=(18, 14))), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0))], I
def hook(side="L", I=15, r=24, h=H, reach=.72, body=0, step=.12):
    s = 1 if side == "L" else -1; o = "R" if s > 0 else "L"; A = side; n = I + r; y = h - body; d = body * .55; k = dict
    a = [(0, {}), (int(I * .5), {"P": (.03 * s, -.06 - d * .6, -.02), "yaw": 20 * s, "tw": 18 * s, "bend": 8 + body * 24, "side": 6 * s, A + "g": (.10 * s, -.05 - body * .5, -.04), A + "p": (.9 * s, -.7, -.2), o + "g": (0, .03, -.02), "Lf": (0, .035, step * .5)}),
         (I - 3, {"yaw": -4 * s, "tw": -4 * s, A + "w": (.44 * s, y - .05, .30), A + "p": (1 * s, .05, -.25)}),
         (I, {"P": (-.02 * s, -.06 - d, .10 + step * .5), "yaw": -40 * s, "tw": -34 * s, "bend": 6 + body * 30, "side": -5 * s, A + "w": (.02 * s, y, reach), A + "p": (1 * s, .25, -.1), A + "r": -40 * s, o + "g": (.0, .05, -.05), "Lf": (0, 0, step), "Lh": (-34 if s > 0 else 0, 22 if s > 0 else 0), "Rh": (44 if s < 0 else 0, 30 if s < 0 else 0), "Rf": (0, .07 if s < 0 else 0, .03)}),
         (I + 4, {"P": (-.03 * s, -.06 - d, .11 + step * .5), "yaw": -56 * s, "tw": -44 * s, A + "w": (-.30 * s, y - .01, reach - .16), A + "p": (1 * s, .3, 0), "Lf": (0, 0, step)}),
         (I + 12, {"P": (0, -.04, .06), "yaw": -18 * s, "tw": -14 * s, A + "g": (.02 * s, -.05, .02), "Lf": (0, .01, step * .6)}), (n - 1, k(P=(0, 0, 0), yaw=0, tw=0))]
    return n, a, I
def uppercut(I=16, r=24, reach=.62, h=H, side="R", jump=0):
    s = 1 if side == "R" else -1; A = side; o = "L" if s > 0 else "R"; n = I + r
    return n, [(0, {}), (int(I * .55), {"P": (.02 * s, -.21, .02), "yaw": -20 * s, "tw": -18 * s, "bend": 20, "side": -9 * s, A + "g": (-.02 * s, -.34, -.05), A + "p": (-.5 * s, -.8, -.6), o + "g": (0, .04, -.03), "Lf": (0, .03, .07)}), (I - 3, {"yaw": 14 * s, "tw": 8 * s, A + "w": (-.10 * s, 1.02, .34), A + "p": (-.3 * s, -1, -.2)}),
        (I, {"P": (0, .015 + jump, .15), "yaw": 40 * s, "tw": 26 * s, "bend": -9, "side": 6 * s, A + "w": (.0, h, reach), A + "p": (-.25 * s, -1, .15), A + "r": -80 * s, o + "g": (.0, -.03, -.10), "Lf": (0, 0, .15), "Rh": (44, 38), "Rf": (0, .10, .05)}),
        (I + 4, {"P": (0, .045 + jump, .16), "yaw": 48 * s, "tw": 32 * s, "bend": -14, A + "w": (.04 * s, h + .30, reach - .14), A + "p": (-.4 * s, -.8, .4), "Lf": (0, 0, .15), "Rf": (0, .11, .05), "Rh": (46, 42)}), (I + 13, {"P": (0, -.04, .08), "yaw": 14 * s, "tw": 8 * s, A + "g": (0, -.02, .02), "Lf": (0, .01, .09)}), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0))], I
def overhand(I=21, r=30, reach=.84, h=H):
    n = I + r; return n, [(0, {}), (int(I * .5), dict(P=(-.03, -.09, -.06), yaw=-24, tw=-26, bend=-4, side=-8, Rg=(-.14, .02, -.24), Rp=(-1, -.2, -.5), Lg=(.0, .02, .08), Lf=(0, .05, .06))), (I - 4, dict(yaw=10, tw=4, Rw=(-.34, h + .20, .16), Rp=(-1, .5, -.2))), (I, dict(P=(.05, -.13, .24), yaw=52, tw=42, bend=20, side=13, Rw=(.02, h - .02, reach), Rp=(-1, .55, 0), Rr=60, Lg=(-.05, .02, -.14), Lf=(0, 0, .24), Rh=(50, 40), Rf=(0, .11, .10))),
        (I + 5, dict(P=(.06, -.18, .27), yaw=68, tw=54, bend=30, side=14, Rw=(.30, h - .42, reach - .10), Rp=(-1, .5, .1), Lf=(0, 0, .24), Rf=(0, .11, .10), Rh=(56, 40))), (I + 16, dict(P=(.02, -.08, .12), yaw=24, tw=16, bend=8, Rg=(.02, -.10, .02), Lf=(0, .02, .13), Rf=(0, .02, .04))), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0))], I
def palm(I=15, r=24, reach=.98, h=1.36, side="R", both=False, step=.26, low=.0):
    """Open-hand thrust driven from the back leg."""
    s = 1 if side == "R" else -1; A = side; o = "L" if s > 0 else "R"; n = I + r; y = 0 if both else 1; O = lambda k: (o + k) if both else "_" + k
    return n, [(0, {}), (int(I * .5), {"P": (0, -.10 - low * .5, -.10), "yaw": -26 * s * y, "tw": -22 * s * y, "bend": 6, A + "g": (-.03 * s, -.26, -.20), A + "p": (-.8 * s, -.7, -.6), A + "b": 40, O("g"): (.03 * s, -.26, -.16), O("p"): (.8 * s, -.7, -.6), O("b"): 40, "Lf": (0, .05, .05)}),
        (I, {"P": (0, -.13 - low, .20 + step * .3), "yaw": 36 * s * y, "tw": 30 * s * y, "bend": 10, A + "w": (-.10 * s if both else .0, h, reach + step * .5), A + "p": (-.7 * s, -.8, 0), A + "b": 78, O("w"): (.10 * s, h - .02, reach + step * .5), O("p"): (.7 * s, -.8, 0), O("b"): 78, **({} if both else {o + "g": (.06 * s, -.22, -.16)}), "Lf": (0, 0, step), "Rh": (38, 26), "Rf": (0, .065, .08)}),
        (I + 6, {"P": (0, -.13 - low, .215 + step * .3), "yaw": 38 * s * y, "tw": 32 * s * y, "bend": 11, A + "w": (-.10 * s if both else .0, h, reach + .015 + step * .5), A + "b": 78, O("w"): (.10 * s, h - .02, reach + .015 + step * .5), O("b"): 78, "Lf": (0, 0, step), "Rf": (0, .065, .08), "Rh": (38, 26)}),
        (I + 15, {"P": (0, -.06, .08), "yaw": 10 * s * y, "tw": 8 * s * y, A + "g": (0, -.07, .06), A + "b": 25, "Lf": (0, .02, step * .5)}), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0))], I
def backfist(I=14, r=24, h=H, reach=.94):
    """Lead-hand whip across the face."""
    n = I + r; return n, [(0, {}), (int(I * .55), dict(P=(0, -.05, -.02), yaw=26, tw=30, bend=5, Lw=(-.26, h - .08, .30), Lp=(.4, -.3, 1), Rg=(0, .02, -.04), Lf=(0, .04, .08))), (I, dict(P=(0, -.05, .14), yaw=-16, tw=-24, bend=2, Lw=(.05, h, reach), Lp=(.7, -.5, .3), Lr=70, Lf=(0, 0, .18), Rg=(-.04, -.03, -.06))), (I + 5, dict(P=(0, -.05, .14), yaw=-30, tw=-40, Lw=(.62, h - .06, .50), Lp=(.4, -.8, -.2), Lf=(0, 0, .18))), (I + 13, dict(P=(0, -.03, .06), yaw=-8, tw=-8, Lg=(.03, -.03, .02), Lf=(0, .02, .08))), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0))], I
def hammer(I=20, r=30, reach=.66, h=1.25, both=True):
    n = I + r; return n, [(0, {}), (int(I * .6), dict(P=(0, .03, -.05), pitch=-8, bend=-18, Lw=(.07, 2.02, -.02), Rw=(-.07, 2.04, -.04), Lp=(.8, .3, .4), Rp=(-.8, .3, .4), Lf=(0, .06, .08), Rh=(0, 20), Rf=(0, .05, 0))), (I, dict(P=(0, -.20, .20), pitch=10, bend=32, Lw=(.05, h, reach), Rw=(-.05, h, reach), Lp=(.8, -.4, 0), Rp=(-.8, -.4, 0), Lf=(0, 0, .24), Rh=(24, 30), Rf=(0, .08, .06))), (I + 5, dict(P=(0, -.28, .22), pitch=14, bend=44, Lw=(.05, .74, reach - .06), Rw=(-.05, .74, reach - .06), Lf=(0, 0, .24), Rf=(0, .08, .06))), (I + 17, dict(P=(0, -.12, .10), pitch=3, bend=12, Lg=(0, -.14, .05), Rg=(0, -.14, .05), Lf=(0, .02, .12))), (n - 1, dict(P=(0, 0, 0), pitch=0, bend=0))], I

def push_kick(side="L", I=15, r=24, h=1.02, reach=1.02, snap=False, lean=-20):
    s = 1 if side == "L" else -1; A = side; o = "R" if s > 0 else "L"; n = I + r; c = int(I * .58); back = 0 if s > 0 else .22; sup = {"Rh": (22, 0)} if s > 0 else {"Lh": (34, 0)}
    return n, [(0, {A + "a": 0}), (int(I * .28), {"P": (-.02 * s, -.035, -.03 + back * .3), A + "f": (0, .05, .02 if s > 0 else .10), A + "a": .5}), (c, {"P": (-.05 * s, .0, .0 + back * .7), "pitch": lean * .25, "yaw": -8 * s, "bend": 14, A + "k": (.05 * s, .66 if not snap else .60, .14 + back), A + "a": 1, A + "x": 10 if not snap else 40, A + "q": (.10 * s, .8, 1), "Lg": (.0, -.02, -.02), "Rg": (0, .0, -.02)}),
        (I, {"P": (-.05 * s, .015, .15 + back), "pitch": lean, "yaw": -24 * s, "bend": 10, "tw": 10 * s, A + "k": (.0, h, reach + back * .5), A + "a": 1, A + "x": -8 if not snap else 46, A + "q": (.10 * s, .9, .5), A + "g": (.12 * s, -.34, -.18), o + "g": (.03 * s, .03, .02), **sup}),
        (I + 3, {"P": (-.05 * s, .015, .165 + back), "pitch": lean, "yaw": -25 * s, "bend": 10, A + "k": (.0, h + .01, reach + .015 + back * .5), A + "a": 1, A + "x": -8 if not snap else 46, A + "q": (.10 * s, .9, .5), **sup}),
        (I + 8, {"P": (-.04 * s, .0, .08 + back), "pitch": lean * .35, "yaw": -10 * s, "bend": 12, A + "k": (.04 * s, .62, .24 + back), A + "a": 1, A + "x": 20, A + "q": (.10 * s, .8, 1), A + "g": (.05 * s, -.16, -.06)}), (I + 16, {"P": (0, -.04, .03 + back * .3), "pitch": 0, "yaw": 0, "bend": 4, A + "f": (0, .015, .06 if s > 0 else .12), A + "a": 0, A + "g": (0, -.05, 0)}), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0, bend=0))], I
def roundhouse(side="R", I=20, r=30, h=1.52, reach=.96, lean=None, follow=.45, power=1.0, dip=0):
    """Thai round kick. Support foot opens, hip turns over, shin whips through and the arm swings back as a counterweight."""
    s = 1 if side == "R" else -1; A = side; o = "L" if s > 0 else "R"; n = I + r; hi = np.clip((h - .4) / 1.15, 0, 1); lean = (-10 - 26 * hi) if lean is None else lean; st = .10 if s > 0 else 0
    return n, [(0, {A + "a": 0}), (int(I * .32), {"P": (.05 * s, -.06 - dip, .03), "yaw": -10 * s, "tw": -16 * s, "bend": 6, o + "f": (.07 * s, .03 if s > 0 else 0, st), o + "h": (22 * s, 0), A + "f": (0, .02, .02), A + "g": (-.02 * s, .02, .0)}),
        (int(I * .62), {"P": (.05 * s, -.02 - dip, .09), "yaw": 34 * s, "tw": -8 * s, "pitch": lean * .25, o + "h": (62 * s, 8), A + "k": (-.30 * s, .34 + .32 * hi, -.08), A + "a": 1, A + "x": 42, A + "q": (.05 * s, .55, 1), A + "g": (-.10 * s, -.10, -.02), o + "f": (.07 * s, 0, st)}),
        (I - 3, {"yaw": 74 * s, "pitch": lean * .7, A + "k": (-.52 * s, .28 + h * .62, .34), A + "q": (.7 * s, .6, .8), A + "a": 1, A + "x": 48}),
        (I, {"P": (.04 * s, .01 - dip, .15), "yaw": 100 * s, "tw": -26 * s, "pitch": lean, "side": -8 * s, A + "k": (.02 * s, h, reach), A + "a": 1, A + "x": 50, A + "q": (.9 * s, .45, .2), A + "g": (-.30 * s, -.42, -.26), A + "p": (-.5 * s, -.3, -1), o + "g": (.0, .05, .0), o + "f": (.07 * s, .035, st), o + "h": (104 * s, 18)}),
        (I + 4, {"P": (.03 * s, .0 - dip, .15), "yaw": 124 * s, "tw": -34 * s, "pitch": lean * .92, A + "k": (follow * s, h - .16, reach * .74), A + "a": 1, A + "x": 48, A + "q": (.9 * s, .3, -.2), A + "g": (-.32 * s, -.44, -.30), o + "f": (.07 * s, .035, st), o + "h": (122 * s, 18)}),
        (I + 11, {"P": (.03 * s, -.03, .10), "yaw": 72 * s, "tw": -8 * s, "pitch": lean * .35, A + "k": (.02 * s, .30 + .28 * hi, .30), A + "a": 1, A + "x": 30, A + "q": (.5 * s, .5, 1), A + "g": (-.12 * s, -.20, -.08), o + "h": (64 * s, 4), o + "f": (.06 * s, 0, st)}),
        (I + 21, {"P": (0, -.055, .02), "yaw": 10 * s, "tw": 0, "pitch": 0, "bend": 5, A + "f": (0, .012, .03), A + "a": 0, A + "g": (0, -.05, 0), o + "h": (12 * s, 0), o + "f": (.02 * s, .02, st * .5)}), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0, bend=0))], I
def side_kick(side="R", I=21, r=30, h=1.12, reach=1.08, lean=-34):
    s = 1 if side == "R" else -1; A = side; o = "L" if s > 0 else "R"; n = I + r
    return n, [(0, {A + "a": 0}), (int(I * .35), {"P": (.04 * s, -.05, .04), "yaw": 22 * s, "tw": -14 * s, o + "h": (46 * s, 4), A + "f": (0, .06, .10), A + "a": .4}), (int(I * .68), {"P": (.04 * s, .0, .08), "yaw": 82 * s, "tw": -44 * s, "pitch": lean * .45, "bend": 12, o + "h": (108 * s, 6), A + "k": (.05 * s, .82, .20), A + "a": 1, A + "x": -12, A + "q": (.75 * s, .75, .35), A + "g": (-.03 * s, -.10, .0), o + "g": (0, 0, 0)}),
        (I, {"P": (.03 * s, .02, .20), "yaw": 112 * s, "tw": -52 * s, "pitch": lean, A + "k": (.0, h, reach + .08), A + "a": 1, A + "x": -22, A + "q": (.8 * s, .6, 0), A + "g": (-.12 * s, -.36, -.02), o + "g": (0, .03, 0), o + "h": (128 * s, 10)}), (I + 5, {"P": (.03 * s, .02, .215), "yaw": 113 * s, "tw": -52 * s, "pitch": lean, A + "k": (.0, h, reach + .10), A + "a": 1, A + "x": -22, A + "q": (.8 * s, .6, 0), o + "h": (128 * s, 10)}),
        (I + 11, {"P": (.03 * s, .0, .12), "yaw": 84 * s, "tw": -34 * s, "pitch": lean * .5, A + "k": (.05 * s, .80, .28), A + "a": 1, A + "x": 0, A + "q": (.7 * s, .7, .6), o + "h": (92 * s, 4)}), (I + 21, {"P": (0, -.05, .03), "yaw": 10 * s, "tw": -4 * s, "pitch": 0, A + "f": (0, .015, .03), A + "a": 0, o + "h": (14 * s, 0)}), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0, bend=0))], I
def spin_heel(I=24, r=30, h=1.52, reach=.98, lean=-30, dip=0, hands_down=False):
    """Turns his back, then the heel comes round flat like a gate. hands_down gives the capoeira compass kick."""
    n = I + r; L = -78 if hands_down else lean; hd = dict(Lw=(.18, .10, -.52), Rw=(-.18, .10, -.46), Lp=(.8, .2, .5), Rp=(-.8, .2, .5)) if hands_down else dict(Lg=(.10, -.12, -.10), Rg=(-.16, -.20, -.12)); d = .30 if hands_down else dip
    return n, [(0, dict(Ra=0, head=.85)), (int(I * .30), dict(P=(-.02, -.09 - d * .4, .02), yaw=-54, tw=-26, bend=10, Lh=(-58, 10), Rh=(-20, 10), Lf=(-.06, .02, .06), Rf=(.02, .03, .04))), (int(I * .60), dict(P=(-.03, -.06 - d, .05), yaw=-150, tw=-34, pitch=L * .5, bend=16 if hands_down else 4, Lh=(-150, 12), Lf=(-.08, .03, .06), Rk=(.30, .40, -.34), Ra=1, Rx=0, Rq=(.4, .2, -1), head=.55, **{k: v for k, v in hd.items()})),
        (I - 3, dict(yaw=-206, pitch=L * .9, Rk=(.72, .30 + h * .58, .16), Ra=1, Rx=-10, Rq=(.5, .5, -.6))), (I, dict(P=(-.04, -.01 - d, .12), yaw=-246, tw=-22, pitch=L, Rk=(.02, h, reach), Ra=1, Rx=-6, Rq=(.3, .8, 0), Lh=(-226, 14), Lf=(-.08, .03, .06), head=.6, **hd)), (I + 4, dict(P=(-.04, -.01 - d, .11), yaw=-290, tw=-8, pitch=L * .8, Rk=(-.66, h - .20, .52), Ra=1, Rx=10, Rq=(.2, .8, .3), Lh=(-262, 14), Lf=(-.08, .03, .06))),
        (I + 12, dict(P=(-.02, -.07 - d * .3, .06), yaw=-338, tw=0, pitch=L * .2, bend=8, Rk=(-.26, .30, -.10), Ra=.7, Rx=20, Rq=(-.4, .2, 1), Lh=(-326, 4), Lf=(-.04, .01, .04), Lg=(.02, -.10, 0), Rg=(-.04, -.12, -.04), head=.85)), (I + 21, dict(P=(0, -.05, .01), yaw=-358, pitch=0, bend=5, Rf=(0, .01, .01), Ra=0, Lh=(-358, 0), Rh=(-360, 0))), (n - 1, dict(P=(0, 0, 0), yaw=-360, tw=0, bend=0, Lh=(-360, 0), Rh=(-360, 0), Ra=0))], I
def axe_kick(I=22, r=30, reach=.90, h=1.46, side="R"):
    s = 1 if side == "R" else -1; A = side; o = "L" if s > 0 else "R"; n = I + r
    return n, [(0, {A + "a": 0}), (int(I * .30), {"P": (.03 * s, -.06, .04), "yaw": 6 * s, "bend": 8, A + "f": (0, .05, .10), o + "h": (14 * s, 0)}), (int(I * .74), {"P": (.03 * s, .05, .20), "yaw": 22 * s, "pitch": -20, "bend": 16, A + "k": (-.06 * s, 2.02, .56), A + "a": 1, A + "x": 10, A + "q": (0, .6, .6), "Lg": (.08, -.20, -.10), "Rg": (-.12, -.20, -.12), o + "h": (40 * s, 26), o + "f": (0, .08, .02)}),
        (I, {"P": (.02 * s, .0, .24), "yaw": 18 * s, "pitch": -12, "bend": 12, A + "k": (.0, h, reach + .10), A + "a": 1, A + "x": -18, A + "q": (0, .8, .3), "Lg": (.10, -.10, -.06), "Rg": (-.14, -.12, -.10), o + "h": (40 * s, 6), o + "f": (0, .02, .02)}), (I + 5, {"P": (.02 * s, -.10, .24), "yaw": 12 * s, "pitch": 4, "bend": 14, A + "k": (.0, .55, reach - .02), A + "a": 1, A + "x": -5, A + "q": (0, .5, 1), o + "h": (36 * s, 8)}), (I + 10, {"P": (0, -.10, .16), "pitch": 4, A + "k": (-.08 * s, .13, .44), A + "a": 0}), (I + 20, {"P": (0, -.05, .04), "yaw": 0, "pitch": 0, "bend": 5, A + "f": (0, .03, .10), A + "a": 0}), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0, bend=0))], I
def sweep(I=18, r=28, reach=.92, spin=True):
    """Drops to the floor and cuts the legs with a turning heel."""
    n = I + r; return n, [(0, dict(Ra=0)), (int(I * .40), dict(P=(0, -.36, .0), yaw=-60, tw=-20, bend=22, Lh=(-60, 26), Lf=(-.05, .06, .04), Rf=(.05, .02, .05), Lg=(0, -.12, 0), Rg=(0, -.14, 0))), (int(I * .70), dict(P=(-.03, -.50, .06), yaw=-165, tw=-20, bend=26, pitch=-10, Lh=(-160, 34), Lf=(-.05, .09, .04), Rk=(.62, .12, -.10), Ra=.8, Rx=-5, Rq=(.3, 1, 0), Rw=(-.10, .10, -.42), Lg=(.10, -.10, -.10), head=.5)),
        (I, dict(P=(-.04, -.51, .10), yaw=-250, tw=-14, bend=20, pitch=-14, Lh=(-240, 34), Lf=(-.05, .09, .04), Rk=(.0, .16, reach), Ra=.8, Rx=-12, Rq=(.2, 1, 0), Rw=(-.30, .22, -.36), head=.7)), (I + 5, dict(P=(-.04, -.49, .08), yaw=-300, pitch=-6, Lh=(-290, 30), Lf=(-.05, .08, .04), Rk=(-.62, .15, .42), Ra=.7, Rq=(.1, 1, .3), head=.85)), (I + 14, dict(P=(0, -.26, .02), yaw=-350, bend=14, pitch=0, Rf=(-.04, .02, .02), Ra=0, Lh=(-346, 8), Lf=(0, .02, .01), Rg=(0, -.16, 0))), (n - 1, dict(P=(0, 0, 0), yaw=-360, tw=0, bend=0, Lh=(-360, 0), Rh=(-360, 0)))], I
def low_kick(side="R", I=17, r=26, reach=.80, h=.40): return roundhouse(side, I, r, h=h, reach=reach, lean=-9, follow=.34, dip=.05)
def chain(parts, charge=0, end=26, dip=True):
    """Runs techniques into each other without returning to guard. parts: (technique, frames from its impact to the next impact)."""
    keys, at, impacts = [(0, {})], charge, []
    if charge and dip: keys += [(int(charge * .45), dict(P=(0, -.18, -.06), bend=22, tw=-14, yaw=-10, Lg=(.04, -.26, -.10), Rg=(-.06, -.28, -.12))), (int(charge * .8), dict(P=(0, -.20, -.07), bend=24, tw=-16, yaw=-12, Lg=(.05, -.28, -.11), Rg=(-.07, -.30, -.13)))]
    yaw0 = 0
    for j, ((n, ks, I), gap) in enumerate(parts):
        hit = at if j == 0 else hit + parts[j - 1][1]; last = j == len(parts) - 1; lo = 0 if last and len(parts) == 1 else (keys[-1][0] + 2); spin = any(abs(d.get("yaw", 0)) > 340 for _, d in ks)
        for f, d in ks:
            g = hit + f - I
            if g < lo or f == 0 or (not last and f > I + gap * .5): continue
            d = dict(d)
            for k in ("yaw",):
                if k in d: d[k] = d[k] + yaw0
            for k in ("Lh", "Rh"):
                if k in d: d[k] = (d[k][0] + yaw0, d[k][1])
            keys.append((g, d))
        impacts.append(hit)
    n = keys[-1][0] + 1; return n, keys, impacts[0]
def pose_ult(keys, n, I): return n, [(0, {})] + keys + [(n - 1, dict(P=(0, 0, 0), yaw=0, pitch=0, tw=0, bend=0))], I
def react_keys(kind):
    if kind == "high": return 30, [(0, {}), (3, dict(P=(.02, -.03, -.10), pitch=-9, yaw=16, tw=26, bend=-20, side=6, nod=-24, head=.25, Lg=(.12, -.16, .02), Rg=(-.18, -.10, .02), Rf=(-.02, .0, -.05))), (8, dict(P=(.02, -.09, -.17), pitch=-12, yaw=18, tw=22, bend=-16, side=8, nod=-16, head=.2, Lg=(.16, -.26, -.04), Rg=(-.22, -.24, -.04), Rf=(-.03, .0, -.17), Rh=(-10, 8), Lh=(6, 0))), (17, dict(P=(.0, -.08, -.10), pitch=-3, yaw=8, tw=6, bend=4, nod=6, head=.6, Lg=(.05, -.20, -.04), Rg=(-.06, -.20, -.02), Rf=(-.01, .01, -.10))), (29, dict(P=(0, 0, 0)))], None
    return 32, [(0, {}), (3, dict(P=(0, -.07, -.14), pitch=8, bend=34, tw=-6, nod=10, head=.2, Lg=(-.02, -.24, .02), Rg=(.03, -.26, .06))), (8, dict(P=(0, -.15, -.20), pitch=12, bend=44, tw=-8, nod=14, head=.25, Lg=(-.05, -.42, -.10), Rg=(.07, -.42, -.02), Rf=(0, .0, -.16), Lf=(0, 0, -.04), Rh=(0, 12))), (19, dict(P=(0, -.10, -.10), pitch=5, bend=20, nod=4, head=.6, Lg=(0, -.24, -.04), Rg=(.02, -.24, 0), Rf=(0, .012, -.08))), (31, dict(P=(0, 0, 0)))], None
def ginga(n=80):
    """Capoeira's ground rhythm: never standing still, never square."""
    q = n // 4; return n, [(0, dict(P=(.0, -.02, 0))), (q, dict(P=(.13, -.10, -.03), yaw=-16, tw=-14, side=6, bend=8, Lg=(-.10, .06, .10), Rg=(-.06, -.12, -.10), Rf=(.12, .0, -.12), Lf=(.10, 0, .02), Rh=(-6, 18))), (2 * q, dict(P=(.0, -.02, .02), yaw=0, tw=0, Rf=(.0, .02, .0))), (3 * q, dict(P=(-.13, -.10, -.02), yaw=18, tw=16, side=-6, bend=8, Lg=(.08, -.14, -.12), Rg=(.10, .14, .14), Lf=(-.12, .0, -.10), Rf=(-.08, 0, .04), Lh=(8, 16))), (n - 1, dict(P=(.0, -.02, 0)))], None

# ---------- the sword ----------
def cut(I, r, load, hit, thru, step=.24, body={}, loadb={}, thrub={}, hold=5, two=1, stay=None):
    """One stroke. load, hit and thru are (right hand, blade direction): drawn back, through the target, carried past it. The hip and the back foot drive it like any other blow."""
    n = I + r; k = lambda h, **x: dict(Rw=h[0], Bd=h[1], B2=two, Rp=(-.8, -.6, -.2), Lp=(.7, -.7, 0), **x); a = int(I * .55)
    return n, [(0, {}), (a, k(load, **{**dict(P=(0, -.06, -.08), yaw=-20, tw=-20, bend=2, Lf=(0, .05, .05)), **loadb})), (I, k(hit, **{**dict(P=(0, -.12, .16 + step * .3), yaw=20, tw=16, bend=12, Lf=(0, 0, step), Rh=(26, 24), Rf=(0, .06, .07)), **body})), (I + hold, k(thru, **{**dict(P=(0, -.13, .17 + step * .3), yaw=30, tw=24, bend=14, Lf=(0, 0, step), Rh=(28, 26), Rf=(0, .06, .07)), **thrub})), (I + int(r * .62), dict(P=(0, -.06, .07), yaw=6, tw=5, bend=3, Lf=(0, .02, step * .4))), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0, bend=0))], I
def slash_flat(I=9, r=17): return cut(I, r, ((-.34, 1.36, .10), (-.80, .20, -.56)), ((-.04, 1.34, .52), (.05, .06, 1)), ((.34, 1.24, .30), (.93, -.10, .35)))
def slash_down(I=14, r=22): return cut(I, r, ((-.04, 1.96, .02), (.05, .42, -.90)), ((-.03, 1.30, .54), (.0, .20, .98)), ((-.02, .86, .42), (.02, -.52, .85)), loadb=dict(yaw=-8, tw=-8, bend=-14), body=dict(yaw=8, tw=8, bend=18), thrub=dict(yaw=8, tw=8, bend=30))
def slash_kesa(I=12, r=20): return cut(I, r, ((.18, 1.66, .10), (.62, .62, -.48)), ((-.05, 1.28, .52), (.05, .08, 1)), ((-.40, .86, .30), (-.76, -.46, .45)), loadb=dict(yaw=22, tw=26, bend=-4), body=dict(yaw=2, tw=0), thrub=dict(yaw=-20, tw=-24, bend=18))
def slash_moon(I=20, r=28): return cut(I, r, ((.30, 1.30, .02), (.84, .14, -.52)), ((.0, 1.28, .60), (.02, .02, 1)), ((-.52, 1.24, .18), (-.96, .02, -.26)), step=.34, loadb=dict(P=(0, -.14, -.12), yaw=40, tw=38, bend=8), body=dict(P=(0, -.16, .28), yaw=-6, tw=-6), thrub=dict(P=(0, -.17, .30), yaw=-42, tw=-40, bend=10), hold=7)
def slash_low(I=16, r=23): return cut(I, r, ((-.36, .90, .08), (-.86, -.14, -.48)), ((-.03, .66, .54), (.04, -.22, .97)), ((.38, .60, .28), (.94, -.20, .28)), step=.30, loadb=dict(P=(0, -.26, -.06), bend=22), body=dict(P=(0, -.36, .20), bend=30), thrub=dict(P=(0, -.36, .20), bend=30))
def slash_rise(I=16, r=25): return cut(I, r, ((-.28, .74, .06), (-.56, -.62, -.54)), ((-.05, 1.10, .52), (.02, .10, .99)), ((.10, 1.86, .24), (.20, .96, .16)), loadb=dict(P=(0, -.28, -.05), bend=24), body=dict(P=(0, -.14, .22), bend=6), thrub=dict(P=(0, .03, .22), bend=-14))
def slash_air(I=7, r=20): n, k, i = cut(I, r, ((-.04, 1.98, .02), (.05, .42, -.90)), ((-.03, 1.18, .50), (0, -.02, 1)), ((-.02, .76, .34), (0, -.70, .70)), step=0, loadb=dict(bend=-14, yaw=0, tw=0), body=dict(bend=26, yaw=0, tw=0), thrub=dict(bend=40, yaw=0, tw=0)); T = dict(P=(0, .02, 0), Lf=(0, .36, -.10), Rf=(0, .28, -.10), Lh=(0, 32), Rh=(0, 32)); return n, [(f, {**d, **T}) for f, d in k], i
def slash_thrust(I=17, r=28): return cut(I, r, ((-.24, 1.20, -.12), (.06, .06, 1)), ((-.02, 1.30, .78), (0, .02, 1)), ((-.02, 1.30, .80), (0, .02, 1)), step=.42, loadb=dict(P=(0, -.14, -.12), yaw=-34, tw=-30), body=dict(P=(0, -.20, .34), yaw=26, tw=22, bend=16), hold=8)
def slash_leap(I=22, r=33): return cut(I, r, ((-.04, 2.02, -.02), (.05, .20, -.98)), ((-.02, 1.16, .56), (0, .0, 1)), ((-.02, .62, .44), (0, -.42, .90)), step=.36, loadb=dict(P=(0, .30, 0), bend=-20, yaw=0, tw=0, Lf=(0, .44, .02), Rf=(0, .38, -.06)), body=dict(P=(0, -.22, .24), yaw=6, tw=6, bend=30), thrub=dict(P=(0, -.36, .24), yaw=6, tw=6, bend=44), hold=6)
BACK_GRIP = ((-.17, 1.66, -.12), (.52, -.84, -.16))      # where the handle waits over the right shoulder, and how the blade lies in the sheath
def draw_cut(I=14, r=22): n = I + r; q = lambda h, d, **k: dict(Rw=h, Bd=d, Rp=(-1, .3, .2), **k); return n, [(0, dict(B2=0)), (5, q(*BACK_GRIP, B2=0, yaw=-14, tw=-16, P=(0, -.06, -.04), nod=6, Lg=(.02, -.10, .06))), (9, q((-.18, 1.98, .04), (.18, -.40, -.90), B2=0, yaw=-10, tw=-10, bend=-6, P=(0, -.04, -.02))), (I, dict(Rw=(-.03, 1.30, .56), Bd=(.02, .12, .99), B2=.4, Rp=(-.8, -.6, 0), P=(0, -.14, .22), yaw=20, tw=16, bend=16, Lf=(0, 0, .28), Rh=(26, 24), Rf=(0, .06, .07))), (I + 5, dict(Rw=(.26, .92, .40), Bd=(.55, -.60, .58), B2=1, P=(0, -.15, .23), yaw=26, tw=22, bend=20, Lf=(0, 0, .28), Rf=(0, .06, .07), Rh=(26, 24))), (I + 14, dict(P=(0, -.05, .08), yaw=5, tw=4, B2=1, Lf=(0, .02, .12))), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0, bend=0, B2=1))], I
def sheathe(n=40): return n, [(0, dict(B2=1)), (7, dict(Rw=(-.42, .98, .40), Bd=(-.72, -.34, .60), B2=0, P=(0, -.04, 0), yaw=-6, tw=-8)), (12, dict(Rw=(-.46, .90, .30), Bd=(-.86, -.46, .20), B2=0)), (19, dict(Rw=(-.20, 1.96, .06), Bd=(-.10, .30, -.95), B2=0, Rp=(-1, .3, .2))), (24, dict(Rw=(-.20, 1.94, -.04), Bd=(.34, -.70, -.62), B2=0, Rp=(-1, .3, .2), nod=6)), (31, dict(Rw=BACK_GRIP[0], Bd=BACK_GRIP[1], B2=0, Rp=(-1, .3, .2), nod=8)), (n - 1, dict(P=(0, 0, 0), yaw=0, tw=0, B2=0))], 31
def still_water(I=22, r=24): n = I + r; g = dict(Rw=(-.30, 1.62, .34), Bd=(.86, .30, .40), B2=.0, Lw=(.20, 1.66, .46), Rp=(-.8, .2, 0)); return n, [(0, {}), (4, dict(g, P=(0, -.12, -.06), yaw=-10, bend=2)), (14, dict(g, P=(0, -.13, -.07), yaw=-12)), (I, dict(Rw=(-.05, 1.28, .54), Bd=(.02, .08, 1), B2=1, P=(0, -.14, .26), yaw=16, tw=14, bend=14, Lf=(0, 0, .32), Rh=(26, 24), Rf=(0, .06, .07))), (I + 6, dict(Rw=(-.44, .88, .26), Bd=(-.80, -.42, .42), B2=1, P=(0, -.16, .27), yaw=-18, tw=-20, bend=18, Lf=(0, 0, .32), Rf=(0, .06, .07))), (I + 16, dict(P=(0, -.05, .08), yaw=0, tw=0)), (n - 1, dict(P=(0, 0, 0)))], I
