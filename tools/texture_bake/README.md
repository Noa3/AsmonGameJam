# Texture baking (noa_textures)

The Valley materials (`game/assets/textures/valley/*_albedo|_orm|_normal.png`, 512², about 3 MB) are
baked from Material Maker recipes of the `noa_textures` package
(`Godot-Noa/packages/procedural-textures/addons/noa_textures/examples/`: `dry_earth`, `rock`, `stone_wall`).

Re-bake (needs a GPU and a display): copy the package project to a scratch folder, put `bake.gd` and a scene
with a Node using it next to `project.godot`, run `godot --path . res://bake.tscn`. Adjust `OUT` in `bake.gd`.

## Why baked and not generated at run time (export test, Linux, 2027-01-01)
In the editor the runtime generator works (0.7 s for one 512² material on an RTX 3080). In a Linux export of
this project it failed, in three steps:
1. `export_plugin.gd` finds graphs with `get_file_script_class_name() == "TextureGraph"`; that is empty for
   `.tres` files in this GodotN build, so 0 recipes were shipped.
2. After fixing 1: `nodes/glsl_defs.tmpl` is skipped by `_export_file` (everything in `nodes/`), so the shader
   fails with "Expected constant, function, uniform or varying".
3. After fixing 2: `compute_shader.gd:73` still fails with "Invalid access to property or key 'rgba' on a
   base object of type 'Dictionary'" (a node's output values are empty in the export, probably minifier or a
   missing dependency). Not investigated further.
Until the package export works, games should ship baked files and leave the plug-in out.
