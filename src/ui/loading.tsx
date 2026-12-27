import { useEffect, useMemo, useRef, useState } from 'react'; import { useUI } from '../game/store'; import { fighterById } from '../characters/roster'; import { BEAT, powersOf } from '../characters/guide'; import { keyName } from '../game/settings'; import { art } from './home';
const B = import.meta.env.BASE_URL;
/** Short advice. With two fighters on the way, the first ones are about them. */
function useTips(): string[] { const k = useUI(s => s.settings.keys), g = useUI(s => s.gate); return useMemo(() => { const K = (a: keyof typeof k) => keyName(k[a]), all = [
  `Hold ${K('BLOCK')} to stop high and middle attacks. Add ${K('CROUCH')} for the low ones.`, `${K('LP')} and ${K('RP')} together throw someone who only blocks.`, `Tap ${K('L')} or ${K('R')} to step around a straight punch, then hit back.`, `Hitting someone during their own attack does 20% more damage.`, `Below a quarter of your health, ${K('RAGE')} turns on Rage once per match.`, `Blocking and being hit fill your energy too.`,
  `Special power: ${K('SPECIAL')}. Hold ${K('CROUCH')} as well for the second one.`, `A full energy bar means your ultimate is ready. Press ${K('ULT')}.`, `The same attack three times in a row gets weaker and easier to read.`, `Every swing costs breath. Stop for a moment and it comes back.`, `Try ${K('LP')}, ${K('RP')}, ${K('LK')}, then ${K('SPECIAL')} as the last hit lands.`, `Most attacks leave you open when they are blocked. Block first, then strike.`, `${K('DASH')} closes the distance before they can throw a power.`];
  const mix = [...all].sort(() => Math.random() - .5); if (!g?.a) return mix; const me = fighterById(g.a), foe = g.b ? fighterById(g.b) : null, p = powersOf(me)[Math.floor(Math.random() * 3)]; return [...(foe && foe.id !== me.id && BEAT[foe.id] ? [`Against ${foe.short}: ${BEAT[foe.id]}`] : []), `${me.short} fights with ${me.style.toLowerCase()}. ${p.name}: ${p.text}`, ...mix]; }, [g, k]); }
/** The number walks to the real value at the pace of the bar, so the two always agree. */
function useCount(p: number) { const [n, set] = useState(Math.round(p * 100)), at = useRef(p); useEffect(() => { const from = at.current, t0 = performance.now(); let id = 0; const f = () => { const u = Math.min(1, (performance.now() - t0) / 420), v = from + (p - from) * (1 - (1 - u) ** 3); at.current = v; set(p >= 1 && u >= 1 ? 100 : Math.min(99, Math.round(v * 100))); if (u < 1) id = requestAnimationFrame(f); }; id = requestAnimationFrame(f); return () => cancelAnimationFrame(id); }, [p]); return n; }
/**
 * One loading screen for the first start and for every change of scene. The logo itself is the first gauge: it is lit from left to right by the real progress, and the bar under it is the second.
 * Everything that moves is a transform or an opacity, so the browser keeps it moving while the game is busy unpacking.
 */
export function Loading() {
  const p = useUI(s => s.progress), l = useUI(s => s.label), g = useUI(s => s.gate), stuck = useUI(s => s.stuck), tips = useTips(), [n, set] = useState(0), pc = useCount(p);
  useEffect(() => { if (g) return; const f = document.getElementById('film') as HTMLVideoElement | null; f?.play?.().catch(() => { }); return () => { if (!f) return; f.style.opacity = '0'; setTimeout(() => { f.pause(); f.removeAttribute('src'); f.load(); f.remove(); }, 800); }; }, []);
  useEffect(() => { const t = setInterval(() => set(x => x + 1), g?.why ? 7000 : 5200); return () => clearInterval(t); }, [g]);
  const sh = { transform: `translateX(${(p - 1) * 100}%)` }, back = { transform: `translateX(${(1 - p) * 100}%)` };
  return <section className={`loading${g ? ' gate' : ''}${g?.why ? ' told' : ''}${stuck ? ' stuck' : ''}${p >= 1 ? ' full' : ''}`}>
    {g && <div className="set" aria-hidden><img className="plate" src={`${B}places/wide_${g.place}.webp`} alt="" />{g.a && <img className="shade a" src={art(g.a)} alt="" style={{ ['--ac' as any]: fighterById(g.a).accent }} />}{g.b && <img className="shade b" src={art(g.b)} alt="" style={{ ['--ac' as any]: fighterById(g.b).accent }} />}</div>}
    <div className="beams" aria-hidden><i className="across" /><i className="down" /><i className="across back" /><i className="smoke" /><i className="smoke b" /></div>
    {g && <div className="bill"><p>{g.sub}</p><h2>{g.head}</h2>{g.why && <p className="why">{g.why}</p>}{g.stake && <p className="stake">{g.stake}</p>}</div>}
    <div className="gauge"><h1 className="lit" aria-label="Undercard"><img src={`${B}art/logo.webp`} width={2100} height={419} alt="" /><span className="win" style={sh}><img src={`${B}art/logo.webp`} width={2100} height={419} alt="" style={back} /></span><span className="edge" style={sh}><i /></span></h1>
      <div className="frame" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pc} aria-label="Loading"><i className="bolt" /><div className="tube"><div className="fill" style={sh}><i className="flow" /><i className="head" /></div><i className="pulse" />{[0, 1, 2, 3, 4, 5].map(i => <i key={i} className="mote" style={{ ['--k' as any]: i }} />)}</div><i className="bolt r" /></div>
      <div className="read"><b>Loading... <span>{pc}%</span></b><p>{stuck ? 'Still working. A slow connection can take a minute.' : l || 'Opening the rooftop'}</p></div></div>
    <p className="tip" key={n}>{tips[n % tips.length]}</p></section>;
}
