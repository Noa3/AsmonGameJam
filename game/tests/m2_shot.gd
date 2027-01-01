extends Node
## Screenshot probe: godot --path game res://tests/m2_shot.tscn  (needs a display)
func _ready() -> void:
	var m: Mission02 = load("res://scenes/mission_02/Mission02.tscn").instantiate()
	add_child(m)
	await get_tree().create_timer(0.5).timeout
	m.player.global_position = Vector3(0, 0.3, -200)
	await get_tree().create_timer(2.0).timeout
	get_viewport().get_texture().get_image().save_png("/mnt/Volume/AsmonGameJam/.tmp/m2_a.png")
	m.player.global_position = Vector3(0, 0.3, -560)
	await get_tree().create_timer(1.5).timeout
	get_viewport().get_texture().get_image().save_png("/mnt/Volume/AsmonGameJam/.tmp/m2_b.png")
	get_tree().quit()
