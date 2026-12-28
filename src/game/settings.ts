import { I } from '../combat/types';
export type Quality = 'low' | 'medium' | 'high';
export type Action = 'F' | 'B' | 'L' | 'R' | 'LP' | 'RP' | 'LK' | 'RK' | 'BLOCK' | 'JUMP' | 'DASH' | 'CROUCH' | 'SPECIAL' | 'ULT' | 'RAGE' | 'STANCE';
export const ACTIONS: { id: Action; label: string }[] = [
  { id: 'F', label: 'Move forward' }, { id: 'B', label: 'Move back' }, { id: 'L', label: 'Sidestep left' }, { id: 'R', label: 'Sidestep right' }, { id: 'LP', label: 'Left punch' }, { id: 'RP', label: 'Right punch' }, { id: 'LK', label: 'Left kick' }, { id: 'RK', label: 'Right kick' },
  { id: 'BLOCK', label: 'Block' }, { id: 'JUMP', label: 'Jump' }, { id: 'DASH', label: 'Dash' }, { id: 'CROUCH', label: 'Crouch' }, { id: 'SPECIAL', label: 'Special power' }, { id: 'ULT', label: 'Ultimate' }, { id: 'RAGE', label: 'Rage' }, { id: 'STANCE', label: 'Draw or put away a weapon' }];
export const DEFAULT_KEYS: Record<Action, string> = { F: 'KeyW', B: 'KeyS', L: 'KeyA', R: 'KeyD', LP: 'KeyJ', RP: 'KeyK', LK: 'KeyU', RK: 'KeyI', BLOCK: 'KeyL', JUMP: 'Space', DASH: 'ShiftLeft', CROUCH: 'KeyC', SPECIAL: 'KeyQ', ULT: 'KeyE', RAGE: 'KeyR', STANCE: 'KeyF' };
export const BIT: Record<Action, number> = { F: I.F, B: I.B, L: I.L, R: I.R, LP: I.LP, RP: I.RP, LK: I.LK, RK: I.RK, BLOCK: I.BLOCK, JUMP: I.JUMP, DASH: I.DASH, CROUCH: I.CROUCH, SPECIAL: I.SPECIAL, ULT: I.ULT, RAGE: I.RAGE, STANCE: I.STANCE };
export type Resolution = 'auto' | 'native' | '4k';
export interface Settings { quality: Quality; res: Resolution; hints: boolean; master: number; music: number; voice: number; sfx: number; /** Wind, water, crowd. */ amb: number; /** Show the words of spoken lines. */ subs: boolean; shake: number; /** Close-ups when powers and hidden moves land. */ hitcam: 'on' | 'off'; /** Ultimates that connect: the whole sequence, or only the blow. */ films: 'full' | 'short'; /** Longest gap between the presses of a hidden move, in frames. */ rhythm: number; fps: boolean; hitboxes: boolean; keys: Record<Action, string> }
const KEY = 'undercard.settings.v1';
export const DEFAULTS: Settings = { quality: 'medium', res: 'auto', hints: true, master: .8, music: .6, voice: 1, sfx: .85, amb: .8, subs: true, shake: 1, hitcam: 'on', films: 'full', rhythm: 16, fps: false, hitboxes: false, keys: { ...DEFAULT_KEYS } };
/** Keys chosen before an action existed: the new action takes its usual key only if nothing else is on it, otherwise the first free one. */
export const freeKeys = (own: Partial<Record<Action, string>> = {}): Record<Action, string> => { const k = { ...own } as Record<Action, string>; if (Object.entries(k).some(([a, c]) => a !== 'STANCE' && c === k.STANCE)) delete (k as Partial<Record<Action, string>>).STANCE; for (const a of Object.keys(DEFAULT_KEYS) as Action[]) if (!k[a]) { const used = new Set(Object.values(k)); k[a] = [DEFAULT_KEYS[a], 'KeyF', 'KeyG', 'KeyT', 'KeyV', 'KeyX', 'KeyQ', 'KeyB', 'KeyH', 'KeyN'].find(c => !used.has(c)) ?? DEFAULT_KEYS[a]; } return k; };
export function loadSettings(): Settings { try { const s = JSON.parse(localStorage.getItem(KEY) || '{}'); return { ...DEFAULTS, ...s, keys: freeKeys(s.keys) }; } catch { return { ...DEFAULTS, keys: { ...DEFAULT_KEYS } }; } }
/** First visit only: built-in laptop and phone graphics start on Low. A choice made in Settings always wins. */
export const savedSettings = () => { try { return !!localStorage.getItem(KEY); } catch { return false; } };
export const weakGpu = (name: string) => /swiftshader|llvmpipe|mali|adreno|powervr|intel(?!.*\barc\b)|radeon\(tm\) graphics|vega \d+ graphics/i.test(name);
export function saveSettings(s: Settings) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window: settings last for this visit only */ } }
export const keyName = (c: string) => c === 'Space' ? 'Space' : c.replace(/^Key|^Digit/, '').replace('ShiftLeft', 'Shift').replace('ShiftRight', 'R Shift').replace(/^Arrow/, '').replace('Numpad', 'Num ');
/** How finely this computer can draw a fight and still run smoothly. Found out while playing, remembered for next time. */
export const fightScale = (v?: number): number => { try { if (v !== undefined) localStorage.setItem('undercard.fightscale.v1', v.toFixed(3)); return +(localStorage.getItem('undercard.fightscale.v1') || .74); } catch { return v ?? .74; } };
const HEAVY = 'undercard.tooheavy.v1';
/** Remembers that the chosen graphics level was too much here, so the next visit starts smooth. Choosing a level again clears it. */
export const rememberHeavy = (v: boolean) => { try { v ? localStorage.setItem(HEAVY, '1') : localStorage.removeItem(HEAVY); } catch { /* private window */ } };
export const wasHeavy = () => { try { return localStorage.getItem(HEAVY) === '1'; } catch { return false; } };
