import { useEffect, useRef, useState } from 'react'; import type { Engine } from '../game/engine'; import { useUI } from '../game/store';
/**
 * One way out of every film, scene and ceremony: Enter, or the Skip button. Nothing else ends them early.
 * All of them share this one listener, so a single press can never skip two things in a row, and a key that was already held down when a scene began does not count.
 */
type Exit = { go: () => void; at: number }; const exits: Exit[] = []; const isEnter = (k: KeyboardEvent) => k.code === 'Enter' || k.code === 'NumpadEnter'; let down = false;
addEventListener('keydown', k => {
  if (!isEnter(k)) return; const again = k.repeat || (down && k.isTrusted); if (k.isTrusted) down = true; if (again) { k.preventDefault(); k.stopImmediatePropagation(); return; }
  const x = exits[exits.length - 1]; if (!x) return; const t = (k.target as HTMLElement)?.closest?.('button,input,select,a') as HTMLElement | null; if (t && !('exit' in t.dataset)) return; /* somebody is using another control */
  k.preventDefault(); k.stopImmediatePropagation(); if (performance.now() - x.at > 350) x.go();
}, true); addEventListener('keyup', k => { if (isEnter(k)) down = false; }, true); addEventListener('blur', () => { down = false; });
/** While `on`, Enter calls `go`. */
export function useExit(on: boolean, go: () => void) { const f = useRef(go); f.current = go; useEffect(() => { if (!on) return; const x: Exit = { go: () => f.current(), at: performance.now() }; exits.push(x); return () => { exits.splice(exits.indexOf(x), 1); }; }, [on]); }
/** The quiet line in the corner. `wait`: skipped, but the game is not ready yet. */
export function SkipBar({ go, wait, live = true }: { go: () => void; wait?: boolean; live?: boolean }) { useExit(live && !wait, go); return <div className="skipbar">{wait ? <p role="status">Starts as soon as loading is done</p> : <><p>Press <kbd>Enter</kbd> to skip</p><button data-exit="" data-skip="" tabIndex={-1} onPointerDown={e => e.stopPropagation()} onClick={e => { e.stopPropagation(); e.currentTarget.blur(); go(); }}>Skip</button></>}</div>; }
/** Entrances, ultimates, the boss's changes, his fall and the celebrations: whatever the fight is showing right now. */
export function FightSkip({ e }: { e: Engine }) { const [k, set] = useState(''), paused = useUI(s => s.paused); useEffect(() => { const id = setInterval(() => set(e.cinematic), 60); return () => clearInterval(id); }, [e]); return k && !paused ? <SkipBar key={k} go={() => e.skipCinematic()} /> : null; }
