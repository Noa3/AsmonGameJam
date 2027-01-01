# Asset log

Jam rule: name every AI tool and disclose foreign material. One line per model.

**Tools for all models, unless a line says otherwise:** modelled as Python builders for Blender 5.3.1 by the
AI agent Hermes (Claude Opus 5.6, Anthropic) on Noa3's instructions. No image-to-3D or text-to-3D generator, no
downloaded meshes. Surfaces: own Material Maker graphs, rendered by the `noa_textures` add-on of GodotN.

**Foreign material in the repository**

| What | Source | Licence |
|---|---|---|
| `game/addons/noa_textures` | GodotN (Noa3/Godot-Noa, packages/procedural-textures, commit 07d08c328b), based on Material Maker by Rodolphe Suescun and contributors | MIT; notices in the folder |

| Date | Model ID | Files | Notes |
|---|---|---|---|
| 2027-01-01 | MECH-KLINGE-RIG, -HELM, -TORSO, -SHOULDER, -ARM, -LEG, -CAPE, -SWORD | `game/assets/parts/klinge/` | Reference: art/mechs/mech-comparison-chart.png. No back tanks (list v1.3). Sword is 3.2 m over all, not 3.2 m of blade: a longer one drags on the ground in its scabbard |
| 2027-01-01 | ITM-CHEST, ITM-PICKUP, ITM-MATS, ITM-DEBRIS, ITM-PROJ, MECH-CORE | `game/assets/models/items/` | Chest 5.2k triangles instead of 4k (opened in front of the camera). Core after Kite's pendant |
| 2027-01-01 | concepts for ENM-PALADIN, ENM-COLOSSUS, ENM-GRUNT, ENM-DRONE, CRT-A | `docs/concepts/`, `blender/concepts/` | Blockouts in Blender, chosen by Noa |
| 2027-01-01 | ENV-ROCK, ENV-CLIFF, ENV-PINE, ENV-BUSH, ENV-GRASS, ENV-RUINS, ENV-CASTLE, ENV-WINDMILL, ENV-BRIDGE, ENV-LOG, ENV-CAMP, ENV-FENCE (part), SHARED-RUINKIT2 (part) | `game/assets/models/env/` | Reference: art/concept/gameplay-flight.png, gameplay-combat.png. Foliage atlas rendered from own Blender geometry (`blender/env/atlas.py`), ten own surface recipes `env_*.ptex`. No foreign material |
| 2027-01-01 | ENM-PALADIN, ITM-SHARDS, CIN-SHATTER | `game/assets/models/enemies/iron_paladin.glb`, `shield_shard_*.glb`, `shatter_*.glb` | Concept A chosen by Noa (`docs/concepts/`). 120k triangles in the file, 90k shown at once; the rest are the broken versions |
| 2027-01-01 | ENM-CLAW | `game/assets/models/enemies/crimson_claw.glb` | Reference: art/mechs/enemy-elite-crimson-claw.png. 5.0 m to the crest, horns reach 5.5 m |
| 2027-01-01 | ENM-RAPIER | `game/assets/models/enemies/blue_rapier.glb`, `blue_rapier_weapon.glb` | Reference: art/mechs/enemy-elite-blue-rapier.png |
| 2027-01-01 | SHP-EXT, SHP-DOORS, SHP-HANGAR, SHP-CRADLE, SHP-PROPS, SHP-CARGO | `game/assets/models/ship/` | Reference: art/concept/scale-reference-airship.png. Hangar kit 13k triangles, the assembled `hangar.glb` 90k. The hangar is deeper than the gondola: switch scenes at the gate |
| 2027-01-01 | CHR-KITE, CHR-KITE-HEADSET | `game/assets/models/characters/` | Reference: art/characters/pilot-kite.png. Hair locks drawn over that picture by script, then given depth. 39.7k triangles plus 2.9k headset, 13 shape keys, no image files, no generator. Own toon shader set, see docs/CHARACTER_SHADING.md |
| 2027-01-01 | MECH-FALKE (rig, 8 parts, cloth, spear, winch and anchor) | `game/assets/parts/falke/` | Reference: art/mechs/mech-comparison-chart.png. No back tanks (list v1.3). 90.1k triangles. Damage, inner hull and `trophy_mount` of list v1.4 and v1.5 still missing |
| 2027-01-01 | MECH-BASTION (rig, 8 parts, cape, hammer, shield) | `game/assets/parts/bastion/` | Same reference. No back tanks; the copper boilers on the shoulders are separate files (`default_boiler.glb`) until Noa decides. Same open points as Falke |
| 2027-01-01 | ENM-COLOSSUS | `game/assets/models/enemies/forge_colossus.glb` | Concept C chosen by Noa. 150k triangles shown, 218k in the file with the broken versions |
| 2027-01-01 | ENM-MOB, -SPEAR, -CMDR, -SHIELD, ENM-HAMMER, ENM-CANNON, ENM-TURRET | `game/assets/models/enemies/mob_*.glb`, `hammer_captain*.glb`, `siege_cannon.glb`, `catwalk_turret.glb` | References: art/mechs/, art/concept/. Crowd soldiers have `_lod1` files |
| 2027-01-01 | ENM-GRUNT, ENM-DRONE, CRT-A | `game/assets/models/enemies/steam_lancer*.glb`, `wasp_drone.glb`, `game/assets/models/creatures/iron_boar.glb` | Concepts C chosen by Noa. Boar after wild boar photos (looked at only, nothing copied) |
| 2027-01-01 | M2-FOUNDRY, M2-CRANE, M2-RAIL, M2-RAILBRIDGE, M2-FURNACE, M2-STACKS, M2-SMELTER, M2-ROCKS (part) | `game/assets/models/mission2/` | Four sets are 3 to 5 % over their triangle budget. The level must call `materials/works_materials.gd` once |
| 2027-01-01 | M3-FORTRESS | `game/assets/models/mission3/` (deck, under, keel, bridge, platform, wall, tower, gate, lift, dock_mooring) | Own design in the style of art/concept/scale-reference-airship.png. 79.9k triangles for one of each piece. First version built by DeepSeek V4.1 Flash, rebuilt by Claude Opus 5.6 |
| 2027-01-01 | M3-ARENA | `game/assets/models/mission3/arena_*` | Mood: background of art/mechs/enemy-elite-blue-rapier.png. 40.0k triangles for one of each piece. First version built by DeepSeek V4.1 Flash, rebuilt by Claude Opus 5.6 |
| 2027-01-01 | M3-DOCKPROPS | `game/assets/models/mission3/enemy_airship*.glb`, `dock_*.glb` | Own design. 30.0k triangles without the far version |
| 2027-01-01 | M3-CLOUDS | `game/assets/models/mission3/cloud_*`, `storm_*.gdshader`, `review_storm_sky.gdshader`, `game/src/systems/StormSky.gd` | Own design, procedural at run time, no image files. 80 triangles per piece (hull of a marched volume). Rebuilt by Claude Opus 5.6 |
| 2027-01-01 | M2-ROCKS, ENV-FENCE (rest), far grass | `game/assets/models/env/gorge_*`, `fence_wattle`, `fence_gate`, `milestone`, `haycart`, `grass_lod` | Built by DeepSeek V4.1 Flash, scenes corrected by Claude Opus 5.6 |
| 2027-01-01 | concepts for ENM-AETHERCORE, CRT-B | `docs/concepts/`, `blender/concepts/` | Blockouts built by DeepSeek V4.1 Flash. Noa has not chosen yet |
| 2027-01-01 | MECH-KLINGE and MECH-BASTION, list v1.5: damage, inner hull, `trophy_mount` bones, MECH-KLINGE-PLATES, MECH-BASTION-PLATES | `game/assets/parts/klinge/`, `game/assets/parts/bastion/`, `mech_part.gdshader` | 82.3k and 110.9k triangles. Damage comes from vertex data and the shader instead of a `_wear.png`. First damage version by DeepSeek V4.1 Flash, rebuilt by Claude Opus 5.6 |
| 2027-01-01 | MECH-FALKE, list v1.5: damage, inner hull, `trophy_mount` bones, MECH-FALKE-PLATES | `game/assets/parts/falke/` | 92.5k triangles. Same damage system as Klinge and Bastion |
| 2027-01-01 | TRO-HAMMERSCHLAG, TRO-AUFWIND, TRO-GLUTKLINGE, TRO-KESSELDRUCK, TRO-FUNKE, TRO-KLINGENTANZ, ITM-REPAIR, ITM-REPAIR-EMPTY, SHP-REPAIRSTATION, SHARED-RUINKIT2 (rest) | `game/assets/models/trophies/`, `items/repair_gel*.glb`, `ship/repair_station.glb`, `env/` (vault_collapsed, bridge_pier_ruin, statue_base, retaining_wall) | Own designs after the model list. First versions by DeepSeek V4.1 Flash, rebuilt by Claude Opus 5.6. The station is 4.0 m tall instead of 3 m, otherwise it does not reach Klinge's chest |
| 2027-01-01 | ENM-HULK | `game/assets/models/enemies/hulk_*.glb`, `hulk.tres`, `hulk_grime.gdshader` | Three wrecks made from the builders of the player mechs, 13.5k to 14.9k triangles, each with a far version |
| 2027-01-01 | ENV-FENCE (third post) | `game/assets/models/env/post_tether.glb` | Own design |
| 2027-01-01 | concepts for MECH-KLINGE, MECH-FALKE, MECH-BASTION, ALT1 and ALT2 | `docs/concepts/alt_*.jpg`, `blender/concepts/alt*.py` | Blockouts built by Claude Opus 5.6. Noa has not chosen yet |
| 2027-01-01 | concepts for CHR-CAPTAIN, CHR-MECHANIC, CHR-SQUAD-A/B, CHR-CREW and the people kit | `docs/concepts/npc_*.jpg`, `blender/characters/npc*.py`, `toon_drape`, `toon_twill`, `toon_hair_pale`, `toon_hair_warm` | Design studies built by Claude Opus 5.6 as Blender Python builders. Noa has not chosen yet |
| 2027-01-01 | ENM-MOB, ENM-MOB-SPEAR, ENM-MOB-SHIELD, ENM-MOB-CMDR (second version) | `game/assets/models/enemies/mob_*.glb`, `blender/enemies/soldiers.py` | Redesigned by Claude Opus 5.6 as Blender Python builders after Noa's review ("unspannend"); banner sign is a flame above an anvil |
| 2027-01-01 | ENM-AETHERCORE | `game/assets/models/enemies/aether_core_boss.glb`, `core_shard_*.glb`, `aether_core.gdshader`, `blender/enemies/aethercore.py`, `aethercrystal.py` | Concept B, modelled by Claude Opus 5.6 as Blender Python builders, no image or mesh generator |
| 2027-01-01 | CRT-B | `game/assets/models/creatures/sabre_cat*.glb`, `creature_*.gdshader`, `blender/creatures/` | Concept C without its war gear (Noa: creatures are flesh), modelled by Claude Opus 5.6 as Blender Python builders |
| 2027-01-01 | ENM-HAMMER (second version) | `game/assets/models/enemies/hammer_captain.glb`, `hammer_captain_hammer.glb`, `blender/enemies/hammer.py` | Redesigned by Claude Opus 5.6 as Blender Python builders after Noa's review; anvil relief instead of the rune |
| 2027-01-01 | ENM-GRUNT, ENM-DRONE (second version) | `game/assets/models/enemies/steam_lancer*.glb`, `wasp_drone*.glb`, `wing_membrane.gdshader`, `blender/enemies/grunt.py`, `drone.py`, `rigkit.py` | Redesigned by Claude Opus 5.6 as Blender Python builders after Noa's review; no army rune on either |
| 2027-01-01 | ENM-PALADIN, ITM-SHARDS (second version) | `game/assets/models/enemies/iron_paladin.glb`, `shield_shard_*.glb`, `blender/enemies/paladin*.py`, `shatter.py` | Redesigned by Claude Opus 5.6 as Blender Python builders after Noa's review |
| 2027-01-01 | CRT-A (second version), CRT-B (face) | `game/assets/models/creatures/great_boar*.glb`, `sabre_cat*.glb`, `creature_boar*.tres`, `blender/creatures/` | Creatures of flesh, blood and hair (Noa), modelled by Claude Opus 5.6 as Blender Python builders. `iron_boar` with its armour plate was removed |
| 2027-01-01 | ENM-CANNON, ENM-TURRET (second version) | `game/assets/models/enemies/siege_cannon*.glb`, `catwalk_turret*.glb`, `blender/enemies/guns.py`, `gunkit.py`, `siegegun.py`, `vulture.py` | Redesigned by Claude Opus 5.6 as Blender Python builders after Noa's review; no army rune on either |
| 2027-01-01 | MECH-FALKE-ALT1 | `game/assets/parts/falke/*/alt1.glb`, `blender/mechs/falke_alt1.py` | Concept B "Storm rigger", modelled by Claude Opus 5.6 as Blender Python builders |
| 2027-01-01 | MECH-KLINGE-ALT1, MECH-BASTION-ALT1, MECH-FALKE-ALT2 | `game/assets/parts/klinge/*/alt1.glb`, `game/assets/parts/bastion/*/alt1.glb`, `game/assets/parts/falke/*/alt2.glb`, `blender/mechs/klinge_alt1.py`, `bastion_alt1.py`, `falke_alt2.py` | Concepts "Tiltmaster", "Glacis" and "Wasp loot", modelled by Claude Opus 5.6 as Blender Python builders |
| 2027-01-01 | MECH-BASTION-ALT2 | `game/assets/parts/bastion/*/alt2.glb`, `blender/mechs/bastion_alt2.py` | Concept C "Anvil loot", modelled by Claude Opus 5.6 as Blender Python builders |
| 2027-01-01 | MECH-KLINGE-ALT2 | `game/assets/parts/klinge/*/alt2.glb`, `blender/mechs/klinge_alt2.py` | Concept C "Lancer loot", modelled by Claude Opus 5.6 as Blender Python builders |
| 2027-01-01 | PRP-COCKPIT | `game/assets/models/characters/cockpit.glb`, `blender/characters/cockpit.py` | Cockpit interior with seat and controls, modelled by Claude Opus 5.6 as Blender Python builders |
| 2027-01-01 | MECH-BASTION-ALT2 (helm) | `game/assets/parts/bastion/helm/alt2.glb`, `blender/mechs/bastion_alt2.py` | Hammer head on the crown removed after Noa's review, plain riveted crown plate instead; Claude Opus 5.6 |
| 2027-01-01 | Army sign on ENM-MOB, ENM-COLOSSUS, mission 3 banner, gate and enemy airship | `blender/enemies/lowpoly.py` (`RUNE`), `mob_*.glb`, `forge_colossus.glb`, `arena_banner.glb`, `fortress_gate.glb`, `enemy_airship*.glb` | Old rune replaced by a flame above an anvil on Noa's decision; Claude Opus 5.6 |
