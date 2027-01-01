/** What a blow sounds like and what the one who takes it says: by the limb, by where it lands, by how hard it is, and by what that body is made of. */
export type Made = 'flesh' | 'metal' | 'stone' | 'hide';
const MADE: Record<string, Made> = { titan: 'metal', iron: 'metal', vikram: 'metal', magnar: 'stone', rime: 'stone', vorga: 'hide', beast: 'hide', drakor: 'hide' };
/** How big the bell is: a large body answers lower, a slight one higher. */
const SIZE: Record<string, number> = { ahmed: .84, magnar: .80, vorga: .84, iron: .86, drakor: .88, titan: .90, beast: .90, dorian: .93, zaryab: .97, vikram: .97, nadia: 1.0, star: 1.02, thiago: 1.03, lin: 1.04, camille: 1.05, aya: 1.07, seoyeon: 1.08, volt: 1.04 };
export const made = (id: string): Made => MADE[id] ?? 'flesh';
export interface Blow { kick: boolean; heavy: boolean; counter: boolean; /** Height of the contact, in metres. */ y: number; dmg: number; combo: number; id: string }
export interface Voice { n: string; gain: number; rate: number }
/** One blow, in one or two layers: flesh always, and plate, rock or fur over it where there is any. */
export function blow(b: Blow): Voice[] {
  const high = b.y > 1.28, low = b.y < .75, w = b.heavy ? 'Heavy' : 'Light', n = b.counter ? 'counter' : b.kick ? 'kick' + w : high ? 'head' + w : low || b.y > 1.12 ? 'punch' + w : 'body' + w, size = SIZE[b.id] ?? 1, force = Math.min(1, b.dmg / 160), m = made(b.id);
  const rate = size * (1.05 - force * .12) * (1 - Math.min(.06, b.combo * .01)), gain = (.82 + force * .34) * (1 + Math.min(.12, b.combo * .03)); if (m === 'flesh') return [{ n, gain, rate }];
  return [{ n, gain: gain * .62, rate }, { n: m === 'metal' ? 'hitMetal' : m === 'stone' ? 'hitStone' : 'hitHide', gain: gain * (b.heavy ? 1.15 : .85), rate: size * (b.heavy ? .92 : 1.08) }];
}
export const guard = (id: string, heavy: boolean): Voice[] => { const m = made(id), size = SIZE[id] ?? 1; return m === 'metal' || m === 'stone' ? [{ n: heavy ? 'blockHeavy' : 'block', gain: .7, rate: size }, { n: m === 'metal' ? 'blockMetal' : 'blockStone', gain: heavy ? 1.2 : .9, rate: size * (heavy ? .9 : 1.04) }] : [{ n: heavy ? 'blockHeavy' : 'block', gain: 1, rate: size }]; };
const SHOCK = new Set(['bolt', 'volt', 'plasma', 'gold']), BURN = new Set(['fire', 'lava']), COLD = new Set(['ice', 'rime']);
/** Which cry fits. Fighters without a cry of their own for it fall back to a plainer one (see audio.ts). `power` is set when it was a power and not a limb. */
export function cry(power: string | null, heavy: boolean, strength: number, kick: boolean, y: number, thrown: boolean): string {
  if (thrown) return 'thrown'; if (power) return SHOCK.has(power) ? 'shock' : BURN.has(power) ? 'burn' : COLD.has(power) ? 'freeze' : 'blast'; if (heavy || strength >= 100) return 'hurtHeavy'; if (strength >= 58) return y < 1.28 && y > .75 && kick ? 'hurtBody' : 'hurt'; return 'hurtLight';
}
