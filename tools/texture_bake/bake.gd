extends Node
## Bakes the Valley materials from noa_textures recipes into normal PNGs for the game.
## Run with a display (needs a GPU), from the package project, e.g.:
##   godot --path /mnt/Development/Godot-Noa/wt-base/packages/procedural-textures \
##     res://addons/noa_textures/../../bake.tscn   (see tools/texture_bake/README.md)
## Output: game/assets/textures/valley/<name>_albedo.png, _orm.png, _normal.png
const OUT := "/mnt/Volume/AsmonGameJam/.worktrees/mission01/game/assets/textures/valley/"   # adjust to your checkout
const RECIPES := {"earth": "dry_earth", "rock": "rock", "stone": "stone_wall"}

func _ready() -> void:
	for role in RECIPES:
		var g := TextureGraph.new()
		g.recipe_path = "res://addons/noa_textures/examples/%s.ptex" % RECIPES[role]
		g.size_log2 = 9
		var paths: PackedStringArray = await g.bake_to_files(OUT + role)
		print("BAKED ", role, " ", paths)
	get_tree().quit()
