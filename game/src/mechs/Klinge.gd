class_name Klinge
extends MechBody
## Duelist. 5 m, fast, low long glide. Parry (M): 0.20 s window defined in seconds.
## Success: 2 physics frames at time scale 0.05, white flash, riposte auto-queued (x2 damage).
## Miss: 0.5 s recovery stagger.

signal parry_succeeded(from: Vector3)
signal parry_missed
signal flash_requested   ## HUD/VFX hook: white flash

const PARRY_WINDOW := 0.20
const PARRY_RECOVERY := 0.5
const RIPOSTE_MULT := 2.0
const FREEZE_FRAMES := 2

var parry_timer: float = 0.0
var recovery_timer: float = 0.0
var _freeze_left: int = 0

func _configure() -> void:
	mech_name = &"Klinge"
	height_m = 5.0
	run_speed = 12.0
	glide_speed = 26.0
	max_boost_speed = 40.0
	glide_drag = 0.8
	glide_sink = 1.5
	thruster_power = 42.0
	mass_kg = 1.0
	max_thrust = 100.0

## Called by MechCombat when the special button is pressed.
func on_special() -> void:
	if parry_timer > 0.0 or recovery_timer > 0.0:
		return
	parry_timer = PARRY_WINDOW

func tick_parry(delta: float) -> void:
	if parry_timer > 0.0:
		parry_timer -= delta
		if parry_timer <= 0.0:
			parry_timer = 0.0
			recovery_timer = PARRY_RECOVERY
			parry_missed.emit()
	elif recovery_timer > 0.0:
		recovery_timer = maxf(0.0, recovery_timer - delta)
	action_locked = recovery_timer > 0.0
	if _freeze_left > 0:
		_freeze_left -= 1
		if _freeze_left == 0:
			Engine.time_scale = 1.0

func _physics_process(delta: float) -> void:
	super(delta)
	tick_parry(delta)

func take_damage(amount: float, from: Vector3 = Vector3.ZERO) -> void:
	if parry_timer > 0.0:
		_parry_success(from)
		return
	super(amount, from)

func _parry_success(from: Vector3) -> void:
	parry_timer = 0.0
	recovery_timer = 0.0
	action_locked = false
	_freeze_left = FREEZE_FRAMES
	Engine.time_scale = 0.05
	flash_requested.emit()
	parry_succeeded.emit(from)
	var combat := get_node_or_null("Combat") as MechCombat
	if combat == null:
		for c in get_children():
			if c is MechCombat:
				combat = c
	if combat != null:
		combat.queue_riposte(RIPOSTE_MULT)
	var hf := get_node_or_null("/root/HitFeedback")
	if hf != null:
		hf.on_hit(global_position + Vector3.UP * height_m * 0.6, 2.5)

func _exit_tree() -> void:
	if _freeze_left > 0:
		Engine.time_scale = 1.0
