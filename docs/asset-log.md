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
