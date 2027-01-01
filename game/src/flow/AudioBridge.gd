class_name AudioBridge
extends RefCounted
## Safe access to the `Audio` autoload (docs/AUDIO.md). Looks it up by name, so scenes and
## headless tests still work when the autoload is missing or not yet registered.

static func _hub() -> Node:
	var tree := Engine.get_main_loop() as SceneTree
	return tree.root.get_node_or_null("Audio") if tree != null else null

static func situation(values: Dictionary) -> void:
	var a := _hub()
	if a != null:
		a.call("set_situation", values)

static func sfx(sample: StringName, pos: Vector3 = Vector3.ZERO, volume_db: float = 0.0) -> void:
	var a := _hub()
	if a != null:
		a.call("sfx", sample, pos, 2, volume_db)
