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
| 13 | Story scenes and seven more arenas | Planned |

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
- Lines are synthetic speech; grunts are the weakest part of the audio.
- Hair is layered strands, not a full simulation; long hair does not swing.
- Frame rate has been estimated from workload, not measured on a graphics card.

## Measured speed (26 Dec 2026)
Intel UHD 620 laptop, on battery at 32%, 1280x585 window: about 25 fps before, about 40 fps after (Low, chosen automatically), about 26 to 30 fps on Medium. Not yet measured plugged in or on a separate graphics card. Remaining cost is split between the arena, the fighters and fixed per-frame work, not resolution.
