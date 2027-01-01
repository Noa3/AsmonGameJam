class_name Falke
extends MechBody
## Skirmisher. 7 m, wide arcs. Hook/winch comes in Task 2.5.

func _configure() -> void:
	mech_name = &"Falke"
	height_m = 7.0
	placeholder_color = Color(0.85, 0.55, 0.3)
	run_speed = 10.0
	glide_speed = 20.0
	max_boost_speed = 28.0
	glide_drag = 1.2
	glide_sink = 2.0
	thruster_power = 38.0
	mass_kg = 1.4
	max_thrust = 110.0
