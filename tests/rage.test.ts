import { describe, expect, it } from 'vitest'; import fs from 'node:fs'; import { FightSim } from '../src/combat/sim'; import { I } from '../src/combat/types'; import { ROSTER } from '../src/characters/roster';
const T: any = Object.fromEntries(ROSTER.map(f => [f.id, JSON.parse(fs.readFileSync(`public/data/${f.id}_tracks.json`, 'utf8'))]));
const make = (training: boolean) => { const s = new FightSim([ROSTER[0], ROSTER[1]], [T[ROSTER[0].id], T[ROSTER[1].id]], { training } as any); for (let i = 0; i < 400 && s.phase !== 'fight'; i++) s.step(0, 0); return s; };
describe('rage', () => {
  it('starts at once in training, as often as one likes', () => { const s = make(true); s.step(I.RAGE, 0); expect(s.a[0].rage).toBeGreaterThan(470); for (let i = 0; i < 500; i++) s.step(0, 0); expect(s.a[0].rage).toBe(0); s.step(I.RAGE, 0); expect(s.a[0].rage).toBeGreaterThan(470); });
  it('is remembered when pressed in the middle of a blow', () => { const s = make(true); s.step(I.LP, 0); for (let i = 0; i < 3; i++) s.step(0, 0); s.step(I.RAGE, 0); let n = 0; while (s.a[0].rage <= 0 && n++ < 60) s.step(0, 0); expect(n).toBeLessThan(45); });
  it('says why when it is not ready, and works once below a quarter', () => { const s = make(false); s.step(I.RAGE, 0); expect(s.events.some(e => e.t === 'norage')).toBe(true); expect(s.a[0].rage).toBe(0); s.step(0, 0); s.a[0].hp = s.defs[0].health * .2; s.step(I.RAGE, 0); expect(s.a[0].rage).toBeGreaterThan(470); expect(s.a[0].rageUsed).toBe(true); });
});
