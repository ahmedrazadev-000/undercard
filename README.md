# Undercard

A 3D fighting game that runs in desktop Chrome. Zaryab Malik (fire, kickboxing) against Aya Morikawa (ice, karate) and eight others, in seven places from a rooftop to a volcano.

## Play it locally

Needs [Node.js](https://nodejs.org) 22 or newer.

    npm install
    npm run dev

Open the address it prints.

## Put it online for free

1. Create a **public** GitHub repository named `undercard` and push this folder to its `main` branch.
2. In the repository, open Settings, then Pages, and set Source to **GitHub Actions**.
3. Every push to `main` tests, builds and publishes the game at `https://<your-username>.github.io/undercard/`.

## Checks

    npm test                                  # combat rules, 1,000 AI matches
    npm run build && npm run preview          # then, in a second terminal:
    npm run test:e2e                          # real Chrome, real key presses

See `DEVELOPMENT_PLAN.md` for the architecture and roadmap, and `CREDITS.md` for licences.

## Story Mode

- The script is plain text in `src/story/` (`world.txt`, `main.txt`, `ep1-3.txt`, `rivals.txt`). `python3 tools/story_build.py` checks it and writes `story.json`.
- Voices: `tools/story_voice.py` records every line, `tools/story_fix.py` reads unclear ones again, `tools/story_pack.py` joins them into one file per chapter.
- Hit sounds: `tools/hit_voice.py`, then `tools/hit_prune.py`.
- Tests: `npx vitest run`, `node tests/e2e.mjs`, `node tests/story.mjs` (plays all 64 story fights and 12 endings).

## Hidden moves

- All 55 are written in one place, `tools/hidden.py`: name, buttons, choreography, and what each blow does. Run it to refresh `src/characters/secrets.json`, then rebuild the fighters' animations (`tools/build_anims.py`, `tools/pack_fighters.mjs`).
- The buttons are recognised in `src/combat/sim.ts` (`hidden`), from presses only, so keyboard, controller and computer are read the same way.
- Close-ups: `impact` and `hitShot` in `src/game/engine.ts`. The fall of the boss: `lastBlow` and `fallCam`.
- Sounds: `tools/secret_voice.py` (calls), `tools/monster.py` (the boss's roars and voice).
- Measurements: `npx vitest run --config dev/bench/vitest.config.ts`. Tests: `tests/hidden.test.ts`, `node tests/hidden.mjs`.

## Ultimates, the sword and the boss's powers
- Every ultimate that lands is played out in full (15 to 20 seconds). How long it runs and when it hurts: `src/characters/films.ts` (the fight reads only this). What is seen: `src/game/films.ts`, one script per fighter with the bodies, the cameras and the cues on one clock. Enter skips; Options can turn the long form off.
- Sky, cracks, slabs, rocks, waves and columns of light: `src/effects/ruin.ts`. One set of objects per arena, used again and again, always cleaned up. Shadow doubles: `src/effects/ghosts.ts`.
- The boss's six powers and his flight: `src/combat/reign.ts` (rules, no drawing) and `src/effects/omen.ts` (the warnings on the floor). While he is away his model is hidden and nothing can hit or be hit. Only the computer's boss has them.
- Matteo's sword: strokes `k1` to `k8`, `draw` and `sheathe` in `src/characters/roster2.ts`, movement in `tools/choreo.py`, the blade itself in `src/characters/katana.ts`. F draws it and puts it away.
- Cloth: each point of a garment knows how loose and how heavy it is (`uv1`, written by `tools/wardrobe/make.py`); `src/render/cloth.ts` lets it lag behind the bones, swing on hits and fall.
- Voices: one mixing desk for all of them, `tools/voicelab.py`. `tools/master_voice.py` runs the fight voices through it once, `tools/story_pack.py` the story.

## Costumes
Every one of the ten fighters has five complete outfits (fifty in all). An outfit is its own 3D model with its own garments, shoes and accessories, cut to that fighter's body: `public/models/outfits/<fighter>-<1..5>.glb`. Names and lines are in `src/characters/outfits.ts`; the choice is kept in the browser. It is chosen on the fighter select screen, right after the fighter; each costume is shown on the big picture as you move over it. Ahmed Raza is the final boss and belongs to the computer everywhere, so he has no costumes and is never in the line of fighters.

To change one, edit `tools/wardrobe/outfits.py`, then build and pack it (Python with numpy, scipy and OpenCV):

```
gcc -O3 -march=native -shared -fPIC tools/wardrobe/raster.c -o /tmp/raster.so -lm
python3 tools/wardrobe/outfits.py <work folder> aya-3
node tools/wardrobe/pack.mjs <work folder> aya-3
KEYS=aya-3 node dev/play.mjs dev/outfits.mjs      # its small picture
```

## Fighter models

`src/characters/fighters.ts` lists every fighter's look: model file, scale, height offset, turn and aura colour. `src/render/CharacterVisualLoader.ts` loads it.

- Models: `public/models/fighters/<id>.glb`
- Shared clips: `public/models/animations/{idle,walk,punch,kick,block,hit,ko}.glb` (made by `node tools/shared_anims.mjs`)

A model's own clips are always used first, because the hitboxes in `public/data/<id>_tracks.json` were measured on them. A shared clip only fills a move that the model does not bring. If a fighter's file is missing, or its skeleton does not match, the fighter borrows another body and can still be played.

A replacement model needs a skinned body on the same skeleton: bone names start with `Bip01` (for example `Bip01_Head`), and the materials are called `body` and `head`. The list of files is read when the dev server or the build starts, so restart after adding one.
