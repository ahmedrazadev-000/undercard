"""Turns a library person into a spectator: two levels of detail on the reduced skeleton, one picture, cloth that can be recoloured.
usage: python people.py <library dir> <out dir> <id ...>"""
import sys, os, json, gzip, io, glob, bpy, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rig import *
D, O, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
# skin: how the library's skin is darkened; cloth: which part may be recoloured, and by what rule
CAST = {
 'm02': ('Male_Adult_02', (.80, .70, .61), 'upper'), 'm04': ('Male_Adult_04', None, None), 'm05': ('Male_Adult_05', (.80, .69, .58), 'vest'), 'm07': ('Male_Adult_07', (.92, .86, .80), 'upper'),
 'm08': ('Male_Adult_08', (.78, .67, .57), 'upper'), 'm10': ('Male_Adult_10', None, 'upper'), 'm12': ('Male_Adult_12', None, None), 'm14': ('Male_Adult_14', (.76, .65, .54), 'upper'),
 'm15': ('Male_Adult_15', (.95, .90, .86), 'all'), 'm17': ('Male_Adult_17', None, None), 'm18': ('Male_Adult_18', None, 'upper'),
 'f06': ('Female_Adult_06', (.86, .78, .70), 'dress'), 'f07': ('Female_Adult_07', None, 'upper'), 'f08': ('Female_Adult_08', None, 'upper'), 'f09': ('Female_Adult_09', (.82, .72, .62), 'upper'), 'f14': ('Female_Adult_14', None, 'upper')}
W, Hh = 1024, 768; REG = {'body': (0, 0, 512, 512), 'head': (512, 0, 512, 512), 'opacity': (0, 512, 512, 256)}
def group(name):
    """The reduced bone that takes over this one's vertices."""
    n = name.replace('Bip01 ', '')
    if n in BONES: return BONES.index(n)
    for s in 'LR':
        if n.startswith(s + ' Finger0'): return BONES.index(s + ' Hand')
        if n.startswith(s + ' Finger'): return BONES.index(f'{s} Finger2{"1" if len(n) > 9 else ""}')
    if n in ('MBottomLip', 'MTongue', 'LMouthBottom', 'RMouthBottom'): return BONES.index('MJaw')
    return BONES.index('Head') if 'Bip01' in name else 0
def octa(n):
    n = n / np.maximum(1e-9, np.abs(n).sum(1, keepdims=True)); x, y, z = n.T; fx = np.where(z < 0, (1 - np.abs(y)) * np.where(x >= 0, 1, -1), x); fy = np.where(z < 0, (1 - np.abs(x)) * np.where(y >= 0, 1, -1), y); return np.round(np.stack([fx, fy], 1) * 127).astype('i1')
for pid in ids:
    lib, skin, cloth = CAST[pid]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{D}/{lib}/{lib}.fbx')
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); me = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices)); M = arm.matrix_world
    if me.data.shape_keys: me.shape_key_clear()
    bq, bp = [], []
    for b in BONES: m = M @ arm.data.bones[FULL(b)].matrix_local; q = m.to_quaternion(); bq.append((q.x, q.z, -q.y, q.w)); t = m.translation; bp.append((t.x, t.z, -t.y))
    for m in list(me.modifiers): me.modifiers.remove(m)
    vgi = {g.index: group(g.name) for g in me.vertex_groups}
    def read(ob):
        d = ob.data; d.calc_loop_triangles(); mw = ob.matrix_world; n3 = mw.to_3x3().inverted().transposed(); uv = d.uv_layers.active.data; nor = d.corner_normals; part = []
        for s in d.materials: part.append('head' if 'head' in s.name else 'opacity' if 'opacity' in s.name else 'body')
        gi = {g.index: group(g.name) for g in ob.vertex_groups if g.name != 'keep'}; P, N, U, J, Wt, I, K = [], [], [], [], [], [], {}; tp = []
        sk = []
        for v in d.vertices:
            w = {}
            for g in v.groups:
                if g.group in gi and g.weight > 0: w[gi[g.group]] = w.get(gi[g.group], 0) + g.weight
            top = sorted(w.items(), key=lambda x: -x[1])[:3] or [(0, 1)]; s = sum(x[1] for x in top); top += [(0, 0)] * (3 - len(top)); sk.append(([x[0] for x in top], [x[1] / s for x in top]))
        for t in d.loop_triangles:
            pt = part[t.material_index]; tp.append(pt)
            for l in t.loops:
                vi = d.loops[l].vertex_index; u = uv[l].uv; n = (n3 @ nor[l].vector).normalized(); k = (vi, pt, round(u.x, 4), round(u.y, 4), round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if k not in K:
                    K[k] = len(P); c = mw @ d.vertices[vi].co; P.append((c.x, c.z, -c.y)); N.append((n.x, n.z, -n.y)); x0, y0, w_, h_ = REG[pt]; uu, vv = u.x % 1 if not 0 <= u.x <= 1 else u.x, u.y % 1 if not 0 <= u.y <= 1 else u.y; U.append(((x0 + 1 + uu * (w_ - 2)) / W, (y0 + 1 + (1 - vv) * (h_ - 2)) / Hh)); J.append(sk[vi][0]); Wt.append(sk[vi][1])
                I.append(K[k])
        return [np.array(x, t) for x, t in ((P, 'f4'), (N, 'f4'), (U, 'f4'), (J, 'u1'), (Wt, 'f4'), (I, 'u4'))] + [tp]
    full = read(me); nt = len(full[5]) // 3
    # heads and hands keep more of their shape than trousers do
    kg = me.vertex_groups.new(name='keep'); HAND = {BONES.index(x) for s in 'LR' for x in (s + ' Hand', s + ' Finger2', s + ' Finger21')}; HEAD = {4, 5, 6}
    for v in me.data.vertices:
        s = {}
        for g in v.groups: s[vgi.get(g.group, 0)] = s.get(vgi.get(g.group, 0), 0) + g.weight
        b = max(s, key=s.get) if s else 0; kg.add([v.index], .35 if b in HEAD else .5 if b in HAND else 1, 'REPLACE')
    lods = []
    for want in (4200, 1500):
        o = me.copy(); o.data = me.data.copy(); bpy.context.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = want / nt; m.vertex_group = 'keep'; m.vertex_group_factor = .8 if want > 2000 else .45; bpy.ops.object.modifier_apply(modifier='d'); lods.append(read(o))
    # the picture
    tx = {k: glob.glob(f'{D}/{lib}/*_{k}_color.tga') for k in REG}; im = {k: np.asarray(Image.open(v[0]).convert('RGBA').resize(REG[k][2:], Image.LANCZOS), 'f4') / 255 for k, v in tx.items() if v}
    P, N, U, J, Wt, I, tp = full; dom = J[np.arange(len(J)), Wt.argmax(1)]; tri = I.reshape(-1, 3); px = U * [W, Hh]
    def raster(test):
        a = Image.new('L', (W, Hh)); d = ImageDraw.Draw(a)
        for t in tri:
            if test(dom[t]): d.polygon([tuple(px[i]) for i in t], fill=255, outline=255)
        return np.asarray(a.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1)), 'f4') / 255
    A = np.zeros((Hh, W, 4), 'f4'); A[..., 3] = 1
    for k, a in im.items(): x, y, w, h = REG[k]; A[y:y + h, x:x + w] = a if k == 'opacity' else np.dstack([a[..., :3], np.ones((h, w))])
    hands = raster(lambda b: sum(int(x) in HAND for x in b) >= 2); rgb = A[..., :3]; r, g, b = np.moveaxis(rgb, 2, 0); mx, mn = rgb.max(2), rgb.min(2); sat = (mx - mn) / np.maximum(mx, .01)
    warm = np.clip((r - b - .06) / .10, 0, 1) * (r >= g - .02) * (g >= b - .02) * np.clip((mx - .18) / .15, 0, 1); hm = np.zeros((Hh, W), 'f4'); hm[:512, 512:] = 1; sk = np.clip(hm + hands, 0, 1) * warm
    if skin: rgb = rgb * (1 - sk[..., None] * (1 - np.array(skin, 'f4')))
    up = {BONES.index(x) for x in ('Spine', 'Spine1', 'Spine2', 'L Clavicle', 'R Clavicle', 'L UpperArm', 'R UpperArm', 'L Forearm', 'R Forearm')}; low = {0, 19, 20, 23, 24}; lum = (rgb * [.3, .59, .11]).sum(2); tint = np.zeros((Hh, W), 'f4'); k = 1.
    if cloth:
        reg = raster(lambda b: sum(int(x) in (up if cloth in ('upper', 'vest') else up | low) for x in b) >= 2) * (1 - hands); reg[:, 512:] = 0; reg[512:] = 0
        if cloth == 'vest': reg *= np.clip((lum - .42) / .1, 0, 1)
        if cloth == 'dress': reg *= np.clip((sat - .18) / .12, 0, 1)
        if cloth == 'upper': reg *= 1 - np.clip(warm * 2 - .6, 0, 1) * (sat > .28) * (pid in ('f08',))
        # the edge of the cloth follows its colour, not the triangles: cuffs and hems end where the cloth ends
        core = reg > .8; mid = np.median(rgb[core], axis=0); wide = np.asarray(Image.fromarray((reg * 255).astype('u1')).filter(ImageFilter.MaxFilter(45)), 'f4') / 255; wide[:, 512:] = 0; wide[512:] = 0; wide *= 1 - raster(lambda b: sum(int(x) in {21, 22, 25, 26} for x in b) >= 2)
        hc = (hands > .8) & (warm > .5); ms = np.median(rgb[hc], axis=0) if hc.sum() > 50 else np.array([.5, .3, .2]); ch = lambda a: a / np.maximum((a * [.3, .59, .11]).sum(-1, keepdims=True), .05); far = lambda m: np.abs(ch(rgb) - ch(m)).max(2) + .9 * np.abs(np.log(np.maximum(lum, .03) / max(.03, float((m * [.3, .59, .11]).sum())))).clip(0, 1.2); dc, ds = far(mid), far(ms); lr = raster(lambda b: sum(int(x) in {19, 20, 23, 24} for x in b) >= 2) * (1 - hands); lr[:, 512:] = 0; lr[512:] = 0; ds = np.minimum(ds, far(np.median(rgb[lr > .8], axis=0))) if cloth in ('upper', 'vest') and (lr > .8).sum() > 50 else ds
        near = np.clip((ds - dc) / .12 + .5, 0, 1) * np.clip((.95 - dc) / .2, 0, 1); near = np.asarray(Image.fromarray((near * 255).astype('u1')).filter(ImageFilter.MedianFilter(5)), 'f4') / 255; reg = np.maximum(reg, wide * near) ; reg = np.where(hands > .3, np.minimum(reg, near), reg); tint = reg; k = float(.5 / max(.05, np.median(lum[reg > .8])))
    al = np.where(np.arange(Hh)[:, None] >= 512, A[..., 3], 1 - tint * .5); out = Image.fromarray((np.dstack([rgb, al]).clip(0, 1) * 255).astype('u1'), 'RGBA'); f = io.BytesIO(); out.save(f, 'WEBP', quality=82, alpha_quality=60, exact=True, method=6)
    # bytes
    blob, head = b'', {'id': pid, 'k': round(k, 3), 'bq': np.round(np.array(bq), 5).tolist(), 'bp': np.round(np.array(bp), 4).tolist(), 'lod': []}; lo, hi = full[0].min(0), full[0].max(0); head['lo'], head['size'] = lo.round(4).tolist(), (hi - lo).round(4).tolist()
    def put(a):
        global blob
        blob += b'\0' * (-len(blob) % 4); at = len(blob); blob += a.tobytes(); return [at, a.size]
    for L in lods:
        P, N, U, J, Wt, I, tp = L; main = J[:, 0]; off = ~np.isin(main, [4, 5, 6, 10, 11, 12, 16, 17, 18, 21, 22, 25, 26])
        # a hem is lit like the cloth above it, not like its own underside
        hem = off & (N[:, 1] < -.25); joint = np.array(bp)[main]; out3 = P - joint; out3[:, 1] = 0; out3 /= np.maximum(.01, np.linalg.norm(out3, axis=1, keepdims=True)); N[hem] = out3[hem]
        # loose strands of hair take the light of the head they lie on
        cut = np.zeros(len(P), bool); cut[I.reshape(-1, 3)[[t == 'opacity' for t in tp]].ravel()] = True; hair = cut & np.isin(main, [4, 5]) & (pid != 'f06'); c = np.array(bp[5]) + [0, .07, .02]; h3 = P - c; N[hair] = h3[hair]; N /= np.maximum(1e-6, np.linalg.norm(N, axis=1, keepdims=True)); order = np.argsort([t == 'opacity' for t in tp], kind='stable'); w = np.round(Wt * 255).astype('i4'); w[:, 0] += 255 - w.sum(1)
        head['lod'].append({'n': len(P), 'p': put(np.round((P - lo) / (hi - lo) * 65535).clip(0, 65535).astype('u2')), 'o': put(octa(N)), 'u': put(np.round(U * 65535).astype('u2')), 'j': put(J), 'w': put(w.clip(0, 255).astype('u1')), 'i': put(I.reshape(-1, 3)[order].ravel().astype('u2')), 'cut': int(sum(t != 'opacity' for t in tp) * 3)})
    head['tex'] = put(np.frombuffer(f.getvalue(), 'u1')); h = json.dumps(head, separators=(',', ':')).encode(); h += b' ' * (-(len(h) + 4) % 4); raw = len(h).to_bytes(4, 'little') + h + blob; os.makedirs(O, exist_ok=True); open(f'{O}/{pid}.bin', 'wb').write(gzip.compress(raw, 9, mtime=0)); out.save(f'/home/claude/work/crowd/{pid}.png')
    print('PERSON', pid, 'tall', round(float(hi[1] - lo[1]), 2), [(l['n'], l['i'][1] // 3) for l in head['lod']], 'KB', os.path.getsize(f'{O}/{pid}.bin') // 1024, 'picture', len(f.getvalue()) // 1024, 'k', head['k'], flush=True)
