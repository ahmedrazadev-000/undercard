import { I, type InputBits, type Move, type MoveId } from '../combat/types';
import type { FightSim } from '../combat/sim'; import { threat } from '../combat/reign'; import { HIDDEN, STEPS } from '../characters/hidden';

export interface AiLevel { name: string; /** Frames before it notices what you did. */ delay: number; block: number; lowRead: number; attack: number; combo: number; special: number; tech: number; idle: number; /** Hits back after a blocked or missed attack. */ punish: number; /** Notices habits and prepares the answer. */ read: number; /** Attacks someone who is getting up or hiding behind a guard. */ press: number }
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
/** Every opponent plays by the same rules as you: same damage, same health, no reading of keys. `t` runs from 0 (first fight) to 1 and only changes how well they think. */
export const strength = (t: number, name = ''): AiLevel => { t = Math.max(0, Math.min(1, t)); return { name, delay: Math.round(mix(29, 10, Math.pow(t, .8))), block: mix(.36, .89, t), lowRead: mix(.08, .80, t), attack: mix(.26, .82, t), combo: mix(.06, .97, t), special: mix(.12, .90, t), tech: mix(.04, .75, t), idle: mix(.46, .0, Math.pow(t, .6)), punish: mix(.12, .95, Math.pow(t, .85)), read: mix(.46, .98, Math.pow(t, .7)), press: mix(.05, .90, t) }; };
/** Single fights use one fixed level. */
export const AI_LEVELS: AiLevel[] = [strength(.08, 'Rookie'), strength(.36, 'Contender'), strength(.66, 'Champion'), strength(.92, 'Meridian')];
/** The climb: every fight is a step harder than the one before. The chosen difficulty sets where it starts and how high it goes. */
const START = [.0, .07, .28, .52], TOP = [.55, .80, .93, 1];
export const ladder = (difficulty: number, fight: number): AiLevel => { const d = Math.max(0, Math.min(3, difficulty)); return strength(mix(START[d], TOP[d], Math.min(1, fight / 8)), `Level ${fight + 1}`); };
export const BOSS_LEVEL: AiLevel = strength(.95, 'Impossible');
export const bossLevel = (difficulty: number): AiLevel => strength([.74, .90, .97, 1][Math.max(0, Math.min(3, difficulty))], 'Impossible');

/** How each fighter likes to fight. Every habit is also a weakness, and the card before the match hints at it. */
interface Way { poke: number; upper: number; low: number; kick: number; cross: number; grab: number; big: number; push: number; guard: number; step: number; far: number }
const W = (w: Partial<Way>): Way => ({ poke: 30, upper: 13, low: 13, kick: 12, cross: 10, grab: 8, big: 10, push: 1, guard: 1, step: 1, far: 1, ...w });
export const WAY: Record<string, Way> = {
  zaryab: W({ poke: 38, big: 16, push: 1.35, guard: .8 }), aya: W({ poke: 24, low: 16, push: .75, guard: 1.2, far: 1.5 }), dorian: W({ poke: 46, cross: 18, low: 6, push: 1.25, step: .6 }), seoyeon: W({ kick: 24, big: 18, low: 16, poke: 16, step: 1.4 }),
  matteo: W({ poke: 24, low: 20, upper: 15, cross: 16, push: 1.05, guard: .95, step: 1.8, far: 1.4 }), camille: W({ low: 24, kick: 18, step: 1.9, poke: 22 }), vikram: W({ cross: 22, upper: 18, poke: 26, step: .6 }), thiago: W({ low: 24, kick: 20, big: 16, poke: 14, step: 1.6 }),
  lin: W({ poke: 24, upper: 16, push: .7, guard: 1.15 }), nadia: W({ low: 20, poke: 24, push: .8, far: 1.7 }), titan: W({ poke: 24, cross: 20, guard: 1.1, step: .5 }), vorga: W({ poke: 22, big: 18, low: 14, push: 1.05, step: .4, far: 1.3 }), drakor: W({ poke: 22, grab: 14, upper: 14, push: 1.15, step: .8 }), magnar: W({ poke: 24, big: 16, low: 14, guard: 1.05, step: .3 }), volt: W({ poke: 30, low: 18, kick: 20, push: 1.15, step: 2.2, far: 1.5, guard: .8 }), iron: W({ poke: 24, big: 16, push: 1.0, guard: 1.2, step: .3 }), star: W({ poke: 40, kick: 20, upper: 16, push: 1.25, step: 1.1 }), rime: W({ poke: 22, cross: 18, low: 14, push: .85, guard: 1.1, step: .4, far: 1.5 }), beast: W({ poke: 34, big: 16, low: 16, push: 1.4, guard: .65, step: 1.2 }), ahmed: W({ upper: 16, low: 14, grab: 11, push: 1.15 }),
};
interface Snap { move: MoveId | null; st: string; f: number; d: number; y: number; m: Move | null }
type Step = [InputBits, number];

/** Plays through the same inputs as a person. It sees the opponent `delay` frames late and never reads key presses. It does feel its own body at once: a blow it blocked, a punch that landed. */
export class AiController {
  private seen: Snap[] = []; private plan: Step[] = []; private seed: number; private guard = 0; private guardLow = false; private judged = -99; private habits: MoveId[] = []; private wait = 0; private owed = 0; private felt = false; private route: MoveId[] = []; private guardy = 0; private rush = 0; private duck = 0; private expect: Move | null = null; private expectT = 0; private oki = false; private count: Record<string, number> = {};
  /** Boss: remembers the whole match and needs fewer repeats before he answers. */ study = false;
  private feared = -1; private hush = 200; /** Which hidden moves it has thrown, newest first, so it does not repeat itself. */ private used: string[] = [];
  constructor(private p: 0 | 1, public level: AiLevel, seed = 1) { this.seed = seed >>> 0 || 1; }
  private rnd() { let t = (this.seed += 0x6d2b79f5); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
  private do(...s: Step[]) { for (const [b, n] of s) this.plan.push([b, n]); }
  private key(id: MoveId): Step[] { return id === 'low' ? [[I.CROUCH, 1], [I.CROUCH | I.RK, 2]] : id === 'upper' ? [[I.CROUCH, 1], [I.CROUCH | I.RP, 2]] : id === 'special2' ? [[I.CROUCH, 1], [I.CROUCH | I.SPECIAL, 2]] : [[{ lp: I.LP, rp: I.RP, lk: I.LK, rk: I.RK, throw: I.LP | I.RP, special1: I.SPECIAL, ultimate: I.ULT }[id as string] ?? I.LP, 2]]; }
  /** Start an attack and decide how far to take it if it lands. */
  private go(id: MoveId, chance = this.level.combo) { this.do(...this.key(id)); this.route = []; if (this.rnd() < chance) { const r = this.rnd(), end: MoveId = r < .45 ? 'special1' : r < .8 ? 'rk' : 'low'; this.route = id === 'lp' ? (r < .22 ? ['upper'] : ['rp', 'lk', end]) : id === 'rp' ? (r < .4 ? ['low', 'special1'] : ['lk', end]) : id === 'lk' ? [r < .5 ? 'rk' : 'special1'] : id === 'low' ? ['special1'] : id === 'upper' ? ['ultimate'] : []; } }
  /** A hidden move, if one suits the moment. Beginners know the first two and rarely remember them; the best know all five. `big` asks for a finisher, `answer` for one that turns a blow aside. */
  private secret(sim: FightSim, d: number, want: 'any' | 'big' | 'answer' | 'far' = 'any'): boolean {
    const p = this.p, me = sim.a[p], M = sim.defs[p].moves, L = this.level, know = L.special < .35 ? 2 : L.special < .6 ? 3 : 5; if (this.hush > 0 || me.breath < 30) return false;
    const fit = HIDDEN.filter((id, i) => { const m = M[id]; if (i >= know || me.hcd[i] > 0 || this.used[0] === id) return false; const run = m.input!.startsWith('FF'), reach = m.blink ? 2.4 : run ? 2.6 : m.input!.startsWith('CF') ? 2.0 : (m.lunge ?? .4) + 1.0; if (d > reach) return false; return want === 'answer' ? !!m.parry : want === 'far' ? run || !!m.blink || m.input!.startsWith('CF') : want === 'big' ? m.damage > 105 && !m.parry : !m.parry && !run; });
    if (!fit.length) return false; const id = fit[Math.floor(this.rnd() * fit.length)]; this.used = [id, ...this.used].slice(0, 3); this.hush = Math.round(mix(900, sim.opt.boss && p === 1 ? 260 : 380, L.special) * (.7 + this.rnd() * .6)); this.route = []; this.plan = []; this.do(...STEPS[M[id].input!], [0, 4]); return true;
  }
  /** The best reply to an attack that left the opponent open for `gap` frames. */
  private hitBack(gap: number, moves: Record<MoveId, Move>, d: number) { this.plan = []; if (d > 1.45) { this.go(gap > moves.rk.startup - 2 ? 'rk' : 'lk'); return; } this.go(gap >= moves.upper.startup - 1 && this.rnd() < .7 ? 'upper' : gap >= moves.rp.startup && this.rnd() < .4 ? 'rp' : 'lp', Math.max(this.level.combo, this.level.punish * .8)); }

  private way = 0; private wayT = -99;
  /** What it presses. It finishes a step before it goes the other way, so it never twitches back and forth. */
  next(sim: FightSim): InputBits { const b = this.think(sim), m = b & 15; if (!m || b & ~(15 | I.DASH) || sim.phase !== 'fight') return b; if (m !== this.way && sim.frame - this.wayT < 16 && !(b & I.DASH)) return 0; this.way = m; this.wayT = sim.frame; return b; }
  private think(sim: FightSim): InputBits {
    const p = this.p, me = sim.a[p], op = sim.a[1 - p], def = sim.defs[p], od = sim.defs[1 - p], L = this.level, d = sim.dist() - (me.sword ? .34 : 0), way = WAY[def.id] ?? WAY.ahmed;
    this.seen.push({ move: op.move, st: op.st, f: op.f, d, y: op.y, m: op.move ? od.moves[op.move] : null }); if (this.seen.length > 44) this.seen.shift(); const s = this.seen[Math.max(0, this.seen.length - 1 - L.delay)]; if (sim.phase !== 'fight') { this.plan = []; this.guard = this.wait = 0; this.route = []; this.expect = null; return 0; }
    if (d < 2) this.guardy += ((s.st === 'block' || s.st === 'blockstun' ? 1 : 0) - this.guardy) * .012; if (d < 2.2) this.rush += ((s.st === 'attack' ? 1 : 0) - this.rush) * .010; if (this.expectT > 0 && --this.expectT === 0) this.expect = null;
    if (this.hush > 0) this.hush--; const wary = Math.max(0, Math.min(1, (this.rush - .24) * 6)) * L.read; const free = ['idle', 'walkF', 'walkB', 'block', 'crouch', 'side', 'dashF', 'dashB', 'run'].includes(me.st);

    // ---- a great power of the boss: see it coming, or not
    if (p === 0 && sim.reign) { const q = threat(sim); if (q && q.id !== this.feared && q.t < 26) { this.feared = q.id; if (this.rnd() < mix(.25, .92, L.block)) { this.plan = []; this.guard = 0; if (free) { if (q.how === 'side' && q.t > 5) this.do([this.rnd() < .5 ? I.L : I.R, 26]); else if (q.how === 'jump' && q.t < 14) this.do([I.JUMP, 3]); else if (q.how === 'jump') { this.feared = -1; } else { this.guard = 30; this.guardLow = false; } } } } if (op.st === 'gone' && !this.plan.length && this.guard <= 0) return this.rnd() < .1 ? (this.rnd() < .5 ? I.L : I.R) : 0; }
    if (p === 0 && sim.reign?.guard === 'open' && sim.reign.seen && free && !this.plan.length && !sim.reign.ball && !sim.reign.wave) { if (d > 1.3 && d < 3) return I.F; if (d <= 1.3 && this.rnd() < L.punish * .3) this.hitBack(24, def.moves, d); }
    // ---- noticing: one decision for every attack it has seen
    const id = sim.frame - s.f; if (s.st === 'attack' && s.m && Math.abs(id - this.judged) > 3) {
      this.judged = id; this.habits = [s.move!, ...this.habits].slice(0, 6); this.count[s.move!] = (this.count[s.move!] ?? 0) + 1; const same = this.habits.filter(x => x === s.move).length, need = this.study && sim.bossPhase > 1 ? 2 : L.read > .75 ? 3 : L.read > .45 ? 3 : 4;
      if (same >= need && !s.m.cost && this.rnd() < L.read) { this.expect = s.m; this.expectT = 100; }
      if (s.d < 2.4 && free && !this.expect && this.rnd() < mix(L.block * way.guard, 1, wary * .92)) { this.plan = []; if (this.rnd() < .14 * way.step) this.do([this.rnd() < .5 ? I.L : I.R, 10]); else { this.guard = 30; this.guardLow = s.m.height === 'low' && this.rnd() < mix(L.lowRead, 1, wary * .4); } }
    }

    // ---- things it feels at once
    if (me.st === 'blockstun') { if (!this.felt) { this.felt = true; const m = op.move ? od.moves[op.move] : null; const gap = m ? -(m.blockAdv - op.stale * 3) : 0; this.owed = gap >= 5 && this.rnd() < mix(L.punish, 1, wary * .75) ? gap : 0; } if (this.owed && me.dur - me.f <= 2) { this.guard = 0; this.hitBack(this.owed, def.moves, d); this.owed = 0; } }
    else { this.felt = false; if (this.owed && free) this.owed = 0; }
    if (me.st === 'attack' && me.contact && this.route.length && me.f > me.contact) { const n = this.route[0], c = def.moves[me.move!].cancel; if (op.st === 'blockstun') { this.route = []; } else if (c?.includes(n) && (!def.moves[n].cost || (me.meter >= def.moves[n].cost! && (n !== 'special1' || me.cd1 <= 0) && (n !== 'ultimate' || !me.ultUsed)))) { this.route.shift(); this.plan = []; this.do(...this.key(n)); } else this.route = []; }
    if (me.st === 'attack' && me.move === 'upper' && me.contact && op.st === 'air' && !this.plan.length && this.rnd() < L.combo * .3) { this.route = ['rp', 'rk']; this.do([0, Math.max(1, 30 - me.f)], [I.F, 12], [I.LP, 2]); }
    if (me.st === 'thrown') return me.f > 6 && this.rnd() < L.tech * .25 ? I.LP | I.RP : 0; if (me.st === 'down') return this.rnd() < mix(.03, .3, L.tech) ? I.B : 0;
    if (me.st === 'getup' && me.f > 34 && !this.plan.length && this.guard <= 0 && this.rnd() < L.block * .2) { this.guard = 24; this.guardLow = this.rnd() < .35; }

    // ---- a habit it has recognised: wait for it, then answer
    if (this.duck > 0) { this.duck--; if (!free) this.duck = 0; else if (s.st === 'attack' && s.f <= 3 && s.m?.height === 'high') { this.duck = 0; this.plan = []; this.go('upper', Math.max(L.combo, .3)); } else return I.CROUCH; }   // stay under it until the punch has gone over
    if (this.expect && free && d < 1.9 && !this.plan.length && me.st !== 'side') { const e = this.expect; this.guard = 0; this.expectT = Math.min(this.expectT, 60); if (this.rnd() < L.special * .3 && this.secret(sim, d, 'answer')) return 0; const r = this.rnd(), room = e.startup + e.active;
      if (e.height === 'high' && L.delay <= 14 && d < 1.2 && r < .4) { this.duck = 40; return I.CROUCH; } if (e.height === 'throw') this.do(...(r < .55 ? [[I.B, 8], [I.LK, 2], [0, 8]] : [[I.LP, 2], [0, 6]]) as Step[]);
      else if (r < .28 * way.step) this.do([r < .14 ? I.L : I.R, 11], [I.RP, 2], [0, 6]); else { this.guard = Math.min(34, room + 12); this.guardLow = e.height === 'low'; this.owed = 0; }
      if (this.rnd() > L.read) this.expect = null; }
    if (this.guard > 0) { this.guard--; if (s.st !== 'attack' && !this.expect && this.guard > 5) this.guard = 5; if (free || me.st === 'blockstun') { if (!(me.st === 'blockstun' && this.plan.length)) return I.BLOCK | (this.guardLow ? I.CROUCH : 0); } }
    // ---- a big miss right in front of it
    if (free && !this.plan.length && s.st === 'attack' && s.m && s.d < 1.8 && op.st === 'attack' && s.f > s.m.startup + s.m.active && this.rnd() < L.punish * .5) { const left = s.m.startup + s.m.active + s.m.recovery - s.f - L.delay; if (left > 6 && d < 1.7) { if (!(left > 16 && this.rnd() < L.special * .5 && this.secret(sim, d, 'big'))) this.hitBack(left, def.moves, d); } }
    const fire = sim.projectiles.find(q => q.owner !== p && ['fireball', 'lance', 'orb', 'surge', 'hail'].includes(q.kind) && q.f > Math.min(L.delay, q.kind === 'lance' ? 8 : 99)); if (fire && free && this.rnd() < L.block * .25) return fire.kind === 'surge' && this.rnd() < .6 ? I.JUMP : this.rnd() < .5 ? I.L : I.R;
    if (free && s.st === 'jump' && s.y > .3 && d < 1.7 && !this.plan.length && this.rnd() < L.punish * .12) this.go('upper');

    if (this.plan.length) { const h = this.plan[0], b = h[0]; if (--h[1] <= 0) this.plan.shift(); return b; }
    const el = def.element, sp1 = me.meter >= 20 && me.cd1 <= 0, sp2 = me.meter >= 35 && me.cd2 <= 0;
    if (el === 'gravity' && sp1 && free && s.d < 1.7 && ((s.st === 'attack' && s.f < (s.m?.startup ?? 0)) || (this.expect && this.expect.height !== 'throw')) && this.rnd() < L.special * .10) { this.do([I.SPECIAL, 2]); return 0; }   // Lin waits for the punch, then turns it round
    if (!free) return 0;
    // ---- meeting someone who is getting up
    if (op.st === 'down') { this.oki = this.rnd() < L.press ? true : this.oki; if (this.oki) return d > 1.15 ? I.F : 0; } if (op.st === 'getup') { if (this.oki) { if (d > 1.1) return I.F; if (op.f >= 37) { this.oki = false; const r = this.rnd(); this.go(r < .4 ? 'low' : r < .65 ? 'throw' : 'lk'); } return 0; } } else if (op.st !== 'down') this.oki = false;
    if (this.wait > 0) { this.wait--; return 0; }
    if (me.hp < def.health * .25 && !me.rageUsed && this.rnd() < .03 + L.special * .05) return I.RAGE;
    const r = this.rnd(), power = this.rnd() < L.special;
    if (me.meter >= 100 && !me.ultUsed && power && d < 3.2 && (s.st === 'attack' || s.st === 'hitstun' || this.rnd() < .12)) { this.do([I.ULT, 2]); return 0; }
    if (this.rnd() < L.idle * .5) { this.wait = 8 + (this.rnd() * 26 | 0); return 0; }
    if (d > 1.7 && (el === 'shadow' || el === 'smoke' || el === 'metal') && sp1 && power && r < .30) { this.do([I.SPECIAL, 2]); if (el === 'metal') this.do([0, 34], [I.LP, 2], [0, 10], [I.RP, 2], [0, 14], [I.LK, 2]); return 0; }
    // ---- a sword is drawn early, when there is room for it, and now and then put back to surprise with the hands
    if (def.sword && !me.sword && ((d > 1.3 && d < 3 && r < .10 + L.special * .22) || (d < 1.3 && r < .05))) { this.do([I.STANCE, 2], [0, 6]); return 0; } if (def.sword && me.sword && d > 3 && r < .02) { this.do([I.STANCE, 2], [0, 40]); return 0; }
    if (def.sword && me.sword && s.st === 'attack' && s.d < 1.9 && s.f < (s.m?.startup ?? 0) && r < L.punish * .16) { this.do([I.B, 3], [I.B | I.RP, 2], [0, 8]); return 0; }
    if (d > 1.4 && d < 2.6 && this.rnd() < L.special * .07 && this.secret(sim, d, 'far')) return 0;
    if (d > 2.5) { if (el !== 'metal' && power && sp2 && r < .25 * way.far) this.do([I.CROUCH, 2], [I.CROUCH | I.SPECIAL, 2]); else if (r < .30 * way.push) this.do([I.DASH | I.F, 2], [I.F, 12]); else if (r < .30 * way.push + .06) this.do([I.F | I.JUMP, 4], [0, 22], [I.RK, 2]); else if (way.push < .9 && r > .86) this.wait = 14; else this.do([I.F, 12 + (this.rnd() * 14 | 0)]); return 0; }
    if (d > 1.32) { if (r < .36 * way.push) this.do([I.F, 10]); else if (r < .36 * way.push + .09) { this.go('rk'); this.do([0, 12]); } else if (r < .36 * way.push + .16 && power && sp1 && el !== 'gravity') this.do([I.SPECIAL, 2]); else if (r < .36 * way.push + .16 + .10 * way.step) this.do([this.rnd() < .5 ? I.L : I.R, 10]); else if (r > .92) this.do([I.B, 10]); else if (r > .87) this.do([I.DASH | I.B, 2], [0, 10]); else this.do([I.F, 8]); return 0; }
    if (this.rnd() > L.attack * Math.min(1.12, .6 + way.push * .45) * (1 - wary * .45) || (me.breath < 45 && this.rnd() < L.punish)) {   // it catches its breath on purpose, once it is good enough to know better
      if (r < .3) this.do([I.B, 10]); else if (r < .65 + wary * .3) this.do([I.BLOCK, 16]); else if (r < .65 + .2 * way.step) this.do([this.rnd() < .5 ? I.L : I.R, 10]); else this.wait = 8; return 0; }
    if (this.rnd() < L.special * (s.st === 'block' ? .08 : .22) && this.secret(sim, d)) return 0;
    // ---- close range: its own taste, bent by what you are doing. Hide behind a guard and it grabs or sweeps; crouch and it hits the middle.
    const hide = Math.min(1, this.guardy * 2.2) * L.press, duck = s.st === 'crouch' ? L.press : 0, fresh = (x: MoveId) => 1 / (1 + me.recent.filter(y => y === x).length * L.press * 1.2);
    const pick: [MoveId, number][] = [['lp', way.poke * (1 - hide * .75) * (1 - duck)], ['upper', way.upper * (1 - hide * .8) * (1 + duck * 2)], ['low', way.low * (1 + hide * 2.2) * (1 - duck * .5)], ['lk', way.kick * (1 - hide * .4) * (1 + duck * 2)], ['rp', way.cross * (1 - hide * .4)], ['throw', way.grab * (1 + hide * 5) * (1 - duck)], ['rk', way.big * (1 - hide * .5) * (1 - duck)], ['special1', power && sp1 && el !== 'gravity' ? 9 : 0]];
    let sum = 0; for (const x of pick) sum += x[1] *= fresh(x[0]); let q = this.rnd() * sum; for (const [m, w] of pick) if ((q -= w) <= 0) { this.go(m); break; } return 0;
  }
}
