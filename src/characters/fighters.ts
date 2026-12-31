/** One place that says how every fighter looks: which model file, how it stands, and the colour of the light around it. Fighting values (health, moves, hitboxes) stay in roster.ts and are never read from here. */
import { BOSS, ROSTER } from './roster';
export const SHARED = ['idle', 'walk', 'punch', 'kick', 'block', 'hit', 'ko'] as const; export type Shared = (typeof SHARED)[number];
export interface FighterVisual { id: string; /** Path below the site's root. */ model: string; scale: number; /** Metres up (+) or down (-). */ yOffset: number; /** Radians about the vertical axis, for models that were exported facing another way. */ rotationOffset: number; /** Light around the body and the colour of its sparks. */ aura: number; /** Whose body is borrowed while this fighter's own file is missing. */ standIn: string }
const WOMEN = ['aya', 'seoyeon', 'camille', 'nadia', 'lin', 'star'];
/** Change one line here to correct a new model that is too small, floats, or looks the wrong way. */
const ADJUST: Record<string, Partial<Pick<FighterVisual, 'scale' | 'yOffset' | 'rotationOffset' | 'aura'>>> = { ahmed: { aura: 0xffb422 } };
export const FIGHTERS: Record<string, FighterVisual> = Object.fromEntries([...ROSTER, BOSS].map(f => [f.id, { id: f.id, model: `models/fighters/${f.id}.glb`, scale: 1, yOffset: 0, rotationOffset: 0, aura: f.glow, standIn: WOMEN.includes(f.id) ? 'aya' : 'zaryab', ...ADJUST[f.id] }]));
/** How far a head stands above an ordinary one, in metres. Cameras step back and look higher for them. */
export const TALL: Record<string, number> = { ahmed: .10, drakor: .20, titan: .32, magnar: .38, vorga: .62, iron: .50, rime: .26, beast: .34 };
export const visualOf = (id: string): FighterVisual => FIGHTERS[id] ?? FIGHTERS.zaryab;
/** Which shared clip stands in for a clip that a model does not bring itself. */
export function sharedFor(clip: string): Shared {
  if (/^(idle|crouch|taunt|victory|transform)$/.test(clip)) return 'idle'; if (/^(walk[FB]|run|jump|slip|lunge|hop)$/.test(clip)) return 'walk'; if (/^(lk|rk|low|airKick)$/.test(clip)) return 'kick'; if (/^block/.test(clip)) return 'block'; if (/^hit/.test(clip)) return 'hit'; if (/^(knock|getup|defeat)/.test(clip)) return 'ko'; return 'punch';
}
