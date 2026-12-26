import * as T from 'three';
const N = 16;
/** The blur a fast fist or foot leaves behind: a short ribbon between the limb and its tip, bright where it is newest. */
export class Trail {
  mesh: T.Mesh; private pos = new Float32Array(N * 6); private col = new Float32Array(N * 8); private n = 0; private pts: { a: T.Vector3; b: T.Vector3; t: number }[] = []; color = new T.Color(1, 1, 1); power = .5;
  constructor() { const g = new T.BufferGeometry(), ix: number[] = []; g.setAttribute('position', new T.BufferAttribute(this.pos, 3).setUsage(T.DynamicDrawUsage)); g.setAttribute('color', new T.BufferAttribute(this.col, 4).setUsage(T.DynamicDrawUsage)); for (let i = 0; i < N - 1; i++) { const k = i * 2; ix.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } g.setIndex(ix); this.mesh = new T.Mesh(g, new T.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending, toneMapped: false })); this.mesh.frustumCulled = false; this.mesh.renderOrder = 9; this.mesh.visible = false; }
  add(a: T.Vector3, b: T.Vector3) { this.pts.unshift({ a: a.clone(), b: b.clone(), t: 0 }); if (this.pts.length > N) this.pts.pop(); }
  update(dt: number) {
    for (const p of this.pts) p.t += dt; while (this.pts.length && this.pts[this.pts.length - 1].t > .16) this.pts.pop(); this.n = this.pts.length; this.mesh.visible = this.n > 2; if (!this.mesh.visible) return;
    for (let i = 0; i < N; i++) { const p = this.pts[Math.min(i, this.n - 1)], k = i >= this.n ? 0 : (1 - p.t / .16) ** 1.6 * this.power, c = this.color; this.pos.set([p.a.x, p.a.y, p.a.z, p.b.x, p.b.y, p.b.z], i * 6); this.col.set([c.r * k * .15, c.g * k * .15, c.b * k * .15, 1, c.r * k, c.g * k, c.b * k, 1], i * 8); }
    (this.mesh.geometry.attributes.position as T.BufferAttribute).needsUpdate = true; (this.mesh.geometry.attributes.color as T.BufferAttribute).needsUpdate = true;
  }
  clear() { this.pts = []; this.mesh.visible = false; }
}
