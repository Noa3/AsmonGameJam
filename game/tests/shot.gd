extends SceneTree
## Screenshot helper (needs a display):  godot --path game -s tests/shot.gd -- out_dir
var n := 0
var scene: Node
func _initialize() -> void:
	scene = load("res://scenes/test/FlightTest.tscn").instantiate()
	root.add_child(scene)
func _process(_d: float) -> bool:
	n += 1
	if n == 150:
		scene.mech.take_damage(700.0)
		scene.mech.parts.damage_part(MechPartData.SlotType.L_ARM, 60.0)
		scene.mech.parts.damage_part(MechPartData.SlotType.R_LEG, 100.0)
		root.get_node("GameState").add_ko()
		root.get_node("Objectives").set_marker_position(Vector3(40, 3, -60))
	if n == 200:
		var args := OS.get_cmdline_user_args()
		root.get_texture().get_image().save_png((args[0] if args.size() > 0 else "/tmp") + "/hud.png")
		quit()
	return false
