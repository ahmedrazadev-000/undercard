"""Minimal BVH reader with vectorised forward kinematics (Y-up, right-handed)."""
import numpy as np

def _axis(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a)
    m = {"X": [o, z, z, z, c, -s, z, s, c], "Y": [c, z, s, z, o, z, -s, z, c], "Z": [c, -s, z, s, c, z, z, z, o]}[ax]
    return np.stack(m, -1).reshape(a.shape + (3, 3))

class Bvh:
    def __init__(self, path, step=2):
        names, parents, offs, chans, stack = [], [], [], [], []
        it = iter(open(path)); cur = None; end = False
        for line in it:
            t = line.split()
            if not t: continue
            if t[0] in ("ROOT", "JOINT"):
                names.append(t[1]); parents.append(stack[-1] if stack else -1); offs.append(None); chans.append([]); cur = len(names) - 1
            elif t[0] == "End": end = True
            elif t[0] == "{": stack.append(-2 if end else cur)
            elif t[0] == "}":
                stack.pop(); end = False
            elif t[0] == "OFFSET" and not end: offs[cur] = [float(x) for x in t[1:]]
            elif t[0] == "CHANNELS": chans[cur] = t[2:]
            elif t[0] == "Frame": self.dt = float(t[2]); break
        data = np.array([[float(x) for x in l.split()] for l in it if l.strip()])
        self.tpose_and_motion = np.concatenate([data[:1], data[1::step]])
        self.fps = 1 / (self.dt * step)
        d = self.tpose_and_motion; n = len(d); J = len(names); self.names = names; self.parents = parents
        self.R = np.zeros((n, J, 3, 3)); self.P = np.zeros((n, J, 3)); k = 0
        for j in range(J):
            L = np.broadcast_to(np.eye(3), (n, 3, 3)); pos = np.tile(np.array(offs[j]), (n, 1))
            for c in chans[j]:
                v = d[:, k]; k += 1
                if c.endswith("position"): pos[:, "XYZ".index(c[0])] = v
                else: L = L @ _axis(c[0], v)
            p = parents[j]
            if p < 0: self.R[:, j] = L; self.P[:, j] = pos
            else:
                self.R[:, j] = self.R[:, p] @ L
                self.P[:, j] = self.P[:, p] + np.einsum("nij,nj->ni", self.R[:, p], pos)
    def i(self, name): return self.names.index(name)
    def p(self, name): return self.P[:, self.i(name)]
