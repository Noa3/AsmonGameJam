class_name FoundryColossus
extends BossBase
## Mission 2 boss (docs/MISSIONS.md). 12 m, slow and heavy. Teaches aim: hits near its glowing
## WEAK POINTS (two shoulder pipes up high, two knee joints low) do double damage; a weak point
## that takes enough damage bursts and staggers the boss. Pipes need the player in the air,
## knees are reachable on the ground. A broken knee slows the Colossus down.
## Phase 2 (< 60 % AP): the boiler overheats, pipes and knees are rebuilt (one more round of
## weak points), and steam barrage plus a rolling charge join the attacks.
## Placeholder boxes until the real model lands; weak_points only need world positions.

signal weak_point_hit(kind: StringName)
signal weak_point_broken(kind: StringName)

const WEAK_MULT := 2.0
const WEAK_RADIUS := 4.5
const WEAK_HP := 220.0

## [{node, kind, hp, broken, mats}]
var weak_points: Array[Dictionary] = []

func _init() -> void:
	boss_id = &"foundry_colossus"
	boss_name = "FOUNDRY COLOSSUS"
	boss_subtitle = "The Furnace That Walks"
	max_ap = 3200
	height_m = 12.0
	move_speed = 3.6
	stop_distance = 9.0
	aggro_range = 70.0
	poise_max = 520.0
	reward_id = &"foundry_colossus"
	phase_thresholds = [0.6]

func _speed_mult() -> float:
	var m := 1.0 if phase == 1 else 1.25
	for w in weak_points:
		if w["kind"] == &"knee" and w["broken"]:
			m *= 0.75
	return m

func _attack_defs(for_phase: int) -> Array[Dictionary]:
	var base: Array[Dictionary] = [
		{"id": &"piston_slam", "limb": &"right_arm", "kind": "melee", "tell": 0.8, "hit_at": 0.2,
			"dmg": 70.0, "reach": 14.0, "arc": 110.0, "range_min": 0.0, "range_max": 14.0,
			"recover": 1.6 if for_phase == 1 else 1.1, "weight": 3.0, "wind": -2.3, "strike": 1.0},
		{"id": &"steam_vent", "limb": &"legs", "kind": "stomp", "tell": 0.8, "hit_at": 0.2,
			"dmg": 55.0, "reach": 16.0, "ground_only": true, "range_min": 0.0, "range_max": 16.0,
			"recover": 1.4 if for_phase == 1 else 1.0, "weight": 2.0, "wind": 0.0, "strike": 0.0},
		{"id": &"slag_sweep", "limb": &"left_arm", "kind": "melee", "tell": 0.8, "hit_at": 0.25,
			"dmg": 60.0, "reach": 15.0, "arc": 220.0, "range_min": 0.0, "range_max": 15.0,
			"recover": 1.5 if for_phase == 1 else 1.1, "weight": 2.5, "wind": -1.8, "strike": 0.8},
	]
	if for_phase == 1:
		return base
	base.append({"id": &"steam_barrage", "limb": &"right_arm", "kind": "flurry", "tell": 0.7, "hit_at": 0.15,
		"hits": 4, "hit_interval": 0.35, "dmg": 35.0, "reach": 14.0, "arc": 150.0, "speed": 3.0,
		"range_min": 0.0, "range_max": 16.0, "recover": 1.0, "weight": 3.0, "wind": -2.3, "strike": 1.0})
	base.append({"id": &"rolling_charge", "limb": &"legs", "kind": "charge", "tell": 0.9, "active": 0.9,
		"dmg": 90.0, "speed": 20.0, "width": 7.0, "range_min": 15.0, "range_max": 60.0,
		"recover": 1.8, "weight": 4.0, "wind": 0.0, "strike": 0.0})
	return base

# ------------------------------------------------------------------ weak points
func _weak_index_near(from: Vector3) -> int:
	var chest := from + Vector3.UP * 2.5
	var best := -1
	var best_d := WEAK_RADIUS
	for i in weak_points.size():
		var w := weak_points[i]
		if w["broken"]:
			continue
		var d := chest.distance_to((w["node"] as Node3D).global_position)
		if d <= best_d:
			best_d = d
			best = i
	return best

func remaining_weak_points() -> int:
	var n := 0
	for w in weak_points:
		if not w["broken"]:
			n += 1
	return n

func take_damage(amount: float, from_position: Vector3 = Vector3.ZERO, stagger: bool = true) -> bool:
	var fighting := state == State.CHASE or state == State.TELL or state == State.ATTACK \
			or state == State.RECOVER or state == State.STAGGER
	var idx := _weak_index_near(from_position) if fighting else -1
	var mult := 1.0
	var burst := false
	if idx >= 0:
		mult = WEAK_MULT
		var w := weak_points[idx]
		w["hp"] = float(w["hp"]) - amount
		weak_point_hit.emit(w["kind"])
		_flash_weak(w, 1.0)
		if float(w["hp"]) <= 0.0:
			burst = true
			_break_weak(w)
	var killed := super(amount * mult, from_position, stagger)
	if burst and (state == State.CHASE or state == State.TELL or state == State.ATTACK or state == State.RECOVER):
		_enter_stagger(2.5)
	return killed

func _break_weak(w: Dictionary) -> void:
	w["broken"] = true
	if w.has("part"):
		show_broken(w["part"], true)
		set_part_tell(w["part"], 0.0)
	else:
		(w["node"] as Node3D).visible = false
	_shatter((w["node"] as Node3D).global_position, 12, 1.1)
	CinematicCamera.shake(get_tree(), 0.5, 0.4)
	weak_point_broken.emit(w["kind"])

func _flash_weak(w: Dictionary, amount: float) -> void:
	if w.has("part"):
		set_part_tell(w["part"], amount)
		get_tree().create_timer(0.15, true, false, true).timeout.connect(func():
			if not w["broken"]:
				set_part_tell(w["part"], 0.4))
		return
	for m: StandardMaterial3D in w["mats"]:
		m.emission_energy_multiplier = 2.0 + amount * 5.0
	get_tree().create_timer(0.15, true, false, true).timeout.connect(func():
		for m: StandardMaterial3D in w["mats"]:
			m.emission_energy_multiplier = 2.0)

func _add_weak(parent: Node3D, pos: Vector3, kind: StringName) -> void:
	var holder := Node3D.new()
	holder.position = pos
	parent.add_child(holder)
	var mi := _add_box(holder, Vector3(1.4, 1.4, 1.4), Vector3.ZERO, Color(1.0, 0.55, 0.15), &"", 0.0)
	var mat := mi.material_override as StandardMaterial3D
	mat.emission_enabled = true
	mat.emission = Color(1.0, 0.45, 0.1)
	mat.emission_energy_multiplier = 2.0
	weak_points.append({"node": holder, "kind": kind, "hp": WEAK_HP, "broken": false, "mats": [mat]})

func _on_phase_enter(new_phase: int) -> void:
	if new_phase == 2:
		# the boiler overheats: pipes and knees grow back, everything glows hotter
		for w in weak_points:
			w["hp"] = WEAK_HP
			w["broken"] = false
			if w.has("part"):
				show_broken(w["part"], false)
				set_part_tell(w["part"], 0.4)
			else:
				(w["node"] as Node3D).visible = true
		show_broken("torso", true)
		show_broken("chimney_part", true)
		_set_glow(&"core", 0.6)
		_shatter(global_position + Vector3(0, height_m * 0.7, 0), 24, 2.0, "res://assets/models/enemies/shatter_%02d.glb", 20)

const MODEL := "res://assets/models/enemies/forge_colossus.glb"
const CORNERS: Array[String] = ["FL", "FR", "BL", "BR"]

## Real model: four legs, so four knees and four steam pipes are the weak points.
func _build_model() -> bool:
	if not _load_model(MODEL, 1.0, {
			&"right_arm": ["arm_r"], &"left_arm": ["arm_l"],
			&"legs": ["leg_fl", "leg_fr", "leg_bl", "leg_br"],
			&"core": ["torso"], &"eyes": ["head_part"], &"body": ["body_part"]},
			{&"right_arm": "upper_arm.R", &"left_arm": "upper_arm.L"}):
		return false
	for c in CORNERS:
		var lc := c.to_lower()
		for pair in [[&"knee", "steam_knee_", "knee_"], [&"pipe", "steam_pipe_", "pipe_"]]:
			var part: String = pair[2] + lc
			weak_points.append({"node": bone_marker(pair[1] + c), "kind": pair[0], "hp": WEAK_HP,
					"broken": false, "mats": [], "part": part})
			set_part_tell(part, 0.4)   # weak points glow softly all the time
	return true

func _build_visuals() -> void:
	if _build_model():
		return
	_build_placeholder()

func _build_placeholder() -> void:
	var iron := Color(0.27, 0.26, 0.28)
	var brass := Color(0.7, 0.5, 0.2)
	var rust := Color(0.4, 0.22, 0.14)
	var h := height_m
	var legs := _add_pivot(_visual, Vector3(0, h * 0.35, 0), &"legs")
	for sx in [-1.0, 1.0]:
		_add_box(legs, Vector3(2.4, h * 0.3, 2.6), Vector3(sx * 2.0, -h * 0.17, 0), iron, &"legs")
		_add_box(legs, Vector3(3.0, 0.8, 3.6), Vector3(sx * 2.0, -h * 0.35 + 0.4, -0.3), rust, &"legs")
		_add_weak(legs, Vector3(sx * 2.0, -h * 0.17, -1.6), &"knee")
	_add_box(_visual, Vector3(7.5, 3.0, 4.5), Vector3(0, h * 0.42, 0), rust)
	_add_box(_visual, Vector3(8.5, 4.6, 5.0), Vector3(0, h * 0.62, 0), iron, &"torso")
	_add_box(_visual, Vector3(3.6, 3.0, 0.4), Vector3(0, h * 0.62, -2.7), Color(0.15, 0.05, 0.02), &"core")   # furnace door
	_add_box(_visual, Vector3(2.6, 2.0, 2.6), Vector3(0, h * 0.85, 0.3), brass)
	_add_box(_visual, Vector3(1.6, 3.4, 1.6), Vector3(-1.6, h * 0.96, 1.2), iron)   # chimneys
	_add_box(_visual, Vector3(1.6, 3.0, 1.6), Vector3(1.6, h * 0.94, 1.2), iron)
	_add_box(_visual, Vector3(1.4, 0.6, 0.3), Vector3(0, h * 0.85, -1.4), Color(0.2, 0.05, 0.02), &"eyes")
	for sx in [-1.0, 1.0]:
		var pipe := Vector3(sx * 4.6, h * 0.8, 1.2)
		_add_box(_visual, Vector3(1.0, 3.0, 1.0), pipe, brass)
		_add_weak(_visual, pipe + Vector3(0, 1.0, -0.9), &"pipe")
	var ra := _add_pivot(_visual, Vector3(5.4, h * 0.7, 0), &"right_arm")
	_add_box(ra, Vector3(2.2, 2.2, 2.2), Vector3(0, 0, 0), brass, &"right_arm")
	_add_box(ra, Vector3(1.8, 4.6, 1.8), Vector3(0.3, -3.2, 0), iron, &"right_arm")
	_add_box(ra, Vector3(3.6, 3.0, 3.6), Vector3(0.3, -6.0, -0.8), rust, &"right_arm")   # piston fist
	var la := _add_pivot(_visual, Vector3(-5.4, h * 0.7, 0), &"left_arm")
	_add_box(la, Vector3(2.2, 2.2, 2.2), Vector3(0, 0, 0), brass, &"left_arm")
	_add_box(la, Vector3(1.8, 4.6, 1.8), Vector3(-0.3, -3.2, 0), iron, &"left_arm")
	_add_box(la, Vector3(1.0, 1.2, 5.5), Vector3(-0.3, -6.0, -2.4), rust, &"left_arm")   # slag ladle blade
