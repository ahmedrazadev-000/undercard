import { useEffect, useRef, useState } from 'react'; import type { Engine } from '../game/engine'; import { fighterById } from '../characters/roster'; import { useUI } from '../game/store';
/** The words of whatever a fighter is saying, for as long as they are saying it. */
export function Words({ e }: { e: Engine }) {
  const [line, set] = useState<{ who: string; text: string } | null>(null), on = useUI(s => s.settings.subs), t = useRef(0);
  useEffect(() => { e.onLine = (who, text, sec) => { clearTimeout(t.current); if (!sec) { set(null); return; } set({ who, text }); t.current = window.setTimeout(() => set(null), sec * 1000 + 350); }; return () => { e.onLine = null; clearTimeout(t.current); }; }, [e]);
  if (!on || !line) return null; const f = fighterById(line.who); return <p className={`words${e.cine?.k === 'super' ? ' under' : ''}`} style={{ ['--ac' as any]: f.accent }}><b>{f.name}</b>{line.text}</p>;
}
