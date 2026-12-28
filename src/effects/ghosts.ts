import * as T from 'three'; import type { Avatar } from '../characters/avatar';
/** Shadow doubles. `snap` leaves the pose of this instant behind; `live` sets doubles beside the fighter that do what he does. They are shapes of dark smoke with a lit edge, share his meshes, and can neither hit nor be hit. */
interface Ghost { meshes: T.SkinnedMesh[]; bones: T.Bone[]; src: Avatar; t: number; life: number; live: [number, number] | null; mat: T.ShaderMaterial }
const VS = '#include <common>\n#include <skinning_pars_vertex>\nvarying vec3 N;varying vec3 W;varying float y;void main(){#include <beginnormal_vertex>\n#include <skinbase_vertex>\n#include <skinnormal_vertex>\n#include <begin_vertex>\n#include <skinning_vertex>\nvec4 w=modelMatrix*vec4(transformed,1.);N=normalize(mat3(modelMatrix)*objectNormal);W=cameraPosition-w.xyz;y=w.y;gl_Position=projectionMatrix*viewMatrix*w;}'.replace('void main(){#', 'void main(){\n#');
const FS = 'uniform float k,t;uniform vec3 c;varying vec3 N;varying vec3 W;varying float y;float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}void main(){float f=1.-abs(dot(normalize(N),normalize(W)));float s=.75+.25*sin(y*26.-t*9.+f*4.);gl_FragColor=vec4(mix(vec3(.004,.006,.010),c,pow(f,2.2)*.9)*s,k*(.42+.5*f)*smoothstep(-.02,.22,y));}';
export class Ghosts {
  group = new T.Group(); private list: Ghost[] = []; color = new T.Color(.55, .78, 1.1); max = 6;
  private make(a: Avatar, life: number, live: [number, number] | null) {
    if (this.list.length >= this.max) this.drop(0); const mat = new T.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, transparent: true, depthWrite: false, uniforms: { k: { value: 0 }, t: { value: 0 }, c: { value: this.color.clone() } } }); const bones: T.Bone[] = [], g: Ghost = { meshes: [], bones, src: a, t: 0, life, live, mat };
    for (const m of a.meshes) { const n = (m.material as T.Material).name; if (!/body|gear|head/.test(n)) continue; const B = m.skeleton.bones.map(() => { const b = new T.Bone(); b.matrixAutoUpdate = false; b.matrixWorldAutoUpdate = false; return b; }); const s = new T.SkinnedMesh(m.geometry, mat); s.bind(new T.Skeleton(B, m.skeleton.boneInverses), new T.Matrix4()); s.frustumCulled = false; s.renderOrder = 6; s.userData.from = m; if (!m.morphTargetInfluences) s.morphTargetInfluences = undefined; g.meshes.push(s); this.group.add(s); } this.copy(g); this.list.push(g);
  }
  private copy(g: Ghost) { const M = new T.Matrix4(); if (g.live) { const y = g.src.root.rotation.y; M.makeTranslation(Math.sin(y) * g.live[1] + Math.cos(y) * g.live[0], 0, Math.cos(y) * g.live[1] - Math.sin(y) * g.live[0]); } for (const s of g.meshes) { const from = s.userData.from as T.SkinnedMesh; s.skeleton.bones.forEach((b, i) => { b.matrixWorld.multiplyMatrices(M, from.skeleton.bones[i].matrixWorld); }); } }
  snap(a: Avatar, life = .4) { a.root.updateMatrixWorld(true); this.make(a, life, null); }
  live(a: Avatar, at: [number, number][], life = 1) { a.root.updateMatrixWorld(true); for (const p of at) this.make(a, life, p); }
  update(dt: number) { for (let i = this.list.length - 1; i >= 0; i--) { const g = this.list[i]; g.t += dt; if (g.t >= g.life) { this.drop(i); continue; } if (g.live) { g.src.root.updateMatrixWorld(true); this.copy(g); } g.mat.uniforms.t.value += dt; const u = g.t / g.life; g.mat.uniforms.k.value = g.live ? Math.min(1, g.t * 7) * (1 - T.MathUtils.smoothstep(u, .7, 1)) : (1 - u) ** 1.4 * .9; } }
  private drop(i: number) { const g = this.list[i]; g.meshes.forEach(m => { m.removeFromParent(); m.skeleton.dispose(); }); g.mat.dispose(); this.list.splice(i, 1); }
  get count() { return this.list.length; }
  clear() { while (this.list.length) this.drop(0); }
}
