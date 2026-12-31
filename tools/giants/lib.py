"""Shared by the four giants: reads a sculpted body, rasterises it in texture space, and writes it back with new meshes and pictures."""
import json, struct, os, sys, ctypes, subprocess, numpy as np, cv2; from scipy.spatial import cKDTree; from scipy import sparse
H = os.path.dirname(os.path.abspath(__file__)); W_ = "/home/claude/work"; TEX = os.environ.get("TEX", f"{W_}/tex"); FIT = os.environ.get("FIT", ""); SO = "/tmp/raster.so"
if not os.path.exists(SO): subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", f"{H}/../wardrobe/raster.c", "-o", SO], check=True)
LIB = ctypes.CDLL(SO); from numpy.ctypeslib import ndpointer as ND
LIB.raster.argtypes = [ND(np.float32, flags="C"), ND(np.float32, flags="C"), ND(np.int32, flags="C"), ctypes.c_int, ctypes.c_int, ctypes.c_int, ND(np.float32, flags="C"), ND(np.uint8, flags="C")]
def raster(uv, ch, F, S): K = ch.shape[1]; o = np.zeros((S, S, K), np.float32); m = np.zeros((S, S), np.uint8); LIB.raster(np.ascontiguousarray(uv, np.float32), np.ascontiguousarray(ch, np.float32), np.ascontiguousarray(F, np.int32), len(F), K, S, o, m); return o, m
CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
L2 = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12); sm = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1)); G = lambda x, s: np.exp(-(x / s) ** 2)
blur = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
def hexc(h): return np.array([int(h[i:i + 2], 16) for i in (5, 3, 1)], np.float32) / 255      # blue, green, red, as the pictures are written
class Mesh:
    def __init__(s, name, P, N, UV, W, F, M=None, sway=None): s.name, s.P, s.N, s.UV, s.W, s.F, s.M, s.sway = name, np.asarray(P, float), N, UV, W, np.asarray(F, int), M, sway; s.weld = None
    def welded(s, prec=20000):
        """Points on both sides of a texture cut are one point."""
        s.weld = np.unique(np.round(s.P * prec).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); s.nw = s.weld.max() + 1; s.first = np.zeros(s.nw, int); s.first[s.weld] = np.arange(len(s.P)); f = s.weld[s.F]; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); A = sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (s.nw, s.nw)); A.data[:] = 1; d = np.asarray(A.sum(1)).ravel(); s.adj = sparse.diags(1 / np.maximum(d, 1)) @ A
        ed = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, c = np.unique(ed, axis=0, return_counts=True); s.rim = np.zeros(s.nw, bool); s.rim[u[c == 1].ravel()] = True; return s
    def normals(s):
        k = np.unique(np.round(s.P * 20000).astype(np.int64), axis=0, return_inverse=True)[1].ravel() if s.weld is None else s.weld; a = np.zeros((k.max() + 1, 3)); n = np.cross(s.P[s.F[:, 1]] - s.P[s.F[:, 0]], s.P[s.F[:, 2]] - s.P[s.F[:, 0]])
        for i in range(3): np.add.at(a, k[s.F[:, i]], n)
        s.N = L2(a[k]); return s.N
    def smooth(s, V, n, k=.5):
        for _ in range(n): V = V + k * (s.adj @ V - V)
        return V
class Body:
    def __init__(s, who):
        s.who = who; d = open(f"{W_}/{who}_body.glb", "rb").read(); n = struct.unpack("<I", d[12:16])[0]; s.g = g = json.loads(d[20:20 + n]); s.bin = d[28 + n:]; N = g["nodes"]; sk = g["skins"][0]; s.jn = [N[i]["name"].replace("Bip01 ", "") for i in sk["joints"]]; s.ibm = s.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); s.J = {a: np.linalg.inv(m)[:3, 3] for a, m in zip(s.jn, s.ibm)}; s.targets = next(m["extras"]["targetNames"] for m in g["meshes"] if "extras" in m); s.mesh = {}
        for m in g["meshes"]:
            p = m["primitives"][0]; A = p["attributes"]; kind = "head" if "head" in m["name"] else "body" if "body" in m["name"] else "hair"; w = np.zeros((g["accessors"][A["POSITION"]]["count"], len(s.jn))); jj, ww = s.acc(A["JOINTS_0"]).astype(int), s.acc(A["WEIGHTS_0"])
            for k in range(4): np.add.at(w, (np.arange(len(jj)), jj[:, k]), ww[:, k])
            s.mesh[kind] = Mesh(kind, s.acc(A["POSITION"]), s.acc(A["NORMAL"]), s.acc(A["TEXCOORD_0"]), w / w.sum(1, keepdims=True), s.acc(p["indices"]).reshape(-1, 3), np.stack([s.acc(t["POSITION"]) for t in p["targets"]], 1) if "targets" in p else None)
        s.k = s.J["Head"][1] / 1.655      # how much larger than the man the measures were taken on
    def acc(s, i):
        a = s.g["accessors"][i]; w = NC[a["type"]]; v = s.g["bufferViews"][a["bufferView"]]; return np.frombuffer(s.bin, CT[a["componentType"]], a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w).astype(np.float64)
    def wsum(s, m, names): return m.W[:, [k for k, a in enumerate(s.jn) if a in names]].sum(1)
    def bone(s, n, name): o = np.zeros((n, len(s.jn))); o[:, s.jn.index(name)] = 1; return o
    def write(s, path=None):
        g = json.loads(json.dumps(s.g)); buf, views, accs = bytearray(), [], []
        def put(a, typ, ct="<f4", mm=False):
            a = np.ascontiguousarray(a, ct)
            while len(buf) % 4: buf.append(0)
            views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes)); buf.extend(a.tobytes()); r = dict(bufferView=len(views) - 1, componentType={"<f4": 5126, "<u2": 5123, "<u4": 5125}[ct], count=len(a), type=typ)
            if mm: r.update(min=a.min(0).tolist(), max=a.max(0).tolist())
            accs.append(r); return len(accs) - 1
        meshes, mats = [], []
        for k, m in enumerate(s.mesh.values()):
            o = np.argsort(-m.W, 1)[:, :4]; w = np.take_along_axis(m.W, o, 1); w = w / w.sum(1, keepdims=True); at = dict(POSITION=put(m.P, "VEC3", mm=True), NORMAL=put(m.N, "VEC3"), TEXCOORD_0=put(m.UV, "VEC2"), JOINTS_0=put(o, "VEC4", "<u2"), WEIGHTS_0=put(w, "VEC4"))
            if m.sway is not None: at["TEXCOORD_1"] = put(m.sway, "VEC2")
            p = dict(attributes=at, indices=put(m.F.reshape(-1), "SCALAR", "<u4"), material=k); me = dict(name=m.name, primitives=[p])
            if m.M is not None: M = np.where(np.abs(m.M) < 2e-5, 0, m.M); p["targets"] = [dict(POSITION=put(M[:, t], "VEC3", mm=True)) for t in range(len(s.targets))]; me["extras"] = dict(targetNames=s.targets); me["weights"] = [0] * len(s.targets)
            meshes.append(me); mats.append(dict(name=m.name, pbrMetallicRoughness={}))
        N = [x for x in g["nodes"] if "mesh" not in x]; assert all("mesh" not in x for x in g["nodes"][:len(N)]); root = next(i for i, x in enumerate(N) if x["name"] == "Bip01")
        for k in range(len(meshes)): N.append(dict(name=meshes[k]["name"], mesh=k, skin=0))
        sk = g["skins"][0]; sk["inverseBindMatrices"] = put(s.ibm.transpose(0, 2, 1).reshape(-1, 16), "MAT4"); g["skins"] = [sk]; g.update(nodes=N, meshes=meshes, materials=mats, accessors=accs, bufferViews=views); g["scenes"][0]["nodes"] = [root] + list(range(len(N) - len(meshes), len(N))); g["buffers"] = [dict(byteLength=len(buf))]; js = json.dumps(g, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4); buf += b"\0" * (-len(buf) % 4)
        path = path or (f"{W_}/fit/{s.who}-{FIT}.glb" if FIT else f"{W_}/{s.who}_final.glb"); open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(buf)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(buf), 0x004E4942) + bytes(buf)); print(s.who, {m.name: len(m.F) for m in s.mesh.values()}, "height", round(max(m.P[:, 1].max() for m in s.mesh.values()), 2))
# ---------- pictures ----------
def fill(img, have):
    """Fills everything outside the islands from the nearest colour, so that no seam shows at any distance."""
    if img.ndim == 2: return fill(img[..., None], have)[..., 0]
    lv = [(img.astype(np.float32) * have[..., None], have.astype(np.float32))]
    while lv[-1][0].shape[0] > 4: c, h = lv[-1]; z = (c.shape[1] // 2, c.shape[0] // 2); q = cv2.resize(c, z, interpolation=cv2.INTER_AREA); lv.append((q.reshape(z[1], z[0], -1), cv2.resize(h, z, interpolation=cv2.INTER_AREA)))
    cur = lv[-1][0] / np.maximum(lv[-1][1], 1e-5)[..., None]
    for c, h in lv[-2::-1]: up = cv2.resize(cur, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR).reshape(c.shape); k = np.clip(h, 0, 1)[..., None]; cur = c + up * (1 - k)
    return cur
def save(name, img, size=None):
    if size and size != img.shape[0]: img = cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f"{TEX}/{name}.png", (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8))
def normal_of(Hm, Pm, have, base=None, lim=1.4):
    """Height in metres to a normal map, measured on the real surface."""
    Pm = fill(Pm, have); Hm = fill(Hm, have); du = np.linalg.norm(np.gradient(Pm, axis=1), axis=2) + 1.5e-4; dv = np.linalg.norm(np.gradient(Pm, axis=0), axis=2) + 1.5e-4; du, dv = np.minimum(blur(du, 2), .006), np.minimum(blur(dv, 2), .006); gx = np.clip(np.gradient(Hm, axis=1) / du, -lim, lim); gy = np.clip(np.gradient(Hm, axis=0) / dv, -lim, lim); e = blur((cv2.erode(have.astype(np.uint8), np.ones((3, 3))) > 0).astype(np.float32), 1); n = np.stack([np.ones_like(gx), gy * e, -gx * e], -1)
    if base is not None: n[..., 1:] += base[..., 1:] / np.maximum(base[..., :1], .2)
    return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
def orm(rough, metal=None, skin=None): z = np.zeros_like(rough); return np.dstack([z if metal is None else metal, rough, z if skin is None else skin])
_r = np.random.default_rng(5); _P = np.stack([_r.permutation(256) for _ in range(1)]).ravel(); _P = np.r_[_P, _P, _P]; _V = _r.uniform(-1, 1, 256)
def noise(p, f=1.0, seed=0):
    """Smooth noise in space, -1..1."""
    p = np.asarray(p, np.float64) * f + seed * 17.31; i = np.floor(p).astype(int); u = p - i; u = u * u * (3 - 2 * u); i = i & 255; o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + _V[_P[_P[_P[(i[..., 0] + a) & 255] + ((i[..., 1] + b) & 255)] + ((i[..., 2] + c) & 255)]] * (u[..., 0] if a else 1 - u[..., 0]) * (u[..., 1] if b else 1 - u[..., 1]) * (u[..., 2] if c else 1 - u[..., 2])
    return o
def fbm(p, f, n=4, seed=0, ridge=False):
    o, a, t = 0, 1., 0.
    for k in range(n): v = noise(p, f * 2 ** k, seed + k); o = o + a * (1 - 2 * np.abs(v) if ridge else v); t += a; a *= .5
    return o / t
def cells(p, S_, k=3):
    """For each point: its cell, and the distance to the border with the next one."""
    d, i = cKDTree(S_).query(p, k=k); a, b = S_[i[:, 0]], S_[i[:, 1]]; e = np.abs(((p - (a + b) / 2) * L2(b - a)).sum(1))
    if k > 2: c = S_[i[:, 2]]; e = np.minimum(e, np.abs(((p - (a + c) / 2) * L2(c - a)).sum(1)))
    return i[:, 0], e
def scatter(P, r, seed=1):
    """Points spread evenly over a surface; r: spacing at every point."""
    o = np.random.default_rng(seed).permutation(len(P)); out, rr = [], []; r = np.broadcast_to(r, len(P))
    for i in o:
        if out and (np.linalg.norm(np.array(out) - P[i], axis=1) < (np.array(rr) + r[i]) / 2).any(): continue
        out.append(P[i]); rr.append(r[i])
    return np.array(out)
# ---------- heads ----------
def push(head, body, moves, scale):
    """Bone structure: each move is (x, y, z, width, height, depth, (outwards, up, forwards)) in metres on the man the head was measured on. Both sides alike."""
    P = head.P / scale; ax, sg = np.abs(P[:, 0]), np.sign(P[:, 0]); hj = [body.jn.index("LEye"), body.jn.index("REye")]; eye = head.W[:, hj].sum(1) > .5; inner = ((head.UV[:, 1] > .60) & (P[:, 1] > 1.585)); k = (~eye & ~inner).astype(float); D = np.zeros_like(P)
    for x, y, z, a, b, c, (o, u, f) in moves: e = np.exp(-((ax - x) / a) ** 2 - ((P[:, 1] - y) / b) ** 2 - ((P[:, 2] - z) / c) ** 2) * k; D += e[:, None] * np.c_[o * sg, np.full(len(P), u), np.full(len(P), f)]
    head.P = head.P + D * scale; return D
def grow_head(head, body, k, scale, wide=1.0):
    """A bigger head on the same neck."""
    P = head.P / scale; piv = body.J["Head"] / scale + [0, -.01, .02]; inn = (head.UV[:, 1] > .60) & (P[:, 1] > 1.585); w = np.where(inn, 1., sm(P[:, 1] + .55 * np.clip(P[:, 2] - .02, 0, .1), 1.600, 1.660)); hj = [body.jn.index("LEye"), body.jn.index("REye")]; w = np.where(head.W[:, hj].sum(1) > .5, 1, w)[:, None]; f = np.array([k * wide, k, k]); head.P = head.P + (P - piv) * f * w * scale; head.M = head.M * (1 + k * w[:, None])
    for a in ("LEye", "REye"):
        j = body.jn.index(a); new = body.J[a] + (body.J[a] - piv * scale) * f; M = np.linalg.inv(body.ibm[j]); 
        d = new - body.J[a]; M[:3, 3] = new; body.ibm[j] = np.linalg.inv(M); body.J[a] = new; n = next(x for x in body.g["nodes"] if x.get("name") == "Bip01 " + a); par = next(x for x in body.g["nodes"] if body.g["nodes"].index(n) in x.get("children", [])); pj = body.jn.index(par["name"].replace("Bip01 ", "")); R = np.linalg.inv(body.ibm[pj]); s_ = np.linalg.norm(R[:3, 0]); n["translation"] = (np.array(n["translation"]) + np.linalg.inv(R[:3, :3]) @ d).tolist()
def union(a, b):
    """Head and body as one surface, so that whatever is done to one meets the other at the neck."""
    m = Mesh("all", np.concatenate([a.P, b.P]), np.concatenate([a.N, b.N]), np.concatenate([a.UV, b.UV]), np.concatenate([a.W, b.W]), np.concatenate([a.F, b.F + len(a.P)])); return m.welded(8000)
def split(m, a, b): n = len(a.P); a.P, b.P, a.N, b.N = m.P[:n].copy(), m.P[n:].copy(), m.N[:n].copy(), m.N[n:].copy()
def seal(a, b):
    """The body's edge at the neck has more points than the head's. Notes between which two points of the head each of them lies, so they can be put back on that line after everything has moved."""
    f = a.weld_ = np.unique(np.round(a.P * 8000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); w = f[a.F]; e = np.concatenate([a.F[:, [0, 1]], a.F[:, [1, 2]], a.F[:, [2, 0]]]); k = np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), 1); u, inv, c = np.unique(k, axis=0, return_inverse=True, return_counts=True); e = e[c[inv.ravel()] == 1]; A, B = a.P[e[:, 0]], a.P[e[:, 1]]; near = np.where(cKDTree(np.concatenate([A, B])).query(b.P)[0] < .05)[0]; out = []
    for i in near:
        t = np.clip(((b.P[i] - A) * (B - A)).sum(1) / np.maximum(((B - A) ** 2).sum(1), 1e-12), 0, 1); d = np.linalg.norm(A + (B - A) * t[:, None] - b.P[i], axis=1); j = np.argmin(d)
        if d[j] < .0025: out.append((i, e[j, 0], e[j, 1], t[j]))
    print("neck points", len(out)); return out
def close(a, b, L):
    for i, p, q, t in L: b.P[i] = a.P[p] * (1 - t) + a.P[q] * t; b.N[i] = L2(a.N[p] * (1 - t) + a.N[q] * t); b.W[i] = a.W[p] * (1 - t) + a.W[q] * t
def pull(h, b, face):
    """Freezes an expression into the face at rest."""
    for n, k in face.items(): h.P = h.P + h.M[:, b.targets.index(n)] * k
def eyes(b, h): return h.W[:, [b.jn.index("LEye"), b.jn.index("REye")]].sum(1) > .5
def sphere(n=2):
    t = (1 + 5 ** .5) / 2; V = [np.array(v, float) for v in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]; F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]; V = [v / np.linalg.norm(v) for v in V]
    for _ in range(n):
        memo, G_ = {}, []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in memo: v = V[a] + V[b]; V.append(v / np.linalg.norm(v)); memo[k] = len(V) - 1
            return memo[k]
        for a, b, c in F: x, y, z = mid(a, b), mid(b, c), mid(c, a); G_ += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        F = G_
    return np.array(V), np.array(F)
def worn(b, path):
    """The clothed body and the loose pieces the wardrobe made."""
    path += FIT; d = open(path + ".glb", "rb").read(); n = struct.unpack("<I", d[12:16])[0]; g = json.loads(d[20:20 + n]); o = Body.__new__(Body); o.g, o.bin = g, d[28 + n:]; jn = [g["nodes"][i]["name"].replace("Bip01 ", "") for i in g["skins"][0]["joints"]]; ix = [b.jn.index(a) for a in jn]
    for m in g["meshes"]:
        p = m["primitives"][0]; A = p["attributes"]; P = o.acc(A["POSITION"]); w = np.zeros((len(P), len(b.jn))); jj, ww = o.acc(A["JOINTS_0"]).astype(int), o.acc(A["WEIGHTS_0"])
        for k in range(4): np.add.at(w, (np.arange(len(jj)), np.array(ix)[jj[:, k]]), ww[:, k])
        b.mesh[m["name"]] = Mesh(m["name"], P, o.acc(A["NORMAL"]), o.acc(A["TEXCOORD_0"]), w, o.acc(p["indices"]).reshape(-1, 3), None, o.acc(A["TEXCOORD_1"]) if "TEXCOORD_1" in A else np.zeros((len(P), 2)))
    for n in ("body", "gear"):
        for suf in ("", "_n", "_orm"): f = f"{path}_{n}{suf}.png"; os.path.exists(f) and cv2.imwrite(f"{TEX}/{b.who}_{n}{suf}.png", cv2.imread(f))
def clothed(b):
    """Where this costume covers him: there he has no fur and no feathers."""
    m = b.mesh["body"]; o = rd(f"{b.who}_body_orm"); S = o.shape[0]; u = np.clip((m.UV % 1 * S).astype(int), 0, S - 1); on = o[u[:, 1], u[:, 0], 2] < .5; t = cKDTree(m.P); b.under = lambda p: (lambda d, i: d.min() < (.28 if p[1] < b.J["Neck"][1] + .09 else .05) and on[i].mean() > .5)(*t.query(p, k=5))
rd = lambda n: cv2.imread(f"{TEX}/{n}.png").astype(np.float32) / 255
def head_space(h, sc, S=2048, P=None):
    """Where every texel of the head lies, in metres on the man the head was measured on."""
    px, mk = raster(h.UV % 1, (h.P if P is None else P) / sc, h.F, S); return px, mk > 0
def slash(p, a, b, w):
    a, b = np.array(a, np.float32), np.array(b, np.float32); d = b - a; t = np.clip(((p - a) * d).sum(-1) / (d @ d), 0, 1); r_ = np.linalg.norm(p - a - t[..., None] * d + (.0012 * np.sin(t * 27))[..., None], axis=-1); return np.clip(1 - r_ / (w * (.2 + 1.6 * np.sqrt(np.clip(t * (1 - t), 0, 1)))), 0, 1)
def veins(p, f=1., seed=0):
    """Branching lines under the skin, 0..1, thick ones and thin ones."""
    w = p + .02 * np.stack([noise(p, 14, seed + 1), noise(p, 14, seed + 2), noise(p, 14, seed + 3)], -1); a = np.abs(noise(w * [1, .55, 1], 9 * f, seed + 4)); c = np.abs(noise(w * [1, .6, 1], 21 * f, seed + 5)); return np.maximum(np.clip(1 - a / .035, 0, 1), .7 * np.clip(1 - c / .055, 0, 1) * np.clip(1 - a / .35, 0, 1))
