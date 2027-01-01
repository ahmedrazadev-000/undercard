import * as T from 'three'; import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'; import type { Assets } from '../assets/loader'; import type { Quality } from '../game/settings'; import { Craters } from './crater'; import { RIMS } from './rims'; import type { Air } from './flora'; import { Crowd, type Cast, type Moves, type Person } from './crowd';
export const R = (() => { let s = 77; return (a = 0, b = 1) => { s = (s * 16807) % 2147483647; return a + (s / 2147483647) * (b - a); }; })();
export type G = T.BufferGeometry;
/** Box whose texture is laid out in metres, so brick and stone keep their real size everywhere. */
export function box(w: number, h: number, d: number, x: number, y: number, z: number, m = 2, ry = 0): G { const g = new T.BoxGeometry(w, h, d), u = g.attributes.uv, dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]]; for (let i = 0; i < u.count; i++) { const [a, b] = dims[Math.floor(i / 4)]; u.setXY(i, u.getX(i) * a / m, u.getY(i) * b / m); } if (ry) g.rotateY(ry); g.translate(x, y, z); return g; }
export function lathe(pts: [number, number][], seg: number, x: number, y: number, z: number, s = 1): G { const g = new T.LatheGeometry(pts.map(p => new T.Vector2(p[0] * s, p[1] * s)), seg); g.translate(x, y, z); return g; }
export const ONION: [number, number][] = [[0, 0], [.92, 0], [.98, .12], [1.08, .34], [1.10, .56], [1.02, .82], [.84, 1.08], [.58, 1.32], [.32, 1.52], [.14, 1.70], [.05, 1.92], [.05, 2.0], [.10, 2.06], [.03, 2.14], [.02, 2.4], [0, 2.42]];
/** Pointed, slightly cusped arch opening used on facades, pavilions and windows. */
export function archShape(w: number, h: number, out: number): T.Shape { const s = new T.Shape(), hw = w / 2, sp = h - w * .62; s.moveTo(-hw - out, 0); s.lineTo(-hw - out, h + out); s.lineTo(hw + out, h + out); s.lineTo(hw + out, 0); s.lineTo(hw, 0); s.lineTo(hw, sp); s.bezierCurveTo(hw, sp + w * .32, hw * .42, h - w * .10, 0, h); s.bezierCurveTo(-hw * .42, h - w * .10, -hw, sp + w * .32, -hw, sp); s.lineTo(-hw, 0); s.closePath(); return s; }
export function arch(w: number, h: number, out: number, depth: number, x: number, y: number, z: number, ry = 0, m = 2): G { const g = new T.ExtrudeGeometry(archShape(w, h, out), { depth, bevelEnabled: false, curveSegments: 7 }); const u = g.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) / m, u.getY(i) / m); g.translate(0, 0, -depth / 2); g.rotateY(ry); g.translate(x, y, z); return g; }
export function fill(w: number, h: number, x: number, y: number, z: number, ry = 0): G { const s = new T.Shape(), hw = w / 2, sp = h - w * .62; s.moveTo(-hw, 0); s.lineTo(hw, 0); s.lineTo(hw, sp); s.bezierCurveTo(hw, sp + w * .32, hw * .42, h - w * .10, 0, h); s.bezierCurveTo(-hw * .42, h - w * .10, -hw, sp + w * .32, -hw, sp); const g = new T.ShapeGeometry(s, 7); g.rotateY(ry); g.translate(x, y, z); return g; }

export interface Mood { /** How far bright light spreads, 1 is usual. */ glow?: number; key: [number, number]; rim: [number, number]; hemi: [number, number, number]; fog: [number, number]; exposure: number; env: number; fill: [number, number]; own?: boolean }
/** What every arena gives the engine and the effects: spectators, fires, steam, breakable props and its own light. */
export abstract class ArenaBase {
  group = new T.Group(); braziers: T.Vector3[] = []; steam: T.Vector3[] = []; potSpots: [number, number, number][] = []; embers = true; prop: 'pot' | 'crate' = 'pot'; tint = new T.Color(1, 1, 1); frost = { value: 0 }; hype = .25; people: Crowd | null = null; /** The camera the picture is taken with; spectators it cannot see cost nothing. */ eye: T.Camera | null = null; protected t = 0; floor!: T.MeshStandardMaterial; craters = new Craters(); wind = { value: 0 }; gust = { value: 1 }; /** 1 by day; less while a film darkens the world. */ dusk = { value: 1 }; /** Outdoors the reflections need only the sky and the colour of the ground, so no other material is built for them. */ envFloor: T.Color | null = null; private blastT = 9; private blastK = 0; air: Air = { uW: this.wind, uGust: this.gust, uBlast: { value: new T.Vector4(0, 0, 0, 0) } }; protected sky!: T.ShaderMaterial; protected own: T.Texture[] = [];
  /** A strong hit or explosion: a gust runs outward and bends every plant on its way. */
  blast(x: number, z: number, k: number) { if (k < this.blastK * .6) return; this.blastT = 0; this.blastK = Math.min(1.6, k); this.air.uBlast.value.set(x, z, 0, this.blastK); }
  abstract mood: Mood; /** Average sky light on walls, used by the simple shading on Low. */ ambient: [number, number, number] = [.24, .20, .19];
  constructor(protected a: Assets) { }
  protected tex(n: string, q: Quality, rep = 1, srgb = false) { const t = this.a.textures[n].clone(); t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(rep, rep); t.anisotropy = q === 'low' ? 2 : 8; if (srgb) t.colorSpace = T.SRGBColorSpace; t.needsUpdate = true; return t; }
  protected pbr(n: string, q: Quality, rep = 1, x: T.MeshStandardMaterialParameters = {}) { return new T.MeshStandardMaterial({ map: this.tex(n, q, rep, true), normalMap: this.tex(n + '_n', q, rep), roughnessMap: this.tex(n + '_orm', q, rep), roughness: 1, metalness: 0, ...x }); }
  protected merge(g: G[], m: T.Material, shadow = false) { if (!g.length) return; const clean = g.map(x => { const y = x.index ? x.toNonIndexed() : x; for (const k of Object.keys(y.attributes)) if (!['position', 'normal', 'uv'].includes(k)) y.deleteAttribute(k); return y; }); const me = new T.Mesh(mergeGeometries(clean), m); me.receiveShadow = shadow; me.matrixAutoUpdate = false; this.group.add(me); return me; }
  /** The people watching. `cast` says who would come to a place like this. */
  protected crowd(q: Quality, fill: number, cast: Cast, light = .5) { const F = this.a.folk; if (!F || !F.moves) return; const folk = cast.map(c => F[c[0]]).filter(Boolean) as Person[]; if (!folk.length) return; this.people = new Crowd(F.moves as Moves, folk, cast.filter(c => F[c[0]]), Math.round((q === 'low' ? 36 : q === 'medium' ? 70 : 108) * fill), q, (x, z) => this.braziers.some(b => Math.hypot(b.x - x, b.z - z) < .95) || this.keepOut(x, z), light); this.group.add(this.people.group); }
  protected keepOut(_x: number, _z: number) { return false; }
  /** `cut` hides spectators standing between the camera and the fighters. */
  update(dt: number, cut: number, _cam?: T.Vector3) { this.t += dt; this.wind.value = this.t; this.craters.update(dt); if (this.sky?.uniforms.uT) this.sky.uniforms.uT.value = this.t; if (this.blastT < 4) { this.blastT += dt; const b = this.air.uBlast.value; b.z = this.blastT * 24; b.w = this.blastK * Math.exp(-this.blastT * 1.5); if (this.blastT >= 4) { b.w = 0; this.blastK = 0; } else this.blastK = Math.max(b.w, .001); } this.people?.update(dt, cut, this.eye, this.hype); this.hype += (.22 - this.hype) * Math.min(1, dt * .35); }
  dispose() { this.people?.dispose(); this.people = null; this.own.forEach(t => t.dispose()); this.group.traverse((o: any) => { if (o.isMesh || o.isLineSegments) { o.geometry.dispose(); for (const m of [o.material].flat()) { for (const k of ['map', 'normalMap', 'roughnessMap', 'emissiveMap']) m[k]?.dispose(); m.dispose(); } } }); this.group.removeFromParent(); }
}

/** The far view: a photographed sky with the land in front of it, 360 degrees round, sharp near the horizon. Clouds drift slowly, the land stays. */
export function photoSky(a: Assets, name: string, wind: { value: number }, drift = 1, gain = 1, tint?: T.Color): T.ShaderMaterial {
  const P = a.textures['pano_' + name], S = a.textures['sky_' + name]; for (const t of [P, S]) { t.wrapS = T.RepeatWrapping; t.wrapT = T.ClampToEdgeWrapping; t.minFilter = t.magFilter = T.LinearFilter; t.generateMipmaps = false; t.anisotropy = 1; } const r = RIMS[name] ?? '', d = new Uint8Array(512 * 4); for (let i = 0; i < 512; i++) d.set([r ? (r.charCodeAt(i) - 48) * 2 : 0, 0, 0, 255], i * 4); const rim = new T.DataTexture(d, 512, 1); rim.wrapS = T.RepeatWrapping; rim.magFilter = rim.minFilter = T.LinearFilter; rim.needsUpdate = true;
  return new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false, uniforms: { uT: wind, uF: { value: 0 }, uP: { value: P }, uS: { value: S }, uR: { value: rim }, uTint: { value: tint ?? new T.Color(1, 1, 1) } }, vertexShader: 'varying vec3 d;void main(){d=normalize(position);vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}', fragmentShader: `varying vec3 d;uniform float uT,uF;uniform sampler2D uP,uS,uR;uniform vec3 uTint;
vec3 dec(vec3 c){c*=c;return c/max(vec3(1.)-c,vec3(.004));}vec3 pn(vec2 q){return dec(textureLod(uP,q,0.).rgb);}
void main(){vec3 v=normalize(d);float az=atan(v.z,v.x)/6.2831853;az=az<0.?az+1.:az;float el=asin(clamp(v.y,-1.,1.))*57.29578;vec3 lo=dec(textureLod(uS,vec2(az,el/180.+.5),0.).rgb),o=lo;
if(el<63.){vec2 q=vec2(az,(el+4.)/67.5);float land=texture2D(uR,vec2(az,.5)).r*127.5*.5+1.;float f=smoothstep(land+.6,land+7.,el)*${(.0024 * drift).toFixed(5)};vec2 w=vec2(-1.,.12)*f;
#ifdef LITE
vec3 h=pn(q);
#else
float a=fract(uT*.021),b=fract(uT*.021+.5),k=abs(a*2.-1.);vec3 h=mix(pn(q+w*(a-.5)),pn(q+w*(b-.5)),k);
#endif
o=mix(h,lo,smoothstep(57.,62.5,el));}
o*=uTint*${gain.toFixed(3)};o=mix(o,.62+.50*(1.-exp(-(o-.62)/.50)),step(vec3(.62),o));o+=vec3(.55,.62,.95)*uF*.42*smoothstep(-.1,.35,v.y);gl_FragColor=vec4(o,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` });
}
