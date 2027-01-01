class_name Klinge
extends MechBody
## Duelist. 5 m, fast, low long glide. Parry comes in Task 2.4.

func _configure() -> void:
	mech_name = &"Klinge"
	height_m = 5.0
	placeholder_color = Color(0.75, 0.78, 0.85)
	run_speed = 12.0
	glide_speed = 26.0
	max_boost_speed = 40.0
	glide_drag = 0.8
	glide_sink = 1.5
	thruster_power = 42.0
	mass_kg = 1.0
	max_thrust = 100.0
