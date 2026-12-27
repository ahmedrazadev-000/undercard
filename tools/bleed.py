"""Fills everything outside the UV islands from the nearest painted colour, so no dark seam lines show at any distance. usage: python bleed.py <work dir> <fighter ...>"""
import sys, json, struct, numpy as np, cv2, os
W = sys.argv[1]; NC = {"VEC2": 2, "SCALAR": 1}; CT = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
def fill(img, have):
    """Push-pull: average downwards, then fill the gaps on the way back up."""
    lv = [(img.astype(np.float32) * have[..., None], have.astype(np.float32))]
    while lv[-1][0].shape[0] > 4: c, h = lv[-1]; s = (c.shape[1] // 2, c.shape[0] // 2); lv.append((cv2.resize(c, s, interpolation=cv2.INTER_AREA), cv2.resize(h, s, interpolation=cv2.INTER_AREA)))
    cur = lv[-1][0] / np.maximum(lv[-1][1], 1e-5)[..., None]
    for c, h in lv[-2::-1]: up = cv2.resize(cur, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR); k = np.clip(h, 0, 1)[..., None]; cur = np.where(k > .999, c, c + up * (1 - k)) if k.max() <= 1 else c
    return cur
for who in sys.argv[2:]:
    d = open(f"{W}/{who}_body.glb", "rb").read(); n = struct.unpack("<I", d[12:16])[0]; g = json.loads(d[20:20 + n]); b = d[28 + n:]
    def acc(i): a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; w = NC[a["type"]]; return np.frombuffer(b, CT[a["componentType"]], a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w)
    for m in g["meshes"]:
        part = "head" if "head" in m["name"] else "body" if "body" in m["name"] else None
        if not part: continue
        p = m["primitives"][0]; uv = acc(p["attributes"]["TEXCOORD_0"]).astype(float) % 1; F = acc(p["indices"]).reshape(-1, 3).astype(int)
        for suf in ("", "_n", "_orm"):
            fn = f"{W}/tex/{who}_{part}{suf}.png"; im = cv2.imread(fn); S = im.shape[0]; mask = np.zeros((S, S), np.uint8)
            for t in np.round(uv[F] * S * 16).astype(np.int32): cv2.fillConvexPoly(mask, t, 1, cv2.LINE_8, 4)
            if who == "dorian" and part == "head": dark = cv2.imread(f"{W}/tex/{who}_head.png").max(2); dark = cv2.resize(cv2.dilate(((dark < 22) * 255).astype(np.uint8), np.ones((41, 41))), (S, S), interpolation=cv2.INTER_NEAREST) > 0; low = np.zeros((S, S), bool); low[int(S * .60):, int(S * .30):] = True; mask[dark & low & (suf == "")] = 0      # his neck source is unpainted in one corner
            if part == "head" and who in ("matteo", "vikram", "thiago", "ahmed"): y0, y1, x0, x1 = (int(S * k) for k in (.615, .665, .155, .215)); hole = cv2.imread(f"{W}/tex/{who}_head.png").max(2); hole = cv2.resize(cv2.dilate(((hole < 30) * 255).astype(np.uint8), np.ones((9, 9))), (S, S), interpolation=cv2.INTER_NEAREST) > 0; box_ = np.zeros((S, S), bool); box_[y0:y1, x0:x1] = True; mask[hole & box_] = 0      # a black corner beside the mouth texture that the side of the neck reaches into
            mask = cv2.erode(mask, np.ones((3, 3), np.uint8)); mask[cv2.erode(mask, np.ones((3, 3), np.uint8)) == 0] &= 1; out = fill(im, mask); cv2.imwrite(fn, np.clip(out + .5, 0, 255).astype(np.uint8))
    print(who, "seams filled")
