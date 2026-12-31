import type { Clip, FighterDef, FighterState, Move, Tracks } from './types';

/** Maps a move's state frame to a clip frame so the clip's impact pose lands exactly on the first active frame. */
export function clipFrame(clip: Clip, move: Move, f: number): number {
  const impact = clip.impact ?? 0, end = clip.frames - 1, g = move.snap ?? 0;
  if (f < move.startup) return impact * (f + Math.min(f, g)) / (move.startup + g);      // the first frames run at double speed: the body answers the button at once
  const a = f - move.startup;
  if (move.blows) { const last = move.blows[move.blows.length - 1].at, slow = Math.min(last, a) + Math.max(0, Math.min(move.active, a - last)) * .5; if (a < last + move.active) return impact + slow; const from = impact + last + move.active * .5; return Math.min(end, from + (end - from) * (a - last - move.active) / Math.max(1, move.recovery)); }
  if (a < move.active) return impact + a * .5;
  const from = impact + move.active * .5, u = (a - move.active) / Math.max(1, move.recovery);
  return Math.min(end, from + (end - from) * u);
}
/** The way down depends on what sent them. */ const FALLS = (c: Tracks['clips'], s: FighterState) => (s.spin ? 'knockSpin' : s.fall === 1 && c.fallThrown ? 'fallThrown' : s.fall === 2 && c.fallPower ? 'fallPower' : 'knockdown');
const REACT = { high: 'hitHigh', mid: 'hitMid', light: 'hitLight', heavy: 'hitHeavy', body: 'hitBody', low: 'hitLow' } as const;
/** Clip name and frame that a fighter shows for its current state. Hit tests and rendering both use this. */
export function pose(def: FighterDef, tr: Tracks, s: FighterState): { clip: string; t: number } { const q = bare(def, tr, s); if (s.sword && s.st !== 'attack') { const n = 's_' + q.clip; if (tr.clips[n]) { if (tr.clips[n].frames !== tr.clips[q.clip].frames) q.t *= (tr.clips[n].frames - 1) / (tr.clips[q.clip].frames - 1); q.clip = n; } } return q; }
function bare(def: FighterDef, tr: Tracks, s: FighterState): { clip: string; t: number } {
  const c = tr.clips, loop = (n: string, k = 1) => ({ clip: n, t: (s.clipT * k) % c[n].frames }), once = (n: string, len: number) => ({ clip: n, t: Math.min(c[n].frames - 1, s.f / len * (c[n].frames - 1)) });
  switch (s.st) {
    case 'idle': return loop('idle'); case 'gone': case 'reign': return s.act ? { clip: s.act.clip, t: s.act.t } : loop('idle');
    case 'walkF': return loop('walkF', def.walkF / (c.walkF.speed ?? def.walkF));
    case 'walkB': return loop('walkB', def.walkB / (c.walkB.speed ?? def.walkB));
    case 'side': return loop('slip', 1.7);
    case 'dashF': return once('lunge', Math.max(10, s.dur));
    case 'dashB': return once('hop', Math.max(10, s.dur));
    case 'run': return loop('run', 1.35);
    case 'crouch': return loop('crouch');
    case 'jump': {
      const j = c.jump, tk = j.takeoff!, ld = j.land!;
      if (s.y <= 0 && s.vy <= 0 && s.f < 6) return { clip: 'jump', t: s.f / 5 * tk };
      if (s.dur > 0) { const k = s.f - s.dur, n = s.drop === 1 ? 'landAtk' : s.drop === 2 ? 'landHard' : 'jump', q = c[n] ? n : 'jump'; return { clip: q, t: Math.min(c[q].frames - 1, (q === 'jump' ? ld : 0) + k) }; }
      return { clip: 'jump', t: tk + (ld - tk) * Math.min(1, Math.max(0, .5 - s.vy / 13.6)) };
    }
    case 'attack': { const m = def.moves[s.move!], cl = c[m.clip]; return { clip: m.clip, t: clipFrame(cl, m, s.f) }; }
    case 'throwing': { const n = def.feel?.hold2 && s.grab !== 'throw' ? 'throw2' : 'throw'; return { clip: n, t: Math.min(c[n].frames - 1, 12 + s.f) }; }
    case 'block': return s.crouching ? loop('crouch') : loop('block');
    case 'blockstun': return s.crouching ? loop('crouch') : once('blockHit', Math.max(14, s.dur));
    case 'thrown': { const n = 'held_' + s.held; return c[n] ? { clip: n, t: Math.min(c[n].frames - 1, s.f) } : { clip: 'hitMid', t: Math.min(8, s.f) }; }
    case 'hitstun': { const n = REACT[s.hitKind]; return once(n, Math.max(s.hitKind === 'light' ? 14 : 18, s.dur)); }
    case 'frozen': return { clip: 'hitHigh', t: 6 };
    case 'air': return { clip: FALLS(c, s), t: Math.min(24, 6 + s.f * .75) };
    case 'down': case 'ko': return { clip: FALLS(c, s), t: Math.min(57, 24 + s.f * 1.1) };
    case 'getup': return once('getup', s.dur);
    case 'rage': return { clip: 'ultimate', t: s.f < 14 ? s.f * 3 : 44 };
    case 'win': return { clip: 'victory', t: Math.min(c.victory.frames - 1, s.f) };
  }
}
/** World position of a tracked joint. `mirror` flips the fighter's left and right. */
export function joint(tr: Tracks, s: FighterState, clip: string, t: number, name: string, mirror: boolean, out: [number, number, number]) {
  const c = tr.clips[clip], a = c.points[name]; if (!a) { out[0] = s.x; out[1] = 1; out[2] = s.z; return out; }   /* celebrations are never hit-tested, so their paths are not stored */
  const n = c.frames, i = Math.min(n - 1, Math.floor(t)), k = c.loop ? (i + 1) % n : Math.min(n - 1, i + 1), u = t - Math.floor(t);
  const fw = a[i * 3] + (a[k * 3] - a[i * 3]) * u, y = a[i * 3 + 1] + (a[k * 3 + 1] - a[i * 3 + 1]) * u, sd = (a[i * 3 + 2] + (a[k * 3 + 2] - a[i * 3 + 2]) * u) * (mirror ? -1 : 1);
  out[0] = s.x + s.fx * fw + s.fz * sd; out[1] = y + s.y; out[2] = s.z + s.fz * fw - s.fx * sd; return out;
}
