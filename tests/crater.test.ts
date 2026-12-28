import { describe, expect, it } from 'vitest'; import { Craters, SLOTS } from '../src/arenas/crater';
const run = (c: Craters, s: number) => { for (let i = 0; i < s * 60; i++) c.update(1 / 60); };
describe('craters', () => {
  it('lie lower than the ground in the middle and higher at the rim', () => { const c = new Craters(); c.add(1, 2, 1.2, .3); run(c, 1); expect(c.height(1, 2)).toBeLessThan(-.28); let top = -9; for (let a = 0; a < 40; a++) for (const r of [1.2, 1.3, 1.4, 1.5]) top = Math.max(top, c.height(1 + Math.cos(a / 6.4) * r, 2 + Math.sin(a / 6.4) * r)); expect(top).toBeGreaterThan(.05); expect(c.height(6, 2)).toBe(0); });
  it('close again and leave the ground flat', () => { const c = new Craters(); c.add(0, 0, 1, .3, 1, 5); run(c, 6); expect(c.list.length).toBe(0); expect(c.height(0, 0)).toBe(0); expect(c.u.uCn.value).toBe(0); });
  it('never need more places than the shader has, and a bigger blow replaces a smaller hole', () => { const c = new Craters(); for (let i = 0; i < 20; i++) c.add(i * 3, 0, .8, .1); c.update(1 / 60); expect(c.list.length).toBeLessThanOrEqual(SLOTS); const d = new Craters(); d.add(0, 0, .5, .05); d.add(.1, 0, 1.5, .4); expect(d.list.length).toBe(1); expect(d.list[0].depth).toBe(.4); d.add(.1, 0, .4, .02); expect(d.list[0].depth).toBe(.4); });
});
