# Movement, five new fighters, new fighter-choosing screen (31 December 2026)

## Where things live
- `tools/identity.py`: per fighter: jumps, landings (normal, heavy, after an air attack), throws, how it feels to be held, guards, dashes, hit reactions, three falls, get-ups. Writes `src/characters/feel.json`.
- `tools/movesets.py`, `tools/gestures.py`, `tools/hidden.py`: strikes, victories and taunts, hidden moves.
- `tools/sculpt.py`, `tools/paint_wave3.py`, `tools/giants/dress5.py`, `tools/giants/five.py`: the bodies, clothes, faces, hair and fur of the five.
- `src/characters/roster4.ts`: the five fighters' moves and numbers. `src/effects/powers.ts`: how each electricity and power looks.
- `src/game/showcase.ts`: the four 3D fighters above the table. Falls back to two models, then to pictures, when a computer cannot keep up.
- `src/ui/pick.tsx` (`Wall`), `src/ui/style.css` ("the table"): the screen itself.

## Not done
- The five (like the four giants) have a file and relationships but no episode of their own in Story Mode, and one costume each.
- Still close to each other between some fighters: the sidestep and the small flinch from a light hit.
