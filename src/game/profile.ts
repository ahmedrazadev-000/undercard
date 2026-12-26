/** The player's own record, kept in this browser only. */
export interface Profile { name: string; main: string; xp: number; wins: number; losses: number; kos: number; combo: number; climbs: number }
const KEY = 'undercard.player.v1', NONE: Profile = { name: 'Player', main: 'zaryab', xp: 0, wins: 0, losses: 0, kos: 0, combo: 0, climbs: 0 };
export const loadProfile = (): Profile => { try { return { ...NONE, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; } catch { return { ...NONE }; } };
export const saveProfile = (p: Profile) => { try { localStorage.setItem(KEY, JSON.stringify(p)); } catch { /* private window: kept for this visit */ } };
/** Each level asks for a little more than the last. */
export const levelOf = (xp: number) => { let l = 1, need = 150, left = xp; while (left >= need && l < 99) { left -= need; l++; need = 150 + (l - 1) * 40; } return { level: l, into: left, need }; };
const RANKS: [number, string][] = [[1, 'Unranked'], [3, 'Prospect'], [6, 'Contender'], [10, 'Challenger'], [15, 'Headliner'], [22, 'Champion'], [30, 'Undefeated']];
export const rankOf = (level: number) => RANKS.reduce((r, [l, n]) => (level >= l ? n : r), 'Unranked');
export const award = (p: Profile, won: boolean, ko: boolean, combo: number): Profile => ({ ...p, xp: p.xp + (won ? 100 : 30) + Math.min(10, combo) * 5, wins: p.wins + (won ? 1 : 0), losses: p.losses + (won ? 0 : 1), kos: p.kos + (won && ko ? 1 : 0), combo: Math.max(p.combo, combo) });
/** Outfit colours. The dye goes on cloth and leather only, never on skin. */
export const DYES: { name: string; rgb: [number, number, number] | null; css: string }[] = [{ name: 'Original', rgb: null, css: 'linear-gradient(135deg,#8894a4,#39414d)' }, { name: 'Crimson', rgb: [.62, .03, .05], css: '#b3131f' }, { name: 'Cobalt', rgb: [.03, .13, .62], css: '#1747c4' }, { name: 'Jade', rgb: [.02, .38, .20], css: '#0f8f55' }, { name: 'Violet', rgb: [.26, .05, .52], css: '#6d28b8' }, { name: 'Amber', rgb: [.78, .34, .02], css: '#dd8410' }, { name: 'Bone', rgb: [.80, .74, .62], css: '#dccfb2' }, { name: 'Midnight', rgb: [.035, .04, .06], css: '#171b26' }];
const LOOK = 'undercard.look.v1';
export const loadLooks = (): Record<string, number> => { try { return JSON.parse(localStorage.getItem(LOOK) || '{}'); } catch { return {}; } };
export const saveLooks = (l: Record<string, number>) => { try { localStorage.setItem(LOOK, JSON.stringify(l)); } catch { /* private window */ } };
