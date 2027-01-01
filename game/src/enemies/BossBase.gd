class_name BossBase
extends CharacterBody3D
## Reusable boss skeleton (GDD §8.2). Subclasses supply the look (_build_visuals), the attack
## list per phase (_attack_defs) and phase hooks (_on_phase_enter); everything else is shared:
##   entrance cinematic -> phases by AP threshold -> telegraphed attacks -> finisher.
##
## Rules every boss keeps (Noa's compass: readable for first-time live viewers):
##  * Every attack has a TELL: the limb glows and a red danger zone shows for >= 0.6 s.
##    The ATTACK state cannot start before that time has run (never skips).
##  * Each phase change fires exactly once, with a slow-motion dip and a pull-back camera.
##  * The last hit plays a slow-motion orbit finisher, then the player gets control back.
##
## Interfaces: take_damage() is what MechCombat calls; notify_parried() is for the parry system.
## Attack def keys: id, limb, kind (melee|flurry|charge|grapple|stomp), tell, hit_at, hits,
## hit_interval, dmg, reach, arc, range_min, range_max, recover, speed, ground_only, weight.

enum State { DORMANT, ENTRANCE, CHASE, TELL, ATTACK, RECOVER, STAGGER, PHASE_CHANGE, DYING, DEAD }

signal entrance_started
signal entrance_finished
signal phase_changed(phase: int)
signal tell_started(attack: StringName, limb: StringName, duration: float)
signal attack_started(attack: StringName)
signal attack_hit(attack: StringName, target: Node3D, damage: float)
signal staggered
signal parried
signal ap_changed(ap: int, max_ap: int)
signal enraged_signal
signal finisher_started
signal defeated(boss_id: StringName)
signal reward_done(part_id: StringName)   ## after the reward choice (or at once when there is none)

const TELL_TIME := 0.6   ## minimum telegraph, GDD §8.2 tell system

@export var boss_id: StringName = &"boss"
@export var boss_name: String = "Boss"
@export var boss_subtitle: String = ""
@export var max_ap: int = 1000
@export var height_m: float = 6.0
@export var move_speed: float = 6.0
@export var stop_distance: float = 4.5
@export var aggro_range: float = 45.0
@export var phase_thresholds: Array[float] = [0.5]   ## fraction of AP where phase 2, 3... start
@export var poise_max: float = 260.0
@export var recover_bonus: float = 1.3               ## damage multiplier while the boss recovers
@export var auto_start: bool = true                  ## entrance begins when the player comes close
@export var mark_seen: bool = true                   ## write "entrance seen" to the save file
@export var honor_save: bool = true                  ## a seen entrance is not replayed after a retry
@export var reward_id: StringName = &""             ## BossRewards id; offers 1 of 2 parts after the victory
@export var offer_reward: bool = true                ## test arenas switch this off (the choice is saved)
@export var use_model: bool = true                   ## real 3D model when the file exists, else boxes
@export var quick_entrance: bool = false            ## name card only, no long scene (second boss of a duo)
@export var victory_on_defeat: bool = true           ## false for bosses that are only part of a finale
@export var enrage_mult: float = 1.3                 ## damage and speed bonus once enraged
@export var cinematic_scale: float = 1.0             ## < 1 shortens every cinematic (tests)

var phase: int = 1
var enraged: bool = false
var finisher_short: bool = false    ## brief slow-motion death (another boss is still fighting)
var ratio_override: Callable = Callable()   ## returns the 0..1 value the music should use
var ap: float
var state: State = State.DORMANT
var target: Node3D
var rng := RandomNumberGenerator.new()
var current_attack: Dictionary = {}
var limbs: Dictionary = {}          ## limb name -> Node3D pivot (subclass fills in _build_visuals)
var tells_started: int = 0
var attacks_started: int = 0
var phase_changes: int = 0
var gravity: float = 24.0

var model: Node3D                   ## the imported boss model (null while the placeholder is used)
var model_skeleton: Skeleton3D
var _parts: Dictionary = {}         ## mesh name -> MeshInstance3D
var _limb_parts: Dictionary = {}    ## limb -> Array[String] of part names
var _limb_bones: Dictionary = {}    ## limb -> bone name animated for wind-up / strike
var _bone_angle: Dictionary = {}
var _limb_mats: Dictionary = {}     ## limb name -> Array[StandardMaterial3D]
var _state_time: float = 0.0
var _cooldown: float = 0.6
var _yaw: float = 0.0
var _locked_dir: Vector3 = Vector3.FORWARD
var _hits_done: int = 0
var _hit_once: bool = false
var _poise: float = 0.0
var _last_attack: StringName = &""
var _stagger_time: float = 0.0
var _danger: MeshInstance3D
var _danger_mat: StandardMaterial3D
var _visual: Node3D
var _glow_limb: StringName = &""
var _shake_after_tell: bool = false

func _ready() -> void:
	ap = float(max_ap)
	add_to_group(&"enemy")
	add_to_group(&"boss")
	var col := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = height_m * 0.22
	shape.height = height_m
	col.shape = shape
	col.position.y = height_m * 0.5
	add_child(col)
	_visual = Node3D.new()
	_visual.name = "Visual"
	add_child(_visual)
	_build_visuals()
	_build_danger_marker()
	rng.randomize()

# ------------------------------------------------------------------ virtuals
## Build the placeholder (or swap in the real model). Fill `limbs` with pivots and use _add_box().
func _build_visuals() -> void:
	_add_box(_visual, Vector3(2.0, height_m * 0.6, 1.2), Vector3(0, height_m * 0.5, 0), Color(0.4, 0.4, 0.45), &"body")

## The attacks available in `for_phase` (1-based). See the header for the keys.
func _attack_defs(_for_phase: int) -> Array[Dictionary]:
	return []

func _on_phase_enter(_new_phase: int) -> void:
	pass

func _speed_mult() -> float:
	return 1.0

func _damage_mult() -> float:
	return 1.0

# ------------------------------------------------------------------ helpers for visuals
func _add_box(parent: Node3D, size: Vector3, pos: Vector3, color: Color, limb: StringName = &"",
		metallic: float = 0.6) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.metallic = metallic
	mat.roughness = 0.45
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	if limb != &"":
		if not _limb_mats.has(limb):
			_limb_mats[limb] = []
		_limb_mats[limb].append(mat)
	return mi

func _add_pivot(parent: Node3D, pos: Vector3, limb: StringName) -> Node3D:
	var n := Node3D.new()
	n.position = pos
	n.name = String(limb)
	parent.add_child(n)
	limbs[limb] = n
	return n

func _set_glow(limb: StringName, amount: float) -> void:
	if model != null:
		for pn: String in _limb_parts.get(limb, []):
			set_part_tell(pn, amount)
	if _limb_mats.has(limb):
		for m: StandardMaterial3D in _limb_mats[limb]:
			m.emission_enabled = amount > 0.01
			m.emission = Color(1.0, 0.3, 0.08)
			m.emission_energy_multiplier = amount * 4.0

# ------------------------------------------------------------------ real model
## Loads a boss glb (docs/MODELING_GUIDE.md: one skinned mesh per part, `<part>_broken` variants,
## `tell_color` instance parameter). The model faces +Z, the game's forward is -Z, so it is turned.
## limb_parts: limb -> mesh names that glow and belong to it. limb_bones: limb -> bone that swings.
func _load_model(path: String, model_scale: float, limb_parts: Dictionary, limb_bones: Dictionary) -> bool:
	if not use_model or not ResourceLoader.exists(path):
		return false
	var ps := load(path) as PackedScene
	if ps == null:
		return false
	model = ps.instantiate() as Node3D
	model.rotation.y = PI
	model.scale = Vector3.ONE * model_scale
	_visual.add_child(model)
	var sk := model.find_children("*", "Skeleton3D", true, false)
	model_skeleton = sk[0] if not sk.is_empty() else null
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		_parts[String(mi.name)] = mi
		if String(mi.name).ends_with("_broken"):
			mi.visible = false
	_limb_parts = limb_parts
	_limb_bones = limb_bones
	for limb: StringName in limb_parts:
		limbs[limb] = model   # something to exist in `limbs`; the animation uses the bones
	return true

func set_part_tell(part: String, amount: float) -> void:
	var mi := _parts.get(part) as MeshInstance3D
	if mi != null:
		mi.set_instance_shader_parameter("tell_color", Color(1.0, 0.25, 0.08, clampf(amount, 0.0, 1.0)))

## Swaps a part for its torn-open `<part>_broken` version (or back).
func show_broken(part: String, broken: bool) -> void:
	var whole := _parts.get(part) as MeshInstance3D
	var torn := _parts.get(part + "_broken") as MeshInstance3D
	if torn == null:   # "head_part" and "head_broken" (a part must not be named like its bone)
		torn = _parts.get(part.trim_suffix("_part") + "_broken") as MeshInstance3D
	if whole != null and torn != null:
		whole.visible = not broken
		torn.visible = broken

func hide_part(part: String) -> void:
	var mi := _parts.get(part) as MeshInstance3D
	if mi != null:
		mi.visible = false

## Model-space position of a bone (for weak points, effects). Parent node is the model.
func bone_marker(bone: String) -> Node3D:
	var m := Node3D.new()
	model.add_child(m)
	if model_skeleton != null:
		var i := model_skeleton.find_bone(bone)
		if i >= 0:
			m.position = model_skeleton.get_bone_global_rest(i).origin
	return m

func _swing_bone(limb: StringName, angle: float) -> void:
	var skel := model_skeleton
	if skel == null:
		return
	var i := skel.find_bone(String(_limb_bones[limb]))
	if i < 0:
		return
	var rest_g := skel.get_bone_global_rest(i)
	var parent := skel.get_bone_parent(i)
	var parent_b := skel.get_bone_global_rest(parent).basis if parent >= 0 else Basis.IDENTITY
	# the model is mirrored to the game (turned by PI), so a swing about the game's X is -X here
	var new_g := Basis(Vector3.RIGHT, -angle) * rest_g.basis
	skel.set_bone_pose_rotation(i, (parent_b.inverse() * new_g).get_rotation_quaternion())

func _clear_glow() -> void:
	if _glow_limb != &"":
		_set_glow(_glow_limb, 0.0)
		_glow_limb = &""

# ------------------------------------------------------------------ danger marker
func _build_danger_marker() -> void:
	_danger = MeshInstance3D.new()
	_danger.top_level = true
	_danger.visible = false
	_danger_mat = StandardMaterial3D.new()
	_danger_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_danger_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_danger_mat.albedo_color = Color(1.0, 0.15, 0.05, 0.25)
	_danger_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_danger.material_override = _danger_mat
	add_child(_danger)

static func sector_mesh(radius: float, arc_deg: float, segments: int = 24) -> ArrayMesh:
	var verts := PackedVector3Array()
	var idx := PackedInt32Array()
	verts.append(Vector3.ZERO)
	var half := deg_to_rad(arc_deg) * 0.5
	for i in segments + 1:
		var a := -half + (half * 2.0) * float(i) / float(segments)
		# forward is -Z
		verts.append(Vector3(sin(a) * radius, 0.0, -cos(a) * radius))
	for i in segments:
		idx.append_array([0, i + 2, i + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m

func _show_danger(def: Dictionary) -> void:
	var kind: String = def["kind"]
	if kind == "charge":
		var bm := BoxMesh.new()
		bm.size = Vector3(float(def.get("width", 3.6)), 0.05, float(def["speed"]) * float(def["active"]))
		_danger.mesh = bm
	else:
		var arc: float = 360.0 if kind == "stomp" else float(def["arc"])
		_danger.mesh = sector_mesh(float(def["reach"]), arc)
	_danger.visible = true
	_place_danger()

func _place_danger() -> void:
	var def := current_attack
	if def.is_empty():
		return
	if String(def["kind"]) == "charge":
		var length: float = float(def["speed"]) * float(def["active"])
		_danger.global_position = global_position + _locked_dir * (length * 0.5) + Vector3.UP * 0.1
	else:
		_danger.global_position = global_position + Vector3.UP * 0.1
	_danger.global_rotation = Vector3(0, _yaw, 0)

func _hide_danger() -> void:
	if _danger != null:
		_danger.visible = false

# ------------------------------------------------------------------ main loop
func _physics_process(delta: float) -> void:
	if target == null or not is_instance_valid(target):
		target = get_tree().get_first_node_in_group(&"player") as Node3D
	_state_time += delta
	_poise = maxf(0.0, _poise - 45.0 * delta)
	_cooldown = maxf(0.0, _cooldown - delta)
	var to_target := Vector3.ZERO
	var dist := 9999.0
	if target != null:
		to_target = target.global_position - global_position
		to_target.y = 0.0
		dist = to_target.length()
	match state:
		State.DORMANT:
			velocity.x = 0.0
			velocity.z = 0.0
			if auto_start and target != null and dist < aggro_range:
				begin_entrance()
		State.CHASE:
			_face(to_target, 4.0 * delta)
			if dist > stop_distance:
				var dir := to_target / maxf(dist, 0.01)
				var sp := move_speed * _speed_mult() * (enrage_mult if enraged else 1.0)
				velocity.x = dir.x * sp
				velocity.z = dir.z * sp
			else:
				velocity.x = move_toward(velocity.x, 0.0, 30.0 * delta)
				velocity.z = move_toward(velocity.z, 0.0, 30.0 * delta)
			if _cooldown <= 0.0 and target != null:
				_pick_attack(dist)
		State.TELL:
			velocity.x = move_toward(velocity.x, 0.0, 40.0 * delta)
			velocity.z = move_toward(velocity.z, 0.0, 40.0 * delta)
			var tell := _tell_time(current_attack)
			# follows the player for the first half, then the direction is locked (fair dodging)
			if _state_time < tell * 0.5:
				_face(to_target, 6.0 * delta)
			_locked_dir = _forward()
			var k := clampf(_state_time / tell, 0.0, 1.0)
			_set_glow(_glow_limb, 0.3 + 0.7 * k)
			_danger_mat.albedo_color.a = 0.18 + 0.3 * k
			_place_danger()
			if _state_time >= tell:
				_begin_attack()
		State.ATTACK:
			_run_attack(delta)
		State.RECOVER:
			velocity.x = move_toward(velocity.x, 0.0, 40.0 * delta)
			velocity.z = move_toward(velocity.z, 0.0, 40.0 * delta)
			if _state_time >= float(current_attack.get("recover", 1.0)):
				_set_state(State.CHASE)
				_cooldown = 0.25
		State.STAGGER:
			velocity.x = move_toward(velocity.x, 0.0, 40.0 * delta)
			velocity.z = move_toward(velocity.z, 0.0, 40.0 * delta)
			if _state_time >= _stagger_time:
				_poise = 0.0
				_set_state(State.CHASE)
				_cooldown = 0.4
		_:
			velocity.x = move_toward(velocity.x, 0.0, 40.0 * delta)
			velocity.z = move_toward(velocity.z, 0.0, 40.0 * delta)
	velocity.y = velocity.y - gravity * delta if not is_on_floor() else -0.5
	if state != State.DEAD:
		move_and_slide()
	_animate(delta)

func _tell_time(def: Dictionary) -> float:
	return maxf(float(def.get("tell", TELL_TIME)), TELL_TIME)

func _set_state(s: State) -> void:
	state = s
	_state_time = 0.0

func _forward() -> Vector3:
	return Vector3(-sin(_yaw), 0.0, -cos(_yaw))

func _face(to_target: Vector3, weight: float) -> void:
	if to_target.length() < 0.1:
		return
	var want := atan2(-to_target.x, -to_target.z)
	_yaw = lerp_angle(_yaw, want, clampf(weight, 0.0, 1.0))
	rotation.y = _yaw

# ------------------------------------------------------------------ attacks
func _pick_attack(dist: float) -> void:
	var options: Array[Dictionary] = []
	var total := 0.0
	for d in _attack_defs(phase):
		if dist < float(d["range_min"]) or dist > float(d["range_max"]):
			continue
		if d["id"] == _last_attack:
			continue
		options.append(d)
		total += float(d.get("weight", 1.0))
	if options.is_empty():
		return
	var roll := rng.randf() * total
	for d in options:
		roll -= float(d.get("weight", 1.0))
		if roll <= 0.0:
			_begin_tell(d)
			return
	_begin_tell(options[0])

## Starts an attack on purpose (tests, scripted set pieces). Only from CHASE.
func start_attack(id: StringName) -> bool:
	if state != State.CHASE:
		return false
	for d in _attack_defs(phase):
		if d["id"] == id:
			_begin_tell(d)
			return true
	return false

func _begin_tell(def: Dictionary) -> void:
	current_attack = def
	_last_attack = def["id"]
	_set_state(State.TELL)
	tells_started += 1
	_clear_glow()
	_glow_limb = def["limb"]
	_set_glow(_glow_limb, 0.3)
	_danger_mat.albedo_color.a = 0.18
	_locked_dir = _forward()
	_show_danger(def)
	tell_started.emit(def["id"], def["limb"], _tell_time(def))

func _begin_attack() -> void:
	_set_state(State.ATTACK)
	_hits_done = 0
	_hit_once = false
	attacks_started += 1
	_locked_dir = _forward()
	_hide_danger()
	attack_started.emit(current_attack["id"])

func _attack_duration(def: Dictionary) -> float:
	var kind: String = def["kind"]
	if kind == "charge":
		return float(def["active"])
	var hits: int = int(def.get("hits", 1))
	return float(def.get("hit_at", 0.15)) + float(def.get("hit_interval", 0.0)) * float(hits - 1) + 0.2

func _run_attack(delta: float) -> void:
	var d := current_attack
	var kind: String = d["kind"]
	match kind:
		"charge":
			var sp: float = d["speed"]
			velocity.x = _locked_dir.x * sp
			velocity.z = _locked_dir.z * sp
			if not _hit_once and target != null:
				var off := target.global_position - global_position
				var flat := Vector3(off.x, 0.0, off.z)
				var side: float = absf(flat.dot(Vector3(_locked_dir.z, 0, -_locked_dir.x)))
				if flat.length() < height_m * 0.7 and side < float(d.get("width", 3.6)) * 0.5 + 0.8 and absf(off.y) < height_m:
					_hit_once = true
					_deal_damage(d)
		"flurry":
			var adv: float = float(d.get("speed", 0.0))
			velocity.x = _locked_dir.x * adv
			velocity.z = _locked_dir.z * adv
			_tick_hits(d)
		_:
			velocity.x = move_toward(velocity.x, 0.0, 40.0 * delta)
			velocity.z = move_toward(velocity.z, 0.0, 40.0 * delta)
			_tick_hits(d)
	if _state_time >= _attack_duration(d):
		_end_attack()

func _tick_hits(d: Dictionary) -> void:
	var hits: int = int(d.get("hits", 1))
	while _hits_done < hits and _state_time >= float(d.get("hit_at", 0.15)) + float(d.get("hit_interval", 0.0)) * _hits_done:
		_hits_done += 1
		if _in_shape(d):
			_deal_damage(d)
		if String(d["kind"]) == "stomp":
			_spawn_shockwave(float(d["reach"]))
		CinematicCamera.shake(get_tree(), 0.25, 0.25)

func _end_attack() -> void:
	velocity.x = 0.0
	velocity.z = 0.0
	_clear_glow()
	_set_state(State.RECOVER)

func _in_shape(d: Dictionary) -> bool:
	if target == null:
		return false
	var off := target.global_position - global_position
	var flat := Vector3(off.x, 0.0, off.z)
	var dist := flat.length()
	if dist > float(d["reach"]) or off.y > height_m + 1.0 or off.y < -height_m:
		return false
	if bool(d.get("ground_only", false)) and not _target_grounded():
		return false
	if String(d["kind"]) != "stomp" and dist > 0.5:
		var cos_half := cos(deg_to_rad(float(d["arc"]) * 0.5))
		if _forward().dot(flat / dist) < cos_half:
			return false
	return true

func _target_grounded() -> bool:
	if target is CharacterBody3D:
		return (target as CharacterBody3D).is_on_floor()
	return target.global_position.y < 0.5

func _deal_damage(d: Dictionary) -> void:
	if target == null or not target.has_method(&"take_damage"):
		return
	var dmg: float = d["dmg"] * (enrage_mult if enraged else 1.0)
	target.take_damage(dmg, global_position)
	attack_hit.emit(d["id"], target, dmg)
	var hf := get_node_or_null("/root/HitFeedback")
	if hf != null:
		hf.on_hit(target.global_position + Vector3.UP * 2.0, 2.2)
	if String(d["kind"]) == "grapple" and target is CharacterBody3D:
		var pull := global_position - target.global_position
		pull.y = 0.0
		(target as CharacterBody3D).velocity += pull.normalized() * 28.0

func _spawn_shockwave(radius: float) -> void:
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = radius * 0.9
	tm.outer_radius = radius
	ring.mesh = tm
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(1.0, 0.7, 0.3, 0.8)
	ring.material_override = mat
	ring.top_level = true
	add_child(ring)
	ring.global_position = global_position + Vector3.UP * 0.2
	ring.scale = Vector3(0.1, 0.1, 0.1)
	var tw := ring.create_tween()
	tw.set_parallel(true)
	tw.tween_property(ring, "scale", Vector3.ONE, 0.35)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.35)
	tw.chain().tween_callback(ring.queue_free)

# ------------------------------------------------------------------ damage in
## MechCombat calls this. Returns true if the hit killed the boss.
func take_damage(amount: float, _from_position: Vector3 = Vector3.ZERO, _stagger: bool = true) -> bool:
	match state:
		State.DORMANT, State.ENTRANCE, State.PHASE_CHANGE, State.DYING, State.DEAD:
			return false
	var dmg := amount * _damage_mult()
	if state == State.RECOVER or state == State.STAGGER:
		dmg *= recover_bonus
	ap = maxf(0.0, ap - dmg)
	_poise += amount
	# a phase threshold stops the damage exactly there, then the cinematic runs
	var thr := _next_threshold_ap()
	if thr >= 0.0 and ap <= thr:
		ap = thr
		_emit_ap()
		_run_phase_change()
		return false
	_emit_ap()
	if ap <= 0.0:
		_run_finisher()
		return true
	if _poise >= poise_max and state != State.STAGGER:
		_enter_stagger(1.2)
	return false

func _next_threshold_ap() -> float:
	if phase - 1 < phase_thresholds.size():
		return phase_thresholds[phase - 1] * float(max_ap)
	return -1.0

## The partner fell: faster and harder from now on.
func enrage() -> void:
	if enraged:
		return
	enraged = true
	_set_glow(&"eyes", 1.0)
	CinematicCamera.shake(get_tree(), 0.3, 0.4)
	enraged_signal.emit()

func _emit_ap() -> void:
	ap_changed.emit(int(ap), max_ap)
	_audio_ap()

func _enter_stagger(duration: float) -> void:
	_clear_glow()
	_hide_danger()
	_stagger_time = duration
	_poise = 0.0
	_set_state(State.STAGGER)
	staggered.emit()

## For the parry system: a perfect parry on a tell/attack staggers the boss.
## Returns true if it worked (only while the boss is winding up or attacking).
func notify_parried() -> bool:
	if state != State.TELL and state != State.ATTACK:
		return false
	if bool(current_attack.get("unparryable", false)):
		return false
	TimeScaleFX.hitstop(get_tree(), 0.09)
	CinematicCamera.shared(get_tree()).flash(Color(1, 1, 1), 0.15)
	CinematicCamera.shake(get_tree(), 0.3, 0.3)
	_enter_stagger(1.8)
	parried.emit()
	return true

# ------------------------------------------------------------------ audio (docs/AUDIO.md)
func _audio(situation: Dictionary) -> void:
	var a := get_node_or_null("/root/Audio")
	if a != null and a.has_method(&"set_situation"):
		a.set_situation(situation)

func _audio_ap() -> void:
	var ratio := ap / float(max_ap)
	if ratio_override.is_valid():
		ratio = ratio_override.call()
	_audio({"boss_active": true, "boss_ap": ratio})

# ------------------------------------------------------------------ cinematics
func _cs(t: float) -> float:
	return t * cinematic_scale

func _cam_opts(extra: Dictionary = {}) -> Dictionary:
	var o := {"blend_in": _cs(0.4), "blend_out": _cs(0.5)}
	o.merge(extra, true)
	return o

func _dir_to_player() -> Vector3:
	if target == null:
		return _forward()
	var d := target.global_position - global_position
	d.y = 0.0
	return d.normalized() if d.length() > 0.1 else _forward()

func _chest() -> Vector3:
	return global_position + Vector3.UP * height_m * 0.6

## Call to start the boss fight sequence. Safe to call once.
func begin_entrance() -> void:
	if state != State.DORMANT:
		return
	_set_state(State.ENTRANCE)
	_audio({"cutscene": true})
	entrance_started.emit()
	var cam := CinematicCamera.shared(get_tree())
	var seen := false
	var save := get_node_or_null("/root/SaveSystem")
	if honor_save and save != null and save.has_method(&"can_skip_boss_entrance"):
		seen = save.can_skip_boss_entrance(boss_id)
	if seen or quick_entrance:
		# retries after a defeat: no long scene, only the name card
		cam.show_title(boss_name, boss_subtitle, _cs(2.0))
		_finish_entrance(false)
		return
	var k := height_m / 6.0
	var fwd := _dir_to_player()
	var right := fwd.cross(Vector3.UP)
	var p := global_position
	var shots: Array[Dictionary] = [
		CinematicCamera.shot(p + fwd * 13.0 * k + Vector3(0, 0.6, 0), p + fwd * 9.0 * k + Vector3(0, 1.4, 0),
			p + Vector3(0, height_m * 0.45, 0), _cs(2.4), 70.0, 55.0, p + Vector3(0, height_m * 0.7, 0)),
		CinematicCamera.shot(p + fwd * 6.5 * k + right * 2.5 * k + Vector3(0, height_m * 0.9, 0),
			p + fwd * 5.0 * k + right * 1.2 * k + Vector3(0, height_m * 0.92, 0),
			p + Vector3(0, height_m * 0.9, 0), _cs(1.8), 45.0, 32.0),
		CinematicCamera.shot(p + fwd * 7.0 * k + right * 7.0 * k + Vector3(0, 2.0, 0),
			p + fwd * 20.0 * k + right * 5.0 * k + Vector3(0, 5.5, 0),
			p + Vector3(0, height_m * 0.5, 0), _cs(2.0), 60.0, 72.0),
	]
	var idx_handler := func(i: int) -> void:
		if i == 1:
			# the roar
			CinematicCamera.shake(get_tree(), 0.5, 0.6)
			_spawn_shockwave(11.0 * k)
			cam.flash(Color(1, 0.85, 0.6), 0.2)
			cam.show_title(boss_name, boss_subtitle, _cs(3.4))
	cam.shot_changed.connect(idx_handler)
	cam.finished.connect(func(was_skipped: bool) -> void:
		if cam.shot_changed.is_connected(idx_handler):
			cam.shot_changed.disconnect(idx_handler)
		_finish_entrance(was_skipped), CONNECT_ONE_SHOT)
	cam.play(shots, _cam_opts({"skip_after": 0.0}))

func _finish_entrance(_was_skipped: bool) -> void:
	if mark_seen:
		var save := get_node_or_null("/root/SaveSystem")
		if save != null and save.has_method(&"mark_boss_seen"):
			save.mark_boss_seen(boss_id)
	_set_state(State.CHASE)
	_cooldown = 1.0
	_audio({"cutscene": false, "boss_active": true, "boss_ap": 1.0})
	entrance_finished.emit()

func _run_phase_change() -> void:
	_clear_glow()
	_hide_danger()
	current_attack = {}
	_set_state(State.PHASE_CHANGE)
	phase += 1
	phase_changes += 1
	_poise = 0.0
	velocity.x = 0.0
	velocity.z = 0.0
	_on_phase_enter(phase)   # e.g. shield shatters
	phase_changed.emit(phase)
	TimeScaleFX.dip(get_tree(), 0.05, _cs(1.0), _cs(0.35))
	CinematicCamera.shake(get_tree(), 0.6, 0.5)
	var cam := CinematicCamera.shared(get_tree())
	cam.flash(Color(1, 0.9, 0.7), 0.25)
	var k := height_m / 6.0
	var fwd := _dir_to_player()
	var right := fwd.cross(Vector3.UP)
	var p := global_position
	var shots: Array[Dictionary] = [
		CinematicCamera.shot_pull_back(p + fwd * 8.0 * k + right * 3.0 * k + Vector3(0, 3.5, 0),
			p + fwd * 20.0 * k + right * 7.0 * k + Vector3(0, 7.5, 0), p + Vector3(0, height_m * 0.55, 0),
			_cs(1.7), 50.0, 78.0),
	]
	cam.play(shots, _cam_opts({"skippable": false}))
	await cam.finished
	if state == State.PHASE_CHANGE:
		_set_state(State.CHASE)
		_cooldown = 0.8

func _run_finisher() -> void:
	_clear_glow()
	_hide_danger()
	current_attack = {}
	remove_from_group(&"enemy")
	_set_state(State.DYING)
	velocity = Vector3.ZERO
	var short := finisher_short
	finisher_started.emit()
	if short:
		TimeScaleFX.dip(get_tree(), 0.25, _cs(0.6), _cs(0.3))
		CinematicCamera.shared(get_tree()).flash(Color.WHITE, 0.2)
		await get_tree().create_timer(_cs(0.7), true, false, true).timeout
		_explode()
		await get_tree().create_timer(_cs(0.4), true, false, true).timeout
		_set_state(State.DEAD)
		ap = 0.0
		var gs0 := get_node_or_null("/root/GameState")
		if gs0 != null and gs0.has_method(&"add_ko"):
			gs0.add_ko()
		defeated.emit(boss_id)
		return
	TimeScaleFX.dip(get_tree(), 0.12, _cs(1.7), _cs(0.5))
	var cam := CinematicCamera.shared(get_tree())
	cam.flash(Color.WHITE, 0.3)
	CinematicCamera.shake(get_tree(), 0.5, 0.5)
	var k := height_m / 6.0
	var away := -_dir_to_player()
	var start_deg := rad_to_deg(atan2(-away.x, -away.z)) + 180.0
	var center := _chest()
	cam.play([CinematicCamera.shot_orbit(center, 13.0 * k, 2.5 * k, start_deg, start_deg + 120.0, _cs(2.3), 52.0, 36.0, 9.0 * k)],
			_cam_opts({"skippable": false}))
	await get_tree().create_timer(_cs(1.25), true, false, true).timeout
	_explode()
	await cam.finished
	_set_state(State.DEAD)
	ap = 0.0
	var gs := get_node_or_null("/root/GameState")
	if gs != null and gs.has_method(&"add_ko"):
		gs.add_ko()
	if victory_on_defeat:
		_audio({"boss_active": false, "victory": true})
	defeated.emit(boss_id)
	_offer_reward()

## Shows the "choose 1 of 2 parts" screen, then emits reward_done. Missions end on reward_done.
func _offer_reward() -> void:
	var chosen_id: StringName = &""
	var scene := get_tree().current_scene
	if scene == null:
		scene = get_tree().root
	if offer_reward and reward_id != &"":
		var rc = RewardChoice.open(scene, reward_id)
		if rc != null:
			chosen_id = await rc.chosen
	reward_done.emit(chosen_id)

func _explode() -> void:
	var cam := CinematicCamera.shared(get_tree())
	cam.flash(Color(1, 0.9, 0.7), 0.5)
	CinematicCamera.shake(get_tree(), 0.9, 0.8)
	_visual.visible = false
	_shatter(_chest(), 26, 1.6, "res://assets/models/enemies/shatter_%02d.glb", 20)
	_spawn_shockwave(14.0 * height_m / 6.0)

## Flying placeholder shrapnel. Real VFX replaces it later; the call sites stay the same.
func _shatter(pos: Vector3, count: int, scale: float, pattern: String = "", pattern_max: int = 0) -> void:
	var holder := Node3D.new()
	holder.top_level = true
	add_child(holder)
	holder.global_position = Vector3.ZERO
	for i in count:
		var mi: Node3D = null
		if model != null and pattern != "" and pattern_max > 0:
			var path := pattern % (i % pattern_max + 1)
			if ResourceLoader.exists(path):
				mi = (load(path) as PackedScene).instantiate() as Node3D
				mi.scale = Vector3.ONE * scale * 0.7
		if mi == null:
			var box := MeshInstance3D.new()
			var bm := BoxMesh.new()
			bm.size = Vector3(0.3, 0.2, 0.4) * scale * rng.randf_range(0.5, 1.4)
			box.mesh = bm
			var mat := StandardMaterial3D.new()
			mat.albedo_color = Color(0.55, 0.55, 0.6) if i % 3 != 0 else Color(0.85, 0.65, 0.2)
			mat.metallic = 0.7
			mat.emission_enabled = i % 4 == 0
			mat.emission = Color(1.0, 0.5, 0.15)
			box.material_override = mat
			mi = box
		holder.add_child(mi)
		mi.global_position = pos
		var vel := Vector3(rng.randf_range(-1, 1), rng.randf_range(0.3, 1.4), rng.randf_range(-1, 1)).normalized() * rng.randf_range(6.0, 16.0)
		var tw := mi.create_tween()
		tw.set_parallel(true)
		tw.tween_property(mi, "global_position", pos + vel * 0.9 + Vector3(0, -3.0, 0), 1.4).set_ease(Tween.EASE_OUT)
		tw.tween_property(mi, "rotation", Vector3(rng.randf_range(-6, 6), rng.randf_range(-6, 6), 0), 1.4)
		tw.tween_property(mi, "scale", Vector3.ZERO, 0.4).set_delay(1.0)
	get_tree().create_timer(2.0).timeout.connect(holder.queue_free)

# ------------------------------------------------------------------ placeholder animation
func _animate(delta: float) -> void:
	var want: Dictionary = {}   # limb -> rotation.x
	var d := current_attack
	if not d.is_empty():
		var limb: StringName = d["limb"]
		var wind: float = float(d.get("wind", -1.8))
		var strike: float = float(d.get("strike", 0.9))
		match state:
			State.TELL:
				want[limb] = wind * clampf(_state_time / _tell_time(d), 0.0, 1.0)
			State.ATTACK:
				var hits: int = maxi(int(d.get("hits", 1)), 1)
				var ph := clampf(_state_time / 0.2, 0.0, 1.0)
				if hits > 1:
					ph = fmod(_state_time / maxf(float(d.get("hit_interval", 0.2)), 0.1), 1.0)
				want[limb] = lerpf(wind, strike, ph)
			State.RECOVER:
				want[limb] = lerpf(strike, 0.0, clampf(_state_time / maxf(float(d.get("recover", 1.0)), 0.1), 0.0, 1.0))
	for name: StringName in _limb_bones:
		var cur: float = _bone_angle.get(name, 0.0)
		cur = lerpf(cur, float(want.get(name, 0.0)), clampf(16.0 * delta, 0.0, 1.0))
		_bone_angle[name] = cur
		_swing_bone(name, cur)
	for name: StringName in limbs:
		if model != null:
			break
		var n: Node3D = limbs[name]
		var goal: float = want.get(name, 0.0)
		n.rotation.x = lerpf(n.rotation.x, goal, clampf(16.0 * delta, 0.0, 1.0))
