// A stand-in for a human player: the first computer opponent, frozen. It reacts late, forgets to punish and mixes its attacks. Used only to measure difficulty.
import { I, type InputBits } from '../../src/combat/types';
import type { FightSim } from '../../src/combat/sim';

export interface AiLevel { name: string; delay: number; block: number; lowRead: number; attack: number; combo: number; special: number; tech: number; idle: number }
export const AI_LEVELS: AiLevel[] = [
  { name: 'Rookie', delay: 28, block: .22, lowRead: .1, attack: .30, combo: .10, special: .15, tech: .05, idle: .45 },
  { name: 'Contender', delay: 20, block: .48, lowRead: .3, attack: .48, combo: .40, special: .40, tech: .25, idle: .22 },
  { name: 'Champion', delay: 14, block: .70, lowRead: .55, attack: .62, combo: .75, special: .65, tech: .5, idle: .08 },
  { name: 'Meridian', delay: 11, block: .84, lowRead: .75, attack: .74, combo: .95, special: .85, tech: .7, idle: .02 },
];
/** The final boss: quicker eyes than the best level, still slower than a good human. */
export const BOSS_LEVEL: AiLevel = { name: 'Impossible', delay: 11, block: .80, lowRead: .7, attack: .74, combo: .92, special: .85, tech: .7, idle: .03 };
interface Snap { move: string | null; st: string; low: boolean; d: number; f: number; startup: number; y: number; hp: number }

/** Plays through the same inputs as a person. It only sees the opponent `delay` frames late and never reads key presses. */
export class AiController {
  private seen: Snap[] = []; private plan: [InputBits, number][] = []; private seed: number; private guard = 0; private guardLow = false; private judged = -1; private seenMoves: Record<string, number> = {}; /** Boss: remembers which attack you lean on, and answers it once the second phase starts. */ study = false; private wait = 0;
  constructor(private p: 0 | 1, public level: AiLevel, seed = 1) { this.seed = seed >>> 0 || 1; }
  private rnd() { let t = (this.seed += 0x6d2b79f5); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
  private do(...s: [InputBits, number][]) { for (const [b, n] of s) { this.plan.push([b, n]); } }
  next(sim: FightSim): InputBits {
    const me = sim.a[this.p], op = sim.a[1 - this.p], od = sim.defs[1 - this.p], L = this.level, d = sim.dist();
    const m = op.move ? od.moves[op.move] : null; this.seen.push({ move: op.move, st: op.st, low: m?.height === 'low', d, f: op.f, startup: m?.startup ?? 0, y: op.y, hp: op.hp }); if (this.seen.length > 40) this.seen.shift();
    const s = this.seen[Math.max(0, this.seen.length - 1 - L.delay)]; if (sim.phase !== 'fight') { this.plan = []; return 0; }
    // defence: one decision per attack that has been noticed
    if (this.guard > 0) { this.guard--; if (s.st !== 'attack' && this.guard > 6) this.guard = 6; if (['idle', 'block', 'blockstun', 'walkF', 'walkB', 'crouch'].includes(me.st)) return I.BLOCK | (this.guardLow ? I.CROUCH : 0); }
    const id = sim.frame - s.f; if (s.st === 'attack' && Math.abs(id - this.judged) > 3) { this.judged = id; if (s.move) this.seenMoves[s.move] = (this.seenMoves[s.move] ?? 0) + 1; const top = this.study && sim.bossPhase > 1 && s.move && this.seenMoves[s.move] > 3 && this.seenMoves[s.move] === Math.max(...Object.values(this.seenMoves)); if (top && s.d < 2.3 && me.st !== 'attack') { this.plan = []; this.guard = 30; this.guardLow = s.low; } else if (s.d < 2.3 && this.rnd() < L.block && !(me.st === 'attack')) { this.plan = []; if (this.rnd() < .16) { this.do([this.rnd() < .5 ? I.L : I.R, 10]); } else { this.guard = 34; this.guardLow = s.low && this.rnd() < L.lowRead; } } }
    if (me.st === 'thrown') return me.f > 6 && this.rnd() < L.tech * .25 ? I.LP | I.RP : 0; if (me.st === 'down') return this.rnd() < .06 ? I.B : 0;
    const fire = sim.projectiles.find(q => q.owner !== this.p && q.kind === 'fireball' && q.f > L.delay); if (fire && this.rnd() < L.block * .2) return I.L;
    if (this.plan.length) { const h = this.plan[0]; const b = h[0]; if (--h[1] <= 0) this.plan.shift(); return b; }
    const el = sim.defs[this.p].element, sp1 = me.meter >= 20 && me.cd1 <= 0, sp2 = me.meter >= 35 && me.cd2 <= 0, free = ['idle', 'walkF', 'walkB', 'block', 'crouch'].includes(me.st);
    if (el === 'gravity' && sp1 && free && s.st === 'attack' && s.d < 1.7 && s.f < s.startup && this.rnd() < L.special * .10) { this.plan = []; this.do([I.SPECIAL, 2]); return 0; }   // Lin waits for the punch, then turns it round
    if (['hitstun', 'air', 'getup', 'blockstun', 'frozen', 'attack', 'jump', 'throwing'].includes(me.st)) return 0;
    if (this.wait > 0) { this.wait--; return 0; }
    if (me.hp < sim.defs[this.p].health * .25 && !me.rageUsed && this.rnd() < .03 + L.special * .05) return I.RAGE;
    const r = this.rnd(), power = this.rnd() < L.special;
    if (me.meter >= 100 && !me.ultUsed && power && d < 3.2 && (s.st === 'attack' || s.st === 'hitstun' || this.rnd() < .12)) { this.do([I.ULT, 2]); return 0; }
    if (this.rnd() < L.idle * .5) { this.wait = 8 + (this.rnd() * 26 | 0); return 0; }
    if (d > 1.7 && (el === 'shadow' || el === 'metal') && sp1 && power && r < .30) { this.do([I.SPECIAL, 2]); if (el === 'metal') this.do([0, 34], [I.LP, 2], [0, 10], [I.RP, 2], [0, 14], [I.LK, 2]); return 0; }
    if (el === 'stone' && sp2 && power && d > 1.2 && d < 2.4 && r < .30) { this.do([I.CROUCH, 1], [I.CROUCH | I.SPECIAL, 2]); return 0; }
    if (d > 2.5) { if (el !== 'stone' && el !== 'metal' && power && me.meter >= 35 && me.cd2 <= 0 && r < .25) this.do([I.CROUCH, 2], [I.CROUCH | I.SPECIAL, 2]); else if (r < .35) this.do([I.DASH | I.F, 2], [I.F, 12]); else if (r < .43) this.do([I.F | I.JUMP, 4], [0, 22], [I.RK, 2]); else this.do([I.F, 14 + (this.rnd() * 16 | 0)]); return 0; }
    if (d > 1.32) { if (r < .34) this.do([I.F, 10]); else if (r < .44) this.do([I.RK, 2], [0, 14]); else if (r < .52 && power && sp1 && el !== 'gravity') this.do([I.SPECIAL, 2]); else if (r < .62) this.do([this.rnd() < .5 ? I.L : I.R, 10]); else if (r < .70) this.do([I.B, 12]); else if (r < .76) this.do([I.DASH | I.B, 2], [0, 12]); else this.do([I.F, 8]); return 0; }
    if (this.rnd() > L.attack) { if (r < .4) this.do([I.B, 10]); else if (r < .65) this.do([I.BLOCK, 16]); else if (r < .85) this.do([this.rnd() < .5 ? I.L : I.R, 10]); else this.wait = 10; return 0; }
    if (s.st === 'block' && r < .35) { this.do([I.LP | I.RP, 2], [0, 10]); return 0; }
    const full = this.rnd() < L.combo;
    if (r < .30) { this.do([I.LP, 2]); if (full) this.do([0, 10], [I.RP, 2], [0, 14], [I.LK, 2], [0, 15], [this.rnd() < .5 && me.meter >= 20 ? I.SPECIAL : I.RK, 2]); }
    else if (r < .45) { this.do([I.CROUCH, 1], [I.CROUCH | I.RP, 2]); if (full) this.do([0, 46], [I.LP, 2], [0, 10], [I.RP, 2], [0, 13], [I.RK, 2]); }
    else if (r < .58) this.do([I.CROUCH, 1], [I.CROUCH | I.RK, 2], [0, 12]); else if (r < .70) this.do([I.LK, 2], ...(full ? [[0, 16], [I.RK, 2]] as [number, number][] : [])); else if (r < .80) this.do([I.RP, 2], ...(full ? [[0, 14], [I.CROUCH, 1], [I.CROUCH | I.RK, 2]] as [number, number][] : [])); else if (r < .88) this.do([I.LP | I.RP, 2]); else this.do([I.RK, 2]);
    return 0;
  }
}
