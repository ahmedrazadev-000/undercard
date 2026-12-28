/** The player's own record, kept in this browser only. */
import { ROSTER } from '../characters/roster';
export interface Profile { name: string; main: string; xp: number; wins: number; losses: number; kos: number; combo: number; climbs: number }
const KEY = 'undercard.player.v1', NONE: Profile = { name: 'Player', main: 'zaryab', xp: 0, wins: 0, losses: 0, kos: 0, combo: 0, climbs: 0 };
export const loadProfile = (): Profile => { try { const p: Profile = { ...NONE, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; return ROSTER.some(f => f.id === p.main) ? p : { ...p, main: NONE.main }; } catch { return { ...NONE }; } };
export const saveProfile = (p: Profile) => { try { localStorage.setItem(KEY, JSON.stringify(p)); } catch { /* private window: kept for this visit */ } };
/** Each level asks for a little more than the last. */
export const levelOf = (xp: number) => { let l = 1, need = 150, left = xp; while (left >= need && l < 99) { left -= need; l++; need = 150 + (l - 1) * 40; } return { level: l, into: left, need }; };
const RANKS: [number, string][] = [[1, 'Unranked'], [3, 'Prospect'], [6, 'Contender'], [10, 'Challenger'], [15, 'Headliner'], [22, 'Champion'], [30, 'Undefeated']];
export const rankOf = (level: number) => RANKS.reduce((r, [l, n]) => (level >= l ? n : r), 'Unranked');
export const award = (p: Profile, won: boolean, ko: boolean, combo: number): Profile => ({ ...p, xp: p.xp + (won ? 100 : 30) + Math.min(10, combo) * 5, wins: p.wins + (won ? 1 : 0), losses: p.losses + (won ? 0 : 1), kos: p.kos + (won && ko ? 1 : 0), combo: Math.max(p.combo, combo) });
