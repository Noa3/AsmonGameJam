extends Node
## Screenshot probe: godot --path game res://tests/m1_shot.tscn  (needs a display)
func _ready() -> void:
	var m: Mission01 = load("res://scenes/mission_01/Mission01.tscn").instantiate()
	add_child(m)
	await get_tree().create_timer(0.5).timeout
	m.player.global_position = Vector3(0, 0.3, -150)
	await get_tree().create_timer(2.0).timeout
	get_viewport().get_texture().get_image().save_png("/mnt/Volume/AsmonGameJam/.tmp/m1_a.png")
	m.player.global_position = Vector3(120, 0.3, -520)
	await get_tree().create_timer(1.5).timeout
	get_viewport().get_texture().get_image().save_png("/mnt/Volume/AsmonGameJam/.tmp/m1_b.png")
	get_tree().quit()
