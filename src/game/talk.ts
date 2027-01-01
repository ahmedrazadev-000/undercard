import * as T from 'three'; import type { Engine } from './engine'; import { useUI } from './store'; import { afterLines, chapter, fightOf, OPENING, sides, voiceFile, type Line, type Mood, type Tale } from './story'; import { arenaById } from '../arenas'; import type { MusicState } from '../audio/audio';
/** What the screen shows of a scene: the card at the start, the words, and whether it is over. */
export interface Beat { card?: { kind: string; title: string; why: string; stake: string; place: string }; line?: Line; art?: string; over?: boolean }
type Stage = 'face' | 'after' | 'solo' | 'place';
const FACE: Record<Mood, 'stern' | 'angry' | 'roar' | 'sad' | 'soft'> = { calm: 'stern', angry: 'angry', roar: 'roar', sad: 'sad', smile: 'soft' };
const ease = T.MathUtils.smootherstep, UP = new T.Vector3(0, 1, 0);
/**
 * Plays the conversations: two fighters on the real stage, their real models, faces and voices, and a camera that is cut like a film.
 * Every scene in the story is a list of lines from the script; nothing here knows any particular fight.
 */
export class Talk {
  beats: Beat[] = []; i = -1; t = 0; d = 0; stage: Stage = 'face'; tone = 'plain'; set = ''; /** Extra turn of the camera, in radians. */ roll = 0; fov = 36; cut = true;
  private done: (() => void) | null = null; private low = [1, 1]; private lean = [0, 0]; private shot = 0; private clock = 0; private winner: 0 | 1 = 0; private nod = 0; private last: 0 | 1 = 0;
  constructor(private e: Engine) { }
  get on() { return !!this.done; }
  private slot(w: string): 0 | 1 | 2 { return w === 'narrator' ? 2 : w === this.e.av[0].def.id ? 0 : w === this.e.av[1].def.id ? 1 : 2; }
  play(o: { stage: Stage; beats: Beat[]; set: string; tone?: string; music?: MusicState; winner?: 0 | 1 }, done: () => void) {
    this.beats = o.beats; this.stage = o.stage; this.set = o.set; this.tone = o.tone ?? 'plain'; this.winner = o.winner ?? 0; this.i = -1; this.clock = 0; this.low = o.stage === 'after' ? [.5, .5] : [1, 1]; this.lean = [0, 0]; this.last = 0; this.done = done; this.e.audio.silence(); if (o.music) { this.e.audio.music(o.music); if (o.music === 'rival' || o.music === 'final') this.e.audio.layer(0, 0, .1); } this.next();
  }
  stop() { this.done = null; this.beats = []; this.roll = 0; useUI.getState().set({ beat: null }); }
  /** The next line, or the end of the scene. */
  next() {
    if (!this.done) return; this.i++; this.t = 0; const b = this.beats[this.i], au = this.e.audio, ui = useUI.getState(); if (!b) { const f = this.done; this.done = null; this.roll = 0; f(); return; }
    au.silence(); ui.set({ beat: b }); this.cut = true; this.nod = .5;
    if (!b.line) { this.d = b.card ? 2.6 + (b.card.why.length + b.card.stake.length) * .026 : 2; if (b.card) { au.sfx('slam', { gain: .55 }); au.sfx('quake', { gain: .25, delay: .05 }); } return; }
    const L = b.line, s = this.slot(L.w), left = this.beats.length - this.i; if (s < 2) this.last = s as 0 | 1; const sec = au.clip(s, this.set, L.v, L.w, L.t, 8, s === 0 ? -.35 : s === 1 ? .35 : 0, this.i ? .18 : .5);
    this.d = (sec || 1.1 + L.t.length * .055) + (L.m === 'sad' ? .7 : L.m === 'roar' ? .3 : .42); this.shot = this.pickShot(L, s);
    // The music climbs with the argument.
    if (this.stage === 'face' && (this.tone === 'rivalry' || this.tone === 'final')) au.layer(left <= 3 ? 1 : left <= 5 ? .5 : 0, left <= 1 ? .7 : 0, 1.2);
    if (s < 2) { const me = this.e.av[s as 0 | 1], you = this.e.av[1 - s]; if (L.m === 'roar') { you.recoil(0, .3, .28, true); this.e.flare[s as 0 | 1] = 1.2; au.sfx('whooshHeavy', { gain: .25 }); } if (L.m === 'angry') this.e.flare[s as 0 | 1] = .5; me.face.play(L.m === 'roar' ? 'roar' : L.m === 'smile' ? 'smirk' : 'stern', L.m === 'roar' ? 1.1 : .5, 3); }
  }
  skip() { if (!this.done) return; this.i = this.beats.length; this.e.audio.silence(); this.next(); }
  /** 0 over the shoulder, 1 close, 2 from below, 3 both in profile, 4 wide. */
  private pickShot(L: Line, s: number) { if (s === 2) return this.stage === 'solo' ? 1 : 4; if (this.stage === 'solo') return this.i % 2 ? 1 : 2; const last = this.i === this.beats.length - 1, hot = this.tone === 'rivalry' || this.tone === 'final'; if (last && this.stage === 'face') return hot ? 3 : 0; if (L.m === 'roar') return 2; if (L.m === 'angry') return hot ? (this.i % 2 ? 1 : 2) : this.i % 2 ? 0 : 1; if (L.m === 'sad') return 1; return this.i % 3 === 2 ? 3 : this.i % 2 ? 0 : 1; }
  update(dt: number) {
    const e = this.e, ui = useUI.getState(); this.clock += dt; if (!this.done && !ui.beat) return; if (this.done) { this.t += dt; if (this.t > this.d) this.next(); }
    e.arena.hype = Math.min(e.arena.hype, this.stage === 'after' && this.clock < 3 ? .8 : .08); const b = ui.beat, L = b?.line, s = L ? this.slot(L.w) : 2, A = e.av, wide = [0, 1].map(i => A[i].def.body ?? .45), hot = this.tone === 'rivalry' ? .16 : this.tone === 'final' ? .24 : this.tone === 'friendly' ? .50 : .38, half = hot + (wide[0] + wide[1]) / 2, solo = this.stage === 'solo', bare = this.stage === 'place';
    A.forEach((a, i) => {
      const me = i === s, m = L?.m ?? 'calm', out = this.stage === 'after' && i !== this.winner, sd = i ? 1 : -1; a.root.visible = !bare && !(solo && i); if (!a.root.visible) return;
      const want = out ? .9 : me ? (m === 'roar' ? .25 : m === 'angry' ? .62 : 1) : L?.m === 'roar' || (!L && this.tone !== 'friendly') ? .6 : .92; this.low[i] += (want - this.low[i]) * Math.min(1, dt * 4.5); const push = me && !solo ? (m === 'roar' ? .15 : m === 'angry' ? .09 : m === 'sad' ? -.05 : .02) : s < 2 && !solo && L?.m === 'roar' ? -.05 : 0; this.lean[i] += (push - this.lean[i]) * Math.min(1, dt * 5);
      a.exhaustion += ((this.stage === 'after' ? (out ? 1 : .6) : 0) - a.exhaustion) * Math.min(1, dt * (this.stage === 'after' ? 6 : 2)); a.menace = me ? (m === 'sad' || m === 'smile' ? .15 : m === 'calm' ? .45 : 1) : .55;
      a.face.mood = me ? FACE[m] : out ? (this.clock < 2.4 ? 'ko' : 'sad') : L && s < 2 ? (L.m === 'roar' ? 'angry' : L.m === 'sad' && this.tone === 'friendly' ? 'sad' : L.m === 'smile' && this.tone === 'friendly' ? 'soft' : 'stern') : this.tone === 'friendly' ? 'soft' : 'stern';
      a.root.position.set(solo ? 0 : sd * (half + (out ? .45 : 0) - this.lean[i] + .008 * Math.sin(this.clock * .9 + i * 2)), 0, 0); const yaw = solo ? .22 : -sd * 1.36;
      // The one who lost starts on the floor and gets up to answer.
      const up = this.clock - 2.0; if (out && up < 74 / 60) { up < 0 ? a.show(dt, 'knockdown', 57, yaw, this.clock < .1 ? 0 : 6) : a.show(dt, 'getup', up * 60, yaw, 6); return; }
      a.show(dt, 'idle', this.clock * 46 + i * 30, yaw, this.clock < .1 ? 0 : 16); a.rest(this.low[i]); if (me && (this.nod -= dt) < 0) { this.nod = .5 + Math.random() * .9; a.recoil((Math.random() - .5) * .8, -.6, m === 'roar' ? .16 : m === 'angry' ? .12 : .06, true); }
    });
    if (!bare) { const H = A.map(a => a.bonePos('Head')); if (solo) A[0].stare(e.cam.position, .8); else A.forEach((a, i) => { if (this.stage === 'after' && i !== this.winner && this.clock < 3.3) return; const to = H[1 - i].clone(); if (this.stage === 'after' && i === this.winner && this.clock < 3) to.y = Math.max(.3, to.y); if (i === s && L?.m === 'sad' && Math.sin(this.t * 1.1 + 2.4) > .2) to.y -= .55; a.stare(to); }); }
    e.flare = e.flare.map(f => Math.max(0, f - dt)); e.show = bare ? [0, 0] : [0, 1].map(i => (solo && i ? 0 : (this.tone === 'friendly' ? .16 : .32) + e.flare[i] * .8));
  }
  /** Writes where the camera looks and stands. */
  camera(L: T.Vector3, P: T.Vector3, wide: number) {
    const A = this.e.av, u = Math.min(1, this.t / Math.max(1, this.d)), b = useUI.getState().beat, fit = Math.max(1, 1.5 / wide), snap = this.cut; this.cut = false; this.roll = 0; this.fov = 36;
    if (this.stage === 'place') { /* painted pictures cover the stage */ const n = this.i, a = (n % 2 ? -1 : 1) * (.5 - u * .22) + n * .9; L.set(0, 1.5 + u * .5, 0); P.set(Math.sin(a) * 6.6, 1.1 + u * 1.5, Math.cos(a) * 6.6); this.fov = 48; return { snap, sharp: 6 }; }
    if (this.stage === 'solo') { const h = A[0].bonePos('Head'), c = this.shot === 1; L.copy(h).setY(h.y - (c ? -.02 : .20)); L.x += wide > 1.2 ? -.18 : 0; P.set((this.i % 2 ? -.5 : .55) + u * .14, h.y - (c ? .02 : .5), (c ? 1.55 : 2.4) * fit - u * .12); this.fov = c ? 32 : 36; return { snap, sharp: 6 }; }
    const i = (b?.line && this.slot(b.line.w) < 2 ? this.slot(b.line.w) : this.last) as 0 | 1, me = A[i].bonePos('Head'), you = A[1 - i].bonePos('Head'), fw = you.clone().sub(me).setY(0), gap = Math.max(.5, fw.length()); fw.normalize(); const side = new T.Vector3().crossVectors(fw, UP).multiplyScalar(i ? -1 : 1), drift = (u - .5) * .10, mid = me.clone().add(you).multiplyScalar(.5);
    const shot = !b?.line ? 4 : this.stage === 'after' && this.clock < 3.4 ? 4 : this.shot, hot = this.tone === 'final' || this.tone === 'rivalry';
    if (shot === 4) { const k = b?.card ? u : .5 + u * .5; L.copy(mid).setY(this.stage === 'after' ? .86 : 1.02 + k * .22); const an = (.42 - k * .42) * (this.i % 2 ? -1 : 1); P.set(Math.sin(an), 0, Math.cos(an)).multiplyScalar((3.5 - k * .85) * fit).add(mid.clone().setY(0)); P.y = this.stage === 'after' ? .62 : .95 + k * .25; this.fov = 36; return { snap, sharp: 6 }; }
    if (shot === 3) { L.copy(mid).setY(mid.y - .07); P.copy(mid).addScaledVector(new T.Vector3(0, 0, 1), (1.55 + gap * .5 - ease(u, 0, 1) * .28) * fit); P.y = mid.y - .10; this.fov = 32; if (hot) this.roll = (i ? 1 : -1) * .035; return { snap, sharp: 6 }; }
    // Cameras for one speaker stay on the audience's side of the line between the two, so nobody seems to change places.
    const over = shot === 0, low = shot === 2, z = side.z >= 0 ? 1 : -1; L.copy(me).setY(me.y - (over ? .02 : low ? .0 : .015)).addScaledVector(side, z * -.02); if (over) L.addScaledVector(side, z * .10);
    P.copy(me).addScaledVector(fw, over ? gap + .62 : low ? .98 : 1.02 - u * .10).addScaledVector(side, z * (over ? .50 + drift : (low ? .62 : .66) + drift)); P.y = me.y + (over ? .07 : low ? -.36 : -.02); if (fit > 1) P.sub(L).multiplyScalar(Math.min(1.5, fit)).add(L); this.fov = over ? 33 : low ? 40 : 34; if (hot && low) this.roll = (i ? -1 : 1) * .06; return { snap, sharp: 7 };
  }

  // ---------- during the fight ----------
  private mid: Line[] = []; private cur: { L: Line; rec?: { cut?: boolean } } | null = null; private wait = 0; private since = 0;
  arm(lines: Line[], set: string) { this.mid = [...lines]; this.cur = null; this.set = set; this.wait = 0; this.since = 0; }
  /** Old business comes up while they fight, but only in a quiet moment, never over another voice and never from someone being hit. */
  chatter(dt: number) {
    /* a power or the bell broke in on somebody: they say it again when it is quiet */ if (this.cur && this.e.sim?.phase === 'fight' && !this.e.audio.speaking) { if (this.cur.rec?.cut) this.mid.unshift(this.cur.L); this.cur = null; }
    const s = this.e.sim, L = this.mid[0]; if (!s || !L || s.phase !== 'fight') return; this.since += dt; const p = L.w === s.defs[0].id ? 0 : 1, first = this.mid.length > 1, hurt = Math.min(s.a[0].hp / s.defs[0].health, s.a[1].hp / s.defs[1].health), now = first ? (this.since > 5 && hurt < .72) || this.since > 22 : true; this.wait = now && !this.e.audio.speaking ? this.wait + dt : 0;
    if (this.wait < (first ? .15 : .45) || ['hitstun', 'down', 'ko', 'air', 'thrown', 'frozen'].includes(s.a[p].st) || s.a[p].hp <= 0) return; this.mid.shift(); this.wait = 0; const sec = this.e.audio.clip(p, this.set, L.v, L.w, L.t, 6, p ? .3 : -.3, 0); this.cur = sec ? { L, rec: this.e.audio.spoken[this.e.audio.spoken.length - 1] } : null;
  }
}
/** The lines of each part of a tale, ready to play. */
export const scenes = {
  opening: (): Beat[] => OPENING.map(o => ({ art: o.art, line: { w: 'narrator', m: 'calm', t: o.t, v: o.v } })),
  open: (t: Tale): Beat[] => chapter(t.ch).open.map(line => ({ line })),
  pre: (t: Tale, kind: string): Beat[] => { const f = fightOf(t); return [{ card: { kind, title: f.title, why: f.why, stake: f.stake, place: arenaById(f.place).name } }, ...f.pre.map(line => ({ line }))]; },
  post: (t: Tale): Beat[] => [{}, ...afterLines(t).map(line => ({ line }))],
  end: (t: Tale): Beat[] => chapter(t.ch).end!.beats.map(line => ({ line })),
};
export const voiceOf = voiceFile, sidesOf = sides;
