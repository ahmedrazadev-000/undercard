import type { FighterDef, MoveId } from '../combat/types';
/** How far each fighter's ordinary blows carry, compared with what the limb alone would do, in metres of ground covered by the step that goes with them.
 *  p: punches, k: kicks, l: the low blow, u: the launcher, g: how much further than an arm's length they can take hold of somebody, and how much slower (frames) a longer weapon is to pull back. */
const R: Record<string, { p: number; k: number; l: number; u: number; g: number; slow?: number }> = {
  zaryab: { p: 0, k: .04, l: 0, u: 0, g: 0 },                 // the yardstick
  aya: { p: -.02, k: .10, l: .02, u: 0, g: -.04 },             // keeps people at the end of her kicks
  dorian: { p: .12, k: -.02, l: -.06, u: -.02, g: .06 },       // a boxer: long straight hands, nothing below
  seoyeon: { p: -.10, k: .16, l: .08, u: .05, g: -.08 },       // all legs
  matteo: { p: .02, k: -.02, l: .06, u: .04, g: -.02 },
  camille: { p: -.06, k: .18, l: .10, u: 0, g: -.06 },         // savate: the longest boots among the ordinary sized
  vikram: { p: .08, k: -.04, l: -.04, u: .02, g: .05 },        // the metal arm reaches further than the rest of him
  thiago: { p: -.12, k: .16, l: .08, u: .02, g: -.06 },        // capoeira swings wide
  lin: { p: -.08, k: 0, l: .03, u: -.02, g: .12 },             // has to be close, and holds on
  nadia: { p: .06, k: .03, l: .04, u: 0, g: -.02 },
  titan: { p: .02, k: -.06, l: -.04, u: 0, g: .04, slow: 1 }, vorga: { p: .05, k: -.10, l: -.02, u: .05, g: .08, slow: 1 }, drakor: { p: -.02, k: .02, l: 0, u: .02, g: .03 }, magnar: { p: -.04, k: -.08, l: -.05, u: 0, g: .10, slow: 2 },
  volt: { p: -.14, k: -.04, l: .02, u: -.04, g: -.10 },        // the shortest arms in the game, and the fastest feet
  iron: { p: -.06, k: -.10, l: -.06, u: 0, g: .26, slow: 1 },  // a wrestler: short blows, the longest hold
  star: { p: -.05, k: .08, l: .02, u: -.05, g: .14 },          // the clinch
  rime: { p: .02, k: .03, l: 0, u: .02, g: 0 }, beast: { p: .04, k: 0, l: .05, u: .04, g: .12 }, ahmed: { p: .05, k: .05, l: .03, u: .03, g: .08 },
};
const KIND: Partial<Record<MoveId, 'p' | 'k' | 'l' | 'u'>> = { lp: 'p', rp: 'p', lk: 'k', rk: 'k', low: 'l', upper: 'u' };
/** How much further than usual this fighter can take hold. */ export const grabOf = (id: string) => R[id]?.g ?? 0;
export function reach(d: FighterDef): FighterDef { const r = R[d.id]; if (!r) return d; const moves = { ...d.moves }; for (const [id, k] of Object.entries(KIND) as [MoveId, 'p' | 'k' | 'l' | 'u'][]) { const m = moves[id]; if (m) moves[id] = { ...m, lunge: Math.max(0, +(m.lunge + r[k]).toFixed(3)), recovery: m.recovery + (r.slow ?? 0) }; } return { ...d, moves }; }
