# Texture baking (noa_textures)

The Valley materials (`game/assets/textures/valley/*_albedo|_orm|_normal.png`, 512², about 3 MB) are
baked from Material Maker recipes of the `noa_textures` package
(`Godot-Noa/packages/procedural-textures/addons/noa_textures/examples/`: `dry_earth`, `rock`, `stone_wall`).

Re-bake (needs a GPU and a display): copy the package project to a scratch folder, put `bake.gd` and a scene
with a Node using it next to `project.godot`, run `godot --path . res://bake.tscn`. Adjust `OUT` in `bake.gd`.

## Run-time generation in an export (fixed 2027-01-01)
The first export test of this project shipped no recipes. Three gaps in `editor/export_plugin.gd` of the add-on
caused it, all fixed in our copy:
1. Graphs were searched with `get_file_script_class_name()`, which is empty for `.tres` files in this GodotN build.
   The plug-in now reads the first line of the file.
2. `nodes/io_types.mmt` and `nodes/glsl_defs.tmpl` were left out. Without the first, nodes have no output types
   ("Invalid access to property or key 'rgba'"); without the second, the material shader does not compile.
3. Nodes that borrow functions through `includes` (`bricks_uneven3` from `bricks2`) came without them.

`tools/check_export.sh` exports the project as a pack, runs only the pack with an empty user folder and fails when
a texture is missing. Run it after changing recipes or the add-on. Baked files still work and need no first start.
