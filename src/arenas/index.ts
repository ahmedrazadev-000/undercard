import type { Assets } from '../assets/loader'; import type { Quality } from '../game/settings'; import { LahoreRooftop } from './lahore'; import { NewYorkRooftop } from './newyork'; import type { ArenaBase } from './common';
export type ArenaId = 'lahore' | 'newyork' | 'final';
export const ARENAS: { id: ArenaId; name: string; line: string; music: string; /** Only offered once the boss has been beaten. */ hidden?: boolean; make: (a: Assets, q: Quality) => ArenaBase }[] = [
  { id: 'lahore', name: 'Lahore', line: 'Lahore rooftop, just after sunset', music: 'battle', make: (a, q) => new LahoreRooftop(a, q) },
  { id: 'newyork', name: 'New York', line: 'New York rooftop, midnight rain', music: 'ny', make: (a, q) => new NewYorkRooftop(a, q) },
  { id: 'final', name: 'The last rooftop', line: 'Every lantern out but one', music: 'ny', hidden: true, make: (a, q) => { const x = new LahoreRooftop(a, q); x.mood = { key: [0xffd9a0, 3.3], rim: [0xffb638, 3.1], hemi: [0x3d4468, 0x140d0a, .55], fog: [0x07060c, .020], exposure: 1.12, env: .34, fill: [0xaeb8ff, .85] }; x.tint.setRGB(.76, .70, .72); return x; } },
];
export const arenaById = (id: string) => ARENAS.find(x => x.id === id) ?? ARENAS[0];
