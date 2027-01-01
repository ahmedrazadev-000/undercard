import { I, type HiddenId, type FightEvent, type FighterDef, type FighterState, type FilmPlan, type Hold, type InputBits, type Move, type MoveId, type Phase, type Projectile, type Tracks } from './types';
import { grabOf } from '../characters/reach'; import { clipFrame, joint, pose } from './tracks'; import { REIGN_FIRST, REIGN_WAIT, begin, pick, run, type Reign, type ReignId } from './reign';
/** How long a move lasts in all. */
export const lengthOf = (m: Move) => m.startup + (m.blows ? m.blows[m.blows.length - 1].at : 0) + m.active + m.recovery;
/** The blow a move is working on at frame `f`: which limb, when it lands and how high. Simple moves have only one. */
export const blowAt = (m: Move, f: number) => { if (!m.blows) return { limb: m.limb, at: m.startup, height: m.height, last: true }; const i = m.blows.findIndex(b => f < m.startup + b.at + m.active + 4), k = i < 0 ? m.blows.length - 1 : i, b = m.blows[k]; return { limb: b.limb, at: m.startup + b.at, height: b.height, last: k === m.blows.length - 1 }; };
export const isHidden = (id: string | null | undefined) => !!id && id[0] === 'h';
/** How close together the presses of a hidden move have to be, in frames. Settings can change it. */
export const RHYTHM = { window: 16 };

export const ARENA_R = 6.4, BODY_R = .45, GRAV = 17, BUFFER = 8, ROUND_SECONDS = 60, WINS_NEEDED = 2;
/** How far a high strike bends down or up to meet the head in front of it, in metres. The picture uses the same numbers. */
export const AIM_DOWN = .24, AIM_UP = .14;
/** Holds in which both feet stay on the floor. */ const GROUNDED = new Set(['clinch', 'arm', 'jolt', 'stiff']);
const DT = 1 / 60, FREE = new Set(['idle', 'walkF', 'walkB', 'side', 'crouch', 'block', 'run', 'dashF', 'dashB']);
/** The body as a chain of capsules, so there are no gaps at the neck, the waist or the thighs for a blow to slip through. */
const HURT: [string, string, number][] = [['head', 'head', .16], ['head', 'chest', .13], ['chest', 'chest', .24], ['chest', 'hips', .20], ['hips', 'hips', .21], ['hips', 'kneeL', .12], ['hips', 'kneeR', .12], ['kneeL', 'footL', .10], ['kneeR', 'footR', .10], ['kneeL', 'kneeL', .14], ['kneeR', 'kneeR', .14], ['footL', 'footL', .12], ['footR', 'footR', .12]];
/** Presses made while a fighter is busy wait this long for the first free moment. */
const PATIENCE = 30;

/** A fist has a size of its own: nearer to the skin than this, it touches. */ const TOUCH = .07;
const LIFE: Record<Projectile['kind'], number> = { fireball: 100, trap: 330, firestorm: 52, icewave: 50, quake: 42, flurry: 100, bolts: 66, shade: 80, pull: 26, orbit: 56, colosso: 60, wall: 26, well: 70, zero: 60, storm: 62, lance: 60, orb: 130, surge: 74, pulse: 78, cage: 60, cataclysm: 60, absolute: 74, hail: 90, howl: 26, comet: 46 };
/** How near each ultimate wants to be when it breaks out, in metres. */
const CLOSE_IN: Partial<Record<Projectile['kind'], number>> = { flurry: 1.0, colosso: 1.7, orbit: 2.6, zero: 2.2, firestorm: 3.6, pulse: 2.6, cataclysm: 1.5, absolute: 2.2 };
/** Everything that flies: its size, how high it travels, how fast, how far it lasts and how much its height may follow the body it is meant for. Each is thrown by one fighter only. */
export const FLY: Partial<Record<Projectile['kind'], { r: number; y: number; v: number; range: number; bend: number }>> = { fireball: { r: .17, y: 1.22, v: 8.5, range: 9, bend: .45 }, shade: { r: .20, y: 1.05, v: 6.4, range: 7.5, bend: .3 }, lance: { r: .07, y: 1.30, v: 13.5, range: 11, bend: .5 }, orb: { r: .26, y: 1.25, v: 5.6, range: 9.5, bend: .5 }, surge: { r: .16, y: .24, v: 5.5, range: 7, bend: 0 }, hail: { r: .08, y: 1.32, v: 10.5, range: 8.5, bend: .5 } };
/** From how far away the ultimates that run at somebody still get there, in metres. */
export const RUSH = 4.6;
const SPECIAL2 = new Set(['fireball', 'trap', 'quake', 'shade', 'pull', 'wall', 'well', 'lance', 'orb', 'surge', 'hail', 'howl', 'comet']);
/** When each slam, gust or lift of the longer ultimates lands. */
export const COLOSSO_AT = [1, 27, 53], STORM_AT = [8, 21, 34, 50];
/** Frames on which the four lightning strikes land. The spot is chosen nine frames earlier, so moving away dodges them. */
const ROUNDS = Array.from({ length: 12 }, (_, i) => 1 + i * 5);
/** Titan-X: three waves out of the ground. The boss: how the cage closes. */ export const PULSE_AT = [1, 24, 47], PULSE_V = .15, CAGE_AT = [22, 38, 54], CAGE_R = (f: number) => Math.max(.5, 3.1 - f * .049), COMET_AT = 30, COMET_LEAD = 13;
export const BOLT_AT = [14, 30, 46, 62], BOLT_LEAD = 9;

export interface SimOptions { training?: boolean; seconds?: number; infiniteMeter?: boolean; /** Player two is the final boss: phases, borrowed powers and one second chance. */ boss?: boolean; /** Powers the boss may copy, from fighters already beaten. */ borrow?: Move[]; /** Ultimates that connect are played out in full. Without this they keep their short form. */ films?: Record<string, FilmPlan> }

/** Deterministic fight simulation: same inputs always give the same fight. No rendering, timers or random numbers inside. */
export class FightSim {
  a: [FighterState, FighterState]; projectiles: Projectile[] = []; events: FightEvent[] = [];
  frame = 0; hitstop = 0; superFreeze = 0; superBy: 0 | 1 = 0; phase: Phase = 'intro'; phaseT = 0; round = 1; timer: number; lastWinner: 0 | 1 | -1 = -1;
  /** The ultimate that is being played out. Nobody can act and the clock stands still. */ cinema: { by: 0 | 1; t: number; plan: FilmPlan; total: number; dealt: number; next: number } | null = null;
  /** Boss only: 1 studies, 2 answers, 3 main event. */ bossPhase = 1; private borrowed = 0; private rose = false; /** The great power he is using now. */ reign: Reign | null = null; private reignCd = REIGN_FIRST; private reignN = 0; /** From the third phase to the end of the match. */ monster = false;
  constructor(public defs: [FighterDef, FighterDef], public tracks: [Tracks, Tracks], public opt: SimOptions = {}) {
    this.timer = (opt.seconds ?? ROUND_SECONDS) * 60; this.a = [this.spawn(0), this.spawn(1)];
    if (opt.training) { this.phase = 'fight'; } else this.events.push({ t: 'round', n: 1 });
  }
  private spawn(p: 0 | 1, keep?: FighterState): FighterState {
    const s = p ? 1 : -1;
    return { x: s * 1.25, z: 0, y: 0, vx: 0, vz: 0, vy: 0, fx: -s, fz: 0, st: 'idle', f: 0, move: null, contact: 0, dur: 0, hitKind: 'high', spin: false, fall: 0, leap: false, drop: 0, held: '', crouching: false, sideDir: 0, jumpDir: 0,
      hp: this.defs[p].health, meter: this.opt.infiniteMeter ? 100 : keep?.meter ?? 0, cd1: 0, cd2: 0, burn: 0, slow: 0, shock: 0, heavy: 0, haste: 0, armored: false, grab: 'throw', rage: 0, rageUsed: keep?.rageUsed ?? false, wantRage: 0, ultUsed: false, combo: 0, comboDamage: 0, juggle: 0, invuln: 0, wins: keep?.wins ?? 0,
      prev: 0, buf: 0, bufMove: null, tapF: 0, tapB: 0, lpT: 0, rpT: 0, clipT: p * 21, recent: [], stale: 0, breath: 100, next: [], log: [], back: -99, blow: -1, hcd: keep?.hcd ?? [0, 0, 0, 0, 0], sword: false };
  }
  resetPositions() { this.reign = null; this.reignCd = REIGN_FIRST; this.a = [this.spawn(0, this.a[0]), this.spawn(1, this.a[1])]; this.projectiles = []; }
  /** A blow of a great power. True if it reached him. */
  reignHit(m: Partial<Move> & { damage: number }, x: number, z: number) { const o = this.a[0]; if (o.invuln > 0 || ['down', 'getup', 'ko', 'frozen'].includes(o.st) || this.phase !== 'fight') return false; const b = this.a[1], bx = b.x, bz = b.z; b.x = x; b.z = z; const mv: Move = { ...this.defs[1].moves.special2, radius: .5, hitAdv: 6, blockAdv: 2, lunge: 0, chip: 6, spawn: undefined, limb: undefined, knockdown: false, heavy: false, effect: undefined, blows: undefined, push: 2, height: 'mid', ...m, id: 'special2' }; this.connect(1, mv, o.x, 1.15, o.z); b.x = bx; b.z = bz; return true; }
  reignEnd() { const b = this.a[1]; if (!this.reign) return; this.reign = null; b.act = undefined; b.y = Math.max(0, b.y); this.reignCd = REIGN_WAIT[this.bossPhase - 1]; const r = Math.sqrt(b.x * b.x + b.z * b.z); if (r > ARENA_R) { b.x *= ARENA_R / r; b.z *= ARENA_R / r; } if (b.st === 'reign' || b.st === 'gone') { this.set(b, 'idle'); b.y = 0; } this.events.push({ t: 'reign', id: 'roar', on: 'end', x: b.x, z: b.z }); }
  /** Starts one now. Used by the boss himself, and by tests. */
  startReign(id: ReignId) { const b = this.a[1]; this.set(b, 'reign'); b.vx = b.vz = b.vy = 0; b.bufMove = null; b.next.length = 0; b.crouching = false; this.reign = begin(this, id); }
  private runReign(live: boolean) {
    const b = this.a[1]; if (!this.reign) { if (this.reignCd > 0) this.reignCd--; const o = this.a[0]; if (live && this.reignCd <= 0 && FREE.has(b.st) && b.hp > 0 && !['down', 'getup', 'ko', 'air', 'thrown', 'hitstun', 'attack'].includes(o.st)) this.startReign(pick(this, this.reignN++)); return; }
    if (b.st !== 'reign' && b.st !== 'gone') { this.reignEnd(); return; } b.act = { clip: this.reign.clip, t: this.reign.t }; if (!live || !run(this, this.reign)) { this.reignEnd(); return; } b.act = { clip: this.reign.clip, t: this.reign.t }; if (b.st === 'gone') b.invuln = 2;
  }
  private set(s: FighterState, st: FighterState['st'], dur = 0) { if (s.st !== st) s.clipT = 0; s.st = st; s.f = 0; s.dur = dur; if (st !== 'attack') s.move = null; s.contact = 0; }

  /** Advance one 60 Hz step. Read `events` afterwards for sound and effects. */
  step(i0: InputBits, i1: InputBits) {
    this.events = []; this.frame++; const inp = [i0, i1];
    if (this.phase === 'intro') { if (++this.phaseT === 128 /* the round, Ready, Fight */) { this.phase = 'fight'; this.phaseT = 0; this.events.push({ t: 'fight' }); } this.a.forEach((s, i) => { /* the way they stand runs on through its own end, so that the fight always begins from the same picture */ if (this.phaseT === 1) s.clipT = Math.max(0, (this.tracks[i].clips.idle?.frames ?? 28) - 28); s.clipT++; if (this.phaseT === 28) s.clipT = 0; s.prev = 0; }); return; }
    const live = this.phase === 'fight';
    // Inputs are remembered even while the action is frozen, so buffered presses are never lost.
    for (const p of [0, 1] as const) this.read(p, live ? inp[p] : 0);
    if (this.cinema) { this.runFilm(); return; }
    if (this.superFreeze > 0) { this.superFreeze--; const s = this.a[this.superBy]; if (s.st === 'attack' && s.f < 30) { s.f++; } return; }
    if (this.hitstop > 0) { this.hitstop--; return; }
    for (const p of [0, 1] as const) this.act(p, live ? inp[p] : 0);
    for (const p of [0, 1] as const) this.move(p);
    this.separate();
    if (this.opt.boss || this.reign) this.runReign(live); if (live) { this.strikes(); this.runProjectiles(); }
    if (live && !this.opt.training) { if (this.a[1].st !== 'gone') this.timer--; this.checkEnd(); }
    if (this.opt.training) this.trainingRules();
    if (!live) this.afterRound();
  }

  private read(p: 0 | 1, b: InputBits) {
    const s = this.a[p], press = b & ~s.prev; s.prev = b; if (press & I.RAGE) { if (this.mayRage(p)) s.wantRage = 50; else if (this.phase === 'fight' && s.hp > 0 && s.rage <= 0) this.events.push({ t: 'norage', p, used: s.rageUsed }); } else if (s.wantRage > 0 && this.hitstop <= 0) s.wantRage--;
    if (this.hitstop <= 0 && this.superFreeze <= 0) { if (s.buf > 0) s.buf--; else { s.bufMove = null; s.next.length = 0; } } if (s.tapF > 0) s.tapF--; if (s.tapB > 0) s.tapB--; if (s.lpT > 0) s.lpT--; if (s.rpT > 0) s.rpT--;
    // Presses line up behind each other, so three quick buttons are three attacks. A power never waits in the line.
    const put = (m: MoveId) => { const cost = !!this.defs[p].moves[m].cost; if (s.bufMove && s.buf > 0 && !cost && m !== 'throw' && s.bufMove !== m && !isHidden(s.bufMove)) { if (s.next.length < 2 && s.next[s.next.length - 1] !== m) s.next.push(m); s.buf = Math.max(s.buf, this.patience(p)); return; } if (cost || m === 'throw') s.next.length = 0; s.bufMove = m; s.buf = this.patience(p); }, low = !!(b & I.CROUCH), air = s.y > 0 || (s.st === 'jump');
    const lp = press & I.LP, rp = press & I.RP;
    if (lp) s.lpT = 4; if (rp) s.rpT = 4;
    const bladed = !!this.defs[p].sword; if (bladed && (press & I.STANCE) && !air) { put(s.sword ? 'sheathe' : 'draw'); return this.taps(s, press, b); }
    if (bladed && s.sword && !air && (lp || rp) && this.frame - s.back <= 9) { s.bufMove = 'k8'; s.next.length = 0; s.buf = this.patience(p); s.lpT = s.rpT = 0; return this.taps(s, press, b); }
    const h = air ? null : this.hidden(p, press); if (h) { s.bufMove = h; s.next.length = 0; s.buf = Math.max(14, this.patience(p)); s.lpT = s.rpT = 0; } else
    if (press & I.ULT) put('ultimate'); else if (press & I.SPECIAL) put(low ? 'special2' : 'special1');
    else if ((lp && s.rpT > 0) || (rp && s.lpT > 0)) { put('throw'); s.lpT = s.rpT = 0; }   // only a real double press: rolling from one punch to the next must stay two punches
    else if (lp || rp) put(air ? 'airPunch' : low && rp ? 'upper' : lp ? 'lp' : 'rp');
    else if (press & (I.LK | I.RK)) put(air ? 'airKick' : low ? 'low' : press & I.LK ? 'lk' : 'rk');
    this.taps(s, press, b);
  }
  private taps(s: FighterState, press: InputBits, b: InputBits) {
    if (press & I.B) s.back = this.frame; if (press & I.F) { if (s.tapF > 0) s.tapF = -1; else s.tapF = 14; } if (press & I.B) { if (s.tapB > 0) s.tapB = -1; else s.tapB = 14; }
    if (press & I.DASH) { if (b & I.B) s.tapB = -1; else s.tapF = -1; }
  }
  /** Looks for this fighter's hidden moves in the last few presses. Works on presses only, so keyboard, controller and computer are all read the same way. */
  private hidden(p: 0 | 1, press: InputBits): HiddenId | null {
    const s = this.a[p], t = this.frame, W = RHYTHM.window, D = this.defs[p].moves;
    for (const [bit, k] of [[I.F, 'F'], [I.B, 'B'], [I.CROUCH, 'C'], [I.DASH, 'D'], [I.LP, '1'], [I.RP, '2'], [I.LK, '3'], [I.RK, '4']] as const) if (press & bit) s.log.push([k, t]); while (s.log.length > 14) s.log.shift();
    if (!(press & (I.LP | I.RP | I.LK | I.RK)) || (press & (I.SPECIAL | I.ULT))) return null; if (s.st === 'attack' && s.move && D[s.move].cost) return null;
    const A = s.log.filter(x => x[0] >= '1' && x[0] <= '4'), n = A.length; if (A.filter(x => t - x[1] < 54).length > 4) return null;      // hammering every button at once is not a combination
    const [k, now] = A[n - 1], prev = A[n - 2] as [string, number] | undefined, third = A[n - 3] as [string, number] | undefined;
    const P = (x: string) => x === '1' || x === '2', K = (x: string) => x === '3' || x === '4', at = (key: string) => { for (let i = s.log.length - 1; i >= 0; i--) if (s.log[i][0] === key) return s.log[i][1]; return -999; };
    const pair = !!prev && now - prev[1] <= W, alone = !third || !prev || prev[1] - third[1] > W, ran = s.st === 'dashF' || s.st === 'run' || (s.st === 'attack' && s.f <= 3 && t - at('D') < 16);
    const ok = (input: string): boolean => { switch (input) {
      case 'P+K': return !!prev && now - prev[1] <= 3 && P(k) !== P(prev[0]);
      case 'PP': return pair && alone && P(k) && prev![0] === k && now - prev![1] > 2; case 'KK': return pair && alone && K(k) && prev![0] === k && now - prev![1] > 2;
      case '14': return pair && alone && k === '4' && prev![0] === '1' && now - prev![1] > 3; case 'KP': return pair && alone && P(k) && K(prev![0]) && now - prev![1] > 3;
      case 'PPK': case 'KKP': { const [X, Y] = input === 'PPK' ? [P, K] : [K, P]; return !!third && !!prev && Y(k) && X(prev[0]) && third[0] === prev[0] && now - prev[1] <= W * 1.6 && prev[1] - third[1] <= W; }
      case 'FP': return P(k) && t - at('F') <= 6 && !ran; case 'BP': return P(k) && t - at('B') <= 9; case 'BK': return K(k) && t - at('B') <= 9;
      case 'CFP': case 'CFK': { const f = at('F'), c = at('C'); return (input === 'CFP' ? P(k) : K(k)) && t - f <= W && c <= f && f - c <= W * 1.4; }
      case 'FFP': return P(k) && ran; case 'FFK': return K(k) && ran; } return false; };
    let best: HiddenId | null = null, len = 0; for (const id of ['h1', 'h2', 'h3', 'h4', 'h5'] as HiddenId[]) { const m = D[id]; if (!m || s.hcd[+id[1] - 1] > 0 || (m.arm === 'hands' && s.sword) || m.input!.length < len || !ok(m.input!)) continue; best = id; len = m.input!.length; }
    return best;
  }
  /** Can the running attack turn into the hidden move that is waiting? A basic attack always can: its first press was the first half of the input. */
  private turns(s: FighterState, m: Move) { const b = s.bufMove; return isHidden(b) && s.y <= 0 && !m.cost && (!isHidden(m.id) || (!!m.cancel?.includes(b!) && s.f > m.startup + 2)); }
  /** How long a press made now is worth keeping: until the current move or stun is over, if that is soon. */
  private patience(p: 0 | 1) {
    const s = this.a[p]; let left = 0; if (s.st === 'attack' && s.move) { const m = this.defs[p].moves[s.move]; left = lengthOf(m) - s.f; /* early in a long move: keep it until the blow lands, when it can still turn into a combination */ if (left > PATIENCE) left = m.startup + m.active + 1 - s.f; } else if (s.st === 'throwing') left = 36 - s.f; else if (s.st === 'getup' || s.st === 'hitstun' || s.st === 'blockstun' || s.st === 'frozen' || s.st === 'rage') left = s.dur - s.f; else if (s.st === 'jump' && s.dur > 0) left = s.dur + 4 - s.f;
    return left > 0 && left <= PATIENCE ? Math.max(BUFFER, left + 2) : BUFFER;
  }
  /** The closest these two can stand. */
  get gap() { return (this.defs[0].body ?? BODY_R) + (this.defs[1].body ?? BODY_R); }
  private slowK(s: FighterState) { return s.slow > 0 ? .7 : 1; }

  private canStart(p: 0 | 1, m: Move): boolean {
    const s = this.a[p]; if (m.cost && s.meter < m.cost) return false;
    if (m.id === 'special1' && s.cd1 > 0) return false; if (m.id === 'special2' && s.cd2 > 0) return false; if (m.id === 'ultimate' && s.ultUsed && !this.opt.training) return false; if (isHidden(m.id) && s.hcd[+m.id[1] - 1] > 0) return false; return true;
  }
  private start(p: 0 | 1, id: MoveId) {
    if (p === 1 && this.opt.boss && id === 'special2' && this.bossPhase > 1 && this.opt.borrow?.length) { const b = this.opt.borrow[this.borrowed++ % this.opt.borrow.length], d = this.defs[1]; this.defs[1] = { ...d, moves: { ...d.moves, special2: { ...b, id: 'special2', clip: 'special2', limb: undefined, startup: 20, active: 2, recovery: 30, cost: 20, cooldown: 200 } } }; }
    const s = this.a[p]; if (s.sword) id = this.defs[p].sword?.[id] ?? id; const m = this.defs[p].moves[id]; if (id === 'draw' || (m.arm === 'sword' && !s.sword)) this.events.push({ t: 'draw', p }); if (id === 'sheathe') this.events.push({ t: 'sheathe', p }); const hid = isHidden(id), carry = hid && s.st === 'attack' && !s.contact && s.move && !isHidden(s.move) && s.f < this.defs[p].moves[s.move].startup ? s.f : 0; s.armored = false; s.bufMove = null; s.buf = 0; s.blow = -1; const vy = s.vy, y = s.y, vx = s.vx, vz = s.vz;
    if (m.cost && !this.opt.infiniteMeter) s.meter -= m.cost; if (id === 'special1') s.cd1 = m.cooldown!; if (id === 'special2') s.cd2 = m.cooldown!;
    this.set(s, 'attack'); s.move = id; s.crouching = false; if (m.arm === 'sword') s.sword = true; if (carry) s.f = Math.min(carry, m.startup - 5); if (y > 0) { s.vy = vy; s.vx = vx; s.vz = vz; } else { this.face(p, 9, true); s.vx = s.vz = 0; }
    // Using the same attack again and again makes it predictable: from the third time it hurts less, holds the opponent for less time and is easier to answer.
    const n = m.cost || hid ? 0 : s.recent.filter(x => x === id).length; const was = s.breath; if (!m.cost && !this.opt.training) s.breath = Math.max(0, s.breath - (hid ? 16 : m.heavy ? 14 : 11)); s.stale = Math.max(0, Math.min(4, n - 1), !m.cost && s.breath <= 0 ? 3 : !m.cost && s.breath < 24 ? 2 : 0); if (was >= 24 && s.breath < 24) this.events.push({ t: 'winded', p }); s.recent = [id, ...s.recent].slice(0, 5); if (n === 3) this.events.push({ t: 'stale', p });
    if (s.next.length) { s.bufMove = s.next.shift()!; s.buf = this.patience(p); } if (hid) { s.hcd[+id[1] - 1] = this.opt.training ? 30 : 300; this.events.push({ t: 'secret', p, move: id }, { t: 'whoosh', p, move: id }); return; }
    if (id === 'ultimate') { s.ultUsed = true; if (this.defs[p].element === 'feral') s.rage = Math.max(s.rage, 420); this.superFreeze = 34; this.superBy = p; s.invuln = 34; this.events.push({ t: 'super', p }); } else if (m.cost) this.events.push({ t: 'cast', p, move: id }); else this.events.push({ t: 'whoosh', p, move: id });
  }
  private face(p: 0 | 1, max = 9, aim = false) {
    const s = this.a[p], o = this.a[1 - p]; let dx = o.x - s.x, dz = o.z - s.z;
    // Blows are aimed at the body itself. Someone who sways, like a capoeirista, is not always above his own feet.
    if (aim) { const q = pose(this.defs[1 - p], this.tracks[1 - p], o), c: [number, number, number] = [0, 0, 0]; joint(this.tracks[1 - p], o, q.clip, q.t, 'chest', p === 0, c); dx = c[0] - s.x; dz = c[2] - s.z; }
    const d = Math.sqrt(dx * dx + dz * dz); if (d < .05 || (o.st === 'gone' && d < 1.4)) return; dx /= d; dz /= d;      // a shadow at your own feet gives no direction: keep looking where you looked, so that a step aside really leads away
    // limited turn rate keeps pivots smooth and makes sidestepping an attack possible
    let nx = s.fx + (dx - s.fx) * Math.min(1, max), nz = s.fz + (dz - s.fz) * Math.min(1, max); const n = Math.sqrt(nx * nx + nz * nz); if (n < .05) { nx = -dz; nz = dx; } else { nx /= n; nz /= n; } s.fx = nx; s.fz = nz;
  }

  /** Once a round, when a quarter of the health or less is left. In training whenever one likes. */
  private mayRage(p: 0 | 1) { const s = this.a[p]; return s.hp > 0 && s.rage <= 0 && (this.opt.training || (!s.rageUsed && s.hp < this.defs[p].health * .25)); }
  private act(p: 0 | 1, b: InputBits) {
    const s = this.a[p], def = this.defs[p]; s.f++; s.clipT += this.slowK(s);
    for (let i = 0; i < 5; i++) if (s.hcd[i] > 0) s.hcd[i]--; if (s.cd1 > 0) s.cd1--; if (s.cd2 > 0) s.cd2--; if (s.slow > 0) s.slow--; if (s.shock > 0) s.shock--; if (s.heavy > 0) s.heavy--; if (s.haste > 0) s.haste--; if (s.st !== 'attack' && s.st !== 'throwing') s.breath = Math.min(100, s.breath + (s.st === 'run' || s.st === 'dashF' ? .25 : .5)); if (s.rage > 0) s.rage--; if (s.invuln > 0) s.invuln--;
    if (s.burn > 0) { s.burn--; if (s.burn % 6 === 0 && s.hp > 1 && this.phase === 'fight') s.hp = Math.max(1, s.hp - 1); }
    if (s.st === 'ko' || s.st === 'win') return;
    // Rage breaks out of anything but a fall, a hold or a hit: also in the middle of a blow of one's own that has already landed or missed.
    if (s.wantRage > 0 && this.mayRage(p) && s.y <= 0 && (FREE.has(s.st) || (this.opt.boss && p === 1 ? false : s.st === 'blockstun') || (s.st === 'attack' && s.move && s.f > def.moves[s.move].startup + def.moves[s.move].active && !def.moves[s.move].cost))) { s.wantRage = 0; s.rageUsed = !this.opt.training; s.rage = 480; s.invuln = 34; s.bufMove = null; s.next.length = 0; this.set(s, 'rage', 32); this.events.push({ t: 'rage', p }); const o = this.a[1 - p]; if (!(this.opt.boss && p === 1) && this.dist() < 1.7 && o.y <= 0 && (FREE.has(o.st) || o.st === 'attack')) { this.set(o, 'blockstun', 26); this.push(s, o, 6.5); } return; }
    if (FREE.has(s.st)) {
      if (s.combo && s.st !== 'blockstun') { s.combo = 0; s.comboDamage = 0; s.juggle = 0; } this.face(p, .28);
      if (s.bufMove) { const id = s.bufMove === 'airPunch' ? 'rp' : s.bufMove === 'airKick' ? 'rk' : s.bufMove, m = def.moves[id]; if (this.canStart(p, m)) return this.start(p, id); }
      if ((b & I.JUMP) && s.heavy <= 0) { s.leap = (s.st === 'run' || s.st === 'dashF') && !!(b & I.F); s.drop = 0; this.set(s, 'jump'); s.jumpDir = b & I.F ? 1 : b & I.B ? -1 : 0; s.vx = s.vz = 0; this.events.push({ t: 'jump', p }); return; }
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
        if (s.dur > 0) { const L = (s.drop === 2 ? def.feel?.hard : def.feel?.land) ?? [8, 3]; if (s.f >= s.dur + L[0] || (s.f >= s.dur + L[1] && (s.bufMove || (b & (I.BLOCK | I.F | I.B | I.L | I.R | I.DASH))))) { this.set(s, 'idle'); if (s.bufMove) { const id = s.bufMove === 'airPunch' ? 'rp' : s.bufMove === 'airKick' ? 'rk' : s.bufMove; this.face(p); if (this.canStart(p, def.moves[id])) this.start(p, id); } } break; }
        if (s.f === 5) { s.vy = 6.8; s.y = .01; const v = s.leap ? 3.7 : 2.9; s.vx = s.fx * s.jumpDir * v; s.vz = s.fz * s.jumpDir * v; }
        if (s.y > .25 && (s.bufMove === 'airPunch' || s.bufMove === 'airKick' || s.bufMove === 'lp' || s.bufMove === 'rp' || s.bufMove === 'lk' || s.bufMove === 'rk')) this.start(p, /k/i.test(s.bufMove.slice(-1)) ? 'airKick' : s.bufMove === 'airPunch' || s.bufMove.endsWith('p') ? 'airPunch' : 'airKick'); break;
      case 'attack': {
        const m = def.moves[s.move!], total = lengthOf(m), sharp = !!m.cost || !!m.blows; if (this.turns(s, m) && this.canStart(p, def.moves[s.bufMove!])) return this.start(p, s.bufMove!);
        if (s.f <= 4 && s.bufMove === 'throw' && (m.id === 'lp' || m.id === 'rp' || m.id === 'k1' || m.id === 'k2')) return this.start(p, 'throw');   // two punches pressed a few frames apart still count as a throw
        if (s.y <= 0 && (m.cost ? s.f < m.startup - 2 : m.blows ? s.f < m.startup - 5 : s.f < m.startup * .65)) this.face(p, sharp ? .22 : .12, true);      // powers follow someone who only walks around them; a step at the last moment still gets away
        if (s.y <= 0 && m.lunge && s.f <= m.startup) { const v = m.lunge / (m.startup * DT) * this.slowK(s), d = this.dist(); const k = d > this.gap + .06 ? v : 0; s.vx = s.fx * k; s.vz = s.fz * k; }
        // Ultimates that need to be near close the distance themselves, and a chain of blows keeps up with the one it is hitting.
        const want = m.id === 'ultimate' ? CLOSE_IN[m.spawn!] : 0; if (want && s.f > 28 && s.f < m.startup) { const d = this.dist() - Math.max(want, this.gap + .06); if (d > 0 && d < RUSH) { const v = Math.min(12, d / ((m.startup - s.f) * DT)); s.vx = s.fx * v; s.vz = s.fz * v; } else s.vx = s.vz = 0; }
        if (m.blows && s.f > m.startup && s.f < m.startup + m.blows[m.blows.length - 1].at && s.y <= 0) { this.face(p, .07, true); if (this.dist() > this.gap + .14) { s.vx = s.fx * 2.6; s.vz = s.fz * 2.6; } }
        if (m.limb && s.y <= 0) this.stepIn(p, m);
        if (m.spawn && s.f === m.startup) this.spawnProjectile(p, m); if (m.haste && s.f === m.startup) s.haste = m.haste;
        if (m.blink && s.f === m.blink) { const o = this.a[1 - p], x = s.x, z = s.z; let nx = o.x - o.fx * .95, nz = o.z - o.fz * .95; const r = Math.sqrt(nx * nx + nz * nz); if (r > ARENA_R) { nx *= ARENA_R / r; nz *= ARENA_R / r; } s.x = nx; s.z = nz; s.vx = s.vz = 0; this.face(p); this.events.push({ t: 'blink', p, x, z }); }
        if (s.contact && s.f > s.contact + 1 && s.bufMove && (!m.blows || s.blow >= m.blows.length - 1) && m.cancel?.includes(s.bufMove) && this.canStart(p, def.moves[s.bufMove])) return this.start(p, s.bufMove);
        if (m.veil) { const o = this.a[1 - p], [v0, v1] = m.veil; if (s.f === v0) { s.invuln = Math.max(s.invuln, v1 - v0 + 2); this.events.push({ t: 'veil', p, x: s.x, z: s.z, out: false }); } if (s.f === v1) { /* out of the smoke at his side, whichever side has more room */ const k = (o.x * o.fz - o.z * o.fx) > 0 ? -1 : 1, D = this.gap + .55; let nx = o.x + (o.fz * k * .8 - o.fx * .6) * D, nz = o.z + (-o.fx * k * .8 - o.fz * .6) * D; const r = Math.sqrt(nx * nx + nz * nz); if (r > ARENA_R) { nx *= ARENA_R / r; nz *= ARENA_R / r; } s.x = nx; s.z = nz; s.vx = s.vz = 0; this.face(p); this.events.push({ t: 'veil', p, x: nx, z: nz, out: true }); } }
        if (s.y > 0) break; if (s.f >= total) { if (m.id === 'sheathe') s.sword = false; this.set(s, 'idle'); } break;
      }
      case 'throwing': {
        const o = this.a[1 - p], h = this.holdOf(p); if (o.st === 'thrown') this.carry(p, h); else if (s.f < h.out) { this.set(s, 'idle'); break; }
        const beat = h.beats?.find(x => x[0] === s.f); if (beat && o.st === 'thrown') this.events.push({ t: 'grip', p, k: beat[1] });
        if (s.f === h.out && o.st === 'thrown') { const m = def.moves[s.grab]; o.fall = 1; this.damage(p, { ...m, push: h.push, toss: h.vy }, o, o.x, Math.max(.9, o.y + 1), o.z, false, false); } if (s.f >= h.end) this.set(s, 'idle'); break; }
      case 'thrown': if (s.f <= 14 && s.bufMove === 'throw') { const o = this.a[1 - p]; s.y = 0; this.set(s, 'blockstun', 14); this.set(o, 'blockstun', 14); this.push(s, o, 3.6); this.push(o, s, 3.6); s.bufMove = null; this.events.push({ t: 'throwEscape' }); } else if (this.a[1 - p].st !== 'throwing') { s.y = 0; this.set(s, 'idle'); } break;
      case 'block': case 'blockstun': if (s.f >= s.dur) { this.set(s, b & I.BLOCK ? 'block' : 'idle'); } break;
      case 'hitstun': case 'frozen': if (s.f >= s.dur) this.set(s, 'idle'); break;
      case 'down': if (s.f >= 34 || (s.f > 16 && (b & (I.JUMP | I.F | I.B)))) { const up = def.feel?.rise ?? 46; this.set(s, 'getup', up); s.invuln = up + 6; s.combo = 0; s.comboDamage = 0; s.juggle = 0; } break;
      case 'getup': if (s.f >= s.dur) this.set(s, 'idle'); break;
      case 'rage': if (s.f >= s.dur) this.set(s, 'idle'); break;
    }
  }
  private hx = 0; private hz = 0; private holdOf(p: 0 | 1): Hold { const f = this.defs[p].feel; return (this.a[p].grab !== 'throw' && f?.hold2) || f?.hold || { hand: 'handR', at: 'chest', held: 'waist', out: 14, end: 36, how: 'fling', push: 4, vy: 2.7 }; }
  /** The one who is held goes where the hand goes that holds them. */
  private carry(p: 0 | 1, h: Hold) {
    const s = this.a[p], o = this.a[1 - p], T = this.tracks, H: [number, number, number] = [0, 0, 0], A: [number, number, number] = [0, 0, 0], B: [number, number, number] = [0, 0, 0], q = pose(this.defs[p], T[p], s), v = pose(this.defs[1 - p], T[1 - p], o); if (!T[p].clips[q.clip].points[h.hand]) return;
    joint(T[p], s, q.clip, q.t, h.hand, p === 1, H); o.x = o.y = o.z = 0; joint(T[1 - p], o, v.clip, v.t, h.at === 'neck' ? 'head' : h.at, p === 0, A); if (h.at === 'neck') { joint(T[1 - p], o, v.clip, v.t, 'chest', p === 0, B); for (let i = 0; i < 3; i++) A[i] += (B[i] - A[i]) * .4; }
    const w0 = Math.min(1, s.f / 8), w = w0 * w0 * (3 - 2 * w0), up = !GROUNDED.has(h.held); let x = H[0] - A[0], z = H[2] - A[2]; const y = up ? Math.max(0, H[1] - A[1]) : 0;
    if (y < .5) { let dx = x - s.x, dz = z - s.z; const d = Math.sqrt(dx * dx + dz * dz), m = this.gap * .74; if (d < m) { if (d < .05) { dx = s.fx; dz = s.fz; } else { dx /= d; dz /= d; } x = s.x + dx * m; z = s.z + dz * m; } }
    o.x = this.hx + (x - this.hx) * w; o.z = this.hz + (z - this.hz) * w; o.y = y * w; o.vx = o.vz = o.vy = 0; const r = Math.sqrt(o.x * o.x + o.z * o.z); if (r > ARENA_R) { o.x *= ARENA_R / r; o.z *= ARENA_R / r; }
    const dx = s.x - o.x, dz = s.z - o.z, d = Math.sqrt(dx * dx + dz * dz); if (d > .3) { o.fx = dx / d; o.fz = dz / d; }
  }
  dist() { const [a, b] = this.a, dx = a.x - b.x, dz = a.z - b.z; return Math.sqrt(dx * dx + dz * dz); }
  private push(s: FighterState, from: FighterState, v: number) { let dx = s.x - from.x, dz = s.z - from.z; const d = Math.sqrt(dx * dx + dz * dz) || 1; dx /= d; dz /= d; s.vx = dx * v; s.vz = dz * v; }

  private move(p: 0 | 1) {
    if (this.a[p].st === 'gone' || this.a[p].st === 'reign' || this.a[p].st === 'thrown') return; const s = this.a[p], d = this.defs[p], k = this.slowK(s) * (s.haste > 0 ? 1.28 : 1) * (s.heavy > 0 ? .8 : 1); let vx = 0, vz = 0; const fwd = (v: number) => { vx = s.fx * v * k; vz = s.fz * v * k; };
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
        if (s.st === 'air') { this.set(s, s.hp <= 0 ? 'ko' : 'down'); s.vx *= .35; s.vz *= .35; this.events.push({ t: 'land', p, hard: true, slam: s.fall === 1 && this.defs[1 - p].feel?.hold.how === 'slam' }); }
        else if (s.st === 'jump') { s.dur = s.f; s.drop = s.leap ? 2 : 0; const v = s.leap ? 2.6 : 0; s.vx = s.fx * v; s.vz = s.fz * v; this.events.push({ t: 'land', p, hard: false, big: s.leap }); } else if (s.st === 'attack') { this.set(s, 'jump'); s.f = 30; s.dur = 28; s.drop = 1; s.vx = s.vz = 0; this.events.push({ t: 'land', p, hard: false, big: true }); } } }
    const r = Math.sqrt(s.x * s.x + s.z * s.z); if (r > ARENA_R) { const sp = Math.sqrt(s.vx * s.vx + s.vz * s.vz); s.x *= ARENA_R / r; s.z *= ARENA_R / r; if (sp > 3 && (s.st === 'air' || s.st === 'hitstun')) { this.events.push({ t: 'wall', p }); s.vx *= -.15; s.vz *= -.15; } }
  }
  private separate() {
    const [a, b] = this.a; if (a.st === 'thrown' || b.st === 'thrown' || (a.st === 'air' && a.fall === 1 && a.f < 16) || (b.st === 'air' && b.fall === 1 && b.f < 16) || b.st === 'gone' || (b.st === 'reign' && b.y > .05) || Math.abs(a.y - b.y) > 1.15 || a.st === 'down' || b.st === 'down' || a.st === 'ko' || b.st === 'ko') return;
    let dx = b.x - a.x, dz = b.z - a.z; const d = Math.sqrt(dx * dx + dz * dz), min = this.gap * (a.st === 'air' || b.st === 'air' ? .72 : 1); if (d >= min) return; if (d < 1e-3) { dx = a.fx; dz = a.fz; } else { dx /= d; dz /= d; }
    // Eased out over a few frames, so nobody is thrown sideways when landing on or getting up under the other.
    const q = Math.min(min - d, .14) / 2; a.x -= dx * q; a.z -= dz * q; b.x += dx * q; b.z += dz * q;
    // Against the edge of the ring only one of them has room, so that one gives way for both.
    for (const [s, o, k] of [[a, b, 1], [b, a, -1]] as const) { const r = Math.sqrt(s.x * s.x + s.z * s.z); if (r > ARENA_R) { const x = s.x, z = s.z; s.x *= ARENA_R / r; s.z *= ARENA_R / r; const back = Math.abs((s.x - x) * dx + (s.z - z) * dz); o.x += dx * back * k; o.z += dz * back * k; } }
  }

  /** Swept test of the attacking hand or foot against the opponent's body volumes, only on active frames. */
  private strikes() {
    const q0: [number, number, number] = [0, 0, 0], q1: [number, number, number] = [0, 0, 0], q2: [number, number, number] = [0, 0, 0], h: [number, number, number] = [0, 0, 0], h2: [number, number, number] = [0, 0, 0]; const found: [0 | 1, Move, number, number, number][] = [];
    for (const p of [0, 1] as const) {
      const s = this.a[p], o = this.a[1 - p]; if (s.st !== 'attack' || (s.contact && !this.defs[p].moves[s.move!].blows)) continue; const whole = this.defs[p].moves[s.move!]; let m = whole, turn = -1;
      if (m.blows) { const B = m.blows; turn = B.findIndex((h, i) => i > s.blow && s.f >= m.startup + h.at && s.f < m.startup + h.at + m.active); if (turn < 0) continue; const h = B[turn], last = turn === B.length - 1; m = { ...m, ...h, blows: undefined, turn, heavy: last, knockdown: h.knockdown, launch: h.launch, push: h.push ?? .5, hitAdv: last ? m.hitAdv : 0, stun: last ? (h.crumple ? 46 : undefined) : B[turn + 1].at - h.at + 9 }; } const air = m.id === 'airPunch' || m.id === 'airKick' || m.id === 'k7'; if ((turn < 0 && (s.f < m.startup || s.f >= m.startup + m.active)) || (air && s.y <= 0)) continue;
      if (o.invuln > 0 || o.st === 'gone' || o.st === 'down' || o.st === 'getup' || o.st === 'ko') continue;
      if (m.height === 'throw') { const dx = o.x - s.x, dz = o.z - s.z, d = this.dist(); if (d < Math.max(m.cost ? 1.35 : 1.12, this.gap + (m.cost ? .46 : .24)) + grabOf(this.defs[p].id) && dx * s.fx + dz * s.fz > .6 * d && o.y <= 0 && !['air', 'hitstun', 'blockstun', 'thrown', 'jump'].includes(o.st) && !(o.st === 'crouch')) { s.contact = s.f; s.grab = m.id; this.set(s, 'throwing'); this.set(o, 'thrown'); o.held = this.holdOf(p).held; this.hx = o.x; this.hz = o.z; this.face((1 - p) as 0 | 1); s.vx = s.vz = o.vx = o.vz = 0; } continue; }
      if (!m.limb) continue; const t = pose(this.defs[p], this.tracks[p], s).t; joint(this.tracks[p], s, m.clip, t, m.limb, p === 1, q1); joint(this.tracks[p], s, m.clip, clipFrame(this.tracks[p].clips[m.clip], whole, s.f - 1), m.limb, p === 1, q0);
      // The forearm or shin counts too, so a fully extended limb cannot pass through someone standing close.
      const steel = m.limb === 'blade'; if (steel) { joint(this.tracks[p], s, m.clip, t, 'bladeT', p === 1, q1); joint(this.tracks[p], s, m.clip, clipFrame(this.tracks[p].clips[m.clip], whole, s.f - 1), 'bladeT', p === 1, q0); }
      joint(this.tracks[p], s, m.clip, t, steel ? 'bladeB' : m.limb.replace('hand', 'elbow').replace('foot', 'knee'), p === 1, q2); if (!steel) for (let i = 0; i < 3; i++) q2[i] += (q1[i] - q2[i]) * .1;
      if (o.st === 'crouch' || (o.st === 'block' && o.crouching)) if (m.height === 'high') continue;
      const op = pose(this.defs[1 - p], this.tracks[1 - p], o), fat = Math.max(0, (this.defs[1 - p].body ?? BODY_R) - .52) * 1.0;      // the four giants are as thick as they look
      // A trained fighter punches at the head that is in front of him, tall or short. Ducking still works, because a crouch was ruled out above.
      if (m.height === 'high' && o.st !== 'crouch') { joint(this.tracks[1 - p], o, op.clip, op.t, 'head', p === 0, h); const up = Math.max(-AIM_DOWN, Math.min(AIM_UP, h[1] - q1[1])); q0[1] += up; q1[1] += up; q2[1] += up; }
      // A blow to the body follows someone who ducks: what looks like a hit is a hit.
      if (m.height === 'mid' && (o.st === 'crouch' || o.crouching)) { joint(this.tracks[1 - p], o, op.clip, op.t, 'chest', p === 0, h); const up = Math.max(-.55, Math.min(0, h[1] + .05 - q1[1])); q0[1] += up; q1[1] += up; q2[1] += up; }
      // The later blows of a chain follow the body they have just sent up: everybody falls differently.
      if (turn > 0 && o.st === 'air') { joint(this.tracks[1 - p], o, op.clip, op.t, 'chest', p === 0, h); const up = Math.max(-.5, Math.min(.5, h[1] - q1[1])); q0[1] += up; q1[1] += up; q2[1] += up; }
      /* what a blow with a wide swing has over this, the step that goes with it covers */ const near0 = turn >= 0 ? m.radius + (s.f >= m.startup + whole.blows![turn].at + m.active - 1 ? .11 : 0) : s.f >= m.startup + m.active - 1 ? (m.cost ? Math.min(m.radius, .26) : m.radius) : Math.min(m.radius, m.cost ? .26 : .22); let near: [number, number, number, number] | null = null; for (const [n0, n1, r0] of HURT) { const r = r0 + fat; joint(this.tracks[1 - p], o, op.clip, op.t, n0, p === 0, h); joint(this.tracks[1 - p], o, op.clip, op.t, n1, p === 0, h2); const u = capDist(q0, q1, h, h2), v = capDist(q2, q1, h, h2); if (u[0] <= r + near0 || v[0] <= r + m.radius * (steel ? 1 : .6)) { const t2 = u[0] - near0 < v[0] - m.radius * .6 ? u : v, D = t2[0] || 1e-6, k = Math.min(1, r / D); if (!near || D - r < near[0]) near = [D - r, t2[4] + (t2[1] - t2[4]) * k, t2[5] + (t2[2] - t2[5]) * k, t2[6] + (t2[3] - t2[6]) * k]; } }
      if (!near) continue; if (turn < 0 && near[0] > TOUCH && this.closing(p, m, whole)) continue; found.push([p, m, near[1], near[2], near[3]]);
    }
    for (const [p, m, x, y, z] of found) { const s = this.a[p]; s.contact = s.f; if (m.turn !== undefined) s.blow = m.turn; this.connect(p, m, x, y, z); }
  }
  /** The last few frames before a blow lands, the feet close what is missing between the fist and the skin. Only what the blow reaches anyway, and only straight ahead: stepping aside still works. */
  private stepIn(p: 0 | 1, m: Move) {
    const s = this.a[p], i = (1 - p) as 0 | 1, o = this.a[i]; /* the same thing over and over loses its step */ if (s.stale > 0 || o.invuln > 0 || ['gone', 'down', 'getup', 'ko', 'thrown'].includes(o.st)) return; let at = m.startup, limb = m.limb!, high = m.height; if (m.blows) { const b = m.blows.find(b => m.startup + b.at > s.f); if (!b) return; at = m.startup + b.at; limb = b.limb; high = b.height; } const left = at - s.f; if (left < 1 || left > 7) return; if (high === 'high' && (o.st === 'crouch' || o.crouching)) return;
    const a: [number, number, number] = [0, 0, 0], h: [number, number, number] = [0, 0, 0]; joint(this.tracks[p], s, m.clip, clipFrame(this.tracks[p].clips[m.clip], m, at), limb === 'blade' ? 'bladeT' : limb, p === 1, a); a[0] += s.vx * left * DT; a[2] += s.vz * left * DT; if (high === 'high') { const q = pose(this.defs[i], this.tracks[i], o); joint(this.tracks[i], o, q.clip, q.t, 'head', i === 1, h); a[1] += Math.max(-AIM_DOWN, Math.min(AIM_UP, h[1] - a[1])); }
    const q = this.skin(i, a[0], a[1], a[2]), dx = q[0] - a[0], dy = q[1] - a[1], dz = q[2] - a[2], d = Math.sqrt(dx * dx + dy * dy + dz * dz), f = dx * s.fx + dz * s.fz, side = Math.abs(dx * s.fz - dz * s.fx); if (d < .05 || d > m.radius + .14 || f < .02 || this.dist() <= this.gap + .05 || side > .22) return; const v = Math.min(5, (f - .03) / (left * DT)); if (v > 0) { s.vx += s.fx * v; s.vz += s.fz * v; }
  }
  /** Is the limb still on its way in, with a frame left to land? Then the blow waits for the frame on which it really touches. */
  private closing(p: 0 | 1, m: Move, whole: Move): boolean {
    const s = this.a[p], i = (1 - p) as 0 | 1, start = m.turn !== undefined && whole.blows ? whole.startup + whole.blows[m.turn].at : whole.startup; if (s.f + 1 >= start + whole.active || !m.limb) return false; const c = this.tracks[p].clips[m.clip], a: [number, number, number] = [0, 0, 0], b: [number, number, number] = [0, 0, 0], n = m.limb === 'blade' ? 'bladeT' : m.limb; joint(this.tracks[p], s, m.clip, clipFrame(c, whole, s.f), n, p === 1, a); joint(this.tracks[p], s, m.clip, clipFrame(c, whole, s.f + 1), n, p === 1, b); const k = .8 * DT, q0 = this.skin(i, a[0], a[1], a[2]), d0 = Math.hypot(a[0] - q0[0], a[1] - q0[1], a[2] - q0[2]), bx = b[0] + s.vx * k, bz = b[2] + s.vz * k, q1 = this.skin(i, bx, b[1], bz), d1 = Math.hypot(bx - q1[0], b[1] - q1[1], bz - q1[2]); return d1 < d0 - .012;
  }
  /** Decides block, hit or counter-hit once contact is certain. */
  private connect(p: 0 | 1, m: Move, x: number, y: number, z: number): boolean {
    const s = this.a[p], o = this.a[1 - p]; const guarding = (o.st === 'block' || (o.st === 'blockstun')) && o.y <= 0 && o.fx * (s.x - o.x) + o.fz * (s.z - o.z) > 0; const ok = guarding && (o.crouching ? m.height !== 'mid' : m.height !== 'low');
    const pm = o.st === 'attack' && o.move ? this.defs[1 - p].moves[o.move] : null;
    if (pm?.parry && o.f >= pm.parry[0] && o.f <= pm.parry[1] && !o.contact) { o.contact = o.f; o.blow = 9; o.invuln = 20; const ans = pm.blows ? { ...pm, ...pm.blows[pm.blows.length - 1], blows: undefined, heavy: true } : pm; this.hitstop = 10; if (pm.arm === 'sword') { o.f = pm.startup; this.events.push({ t: 'clash', p: (1 - p) as 0 | 1, x, y, z }); } this.events.push({ t: 'parry', p: (1 - p) as 0 | 1 }); if (this.dist() < 2.4) this.damage((1 - p) as 0 | 1, ans, s, s.x, 1.25, s.z, false, true); return false; }
    if (pm?.armor && !o.armored && o.f >= pm.armor[0] && o.f <= pm.armor[1]) { o.armored = true; o.hp = Math.max(1, o.hp - Math.round(m.damage * .5)); this.hitstop = 7; this.events.push({ t: 'armor', p: (1 - p) as 0 | 1 }); return false; }
    if (ok) {
      const rem = s.st === 'attack' && s.move ? lengthOf(this.defs[p].moves[s.move]) - s.f : 18; const chip = m.chip ?? 0; o.hp = Math.max(1, o.hp - chip); this.gain(p, m.damage * .06); this.gain((1 - p) as 0 | 1, m.damage * .05); const c = o.crouching; this.set(o, 'blockstun', m.stun ? Math.max(8, m.stun - 2) : Math.max(8, rem + m.blockAdv - s.stale * 3)); o.crouching = c;
      this.push(o, s, m.push * .75); this.hitstop = m.heavy ? 6 : 4; this.events.push({ t: 'block', p: (1 - p) as 0 | 1, x, y, z, heavy: !!m.heavy }); if (o.sword || m.limb === 'blade') this.events.push({ t: 'clash', p: (1 - p) as 0 | 1, x, y, z }); return false;
    }
    if (o.st === 'reign' && this.reign && p === 0 && (this.reign.guard === 'armor' || (this.reign.guard === 'break' && !m.heavy && !m.cost))) { o.hp = Math.max(1, o.hp - Math.round(m.damage * .4)); this.gain(p, m.damage * .1); this.hitstop = 5; this.events.push({ t: 'armor', p: 1 }); this.rally(p, o, false); return false; }
    if (o.st === 'reign' && this.reign?.guard === 'break') this.events.push({ t: 'reign', id: this.reign.id, on: 'broken', x: o.x, z: o.z });
    if (m.id === 'ultimate' && this.opt.films?.[this.defs[p].id] && !this.cinema) { this.startFilm(p); return true; }
    const counter = o.st === 'attack' && o.move !== null && o.f < this.defs[1 - p].moves[o.move].startup + 2; this.damage(p, m, o, x, y, z, counter, true); return true;
  }
  private gain(p: 0 | 1, v: number) { const s = this.a[p]; s.meter = Math.min(100, s.meter + v); }
  private damage(p: 0 | 1, m: Move, o: FighterState, x: number, y: number, z: number, counter: boolean, stop: boolean) {
    const s = this.a[p], d = this.defs[p], od = this.defs[1 - p], n = o.combo; const scale = Math.max(.35, Math.pow(.88, n));
    const dmg = Math.max(1, Math.round(m.damage * d.attack / od.defense * scale * (counter ? 1.2 : 1) * (s.rage > 0 ? 1.15 : 1) * (1 - s.stale * .17)));
    o.hp = Math.max(0, o.hp - dmg); o.combo++; o.comboDamage += dmg; this.gain(p, dmg * .13); this.gain((1 - p) as 0 | 1, dmg * .09);
    const rem = s.st === 'attack' && s.move ? lengthOf(this.defs[p].moves[s.move]) - s.f : 18; if (m.drain) { const v = Math.min(o.meter, m.drain); o.meter -= v; this.gain(p, v); }
    const fin = m.id === 'ultimate' ? stop && !!m.heavy : !!m.cost || (isHidden(m.id) && !!m.heavy); const wasAir = o.y > 0 || o.st === 'air', dead = o.hp <= 0; const lying = o.st === 'down';
    this.push(o, s, m.push * (1 + s.stale * .25) * (dead ? 1.35 : 1)); if (m.effect === 'burn') o.burn = 240; if (m.effect === 'slow') o.slow = 240; if (m.effect === 'shock') o.shock = 70; if (m.effect === 'heavy') o.heavy = 180;
    this.rally(p, o, m.height === 'throw');
    if (dead && o.hp <= 0) o.spin = m.height !== 'throw' && !m.cost && ( !!m.limb?.startsWith('foot') || /hook|over/i.test(m.name) || m.id === 'rk');
    if (m.height !== 'throw') o.fall = m.cost ? 2 : 0; if (m.launch && !lying) { this.set(o, 'air'); o.vy = m.launch; o.y = Math.max(o.y, .02); o.juggle++; }
    else if (wasAir || m.knockdown || dead) { this.set(o, 'air'); o.vy = m.toss ?? wasAir ? (m.toss ?? Math.max(1.6, 3.9 - o.juggle * .7)) : dead ? 4.6 : 2.7; o.y = Math.max(o.y, .02); o.juggle++; }
    else { const k = Math.max(.6, 1 - n * .06); this.set(o, 'hitstun', m.stun ? Math.max(9, m.stun) : Math.max(9, Math.round((rem + m.hitAdv - s.stale * 5 + (counter ? 6 : 0) + (m.effect === 'shock' ? 10 : 0)) * k))); const big = !!m.heavy || counter, c: [number, number, number] = [0, 0, 0], i = (1 - p) as 0 | 1, q = pose(od, this.tracks[i], o); joint(this.tracks[i], o, q.clip, q.t, 'chest', i === 1, c); /* what counts as the head depends on how tall they are */ o.hitKind = m.height === 'low' ? 'low' : m.height === 'mid' && y < c[1] + .22 ? (big ? 'body' : 'mid') : y > Math.max(1.25, c[1] + .06) ? (big ? 'heavy' : m.damage < 45 ? 'light' : 'high') : big ? 'body' : 'mid'; }
    if (m.crumple && o.st === 'hitstun') o.hitKind = 'body'; /* the picture stands still for a moment on contact: what it holds has to be a body that has been hit, not one that is about to be */ if (o.st === 'air' && m.cost && !wasAir) o.f = 5; if (o.st === 'hitstun' && m.turn === undefined) { const k = m.heavy || counter || m.cost ? 4 : 2; o.f = k; o.dur += k; } if (stop) this.hitstop = dead ? 7 : fin && isHidden(m.id) ? 6 : m.heavy ? 9 : isHidden(m.id) ? 4 : 5; this.events.push({ t: 'hit', p: (1 - p) as 0 | 1, x, y, z, dmg, heavy: !!m.heavy || counter, counter, move: m.id, element: !!m.cost, combo: o.combo, fin });
  }

  /** The boss at the edge of a phase, or of defeat: he gets worse, and once he gets up again. */
  private rally(p: 0 | 1, o: FighterState, thrown: boolean) { if (!this.opt.boss || p !== 0) return; const s = this.a[0], od = this.defs[1]; const k = o.hp / od.health, n2 = k < .25 ? 3 : k < .6 ? 2 : 1; if (o.hp <= 0 && !this.rose && s.wins === WINS_NEEDED - 1 && !thrown) { this.rose = true; o.hp = Math.round(od.health * .2); o.invuln = 90; this.events.push({ t: 'rise', p: 1 }); } if (n2 > this.bossPhase && o.hp > 0) { this.bossPhase = n2; if (n2 === 3) { o.rage = 6000; o.meter = 100; this.monster = true; const w = this.a[0]; if (w.st !== 'ko') this.push(w, o, 7); } this.reignCd = Math.min(this.reignCd, 150); this.events.push({ t: 'phase', n: n2 }); } }
  private startFilm(p: 0 | 1) {
    const s = this.a[p], o = this.a[1 - p], plan = this.opt.films![this.defs[p].id], n = o.combo; this.reignEnd(); const total = Math.max(1, Math.round(plan.damage * this.defs[p].attack / this.defs[1 - p].defense * Math.max(.35, Math.pow(.88, n)) * (s.rage > 0 ? 1.15 : 1)));
    this.cinema = { by: p, t: 0, plan, total, dealt: 0, next: 0 }; this.projectiles = []; this.hitstop = this.superFreeze = 0; for (const x of [s, o]) { x.vx = x.vz = x.vy = 0; x.y = 0; x.buf = 0; x.bufMove = null; x.next.length = 0; } this.set(s, 'idle'); this.set(o, 'frozen', 9999); this.events.push({ t: 'film', p });
  }
  private runFilm() {
    const c = this.cinema!, o = this.a[1 - c.by], B = c.plan.beats; c.t++; while (c.next < B.length && c.t >= B[c.next][0]) { const last = c.next === B.length - 1, d = last ? c.total - c.dealt : Math.round(c.total * B[c.next][1]); c.dealt += d; o.hp = Math.max(last ? 0 : 1, o.hp - d); o.comboDamage += d; o.combo++; this.gain((1 - c.by) as 0 | 1, d * .09); this.events.push({ t: 'filmHit', p: (1 - c.by) as 0 | 1, n: c.next, dmg: d, last }); c.next++; }
    if (c.t < c.plan.len) return; const s = this.a[c.by]; this.cinema = null; let dx = o.x - s.x, dz = o.z - s.z; const l = Math.sqrt(dx * dx + dz * dz) || 1; dx /= l; dz /= l; const cx = (s.x + o.x) / 2, cz = (s.z + o.z) / 2, r = Math.sqrt(cx * cx + cz * cz), k = r > 4.6 ? 4.6 / r : 1;      // both back in the ring, with room between them
    s.x = cx * k - dx * 1.15; s.z = cz * k - dz * 1.15; o.x = cx * k + dx * 1.15; o.z = cz * k + dz * 1.15; s.fx = dx; s.fz = dz; o.fx = -dx; o.fz = -dz; s.y = o.y = 0; s.vx = s.vz = o.vx = o.vz = 0; this.set(s, 'idle'); s.invuln = 20; o.spin = false; this.rally(c.by, o, false); if (o.hp <= 0) this.set(o, 'ko'); else this.set(o, 'down'); o.f = 20; this.events.push({ t: 'filmEnd', p: c.by });
  }
  /** Goes straight to the end; what is left of the damage is still dealt. */
  skipFilm() { const c = this.cinema; if (c) c.t = Math.max(c.t, c.plan.len - 1, c.plan.beats[c.plan.beats.length - 1][0]); }
  private spawnProjectile(p: 0 | 1, m: Move) {
    const s = this.a[p], kind = m.spawn!, off = kind === 'fireball' || kind === 'lance' || kind === 'orb' || kind === 'surge' ? .8 : kind === 'cataclysm' ? .55 : kind === 'trap' ? 1.35 : kind === 'icewave' ? .7 : kind === 'shade' ? .6 : 0; if (kind === 'trap') this.projectiles = this.projectiles.filter(q => !(q.kind === 'trap' && q.owner === p));
    let x = s.x + s.fx * off, z = s.z + s.fz * off; if (kind === 'well' || kind === 'storm' || kind === 'cage' || kind === 'comet') { const o = this.a[1 - p]; x = o.x; z = o.z; } if (kind === 'trap') { const d = Math.min(2.2, Math.max(1.1, this.dist())); x = s.x + s.fx * d; z = s.z + s.fz * d; }
    if (kind === 'hail') for (let n = 1; n < 3; n++) this.projectiles.push({ kind, owner: p, x: s.x, z: s.z, dx: s.fx, dz: s.fz, f: -9 * n, life: LIFE[kind], hit: false, r: 0, n, y: 1.32, gone: 0 });
    this.projectiles.push({ kind, owner: p, x, z, dx: s.fx, dz: s.fz, f: 0, life: LIFE[kind], hit: false, r: 0, y: FLY[kind]?.y ?? .5, gone: 0 }); this.events.push({ t: 'spawn', kind, x, z });
  }
  /** Where the line from (x0,y0,z0) to (x1,y1,z1), as thick as `r`, first meets the body of fighter `i`: how far along (0 to 1) and the point on the skin. Nothing that moves can slip through between two frames. */
  private meets(i: 0 | 1, x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, r: number): [number, number, number, number] | null {
    const o = this.a[i], T = this.tracks[i], q = pose(this.defs[i], T, o), fat = Math.max(0, (this.defs[i].body ?? BODY_R) - .52) + (o.st === 'block' || o.st === 'blockstun' ? .12 : 0), A: [number, number, number] = [0, 0, 0], B: [number, number, number] = [0, 0, 0], n = Math.max(1, Math.ceil(Math.sqrt((x1 - x0) ** 2 + (z1 - z0) ** 2) / .04)); let best: [number, number, number, number] | null = null;
    for (const [a, b, rr] of HURT) { joint(T, o, q.clip, q.t, a, i === 1, A); joint(T, o, q.clip, q.t, b, i === 1, B); const R = rr + fat; if (capDist([x0, y0, z0], [x1, y1, z1], A, B)[0] > R + r) continue;
      for (let k = 0; k <= n; k++) { const u = k / n; if (best && u >= best[0]) break; const p = [x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z0 + (z1 - z0) * u], c = capDist(p, p, A, B); if (c[0] > R + r) continue; const d = c[0] || 1e-6; best = [u, c[4] + (p[0] - c[4]) / d * R, c[5] + (p[1] - c[5]) / d * R, c[6] + (p[2] - c[6]) / d * R]; break; } }
    return best;
  }
  /** The point on the skin of fighter `i` that is nearest to somewhere else: where a wave, a flash or a falling thing touches. */
  private skin(i: 0 | 1, x: number, y: number, z: number): [number, number, number] {
    const o = this.a[i], T = this.tracks[i], q = pose(this.defs[i], T, o), fat = Math.max(0, (this.defs[i].body ?? BODY_R) - .52), A: [number, number, number] = [0, 0, 0], B: [number, number, number] = [0, 0, 0]; let m = 1e9, out: [number, number, number] = [o.x, y, o.z];
    for (const [a, b, rr] of HURT) { joint(T, o, q.clip, q.t, a, i === 1, A); joint(T, o, q.clip, q.t, b, i === 1, B); const c = capDist([x, y, z], [x, y, z], A, B), R = rr + fat, d = c[0] || 1e-6; if (d - R < m) { m = d - R; const k = Math.min(1, R / d); out = [c[4] + (x - c[4]) * k, c[5] + (y - c[5]) * k, c[6] + (z - c[6]) * k]; } }
    return out;
  }
  /** Where the blow of a wave or a strike from above is felt: on the side it comes from. */
  private felt(q: Projectile, y: number): [number, number, number] { const o = this.a[1 - q.owner], up = q.kind === 'bolts' || q.kind === 'comet', s = q.kind === 'wall' || q.kind === 'howl' || q.kind === 'pull' || q.kind === 'flurry' ? this.a[q.owner] : q; return up ? this.skin((1 - q.owner) as 0 | 1, o.x, 9, o.z) : this.skin((1 - q.owner) as 0 | 1, s.x, y, s.z); }
  /** One frame of something that flies: it moves, its height follows the body a little, and it ends on the first thing it touches. Returns true when it is over. */
  private fly(q: Projectile, m: Move, v: number, side = 0): boolean {
    const F = FLY[q.kind]!, i = (1 - q.owner) as 0 | 1, o = this.a[i], x0 = q.x, y0 = q.y, z0 = q.z, open = o.invuln <= 0 && !['gone', 'down', 'getup', 'ko'].includes(o.st); q.r = F.r; const mx = (q.dx * v - q.dz * side) * DT, mz = (q.dz * v + q.dx * side) * DT; q.x += mx; q.z += mz; q.gone += Math.sqrt(mx * mx + mz * mz);
    if (F.bend && open) { const c: [number, number, number] = [0, 0, 0], p = pose(this.defs[i], this.tracks[i], o); joint(this.tracks[i], o, p.clip, p.t, 'chest', i === 1, c); const want = Math.max(F.y - F.bend, Math.min(F.y + F.bend * .6, c[1])); q.y += Math.max(-.045, Math.min(.045, want - q.y)); }
    const hide = o.st === 'gone' || (o.st === 'attack' && !!o.move && !!this.defs[i].moves[o.move].veil && o.invuln > 0), at = hide || (o.st === 'ko' && this.phase !== 'fight') ? null : this.meets(i, x0, y0, z0, q.x, q.y, q.z, F.r * .55);
    if (at) { const [u, x, y, z] = at; q.x = x0 + mx * u; q.z = z0 + mz * u; q.y = y0 + (q.y - y0) * u; q.hit = true; q.f = q.life; if (open) this.connect(q.owner, m, x, y, z); this.events.push({ t: 'burst', kind: q.kind, x, y, z, ...(open ? {} : { spent: true }) }); return true; }
    if (q.gone > F.range || Math.sqrt(q.x * q.x + q.z * q.z) > ARENA_R + .8) { q.f = q.life; this.events.push({ t: 'burst', kind: q.kind, x: q.x, y: q.y, z: q.z, spent: true }); return true; }
    return false;
  }
  private runProjectiles() {
    for (const q of this.projectiles) {
      q.f++; const o = this.a[1 - q.owner], m = this.defs[q.owner].moves[SPECIAL2.has(q.kind) ? (this.defs[q.owner].moves.special1.spawn === q.kind ? 'special1' : 'special2') : 'ultimate'], open = o.invuln <= 0 && !['gone', 'down', 'getup', 'ko'].includes(o.st); const dx = o.x - q.x, dz = o.z - q.z, d = Math.sqrt(dx * dx + dz * dz);
      if (q.kind === 'lance') this.fly(q, m, FLY.lance!.v);      // thrown once, hard and straight: no turning after somebody
      else if (q.kind === 'orb') { /* slow and heavy, swinging from side to side as it turns; it goes on hunting for longer */ if (d > .9) { const k = .035, l0 = d || 1; q.dx += (dx / l0 - q.dx) * k; q.dz += (dz / l0 - q.dz) * k; const l = Math.sqrt(q.dx * q.dx + q.dz * q.dz) || 1; q.dx /= l; q.dz /= l; } this.fly(q, m, FLY.orb!.v, d > 1.4 ? Math.cos(q.f * .13) * 2.1 : 0); }
      else if (q.kind === 'surge') this.fly(q, m, FLY.surge!.v + q.f * .13);      // runs along the floor: jump it, or guard low
      else if (q.kind === 'hail') { const s = this.a[q.owner], n = q.n ?? 0; if (q.f <= 1) { /* it hangs beside him until its turn comes */ const k = n === 1 ? .55 : n === 2 ? -.55 : 0; q.x = s.x + s.fx * .35 + s.fz * k; q.z = s.z + s.fz * .35 - s.fx * k; const ex = o.x - q.x, ez = o.z - q.z, l = Math.sqrt(ex * ex + ez * ez) || 1; q.dx = ex / l; q.dz = ez / l; if (q.f < 1 && !['attack', 'idle', 'walkF', 'walkB', 'side', 'crouch', 'block'].includes(s.st)) q.f = q.life; } else { const last = n === 2; this.fly(q, { ...m, damage: Math.round(m.damage * (last ? .46 : .27)), knockdown: last, heavy: last, push: last ? m.push : 1, hitAdv: last ? m.hitAdv : 16, chip: 5 }, FLY.hail!.v); } }
      else if (q.kind === 'howl') { const al = dx * q.dx + dz * q.dz, si = Math.abs(dx * q.dz - dz * q.dx); q.r = Math.min(3.1, .5 + q.f * .22); if (!q.hit && open && q.f > 1 && al > .1 && al < q.r + .25 && si < .35 + al * .42) { q.hit = true; this.connect(q.owner, m, ...this.felt(q, 1.35)); } for (const e of this.projectiles) if (e.owner !== q.owner && ['fireball', 'shade', 'orb', 'hail', 'lance'].includes(e.kind)) { const ex = e.x - q.x, ez = e.z - q.z; if (ex * q.dx + ez * q.dz < q.r && Math.abs(ex * q.dz - ez * q.dx) < 1) e.f = e.life; } }
      else if (q.kind === 'comet') { if (q.f === COMET_AT - COMET_LEAD) { q.x = o.x; q.z = o.z; } q.r = m.radius; if (q.f === COMET_AT) { this.events.push({ t: 'burst', kind: q.kind, x: q.x, z: q.z }); const k = Math.sqrt((o.x - q.x) ** 2 + (o.z - q.z) ** 2); if (open && k < m.radius + .1) this.connect(q.owner, m, ...this.felt(q, 1.4 + o.y)); } }
      else if (q.kind === 'pulse') { const n = PULSE_AT.findIndex((t, i) => q.f >= t && (i === 2 || q.f < PULSE_AT[i + 1])); if (n < 0) continue; const a = q.f - PULSE_AT[n]; if (!a) q.hit = false; const r0 = q.r; q.r = .4 + a * PULSE_V; q.n = n; if (a && !q.hit && open && o.y < .35 && d < q.r + .3 && d > r0 - .45) { q.hit = true; const last = n === 2; this.connect(q.owner, last ? { ...m, damage: Math.round(m.damage * .46) } : { ...m, damage: Math.round(m.damage * .27), launch: undefined, push: .3, hitAdv: 14, heavy: false, chip: 14 }, ...this.felt(q, .9)); } }
      else if (q.kind === 'cage') { q.r = CAGE_R(q.f); const n = CAGE_AT.indexOf(q.f); if (n >= 0) { const last = n === 2; this.events.push({ t: 'burst', kind: q.kind, x: q.x, z: q.z }); if (open && d < q.r + (last ? .75 : .15)) this.connect(q.owner, last ? { ...m, damage: Math.round(m.damage * .5) } : { ...m, damage: Math.round(m.damage * .25), launch: undefined, push: .2, hitAdv: 13, heavy: false, chip: 14 }, ...this.felt(q, 1.2 + o.y)); } }
      else if (q.kind === 'cataclysm') { if (q.f === 1 && open && o.y < 1.2 && d < 1.75) this.connect(q.owner, { ...m, damage: Math.round(m.damage * .42), launch: 5.4, push: .6, chip: 24 }, ...this.felt(q, .6 + o.y)); if (q.f >= 14) { const r0 = q.r; q.r = .8 + (q.f - 14) * .125; if (!q.hit && open && d < q.r + .3 && d > r0 - .6 && o.y < 2) { q.hit = true; this.connect(q.owner, { ...m, damage: Math.round(m.damage * .58) }, ...this.felt(q, .8 + o.y)); } } }
      else if (q.kind === 'absolute') { q.r = Math.min(3.5, q.f * .2); if (!q.hit && q.f > 3 && q.f < 30 && open && o.y < .4 && d < q.r) { q.hit = true; const g = ['block', 'blockstun'].includes(o.st); this.connect(q.owner, { ...m, damage: 60, launch: undefined, knockdown: false, push: 0, heavy: false }, ...this.felt(q, 1.1)); if (!g && o.hp > 0) { this.set(o, 'frozen', 70 - q.f); o.slow = 240; q.n = 1; } } if (q.f === 62 && q.n === 1) { this.events.push({ t: 'burst', kind: q.kind, x: o.x, z: o.z }); if (o.st === 'frozen') this.damage(q.owner, { ...m, damage: Math.round(m.damage * .8), push: 3 }, o, ...this.felt(q, 1.2), false, true); } }
      else if (q.kind === 'fireball' || q.kind === 'shade') {
        // It bends towards its target until it is close, then flies straight: walking sideways is not enough, stepping aside at the right moment is.
        if (d > 1.2) { const k = .065; q.dx += (dx / d - q.dx) * k; q.dz += (dz / d - q.dz) * k; const l = Math.sqrt(q.dx * q.dx + q.dz * q.dz) || 1; q.dx /= l; q.dz /= l; }
        this.fly(q, m, FLY[q.kind]!.v); }
      else if (q.kind === 'trap') { q.r = m.radius; if (q.f > 14 && open && o.y <= .02 && d < q.r) { this.events.push({ t: 'burst', kind: q.kind, x: q.x, z: q.z }); this.damage(q.owner, { ...m, knockdown: false }, o, ...this.felt(q, .4), false, true); if (o.hp > 0) { this.set(o, 'frozen', 58); o.slow = 120; } q.f = q.life; } }
      else if (q.kind === 'firestorm') { const r0 = q.r; q.r = .5 + q.f * .098; if (!q.hit && open && d < q.r + .3 && d > r0 - .5) { q.hit = true; this.connect(q.owner, m, ...this.felt(q, 1.1)); } }
      else if (q.kind === 'quake') { q.r = .5 + q.f * .078; if (!q.hit && open && o.y < .2 && d < q.r + .3 && d > q.r - .75) { q.hit = true; this.connect(q.owner, m, ...this.felt(q, .35)); } }
      else if (q.kind === 'flurry') {   // Twelve Rounds: one punch every five frames for as long as the boxer keeps his feet
        const s = this.a[q.owner]; if (s.st !== 'attack' || s.move !== 'ultimate' || this.dist() > 3) { q.f = q.life; continue; }
const H = m.hits ?? ROUNDS, n = H.indexOf(q.f), end = H[H.length - 1]; if (n >= 0) { const last = n === H.length - 1, near = this.dist() < 1.8 && open; if (near && this.defs[q.owner].element === 'volt' && !['block', 'blockstun'].includes(o.st)) { /* he is on the other side of them before the last blow has been felt */ const a = n * 2.3 + 1.1, R = this.gap + .10, nx = o.x + Math.cos(a) * R, nz = o.z + Math.sin(a) * R; if (Math.sqrt(nx * nx + nz * nz) < ARENA_R) { const x0 = s.x, z0 = s.z; s.x = nx; s.z = nz; this.face(q.owner, 9, true); this.events.push({ t: 'blink', p: q.owner, x: x0, z: z0 }); } } if (near) { s.contact = 0; const each = Math.round(m.damage * .092 * 12 / H.length), ok = this.connect(q.owner, last ? { ...m, damage: Math.round(m.damage * 1.1) } : { ...m, damage: each, launch: undefined, heavy: false, push: .5, hitAdv: 4 + (H.length < 8 ? 9 : 0), chip: 40 }, o.x - s.fx * .12, last ? 1.5 : n % 3 === 2 ? 1.1 : 1.48, o.z - s.fz * .12); if (!ok) q.f = q.life; else { this.hitstop = last ? 14 : H.length < 8 ? 5 : 2; if (!last && o.st === 'air') { o.vy = Math.max(o.vy, H.length < 8 ? 2.2 : 1.2); } } } } if (q.f < end - 4 && this.dist() > 1.0) { const v = this.dist() > 1.7 ? 6.2 : 2.4; this.face(q.owner, .2, true); s.vx = s.fx * v; s.vz = s.fz * v; } if (q.f > end) q.f = q.life;
      }
      else if (q.kind === 'bolts') {    // Skybreaker: the ground marks where each strike will land
        const n = BOLT_AT.findIndex(t => q.f <= t); if (n < 0) continue; if (q.f === BOLT_AT[n] - BOLT_LEAD) { q.x = o.x; q.z = o.z; }
        if (q.f === BOLT_AT[n]) { this.events.push({ t: 'burst', kind: q.kind, x: q.x, z: q.z }); const last = n === 3, k = Math.sqrt((o.x - q.x) ** 2 + (o.z - q.z) ** 2); if (open && k < .72) this.connect(q.owner, last ? { ...m, damage: 135 } : { ...m, damage: 72, launch: undefined, push: .4, hitAdv: 6, chip: 12 }, ...this.felt(q, 1.3 + o.y)); }
      }
      else if (q.kind === 'pull') {     // Recall: anything standing in front is dragged in; a guard only shortens the trip
        const s = this.a[q.owner]; q.r = Math.max(0, 5 - q.f * .3); if (q.f === 2 && open && o.y < .6 && d < 5.4 && dx * q.dx + dz * q.dz > .5 * d) { q.hit = true; const g = ['block', 'blockstun'].includes(o.st); if (!g) { this.damage(q.owner, { ...m, push: 0, knockdown: false }, o, ...this.felt(q, 1.2), false, true); if (o.st === 'hitstun') o.dur = 34; } const k = Math.max(0, d - .9) * (g ? 3.2 : 7.6); o.vx = -dx / (d || 1) * k; o.vz = -dz / (d || 1) * k; void s; } }
      else if (q.kind === 'orbit') { const r0 = q.r || 4.8; q.r = q.f < 20 ? 3.4 : Math.max(.2, 3.4 - (q.f - 20) * .11); if (!q.hit && open && q.f > 6 && ((d <= r0 + .25 && d >= q.r - .35) || (q.f > 48 && d < 1.2))) { q.hit = true; this.connect(q.owner, m, ...this.felt(q, 1.2)); this.events.push({ t: 'burst', kind: q.kind, x: o.x, z: o.z }); } }
      else if (q.kind === 'colosso') { const n = COLOSSO_AT.indexOf(q.f); if (n >= 0) { const last = n === 2; this.events.push({ t: 'burst', kind: q.kind, x: q.x, z: q.z }); if (open && o.y < .9 && d < 2.7 + n * .3) this.connect(q.owner, last ? { ...m, damage: Math.round(m.damage * .62) } : { ...m, damage: Math.round(m.damage * .3), launch: 4.6, push: .4 }, ...this.felt(q, .5 + o.y)); } }
      else if (q.kind === 'wall') { const al = dx * q.dx + dz * q.dz, si = Math.abs(dx * q.dz - dz * q.dx); q.r = Math.min(2.3, .6 + q.f * .2); if (!q.hit && open && q.f > 1 && o.y < 1.5 && al > .1 && al < q.r + .25 && si < .8) { q.hit = true; this.connect(q.owner, m, ...this.felt(q, 1.1)); } for (const e of this.projectiles) if (e.owner !== q.owner && (['fireball', 'shade', 'orb', 'hail', 'lance'].includes(e.kind))) { const ex = e.x - q.x, ez = e.z - q.z; if (ex * q.dx + ez * q.dz < 2.4 && Math.abs(ex * q.dz - ez * q.dx) < .9) e.f = e.life; } }
      else if (q.kind === 'well') { q.r = m.radius; if (!q.hit && q.f > 16 && open && o.y <= .3 && d < q.r) { q.hit = true; this.connect(q.owner, m, ...this.felt(q, .9)); this.events.push({ t: 'burst', kind: q.kind, x: q.x, z: q.z }); } }
      else if (q.kind === 'zero') { q.r = Math.min(3.3, q.f * .4); if (q.f === 8 && open && d < 3.3) q.hit = this.connect(q.owner, { ...m, damage: 70, launch: 6.4, push: 0 }, ...this.felt(q, 1.1)); if (q.hit && q.f > 8 && q.f < 48 && o.st === 'air') { o.vy = Math.max(o.vy, .30); o.vx *= .9; o.vz *= .9; } if (q.hit && q.f === 48) { this.damage(q.owner, { ...m, damage: Math.round(m.damage * .85), launch: undefined, push: .3 }, o, ...this.felt(q, o.y + 1), false, true); if (o.st === 'air') o.vy = -9; this.events.push({ t: 'burst', kind: q.kind, x: o.x, z: o.z }); } }
      else if (q.kind === 'storm') { const v = 1.15 * DT; q.r = 1.9; if (d > .05) { q.x += dx / d * Math.min(d, v); q.z += dz / d * Math.min(d, v); } const n = STORM_AT.indexOf(q.f); if (n >= 0 && open && d < q.r) { const last = n === 3; this.connect(q.owner, last ? { ...m, damage: Math.round(m.damage * .5) } : { ...m, damage: Math.round(m.damage * .24), launch: undefined, push: .3, hitAdv: 8, chip: 12 }, ...this.felt(q, 1.2 + o.y)); } }
      else { q.r = q.f * .15; const along = dx * q.dx + dz * q.dz, side = Math.abs(dx * q.dz - dz * q.dx); if (!q.hit && open && o.y < .5 && along > -.5 && along < q.r + .3 && side < m.radius) { q.hit = true; this.connect(q.owner, m, ...this.felt(q, 1.0)); this.events.push({ t: 'burst', kind: q.kind, x: o.x, z: o.z }); } }
    }
    this.projectiles = this.projectiles.filter(q => q.f < q.life);
  }
  private checkEnd() {
    const [a, b] = this.a, ko = a.hp <= 0 || b.hp <= 0, out = this.timer <= 0; if (!ko && !out) return; const w: 0 | 1 | -1 = a.hp === b.hp || (a.hp <= 0 && b.hp <= 0) ? -1 : a.hp > b.hp ? 0 : 1;
    this.lastWinner = w; if (w >= 0) this.a[w as 0 | 1].wins++; else { a.wins++; b.wins++; if (a.wins >= WINS_NEEDED && b.wins >= WINS_NEEDED) { a.wins = b.wins = WINS_NEEDED - 1; } }
    this.phase = 'roundEnd'; this.phaseT = 0; this.projectiles = []; this.events.push({ t: 'ko', winner: w, perfect: w >= 0 && this.a[w as 0 | 1].hp >= this.defs[w as 0 | 1].health, timeout: !ko });
  }
  private afterRound() {
    this.phaseT++; const w = this.lastWinner; const last = this.a.some(s => s.wins >= WINS_NEEDED); if (this.phaseT === 80 && w >= 0 && !last) { const s = this.a[w as 0 | 1]; if (s.y <= 0) { this.set(s, 'win'); s.vx = s.vz = 0; } }
    if (this.phase === 'roundEnd' && this.phaseT > 250) { const m = this.a.findIndex(s => s.wins >= WINS_NEEDED); if (m >= 0) { this.phase = 'matchEnd'; this.phaseT = 0; this.events.push({ t: 'match', winner: m as 0 | 1 }); return; } this.round++; this.timer = (this.opt.seconds ?? ROUND_SECONDS) * 60; this.resetPositions(); this.phase = 'intro'; this.phaseT = 0; this.events.push({ t: 'round', n: this.round }); }
  }
  private trainingRules() { for (const p of [0, 1] as const) { const s = this.a[p]; if (this.opt.infiniteMeter) { s.meter = 100; s.cd1 = Math.min(s.cd1, 30); s.cd2 = Math.min(s.cd2, 30); } if (s.st === 'ko') { this.set(s, 'getup', this.defs[p].feel?.rise ?? 46); } if (FREE.has(s.st) && s.f > 40 && s.combo === 0) s.hp = this.defs[p].health; if (s.hp <= 0) s.hp = 1; } }
  /** Cheap fingerprint of the whole fight, used by tests and later by online play to detect a mismatch. */
  checksum() { let h = 2166136261; const mix = (v: number) => { h ^= Math.round(v * 1000) | 0; h = Math.imul(h, 16777619); }; for (const s of this.a) { mix(s.x); mix(s.z); mix(s.y); mix(s.hp); mix(s.f); mix(s.meter); mix(s.breath); mix(s.st.length); mix(s.sword ? 1 : 0); } mix(this.timer); return h >>> 0; }
}
/** Shortest distance between two segments, followed by the nearest point on each. */
function capDist(p1: number[], q1: number[], p2: number[], q2: number[]): number[] {
  const d1 = [q1[0] - p1[0], q1[1] - p1[1], q1[2] - p1[2]], d2 = [q2[0] - p2[0], q2[1] - p2[1], q2[2] - p2[2]], r = [p1[0] - p2[0], p1[1] - p2[1], p1[2] - p2[2]], dot = (u: number[], v: number[]) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2], c01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
  const a = dot(d1, d1), e = dot(d2, d2), f = dot(d2, r); let s = 0, t = 0;
  if (a < 1e-9) t = e < 1e-9 ? 0 : c01(f / e); else { const c = dot(d1, r); if (e < 1e-9) s = c01(-c / a); else { const b = dot(d1, d2), den = a * e - b * b; s = den > 1e-9 ? c01((b * f - c * e) / den) : 0; t = (b * s + f) / e; if (t < 0) { t = 0; s = c01(-c / a); } else if (t > 1) { t = 1; s = c01((b - c) / a); } } }
  const x = [p1[0] + d1[0] * s, p1[1] + d1[1] * s, p1[2] + d1[2] * s], y = [p2[0] + d2[0] * t, p2[1] + d2[1] * t, p2[2] + d2[2] * t];
  return [Math.sqrt((x[0] - y[0]) ** 2 + (x[1] - y[1]) ** 2 + (x[2] - y[2]) ** 2), ...x, ...y];
}
