# Anime shader for Kite and NPCs (old set)

> Superseded by `docs/CHARACTER_SHADING.md`: Kite and NPCs use `toon_part`, `toon_outline` and `toon_filmic`.
> This set stays only until the intro uses the real model. `AnimeFaceDriver` is still in use.

Only people are anime (GDD §2). Mechs, world and airship stay realistic PBR. Style reference is
the look of games like Zenless Zone Zero; nothing is copied, the shader is our own.

Files: `game/assets/shaders/anime_character.gdshader`, `anime_outline.gdshader`,
helpers `src/intro/AnimeToon.gd` (materials) and `src/intro/AnimeFaceDriver.gd` (face vectors, blink, expressions).

## How it fits the realistic light
- Reacts to the real scene lights: colour, energy, cast shadows (ATTENUATION) and ambient.
- `light_influence` (0.75) blends between a fixed white light and the scene light, `max_light` caps a hot sun so the
  cel look does not blow out. `ambient_floor` adds a painted shadow colour so shadows never go black or grey.
- Several lights never double the shadow colour: the ramp's darkest entry is a constant floor, each light adds only the lit difference.
- Stylised hard specular (light map R) and a soft rim on the lit side.

## What the model needs (modelling list v1.6)
| Asset | Use |
|---|---|
| Closed mesh, vertex COLOR.r = line width (1 = full, 0 = none) | inverted-hull outline pass |
| Soft normals on face and hair | clean shading and outline |
| `albedo_tex` flat painted, no baked light | base colour |
| `light_map` R = specular mask, G = shadow bias (0.5 neutral), B = material id / 3, i.e. grey 0, 85, 170, 255 (0 skin, 1 cloth, 2 hair, 3 metal) | detail and ramp row |
| `face_sdf` face shadow map, authored for light from the character's right, shader mirrors it for the left | clean nose/cheek shadow |
| Eye layers (white, iris, highlight) as separate materials via `AnimeToon.eye_layer` | unlit, never greyed |
| Shape keys `blink, smile, angry, surprised, sad, mouth_open` | `AnimeFaceDriver.set_expression()` |
| Head node (−Z forward, +X right) | `AnimeFaceDriver.head` feeds the face shader |

Ramp: `AnimeToon.default_ramp()` is generated (256 x 4). The art side can replace it with a painted PNG (same layout, rows = material id).

## Known gaps, not done yet
- Eyebrows visible through hair (needs a stencil or depth trick, wants the real hair mesh to tune).
- Looks only checked on placeholder boxes so far. Needs a real Kite mesh for tuning.
