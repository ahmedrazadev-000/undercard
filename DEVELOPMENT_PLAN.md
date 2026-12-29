# Undercard: development plan

A one-on-one 3D fighting game for desktop browsers. Rule for every milestone: **it must cost $0**. No service that needs a card, credits or a trial.

## Architecture

| Folder | Responsibility |
|---|---|
| `src/combat` | Deterministic 60 Hz fight simulation: moves, frame data, hit tests, combos, rounds. No graphics, timers or random numbers |
| `src/ai` | Opponent. Sees the fight late, like a person, and plays through the same inputs |
| `src/characters` | Roster data, skeleton playback, hit recoil, facial expressions |
| `src/render` | Skin and hair shading |
| `src/effects` | Particles, auras, power visuals, impact light |
| `src/arenas` | Lahore and New York rooftops, Rapier-driven breakable pots and crates |
| `src/audio` | Mix buses, varied one-shots, voices with lip-sync level, layered music |
| `src/controls` | Keyboard and gamepad to one input number per step |
| `src/game` | Render loop, camera, match flow, settings, store |
| `src/ui` | React menus and HUD. Reads the game, never contains fight logic |
| `src/assets` | Loader with progress, retries and stand-ins |
| `tools` | Repeatable asset pipeline: sculpt, paint, retarget, voices, sounds, music |

Hits are tested against real joint positions exported from the animations (`public/data/*_tracks.json`), so what you see is what connects. Physics is visual only, which keeps fights identical on two computers for later online play.

## Milestones

| # | Milestone | State |
|---|---|---|
| 1 | Project, loading, menus, fixed-step loop | Done |
| 2 | Zaryab Malik: muscular model, 25 clips, face, voice, fire powers | Done (prototype model) |
| 3 | Aya Morikawa: muscular model, 25 clips, face, voice, ice powers | Done (prototype model) |
| 4 | Combat, training mode, move lists, remapping | Done |
| 5 | AI with four levels, rounds, timer, results | Done |
| 6 | Superpowers, ultimates, rage, camera and light changes | Done |
| 7 | Dorian Kade (boxing, shockwave) and Seo-yeon Han (taekwondo, lightning): own bodies, faces, 25 clips each, voices, powers | Done (prototype models) |
| 8 | New York rooftop: midnight rain, thunder, own music, breakable crates | Done |
| 8b | Japan arena, day and night versions | Planned |
| 8a | Visual upgrade: skin scattering and pores, grown hair, 3x body geometry, ambient occlusion, SMAA, colour pass, neon and bunting | Done |
| 9 | Arcade: nine opponents, rival last, rising difficulty, saved progress, eleven endings | Done |
| 9b | Tournament, local versus | Next |
| 10 | Secret final boss: Ahmed Raza, The Undefeated, playable once beaten | Done |
| 11 | Online rooms with rollback | Planned |
| 12 | Six more fighters: Matteo, Camille, Vikram, Thiago, Lin, Nadia | Done (prototype models) |
| 12b | New strike choreography for all eleven, eleven stances, motion trails | Done |
| 13 | Story Mode: main story, eleven episodes, ten rivalry fights, twelve endings, all voiced; seven more arenas | Done |

## Secret final boss: Ahmed Raza, The Undefeated

Unlocks when arcade mode is won. The victory screen glitches, the lanterns die one by one, a voice says "They were the undercard," and he walks out of the dark. Card: FINAL BOSS UNLOCKED, AHMED RAZA, THE UNDEFEATED, DIFFICULTY IMPOSSIBLE, HEALTH ????, POWER LEVEL UNKNOWN.

- Original face and body; armour of black lacquer over gold seams; aura of slow gold fractures in the air, unlike any elemental aura.
- **Phase 1, The Study:** guards and counters. He records which move you use most.
- **Phase 2, The Answer (below 60%):** that move is now read on sight. Repeating yourself loses.
- **Phase 3, Main Event (below 25%):** transforms, borrows one power from every fighter you beat.
- **Hidden ability, Second Bell:** at zero health he rises once with 20% health. It fails if you win the last exchange with a throw, a rule the game hints at but never states.
- Fair by rule: same inputs, same visible start-up, no hidden damage.

## How strikes are made

`tools/choreo.py` is a library of techniques (jab, cross, hooks, uppercut, overhand, palms, back fist, axe handle, push, round, side, axe and spinning kicks, sweeps, capoeira compass kick). Each is keyed the way it is taught: hips lead, chest follows, limb last, then recoil. `tools/movesets.py` says which fighter throws which. The first number of a technique is its start-up and must match `roster.ts` and `roster2.ts`.

## Free hosting and multiplayer

- **Hosting:** GitHub Pages from a public repository, deployed by `.github/workflows/deploy.yml`. Soft limit of 100 GB per month, roughly 6,000 first-time visits at the present download size.
- **Online play:** direct browser-to-browser WebRTC with rollback. Only the introduction needs a server; a free Cloudflare Worker can do that, and on its free plan it stops at the daily limit instead of charging. Paid relay servers are excluded, so a minority of player pairs behind strict networks will not be able to connect.

## Known gaps

- Models are resculpted prototypes, below MetaHuman quality.
- Lines are synthetic speech. Shouts and grunts are real CC0 recordings.
- Hair is layered strands, not a full simulation; long hair does not swing.
- Frame rate has been estimated from workload, not measured on a graphics card.

## Measured speed (26 Dec 2026)
Intel UHD 620 laptop, on battery at 32%, 1280x585 window: about 25 fps before, about 40 fps after (Low, chosen automatically), about 26 to 30 fps on Medium. Not yet measured plugged in or on a separate graphics card. Remaining cost is split between the arena, the fighters and fixed per-frame work, not resolution.

## Close-range fix (27 Dec 2026)

Measured before changing anything, with every pair of fighters at 0.2 to 1.25 m:

1. **Bodies overlapped.** They were allowed to stand 0.68 m apart, but each guard leans the head 0.2 to 0.35 m forward, so heads shared the same space and fists finished behind the opponent. Up to 15% of special moves and 11% of jabs missed at touching distance. Each fighter now has a body radius (0.45 to 0.53 m) and the push apart is eased; against the ring edge one gives way for both.
2. **Presses were thrown away.** A press was kept for 8 frames, and those frames ran out even while the picture was frozen by a hit. A press now waits for the end of the current move or stun (up to half a second) and the freeze does not count.
3. **Two quick punches became a failed throw.** K pressed while J was still down asked for a throw, however late. Now only presses within 3 frames of each other are a throw.
4. **Gaps in the body.** Hits were tested against seven separate balls, with holes at the neck, waist and thighs. They are capsules now. High strikes aim at the real head height (at most 24 cm down, 14 cm up), and reach was not increased.
5. **Picture size changes** happened in the middle of exchanges. They now wait for a pause.

After: 0 misses in 9,680 normal attacks at 0 to 1 m (upper 3 of 1,936, special 2 6 of 1,936). `tests/close.test.ts` keeps it that way.

## Sharpness settings

- Head and body colour 2048 x 2048, normals 1024 to 2048, material maps 1024. WebP quality 95 (was 88) with sharp chroma. Mipmaps on, trilinear, anisotropic 16.
- Hair strands: `tools/strands.py`, 2048 x 2048 per fighter, long fibres along the comb direction. Replaces square noise cells.
- Hair, lashes and brows use alpha to coverage. Close-ups: 4x MSAA and at least 92% of the screen's own pixels, less only if the computer drops under 27 fps. Fights on Low: 2x MSAA and FSR 1.0 or cubic enlargement.
- Portraits: path traced in Blender at 1200 x 1470, never enlarged from smaller pictures.

## Overhaul of places, ground, legs and powers (28 Dec 2026)

- **Engine:** stays on Three.js. Unreal Engine 5 would look better on a strong graphics card, but Lumen, Nanite and MetaHumans do not run on the owner's Intel UHD 620, cannot be played from a link, and would mean building the game again.
- **Places:** scanned plants, rocks and ground from Poly Haven (CC0), cut down with `tools/scenery/pack.mjs`; photographed skies joined to computed land with `tools/scenery/pano.py`; distant trees are pictures of the same scans (`cards.mjs`, then `shade_cards.py`). Wind and blasts move the plants (`src/arenas/flora.ts`).
- **Craters:** `src/arenas/crater.ts` bends the floor's own triangles. The same sums run for the bodies and stones, so they lie in the hole. Four strengths, at most six at once, and they close after some seconds.
- **Legs:** feet are planted and step by inverse kinematics (`Avatar.stand`), and a hit moves hips, knees and the struck leg (`Avatar.stagger`). Hit tests and timings of the simulation did not change. Foot sliding, old to new: walking forward 210 to 22 cm, sidestep 90 to 13 cm, hit by a mid kick 105 to 4 cm.
- **Powers:** glow fastened to the fists (`src/effects/fist.ts`), raymarched fire (`src/effects/blaze.ts`).

## Four giants, new faces, new voices (29 Dec 2026)

- **Titan-X, Vorga, Drakor, Magnar:** built by `tools/giants/` on the same skeleton as everyone else, so every rule of the fight applies to them. Each has its own moves, two specials, five hidden moves, an ultimate film, victory and voice. Low quality draws fewer locks and plates.
- **Faces:** `tools/giants/people.py` gives each of the ten their own bones, brows, marks and make-up, and real hair (locks, braids, curls) that swings with `src/render/swing.ts`. Hit data did not change: the files are byte for byte the same.
- **Pictures:** `dev/studio.mjs` takes every portrait with the game's own renderer (tile, art, fig, big).
- **Power only in a fight:** `Effects.live` is set by the engine. `tests/giants.mjs` counts glowing particles round the fighter on every other screen.
- **Fighter select:** `Wall` in `src/ui/pick.tsx`.
- **Voices:** `tools/voices/`. Recording, equaliser, saturation and loudness per fighter, then the mouth is timed from the finished sound. In a fight everything else steps back while somebody speaks (`src/audio/audio.ts`).
- **Rage:** kept for 50 frames when pressed early, breaks out of recovery and blocking, pushes the opponent away.
- **The loading film:** "The Final Confrontation". `dev/battle.mjs` renders it from the game's own models, `tools/giants/warlord.py` makes Ahmed's armour, `tools/make_film_sound.py` the score and the noises, `dev/battle.sh` puts them together, `src/ui/assemble.ts` plays it. A light copy plays first; the sharp one is fetched after the game is ready.
- **Limbs:** corrections that lead a fist or foot onto its target grow and fade over a few frames (`Avatar.guide`), and a swung foot is never treated as a standing one.
- **Tests in a real browser:** `tests/loading.mjs`, `crawl.mjs`, `motion.mjs`, `play.mjs`, next to `e2e`, `story`, `hidden`, `outfits`, `spectacle`, `giants`, `voice`.
- **Likeness:** `tools/giants/likeness.py` measures 478 points on a finished head and on a picture (MediaPipe, free) and works out how far each has to move; `people.py` bends the head and brings over skin, brows, lips and beard, with the picture's coloured light taken off. Used for Zaryab and Aya.
