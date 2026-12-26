import { I } from '../../src/combat/types'; import type { FightSim } from '../../src/combat/sim'; import { AiController as Person, AI_LEVELS as SKILL } from './person';
/** Players who found one trick and never do anything else, and people of rising skill. */
export type Play = (s: FightSim) => number;
const tap = (bits: number, every: number, reach = 1.15): (() => Play) => () => { let k = 0; return s => { k++; const go = s.dist() > reach ? I.F : 0; return k % every < 2 ? bits | (bits & I.CROUCH ? 0 : 0) : bits & I.CROUCH ? (s.dist() > reach ? I.F : I.CROUCH) : go; }; };
export const MASH: Record<string, () => Play> = {
  'J only': tap(I.LP, 9), 'J fast': tap(I.LP, 5), 'K only': tap(I.RP, 12), 'U only': tap(I.LK, 14), 'I only': tap(I.RK, 16, 1.35), 'sweep only': tap(I.CROUCH | I.RK, 16, 1.25), 'uppercut only': tap(I.CROUCH | I.RP, 16, 1.15), 'throw only': tap(I.LP | I.RP, 14, .95),
  'J J K': () => { let k = 0; return s => { k++; const q = k % 40; return s.dist() > 1.15 ? I.F : q < 2 || (q >= 12 && q < 14) ? I.LP : q >= 24 && q < 26 ? I.RP : 0; }; },
  'all buttons': () => { let r = 12345, b = 0, n = 0; return s => { if (--n <= 0) { r = (r * 16807) % 2147483647; b = [I.LP, I.RP, I.LK, I.RK][r % 4]; n = 8; } return (n > 5 ? b : 0) | (s.dist() > 1.2 ? I.F : 0); }; },
};
export const PEOPLE: Record<string, (seed: number) => Play> = Object.fromEntries(['beginner', 'casual', 'good', 'expert'].map((n, i) => [n, (seed: number) => { const a = new Person(0, SKILL[i], seed); return (s: FightSim) => a.next(s); }]));
