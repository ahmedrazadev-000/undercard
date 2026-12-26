import type { Assets } from '../assets/loader'; import type { Quality } from '../game/settings'; import { LahoreRooftop } from './lahore'; import { NewYorkRooftop } from './newyork'; import type { ArenaBase } from './common';
export type ArenaId = 'lahore' | 'newyork';
export const ARENAS: { id: ArenaId; name: string; line: string; music: string; make: (a: Assets, q: Quality) => ArenaBase }[] = [
  { id: 'lahore', name: 'Lahore', line: 'Lahore rooftop, just after sunset', music: 'battle', make: (a, q) => new LahoreRooftop(a, q) },
  { id: 'newyork', name: 'New York', line: 'New York rooftop, midnight rain', music: 'ny', make: (a, q) => new NewYorkRooftop(a, q) },
];
export const arenaById = (id: string) => ARENAS.find(x => x.id === id) ?? ARENAS[0];
