class_name Bastion
extends MechBody
## Siege tank. 9 m, heavy hover, short range. Shield + hammer come in Task 2.6.

func _configure() -> void:
	mech_name = &"Bastion"
	height_m = 9.0
	placeholder_color = Color(0.45, 0.5, 0.42)
	run_speed = 7.0
	glide_speed = 12.0
	max_boost_speed = 18.0
	hover_speed = 4.0
	glide_drag = 2.0
	glide_sink = 3.0
	launch_speed = 11.0
	thruster_power = 34.0
	mass_kg = 2.5
	max_thrust = 130.0
	cost_launch = 35.0
