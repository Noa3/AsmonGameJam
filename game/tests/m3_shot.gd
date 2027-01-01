extends Node
## Screenshot probe: godot --path game res://tests/m3_shot.tscn  (needs a display)
func _ready() -> void:
	var m: Mission03 = load("res://scenes/mission_03/Mission03.tscn").instantiate()
	add_child(m)
	await get_tree().create_timer(0.5).timeout
	m.player.global_position = Vector3(0, 0.3, -60)
	await get_tree().create_timer(4.0).timeout
	get_viewport().get_texture().get_image().save_png("/mnt/Volume/AsmonGameJam/.tmp/m3_a.png")
	m.player.global_position = Vector3(0, 0.3, -287)
	await get_tree().create_timer(1.5).timeout
	get_viewport().get_texture().get_image().save_png("/mnt/Volume/AsmonGameJam/.tmp/m3_b.png")
	get_tree().quit()
