import * as T from 'three'; import type { GLTF } from 'three/addons/loaders/GLTFLoader.js'; import { visualOf, sharedFor, type Shared } from '../characters/fighters'; import type { Tracks } from '../combat/types';
/** The .glb files that are really there, listed when the site is built (vite.config.ts). Asking for a file that does not exist would only fill the console with errors. */
declare const __MODELS__: string[]; const HAVE = new Set(typeof __MODELS__ === 'undefined' ? [] : __MODELS__);
type Read = (path: string) => Promise<ArrayBuffer>; type Parse = (b: ArrayBuffer) => Promise<GLTF>;
/** A model can be used when it has a skinned body on the skeleton that the fighters, the hit reactions and the sparks all rely on. */
export const usable = (g: GLTF) => { let skin = false; g.scene.traverse(o => { if ((o as T.SkinnedMesh).isSkinnedMesh) skin = true; }); return skin && !!g.scene.getObjectByName('Bip01') && !!g.scene.getObjectByName('Bip01_Head'); };
/** Gives a model every clip its fighter's moves ask for. A model's own clips always win: the hitboxes were measured on them. Only a missing one is filled from the seven shared clips. */
export function complete(own: T.AnimationClip[], want: string[], shared: Partial<Record<Shared, T.AnimationClip>>): T.AnimationClip[] {
  const have = new Set(own.map(c => c.name)), out = own.slice(); for (const n of want) { if (have.has(n)) continue; const s = shared[sharedFor(n)] ?? own.find(c => c.name === 'idle') ?? own[0]; if (!s) continue; const c = s.clone(); c.name = n; out.push(c); have.add(n); } return out;
}
export class CharacterVisualLoader {
  private clips: Partial<Record<Shared, Promise<T.AnimationClip | null>>> = {}; /** Fighters shown with a borrowed body. */ borrowed: string[] = [];
  constructor(private read: Read, private parse: Parse, private warn: (path: string) => void, private have: Set<string> = HAVE) { }
  there(path: string) { return this.have.has(path); }
  private file(path: string) { return this.read(path).then(this.parse); }
  private shared(n: Shared) { return this.clips[n] ??= !this.have.has(`models/animations/${n}.glb`) ? Promise.resolve(null) : this.file(`models/animations/${n}.glb`).then(g => g.animations[0] ?? null).catch(() => { this.warn(`models/animations/${n}.glb`); return null; }); }
  /** The fighter's own model if there is one, otherwise a borrowed body, so a match can always be played. `tracks` is the fighter's own move data and stays in charge of every hit. */
  async load(id: string, tracks: Promise<Tracks>): Promise<GLTF> {
    const v = visualOf(id); let g: GLTF | null = null; if (this.have.has(v.model)) { g = await this.file(v.model); if (!usable(g)) { this.warn(`${v.model} (its skeleton does not match)`); g = null; } } else this.warn(v.model);
    if (!g) { const s = visualOf(v.standIn); if (v.standIn === id || !this.have.has(s.model)) throw new Error(`No model for ${id}`); g = await this.file(s.model); this.borrowed.push(id); }
    const want = Object.keys((await tracks).clips), names = new Set(g.animations.map(c => c.name)), miss = [...new Set(want.filter(n => !names.has(n)).map(sharedFor))]; if (miss.length) { const got = await Promise.all(miss.map(n => this.shared(n))), m: Partial<Record<Shared, T.AnimationClip>> = {}; miss.forEach((n, i) => { if (got[i]) m[n] = got[i]!; }); g.animations = complete(g.animations, want, m); } return g;
  }
}
