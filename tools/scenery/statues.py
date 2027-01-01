"""Statues and wrecks of our own, modelled as solids in code (no scans, nobody's design) -> /tmp/stat/<name>.npz, packed by statues.mjs into public/scenery/statue.glb.  python3 tools/scenery/statues.py [name...]"""
import numpy as np, sys
from skimage.measure import marching_cubes
from scipy.ndimage import zoom
V = lambda *a: np.array(a, 'f4')
class Solid:
    """A field of distances on a grid, joined softly."""
    def __init__(s, lo, hi, step): s.lo, s.step = V(*lo), step; n = np.ceil((V(*hi) - s.lo) / step).astype(int) + 1; ax = [s.lo[i] + np.arange(n[i], dtype='f4') * step for i in range(3)]; s.X, s.Y, s.Z = np.meshgrid(*ax, indexing='ij'); s.d = np.full(s.X.shape, 9., 'f4')
    def p(s, mir=False): return (np.abs(s.X) if mir else s.X), s.Y, s.Z
    def add(s, d, k=.02): h = np.clip(.5 + .5 * (s.d - d) / k, 0, 1); s.d = s.d * (1 - h) + d * h - k * h * (1 - h); return s
    def cut(s, d, k=.01): h = np.clip(.5 - .5 * (s.d + d) / k, 0, 1); s.d = s.d * (1 - h) - d * h + k * h * (1 - h); return s
    def cone(s, a, b, ra, rb, k=.02, mir=True, cut=False, flat=None):
        x, y, z = s.p(mir); a, b = V(*a), V(*b); q = b - a; L = q @ q + 1e-9; t = np.clip(((x - a[0]) * q[0] + (y - a[1]) * q[1] + (z - a[2]) * q[2]) / L, 0, 1); dx, dy, dz = x - a[0] - t * q[0], y - a[1] - t * q[1], z - a[2] - t * q[2]
        if flat is not None: dx, dy, dz = dx / flat[0], dy / flat[1], dz / flat[2]
        d = np.sqrt(dx * dx + dy * dy + dz * dz) - (ra + (rb - ra) * t); return s.cut(d, k) if cut else s.add(d, k)
    def ball(s, c, r, k=.02, mir=True, cut=False): x, y, z = s.p(mir); r = V(*(r if hasattr(r, '__len__') else (r,) * 3)); a, b, e = (x - c[0]) / r[0], (y - c[1]) / r[1], (z - c[2]) / r[2]; m = np.sqrt(a * a + b * b + e * e); d = (m - 1) * r.min(); return s.cut(d, k) if cut else s.add(d, k)
    def box(s, c, h, r=.01, k=.01, mir=False, cut=False, rx=0., ry=0., rz=0.):
        x, y, z = s.p(mir); x, y, z = x - c[0], y - c[1], z - c[2]
        if rx: q, w = np.cos(rx), np.sin(rx); y, z = y * q + z * w, -y * w + z * q
        if ry: q, w = np.cos(ry), np.sin(ry); x, z = x * q - z * w, x * w + z * q
        if rz: q, w = np.cos(rz), np.sin(rz); x, y = x * q + y * w, -x * w + y * q
        a, b, e = np.abs(x) - h[0] + r, np.abs(y) - h[1] + r, np.abs(z) - h[2] + r; d = np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2 + np.maximum(e, 0) ** 2) + np.minimum(np.maximum(a, np.maximum(b, e)), 0) - r; return s.cut(d, k) if cut else s.add(d, k)
    def wear(s, amp, seed=1, size=9, chips=0):
        r = np.random.default_rng(seed); n = np.zeros(s.d.shape, 'f4')
        for o in range(3): c = [max(3, int(v * s.step * size * 2 ** o) + 3) for v in s.d.shape]; g = r.random(c).astype('f4'); z = zoom(g, [s.d.shape[i] / c[i] for i in range(3)], order=1)[:s.d.shape[0], :s.d.shape[1], :s.d.shape[2]]; n += (z - .5) * .55 ** o
        s.d += n * amp * 2
        if chips: s.d = np.maximum(s.d, (n - .62) * chips)
        return s
    def mesh(s): d = np.pad(s.d, 1, constant_values=1.); v, f, n, _ = marching_cubes(d, 0., step_size=1); return (v - 1) * s.step + s.lo, f, -n
def face(s, c, h, k=1., crown=0, beard=False, lion=False):
    """A carved, calm face. c: middle of the head, h: its height."""
    f = lambda x, y, z: (c[0] + x * h, c[1] + y * h, c[2] + z * h)
    s.ball(f(0, .05, 0), (.36 * h, .46 * h, .42 * h), .02 * h); s.ball(f(0, -.18, .10), (.27 * h, .30 * h, .29 * h), .10 * h); s.ball(f(.17, -.06, .24), (.12 * h, .12 * h, .11 * h), .08 * h)
    s.cone(f(.07, .10, .375), f(.24, .11, .29), .035 * h, .022 * h, .05 * h)                     # brow
    s.ball(f(.135, .030, .36), (.085 * h, .050 * h, .060 * h), .03 * h, cut=True); s.ball(f(.135, .030, .305), (.072 * h, .046 * h, .060 * h), .012 * h); s.cone(f(.06, .048, .352), f(.21, .050, .318), .011 * h, .010 * h, .012 * h)   # sockets, closed eyes, lids
    s.cone(f(0, .09, .385), f(0, -.085, .455), .026 * h, .046 * h, .03 * h); s.ball(f(.045, -.085, .41), .032 * h, .02 * h)      # nose
    s.cone(f(0, -.180, .400), f(.085, -.176, .362), .020 * h, .010 * h, .018 * h); s.cone(f(0, -.216, .395), f(.070, -.208, .362), .024 * h, .011 * h, .018 * h); s.cone(f(0, -.198, .428), f(.10, -.193, .378), .006 * h, .006 * h, .008 * h, cut=True); s.ball(f(0, -.335, .33), (.085 * h, .07 * h, .07 * h), .05 * h)
    s.ball(f(.345, .0, -.02), (.035 * h, .12 * h, .075 * h), .03 * h); s.cone(f(.35, -.10, .0), f(.35, -.27, .01), .030 * h, .038 * h, .02 * h)   # long ears
    if beard:
        for i in range(5): x = -.16 + i * .08; s.cone((c[0] + x * h, c[1] - .30 * h, c[2] + (.33 - abs(x) * .5) * h), (c[0] + x * .6 * h, c[1] - .72 * h, c[2] + .30 * h), .045 * h, .018 * h, .018 * h, mir=False)
    for i in range(crown):
        y = .30 + i * .17; r = .44 - i * .075; q = np.sqrt((s.X - c[0]) ** 2 + (s.Z - c[2] + .02 * h) ** 2); a = np.arctan2(s.Z - c[2], s.X - c[0]); R = r * h * (1 + .035 * np.cos(a * 14)); d = np.maximum(q - R, np.abs(s.Y - c[1] - y * h) - .062 * h); s.add(d, .02 * h); d2 = np.maximum(q - r * .90 * h, np.abs(s.Y - c[1] - (y + .085) * h) - .05 * h); s.add(d2, .01 * h)
    if crown: s.ball(f(0, .34 + crown * .17, -.02), (.10 * h, .17 * h, .10 * h), .03 * h); s.ball(f(0, .30, .42), (.06 * h, .09 * h, .035 * h), .01 * h)
def folds(s, y0, y1, n, amp, cx=0., cz=0.):
    a = np.arctan2(s.Z - cz, s.X - cx); w = np.clip((y1 - s.Y) / (y1 - y0), 0, 1); s.d += amp * w * np.cos(a * n + np.sin(s.Y * 9) * 1.2) * (s.Y < y1) * (s.Y > y0 - .2)
def guardian():
    s = Solid((-.62, -.02, -.52), (.62, 1.0, .74), .0078)   # seated on a block, hands on the knees
    s.cone((.13, .44, .02), (.17, .415, .40), .098, .084, .03); s.cone((.17, .40, .41), (.175, .10, .44), .078, .060, .02); s.cone((.175, .075, .42), (.185, .05, .62), .055, .042, .03)
    s.ball((0, .48, -.01), (.215, .13, .17), .05); s.cone((0, .50, 0), (0, .74, -.02), .165, .200, .05, flat=(1, 1, .78)); s.ball((.095, .775, .085), (.115, .078, .075), .04); s.cone((0, .84, -.02), (.215, .815, -.02), .075, .088, .04)
    s.cone((.262, .80, -.02), (.315, .585, .055), .070, .056, .03); s.cone((.315, .575, .06), (.205, .475, .355), .054, .040, .02); s.ball((.190, .488, .405), (.052, .026, .070), .02)
    for i in range(4): s.cone((.155 + i * .024, .488, .44), (.155 + i * .024, .462, .495), .0135, .012, .006)
    s.box((0, .385, .02), (.245, .04, .27), .03, .03); s.cone((0, .40, .36), (0, .10, .43), .085, .065, .02, mir=False)
    for i in range(5): s.cone((-.05 + i * .025, .40, .435), (-.05 + i * .025, .08, .495), .008, .010, .006, mir=False, cut=True)
    for y, r in ((.70, .20), (.655, .165)): t = np.sqrt((np.sqrt((s.X / 1.05) ** 2 + ((s.Z - .0) / .82) ** 2) - r) ** 2 + (s.Y - y - .9 * (np.abs(s.X)) ** 1.35) ** 2) - .016; s.add(np.where(s.Z > -.02, t, 9), .008)
    for y in (.69, .655): s.cone((.285 + (.69 - y) * .25, y, .01), (.300 + (.69 - y) * .25, y - .012, .012), .078, .076, .005)
    s.box((0, .20, -.10), (.32, .20, .26), .02, .01); s.box((0, .62, -.34), (.36, .36, .06), .03, .02); s.box((0, .035, .10), (.44, .045, .56), .01, .005)
    for i in range(7): s.box((-.27 + i * .09, .21, .165), (.014, .14, .012), .004, .004, cut=True)
    s.wear(.0042, 3, 9, .0); a = s.mesh(); h = Solid((-.17, .80, -.19), (.17, 1.34, .21), .0036); h.cone((0, .80, -.02), (0, .94, -.01), .085, .072, .03); face(h, (0, 1.015, .0), .215, crown=2, beard=True); h.wear(.0018, 5, 14); return [a, h.mesh()]
def head():
    s = Solid((-.55, -.95, -.55), (.55, 1.05, .62), .0125); face(s, (0, 0, 0), 1., crown=3, beard=True); s.cone((0, -.9, -.05), (0, -.3, -.02), .36, .33, .1); x = s.X * .5 + s.Y * .25 + s.Z * .6; s.cut((s.Y + .62 + .18 * np.sin(s.X * 7) * np.cos(s.Z * 5)), .02); s.wear(.011, 8, 3.2); s.cut(np.abs(s.X * .8 + s.Y * .35 + .18 + .03 * np.sin(s.Y * 11)) - .006, .01); return [s.mesh()]
def bearer():
    s = Solid((-.40, -.02, -.32), (.40, 1.0, .34), .0066)   # a robed woman with a water jar at the shoulder
    s.cone((.0, .06, .0), (0, .50, 0), .185, .125, .03, mir=False, flat=(1, 1, .86)); s.cone((.07, .30, .10), (.085, .06, .155), .07, .09, .05); s.ball((0, .505, .0), (.142, .10, .11), .05); s.cone((0, .55, 0), (0, .70, .005), .100, .118, .04, flat=(1, 1, .74)); s.ball((.050, .735, .056), (.056, .052, .044), .05); s.cone((0, .815, -.01), (.120, .795, -.01), .042, .047, .04)
    folds(s, .0, .50, 15, .0075); s.cone((-.115, .58, .02), (.10, .78, .085), .020, .024, .015, mir=False)
    s.cone((.145, .79, -.01), (.235, .66, .03), .040, .032, .02, mir=False); s.cone((.235, .66, .03), (.215, .84, .055), .030, .022, .02, mir=False); s.ball((.20, .86, .05), (.028, .036, .022), .012, mir=False)
    s.cone((-.145, .79, -.01), (-.205, .62, .045), .040, .032, .02, mir=False); s.cone((-.205, .62, .045), (-.075, .535, .135), .030, .022, .02, mir=False); s.ball((-.05, .535, .145), (.034, .020, .022), .012, mir=False)
    q = np.sqrt((s.X - .165) ** 2 + (s.Z + .01) ** 2); y = (s.Y - .90); R = np.interp(y, [-.075, -.04, .0, .035, .06, .085], [.03, .070, .082, .062, .035, .05]); s.add(np.maximum((q - R) * .8, np.abs(y) - .088), .008)
    s.box((0, .015, 0), (.24, .03, .24), .008, .004); s.wear(.0020, 4, 14); a = s.mesh(); h = Solid((-.11, .80, -.14), (.11, 1.07, .13), .0026); h.cone((0, .78, -.01), (0, .88, .0), .038, .034, .02); face(h, (0, .945, .0), .150); h.ball((0, .972, -.018), (.064, .066, .072), .012); h.ball((0, .955, -.088), (.036, .034, .032), .012); h.cut(h.Y * 0 + 9 - (h.Y < 0) * 20); return [a, h.mesh()]
def lion():
    s = Solid((-.36, -.02, -.46), (.36, 1.06, .50), .0072)   # a sitting lion, curled mane
    s.ball((.10, .20, -.16), (.15, .19, .21), .05); s.cone((0, .26, -.16), (0, .60, .10), .175, .165, .06, mir=False); s.ball((0, .55, .16), (.165, .17, .12), .05); s.cone((.115, .50, .17), (.125, .09, .235), .070, .050, .03); s.ball((.128, .062, .275), (.065, .045, .085), .02); s.ball((.20, .065, .05), (.065, .05, .16), .03)
    for i in range(3): s.cone((.095 + i * .032, .065, .345), (.095 + i * .032, .045, .37), .020, .017, .006)
    s.ball((0, .80, .15), (.145, .145, .16), .04); s.ball((0, .755, .275), (.085, .062, .085), .03); s.ball((0, .700, .262), (.066, .034, .070), .012); s.cone((0, .725, .30), (.062, .735, .285), .010, .010, .008, cut=True); s.ball((0, .790, .350), (.036, .024, .022), .01); s.ball((.062, .842, .270), (.032, .024, .030), .012, cut=True); s.ball((.062, .840, .262), (.022, .019, .022), .006); s.cone((.030, .874, .285), (.105, .880, .235), .016, .014, .014); s.ball((.120, .910, .12), (.040, .055, .030), .015)
    r = np.random.default_rng(5)   # locks of the mane, each a small curl
    for ring, (rad, n, z, y0, sz) in enumerate(((.165, 15, .10, .80, .038), (.205, 17, .03, .775, .044), (.215, 16, -.05, .74, .046), (.185, 13, -.13, .68, .046))):
        for i in range(n):
            a = i / n * 2 * np.pi + ring * .2; x, y = np.cos(a) * rad, y0 + np.sin(a) * rad * 1.02
            if y < y0 - .19 and ring < 1: continue
            s.ball((x, y, z + .01 * np.sin(i * 2.1)), (sz, sz, sz * .8), .010, mir=False); s.ball((x, y, z + sz * .8), sz * .30, .006, mir=False, cut=True)
    s.cone((0, .12, -.34), (.02, .42, -.40), .035, .040, .02, mir=False); s.ball((.02, .47, -.40), (.065, .085, .055), .02, mir=False); s.box((0, .018, .0), (.30, .035, .44), .006, .004); s.wear(.0022, 6, 12); return [s.mesh()]
def car(seed=1, crush=0.):
    s = Solid((-1.02, -.02, -2.35), (1.02, 1.62, 2.35), .022); x, y, z = np.abs(s.X), s.Y, s.Z    # a burnt-out saloon of no make
    roof = .60 * np.exp(-((z + .15) / 1.15) ** 6); top = .86 + .06 * np.cos(z * .7) + roof - crush * np.exp(-((z - .5) / .9) ** 2) * (1 + .6 * s.X); side = .84 - .05 * (z / 2.2) ** 4 - .20 * np.clip((y - .86) / .6, 0, 1) - .03 * np.abs(y - .55); ends = 2.16 + .05 * np.cos(x * 1.4) - .10 * np.abs(y - .5)
    body = np.maximum(np.maximum(y - top, .24 - y), np.maximum(x - side, np.abs(z) - ends)) * .8; s.add(body, .01)
    inner = np.maximum(np.maximum(y - top + .05, .42 - y), np.maximum(x - side + .05, np.abs(z + .12) - 1.18)) * .8; s.cut(inner, .01)
    for a, b in ((-1.02, -.14), (-.06, .78)): s.cut(np.maximum(np.maximum(np.abs(y - 1.14) - .175, np.maximum(a + .08 - z, z - b + .05)) + np.maximum(0, (y - 1.0)) * .35, .3 - x) * .8, .012)
    s.cut(np.maximum(np.maximum(np.abs(y - 1.14) - .17, x - .60), np.abs(np.abs(z + .13) - 1.1) - .45) * .8, .012)
    for zz in (-1.36, 1.38): q = np.sqrt((y - .33) ** 2 + (z - zz) ** 2); s.cut(np.maximum(q - .40, .55 - x) * .9, .02)
    for zz in (-.10, -1.08, .84): s.cut(np.maximum(np.maximum(np.abs(z - zz) - .012, side - .03 - x), np.maximum(.34 - y, y - .90)), .006)
    s.cut(np.maximum(np.maximum(np.abs(y - .63) - .07, np.abs(x - .58) - .17), 2.08 - z), .01); s.cut(np.maximum(np.maximum(np.abs(y - .50) - .11, x - .34), 2.08 - z), .01); s.cut(np.maximum(np.maximum(np.abs(y - .66) - .06, np.abs(x - .62) - .14), 2.08 + z), .01)
    s.box((.38, .52, -.02), (.24, .13, .28), .05, .02, mir=True); s.box((.38, .80, -.26), (.22, .28, .06), .05, .02, mir=True); s.box((0, .55, -.86), (.62, .14, .24), .05, .02); s.box((0, .82, .72), (.68, .12, .10), .04, .03)
    r = np.random.default_rng(seed); dents = np.zeros_like(x)
    for _ in range(16): c = V(r.uniform(-.9, .9), r.uniform(.3, 1.4), r.uniform(-2.1, 2.1)); dents += r.uniform(.02, .07) * np.exp(-((s.X - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) / r.uniform(.03, .12))
    s.d += dents; s.wear(.004, seed + 9, 3)
    a = s.mesh(); out = [a]
    for zz in (-1.36, 1.38):
        for e in (-1, 1):
            w = Solid((e * .74 - .16, -.02, zz - .38), (e * .74 + .16, .70, zz + .38), .016); q = np.sqrt((w.Y - .30) ** 2 + (w.Z - zz) ** 2); ax = np.abs(w.X - e * .74); w.add(np.maximum(q - .255 if seed % 2 and zz < 0 else q - .31, ax - .095) , .03); w.cut(np.maximum(q - .19, .045 - (w.X - e * .74) * e), .02)
            for i in range(5): an = i * 1.2566; w.cone((e * .74 + e * .05, .30, zz), (e * .74 + e * .05, .30 + np.sin(an) * .19, zz + np.cos(an) * .19), .030, .024, .012, mir=False)
            out.append(w.mesh())
    return out
def brute():
    """A rusted press: the machine in the middle of the factory."""
    s = Solid((-1.5, -.02, -1.15), (1.5, 4.3, 1.15), .036); s.box((0, .32, 0), (1.35, .34, .98), .06, .03); s.box((1.02, 1.95, 0), (.24, 1.5, .62), .06, .04, mir=True); s.box((0, 3.52, 0), (1.34, .46, .80), .08, .04); s.box((0, .86, 0), (.68, .24, .56), .04, .02); s.box((0, 2.35, 0), (.62, .16, .50), .04, .02); y = s.Y
    q = np.sqrt(s.X ** 2 + s.Z ** 2); s.add(np.maximum(q - .22, np.abs(y - 2.85) - .45), .02); s.add(np.maximum(q - .40, np.abs(y - 3.0) - .08), .02); s.add(np.maximum(q - .34, np.abs(y - 4.08) - .18), .03)
    f = np.sqrt((y - 3.1) ** 2 + s.Z ** 2); s.add(np.maximum(np.abs(f - .74) - .09, np.abs(s.X - 1.40) - .07), .02); s.add(np.maximum(f - .17, np.abs(s.X - 1.32) - .16), .02)
    for i in range(6): a = i * np.pi / 3; s.cone((1.40, 3.1, 0), (1.40, 3.1 + np.sin(a) * .7, np.cos(a) * .7), .05, .045, .03, mir=False)
    for i in range(6): s.ball((.78 + .48 * (i % 2), .82 + .72 * (i // 2), .63), .045, .01)
    for i in range(7): s.box((0, 3.52, .80), (1.2, .03, .03), .01, .01) if i == 0 else s.ball((-1.2 + i * .30, 3.86, .78), .035, .01, mir=False)
    s.box((0, 3.45, .83), (.5, .16, .05), .02, .01); s.wear(.005, 2, 2.4); return [s.mesh()]
A = dict(guardian=guardian, head=head, bearer=bearer, lion=lion, car_a=lambda: car(1, 0), car_b=lambda: car(2, .34), press=brute)
for n in (sys.argv[1:] or A):
    L = A[n](); v, f, m, o = [], [], [], 0
    for a, b, c in L: v.append(a); f.append(b + o); m.append(c); o += len(a)
    v, f, m = np.concatenate(v).astype('f4'), np.concatenate(f).astype('u4'), np.concatenate(m).astype('f4'); m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9; c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); g = np.einsum('ij,ij->i', c, m[f[:, 0]]).mean()
    if g < 0: f = f[:, ::-1]
    v.tofile(f'/tmp/stat/{n}.v'); f.astype('u4').tofile(f'/tmp/stat/{n}.f'); m.tofile(f'/tmp/stat/{n}.n'); print(n, len(f), 'facing', g > 0, v.min(0).round(2), v.max(0).round(2), flush=True)
