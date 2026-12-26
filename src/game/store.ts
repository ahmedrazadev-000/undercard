import { create } from 'zustand'; import { loadSettings, saveSettings, type Settings } from './settings';
export type Screen = 'loading' | 'error' | 'title' | 'menu' | 'select' | 'roster' | 'settings' | 'howto' | 'fight' | 'result';
export type Mode = 'fight' | 'training' | 'watch';
export interface Result { won: boolean; winner: string; loser: string; rounds: [number, number]; maxCombo: number; damage: number }
interface UI { screen: Screen; back: Screen; paused: boolean; mode: Mode; p1: string; p2: string; arena: string; level: number; progress: number; label: string; error: string; warnings: string[]; result: Result | null; settings: Settings; dummy: 'stand' | 'block' | 'fight'; set: (p: Partial<UI>) => void; config: (p: Partial<Settings>) => void }
export const useUI = create<UI>((set, get) => ({ screen: 'loading', back: 'menu', paused: false, mode: 'fight', p1: 'zaryab', p2: 'aya', arena: 'lahore', level: 1, progress: 0, label: '', error: '', warnings: [], result: null, settings: loadSettings(), dummy: 'stand', set: p => set(p), config: p => { const s = { ...get().settings, ...p }; saveSettings(s); set({ settings: s }); } }));
