import { file } from '../assets/url'; import { useUI } from '../game/store'; import T from './assemble.json';
/**
 * "The Final Confrontation": the film behind the loading screen. The picture is the <video> in index.html, which starts before any script has arrived and is never needed for the game to go on.
 * The score is in the film, the voices and noises are a file of their own, so that the music and voice settings both hold. Browsers allow sound only after the first key or click, so on the first start it joins the running picture at that moment.
 */
export const PLAN = T; const el = () => document.getElementById('film') as HTMLVideoElement | null;
let voice: HTMLAudioElement | null = null, on = false, gain = 0, aim = 0, ticker = 0, hideT = 0, ticked = 0;
/** Somebody who asked for less movement sees one still of the two sides. */ const calm = () => matchMedia('(prefers-reduced-motion:reduce)').matches;
const vol = () => { const s = useUI.getState().settings, c = (x: number) => Math.min(1, Math.max(0, x)), v = el(); if (v) { v.volume = c(s.master * s.music * 1.25 * gain); v.muted = !aim && gain <= 0 || v.volume <= 0; } if (voice) voice.volume = c(s.master * s.voice * gain); };
/** Runs only while there is something to hear: fades, and keeps the voices on the picture. */
function tick() {
  const v = el(), t = performance.now(), dt = ticked ? t - ticked : 50; ticked = t; gain += Math.sign(aim - gain) * Math.min(Math.abs(aim - gain), dt / (aim ? 400 : 1000)); vol(); if (on && v && voice) { if (v.paused || v.readyState < 3 || document.hidden) { if (!voice.paused) voice.pause(); } else { if (voice.readyState > 1 && Math.abs(voice.currentTime - v.currentTime) > .14) voice.currentTime = Math.min(v.currentTime, T.len - .05); if (voice.paused && v.currentTime < T.len - .3) void voice.play().catch(() => { }); } }
  if (!on && gain <= 0) { voice?.pause(); clearInterval(ticker); ticker = 0; ticked = 0; }
}
const sound = () => { if (!on) return; voice ??= (window as any).__voice ?? new Audio(file('film/assemble_voice.mp3')); aim = 1; if (!ticker) ticker = window.setInterval(tick, 50); tick(); const v = el(); if (v && !calm() && v.paused && v.src) v.play().catch(() => { v.muted = true; v.play().catch(() => { }); }); };
const wake = (e?: Event) => { if ((e as KeyboardEvent)?.code === 'Enter') return; /* Enter leaves the film */ removeEventListener('pointerdown', wake); removeEventListener('keydown', wake); if (on) sound(); };
/** Has this showing been seen to its end, or ended by the player? Loading being finished says nothing about the film, and the other way round. */
let seen = false, out = false, top = 0; export const over = () => out || seen; /** Enter or Skip. */ export const skip = () => { out = true; };
/** Waits for the last picture of the film. Gives up only if there is no film to see: none was fetched, it cannot be played, or it has stood still for a long time in front of somebody. */
export function finished(): Promise<void> { const v = el(); if (!v) return Promise.resolve(); const t0 = performance.now(); let still = t0, was = -1; if (!seen) v.loop = false;
  return new Promise(done => { const look = () => { const t = performance.now(), at = v.currentTime; if (at !== was || document.hidden) { was = at; still = t; } if (!calm() && v.paused && !v.ended && v.src && !document.hidden) v.play().catch(() => { v.muted = true; v.play().catch(() => { }); }); if (over() || v.ended || !v.src || v.error || (calm() ? t - t0 > 4000 : t - still > 12000)) { clearInterval(id); seen = true; done(); } }, id = window.setInterval(look, 50); look(); }); }
const mark = () => { const v = el(); if (!v || !on) return; if (v.currentTime >= T.len - .12 || v.currentTime < top - 5) seen = true; top = v.currentTime; }; window.setInterval(mark, 50);
export const allowed = () => !!(navigator as any).userActivation?.hasBeenActive;
/** Shows the film. `from`: seconds, or nothing to leave the picture where it is. */
export function show(from?: number) { const v = el(); on = true; seen = out = false; top = from ?? 0; clearTimeout(hideT); if (v) { v.loop = true; v.style.display = 'block'; void v.offsetWidth; v.style.opacity = '1'; if (calm()) from = T.title + .6; if (from !== undefined && v.readyState > 0) v.currentTime = from; if (!calm() && v.src) v.play().catch(() => { v.muted = true; v.play().catch(() => { }); }); } if (allowed()) sound(); else { addEventListener('pointerdown', wake); addEventListener('keydown', wake); } }
export function hide() { const v = el(); on = false; aim = 0; removeEventListener('pointerdown', wake); removeEventListener('keydown', wake); if (v) { v.style.opacity = '0'; clearTimeout(hideT); hideT = window.setTimeout(() => { v.pause(); v.muted = true; v.style.display = 'none'; v.style.zIndex = '5'; finer(v); }, 1250); } }
/** The first start shows a light copy, so that the game's own files come first. The sharp one replaces it once everything is in. */
function finer(v: HTMLVideoElement) { if (!/assemble_small/.test(v.src) || Math.max(innerWidth, innerHeight) * devicePixelRatio < 1100 || /2g|3g/.test((navigator as any).connection?.effectiveType ?? '')) return; v.src = file('film/assemble.mp4'); v.load(); }
export const now = () => el()?.currentTime ?? 0; export const front = () => { const v = el(); if (v) v.style.zIndex = '30'; };
/** For the tests. */ (window as any).__film = () => { const v = el(); return { on, gain, music: !!v && !v.paused && !v.muted, voice: !!voice && !voice.paused, at: now(), volumes: [v && !v.muted ? v.volume : 0, voice?.volume ?? 0], drift: voice && v ? voice.currentTime - v.currentTime : 0 }; };
