import type { Assets } from '../assets/loader'; import type { Quality } from '../game/settings'; import { LahoreRooftop } from './lahore'; import { NewYorkRooftop } from './newyork'; import { Beach, Desert, Forest, SCENERY, Snow, Volcano } from './nature'; import type { ArenaBase } from './common';
export type ArenaId = 'lahore' | 'newyork' | 'forest' | 'desert' | 'snow' | 'volcano' | 'beach' | 'final';
export interface ArenaInfo { id: ArenaId; name: string; line: string; music: 'battle' | 'ny'; /** Background sound for the place. */ air: Record<string, number>; /** Only offered once the boss has been beaten. */ hidden?: boolean; /** Textures to fetch before the first visit. */ tex: string[]; make: (a: Assets, q: Quality) => ArenaBase }
export const ARENAS: ArenaInfo[] = [
  { id: 'lahore', name: 'Rooftop', line: 'An old city rooftop, just after sunset', music: 'battle', air: { wind: .55, murmur: .38 }, tex: [], make: (a, q) => new LahoreRooftop(a, q) },
  { id: 'newyork', name: 'City', line: 'Downtown at midnight', music: 'ny', air: { traffic: .75, wind: .22, murmur: .34 }, tex: [], make: (a, q) => new NewYorkRooftop(a, q) },
  { id: 'forest', name: 'Forest', line: 'A clearing under very old trees', music: 'battle', air: { birds: .8, wind: .30, murmur: .22 }, tex: SCENERY.forest, make: (a, q) => new Forest(a, q) },
  { id: 'desert', name: 'Desert', line: 'What is left of a temple, and the last of the sun', music: 'ny', air: { wind: .95, murmur: .22 }, tex: SCENERY.desert, make: (a, q) => new Desert(a, q) },
  { id: 'snow', name: 'Mountain', line: 'A shrine above the clouds', music: 'battle', air: { wind: .85, murmur: .20 }, tex: SCENERY.snow, make: (a, q) => new Snow(a, q) },
  { id: 'volcano', name: 'Volcano', line: 'Nobody comes here to watch', music: 'ny', air: { lava: .95, wind: .25 }, tex: SCENERY.volcano, make: (a, q) => new Volcano(a, q) },
  { id: 'beach', name: 'Beach', line: 'White sand, warm water, no mercy', music: 'battle', air: { waves: .95, murmur: .26 }, tex: SCENERY.beach, make: (a, q) => new Beach(a, q) },
  { id: 'final', name: 'The last rooftop', line: 'Every lantern out but one', music: 'ny', air: { wind: .5 }, hidden: true, tex: [], make: (a, q) => { const x = new LahoreRooftop(a, q); x.mood = { key: [0xffd9a0, 3.3], rim: [0xffb638, 3.1], hemi: [0x3d4468, 0x140d0a, .55], fog: [0x07060c, .020], exposure: 1.12, env: .34, fill: [0xaeb8ff, .85] }; x.tint.setRGB(.76, .70, .72); return x; } },
];
export const arenaById = (id: string) => ARENAS.find(x => x.id === id) ?? ARENAS[0];
