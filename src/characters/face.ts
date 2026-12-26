import type { Mesh } from 'three';
type Shape = Record<string, number>;
/** Expressions are weights on the model's 33 facial blend shapes. `X` without a side drives both `XLeft` and `XRight`. */
const E: Record<string, Shape[]> = {
  attack: [{ BrowDown: 1.2, EyeSquint: .6, NoseSneer: .6, MouthPress: .9, JawForward: .4 }, { BrowDown: 1.2, EyeSquint: .4, NoseSneer: .9, MouthStretch: .5, MouthLowerDown: .5, JawOpen: .12 }],
  heavy: [{ BrowDown: 1.4, NoseSneer: 1.3, JawOpen: .75, MouthUpperUp: 1, MouthLowerDown: 1, MouthStretch: .7, EyeWide: .3 }, { BrowDown: 1.3, NoseSneer: 1.1, JawOpen: .55, MouthStretch: 1, MouthLowerDown: 1.1, EyeSquint: .5, CheekSquint: .5 }],
  hurt: [{ EyeBlink: .8, BrowDown: 1.2, CheekSquint: 1, MouthStretch: 1, MouthLowerDown: .7, JawOpen: .15, NoseSneer: .7 }, { EyeBlinkLeft: 1, EyeBlinkRight: .4, BrowDown: 1, NoseSneerLeft: 1, MouthUpperUpLeft: .9, MouthFrown: .8, JawOpen: .28, JawLeft: .6 }, { EyeSquint: 1, BrowInnerUp: .8, JawOpen: .42, MouthFrown: 1, MouthLowerDown: .5, JawRight: .6 }],
  hurtHeavy: [{ EyeBlink: 1, BrowDown: 1.3, NoseSneer: 1.2, JawOpen: .8, MouthStretch: 1.2, MouthUpperUp: .9, MouthLowerDown: 1, CheekSquint: 1.2 }, { EyeBlinkLeft: 1, EyeBlinkRight: .7, BrowInnerUp: 1, JawOpen: .95, MouthStretch: .8, JawLeft: 1, MouthFrown: .7 }],
  dazed: [{ EyeBlinkLeft: .62, EyeBlinkRight: .42, BrowInnerUp: 1, JawOpen: .42, MouthFrown: .5, JawLeft: .4 }], block: [{ EyeSquint: 1, BrowDown: 1.1, MouthPress: 1, CheekSquint: .8, NoseSneer: .3 }, { EyeBlink: .5, BrowDown: 1.2, MouthStretch: .7, CheekSquint: .8 }],
  frozen: [{ EyeWide: 1, BrowInnerUp: 1, JawOpen: .3, MouthStretch: 1 }], effort: [{ BrowDown: .7, EyeSquint: .3, MouthPucker: .7, CheekPuff: .3 }], ko: [{ EyeBlink: 1, BrowInnerUp: .4, JawOpen: .35, MouthFrown: .3 }],
};
interface Persona { idle: Shape; low: Shape; charge: Shape; roar: Shape; smirk: Shape; win: Shape; blink: number; gain: number }
/** Zaryab wears everything on his face. Aya gives away as little as possible. */
export const PERSONA: Record<string, Persona> = {
  zaryab: { idle: { BrowDown: .75, EyeSquint: .3, NoseSneer: .22, JawForward: .3, MouthPress: .25 }, low: { BrowDown: .8, NoseSneer: .5, JawOpen: .3, MouthStretch: .4 }, charge: { BrowDown: 1.5, NoseSneer: 1.2, MouthStretch: 1, MouthLowerDown: .9, JawForward: .6, EyeWide: .5 }, roar: { BrowDown: 1.5, NoseSneer: 1.5, JawOpen: 1.1, MouthUpperUp: 1.2, MouthLowerDown: 1.1, MouthStretch: .9, EyeWide: .5 }, smirk: { MouthSmileLeft: 1.1, MouthSmileRight: .3, BrowDown: .5, CheekSquintLeft: .5 }, win: { MouthSmile: 1.2, CheekSquint: .7, JawOpen: .18, BrowOuterUp: .4 }, blink: 3.2, gain: 1.05 },
  aya: { idle: { BrowDown: .32, EyeSquint: .22, MouthPress: .2 }, low: { BrowDown: .5, EyeSquint: .4, JawOpen: .16, BrowInnerUp: .3 }, charge: { EyeBlink: .85, BrowDown: .4, MouthPucker: .5 }, roar: { BrowDown: 1.3, EyeWide: .7, JawOpen: .8, MouthLowerDown: .8, MouthStretch: .5, NoseSneer: .7 }, smirk: { MouthSmileRight: .7, EyeSquint: .4, BrowOuterUpLeft: .5 }, win: { MouthSmile: .5, EyeSquint: .35, BrowInnerUp: .3 }, blink: 4.6, gain: .85 },
};
export class Face {
  private meshes: Mesh[] = []; private cur: number[] = []; private vel: number[] = []; private goal: number[] = []; private names: Record<string, number> = {}; private hold = 0; private held: Shape | null = null; private prio = 0; private blinkT = 1; private t = 0; private last = ''; persona: Persona; mood: 'idle' | 'low' | 'block' | 'charge' | 'roar' | 'win' | 'ko' | 'dazed' | 'frozen' | 'effort' = 'idle'; talk = 0; breath = 0;
  constructor(id: string, meshes: Mesh[]) { this.persona = PERSONA[id] ?? PERSONA.zaryab; this.meshes = meshes.filter(m => m.morphTargetInfluences?.length); const m = this.meshes[0]; if (m) { this.names = m.morphTargetDictionary!; this.cur = m.morphTargetInfluences!.map(() => 0); this.vel = [...this.cur]; this.goal = [...this.cur]; } }
  get supported() { return this.meshes.length > 0; }
  /** Play a reaction for `sec`. A stronger reaction replaces a weaker one; the variant never repeats back to back. */
  play(kind: keyof typeof E | 'smirk' | 'roar' | 'charge', sec: number, prio = 1, side = 0) { if (this.hold > 0 && prio < this.prio) return; let s: Shape; const P = this.persona as any; if (P[kind]) s = P[kind]; else { const v = E[kind]; let i = Math.floor(Math.random() * v.length); if (v.length > 1 && this.last === kind + i) i = (i + 1) % v.length; this.last = kind + i; s = v[i]; } const k = .85 + Math.random() * .3; this.held = Object.fromEntries(Object.entries(s).map(([n, x]) => [n, x * k])); if (side) this.held[side > 0 ? 'JawLeft' : 'JawRight'] = .8; this.hold = sec; this.prio = prio; }
  private add(s: Shape, w: number) { for (const k in s) for (const n of k in this.names ? [k] : [k + 'Left', k + 'Right']) if (n in this.names) this.goal[this.names[n]] += s[k] * w; }
  update(dt: number, energy: number) {
    if (!this.supported) return; this.t += dt; this.goal.fill(0); const P = this.persona; const base = this.mood === 'idle' ? P.idle : this.mood === 'low' ? P.low : this.mood === 'charge' ? P.charge : this.mood === 'roar' ? P.roar : this.mood === 'win' ? P.win : (E as any)[this.mood][0];
    if (this.hold > 0) { this.hold -= dt; const w = Math.min(1, this.hold / .16); this.add(this.held!, w * P.gain); this.add(base, 1 - w); } else { this.prio = 0; this.add(base, 1); }
    const n = Math.sin(this.t * 1.7) * .5 + Math.sin(this.t * 2.9 + 1) * .5; this.add({ BrowDown: n * .06, MouthPress: n * .05 }, 1); const br = Math.max(0, Math.sin(this.breath)); this.add({ JawOpen: br * (.05 + .30 * energy), NoseSneer: br * .10 * energy, MouthPucker: Math.max(0, -Math.sin(this.breath)) * .25 * energy }, this.mood === 'ko' ? 0 : 1); if (this.talk > .02) this.add({ JawOpen: this.talk * .8, MouthLowerDown: this.talk * .4 }, 1);
    this.blinkT -= dt; if (this.blinkT < 0) { if (this.blinkT < -.13) this.blinkT = P.blink * (.5 + Math.random()); else if (this.mood !== 'win') this.add({ EyeBlink: 1.0 }, Math.sin(-this.blinkT / .13 * Math.PI)); }
    const fast = this.hold > 0; const st = fast ? 900 : 190, dp = fast ? 48 : 26; const steps = Math.max(1, Math.ceil(dt / .009)), h = dt / steps; for (let i = 0; i < this.cur.length; i++) { for (let k = 0; k < steps; k++) { this.vel[i] += ((this.goal[i] - this.cur[i]) * st - this.vel[i] * dp) * h; this.cur[i] += this.vel[i] * h; } if (this.cur[i] < 0) { this.cur[i] = 0; this.vel[i] = 0; } else if (this.cur[i] > 1.6) this.cur[i] = 1.6; }
    for (const m of this.meshes) for (let i = 0; i < this.cur.length; i++) m.morphTargetInfluences![i] = this.cur[i];
  }
  weight(name: string) { return this.cur[this.names[name]] ?? 0; }
}
