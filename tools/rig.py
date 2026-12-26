"""Target skeleton (Rocketbox Bip01, 80 bones) with FK, IK and pose helpers. Metres, Y-up, facing +Z, character left = +X."""
import json, struct, numpy as np
from scipy.spatial.transform import Rotation as Rot

SHORT = ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head"] + [s + x for s in ("L ", "R ") for x in
         ("Clavicle", "UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Foot", "Toe0")]
MAP = {"Pelvis": "Hips", "Spine": "LowerBack", "Spine1": "Spine", "Spine2": "Spine1", "Neck": "Neck", "Head": "Head"}
for s, S in (("L ", "Left"), ("R ", "Right")):
    MAP.update({s + "Clavicle": S + "Shoulder", s + "UpperArm": S + "Arm", s + "Forearm": S + "ForeArm", s + "Hand": S + "Hand",
                s + "Thigh": S + "UpLeg", s + "Calf": S + "Leg", s + "Foot": S + "Foot", s + "Toe0": S + "ToeBase"})

def load_glb(path):
    d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]
    return json.loads(d[20:20 + n]), d[28 + n:]

def accessor(g, binary, i):
    a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; w = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
    return np.frombuffer(binary, "<f4", a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w).astype(float)

class Rig:
    def __init__(self, glb):
        g, _ = load_glb(glb); N = g["nodes"]; par = {c: i for i, x in enumerate(N) for c in x.get("children", [])}
        self.root = next(i for i, x in enumerate(N) if x["name"] == "Bip01")
        order, st = [], [self.root]
        while st:
            i = st.pop(); order.append(i); st += N[i].get("children", [])
        order = [i for i in order if N[i]["name"].startswith("Bip01") and "Footsteps" not in N[i]["name"]]
        self.names = [N[i]["name"].replace("Bip01 ", "") for i in order]; idx = {i: k for k, i in enumerate(order)}
        self.idx = {n: k for k, n in enumerate(self.names)}
        self.par = [idx[par[i]] if i in par else -1 for i in order]
        self.t = np.array([N[i].get("translation", [0, 0, 0]) for i in order], float); self.t[1:] *= 0.01
        self.q = np.array([N[i].get("rotation", [0, 0, 0, 1]) for i in order], float)
        self.bindR, self.bindP = self.fk(self.q[None], self.t[None, 0]); self.bindR, self.bindP = self.bindR[0], self.bindP[0]
        self.ankle = self.bindP[self.idx["L Foot"], 1]
        self.leg = np.linalg.norm(self.P0("L Thigh") - self.P0("L Calf")) + np.linalg.norm(self.P0("L Calf") - self.P0("L Foot"))
    def P0(self, n): return self.bindP[self.idx[n]]
    def fk(self, q, root):
        """q: (n,J,4) local quats, root: (n,3) -> world R (n,J,3,3), P (n,J,3)"""
        n, J = q.shape[:2]; L = Rot.from_quat(q.reshape(-1, 4)).as_matrix().reshape(n, J, 3, 3)
        R = np.zeros((n, J, 3, 3)); P = np.zeros((n, J, 3)); R[:, 0] = L[:, 0]; P[:, 0] = root
        for j in range(1, J):
            p = self.par[j]; R[:, j] = R[:, p] @ L[:, j]; P[:, j] = P[:, p] + R[:, p] @ self.t[j]
        return R, P

def swing(a, b):
    """Shortest rotation matrices taking vectors a -> b, shape (n,3)."""
    a = a / np.linalg.norm(a, axis=-1, keepdims=True); b = b / np.linalg.norm(b, axis=-1, keepdims=True)
    c = np.cross(a, b); s = np.linalg.norm(c, axis=-1); ang = np.arctan2(s, (a * b).sum(-1))
    return Rot.from_rotvec(c / np.maximum(s, 1e-9)[..., None] * ang[..., None]).as_matrix()

class Pose:
    """A clip: local quats (n,J,4) + root position (n,3) at 60 fps."""
    def __init__(self, rig, q, root): self.rig, self.q, self.root = rig, np.array(q, float), np.array(root, float)
    def __len__(self): return len(self.q)
    def copy(self): return Pose(self.rig, self.q, self.root)
    def world(self): return self.rig.fk(self.q, self.root)
    def pos(self, n): return self.world()[1][:, self.rig.idx[n]]
    def set_world(self, changes):
        """changes: {bone: world R (n,3,3)}; descendants keep their local rotation unless also listed."""
        r = self.rig; n = len(self); L = Rot.from_quat(self.q.reshape(-1, 4)).as_matrix().reshape(n, -1, 3, 3); R = np.zeros_like(L)
        for j, name in enumerate(r.names):
            p = r.par[j]; PR = R[:, p] if p >= 0 else np.broadcast_to(np.eye(3), (n, 3, 3))
            if name in changes: R[:, j] = changes[name]; L[:, j] = np.swapaxes(PR, 1, 2) @ R[:, j]
            else: R[:, j] = PR @ L[:, j]
        self.q = Rot.from_matrix(L.reshape(-1, 3, 3)).as_quat().reshape(n, -1, 4); return self
    def rotate(self, name, rotvec):
        """Pre-rotate a bone in world space by rotvec (n,3) or (3,) radians; children follow."""
        R, _ = self.world(); rv = np.broadcast_to(rotvec, (len(self), 3))
        return self.set_world({name: Rot.from_rotvec(rv).as_matrix() @ R[:, self.rig.idx[name]]})
    def ik(self, chain, target, pole=None, keep_end=True, end_R=None):
        """Two-bone IK. chain=(upper,lower,end); pole = world direction hint for the middle joint."""
        r = self.rig; R, P = self.world(); a, b, c = (r.idx[x] for x in chain); A, B, C = P[:, a], P[:, b], P[:, c]
        target = np.broadcast_to(target, A.shape); l1 = np.linalg.norm(B - A, axis=1); l2 = np.linalg.norm(C - B, axis=1)
        d = target - A; D = np.linalg.norm(d, axis=1); Dc = np.clip(D, abs(l1 - l2) + 1e-3, (l1 + l2) * .998); u = d / D[:, None]
        pv = (B - (A + C) / 2) if pole is None else np.broadcast_to(np.asarray(pole, float), A.shape)
        pv = pv - (pv * u).sum(1, keepdims=True) * u; pv /= np.maximum(np.linalg.norm(pv, axis=1, keepdims=True), 1e-6)
        x = (l1 ** 2 - l2 ** 2 + Dc ** 2) / (2 * Dc); h = np.sqrt(np.maximum(l1 ** 2 - x ** 2, 0))
        nb = A + u * x[:, None] + pv * h[:, None]; nc = A + u * Dc[:, None]
        Ra = swing(B - A, nb - A) @ R[:, a]
        # carry the swing to the lower bone, then swing it on target
        Rb1 = swing(B - A, nb - A) @ R[:, b]; dirb = np.einsum("nij,nj->ni", swing(B - A, nb - A), C - B)
        Rb = swing(dirb, nc - nb) @ Rb1
        ch = {chain[0]: Ra, chain[1]: Rb}
        if end_R is not None: ch[chain[2]] = np.broadcast_to(end_R, (len(self), 3, 3))
        elif keep_end: ch[chain[2]] = R[:, c]
        return self.set_world(ch)
    def blend(self, other, w, bones=None):
        """Blend toward other with weight w (n,). bones=None also blends root."""
        w = np.broadcast_to(w, (len(self),)); oq = np.broadcast_to(other.q, self.q.shape); o = np.broadcast_to(other.root, self.root.shape)
        for j, nme in enumerate(self.rig.names):
            if bones is not None and nme not in bones: continue
            a, b = self.q[:, j], oq[:, j].copy(); b[(a * b).sum(1) < 0] *= -1
            rel = Rot.from_quat(a).inv() * Rot.from_quat(b)
            self.q[:, j] = (Rot.from_quat(a) * Rot.from_rotvec(rel.as_rotvec() * w[:, None])).as_quat()
        if bones is None: self.root = self.root * (1 - w[:, None]) + o * w[:, None]
        return self
    def sample(self, idx):
        """Resample at fractional frames."""
        idx = np.clip(np.asarray(idx, float), 0, len(self) - 1); i = np.floor(idx).astype(int); k = np.minimum(i + 1, len(self) - 1); f = idx - i
        out = Pose(self.rig, self.q[i], self.root[i]); return out.blend(Pose(self.rig, self.q[k], self.root[k]), f)

ARMS = [s + b for s in ("L ", "R ") for b in ("Clavicle", "UpperArm", "Forearm", "Hand")]
LEG = {s: (s + " Thigh", s + " Calf", s + " Foot") for s in "LR"}
ARM = {s: (s + " UpperArm", s + " Forearm", s + " Hand") for s in "LR"}

def make_fists(rig, q, curl=1.0):
    """Curl finger bones into fists. Bip01 fingers flex about their local Z axis."""
    for s in "LR":
        for f in range(1, 5):
            for suffix, deg in (("", 62), ("1", 88), ("2", 62)):
                j = rig.idx[f"{s} Finger{f}{suffix}"]
                q[..., j, :] = (Rot.from_quat(rig.q[j]) * Rot.from_euler("z", deg * curl, degrees=True)).as_quat()
        for suffix, e in (("", (0, 20, -18)), ("1", (0, 0, -38)), ("2", (0, 0, -55))):
            j = rig.idx[f"{s} Finger0{suffix}"]; m = 1 if s == "L" else -1
            q[..., j, :] = (Rot.from_quat(rig.q[j]) * Rot.from_euler("xyz", [e[0], e[1] * m, -e[2] * curl], degrees=True)).as_quat()
    return q

def retarget(rig, b, s, e, fwd, scale=None):
    """BVH frames [s,e) -> Pose, yawed so horizontal direction fwd becomes +Z, root xz relative to first frame."""
    n = e - s; yaw = np.arctan2(fwd[0], fwd[2]); Y = Rot.from_euler("y", -yaw).as_matrix()
    SR, SP = b.R[s:e], b.P[s:e]; R0, P0 = b.R[0], b.P[0]; i = b.i
    child = {}
    for S, t in (("Left", "L "), ("Right", "R ")):
        child.update({t + "UpperArm": (S + "Arm", S + "ForeArm"), t + "Forearm": (S + "ForeArm", S + "Hand"),
                      t + "Thigh": (S + "UpLeg", S + "Leg"), t + "Calf": (S + "Leg", S + "Foot")})
    nxt = {"UpperArm": "Forearm", "Forearm": "Hand", "Thigh": "Calf", "Calf": "Foot"}
    A = {}
    for bone, (x, y) in child.items():
        td = rig.P0(bone[:2] + nxt[bone[2:]]) - rig.P0(bone); A[bone] = swing(td[None], (P0[i(y)] - P0[i(x)])[None])[0]
    for t in ("L ", "R "): A[t + "Hand"] = A[t + "Forearm"]
    ch = {}
    for bone in SHORT:
        k = i(MAP[bone]); D = Y @ SR[:, k] @ R0[k].T; ch[bone] = D @ A.get(bone, np.eye(3)) @ rig.bindR[rig.idx[bone]]
    ch["Bip01"] = ch["Pelvis"] @ np.linalg.inv(Rot.from_quat(rig.q[rig.idx["Pelvis"]]).as_matrix())
    src_leg = np.linalg.norm(P0[i("LeftUpLeg")] - P0[i("LeftLeg")]) + np.linalg.norm(P0[i("LeftLeg")] - P0[i("LeftFoot")])
    k = scale or rig.leg / src_leg; hip = SP[:, 0] * k; hip = hip @ Y.T; hip[:, [0, 2]] -= hip[0, [0, 2]]
    hip[:, 1] += rig.P0("Pelvis")[1] - rig.P0("L Thigh")[1] - (P0[0, 1] - P0[i("LeftUpLeg"), 1]) * k
    q = np.tile(rig.q, (n, 1, 1)); make_fists(rig, q)
    return Pose(rig, q, hip).set_world(ch)
