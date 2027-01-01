class_name BlueRapier
extends BossBase
## Mission 3 finale, duelist 2 (docs/MISSIONS.md). 5.5 m fencer: very fast, narrow long-reach
## thrusts, and a RIPOSTE STANCE. While the blue glow holds, every hit on the Rapier is refused
## and punished with a counter. It tests the lesson "do not button-mash": wait out the stance,
## or parry. Different from the Claw: precise lines instead of wide swings.

const COUNTER_DAMAGE := 40.0
signal countered

var counters: int = 0

func _init() -> void:
	boss_id = &"blue_rapier"
	boss_name = "BLUE RAPIER"
	boss_subtitle = "Blade of the Thirteenth Strike"
	max_ap = 1300
	height_m = 4.5
	move_speed = 10.0
	stop_distance = 5.5
	phase_thresholds = []
	poise_max = 220.0
	victory_on_defeat = false

func _attack_defs(_p: int) -> Array[Dictionary]:
	return [
		{"id": &"lunge", "limb": &"right_arm", "kind": "charge", "tell": 0.6, "active": 0.3,
			"dmg": 50.0, "speed": 48.0, "width": 2.2, "range_min": 7.0, "range_max": 30.0,
			"recover": 0.8, "weight": 4.0, "wind": -1.2, "strike": 0.0},
		{"id": &"triple_thrust", "limb": &"right_arm", "kind": "flurry", "tell": 0.6, "hit_at": 0.1,
			"hits": 3, "hit_interval": 0.16, "dmg": 26.0, "reach": 10.0, "arc": 50.0, "speed": 14.0,
			"range_min": 0.0, "range_max": 11.0, "recover": 0.6, "weight": 4.0, "wind": -1.4, "strike": 0.3},
		{"id": &"riposte_stance", "limb": &"left_arm", "kind": "melee", "tell": 0.6, "hit_at": 1.0,
			"hits": 0, "counter": true, "dmg": 0.0, "reach": 0.0, "arc": 0.0, "range_min": 0.0,
			"range_max": 12.0, "recover": 0.5, "weight": 2.0, "wind": -1.0, "strike": -1.0},
	]

## While the stance holds, hits bounce off and are answered.
func take_damage(amount: float, from_position: Vector3 = Vector3.ZERO, stagger: bool = true) -> bool:
	if state == State.ATTACK and bool(current_attack.get("counter", false)):
		counters += 1
		if target != null and target.has_method(&"take_damage"):
			target.take_damage(COUNTER_DAMAGE * (enrage_mult if enraged else 1.0), global_position)
		var hf := get_node_or_null("/root/HitFeedback")
		if hf != null:
			hf.on_hit(_chest(), 2.5)
		countered.emit()
		return false
	return super(amount, from_position, stagger)

const MODEL := "res://assets/models/enemies/blue_rapier.glb"

func _build_visuals() -> void:
	if _load_model(MODEL, 1.1, {
			&"right_arm": ["arm_r", "rapier"], &"left_arm": ["arm_l"],
			&"legs": ["leg_l", "leg_r"], &"eyes": ["head"], &"torso": ["torso"]},
			{&"right_arm": "upper_arm.R", &"left_arm": "upper_arm.L"}):
		return
	_build_placeholder()

func enrage() -> void:
	super()
	for p in ["torso", "coat", "head"]:
		show_broken(p, true)

func _build_placeholder() -> void:
	var blue := Color(0.15, 0.35, 0.75)
	var pale := Color(0.8, 0.88, 0.95)
	var dark := Color(0.1, 0.12, 0.2)
	var h := height_m
	var legs := _add_pivot(_visual, Vector3(0, h * 0.42, 0), &"legs")
	for sx in [-1.0, 1.0]:
		_add_box(legs, Vector3(0.55, h * 0.4, 0.6), Vector3(sx * 0.6, -h * 0.2, 0), blue, &"legs")
	_add_box(_visual, Vector3(1.7, 2.0, 1.1), Vector3(0, h * 0.6, 0), blue, &"torso")
	_add_box(_visual, Vector3(0.8, 0.9, 0.8), Vector3(0, h * 0.82, 0), pale, &"head")
	_add_box(_visual, Vector3(0.6, 0.12, 0.2), Vector3(0, h * 0.83, -0.42), Color(0.05, 0.1, 0.3), &"eyes")
	_add_box(_visual, Vector3(0.2, 1.4, 0.8), Vector3(0, h * 0.82, 0.5), pale)   # plume
	var ra := _add_pivot(_visual, Vector3(1.3, h * 0.72, 0), &"right_arm")
	_add_box(ra, Vector3(0.5, 2.0, 0.5), Vector3(0.1, -1.0, 0), blue, &"right_arm")
	_add_box(ra, Vector3(0.12, 0.12, 5.5), Vector3(0.1, -2.0, -2.7), pale, &"right_arm", 0.95)   # rapier
	var la := _add_pivot(_visual, Vector3(-1.3, h * 0.72, 0), &"left_arm")
	_add_box(la, Vector3(0.5, 1.8, 0.5), Vector3(-0.1, -0.9, 0), dark, &"left_arm")
	_add_box(la, Vector3(0.2, 1.2, 1.2), Vector3(-0.3, -1.6, -0.6), pale, &"left_arm")   # parrying dagger guard
