import type { Assets } from '../assets/loader'; import type { Settings } from '../game/settings'; import LINES from '../characters/lines.json';
/** Six channels. Powers and menu clicks follow the effects slider but are mixed on their own. */
export type Bus = 'music' | 'voice' | 'sfx' | 'amb' | 'power' | 'ui'; type Slice = [number, number];
interface Track { src: AudioBufferSourceNode; gain: GainNode; vol: number }
export type MusicState = 'lobby' | 'select' | 'lineup' | 'battle' | 'ny' | 'rival' | 'final' | 'victory' | 'defeat' | 'bosswin' | 'none';
const FIGHT = new Set(['battle', 'ny', 'rival', 'final']), ONCE = new Set(['victory', 'defeat', 'bosswin']), LAYERS = ['drums', 'melody', 'critical'] as const;
/** Every file a piece of music needs. */
export const filesOf = (s: string) => FIGHT.has(s) ? LAYERS.map(l => `${s}_${l}`) : s === 'none' ? [] : [s];
/** Wordless sounds. They belong to the body, not to the conversation, so they never wait and never lower the music. */
const CRY = new Set(['attack', 'heavy', 'hurtLight', 'hurt', 'hurtHeavy', 'hurtSpecial', 'down', 'rise', 'block', 'fall']), ELSE: Record<string, string> = { hurtLight: 'hurt', hurtSpecial: 'hurtHeavy', down: 'hurt' };
interface Speech { slot: 0 | 1 | 2; who: string; ev: string; prio: number; pan: number; from: number; to: number; src: AudioBufferSourceNode; gain: GainNode }
interface Waiting { slot: 0 | 1 | 2; who: string; ev: string; prio: number; pan: number; until: number }
const LEVEL: Record<Bus, number> = { music: .60, voice: 1.12, sfx: .95, amb: .5, power: .82, ui: .8 };
/** What the other channels fall to while someone speaks. The more the line matters, the more room it gets. */
const room = (prio: number): Partial<Record<Bus, number>> => prio >= 8 ? { music: .26, amb: .30, sfx: .50, power: .45 } : prio >= 5 ? { music: .38, amb: .45, sfx: .80, power: .75 } : { music: .55, amb: .7 };
export class GameAudio {
  ctx: AudioContext | null = null; ready = false; /** What played, newest last. */ log: { t: number; n: string }[] = []; /** Every spoken line with its start and end, for checking that nobody talks over anybody. */ spoken: { who: string; ev: string; prio: number; from: number; to: number; cut?: boolean }[] = [];
  /** Called when a line starts, so the screen can show the words. */ onLine: ((who: string, text: string, sec: number) => void) | null = null;
  private buf: Record<string, AudioBuffer> = {}; private bus = {} as Record<Bus, GainNode>; private duckG = {} as Record<Bus, GainNode>; private duckV: Record<Bus, number> = { music: 1, voice: 1, sfx: 1, amb: 1, power: 1, ui: 1 }; private master!: GainNode; private musicLP!: BiquadFilterNode; private last: Record<string, number[]> = {};
  private tracks: Record<string, Track> = {}; private state: MusicState = 'none'; private wanted: MusicState = 'none'; private mix: [number, number] = [1, 0]; private an: AnalyserNode[] = []; private anBuf = new Float32Array(512); private amb: Record<string, Track> = {};
  private floor: Speech | null = null; private queue: Waiting | null = null; private cry: ({ src: AudioBufferSourceNode; to: number; prio: number } | null)[] = [null, null, null]; private holds: { bus: Bus; to: number; until: number }[] = []; private paused = false;
  constructor(private a: Assets, private s: () => Settings) { }
  /** Browsers only allow sound after a click or key press, so this runs from the title screen. */
  async start() {
    if (this.ctx) { void this.ctx.resume(); return; } const c = (this.ctx = new AudioContext({ latencyHint: 'interactive' })); this.master = c.createGain();
    const lim = c.createDynamicsCompressor(); lim.threshold.value = -7; lim.knee.value = 5; lim.ratio.value = 14; lim.attack.value = .002; lim.release.value = .14; this.master.connect(lim).connect(c.destination); this.musicLP = c.createBiquadFilter(); this.musicLP.type = 'lowpass'; this.musicLP.frequency.value = 20000;
    for (const b of Object.keys(LEVEL) as Bus[]) { this.bus[b] = c.createGain(); this.duckG[b] = c.createGain(); if (b === 'music') this.bus[b].connect(this.musicLP).connect(this.duckG[b]); else this.bus[b].connect(this.duckG[b]); this.duckG[b].connect(this.master); }
    // blows are glued together by their own compressor, so a flurry sounds heavy instead of loud
    const glue = c.createDynamicsCompressor(); glue.threshold.value = -16; glue.ratio.value = 3.5; glue.attack.value = .006; glue.release.value = .10; this.duckG.sfx.disconnect(); this.duckG.sfx.connect(glue).connect(this.master);
    for (let i = 0; i < 3; i++) { const n = c.createAnalyser(); n.fftSize = 512; n.connect(this.bus.voice); this.an.push(n); } this.volumes(); void c.resume();
    await Promise.all(Object.keys(this.a.audio).filter(k => !/_(drums|melody|critical)$/.test(k)).map(k => this.add(k))); this.ready = true; const st = this.wanted; this.wanted = this.state = 'none'; this.music(st); this.ambience();
  }
  /** Decode something that arrived after the sound system started. */
  async add(k: string) { if (!this.ctx || this.buf[k] || !this.a.audio[k]) return; try { this.buf[k] = await this.ctx.decodeAudioData(this.a.audio[k].slice(0)); } catch { this.a.warnings.push('audio/' + k); } }
  volumes() { if (!this.ctx) return; const s = this.s(), t = this.ctx.currentTime, v: Record<Bus, number> = { music: s.music, voice: s.voice, sfx: s.sfx, amb: s.amb, power: s.sfx, ui: s.sfx }; this.master.gain.setTargetAtTime(s.master, t, .03); for (const b of Object.keys(LEVEL) as Bus[]) this.bus[b].gain.setTargetAtTime(v[b] * LEVEL[b], t, .03); }
  private pick(set: string, name: string): [Slice, number] | null { const L = this.a.json[set]?.[name] as Slice[] | undefined; if (!L?.length) return null; const k = set + name, was = (this.last[k] ??= []), free = L.map((_, i) => i).filter(i => !was.includes(i)), i = free[Math.floor(Math.random() * free.length)] ?? 0; was.push(i); while (was.length > Math.min(4, L.length >> 1)) was.shift(); /* half of the set has to be heard before anything comes back */ return [L[i], i]; }
  private note(n: string) { this.log.push({ t: performance.now(), n }); if (this.log.length > 400) this.log.shift(); }
  sfx(name: string, o: { gain?: number; rate?: number; pan?: number; delay?: number; /** Play it exactly as recorded. */ exact?: boolean; bus?: Bus } = {}) {
    const c = this.ctx; if (!c || !this.buf.sfx) return; const s = this.pick('sfx', name)?.[0]; if (!s) return; const n = c.createBufferSource(); n.buffer = this.buf.sfx; n.playbackRate.value = (o.rate ?? 1) * (o.exact ? 1 : .94 + Math.random() * .12); const g = c.createGain(); g.gain.value = (o.gain ?? 1) * (o.exact ? 1 : .88 + Math.random() * .18); const p = c.createStereoPanner(); p.pan.value = Math.max(-.7, Math.min(.7, o.pan ?? 0));
    n.connect(g).connect(p).connect(this.bus[o.bus ?? (name.startsWith('ui') ? 'ui' : POWER.has(name) ? 'power' : 'sfx')]); n.start(c.currentTime + (o.delay ?? 0), s[0], s[1]); this.note(name);
  }

  // ---------- voices ----------
  /** slot 0 and 1 are the fighters, 2 the announcer. Only one person speaks at a time: a line that matters waits its turn, one that does not is dropped, and only a boss line or a knock-out may break in. Returns how long until the line is over, or 0. */
  say(slot: 0 | 1 | 2, who: string, ev: string, prio = 1, pan = 0, delay = 0): number {
    const c = this.ctx; if (!c || !this.buf['voice_' + who]) return 0; const now = c.currentTime; if (CRY.has(ev)) return this.shout(slot, who, ev, prio, pan, delay);
    const f = this.floor && this.floor.to > now ? this.floor : null; if (f) { if (prio >= 8 && f.prio < 8) this.hush1(f, now); else { if (prio >= 5 && (!this.queue || prio >= this.queue.prio)) { this.queue = { slot, who, ev, prio, pan, until: f.to + 1.4 }; return f.to - now + this.lengthOf(who, ev); } return 0; } }
    return this.speak(slot, who, ev, prio, pan, delay);
  }
  /** One particular recording from a set, such as a line of the story. Shows the words even if the recording is missing. Returns how long it takes, or 0. */
  clip(slot: 0 | 1 | 2, set: string, i: number, who: string, text: string, prio = 8, pan = 0, delay = 0): number {
    const c = this.ctx, s = (this.a.json[set]?.clips as Slice[] | undefined)?.[i]; if (!c || !this.buf[set] || !s) { this.onLine?.(who, text, 1.1 + text.length * .055); return 0; } if (this.speaking) { if (prio < this.floor!.prio) return 0; this.hush1(this.floor!, c.currentTime); } return this.voice(slot, who, `${set}#${i}`, prio, pan, delay, set, s, text);
  }
  /** Forget the recordings of chapters that are over: decoded speech takes a lot of memory. */
  keepOnly(set: string) { for (const k of Object.keys(this.buf)) if (k.startsWith('story_') && k !== set) delete this.buf[k]; }
  /** Longest version of a line, so a scene can leave enough time for it. */
  lengthOf(who: string, ev: string) { return Math.max(0, ...((this.a.json['voice_' + who]?.[ev] as Slice[] | undefined) ?? []).map(s => s[1])); }
  private hush1(f: Speech, now: number) { f.gain.gain.setTargetAtTime(0, now, .035); try { f.src.stop(now + .2); } catch { /* ended */ } const r = this.spoken[this.spoken.length - 1]; if (r) { r.to = now + .1; r.cut = true; } this.floor = null; }
  private speak(slot: 0 | 1 | 2, who: string, ev: string, prio: number, pan: number, delay: number): number {
    const hit = this.pick('voice_' + who, ev); if (!hit) return 0; const [s, i] = hit; return this.voice(slot, who, ev, prio, pan, delay, 'voice_' + who, s, (LINES as Record<string, Record<string, string[]>>)[who]?.[ev]?.[i]);
  }
  private voice(slot: 0 | 1 | 2, who: string, ev: string, prio: number, pan: number, delay: number, file: string, s: Slice, text?: string): number {
    const c = this.ctx!, now = c.currentTime + delay, n = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(); n.buffer = this.buf[file]; p.pan.value = pan * .4; n.connect(g).connect(p).connect(this.an[slot]); n.start(now, s[0], s[1]);
    const k = this.cry[slot]; if (k && k.to > now) { try { k.src.stop(now + .04); } catch { /* ended */ } } this.floor = { slot, who, ev, prio, pan, from: now, to: now + s[1], src: n, gain: g }; this.spoken.push({ who, ev, prio, from: now, to: now + s[1] }); if (this.spoken.length > 200) this.spoken.shift(); this.note(`${who}:${ev}`);
    if (text) this.onLine?.(who, text, delay + s[1]); return delay + s[1];
  }
  private shout(slot: 0 | 1 | 2, who: string, ev: string, prio: number, pan: number, delay: number): number {
    const c = this.ctx!, now = c.currentTime, f = this.floor && this.floor.to > now ? this.floor : null; if (f?.slot === slot) { if (ev === 'fall' && f.prio < 9) this.hush1(f, now); else return 0; } const k = this.cry[slot]; if (k && k.to > now && prio <= k.prio) return 0; const hit = this.pick('voice_' + who, ev) ?? (ELSE[ev] ? this.pick('voice_' + who, ELSE[ev]) : null); if (!hit) return 0; const s = hit[0]; try { k?.src.stop(now + .03); } catch { /* ended */ }
    const n = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(); n.buffer = this.buf['voice_' + who]; n.playbackRate.value = .96 + Math.random() * .08; g.gain.value = (f ? .55 : .9) * (ev === 'attack' || ev === 'block' ? .7 : 1); p.pan.value = pan * .5; n.connect(g).connect(p).connect(this.an[slot]); n.start(now + delay, s[0], s[1]); this.cry[slot] = { src: n, to: now + delay + s[1], prio }; this.note(`${who}:${ev}`); return s[1];
  }
  /** Is someone in the middle of a line? */
  get speaking() { return !!this.ctx && !!this.floor && this.floor.to > this.ctx.currentTime; }
  /** Drops whatever is being said and whatever was waiting. Used when a scene is skipped. */
  silence() { this.queue = null; if (this.ctx && this.speaking) this.hush1(this.floor!, this.ctx.currentTime); }
  /** Current loudness of a fighter's voice, 0 to 1. Drives the jaw. */
  level(slot: 0 | 1) { const c = this.ctx; if (!c || !this.an[slot]) return 0; const t = c.currentTime; if (!((this.floor?.slot === slot && this.floor.to + .1 > t) || (this.cry[slot]?.to ?? 0) + .1 > t)) return 0; this.an[slot].getFloatTimeDomainData(this.anBuf); let m = 0; for (const v of this.anBuf) m += v * v; return Math.min(1, Math.sqrt(m / 512) * 2.6); }

  // ---------- the mixer: runs every frame ----------
  /** Lowers the other channels quickly when a line begins and lets them come back slowly after it. */
  update(dt: number) {
    const c = this.ctx; if (!c) return; const now = c.currentTime; if (this.queue && !this.speaking) { const q = this.queue; this.queue = null; if (q.until > now) this.speak(q.slot, q.who, q.ev, q.prio, q.pan, .06); }
    const f = this.floor && this.floor.from < now + .12 && this.floor.to > now ? room(this.floor.prio) : null; this.holds = this.holds.filter(h => h.until > now);
    for (const b of Object.keys(LEVEL) as Bus[]) { let to = Math.min(1, f?.[b] ?? 1); for (const h of this.holds) if (h.bus === b) to = Math.min(to, h.to); if (this.paused && (b === 'music' || b === 'amb')) to *= b === 'amb' ? .15 : .5; const v = this.duckV[b], n = to + (v - to) * Math.exp(-dt / (to < v ? .055 : .42)); this.duckV[b] = n; if (Math.abs(n - this.duckG[b].gain.value) > .002) this.duckG[b].gain.setTargetAtTime(n, now, .012); }
  }
  get ducking() { return { ...this.duckV }; }
  duck(to: number, sec: number) { if (this.ctx) this.holds.push({ bus: 'music', to, until: this.ctx.currentTime + sec }); }
  /** Music and air drop away for a moment, so a knock-out rings out alone. */
  hush(sec: number) { if (!this.ctx) return; const until = this.ctx.currentTime + sec; this.holds.push({ bus: 'music', to: .02, until }, { bus: 'amb', to: .03, until }); }
  quiet(on: boolean) { this.paused = on; if (this.ctx) this.musicLP.frequency.setTargetAtTime(on ? 520 : 20000, this.ctx.currentTime, on ? .12 : .25); }

  // ---------- music ----------
  private loop(name: string, vol: number, fade: number, when: number): Track | null { const c = this.ctx!, b = this.buf[name], m = this.a.json.music?.[name]; if (!b || !m) return null; const n = c.createBufferSource(), g = c.createGain(); n.buffer = b; n.loop = true; n.loopStart = m.start; n.loopEnd = m.start + m.len; g.gain.value = 0; g.gain.setTargetAtTime(vol, when, fade / 3); n.connect(g).connect(this.bus.music); n.start(when, m.start); return { src: n, gain: g, vol }; }
  private stopAll(fade: number) { const t = this.ctx!.currentTime; for (const k in this.tracks) { const x = this.tracks[k]; x.gain.gain.cancelScheduledValues(t); x.gain.gain.setTargetAtTime(0, t, fade / 3); try { x.src.stop(t + fade * 1.8); } catch { /* ended */ } } this.tracks = {}; }
  /** Changes the music with a cross-fade. If the new piece is still downloading, the old one keeps playing until it is here. */
  music(st: MusicState) {
    if (st === this.wanted) return; this.wanted = st; if (!this.ready) return; this.quiet(false); const files = filesOf(st), miss = files.filter(f => !this.buf[f]);
    if (miss.length) { void this.a.sound(miss).then(() => Promise.all(miss.map(f => this.add(f)))).then(() => { if (this.wanted === st) this.play(st); }); return; } this.play(st);
  }
  private play(st: MusicState) {
    const c = this.ctx!; this.state = st; this.note('music:' + st); const w = c.currentTime + .06; this.stopAll(ONCE.has(st) ? .9 : 2.0);
    if (FIGHT.has(st)) { for (const k of Object.keys(this.buf)) if (/_(drums|melody|critical)$/.test(k) && !k.startsWith(st)) delete this.buf[k]; this.mix = st === 'final' ? [0, 0] : [1, 0]; LAYERS.forEach((l, i) => { const t = this.loop(`${st}_${l}`, i ? this.mix[i - 1] : 1, 1.1, w); if (t) this.tracks['battle_' + l] = t; }); }
    else if (ONCE.has(st)) { const b = this.buf[st]; if (!b) return; const n = c.createBufferSource(), g = c.createGain(); g.gain.value = 0; g.gain.setTargetAtTime(1, w, .05); n.buffer = b; n.connect(g).connect(this.bus.music); n.start(w); this.tracks[st] = { src: n, gain: g, vol: 1 }; }
    else if (st !== 'none') { const t = this.loop(st, 1, 2.0, w); if (t) this.tracks[st] = t; }
  }
  /** Fight music has three layers on one clock. `melody` and `critical` say how much of the upper two is heard. */
  layer(melody: number, critical: number, sec = 1.6) { if (!this.ctx || (Math.abs(melody - this.mix[0]) < .02 && Math.abs(critical - this.mix[1]) < .02)) return; this.mix = [melody, critical]; const t = this.ctx.currentTime; this.tracks.battle_melody?.gain.gain.setTargetAtTime(melody, t, sec / 3); this.tracks.battle_critical?.gain.gain.setTargetAtTime(critical, t, sec / 3); }
  /** 0 calm to 1 critical. The final boss sets his own layers. */
  intensity(v: number) { if (this.state !== 'final') this.layer(1, v); }
  get layers() { return Object.fromEntries(Object.entries(this.tracks).map(([k, v]) => [k, +v.gain.gain.value.toFixed(2)])); }
  get playing() { return this.state; }
  /** A one-off musical hit over whatever is playing. */
  accent(name: string, gain = .8) { const go = () => { const b = this.buf[name]; if (!this.ctx || !b) return; const n = this.ctx.createBufferSource(), g = this.ctx.createGain(); g.gain.value = gain; n.buffer = b; n.connect(g).connect(this.bus.power); n.start(); this.note(name); }; if (this.buf[name]) go(); else if (this.ctx) void this.a.sound([name]).then(() => this.add(name)).then(go); }

  // ---------- surroundings ----------
  private ambience() { if (!this.ctx || !this.buf.sfx) return; for (const n of ['wind', 'murmur', 'birds', 'waves', 'lava', 'traffic']) { const s = (this.a.json.sfx?.[n] as Slice[])?.[0]; if (!s) continue; const c = this.ctx, b = c.createBufferSource(), g = c.createGain(); b.buffer = this.buf.sfx; b.loop = true; b.loopStart = s[0]; b.loopEnd = s[0] + s[1]; g.gain.value = 0; b.connect(g).connect(this.bus.amb); b.start(0, s[0]); this.amb[n] = { src: b, gain: g, vol: 1 }; } this.place(this.air); }
  /** Each place has its own air: birds, waves, fire, traffic or only wind. */
  place(air: Record<string, number>) { this.air = air; if (!this.ctx) return; const t = this.ctx.currentTime; for (const n in this.amb) this.amb[n].gain.gain.setTargetAtTime(air[n] ?? 0, t, .5); }
  private air: Record<string, number> = { wind: .55, murmur: .38 };
  crowd(v: number) { if (this.ctx) this.amb.murmur?.gain.gain.setTargetAtTime(v, this.ctx.currentTime, .4); }
}
const POWER = new Set(['charge', 'firestorm', 'winter', 'quake', 'zapBurst', 'zapCast', 'fireCast', 'fireBurst', 'iceCast', 'iceBurst', 'shockCast', 'shockBurst', 'strike']);
