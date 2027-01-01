class_name CrimsonClaw
extends BossBase
## Mission 3 finale, duelist 1 (docs/MISSIONS.md). 6.5 m brawler with two huge claws: relentless
## pressure, big readable reach, a leaping dive. Where the Iron Paladin is a wall and the Colossus
## a slow giant, the Claw never stops moving and punishes standing still.
## Enraged (Blue Rapier fell): faster and harder.

func _init() -> void:
	boss_id = &"crimson_claw"
	boss_name = "CRIMSON CLAW"
	boss_subtitle = "Commander of the Thirteenth Strike"
	max_ap = 1700
	height_m = 5.5
	move_speed = 8.5
	stop_distance = 3.5
	phase_thresholds = []
	poise_max = 300.0
	victory_on_defeat = false

func _attack_defs(_p: int) -> Array[Dictionary]:
	return [
		{"id": &"claw_rake", "limb": &"right_arm", "kind": "melee", "tell": 0.6, "hit_at": 0.1,
			"dmg": 45.0, "reach": 8.0, "arc": 130.0, "range_min": 0.0, "range_max": 8.0,
			"recover": 0.55, "weight": 4.0, "wind": -2.0, "strike": 1.1},
		{"id": &"twin_claw", "limb": &"left_arm", "kind": "flurry", "tell": 0.6, "hit_at": 0.1,
			"hits": 3, "hit_interval": 0.22, "dmg": 30.0, "reach": 8.0, "arc": 160.0, "speed": 7.0,
			"range_min": 0.0, "range_max": 10.0, "recover": 0.7, "weight": 3.0, "wind": -2.0, "strike": 1.0},
		{"id": &"crimson_dive", "limb": &"legs", "kind": "charge", "tell": 0.7, "active": 0.6,
			"dmg": 65.0, "speed": 32.0, "width": 4.0, "range_min": 10.0, "range_max": 45.0,
			"recover": 1.0, "weight": 3.0, "wind": 0.0, "strike": 0.0},
		{"id": &"ground_crush", "limb": &"legs", "kind": "stomp", "tell": 0.7, "hit_at": 0.15,
			"dmg": 40.0, "reach": 9.0, "ground_only": true, "range_min": 0.0, "range_max": 9.0,
			"recover": 0.9, "weight": 1.5, "wind": 0.0, "strike": 0.0},
	]

const MODEL := "res://assets/models/enemies/crimson_claw.glb"

func _build_visuals() -> void:
	if _load_model(MODEL, 1.1, {
			&"right_arm": ["arm_r", "claws_r"], &"left_arm": ["arm_l", "claws_l"],
			&"legs": ["leg_l", "leg_r"], &"eyes": ["head", "horns"], &"torso": ["torso"]},
			{&"right_arm": "upper_arm.R", &"left_arm": "upper_arm.L"}):
		return
	_build_placeholder()

## Damage state when the partner falls: torn-open parts (the model's `_broken` versions).
func enrage() -> void:
	super()
	for p in ["torso", "claws_r", "horns", "tail"]:
		show_broken(p, true)

func _build_placeholder() -> void:
	var red := Color(0.6, 0.08, 0.1)
	var dark := Color(0.15, 0.1, 0.12)
	var bone := Color(0.85, 0.8, 0.7)
	var h := height_m
	var legs := _add_pivot(_visual, Vector3(0, h * 0.4, 0), &"legs")
	for sx in [-1.0, 1.0]:
		_add_box(legs, Vector3(0.9, h * 0.22, 1.0), Vector3(sx * 0.8, -h * 0.11, 0.3), dark, &"legs")
		_add_box(legs, Vector3(0.8, h * 0.22, 0.9), Vector3(sx * 0.8, -h * 0.3, -0.3), red, &"legs")
	_add_box(_visual, Vector3(2.4, 2.6, 1.6), Vector3(0, h * 0.58, 0), red, &"torso")
	_add_box(_visual, Vector3(3.2, 0.7, 1.8), Vector3(0, h * 0.74, 0), dark)   # shoulder yoke
	_add_box(_visual, Vector3(1.0, 1.0, 1.0), Vector3(0, h * 0.86, -0.1), dark, &"head")
	_add_box(_visual, Vector3(0.7, 0.15, 0.2), Vector3(0, h * 0.87, -0.6), Color(0.3, 0.05, 0.03), &"eyes")
	for sx in [-1.0, 1.0]:
		var limb: StringName = &"right_arm" if sx > 0.0 else &"left_arm"
		var arm := _add_pivot(_visual, Vector3(sx * 1.9, h * 0.73, 0), limb)
		_add_box(arm, Vector3(0.8, 0.8, 0.8), Vector3.ZERO, dark, limb)
		_add_box(arm, Vector3(0.6, 2.4, 0.6), Vector3(sx * 0.1, -1.4, 0), red, limb)
		for i in 3:   # three claw blades per hand
			_add_box(arm, Vector3(0.15, 0.2, 2.6), Vector3(sx * 0.1 + (i - 1) * 0.35, -2.7, -1.2), bone, limb, 0.9)
