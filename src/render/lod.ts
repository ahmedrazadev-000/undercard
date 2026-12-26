import * as T from 'three'; import { MeshoptSimplifier } from 'meshoptimizer/simplifier';
const cache = new WeakMap<T.BufferGeometry, Map<number, T.BufferGeometry>>();
export const lodReady = () => MeshoptSimplifier.ready.catch(() => { });
/** The same body with fewer triangles. Vertices are shared, so skinning and texture layout stay identical; the normal map keeps the muscle detail. */
export function thin(g: T.BufferGeometry, keep: number): T.BufferGeometry {
  if (keep >= 1 || !g.index || !MeshoptSimplifier.supported) return g; let m = cache.get(g); if (!m) cache.set(g, m = new Map()); const had = m.get(keep); if (had) return had;
  try {
    const p = g.attributes.position, xyz = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { xyz[i * 3] = p.getX(i); xyz[i * 3 + 1] = p.getY(i); xyz[i * 3 + 2] = p.getZ(i); }
    const src = Uint32Array.from(g.index.array as ArrayLike<number>), [ix] = MeshoptSimplifier.simplify(src, xyz, 3, Math.floor(src.length * keep / 3) * 3, .01, ['LockBorder']);
    const o = new T.BufferGeometry(); for (const k in g.attributes) o.setAttribute(k, g.attributes[k]); o.morphAttributes = g.morphAttributes; o.morphTargetsRelative = g.morphTargetsRelative; o.setIndex(new T.BufferAttribute(p.count > 65535 ? ix : Uint16Array.from(ix), 1)); o.boundingSphere = g.boundingSphere; o.boundingBox = g.boundingBox; m.set(keep, o); return o;
  } catch { return g; }
}
