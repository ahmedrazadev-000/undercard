/** The Heat bar: every blow taken is turned into heat, and at 100% Rage (R) is ready. It draws itself, so React has nothing to do while people fight.
 *  Real combat and the preview on the VS screen use the same two calls: `to` (how hot, 0 to 1) and `hit` (a blow has landed, how hard). */
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
export class Heat {
  v = 0; /** What the liquid shows. */ private shown = 0; private trail = 0; private hold = 0; private flash = 0; private sheen = 1; private sparks: { x: number; y: number; vx: number; vy: number; t: number; d: number }[] = []; private arcs = 0; private t = 0; private was = ''; private fill: HTMLElement; private back: HTMLElement; private pct: HTMLElement; private word: HTMLElement; private cv: HTMLCanvasElement; private g: CanvasRenderingContext2D; private w = 0; private h = 0; private idle = false;
  /** side 0 fills from the left, 1 from the right. */
  constructor(public el: HTMLElement, private side: 0 | 1, key = '') {
    el.classList.add('heat', 's' + side); el.innerHTML = `<div class="ht"><b>Heat</b><em></em><span></span></div><div class="hb"><u></u><i></i><s></s></div><canvas aria-hidden="true"></canvas>`; const q = (s: string) => el.querySelector(s) as HTMLElement; this.fill = q('.hb i'); this.back = q('.hb u'); this.pct = q('.ht span'); this.word = q('.ht em'); this.cv = q('canvas') as HTMLCanvasElement; this.g = this.cv.getContext('2d')!; this.key = key; el.setAttribute('role', 'meter'); el.setAttribute('aria-label', 'Heat'); el.setAttribute('aria-valuemin', '0'); el.setAttribute('aria-valuemax', '100');
  }
  private key: string;
  to(v: number) { v = Math.max(0, Math.min(1, v)); if (v < this.v - .001) { this.trail = Math.min(this.trail, v); this.hold = 0; } this.v = v; }
  /** A blow: flash, a short stop, a shake, sparks thrown inwards, a sheen over the glass. `k` is 0 to 1. */
  hit(k = .5) { this.flash = 1; this.hold = .10 + k * .08; this.sheen = 0; this.idle = false; const n = calm() ? 0 : Math.round(7 + k * 12), x = this.tip(); for (let i = 0; i < n; i++) { const a = (this.side ? Math.PI : 0) + (Math.random() - .5) * 1.5, v = 60 + Math.random() * 220 * (.5 + k); this.sparks.push({ x, y: this.h / 2, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 30, t: 0, d: .25 + Math.random() * .35 }); } this.el.classList.remove('struck'); void this.el.offsetWidth; this.el.classList.add('struck'); }
  reset() { this.v = this.shown = this.trail = 0; this.sparks.length = 0; this.was = ''; this.idle = false; }
  private tip() { const p = 14, u = this.w - p * 2; return this.side ? this.w - p - u * this.trail : p + u * this.trail; }
  /** `mode`: '' charging, 'on' Rage is burning now, 'spent' it has been used. */
  tick(dt: number, mode: '' | 'on' | 'spent' = '') {
    if (this.idle && this.shown === this.v && this.trail === this.v && !mode && this.v < 1) return; this.t += dt;
    // the white and gold part jumps to the new value first; after the stop the liquid runs after it
    this.trail += (this.v - this.trail) * (1 - Math.exp(-dt * 26)); if (this.hold > 0) this.hold -= dt; else this.shown += (this.v - this.shown) * (1 - Math.exp(-dt * 5.5)); if (Math.abs(this.v - this.shown) < .002) this.shown = this.v; if (Math.abs(this.v - this.trail) < .002) this.trail = this.v; this.flash = Math.max(0, this.flash - dt * 4.5); this.sheen = Math.min(1, this.sheen + dt * 1.5);
    const ready = mode === '' && this.shown >= .995, st = mode || (ready ? 'ready' : this.v > .6 ? 'hot' : ''); if (st !== this.was) { this.was = st; this.el.classList.toggle('ready', ready); this.el.classList.toggle('on', mode === 'on'); this.el.classList.toggle('spent', mode === 'spent'); this.el.classList.toggle('hot', st === 'hot'); this.word.textContent = ready ? `Ready${this.key ? '  ' + this.key : ''}` : mode === 'on' ? 'Rage' : mode === 'spent' ? 'Used' : ''; if (ready) this.sheen = 0; }
    this.fill.style.transform = `scaleX(${this.shown.toFixed(4)})`; this.back.style.transform = `scaleX(${Math.max(this.trail, this.shown).toFixed(4)})`; this.el.style.setProperty('--f', this.flash.toFixed(2)); this.el.style.setProperty('--v', this.shown.toFixed(2)); this.el.style.setProperty('--sh', `${(this.sheen * 240 - 120).toFixed(0)}%`); const n = Math.round(this.shown * 100); this.pct.textContent = n + '%'; this.el.setAttribute('aria-valuenow', String(n));
    this.paint(dt, ready || mode === 'on'); this.idle = !this.sparks.length && this.flash <= 0 && this.sheen >= 1 && this.shown === this.v && this.trail === this.v && !ready && !mode;
  }
  private paint(dt: number, live: boolean) {
    const c = this.cv, g = this.g, r = Math.min(2, devicePixelRatio || 1), W = c.clientWidth, H = c.clientHeight; if (!W) return; if (c.width !== Math.round(W * r)) { c.width = Math.round(W * r); c.height = Math.round(H * r); } this.w = W; this.h = H; g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, W, H); g.globalCompositeOperation = 'lighter';
    for (const s of this.sparks) { s.t += dt; s.vy += 420 * dt; s.x += s.vx * dt; s.y += s.vy * dt; const a = 1 - s.t / s.d; if (a <= 0) continue; g.strokeStyle = `rgba(255,${Math.round(170 + 70 * a)},${Math.round(90 * a + 40)},${a})`; g.lineWidth = 1.6; g.beginPath(); g.moveTo(s.x, s.y); g.lineTo(s.x - s.vx * .03, s.y - s.vy * .03); g.stroke(); } this.sparks = this.sparks.filter(s => s.t < s.d);
    if (!live || calm()) return; this.arcs -= dt; const y0 = H / 2 - 9, y1 = H / 2 + 9; g.lineJoin = 'round'; for (let k = 0; k < 3; k++) { const n = Math.floor(this.t * 16) * 7 + k * 131, f = (i: number) => { const x = Math.sin((n + i) * 127.1) * 43758.5; return x - Math.floor(x); }; if (f(0) < .3) continue; const a = 12 + f(1) * (W * .7), L = 40 + f(2) * W * .3, y = f(3) < .5 ? y0 : y1; g.beginPath(); for (let i = 0; i <= 9; i++) { const x = Math.min(W - 8, a + L * i / 9), yy = y + (f(10 + i) - .5) * 9; i ? g.lineTo(x, yy) : g.moveTo(x, yy); } g.strokeStyle = 'rgba(90,190,255,.35)'; g.lineWidth = 4; g.stroke(); g.strokeStyle = 'rgba(235,248,255,.95)'; g.lineWidth = 1.2; g.stroke(); }
  }
}
/** How hot somebody is: nothing at full health, 1 exactly when Rage wakes (below a quarter). */
export const heatOf = (hp: number, max: number) => Math.min(1, Math.max(0, (1 - hp / max) / .75));
