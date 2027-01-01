class_name Bastion
extends MechBody
## Siege tank. 9 m, heavy hover, short range.
## Hold M: tower shield up: -70 % incoming damage, -50 % speed, cannot glide.
## Heavy R strips enemy shields (breaks_shields) and staggers them.

const SHIELD_DAMAGE_FACTOR := 0.3
const SHIELD_SPEED_FACTOR := 0.5

var shield_up: bool = false

func _configure() -> void:
	mech_name = &"Bastion"
	height_m = 9.0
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
	breaks_shields = true

func set_shield(up: bool) -> void:
	shield_up = up
	speed_scale = SHIELD_SPEED_FACTOR if up else 1.0
	can_glide = not up
	if model != null:
		model.set_shield(up)

func _physics_process(delta: float) -> void:
	if not external_input:
		var want := Input.is_action_pressed(&"special")
		if want != shield_up:
			set_shield(want)
	super(delta)

func take_damage(amount: float, from: Vector3 = Vector3.ZERO) -> void:
	super(amount * (SHIELD_DAMAGE_FACTOR if shield_up else 1.0), from)
