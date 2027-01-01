import * as T from 'three'; import { MeshoptSimplifier } from 'meshoptimizer/simplifier';
const cache = new WeakMap<T.BufferGeometry, Map<number, T.BufferGeometry>>();
export const lodReady = () => MeshoptSimplifier.ready.catch(() => { });
/** The same body with fewer triangles. Vertices are shared, so skinning and texture layout stay identical; the normal map keeps the muscle detail. */
export function thin(g: T.BufferGeometry, keep: number): T.BufferGeometry {
  if (keep >= 1 || !g.index || !MeshoptSimplifier.supported) return g; let m = cache.get(g); if (!m) { const own = m = new Map<number, T.BufferGeometry>(); cache.set(g, m); /* lighter copies go when the original goes */ g.addEventListener('dispose', () => { own.forEach(x => { if (x !== g) x.dispose(); }); own.clear(); cache.delete(g); }); } const had = m.get(keep); if (had) return had;
  try {
    const p = g.attributes.position, xyz = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { xyz[i * 3] = p.getX(i); xyz[i * 3 + 1] = p.getY(i); xyz[i * 3 + 2] = p.getZ(i); }
    const src = Uint32Array.from(g.index.array as ArrayLike<number>), [ix] = MeshoptSimplifier.simplify(src, xyz, 3, Math.floor(src.length * keep / 3) * 3, .01, ['LockBorder']);
    const o = new T.BufferGeometry(); for (const k in g.attributes) o.setAttribute(k, g.attributes[k]); o.morphAttributes = g.morphAttributes; o.morphTargetsRelative = g.morphTargetsRelative; o.setIndex(new T.BufferAttribute(p.count > 65535 ? ix : Uint16Array.from(ix), 1)); o.boundingSphere = g.boundingSphere; o.boundingBox = g.boundingBox; m.set(keep, o); return o;
  } catch { return g; }
}
/** Fewer locks of hair for slow machines: every second small piece is left out, and what has a colour of its own (rings, pins) always stays. */
export function comb(g: T.BufferGeometry): T.BufferGeometry {
  if (!g.index || g.index.count < 90000) return g; let m = cache.get(g); if (!m) { const own = m = new Map<number, T.BufferGeometry>(); cache.set(g, m); /* lighter copies go when the original goes */ g.addEventListener('dispose', () => { own.forEach(x => { if (x !== g) x.dispose(); }); own.clear(); cache.delete(g); }); } const had = m.get(-1); if (had) return had; const n = g.attributes.position.count, up = new Int32Array(n).map((_, i) => i), ix = g.index.array, uv = g.attributes.uv, root = (i: number) => { while (up[i] !== i) { up[i] = up[up[i]]; i = up[i]; } return i; };
  for (let i = 0; i < ix.length; i += 3) { const a = root(ix[i]); up[root(ix[i + 1])] = a; up[root(ix[i + 2])] = a; } const size = new Map<number, number>(), turn = new Map<number, boolean>(); for (let i = 0; i < ix.length; i += 3) { const r = root(ix[i]); size.set(r, (size.get(r) ?? 0) + 1); } let k = 0; for (const [r, c] of size) turn.set(r, c > 110 || uv.getX(r) >= 3 || k++ % 2 === 0);
  const out: number[] = []; for (let i = 0; i < ix.length; i += 3) if (turn.get(root(ix[i]))) out.push(ix[i], ix[i + 1], ix[i + 2]); const o = new T.BufferGeometry(); for (const q in g.attributes) o.setAttribute(q, g.attributes[q]); o.setIndex(out); o.boundingSphere = g.boundingSphere; o.boundingBox = g.boundingBox; m.set(-1, o); return o;
}
