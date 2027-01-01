# AEGIS modelling guide

How the 3D models are made, checked and looked at. Read this before adding a model. The list of
models, sizes and budgets is `docs/model-list.md` (copy of Noa's list) and `docs/model-status.csv`.

## Principle

Classical hard-surface modelling in Blender, written as Python builders: the same script always gives
the same file, so a fix never means starting over. Results are finished assets (`.glb` and `.blend`);
the game never builds shapes at run time.

No image files are shipped for machines. Each vertex carries its surface, and one shader reads it:

| Vertex data | Meaning |
|---|---|
| `COLOR.r` | ray-traced ambient occlusion (dirt collects there) |
| `COLOR.g` | 1 on chamfers: worn, bright edges |
| `COLOR.b` | surface id / 255, see `blender/lib/aegis/palette.py` |
| `COLOR.a` | random value per piece |
| `UV` | metres on the surface (tiling textures) |
| `UV2` | plate size in metres; draws the gold inlay line along the border. 0 = no line |

The tiling textures come from Material Maker graphs (`game/assets/textures/recipes/*.ptex`, a few KB
each, written by `tools/textures/build_recipes.py`). `SurfaceLibrary` lets the `noa_textures` add-on
render them on the player's GPU at the first start and keeps them in `user://`. After changing recipes or
the add-on run `tools/check_export.sh`: it proves that the textures also appear in an exported game.

## Look (Noa, 2027-01-01)

- **Machines, enemies, creatures, buildings and nature: realism before style.** Believable construction,
  real plate thickness, natural wear, physically plausible colour and roughness. No fat toy-like bevels,
  no painted highlights, no flat neon areas; glow is small and hot.
- **People (Kite, and NPCs if the game needs them): anime shading in the style of Zenless Zone Zero and
  similar games.** Own designs only. See `docs/CHARACTER_SHADING.md` once the character kit is in.

- Metal is judged by what it mirrors. `review.sh` has a cloudy sky for that; the game needs a sky or
  reflection probes with real contrast as well, or brass turns into flat paint.
- `plate()` shades its metal border as one rolled bead. Edge wear appears only where the `rubbed` mask of
  the shader allows it; do not add bright edge strips as geometry.

## Files

```
blender/lib/aegis/geo.py       primitives: plate, wrap, net, loft, lathe, tube, hose, box, prism, piston, hub, gem
blender/lib/aegis/mech.py      feather, ball joint, nozzle, tank, pipe, hand, sabaton, cape
blender/lib/aegis/rig.py       class skeletons, connector loops of the player mechs
blender/lib/aegis/palette.py   surfaces (ids, colours). Run it after a change: writes the shader include
blender/lib/aegis/ship.py      AO, export, report read back from the exported file
blender/lib/aegis/assets.py    generic builder for everything that is no player mech
blender/mechs/klinge.py        best example of a finished design
game/assets/shaders/mech_part.gdshader, game/assets/materials/{mech_part,machine}.tres
```

## Commands (from the repository root)

```
blender/run.sh blender/mechs/build_class.py -- klinge [slot ...]      # player mech
blender/run.sh blender/mechs/connectors.py                            # shared loops identical?
blender/run.sh blender/build_assets.py -- <category>/<module> [asset ...]
IMPORT=1 tools/review.sh out=/abs/dir mech=klinge views=q,180 rarity=1
IMPORT=1 tools/review.sh out=/abs/dir files=res://assets/models/items/x.glb person=1 views=q,back size=1200x900
```
`review.sh` imports changed files into GodotN and saves pictures without opening a window (about 5 s).
Options: `views=` front, q, ql, side, back, qb or any yaw in degrees; `pitch=`, `zoom=`, `at=x;y;z`
(Godot axes: y up, z towards the viewer), `pose=rest|stand|stride`, `rarity=0..2`, `wear=0..1`,
`thrust=0..1`, `primary=#hex secondary= tertiary=`, `name=` file name. One run at a time (lock).
With `files=`: `turns=bone:x;y;z,...` bends a skinned model, `tell=part,part` lights single body parts,
`broken=part,part` shows the damaged versions.

## Bosses

Use `Asset(parts={...}, bones={...})`: one rig, one skinned mesh per body part (torso, arm_l, arm_r, leg_l,
weapon ...). The engine lights a part 0.6 s before its attack (`tell_color`, instance shader parameter), so
every limb and weapon that attacks is its own part. A part that can break gets a second entry
`<part>_broken`: same place, torn open, bent, glowing edges. Names use small letters and underscores.
`blender/run.sh blender/check_insideout.py -- mechs/falke` finds closed pieces that face inwards; run it before handing a
module over. `loft()` turns bodies with two caps outwards by itself (`inward=True` keeps a room).

A part must not have the name of a bone: Godot keeps node names unique and would call the bone `head_2`, so
shared animations miss it. `extra={"part_suffix": "_part"}` exports such a part as `head_part` (`tell=head` still works).
Fragments that fly apart belong in `extra={"ao_apart": [{names}]}`, or their fracture faces come out black.

## Axes and rules

- Metres, Z up, the figure faces **-Y**, its left hand is **+X**. Origin on the ground between the feet.
- Every piece hangs on exactly one bone (`with b.bone("head"):`). Only capes, tails and cloth blend.
- Player mechs use material `mech_part` (recolourable: ivory = primary, gold and filigree = secondary,
  cloth_red = tertiary). Everything else uses `machine`. Enemies use iron, dark, gun, brass, gold.
- Mirror with `with b.mirrored():`; plates in a left/right loop need `flip=s < 0` when u runs the other way.

## How the plates work

`plate(P, us, vs, ...)` lays a quad grid on a patch `P(u, v)`: u to the character's left, v down. It adds
thickness, a raised metal border of constant width, chamfers and a back side. Put creases into `us`/`vs`.
- `wrap(surf, (a0, a1), top, bot, off)` puts the patch on a body surface. Angles in degrees: 0 front,
  90 character's left, 180 back. `top`/`bot` may be lists `[(u, s), ...]`: points, notches, chevrons.
- `body_surf(sections, n)` is that surface: `(s, z, half width, front depth, back depth[, cx, cy, keel])`,
  `n` 2 = round, 3+ = boxy.
- `net(rows)` is a patch from a control net: rows top to bottom, each from the character's right to left.
  A net listed from left to right needs `flip=True`. Inside-out plates look dark and lose their border.

## What good looks like

1. Silhouette first. Compare with the reference at the same yaw, then the big plates, then details.
2. Layers: dark frame, mechanics (pistons, hoses, hubs), armour plates above with overlap, trim, rivets.
3. Nothing floats, nothing ends in the air: brackets, hinges and hubs carry every plate.
4. Real geometry for everything that shows in the silhouette. Chamfers 3-8 mm on a 5 m machine, scale up.
5. Look at every picture yourself, at full size, from front, three-quarter and back, and in `pose=stride`.
   Fix what you see, then look again: at least three rounds.

Typical faults: closed-off normals (dark plate, missing border), plates that cut through each other,
bare tubes as limbs, gaps at ankle, elbow and neck, details of one size only, everything the same colour.

## Environment kit

```
tools/textures/env_recipes.py            ten tiling surfaces (env_*.ptex), rendered on the player's GPU
tools/review_surfaces.sh /abs/dir        contact sheets; `all cold` measures the time of the first start
blender/env/envlib.py                    noise, rock meshes, masonry (Wall, Opening), loose stones, timber beams
blender/env/{rocks,foliage,ruins,castle,windmill,props}.py     models -> game/assets/models/env/
blender/env/atlas.py                     the only image files: foliage atlas, 1024 px
SCENE=res://scenes/test/ValleyReview.tscn tools/review_surfaces.sh out=/abs/dir views=mech,castle soot=0
```

- Surfaces: table `ENV` in `palette.py` (own ids, `env_palette.gdshaderinc`), material `env`. Use
  `Build(name, env=True)` or `Asset(material="env")`; machine names and environment names never mix.
- `env_part.gdshader` maps rocks and single stones triplanar in object space (scale of an instance does not
  stretch them), masonry, boards and bark by UV in metres. Moss, earth, streaks and patches are placed in world
  space. `env.tres`: `moss_amount`, `dirt_amount`, `soot` (0.7 = gorge of mission 2), `wetness`, `water_line`,
  `streak_strength`, `macro_strength`. Terrain can use the same arrays: `SurfaceLibrary.apply_env_to(material)`.
- `foliage.gdshader`: COLOR.r occlusion, .g sway, .b phase, .a colour value; `gust_point` bends plants below thrusters.
  Needs MSAA for soft edges (alpha to coverage), works without.
- Trees: `pine_*` near, `pine_*_lod1` from about 30 m, `pine_*_far` (three crossed pictures) from about 90 m.
  After a change of a pine: build it, then run `atlas.py -- far` to renew its far picture.
- Ruins snap on the 2 m grid: walls start at the origin and run along +X, free pieces are centred (see `ruins.py`).
- `Wall`: `chips` sets how many arrises are broken, `mortar_step` the rows of uneven mortar. On a curved or tapering
  wall keep `mortar_step` at 1.3 m or less, otherwise the mortar cuts through the stones.
- **M3-FORTRESS, the sky fortress of Mission 3**: kit in `blender/mission3/` (`deck`, `keels`, `bridge`, `platform`,
  `structures`; shared parts in `common.py`), files in `game/assets/models/mission3/`, scene
  `game/scenes/test/FortressReview.tscn` and `m3_collision.json`, both written by `layout.py`. Deck grid 20 m and 10 m
  cells, origin in the middle of the cell on the walking surface (z = 0), outer edge of edge and corner modules towards
  -Y (engine +Z).
  - **Materials:** put `mission3/materials/fortress_stone.tres` on every surface with the `env` material and
    `fortress_iron.tres` on every `machine` surface. After the import both carry `env.tres` / `machine.tres`, so match by
    resource path, not by name; with the plain `env.tres` the paving grows moss.
  - **Paving:** level faces of `slate` and `ashlar` are drawn by `fortress_stone.gdshader`: lay them with `slabs()`, whose
    UV counts courses (`unit` = metres per course). Oil, puddles and patches lie in world space (`oil_amount`, `puddles`).
  - **Undersides:** every cell needs its `under_bay_20`, `under_bay_20_b` or `under_bay_10`, never turned, so that girders
    run through. The group `Lights` of the scene (lamps and the upward `CloudBounce` light) belongs to the look: without
    it the undersides are black.
  - **Keels:** origin on their flat top, 1.1 m below the deck. Blocks, bites, walls and tie rods are tables in `keels.py`.
  - **Gate:** stands on the deck, origin 4.8 m in front of the edge.
  - **Finale platform:** `deck_round_edge` (r 30 to 65 m, 18 degrees, origin at the platform centre) around
    `finale_floor`, the seat of the duel court (`arena.py`), 60 m across with its top at **z = -0.035 m**, so that the
    marble ends flush with the ring. The platform lies at **engine height Y = +8 m**. `arena=1` shows both together.
- A flat stone on a round tower sinks into it: give `Wall` the `radius`. Joints deeper than 2 cm or chamfers above
  2 cm look like toy bricks. Occlusion of tall quads smears: split them (`dz`).
