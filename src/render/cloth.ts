import * as T from 'three';
/** Clothes with a will of their own. Every bone has two shadows that follow it on springs, in the world and not in the body: a quick one for thin cloth, a slow one for wool, leather and heavy coats. Each point of a garment knows how loose it is and how heavy;
 *  it is drawn between where its bones are and where their shadows still are. So sleeves, coats, belts, hoods and scarves lag, overshoot and settle by themselves in everything a fighter does: walking, jumping, being hit, falling. Skin, plates and boots have no looseness and stay with the skeleton. */
interface Shade { p: Float32Array; v: Float32Array; q: Float32Array; w: Float32Array }
const LIGHT = { k: 150, d: 10.5, kr: 130, dr: 9.5 }, HEAVY = { k: 220, d: 18, kr: 180, dr: 17 };
/** Bones whose shadows are worth keeping: fingers and faces have nothing hanging on them. */
const KEEP = /Bip01$|Pelvis|Spine|Neck|Head$|Clavicle|UpperArm|Forearm|Hand$|Thigh|Calf/;
export class Cloth {
  tex: T.DataTexture; private data: Float32Array; private n: number; private mine: number[] = []; private light: Shade; private heavy: Shade; private fresh = true; private left = 0; /** How fast the cloth is being pulled about, 0 to 1. For tests. */ stir = 0;
  uniforms: { uLag: { value: T.DataTexture }; uLagN: { value: number }; uBreeze: { value: number } };
  constructor(private S: T.Skeleton) {
    this.n = S.bones.length; this.data = new Float32Array(this.n * 6 * 4); this.tex = new T.DataTexture(this.data, this.n * 3, 2, T.RGBAFormat, T.FloatType); this.tex.needsUpdate = true; S.bones.forEach((b, i) => { if (KEEP.test(b.name)) this.mine.push(i); }); const mk = (): Shade => ({ p: new Float32Array(this.n * 3), v: new Float32Array(this.n * 3), q: new Float32Array(this.n * 9), w: new Float32Array(this.n * 9) }); this.light = mk(); this.heavy = mk(); this.uniforms = { uLag: { value: this.tex }, uLagN: { value: this.n }, uBreeze: { value: 1 } };
  }
  /** Forget the past: used when a fighter is put somewhere else in one step. */
  reset() { this.fresh = true; }
  /** A blow goes through the cloth: everything near that height is thrown the way the blow travels. */
  hit(dir: T.Vector3, force: number, y: number) { const M = this.S.bones; for (const i of this.mine) { const e = M[i].matrixWorld.elements, near = Math.exp(-(((e[13] - y) / .42) ** 2)), k = force * (.35 + near); for (const [s, a] of [[this.light, 5.2], [this.heavy, 2.8]] as const) { s.v[i * 3] += dir.x * k * a; s.v[i * 3 + 1] += (dir.y + .25) * k * a; s.v[i * 3 + 2] += dir.z * k * a; } } }
  /** Call once the bones stand where they will be drawn. */
  step(dt: number) {
    const B = this.S.bones, I = this.S.boneInverses, D = this.data, root = B[this.mine[0]]?.matrixWorld.elements; if (!root) return; if (!this.fresh && Math.hypot(root[12] - this.light.p[this.mine[0] * 3], root[14] - this.light.p[this.mine[0] * 3 + 2]) > 1.1) this.fresh = true; this.left = Math.min(this.left + dt, .05); const h = 1 / 120, steps = this.fresh ? 0 : Math.floor(this.left / h); this.left -= steps * h; let stir = 0;
    for (let i = 0; i < this.n; i++) { const e = B[i].matrixWorld.elements; for (let z = 0; z < 2; z++) { const at = (z * this.n * 3 + i * 3) * 4; if (!KEEP.test(B[i].name)) { put(D, at, e, I[i].elements); continue; } const s = z ? this.heavy : this.light, c = z ? HEAVY : LIGHT, a = i * 3, b = i * 9;
      if (this.fresh) { for (let k = 0; k < 3; k++) { s.p[a + k] = e[12 + k]; s.v[a + k] = 0; } for (let k = 0; k < 9; k++) { s.q[b + k] = e[(k / 3 | 0) * 4 + k % 3]; s.w[b + k] = 0; } }
      for (let n = 0; n < steps; n++) { for (let k = 0; k < 3; k++) { s.v[a + k] += ((e[12 + k] - s.p[a + k]) * c.k - s.v[a + k] * c.d) * h; s.p[a + k] += s.v[a + k] * h; } for (let k = 0; k < 9; k++) { s.w[b + k] += ((e[(k / 3 | 0) * 4 + k % 3] - s.q[b + k]) * c.kr - s.w[b + k] * c.dr) * h; s.q[b + k] += s.w[b + k] * h; } }
      if (!z) stir = Math.max(stir, Math.hypot(e[12] - s.p[a], e[13] - s.p[a + 1], e[14] - s.p[a + 2])); M[0] = s.q[b]; M[1] = s.q[b + 1]; M[2] = s.q[b + 2]; M[4] = s.q[b + 3]; M[5] = s.q[b + 4]; M[6] = s.q[b + 5]; M[8] = s.q[b + 6]; M[9] = s.q[b + 7]; M[10] = s.q[b + 8]; M[12] = s.p[a]; M[13] = s.p[a + 1]; M[14] = s.p[a + 2]; put(D, at, M, I[i].elements); } }
    this.fresh = false; this.stir = stir; this.tex.needsUpdate = true;
  }
  dispose() { this.tex.dispose(); }
}
const M = new Float32Array(16); M[15] = 1;
/** Bone times its rest pose, stored as three rows. */
function put(D: Float32Array, at: number, a: ArrayLike<number>, b: ArrayLike<number>) { for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) D[at + r * 4 + c] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + (c === 3 ? a[12 + r] : 0); }
export const CLOTH_PARS = (sewn: boolean) => `${sewn ? 'attribute vec4 aOut;' : ''}attribute vec2 uv1;uniform sampler2D uLag;uniform float uLagN;uniform float uBreeze;uniform float uTime;
vec3 lagAt(float i,float row,vec4 p){int x=int(i)*3,y=int(row);return vec3(dot(texelFetch(uLag,ivec2(x,y),0),p),dot(texelFetch(uLag,ivec2(x+1,y),0),p),dot(texelFetch(uLag,ivec2(x+2,y),0),p));}`;
/** After skinning: the point moves towards its shadow, never into the body, never further than its cloth allows. */
export const CLOTH_MOVE = (sewn: boolean) => `
#ifdef USE_SKINNING
if(uv1.x>.004){float lw=uv1.x,hv=clamp(uv1.y,0.,1.);vec4 p0=bindMatrix*vec4(transformed0,1.);vec3 a=vec3(0.),b=vec3(0.);
if(hv<.98){a+=lagAt(skinIndex.x,0.,p0)*skinWeight.x;a+=lagAt(skinIndex.y,0.,p0)*skinWeight.y;a+=lagAt(skinIndex.z,0.,p0)*skinWeight.z;a+=lagAt(skinIndex.w,0.,p0)*skinWeight.w;}
if(hv>.02){b+=lagAt(skinIndex.x,1.,p0)*skinWeight.x;b+=lagAt(skinIndex.y,1.,p0)*skinWeight.y;b+=lagAt(skinIndex.z,1.,p0)*skinWeight.z;b+=lagAt(skinIndex.w,1.,p0)*skinWeight.w;}
vec3 L=(bindMatrixInverse*vec4(hv<.02?a:hv>.98?b:mix(a,b,hv),1.)).xyz-transformed;float far=${sewn ? 'mix(.060,.032,hv)*lw' : 'mix(.58,.30,hv)*min(1.,lw)'};
vec3 on=normalize(${sewn ? '(skinMatrix*vec4(aOut.xyz,0.)).xyz' : 'objectNormal'});vec3 g=L*${sewn ? 'lw*1.1' : 'min(1.7,lw*1.7)'};float ip=dot(g,on)*${sewn ? '1.' : 'side0'};if(ip<0.)g-=on*${sewn ? '1.' : 'side0'}*ip*.88;
float l=length(g);g*=l>1e-5?far*(1.-exp(-l/far))/l:0.;${sewn ? '' : 'g+=on*side0*lw*.008*uBreeze*(1.+sin(uTime*2.3+position.x*9.+position.y*5.));'}transformed+=g;}
#endif`;
