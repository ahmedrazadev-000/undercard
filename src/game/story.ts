import DATA from '../story/story.json'; import { arenaById } from '../arenas'; import { bossLevel, ladder, type AiLevel } from '../ai/ai';
/** Story Mode: the script is written in src/story/*.txt and checked and compiled by tools/story_build.py. */
export type Mood = 'calm' | 'angry' | 'roar' | 'sad' | 'smile';
export interface Line { w: string; m: Mood; t: string; /** Which recording of the chapter this is. */ v: number }
export interface Fight { id: string; a: string; b: string; place: string; kind: 'main' | 'ep' | 'rival' | 'special'; tone: 'rivalry' | 'final' | 'friendly' | 'plain'; title: string; why: string; stake: string; pre: Line[]; mid: Line[]; win: Line[]; winb: Line[]; lost: Line[]; then: string | null }
export interface Chapter { id: string; who: string | null; title: string; open: Line[]; fights: Fight[]; end: { place: string; cast: string[]; beats: Line[] } | null }
const D = DATA as unknown as { opening: { art: string; t: string; v: number }[]; bonds: { a: string; b: string; kind: string; t: string }[]; files: Record<string, { past: string; wants: string; fears: string; why: string; goal: string }>; chapters: Chapter[] };
export const OPENING = D.opening, BONDS = D.bonds, FILES = D.files, CHAPTERS: Chapter[] = D.chapters.map(c => ({ ...c, open: c.open ?? [], end: c.end ?? null }));
export const chapter = (id: string) => CHAPTERS.find(c => c.id === id)!;
export const MAIN = chapter('main'), EPISODES = CHAPTERS.filter(c => c.id.startsWith('ep_')), CLASHES = chapter('rivals');
export const bondOf = (x: string, y: string) => BONDS.find(b => (b.a === x && b.b === y) || (b.a === y && b.b === x));
/** Where the player is in the story right now. `side` 1 means they play the second fighter of a rivalry. */
export interface Tale { ch: string; i: number; side: 0 | 1; phase: 'opening' | 'open' | 'pre' | 'post' | 'end'; won?: boolean; losses: number }
export interface StorySave { seen: boolean; /** Fights won, and rivalries by the side that won them. */ done: Record<string, number>; ends: string[]; last: string | null }
const KEY = 'undercard.story.v1', EMPTY: StorySave = { seen: false, done: {}, ends: [], last: null };
export const loadStory = (): StorySave => { try { return { ...EMPTY, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; } catch { return { ...EMPTY }; } };
export const saveStory = (s: StorySave) => { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window: it lasts for this visit */ } };
/** The first fight of a chapter that has not been won, or its length when all are. */
export const reached = (c: Chapter, s: StorySave) => { const i = c.fights.findIndex(f => !s.done[f.id]); return i < 0 ? c.fights.length : i; };
export const mainDone = (s: StorySave) => reached(MAIN, s) >= MAIN.fights.length;
/** Ahmed's own story, and the fight against him as a rival, would give the ending away. */
export const chapterOpen = (c: Chapter, s: StorySave) => c.who !== 'ahmed' || mainDone(s);
export const fightOpen = (c: Chapter, i: number, s: StorySave) => c.id === 'rivals' ? !(c.fights[i].a === 'ahmed' || c.fights[i].b === 'ahmed') || mainDone(s) : chapterOpen(c, s) && i <= reached(c, s);
export const fightOf = (t: Tale) => chapter(t.ch).fights[t.i];
/** Ahmed Raza belongs to the computer in every story, his own included: whoever stands across from him is the one who is played. */
export const sides = (t: Tale): [string, string] => { const f = fightOf(t); return f.a !== 'ahmed' && (f.b === 'ahmed' || !t.side) ? [f.a, f.b] : [f.b, f.a]; };
export const canSwap = (f: Fight) => f.a !== 'ahmed' && f.b !== 'ahmed';
export const isLastStand = (t: Tale) => fightOf(t).tone === 'final' && sides(t)[1] === 'ahmed';
/** The road gets steeper with every fight, and a little easier after every loss, so nobody is locked out of the ending. */
export const storyLevel = (t: Tale, difficulty: number): AiLevel => { if (isLastStand(t)) return bossLevel(Math.max(0, difficulty - t.losses)); const step = t.ch === 'main' ? t.i * .8 : t.ch === 'rivals' ? 5 : 1.5 + t.i * 1.8; return ladder(Math.min(3, difficulty), Math.max(0, step - t.losses * 1.2)); };
/** What is said after the bell, from the side of whoever won. */
export const afterLines = (t: Tale): Line[] => { const f = fightOf(t), first = (sides(t)[0] === f.a) === !!t.won; return first ? f.win : f.winb.length ? f.winb : f.lost; };
export const placeName = (id: string) => arenaById(id).name;
export const KIND = { main: 'Main Story', ep: 'Character Episode', rival: 'Rivalry Battle', special: 'Special Encounter' } as const;
/** Every recording a chapter needs is one file. */
export const voiceFile = (ch: string) => `story_${ch}`;
