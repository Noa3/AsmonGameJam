class_name ViewBudget
extends RefCounted
## Small helpers that keep a valley view cheap without visible loss.
##
## Props and buildings that stand hundreds of metres away still cost draw calls and shadow-pass
## work. These static functions set visibility ranges by name and switch sun shadows off where
## they cannot be seen. They work on any node tree (PackedScene instances, MultiMeshInstance3D).
##
##     ViewBudget.apply(stage, {
##         "fence_": [70.0, false], "handcart": [70.0, false], "compile_": [150.0, true],
##     }, 260.0, true)
## Everything whose name matches no prefix gets the default range and keeps / loses its shadow
## as given. Prefixes are checked in order, so put the longer names first.


## Sets the visibility range of a geometry node (and all geometry below it).
static func set_range(node: Node, begin_m: float, end_m: float, fade := true) -> void:
	if node is GeometryInstance3D:
		var g := node as GeometryInstance3D
		g.visibility_range_begin = begin_m
		g.visibility_range_end = end_m
		g.visibility_range_end_margin = 2.0 if fade else 0.0
		g.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF if fade else GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	for c in node.get_children():
		set_range(c, begin_m, end_m, fade)


## Switches shadow casting of every geometry node in the tree on or off.
static func set_shadow(node: Node, on: bool) -> void:
	if node is GeometryInstance3D:
		(node as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if on else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for c in node.get_children():
		set_shadow(c, on)


## Applies `rules` (name prefix -> [end_distance_m, cast_shadow]) to every child of `root`.
## Names that match no rule get `default_end` / `default_shadow`. Nodes that already carry a
## shorter visibility range (for example from FoliageField) keep it.
static func apply(root: Node, rules: Dictionary, default_end := 400.0, default_shadow := true) -> void:
	for c in root.get_children():
		_rules_for(c, rules, default_end, default_shadow)


static func _rules_for(c: Node, rules: Dictionary, default_end: float, default_shadow: bool) -> void:
	var end_m := default_end
	var shadow := default_shadow
	var hit := false
	for prefix: String in rules:
		if c.name.begins_with(prefix):
			end_m = rules[prefix][0]
			shadow = rules[prefix][1]
			hit = true
			break
	if hit:
		set_range(c, 0.0, end_m, end_m < 100000.0)
		set_shadow(c, shadow)
		for g in c.find_children("*", "GeometryInstance3D", true, false):
			if (g as GeometryInstance3D).visibility_range_end > end_m + 1.0:
				(g as GeometryInstance3D).visibility_range_end = end_m
