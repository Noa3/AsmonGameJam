# Character shading

People are anime, everything else is realistic PBR (Noa, 2027-01-01). Style target: the way of shading of Zenless
Zone Zero and similar games. Only the way of shading is taken over; model, colours and shader are our own.

**The path for Kite and every NPC is `toon_part` + `toon_outline` + `toon_filmic`.** No script is needed: assign the
materials, light the scene as usual.

```
game/assets/shaders/toon_part.gdshader        one shader, `kind` picks the surface
game/assets/shaders/toon_outline.gdshader     ink line, next pass of the materials
game/assets/shaders/toon_filmic.gdshaderinc   way back through the AgX tone mapper, included by both
game/assets/materials/toon_*.tres             skin, hair, cloth, softleather, leather, metal, eye, crystal, outline
blender/characters/charkit.py                 writes the vertex data below; kite*.py shows its use
```

The importer (`assign_materials.gd`) gives a mesh its material by the material name in the `.glb`.

| Material | Used for | `kind` |
|---|---|---|
| `toon_skin` | face, neck, ears, fingers; draws the face shadow | Skin |
| `toon_hair` | all hair, ring of light and strand lines | Hair |
| `toon_cloth` | tight suit, seams: no drawn folds | Cloth |
| `toon_softleather` | jacket, trousers: drawn folds and a soft sheen | Cloth |
| `toon_leather` | belts, boots, gloves, ear cups: firm leather with grain | Leather |
| `toon_metal` | buckles, zips, brass | Metal |
| `toon_eye` | iris, white, lashes, brows, inside of the mouth: no ink line | Eye |
| `toon_crystal` | pendant: lit facets, glows | Crystal |
| `toon_outline` | next pass of all but eye and crystal | - |

**Old set, do not use for new work:** `anime_character.gdshader`, `anime_outline.gdshader`, `AnimeToon.gd` and
`docs/ANIME-SHADER.md` were written for placeholder figures before the model existed. They can be deleted once the
intro uses the real model (`MechStandIn.gd` and `run_start_tests.gd` still refer to them). `AnimeFaceDriver.gd` stays:
`KiteModel` uses it for blinking and expressions.

## Kite in a scene

```gdscript
var kite := KiteModel.create()          # game/src/intro/KiteModel.gd, loads kite.glb
add_child(kite)
kite.set_expression(&"smile")           # neutral, smile, determined, angry, surprised, sad; she blinks by herself
kite.relaxed()                          # idle stance; kite.relaxed(false) goes back to the A-pose
```

- `kite.skeleton` has the names of Godot's humanoid profile plus chains for hair (`hair_sweep_1..3` is the blown
  hair), jacket, collar, pendant and visor. The model faces +Z.
- `KitePose.RELAXED` holds the stance as degrees about the model axes, parents first; `RELAXED_HIPS_SHIFT` moves the
  pelvis over the standing leg. Weight on her left leg, left hip higher, shoulders tilted the other way, both soles
  flat. The leg angles are solved for these hips: change the hips and the legs must be solved again.
  `tests/run_kite_tests.gd` checks height and tilt of both feet.
- A bone pose in Godot contains the rest rotation. Go back with `reset_bone_poses()`, never with identity.
- `kite_headset.glb` is the headset alone. In `kite.glb` it is the mesh `kite_headset`; hide it there if it is not needed.

## What the light does

| Part | How |
|---|---|
| Shade | Two tones with a slightly soft border. Each material multiplies its shade with its own colour (`shade_tint`): warm on skin, cool violet on cloth and hair. Never grey |
| Second step | `deep_tint`, only where the occlusion in the model is below `deep_range`: deep folds, under straps |
| Scene light | Light colour, energy, shadows and sky tint everything. Lamps add up, shade gets a small share (`shade_level`). Ambient is even all round (`flat_ambient`) for skin, hair and cloth, real for metal |
| Face | The shadow is drawn, not computed from the surface: `turns_dark_at()` in the shader gives every face point the light angle at which it turns to shade. Details below |
| Hair | Ring of light: soft above, torn into strands below, slides with the camera height (`ring_follow`). Thin dark strand lines. Red tips are vertex colour |
| Leather, metal | Roughness, specular lobe, real reflections, grain from the shared detail textures (`SurfaceLibrary`) |
| Rim | From the normal, only on the side a light reaches, in the colour of that light |
| Drawn folds | `fold_depth` > 0: broad bulges with narrow valleys from noise in `UV` metres, no texture. They bend the normal, so light and shade move with the sun. Strength per vertex = specular response in `UV2.y`: 0 at ribs and seams, 0.4 on the body, 0.95 on the sleeves. Wrap `UV.x` back and forth round a limb, a jump would show as a line |
| Sheen | `sheen`: light patches in the cloth's own colour, soft leather instead of wet rubber |
| Crystal | Facets lit from the upper left plus one random value per facet. AgX bleaches bright turquoise, so the colour sits in the dark and middle facets and only a few are bright enough to bloom |
| Ink | Inverted hull in a dark tone of the local colour. Width = `COLOR.a`, steady in pixels between 0.25 and 2.6 mm |
| Eyes | White set back as a dish, iris a bowl on the eye bone (real parallax), glints in front, lash shadow in the colours |

## Faces

Two families of features live in `kite_face.py`: `level` (default: corners almost level, open lid, clear fold, nose with a bridge) and `almond`
(`Face(eyes="almond")`, East Asian people, today only the marshaller). Without the switch a whole cast looks related.

- **Shade:** `turns_dark_at()` works in face millimetres. Up to about 40 degrees of sun the face stays nearly all lit, then the border
  bends round brow, cheek and mouth. `face_shape` = strength of the bends, `cheek_light` = small patch below the far eye.
- **Cast shadows:** `LIGHT_VERTEX` moves the lookup of the whole face to one point `shadow_reach` in front of it. Hair and nose throw no
  patches, the shade of a mech darkens the face evenly. Skin with face data (also a bald skull) needs `face=` and face UV.
- **Lamps:** `lamp_limit` caps near lamps on skin and eyes, otherwise the cockpit lamp bleaches the face.
- **Brows:** `UV.x` on `toon_eye` = metres the brow is pulled towards the camera (`brow_pull`), so Kite's brows read through the fringe.
  A shader that writes `POSITION` for some vertices has to write it for all.
- **Numbers:** `kite_face.STYLE` (eyes, lash, brow, mouth), `npc_face.Face` for everyone else. Men: `lash` about .35, `flick` 0.
  Call `F.fit_eye()` after any change of `F.features`: it places the eyeball behind the lids.
- **Life:** `KiteModel.idle_gaze` (on with `relaxed()`) adds small eye movements. Trial build: `kite.py -- out=<abs dir>`.

## Colours and the tone mapper

Vertex colours are the colours you want to **see**. AgX turns red to orange and skin to grey, so the shader sends
each colour back through that curve (`filmic_match`). Set `filmic_match` to 0 in the materials and the outline if the
game ever uses a linear tone mapper. `brightest` keeps skin below the glow threshold. A sun of energy 1.9 plus sky is
exposure 1 on the lit side; change `key_level` and `ambient_level` together if the game's sun is much different.

## Data in the model

| Vertex data | Meaning |
|---|---|
| `COLOR.rgb` | colour as sRGB values (the shader decodes them; 8 linear bits are too coarse for dark hair) |
| `COLOR.a` | width of the ink line, 0 = none (inside of eyes and mouth) |
| `UV` | metres on the surface. Hair: x = lock number + place across (0..1), y = place in the ring (0.5 = middle, 0 = never; such locks also get fainter strand lines). Face: x, height in metres from the middle of the eye line |
| `UV2` | occlusion, specular response |
| `UV2` on a face | 2 + octahedral normal in head space (x her left, y up, z front). Values above 1.5 switch the face shading on |
| `TANGENT` on a face | the head's left-hand direction laid on the surface |

Normal and tangent are skinned, their head-space values are in `UV2`. Comparing both gives the shader the turn of the
head, so forward and right vectors need no bone script. `charkit.write_face_frame()` adds the tangent after the
Blender export, because Blender can only write MikkTSpace tangents.

## New character

1. Build pieces with `charkit.piece(...)`, collect them in a `Kit`, `kit.bake_ao()`, `kit.objects()`, `export()`, `write_face_frame()`.
2. Face pieces get `face=head normal`, `nrm=` the same normal and `nk=1`. Both must be equal or the head turn is wrong.
3. Hair after a picture: fit its camera once (`kite_hair.Picture`, from eyes, nose, mouth, chin), then write each lock as
   pixel x, y, width. `on_form` lays fringe locks on the head, `lift` gives blown locks a depth. Blown locks use
   `free=True`: rounded normals, light upper half, dark lower half. One number per lock in `UV.x`. Drawn folds: `charkit.folds()` gives shape and crease.
4. Recolour without a new model: duplicate a material and set `tint`.
5. Check: `tools/review.sh files=... sun=-70` (turns the sun), `lamps=1` (hall without sun), `keys=blink_l:1`, `turns=Head:0;40;0`.

Checked on 2027-01-01 with the review scene: ink line at 1, 3 and 10 m and 1080 lines, six sun angles, lamps only, all
expressions, sitting, arms up, beside Klinge.

Known limits: no physics for hair and jacket yet, the chains are ready for it. A pure #19d3cf is outside of what AgX can
show; the crystals come close by contrast and glow. GodotN does not compile a shader with `render_mode shadows_disabled` while soft sun shadows are on
(`quick_hash` missing), so the outline keeps shadows on and ignores them.
