import * as T from 'three';
/** Long hair and a long beard that hang. Each is one pendulum: it lags behind the head, falls straight down when the head tilts, and rests on the chest or the back instead of going through it. The locks follow it more the further they are from the skin. */
interface Tail { root: T.Vector3; rest: T.Vector3; len: number; tip: T.Vector3; vel: T.Vector3; out: T.Vector3; front: number; hang: number; k: number }
export class Swing {
  uniforms = { uBeard: { value: new T.Vector3() }, uMane: { value: new T.Vector3() } }; dt = 0; private fresh = true; private zf: number[] = []; private zb: number[] = []; private y0 = 0; private dy = .02; private t: Tail[];
  constructor(private mesh: T.SkinnedMesh, body: T.SkinnedMesh, /** How much of the swing the hair follows: a bob hardly, a long tail fully. */ private gain = 1) {
    const p = mesh.geometry.attributes.position, uv = mesh.geometry.attributes.uv, mk = (g: number, front: number, hang: number, k: number): Tail => { const root = new T.Vector3(), low = new T.Vector3(0, 9, 0); let n = 0; for (let i = 0; i < p.count; i++) if (Math.floor(uv.getX(i)) === g) { if (uv.getY(i) < .1 && Math.abs(p.getX(i)) < .05) { root.x += p.getX(i); root.y += p.getY(i); root.z += p.getZ(i); n++; } if (p.getY(i) < low.y && Math.abs(p.getX(i)) < .05) low.set(0, p.getY(i), p.getZ(i)); } root.multiplyScalar(1 / Math.max(1, n)); root.x = 0; const d = low.sub(root), len = d.length(); return { root, rest: d.divideScalar(len || 1), len, tip: new T.Vector3(), vel: new T.Vector3(), out: g === 1 ? this.uniforms.uBeard.value : this.uniforms.uMane.value, front, hang, k }; };
    this.t = [mk(1, 1, .55, 150), mk(2, -1, .72, 95)];
    const b = body.geometry.attributes.position, sk = body.geometry.attributes.skinIndex, w = body.geometry.attributes.skinWeight, trunk = new Set(body.skeleton.bones.map((x, i) => (/Spine|Neck|Clavicle/.test(x.name) ? i : -1))); this.y0 = this.t[0].root.y - .5; for (let i = 0; i < 36; i++) { this.zf.push(-9); this.zb.push(9); } for (let i = 0; i < b.count; i++) { if (Math.abs(b.getX(i)) > .09 || !trunk.has(sk.getX(i)) || w.getX(i) < .3) continue; const j = Math.floor((b.getY(i) - this.y0) / this.dy); if (j < 0 || j > 35) continue; this.zf[j] = Math.max(this.zf[j], b.getZ(i)); this.zb[j] = Math.min(this.zb[j], b.getZ(i)); }
    mesh.onBeforeRender = () => this.step();
  }
  private a = new T.Matrix4(); private b = new T.Matrix4(); private i = new T.Matrix4(); private v = new T.Vector3(); private r = new T.Vector3(); private g = new T.Vector3();
  private step() {
    const dt = Math.min(this.dt, .05); this.dt = 0; const S = this.mesh.skeleton, at = (n: string) => S.bones.findIndex(x => x.name.replace('Bip01_', '') === n), h = at('Head'), c = at('Spine2'); if (h < 0 || c < 0) return; if (dt <= 0 && !this.fresh) return; const H = this.a.multiplyMatrices(S.bones[h].matrixWorld, S.boneInverses[h]), C = this.b.multiplyMatrices(S.bones[c].matrixWorld, S.boneInverses[c]);
    for (const t of this.t) {
      const root = this.r.copy(t.root).applyMatrix4(H), stay = this.g.copy(t.root).addScaledVector(t.rest, t.len).applyMatrix4(H), to = this.v.copy(stay).sub(root).normalize(); to.multiplyScalar(1 - t.hang); to.y -= t.hang; to.normalize().multiplyScalar(t.len).add(root);
      if (this.fresh || t.tip.distanceTo(root) > t.len * 3) { t.tip.copy(to); t.vel.set(0, 0, 0); } else { const n = Math.max(1, Math.ceil(dt / .008)), q = dt / n; for (let i = 0; i < n; i++) { t.vel.addScaledVector(to, t.k * q).addScaledVector(t.tip, -t.k * q).multiplyScalar(Math.exp(-7.5 * q)); t.tip.addScaledVector(t.vel, q); } }
      t.tip.sub(root).normalize().multiplyScalar(t.len).add(root);      // hair does not stretch
      const l = t.tip.clone().applyMatrix4(this.i.copy(C).invert()), j = Math.max(0, Math.min(35, Math.floor((l.y - this.y0) / this.dy))), wall = t.front > 0 ? this.zf[j] + .004 : this.zb[j] - .008; if (Math.abs(wall) < 5 && (l.z - wall) * t.front < 0) { l.z = wall; t.tip.copy(l.applyMatrix4(C)); t.vel.multiplyScalar(.6); }
      t.out.copy(t.tip).sub(stay); if (t.out.length() > t.len * 1.1) t.out.setLength(t.len * 1.1); if (t.front < 0) t.out.multiplyScalar(this.gain); t.out.applyMatrix3(new T.Matrix3().setFromMatrix4(this.i.copy(H).invert()));
    }
    this.fresh = false;
  }
}
