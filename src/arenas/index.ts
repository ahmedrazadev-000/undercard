import type { Assets } from '../assets/loader'; import type { Quality } from '../game/settings'; import { CASTS, OLD_CITY } from './casts'; import { LahoreRooftop } from './lahore'; import { NewYorkRooftop } from './newyork'; import { Beach, Desert, Forest, SCENERY, Snow, Volcano } from './nature'; import type { ArenaBase } from './common';
export type ArenaId = 'lahore' | 'newyork' | 'forest' | 'desert' | 'snow' | 'volcano' | 'beach' | 'final';
export interface ArenaInfo { id: ArenaId; name: string; line: string; music: 'battle' | 'ny'; /** Background sound for the place. */ air: Record<string, number>; /** Only offered once the boss has been beaten. */ hidden?: boolean; /** Textures to fetch before the first visit. */ tex: string[]; make: (a: Assets, q: Quality) => ArenaBase }
export const ARENAS: ArenaInfo[] = [
  { id: 'lahore', name: 'Rooftop', line: 'An old city rooftop, just after sunset', music: 'battle', air: { wind: .55, murmur: .38 }, tex: OLD_CITY, make: (a, q) => new LahoreRooftop(a, q) },
  { id: 'newyork', name: 'City', line: 'Downtown at midnight', music: 'ny', air: { traffic: .75, wind: .22, murmur: .34 }, tex: ['roof', 'roof_n', 'roof_orm', 'tower', 'tower_e', 'pano_newyork', 'sky_newyork', ...CASTS.newyork], make: (a, q) => new NewYorkRooftop(a, q) },
  { id: 'forest', name: 'Forest', line: 'A clearing under very old trees', music: 'battle', air: { birds: .8, wind: .30, murmur: .22 }, tex: [...SCENERY.forest, ...CASTS.wild], make: (a, q) => new Forest(a, q) },
  { id: 'desert', name: 'Desert', line: 'What is left of a temple, and the last of the sun', music: 'ny', air: { wind: .95, murmur: .22 }, tex: [...SCENERY.desert, ...CASTS.sand], make: (a, q) => new Desert(a, q) },
  { id: 'snow', name: 'Mountain', line: 'A shrine above the clouds', music: 'battle', air: { wind: .85, murmur: .20 }, tex: [...SCENERY.snow, ...CASTS.wild], make: (a, q) => new Snow(a, q) },
  { id: 'volcano', name: 'Volcano', line: 'Nobody comes here to watch', music: 'ny', air: { lava: .95, wind: .25 }, tex: SCENERY.volcano, make: (a, q) => new Volcano(a, q) },
  { id: 'beach', name: 'Beach', line: 'White sand, warm water, no mercy', music: 'battle', air: { waves: .95, murmur: .26 }, tex: [...SCENERY.beach, ...CASTS.shore], make: (a, q) => new Beach(a, q) },
  { id: 'final', name: 'The last rooftop', line: 'Every lantern out but one', music: 'ny', air: { wind: .5 }, hidden: true, tex: OLD_CITY, make: (a, q) => { const x = new LahoreRooftop(a, q, true); x.mood = { key: [0xffd9a4, 3.6], rim: [0xffb030, 4.2], hemi: [0x5f5f9c, 0x2e1c14, .95], fog: [0x3a2440, .0088], exposure: 1.30, env: .50, fill: [0xa9b0f6, 1.35] }; x.tint.setRGB(.96, .92, .98); return x; } },
];
export const arenaById = (id: string) => ARENAS.find(x => x.id === id) ?? ARENAS[0];
