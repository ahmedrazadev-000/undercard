import { GIANTS } from '../characters/roster3'; import { BOSS, ROSTER } from '../characters/roster'; import type { Move } from '../combat/types'; import { bossLevel, ladder, type AiLevel } from '../ai/ai';
/** One climb: nine invited fighters, then the one who was not on the card. */
export interface Run { /** Told as a story, with a prologue. */ story?: boolean; me: string; order: string[]; i: number; level: number; retries: number }
export interface ArcadeSave { run: Run | null; cleared: string[]; bossSeen: boolean; bossBeaten: boolean }
const KEY = 'undercard.arcade.v1', EMPTY: ArcadeSave = { run: null, cleared: [], bossSeen: false, bossBeaten: false };
export const loadArcade = (): ArcadeSave => { try { const s: ArcadeSave = { ...EMPTY, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; /* A climb saved while Ahmed Raza could still be played is let go. */ return s.run?.me === BOSS.id ? { ...s, run: null } : s; } catch { return { ...EMPTY }; } };
export const saveArcade = (s: ArcadeSave) => { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window: the climb lasts for this visit */ } };
export const RIVAL: Record<string, string> = { zaryab: 'aya', aya: 'zaryab', dorian: 'matteo', matteo: 'dorian', seoyeon: 'vikram', vikram: 'seoyeon', nadia: 'camille', camille: 'nadia', thiago: 'lin', lin: 'thiago', titan: 'magnar', magnar: 'titan', vorga: 'drakor', drakor: 'vorga', volt: 'iron', iron: 'volt', star: 'beast', beast: 'star', rime: 'volt', ahmed: 'zaryab' };
export const HOME: Record<string, string> = { zaryab: 'lahore', aya: 'snow', nadia: 'desert', lin: 'forest', thiago: 'beach', dorian: 'newyork', seoyeon: 'snow', camille: 'newyork', vikram: 'volcano', matteo: 'forest', titan: 'newyork', vorga: 'snow', drakor: 'desert', magnar: 'volcano', volt: 'lahore', iron: 'volcano', star: 'beach', rime: 'snow', beast: 'forest', ahmed: 'final' };
/** Nine of the others, in a fresh order each time, and two of the four giants always among them. Your rival waits at the end. */
export function newRun(me: string, level: number, rnd = Math.random): Run { const rival = RIVAL[me], rest = ROSTER.map(f => f.id).filter(id => id !== me && id !== rival); for (let i = rest.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [rest[i], rest[j]] = [rest[j], rest[i]]; } const big = rest.filter(x => GIANTS.includes(x)).slice(0, GIANTS.includes(rival) ? 1 : 2), nine = rest.filter(x => !GIANTS.includes(x)).slice(0, 8 - big.length); big.forEach(x => nine.splice(3 + Math.floor(rnd() * (nine.length - 2)), 0, x)); rest.length = 0; rest.push(...nine); if (rival !== me) rest.push(rival); return { me, order: [...rest, BOSS.id], i: 0, level, retries: 0 }; }
export const foe = (r: Run) => r.order[r.i];
export const isBoss = (r: Run) => r.i === r.order.length - 1;
/** Every fight is a step harder than the last one. */
export const levelNow = (r: Run): AiLevel => isBoss(r) ? bossLevel(r.level) : ladder(r.level, r.i);
export const arenaNow = (r: Run) => HOME[foe(r)];
/** The boss may use one power from each fighter you beat on the way up. */
export const borrowed = (r: Run): Move[] => ROSTER.filter(f => r.order.slice(0, r.i).includes(f.id)).flatMap(f => [f.moves.special2, f.moves.special1].filter(m => m.spawn).slice(0, 1));
export const ENDING: Record<string, string> = {
  zaryab: 'The line under Lahore goes quiet, and for the first time in a year the roof is dark. Zaryab lights it himself. On Friday his class finds a new name on the attendance sheet, in his brother\u2019s handwriting.',
  aya: 'She sends the drawings to every newspaper in Japan, with her family name on the first page. Then she walks home the long way. It snows behind her, and nowhere else.',
  dorian: 'The commission offers his licence back. Dorian reads the letter to the kids in the basement, folds it into a paper boat, and rings the bell for round one.',
  seoyeon: 'The national team asks her to come back. She answers eleven seconds before the message arrives. The answer is no.',
  matteo: 'The surgery takes nine hours. Matteo waits on the hospital roof, where nobody asks about the mask. When his daughter wakes he comes in through the window, because she asked him to.',
  camille: 'The artefact goes back to Saqqara in a plain box with no return address. Under the lid is a card. It says only: borrowed.',
  vikram: 'He takes the arm off in the workshop and finds he can still feel it. He writes one letter, to a test pilot in Seoul. It takes him four days and it is two words long.',
  titan: 'The last order is complete. It stands in the empty hall for nine days. On the tenth it picks up a broom.',
  vorga: 'He climbs for a month. At the top there is a nest, and in it one egg, still warm. He sits down very carefully.',
  drakor: 'They bring him another crown. He looks at it for a long time, and goes home to see whether anything will grow there.',
  magnar: 'He lies down where the mountain used to be and pulls the ground over himself. By spring there are goats on his back.',
  volt: 'He runs home the long way round, across three countries, and is back before the kettle boils. His mother asks where he has been. He says: nowhere, and for once it takes him a while.',
  iron: 'He melts the coat down and casts a bell. It is a poor bell, and it can be heard on both sides of the mountain.',
  star: 'She puts the star back in the pond at Ayutthaya. The girls at the temple gym say the water is warm now, and that it hits back.',
  rime: 'He knocks again. This time somebody opens the door, looks at him for a long while, and puts a second plate on the table.',
  beast: 'The loggers do not come back. In spring there are footprints by the river: one set of paws, and beside them, for a few steps, one set of feet.',
  thiago: 'The hat is full before the first song ends. Thiago buys the whole street dinner and dances until the wind asks him to stop.',
  lin: 'There are eleven students in the yard this spring. Lin tells them to start by sweeping it. The pebbles have agreed to fall down again.',
  nadia: 'She puts the last case back in its place, turns off the lamp, and listens. For once the sand has nothing to report.',
  ahmed: 'Nobody has ever stood where you are standing. The board still reads zero in the only column that matters. The card is empty. Write the next name yourself.',
};
