"""Muscular geometry. Subdivides the mesh, widens the skeleton and pushes real anatomy (delts, pecs, lats, abs, quads ...) out of the surface.
usage: python sculpt.py base.glb <zaryab|aya|dorian|seoyeon> out.glb detail.npz [face donor.glb]"""
import sys, json, struct, os, numpy as np; from scipy import sparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.spatial.transform import Rotation as Rot
SRC, WHO, OUT, DETAIL = sys.argv[1:5]
# Build sheet: metres of added mass per muscle group. One row per fighter keeps every physique different.
BUILDS = {
    "zaryab": dict(shoulder=.034, arm=.17, fore=.17, neck=.17, delt=.030, bi=.020, tri=.022, brach=.013, trap=.034, pec=.028, lat=.034, back=.020, abs=.0075, obl=.008, waist=-.004, glute=.014, quad=.026, ham=.018, calf=.021, thigh=.10, shin=.06, hand=.07, hip=.0),
    "aya":    dict(shoulder=.020, arm=.13, fore=.13, neck=.09, delt=.019, bi=.013, tri=.013, brach=.009, trap=.018, pec=.006, lat=.021, back=.011, abs=.0060, obl=.006, waist=-.003, glute=.013, quad=.024, ham=.015, calf=.016, thigh=.10, shin=.05, hand=.03, hip=.0),
    "dorian": dict(shoulder=.052, arm=.25, fore=.24, neck=.27, delt=.040, bi=.026, tri=.030, brach=.017, trap=.048, pec=.036, lat=.044, back=.028, abs=.0068, obl=.012, waist=.008, glute=.016, quad=.024, ham=.017, calf=.018, thigh=.12, shin=.07, hand=.14, hip=.0),
    "matteo": dict(shoulder=.038, arm=.18, fore=.20, neck=.15, delt=.031, bi=.021, tri=.023, brach=.015, trap=.032, pec=.028, lat=.040, back=.022, abs=.0078, obl=.006, waist=-.006, glute=.014, quad=.024, ham=.018, calf=.021, thigh=.08, shin=.07, hand=.06, hip=.0),
    "vikram": dict(shoulder=.044, arm=.22, fore=.22, neck=.21, delt=.034, bi=.024, tri=.026, brach=.016, trap=.040, pec=.036, lat=.036, back=.024, abs=.0060, obl=.010, waist=.004, glute=.014, quad=.024, ham=.017, calf=.018, thigh=.12, shin=.08, hand=.10, hip=.0),
    "thiago": dict(shoulder=.030, arm=.14, fore=.13, neck=.12, delt=.033, bi=.022, tri=.022, brach=.012, trap=.026, pec=.024, lat=.034, back=.020, abs=.0092, obl=.006, waist=-.010, glute=.012, quad=.020, ham=.017, calf=.022, thigh=.05, shin=.05, hand=.05, hip=.0),
    "ahmed": dict(shoulder=.086, arm=.40, fore=.40, neck=.36, delt=.064, bi=.052, tri=.056, brach=.034, trap=.060, pec=.058, lat=.080, back=.060, abs=.0190, obl=.028, waist=.026, glute=.026, quad=.034, ham=.036, calf=.030, thigh=.14, shin=.20, hand=.34, hip=.0),
    "camille": dict(shoulder=.014, arm=.07, fore=.07, neck=.03, delt=.017, bi=.009, tri=.010, brach=.006, trap=.010, pec=.003, lat=.014, back=.009, abs=.0050, obl=.003, waist=-.008, glute=.004, quad=.009, ham=.008, calf=.016, thigh=-.03, shin=.04, hand=.01, hip=.0),
    "lin": dict(shoulder=.014, arm=.09, fore=.12, neck=.05, delt=.015, bi=.009, tri=.010, brach=.009, trap=.013, pec=.003, lat=.018, back=.013, abs=.0030, obl=.004, waist=-.003, glute=.006, quad=.012, ham=.010, calf=.016, thigh=.02, shin=.06, hand=.02, hip=.0),
    "nadia": dict(shoulder=.022, arm=.13, fore=.14, neck=.07, delt=.022, bi=.013, tri=.014, brach=.011, trap=.019, pec=.005, lat=.025, back=.015, abs=.0072, obl=.005, waist=-.004, glute=.008, quad=.015, ham=.012, calf=.017, thigh=.04, shin=.06, hand=.04, hip=.0),
    # The four from outside: heavier than anybody. Their sheets are used as written.
    "drakor": dict(shoulder=.084, arm=.52, fore=.46, neck=.52, delt=.056, bi=.040, tri=.042, brach=.028, trap=.066, pec=.064, lat=.082, back=.056, abs=.0150, obl=.024, waist=.014, glute=.022, quad=.034, ham=.032, calf=.026, thigh=.16, shin=.16, hand=.26, hip=.0),
    "vorga": dict(shoulder=.100, arm=.66, fore=.78, neck=.55, delt=.062, bi=.050, tri=.056, brach=.040, trap=.078, pec=.064, lat=.090, back=.070, abs=.0120, obl=.050, waist=.050, glute=.034, quad=.040, ham=.036, calf=.034, thigh=.26, shin=.34, hand=.80, hip=.0),
    "magnar": dict(shoulder=.128, arm=.74, fore=.98, neck=.80, delt=.074, bi=.044, tri=.050, brach=.044, trap=.092, pec=.078, lat=.116, back=.080, abs=.0060, obl=.064, waist=.070, glute=.034, quad=.040, ham=.034, calf=.034, thigh=.36, shin=.62, hand=.95, hip=.0),
    "titan": dict(shoulder=.070, arm=.10, fore=.10, neck=.10, delt=.010, bi=.008, tri=.008, brach=.006, trap=.010, pec=.020, lat=.030, back=.016, abs=.0060, obl=.004, waist=-.004, glute=.010, quad=.012, ham=.010, calf=.010, thigh=.04, shin=.06, hand=.30, hip=.0),
    # The five who came last. An assassin cut from rope, a wall in iron, a champion of the ring, a drowned prince, and something with claws.
    "volt": dict(shoulder=.040, arm=.17, fore=.20, neck=.16, delt=.036, bi=.026, tri=.026, brach=.017, trap=.030, pec=.030, lat=.046, back=.026, abs=.0125, obl=.008, waist=-.014, glute=.014, quad=.026, ham=.020, calf=.026, thigh=.05, shin=.06, hand=.05, hip=.0),
    "iron": dict(shoulder=.112, arm=.60, fore=.70, neck=.70, delt=.064, bi=.044, tri=.048, brach=.036, trap=.080, pec=.070, lat=.100, back=.072, abs=.0010, obl=.024, waist=.026, glute=.034, quad=.052, ham=.044, calf=.044, thigh=.52, shin=.60, hand=.55, hip=.0),
    "star": dict(shoulder=.026, arm=.18, fore=.17, neck=.10, delt=.027, bi=.017, tri=.018, brach=.013, trap=.022, pec=.006, lat=.030, back=.018, abs=.0098, obl=.007, waist=-.004, glute=.016, quad=.029, ham=.021, calf=.024, thigh=.12, shin=.08, hand=.04, hip=.0),
    "rime": dict(shoulder=.070, arm=.40, fore=.38, neck=.36, delt=.050, bi=.036, tri=.038, brach=.024, trap=.052, pec=.052, lat=.070, back=.046, abs=.0135, obl=.018, waist=.008, glute=.020, quad=.032, ham=.028, calf=.026, thigh=.14, shin=.14, hand=.18, hip=.0),
    "beast": dict(shoulder=.104, arm=.62, fore=.80, neck=.86, delt=.068, bi=.054, tri=.058, brach=.044, trap=.100, pec=.068, lat=.110, back=.084, abs=.0130, obl=.030, waist=.018, glute=.034, quad=.044, ham=.042, calf=.034, thigh=.24, shin=.22, hand=.90, hip=.0),
    "seoyeon": dict(shoulder=.012, arm=.08, fore=.09, neck=.05, delt=.014, bi=.008, tri=.009, brach=.006, trap=.011, pec=.003, lat=.014, back=.009, abs=.0066, obl=.004, waist=-.006, glute=.018, quad=.031, ham=.021, calf=.021, thigh=.13, shin=.06, hand=.02, hip=.0),
}
SCALE = dict(dorian=1.045, seoyeon=.985, matteo=1.03, camille=1.03, vikram=1.02, thiago=.985, lin=1.01, nadia=1.035, ahmed=1.12, drakor=1.15, titan=1.20, magnar=1.24, vorga=1.32, volt=1.015, iron=1.23, star=1.015, rime=1.13, beast=1.24).get(WHO, 1.0)
DONOR = sys.argv[5] if len(sys.argv) > 5 else None
B = BUILDS[WHO]
# The sheet above gave everybody the shoulders of a bodybuilder. These factors bring the shoulder girdle and arms back to what a trained fighter really has; only the boss stays larger than life.
EASE = dict(shoulder=.30, delt=.42, trap=.42, lat=.55, back=.75, arm=.45, bi=.60, tri=.55, brach=.75, fore=.60, neck=.65) if WHO in ("aya", "seoyeon", "camille", "lin", "nadia", "star") else dict(shoulder=.66, delt=.66, trap=.78, lat=.90, arm=.92) if WHO == "ahmed" else dict(shoulder=.42, delt=.50, trap=.46, lat=.62, back=.80, pec=.85, arm=.62, bi=.74, tri=.68, brach=.85, fore=.72, neck=.70)
if WHO in ("drakor", "vorga", "magnar", "titan", "iron", "rime", "beast"): EASE = {}
B = {k: v * EASE.get(k, 1) for k, v in B.items()}
d = open(SRC, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; g = json.loads(d[20:20 + n]); bin_ = d[28 + n:]
CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
def acc(i):
    a = g["accessors"][i]; w = NC[a["type"]]
    if "bufferView" not in a: return np.zeros((a["count"], w))
    v = g["bufferViews"][a["bufferView"]]; return np.frombuffer(bin_, CT[a["componentType"]], a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w).astype(np.float64)
N = g["nodes"]; par = {c: i for i, x in enumerate(N) for c in x.get("children", [])}; skin = g["skins"][0]; J = skin["joints"]
def world(i):
    x = N[i]; M = np.eye(4); M[:3, :3] = Rot.from_quat(x.get("rotation", [0, 0, 0, 1])).as_matrix() * np.array(x.get("scale", [1, 1, 1])); M[:3, 3] = x.get("translation", [0, 0, 0]); return world(par[i]) @ M if i in par else M
nm = lambda i: N[i]["name"].replace("Bip01 ", ""); idx = {nm(i): i for i in range(len(N)) if "name" in N[i]}; jn = [nm(i) for i in J]
W0 = np.array([world(i) for i in J]); IBM0 = acc(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
mesh = g["meshes"][0]; targets = mesh["extras"]["targetNames"]; prims = []
for p in mesh["primitives"]:
    A = p["attributes"]; q = dict(mat=g["materials"][p["material"]]["name"], P=acc(A["POSITION"]), N=acc(A["NORMAL"]), UV=acc(A["TEXCOORD_0"]), F=acc(p["indices"]).astype(int).reshape(-1, 3))
    w = np.zeros((len(q["P"]), len(J))); jj, ww = acc(A["JOINTS_0"]).astype(int), acc(A["WEIGHTS_0"])
    for k in range(4): np.add.at(w, (np.arange(len(jj)), jj[:, k]), ww[:, k])
    q["W"] = w / w.sum(1, keepdims=True); q["M"] = np.stack([acc(t["POSITION"]) for t in p["targets"]], 1) if "head" in q["mat"] else None; prims.append(q)
# mesh-space -> world bind pose (metres, facing +Z)
def lbs(P, W, M): T = np.einsum("vj,jab->vab", W, M); return np.einsum("vab,vb->va", T, np.c_[P, np.ones(len(P))])[:, :3]
def lbs_dir(V, W, M): T = np.einsum("vj,jab->vab", W, M[:, :3, :3]); return np.einsum("vab,v...b->v...a", T, V)
for q in prims: M = W0 @ IBM0; q["MP"] = q["P"]; q["P"] = lbs(q["MP"], q["W"], M); q["N"] = lbs_dir(q["N"], q["W"], M); q["M"] = lbs_dir(q["M"], q["W"], M) if q["M"] is not None else None
J0 = {a: W0[k][:3, 3].copy() for k, a in enumerate(jn)}

# ---------- graft another face onto this head. Rocketbox heads share one UV layout, so matching texture points are matching features ----------
j1 = {k: v.copy() for k, v in J0.items()}
FACE_ONLY = WHO in ("seoyeon", "camille", "lin", "nadia", "star")
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def face_weight(uv):
    if FACE_ONLY: return 1 - smooth(np.hypot((uv[:, 0] - .5) / .165, (uv[:, 1] - .305) / .200), .72, 1.0)      # features only, keeps this head's own hair
    if WHO in ("vikram", "vorga", "beast"): return (1 - smooth(uv[:, 1], .40, .52)) * smooth(uv[:, 1], .16, .27) * (1 - smooth(np.abs(uv[:, 0] - .5), .20, .27))      # his donor wears a cap: keep this skull
    return 1 - smooth(uv[:, 1], .40, .52)                                                                     # whole skull, fades out down the neck
def graft(path):
    d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; G = json.loads(d[20:20 + n]); B2 = d[28 + n:]; NN = G["nodes"]; pp = {c: i for i, x in enumerate(NN) for c in x.get("children", [])}; sk = G["skins"][0]
    def ac(i): a = G["accessors"][i]; w = NC[a["type"]]; v = G["bufferViews"][a["bufferView"]]; return np.frombuffer(B2, CT[a["componentType"]], a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w).astype(np.float64)
    def wd(i): x = NN[i]; M = np.eye(4); M[:3, :3] = Rot.from_quat(x.get("rotation", [0, 0, 0, 1])).as_matrix() * np.array(x.get("scale", [1, 1, 1])); M[:3, 3] = x.get("translation", [0, 0, 0]); return wd(pp[i]) @ M if i in pp else M
    WW = np.array([wd(i) for i in sk["joints"]]); names = [NN[i]["name"].replace("Bip01 ", "") for i in sk["joints"]]; M = WW @ ac(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); JD = {a: WW[k][:3, 3] for k, a in enumerate(names)}
    pr = next(p for m in G["meshes"] for p in m["primitives"] if "head" in G["materials"][p["material"]]["name"]); A = pr["attributes"]; P, UV, F = ac(A["POSITION"]), ac(A["TEXCOORD_0"]), ac(pr["indices"]).astype(int).reshape(-1, 3); w = np.zeros((len(P), len(M))); jj, ww = ac(A["JOINTS_0"]).astype(int), ac(A["WEIGHTS_0"])
    for k in range(4): np.add.at(w, (np.arange(len(P)), jj[:, k]), ww[:, k])
    w /= w.sum(1, keepdims=True); tn = next(m for m in G["meshes"] if pr in m["primitives"])["extras"]["targetNames"]; T = np.stack([lbs_dir(ac(pr["targets"][tn.index(t)]["POSITION"]), w, M) for t in targets], 1); al = J0["Head"] - JD["Head"]; P = lbs(P, w, M) + al
    q = next(q for q in prims if "head" in q["mat"]); uv = q["UV"]; main = uv[:, 1] < .66; main &= ~((uv[:, 0] < .16) & (uv[:, 1] > .60) & (q["P"][:, 1] > 1.585));      # low down at that corner of the texture is the side of the neck, not the mouth
    eye = {s: q["W"][:, jn.index(s)] > .5 for s in ("LEye", "REye")}; main &= ~(eye["LEye"] | eye["REye"])
    # exact barycentric lookup of each vertex in the donor's texture layout
    Fm = F[(UV[F][:, :, 1] < .66).all(1) & ~((UV[F][:, :, 0] < .16) & (UV[F][:, :, 1] > .60)).any(1)]; a, b, c = UV[Fm[:, 0]], UV[Fm[:, 1]], UV[Fm[:, 2]]; den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); ok = np.abs(den) > 1e-12; Fm, a, b, c, den = Fm[ok], a[ok], b[ok], c[ok], den[ok]
    D = np.zeros_like(q["P"]); DM = np.zeros_like(q["M"]); W = np.where(main, face_weight(uv), 0); ear = main & ((np.hypot((uv[:, 0] - .24) / .055, (uv[:, 1] - .345) / .095) < 1) | (np.hypot((uv[:, 0] - .76) / .055, (uv[:, 1] - .345) / .095) < 1))
    for i in np.where(main & ~ear & (W > 0))[0]:
        u = uv[i]; l0 = ((b[:, 1] - c[:, 1]) * (u[0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (u[1] - c[:, 1])) / den; l1 = ((c[:, 1] - a[:, 1]) * (u[0] - c[:, 0]) + (a[:, 0] - c[:, 0]) * (u[1] - c[:, 1])) / den; l2 = 1 - l0 - l1; k = np.argmax(np.minimum(np.minimum(l0, l1), l2)); l = np.clip([l0[k], l1[k], l2[k]], 0, 1); l /= l.sum(); D[i] = l @ P[Fm[k]] - q["P"][i]; DM[i] = np.einsum("k,kts->ts", l, T[Fm[k]]) - q["M"][i]
    near = np.where(main & ~ear & (W > .5))[0]
    for i in np.where(ear)[0]: r = np.linalg.norm(q["P"][near] - q["P"][i], axis=1); g_ = np.exp(-(r / .022) ** 2) + 1e-12; D[i] = (g_[:, None] * D[near]).sum(0) / g_.sum()
    lips = main & (np.abs(uv[:, 0] - .5) < .07) & (np.abs(uv[:, 1] - .405) < .03); inner = ~main & ~eye["LEye"] & ~eye["REye"] & (uv[:, 0] < .16) & (q["P"][:, 1] > 1.585); D[inner] = D[lips].mean(0); W[inner] = 1
    for s in eye: D[eye[s]] = JD[s] + al - J0[s]; W[eye[s]] = 1; j1[s] = JD[s] + al
    _, weld = np.unique(np.round(q["P"] * 5000).astype(np.int64), axis=0, return_inverse=True); weld = weld.ravel(); cnt = np.bincount(weld).astype(float)      # texture seams must move as one
    for arr in (D := D * W[:, None], DM := DM * W[:, None, None]):
        acc_ = np.zeros((len(cnt),) + arr.shape[1:]); np.add.at(acc_, weld, arr); arr[:] = (acc_ / cnt.reshape((-1,) + (1,) * (arr.ndim - 1)))[weld]
    q["P"] = q["P"] + D; q["M"] = q["M"] + DM; W = np.minimum(1, W); print(WHO, "face graft: mean move", round(float(np.linalg.norm(D[main & (W > .9)], axis=1).mean() * 1000), 1), "mm, max", round(float(np.linalg.norm(D[main & (W > .9)], axis=1).max() * 1000), 1), "mm")
    # refresh normals across seams, because the head changed shape
    inv = weld; f = q["F"]; fn = np.cross(q["P"][f[:, 1]] - q["P"][f[:, 0]], q["P"][f[:, 2]] - q["P"][f[:, 0]]); an = np.zeros((inv.max() + 1, 3))
    for k in range(3): np.add.at(an, inv[f[:, k]], fn)
    nn = an[inv]; nl = np.linalg.norm(nn, axis=1, keepdims=True); keep = (W > .02)[:, None] & (nl > 1e-14); q["N"] = np.where(keep, nn / np.maximum(nl, 1e-14), q["N"])
if DONOR: graft(DONOR); J0.update({k: j1[k] for k in ("LEye", "REye")})

# ---------- subdivide with curved (Phong) midpoints, so silhouettes become round ----------
def subdivide(q, alpha=.72):
    F, P, Nn = q["F"], q["P"], q["N"] / np.linalg.norm(q["N"], axis=1, keepdims=True); E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel(); a, b = u[:, 0], u[:, 1]; wl = np.unique(np.round(P * 20000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); ge = np.sort(np.stack([wl[a], wl[b]], 1), 1); fe = np.sort(np.concatenate([wl[F[:, [0, 1]]], wl[F[:, [1, 2]]], wl[F[:, [2, 0]]]]), 1); gu, gi, gc = np.unique(fe, axis=0, return_inverse=True, return_counts=True); look = {tuple(x): c for x, c in zip(gu.tolist(), gc.tolist())}; rim = np.array([look.get(tuple(x), 2) == 1 for x in ge.tolist()])
    mid = (P[a] + P[b]) / 2
    proj = lambda i: mid - ((mid - P[i]) * Nn[i]).sum(1, keepdims=True) * Nn[i]; curved = mid * (1 - alpha) + alpha * (proj(a) + proj(b)) / 2; cos = (Nn[a] * Nn[b]).sum(1, keepdims=True); curved = np.where((cos > .2) & ~rim[:, None], curved, mid)
    if q["M"] is not None: hd = J0["Head"]; mouth = np.exp(-(np.linalg.norm((mid - (hd + np.array([0, -.005, .10]))) / np.array([.05, .05, .07]), axis=1)) ** 4); inside = q["UV"][a][:, 1] > .60; keep = np.clip(.55 * (1 - mouth) * ~inside, 0, 1)[:, None]; curved = mid + (curved - mid) * keep
    q["P"] = np.concatenate([P, curved]); q["N"] = np.concatenate([Nn, Nn[a] + Nn[b]])
    for k in ("UV", "W") + (("M",) if q["M"] is not None else ()): q[k] = np.concatenate([q[k], (q[k][a] + q[k][b]) / 2])
    k = len(P); m = inv.reshape(3, -1).T + k; q["F"] = np.concatenate([np.c_[F[:, 0], m[:, 0], m[:, 2]], np.c_[F[:, 1], m[:, 1], m[:, 0]], np.c_[F[:, 2], m[:, 2], m[:, 1]], m])
for q in prims:
    if "opacity" not in q["mat"]: subdivide(q)
    if "body" in q["mat"]:      # a second pass keeps shoulders, elbows and abs round in close-ups; joint weights are blended so bends stay soft
        subdivide(q, .60); q["weld"] = np.unique(np.round(q["P"] * 20000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); w_ = q["weld"]; f_ = w_[q["F"]]; m_ = w_.max() + 1; e_ = np.concatenate([f_[:, [0, 1]], f_[:, [1, 2]], f_[:, [2, 0]], f_[:, [1, 0]], f_[:, [2, 1]], f_[:, [0, 2]]]); e_ = np.unique(e_, axis=0); q["adj"] = sparse.csr_matrix((np.ones(len(e_)), (e_[:, 0], e_[:, 1])), (m_, m_)); q["adj"] = sparse.diags(1 / np.maximum(np.asarray(q["adj"].sum(1)).ravel(), 1)) @ q["adj"]
        q["fine"] = q["W"][:, [k for k, a in enumerate(jn) if "Finger" in a or "Hand" in a or "Toe" in a]].sum(1) > .25; Ww = np.zeros((m_, q["W"].shape[1])); Ww[w_] = q["W"]; lock = np.zeros(m_, bool); lock[w_] |= q["fine"]; uu_, cc_ = np.unique(np.sort(np.concatenate([f_[:, [0, 1]], f_[:, [1, 2]], f_[:, [2, 0]]]), 1), axis=0, return_counts=True); lock[uu_[cc_ == 1].ravel()] = True
        for _ in range(7): Ww = np.where(lock[:, None], Ww, .45 * Ww + .55 * (q["adj"] @ Ww))
        q["W"] = Ww[w_] / Ww[w_].sum(1, keepdims=True)

# ---------- wider shoulder girdle: move joints, then let the skin follow ----------
def shift(root, delta):
    ids = [root]; 
    for a in jn:
        i = idx[a]
        while i in par and nm(i) != root: i = par[i]
        if nm(i) == root: j1[a] = j1[a] + delta
for s, sg in (("L", 1), ("R", -1)): shift(f"{s} UpperArm", np.array([sg * B["shoulder"], B["shoulder"] * .10, 0]))
off = np.array([j1[a] - J0[a] for a in jn])
for q in prims: q["P"] = q["P"] + q["W"] @ off
jt = j1; L2 = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True); G = lambda x, s: np.exp(-(x / s) ** 2)
wsum = lambda q, names: q["W"][:, [k for k, a in enumerate(jn) if a in names]].sum(1)
sm = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
TORSO = ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "L Clavicle", "R Clavicle"]
def anatomy(P, q, detail=False):
    """Returns radial offset field (n,3) for macro muscle, or a fine height map in metres for grooves when detail=True."""
    D = np.zeros_like(P); H = np.zeros(len(P)); x, y, z = P.T; ax = np.abs(x); sh = (jt["L UpperArm"] + jt["R UpperArm"]) / 2; hipy = jt["L Thigh"][1]; T = sh[1] - hipy; v = (y - hipy) / T   # v: 0 hips, 1 shoulder line
    cz = np.interp(v, [-.2, .2, .6, 1.0], [jt["Pelvis"][2], jt["Spine1"][2], jt["Spine2"][2] - .01, jt["Neck"][2]]); hw = sh[1] and abs(jt["L UpperArm"][0]); u = ax / hw
    front = sm(z - cz, -.02, .05); back = 1 - sm(z - cz, -.05, .02); tw = wsum(q, TORSO); arms = {s: wsum(q, [f"{s} UpperArm", f"{s} Forearm"]) for s in "LR"}
    fwd, up, lat = np.array([0, 0, 1.]), np.array([0, 1., 0]), np.c_[np.sign(x), 0 * x, 0 * x]
    # torso
    pec = front * G(u - .47, .36) * G(v - .80, .15) * tw; D += (pec * B["pec"])[:, None] * L2(fwd + .10 * up)
    sternum = front * G(u, .07) * G(v - .80, .16) * tw; D -= (sternum * B["pec"] * .35)[:, None] * fwd
    lt = G(v - .70, .22) * sm(u, .45, .95) * tw; D += (lt * B["lat"])[:, None] * L2(lat + -.35 * fwd)
    D += (back * G(u - .42, .34) * G(v - .78, .26) * tw * B["back"])[:, None] * -fwd; D -= (back * G(u, .08) * G(v - .55, .38) * tw * B["back"] * .45)[:, None] * -fwd
    er = back * G(u - .20, .12) * G(v - .28, .26) * tw; D += (er * B["back"] * .55)[:, None] * -fwd
    ny = jt["Neck"][1]; tr = G((ax - .055) / .075, 1) * G((y - (ny + .015)) / .060, 1) * (1 - .55 * front) * np.clip(tw + wsum(q, ["Head"]) * .0, 0, 1); D += (tr * B["trap"])[:, None] * L2(up + .55 * lat - .30 * fwd)
    ab = front * tw * sm(v, .02, .10) * (1 - sm(v, .60, .68)); rows = np.clip(np.abs(np.sin((v - .10) / .165 * np.pi)), 0, 1) ** .55; D += (ab * G(u - .22, .17) * rows * B["abs"])[:, None] * fwd
    D += (tw * G(u - .72, .22) * G(v - .16, .16) * B["obl"])[:, None] * lat; D += (tw * G(v - .34, .18) * B["waist"])[:, None] * lat
    H += front * tw * (-.0030 * G(u, .035) * sm(v, .0, .08) * (1 - sm(v, .92, .98)) - .0030 * G(u - .43, .05) * sm(v, .05, .12) * (1 - sm(v, .55, .63))); 
    for r in (.10, .265, .43): H -= front * tw * .0026 * G(v - r - .012 * np.cos(u * 6), .020) * (1 - sm(u, .36, .46))
    H -= front * tw * .0042 * G(v - (.655 + .05 * u), .022) * sm(u, .10, .2) * (1 - sm(u, .80, .98)); H -= tw * .0032 * back * G(u, .045) * (1 - sm(v, 1.0, 1.1))
    for k in range(4): H -= tw * .0026 * G(v - (.36 + .075 * k) - (u - .75) * .35, .014) * G(u - .78, .14) * sm(z - cz, -.06, -.0)
    H -= tw * .0030 * front * G(u - (.62 + (1 - v) * .9), .05) * G(v - .03, .09)        # iliac line
    H += .0016 * back * tw * G(u - .5, .2) * np.sin(v * 26 + u * 7) * G(v - .78, .2)
    for s, sg in (("L", 1), ("R", -1)):
        # arms: cylindrical coordinates about each bone. ang 0 = front, 90 = outer/top
        def cyl(a, b):
            A0, A1 = jt[a], jt[b]; axs = A1 - A0; L = np.linalg.norm(axs); axs /= L; r = P - A0; t = r @ axs; rad = r - t[:, None] * axs; e0 = L2(fwd - fwd @ axs * axs); e1 = np.cross(axs, e0) * (1 if s == "L" else -1); e1 = e1 if e1 @ (np.array([sg, .6, 0])) > 0 else -e1
            return t / L, np.degrees(np.arctan2(rad @ e1, rad @ e0)), rad, L2(rad + 1e-9)
        dA = lambda a, c, w: G(((a - c + 180) % 360) - 180, w)
        ua = wsum(q, [f"{s} UpperArm"]); fa = wsum(q, [f"{s} Forearm"]); cl = wsum(q, [f"{s} Clavicle"]); t, a, rad, rd = cyl(f"{s} UpperArm", f"{s} Forearm"); m = np.clip(ua + .85 * cl * sm(t, -.35, -.05) + .4 * fa * (1 - sm(t, .95, 1.15)), 0, 1)
        D += (ua * sm(t, .12, .35) * (1 - sm(t, .85, 1.08)) * B["arm"])[:, None] * rad
        D += (m * sm(t, -.16, .08) * (1 - sm(t, .22, .50)) * (.10 + .90 * dA(a, 84, 78)) * B["delt"])[:, None] * L2(rd + .25 * np.array([sg, .3, 0]))
        D += (m * G(t - .60, .20) * dA(a, -10, 52) * B["bi"])[:, None] * rd; D += (m * G(t - .50, .24) * dA(a, 178, 62) * B["tri"])[:, None] * rd
        H -= m * .0030 * (G(t - (.36 + .10 * np.cos(np.radians(a))), .035) * (dA(a, 60, 85))) ; H -= m * .0026 * sm(t, .38, .5) * (1 - sm(t, .85, .95)) * (dA(a, 62, 9) + dA(a, -70, 9)); H -= m * .002 * dA(a, 160, 9) * G(t - .55, .15)
        t, a, rad, rd = cyl(f"{s} Forearm", f"{s} Hand"); m = np.clip(fa + .4 * ua * sm(t, -.12, .05), 0, 1); D += (m * sm(t, -.1, .12) * (1 - sm(t, .62, 1.0)) * B["fore"])[:, None] * rad; D += (m * G(t - .20, .22) * (.35 + dA(a, 60, 60)) * B["brach"])[:, None] * rd
        H -= m * .0022 * (dA(a, 20, 9) + dA(a, 110, 9)) * G(t - .32, .25)
        if B["hand"]:
            hw_ = wsum(q, [b for b in jn if b.startswith(s) and ("Hand" in b or "Finger" in b)]); D += (hw_ * B["hand"])[:, None] * (P - jt[f"{s} Hand"])
        # legs. ang 90 = outer
        th = wsum(q, [f"{s} Thigh"]); ca = wsum(q, [f"{s} Calf"]); t, a, rad, rd = cyl(f"{s} Thigh", f"{s} Calf"); m = np.clip(th + .35 * ca * (1 - sm(t, .97, 1.12)), 0, 1); inner = dA(a, -90, 45) * (1 - sm(t, .10, .30))   # keep inner thighs from colliding
        D += (th * sm(t, .05, .3) * (1 - sm(t, .85, 1.05)) * B["thigh"] * (1 - .7 * inner))[:, None] * rad; D += (m * G(t - .46, .28) * (dA(a, 25, 62) + .35 * dA(a, 80, 40)) * B["quad"])[:, None] * rd; D += (m * G(t - .80, .12) * dA(a, -38, 28) * B["quad"] * .55)[:, None] * rd; D += (m * G(t - .50, .26) * dA(a, 180, 58) * B["ham"])[:, None] * rd
        gl = np.clip(th + tw, 0, 1) * G(t - .02, .20) * dA(a, 165, 55) * (np.sign(x) == sg); D += (gl * B["glute"])[:, None] * -fwd
        H -= m * .0028 * sm(t, .3, .45) * (1 - sm(t, .84, .92)) * (dA(a, 4, 7) + dA(a, 66, 9)); H -= m * .0028 * G(t - .90, .03) * dA(a, 0, 55)
        t, a, rad, rd = cyl(f"{s} Calf", f"{s} Foot"); m = np.clip(ca + .3 * th * sm(t, -.1, 0), 0, 1); D += (ca * sm(t, .0, .2) * (1 - sm(t, .6, .95)) * B["shin"])[:, None] * rad; D += (m * G(t - .28, .17) * (dA(a, 215, 48) + .8 * dA(a, 145, 40)) * B["calf"])[:, None] * rd
        H -= m * .0024 * dA(a, 180, 9) * G(t - .32, .16)
    # neck
    hdj = jt["Head"]; nk = wsum(q, ["Neck", "Head"]) * sm(y, ny - .02, ny + .03) * (1 - sm(y - .9 * np.minimum(hdj[2] + .02 - z, .05), hdj[1] - .045, hdj[1] + .005)) * (1 - sm(z, hdj[2] + .045, hdj[2] + .085)); c = np.c_[0 * x, y, np.full(len(P), (jt["Neck"][2] + jt["Head"][2]) / 2)]; D += (nk * B["neck"])[:, None] * (P - c)
    return H if detail else D
for q in prims:
    if "opacity" in q["mat"]: continue
    q["R0"] = q["P"].copy(); q["P"] = q["P"] + anatomy(q["P"], q)
for q in prims:      # Taubin smoothing: removes the faceting of the source model without shrinking the muscle
    if "adj" not in q: continue
    w_ = q["weld"]; V = np.zeros((w_.max() + 1, 3)); V[w_] = q["P"]; lock = np.zeros(len(V), bool); lock[w_] |= q["fine"]; edge = np.zeros(len(V)); f_ = w_[q["F"]]; ed_ = np.sort(np.concatenate([f_[:, [0, 1]], f_[:, [1, 2]], f_[:, [2, 0]]]), 1); u_, c_ = np.unique(ed_, axis=0, return_counts=True); lock[u_[c_ == 1].ravel()] = True      # open borders stay put so the neck still meets the head
    for _ in range(9):
        for lam in (.52, -.54): V = np.where(lock[:, None], V, V + lam * (q["adj"] @ V - V))
    q["P"] = V[w_]
if WHO == "ahmed":      # the spine is a shallow valley, not a cut
    q = next(q for q in prims if "body" in q["mat"]); w_ = q["weld"]; V = np.zeros((w_.max() + 1, 3)); V[w_] = q["P"]; Vs = V.copy(); v0 = V.copy()
    for _ in range(70): Vs = .4 * Vs + .6 * (q["adj"] @ Vs)
    k_ = G(V[:, 0], .030) * (V[:, 2] < jt["Spine1"][2]) * sm(V[:, 1], jt["Pelvis"][1] - .02, jt["Pelvis"][1] + .06) * (1 - sm(V[:, 1], jt["Neck"][1] - .06, jt["Neck"][1] - .01)); q["P"] = (V + (Vs - V) * (.80 * k_)[:, None])[w_]
def shoes(top):
    """Turns bare feet into fitted fight shoes: every cross-section is pushed out to its own smooth hull, which also closes the toes."""
    for q in prims:
        if "body" not in q["mat"]: continue
        P = q["P"]
        for s in "LR":
            m = (wsum(q, [f"{s} Foot", f"{s} Toe0"]) + wsum(q, [f"{s} Calf"]) * (P[:, 1] < top + .02) > .5) & (P[:, 1] < top + .02); idv = np.where(m)[0]; V = P[idv].copy(); an = jt[f"{s} Foot"]; tn = jt[f"{s} Toe0"]; low = V[:, 1] < an[1] + .005
            # foot: sections along the sole. ankle and shaft: sections by height
            for part, ax_ in ((low, 2), (~low, 1)):
                K = np.where(part)[0]
                if len(K) < 20: continue
                A = V[K]; h = A[:, ax_]; o = [i for i in range(3) if i != ax_]; bins = np.linspace(h.min(), h.max(), 60); cen = np.stack([np.interp(h, bins, np.convolve(np.pad([(lambda s_: (s_.max() + s_.min()) / 2 if len(s_) else np.nan)(A[np.abs(h - t) < .014][:, k]) for t in bins], 3, "edge"), np.ones(7) / 7, "valid")) for k in o], 1); d = A[:, o] - cen; r = np.linalg.norm(d, axis=1) + 1e-9; th = np.arctan2(d[:, 1], d[:, 0]); R2 = np.zeros(len(K))
                for i in range(len(K)):
                    dt = np.abs((th - th[i] + np.pi) % (2 * np.pi) - np.pi); g_ = np.exp(-(dt / .32) ** 2 - ((h - h[i]) / .013) ** 2); near = g_ > .10; R2[i] = (g_[near] * np.maximum(r[near], np.percentile(r[near], 72))).sum() / g_[near].sum()
                rn = np.maximum(r * .55 + R2 * .45, R2) + .005; A2 = A.copy(); A2[:, o] = cen + d / r[:, None] * rn[:, None]; V[K] = A2
            fade = 1 - sm(P[idv][:, 1], top - .02, top + .01); V[:, 1] = np.maximum(V[:, 1], .001); q["P"][idv] = P[idv] * (1 - fade[:, None]) + V * fade[:, None]
BARE = os.environ.get("BARE")      # write the naked body for tools/wardrobe.py instead of the finished fighter
if BARE: shoes = lambda t: None; PANTS_ON = False
else: PANTS_ON = True
if WHO == "dorian": shoes(.27)
if WHO == "seoyeon": shoes(.13)
if WHO in ("matteo", "vikram", "ahmed", "camille"): shoes(.30)
if WHO in ("lin", "nadia"): shoes(.12)
if WHO == "ahmed" and not BARE:      # heavy boots: the toes are smoothed into one cap, then the whole foot grows outwards and forwards
    for q in prims:
        if "body" not in q["mat"]: continue
        w_ = q["weld"]; n_ = q["adj"].shape[0]; P = q["P"]; cnt = np.bincount(w_, minlength=n_)[:, None]; V = np.stack([np.bincount(w_, P[:, k], n_) for k in range(3)], 1) / cnt; F_ = np.zeros((n_, 1)); cen = np.zeros((n_, 3)); toe = np.zeros((n_, 1))
        for s in "LR":
            f = np.zeros(n_); np.maximum.at(f, w_, wsum(q, [f"{s} Foot", f"{s} Toe0"])); an = jt[f"{s} Foot"]; f = f * (1 - sm(V[:, 1], an[1] - .005, an[1] + .05)); hit = f > .3; cen[hit] = an; F_[:, 0] = np.maximum(F_[:, 0], f); toe[:, 0] = np.maximum(toe[:, 0], f * sm(V[:, 2], jt[f"{s} Toe0"][2] - .035, jt[f"{s} Toe0"][2] + .01))
        top0 = V[:, 1].copy()
        for _ in range(60): V = V + toe * .6 * ((q["adj"] @ V) - V)
        for s in "LR":      # one round cap instead of a row of toes
            j = np.where((toe[:, 0] > .02) & (cen[:, 0] == jt[f"{s} Foot"][0]))[0]; z0 = jt[f"{s} Toe0"][2] - .035; dx = V[j, 0]; xa, xb = np.percentile(dx, [1, 99]); xm, hw = (xa + xb) / 2, (xb - xa) / 2 + .004; h_ = np.percentile(V[j, 1][V[j, 2] < z0 + .02], 97) - .012; zm = V[j, 2].max() - z0; e_ = (V[j] - [xm, .012, z0]) / [hw, max(h_, .03), zm]; e_[:, 1] = np.where(e_[:, 1] < 0, e_[:, 1] * 2.2, e_[:, 1]); rho = (np.abs(e_) ** 2.5).sum(1) ** (1 / 2.5) + 1e-6; tg = [xm, .012, z0] + (V[j] - [xm, .012, z0]) / rho[:, None]; k_ = sm(V[j, 2], z0, z0 + .03)[:, None] * .92; V[j] = V[j] * (1 - k_) + tg * k_
        N_ = L2(np.c_[V[:, 0] - cen[:, 0], (V[:, 1] - .045) * 1.0, (V[:, 2] - np.clip(V[:, 2], cen[:, 2] - .03, cen[:, 2] + .11))] + 1e-9); V = V + F_ * N_ * .020 + F_ * np.c_[0 * top0, 0 * top0, np.clip(V[:, 2] - cen[:, 2], -.05, .3) * .16] + toe * np.c_[0 * top0, sm(V[:, 1], .02, .05) * .010, 0 * top0]; V[:, 1] = np.where(F_[:, 0] > .3, np.maximum(V[:, 1], .001), V[:, 1]); q["P"] = P + (V - np.stack([np.bincount(w_, P[:, k], n_) for k in range(3)], 1) / cnt)[w_]
PANTS = dict(vikram=(.012, .022, .020, .008), thiago=(.040, .030, .017, .006), ahmed=(.014, .036, .060, .026), lin=(.034, .028, .014, .006), nadia=(.014, .026, .014, .006))      # cloth standing off the leg at ankle, shin, thigh, hip
if WHO in PANTS and PANTS_ON:
    for q in prims:
        if "body" not in q["mat"]: continue
        a0, a1, a2, a3 = PANTS[WHO]; x, y, z = q["P"].T; hy = jt["L Thigh"][1]; an = jt["L Foot"][1]; lw = np.clip(wsum(q, ["L Thigh", "R Thigh", "L Calf", "R Calf"]) * 1.4, 0, 1) * sm(y, an - .02, an + .015); lw = np.maximum(lw, wsum(q, ["Pelvis"]) * (1 - sm(y, hy + .02, hy + .10)))
        off = np.interp(y, [an, an + .16, (an + hy) / 2 + .10, hy], [a0, a1, a2, a3]); s_ = np.where(x > 0, 1, -1); kx = np.interp(y, [an, jt["L Calf"][1], hy], [jt["L Foot"][0], jt["L Calf"][0], jt["L Thigh"][0]]) * s_; kz = np.interp(y, [an, jt["L Calf"][1], hy], [jt["L Foot"][2], jt["L Calf"][2], jt["L Thigh"][2]]); rx, rz = x - kx, z - kz; th = np.arctan2(rz, rx * s_); inner = np.clip(-np.cos(th), 0, 1)
        fold = .22 * np.sin(y * 46 + 2.2 * np.sin(th * 2 + y * 9)) * np.exp(-((y - an - .06) / .10) ** 2) + .16 * np.sin(y * 38 + th * 2) * np.exp(-((y - jt["L Calf"][1]) / .09) ** 2) + .14 * np.sin(th * 5 + y * 6) * sm(y, an + .1, an + .3)
        q["P"] = q["P"] + (lw * off * (1 + fold) * (1 - .72 * inner * sm(y, jt["L Calf"][1] - .1, hy)))[:, None] * L2(np.c_[rx, 0 * x, rz] + 1e-9)
if WHO == "vikram":      # alloy right arm: hard plates instead of muscle
    for q in prims:
        if "body" not in q["mat"]: continue
        for a, b, lo, hi in (("R UpperArm", "R Forearm", .10, 1.0), ("R Forearm", "R Hand", .0, .97)):
            A0, A1 = jt[a], jt[b]; ax_ = A1 - A0; Ln = np.linalg.norm(ax_); ax_ = ax_ / Ln; rr = q["P"] - A0; t = rr @ ax_ / Ln; w = wsum(q, [a]) * sm(t, lo, lo + .04); rad = rr - (t * Ln)[:, None] * ax_; d_ = np.linalg.norm(rad, axis=1); plate = (t * (4 if "Upper" in a else 5)) % 1; tgt = np.interp(t, [0, .25, .7, 1], [.072, .074, .066, .058] if "Upper" in a else [.064, .070, .058, .046]) + .006 * (plate > .10) - .006 * (plate <= .10); q["P"] = q["P"] + (np.clip(w, 0, 1) * (tgt - d_))[:, None] * L2(rad + 1e-9) * .85
if PANTS_ON and WHO in ("zaryab", "dorian", "matteo"):   # loose fight shorts: a real cloth layer standing off the thigh
    for q in prims:
        if "body" not in q["mat"]: continue
        UVv = q["UV"][:, 1]; UVu = q["UV"][:, 0]; col = (UVu < .305) | (UVu > .695); s = col * sm(UVv, .036, .046) * (1 - sm(UVv, .232, .238)); flare = np.interp(UVv, [.04, .10, .235], [.004, .014, .030] if WHO == 'zaryab' else ([.007, .022, .046] if WHO == 'dorian' else [.006, .010, .012])); x = q["P"][:, 0]; Lg = np.where(x > 0, jt["L Thigh"][0], jt["R Thigh"][0]); r = q["P"] - np.c_[Lg, q["P"][:, 1], np.full(len(x), jt["L Thigh"][2])]; inn = (np.sign(x) * r[:, 0] < 0) * .75; q["P"] = q["P"] + (s * flare * (1 - inn))[:, None] * L2(np.c_[r[:, 0], 0 * x, r[:, 2]] + 1e-9)

# head and body share an open border at the neck: make every shared point one point again, in place and in bone weights, so no gap opens when the head turns
hq, bq = next(q for q in prims if "head" in q["mat"]), next(q for q in prims if "body" in q["mat"]); from scipy.spatial import cKDTree as KD
dd, ii = KD(bq["R0"]).query(hq["R0"]); m_ = (dd < 3e-3) & (hq["UV"][:, 1] > .40); near = np.where(m_)[0]; print(WHO, "neck border", len(near), "points, widest gap was", round(float(np.linalg.norm(hq["P"][near] - bq["P"][ii[near]], axis=1).max() * 1000), 1), "mm"); mid = bq["P"][ii[near]]; mv = mid - hq["P"][near]; w4 = bq["W"][ii[near]]
if len(near):
    d2, i2 = KD(hq["P"][near]).query(hq["P"]); f2 = np.exp(-(d2 / .03) ** 2)[:, None] * (hq["UV"][:, 1:2] > .40); hq["P"] = hq["P"] + mv[i2] * f2; hq["P"][near] = mid; hq["W"] = hq["W"] * (1 - f2) + w4[i2] * f2; hq["W"][near] = w4
# the body's border has more points than the head's: put the extra ones exactly on the head's border line, or slivers open between them
f_ = bq["weld"][bq["F"]]; e_ = np.sort(np.concatenate([f_[:, [0, 1]], f_[:, [1, 2]], f_[:, [2, 0]]]), 1); u_, c_ = np.unique(e_, axis=0, return_counts=True); onrim = np.zeros(bq["weld"].max() + 1, bool); onrim[u_[c_ == 1].ravel()] = True; hw_ = np.unique(np.round(hq["R0"] * 20000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); isn = np.zeros(len(hq["P"]), bool); isn[near] = True; hf = hq["F"]; he = np.concatenate([hf[:, [0, 1]], hf[:, [1, 2]], hf[:, [2, 0]]]); ku, kc = np.unique(np.sort(hw_[he], 1), axis=0, return_counts=True); lone = {tuple(x) for x in ku[kc == 1].tolist()}; he = np.array([x for x in he if tuple(sorted(hw_[x].tolist())) in lone and hq["R0"][x][:, 1].min() > 1.34 and hq["UV"][x][:, 1].min() > .40]); moved = 0
if len(he):
    A_, B_ = hq["R0"][he[:, 0]], hq["R0"][he[:, 1]]; loose = np.where(onrim[bq["weld"]] & (dd.shape[0] > 0) & (KD(hq["R0"][near]).query(bq["R0"])[0] < .03))[0]
    for i in loose:
        p_ = bq["R0"][i]; t_ = np.clip(((p_ - A_) * (B_ - A_)).sum(1) / np.maximum(((B_ - A_) ** 2).sum(1), 1e-12), 0, 1); q_ = A_ + (B_ - A_) * t_[:, None]; k = np.argmin(((q_ - p_) ** 2).sum(1))
        if np.linalg.norm(q_[k] - p_) < .012: a, b, t = he[k, 0], he[k, 1], t_[k]; bq["P"][i] = hq["P"][a] * (1 - t) + hq["P"][b] * t; bq["W"][i] = hq["W"][a] * (1 - t) + hq["W"][b] * t; moved += 1
    print("left", [np.round(bq["R0"][i], 3).tolist() for i in loose if min(np.linalg.norm(A_ + (B_ - A_) * np.clip(((bq["R0"][i] - A_) * (B_ - A_)).sum(1) / np.maximum(((B_ - A_) ** 2).sum(1), 1e-12), 0, 1)[:, None] - bq["R0"][i], axis=1)) >= .012]); print(WHO, "border points closed", moved, "of", len(loose))
# ---------- a harder face: bone structure pushed out of the head. Metres, measured on the head before it is scaled ----------
FACES = {
    "ahmed": dict(brow=.0052, frown=.0036, cheek=.0052, hollow=.0056, jaw=.0062, chin=.0044, chinw=.0028, nose=.0016, temple=.0020, size=.0),
    "matteo": dict(brow=.0072, frown=.0040, cheek=.0050, hollow=.0030, jaw=.0095, chin=.0062, chinw=.0062, nose=.0022, temple=.0010, size=.085),
}
if WHO in FACES:
    K_ = FACES[WHO]; hq = next(q for q in prims if "head" in q["mat"]); x, y, z = hq["R0"].T; ax = np.abs(x); sg = np.sign(x)[:, None]; hj = [k for k, a in enumerate(jn) if a in ("LEye", "REye")]; skinw = (1 - hq["W"][:, hj].sum(1)) * (hq["UV"][:, 1] < .66) * ~((hq["UV"][:, 0] < .16) & (hq["UV"][:, 1] > .60)); X_, Y_, Z_ = np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.]); E3 = lambda px, py, pz, a, b, c: (np.exp(-((ax - px) / a) ** 2 - ((y - py) / b) ** 2 - ((z - pz) / c) ** 2) * skinw)[:, None]
    M_ = E3(.030, 1.7225, .118, .027, .0095, .035) * (K_["brow"] * Z_ - .0022 * Y_) + E3(.0, 1.717, .130, .013, .013, .03) * (K_["brow"] * .55 * Z_) - E3(.017, 1.719, .125, .013, .011, .03) * K_["frown"] * Y_      # the brow hangs over the eyes, lowest in the middle
    M_ += E3(.058, 1.679, .090, .017, .012, .030) * (K_["cheek"] * (.75 * sg * X_ + .8 * Z_)) - E3(.056, 1.643, .088, .015, .015, .030) * (K_["hollow"] * (.8 * sg * X_ + .6 * Z_)); M_ += E3(.066, 1.618, .045, .022, .022, .036) * (K_["jaw"] * (sg * X_ - .30 * Y_)); M_ += E3(.0, 1.590, .125, .024, .019, .04) * (K_["chin"] * (Z_ - .25 * Y_)) + E3(.027, 1.592, .112, .015, .018, .04) * (K_["chinw"] * sg * X_); M_ += E3(.0, 1.690, .132, .010, .018, .03) * K_["nose"] * Z_ - E3(.066, 1.722, .085, .014, .020, .03) * K_["temple"] * sg * X_
    hq["P"] = hq["P"] + M_
    if K_["size"]:      # a bigger head on the same neck
        hd_ = [a for a in jn if a in ("Head", "LEye", "REye")]; k_ = K_["size"]; piv = j1["Head"] + np.array([0, -.01, .02]); inn_ = (hq["UV"][:, 1] > .60) & (hq["R0"][:, 1] > 1.585); w_ = np.where(inn_, 1.0, smooth(hq["R0"][:, 1] + .55 * (hq["R0"][:, 2] - .02).clip(0, .1), 1.600, 1.660)); w_ = np.where(hq["W"][:, hj].sum(1) > .5, 1, w_)[:, None]; hq["P"] = hq["P"] + (hq["P"] - piv) * k_ * w_; hq["M"] = hq["M"] * (1 + k_ * w_[..., None])
        for a in ("LEye", "REye"): j1[a] = j1[a] + (j1[a] - piv) * k_
# ---------- rebuild smooth normals across UV seams ----------
key = np.round(np.concatenate([q["R0"] for q in prims if "R0" in q]) * 20000).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); acc_n = np.zeros((inv.max() + 1, 3)); o = 0
for q in prims:
    if "R0" not in q: continue
    f = q["F"]; P = q["P"]; fn = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    for k in range(3): np.add.at(acc_n, inv[f[:, k] + o], fn)
    q["o"] = o; o += len(P)
for q in prims:
    if "R0" in q: q["N"] = L2(acc_n[inv[q["o"]:q["o"] + len(q["P"])]] + 1e-12)
    else: q["N"] = L2(q["N"])
if BARE:
    W2 = W0.copy()
    for k, a in enumerate(jn): W2[k][:3, 3] = j1[a] * SCALE
    np.savez_compressed(BARE, scale=SCALE, jn=np.array(jn), jt=np.array([j1[a] for a in jn]), ibm=np.linalg.inv(W2), P=bq["P"], N=bq["N"], R0=bq["R0"], UV=bq["UV"], W=bq["W"], F=bq["F"], weld=bq["weld"], hP=hq["P"], hN=hq["N"], hW=hq["W"], hUV=hq["UV"], hF=hq["F"]); print("bare", len(bq["P"]), len(bq["F"])); sys.exit()
# ---------- new skeleton rest pose ----------
if SCALE != 1:
    for q in prims: q["P"] = q["P"] * SCALE; q["M"] = q["M"] * SCALE if q["M"] is not None else None
    j1 = {k: v * SCALE for k, v in j1.items()}
if WHO == "ahmed":      # lacquer plates: smooth shells cut out of the body surface, so they bend with it and never float
    from armour import fields, spikes, GOLD_UV, STRAP_UV
    q = next(q for q in prims if "body" in q["mat"]); w_ = q["weld"]; m_ = w_.max() + 1; V = np.zeros((m_, 3)); V[w_] = q["P"]; Nv = np.zeros((m_, 3)); Nv[w_] = q["N"]; under = {}
    def bed(n_):
        if n_ in under: return under[n_]
        Vs, Ns = V.copy(), Nv.copy()
        for _ in range(n_): Vs = .4 * Vs + .6 * (q["adj"] @ Vs); Ns = .4 * Ns + .6 * (q["adj"] @ Ns)
        Ns = L2(Ns); lift = up_ = np.maximum(0, ((V - Vs) * Ns).sum(1))
        for _ in range(max(10, n_ // 4)): lift = np.maximum(up_, .5 * lift + .5 * (q["adj"] @ lift))
        under[n_] = (Vs + Ns * lift[:, None])[w_], Ns[w_]; return under[n_]
    def wrapped():      # leather pulled tight round the waist: it bridges every hollow, so use the outline of the hips instead of the skin
        R0, Q = q["R0"], q["P"]; near_ = np.where((np.abs(R0[:, 1] - .985) < .085) & (np.abs(R0[:, 0]) < .30))[0]; c = np.array([0, np.median(Q[near_, 2])]); r = Q[near_][:, [0, 2]] - c; h_ = R0[near_, 1]; dirs = np.linspace(-np.pi, np.pi, 145)[:-1]; D_ = np.c_[np.cos(dirs), np.sin(dirs)]; hs = np.linspace(.90, 1.07, 18); S_ = np.array([(r[np.abs(h_ - k) < .016] @ D_.T).max(0) for k in hs])
        for _ in range(3): S_ = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 1, "edge"), [.25, .5, .25], "valid"), 0, S_)
        ring = np.zeros((m_, 2)); ring[w_] = L2(Q[:, [0, 2]] - c)
        for _ in range(60): ring = L2(.3 * ring + .7 * (q["adj"] @ ring))
        a_ = np.arctan2(ring[w_][:, 1], ring[w_][:, 0]); from scipy.interpolate import RegularGridInterpolator as RG; ext = np.concatenate([S_[:, -1:], S_, S_[:, :1]], 1); st_ = dirs[1] - dirs[0]; gd = np.concatenate([[dirs[0] - st_], dirs, [dirs[-1] + st_]]); hh_ = np.clip(R0[:, 1], hs[0], hs[-1])
        sup_ = RG((hs, gd), ext); rad = np.full(len(Q), 9.0)      # distance to the convex outline along each vertex's own direction
        for t_ in np.linspace(-1.2, 1.2, 49): b_ = (a_ + t_ + np.pi) % (2 * np.pi) - np.pi; rad = np.minimum(rad, sup_(np.c_[hh_, b_]) / np.cos(t_))
        n_ = np.c_[np.cos(a_), 0 * a_, np.sin(a_)]; return np.c_[n_[:, 0] * rad, Q[:, 1], c[1] + n_[:, 2] * rad], n_
    tops = {}; skinp = q["P"]; add = dict(P=[], N=[], UV=[], W=[], F=[]); count = len(q["P"]); F0 = q["F"]
    for name, (f, high, flare, soft) in fields(q["R0"]).items():
        base, Ns = bed(soft) if soft < 100 else wrapped(); fin = np.where(f < -.5, -1.0, f); inside = fin[F0] > 0; use = F0[inside.any(1) & (fin[F0] > -.5).all(1)]; cols = np.c_[base, Ns, q["UV"], q["W"], skinp, fin]; rows, faces, rim, memo = [], [], [], {}
        def vert(i, j=None):
            k = (i, i) if j is None else (min(i, j), max(i, j))
            if k not in memo: a, b = k; t = 0 if a == b else fin[a] / (fin[a] - fin[b]); rows.append(cols[a] * (1 - t) + cols[b] * t); memo[k] = len(rows) - 1
            return memo[k]
        for tri in use:
            poly, cut = [], []
            for e in range(3):
                a, b = int(tri[e]), int(tri[(e + 1) % 3])
                if fin[a] > 0: poly.append(vert(a))
                if (fin[a] > 0) != (fin[b] > 0): v_ = vert(a, b); poly.append(v_); cut.append((v_, fin[a] > 0))
            faces += [(poly[0], poly[i], poly[i + 1]) for i in range(1, len(poly) - 1)]
            if len(cut) == 2: rim.append((cut[0][0], cut[1][0]) if cut[0][1] else (cut[1][0], cut[0][0]))
        R_ = np.array(rows); nu, nw = q["UV"].shape[1], q["W"].shape[1]; b_, n_, uv_, ww_, sk_, ff = R_[:, :3], L2(R_[:, 3:6]), R_[:, 6:6 + nu], R_[:, 6 + nu:6 + nu + nw], R_[:, 6 + nu + nw:9 + nu + nw], R_[:, -1]; ff = np.maximum(ff, 0)
        bev = np.sqrt(np.clip(1 - (1 - np.clip(ff / .007, 0, 1)) ** 2, 0, 1)); out = b_ + n_ * (high - .0035 + .0035 * bev + flare * (1 - sm(ff, .0, .030)) - .0016 * G(ff - .012, .0022))[:, None]; f_ = np.array(faces); fn = np.cross(out[f_[:, 1]] - out[f_[:, 0]], out[f_[:, 2]] - out[f_[:, 0]]); posk = np.unique(np.round(out * 30000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); an_ = np.zeros((posk.max() + 1, 3))
        for k in range(3): np.add.at(an_, posk[f_[:, k]], fn)
        on = L2(an_[posk] + 1e-12); flip = np.sign((on * n_).sum(1).mean()); assert flip > 0, name
        ed = np.array(rim); top = np.unique(ed); inn = {t: k for k, t in enumerate(top)}; low = b_[top] * .35 + (sk_[top] - n_[top] * .002) * .65; r0 = len(out); side = np.zeros((len(top), 3)); e_ = out[ed[:, 1]] - out[ed[:, 0]]; sn = np.cross(e_, n_[ed[:, 0]]); sn = L2(sn)
        for k in range(2): np.add.at(side, [inn[t] for t in ed[:, k]], sn)
        side = L2(side + 1e-9); mid = np.array([out[f_].mean(0).mean(0)]); P_ = np.concatenate([out, out[top], low]); N_ = np.concatenate([on, side, side]); U_ = np.concatenate([uv_, uv_[top], uv_[top]]); Wt = np.concatenate([ww_, ww_[top], ww_[top]]); m1 = len(top); st = []
        for a, b in ed: a1, b1 = r0 + inn[a], r0 + inn[b]; a2, b2 = a1 + m1, b1 + m1; st += [(a1, a2, b1), (b1, a2, b2)]
        st = np.array(st); fc = np.cross(P_[st[:, 1]] - P_[st[:, 0]], P_[st[:, 2]] - P_[st[:, 0]]); st = np.where(((fc * N_[st[:, 0]]).sum(1) < 0)[:, None], st[:, ::-1], st); add["P"].append(P_); add["N"].append(N_); add["UV"].append(U_); add["W"].append(Wt); add["F"].append(np.concatenate([f_, st]) + count); tops[name] = (out, on, ww_, R_[:, 6:6 + nu], None); count += len(P_); print("  plate", name, len(f_) + len(st), "triangles")
    for name, score, rad, hgt in spikes(q["R0"]):      # studs: twelve-sided cones on a small collar, standing on the plate
        i = np.argmin(score); out, on, ww_, uv_, _ = tops[name]; near = np.argsort(np.linalg.norm(out - (q["P"][i] + q["N"][i] * .02), axis=1))[:10]; c = out[near].mean(0); n0 = L2(on[near].mean(0)[None])[0]; w0 = ww_[near[0]]; t1 = L2(np.cross(n0, [0, 1, .1])[None])[0]; t2 = np.cross(n0, t1); a_ = np.arange(12) / 12 * 2 * np.pi; ring = np.cos(a_)[:, None] * t1 + np.sin(a_)[:, None] * t2; k_ = SCALE
        rings = [(1.28, -.004), (1.28, .004), (1.0, .0065), (.62, .0065 + hgt * .40), (.05, .0065 + hgt)]; P_, N_, F_ = [], [], []
        for a, b in zip(rings, rings[1:]):
            o_ = len(P_) * 12; slope = np.array([(b[1] - a[1]), (a[0] - b[0]) * rad]); slope = slope / np.linalg.norm(slope); nn = ring * slope[0] + n0 * slope[1]
            for q_ in (a, b): P_.append(c + (ring * rad * q_[0] + n0 * q_[1]) * k_); N_.append(nn)
            for i_ in range(12): j_ = (i_ + 1) % 12; F_ += [(o_ + i_, o_ + j_, o_ + 12 + i_), (o_ + j_, o_ + 12 + j_, o_ + 12 + i_)]
        P_, N_, F_ = np.concatenate(P_), np.concatenate(N_), np.array(F_); fc = np.cross(P_[F_[:, 1]] - P_[F_[:, 0]], P_[F_[:, 2]] - P_[F_[:, 0]]); F_ = np.where(((fc * N_[F_[:, 0]]).sum(1) < 0)[:, None], F_[:, ::-1], F_)
        U_ = np.zeros((len(P_), q["UV"].shape[1])); sp_ = np.repeat(np.linspace(.006, .024, len(P_) // 12), 12)[:, None]; U_[:, :2] = np.array(GOLD_UV) + np.tile(np.c_[np.cos(a_), np.sin(a_)], (len(P_) // 12, 1)) * sp_; add["P"].append(P_); add["N"].append(N_); add["UV"].append(U_); add["W"].append(np.repeat(w0[None], len(P_), 0)); add["F"].append(F_ + count); count += len(P_)
    def belt_loop():      # one broad belt from the armoured shoulder, over the chest and back, under the other arm. It spans hollows like real leather, and it crosses the seam between head and body, so it is built on its own.
        hq = next(p for p in prims if "head" in p["mat"]); no_arm = [k for k, a in enumerate(jn) if any(t in a for t in ("UpperArm", "Forearm", "Hand", "Finger"))]; hk = hq["R0"][:, 1] < 1.52; A = np.concatenate([q["P"], hq["P"][hk]]) / SCALE; Wa = np.concatenate([q["W"], hq["W"][hk]]); ok = Wa[:, no_arm].sum(1) < .45; A, Wa = A[ok], Wa[ok]
        nrm = L2(np.array([[.66, 1, 0]]))[0]; e1 = np.array([nrm[1], -nrm[0], 0]); e3 = np.array([0, 0, 1.]); off_ = A @ nrm - 1.392 * nrm[1]; slab = np.abs(off_) < .05; c0 = np.array([-.015, 1.392 + .66 * .015, np.median(A[slab][:, 2])]); M_ = 112; ph = np.arange(M_) / M_ * 2 * np.pi; D_ = np.c_[np.cos(ph), np.sin(ph)]; S_ = np.linspace(-.026, .026, 6); rad = []
        for s_ in S_:
            k = np.abs(off_ - s_) < .010; pl = np.c_[(A[k] - c0) @ e1, (A[k] - c0) @ e3]; sup_ = (pl @ D_.T).max(0); r_ = np.full(M_, 9.0)
            for t in range(-26, 27): r_ = np.minimum(r_, np.roll(sup_, -t) / np.cos(t / M_ * 2 * np.pi))
            for _ in range(3): r_ = .25 * np.roll(r_, 1) + .5 * r_ + .25 * np.roll(r_, -1)
            rad.append(r_)
        rad = np.array(rad); rad = rad * .5 + rad.max(0) * .5; bow = np.array([.0045, .008, .009, .009, .008, .0045]); grid = c0 + (rad + bow[:, None])[..., None] * (D_[:, :1] * e1 + D_[:, 1:] * e3)[None] + S_[:, None, None] * nrm; inn_ = grid[[0, -1]] - .016 * (D_[:, :1] * e1 + D_[:, 1:] * e3)[None]; G_ = np.concatenate([inn_[:1], grid[:1], grid, grid[-1:], inn_[1:]]); G_ = np.concatenate([G_, G_[:, :1]], 1); nr, nc = G_.shape[:2]
        du_ = np.gradient(G_, axis=1); du_[:, 0] = du_[:, -1] = (G_[:, 1] - G_[:, -2]); dv_ = np.gradient(G_, axis=0); dv_[0] = dv_[1] = G_[1] - G_[0]; dv_[-1] = dv_[-2] = G_[-1] - G_[-2]; dv_[2] = G_[3] - G_[2]; dv_[-3] = G_[-3] - G_[-4]; Ng = L2(np.cross(du_, dv_).reshape(-1, 3)); outw = np.concatenate([D_, D_[:1]]); ref = (outw[:, :1] * e1 + outw[:, 1:] * e3)[None].repeat(nr, 0).reshape(-1, 3); sg_ = np.sign((Ng.reshape(nr, nc, 3)[4] * ref.reshape(nr, nc, 3)[4]).sum()); Ng = Ng * sg_
        u0, u1, v0, v1 = STRAP_UV; vt = np.array([.01, .02, .02, .2, .4, .6, .8, .98, .98, .99]); t_ = np.arange(nc) / (nc - 1) * 6; UVg = []; Pg, Nn, Fg = [], [], []; Pf, Nf = G_.reshape(nr, nc, 3), Ng.reshape(nr, nc, 3); from scipy.spatial import cKDTree; tr_ = cKDTree(A); cnt = 0
        for i_ in range(6):      # six lengths, each with the whole tile
            j0 = round(i_ * (nc - 1) / 6); j1_ = round((i_ + 1) * (nc - 1) / 6); m_ = j1_ - j0 + 1; Pg.append(Pf[:, j0:j1_ + 1].reshape(-1, 3)); Nn.append(Nf[:, j0:j1_ + 1].reshape(-1, 3)); uu_, vv_ = np.meshgrid(np.linspace(0, 1, m_), vt); UVg.append(np.c_[(u0 + (u1 - u0) * uu_).ravel(), (v0 + (v1 - v0) * vv_).ravel()]); ii = (np.arange(nr - 1)[:, None] * m_ + np.arange(m_ - 1)).ravel() + cnt; Fg.append(np.concatenate([np.c_[ii, ii + 1, ii + m_], np.c_[ii + 1, ii + m_ + 1, ii + m_]])); cnt += nr * m_
        Pg, Nn, UVg, Fg = map(np.concatenate, (Pg, Nn, UVg, Fg)); fc = np.cross(Pg[Fg[:, 1]] - Pg[Fg[:, 0]], Pg[Fg[:, 2]] - Pg[Fg[:, 0]]); Fg = np.where(((fc * Nn[Fg[:, 0]]).sum(1) < 0)[:, None], Fg[:, ::-1], Fg); dd, ni = tr_.query(Pg, k=24); wt = (1 / (dd + .01))[..., None]; Wg = (Wa[ni] * wt).sum(1) / wt.sum(1); return Pg * SCALE, Nn, UVg, Wg, Fg
    P_, N_, uv2, Wt, F_ = belt_loop(); U_ = np.zeros((len(P_), q["UV"].shape[1])); U_[:, :2] = uv2; add["P"].append(P_); add["N"].append(N_); add["UV"].append(U_); add["W"].append(Wt); add["F"].append(F_ + count); count += len(P_); print("  shoulder belt", len(F_), "triangles")
    q["bare"] = dict(R0=q["R0"], UV=q["UV"], W=q["W"], F=q["F"], P=q["P"])
    for k in ("P", "N", "UV", "W", "F"): q[k] = np.concatenate([q[k]] + add[k])
if WHO == "ahmed":      # spiky hair, fixed to the skull
    from locks import locks
    hq = next(q for q in prims if "head" in q["mat"]); P_, N_, U_, F_ = locks(hq["P"], hq["N"], hq["UV"], hq["F"], hq["R0"], SCALE, save=DETAIL.replace("_detail", "_locks"), body=(lambda b: (b["P"], b["N"]))(next(q for q in prims if "body" in q["mat"]))); w_ = np.zeros((len(P_), len(J))); w_[:, jn.index("Head")] = 1; prims.append(dict(mat="m021_opacity", P=P_, N=N_, UV=U_, W=w_, F=F_, M=None))
W1 = W0.copy()
for k, a in enumerate(jn): W1[k][:3, 3] = j1[a]
Wn = {J[k]: W1[k] for k in range(len(J))}
for k, i in enumerate(J):
    if i in par:
        PM = Wn.get(par[i], world(par[i])); L = np.linalg.inv(PM) @ W1[k]; N[i]["translation"] = L[:3, 3].tolist()
IBM = np.linalg.inv(W1)
# ---------- write GLB: vertices in world space, so mesh bind = identity ----------
buf = bytearray(); views, accs = [], []
def put(a, typ, ct="<f4", mm=False, target=None):
    a = np.asarray(a, ct)
    while len(buf) % 4: buf.append(0)
    v = dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes); 
    if target: v["target"] = target
    views.append(v); buf.extend(a.tobytes()); r = dict(bufferView=len(views) - 1, componentType={"<f4": 5126, "<u2": 5123, "<u4": 5125}[ct], count=len(a), type=typ)
    if mm: r.update(min=a.min(0).tolist(), max=a.max(0).tolist())
    accs.append(r); return len(accs) - 1
meshes = []; mats = [dict(name=q["mat"], pbrMetallicRoughness={}) for q in prims]
for k, q in enumerate(prims):
    order = np.argsort(-q["W"], 1)[:, :4]; ww = np.take_along_axis(q["W"], order, 1); ww /= ww.sum(1, keepdims=True)
    p = dict(attributes=dict(POSITION=put(q["P"], "VEC3", mm=True), NORMAL=put(q["N"], "VEC3"), TEXCOORD_0=put(q["UV"], "VEC2"), JOINTS_0=put(order, "VEC4", "<u2"), WEIGHTS_0=put(ww, "VEC4")), indices=put(q["F"].reshape(-1, 1).ravel(), "SCALAR", "<u4"), material=k); me = dict(name=q["mat"], primitives=[p])
    if q["M"] is not None: M = np.where(np.abs(q["M"]) < 2e-5, 0, q["M"]); p["targets"] = [dict(POSITION=put(M[:, t], "VEC3", mm=True)) for t in range(len(targets))]; me["extras"] = dict(targetNames=targets); me["weights"] = [0] * len(targets)
    meshes.append(me)
mn = next(i for i, x in enumerate(N) if "mesh" in x); N[mn].pop("mesh"); skn = N[mn].pop("skin"); root = idx["Bip01"]; extra = []
for k in range(len(meshes)): N.append(dict(name=meshes[k]["name"], mesh=k, skin=skn)); extra.append(len(N) - 1)
g.update(meshes=meshes, materials=mats, accessors=accs, bufferViews=views); g["scenes"][0]["nodes"] = [root] + extra; skin["inverseBindMatrices"] = put(IBM.transpose(0, 2, 1).reshape(-1, 16), "MAT4"); g.pop("textures", 0); g.pop("images", 0)
g["buffers"] = [dict(byteLength=len(buf))]; js = json.dumps(g, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4); buf += b"\0" * (-len(buf) % 4)
open(OUT, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(buf)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(buf), 0x004E4942) + bytes(buf))
# ---------- bake fine muscle grooves to UV space for the normal and colour maps ----------
import cv2
S = 1024
baked = {}
for q in prims:
    if "opacity" in q["mat"]: continue
    q = {**q, **q["bare"]} if "bare" in q else q
    h = anatomy(q["R0"], q, True) if "body" in q["mat"] else np.zeros(len(q["R0"])); Hm = np.zeros((S, S), np.float32); Px = np.zeros((S, S, 3), np.float32); Mk = np.zeros((S, S), np.uint8); uv = q["UV"] % 1 * S
    for f in q["F"]:
        t = uv[f]; x0, y0 = np.floor(t.min(0)).astype(int) - 1; x1, y1 = np.ceil(t.max(0)).astype(int) + 1; x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S - 1), min(y1, S - 1)
        if x1 - x0 > 200 or x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); den = (t[1, 1] - t[2, 1]) * (t[0, 0] - t[2, 0]) + (t[2, 0] - t[1, 0]) * (t[0, 1] - t[2, 1])
        if abs(den) < 1e-9: continue
        a = ((t[1, 1] - t[2, 1]) * (X - t[2, 0]) + (t[2, 0] - t[1, 0]) * (Y - t[2, 1])) / den; b = ((t[2, 1] - t[0, 1]) * (X - t[2, 0]) + (t[0, 0] - t[2, 0]) * (Y - t[2, 1])) / den; c = 1 - a - b; m = (a > -.02) & (b > -.02) & (c > -.02)
        yy, xx = Y[m].astype(int), X[m].astype(int); Hm[yy, xx] = a[m] * h[f[0]] + b[m] * h[f[1]] + c[m] * h[f[2]]; Px[yy, xx] = a[m][:, None] * q["R0"][f[0]] + b[m][:, None] * q["R0"][f[1]] + c[m][:, None] * q["R0"][f[2]]; Mk[yy, xx] = 255
    if "head" in q["mat"]: baked.update(pos_h=Px, mask_h=Mk); continue
    holes = 255 - Mk; Hm = cv2.inpaint((np.clip(Hm / .016 + .5, 0, 1) * 255).astype(np.uint8), cv2.dilate(Mk, np.ones((9, 9))) & holes, 3, cv2.INPAINT_TELEA).astype(np.float32) / 255; baked.update(h=(Hm - .5) * .016, mask=Mk, pos=Px)
np.savez_compressed(DETAIL, **baked)
print(WHO, "triangles", sum(len(q["F"]) for q in prims), "shoulder width", round(2 * j1["L UpperArm"][0], 3), "morphs", len(targets))
