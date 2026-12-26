import { I } from '../../src/combat/types'; import type { FightSim } from '../../src/combat/sim'; import type { Play } from './mashers';
/** Five simple game plans a person could follow. Each sees the opponent a quarter of a second late. */
const rng = (seed: number) => () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), seed | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const make = (think: (s: FightSim, r: () => number, see: { st: string; low: boolean; d: number }) => [number, number][]) => (seed: number): Play => { const r = rng(seed), mem: any[] = []; let q: [number, number][] = [];
  return s => { const o = s.a[1], me = s.a[0]; mem.push({ st: o.st, low: o.move ? s.defs[1].moves[o.move].height === 'low' : false, d: s.dist() }); if (mem.length > 16) mem.shift(); if (s.phase !== 'fight') { q = []; return 0; }
    if (me.st === 'blockstun' && me.dur - me.f <= 2 && o.move && s.defs[1].moves[o.move].blockAdv < -4) q = s.defs[1].moves[o.move].blockAdv < -11 ? [[I.CROUCH, 1], [I.CROUCH | I.RP, 2], [0, 20]] : [[I.LP, 2], [0, 10], [I.RP, 2], [0, 14], [I.LK, 2], [0, 12]];
    if (!q.length) q = think(s, r, mem[0]); const h = q[0]; if (!h) return 0; const b = h[0]; if (--h[1] <= 0) q.shift(); return b; }; };
const jab: [number, number][] = [[I.LP, 2], [0, 10], [I.RP, 2], [0, 14], [I.LK, 2], [0, 20]], low: [number, number][] = [[I.CROUCH, 1], [I.CROUCH | I.RK, 2], [0, 30]], grab: [number, number][] = [[I.LP | I.RP, 2], [0, 30]], near = (s: FightSim, d: number): [number, number][] | null => s.dist() > d ? [[I.F, 4]] : null; const c = (x: [number, number][]) => x.map(y => [...y] as [number, number]);
export const PLANS: Record<string, (seed: number) => Play> = {
  guard: make((s, r, e) => e.st === 'attack' && e.d < 2.3 ? [[I.BLOCK | (e.low ? I.CROUCH : 0), 6]] : near(s, 1.7) ?? (r() < .15 ? c([[I.F, 6], ...jab]) : [[I.BLOCK, 10]])),
  sidestep: make((s, r, e) => e.st === 'attack' && e.d < 2.1 ? c([[r() < .5 ? I.L : I.R, 11], [I.LK, 2], [0, 14], [I.RK, 2], [0, 14]]) : near(s, 1.2) ?? (r() < .4 ? c(jab) : [[I.BLOCK, 12]])),
  sweep: make((s, r, e) => e.st === 'attack' && e.d < 2.2 ? [[I.BLOCK | (e.low ? I.CROUCH : 0), 8]] : near(s, 1.15) ?? (r() < .5 ? c(low) : r() < .6 ? c(jab) : [[I.BLOCK, 14]])),
  grab: make((s, r, e) => e.st === 'attack' && e.d < 2.2 ? [[I.BLOCK | (e.low ? I.CROUCH : 0), 8]] : near(s, .95) ?? (r() < .5 ? c(grab) : r() < .6 ? c(jab) : [[I.BLOCK, 14]])),
  rush: make((s, r) => near(s, 1.1) ?? (r() < .6 ? c(jab) : r() < .5 ? c(low) : c([[I.CROUCH, 1], [I.CROUCH | I.RP, 2], [0, 30]]))),
  distance: make((s, r, e) => s.dist() < 1.4 ? [[I.B, 6]] : e.st === 'attack' && e.d < 2 ? c([[I.F, 3], [I.RK, 2], [0, 24]]) : s.dist() > 2.2 ? [[I.F, 5]] : r() < .3 ? c([[I.RK, 2], [0, 30]]) : [[I.BLOCK, 8]]),
};
