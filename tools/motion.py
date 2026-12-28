"""Reads what dev/motion.mjs wrote: how far each body part really travels, how often it changes direction, and how much of it is trembling (movement faster than about 5 a second)."""
import json, sys, numpy as np; from scipy.ndimage import gaussian_filter1d as g
D = json.load(open(sys.argv[1])); N = ['head', 'chest', 'hips', 'handL', 'handR', 'footL', 'footR']
for who, R in D.items():
    for k, v in R.items():
        a = np.array(v).reshape(len(v), 7, 3) * 1000; body = a - (0 if k in ('idle', 'versus') else g(a[:, 2:3], 12, axis=0, mode='nearest')); hf = body - g(body, 3.2, axis=0, mode='nearest'); tr = np.sqrt((hf[8:-8] ** 2).sum(2).mean(0)); rng = np.ptp(body, axis=0).max(1); vel = np.linalg.norm(np.diff(body, axis=0), axis=2) * 60; acc = np.linalg.norm(np.diff(body, 2, axis=0), axis=2) * 3600 / 1000
        h = body[:, 0] - body[:, 0].mean(0); f = np.abs(np.fft.rfft(h, axis=0)).sum(1); pk = np.argmax(f[1:]) + 1
        print(f"{who:8s}{k:7s} range mm " + ' '.join(f"{n}:{x:4.0f}" for n, x in zip(N, rng)) + "  tremble " + ' '.join(f"{x:4.1f}" for x in tr) + f"  peak speed {vel.max(0)[0]:5.0f} acc {acc.max(0)[0]:4.0f} {acc.max(0)[3]:4.0f}  head {pk*60/len(v):.2f} Hz")
