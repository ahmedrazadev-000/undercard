import type { FightEvent, FighterState, Move, Tracks } from './types';
/** The six great powers of the final boss, and his flight. Only he has them, only as the computer's boss: nothing here can be chosen by a player.
 *  Each is one straight timeline measured in frames, with a warning that can be seen and heard, a moment that can be dodged, blocked or answered, and an opening at the end.
 *  While he is away (`gone`) he is truly not there: no body, no hits either way, only a shadow on the floor that marks him. */
export type ReignId = 'skyfall' | 'earth' | 'blast' | 'pursuit' | 'roar' | 'hunt';
export const REIGN_NAME: Record<ReignId, string> = { skyfall: 'Skyfall Destruction', earth: 'Earthbreaker', blast: 'Monster Energy Blast', pursuit: 'Shadow Pursuit', roar: 'Apocalyptic Roar', hunt: 'Out of the Sky' };
/** A place on the floor that is about to be hit. `t` counts down to it. */
export interface Mark { x: number; z: number; r: number; t: number; of: number; kind: 'fall' | 'rock' | 'line' | 'crack'; dx: number; dz: number }
export interface Reign { id: ReignId; f: number; x: number; z: number; dx: number; dz: number; n: number; hit: number; marks: Mark[]; ball: { x: number; z: number; dx: number; dz: number; f: number } | null; wave: { x: number; z: number; r: number; hit: boolean; max: number; k: Blowish } | null; /** Can a strong blow still stop it, or is he open. */ guard: 'break' | 'armor' | 'open'; clip: string; t: number; seen: boolean }
type Blowish = 'quake' | 'roar';
export interface Host { a: [FighterState, FighterState]; tracks: [Tracks, Tracks]; frame: number; bossPhase: number; events: FightEvent[]; hitstop: number; reign: Reign | null; gap: number; phase: string; opt: { boss?: boolean }; reignHit(m: Partial<Move> & { damage: number }, x: number, z: number): boolean; reignEnd(): void }
const DT = 1 / 60, R = 6.4, clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v), inside = (x: number, z: number, r = R - .25): [number, number] => { const d = Math.sqrt(x * x + z * z); return d > r ? [x * r / d, z * r / d] : [x, z]; };
/** What he likes in each phase, in order; the order moves on every time he uses one. */
const ORDER: ReignId[][] = [['earth', 'blast', 'skyfall'], ['hunt', 'pursuit', 'blast', 'roar', 'skyfall', 'earth'], ['skyfall', 'pursuit', 'hunt', 'roar', 'blast', 'earth']];
export const REIGN_WAIT = [900, 760, 620], REIGN_FIRST = 420;
export const pick = (h: Host, n: number): ReignId => { const O = ORDER[h.bossPhase - 1], dx = h.a[0].x - h.a[1].x, dz = h.a[0].z - h.a[1].z, d = Math.sqrt(dx * dx + dz * dz); for (let i = 0; i < O.length; i++) { const id = O[(n + i) % O.length]; if ((id === 'blast' && d < 1.5) || (id === 'earth' && d > 4)) continue; return id; } return O[n % O.length]; };
export const begin = (h: Host, id: ReignId): Reign => { const b = h.a[1], q = h.a[0]; let dx = q.x - b.x, dz = q.z - b.z; const d = Math.sqrt(dx * dx + dz * dz) || 1; dx /= d; dz /= d; h.events.push({ t: 'reign', id, on: 'start', x: b.x, z: b.z }); return { id, f: 0, x: b.x, z: b.z, dx, dz, n: 0, hit: 0, marks: [], ball: null, wave: null, guard: 'break', clip: 'idle', t: 0, seen: true }; };
/** One frame. Returns false when it is over. */
export function run(h: Host, r: Reign): boolean {
  const b = h.a[1], q = h.a[0], f = ++r.f, front = (): [number, number] => [q.x + q.fx * .8, q.z + q.fz * .8], say = (at: string, x = b.x, z = b.z, dx = r.dx, dz = r.dz) => h.events.push({ t: 'reign', id: r.id, on: at, x, z, dx, dz }), C = h.tracks[1].clips, imp = (c: string) => C[c].impact ?? C[c].frames * .4;
  const show = (clip: string, t: number) => { r.clip = clip; r.t = clamp(t, 0, C[clip].frames - 1); }, away = (v: boolean) => { if (v === !r.seen) return; r.seen = !v; b.st = v ? 'gone' : 'reign'; if (v) { b.y = 0; b.burn = b.slow = b.shock = b.heavy = 0; } }, turn = (k: number) => { const x = q.x - b.x, z = q.z - b.z, d = Math.sqrt(x * x + z * z); if (d < .05) return; let nx = b.fx + (x / d - b.fx) * k, nz = b.fz + (z / d - b.fz) * k; const n = Math.sqrt(nx * nx + nz * nz); if (n < .05) { nx = -z / d; nz = x / d; } else { nx /= n; nz /= n; } b.fx = nx; b.fz = nz; }, dist = () => Math.sqrt((q.x - b.x) ** 2 + (q.z - b.z) ** 2);
  for (const m of r.marks) m.t--;
  // ---- a ring that runs outwards along the floor, whoever sent it
  if (r.wave) { const w = r.wave, was = w.r; w.r += (w.k === 'roar' ? 9.5 : 7) * DT; const d = Math.sqrt((q.x - w.x) ** 2 + (q.z - w.z) ** 2); if (!w.hit && d <= w.r + .25 && d > was - .4) { w.hit = true; if (q.y < .28) h.reignHit(w.k === 'roar' ? { damage: 30, height: 'mid', push: 7.5, drain: 25, stun: 34, name: 'Apocalyptic Roar' } : { damage: 26, height: 'low', push: 3.5, stun: 24, name: 'Shock wave' }, w.x, w.z); } if (w.r > w.max) r.wave = null; }
  switch (r.id) {
    case 'skyfall': {      // crouch, up, away; a shadow that hunts; then the sky comes down on it
      if (f < 34) { show('jump', f / 34 * 5); turn(.2); if (f === 6) say('growl'); return true; }
      if (f < 50) { r.guard = 'armor'; if (f === 34) say('leap'); show('jump', 8 + (f - 34) * .7); b.y = .1 + (f - 34) ** 2 * .055; return true; }
      if (f === 50) { away(true); say('gone'); } const lock = 176, land = 214;
      if (f < lock) { const x = q.x - b.x, z = q.z - b.z, d = Math.sqrt(x * x + z * z), v = Math.min(d, (h.bossPhase > 2 ? 4.1 : 3.3) * DT); if (d > .02) { b.x += x / d * v; b.z += z / d * v; } r.x = b.x; r.z = b.z; if (!r.marks.length) r.marks.push({ x: b.x, z: b.z, r: .8, t: land - f, of: land - 50, kind: 'fall', dx: 0, dz: 0 }); r.marks[0].x = b.x; r.marks[0].z = b.z; r.marks[0].r = .7 + .75 * (f - 50) / (lock - 50); if (f === 110) say('circle'); return true; }
      if (f === lock) { r.marks[0].r = 1.45; say('lock', b.x, b.z); } if (f < land - 9) return true;
      if (f < land) { away(false); if (f === land - 9) { say('fall'); turn(1); } b.y = Math.max(0, (land - f) * .95); show('airPunch', imp('airPunch') * .8); return true; }
      if (f === land) { b.y = 0; r.marks = []; say('impact'); h.hitstop = 5; if (dist() < 1.4 && q.y < 1.6) h.reignHit({ damage: 96, height: 'mid', push: 5, knockdown: true, heavy: true, chip: 22, name: 'Skyfall Destruction' }, ...front()); r.wave = { x: b.x, z: b.z, r: 1.5, hit: dist() < 1.4, max: 4.0, k: 'quake' }; }
      r.guard = 'open'; show('h3', imp('h3') + 2 + (f - land) * .45); return f < land + 62; }
    case 'earth': {      // both fists into the floor; the crack runs after the one it was meant for
      const land = 48; if (f < land) { show('h5', 34 + (f / land) ** .8 * 29); if (f < land - 10) turn(.12); r.dx = b.fx; r.dz = b.fz; if (f === 4) say('growl'); r.guard = f < 26 ? 'break' : 'armor'; return true; }
      if (f === land) { say('impact'); h.hitstop = 4; if (dist() < 1.45) h.reignHit({ damage: 62, height: 'mid', push: 4, launch: 4.6, heavy: true, chip: 20, name: 'Earthbreaker' }, b.x, b.z); }
      const k = f - land; if (k > 0 && k <= 56 && k % 7 === 0) { r.n++; const s = r.n * 1.0 + .5; if (r.n > 1) { const x = q.x - r.x, z = q.z - r.z, d = Math.sqrt(x * x + z * z) || 1; r.dx += (x / d - r.dx) * .10; r.dz += (z / d - r.dz) * .10; } else { r.x = b.x; r.z = b.z; } const [x, z] = [b.x + r.dx * s, b.z + r.dz * s]; if (Math.sqrt(x * x + z * z) < R + .4) { say('crack', x, z); if (r.hit < 1 && Math.sqrt((q.x - x) ** 2 + (q.z - z) ** 2) < .74 && q.y < .5 && h.reignHit({ damage: 54, height: 'mid', push: 2, launch: 5.0, heavy: true, chip: 20, name: 'Earthbreaker' }, x, z)) r.hit = 1; } }
      r.guard = 'open'; show('h5', 63 + k * .55); return k < 72; }
    case 'blast': {      // everything he has, gathered in one hand. Hit him hard while he gathers it
      const go = 62; if (f < go) { show('special2', f < go - 14 ? 6 + Math.sin(f * .5) * .5 + f * .06 : imp('special2') - (go - f) * .7); turn(f < go - 12 ? .2 : .03); r.guard = f < 46 ? 'break' : 'armor'; if (f === 3) say('charge'); if (f === 34) say('growl'); return true; }
      if (f === go) { r.dx = b.fx; r.dz = b.fz; r.ball = { x: b.x + b.fx * .9, z: b.z + b.fz * .9, dx: b.fx, dz: b.fz, f: 0 }; say('throw', r.ball.x, r.ball.z); }
      if (r.ball) { const s = r.ball; s.f++; const x = q.x - s.x, z = q.z - s.z, d = Math.sqrt(x * x + z * z) || 1; if (d > 2.2) { s.dx += (x / d - s.dx) * .03; s.dz += (z / d - s.dz) * .03; } s.x += s.dx * 9.6 * DT; s.z += s.dz * 9.6 * DT; if (d < .74 && q.y < 1.35 && h.reignHit({ damage: 98, height: 'mid', push: 7, knockdown: true, heavy: true, chip: 24, name: 'Monster Energy Blast' }, s.x, s.z)) { say('burst', s.x, s.z); r.ball = null; } else if (Math.sqrt(s.x * s.x + s.z * s.z) > R + .7) { say('burst', s.x, s.z); r.ball = null; } }
      r.guard = 'open'; show('special2', imp('special2') + (f - go) * .5); return f < go + 58; }
    case 'pursuit': {      // out of the dark, three times, never from the same side
      const T = h.bossPhase > 2 ? 58 : 66, first = 22; if (f < first) { show('taunt', 112 + f * .4); r.guard = 'break'; if (f === 2) say('smoke'); return true; } const k = f - first, i = Math.floor(k / T), u = k % T; if (i > 2) { r.guard = 'open'; away(false); show('h3', imp('h3') + 4 + (k - 3 * T) * .5); return k < 3 * T + 50; }
      if (u === 0) { away(true); say('gone'); } const come = 20, blow = come + (h.bossPhase > 2 ? 19 : 23), last = i === 2;
      if (u < come) { return true; }
      if (u === come) { const A = [2.5, -1.75, 3.05][i] * (h.frame % 2 ? 1 : -1), c = Math.cos(A), s = Math.sin(A), D = h.gap + .22, fx = q.fx, fz = q.fz; const [x, z] = inside(q.x + (fx * c + fz * s) * D, q.z + (-fx * s + fz * c) * D); b.x = x; b.z = z; b.y = 0; away(false); turn(1); say('appear'); r.hit = 0; }
      const clip = ['rp', 'upper', 'h3'][i], at = imp(clip); if (u < blow) { r.guard = 'armor'; if (u < blow - 7) turn(.12); show(clip, at * ((u - come) / (blow - come)) ** 1.5); return true; }
      if (u === blow) { say(last ? 'impact' : 'swing'); const x = q.x - b.x, z = q.z - b.z, d = Math.sqrt(x * x + z * z) || 1; if (d < h.gap + .62 && (x * b.fx + z * b.fz) / d > .55 && q.y < 1.3) h.reignHit(last ? { damage: 58, height: 'mid', push: 5, knockdown: true, heavy: true, chip: 16, name: 'Shadow Pursuit' } : { damage: 32, height: 'mid', push: 2.2, stun: 24, chip: 7, name: 'Shadow Pursuit' }, b.x, b.z); }
      r.guard = 'open'; show(clip, at + (u - blow) * .8); return true; }
    case 'roar': {      // the air itself, and then the ceiling
      const go = 44; if (f < go) { show('transform', 60 + f * .55); turn(.1); r.guard = f < 28 ? 'break' : 'armor'; if (f === 2) say('growl'); return true; }
      if (f === go) { say('roar'); r.wave = { x: b.x, z: b.z, r: .5, hit: false, max: 9, k: 'roar' }; }
      const k = f - go; r.guard = k < 50 ? 'armor' : 'open'; show('transform', 86 + Math.min(k, 60) * .5 + Math.max(0, k - 60) * .7);
      if (k >= 26 && k <= 106 && (k - 26) % 16 === 0) { const j = (k - 26) / 16, a = h.frame * 2.4 + j * 2.1, d = j % 2 ? 0 : .9; const [x, z] = inside(q.x + Math.cos(a) * d, q.z + Math.sin(a) * d, R); r.marks.push({ x, z, r: .62, t: 44, of: 44, kind: 'rock', dx: 0, dz: 0 }); }
      for (const m of r.marks) if (m.t === 0) { say('rock', m.x, m.z); if (Math.sqrt((q.x - m.x) ** 2 + (q.z - m.z) ** 2) < m.r + .16 && q.y < 1.4) h.reignHit({ damage: 26, height: 'mid', push: 1.5, stun: 22, chip: 8, name: 'Falling stone' }, ...front()); } r.marks = r.marks.filter(m => m.t > 0);
      return k < 156; }
    case 'hunt': {      // he leaves by the sky, listens, and comes back from where nobody is looking
      if (f < 26) { show('jump', f / 26 * 5); if (f === 4) say('growl'); return true; } if (f < 42) { r.guard = 'armor'; if (f === 26) say('leap'); show('jump', 8 + (f - 26) * .7); b.y = .1 + (f - 26) ** 2 * .055; return true; }
      if (f === 42) { away(true); say('gone'); r.hit = 0; } const aim = 128, dive = 168, D = 5.6, T = 24;
      if (f < aim) { const a = (f - 42) * .075 + (h.frame % 7), g = Math.min(1, (f - 42) / 30), x = q.x + Math.cos(a) * 2.6, z = q.z + Math.sin(a) * 2.6; const [px, pz] = inside(b.x + (x - b.x) * .12 * g, b.z + (z - b.z) * .12 * g, R); b.x = px; b.z = pz; if (f === 74 || f === 104) say('circle'); return true; }
      if (f === aim) { const A = [2.2, -2.2, 3.1, 1.6][(h.frame >> 2) & 3], c = Math.cos(A), s = Math.sin(A), x = q.fx * c + q.fz * s, z = -q.fx * s + q.fz * c; r.dx = -x; r.dz = -z; r.x = q.x; r.z = q.z; b.x = q.x + x * D; b.z = q.z + z * D; r.marks = [{ x: q.x, z: q.z, r: .62, t: dive - aim + 10, of: dive - aim + 10, kind: 'line', dx: r.dx, dz: r.dz }]; say('aim', b.x, b.z); return true; }
      if (f < dive) return true;
      if (f < dive + T) { const u = (f - dive) / T; if (f === dive) { away(false); say('dive', b.x, b.z); } b.fx = r.dx; b.fz = r.dz; b.x = r.x + r.dx * D * (u * 2 - 1); b.z = r.z + r.dz * D * (u * 2 - 1); b.y = .28 + 1.9 * (u * 2 - 1) ** 2; r.guard = 'break'; show('airPunch', imp('airPunch')); const x = q.x - b.x, z = q.z - b.z, al = x * r.dx + z * r.dz, sd = Math.abs(x * r.dz - z * r.dx); if (!r.hit && Math.abs(al) < .6 && sd < .72 && q.y < 1.5) { r.hit = 1; say('strike'); h.reignHit({ damage: 80, height: 'mid', push: 6, knockdown: true, heavy: true, chip: 26, name: 'Out of the Sky' }, b.x - r.dx, b.z - r.dz); } return true; }
      if (f === dive + T) { r.marks = []; away(true); say('gone'); const [x, z] = inside(q.x - r.dz * 2.5, q.z + r.dx * 2.5); r.x = x; r.z = z; b.x = x; b.z = z; b.y = 0; r.marks = [{ x, z, r: .8, t: 38, of: 38, kind: 'fall', dx: 0, dz: 0 }]; } const back = dive + T + 38;
      if (f < back - 8) return true; if (f < back) { away(false); if (f === back - 8) turn(1); b.y = (back - f) * .8; show('jump', 26); return true; }
      if (f === back) { b.y = 0; r.marks = []; say('land'); } r.guard = 'open'; turn(.1); show('jump', Math.min(C.jump.frames - 1, (C.jump.land ?? 30) + (f - back) * .5)); return f < back + 34; }
  }
}
/** What the other one has to do in the next moments, for a computer that has to stay alive: which answer, and in how many frames. */
export function threat(h: Host): { how: 'side' | 'jump' | 'block'; t: number; id: number } | null {
  const r = h.reign; if (!r) return null; const q = h.a[0], b = h.a[1], key = h.frame - r.f;
  if (r.wave && !r.wave.hit) { const w = r.wave, d = Math.sqrt((q.x - w.x) ** 2 + (q.z - w.z) ** 2), t = (d - w.r) / ((w.k === 'roar' ? 9.5 : 7) * DT); if (t > 0) return { how: 'jump', t, id: key + 1 }; }
  if (r.ball) { const d = Math.sqrt((q.x - r.ball.x) ** 2 + (q.z - r.ball.z) ** 2); return { how: 'side', t: d / (9.6 * DT), id: key + 2 }; }
  if (r.id === 'blast' && r.f > 46 && r.f < 64) return { how: 'side', t: 20, id: key + 2 };
  for (const m of r.marks) { const x = q.x - m.x, z = q.z - m.z, d = m.kind === 'line' ? Math.abs(x * m.dz - z * m.dx) : Math.sqrt(x * x + z * z); if (d < m.r + .5) return { how: r.id === 'skyfall' && m.t > 40 ? 'side' : 'side', t: m.t, id: key + 3 + m.of }; }
  if (r.id === 'pursuit' && r.seen && r.f > 22) { const u = (r.f - 22) % (h.bossPhase > 2 ? 58 : 66); if (u >= 20 && u < 44) return { how: 'block', t: 43 - u, id: key + 10 + Math.floor(r.f / 58) }; }
  if (r.id === 'earth' && r.f > 36 && r.f < 108) return { how: 'side', t: Math.max(4, 50 - r.f), id: key + 5 }; void b; return null;
}
