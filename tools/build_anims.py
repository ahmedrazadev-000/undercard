"""Builds the shared clip set for one fighter: python build_anims.py <avatar.glb> <zaryab|aya> <mocap dir> <rocketbox clip dir> <out.glb> <out tracks.json>"""
import sys, json, struct, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
from bvh import Bvh
glb, who, CMU, RBX, out_glb, out_json = sys.argv[1:7]
rig = Rig(glb); K = rig.leg / 0.7957; cache = {}
def src(clip):
    if clip not in cache: a = clip.split("_")[0]; cache[clip] = Bvh(f"{CMU}/{int(a):03d}/{clip}.bvh")
    return cache[clip]
def body_dir(b, s, e):
    f = np.cross(b.p("LeftUpLeg") - b.p("RightUpLeg") + b.p("LeftArm") - b.p("RightArm"), [0, 1, 0])[s:e].mean(0); f[1] = 0
    return f / np.linalg.norm(f)
smooth = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
N3 = lambda *a: np.array(a, float)

# ---------- fighting stance ----------
def guard(p, lead, rear, poleL=(.45, -1, .1), poleR=(-.55, -1, -.1)):
    head, chest = p.pos("Head"), p.pos("Spine2")
    p.ik(ARM["L"], chest + np.asarray(lead) * K, poleL, keep_end=False)
    p.ik(ARM["R"], head + np.asarray(rear) * K, poleR, keep_end=False)
    return p
def make_stance():
    f, wide, crouch = dict(zaryab=(1003, .27, .045), aya=(1003, .235, .02), dorian=(1003, .235, .060), seoyeon=(1003, .205, .005))[who]
    b = src("14_03"); d = b.p("LeftFoot")[f] - b.p("RightFoot")[f]; d[1] = 0
    a = np.radians(dict(zaryab=-20, aya=-14, dorian=-12, seoyeon=-38)[who]); d = Rot.from_euler("y", a).apply(d)      # feet sit slightly off the line
    p = retarget(rig, b, f, f + 1, d)
    p.root[:, [0, 2]] = 0; p.root[:, 1] = rig.P0("Pelvis")[1] - crouch - .045
    R, P = p.world(); toe = {s: P[0, rig.idx[s + " Toe0"]] - P[0, rig.idx[s + " Foot"]] for s in "LR"}
    lf, rf = N3(.075, rig.ankle, wide) * [K, 1, K], N3(-.115, rig.ankle + .035, -wide) * [K, 1, K]
    lean = dict(zaryab=1, aya=1, dorian=1.9, seoyeon=.3)[who]
    for bone, a in (("Spine", .10), ("Spine1", .08), ("Spine2", .06)): p.rotate(bone, (a * lean, 0, 0))
    p.ik(LEG["L"], lf, (.12, 0, 1), end_R=foot_R("L", 8)); p.ik(LEG["R"], rf, (-.55, 0, 1), end_R=foot_R("R", -52, 20))
    if who == "zaryab": guard(p, (.02, .17, .36), (-.11, -.075, .17))
    elif who == "aya": guard(p, (.05, .10, .40), (-.08, -.12, .19))
    elif who == "dorian": guard(p, (.045, .22, .27), (-.085, -.035, .155), (.35, -1, .25), (-.40, -1, .15))      # peek-a-boo: both fists high and tight
    else: guard(p, (.12, .02, .34), (-.10, -.20, .20))                                                            # taekwondo: side-on, hands loose
    # level the gaze at the opponent
    return aim_head(p)
def foot_R(s, yaw, heel=0):
    return Rot.from_euler("yx", [yaw, heel], degrees=True).as_matrix() @ rig.bindR[rig.idx[s + " Foot"]]
def aim_head(p, w=1.0, pitch=4):
    R, _ = p.world(); tgt = Rot.from_euler("yx", [-8, pitch], degrees=True).as_matrix() @ rig.bindR[rig.idx["Head"]]
    cur = R[:, rig.idx["Head"]]; rel = Rot.from_matrix(cur).inv() * Rot.from_matrix(np.broadcast_to(tgt, cur.shape))
    return p.set_world({"Head": (Rot.from_matrix(cur) * Rot.from_rotvec(rel.as_rotvec() * w)).as_matrix()})

STANCE = make_stance(); SW = STANCE.world()[1][0]
FEET = {s: SW[rig.idx[s + " Foot"]].copy() for s in "LR"}; FROT = {s: STANCE.world()[0][0, rig.idx[s + " Foot"]].copy() for s in "LR"}
HANDS = {s: SW[rig.idx[s + " Hand"]].copy() for s in "LR"}
def hold(n): return Pose(rig, np.repeat(STANCE.q, n, 0), np.repeat(STANCE.root, n, 0))
def plant(p, off=None, rot=None):
    for s, pole in (("L", (.12, 0, 1)), ("R", (-.55, 0, 1))):
        p.ik(LEG[s], FEET[s] + (off[s] if off else 0), pole, end_R=rot[s] if rot else FROT[s])
    return p
def hands_to(p, off):
    return p.ik(ARM["L"], HANDS["L"] + off["L"], (.45, -1, .1), keep_end=False).ik(ARM["R"], HANDS["R"] + off["R"], (-.55, -1, -.1), keep_end=False)

# ---------- procedural locomotion on the mocap stance (loops perfectly, feet never slide) ----------
def idle(n=84):
    p = hold(n); t = np.arange(n) / n * 2 * np.pi; z = np.zeros(n)
    if who == "dorian":      # rolling shoulders, weight side to side
        p.root += np.stack([np.sin(t) * .034, -.012 - .016 * np.cos(2 * t), np.cos(t) * .010], 1); p.rotate("Spine", np.stack([z, np.sin(t + .5) * .05, -np.sin(t) * .05], 1)); p.rotate("Spine1", np.stack([.02 - .02 * np.cos(2 * t), np.sin(t + .7) * .07, -np.sin(t + .3) * .05], 1)); plant(p); c = p.pos("Spine2") - SW[rig.idx["Spine2"]]
        return aim_head(p.ik(ARM["L"], HANDS["L"] + c + np.stack([z, np.sin(2 * t) * .012, np.cos(t) * .015], 1), (.35, -1, .25), keep_end=False).ik(ARM["R"], HANDS["R"] + c + np.stack([z, np.sin(2 * t + 1) * .012, -np.cos(t) * .015], 1), (-.40, -1, .15), keep_end=False), .9)
    if who == "seoyeon":     # quick double bounce on the toes
        hop = np.abs(np.sin(2 * t)) * .030; sway = np.sin(t); p.root += np.stack([sway * .010, hop - .018, np.cos(t) * .026], 1); p.rotate("Spine1", np.stack([z, sway * .05, z], 1)); off = np.stack([z, np.maximum(0, np.abs(np.sin(2 * t)) - .35) * .030, z], 1); hl = np.maximum(0, np.abs(np.sin(2 * t)) - .2) * 14; plant(p, {"L": off, "R": off * .8}, {s: Rot.from_euler("x", hl[:, None], degrees=True).as_matrix() @ FROT[s] for s in "LR"})
        return aim_head(hands_to(p, {"L": np.stack([sway * .02, hop * .5 - .02 * np.sin(2 * t + .8), np.cos(t) * .02], 1), "R": np.stack([z, hop * .5 + .015 * np.sin(2 * t), np.cos(t + 1) * .02], 1)}), .9)
    bob = np.sin(2 * t) * .010; p.root += np.stack([np.sin(t) * .008, bob - .006, np.cos(t) * .014], 1)
    p.rotate("Spine1", np.stack([np.sin(2 * t + .6) * .018 + .01, np.sin(t + .4) * .045, z], 1)); plant(p)
    hands_to(p, {"L": np.stack([np.sin(t + 1) * .012, np.sin(2 * t - .9) * .016, np.cos(t - .5) * .024], 1),
                 "R": np.stack([np.sin(t + 2) * .008, np.sin(2 * t - 1.2) * .012, np.cos(t - .9) * .014], 1)}); return aim_head(p, .9)
def step(n, speed, direction):
    p = hold(n); u = np.arange(n) / n; T = n / 60; duty = .60; L = speed * T; off, rot = {}, {}
    for s, ph in (("L", 0.0), ("R", .52)):
        x = (u + ph) % 1; sw = np.clip((x - duty) / (1 - duty), 0, 1)
        z = np.where(x < duty, .5 - x / duty, -.5 + smooth(sw)) * L * duty * direction
        off[s] = np.stack([0 * u, np.sin(np.pi * sw) * .075 * K, z], 1); heel = np.sin(np.pi * sw) * 16
        rot[s] = Rot.from_euler("x", heel[:, None], degrees=True).as_matrix() @ FROT[s]
    t = 2 * np.pi * u; p.root += np.stack([np.sin(t) * .01, np.sin(2 * t + .4) * .013 - .012, 0 * u + .03 * direction], 1)
    p.rotate("Spine", np.stack([0 * u + .05 * direction, np.sin(t) * .05, 0 * u], 1)); plant(p, off, rot)
    d = p.pos("Spine2") - SW[rig.idx["Spine2"]]
    hands_to(p, {"L": d + np.stack([0 * u, np.sin(2 * t - .6) * .014, np.sin(t) * .02], 1), "R": d + np.stack([0 * u, np.sin(2 * t - .8) * .012, -np.sin(t) * .015], 1)})
    return aim_head(p, .9)
def jump(n=44):
    # 0-5 crouch, 6-34 airborne (root stays at standing height; the game adds altitude), 35-43 landing
    p = hold(n); f = np.arange(n); cr = np.interp(f, [0, 4, 7, 34, 37, 43], [0, 1, 0, 0, .9, 0]); air = np.interp(f, [6, 9, 31, 35], [0, 1, 1, 0]); tuck = np.interp(f, [6, 20, 34], [0, 1, 0]); tuck = smooth(tuck)
    p.root[:, 1] -= cr * .17 * K; p.root[:, 1] += air * .02; p.rotate("Spine", np.stack([cr * .22 + tuck * .16, 0 * f, 0 * f], 1))
    off = {"L": np.stack([0 * f, tuck * .34 + air * .03, -.10 * tuck], 1) * K, "R": np.stack([0 * f, tuck * .27 + air * .02, -.06 * tuck - .06 * air], 1) * K}
    rot = {s: Rot.from_euler("x", (air * 32)[:, None], degrees=True).as_matrix() @ FROT[s] for s in "LR"}; plant(p, off, rot)
    d = p.pos("Spine2") - SW[rig.idx["Spine2"]]; hands_to(p, {"L": d + np.stack([.05 * air, -.06 * tuck, 0 * f], 1), "R": d + np.stack([-.07 * air, -.05 * tuck, 0 * f], 1)}); return aim_head(p, .8)
def block(n=40, hit=False):
    p = hold(n); f = np.arange(n); t = f / n * 2 * np.pi; h = np.interp(f, [0, 3, 8, n - 1], [0, 1, .55, 0]) if hit else 0 * f
    b = np.sin(t) * .006 * (not hit); p.root += np.stack([0 * f, b - .055 - .03 * h, -.05 - .07 * h], 1)
    p.rotate("Spine1", np.stack([.13 - .16 * h, 0 * f - .10, 0 * f], 1)); plant(p); head = p.pos("Head")
    p.ik(ARM["L"], head + (N3(.055, .015, .20) + np.stack([0 * f, .02 * h, -.05 * h], 1)) * K, (.35, -1, .25), keep_end=False)
    p.ik(ARM["R"], head + (N3(-.095, .0, .18) + np.stack([0 * f, .02 * h, -.05 * h], 1)) * K, (-.35, -1, .2), keep_end=False)
    p.rotate("Head", (.16, 0, 0)); return p
def react(kind, n):
    """Authored hit reactions: fast snap (3 frames) with overshoot and settle, feet planted."""
    p = hold(n); f = np.arange(n); z = 0 * f; e = np.interp(f, [0, 3, 7, n * .55, n - 1], [0, 1, .82, .3, 0]); lag = np.interp(f, [0, 5, 10, n * .6, n - 1], [0, 1, .85, .3, 0])
    if kind == "high":
        p.root += np.stack([z, -.03 * lag, -.12 * e], 1)
        for bone, a in (("Spine", .16), ("Spine1", .16), ("Spine2", .14)): p.rotate(bone, np.stack([-a * lag, .20 * e, z], 1))
        plant(p); p.rotate("Neck", np.stack([-.16 * e, .16 * e, .05 * e], 1)); p.rotate("Head", np.stack([-.18 * e, .22 * e, .07 * e], 1))
        d = {"L": N3(.10, -.20, -.10), "R": N3(-.16, -.16, -.06)}
    else:
        p.root += np.stack([z, -.09 * lag, -.17 * e], 1)
        for bone, a in (("Spine", .24), ("Spine1", .22), ("Spine2", .20)): p.rotate(bone, np.stack([a * e, -.06 * e, z], 1))
        plant(p); p.rotate("Head", np.stack([.12 * lag, z, z], 1)); d = {"L": N3(-.05, -.30, -.10), "R": N3(.04, -.34, .02)}
    q = STANCE.world()[1][0, rig.idx["Spine2"]]; c = p.pos("Spine2") - q
    hands_to(p, {s: c + d[s] * lag[:, None] * K for s in "LR"}); return p

# ---------- motion-captured strikes ----------
def strike(clip, s, hit, e, limb, guard_w=0.0, lead_in=5, lead_out=9, yaw=0, lift=0, ground=True, stance_legs=0.0, reach=0):
    b = src(clip); j = {"LP": "LeftHand", "RP": "RightHand", "LK": "LeftFoot", "RK": "RightFoot"}[limb]
    f = b.p(j)[hit] - b.p("Hips")[hit]; f[1] = 0; f = Rot.from_euler("y", yaw, degrees=True).apply(f); p = retarget(rig, b, s, e, f); n = len(p); t = np.arange(n)
    drift = p.root[-1, [0, 2]]; p.root[:, [0, 2]] -= np.outer(t / (n - 1), drift)              # end where we started
    hz = p.root[hit - s, 2]; p.root[:, 0] *= .5
    if reach: p.root[:, 2] += reach * np.interp(t, [0, hit - s, hit - s + 4, n - 1], [0, 1, 1, 0])
    if guard_w: p.blend(STANCE, guard_w, [x for x in ARMS if not (limb[1] == "P" and x[0] == limb[0])])
    if ground:
        R, P = p.world(); low = np.minimum.reduce([P[:, rig.idx["L Foot"], 1] - rig.ankle, P[:, rig.idx["R Foot"], 1] - rig.ankle, P[:, rig.idx["L Toe0"], 1] - .0, P[:, rig.idx["R Toe0"], 1] - .0])
        k = np.ones(7) / 7; low = np.convolve(np.pad(low, 3, "edge"), k, "valid"); p.root[:, 1] -= low
    if stance_legs: p.blend(STANCE, stance_legs, [x for l in "LR" for x in LEG[l] + (l + " Toe0",)])
    w = np.maximum(1 - smooth(t / lead_in), smooth((t - (n - 1 - lead_out)) / lead_out)); p.blend(STANCE, w)
    if limb[1] == "P": pin_feet(p)
    aim_head(p, .55); return p, hit - s
def pin_feet(p):
    """Punches keep stance footing: rear heel pivots with the hips instead of sliding."""
    n = len(p); sh = np.clip(p.root[:, 2] - STANCE.root[0, 2], -.2, .3); lead = np.stack([0 * sh, 0 * sh, np.maximum(sh, 0) * .9], 1)
    p.root[:, 1] = np.minimum(p.root[:, 1], STANCE.root[0, 1] + .02) - np.maximum(sh, 0) * .12
    return plant(p, {"L": lead, "R": 0 * lead})
def peak(p, i, limb, win=7):
    j = {"P": " Finger2", "K": " Foot"}[limb[1]]; z = p.pos(limb[0] + j)[:, 2]; a = max(0, i - win); return a + int(np.argmax(z[a:i + win + 1]))

def from_rocketbox(name, s=None, e=None, inplace=True):
    g, binary = load_glb(f"{RBX}/{name}.glb"); an = max(g["animations"], key=lambda a: len(a["channels"])); N = g["nodes"]; tracks = {}
    for c in an["channels"]:
        nm = N[c["target"]["node"]]["name"].replace("Bip01 ", ""); tracks[(nm, c["target"]["path"])] = accessor(g, binary, an["samplers"][c["sampler"]]["output"])
    n = max(len(v) for v in tracks.values()); full = lambda v: v if len(v) == n else np.repeat(v[:1], n, 0); q = np.tile(rig.q, (n, 1, 1)); make_fists(rig, q)
    for nm in SHORT:
        if nm != "Pelvis" and (nm, "rotation") in tracks: q[:, rig.idx[nm]] = full(tracks[(nm, "rotation")])
    # root carries the pelvis; undo the clip's own constant pelvis offset
    pel = next(x for x in N if x["name"] == "Bip01 Pelvis")["rotation"]; r = full(tracks[("Bip01", "rotation")])
    q[:, 0] = (Rot.from_quat(r) * Rot.from_quat(pel) * Rot.from_quat(rig.q[rig.idx["Pelvis"]]).inv()).as_quat()
    root = full(tracks[("Bip01", "translation")]).copy(); root[:, 1] *= rig.P0("Pelvis")[1] / .895
    p = Pose(rig, q, root); R, _ = p.world(); left = R[:, rig.idx["Pelvis"]] @ (rig.bindR[rig.idx["Pelvis"]].T @ N3(1, 0, 0)); f = np.cross(left, N3(0, 1, 0)).mean(0)
    yaw = np.arctan2(f[0], f[2]); Y = Rot.from_euler("y", -yaw); p.q[:, 0] = (Y * Rot.from_quat(p.q[:, 0])).as_quat(); p.root = Y.apply(p.root)
    p.root[:, [0, 2]] -= p.root[0, [0, 2]]
    if inplace: t = np.arange(n) / (n - 1); p.root[:, [0, 2]] -= np.outer(t, p.root[-1, [0, 2]])
    up = np.arange(0, n - 1 + 1e-6, .5); p = p.sample(up)                                       # 30 -> 60 fps
    R, P = p.world(); low = min(P[:, rig.idx[s + " Toe0"], 1].min() for s in "LR"); p.root[:, 1] -= low - .002
    return p.sample(np.arange(s or 0, e or len(p)))

clips, meta = {}, {}
def add(name, p, loop=False, impact=None, limb=None, **kw):
    clips[name] = p; meta[name] = dict(frames=len(p), loop=loop, **({"impact": impact} if impact is not None else {}), **({"limb": limb} if limb else {}), **kw)
def add_strike(name, limb, *a, **k):
    p, i = strike(*a, limb, **k); i = peak(p, i, limb); add(name, p, impact=i, limb=limb)

WALK = dict(zaryab=(1.95, 1.6), aya=(1.8, 1.55), dorian=(1.75, 1.45), seoyeon=(2.15, 1.8))[who]; MALE = who in ("zaryab", "dorian")
add("idle", idle(), True); add("walkF", step(30, WALK[0], 1), True, speed=WALK[0]); add("walkB", step(30, WALK[1], -1), True, speed=WALK[1])
add("run", from_rocketbox("a_m_run_neutral" if MALE else "a_f_run_neutral"), True)
add("jump", jump(), takeoff=6, land=35); add("block", block(), True); add("blockHit", block(18, True)); add("hitHigh", react("high", 28)); add("hitMid", react("mid", 30))
def pose_seq(n, keys):
    """Authored move on the stance. keys: list of (frame, dict(root=(x,y,z), spine=(pitch,yaw), L=hand target, R=hand target, step=lead foot z)); targets relative to stance hands."""
    f = np.arange(n); fr = [k for k, _ in keys]; get = lambda name, dim: np.stack([smooth_interp(f, fr, [np.atleast_1d(k.get(name, np.zeros(dim)))[i] for _, k in keys]) for i in range(dim)], 1)
    p = hold(n); p.root += get("root", 3) * K; sp = get("spine", 2)
    for bone, w in (("Spine", .35), ("Spine1", .35), ("Spine2", .3)): p.rotate(bone, np.stack([sp[:, 0] * w, sp[:, 1] * w, 0 * f], 1))
    st = get("step", 1)[:, 0]; lift = np.abs(np.gradient(st)) * 1.2; plant(p, {"L": np.stack([0 * f, lift, st], 1) * K, "R": np.zeros((n, 3))})
    hands_to(p, {"L": get("L", 3) * K, "R": get("R", 3) * K}); return aim_head(p, .75)
def smooth_interp(x, xs, ys):
    ys = np.asarray(ys, float); i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(xs) - 2); xs = np.asarray(xs, float); u = smooth((x - xs[i]) / (xs[i + 1] - xs[i])); return ys[i] * (1 - u) + ys[i + 1] * u
Z = {}
add("crouch", (lambda p: p)(pose_seq(30, [(0, dict(root=(0, -.33, -.04), spine=(.42, 0), L=(0, -.30, -.02), R=(0, -.29, .06))), (15, dict(root=(0, -.335, -.04), spine=(.43, 0), L=(0, -.305, -.02), R=(0, -.295, .06))), (29, dict(root=(0, -.33, -.04), spine=(.42, 0), L=(0, -.30, -.02), R=(0, -.29, .06)))])), True)
add("throw", pose_seq(44, [(0, Z), (7, dict(root=(0, -.04, -.03), L=(0, -.05, -.12), R=(0, -.1, -.05))), (12, dict(root=(0, -.05, .22), spine=(.18, .15), step=.20, L=(.04, .02, .34), R=(.04, -.02, .52))), (18, dict(root=(0, -.08, .18), spine=(.2, .2), step=.20, L=(.02, -.05, .24), R=(.02, -.08, .40))), (27, dict(root=(0, -.10, .02), spine=(.35, 1.0), step=.10, L=(.30, -.42, .10), R=(.35, -.35, .20))), (43, Z)]), impact=12, limb="RP")
if who == "zaryab":
    add_strike("lp", "LP", "14_03", 1006, 1020, 1034, guard_w=.75, reach=.10)
    add_strike("rp", "RP", "14_03", 2024, 2041, 2062, guard_w=.65, lead_in=4, lead_out=12, reach=.14)
    add_strike("lk", "LK", "141_14", 162, 179, 200, guard_w=.8, lead_out=10)
    add_strike("rk", "RK", "135_07", 32, 61, 98, guard_w=.6, lead_in=7, lead_out=20)
    add_strike("low", "RK", "74_03", 92, 113, 140, guard_w=.85, lead_out=14)
    add_strike("upper", "RP", "14_03", 700, 717, 742, guard_w=.6, lead_in=4, lead_out=14, reach=.16)
    add_strike("special1", "RP", "14_03", 1222, 1245, 1272, guard_w=.6, lead_in=4, lead_out=14, reach=.34)
    add("special2", pose_seq(52, [(0, Z), (13, dict(root=(0, -.07, -.12), spine=(.05, -.75), L=(-.18, -.30, -.30), R=(-.12, -.34, -.20))), (19, dict(root=(0, -.06, .16), spine=(.12, .55), step=.16, L=(-.06, -.06, .20), R=(.10, -.02, .62))), (30, dict(root=(0, -.06, .15), spine=(.12, .5), step=.16, L=(-.06, -.07, .18), R=(.10, -.03, .58))), (51, Z)]), impact=19, limb="RP")
    add("ultimate", pose_seq(110, [(0, Z), (18, dict(root=(0, -.22, -.05), spine=(.55, 0), L=(-.05, -.60, .02), R=(.05, -.62, .20))), (34, dict(root=(0, -.24, -.05), spine=(.60, 0), L=(-.05, -.62, .02), R=(.05, -.64, .20))), (44, dict(root=(0, .02, .04), spine=(-.30, 0), L=(.38, .42, -.16), R=(-.42, .40, -.02))), (84, dict(root=(0, .01, .04), spine=(-.26, 0), L=(.40, .38, -.14), R=(-.44, .36, 0))), (109, Z)]), impact=44)
elif who == "dorian":
    add_strike("lp", "LP", "14_01", 486, 498, 512, guard_w=.7, reach=.12)
    add_strike("rp", "RP", "14_02", 380, 397, 418, guard_w=.6, lead_in=4, lead_out=12, reach=.16)
    add("lk", pose_seq(42, [(0, Z), (9, dict(root=(.02, -.10, .02), spine=(.16, -.75), L=(.18, -.36, -.22), R=(0, .02, 0))), (15, dict(root=(0, -.13, .16), spine=(.20, .80), step=.14, L=(-.14, -.50, .50), R=(.02, .03, -.02))), (20, dict(root=(0, -.12, .15), spine=(.18, .95), step=.14, L=(-.24, -.46, .42), R=(.02, .03, -.02))), (41, Z)]), impact=15, limb="LP")
    add_strike("rk", "RP", "14_02", 880, 899, 926, guard_w=.6, lead_in=5, lead_out=14, reach=.26)
    add("low", pose_seq(44, [(0, Z), (9, dict(root=(0, -.24, -.02), spine=(.34, -.35), L=(0, -.16, -.04), R=(-.04, -.34, -.10))), (15, dict(root=(0, -.33, .20), spine=(.52, .55), step=.22, L=(0, -.24, -.02), R=(.10, -.66, .62))), (22, dict(root=(0, -.33, .20), spine=(.52, .50), step=.22, L=(0, -.24, -.02), R=(.10, -.66, .60))), (43, Z)]), impact=15, limb="RP")
    add_strike("upper", "RP", "14_03", 1770, 1786, 1808, guard_w=.6, lead_in=4, lead_out=12, reach=.20)
    add("special1", pose_seq(52, [(0, Z), (15, dict(root=(0, -.14, -.12), spine=(.10, -.85), L=(.02, -.02, .04), R=(-.10, -.16, -.34))), (20, dict(root=(0, -.10, .34), spine=(.16, .75), step=.36, L=(-.02, -.02, -.12), R=(.10, -.02, .78))), (30, dict(root=(0, -.10, .33), spine=(.16, .68), step=.36, L=(-.02, -.02, -.12), R=(.10, -.02, .75))), (51, Z)]), impact=20, limb="RP")
    add("special2", pose_seq(58, [(0, Z), (13, dict(root=(0, .02, -.03), spine=(-.28, 0), L=(.02, .34, -.12), R=(-.02, .42, -.02))), (22, dict(root=(0, -.46, .12), spine=(.95, 0), step=.10, L=(-.06, -1.02, .12), R=(.02, -.98, .26))), (36, dict(root=(0, -.45, .12), spine=(.92, 0), step=.10, L=(-.06, -1.01, .12), R=(.02, -.97, .26))), (57, Z)]), impact=22, limb="RP")
    P12 = [(0, Z), (16, dict(root=(0, -.12, -.10), spine=(.10, 0), L=(0, .02, -.08), R=(0, .02, -.06))), (38, dict(root=(0, -.13, -.12), spine=(.12, -.5), L=(0, .03, -.10), R=(-.04, -.02, -.22)))]
    for k in range(11):
        l = k % 2 == 0; body = k in (4, 5, 8); P12.append((44 + k * 5, dict(root=(.03 * (1 if l else -1), -.10 - .05 * body, .22), spine=(.14, -.75 if l else .70), step=.24, L=(-.02, -.22 * body, .42) if l else (0, -.02, -.10), R=(0, -.02, -.08) if l else (.08, -.02 - .24 * body, .62))))
    P12 += [(101, dict(root=(0, -.26, .10), spine=(.30, -.9), step=.24, L=(0, .02, -.06), R=(-.06, -.62, -.10))), (107, dict(root=(0, .03, .26), spine=(-.18, .75), step=.26, L=(0, -.04, -.10), R=(.10, .26, .46))), (118, dict(root=(0, .02, .25), spine=(-.18, .72), step=.26, L=(0, -.04, -.10), R=(.10, .28, .44))), (139, Z)]
    add("ultimate", pose_seq(140, P12), impact=44, limb="LP")
elif who == "seoyeon":
    add_strike("lp", "LP", "143_23", 294, 305, 320, guard_w=.7, reach=.10)
    add_strike("rp", "RP", "143_23", 334, 348, 366, guard_w=.7, lead_in=4, lead_out=11, reach=.16)
    add_strike("lk", "LK", "144_10", 200, 219, 244, guard_w=.7, lead_in=6, lead_out=12, reach=.12)
    add_strike("rk", "RK", "144_05", 380, 402, 432, guard_w=.6, lead_in=6, lead_out=16, reach=.16)
    add_strike("low", "LK", "143_24", 74, 91, 114, guard_w=.85, lead_out=12)
    add_strike("upper", "RK", "144_06", 440, 461, 488, guard_w=.6, lead_in=6, lead_out=14, reach=.14)
    add("special1", pose_seq(44, [(0, Z), (9, dict(root=(0, -.20, -.14), spine=(.35, -.5), L=(0, -.16, -.10), R=(-.05, -.20, -.18))), (15, dict(root=(0, -.12, .36), spine=(.12, .75), step=.36, L=(-.04, -.12, -.20), R=(.12, .02, .70))), (24, dict(root=(0, -.12, .35), spine=(.12, .70), step=.36, L=(-.04, -.12, -.20), R=(.12, .02, .68))), (43, Z)]), impact=15, limb="RP")
    add_strike("special2", "RK", "135_01", 1864, 1883, 1908, guard_w=.6, lead_in=6, lead_out=14, reach=.20)
    add("ultimate", pose_seq(110, [(0, Z), (18, dict(root=(0, -.22, -.04), spine=(.45, 0), L=(-.06, -.44, .02), R=(.04, -.40, .10))), (34, dict(root=(0, -.24, -.04), spine=(.50, 0), L=(-.06, -.46, .02), R=(.04, -.42, .10))), (44, dict(root=(0, .05, .06), spine=(-.22, .35), step=.06, L=(.16, -.10, -.24), R=(.02, .78, .02))), (92, dict(root=(0, .04, .06), spine=(-.20, .32), step=.06, L=(.16, -.10, -.24), R=(.02, .76, .02))), (109, Z)]), impact=44)
else:
    add_strike("lp", "LP", "141_14", 66, 79, 93, guard_w=.75, reach=.08)
    add_strike("rp", "RP", "141_14", 40, 57, 72, guard_w=.7, lead_in=4, lead_out=11, reach=.14)
    add_strike("lk", "LK", "135_04", 266, 291, 318, guard_w=.8, lead_in=7, lead_out=14)
    add_strike("rk", "RK", "135_11", 146, 173, 206, guard_w=.6, lead_in=8, lead_out=18, reach=.12)
    add_strike("low", "RK", "74_04", 66, 84, 108, guard_w=.85, lead_out=14)
    add_strike("upper", "RP", "14_03", 1770, 1786, 1808, guard_w=.6, lead_in=4, lead_out=12, reach=.14)
    add("special1", pose_seq(46, [(0, Z), (11, dict(root=(0, -.08, -.14), spine=(.05, -.65), L=(0, -.02, -.02), R=(-.06, -.32, -.24))), (17, dict(root=(0, -.10, .30), spine=(.16, .60), step=.32, L=(-.04, -.26, -.16), R=(.09, -.10, .74))), (25, dict(root=(0, -.10, .29), spine=(.16, .55), step=.32, L=(-.04, -.26, -.16), R=(.09, -.10, .72))), (45, Z)]), impact=17, limb="RP")
    add("special2", pose_seq(56, [(0, Z), (10, dict(root=(0, .01, -.02), spine=(-.20, -.3), L=(0, -.05, 0), R=(-.08, .34, -.10))), (20, dict(root=(0, -.42, .10), spine=(.85, .35), step=.12, L=(.06, -.42, -.14), R=(.10, -1.02, .30))), (34, dict(root=(0, -.42, .10), spine=(.85, .35), step=.12, L=(.06, -.42, -.14), R=(.10, -1.02, .30))), (55, Z)]), impact=20, limb="RP")
    add("ultimate", pose_seq(110, [(0, Z), (22, dict(root=(0, -.03, -.06), spine=(0, -.5), L=(-.10, -.20, -.22), R=(-.10, -.34, -.16))), (40, dict(root=(0, -.03, -.08), spine=(0, -.6), L=(-.12, -.22, -.24), R=(-.10, -.36, -.20))), (46, dict(root=(0, -.12, .26), spine=(.15, .6), step=.28, L=(-.06, -.30, -.18), R=(.08, -.08, .72))), (86, dict(root=(0, -.12, .26), spine=(.15, .58), step=.28, L=(-.06, -.30, -.18), R=(.08, -.08, .71))), (109, Z)]), impact=46, limb="RP")
def air_kick(n=30):
    b = src("75_16"); i = 119; f = b.p("RightFoot")[i] - b.p("Hips")[i]; p = retarget(rig, b, i - 1, i + 2, f); one = p.sample([1.0]); one.root[:] = STANCE.root
    tuck = clips["jump"].sample([17.0]); base = Pose(rig, np.repeat(tuck.q, n, 0), np.repeat(tuck.root, n, 0)); one.ik(LEG["R"], one.pos("R Thigh") + N3(0, -.22, .78) * K, (0, 1, .4), end_R=foot_R("R", 0, -25))
    one.blend(STANCE, .7, ARMS); w = np.interp(np.arange(n), [0, 7, 17, n - 1], [0, 1, 1, 0]); return aim_head(base.blend(one, smooth(w)), .8, 14)
def air_punch(n=28):
    tuck = clips["jump"].sample([17.0]); base = Pose(rig, np.repeat(tuck.q, n, 0), np.repeat(tuck.root, n, 0)); f = np.arange(n); w = smooth(np.interp(f, [0, 6, 14, n - 1], [0, 1, 1, 0]))
    base.rotate("Spine1", np.stack([w * .28, w * .55, 0 * w], 1)); h = base.pos("R Hand"); tgt = base.pos("R UpperArm") + N3(.10, -.26, .50) * K
    return aim_head(base.ik(ARM["R"], h * (1 - w[:, None]) + tgt * w[:, None], (-.8, .3, 0), keep_end=False), .8, 14)
def hammer(n=30):
    """Dorian does not kick, even in the air: a two-fisted overhand instead."""
    tuck = clips["jump"].sample([17.0]); p = Pose(rig, np.repeat(tuck.q, n, 0), np.repeat(tuck.root, n, 0)); f = np.arange(n); up = smooth(np.interp(f, [0, 4, 8, n], [0, 1, 0, 0])); dn = smooth(np.interp(f, [4, 8, 17, n - 1], [0, 1, 1, 0])); p.rotate("Spine1", np.stack([dn * .55 - up * .35, dn * .35, 0 * f], 1)); sh = p.pos("R UpperArm")
    for s, x in (("R", .10), ("L", -.10)): h = p.pos(f"{s} Hand"); a = p.pos(f"{s} UpperArm"); tg = a + (N3(x, .42, .05) * up[:, None] + N3(x, -.30, .46) * dn[:, None]) * K; w = np.clip(up + dn, 0, 1)[:, None]; p.ik(ARM[s], h * (1 - w) + tg * w, (-.7 if s == "R" else .7, .3, 0), keep_end=False)
    return aim_head(p, .8, 14)
if who == "dorian": add("airKick", hammer(), impact=8, limb="RP")
else: add("airKick", air_kick(), impact=8, limb="RK")
add("airPunch", air_punch(), impact=7, limb="RP")
def knockdown():
    b = src("90_18"); s, e = 34, 92; p = retarget(rig, b, s, e, body_dir(b, 20, 40)); p.root[:, [0, 2]] = 0; w = 1 - smooth(np.arange(len(p)) / 9); p.blend(STANCE, w); return settle(p)
def settle(p):
    _, P = p.world(); k = [rig.idx[x] for x in ("Pelvis", "Spine2", "L Foot", "R Foot", "Head")]; pad = np.array([.115, .115, .06, .06, .10]); low = (P[:, k, 1] - pad).min(1)
    k = np.ones(5) / 5; low = np.convolve(np.pad(np.minimum(low, 0), 2, "edge"), k, "valid"); p.root[:, 1] -= low; return p
def getup():
    b = src("140_08"); s, e = 60, 335; p = retarget(rig, b, s, e, body_dir(b, 320, 335)); p.root[:, [0, 2]] -= p.root[-1, [0, 2]]; p = settle(p)
    p = p.sample(np.concatenate([np.linspace(0, 100, 12, endpoint=False), np.linspace(100, len(p) - 1, 62)])); t = np.arange(len(p)); lie = clips["knockdown"].sample([len(clips["knockdown"]) - 1.0])
    lie.root[:, [0, 2]] = p.root[:1, [0, 2]] * 0; p.root[:, [0, 2]] *= .6; p.blend(lie, 1 - smooth(t / 14)); p.blend(STANCE, smooth((t - (len(p) - 16)) / 15)); return p
add("knockdown", knockdown()); add("getup", getup())
v = from_rocketbox(dict(zaryab="a_m_cheer_03", aya="a_f_cheer_03", dorian="a_m_cheer_04", seoyeon="a_f_cheer_05")[who], inplace=False); v.blend(STANCE, 1 - smooth(np.arange(len(v)) / 14)); add("victory", v)

# ---------- write tracks (root-relative, x = forward, y = up, z = toward fighter's left) ----------
PTS = dict(head="Head", chest="Spine2", hips="Pelvis", handL="L Finger2", handR="R Finger2", elbowL="L Forearm", elbowR="R Forearm", kneeL="L Calf", kneeR="R Calf", footL="L Foot", footR="R Foot")
tracks = {}
for name, p in clips.items():
    R, P = p.world(); d = {}
    for k, bone in PTS.items():
        x = P[:, rig.idx[bone]].copy()
        if k == "head": x += R[:, rig.idx["Head"]] @ (rig.bindR[rig.idx["Head"]].T @ N3(0, .10, .02))
        if k[:4] == "foot": x = x * .4 + P[:, rig.idx[bone[:2] + "Toe0"]] * .6
        d[k] = np.round(x[:, [2, 1, 0]], 3).reshape(-1).tolist()
    m = meta[name]
    if name == "run":
        z = P[:, rig.idx["L Toe0"], 2]; y = P[:, rig.idx["L Toe0"], 1]; v = -np.gradient(z) * 60; m["speed"] = round(float(np.percentile(v[y < y.min() + .05], 60)), 2)
    if "limb" in m:
        k = {"P": "hand", "K": "foot"}[m["limb"][1]] + m["limb"][0]; i = m["impact"]; print(f"{who} {name:11s} n={m['frames']:3d} impact={i:3d} reach={d[k][i*3]:.2f} height={d[k][i*3+1]:.2f}")
    tracks[name] = dict(m, points=d)
print(who, {k: (m["frames"], m.get("speed")) for k, m in meta.items()})
json.dump(dict(height=round(float(rig.P0("Head")[1] + .2), 3), clips=tracks), open(out_json, "w"), separators=(",", ":"))

# ---------- append animations to the GLB ----------
g, binary = load_glb(glb); buf = bytearray(binary); by = {x["name"].replace("Bip01 ", ""): i for i, x in enumerate(g["nodes"])}; fists = make_fists(rig, rig.q.copy())
for n, j in rig.idx.items():
    if "Finger" in n: g["nodes"][by[n]]["rotation"] = fists[j].tolist()
def acc(a, typ, mm=False):
    a = np.asarray(a, "<f4"); off = len(buf); buf.extend(a.tobytes()); g["bufferViews"].append(dict(buffer=0, byteOffset=off, byteLength=a.nbytes))
    d = dict(bufferView=len(g["bufferViews"]) - 1, componentType=5126, count=len(a), type=typ)
    if mm: d.update(min=[float(a.min())], max=[float(a.max())])
    g["accessors"].append(d); return len(g["accessors"]) - 1
g["animations"] = []; anim_bones = [n for n in SHORT if n != "Pelvis"]
for name, p in clips.items():
    n = len(p); loop = meta[name]["loop"]; q = p.q.copy(); root = p.root.copy()
    if loop and name != "run": q = np.concatenate([q, q[:1]]); root = np.concatenate([root, root[:1]]); n += 1
    for j in range(q.shape[1]):
        for k in range(1, n):
            if (q[k, j] * q[k - 1, j]).sum() < 0: q[k, j] *= -1
    T = acc(np.arange(n) / 60, "SCALAR", True); a = dict(name=name, samplers=[], channels=[])
    def ch(node, path, data, typ): a["samplers"].append(dict(input=T, output=acc(data, typ), interpolation="LINEAR")); a["channels"].append(dict(sampler=len(a["samplers"]) - 1, target=dict(node=node, path=path)))
    ch(by["Bip01"], "translation", root, "VEC3"); ch(by["Bip01"], "rotation", q[:, 0], "VEC4")
    for b in anim_bones: ch(by[b], "rotation", q[:, rig.idx[b]], "VEC4")
    g["animations"].append(a)
while len(buf) % 4: buf.append(0)
g["buffers"][0]["byteLength"] = len(buf); js = json.dumps(g, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
open(out_glb, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(buf)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(buf), 0x004E4942) + bytes(buf))
