import * as T from 'three'; import type { Effects } from './fx'; import type { FightSim } from '../combat/sim'; import type { FightEvent } from '../combat/types'; import { sm, BALL, CONE } from './ruin';
/** What announces the boss: the shadow on the floor that hunts, the line he will come along, the places where stone will fall, and the ball he throws. Everything here is a warning first and a spectacle second, so it is always drawn, on every quality level. */
const GOLD = 0xffa81e;
export class Omen {
  group = new T.Group(); private spots: T.Mesh[] = []; private line: T.Mesh; private head: T.Mesh; private tail: T.Mesh; private stones: T.Mesh[] = []; private time = 0; private seen = 0; private charging = 0;
  constructor(private fx: Effects) {
    for (let i = 0; i < 7; i++) { const m = new T.Mesh(new T.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), sm('float r=length(o.xz);float a=atan(o.z,o.x);float w=.72+.10*sin(a*3.+t*1.7)+.08*sin(a*7.-t*2.3);float core=smoothstep(w,w*.25,r)*(.62+.30*p);float ring=smoothstep(.05,.0,abs(r-mix(1.,.12,p)))*smoothstep(0.,.25,p);float edge=smoothstep(.07,.0,abs(r-w*1.05))*(.35+.65*p)*(.6+.4*sin(t*(6.+p*26.)));vec3 l=c*(ring*1.5+edge*1.1);gl_FragColor=vec4(l*k,(core+max(ring,edge)*.5)*k*step(r,1.));', { blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor })); m.renderOrder = 2; m.position.y = .03 + i * .001; m.visible = false; m.frustumCulled = false; this.group.add(m); this.spots.push(m); }
    this.line = new T.Mesh(new T.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), sm('float e=smoothstep(1.,.86,abs(o.x));float b=smoothstep(.10,.0,abs(abs(o.x)-.92));float ch=smoothstep(.10,.0,abs(fract(o.z*4.-abs(o.x)*.35-t*3.2)-.5)-.16);float f=smoothstep(1.,.8,abs(o.z));vec3 l=c*(b*1.3+ch*(.25+.75*p))*(.6+.4*sin(t*(8.+p*30.)));gl_FragColor=vec4(l*k*f*e,(.34+.3*b)*k*f*e);', { blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor })); this.line.position.y = .034; this.line.visible = false; this.line.renderOrder = 2; this.line.frustumCulled = false; this.group.add(this.line);
    this.head = new T.Mesh(BALL, sm('float f=1.-abs(dot(normalize(N),normalize(W)));float e=fb(o.xy*4.+vec2(t*3.,-t*5.));vec3 x=mix(vec3(1.4,1.2,.8),c*1.3,clamp(f*1.4+e*.4-.2,0.,1.));float a=smoothstep(1.3,.3,f+e*.35);gl_FragColor=vec4(x*a,1.);')); this.tail = new T.Mesh(CONE, sm('float e=fb(vec2(u.x*9.,u.y*5.+t*9.));float a=smoothstep(.0,.9,u.y)*smoothstep(.25,.75,e+u.y*.45);gl_FragColor=vec4(c*a*1.3,1.);')); for (const m of [this.head, this.tail]) { m.visible = false; m.frustumCulled = false; m.renderOrder = 8; this.group.add(m); }
    for (let i = 0; i < 6; i++) { const m = new T.Mesh(fx.ruin.stoneShape, fx.ruin.mats[0]); m.visible = false; m.castShadow = true; this.group.add(m); this.stones.push(m); }
    for (const m of [...this.spots, this.line, this.head, this.tail]) ((m.material as T.ShaderMaterial).uniforms.c.value as T.Color).set(GOLD);
  }
  update(dt: number, sim: FightSim | null) {
    this.time += dt; const r = sim?.reign ?? null; let n = 0, s = 0; this.line.visible = this.head.visible = this.tail.visible = false;
    if (r) for (const m of r.marks) { const p = 1 - Math.max(0, m.t) / m.of; if (m.kind === 'line') { const L = this.line, u = (L.material as T.ShaderMaterial).uniforms; L.visible = true; L.position.x = m.x; L.position.z = m.z; L.rotation.y = Math.atan2(m.dx, m.dz); L.scale.set(m.r, 1, 6.2); u.t.value = this.time; u.p.value = p; u.k.value = Math.min(1, p * 6); continue; }
      if (n < this.spots.length) { const S = this.spots[n++], u = (S.material as T.ShaderMaterial).uniforms; S.visible = true; S.position.x = m.x; S.position.z = m.z; S.scale.setScalar(m.r * 1.12); u.t.value = this.time; u.p.value = p; u.k.value = Math.min(1, p * 8); }
      if (m.kind === 'rock' && s < this.stones.length) { const q = this.stones[s++]; q.visible = true; q.position.set(m.x, .2 + (Math.max(0, m.t) / m.of) ** 1.4 * 9, m.z); q.scale.setScalar(.34); q.rotation.set(this.time * 3 + s, this.time * 2, 0); } }
    for (; n < this.spots.length; n++) this.spots[n].visible = false; for (; s < this.stones.length; s++) this.stones[s].visible = false;
    // the ball grows in his hand before it is thrown
    if (r && r.id === 'blast' && !r.ball && r.f > 8 && r.f < 62 && sim!.a[1].st === 'reign') { const u = (r.f - 8) / 54; this.head.visible = true; this.head.position.copy(this.at); this.head.scale.setScalar((.05 + .30 * u * u) * (1 + .12 * Math.sin(this.time * 50))); (this.head.material as T.ShaderMaterial).uniforms.t.value = this.time; if (Math.random() < .5) this.fx.arcs.add(this.at, V.set(this.at.x + (Math.random() - .5) * 1.4, Math.max(.05, this.at.y + (Math.random() - .5) * 1.4), this.at.z + (Math.random() - .5) * 1.4), .02 + .03 * u, .14, .25, GOLD); this.fx.light(this.at, GOLD, 3 + 8 * u, 8); }
    if (r?.ball) { const b = r.ball, g = .46 * Math.min(1, b.f / 5 + .4); this.head.visible = this.tail.visible = true; for (const m of [this.head, this.tail]) { m.position.set(b.x, 1.15, b.z); (m.material as T.ShaderMaterial).uniforms.t.value = this.time; } this.head.scale.setScalar(g * (1 + .07 * Math.sin(this.time * 45))); this.tail.rotation.set(0, Math.atan2(b.dx, b.dz), 0); this.tail.scale.set(g * .95, g * .95, g * 4.6); this.fx.puff('gold', { x: b.x, y: 1.15, z: b.z }, 2, 1.4); if (Math.random() < .5) this.fx.dust(b.x, b.z, 1, 2.2); }
    // while he is up there the shadow drags dust along, so it can be seen on a dark floor too
    if (sim && sim.a[1].st === 'gone' && dt > 0) { const b = sim.a[1]; this.seen += dt; if (this.seen > .05) { this.seen = 0; this.fx.dust(b.x, b.z, 1, .8); if (Math.random() < .4) this.fx.puff('gold', { x: b.x + (Math.random() - .5), y: .1, z: b.z + (Math.random() - .5) }, 1, .4); } }
    if (this.charging > 0) { this.charging -= dt; const h = V.copy(this.at); for (let i = 0; i < 3; i++) { const a = Math.random() * 6.28, y = (Math.random() - .5) * 2, d = 1.5; this.fx.parts.emit(true, { x: h.x + Math.cos(a) * d, y: h.y + y, z: h.z + Math.sin(a) * d, vx: -Math.cos(a) * d * 3, vy: -y * 3, vz: -Math.sin(a) * d * 3, s0: .06, s1: .02, r: 1.9, g: 1.1, b: .3, a: .8, life: .33, kind: 2 }); } }
  }
  /** Where the hand that gathers the blast is. */ at = new T.Vector3();
  event(e: Extract<FightEvent, { t: 'reign' }>) {
    const F = this.fx, R = F.ruin, { x, z } = e, big = (k: number, up = 1) => { F.quake(x, z, k); R.cracks(x, z, GOLD, .8 + k * .3, .5, 2.4); R.heave(x, z, .8 + k * .4, Math.round(9 + k * 6), .3 + k * .25, 2.6); R.rocks(x, z, Math.round(14 + k * 14), 4 + k * 2, { up, r: .7 }); R.wave(x, 0, z, GOLD, 5 + 3 * k, .8); F.light({ x, y: 1.2, z }, GOLD, 12 * k, 3); };
    switch (e.on) {
      case 'start': R.dim(.42, 0xffb050); if (e.id === 'blast') this.charging = 1.0; F.charge[1] = 1; break;
      case 'leap': F.quake(x, z, .7); R.rocks(x, z, 14, 5); R.cracks(x, z, GOLD, .7, .4, 1.6); R.column(x, z, GOLD, .7, .8); R.sky('split', GOLD, F.yaw, .7, .5); R.dim(.62, 0xffa040); break;
      case 'smoke': F.puff('shadow', { x, y: .8, z }, 30, 2); F.puff('gold', { x, y: .8, z }, 20, 2); break;
      case 'gone': if (e.id === 'pursuit') { F.puff('shadow', { x, y: 1, z }, 34, 2.2); F.puff('gold', { x, y: 1, z }, 14, 2.4); } break;
      case 'circle': { F.shake = Math.max(F.shake, .06); const a = Math.random() * 6.28; F.arcs.add(new T.Vector3(x + Math.cos(a) * 5, 12, z + Math.sin(a) * 5), new T.Vector3(x, 8, z), .10, .3, .3, GOLD); F.wash(.9, .8, .62, .5); for (let i = 0; i < 8; i++) F.dust(x + (Math.random() - .5) * 2, z + (Math.random() - .5) * 2, 1, 2); break; }
      case 'lock': R.column(x, z, GOLD, .45, .62); F.shake = Math.max(F.shake, .08); break;
      case 'fall': R.wave(x, 4, z, GOLD, 3, .3); break;
      case 'impact': big(e.id === 'skyfall' ? 1.35 : e.id === 'earth' ? 1.1 : .7, 1.2); if (e.id === 'skyfall') { R.column(x, z, GOLD, 1.5, .8); F.wash(1.35, 1.15, .8, .25); } break;
      case 'crack': R.heave(x, z, .42, 5, .75, 1.7); R.rocks(x, z, 7, 5, { r: .4 }); F.dust(x, z, 9, 2.6); F.puff('gold', { x, y: .3, z }, 10, 3); F.light({ x, y: .6, z }, GOLD, 9, 6); F.shake = Math.max(F.shake, .12); if (Math.random() < .5) R.cracks(x, z, GOLD, .42, .25, 1.4); break;
      case 'throw': F.shake = Math.max(F.shake, .2); R.wave(x, .6, z, GOLD, 3, .4); F.light({ x, y: 1.3, z }, GOLD, 18, 3); this.charging = 0; break;
      case 'burst': big(.9); F.puff('gold', { x, y: 1.1, z }, 50, 6); R.column(x, z, GOLD, .9, .6); break;
      case 'appear': F.puff('shadow', { x, y: 1, z }, 22, 1.8); F.puff('gold', { x, y: 1.4, z }, 10, 1.6); F.light({ x, y: 1.4, z }, GOLD, 5, 5); break;
      case 'swing': F.dust(x + (e.dx ?? 0) * .6, z + (e.dz ?? 0) * .6, 6, 2); break;
      case 'roar': F.shake = Math.max(F.shake, .42); F.hitPulse = 2; R.wave(x, .2, z, GOLD, 11, 1.2); R.wave(x, 1, z, 0xffe0a0, 8, .7); R.cracks(x, z, GOLD, 1.3, .7, 2.6); R.rocks(x, z, 26, 6, { r: 1.2 }); F.dust(x, z, 40, 6); R.dim(.7, 0xff9030); for (let i = 0; i < 5; i++) F.ripple({ x, y: 1.6, z }, 2 + i * 1.6, .6, .35 + i * .12, [1.2, .8, .35]); break;
      case 'rock': F.quake(x, z, .32); R.rocks(x, z, 9, 4, { r: .4 }); break;
      case 'aim': F.dust(x, z, 10, 2.4); F.shake = Math.max(F.shake, .06); break;
      case 'dive': F.puff('gold', { x, y: 1.6, z }, 30, 3); R.wave(x, .8, z, GOLD, 3, .4); break;
      case 'strike': F.shake = Math.max(F.shake, .3); F.puff('gold', { x, y: 1, z }, 36, 5); R.wave(x, .4, z, GOLD, 5, .6); break;
      case 'land': big(.6); break;
      case 'broken': F.puff('gold', { x, y: 1.4, z }, 40, 4); this.charging = 0; F.hitPulse = 1.4; break;
      case 'end': R.dim(F.lasting ? .30 : 0, 0xffb050); R.sky(F.lasting ? 'split' : null, GOLD, F.yaw, .55, 1.2); this.charging = 0; break; }
  }
  /** Same idea as in Ruin.warm. */ warm() { const L = [this.spots[0], this.line, this.head, this.tail].map(m => [m, m.scale.clone()] as const); L.forEach(([m]) => { m.visible = true; m.scale.setScalar(.0001); }); return () => L.forEach(([m, c]) => { m.visible = false; m.scale.copy(c); }); }
  clear() { this.charging = 0; this.update(0, null); }
}
const V = new T.Vector3();
