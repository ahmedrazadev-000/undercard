"""Bends a head until it matches a picture. python likeness.py <id> <round>: draws the finished head from the front, finds 478 points on it and on the picture (MediaPipe, free), works out from where the picture was taken, and writes how far every point has to move. people.py applies it."""
import sys, json, subprocess, os; WHO, RND = sys.argv[1], sys.argv[2]; sys.argv = sys.argv[:1]; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(__file__)) + "/.."]
from lib import *; import shutil; from scipy.spatial import cKDTree; L_ = "/home/claude/work/like"; N = 1000; HALF = .125
shutil.copy(f"{W_}/{WHO}_final.glb", f"{W_}/zz_body.glb"); b = Body("zz"); os.remove(f"{W_}/zz_body.glb"); h = b.mesh["head"]; ey = eyes(b, h); mid = h.P[ey].mean(0); Q = h.P - mid; col = cv2.imread(f"{TEX}/{WHO}_head.png"); S = col.shape[0]
def draw():
    img, zb, pos = np.full((N, N, 3), 70, np.float32), np.full((N, N), -9., np.float32), np.zeros((N, N, 3), np.float32); X = (Q[:, 0] / HALF * .5 + .5) * N; Y = (.5 - (Q[:, 1] + .025) / HALF * .5) * N
    for f in h.F:
        x, y = X[f], Y[f]; x0, x1, y0, y1 = int(max(0, x.min())), int(min(N - 1, x.max() + 1)), int(max(0, y.min())), int(min(N - 1, y.max() + 1))
        if x1 <= x0 or y1 <= y0: continue
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d; c = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d; e = 1 - a - c; k = (a >= -1e-4) & (c >= -1e-4) & (e >= -1e-4)
        if not k.any(): continue
        B = np.stack([a[k], c[k], e[k]], 1); P = B @ Q[f]; gy, gx = gy[k], gx[k]; m = P[:, 2] > zb[gy, gx]; gy, gx, P, B = gy[m], gx[m], P[m], B[m]; uv = B @ h.UV[f]; n = np.cross(Q[f[1]] - Q[f[0]], Q[f[2]] - Q[f[0]]); n = n / (np.linalg.norm(n) + 1e-12); nn = B @ h.N[f]; sh = .55 + .5 * np.clip(nn @ np.array([-.25, .35, .9]), 0, 1)
        zb[gy, gx] = P[:, 2]; pos[gy, gx] = P; img[gy, gx] = col[np.clip((uv[:, 1] * S).astype(int), 0, S - 1), np.clip((uv[:, 0] % 1 * S).astype(int), 0, S - 1)] * sh[:, None]
    return img, pos, zb
img, pos, zb = draw(); f_ = f"{L_}/m_{WHO}.png"; cv2.imwrite(f_, img); subprocess.run(["/tmp/mp/v312/bin/python", "/tmp/mp/lm.py", f"{L_}/m_{WHO}.json", f_], capture_output=True); M = np.array(json.load(open(f"{L_}/m_{WHO}.json"))[f_])[:478]; R2 = np.array(json.load(open(f"{L_}/ref.json"))[f"ref_{WHO}.png"])[:478]
ix, iy = np.clip(M[:, 0].astype(int), 0, N - 1), np.clip(M[:, 1].astype(int), 0, N - 1); P3 = pos[iy, ix].copy(); ok = zb[iy, ix] > -5; P3[:, 0] = (M[:, 0] / N - .5) * 2 * HALF; P3[:, 1] = -(M[:, 1] / N - .5) * 2 * HALF - .025
ok[468:] = False      # the irises are only looked at, they do not steer
# from where the picture was taken: turn, size and place that fit best, the edge of the face counting little
wt = np.where(P3[:, 2] > -.035, 1., .15) * ok; from scipy.optimize import least_squares; from scipy.spatial.transform import Rotation as Rot
def proj(v, P): r = Rot.from_rotvec(v[:3]).as_matrix(); q = P @ r.T; return np.c_[q[:, 0] * v[3] + v[4], -q[:, 1] * v[3] + v[5]]
c0 = R2[ok].mean(0); s0 = np.ptp(R2[ok][:, 0]) / np.ptp(P3[ok][:, 0]); fit = least_squares(lambda v: ((proj(v, P3) - R2[:, :2]) * np.sqrt(wt)[:, None]).ravel(), [0, 0, 0, s0, c0[0], c0[1]], x_scale=[.1, .1, .1, s0, 100, 100], loss="soft_l1", f_scale=s0 * .003); v = fit.x; rot = Rot.from_rotvec(v[:3]).as_matrix()
d2 = (R2[:, :2] - proj(v, P3)) / v[3]; D = np.c_[d2[:, 0], -d2[:, 1], np.zeros(478)] @ rot      # back into the head
near = cKDTree(P3[:468, :2]).query(P3[:468, :2] * [-1, 1])[1]; Ds = D[:468].copy(); Ds[:, 0] = (D[:468, 0] - D[near, 0]) / 2; Ds[:, 1] = (D[:468, 1] + D[near, 1]) / 2; Ds[:, 2] = (D[:468, 2] + D[near, 2]) / 2; Ds[:, 2] *= .5
print(WHO, "turn", np.degrees(Rot.from_matrix(rot).as_euler("yxz")).round(1), "off by mm: mean", (np.linalg.norm(d2[ok], axis=1).mean() * 1000).round(2), "worst", (np.linalg.norm(d2[ok], axis=1).max() * 1000).round(1), "symmetric part", (np.linalg.norm(Ds, axis=1).mean() * 1000).round(2))
for nm, i in dict(eye_out=33, eye_in=133, lid_up=159, lid_low=145, brow_in=55, brow_arch=105, brow_out=46, nose_tip=4, nose_wing=129, mouth=61, lip_up=0, lip_low=17, chin=152, jaw=172, cheek=50).items(): print(f"   {nm:10s} {(Ds[i] * 1000).round(1)}", end="")
print(); np.savez(f"{L_}/{WHO}_{RND}.npz", P=P3[:468], D=Ds, ok=ok[:468], pose=v, res=d2[:468], iris=np.array([np.linalg.norm(R2[469:473, :2] - R2[468, :2], axis=1).mean() / v[3], np.linalg.norm(M[469:473, :2] - M[468, :2], axis=1).mean() / N * 2 * HALF]))
