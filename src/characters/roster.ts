import type { FighterDef, Move, MoveId } from '../combat/types';

const NORMALS: MoveId[] = ['special1', 'special2', 'ultimate'];
type M = Omit<Move, 'id'>;
const set = (m: Record<MoveId, M>) => Object.fromEntries(Object.entries(m).map(([id, v]) => [id, { id, ...v }])) as Record<MoveId, Move>;

/** Attack timing and damage. Every fighter has their own values and their own clips. */
export const ZARYAB: FighterDef = {
  id: 'zaryab', name: 'Zaryab Malik', short: 'ZARYAB', country: 'Pakistan', age: 27, style: 'Kickboxing', element: 'fire', accent: '#ff6a2b', glow: 0xff5a1c,
  tagline: 'He kept the class going. He never stopped looking.',
  bio: 'Teaches free kickboxing on a Lahore rooftop. His brother vanished the night the Meridian surged; the fire stayed with him.',
  health: 1000, attack: 1.06, defense: 1.0, walkF: 1.95, walkB: 1.6, dash: 6.4, stats: { speed: 7, power: 7, defence: 5, reach: 7 },
  moves: set({
    lp: { name: 'Left jab', input: 'J', clip: 'lp', startup: 10, active: 2, recovery: 14, damage: 40, height: 'high', limb: 'handL', radius: .13, hitAdv: 8, blockAdv: 1, push: 1.6, lunge: .22, cancel: ['rp', 'lk', 'low', 'upper', ...NORMALS] },
    rp: { name: 'Right cross', input: 'K', clip: 'rp', startup: 14, active: 3, recovery: 20, damage: 70, height: 'high', limb: 'handR', radius: .14, hitAdv: 7, blockAdv: -5, push: 2.4, lunge: .30, cancel: ['lk', 'rk', 'low', ...NORMALS] },
    lk: { name: 'Push kick', input: 'U', clip: 'lk', startup: 15, active: 3, recovery: 21, damage: 65, height: 'mid', limb: 'footL', radius: .15, hitAdv: 6, blockAdv: -7, push: 3.4, lunge: .28, cancel: ['rk', ...NORMALS] },
    rk: { name: 'Roundhouse', input: 'I', clip: 'rk', startup: 20, active: 4, recovery: 27, damage: 115, height: 'high', limb: 'footR', radius: .18, hitAdv: 12, blockAdv: -12, push: 4.6, lunge: .34, knockdown: true, heavy: true, cancel: NORMALS },
    low: { name: 'Low kick', input: 'C + I', clip: 'low', startup: 17, active: 3, recovery: 24, damage: 52, height: 'low', limb: 'footR', radius: .16, hitAdv: 3, blockAdv: -13, push: 1.4, lunge: .26, cancel: ['special1'] },
    upper: { name: 'Rising uppercut', input: 'C + K', clip: 'upper', startup: 16, active: 4, recovery: 23, damage: 75, height: 'mid', limb: 'handR', radius: .17, hitAdv: 20, blockAdv: -15, push: 1.0, lunge: .34, launch: 7.6, heavy: true, cancel: ['ultimate'] },
    throw: { name: 'Hip throw', input: 'J + K', clip: 'throw', startup: 12, active: 2, recovery: 28, damage: 120, height: 'throw', radius: .3, hitAdv: 0, blockAdv: 0, push: 4, lunge: .20, knockdown: true, heavy: true },
    airPunch: { name: 'Falling fist', input: 'Jump, J or K', clip: 'airPunch', startup: 7, active: 10, recovery: 8, damage: 60, height: 'mid', limb: 'handR', radius: .18, hitAdv: 12, blockAdv: 2, push: 1.8, lunge: 0 },
    airKick: { name: 'Flying kick', input: 'Jump, U or I', clip: 'airKick', startup: 9, active: 9, recovery: 10, damage: 85, height: 'mid', limb: 'footR', radius: .2, hitAdv: 14, blockAdv: 0, push: 4, lunge: 0, knockdown: true, heavy: true },
    special1: { name: 'Ember Hook', input: 'Q', clip: 'special1', startup: 18, active: 4, recovery: 26, damage: 95, height: 'mid', limb: 'handR', radius: .22, hitAdv: 10, blockAdv: -8, push: 4.4, lunge: .75, cost: 20, cooldown: 240, chip: 12, effect: 'burn', heavy: true, cancel: ['ultimate'] },
    special2: { name: 'Kiln Shot', input: 'C + Q', clip: 'special2', startup: 20, active: 2, recovery: 30, damage: 110, height: 'mid', radius: .3, hitAdv: 14, blockAdv: 0, push: 5, lunge: 0, cost: 35, cooldown: 480, chip: 16, spawn: 'fireball', heavy: true, knockdown: true },
    ultimate: { name: 'Shahi Firestorm', input: 'E', clip: 'ultimate', startup: 44, active: 4, recovery: 62, damage: 310, height: 'mid', radius: .5, hitAdv: 0, blockAdv: -10, push: 6, lunge: 0, cost: 100, chip: 60, spawn: 'firestorm', launch: 7, heavy: true },
  }),
};

export const AYA: FighterDef = {
  id: 'aya', name: 'Aya Morikawa', short: 'AYA', country: 'Japan', age: 26, style: 'Karate', element: 'ice', accent: '#7fd4f5', glow: 0x6fd0ff,
  tagline: 'She waits. That is the frightening part.',
  bio: 'Heir to the engineering firm that drew the Meridian. She found the drawings, read the warnings, and walked out into the cold.',
  health: 1000, attack: 0.95, defense: 1.06, walkF: 1.8, walkB: 1.55, dash: 6.0, stats: { speed: 6, power: 6, defence: 8, reach: 8 },
  moves: set({
    lp: { name: 'Snap punch', input: 'J', clip: 'lp', startup: 10, active: 2, recovery: 13, damage: 38, height: 'high', limb: 'handL', radius: .14, hitAdv: 8, blockAdv: 2, push: 1.5, lunge: .34, cancel: ['rp', 'lk', 'low', 'upper', ...NORMALS] },
    rp: { name: 'Reverse punch', input: 'K', clip: 'rp', startup: 13, active: 3, recovery: 20, damage: 66, height: 'mid', limb: 'handR', radius: .15, hitAdv: 6, blockAdv: -6, push: 2.4, lunge: .40, cancel: ['lk', 'rk', 'low', ...NORMALS] },
    lk: { name: 'Front snap kick', input: 'U', clip: 'lk', startup: 16, active: 3, recovery: 22, damage: 68, height: 'mid', limb: 'footL', radius: .17, hitAdv: 6, blockAdv: -8, push: 3.0, lunge: .42, cancel: ['rk', ...NORMALS] },
    rk: { name: 'Side thrust kick', input: 'I', clip: 'rk', startup: 21, active: 4, recovery: 26, damage: 108, height: 'mid', limb: 'footR', radius: .16, hitAdv: 12, blockAdv: -11, push: 5.4, lunge: .20, knockdown: true, heavy: true, cancel: NORMALS },
    low: { name: 'Sweeping shin kick', input: 'C + I', clip: 'low', startup: 18, active: 3, recovery: 23, damage: 50, height: 'low', limb: 'footR', radius: .18, hitAdv: 4, blockAdv: -12, push: 1.2, lunge: .14, cancel: ['special1'] },
    upper: { name: 'Rising palm', input: 'C + K', clip: 'upper', startup: 15, active: 4, recovery: 24, damage: 70, height: 'mid', limb: 'handR', radius: .18, hitAdv: 20, blockAdv: -16, push: 1.0, lunge: .42, launch: 7.5, heavy: true, cancel: ['ultimate'] },
    throw: { name: 'Shoulder turn', input: 'J + K', clip: 'throw', startup: 12, active: 2, recovery: 28, damage: 115, height: 'throw', radius: .3, hitAdv: 0, blockAdv: 0, push: 4, lunge: .20, knockdown: true, heavy: true },
    airPunch: { name: 'Falling palm', input: 'Jump, J or K', clip: 'airPunch', startup: 7, active: 10, recovery: 8, damage: 56, height: 'mid', limb: 'handR', radius: .2, hitAdv: 12, blockAdv: 2, push: 1.8, lunge: 0 },
    airKick: { name: 'Crane kick', input: 'Jump, U or I', clip: 'airKick', startup: 8, active: 9, recovery: 10, damage: 82, height: 'mid', limb: 'footR', radius: .2, hitAdv: 14, blockAdv: 0, push: 4, lunge: 0, knockdown: true, heavy: true },
    special1: { name: 'Frostbite Palm', input: 'Q', clip: 'special1', startup: 17, active: 4, recovery: 25, damage: 85, height: 'mid', limb: 'handR', radius: .24, hitAdv: 14, blockAdv: -6, push: 3.6, lunge: .55, cost: 20, cooldown: 240, chip: 10, effect: 'slow', heavy: true, cancel: ['ultimate'] },
    special2: { name: 'Black Ice', input: 'C + Q', clip: 'special2', startup: 20, active: 2, recovery: 28, damage: 100, height: 'low', radius: .95, hitAdv: 0, blockAdv: 0, push: 0, lunge: 0, cost: 35, cooldown: 480, spawn: 'trap', heavy: true },
    ultimate: { name: 'Winter Count', input: 'E', clip: 'ultimate', startup: 46, active: 4, recovery: 60, damage: 300, height: 'mid', radius: .8, hitAdv: 0, blockAdv: -10, push: 5, lunge: .1, cost: 100, chip: 60, spawn: 'icewave', launch: 6, heavy: true },
  }),
};
export const ROSTER: FighterDef[] = [ZARYAB, AYA];
export const fighterById = (id: string) => ROSTER.find(f => f.id === id) ?? ZARYAB;
