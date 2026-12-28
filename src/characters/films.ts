import type { FilmPlan } from '../combat/types';
/** Ultimates played out in full: seconds they last, health they take, and when each blow of them lands. The fight itself reads only this; what is seen is in game/films.ts. */
const film = (sec: number, damage: number, ...beats: [number, number][]): FilmPlan => ({ len: Math.round(sec * 60), damage, beats: beats.map(([t, k]) => [Math.round(t * 60), k]) });
export const FILMS: Record<string, FilmPlan> = {
  zaryab: film(17.4, 292, [7.3, .22], [8.7, .08], [9.3, .08], [9.9, .10], [11.75, .16], [13.45, .36]),
  aya: film(17.2, 288, [7.5, .16], [9.6, .10], [12.9, .18], [14.0, .56]),
  dorian: film(17.8, 288, [5.6, .04], [6.0, .04], [6.4, .04], [6.8, .05], [7.2, .05], [8.6, .06], [9.0, .06], [9.4, .06], [9.8, .06], [10.2, .06], [11.5, .10], [13.7, .38]),
  seoyeon: film(16.6, 285, [6.4, .12], [7.0, .12], [7.6, .12], [9.5, .16], [12.8, .48]),
  matteo: film(18.2, 290, [6.3, .06], [7.2, .06], [8.0, .07], [8.7, .07], [9.3, .08], [14.4, .66]),
  camille: film(17.0, 286, [6.6, .10], [7.7, .10], [8.7, .12], [9.6, .14], [13.2, .54]),
  vikram: film(17.4, 290, [6.9, .12], [8.6, .16], [12.6, .72]),
  thiago: film(16.8, 288, [6.2, .10], [7.0, .10], [7.8, .12], [9.0, .14], [12.9, .54]),
  lin: film(17.0, 288, [6.8, .14], [9.2, .12], [12.7, .74]),
  nadia: film(17.2, 290, [6.8, .12], [8.2, .10], [9.4, .12], [13.1, .66]),
  ahmed: film(18.6, 300, [6.6, .14], [7.6, .08], [8.2, .08], [11.2, .14], [14.0, .56]),
};
