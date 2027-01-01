class_name Autoloads
extends RefCounted
## Looks autoloads up by name. Scripts that use the global names fail to compile when run as
## `-s` test scripts; this also keeps the start flow loadable in isolation.

static func lookup(n: String) -> Node:
	var tree := Engine.get_main_loop() as SceneTree
	return tree.root.get_node_or_null(n) if tree != null else null

static func save() -> Node:
	return lookup("SaveSystem")

static func hit_feedback() -> Node:
	return lookup("HitFeedback")

static func objectives() -> Node:
	return lookup("Objectives")
