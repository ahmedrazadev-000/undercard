# Credits and licences

| Material | Source | Licence |
|---|---|---|
| Base bodies, face rigs, run and victory clips, spectators and their movements | [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox), (c) 2020 Microsoft. Fighter meshes resculpted and repainted | MIT (`licenses/ROCKETBOX-MIT.txt`) |
| Falls, get-ups, jumps, landings and some guards | [CMU Graphics Lab Motion Capture Database](http://mocap.cs.cmu.edu), BVH conversion by B. Hahne. The data was created with funding from NSF EIA-0196217 | Free for research and commercial projects |
| Instrument samples | FluidR3 GM by Frank Wen, via midi-js-soundfonts | CC BY 3.0 |
| Voices | Generated locally with Supertonic 3 (every fighter's own mix of voice styles), shaped by `tools/voices/desk.py` | Code MIT, model OpenRAIL-M |
| Mouth movement | Timed from the recordings with PocketSphinx | BSD 2-Clause |
| Earlier voice pieces | Kokoro 1.0 through sherpa-onnx | Apache 2.0 |
| Sky lighting | Poly Haven, via @pmndrs/assets | CC0 |
| Trees (fir_tree_01, fir_sapling_medium), ferns (fern_02), shrubs (shrub_02), grass (grass_medium_01), rocks (rock_moss_set_01/02, rock_07, rock_09, stone_01), logs, stumps and branches (dead_tree_trunk, tree_stump_01/02, dry_branches_medium_01). Cut down to size with `tools/scenery/pack.mjs` | [Poly Haven](https://polyhaven.com) | CC0 1.0 |
| Skies: kloofendal_48d_partly_cloudy_puresky, kloppenheim_06_puresky, belfast_sunset_puresky, table_mountain_2. Sharpened, coloured and joined to computed landscapes with `tools/scenery/pano.py` | [Poly Haven](https://polyhaven.com) | CC0 1.0 |
| The old city: red_brick_03, painted_plaster_wall, worn_plaster_wall, concrete_wall_003/006/008, dirty_concrete, grey_tiles, dark_wooden_planks, painted_metal_shutter, painted_concrete, asphalt_06, marble_01; exterior_aircon_unit, street_lamp_01, plastic_monobloc_chair_01, planter_pot_clay, plastic_crate_01, old_tyre, brass_pot_01, utility_box_01, wooden_stool_01 (`tools/city_textures.py`, `tools/scenery/pack.mjs`) | [Poly Haven](https://polyhaven.com) | CC0 1.0 |
| Letters on the painted shop boards | Noto Nastaliq Urdu, Lalezar (`tools/signs.mjs`) | SIL Open Font License 1.1 |
| Ground: forest_ground_04, forest_leaves_02, rocky_trail, coast_sand_02, tarred_gravel, cliff_side (`tools/scenery/ground.py`) | [Poly Haven](https://polyhaven.com) | CC0 1.0 |
| Fonts | Saira and Saira Extra Condensed | SIL OFL 1.1 |
| Contact shading | [N8AO](https://github.com/N8python/n8ao) | CC0 1.0 |
| Model compression | [meshoptimizer](https://github.com/zeux/meshoptimizer) | MIT |
| Three.js, React, Zustand, Rapier | npm | MIT, MIT, MIT, Apache 2.0 |

The mountains, mesas, islands and the volcano on the horizon, the palms, the grass, the craters and the fire are computed or modelled for this game. Skin lighting, strand hair, colour grading, music, sound effects, textures of the arena, outfits, characters, story, strike choreography and code are original.

- Upscaling and sharpening: AMD FidelityFX Super Resolution 1.0 (MIT licence), rewritten for WebGL2 in `src/render/present.ts`.
