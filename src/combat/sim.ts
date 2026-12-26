import { I, type FightEvent, type FighterDef, type FighterState, type InputBits, type Move, type MoveId, type Phase, type Projectile, type Tracks } from './types';
import { joint, pose } from './tracks';

export const ARENA_R = 6.4, BODY_R = .34, GRAV = 17, BUFFER = 8, ROUND_SECONDS = 60, WINS_NEEDED = 2;
const DT = 1 / 60, FREE = new Set(['idle', 'walkF', 'walkB', 'side', 'crouch', 'block', 'run', 'dashF', 'dashB']);
const HURT: [string, number, 'head' | 'body' | 'legs'][] = [['head', .16, 'head'], ['chest', .24, 'body'], ['hips', .21, 'body'], ['kneeL', .14, 'legs'], ['kneeR', .14, 'legs'], ['footL', .12, 'legs'], ['footR', .12, 'legs']];

const LIFE: Record<Projectile['kind'], number> = { fireball: 100, trap: 330, firestorm: 52, icewave: 50, quake: 42, flurry: 61, bolts: 66 };
/** Frames on which the four lightning strikes land. The spot is chosen nine frames earlier, so moving away dodges them. */
export const BOLT_AT = [14, 30, 46, 62], BOLT_LEAD = 9;

export interface SimOptions { training?: boolean; seconds?: number; infiniteMeter?: boolean }

/** Deterministic fight simulation: same inputs always give the same fight. No rendering, timers or random numbers inside. */
export class FightSim {
  a: [FighterState, FighterState]; projectiles: Projectile[] = []; events: FightEvent[] = [];
  frame = 0; hitstop = 0; superFreeze = 0; superBy: 0 | 1 = 0; phase: Phase = 'intro'; phaseT = 0; round = 1; timer: number; lastWinner: 0 | 1 | -1 = -1;
  constructor(public defs: [FighterDef, FighterDef], public tracks: [Tracks, Tracks], public opt: SimOptions = {}) {
    this.timer = (opt.seconds ?? ROUND_SECONDS) * 60; this.a = [this.spawn(0), this.spawn(1)];
    if (opt.training) { this.phase = 'fight'; } else this.events.push({ t: 'round', n: 1 });
  }
  private spawn(p: 0 | 1, keep?: FighterState): FighterState {
    const s = p ? 1 : -1;
    return { x: s * 1.25, z: 0, y: 0, vx: 0, vz: 0, vy: 0, fx: -s, fz: 0, st: 'idle', f: 0, move: null, contact: 0, dur: 0, hitKind: 'high', crouching: false, sideDir: 0, jumpDir: 0,
      hp: this.defs[p].health, meter: this.opt.infiniteMeter ? 100 : keep?.meter ?? 0, cd1: 0, cd2: 0, burn: 0, slow: 0, shock: 0, rage: 0, rageUsed: keep?.rageUsed ?? false, ultUsed: false, combo: 0, comboDamage: 0, juggle: 0, invuln: 0, wins: keep?.wins ?? 0,
      prev: 0, buf: 0, bufMove: null, tapF: 0, tapB: 0, hist: 0, clipT: p * 21 };
  }
  resetPositions() { this.a = [this.spawn(0, this.a[0]), this.spawn(1, this.a[1])]; this.projectiles = []; }
  private set(s: FighterState, st: FighterState['st'], dur = 0) { if (s.st !== st) s.clipT = 0; s.st = st; s.f = 0; s.dur = dur; if (st !== 'attack') s.move = null; s.contact = 0; }

  /** Advance one 60 Hz step. Read `events` afterwards for sound and effects. */
  step(i0: InputBits, i1: InputBits) {
    this.events = []; this.frame++; const inp = [i0, i1];
    if (this.phase === 'intro') { if (++this.phaseT === 100) { this.phase = 'fight'; this.phaseT = 0; this.events.push({ t: 'fight' }); } for (const s of this.a) { s.clipT++; s.prev = 0; } return; }
    const live = this.phase === 'fight';
    // Inputs are remembered even while the action is frozen, so buffered presses are never lost.
    for (const p of [0, 1] as const) this.read(p, live ? inp[p] : 0);
    if (this.superFreeze > 0) { this.superFreeze--; const s = this.a[this.superBy]; if (s.st === 'attack' && s.f < 30) { s.f++; } return; }
    if (this.hitstop > 0) { this.hitstop--; return; }
    for (const p of [0, 1] as const) this.act(p, live ? inp[p] : 0);
    for (const p of [0, 1] as const) this.move(p);
    this.separate();
    if (live) { this.strikes(); this.runProjectiles(); }
    if (live && !this.opt.training) { this.timer--; this.checkEnd(); }
    if (this.opt.training) this.trainingRules();
    if (!live) this.afterRound();
  }

  private read(p: 0 | 1, b: InputBits) {
    const s = this.a[p], press = b & ~s.prev; s.prev = b;
    if (s.buf > 0) s.buf--; else s.bufMove = null; if (s.tapF > 0) s.tapF--; if (s.tapB > 0) s.tapB--; if (s.hist > 0) s.hist--;
    const put = (m: MoveId) => { s.bufMove = m; s.buf = BUFFER; }, low = !!(b & I.CROUCH), air = s.y > 0 || (s.st === 'jump');
    const lp = press & I.LP, rp = press & I.RP;
    if (press & I.ULT) put('ultimate'); else if (press & I.SPECIAL) put(low ? 'special2' : 'special1');
    else if ((lp && (b & I.RP)) || (rp && (b & I.LP))) { put('throw'); s.hist = 14; }
    else if (lp || rp) put(air ? 'airPunch' : low && rp ? 'upper' : lp ? 'lp' : 'rp');
    else if (press & (I.LK | I.RK)) put(air ? 'airKick' : low ? 'low' : press & I.LK ? 'lk' : 'rk');
    if (press & I.F) { if (s.tapF > 0) s.tapF = -1; else s.tapF = 14; } if (press & I.B) { if (s.tapB > 0) s.tapB = -1; else s.tapB = 14; }
    if (press & I.DASH) { if (b & I.B) s.tapB = -1; else s.tapF = -1; }
  }
  private slowK(s: FighterState) { return s.slow > 0 ? .7 : 1; }

  private canStart(p: 0 | 1, m: Move): boolean {
    const s = this.a[p]; if (m.cost && s.meter < m.cost) return false;
    if (m.id === 'special1' && s.cd1 > 0) return false; if (m.id === 'special2' && s.cd2 > 0) return false; if (m.id === 'ultimate' && s.ultUsed && !this.opt.training) return false; return true;
  }
  private start(p: 0 | 1, id: MoveId) {
    const s = this.a[p], m = this.defs[p].moves[id]; s.bufMove = null; s.buf = 0; const vy = s.vy, y = s.y, vx = s.vx, vz = s.vz;
    if (m.cost && !this.opt.infiniteMeter) s.meter -= m.cost; if (id === 'special1') s.cd1 = m.cooldown!; if (id === 'special2') s.cd2 = m.cooldown!;
    this.set(s, 'attack'); s.move = id; s.crouching = false; if (y > 0) { s.vy = vy; s.vx = vx; s.vz = vz; } else { this.face(p); s.vx = s.vz = 0; }
    if (id === 'ultimate') { s.ultUsed = true; this.superFreeze = 34; this.superBy = p; s.invuln = 40; this.events.push({ t: 'super', p }); } else if (m.cost) this.events.push({ t: 'cast', p, move: id }); else this.events.push({ t: 'whoosh', p, move: id });
  }
  private face(p: 0 | 1, max = 9) {
    const s = this.a[p], o = this.a[1 - p]; let dx = o.x - s.x, dz = o.z - s.z; const d = Math.sqrt(dx * dx + dz * dz); if (d < .05) return; dx /= d; dz /= d;
    // limited turn rate keeps pivots smooth and makes sidestepping an attack possible
    let nx = s.fx + (dx - s.fx) * Math.min(1, max), nz = s.fz + (dz - s.fz) * Math.min(1, max); const n = Math.sqrt(nx * nx + nz * nz); if (n < .05) { nx = -dz; nz = dx; } else { nx /= n; nz /= n; } s.fx = nx; s.fz = nz;
  }

  private act(p: 0 | 1, b: InputBits) {
    const s = this.a[p], def = this.defs[p]; s.f++; s.clipT += this.slowK(s);
    if (s.cd1 > 0) s.cd1--; if (s.cd2 > 0) s.cd2--; if (s.slow > 0) s.slow--; if (s.shock > 0) s.shock--; if (s.rage > 0) s.rage--; if (s.invuln > 0) s.invuln--;
    if (s.burn > 0) { s.burn--; if (s.burn % 6 === 0 && s.hp > 1 && this.phase === 'fight') s.hp = Math.max(1, s.hp - 1); }
    if (s.st === 'ko' || s.st === 'win') return;
    if (FREE.has(s.st)) {
      if (s.combo && s.st !== 'blockstun') { s.combo = 0; s.comboDamage = 0; s.juggle = 0; } this.face(p, .28);
      if ((b & I.RAGE) && !s.rageUsed && s.hp > 0 && (s.hp < def.health * .25 || this.opt.training)) { s.rageUsed = !this.opt.training; s.rage = 480; s.invuln = 26; this.set(s, 'rage', 26); this.events.push({ t: 'rage', p }); return; }
      if (s.bufMove) { const id = s.bufMove === 'airPunch' ? 'rp' : s.bufMove === 'airKick' ? 'rk' : s.bufMove, m = def.moves[id]; if (this.canStart(p, m)) return this.start(p, id); }
      if (b & I.JUMP) { this.set(s, 'jump'); s.jumpDir = b & I.F ? 1 : b & I.B ? -1 : 0; s.vx = s.vz = 0; this.events.push({ t: 'jump', p }); return; }
      if (s.st === 'dashF' || s.st === 'dashB') { if (s.f < s.dur) return; if (s.st === 'dashF' && (b & I.F)) { this.set(s, 'run'); return; } }
      if (s.st === 'run' && (b & I.F) && this.dist() > 1.1) { if (s.f % 16 === 1) this.events.push({ t: 'step', p }); return; }
      if (s.st === 'side' && s.f < s.dur) return;
      if (b & I.BLOCK) { s.crouching = !!(b & I.CROUCH); if (s.st !== 'block') this.set(s, 'block'); return; } s.crouching = false;
      if (b & I.CROUCH) { s.crouching = true; if (s.st !== 'crouch') this.set(s, 'crouch'); return; }
      if (s.tapF === -1) { s.tapF = 0; this.set(s, 'dashF', 13); this.events.push({ t: 'step', p }); return; } if (s.tapB === -1) { s.tapB = 0; this.set(s, 'dashB', 15); this.events.push({ t: 'step', p }); return; }
      const side = b & I.L ? 1 : b & I.R ? -1 : 0; if (side) { s.sideDir = side; this.set(s, 'side', 12); if (this.frame % 2) this.events.push({ t: 'step', p }); return; }
      const want = b & I.F ? 'walkF' : b & I.B ? 'walkB' : 'idle'; if (s.st !== want) this.set(s, want as any); return;
    }
    switch (s.st) {
      case 'jump':
        if (s.dur > 0) { if (s.f >= s.dur + 8) this.set(s, 'idle'); break; }
        if (s.f === 5) { s.vy = 6.8; s.y = .01; s.vx = s.fx * s.jumpDir * 2.9; s.vz = s.fz * s.jumpDir * 2.9; }
        if (s.y > .25 && (s.bufMove === 'airPunch' || s.bufMove === 'airKick' || s.bufMove === 'lp' || s.bufMove === 'rp' || s.bufMove === 'lk' || s.bufMove === 'rk')) this.start(p, /k/i.test(s.bufMove.slice(-1)) ? 'airKick' : s.bufMove === 'airPunch' || s.bufMove.endsWith('p') ? 'airPunch' : 'airKick'); break;
      case 'attack': {
        const m = def.moves[s.move!], total = m.startup + m.active + m.recovery;
        if (s.f <= 4 && s.bufMove === 'throw' && (m.id === 'lp' || m.id === 'rp')) return this.start(p, 'throw');   // two punches pressed a few frames apart still count as a throw
        if (s.f < m.startup * .6 && s.y <= 0) this.face(p, .10);
        if (s.y <= 0 && m.lunge && s.f <= m.startup) { const v = m.lunge / (m.startup * DT) * this.slowK(s), d = this.dist(); const k = d > BODY_R * 2 + .12 ? v : 0; s.vx = s.fx * k; s.vz = s.fz * k; }
        if (m.spawn && s.f === m.startup) this.spawnProjectile(p, m);
        if (s.contact && s.f > s.contact + 1 && s.bufMove && m.cancel?.includes(s.bufMove) && this.canStart(p, def.moves[s.bufMove])) return this.start(p, s.bufMove);
        if (s.y > 0) break; if (s.f >= total) this.set(s, 'idle'); break;
      }
      case 'throwing': { const o = this.a[1 - p]; if (s.f === 14 && o.st === 'thrown') { const m = def.moves.throw; this.damage(p, m, o, o.x, 1.1, o.z, false, false); } if (s.f >= 36) this.set(s, 'idle'); break; }
      case 'thrown': if (s.f <= 14 && s.bufMove === 'throw') { const o = this.a[1 - p]; this.set(s, 'blockstun', 14); this.set(o, 'blockstun', 14); this.push(s, o, 3.6); this.push(o, s, 3.6); s.bufMove = null; this.events.push({ t: 'throwEscape' }); } else if (s.f > 40) this.set(s, 'idle'); break;
      case 'block': case 'blockstun': if (s.f >= s.dur) { this.set(s, b & I.BLOCK ? 'block' : 'idle'); } break;
      case 'hitstun': case 'frozen': if (s.f >= s.dur) this.set(s, 'idle'); break;
      case 'down': if (s.f >= 34 || (s.f > 16 && (b & (I.JUMP | I.F | I.B)))) { this.set(s, 'getup', 46); s.invuln = 52; s.combo = 0; s.comboDamage = 0; s.juggle = 0; } break;
      case 'getup': if (s.f >= s.dur) this.set(s, 'idle'); break;
      case 'rage': if (s.f >= s.dur) this.set(s, 'idle'); break;
    }
  }
  dist() { const [a, b] = this.a, dx = a.x - b.x, dz = a.z - b.z; return Math.sqrt(dx * dx + dz * dz); }
  private push(s: FighterState, from: FighterState, v: number) { let dx = s.x - from.x, dz = s.z - from.z; const d = Math.sqrt(dx * dx + dz * dz) || 1; dx /= d; dz /= d; s.vx = dx * v; s.vz = dz * v; }

  private move(p: 0 | 1) {
    const s = this.a[p], d = this.defs[p], k = this.slowK(s); let vx = 0, vz = 0; const fwd = (v: number) => { vx = s.fx * v * k; vz = s.fz * v * k; };
    switch (s.st) {
      case 'walkF': fwd(d.walkF); break; case 'walkB': fwd(-d.walkB); break; case 'run': fwd(4.3); break;
      case 'dashF': fwd(d.dash * (1 - s.f / s.dur * .7)); break; case 'dashB': fwd(-d.dash * .92 * (1 - s.f / s.dur * .8)); break;
      case 'side': { const v = 3.5 * (1 - s.f / s.dur * .45) * s.sideDir * k; vx = s.fz * v; vz = -s.fx * v; break; }
      default: vx = s.vx; vz = s.vz; if (s.y <= 0) { const fr = s.st === 'attack' ? .80 : .88; s.vx *= fr; s.vz *= fr; }
    }
    s.x += vx * DT; s.z += vz * DT;
    if (s.y > 0 || s.vy > 0) {
      s.vy -= GRAV * DT * (s.st === 'air' ? 1 + s.juggle * .12 : 1); s.y += s.vy * DT;
      if (s.y <= 0) { s.y = 0; s.vy = 0;
        if (s.st === 'air') { this.set(s, s.hp <= 0 ? 'ko' : 'down'); s.vx *= .35; s.vz *= .35; this.events.push({ t: 'land', p, hard: true }); }
        else if (s.st === 'jump') { s.dur = s.f; s.vx = s.vz = 0; this.events.push({ t: 'land', p, hard: false }); } else if (s.st === 'attack') { this.set(s, 'jump'); s.f = 30; s.dur = 28; s.vx = s.vz = 0; this.events.push({ t: 'land', p, hard: false }); } } }
    const r = Math.sqrt(s.x * s.x + s.z * s.z); if (r > ARENA_R) { const sp = Math.sqrt(s.vx * s.vx + s.vz * s.vz); s.x *= ARENA_R / r; s.z *= ARENA_R / r; if (sp > 3 && (s.st === 'air' || s.st === 'hitstun')) { this.events.push({ t: 'wall', p }); s.vx *= -.15; s.vz *= -.15; } }
  }
  private separate() {
    const [a, b] = this.a; if (Math.abs(a.y - b.y) > 1.15 || a.st === 'down' || b.st === 'down' || a.st === 'ko' || b.st === 'ko') return;
    let dx = b.x - a.x, dz = b.z - a.z; let d = Math.sqrt(dx * dx + dz * dz); const min = BODY_R * 2; if (d >= min) return; if (d < 1e-4) { dx = a.fx; dz = a.fz; d = 1; } const q = (min - Math.min(d, min)) / 2; dx /= d; dz /= d;
    a.x -= dx * q; a.z -= dz * q; b.x += dx * q; b.z += dz * q; for (const s of this.a) { const r = Math.sqrt(s.x * s.x + s.z * s.z); if (r > ARENA_R) { s.x *= ARENA_R / r; s.z *= ARENA_R / r; } }
  }

  /** Swept test of the attacking hand or foot against the opponent's body volumes, only on active frames. */
  private strikes() {
    const q0: [number, number, number] = [0, 0, 0], q1: [number, number, number] = [0, 0, 0], q2: [number, number, number] = [0, 0, 0], h: [number, number, number] = [0, 0, 0]; const found: [0 | 1, Move, number, number, number][] = [];
    for (const p of [0, 1] as const) {
      const s = this.a[p], o = this.a[1 - p]; if (s.st !== 'attack' || s.contact) continue; const m = this.defs[p].moves[s.move!]; const air = m.id === 'airPunch' || m.id === 'airKick'; if (s.f < m.startup || s.f >= m.startup + m.active || (air && s.y <= 0)) continue;
      if (o.invuln > 0 || o.st === 'down' || o.st === 'getup' || o.st === 'ko') continue;
      if (m.height === 'throw') { const dx = o.x - s.x, dz = o.z - s.z, d = this.dist(); if (d < 1.12 && dx * s.fx + dz * s.fz > .6 * d && o.y <= 0 && !['air', 'hitstun', 'blockstun', 'thrown', 'jump'].includes(o.st) && !(o.st === 'crouch')) { s.contact = s.f; this.set(s, 'throwing'); this.set(o, 'thrown'); this.face((1 - p) as 0 | 1); s.vx = s.vz = o.vx = o.vz = 0; } continue; }
      if (!m.limb) continue; const c = this.tracks[p].clips[m.clip], t = pose(this.defs[p], this.tracks[p], s).t; joint(this.tracks[p], s, m.clip, t, m.limb, p === 1, q1); joint(this.tracks[p], s, m.clip, Math.max(0, t - (c.impact! / m.startup)), m.limb, p === 1, q0);
      // The forearm or shin counts too, so a fully extended limb cannot pass through someone standing close.
      joint(this.tracks[p], s, m.clip, t, m.limb.replace('hand', 'elbow').replace('foot', 'knee'), p === 1, q2); for (let i = 0; i < 3; i++) q2[i] += (q1[i] - q2[i]) * .35;
      if (o.st === 'crouch' || (o.st === 'block' && o.crouching)) if (m.height === 'high') continue;
      const op = pose(this.defs[1 - p], this.tracks[1 - p], o);
      for (const [name, r] of HURT) { joint(this.tracks[1 - p], o, op.clip, op.t, name, p === 0, h); if (segDist(q0, q1, h) <= r + m.radius || segDist(q2, q1, h) <= r + m.radius * .6) { found.push([p, m, (q1[0] + h[0]) / 2, (q1[1] + h[1]) / 2, (q1[2] + h[2]) / 2]); break; } }
    }
    for (const [p, m, x, y, z] of found) { const s = this.a[p]; s.contact = s.f; this.connect(p, m, x, y, z); }
  }
  /** Decides block, hit or counter-hit once contact is certain. */
  private connect(p: 0 | 1, m: Move, x: number, y: number, z: number): boolean {
    const s = this.a[p], o = this.a[1 - p]; const guarding = (o.st === 'block' || (o.st === 'blockstun')) && o.y <= 0 && o.fx * (s.x - o.x) + o.fz * (s.z - o.z) > 0; const ok = guarding && (o.crouching ? m.height !== 'mid' : m.height !== 'low');
    if (ok) {
      const rem = m.startup + m.active + m.recovery - (s.st === 'attack' ? s.f : m.startup + m.active + m.recovery - 18); const chip = m.chip ?? 0; o.hp = Math.max(1, o.hp - chip); this.gain(p, m.damage * .06); this.gain((1 - p) as 0 | 1, m.damage * .05); const c = o.crouching; this.set(o, 'blockstun', Math.max(8, rem + m.blockAdv)); o.crouching = c;
      this.push(o, s, m.push * .75); this.hitstop = m.heavy ? 6 : 4; this.events.push({ t: 'block', p: (1 - p) as 0 | 1, x, y, z, heavy: !!m.heavy }); return false;
    }
    const counter = o.st === 'attack' && o.move !== null && o.f < this.defs[1 - p].moves[o.move].startup + 2; this.damage(p, m, o, x, y, z, counter, true); return true;
  }
  private gain(p: 0 | 1, v: number) { const s = this.a[p]; s.meter = Math.min(100, s.meter + v); }
  private damage(p: 0 | 1, m: Move, o: FighterState, x: number, y: number, z: number, counter: boolean, stop: boolean) {
    const s = this.a[p], d = this.defs[p], od = this.defs[1 - p], n = o.combo; const scale = Math.max(.35, Math.pow(.88, n));
    const dmg = Math.max(1, Math.round(m.damage * d.attack / od.defense * scale * (counter ? 1.2 : 1) * (s.rage > 0 ? 1.15 : 1)));
    o.hp = Math.max(0, o.hp - dmg); o.combo++; o.comboDamage += dmg; this.gain(p, dmg * .13); this.gain((1 - p) as 0 | 1, dmg * .09);
    const rem = s.st === 'attack' ? m.startup + m.active + m.recovery - s.f : 18; const wasAir = o.y > 0 || o.st === 'air', dead = o.hp <= 0; const lying = o.st === 'down';
    this.push(o, s, m.push); if (m.effect === 'burn') o.burn = 240; if (m.effect === 'slow') o.slow = 240; if (m.effect === 'shock') o.shock = 70;
    if (m.launch && !lying) { this.set(o, 'air'); o.vy = m.launch; o.y = Math.max(o.y, .02); o.juggle++; }
    else if (wasAir || m.knockdown || dead) { this.set(o, 'air'); o.vy = wasAir ? Math.max(1.6, 3.9 - o.juggle * .7) : dead ? 3.4 : 2.7; o.y = Math.max(o.y, .02); o.juggle++; }
    else { const k = Math.max(.6, 1 - n * .06); this.set(o, 'hitstun', Math.max(10, Math.round((rem + m.hitAdv + (counter ? 6 : 0) + (m.effect === 'shock' ? 10 : 0)) * k))); o.hitKind = y > 1.25 ? 'high' : 'mid'; }
    if (stop) this.hitstop = dead ? 14 : m.heavy ? 9 : 5; this.events.push({ t: 'hit', p: (1 - p) as 0 | 1, x, y, z, dmg, heavy: !!m.heavy || counter, counter, move: m.id, element: !!m.cost, combo: o.combo });
  }

  private spawnProjectile(p: 0 | 1, m: Move) {
    const s = this.a[p], kind = m.spawn!, off = kind === 'fireball' ? .8 : kind === 'trap' ? 1.35 : kind === 'icewave' ? .7 : 0; if (kind === 'trap') this.projectiles = this.projectiles.filter(q => !(q.kind === 'trap' && q.owner === p));
    let x = s.x + s.fx * off, z = s.z + s.fz * off; if (kind === 'trap') { const d = Math.min(2.2, Math.max(1.1, this.dist())); x = s.x + s.fx * d; z = s.z + s.fz * d; }
    this.projectiles.push({ kind, owner: p, x, z, dx: s.fx, dz: s.fz, f: 0, life: LIFE[kind], hit: false, r: 0 }); this.events.push({ t: 'spawn', kind, x, z });
  }
  private runProjectiles() {
    for (const q of this.projectiles) {
      q.f++; const o = this.a[1 - q.owner], m = this.defs[q.owner].moves[q.kind === 'fireball' || q.kind === 'trap' || q.kind === 'quake' ? 'special2' : 'ultimate'], open = o.invuln <= 0 && !['down', 'getup', 'ko'].includes(o.st); const dx = o.x - q.x, dz = o.z - q.z, d = Math.sqrt(dx * dx + dz * dz);
      if (q.kind === 'fireball') { q.x += q.dx * 8.5 * DT; q.z += q.dz * 8.5 * DT; if (Math.sqrt(q.x * q.x + q.z * q.z) > ARENA_R + .8) { q.f = q.life; this.events.push({ t: 'burst', kind: q.kind, x: q.x, z: q.z }); }
        else if (open && d < .3 + BODY_R && o.y < 1.05) { this.connect(q.owner, m, q.x, 1.2, q.z); q.f = q.life; this.events.push({ t: 'burst', kind: q.kind, x: q.x, z: q.z }); } }
      else if (q.kind === 'trap') { q.r = m.radius; if (q.f > 14 && open && o.y <= .02 && d < q.r) { this.events.push({ t: 'burst', kind: q.kind, x: q.x, z: q.z }); this.damage(q.owner, { ...m, knockdown: false }, o, o.x, .4, o.z, false, true); if (o.hp > 0) { this.set(o, 'frozen', 58); o.slow = 120; } q.f = q.life; } }
      else if (q.kind === 'firestorm') { const r0 = q.r; q.r = .5 + q.f * .098; if (!q.hit && open && d < q.r + .3 && d > r0 - .5) { q.hit = true; this.connect(q.owner, m, o.x, 1.1, o.z); } }
      else if (q.kind === 'quake') { q.r = .5 + q.f * .078; if (!q.hit && open && o.y < .2 && d < q.r + .3 && d > q.r - .75) { q.hit = true; this.connect(q.owner, m, o.x, .35, o.z); } }
      else if (q.kind === 'flurry') {   // Twelve Rounds: one punch every five frames for as long as the boxer keeps his feet
        const s = this.a[q.owner]; if (s.st !== 'attack' || s.move !== 'ultimate') { q.f = q.life; continue; }
        if (q.f % 5 === 1 && q.f < 60) { const n = (q.f - 1) / 5, last = n === 11, near = this.dist() < 1.75 && open; if (near) { s.contact = 0; const ok = this.connect(q.owner, last ? { ...m, damage: 330 } : { ...m, damage: 27, launch: undefined, heavy: false, push: .5, hitAdv: 4, chip: 40 }, o.x - s.fx * .12, last ? 1.5 : n % 3 === 2 ? 1.1 : 1.48, o.z - s.fz * .12); if (!ok) q.f = q.life; else { this.hitstop = last ? 14 : 2; if (!last && o.st === 'air') { o.vy = Math.max(o.vy, 1.2); } } } if (n < 11 && this.dist() > 1.0) { s.vx = s.fx * 2.4; s.vz = s.fz * 2.4; } }
      }
      else if (q.kind === 'bolts') {    // Skybreaker: the ground marks where each strike will land
        const n = BOLT_AT.findIndex(t => q.f <= t); if (n < 0) continue; if (q.f === BOLT_AT[n] - BOLT_LEAD) { q.x = o.x; q.z = o.z; }
        if (q.f === BOLT_AT[n]) { this.events.push({ t: 'burst', kind: q.kind, x: q.x, z: q.z }); const last = n === 3, k = Math.sqrt((o.x - q.x) ** 2 + (o.z - q.z) ** 2); if (open && k < .72) this.connect(q.owner, last ? { ...m, damage: 135 } : { ...m, damage: 72, launch: undefined, push: .4, hitAdv: 6, chip: 12 }, o.x, 1.3 + o.y, o.z); }
      }
      else { q.r = q.f * .15; const along = dx * q.dx + dz * q.dz, side = Math.abs(dx * q.dz - dz * q.dx); if (!q.hit && open && o.y < .5 && along > -.5 && along < q.r + .3 && side < m.radius) { q.hit = true; this.connect(q.owner, m, o.x, 1.0, o.z); this.events.push({ t: 'burst', kind: q.kind, x: o.x, z: o.z }); } }
    }
    this.projectiles = this.projectiles.filter(q => q.f < q.life);
  }
  private checkEnd() {
    const [a, b] = this.a, ko = a.hp <= 0 || b.hp <= 0, out = this.timer <= 0; if (!ko && !out) return; const w: 0 | 1 | -1 = a.hp === b.hp || (a.hp <= 0 && b.hp <= 0) ? -1 : a.hp > b.hp ? 0 : 1;
    this.lastWinner = w; if (w >= 0) this.a[w as 0 | 1].wins++; else { a.wins++; b.wins++; if (a.wins >= WINS_NEEDED && b.wins >= WINS_NEEDED) { a.wins = b.wins = WINS_NEEDED - 1; } }
    this.phase = 'roundEnd'; this.phaseT = 0; this.projectiles = []; this.events.push({ t: 'ko', winner: w, perfect: w >= 0 && this.a[w as 0 | 1].hp >= this.defs[w as 0 | 1].health, timeout: !ko });
  }
  private afterRound() {
    this.phaseT++; const w = this.lastWinner; if (this.phaseT === 80 && w >= 0) { const s = this.a[w as 0 | 1]; if (s.y <= 0) { this.set(s, 'win'); s.vx = s.vz = 0; } }
    if (this.phase === 'roundEnd' && this.phaseT > 250) { const m = this.a.findIndex(s => s.wins >= WINS_NEEDED); if (m >= 0) { this.phase = 'matchEnd'; this.phaseT = 0; this.events.push({ t: 'match', winner: m as 0 | 1 }); return; } this.round++; this.timer = (this.opt.seconds ?? ROUND_SECONDS) * 60; this.resetPositions(); this.phase = 'intro'; this.phaseT = 0; this.events.push({ t: 'round', n: this.round }); }
  }
  private trainingRules() { for (const p of [0, 1] as const) { const s = this.a[p]; if (this.opt.infiniteMeter) { s.meter = 100; s.cd1 = Math.min(s.cd1, 30); s.cd2 = Math.min(s.cd2, 30); } if (s.st === 'ko') { this.set(s, 'getup', 46); } if (FREE.has(s.st) && s.f > 40 && s.combo === 0) s.hp = this.defs[p].health; if (s.hp <= 0) s.hp = 1; } }
  /** Cheap fingerprint of the whole fight, used by tests and later by online play to detect a mismatch. */
  checksum() { let h = 2166136261; const mix = (v: number) => { h ^= Math.round(v * 1000) | 0; h = Math.imul(h, 16777619); }; for (const s of this.a) { mix(s.x); mix(s.z); mix(s.y); mix(s.hp); mix(s.f); mix(s.meter); mix(s.st.length); } mix(this.timer); return h >>> 0; }
}
function segDist(a: number[], b: number[], p: number[]) { const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], wx = p[0] - a[0], wy = p[1] - a[1], wz = p[2] - a[2], l = ux * ux + uy * uy + uz * uz, t = l > 0 ? Math.min(1, Math.max(0, (wx * ux + wy * uy + wz * uz) / l)) : 0, x = wx - ux * t, y = wy - uy * t, z = wz - uz * t; return Math.sqrt(x * x + y * y + z * z); }
