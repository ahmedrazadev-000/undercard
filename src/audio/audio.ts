import type { Assets } from '../assets/loader'; import type { Settings } from '../game/settings'; import LINES from '../characters/lines.json';
/** Six channels. Powers and menu clicks follow the effects slider but are mixed on their own. */
export type Bus = 'music' | 'voice' | 'sfx' | 'amb' | 'power' | 'ui'; type Slice = [number, number];
interface Track { src: AudioBufferSourceNode; gain: GainNode; vol: number }
export type MusicState = 'lobby' | 'select' | 'lineup' | 'battle' | 'ny' | 'rival' | 'final' | 'victory' | 'defeat' | 'bosswin' | 'none';
const FIGHT = new Set(['battle', 'ny', 'rival', 'final']), ONCE = new Set(['victory', 'defeat', 'bosswin']), LAYERS = ['drums', 'melody', 'critical'] as const;
/** Every file a piece of music needs. */
export const filesOf = (s: string) => FIGHT.has(s) ? LAYERS.map(l => `${s}_${l}`) : s === 'none' ? [] : [s];
/** Wordless sounds. They belong to the body, not to the conversation, so they never wait and never lower the music. */
const CRY = new Set(['attack', 'heavy', 'hurtLight', 'hurt', 'hurtHeavy', 'hurtSpecial', 'down', 'rise', 'block', 'fall', 'power', 'hurtBody', 'shock', 'burn', 'freeze', 'blast', 'grabbed', 'thrown']), ELSE: Record<string, string> = { hurtLight: 'hurt', hurtSpecial: 'hurtHeavy', down: 'hurt', power: 'heavy', hurtBody: 'hurt', shock: 'hurtSpecial', burn: 'hurtSpecial', freeze: 'hurtHeavy', blast: 'hurtSpecial', grabbed: 'block', thrown: 'hurtHeavy' };
/** What the mouth has to do at this moment: the shape before, the shape after, how far between them, and how wide (0 to 1). `id` is new for every line. */
export interface Lips { id: number; ev: string; a: string; b: string; u: number; wide: number; /** Shouted: the whole face opens. */ loud: boolean }
interface Mouth { id: number; ev: string; track: string; from: number; to: number; rate: number; loud: boolean }
interface Speech { slot: 0 | 1 | 2; who: string; ev: string; prio: number; pan: number; from: number; to: number; src: AudioBufferSourceNode; gain: GainNode }
interface Waiting { slot: 0 | 1 | 2; who: string; ev: string; prio: number; pan: number; until: number }
const LEVEL: Record<Bus, number> = { music: .60, voice: 1.42, sfx: .92, amb: .5, power: .80, ui: .8 };
/** What the other channels fall to while someone speaks. The more the line matters, the more room it gets. */
const room = (prio: number): Partial<Record<Bus, number>> => prio >= 8 ? { music: .22, amb: .26, sfx: .36, power: .32 } : prio >= 5 ? { music: .30, amb: .38, sfx: .50, power: .44 } : { music: .42, amb: .55, sfx: .72, power: .68 };
/** The mouth begins a sound a little before it is heard. */ const EARLY = .045;
export class GameAudio {
  ctx: AudioContext | null = null; ready = false; /** What played, newest last. */ log: { t: number; n: string }[] = []; /** Every spoken line with its start and end, for checking that nobody talks over anybody. */ spoken: { who: string; ev: string; prio: number; from: number; to: number; cut?: boolean }[] = [];
  /** Called when a line starts, so the screen can show the words. */ onLine: ((who: string, text: string, sec: number) => void) | null = null;
  private buf: Record<string, AudioBuffer> = {}; private bus = {} as Record<Bus, GainNode>; private duckG = {} as Record<Bus, GainNode>; private duckV: Record<Bus, number> = { music: 1, voice: 1, sfx: 1, amb: 1, power: 1, ui: 1 }; private master!: GainNode; private musicLP!: BiquadFilterNode; private last: Record<string, number[]> = {};
  private tracks: Record<string, Track> = {}; private state: MusicState = 'none'; private wanted: MusicState = 'none'; private mix: [number, number] = [1, 0]; private an: AnalyserNode[] = []; private amb: Record<string, Track> = {};
  private floor: Speech | null = null; private queue: Waiting | null = null; private cry: ({ src: AudioBufferSourceNode; to: number; prio: number } | null)[] = [null, null, null]; private holds: { bus: Bus; to: number; until: number }[] = []; private paused = false; private mouths: (Mouth | null)[] = [null, null, null]; private lineNo = 0; private carve!: BiquadFilterNode; private carved = 0; private bedOut!: GainNode; private wet: GainNode[] = []; private hall = .10;
  constructor(private a: Assets, private s: () => Settings) { }
  /** Browsers only allow sound after a click or key press, so this runs from the title screen. */
  async start() {
    if (this.ctx) { void this.ctx.resume(); return; } const c = (this.ctx = new AudioContext({ latencyHint: 'interactive' })); this.master = c.createGain();
    // Two halls that never touch: everything that is not a voice goes through its own limiter, so the hardest blow cannot push a voice down. Only a last safety net stands behind both.
    const net = c.createDynamicsCompressor(); net.threshold.value = -2.5; net.knee.value = 0; net.ratio.value = 20; net.attack.value = .001; net.release.value = .09; this.master.connect(net).connect(c.destination);
    const bed = c.createDynamicsCompressor(); bed.threshold.value = -12; bed.knee.value = 6; bed.ratio.value = 9; bed.attack.value = .003; bed.release.value = .16; this.carve = c.createBiquadFilter(); this.carve.type = 'peaking'; this.carve.frequency.value = 2400; this.carve.Q.value = .65; this.carve.gain.value = 0; this.bedOut = c.createGain(); this.bedOut.gain.value = .50; /* the browser's compressor adds about 6 dB of its own; taken off again */ this.carve.connect(bed).connect(this.bedOut).connect(this.master);      // the carve lowers exactly the tones that carry words, only while there are words
    this.musicLP = c.createBiquadFilter(); this.musicLP.type = 'lowpass'; this.musicLP.frequency.value = 20000;
    // blows are glued together by their own compressor, so a flurry sounds heavy instead of loud
    const glue = c.createDynamicsCompressor(); glue.threshold.value = -16; glue.ratio.value = 3.5; glue.attack.value = .006; glue.release.value = .10; glue.connect(this.carve);
    for (const b of Object.keys(LEVEL) as Bus[]) { this.bus[b] = c.createGain(); this.duckG[b] = c.createGain(); if (b === 'music') this.bus[b].connect(this.musicLP).connect(this.duckG[b]); else this.bus[b].connect(this.duckG[b]); this.duckG[b].connect(b === 'voice' ? this.master : b === 'sfx' ? glue : this.carve); }
    // a little of the place around every voice: early reflections and a short tail, made here instead of downloaded
    const len = Math.round(c.sampleRate * .75), ir = c.createBuffer(2, len, c.sampleRate); for (let ch = 0; ch < 2; ch++) { const d = ir.getChannelData(ch); let lp = 0; for (let i = 0; i < len; i++) { const t = i / c.sampleRate, k = .25 + .5 * Math.min(1, t * 3); lp += ((Math.random() * 2 - 1) - lp) * (1 - k); d[i] = t < .011 ? 0 : lp * Math.exp(-t * 8.5) * .55; } for (const [t, g] of [[.013, .50], [.021, -.36], [.034, .28], [.049, -.20]]) d[Math.round((t + ch * .0017) * c.sampleRate)] += g; }
    const conv = c.createConvolver(); conv.normalize = true; conv.buffer = ir; const cut = c.createBiquadFilter(); cut.type = 'highpass'; cut.frequency.value = 240; cut.connect(conv).connect(this.bus.voice);
    for (let i = 0; i < 3; i++) { const n = c.createAnalyser(); n.fftSize = 512; n.connect(this.bus.voice); const w = c.createGain(); w.gain.value = this.hall * (i === 2 ? 2.2 : 1); n.connect(w).connect(cut); this.wet.push(w); this.an.push(n); } this.volumes(); void c.resume();
    await Promise.all(Object.keys(this.a.audio).filter(k => !/_(drums|melody|critical)$/.test(k)).map(k => this.add(k))); this.ready = true; const st = this.wanted; this.wanted = this.state = 'none'; this.music(st); this.ambience();
  }
  /** Decode something that arrived after the sound system started. */
  async add(k: string) { if (!this.ctx || this.buf[k] || !this.a.audio[k]) return; try { this.buf[k] = await this.ctx.decodeAudioData(this.a.audio[k].slice(0)); } catch { this.a.warnings.push('audio/' + k); } }
  volumes() { if (!this.ctx) return; const s = this.s(), t = this.ctx.currentTime, v: Record<Bus, number> = { music: s.music, voice: s.voice, sfx: s.sfx, amb: s.amb, power: s.sfx, ui: s.sfx }; this.master.gain.setTargetAtTime(s.master, t, .03); for (const b of Object.keys(LEVEL) as Bus[]) this.bus[b].gain.setTargetAtTime(v[b] * LEVEL[b], t, .03); }
  private pick(set: string, name: string): [Slice, number] | null { const L = this.a.json[set]?.[name] as Slice[] | undefined; if (!L?.length) return null; const k = set + name, was = (this.last[k] ??= []), free = L.map((_, i) => i).filter(i => !was.includes(i)), i = free[Math.floor(Math.random() * free.length)] ?? 0; was.push(i); while (was.length > Math.min(4, L.length >> 1)) was.shift(); /* half of the set has to be heard before anything comes back */ return [L[i], i]; }
  private note(n: string) { this.log.push({ t: performance.now(), n }); if (this.log.length > 400) this.log.shift(); }
  /** Several layers of one sound, struck on the same sample. */
  hit(L: { n: string; gain: number; rate: number }[], pan = 0) { for (const v of L) this.sfx(v.n, { gain: v.gain * 1.65, rate: v.rate, pan }); }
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
    const c = this.ctx, s = (this.a.json[set]?.clips as Slice[] | undefined)?.[i]; if (!c || !this.buf[set] || !s) { this.onLine?.(who, text, 1.1 + text.length * .055); return 0; } if (this.speaking) { if (prio < this.floor!.prio) return 0; this.hush1(this.floor!, c.currentTime); } return this.voice(slot, who, `${set}#${i}`, prio, pan, delay, set, s, text, this.a.json[set]?.lip?.[i]);
  }
  /** Forget the recordings of chapters that are over: decoded speech takes a lot of memory. */
  /** Unpacked voices take far more room than the files. The last few fighters keep theirs, the others are unpacked again when they come back. */
  private spoke: string[] = []; voices(...ids: string[]) { for (const id of ids) { this.spoke = this.spoke.filter(x => x !== id); this.spoke.push(id); void this.add('voice_' + id); } for (const id of this.spoke.splice(0, Math.max(0, this.spoke.length - 6))) delete this.buf['voice_' + id]; for (const k of Object.keys(this.buf)) if (k.startsWith('voice_') && k !== 'voice_announcer' && !this.spoke.includes(k.slice(6)) && Object.keys(this.buf).filter(x => x.startsWith('voice_')).length > 9) delete this.buf[k]; }
  keepOnly(set: string) { for (const k of Object.keys(this.buf)) if (k.startsWith('story_') && k !== set) delete this.buf[k]; }
  /** Longest version of a line, so a scene can leave enough time for it. */
  lengthOf(who: string, ev: string) { return Math.max(0, ...((this.a.json['voice_' + who]?.[ev] as Slice[] | undefined) ?? []).map(s => s[1])); }
  private hush1(f: Speech, now: number) { this.mouths[f.slot] = null; f.gain.gain.setTargetAtTime(0, now, .035); try { f.src.stop(now + .2); } catch { /* ended */ } const r = this.spoken[this.spoken.length - 1]; if (r) { /* the last breath of a line is not a line cut short */ r.cut = r.to - now > .12; r.to = now + .1; } this.floor = null; this.onLine?.('', '', 0); }
  /** The announcer's big moments: round, Ready, Fight, You win. They belong to one frame of the fight, so they never wait in line: whoever is talking stops, and the same call cannot start twice at once. Returns how long it lasts. */
  call(ev: string, delay = 0): number { const c = this.ctx; if (!c) return 0; const now = c.currentTime; if (this.called && this.called.ev === ev && now < this.called.to) return 0; this.queue = null; if (this.floor && this.floor.to > now && this.floor.slot !== 2) this.hush1(this.floor, now); const d = this.speak(2, 'announcer', ev, 9, 0, delay); this.called = { ev, to: now + Math.min(d, .9) }; return d; } private called: { ev: string; to: number } | null = null;
  private speak(slot: 0 | 1 | 2, who: string, ev: string, prio: number, pan: number, delay: number): number {
    const hit = this.pick('voice_' + who, ev); if (!hit) return 0; const [s, i] = hit; return this.voice(slot, who, ev, prio, pan, delay, 'voice_' + who, s, (LINES as Record<string, Record<string, string[]>>)[who]?.[ev]?.[i], this.a.json['voice_' + who]?.lip?.[ev]?.[i]);
  }
  private voice(slot: 0 | 1 | 2, who: string, ev: string, prio: number, pan: number, delay: number, file: string, s: Slice, text?: string, track?: string): number {
    const c = this.ctx!, now = c.currentTime + delay, n = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(); n.buffer = this.buf[file]; p.pan.value = pan * .4; n.connect(g).connect(p).connect(this.an[slot]); n.start(now, s[0], s[1]);
    const k = this.cry[slot]; if (k && k.to > now) { try { k.src.stop(now + .04); } catch { /* ended */ } } this.floor = { slot, who, ev, prio, pan, from: now, to: now + s[1], src: n, gain: g }; this.spoken.push({ who, ev, prio, from: now, to: now + s[1] }); if (this.spoken.length > 200) this.spoken.shift(); this.note(`${who}:${ev}`); this.mouth(slot, ev, track, now, s[1], 1, !!text && /!\s*$/.test(text));
    if (text) { const rec = this.spoken[this.spoken.length - 1], show = () => { if (!rec.cut) this.onLine?.(who, text, s[1]); }; /* the words come with the voice, not before it */ if (delay > .06) setTimeout(show, delay * 1000); else show(); } return delay + s[1];
  }
  private shout(slot: 0 | 1 | 2, who: string, ev: string, prio: number, pan: number, delay: number): number {
    const c = this.ctx!, now = c.currentTime, f = this.floor && this.floor.to > now ? this.floor : null; if (f?.slot === slot) { if (ev === 'fall' && f.prio < 9) this.hush1(f, now); else return 0; } const k = this.cry[slot]; if (k && k.to > now && prio <= k.prio) return 0; const own = this.pick('voice_' + who, ev), hit = own ?? (ELSE[ev] ? this.pick('voice_' + who, ELSE[ev]) : null); if (!hit) return 0; const s = hit[0], rate = .97 + Math.random() * .06; try { k?.src.stop(now + .03); } catch { /* ended */ }
    const n = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(); n.buffer = this.buf['voice_' + who]; n.playbackRate.value = rate; g.gain.value = f ? .50 : .76; p.pan.value = pan * .5; n.connect(g).connect(p).connect(this.an[slot]); n.start(now + delay, s[0], s[1]); this.cry[slot] = { src: n, to: now + delay + s[1], prio }; this.note(`${who}:${ev}`); this.mouth(slot, ev, this.a.json['voice_' + who]?.lip?.[own ? ev : ELSE[ev]]?.[hit[1]], now + delay, s[1], rate, true); return s[1];
  }
  /** Is someone in the middle of a line? */
  /** Is someone speaking, or waiting for their turn? */ get talking() { return this.speaking || (!!this.queue && !!this.ctx && this.queue.until > this.ctx.currentTime); }
  get speaking() { return !!this.ctx && !!this.floor && this.floor.to > this.ctx.currentTime; }
  /** Drops whatever is being said and whatever was waiting. Used when a scene is skipped. */
  silence() { this.queue = null; if (this.ctx && this.speaking) this.hush1(this.floor!, this.ctx.currentTime); }
  private mouth(slot: 0 | 1 | 2, ev: string, track: string | undefined, from: number, sec: number, rate: number, loud: boolean) { this.mouths[slot] = track ? { id: ++this.lineNo, ev, track, from, to: from + sec / rate, rate, loud } : null; }
  /** How late the listener hears what is played now: the sound card, or wireless headphones. */
  get late() { const c = this.ctx; return c ? Math.min(.35, (c.outputLatency || 0) || c.baseLatency || 0) : 0; }
  /** Where the mouth of a fighter has to be right now, read from the recording's own timetable by the clock of the sound card. Null as soon as nothing is heard. */
  lips(slot: 0 | 1): Lips | null {
    const m = this.mouths[slot], c = this.ctx; if (!m || !c) return null; const t = c.currentTime - this.late; if (t > m.to + .02) { this.mouths[slot] = null; return null; } const x = (t + EARLY - m.from) * m.rate * 50 - .5; if (x < -2) return null;
    const i = Math.floor(x), at = (k: number) => k >= 0 && k * 2 + 1 < m.track.length ? [m.track[k * 2], +m.track[k * 2 + 1] / 9] as const : ['_', 0] as const, p = at(i), q = at(i + 1), u = x - i; return { id: m.id, ev: m.ev, a: p[0], b: q[0], u, wide: p[1] + (q[1] - p[1]) * u, loud: m.loud };
  }

  // ---------- the mixer: runs every frame ----------
  /** Lowers the other channels quickly when a line begins and lets them come back slowly after it. */
  update(dt: number) {
    const c = this.ctx; if (!c) return; const now = c.currentTime; if (this.queue && !this.speaking) { const q = this.queue; this.queue = null; if (q.until > now) this.speak(q.slot, q.who, q.ev, q.prio, q.pan, .06); }
    const f = this.floor && this.floor.from < now + .12 && this.floor.to > now ? room(this.floor.prio) : null, cry = this.cry.some(k => k && k.to > now), deep = f ? -7.5 : cry ? -3.5 : 0; this.carved = deep + (this.carved - deep) * Math.exp(-dt / (deep < this.carved ? .035 : .22)); if (Math.abs(this.carved - this.carve.gain.value) > .1) this.carve.gain.setTargetAtTime(this.carved, now, .012); this.holds = this.holds.filter(h => h.until > now);
    for (const b of Object.keys(LEVEL) as Bus[]) { let to = Math.min(1, f?.[b] ?? (cry && b === 'music' ? .72 : 1)); for (const h of this.holds) if (h.bus === b) to = Math.min(to, h.to); if (this.away && (b === 'music' || b === 'amb')) to = 0; if (this.paused && (b === 'music' || b === 'amb')) to *= b === 'amb' ? .15 : .5; const v = this.duckV[b], n = to + (v - to) * Math.exp(-dt / (to < v ? .055 : .42)); this.duckV[b] = n; if (Math.abs(n - this.duckG[b].gain.value) > .002) this.duckG[b].gain.setTargetAtTime(n, now, .012); }
  }
  /** While the loading film plays with its own score, the game's music and air wait. */ cinema(on: boolean) { this.away = on; if (!this.ctx) return; const t = this.ctx.currentTime; for (const b of ['music', 'amb'] as Bus[]) { if (on) this.duckV[b] = 0; this.duckG[b].gain.cancelScheduledValues(t); this.duckG[b].gain.setTargetAtTime(on ? 0 : this.duckV[b], t, on ? .18 : .1); } } private away = false;
  get ducking() { return { ...this.duckV, carve: this.carved }; }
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
  place(air: Record<string, number>) { this.air = air; this.hall = air.birds ? .07 : air.waves ? .05 : air.lava ? .15 : air.traffic ? .12 : .10; this.wet.forEach((w, i) => w.gain.setTargetAtTime(this.hall * (i === 2 ? 2.2 : 1), this.ctx!.currentTime, .3)); if (!this.ctx) return; const t = this.ctx.currentTime; for (const n in this.amb) this.amb[n].gain.gain.setTargetAtTime(air[n] ?? 0, t, .5); }
  private air: Record<string, number> = { wind: .55, murmur: .38 };
  crowd(v: number) { if (this.ctx) this.amb.murmur?.gain.gain.setTargetAtTime(v, this.ctx.currentTime, .4); }
}
const POWER = new Set(['charge', 'firestorm', 'winter', 'quake', 'zapBurst', 'zapCast', 'fireCast', 'fireBurst', 'iceCast', 'iceBurst', 'shockCast', 'shockBurst', 'strike']);
