extends SceneTree
## Screenshot helper for menus (needs a display):  godot --path game -s tests/shot2.gd -- out_dir
var n := 0
var ws: Node
func _initialize() -> void:
	root.get_node("SaveSystem").save_path = "user://shot_save.json"
	root.get_node("SaveSystem").reset()
	root.get_node("SaveSystem").choose_reward(&"iron_paladin", &"boss_stomper_leg")
	ws = Workshop.new()
	root.add_child(ws)
func _process(_d: float) -> bool:
	n += 1
	if n == 30:
		ws._select_slot(int(MechPartData.SlotType.R_LEG))
	if n == 60:
		var out := OS.get_cmdline_user_args()[0]
		root.get_texture().get_image().save_png(out + "/workshop.png")
		ws.queue_free()
		root.add_child(PauseMenu.new())
		var rc := RewardChoice.open(root, &"foundry_colossus")
		rc.layer = 90
	if n == 90:
		var out2 := OS.get_cmdline_user_args()[0]
		root.get_texture().get_image().save_png(out2 + "/reward.png")
		quit()
	return false
