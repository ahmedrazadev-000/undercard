"""Measures the arms in every clip against real joints. usage: python tools/arm_audit.py <dir with *_body.glb and *_anim.glb> [fighter ...]
fold: how far the elbow bends away from its own hinge (0 is a real elbow). wrist: bend of the hand against the forearm. roll: turn of the hand about the forearm from neutral (people manage about 85). blade: how far the shoulder blade moves."""
import sys, os, glob, json, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rig import *
D = (sys.argv + ['.'])[1]; who = sys.argv[2:] or sorted(os.path.basename(f)[:-9] for f in glob.glob(f'{D}/*_anim.glb')); n_ = lambda v: v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True)); ang = lambda a, b: np.degrees(np.arccos(np.clip((a * b).sum(-1), -1, 1)))
def clips(rig, f):
    g, b = load_glb(f); N = g['nodes']
    for a in g['animations']:
        q = {}; root = None
        for c in a['channels']:
            nm = N[c['target']['node']]['name'].replace('Bip01 ', '').replace('Bip01_', ''); v = accessor(g, b, a['samplers'][c['sampler']]['output'])
            if c['target']['path'] == 'rotation' and nm in rig.idx: q[nm] = v
            elif c['target']['path'] == 'translation' and nm == 'Bip01': root = v
        n = max(len(v) for v in q.values()); Q = np.tile(rig.q, (n, 1, 1))
        for k, v in q.items(): Q[:, rig.idx[k]] = v if len(v) == n else np.repeat(v[:1], n, 0)
        yield a['name'], Q, (root if root is not None and len(root) == n else np.repeat(rig.t[None, 0], n, 0))
def measure(rig, Q, root):
    R, P = rig.fk(Q, root); ix = rig.idx; o = {}
    for s in 'LR':
        U, F, H, K = [ix[f'{s} {b}'] for b in ('UpperArm', 'Forearm', 'Hand', 'Finger2')]; bu, bf, bh = n_(rig.bindP[F] - rig.bindP[U]), n_(rig.bindP[H] - rig.bindP[F]), n_(rig.bindP[K] - rig.bindP[H]); hb = n_(np.cross(bu, bf)); u, f, h = n_(P[:, F] - P[:, U]), n_(P[:, H] - P[:, F]), n_(P[:, K] - P[:, H]); ax = np.cross(u, f); bend = np.degrees(np.arctan2(np.linalg.norm(ax, axis=1), (u * f).sum(1))); hu = R[:, U] @ rig.bindR[U].T @ hb; hf = R[:, F] @ rig.bindR[F].T @ hb
        fold = np.where(bend > 18, ang(n_(ax), hu), 0); lat = R[:, H] @ rig.bindR[H].T @ hb; lat = n_(lat - (lat * f).sum(1, keepdims=True) * f); ref = n_(ax); ref = n_(ref - (ref * f).sum(1, keepdims=True) * f); roll = np.degrees(np.arctan2((np.cross(ref, lat) * f).sum(1), (ref * lat).sum(1))); roll = np.where(bend > 18, roll, 0); wr = ang(f, h) - ang(bf, bh); C = ix[f'{s} Clavicle']; S2 = ix['Spine2']; rel = np.swapaxes(R[:, S2], 1, 2) @ R[:, C]; r0 = rig.bindR[S2].T @ rig.bindR[C]; blade = np.degrees(np.linalg.norm(Rot.from_matrix(rel @ r0.T).as_rotvec(), axis=1))
        el = ang(u, np.broadcast_to([0, -1, 0], u.shape)); o[s] = dict(bend=bend, fold=fold, roll=roll, wrist=wr, blade=blade, el=el)
    return o
if __name__ == '__main__':
    T = []; worst = []
    for w in who:
        rig = Rig(f'{D}/{w}_body.glb'); A = []
        for name, Q, root in clips(rig, f'{D}/{w}_anim.glb'):
            m = measure(rig, Q, root)
            for s in 'LR': A.append([m[s][k] for k in ('bend', 'fold', 'roll', 'wrist', 'blade', 'el')]); worst.append((float(np.percentile(m[s]['fold'], 90)), w, name, s))
        a = np.concatenate([np.array(x) for x in A], 1); T.append(a); p = lambda k, q: np.percentile(np.abs(a[k]), q); print(f"{w:8s} clips {len(A)//2:3d}  fold mean {a[1].mean():5.1f} p95 {p(1,95):5.1f}  over 30: {(a[1]>30).mean()*100:4.1f}%  roll p95 {p(2,95):5.0f} over 90: {(np.abs(a[2])>90).mean()*100:4.1f}%  wrist p95 {p(3,95):4.0f}  blade range {np.ptp(a[4]):4.1f}  bend max {a[0].max():4.0f}")
    a = np.concatenate(T, 1); print('ALL fold mean %.1f, over 30 in %.1f%% of frames; roll over 90 in %.1f%%; shoulder blade moves %.1f' % (a[1].mean(), (a[1] > 30).mean() * 100, (np.abs(a[2]) > 90).mean() * 100, a[4].std())); print('worst', sorted(worst, reverse=True)[:12])
