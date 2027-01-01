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
| `UV3`, `UV4` | exposure to tearing and place of the nearest wound, imported as `CUSTOM0` (see damage channels) |

## Damage channels (model list 4.7b; no image files)

The damage channels of the model list are carried by the vertex data and the detail texture arrays, not by a
`_wear.png`. Damage has a hierarchy: one to three large wounds per part, a handful of gouges and dents, fine scratches
and chips along the borders, calm metal in the player's colour in between.

| `CUSTOM0` | From | Meaning |
|---|---|---|
| `.x` | `UV3.x` | exposure: 0 protected, 0.1 inner hull and machinery, 1 outer plate |
| `.yz` | `UV3.y`, `UV4.x` | place in the frame of the nearest wound, 1 = its edge |
| `.w` | `UV4.y` | `4 * seed + 2 + depth`; 2 = mech part without a wound, 0 = no mech (enemies, items: old look) |

- **R wear**: scratches, chips at plate borders, soot; from the first damage on. **G**: dents, gouges, cracks that run
  from the wounds. **B**: torn holes. A wound shows as a dent with soot and cracks before it opens; the tears of a part
  open one after the other at wear .56, .67, .78, .89 (`late` 0..3). At 0.5 there is no hole yet.
- A tear goes through everything that belongs to the plate (border, back, rivets) and through the plates below it. The
  shader looks along the view ray for the broken face, so the plate has a visible thickness without geometry.
- **Placing wounds:** `place = b.plate(...)`, then `b.wound(place(u, v), rx, ry, rot=, late=)`, or a matrix with +Z out
  of the surface (`hit()` in `klinge.py`). A part without any gets one to three by itself (`Build.auto_wounds`; the part's
  name is the seed). Ornaments on a plate need `piece["armour"] = True`, or they float over the hole.
- Protected (`UV3.x = 0`): connector bands with a guard ring, crystal and frame, trophy seats with .17 m * k around them.

`repair_ratio` (uniform) or `part_repair` (per instance, -1 = material): gel spreads (0 to .45), spans the holes like a
skin while cracks and holes close below it (.35 to .85) and fades (.55 to 1). At 1 the part looks like `wear * 0.45`
(`REPAIR_KEEP`): then set `part_wear` to that value and `part_repair` to 0, and nothing jumps.

## Trophy mounts (model list 4.7c)

Every player mech skeleton carries one bone per reward slot:

| Slot | Bone name | Parent bone | Position | Size factor |
|---|---|---|---|---|
| torso | `trophy_mount_torso` | `spine_upper` | front, belly below the crystal diamond | k |
| l_shoulder | `trophy_mount_l_shoulder` | `shoulder.L` | front of the left shoulder plate | k |
| l_arm | `trophy_mount_l_arm` | `upper_arm.L` | left UPPER arm, outer side | k |
| r_arm | `trophy_mount_r_arm` | `forearm.R` | right forearm, outer side | k |
| l_leg | `trophy_mount_l_leg` | `shin.L` | left calf, outer side | k |
| r_leg | `trophy_mount_r_leg` | `shin.R` | right shin, outer side | k |

`k = height / 5` (Klinge 1.0, Falke 1.4, Bastion 1.8). Conventions:

- **Bone axes (Godot bone local axes, same in exported glb):** `+Z` points out of the surface, `+Y`
  points up along the limb (along the model's +Y), `+X` = `Y × Z`. A trophy attached with
  `BoneAttachment3D` uses its own +Z as the normal of its back plate and its +Y as "up".
- **Free mounting patch:** a clean, flat to slightly curved armour plate of at least
  `0.25 m * k` × `0.25 m * k` around the bone head, same ivory material as the rest of the armour
  (recolourable), gold trim only at its outer border, no rivets, ornaments, seams or inlay line inside.
  It never tears (protected) and the inner hull does not break through it.
- **Scale:** the six trophy pieces are modelled once in Klinge scale (0.3-0.6 m tall) and scaled by `k`
  in engine; the pad sizes above already account for it.
- **Klingentanz on Falke and Bastion is turned by 180 degrees** around the bone's Z axis (blades up), because the winch and
  the elbow plates are below the seat; on Klinge the blades point down. The game must do the same: table `TROPHY_ROLL` in
  `ModelReview.gd`. With the arm raised 60 degrees sideways it still touches the shoulder of both.
- The mount points live in each mech module's `mounts()` function and are passed to `rig.build_rig`. Turn them with the same
  matrix as the part (`arm_matrix`, `leg_matrix`), then run `blender/run.sh blender/mechs/check_mounts.py -- klinge`: it
  measures bone and seat in the exported files. The axes of a bone are always at right angles and prove nothing.
- `hull.pad` builds the seat: chamfered plate, slim border, recessed seat, four bolt holes. Put it 14 to 20 mm above a plate that
  is large enough to carry it, not across a gap between two plates.

- `trophyfit=1` prints crossings with other parts by name and with the part below (12 mm above the pad), as a box in the
  space of the trophy. Test all three classes, also with `pose=stride` and a bent elbow (`turns=forearm.L:-95;0;0`).

## Aether gel

`repair_gel.gdshader` draws everything inside a glass cylinder from its outside alone: wall, fill level, surface, bubbles.
It serves the cartridge (`repair_gel.tres`, `repair_gel_empty.tres`) and the tank of the repair station
(`repair_gel_tank.tres`). A new vessel needs its own `.tres` with `axis_at`, `radius`, `level_lo`, `level_hi` in model space
(Godot axes) and a line in `assign_materials.gd`; leave the colours alone, so that the gel is the same everywhere.

## Damage and inner hull in the builders

- `with b.expose(0):` protects the pieces built inside (default exposure is 1).
- Inner hull: `aegis.hull` builds ribs, pipes, cables and pistons under the outer plates with exposure 0.1, which lifts
  them out of the shadow behind a hole. Limb cores and covered shells without paint count as inner hull by themselves.
  Leave 4 to 8 cm between shell and plate, or the ribs are too flat to read. At most ~10 % of the part's triangles.
- Loose plates: list `PLATES` in the mech module, exported to `parts/<class>/plates/plate_n.glb`; show them with
  `part_wear` of about 0.6.
- Connector bands (`rig.connector`) and crystals (`geo.gem`) are protected automatically; a guard pass
  in `Build.to_object(protect=...)` zeroes exposure near every connector loop.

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

### Exciting and detailed (Noa, 2027-01-01, binding)

Noa finds many finished models unexciting. What the review of all of them in one light showed: enemies in one grey tone,
large empty facets, no cloth or leather, stiff symmetrical figures, empty courtyards. A model is accepted only if:

- **One idea** makes it memorable and is visible at 15 m: a silhouette, a pose, a weapon, a story. Name it in the module header.
- **Three values, three materials.** At playing distance there is a clear dark, middle and light zone and at least three
  material families (for example blackened steel, aged brass, oxblood cloth, leather, bone, hot iron). Never one grey.
- **Three sizes of form.** Big masses, medium parts (straps, hinges, hoses, buckles, vents, chains, rolled cloth) and small
  ones (rivets, stitches, engraving, dents). Detail sits in groups at joints, head, chest and weapon; calm areas in between.
- **Broken symmetry and history:** a repaired plate, a trophy, a torn strap, one different pauldron, soot where heat leaves,
  rust below rivets, mud at the feet.
- **Something moves or burns:** cloth, chain, tail, valve, ember slit, smoking vent, with a bone where the engine needs one.
- Triangles go to the silhouette and to round forms first. No facet wider than a hand on a hero model that faces the player.
- Compare with the picture of the old version side by side. If a stranger would not stop at the new one, it is not done.

### Creatures are flesh, not machines (Noa, 2027-01-01, binding)

- Creatures are animals of flesh, blood and hair: muscles and tendons under the skin, fur or bristles, wet nose and gums,
  saliva, veins, scars, open wounds, dried blood, broken teeth, mud. **No armour plates, no metal, no harness, no glow from
  machinery.** This overrules the war gear in the older concept pictures of `CRT-A` and `CRT-B`.
- They may be larger and wilder than real animals, but the anatomy must work: joints, weight, where muscles start and end.
- A wounded state is flesh as well: torn hide with dark wet red below, never sparks or steel.
- Kit: `blender/creatures/sculpt.py` (muscles as a distance field), `flesh.py` (skin, wounds, locks, shells, teeth),
  shaders `creature_part` / `creature_fur` with the shared `creature_common.gdshaderinc`, materials `creature`, `creature_fur`.
  Best example: `sabrecat.py` with its anatomy in `sabrecat_body.py` (run that file alone for grey pictures in 4 s).
- In the engine: `set_instance_shader_parameter("wound", 0..1)` on **every** mesh of the creature, `tell_color` lights the eyes.
  `<name>_shells` is short fur (9 layers, about 0.6 ms at 1080p on an RTX 3080) and may be hidden. Review: `wound=0..1`.
- Far version `sabre_cat_lod1.glb` has the same bones, so one animation drives both. Checked poses: `POSES` in `sabrecat.py`.
- `CREATURE_CACHE=<folder>` keeps the remeshed skin; a change of fur, teeth or wounds then builds in 10 s.
- `great_boar.glb` / `great_boar_lod1.glb` (`greatboar.py`, materials `creature_boar`, `creature_boar_fur`) replace `iron_boar`.
  Its bristles stand up when `crest_1` .. `crest_3` turn by +20 degrees about X. Poses (gallop, tusk swing, scrape, hit) in `POSES`.
- Shells end by themselves at 18 times the height of the mesh (boar 22 m, cat 70 m, `assign_materials.gd`).
- A creature smaller than 4 m sets `body_scale` and scales its UVs, or wounds and skin get a relief that is far too deep.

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

### Aether core (`blender/enemies/aethercore.py`, crystal and shards in `aethercrystal.py`)

- Only `AetherCoreRig.gd` moves it: `drive(boss, delta)` poses claws, rams, ring, crystal, cracks and torn off claws, `explode(boss)` bursts it. The drum never turns.
- `aether_core.gdshader` is opaque and draws the inside along the refracted view ray. `CUSTOM0.xyz` is the place in crystal space, so it only works on meshes that went through
  `aethercrystal.finish()`. `charge` and `dying` are per instance. The cracks of `dying` run along the walls of the 24 shards: both read `aether_core_data.gdshaderinc`, written by the build.
- Both surfaces share a mesh: `tell_color` must have the same `instance_index` as in `mech_part.gdshader`. Whoever adds an instance uniform there BEFORE `tell_color` has to raise the three indices here.
- Shards: origin in the centre, offset = bone `shard_<nn>` under `crystal`. Look at all states with
  `tools/review.sh files=res://assets/models/enemies/aether_core_boss.glb core=open:charge:dying:rise:crystal:ring:spread:claw broken=claw_1,drum`, in place with `core=` in FortressReview.

## Iron soldiers (`blender/enemies/soldiers.py`)

- Mesh and bind pose are one symmetric figure; the stance each file shows is only the pose in its node transforms (`STANCE`, solved with inverse kinematics, feet on y = 0). Shared animations replace it, `reset_bone_poses()` returns to it.
- The scale of bone `root` (1.03 to 1.16) brings each type to its listed height. Animations must not key the scale of `root`.
- `rig["stance"]` makes `ship.export_glb` write the pose; every rig without it is exported in rest as before.
- Instance parameter `variant` (0..1, -1 = off) changes cloth tone, soot and rust and hides some loose parts (`with loose(b, n)`), same draw call.
- Signs: the army sign is a flame above an anvil (`RUNE` in `lowpoly.py`, Noa replaced the old rune on 2027-01-01). Kite shields: `emblem`, small and sooty. Banner: `forge_sign`. Tower shield: two stripes.
- Far version: hang the mesh of `_lod1` on the near skeleton (`_far_version` in `ValleyReview.gd`), switch at 30 m by visibility range.
- Surfaces `oxblood`, `harness`, `old_plate`, `mail`, `coal`: calm grain for man-sized figures; `leather`, `old_iron`, `rubber` look speckled there.

## Hammer Captain (`blender/enemies/hammer.py`)

- Parts: `torso`, `head_part`, `anvil`, `grate`, `arm_l`, `arm_r`, `leg_l`, `leg_r`; hidden until broken: `anvil_broken`, `grate_broken`, `head_broken`. The game must hide the three `_broken` meshes at spawn.
- The stance (hammer on the shoulder) is the pose in the node transforms, as with the iron soldiers; `reset_bone_poses()` returns to it.
- Hammer on `socket_weapon_R` without offset. Hot face = engine -Z. Node `ram` is the piston: back along +Z by up to 0.17 m, out along -Z by up to 0.15 m. Node `tether` (hose, chain) ends at the fist: hide it on a dropped hammer.
- Extra bones: `grate_door` (+100 degrees about Y opens it), `valve`, `apron_1..3`, `cloak_1..2`, `chain_L/R`, `tongs`, `trophy_sword`, `socket_smoke_L/R`, `socket_fire`.
- Attack keys without cuts through the body, as `turns=` from the stance: wind-up `spine_upper:-8;-14;0,upper_arm.L:-30;0;8,forearm.L:-25;0;0,upper_arm.R:-37;-58;0,forearm.R:-27;20;10,hand.R:51;57;55`; strike on the ground `spine_upper:20;10;0,upper_arm.L:20;0;8,upper_arm.R:-2;-3;2,forearm.R:17;-19;-14,hand.R:73;-126;-144`.
- `captain=14 views=mobs_near` in `ValleyReview` shows him 14 m away beside Klinge and two soldiers.

## Steam lancer and wasp drone (`blender/enemies/grunt.py`, `drone.py`, shared parts in `rigkit.py`)

- Both files show a stance that is only a pose (`charge()`, `hover()`); the bind pose is neutral (Godot takes the stance as rest pose, as with the soldiers). `rigkit.skinned(assets, stance, moving)` builds parts, blended weights, soot
  and stance and drops faces nobody can see. List sliding or opening bones in `moving`, or their hidden stretch is cut away.
- Hide every `*_broken` mesh after loading. Lancer: `body`, `shield`, `lance`. Drone: `body_part`, `skull`, `sting`, `blade_fl`. Warning glow: `lance` or `sting`.
- Lancer: bone `pile` slides the lance along its Y (+0.42 strike, -0.20 load), `door` opens the fire door (0 to -110 degrees about Y), `socket_smoke` takes the smoke.
- Drone: origin in the thorax. Beat `wing_FL`, `wing_FR`, `wing_BL`, `wing_BR` about bone X (twist about Y), curl `tail_1` to `tail_5` and `stinger` under with negative X, turn `gear_*` about Y, `gun` aims and `gun_recoil` slides along -Y.
- Silk is a second surface (`piece["film"] = True`, material `membrane`); its shader must not get instance uniforms.
- Far version: hang the one mesh of `_lod1` on the near skeleton and set the same distance on ALL near meshes (`_guests` in `ValleyReview.gd`, option `guests=steam_lancer:5,wasp_drone:6`).

## Iron Paladin (`blender/enemies/paladin.py`)

- Body, stance and build in `paladin.py`, frames and small shapes in `paladin_base.py`, shield and shards in `paladin_shield.py`, debris of all bosses in `shatter.py`.
- The stance is a pose in the node transforms (`STANCE`, `rig["stance"]`). Godot takes it as the rest pose, so `BossBase._swing_bone` swings from it without any change.
- `armour()` is a dark plate with a border of the same steel. Give `edge="steel"` or `edge=BR` only to the few plates that should draw the eye.
- `slim()` drops faces that geometry on the same bone covers from every side (8 % here). Parts that only another bone covers stay, so no pose opens a hole.
- Shield: every relief layer is one triangulation cut by `CRACKS`. Lettering and nails lie on `shield_pos`; keep `BLOWS` away from lettering, coarse planks bury it.
- After a change of the outline, cracks, `BLOWS` or the sign build `shield_shard_1..7` as well. `PALADIN_RAYS=8` gives a draft with rough occlusion in 10 s.
- New bones: `socket_smoke_L/R` (smoke, bone Y = direction), `surcoat_1..3`, `keys_1`, `trophy_1`. New part `hips`, which never breaks.

## Alternative armour sets of the player mechs (`alt1`, `alt2`)

- `blender/run.sh blender/mechs/build_class.py -- klinge:alt1 [slot ...]` builds `blender/mechs/klinge_alt1.py` into `parts/klinge/<slot>/alt1.glb`. The module has the
  same eight functions as the class module (`helm`, `torso`, `shoulder` or `shoulder_l` / `shoulder_r`, ...); skeleton, cape, weapons and loose plates stay shared.
- Trophy mounts are bones of the shared skeleton: the seats must be in the same place. Check `check_mounts.py -- klinge:alt1` and `connectors.py` (all parts share the loops).
- Review: `mech=klinge variant=alt1`, single parts `mix=helm:alt1,l_shoulder:alt1`. Game: `MechModel.build(cls, "alt1")` or `build(cls, "default", {"helm": "alt1"})`.
- Bastion's copper boilers belong to the standard shoulders only.
- `falke_alt2.py` (wasp loot): `band()` is a hoop of the drone with a saw-toothed brass hem, `lens()`, `sting()`, `mandible()`, `wing()` are the drone's parts at mech size, `number()` a filed-off stencil.
  Loot uses `dark`, `scorched`, `brass`, `crystal_amber` (fixed colours); ivory, gold and red cloth stay recolourable.
- Parts of a player mech have ONE surface: `MechModel.gd` and `ModelReview.gd` set `material_override`, so a second material such as `membrane` turns into metal. The silk there is the
  opaque surface `ochre`, two-sided, with holes as geometry and `COLOR.g` as bleaching.
- Plates without player paint do not tear by themselves: set `piece["armour"] = True` (`torn()` in `falke_alt2.py`).
- `bastion_alt1.py` ("Glacis") has helpers for faceted armour: `work()` is a surface over a polygonal plan whose walls keep their offset at the corners,
  `face()` puts a plate on it with columns on every corner, `flatten()` makes the cells of a control net plane (otherwise quads twist and lines sink in).
- Lines on folded plates: `etch()` (u, v on one plate) and `draw()` (flat drawing over several plates) cast rays on the finished mesh. `dent()` cuts a real
  hole into one flat field and needs a field larger than the bowl (`DENT MISS` in the build log otherwise); `chip()` breaks the border.
- Left arm of Bastion: keep the top edge of the gauntlet below z = 5.10 in front, or Klingentanz on the upper arm cuts it when the elbow bends 95 degrees.
- **Klinge `alt1`, Tiltmaster** (`klinge_alt1.py`): left and right are separate functions (`shoulder_l`, `shoulder_r`, ...); `*_r` are written for the left side and mirrored by the build.
  - `skin()` is `b.plate` that returns a `Sheet`: `line`, `cell`, `gash` put engraving, paint and scars on the flat cells of the plate, so they neither float nor sink. Import them for other sets.
  - Flutes are columns of the plate itself (`fluted()` gives the columns, `ramp()` where they start and end) with `smooth` of about 26; ridges laid on top looked like spikes.
  - Framed plates have no chamfer (`bevel=0`), the border shades as a bead. That pays for the flutes.
  - The three lower lames of the right shoulder hang on `upper_arm.R` and move with the arm. The neck guard clears the helm from -75 to 75 degrees of yaw.
- **Falke `alt1`, Storm rigger** (`falke_alt1.py`): no wings; storm hat, shoulder cape of scallops, open coat of hinged lames, sea boots.
  - The lower row of the shoulder cape hangs on `upper_arm.L/.R`, because the game never turns `shoulder.*`. It is drawn for the hanging arm and turned into the rest pose with `stand_to_rest()`.
  - Coat panels are rows in `COAT` (angles, seams, offset) on the bone `thigh.*`. Rear panels end at 3.15 m to leave room for the bent calf. They still cut the unmoved cape when the leg swings back, as the standard skirt does; shortening them further did not change that.
  - Helpers for other sets: `rope()` (three strands), `carabiner()`, `scallop()`, `sheet()` (leather, cloth, tar cloth), `bleach()` (pale salt edge through `COLOR.g`), `burns()` (line burns).
  - Leather below a steel lame must not be `armour`, or a tear opens both and shows the sky.
- **Bastion `alt2`, Anvil loot** (`bastion_alt2.py`): refitted parts of the Forge Colossus; polygon tools from `bastion_alt1.py`, chain, hook, rivet and web from `colossus.py`.
  - Black iron, castings, steel and chalk are fixed colours; ivory, gold and cloth stay recolourable (about half of the visible surface with the mantle). Keep that share when plates change.
  - `loot()` / `lsheet()` are `armour()` / `sheet()` with the broad riveted iron border of the Colossus. Large solid castings use `gun`, not `iron`: the rarity rim turns iron undersides blue.
  - Workshop traces for other sets: `odd` (bolts that do not match), `weld_on`, `chalk`, `numerals`, `filed`, `wedge`, `tongue` (bent bracket), `slag`, `drip`, `mud`.
  - The left anvil is turned 11 degrees to the rear for the raised shield. In the heavy swing (upper arm -125 degrees) the right upper arm cuts shoulder plate and anvil foot; the horns stay free.

- **Klinge `alt2`, Lancer loot** (`klinge_alt2.py`): black iron (`black_iron`, fixed colour, tears like armour) against ivory and gold; about 47 % of the visible surface can be recoloured.
  - The left shield is fixed on `shoulder.L` because the trophy seat sits on it, its sawn-off segment leaves room for the trophy of the upper arm in the glide. The right shield and its lames hang on `upper_arm.R`.
  - Helpers for other sets: `Disc` (domed round shield: `sector`, `rim`, `boards`, `scar`, `numeral`, stripes with `path`), `wheel()` (driving wheel or a piece of it), `chain()`, `mixed()` (odd bolts),
    `weld()`, `seam()` (riveted lap), `poly()` + `cols()` (faceted sleeve from any body surface), `filed()` (ground-off mark), `tally()`.
  - Use `boiler()` for metal plates: it marks every metal as `armour`, otherwise only painted plates tear. Write Roman numbers of mirrored parts with `face=-1`.

## Mechs worn as suits (Klinge finished, `blender/mechs/klinge.py`, parts in `aegis/suitkit.py`)

- Kite stands in the trunk: pose `suit` (`blender/concepts/realpilot.py`), soles 2.69 m, eyes 4.255 m behind the visor slit. Checks: `blender/mechs/suit_fit.py -- klinge need space inner doors board lean` (docstring).
- **Lean is in the hips** for all three classes: `MechModel.trunk_turns` turns the spine lean into `pelvis`, both thighs back by the same angle and the twist into `spine_lower` (slewing ring). Poses keep their old meaning. No part may bridge belly and chest with a soft waist again.
- New bones (Klinge, closed in rest): `visor`, `chest_door_L` / `_R` (`hatch` with the crystal hangs on the left one), `belly_door` (carries `trophy_mount_torso`), `harness`, hinges `skirt_front` / `skirt_back`, rams `ram_` / `rod_` + `elbow` / `knee` + `.L` / `.R` (`MechModel.aim_rams`). `neck` ring r .230 at 4.150 m, `hip` ring r .125 at x .31: every Klinge set must be rebuilt together.
- Inside: `torso/default_inner.glb` (`suit_inner`, own 8,000 triangles), drawn only while open. Game: `set_suit_open(0..1)`, `suit_worn`, `KlingeSuit.place_kite(kite, mech, "in" | "step" | "climb")`. Only the standard torso opens; `alt1` and `alt2` fit at the loops but have no room inside.
- Review: `SCENE=res://scenes/test/SuitReview.tscn tools/review_surfaces.sh out=<dir> cls=klinge states=stand,run,boost open=1 kite=in views=-30` (options in the script; `lean=spine` shows the old way).
- **Recipe for the next suit:** 1. `suit_fit.py -- <class> probe`, then choose the floor so that her eyes meet the slit. 2. Put `need` (body + 4 cm) + 4.5 cm wall over today's sections, widen only what is short. 3. Free the feet: smaller hip ring or hips further out. 4. Empty the trunk; liner, ribs and lines go between plate and wall. 5. Cut doors along existing plate edges, hinge outside the plate, one bone per leaf. 6. Hang skirt plates on `skirt_front` / `skirt_back`. 7. Lining as an own mesh, `space` and `doors` until nothing is below 4 cm.

## Siege cannon and catwalk turret (`blender/enemies/guns.py`, `siegegun.py`, `vulture.py`, helpers in `gunkit.py`)

- Hide every `*_broken` mesh after loading. Cannon: `gun` + `maw` break together, `tyre_l` alone (tip the model about 5 degrees to its left then). Turret: `hood`, `gun_r`. Bones, limits of movement: docstring of `guns.py`.
- Warning glow: `maw` (throat, eyes, fire door) and `eye` (slit, lens, beak). Every part in such a mesh turns red, so keep it small.
- Turret at rest, tracking, firing: `head` looks first, then `turret` and `pitch`; `drum` 30 degrees per shot; `wing_L/_R` spread 20 to 40 degrees to let heat out. Pitch -50 to +45 degrees; above +35 turn `tail_chain` back by the pitch so that it hangs.
- `gunkit.cast(field, faces=)` turns a distance field into a cast body of a given triangle count with worn ridges and verdigris; `buried` drops faces covered by parts of the same bone only, so nothing opens in motion.
- Surfaces: `bronze`, `oak`, `ochre` (warning paint), `scorched` (like `old_plate`, without the blue rarity rim on large faces).
- Far versions: `_far_version` in `ValleyReview.gd`, same distance on all near meshes. `cannon=11 views=mobs_near` shows the gun with four soldiers.

## Wrecks of player mechs

`blender/enemies/hulks.py` (ENM-HULK) poses the part functions of a mech module into one static mesh of 15,000 triangles.
The tools are in `blender/enemies/hulkkit.py`: `Lean` records the same plates with only the rows and columns that carry a
crease (no chamfers, rivets), `Pose` sets limbs by target points, `hole` cuts real holes with bent tongues, `drape` lets cloth
fall on the posed body, `slim` leaves out every face that no ray from outside reaches. `*_lod1` uses single sheets.
Material `hulk`: `mech_part.gdshader` in fixed colours plus a second pass `hulk_grime.gdshader` (film, soot, rust, moss by height above
the origin). There COLOR.g is the burn around a hole, not a chamfer. Look at them with `hulks=1` in `ValleyReview`.

## Cockpit (`blender/characters/cockpit.py`, PRP-COCKPIT)

- `cockpit.glb`: pilot looks to engine +Z, origin on the floor under the saddle. Hide `harness_worn` without Kite, `harness_open` with her. For a camera from a side hide `shell_left`, `shell_right`, `shell_back` or `shell_front` + `hatch_leaf`; `hatch` opens with -100 degrees about x.
- Kite: same origin, `KitePose.apply(skeleton, PILOT)` and hips shift (0, -0.065, -0.03). `PILOT` with all fingers, film cameras (`SHOTS`) and lights are in `scenes/test/CockpitReview.gd`; pictures: `SCENE=res://scenes/test/CockpitReview.tscn tools/review_surfaces.sh out=<dir> views=front,shoulder,outside_15`.
- Riding pose, degrees about the model axes (x, y, z); her right side has y and z with the other sign, the other fingers curl like the index: Hips (7, 0, 0), Spine (3, 0, 0), Chest (2, 0, 0), Neck (-4, 0, 0), Head (-6, 0, 0), L.UpperLeg (-68.7, 13.5, 3.5), L.LowerLeg (62.6, 1.8, 1.3), L.Foot (-5.7, -3.1, -3), L.UpperArm (-33.6, -11.8, -6.5), L.LowerArm (-28.6, -19.4, -4.1), L.Hand (-17.2, -3.3, -22.7), L.IndexProximal (1.5, -4.8, -51.8), L.IndexIntermediate (1.2, -6.1, -65.8), L.IndexDistal (1.5, -3, -33.9), L.ThumbProximal (-11.2, 17.7, -23.4), L.ThumbDistal (1.3, -2, -23.9), hair_sweep_1 (-0, -18, 38), hair_sweep_2 (-0, -6, 22), hair_sweep_3 (-0, 0, 14).
- `socket_cam_front` / `_shoulder`: a Camera3D below it needs no turn. `socket_lamp`, `socket_crystal`: lights of the set; without them the room is dark, the surfaces only glow.
- The saddle, grips and worn harness are fitted to this pose: after a change of Kite's body or of the pose run the numbers again (rider block at the top of the module). Limits: `periscope` slides up 0.05 m, `seat` -0.04 to +0.03 m, `pedal_*` +-12, `lever_*` +-20 from upright, `ctrl_*_1/_2` +-15, `ctrl_*_3` +-20 degrees.
- UVs are scaled by 2.1 (`UV_SCALE`), because the surfaces are tuned for 5 m machines. `unseen()` drops faces that the same bone covers from every camera place. Surface `saddle` (51): oxblood leather with fine grain.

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
- **M3-CLOUDS, the thunderstorm of Mission 3**: no cards and no image files. `game/src/systems/StormSky.gd` renders a noise
  volume, a tile of the cloud sea and a panorama of the far storm once at the start (about 1 s on an RTX 3080, 80 MB of
  video memory); call `prepare()` behind the loading screen, then `use_environment(env)` and `adopt(clouds_node)`.
  - **Parts:** towers, anvil, high sheet and horizon are marched in `storm_panorama.gdshader` and shown by
    `review_storm_sky.gdshader`; the sea (`cloud_sea.glb`, `storm_sea.gdshader`) follows the camera and fades into the
    panorama between 1.5 and 4.6 km; near clouds and veils (`cloud_01` to `cloud_08`, `storm_cloud.gdshader`) are volumes
    inside a coarse hull. `cloud_wall.glb` is an optional storm bank for the distance (`bank=1` in the review scene).
  - **Light:** colours, `sun_dir`, `sea_level` (-50 m) and the dark side (-X) live in `storm_common.gdshaderinc`, so that sky,
    sea and pieces always match. A change there needs a new start, because the panorama is baked. The sun of the level must
    shine from `sun_dir` (rotation -28, 100, 0).
  - **Lightning:** `strike(strength, CELLS[0..2])`, or `flash` (0..1) with `flash_pos`. Far clouds answer in three cells only.
  - **Depth:** GodotN keeps reversed depth (1 near, 0 far). Use the built-in `INV_PROJECTION_MATRIX` in the shader; a matrix
    from `Camera3D.get_camera_projection()` still has the old range and made the first soft fade fail.
  - **Order:** sea `render_priority` -20, pieces -5: transparent effects of the game keep 0 or more.
  - `sky=flat` shows the near clouds on magenta, `dump=1` saves the baked pictures, `bench=` also takes a free camera.
- A flat stone on a round tower sinks into it: give `Wall` the `radius`. Joints deeper than 2 cm or chamfers above
  2 cm look like toy bricks. Occlusion of tall quads smears: split them (`dz`).

## People kit (`blender/characters/npckit.py`)

- All people except Kite: `npckit` (figure) with `npc_base` (body sizes, fitting), `npc_face`, `npc_wear`, `npc_styles` (hair), `npc_hair` (locks, beards, hats), `npc_things` (tools, brass limbs), `npc_pose`.
  Everything is modelled in Kite's space on her bones; `Fit` moves it to the body, so one garment fits every figure.
- Studies: `blender/run.sh blender/characters/npc_studies.py -- out=<abs dir> [id ...] keys`, then
  `python3 blender/characters/npc_sheets.py <abs dir> [role ...]`. Pictures come from `scenes/test/CharacterSheet.tscn`, which loads GLBs without import.
- Add pieces from the inside out: `Figure.cull` removes cloth under later cloth. Hanging cloth uses `toon_drape` with `hang_uv`, trousers `toon_twill`.
- Keys: `blink smile angry surprised sad mouth_open`; `speech` instead of `keys` adds the winks and vowels that Kite has.
- Squad (`npc_squad.py`, `squad_a.glb` Sanaa 1.84 m, `squad_b.glb` Dayo 1.68 m): `KiteModel.create(path)` gives face, blink and expressions, `SquadPoses.apply(skeleton, SquadPoses.SANAA_TALK)`
  a solved pose (`SANAA_` / `DAYO_` + `STAND`, `TALK`, `ACTION`); `KitePose` fits too. Test: `tests/run_squad_tests.gd`. Face numbers: `FACE_NUMBERS`, own additions off: `FACE_TWEAKS = False`.
- Their capes have no physics: turn `cape_1..3` (back) and `cape_side_1..3` (over the arm) about X, 10 to 20 degrees each for wind or a run. Coat tails follow the thighs by weights.
- `npc_pistol` hangs on `socket_hand_l` and may be hidden. `Figure.keep = (names)` delivers bones that carry no weights.
- Dark skin: material `toon_skin_deep` (brighter shade, more rim) plus lighter paint on forehead, cheekbone, bridge and eyelid, or the features drown.
- From `npc_squad.py` for other people: `row_plait()` and `plait()` (cornrows, twists), `on_skull()`, `half_cape()`, `epaulette()`, `mend()`, `cord()`. Beards go into `Head.extra`, so they follow the mouth keys.
- Workshop master (`npc_mechanic.py`, `mechanic.glb`, 1.66 m): `MechanicPoses.apply(skeleton, &"relaxed" | &"proud" | &"talk" | &"work")` poses him and shows only the
  tools of that pose (`npc_valve`, `npc_spanner`, on `socket_hand_l/_r`); set the shape keys of `POSES[pose]["keys"]` on `npc_head` yourself. `KitePose` works too (soles within 8 mm).
  `lens_arm` turned by -54 degrees about X folds the lenses up to the forehead, at 0 one is before the eye. `beard_1..3`, `rag_1/2` and `tool_*` are free for swinging.
  The apron bones are children of the thighs, so a raised knee lifts the leather without a script; sitting needs `apron_l_2` and `apron_r_2` at +70 degrees about X.
- From `npc_mechanic.py` for other people: `decal()` (stains, burns, emblems thrown onto any cloth), `sewn()` and `stitches()`, `soften()` (no triangles at the shoulder),
  `rewind()`: Kite's finger tips, soles and toe caps are partly wound inside out and show dark spots; run it over `hands()` and `boots()`.
- Hangar crew (`npc_crew.py`, `crew_a.glb` marshaller 1.78 m, `crew_b.glb` line hand 1.71 m, background figures without dialogue): `KiteModel.create(path)`, then
  `CrewPoses.apply(skeleton, CrewPoses.MARSHALLER_STAND | MARSHALLER_SIGNAL | LINEHAND_STAND | LINEHAND_HOOK)`; third argument `false` or `CrewPoses.show_tools(skeleton, false)` puts
  away `npc_paddle_l`, `npc_paddle_r`, `npc_hook`. `KitePose` fits too (put the tools away). Both wear one `smock()`; face numbers: `FACES`. The marshaller has no ears below his ear protectors.
- From `npc_crew.py` for other people: `cut()` and `part()` (sharp coloured band without a second layer of cloth), `rope()` (three strands), `stain()`, `scarf()`: folds of a small tight cloth
  read best as drawn strokes on a shell with calm normals, soft vertex paint looks like smudges.
- **CHR-CAPTAIN** (`npc_captain.py`, Aurelie Voss): `captain.glb` has Kite's humanoid bones, clips `stand`, `talk`, `walk` (loops) and `point` (once, holds), 13 face keys on `captain_head`.
  Coat, empty sleeves and braid hang on own bones (`coat_*`, `braid_*`) that only the clips move; with `KitePose` they follow the chest, and the coat stays behind the arms.
  The trumpet is the mesh `captain_trumpet` on `socket_trumpet`: hide it for `KitePose`, her hand is open there. `captain_trumpet.glb` is the same piece with its origin in the socket.
  The build prints `CLEAR`: how deep shirt, legs, hands and empty sleeves come through the coat in every key. After a change of coat or poses read it and look from behind.
- Garments thrown over the shoulders: take the weights of the shirt at the shoulder and let them fade slowly down the cloth; a short fade folds the cloth over and shows its lining.
