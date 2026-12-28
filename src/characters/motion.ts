import * as T from 'three';
/** How a fighter moves from one pose to the next. Clips are read as plain tables of 60 poses a second; every change of clip keeps the speed each joint already had and lets the difference fade, so nothing starts, stops or snaps in a single frame. */
export interface Take { n: number; q: (Float32Array | null)[]; p: Float32Array | null }
const LEG = /Thigh|Calf|Foot|Toe/, cache = new WeakMap<T.AnimationClip[], Record<string, Take>>();
/** Bouncing on the spot looked like shaking. Each stance keeps its own shape, but sways slower and less far. */
const CALM: Record<string, number> = { zaryab: .42, camille: .45, seoyeon: .45, dorian: .62, thiago: .72, ahmed: .85, matteo: .85 };
const circ = (a: Float32Array, n: number, w: number, sigma: number, keep: number) => {      // smooths a loop round its own seam, then draws it towards its middle pose
  if (w === 4) for (let i = 1; i < n; i++) { let d = 0; for (let k = 0; k < 4; k++) d += a[i * 4 + k] * a[i * 4 - 4 + k]; if (d < 0) for (let k = 0; k < 4; k++) a[i * 4 + k] *= -1; }
  const r = Math.ceil(sigma * 3), ker = Array.from({ length: r * 2 + 1 }, (_, i) => Math.exp(-((i - r) ** 2) / (2 * sigma * sigma))), sum = ker.reduce((x, y) => x + y, 0), o = new Float32Array(n * w), mean = new Float32Array(w); for (let i = 0; i < n; i++) for (let k = 0; k < w; k++) mean[k] += a[i * w + k] / n;
  for (let i = 0; i < n; i++) { for (let k = 0; k < w; k++) { let v = 0; for (let j = -r; j <= r; j++) v += a[(((i + j) % n) + n) % n * w + k] * ker[j + r]; o[i * w + k] = mean[k] + (v / sum - mean[k]) * keep; } if (w === 4) { const l = Math.hypot(o[i * 4], o[i * 4 + 1], o[i * 4 + 2], o[i * 4 + 3]) || 1; for (let k = 0; k < 4; k++) o[i * 4 + k] /= l; } } a.set(o);
};
export function takes(id: string, clips: T.AnimationClip[], nodes: T.Object3D[], hip: T.Object3D, frames: (n: string) => { frames: number; loop?: boolean } | undefined): Record<string, Take> {
  const old = cache.get(clips); if (old) return old; const out: Record<string, Take> = {};
  for (const c of clips) { const f = frames(c.name), loop = !!f?.loop, n = Math.max(1, loop ? f!.frames : Math.floor(c.duration * 60 + .5) + 1), by = new Map(c.tracks.map(t => [t.name, t])), read = (name: string, w: number) => { const tr = by.get(name); if (!tr) return null; const ip = (tr as any).createInterpolant() as { evaluate(t: number): ArrayLike<number> }, a = new Float32Array(n * w); for (let i = 0; i < n; i++) { const v = ip.evaluate(Math.min(i / 60, c.duration)); for (let k = 0; k < w; k++) a[i * w + k] = v[k]; } return a; };
    const t: Take = { n, q: nodes.map(o => read(o.name + '.quaternion', 4)), p: read(hip.name + '.position', 3) };
    if (loop && c.name === 'idle') { const s = 4.5 * n / 60, k = CALM[id] ?? 1; t.q.forEach(a => a && circ(a, n, 4, s, k)); if (t.p) circ(t.p, n, 3, s, k); }
    if (loop && (c.name === 'walkF' || c.name === 'walkB')) { t.q.forEach((a, i) => a && circ(a, n, 4, LEG.test(nodes[i].name) ? 1 : 3, LEG.test(nodes[i].name) ? 1 : .7)); if (t.p) circ(t.p, n, 3, 2.4, .7); }
    if (loop && c.name === 'block') { t.q.forEach(a => a && circ(a, n, 4, 3, .8)); if (t.p) circ(t.p, n, 3, 3, .8); }
    out[c.name] = t; }
  cache.set(clips, out); return out;
}
/** Reads one pose of a clip into `q` and `p`. */
export function read(k: Take, t: number, loop: boolean, q: T.Quaternion[], p: T.Vector3) {
  const m = loop ? ((t % k.n) + k.n) % k.n : Math.max(0, Math.min(k.n - 1, t)), i = Math.floor(m), j = loop ? (i + 1) % k.n : Math.min(k.n - 1, i + 1), u = m - i;
  for (let b = 0; b < q.length; b++) { const a = k.q[b]; if (!a) continue; const x = i * 4, y = j * 4, s = a[x] * a[y] + a[x + 1] * a[y + 1] + a[x + 2] * a[y + 2] + a[x + 3] * a[y + 3] < 0 ? -u : u, v = 1 - u; q[b].set(a[x] * v + a[y] * s, a[x + 1] * v + a[y + 1] * s, a[x + 2] * v + a[y + 2] * s, a[x + 3] * v + a[y + 3] * s).normalize(); }
  if (k.p) { const a = k.p; p.set(a[i * 3] + (a[j * 3] - a[i * 3]) * u, a[i * 3 + 1] + (a[j * 3 + 1] - a[i * 3 + 1]) * u, a[i * 3 + 2] + (a[j * 3 + 2] - a[i * 3 + 2]) * u); }
}
/** A difference that dies away without ever jumping in place or in speed. */
export class Fade { x = new T.Vector3(); v = new T.Vector3(); private t = new T.Vector3(); step(h: number, w: number) { const e = Math.exp(-w * h), t = this.t.copy(this.v).addScaledVector(this.x, w); this.x.addScaledVector(t, h).multiplyScalar(e); this.v.addScaledVector(t, -w * h).multiplyScalar(e); } clear() { this.x.set(0, 0, 0); this.v.set(0, 0, 0); } }
const D = new T.Quaternion(), I = new T.Quaternion();
/** The turn that leads from b to a, as an axis times an angle. */
export function between(a: T.Quaternion, b: T.Quaternion, out: T.Vector3) { D.copy(a).multiply(I.copy(b).invert()); if (D.w < 0) D.set(-D.x, -D.y, -D.z, -D.w); const s = Math.hypot(D.x, D.y, D.z), g = s < 1e-6 ? 2 : 2 * Math.atan2(s, D.w) / s; return out.set(D.x * g, D.y * g, D.z * g); }
export function turned(q: T.Quaternion, r: T.Vector3) { const a = r.length(); if (a < 1e-7) return q; const s = Math.sin(a / 2) / a; return q.premultiply(D.set(r.x * s, r.y * s, r.z * s, Math.cos(a / 2))); }
