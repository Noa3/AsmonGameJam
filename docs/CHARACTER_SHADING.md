# Character shading

People are anime, everything else is realistic PBR (Noa, 2027-01-01). This is the shader set for Kite and for
every NPC. No script is needed: assign the materials, light the scene as usual.

```
game/assets/shaders/toon_part.gdshader        one shader, `kind` picks the surface
game/assets/shaders/toon_outline.gdshader     ink line, next pass of the materials
game/assets/shaders/toon_filmic.gdshaderinc   way back through the AgX tone mapper
game/assets/materials/toon_*.tres             skin, hair, cloth, leather, metal, eye, crystal, outline
blender/characters/charkit.py                 writes the vertex data below; kite*.py shows its use
```

The importer (`assign_materials.gd`) gives a mesh its material by the material name in the `.glb`: `toon_skin`,
`toon_hair`, `toon_cloth`, `toon_leather`, `toon_metal`, `toon_eye`, `toon_crystal`.

## What the light does

| Part | How |
|---|---|
| Shade | Two tones with a slightly soft border. Each material multiplies its shade with its own colour (`shade_tint`): warm on skin, cool violet on cloth and hair. Never grey |
| Second step | `deep_tint`, only where the occlusion in the model is below `deep_range`: deep folds, under straps |
| Scene light | Light colour, energy, shadows and sky tint everything. Lamps add up, shade gets a small share (`shade_level`). Ambient is even all round (`flat_ambient`) for skin, hair and cloth, real for metal |
| Face | Shadow shape comes from an egg-shaped normal in head space, with the height of the light damped (`face_height`). Nose wedge, lit cheek triangle and nose light are drawn in face coordinates and follow the light |
| Hair | Ring of light: soft above, torn into strands below, slides with the camera height (`ring_follow`). Thin dark strand lines. Red tips are vertex colour |
| Leather, metal | Roughness, specular lobe, real reflections, grain from the shared detail textures (`SurfaceLibrary`) |
| Rim | From the normal, only on the side a light reaches, in the colour of that light |
| Ink | Inverted hull in a dark tone of the local colour. Width = `COLOR.a`, steady in pixels between 0.25 and 2.6 mm |
| Eyes | White set back as a dish, iris a bowl on the eye bone (real parallax), glints in front, lash shadow in the colours |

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
| `UV` | metres on the surface. Hair: x = lock number + place across (0..1), y = place in the ring (0.5 = middle, 0 = never). Face: x, height in metres from the middle of the eye line |
| `UV2` | occlusion, specular response |
| `UV2` on a face | 2 + octahedral normal in head space (x her left, y up, z front). Values above 1.5 switch the face shading on |
| `TANGENT` on a face | the head's left-hand direction laid on the surface |

Normal and tangent are skinned, their head-space values are in `UV2`. Comparing both gives the shader the turn of the
head, so forward and right vectors need no bone script. `charkit.write_face_frame()` adds the tangent after the
Blender export, because Blender can only write MikkTSpace tangents.

## New character

1. Build pieces with `charkit.piece(...)`, collect them in a `Kit`, `kit.bake_ao()`, `kit.objects()`, `export()`, `write_face_frame()`.
2. Face pieces get `face=head normal`, `nrm=` the same normal and `nk=1`. Both must be equal or the head turn is wrong.
3. Locks of hair: one number each in `UV.x`. Drawn folds: `charkit.folds()` gives shape and crease.
4. Recolour without a new model: duplicate a material and set `tint`.
5. Check: `tools/review.sh files=... sun=-70` (turns the sun), `lamps=1` (hall without sun), `keys=blink_l:1`, `turns=Head:0;40;0`.

Known limit: GodotN does not compile a shader with `render_mode shadows_disabled` while soft sun shadows are on
(`quick_hash` missing), so the outline keeps shadows on and ignores them.
