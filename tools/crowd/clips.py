"""Reads library movements and keeps, for the reduced skeleton, how every bone is turned in the world. usage: python clips.py <fbx dir> <out dir> <name ...>"""
import sys, os, bpy, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from rig import *
D, O, names = sys.argv[1], sys.argv[2], sys.argv[3:]
for n in names:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{D}/{n}.max.fbx')
    a = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); s = bpy.context.scene
    f0, f1 = [int(x) for x in a.animation_data.action.frame_range]; fps = s.render.fps; Q, P, H = [], [], []
    for f in range(f0, f1, 2):
        s.frame_set(f); M = a.matrix_world; q = []
        for b in BONES:
            m = M @ a.pose.bones[FULL(b)].matrix; r = m.to_quaternion(); q.append((r.w, r.x, r.y, r.z))
            if b == 'Pelvis': P.append(tuple(m.translation))
        H.append([tuple((M @ a.pose.bones[FULL(b)].matrix).translation) for b in ('L Foot', 'L Toe0', 'R Foot', 'R Toe0', 'L Hand', 'R Hand', 'Head')]); Q.append(q)
    np.savez(f'{O}/{n}.npz', q=np.array(Q, 'f4'), p=np.array(P, 'f4'), h=np.array(H, 'f4'), fps=fps / 2)
    h = np.array(H); v = np.abs(np.diff(h[:, 4:6], axis=0)).sum((1, 2)) * fps / 2
    print('CLIP', n, 'sec', round(len(Q) * 2 / fps, 1), 'handspeed', round(float(v.mean()), 2), 'handmax', round(float(h[:, 4:6, 2].max()), 2), 'foot', h[:, :4, 2].min().round(3), h[:, :4, 2].max().round(2), 'travel', np.ptp(np.array(P), axis=0).round(2), flush=True)
