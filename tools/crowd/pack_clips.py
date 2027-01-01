"""Packs the chosen stretch of each movement. usage: python pack_clips.py <npz dir> <out file>"""
import sys, json, gzip, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rig import *
D, O = sys.argv[1:3]
# name: (source, seconds, pictures a second, how the stretch is chosen)
C = {'idle1': ('idle_neutral_03', 11, 7.5, 'still'), 'idle2': ('idle_neutral_05', 12, 7.5, 'still'), 'idle3': ('idle_neutral_08', 13, 7.5, 'any'), 'idle4': ('idle_waiting_01', 13, 7.5, 'any'), 'idle5': ('idle_nervous_01', 11, 7.5, 'any'), 'idle6': ('gestic_listen_neutral_02', 12, 7.5, 'any'),
 'look1': ('idle_look_around_01', 9, 7.5, 'all'), 'look2': ('idle_look_around_02', 9, 7.5, 'all'), 'face': ('idle_touch_face_01', 9, 7.5, 'all'), 'think': ('gestic_thoughtful_01', 10, 7.5, 'all'),
 'talk1': ('gestic_talk_neutral_01', 11, 15, 'busy'), 'talk2': ('gestic_talk_neutral_02', 11, 15, 'busy'), 'talk3': ('gestic_talk_cool', 9, 15, 'busy'), 'talk4': ('gestic_talk_excited_01', 9, 15, 'busy'), 'nod': ('gestic_listen_accept_02', 9, 15, 'all'), 'no': ('gestic_listen_deny_03', 9, 15, 'all'),
 'tense1': ('gestic_listen_nervous_01', 9, 7.5, 'busy'), 'tense2': ('gestic_listen_excited_01', 10, 15, 'busy'), 'cross': ('gestic_listen_angry_01', 9, 7.5, 'any'), 'sad': ('gestic_listen_sad_01', 9, 7.5, 'busy'), 'shrug': ('gestic_shrug_01', 9, 15, 'all'),
 'clap1': ('claphands_01', 7, 15, 'busy'), 'clap2': ('claphands_02', 7, 15, 'busy'), 'cheer1': ('cheer_01', 7, 15, 'busy'), 'cheer2': ('cheer_02', 7, 15, 'busy'), 'cheer3': ('cheer_03', 7, 15, 'all'), 'cheer4': ('cheer_04', 7, 15, 'all'), 'cheer5': ('cheer_05', 7, 15, 'all'), 'laugh': ('gestic_laugh_loud', 6, 15, 'busy'), 'photo': ('take_picture', 9, 15, 'all'), 'walk': ('walk_neutral', 9, 15, 'all')}
blob = b''; head = {'bones': BONES, 'parent': PARENT, 'clips': []}
for g in 'mf':
    for name, (src, sec, rate, how) in C.items():
        z = np.load(f'{D}/{g}_{src}.npz'); q, p, h, f = z['q'], z['p'], z['h'], float(z['fps']); n = len(q); L = min(n, int(sec * f)); sp = np.r_[0, np.abs(np.diff(h[:, 4:6], axis=0)).sum((1, 2))]; c = np.r_[0, np.cumsum(sp)]
        at = 0 if how == 'all' or n <= L else int((np.argmax if how == 'busy' else np.argmin if how == 'still' else lambda a: 0)(c[L:] - c[:-L])); st = int(round(f / rate)); sel = slice(at, at + L, st); q, p, h = q[sel], p[sel], h[sel]
        q = np.stack([q[..., 1], q[..., 3], -q[..., 2], q[..., 0]], -1); q /= np.linalg.norm(q, axis=-1, keepdims=True); q = np.where(q[..., 3:] < 0, -q, q)   # to Y up
        feet = h[:, [0, 1, 2, 3], 2]; rest = z['h'][:, [0, 1, 2, 3], 2].min(0); lift = (feet - rest).min(1).clip(0)   # how far off the ground both feet are
        i16 = np.round(q[..., :3] * 32767).astype('i2'); P = np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1); P -= [P[:, 0].mean(), 0, P[:, 2].mean()]
        if name == 'walk': P[:, [0, 2]] = 0
        m = np.concatenate([P, lift[:, None]], 1).astype('f4'); d = np.diff(i16, axis=0, prepend=np.zeros_like(i16[:1]))   # differences shrink better
        head['clips'].append({'g': g, 'name': name, 'n': len(q), 'rate': rate, 'q': len(blob), 'm': len(blob) + d.size * 2}); blob += np.moveaxis(d, 0, -1).tobytes() + m.tobytes()
head['walk'] = {'m': float(np.load(f'{D}/m_walk_neutral.npz')['p'][[0, -1], 1].ptp() if hasattr(np.ndarray, 'ptp') else np.ptp(np.load(f'{D}/m_walk_neutral.npz')['p'][:, 1])), 'f': float(np.ptp(np.load(f'{D}/f_walk_neutral.npz')['p'][:, 1]))}
h = json.dumps(head, separators=(',', ':')).encode(); h += b' ' * (-(len(h) + 4) % 4); open(O, 'wb').write(gzip.compress(len(h).to_bytes(4, 'little') + h + blob, 9, mtime=0)); print('clips', len(head['clips']), 'raw', len(blob) // 1024, 'packed', os.path.getsize(O) // 1024, 'KB')
