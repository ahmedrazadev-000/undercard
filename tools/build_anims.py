"""Builds the shared clip set for one fighter: python build_anims.py <avatar.glb> <zaryab|aya> <mocap dir> <rocketbox clip dir> <out.glb> <out tracks.json>"""
import sys, json, struct, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
from bvh import Bvh
from choreo import Choreo, react_keys, ginga, blade_points, L2
from movesets import movesets
from gestures import gestures, reactions, footwork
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
# depth of the crouch, half stance length, hip yaw, chest untwist, forward lean of hips and back, lead hand (from chest), rear hand (from head), elbow width, foot yaw lead/rear, heel lift, finger curl
STYLE = dict(
    zaryab=(.085, .25, -34, 10, 4, 10, (.03, .155, .34), (-.085, -.10, .17), .42, 6, -50, 22, 1),
    aya=(.150, .33, -42, 6, 0, 3, (.05, .02, .40), (-.03, -.36, .15), .45, 2, -62, 0, 1),
    dorian=(.095, .235, -28, 6, 8, 17, (.065, .20, .23), (-.085, -.045, .15), .30, 8, -46, 26, 1),
    seoyeon=(.060, .24, -62, 14, 0, 2, (.07, -.03, .32), (-.02, -.26, .18), .50, -8, -74, 24, 1),
    matteo=(.125, .315, -40, 10, 2, 7, (.05, -.02, .38), (-.08, -.34, .20), .55, 4, -54, 16, .92),      # low and sideways on, open hand in front: hard to see, quick to leave
    camille=(.070, .27, -56, 12, -4, 2, (.05, -.16, .30), (-.05, -.40, .14), .55, -4, -70, 26, .8),
    vikram=(.090, .25, -30, 8, 4, 8, (.02, .10, .35), (-.12, -.16, .22), .42, 4, -44, 14, 1),
    thiago=(.190, .29, -24, 6, 10, 16, (.16, .08, .28), (-.22, -.32, .10), .9, 10, -40, 20, .3),
    lin=(.130, .28, -40, 10, 0, 2, (.04, .10, .46), (-.02, -.34, .30), .55, 4, -58, 0, .06),
    nadia=(.120, .28, -36, 10, 2, 6, (.18, .04, .34), (-.16, -.24, .26), .8, 6, -52, 10, .18),
    # the four from outside. Titan-X: square, exact, fists level like tools in a rack. Vorga: bent, arms hanging wide and heavy. Drakor: low and forward, hands ready to close. Magnar: planted like a rock.
    titan=(.060, .245, -20, 4, 2, 5, (.13, -.10, .36), (-.16, -.32, .30), .80, 8, -34, 0, 1),
    vorga=(.115, .330, -22, 8, 9, 24, (.30, -.34, .34), (-.36, -.62, .24), 1.35, 16, -38, 6, .50),
    drakor=(.105, .300, -32, 10, 7, 15, (.16, -.02, .36), (-.20, -.24, .26), .95, 8, -46, 12, .55),
    magnar=(.090, .320, -18, 6, 4, 14, (.26, -.26, .36), (-.30, -.52, .28), 1.20, 14, -34, 0, .90),
    # the last five. Volt: on the balls of his feet, sideways, one hand low like a sprinter in the blocks. Iron: nearly square, forearms crossed before the chest like a gate. Star: tall, hands high and far forward, weight on the back leg. Rime: upright, one open hand held out, the other at the hip. Beast: almost on all fours, claws hanging before the knees.
    volt=(.165, .345, -68, 22, 12, 12, (.02, -.36, .34), (-.16, -.12, -.06), .70, 2, -72, 34, .55),
    iron=(.110, .285, -8, 2, 0, 6, (-.10, .06, .30), (.10, -.30, .30), 1.10, 16, -26, 0, .95),
    star=(.045, .215, -26, 8, -4, -2, (.13, .15, .42), (-.17, -.10, .18), .62, 10, -44, 34, .70),
    rime=(.050, .300, -46, 18, -3, -4, (.08, .02, .50), (-.20, -.62, .02), .60, 6, -62, 0, .30),
    beast=(.270, .350, -20, 4, 26, 32, (.22, -.56, .40), (-.30, -.82, .40), 1.10, 14, -36, 26, .42),
    ahmed=(.070, .300, -26, 8, 5, 15, (.22, -.16, .40), (-.30, -.44, .22), 1.25, 14, -40, 8, .62))[who]      # hunched, wide, hands half open like claws: something large that has decided to come closer
def make_stance():
    cr, half, yaw, untw, tip, bend, lead, rear, el, fl, fr, heel, curl = STYLE
    q = rig.q[None].copy(); make_fists(rig, q, curl); p = Pose(rig, q, rig.bindP[None, rig.idx["Bip01"]].copy()); p.root[:, [0, 2]] = 0; p.root[:, 1] -= cr * K
    B = Rot.from_euler("yx", [yaw, tip], degrees=True); p.rotate("Bip01", B.as_rotvec()); f = B.apply(N3(1, 0, 0)); f[1] = 0; f /= np.linalg.norm(f)
    for bone, w in (("Spine", .3), ("Spine1", .36), ("Spine2", .34)): p.rotate(bone, np.radians(bend * w) * f + np.radians(untw * w) * N3(0, 1, 0))
    lf, rf = N3(.075, rig.ankle, half) * [K, 1, K], N3(-.115, rig.ankle + np.radians(heel) * .11, -half) * [K, 1, K]
    p.ik(LEG["L"], lf, (.22, 0, 1), end_R=foot_R("L", fl)); p.ik(LEG["R"], rf, (-.60, 0, 1), end_R=foot_R("R", fr, heel))
    for s, sg in (("L", 1), ("R", -1)): p.rotate(s + " Clavicle", np.radians(sg * 5) * N3(0, 0, 1) + np.radians(-sg * 8) * N3(0, 1, 0))      # shoulders rolled up and forward
    guard(p, lead, rear, (el, -1, .1), (-el - .08, -1, -.1)); return aim_head(p)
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
# rest: frames per loop, bounces per loop, sway, bounce, rock, twist, how far the hands drift. A brawler bounces, a soldier does not
REST = dict(zaryab=(60, 2, .012, .017, .022, .06, .022), aya=(156, 1, .006, .004, .008, .022, .034), matteo=(140, 1, .010, .005, .012, .035, .028), camille=(60, 3, .012, .011, .020, .05, .024), vikram=(112, 1, .003, .004, .005, .014, .006), thiago=(84, 2, .02, .01, .02, .05, .03), lin=(168, 1, .015, .008, .013, .05, .055), nadia=(120, 1, .024, .008, .015, .06, .040), ahmed=(126, 1, .016, .024, .020, .040, .026), titan=(150, 1, .002, .003, .003, .008, .004), vorga=(150, 1, .022, .034, .022, .050, .034), drakor=(108, 1, .012, .016, .018, .040, .024), magnar=(176, 1, .012, .020, .010, .026, .016), volt=(44, 2, .016, .012, .014, .060, .040), iron=(190, 1, .004, .010, .005, .010, .006), star=(56, 2, .006, .022, .016, .030, .044), rime=(210, 1, .003, .005, .003, .012, .010), beast=(92, 1, .030, .030, .034, .060, .050), dorian=(84, 2, 0, 0, 0, 0, 0), seoyeon=(84, 2, 0, 0, 0, 0, 0))[who]
# walk: frames per stride, bob, side sway, shoulder roll, lean, foot lift, hand swing
GAIT = dict(zaryab=(28, .014, .010, .05, .05, .075, .020), aya=(34, .003, .004, .03, .01, .040, .012), dorian=(32, .016, .026, .08, .08, .060, .022), seoyeon=(24, .018, .008, .05, .04, .085, .024), matteo=(30, .003, .006, .04, .04, .045, .014), camille=(30, .008, .018, .08, .0, .060, .030), vikram=(30, .007, .004, .02, .04, .065, .008), thiago=(32, .026, .034, .12, .06, .080, .050), lin=(38, .003, .012, .06, .0, .035, .030), nadia=(32, .008, .020, .08, .02, .055, .030), ahmed=(44, .034, .052, .13, .08, .085, .055), titan=(44, .020, .024, .03, .02, .095, .010), vorga=(54, .046, .070, .16, .12, .100, .080), drakor=(38, .020, .030, .12, .09, .080, .045), magnar=(56, .040, .060, .10, .06, .090, .040), volt=(20, .008, .012, .05, .16, .070, .034), iron=(50, .026, .062, .06, .02, .110, .020), star=(28, .022, .006, .04, -.02, .110, .030), rime=(46, .006, .010, .04, -.04, .045, .012), beast=(34, .034, .044, .16, .22, .085, .070))[who]
# how the arms are carried while walking (from the guard) and how far the back leans
CARRY = dict(zaryab=((.0, .02, -.03), (.0, .03, -.03), 2), aya=((.02, -.18, .04), (-.02, -.10, -.06), -4), dorian=((-.02, .05, -.08), (.02, .05, -.05), 6), seoyeon=((.10, -.12, -.10), (-.08, -.14, -.10), -5), matteo=((.02, -.10, -.06), (-.10, .04, -.26), 9), camille=((.20, -.20, -.18), (-.14, -.20, -.16), -6), vikram=((.0, -.06, .0), (.10, .04, .08), 2), thiago=((.10, .16, .0), (-.20, .12, .04), 4), lin=((.12, .06, .04), (-.18, .10, -.06), -4), nadia=((-.02, -.12, .06), (-.12, .20, -.16), 1), titan=((.06, -.26, -.16), (-.04, -.24, -.18), -4), vorga=((.20, .02, -.10), (-.20, .02, -.10), 6), drakor=((.16, -.30, -.12), (-.16, -.32, -.12), 6), magnar=((.06, -.16, -.06), (-.06, -.10, -.06), 8), ahmed=((.10, -.24, -.16), (-.10, -.20, -.12), -8), volt=((.04, -.10, .06), (-.14, -.10, -.26), 8), iron=((-.08, -.20, -.10), (.04, -.24, -.08), 5), star=((.0, .06, .04), (-.02, .06, .02), -2), rime=((.18, -.28, -.08), (-.16, -.20, -.08), -4), beast=((.08, -.16, .06), (-.08, -.12, .06), 12))
def idle(n=REST[0]):
    p = hold(n); t = np.arange(n) / n * 2 * np.pi; z = np.zeros(n)
    if who == "dorian":      # rolling shoulders, weight side to side
        p.root += np.stack([np.sin(t) * .034, -.012 - .016 * np.cos(2 * t), np.cos(t) * .010], 1); p.rotate("Spine", np.stack([z, np.sin(t + .5) * .05, -np.sin(t) * .05], 1)); p.rotate("Spine1", np.stack([.02 - .02 * np.cos(2 * t), np.sin(t + .7) * .07, -np.sin(t + .3) * .05], 1)); plant(p); c = p.pos("Spine2") - SW[rig.idx["Spine2"]]
        return aim_head(p.ik(ARM["L"], HANDS["L"] + c + np.stack([z, np.sin(2 * t) * .012, np.cos(t) * .015], 1), (.35, -1, .25), keep_end=False).ik(ARM["R"], HANDS["R"] + c + np.stack([z, np.sin(2 * t + 1) * .012, -np.cos(t) * .015], 1), (-.40, -1, .15), keep_end=False), .9)
    if who == "seoyeon":     # quick double bounce on the toes
        hop = np.abs(np.sin(2 * t)) * .030; sway = np.sin(t); p.root += np.stack([sway * .010, hop - .018, np.cos(t) * .026], 1); p.rotate("Spine1", np.stack([z, sway * .05, z], 1)); off = np.stack([z, np.maximum(0, np.abs(np.sin(2 * t)) - .35) * .030, z], 1); hl = np.maximum(0, np.abs(np.sin(2 * t)) - .2) * 14; plant(p, {"L": off, "R": off * .8}, {s: Rot.from_euler("x", hl[:, None], degrees=True).as_matrix() @ FROT[s] for s in "LR"})
        return aim_head(hands_to(p, {"L": np.stack([sway * .02, hop * .5 - .02 * np.sin(2 * t + .8), np.cos(t) * .02], 1), "R": np.stack([z, hop * .5 + .015 * np.sin(2 * t), np.cos(t + 1) * .02], 1)}), .9)
    _, c, sw_, vt, rk_, tw_, hd = REST; bob = np.sin(2 * c * t / (2 if c == 1 else 1)) * vt if c > 1 else np.sin(t) * vt; p.root += np.stack([np.sin(t) * sw_, bob - vt * .6, np.cos(t) * rk_], 1)
    p.rotate("Spine1", np.stack([np.sin(max(1, c) * t + .6) * vt * 1.8 + .01, np.sin(t + .4) * tw_, z], 1)); plant(p)
    hands_to(p, {"L": np.stack([np.sin(t + 1) * hd * .7, np.sin(c * t - .9) * hd * .9, np.cos(t - .5) * hd], 1), "R": np.stack([np.sin(t + 2) * hd * .5, np.sin(c * t - 1.2) * hd * .7, np.cos(t - .9) * hd * .7], 1)}); return aim_head(p, .9)
def step(n, speed, direction):
    p = hold(n); u = np.arange(n) / n; T = n / 60; duty = .60; L = speed * T; off, rot = {}, {}
    for s, ph in (("L", 0.0), ("R", .52)):
        x = (u + ph) % 1; sw = np.clip((x - duty) / (1 - duty), 0, 1)
        z = np.where(x < duty, .5 - x / duty, -.5 + smooth(sw)) * L * duty * direction
        off[s] = np.stack([0 * u, np.sin(np.pi * sw) * GAIT[5] * K, z], 1); heel = np.sin(np.pi * sw) * 16
        rot[s] = Rot.from_euler("x", heel[:, None], degrees=True).as_matrix() @ FROT[s]
    t = 2 * np.pi * u; p.root += np.stack([np.sin(t) * GAIT[2], np.sin(2 * t + .4) * GAIT[1] - GAIT[1] * .9, 0 * u + .03 * direction], 1)
    p.rotate("Spine", np.stack([0 * u + GAIT[4] * direction, np.sin(t) * GAIT[3], np.sin(t) * GAIT[2] * -1.4], 1)); plant(p, off, rot)
    d = p.pos("Spine2") - SW[rig.idx["Spine2"]]
    BR = CARRY.get(who, ((0, 0, 0), (0, 0, 0), 0)); d = p.pos("Spine2") - SW[rig.idx["Spine2"]]; hL, hR = N3(*BR[0]) * K, N3(*BR[1]) * K
    if BR[2]: p.rotate("Spine1", np.stack([0 * u + np.radians(BR[2]), 0 * u, 0 * u], 1)); plant(p, off, rot); d = p.pos("Spine2") - SW[rig.idx["Spine2"]]
    hands_to(p, {"L": hL + d + np.stack([0 * u, np.sin(2 * t - .6) * GAIT[6] * .6, np.sin(t) * GAIT[6]], 1), "R": hR + d + np.stack([0 * u, np.sin(2 * t - .8) * GAIT[6] * .6, -np.sin(t) * GAIT[6] * .8], 1)})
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
    n = max(len(v) for v in tracks.values()); full = lambda v: v if len(v) == n else np.repeat(v[:1], n, 0); q = np.tile(rig.q, (n, 1, 1)); make_fists(rig, q, STYLE[-1])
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

WALK = dict(zaryab=(1.95, 1.6), aya=(1.8, 1.55), dorian=(1.75, 1.45), seoyeon=(2.15, 1.8), matteo=(2.15, 1.85), camille=(2.1, 1.8), vikram=(1.75, 1.45), thiago=(2.0, 1.7), lin=(1.9, 1.65), nadia=(1.85, 1.6), ahmed=(1.75, 1.40), titan=(1.55, 1.30), vorga=(1.45, 1.15), drakor=(1.75, 1.45), magnar=(1.32, 1.10), volt=(2.35, 2.05), iron=(1.38, 1.15), star=(2.0, 1.75), rime=(1.60, 1.35), beast=(1.95, 1.50))[who]; MALE = who not in ("aya", "seoyeon", "camille", "lin", "nadia", "star")
add("idle", idle(), True); add("walkF", step(GAIT[0], WALK[0], 1), True, speed=WALK[0]); add("walkB", step(GAIT[0], WALK[1], -1), True, speed=WALK[1])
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
    add("special2", pose_seq(52, [(0, Z), (13, dict(root=(0, -.07, -.12), spine=(.05, -.75), L=(-.18, -.30, -.30), R=(-.12, -.34, -.20))), (19, dict(root=(0, -.06, .16), spine=(.12, .55), step=.16, L=(-.06, -.06, .20), R=(.10, -.02, .62))), (30, dict(root=(0, -.06, .15), spine=(.12, .5), step=.16, L=(-.06, -.07, .18), R=(.10, -.03, .58))), (51, Z)]), impact=19, limb="RP")
    add("ultimate", pose_seq(110, [(0, Z), (18, dict(root=(0, -.22, -.05), spine=(.55, 0), L=(-.05, -.60, .02), R=(.05, -.62, .20))), (34, dict(root=(0, -.24, -.05), spine=(.60, 0), L=(-.05, -.62, .02), R=(.05, -.64, .20))), (44, dict(root=(0, .02, .04), spine=(-.30, 0), L=(.38, .42, -.16), R=(-.42, .40, -.02))), (84, dict(root=(0, .01, .04), spine=(-.26, 0), L=(.40, .38, -.14), R=(-.44, .36, 0))), (109, Z)]), impact=44)
elif who == "dorian":
    add("lk", pose_seq(42, [(0, Z), (9, dict(root=(.02, -.10, .02), spine=(.16, -.75), L=(.18, -.36, -.22), R=(0, .02, 0))), (15, dict(root=(0, -.13, .16), spine=(.20, .80), step=.14, L=(-.14, -.50, .50), R=(.02, .03, -.02))), (20, dict(root=(0, -.12, .15), spine=(.18, .95), step=.14, L=(-.24, -.46, .42), R=(.02, .03, -.02))), (41, Z)]), impact=15, limb="LP")
    add("low", pose_seq(44, [(0, Z), (9, dict(root=(0, -.24, -.02), spine=(.34, -.35), L=(0, -.16, -.04), R=(-.04, -.34, -.10))), (15, dict(root=(0, -.33, .20), spine=(.52, .55), step=.22, L=(0, -.24, -.02), R=(.10, -.66, .62))), (22, dict(root=(0, -.33, .20), spine=(.52, .50), step=.22, L=(0, -.24, -.02), R=(.10, -.66, .60))), (43, Z)]), impact=15, limb="RP")
    add("special1", pose_seq(52, [(0, Z), (15, dict(root=(0, -.14, -.12), spine=(.10, -.85), L=(.02, -.02, .04), R=(-.10, -.16, -.34))), (20, dict(root=(0, -.10, .34), spine=(.16, .75), step=.36, L=(-.02, -.02, -.12), R=(.10, -.02, .78))), (30, dict(root=(0, -.10, .33), spine=(.16, .68), step=.36, L=(-.02, -.02, -.12), R=(.10, -.02, .75))), (51, Z)]), impact=20, limb="RP")
    add("special2", pose_seq(58, [(0, Z), (13, dict(root=(0, .02, -.03), spine=(-.28, 0), L=(.02, .34, -.12), R=(-.02, .42, -.02))), (22, dict(root=(0, -.46, .12), spine=(.95, 0), step=.10, L=(-.06, -1.02, .12), R=(.02, -.98, .26))), (36, dict(root=(0, -.45, .12), spine=(.92, 0), step=.10, L=(-.06, -1.01, .12), R=(.02, -.97, .26))), (57, Z)]), impact=22, limb="RP")
    P12 = [(0, Z), (16, dict(root=(0, -.12, -.10), spine=(.10, 0), L=(0, .02, -.08), R=(0, .02, -.06))), (38, dict(root=(0, -.13, -.12), spine=(.12, -.5), L=(0, .03, -.10), R=(-.04, -.02, -.22)))]
    for k in range(11):
        l = k % 2 == 0; body = k in (4, 5, 8); P12.append((44 + k * 5, dict(root=(.03 * (1 if l else -1), -.10 - .05 * body, .22), spine=(.14, -.75 if l else .70), step=.24, L=(-.02, -.22 * body, .42) if l else (0, -.02, -.10), R=(0, -.02, -.08) if l else (.08, -.02 - .24 * body, .62))))
    P12 += [(101, dict(root=(0, -.26, .10), spine=(.30, -.9), step=.24, L=(0, .02, -.06), R=(-.06, -.62, -.10))), (107, dict(root=(0, .03, .26), spine=(-.18, .75), step=.26, L=(0, -.04, -.10), R=(.10, .26, .46))), (118, dict(root=(0, .02, .25), spine=(-.18, .72), step=.26, L=(0, -.04, -.10), R=(.10, .28, .44))), (139, Z)]
    add("ultimate", pose_seq(140, P12), impact=44, limb="LP")
elif who == "seoyeon":
    add("special1", pose_seq(44, [(0, Z), (9, dict(root=(0, -.20, -.14), spine=(.35, -.5), L=(0, -.16, -.10), R=(-.05, -.20, -.18))), (15, dict(root=(0, -.12, .36), spine=(.12, .75), step=.36, L=(-.04, -.12, -.20), R=(.12, .02, .70))), (24, dict(root=(0, -.12, .35), spine=(.12, .70), step=.36, L=(-.04, -.12, -.20), R=(.12, .02, .68))), (43, Z)]), impact=15, limb="RP")
    add("ultimate", pose_seq(110, [(0, Z), (18, dict(root=(0, -.22, -.04), spine=(.45, 0), L=(-.06, -.44, .02), R=(.04, -.40, .10))), (34, dict(root=(0, -.24, -.04), spine=(.50, 0), L=(-.06, -.46, .02), R=(.04, -.42, .10))), (44, dict(root=(0, .05, .06), spine=(-.22, .35), step=.06, L=(.16, -.10, -.24), R=(.02, .78, .02))), (92, dict(root=(0, .04, .06), spine=(-.20, .32), step=.06, L=(.16, -.10, -.24), R=(.02, .76, .02))), (109, Z)]), impact=44)
else:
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
    _, P = p.world(); k = [rig.idx[x] for x in ("Pelvis", "Spine2", "L Foot", "R Foot", "Head", "L Calf", "R Calf")]; pad = np.array([.115, .115, .06, .06, .10, .055, .055]); low = (P[:, k, 1] - pad).min(1)
    k = np.ones(5) / 5; low = np.convolve(np.pad(np.minimum(low, 0), 2, "edge"), k, "valid"); p.root[:, 1] -= low; return p
def getup():
    b = src("140_08"); s, e = 60, 335; p = retarget(rig, b, s, e, body_dir(b, 320, 335)); p.root[:, [0, 2]] -= p.root[-1, [0, 2]]; p = settle(p)
    p = p.sample(np.concatenate([np.linspace(0, 100, 12, endpoint=False), np.linspace(100, len(p) - 1, 62)])); t = np.arange(len(p)); lie = clips["knockdown"].sample([len(clips["knockdown"]) - 1.0])
    lie.root[:, [0, 2]] = p.root[:1, [0, 2]] * 0; p.root[:, [0, 2]] *= .6; p.blend(lie, 1 - smooth(t / 14)); p.blend(STANCE, smooth((t - (len(p) - 16)) / 15)); return p
add("knockdown", knockdown()); add("getup", getup())
CH = Choreo(rig, STANCE, K)
def wind(name, keys, i):
    """Heavy blows load up further before they go, and carry through further after. The moment of contact itself is untouched."""
    k_ = 1.32 if name in ("rk", "upper", "special1", "special2") else 1.12; out = []
    for f, d in keys: g_ = k_ if 0 < f < i * .8 else (1 + (k_ - 1) * .4 if i < f <= i + 6 else 1); out.append((f, {a: (tuple(np.asarray(v) * g_) if a == "P" else v * g_) if a in ("P", "yaw", "tw", "bend", "side") else v for a, v in d.items()}))
    return out
from identity import manner
for name, (limb, (n, keys, i)) in movesets(who).items(): keys = keys if name == "ultimate" or i < 10 else wind(name, keys, i); add(name, CH.play(n, keys if name == "ultimate" else manner(who, name, limb, keys, i)), impact=i, limb=limb)
from hidden import clips as hidden_clips
for name, (limb, (n, keys, i)) in hidden_clips(who).items(): add(name, CH.play(n, keys), impact=i, limb=limb)
for nm, kd in (("hitHigh", "high"), ("hitMid", "mid")): n, keys, _ = react_keys(kd); add(nm, CH.play(n, keys, lead=(0, 1)))
if who == "thiago": n, keys, _ = ginga(); add("idle", CH.play(n, keys, lead=(0, 2)), True)
for nm, (n, keys) in {**reactions(), **footwork(), **gestures(who, STYLE)}.items(): add(nm, CH.play(n, keys, lead=(0, 1) if nm[:3] == "hit" else (1, 1)))
if who == "matteo":
    # Sword in hand: the same body, another guard. Everything he can do without attacking exists a second time with the blade where it belongs.
    from choreo import hold_blade, slash_flat, slash_down, slash_kesa, slash_moon, slash_low, slash_rise, slash_air, draw_cut, sheathe, still_water
    BD = np.array([.10, .58, .81]); bare = (STANCE, SW, HANDS, hands_to); one = STANCE.copy(); one.ik(ARM["R"], N3(-.07, 1.10, .30) * [K, 1, K], (-.75, -1, -.1), keep_end=False); hold_blade(one, L2(BD)[None], 1.); STANCE = aim_head(one); SW = STANCE.world()[1][0]; HANDS = {s: SW[rig.idx[s + " Hand"]].copy() for s in "LR"}
    def hands_to(p, off):
        a = off["R"] + 0 * p.root; p.ik(ARM["R"], HANDS["R"] + a, (-.75, -1, -.1), keep_end=False); w = a - a.mean(0); return hold_blade(p, L2(BD + np.c_[w[:, 0] * 1.5, w[:, 1] * 1.5, 0 * w[:, 0]]), 1.)
    add("s_idle", idle(), True); add("s_walkF", step(GAIT[0], WALK[0], 1), True, speed=WALK[0]); add("s_walkB", step(GAIT[0], WALK[1], -1), True, speed=WALK[1]); add("s_jump", jump(), takeoff=6, land=35)
    add("s_crouch", pose_seq(30, [(0, dict(root=(0, -.32, -.04), spine=(.36, 0), L=(0, -.30, .02), R=(0, -.30, .04))), (15, dict(root=(0, -.325, -.04), spine=(.37, 0), L=(0, -.305, .02), R=(0, -.305, .04))), (29, dict(root=(0, -.32, -.04), spine=(.36, 0), L=(0, -.30, .02), R=(0, -.30, .04)))]), True)
    CS = Choreo(rig, STANCE, K); CS.blade0 = L2(BD); G_ = dict(Rw=(-.30, 1.22, .34), Bd=(.72, .66, .20), B2=0, Rp=(-1, -.5, 0), Lw=(.16, 1.42, .38), Lp=(.8, -.8, 0), Lb=60, P=(0, -.06, -.04), yaw=-8, tw=-6, bend=5)
    add("s_block", CS.play(40, [(0, G_), (20, dict(G_, P=(0, -.066, -.042))), (39, G_)]), True); add("s_blockHit", CS.play(18, [(0, G_), (3, dict(G_, P=(0, -.09, -.13), Rw=(-.28, 1.24, .26), Lw=(.16, 1.42, .30), Bd=(.80, .56, .10), bend=-4, tw=4)), (8, dict(G_, P=(0, -.08, -.09))), (17, G_)]))
    for nm, (n, keys, i) in dict(k1=slash_flat(9, 18), k2=slash_down(14, 23), k3=slash_kesa(12, 21), k4=slash_moon(20, 29), k5=slash_low(16, 24), k6=slash_rise(16, 26), k7=slash_air(7, 21), k8=still_water(22, 25)).items(): add(nm, CS.play(n, keys if nm in ("k7", "k8") else wind(nm, keys, i)), impact=i, limb="SW")
    n, keys, i = draw_cut(14, 23); add("draw", CS.play(n, keys), impact=i, limb="SW"); n, keys, i = sheathe(); add("sheathe", CS.play(n, keys), impact=i)
    for nm, kd in (("hitHigh", "high"), ("hitMid", "mid")): n, keys, _ = react_keys(kd); add("s_" + nm, CS.play(n, [(f, {**d, **({"Bd": (.3, .8, .5)} if 0 < f < n - 1 else {})}) for f, d in keys], lead=(0, 1)))
    for nm, (n, keys) in {**reactions(), **footwork()}.items(): add("s_" + nm, CS.play(n, [(f, {**{("Rg" if a == "Lg" else a): v for a, v in d.items() if a != "Rg"}, **({"Bd": (.35, .75, .55) if nm[:3] == "hit" else (.05, .5, .86)} if 0 < f < n - 1 else {})}) for f, d in keys], lead=(0, 1) if nm[:3] == "hit" else (1, 1)))
    STANCE, SW, HANDS, hands_to = bare
def spun(p):
    """A knock-out from a hook or a kick turns the body as it falls."""
    n = len(p); a = smooth(np.arange(n) / 34) * np.radians(150); Y = Rot.from_euler("y", a[:, None]); q = Pose(rig, p.q.copy(), p.root.copy()); q.q[:, 0] = (Y * Rot.from_quat(q.q[:, 0])).as_quat(); c = np.array([0, 0, -.35]) * smooth(np.arange(n) / 34)[:, None]; q.root = Y.apply(q.root - c * [1, 0, 1]) + c; return q
add("knockSpin", spun(clips["knockdown"]))

# ---------- everything that is theirs alone: see identity.py ----------
import identity as ID
MASS = dict(titan=1.0, vorga=1.0, magnar=1.0, iron=.8, ahmed=.5, drakor=.6, beast=.5, dorian=.5, vikram=.4, rime=.5, thiago=.1, seoyeon=0, camille=0, volt=0, lin=0, matteo=.1, star=.05).get(who, .25)
def mirrored(b):
    """The same recording seen in a mirror."""
    S_ = np.array([-1., 1, 1]); o = copy.copy(b); sw = [b.names.index(n.replace("Left", "#").replace("Right", "Left").replace("#", "Right")) for n in b.names]; o.P = b.P[:, sw] * S_; o.R = b.R[:, sw] * S_[:, None] * S_[None, :]; return o
import copy
def fallen(spec, k=0):
    (clip, s, e), mir, turn, arms = spec; b = mirrored(src(clip)) if mir else src(clip); p = retarget(rig, b, s, e, body_dir(b, 20, 40) * (1 if clip in ("90_18", "90_16") else 1)); p.root[:, [0, 2]] = 0; n = len(p); f = np.arange(n); p.blend(STANCE, 1 - smooth(f / 9))
    if clip == "90_17": q_ = src("90_18"); lie = retarget(rig, q_, 90, 92, body_dir(q_, 20, 40)); lie.root[:, [0, 2]] = 0; p.blend(lie.sample([1.0]), smooth((f - 27) / 22) * .96)
    if arms:
        w = smooth(np.interp(f, [2, 10, 22, 40], [0, 1, 1, 0])); R, P = p.world(); c = R[:, rig.idx["Spine2"]] @ rig.bindR[rig.idx["Spine2"]].T
        for a, sg in (("L", 1), ("R", -1)): sh = P[:, rig.idx[a + " UpperArm"]]; h = P[:, rig.idx[a + " Hand"]]; t_ = sh + np.einsum("nij,j->ni", c, (N3(sg * .52, .16 + .10 * sg, .12) if arms > 0 else N3(sg * .10, -.50, .16)) * K); v = w[:, None] * min(1, abs(arms)); p.ik(ARM[a], h * (1 - v) + t_ * v, (sg * .5, -.6, -.6), keep_end=False)
    d = axis_of(p, -1); off = np.arctan2(np.sin(np.pi - d), np.cos(np.pi - d)); off += 2 * np.pi if abs(off) > 2.6 and off < 0 and mir else 0      # however he was turned in the recording, he comes to rest with his head away from the other one
    yawed(p, smooth((f - 3) / 26) * (off + np.radians(turn * .6))); return settle(p)
def axis_of(p, i): R, P = p.world(); v = P[i, rig.idx["Head"]] - P[i, rig.idx["Pelvis"]]; return np.arctan2(v[0], v[2])
def yawed(p, a): Y = Rot.from_euler("y", np.asarray(a)[:, None]); p.q[:, 0] = (Y * Rot.from_quat(p.q[:, 0])).as_quat(); p.root = Y.apply(p.root); return p
def through(ps, at, n):
    """From pose to pose, resting a moment in each: how something heavy gets up."""
    q = ps.sample(np.interp(np.arange(n), at, np.arange(len(at)))); u = np.interp(np.arange(n), at, np.arange(len(at))); i = np.minimum(np.floor(u).astype(int), len(at) - 2); return ps.sample(i + smooth((u - i) * 1.18 - .09))
def rising(who, n=74):
    r = ID.RISE[who]; lie = clips["knockdown"].sample([len(clips["knockdown"]) - 1.0]); t = np.arange(n); front = ID.DOWN[who][0][0] is ID.FACE
    if isinstance(r, tuple):
        c, s, e, mir = r; b = mirrored(src(c)) if mir else src(c); e = min(e, len(b.P)); p = retarget(rig, b, s, e, body_dir(b, e - 14, e)); p.root[:, [0, 2]] -= p.root[-1, [0, 2]]; p = settle(p)
        if c[:3] in ("111", "114"): m = 7; ks = p.sample(np.linspace(0, len(p) - 1, m)); p = through(ks, np.linspace(0, n - 1, m) ** .92 / (n - 1) ** .92 * (n - 1), n)
        elif c == "140_08": p = p.sample(np.concatenate([np.linspace(0, 100, 12, endpoint=False), np.linspace(100, len(p) - 1, n - 12)]))
        else: p = p.sample(np.linspace(0, len(p) - 1, n))
        d = axis_of(p, 3); off = np.arctan2(np.sin(np.pi - d), np.cos(np.pi - d)); yawed(p, off * (1 - smooth((t - 16) / 44))); p = settle(p)
        lie.root[:, [0, 2]] = 0; p.root[:, [0, 2]] *= .6; p.blend(lie, 1 - smooth(t / 14)); settle(p); return p.blend(STANCE, smooth((t - (n - 16)) / 15))
    if r in ("plank", "vampire"):      # one piece, from the heels
        still = hold(n); d = dict(P=(0, .10, 0), bend=-6) ; up = CH.play(3, [(0, dict(P=(0, STYLE[0] * .9, 0), yaw=-STYLE[2], tw=-STYLE[3], pitch=-STYLE[4], bend=-STYLE[5], Lf=(.02, 0, -STYLE[1] * .9), Rf=(-.02, 0, STYLE[1] * .9), Rh=(-STYLE[10], -STYLE[11]), **(dict(Lw=(.26, .80, .06), Rw=(-.26, .80, .06), Lp=(.4, -.2, -1), Rp=(-.4, -.2, -1)) if r == "plank" else dict(Lw=(-.12, 1.22, .22), Rw=(.12, 1.18, .24), Lp=(1, -.4, 0), Rp=(-1, -.4, 0)))))]).sample([0.0])
        a = np.interp(t, [0, 12, 20, 24, 34, 38, 48, 73], [-90, -90, -62, -62, -30, -30, 0, 0]) if r == "plank" else np.interp(t, [0, 14, 50, 73], [-90, -88, 0, 0]); a = a if r == "plank" else -90 + 90 * smooth(np.interp(t, [12, 52], [0, 1])); B = Rot.from_euler("x", a[:, None], degrees=True); p = Pose(rig, np.repeat(up.q, n, 0), np.repeat(up.root, n, 0)); piv = N3(0, 0, -.10 * K); p.root = B.apply(p.root - piv) + piv; p.q[:, 0] = (B * Rot.from_quat(p.q[:, 0])).as_quat(); p.root[:, 1] += np.interp(-a, [0, 90], [0, .13 * K]) + (0 if r == "plank" else .10 * np.sin(np.pi * np.clip((t - 12) / 44, 0, 1)))
        p.root[:, 2] += np.interp(-a, [0, 90], [0, up.root[0, 1]]) * 1.0; lie.root[:, [0, 2]] = 0; p.blend(lie, 1 - smooth(t / 12)); return p.blend(STANCE, smooth((t - 50) / 22))
    if r == "kip":
        b = src("90_17"); can = retarget(rig, b, 240, 243, body_dir(b, 20, 40)).sample([1.0]); can.root[:, [0, 2]] = 0; can = settle(Pose(rig, np.repeat(can.q, 5, 0), np.repeat(can.root, 5, 0))).sample([2.0])
        A_ = CH.play(5, [(0, D_(ID.FREE, pitch=-46, bend=-34, P=(0, -.10, .0), Lk=(.12, .20, .30), Rk=(-.12, .20, .26), Lx=30, Rx=30, Lg=(.20, .30, -.30), Rg=(-.20, .30, -.30))), (4, D_(ID.FREE, pitch=-46, bend=-34, P=(0, -.10, 0), Lk=(.12, .20, .30), Rk=(-.12, .20, .26)))]).sample([1.0]); S_ = CH.play(5, [(0, dict(P=(0, -.36, 0), bend=34, nod=-10, Lg=(.0, -.20, .10), Rg=(-.10, -.26, .0))), (4, dict(P=(0, -.36, 0), bend=34))]).sample([1.0]); lie.root[:, [0, 2]] = 0
        ps = Pose(rig, np.concatenate([x.q for x in (lie, can, can, A_, S_, STANCE)]), np.concatenate([x.root for x in (lie, can, can, A_, S_, STANCE)])); p = ps.sample(np.interp(t, [0, 20, 27, 40, 50, 73], range(6))); p.root[:, 1] += .26 * K * np.sin(np.pi * np.clip((t - 29) / 20, 0, 1)); return p
    lie.root[:, [0, 2]] = 0; G_ = D_(ID.GROUND["beast"][1][0][1]); a1 = CH.play(5, [(0, D_(G_, P=(0, -.40, -.02), pitch=56)), (4, D_(G_, P=(0, -.40, -.02), pitch=56))]).sample([1.0]); a2 = CH.play(5, [(0, D_(G_, side=14, nod=-40)), (4, D_(G_, side=14, nod=-40))]).sample([1.0]); a3 = CH.play(5, [(0, dict(P=(0, -.10, 0), bend=-26, nod=-30, head=.2, Lw=(.62, 1.16, .10), Rw=(-.62, 1.16, .10), Lp=(.5, -.6, -.5), Rp=(-.5, -.6, -.5))), (4, dict(P=(0, -.10, 0), bend=-26))]).sample([1.0])
    ps = Pose(rig, np.concatenate([x.q for x in (lie, a1, a2, a3, STANCE)]), np.concatenate([x.root for x in (lie, a1, a2, a3, STANCE)])); return ps.sample(np.interp(t, [0, 20, 36, 54, 73], range(5)))
D_ = ID.D
if who in ID.AIR:
    for nm, (n, keys, kw) in ID.jumps(who, CH, MASS).items(): add(nm, CH.play(n, keys, lead=(0, 0)), **kw)
    n, keys = ID.hold_clip(who); add("throw", CH.play(n, keys, lead=(1, 1)), impact=12, limb="RP")
    if who in ID.HOLD2: n, keys = ID.hold_clip(who, ID.HOLD2); add("throw2", CH.play(n, keys, lead=(1, 1)), impact=12, limb="RP")
    if who == "matteo": n, keys, kw = ID.jumps(who, CH, MASS)["jump"]; add("s_jump", CS.play(n, [(f, {**d, **({"Bd": (-.35, .15, -.92), "B2": 0} if 0 < f < n - 1 else {})}) for f, d in keys], lead=(0, 0)), **kw)
    for nm, (n, keys) in ID.held().items(): add(nm, CH.play(n, keys, lead=(0, 0)))
    for nm, (n, keys, loop) in {**ID.wall(who, CH), "crouch": ID.low_clip(who), **ID.steps(who)}.items(): add(nm, CH.play(n, keys, lead=(0, 1)), loop)
    rk = lambda k: react_keys(k)[:2]
    for nm, (n, keys) in ID.hurt(who, {**reactions(), "hitHigh": rk("high"), "hitMid": rk("mid")}).items(): add(nm, CH.play(n, keys, lead=(0, 1)))
    n, keys, i = ID.air_fist(who, CH); add("airPunch", CH.play(n, keys, lead=(0, 1)), impact=i, limb="RP")
    if who != "dorian": n, keys, i = ID.air_foot(who, CH); add("airKick", CH.play(n, keys, lead=(0, 0)), impact=i, limb="RK")
    for nm, sp in zip(("knockdown", "fallThrown", "fallPower"), ID.DOWN[who]): add(nm, fallen(sp))
    add("knockSpin", spun(clips["knockdown"])); add("getup", rising(who))
    # running: the same recording for nobody. Arms, back and stride are their own; the very heavy ones pound along, the beast goes on four legs
    r = clips["run"]; n = len(r); u = np.arange(n) / n * 2 * np.pi; LEAN = dict(zaryab=4, aya=-2, dorian=10, seoyeon=-4, matteo=26, camille=0, vikram=8, thiago=2, lin=-6, nadia=6, drakor=16, ahmed=-6, volt=30, star=2, rime=10)
    if who in LEAN:
        L_ = np.radians(LEAN[who]); r.rotate("Spine", np.stack([0 * u + L_ * .5, 0 * u, 0 * u], 1)); r.rotate("Spine1", np.stack([0 * u + L_ * .5, np.sin(u) * dict(dorian=.16, thiago=.22, drakor=.18, nadia=.12).get(who, .04), 0 * u], 1)); c = r.pos("Spine2")
        ARMS_ = dict(aya=((.05, -.16, .30), (-.06, -.30, .16)), dorian=((.07, .10, .22), (-.08, .10, .20)), matteo=((.24, -.22, -.52), (-.24, -.22, -.52)), camille=((.34, -.10, -.10), (-.34, -.10, -.10)), vikram=((.12, -.24, .10), (.02, .02, .26)), thiago=((.50, .10, .0), (-.50, .10, .0)), lin=((.40, -.10, -.30), (-.40, -.10, -.30)), nadia=((.20, -.10, .24), (-.36, .30, -.30)), drakor=((.40, -.30, -.20), (-.40, -.30, -.20)), ahmed=((.34, -.42, -.24), (-.34, -.42, -.24)), volt=((.12, -.10, .34), (-.24, -.16, -.54)), star=((.10, .10, .30), (-.10, .10, .26)), rime=((.30, -.44, -.14), (-.28, -.40, -.10)))
        if who in ARMS_:
            for a, sg, v in (("L", 1, ARMS_[who][0]), ("R", -1, ARMS_[who][1])): sway = np.stack([0 * u, .02 * np.sin(2 * u), sg * np.sin(u) * (.10 if who in ("dorian", "thiago", "drakor", "camille") else .03)], 1); r.ik(ARM[a], c + N3(*v) * K + sway * K, (sg * .6, -.8, -.4), keep_end=False)
        aim_head(r, .8)
    elif who == "beast":
        n = 36; G4 = lambda P, z1, z2, z3, z4, y1=0, y2=0, y3=0, y4=0, **k: dict(P=P, La=1, Ra=1, Lx=20, Rx=20, nod=-44, head=.2, Lw=(.16, .10 + y1, z1), Rw=(-.16, .10 + y2, z2), Lp=(.9, .3, -.2), Rp=(-.9, .3, -.2), Lk=(.14, .10 + y3, z3), Rk=(-.14, .10 + y4, z4), **k)
        g0 = G4((0, -.22, 0), .90, .78, -.30, -.42, y1=.06, bend=4, pitch=70); add("run", CH.play(n, [(0, g0), (9, G4((0, -.26, 0), .52, .44, -.10, -.20, y3=.22, y4=.26, bend=20, pitch=66)), (18, G4((0, -.20, 0), .30, .24, .30, .22, y1=.10, y2=.16, bend=44, pitch=52)), (27, G4((0, -.14, 0), .74, .66, .0, -.10, y1=.34, y2=.30, bend=14, pitch=60)), (35, g0)], lead=(0, 0)), True)
    else:
        G0 = GAIT; GAIT = dict(titan=(30, .030, .012, .02, .10, .16, .010), vorga=(36, .070, .050, .22, .24, .15, .10), magnar=(38, .060, .070, .16, .16, .13, .05), iron=(32, .040, .030, .10, .20, .12, .02))[who]; add("run", step(GAIT[0], 2.7, 1), True); GAIT = G0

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
    if who == "matteo":
        for k, x in zip(("bladeB", "bladeT"), blade_points(rig, R, P)): d[k] = np.round(x[:, [2, 1, 0]], 3).reshape(-1).tolist()
    m = meta[name]
    if name == "run":
        z = P[:, rig.idx["L Toe0"], 2]; y = P[:, rig.idx["L Toe0"], 1]; v = -np.gradient(z) * 60; m["speed"] = round(float(np.percentile(v[y < y.min() + .05], 60)), 2)
    if "limb" in m:
        k = "bladeT" if m["limb"] == "SW" else {"P": "hand", "K": "foot"}[m["limb"][1]] + m["limb"][0]; i = m["impact"]; print(f"{who} {name:11s} n={m['frames']:3d} impact={i:3d} reach={d[k][i*3]:.2f} height={d[k][i*3+1]:.2f}")
    tracks[name] = dict(m, points={} if name in ('victory', 'taunt', 'transform', 'defeat') else d)
print(who, {k: (m["frames"], m.get("speed")) for k, m in meta.items()})
json.dump(dict(height=round(float(rig.P0("Head")[1] + .2), 3), clips=tracks), open(out_json, "w"), separators=(",", ":"))

# ---------- append animations to the GLB ----------
g, binary = load_glb(glb); buf = bytearray(binary); by = {x["name"].replace("Bip01 ", ""): i for i, x in enumerate(g["nodes"])}; fists = make_fists(rig, rig.q.copy(), STYLE[-1])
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
