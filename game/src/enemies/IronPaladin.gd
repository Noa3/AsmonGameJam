class_name IronPaladin
extends BossBase
## Mission 1 boss (GDD §8.2). 6 m, two phases, teaches parry, aerial advantage and dodging.
## Phase 1: shield up (takes less damage). Shield charge, slash, grapple attempt.
## Phase 2 (< 50 % AP): the shield shatters in a slow-motion moment, the Paladin turns
## berserk: fast multi-hit flurry, ground stomp, shieldless rush.
## Aerial advantage: grapple and stomp only hit a grounded player. Dodging: the charge
## locks its line half-way through the tell. Placeholder boxes until the real model lands.

const SHIELD_DAMAGE_MULT := 0.55

var shield_up: bool = true
var _shield_nodes: Array[Node3D] = []

func _init() -> void:
	boss_id = &"iron_paladin"
	boss_name = "IRON PALADIN"
	boss_subtitle = "Guardian of the Broken Pass"
	max_ap = 1400
	height_m = 6.0
	move_speed = 6.5
	reward_id = &"iron_paladin"
	phase_thresholds = [0.5]

func _damage_mult() -> float:
	return SHIELD_DAMAGE_MULT if shield_up else 1.0

func _speed_mult() -> float:
	return 1.0 if phase == 1 else 1.35

func _attack_defs(for_phase: int) -> Array[Dictionary]:
	if for_phase == 1:
		return [
			{"id": &"slash", "limb": &"right_arm", "kind": "melee", "tell": 0.6, "hit_at": 0.12,
				"dmg": 55.0, "reach": 8.0, "arc": 150.0, "range_min": 0.0, "range_max": 8.0,
				"recover": 0.9, "weight": 3.0, "wind": -2.2, "strike": 0.9},
			{"id": &"shield_charge", "limb": &"left_arm", "kind": "charge", "tell": 0.6, "active": 0.55,
				"dmg": 75.0, "speed": 26.0, "width": 3.6, "range_min": 9.0, "range_max": 40.0,
				"recover": 1.4, "weight": 3.0, "wind": -0.35, "strike": -0.1},   # more would tip the shield flat
			{"id": &"grapple", "limb": &"left_arm", "kind": "grapple", "tell": 0.6, "hit_at": 0.15,
				"dmg": 30.0, "reach": 16.0, "arc": 40.0, "ground_only": true, "range_min": 6.0,
				"range_max": 16.0, "recover": 1.1, "weight": 2.0, "wind": 0.35, "strike": -0.6},
		]
	return [
		{"id": &"flurry", "limb": &"right_arm", "kind": "flurry", "tell": 0.6, "hit_at": 0.1,
			"hits": 5, "hit_interval": 0.2, "dmg": 28.0, "reach": 7.5, "arc": 170.0, "speed": 9.0,
			"range_min": 0.0, "range_max": 10.0, "recover": 0.7, "weight": 4.0, "wind": -2.2, "strike": 0.9},
		{"id": &"stomp", "limb": &"legs", "kind": "stomp", "tell": 0.6, "hit_at": 0.15,
			"dmg": 50.0, "reach": 10.5, "ground_only": true, "range_min": 0.0, "range_max": 10.5,
			"recover": 0.9, "weight": 2.0, "wind": 0.0, "strike": 0.0},
		{"id": &"rush", "limb": &"left_arm", "kind": "charge", "tell": 0.6, "active": 0.5,
			"dmg": 60.0, "speed": 34.0, "width": 3.6, "range_min": 9.0, "range_max": 40.0,
			"recover": 0.8, "weight": 3.0, "wind": -1.3, "strike": -0.2},
		{"id": &"slash", "limb": &"right_arm", "kind": "melee", "tell": 0.6, "hit_at": 0.1,
			"dmg": 55.0, "reach": 8.0, "arc": 150.0, "range_min": 0.0, "range_max": 8.0,
			"recover": 0.6, "weight": 1.5, "wind": -2.2, "strike": 0.9},
	]

func _on_phase_enter(new_phase: int) -> void:
	if new_phase == 2:
		shield_up = false
		for n in _shield_nodes:
			n.visible = false
		for sp in SHIELD_PARTS:
			hide_part(sp)
		show_broken("head_part", true)
		show_broken("torso", true)
		var shield_pos := global_position + Vector3(0, height_m * 0.4, 0) - global_transform.basis.x * 1.5 - global_transform.basis.z * 2.0
		_shatter(shield_pos, 22, 1.4, "res://assets/models/enemies/shield_shard_%d.glb", 7)   # shield shrapnel (GDD R7)
		# berserk look: the visor and trim start to glow steadily
		_set_glow(&"eyes", 1.0)
		_set_glow(&"body", 0.6)   # the heart behind the torn breast plate

const MODEL := "res://assets/models/enemies/iron_paladin.glb"
const MODEL_SCALE := 1.02   ## 5.9 m in his stance, the boss is 6 m
const SHIELD_PARTS: Array[String] = ["shield_1_part", "shield_2_part", "shield_3_part", "shield_4_part",
		"shield_5_part", "shield_6_part", "shield_7_part"]

func _build_visuals() -> void:
	var left: Array = ["arm_l"]
	left.append_array(SHIELD_PARTS)
	if _load_model(MODEL, MODEL_SCALE, {
			&"right_arm": ["arm_r", "mace"], &"left_arm": left, &"legs": ["leg_l", "leg_r"],
			&"eyes": ["head_part", "head_broken"], &"body": ["torso", "torso_broken"]},
			{&"right_arm": "upper_arm.R", &"left_arm": "upper_arm.L"}):
		return
	_build_placeholder()

func _build_placeholder() -> void:
	var steel := Color(0.36, 0.38, 0.44)
	var dark := Color(0.2, 0.21, 0.25)
	var gold := Color(0.78, 0.58, 0.18)
	var h := height_m
	# legs
	var legs := _add_pivot(_visual, Vector3(0, h * 0.4, 0), &"legs")
	_add_box(legs, Vector3(0.9, h * 0.4, 1.0), Vector3(-0.7, -h * 0.2, 0), dark, &"legs")
	_add_box(legs, Vector3(0.9, h * 0.4, 1.0), Vector3(0.7, -h * 0.2, 0), dark, &"legs")
	_add_box(legs, Vector3(1.2, 0.3, 1.5), Vector3(-0.7, -h * 0.4 + 0.15, -0.2), gold, &"legs")
	_add_box(legs, Vector3(1.2, 0.3, 1.5), Vector3(0.7, -h * 0.4 + 0.15, -0.2), gold, &"legs")
	# torso, pelvis, head
	_add_box(_visual, Vector3(2.6, 0.8, 1.3), Vector3(0, h * 0.42, 0), dark)
	_add_box(_visual, Vector3(3.0, 1.9, 1.7), Vector3(0, h * 0.62, 0), steel, &"torso")
	_add_box(_visual, Vector3(1.2, 0.5, 0.2), Vector3(0, h * 0.66, -0.9), gold)
	_add_box(_visual, Vector3(1.1, 1.0, 1.1), Vector3(0, h * 0.86, 0), steel, &"head")
	_add_box(_visual, Vector3(0.9, 0.18, 0.2), Vector3(0, h * 0.87, -0.58), Color(0.15, 0.05, 0.02), &"eyes")
	_add_box(_visual, Vector3(0.25, 0.6, 0.9), Vector3(0, h * 0.95, 0.1), gold)   # crest
	# right arm with sword
	var ra := _add_pivot(_visual, Vector3(1.9, h * 0.72, 0), &"right_arm")
	_add_box(ra, Vector3(0.9, 0.9, 0.9), Vector3(0.1, 0.0, 0), gold, &"right_arm")
	_add_box(ra, Vector3(0.7, 1.7, 0.7), Vector3(0.2, -1.0, 0), steel, &"right_arm")
	_add_box(ra, Vector3(0.35, 0.3, 3.6), Vector3(0.2, -1.9, -1.8), Color(0.75, 0.78, 0.85), &"right_arm", 0.9)
	# left arm with shield
	var la := _add_pivot(_visual, Vector3(-1.9, h * 0.72, 0), &"left_arm")
	_add_box(la, Vector3(0.9, 0.9, 0.9), Vector3(-0.1, 0.0, 0), gold, &"left_arm")
	_add_box(la, Vector3(0.7, 1.7, 0.7), Vector3(-0.2, -1.0, 0), steel, &"left_arm")
	var shield := _add_box(la, Vector3(0.35, 3.2, 2.2), Vector3(-0.7, -1.0, -0.9), Color(0.5, 0.5, 0.56), &"left_arm")
	var rim := _add_box(la, Vector3(0.4, 1.0, 0.9), Vector3(-0.75, -1.0, -0.9), gold, &"left_arm")
	_shield_nodes = [shield, rim]
