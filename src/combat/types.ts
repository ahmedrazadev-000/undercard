import type { ReignId } from './reign';
/** One bit per action, so a whole input fits in a number (needed for replays and online play). */
export const I = { F: 1, B: 2, L: 4, R: 8, LP: 16, RP: 32, LK: 64, RK: 128, BLOCK: 256, JUMP: 512, DASH: 1024, CROUCH: 2048, SPECIAL: 4096, ULT: 8192, RAGE: 16384, STANCE: 32768 } as const;
export type InputBits = number;
export type Limb = 'handL' | 'handR' | 'footL' | 'footR' | 'blade';
/** Strokes with a drawn sword (k1 to k8), drawing it and putting it away. Only fighters who carry one have them. */
export type SwordId = 'draw' | 'sheathe' | 'k1' | 'k2' | 'k3' | 'k4' | 'k5' | 'k6' | 'k7' | 'k8';
export type Height = 'high' | 'mid' | 'low' | 'throw';
export type MoveId = 'lp' | 'rp' | 'lk' | 'rk' | 'low' | 'upper' | 'throw' | 'airPunch' | 'airKick' | 'special1' | 'special2' | 'ultimate' | HiddenId | SwordId;
export type HiddenId = 'h1' | 'h2' | 'h3' | 'h4' | 'h5';
/** One contact of a move that strikes more than once. `at` counts frames from the first one. */
export interface Blow { at: number; limb: Limb; damage: number; height: Height; push?: number; launch?: number; knockdown?: boolean; effect?: Move['effect']; slam?: boolean; crumple?: boolean; drain?: number; chip?: number }

export type Element = 'smoke' | 'fire' | 'ice' | 'shock' | 'bolt' | 'stone' | 'shadow' | 'metal' | 'wind' | 'gravity' | 'sand' | 'gold' | 'plasma' | 'plume' | 'blood' | 'lava' | 'volt' | 'iron' | 'star' | 'rime' | 'feral';
export type SpawnKind = 'fireball' | 'trap' | 'firestorm' | 'icewave' | 'quake' | 'flurry' | 'bolts' | 'shade' | 'pull' | 'orbit' | 'colosso' | 'wall' | 'well' | 'zero' | 'storm' | 'lance' | 'orb' | 'surge' | 'pulse' | 'cage' | 'cataclysm' | 'absolute' | 'hail' | 'howl' | 'comet';
export interface Move {
  id: MoveId; name: string; clip: string; input: string;
  startup: number; active: number; recovery: number;          // frames at 60 Hz
  damage: number; height: Height; limb?: Limb; radius: number; // hit volume radius in metres
  hitAdv: number; blockAdv: number;                            // frame advantage for the attacker
  push: number; lunge: number;                                 // m/s knock-back on the victim; metres travelled during startup
  launch?: number; knockdown?: boolean; heavy?: boolean;
  cost?: number; cooldown?: number; chip?: number;
  effect?: 'burn' | 'slow' | 'shock' | 'heavy'; spawn?: SpawnKind;
  hits?: number[];                                             // flurry ultimates: frames after start-up on which each blow lands
  armor?: [number, number];                                    // absorbs one blow between these frames
  parry?: [number, number];                                    // turns an incoming strike back on its owner between these frames
  blink?: number;                                              // frame on which the fighter reappears behind the opponent
  haste?: number;                                              // frames of faster footwork granted when the move comes out
  snap?: number;                                               // frames the picture has to catch up at the start
  /** `sword`: made with the blade, which is drawn first if it is not out. `hands`: only while the sword is on the back. */ arm?: 'sword' | 'hands';
  /** Between these frames the fighter is nowhere to be seen or hit, and comes out at the opponent's side. */ veil?: [number, number];
  /** Which blow of a chain this is, filled in by the simulation. */ turn?: number; blows?: Blow[]; hint?: string; shot?: 'fist' | 'low' | 'under' | 'side' | 'three' | 'over' | 'face'; stun?: number; slam?: boolean; crumple?: boolean; drain?: number;
  toss?: number; cancel?: MoveId[];                                           // allowed follow-ups after contact
}
/** How somebody is held and what becomes of them. The one held hangs from `hand` by `at`; `out` is the frame they are let go, `end` the frame the thrower can act again. */
export interface Hold { hand: 'handL' | 'handR'; at: 'head' | 'neck' | 'chest' | 'hips'; held: string; out: number; end: number; how: 'fling' | 'slam' | 'drop'; push: number; vy: number; beats?: [number, string][] }
export interface Feel { hold: Hold; hold2?: Hold; /** Frames a landing lasts, and after how many of them one can act. */ land: [number, number]; hard: [number, number]; /** Frames to get up. */ rise: number }
export interface FighterDef {
  feel?: Feel;
  id: string; name: string; short: string; country: string; age: number; style: string; element: Element;
  tagline: string; bio: string; accent: string; glow: number;
  health: number; attack: number; defense: number; walkF: number; walkB: number; dash: number; stats: { speed: number; power: number; defence: number; reach: number };
  /** Radius of the space this body fills on the floor. Two fighters never stand closer than the sum of theirs. */ body?: number;
  moves: Record<MoveId, Move>; /** Carries a sword: which stroke each button makes while it is drawn. */ sword?: Partial<Record<MoveId, SwordId>>;
}
export interface Clip { frames: number; loop: boolean; impact?: number; limb?: string; speed?: number; takeoff?: number; land?: number; points: Record<string, number[]> }
export interface Tracks { height: number; clips: Record<string, Clip> }

/** `gone`: the boss is nowhere to be seen or hit. `reign`: he is in the middle of one of his great powers. */
export type StateId = 'gone' | 'reign' | 'idle' | 'walkF' | 'walkB' | 'side' | 'dashF' | 'dashB' | 'run' | 'crouch' | 'jump' | 'attack' | 'block' | 'blockstun' | 'hitstun'
  | 'air' | 'down' | 'getup' | 'throwing' | 'thrown' | 'frozen' | 'rage' | 'ko' | 'win';

export interface FighterState {
  x: number; z: number; y: number; vx: number; vz: number; vy: number; fx: number; fz: number;
  st: StateId; f: number; move: MoveId | null; contact: number; dur: number; /** How the last blow is taken: picks the reaction. */ /** How they went down: struck, thrown, or blasted by a power. */ fall: 0 | 1 | 2; /** Took off from a run. */ leap: boolean; /** How they come down: on their feet, behind a blow, or out of a long leap. */ drop: 0 | 1 | 2; hitKind: 'high' | 'mid' | 'light' | 'heavy' | 'body' | 'low'; /** Knocked out by a hook or a kick: turns while falling. */ spin: boolean; crouching: boolean; sideDir: number; jumpDir: number;
  hp: number; meter: number; cd1: number; cd2: number; burn: number; slow: number; shock: number; heavy: number; haste: number; armored: boolean; grab: MoveId; /** The grip one is in. */ held: string; rage: number; rageUsed: boolean; /** Frames for which a press of the rage button is still remembered. */ wantRage: number; ultUsed: boolean;
  combo: number; comboDamage: number; juggle: number; invuln: number; wins: number;
  prev: InputBits; buf: number; bufMove: MoveId | null; tapF: number; tapB: number; /** Frames left in which the other punch button still turns this one into a throw. */ lpT: number; rpT: number; clipT: number; /** The last few attacks thrown, newest first, and how predictable the current one is (0 = fresh). */ recent: MoveId[]; stale: number; /** 100 is fresh, 0 is gasping. Swinging costs breath, everything else gives it back. */ breath: number; /** Presses waiting behind the first one. */ next: MoveId[]; /** The last few buttons and when they went down. */ log: [string, number][]; /** Frame of the last tap back. */ back: number; /** Last blow of a multi-hit move that has already connected. */ blow: number; /** Frames until each hidden move is ready again. */ hcd: number[]; /** The blade is in the hand, not on the back. */ sword: boolean; /** Boss only: what the body shows during a great power. */ act?: { clip: string; t: number };
}
export interface Projectile { kind: SpawnKind; owner: 0 | 1; x: number; z: number; dx: number; dz: number; f: number; life: number; hit: boolean; r: number; /** Which of several thrown at once. */ n?: number; /** Height of its middle, and how far it has flown. */ y: number; gone: number }
export type FightEvent =
  | { t: 'whoosh'; p: 0 | 1; move: MoveId } | { t: 'hit'; p: 0 | 1; x: number; y: number; z: number; dmg: number; heavy: boolean; counter: boolean; move: MoveId; element: boolean; combo: number; /** The last blow of a power or a hidden move. */ fin: boolean }
  | { t: 'secret'; p: 0 | 1; move: MoveId } | { t: 'film'; p: 0 | 1 } | { t: 'filmHit'; p: 0 | 1; n: number; dmg: number; last: boolean } | { t: 'filmEnd'; p: 0 | 1 } | { t: 'draw'; p: 0 | 1 } | { t: 'sheathe'; p: 0 | 1 } | { t: 'veil'; p: 0 | 1; x: number; z: number; out: boolean } | { t: 'clash'; p: 0 | 1; x: number; y: number; z: number }
  | { t: 'block'; p: 0 | 1; x: number; y: number; z: number; heavy: boolean } | { t: 'throwEscape' } | { t: 'stale'; p: 0 | 1 } | { t: 'winded'; p: 0 | 1 } | { t: 'cast'; p: 0 | 1; move: MoveId } | { t: 'super'; p: 0 | 1 }
  | { t: 'spawn'; kind: Projectile['kind']; x: number; z: number } | { t: 'burst'; kind: Projectile['kind']; x: number; z: number; /** Where it met the body. */ y?: number; /** Against a body that could not be hurt just then. */ spent?: boolean } | { t: 'land'; p: 0 | 1; hard: boolean; /** On their feet, out of a long leap or behind a blow. */ big?: boolean; slam?: boolean } | { t: 'grip'; p: 0 | 1; k: string } | { t: 'step'; p: 0 | 1 } | { t: 'jump'; p: 0 | 1 }
  | { t: 'wall'; p: 0 | 1 } | { t: 'blink'; p: 0 | 1; x: number; z: number } | { t: 'parry'; p: 0 | 1 } | { t: 'armor'; p: 0 | 1 } | { t: 'reign'; id: ReignId; on: string; x: number; z: number; dx?: number; dz?: number } | { t: 'phase'; n: number } | { t: 'rise'; p: 0 | 1 } | { t: 'rage'; p: 0 | 1 } | { t: 'norage'; p: 0 | 1; used: boolean } | { t: 'round'; n: number } | { t: 'fight' } | { t: 'ko'; winner: 0 | 1 | -1; perfect: boolean; timeout: boolean } | { t: 'match'; winner: 0 | 1 };
/** The long version of an ultimate, once it has truly connected: how long it runs, in frames, and when which share of its damage is dealt. */
export interface FilmPlan { len: number; damage: number; beats: [number, number][] }
export type Phase = 'intro' | 'fight' | 'roundEnd' | 'matchEnd';
