import { BIT, type Action, type Settings } from '../game/settings';
/** Turns keyboard and gamepad state into one input number per simulation step. */
export class InputManager {
  private down = new Set<string>(); private pressed = new Set<string>(); enabled = false; padName = '';
  constructor(private settings: () => Settings, private onPause: () => void) {
    addEventListener('keydown', e => { if (e.code === 'Escape' || e.code === 'KeyP') { if (this.enabled) this.onPause(); return; } if (!this.enabled) return; if (Object.values(this.settings().keys).includes(e.code) || e.code.startsWith('Arrow')) e.preventDefault(); if (!e.repeat) { this.down.add(e.code); this.pressed.add(e.code); } });
    addEventListener('keyup', e => this.down.delete(e.code)); addEventListener('blur', () => { this.clear(); if (this.enabled) this.onPause(); });
    addEventListener('gamepadconnected', e => { this.padName = (e as GamepadEvent).gamepad.id; }); addEventListener('gamepaddisconnected', () => { this.padName = ''; });
  }
  clear() { this.down.clear(); this.pressed.clear(); }
  /** `facing` is +1 when the player looks to the right of the screen; it maps the stick to forward and back. */
  read(facing: number): number {
    const k = this.settings().keys; let b = 0; for (const a of Object.keys(k) as Action[]) if (this.down.has(k[a]) || this.pressed.has(k[a])) b |= BIT[a];
    // The arrow keys also move you, unless the player gave them another job.
    const own = new Set(Object.values(k)), spare = (c: string) => this.down.has(c) && !own.has(c), x = (spare('ArrowRight') ? 1 : 0) - (spare('ArrowLeft') ? 1 : 0); if (x) b |= x * facing > 0 ? BIT.F : BIT.B; if (spare('ArrowUp')) b |= BIT.JUMP; if (spare('ArrowDown')) b |= BIT.CROUCH; this.pressed.clear();
    const p = navigator.getGamepads?.().find(g => g && g.connected && g.mapping === 'standard'); if (p) { const on = (i: number) => p.buttons[i]?.pressed; const ax = p.axes[0], ay = p.axes[1]; if (on(15) || ax > .5) b |= facing > 0 ? BIT.F : BIT.B; if (on(14) || ax < -.5) b |= facing > 0 ? BIT.B : BIT.F; if (on(13) || ay > .6) b |= BIT.CROUCH; if (on(12) || ay < -.6) b |= BIT.JUMP; if (Math.abs(p.axes[2]) > .6) b |= p.axes[2] > 0 ? BIT.R : BIT.L; if (on(2)) b |= BIT.LP; if (on(3)) b |= BIT.RP; if (on(0)) b |= BIT.LK; if (on(1)) b |= BIT.RK; if (on(5)) b |= BIT.BLOCK; if (on(4)) b |= BIT.SPECIAL; if (on(7)) b |= BIT.ULT; if (on(6)) b |= BIT.DASH; if (on(10) && on(11)) b |= BIT.RAGE; else if (on(11)) b |= BIT.STANCE; if (on(9) && this.enabled) this.onPause(); }
    return b;
  }
}
