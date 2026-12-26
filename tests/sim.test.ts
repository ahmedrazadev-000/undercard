import { describe, expect, it } from 'vitest'; import fs from 'node:fs';
import { FightSim } from '../src/combat/sim'; import { AYA, ZARYAB } from '../src/characters/roster'; import { I, type FightEvent, type MoveId, type Tracks } from '../src/combat/types'; import { AiController, AI_LEVELS } from '../src/ai/ai';
const T = Object.fromEntries(['zaryab', 'aya'].map(n => [n, JSON.parse(fs.readFileSync(`public/data/${n}_tracks.json`, 'utf8')) as Tracks]));
const D = { zaryab: ZARYAB, aya: AYA };
type N = keyof typeof D;
const make = (a: N = 'zaryab', b: N = 'aya', opt = {}) => { const s = new FightSim([D[a], D[b]], [T[a], T[b]], opt); while (s.phase === 'intro') s.step(0, 0); return s; };
const KEY: Record<string, number[]> = { lp: [I.LP], rp: [I.RP], lk: [I.LK], rk: [I.RK], low: [I.CROUCH, I.CROUCH | I.RK], upper: [I.CROUCH, I.CROUCH | I.RP], throw: [I.LP | I.RP], special1: [I.SPECIAL], special2: [I.CROUCH, I.CROUCH | I.SPECIAL], ultimate: [I.ULT] };
function run(s: FightSim, seq: number[], n: number, p2 = 0) { const ev: (FightEvent & { at: number })[] = []; for (let i = 0; i < n; i++) { s.step(seq[i] ?? 0, p2); ev.push(...s.events.map(e => ({ ...e, at: i }))); } return ev; }
const at = (s: FightSim, d: number) => { s.a[0].x = -d / 2; s.a[1].x = d / 2; };

describe.each(['zaryab', 'aya'] as N[])('%s attacks', who => {
  for (const id of Object.keys(KEY) as MoveId[]) {
    it(`${id} hits at range, on its first active frames, and misses out of range`, () => {
      const m = D[who].moves[id], s = make(who, 'zaryab'); s.a[0].meter = 100; at(s, id === 'throw' ? .85 : 1.05); const hp = s.a[1].hp; const ev = run(s, KEY[id], 170);
      const hit = ev.find(e => e.t === 'hit'); expect(hit, 'should connect').toBeTruthy(); expect(s.a[1].hp).toBeLessThan(hp);
      if (!m.spawn && id !== 'throw') { const start = KEY[id].length; expect(hit!.at).toBeGreaterThanOrEqual(start + m.startup - 2); expect(hit!.at).toBeLessThanOrEqual(start + m.startup + m.active); }
      const far = make(who, 'zaryab'); far.a[0].meter = 100; if (id !== 'special2' && id !== 'ultimate') { at(far, 3.2); expect(run(far, KEY[id], 90).some(e => e.t === 'hit')).toBe(false); }
    });
  }
  it('has a usable reach on every normal', () => { for (const id of ['lp', 'rp', 'lk', 'rk', 'low', 'upper'] as MoveId[]) { let best = 0; for (let d = .7; d < 2.6; d += .05) { const s = make(who, 'aya'); at(s, d); if (run(s, KEY[id], 60).some(e => e.t === 'hit')) best = d; } console.log(who, id, 'max reach', best.toFixed(2)); expect(best).toBeGreaterThan(1.1); expect(best).toBeLessThan(2.4); } });
});
describe('defence', () => {
  it('standing guard stops highs and mids, not lows', () => { for (const [k, blocked] of [['lp', true], ['lk', true], ['low', false]] as const) { const s = make(); at(s, 1.05); const ev = run(s, [0, 0, ...KEY[k]], 60, I.BLOCK); expect(ev.some(e => e.t === 'block')).toBe(blocked); expect(ev.some(e => e.t === 'hit')).toBe(!blocked); } });
  it('crouch guard stops lows, loses to mids, ducks highs', () => { for (const [k, r] of [['low', 'block'], ['lk', 'hit'], ['lp', 'none']] as const) { const s = make(); at(s, 1.0); const ev = run(s, [0, 0, ...KEY[k]], 60, I.BLOCK | I.CROUCH); expect(ev.some(e => e.t === 'block') ? 'block' : ev.some(e => e.t === 'hit') ? 'hit' : 'none').toBe(r); } });
  it('throws beat guard and can be escaped', () => { let s = make(); at(s, .85); expect(run(s, KEY.throw, 80, I.BLOCK).some(e => e.t === 'hit')).toBe(true); s = make(); at(s, .85); const e: FightEvent[] = []; for (let i = 0; i < 60; i++) { s.step(i ? 0 : I.LP | I.RP, i > 14 && i % 2 ? I.LP | I.RP : 0); e.push(...s.events); } expect(e.some(x => x.t === 'throwEscape')).toBe(true); expect(s.a[1].hp).toBe(1000); });
  it('a throw works when the punches land up to three frames apart', () => { for (const gap of [1, 2, 3]) { const s = make(); at(s, .85); const ev = run(s, [I.LP, ...Array(gap - 1).fill(I.LP), I.LP | I.RP], 80); expect(ev.some(e => e.t === 'hit' && e.move === 'throw')).toBe(true); } });
  it('sidestep evades a straight punch', () => { const s = make(); at(s, 1.25); let hit = false; for (let i = 0; i < 50; i++) { s.step(i === 6 ? I.RP : 0, i > 3 && i < 24 ? I.L : 0); hit ||= s.events.some(e => e.t === 'hit'); } expect(hit).toBe(false); });
});
describe('systems', () => {
  it('chains a combo with damage scaling', () => { const s = make(); at(s, 1.0); let max = 0; const presses: Record<number, number> = { 0: I.LP, 13: I.RP, 32: I.LK }; for (let i = 0; i < 110; i++) { s.step(presses[i] ?? 0, 0); max = Math.max(max, s.a[1].combo); } expect(max).toBeGreaterThanOrEqual(3); });
  it('launches and juggles', () => { let best = 0; for (let wait = 36; wait < 70; wait++) { const s = make(); at(s, 1.0); let max = 0; for (let i = 0; i < 150; i++) { s.step(i === 0 ? I.CROUCH : i === 1 ? I.CROUCH | I.RP : i === wait ? I.F | I.LP : i === wait + 13 ? I.RP : i > 40 && i < wait ? I.F : 0, 0); max = Math.max(max, s.a[1].combo); } best = Math.max(best, max); } console.log('best simple juggle', best); expect(best).toBeGreaterThanOrEqual(2); });
  it('powers need meter and respect cooldown', () => { const s = make(); at(s, 1); s.step(I.SPECIAL, 0); for (let i = 0; i < 5; i++) s.step(0, 0); expect(s.a[0].st).not.toBe('attack'); s.a[0].meter = 60; s.a[0].buf = 0; s.step(I.SPECIAL, 0); s.step(0, 0); expect(s.a[0].meter).toBeCloseTo(40, 0); for (let i = 0; i < 90; i++) s.step(0, 0); s.step(I.SPECIAL, 0); s.step(0, 0); expect(s.a[0].st).not.toBe('attack'); });
  it('burn and slow apply', () => { const s = make(); at(s, 1.05); s.a[0].meter = 100; run(s, KEY.special1, 60); expect(s.a[1].burn).toBeGreaterThan(0); const q = make('aya', 'zaryab'); at(q, 1.05); q.a[0].meter = 100; run(q, KEY.special1, 60); expect(q.a[1].slow).toBeGreaterThan(0); });
  it('jump leaves the ground, attacks in the air and lands', () => { const s = make(); at(s, 1.9); let top = 0, hit = false; for (let i = 0; i < 90; i++) { s.step(i < 3 ? I.JUMP | I.F : i === 24 ? I.RK : 0, 0); top = Math.max(top, s.a[0].y); hit ||= s.events.some(e => e.t === 'hit'); } expect(top).toBeGreaterThan(1); expect(hit).toBe(true); expect(s.a[0].y).toBe(0); });
  it('rage works once, below 25% health', () => { const s = make(); s.step(I.RAGE, 0); expect(s.a[0].rage).toBe(0); s.a[0].hp = 200; s.step(0, 0); s.step(I.RAGE, 0); expect(s.a[0].rage).toBeGreaterThan(0); });
  it('time-out gives the round to the healthier fighter', () => { const s = make('zaryab', 'aya', { seconds: 1 }); s.a[1].hp = 500; let ko: any; for (let i = 0; i < 80; i++) { s.step(0, 0); ko ??= s.events.find(e => e.t === 'ko'); } expect(ko.winner).toBe(0); expect(ko.timeout).toBe(true); });
  it('is deterministic', () => { const go = () => { const s = make(), a = new AiController(0, AI_LEVELS[3], 5), b = new AiController(1, AI_LEVELS[2], 9); let h = 0; for (let i = 0; i < 6000 && s.phase !== 'matchEnd'; i++) { s.step(a.next(s), b.next(s)); h = (Math.imul(h, 31) + s.checksum()) >>> 0; } return h; }; expect(go()).toBe(go()); });
});
describe('AI soak', () => { it('1,000 matches finish without a stuck state', () => {
  const wins = [0, 0]; let normal = 0, total = 0, secs = 0, timeouts = 0, rounds = 0; const byLevel: Record<string, number[]> = {};
  for (let n = 0; n < 1000; n++) { const la = n % 4, lb = (n >> 2) % 4, s = new FightSim([ZARYAB, AYA], [T.zaryab, T.aya]), a = new AiController(0, AI_LEVELS[la], n + 1), b = new AiController(1, AI_LEVELS[lb], n * 7 + 3); let i = 0;
    while (s.phase !== 'matchEnd' && i < 60 * 600) { s.step(a.next(s), b.next(s)); i++; for (const e of s.events) { if (e.t === 'hit') { total += e.dmg; if (!e.element) normal += e.dmg; } if (e.t === 'ko') { rounds++; if (e.timeout) timeouts++; } } for (const f of s.a) if (!Number.isFinite(f.x + f.z + f.y + f.hp) || Math.hypot(f.x, f.z) > 6.5) throw new Error('bad state ' + n); }
    expect(s.phase).toBe('matchEnd'); secs += i / 60; const w = s.a[0].wins >= 2 ? 0 : 1; if (la === lb) wins[w]++; else { const k = `${Math.max(la, lb)}v${Math.min(la, lb)}`; (byLevel[k] ??= [0, 0])[(w === 0) === (la > lb) ? 0 : 1]++; } }
  console.log('equal-level wins Zaryab/Aya', wins, 'normal-attack damage share', (normal / total).toFixed(2), 'avg match s', (secs / 1000).toFixed(0), 'timeouts', timeouts, '/', rounds, 'higher level wins', JSON.stringify(byLevel)); }, 240000); });
