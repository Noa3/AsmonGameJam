class_name MechBody
extends CharacterBody3D
## Flight + ground controller shared by all three mech classes (GDD §6).
## States: GROUND -> LAUNCH -> GLIDE -> BOOST -> HOVER -> LAND.
## Subclasses (Klinge, Falke, Bastion) only override _configure().
## Visuals are placeholders (capsule + boxes) until real .glb parts arrive.

enum State { GROUND, LAUNCH, GLIDE, BOOST, HOVER, LAND }

signal state_changed(old_state: State, new_state: State)
signal landed(impact_speed: float)
signal last_spark_used

# ---- class stats (set in _configure) ----
var mech_name: StringName = &"Mech"
var height_m: float = 5.0
## Player colours: metallic ivory with gold (Noa's decision); the player can recolour later.
var primary_color: Color = Color(0.93, 0.89, 0.78)
var accent_color: Color = Color(0.85, 0.66, 0.2)
var _primary_mat: StandardMaterial3D
var _accent_mat: StandardMaterial3D
var run_speed: float = 9.0
var glide_speed: float = 22.0
var max_boost_speed: float = 40.0   ## GDD §6.2 feel target
var hover_speed: float = 6.0
var thruster_power: float = 40.0    ## launch acceleration, m/s^2
var launch_speed: float = 14.0      ## max rise speed while launching
var launch_time: float = 0.7
var glide_sink: float = 2.0         ## m/s descent while gliding
var hover_sink: float = 2.5
var glide_drag: float = 1.0         ## higher = slower to change glide velocity
var mass_kg: float = 1.0            ## relative weight; affects sink and landing
var max_thrust: float = 100.0
var can_glide: bool = true          ## Bastion blocks this while shield is up
var _stride: float = 0.0
var _foot_left: bool = false
var speed_scale: float = 1.0        ## temporary speed factor (Bastion shield = 0.5)
var action_locked: bool = false     ## true during recoveries (parry miss); combat ignores presses
var breaks_shields: bool = false    ## Bastion heavy attacks strip enemy shields

# ---- THRUST economy (per second) ----
var cost_launch: float = 30.0
var cost_glide: float = 6.0
var cost_boost: float = 25.0
var regen_ground: float = 30.0
var min_launch_thrust: float = 10.0
var land_time: float = 0.25
var gravity: float = 24.0

# ---- runtime ----
var state: State = State.GROUND
var state_time: float = 0.0
var thrust: float = 0.0
var ap: float = 1000.0
var last_spark_spent: bool = false   ## Last Spark works once per mission (a new player node = new mission)
var max_ap: float = 1000.0
var parts: MechParts
var model: MechModel   ## real 3D model; null while only the placeholder is shown
var view_yaw: float = 0.0           ## set by MechCamera; movement is camera relative
var view_pitch: float = 0.0

# Inputs. With external_input = true tests/AI write these directly.
var external_input: bool = false
var in_move: Vector2 = Vector2.ZERO  ## x = right, y = forward (+1 = forward)
var in_thrust: bool = false
var in_boost: bool = false

func _ready() -> void:
	_configure()
	thrust = max_thrust
	MechInput.ensure_actions()
	add_to_group(&"player")
	ap = max_ap
	parts = MechParts.new()
	parts.name = "Parts"
	add_child(parts)
	_build_placeholder()

## Override in subclasses.
func _configure() -> void:
	pass

## Footprints while running on the ground, a crater on hard landings (marks show power).
func _leave_trail(vy_before: float) -> void:
	if not is_inside_tree() or not is_on_floor():
		return
	if state == State.GROUND:
		var speed := Vector2(velocity.x, velocity.z).length()
		_stride += speed * get_physics_process_delta_time()
		var step_len := height_m * 0.5
		if speed > 2.0 and _stride >= step_len:
			_stride = 0.0
			_foot_left = not _foot_left
			var side := Vector3(cos(rotation.y), 0.0, -sin(rotation.y)) * (height_m * 0.08) * (-1.0 if _foot_left else 1.0)
			TrailDecals.place_on_ground(self, TrailDecals.Kind.FOOTPRINT, global_position + side, height_m / 5.0, rotation.y)
	elif state == State.LAND and state_time < 0.05 and -vy_before > 8.0:
		TrailDecals.place_on_ground(self, TrailDecals.Kind.CRATER, global_position,
				height_m / 5.0 * clampf(-vy_before / 14.0, 0.6, 2.0), randf() * TAU)

## Hook for enemy attacks. AP/health arrives with the HUD task.
func take_damage(amount: float, _from: Vector3 = Vector3.ZERO) -> void:
	if ap - amount <= 0.0 and ap > BossAbilities.LAST_SPARK_AP and not last_spark_spent \
			and BossAbilities.active(&"last_spark"):
		last_spark_spent = true
		ap = BossAbilities.LAST_SPARK_AP
		last_spark_used.emit()
		if parts != null:
			parts.damage_part(parts.pick_slot(), amount * 1.5)
		if model != null:
			model.sync_wear(parts)
		return
	ap = maxf(0.0, ap - amount)
	if parts != null:
		parts.damage_part(parts.pick_slot(), amount * 1.5)
		if model != null:
			model.sync_wear(parts)

# ---------------------------------------------------------------- loop
func _physics_process(delta: float) -> void:
	if not external_input:
		_read_input()
	state_time += delta
	if parts != null:
		_update_repair(delta)
	_update_state()
	var vy_before := velocity.y
	_apply_motion(delta)
	_update_thrust(delta)
	move_and_slide()
	_after_move(vy_before)

func _update_repair(delta: float) -> void:
	if not external_input and InputMap.has_action(&"repair"):
		if Input.is_action_just_pressed(&"repair") and state == State.GROUND:
			parts.start_repair()
		elif Input.is_action_just_released(&"repair") or state != State.GROUND:
			parts.cancel_repair()
	parts.tick(delta)

## Subclasses (Falke hook) return true to take over velocity this tick.
func _motion_override(_delta: float) -> bool:
	return false

func _read_input() -> void:
	in_move = Input.get_vector(&"move_left", &"move_right", &"move_back", &"move_forward")
	in_thrust = Input.is_action_pressed(&"thrust")
	in_boost = Input.is_action_pressed(&"boost")

func _air() -> bool:
	return state == State.LAUNCH or state == State.GLIDE or state == State.BOOST or state == State.HOVER

func _wish_dir() -> Vector3:
	## Camera relative horizontal direction from input; zero if no input.
	var fwd := Vector3(-sin(view_yaw), 0.0, -cos(view_yaw))
	var right := Vector3(cos(view_yaw), 0.0, -sin(view_yaw))
	return (right * in_move.x + fwd * in_move.y).limit_length(1.0)

func _view_forward_flat() -> Vector3:
	return Vector3(-sin(view_yaw), 0.0, -cos(view_yaw))

# ---------------------------------------------------------------- state machine
func _set_state(new_state: State) -> void:
	if new_state == state:
		return
	var old := state
	state = new_state
	state_time = 0.0
	state_changed.emit(old, new_state)

func _next_air_state() -> State:
	if in_boost and thrust > 0.0:
		return State.BOOST
	if in_thrust and thrust > 0.0 and can_glide:
		return State.GLIDE
	return State.HOVER

func _update_state() -> void:
	match state:
		State.GROUND:
			if in_thrust and thrust >= min_launch_thrust:
				_set_state(State.LAUNCH)
			elif not is_on_floor() and state_time > 0.1:
				_set_state(State.HOVER)   # walked off an edge
		State.LAUNCH:
			if not in_thrust or state_time >= launch_time or thrust <= 0.0 \
					or (state_time > 0.1 and velocity.y <= 0.0):
				_set_state(_next_air_state())
		State.GLIDE:
			if in_boost and thrust > 0.0:
				_set_state(State.BOOST)
			elif not in_thrust or thrust <= 0.0 or not can_glide:
				_set_state(State.HOVER)
		State.BOOST:
			if not in_boost or thrust <= 0.0:
				_set_state(_next_air_state())
		State.HOVER:
			if in_thrust and thrust >= min_launch_thrust:
				_set_state(State.LAUNCH)
			elif in_boost and thrust >= min_launch_thrust:
				_set_state(State.BOOST)
		State.LAND:
			if state_time >= land_time:
				_set_state(State.GROUND)

# ---------------------------------------------------------------- motion
func _apply_motion(delta: float) -> void:
	var wish := _wish_dir()
	var sm: float = (parts.speed_mult() if parts != null else 1.0) * speed_scale
	if _motion_override(delta):
		return
	var horiz := Vector3(velocity.x, 0.0, velocity.z)
	match state:
		State.GROUND:
			horiz = horiz.move_toward(wish * run_speed * sm, run_speed * 6.0 * delta)
			velocity.y = -0.5 if is_on_floor() else velocity.y - gravity * delta
		State.LAUNCH:
			velocity.y = move_toward(velocity.y, launch_speed, thruster_power * delta)
			horiz = horiz.move_toward(wish * glide_speed * 0.5, 20.0 * delta)
		State.GLIDE:
			var dir := wish if wish.length() > 0.05 else _flat_heading(horiz)
			horiz = horiz.move_toward(dir * glide_speed * sm, (glide_speed / glide_drag) * delta)
			velocity.y = move_toward(velocity.y, -glide_sink * mass_kg, 12.0 * delta)
		State.BOOST:
			var bdir := wish if wish.length() > 0.05 else _flat_heading(horiz, _view_forward_flat())
			# move_toward on the vector = gentle redirect, never an instant snap (GDD §6.2)
			horiz = horiz.move_toward(bdir * max_boost_speed * sm, 30.0 * delta)
			var climb := 4.0 if in_thrust else -1.0
			velocity.y = move_toward(velocity.y, climb, 10.0 * delta)
		State.HOVER:
			horiz = horiz.move_toward(wish * hover_speed * sm, 15.0 * delta)
			velocity.y = move_toward(velocity.y, -hover_sink * mass_kg, 20.0 * delta)
		State.LAND:
			horiz = horiz.move_toward(Vector3.ZERO, run_speed * 8.0 * delta)
			velocity.y = -0.5
	velocity.x = horiz.x
	velocity.z = horiz.z
	# face the travel direction
	if horiz.length() > 1.0:
		rotation.y = lerp_angle(rotation.y, atan2(-horiz.x, -horiz.z), 8.0 * delta)

func _flat_heading(horiz: Vector3, fallback: Vector3 = Vector3.ZERO) -> Vector3:
	if horiz.length() > 0.5:
		return horiz.normalized()
	if fallback != Vector3.ZERO:
		return fallback
	return Vector3(-sin(rotation.y), 0.0, -cos(rotation.y))

func _update_thrust(delta: float) -> void:
	match state:
		State.LAUNCH:
			if not (state_time < BossAbilities.UPDRAFT_FREE_SECONDS and BossAbilities.active(&"updraft")):
				thrust -= cost_launch * delta
		State.GLIDE:
			thrust -= cost_glide * delta
			if BossAbilities.active(&"boiler_pressure"):
				thrust += BossAbilities.BOILER_GLIDE_REGEN * delta
		State.BOOST: thrust -= cost_boost * delta
		State.GROUND, State.LAND: thrust += regen_ground * delta
	thrust = clampf(thrust, 0.0, max_thrust * (parts.thrust_mult() if parts != null else 1.0))
	if model != null:
		model.set_thrust(1.0 if state == State.BOOST else (0.5 if state == State.LAUNCH else (0.25 if state == State.GLIDE else 0.0)))

func _after_move(vy_before: float) -> void:
	_leave_trail(vy_before)
	if _air() and is_on_floor() and state_time > 0.05:
		landed.emit(maxf(0.0, -vy_before))
		_landing_slam(maxf(0.0, -vy_before))
		_set_state(State.LAND)

## Boss part "Hammerschlag": a hard landing knocks small enemies over.
func _landing_slam(impact: float) -> void:
	if impact < BossAbilities.LANDING_SLAM_MIN_SPEED or not BossAbilities.active(&"landing_slam"):
		return
	var radius := BossAbilities.LANDING_SLAM_RADIUS * height_m / 5.0
	for e in get_tree().get_nodes_in_group(&"enemy"):
		var n := e as Node3D
		if n == null or n.global_position.distance_to(global_position) > radius:
			continue
		if n.has_method(&"knock_down"):
			n.knock_down(global_position, BossAbilities.LANDING_SLAM_KNOCK)
	TrailDecals.place_on_ground(self, TrailDecals.Kind.CRATER, global_position, height_m / 5.0 * 1.5)
	var hf := get_node_or_null("/root/HitFeedback")
	if hf != null:
		hf.on_hit(global_position, 2.0)

func _build_model(cls_id: String) -> bool:
	var col := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = height_m * 0.2
	shape.height = height_m
	col.shape = shape
	col.position.y = height_m * 0.5
	add_child(col)
	var vis := Node3D.new()
	vis.name = "Visual"
	add_child(vis)
	var m := MechModel.new()
	m.name = "Model"
	vis.add_child(m)
	if not m.build(cls_id):
		vis.queue_free()
		col.queue_free()
		m.free()
		return false
	model = m
	model.body = self
	model.set_colors(primary_color, accent_color)
	model.refresh_trophies()
	var ss := get_node_or_null("/root/SaveSystem")
	if ss != null:
		ss.equipment_changed.connect(model.refresh_trophies)
	if parts != null:
		parts.repaired.connect(func(_g): model.sync_wear(parts))
		parts.condition_changed.connect(func(_s, _c): model.sync_wear(parts))
	return true

## Player recolouring. Later this drives the mech_part shader parameters instead.
func set_colors(primary: Color, accent: Color) -> void:
	primary_color = primary
	accent_color = accent
	if model != null:
		model.set_colors(primary, accent)
	if _primary_mat != null:
		_primary_mat.albedo_color = primary
	if _accent_mat != null:
		_accent_mat.albedo_color = accent

# ---------------------------------------------------------------- placeholder visuals
func _build_placeholder() -> void:
	if has_node("Visual"):
		return
	var body_h := height_m
	var cls_id := String(mech_name).to_lower()
	if MechModel.available(cls_id) and _build_model(cls_id):
		return
	var col := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = body_h * 0.2
	shape.height = body_h
	col.shape = shape
	col.position.y = body_h * 0.5
	add_child(col)
	var vis := Node3D.new()
	vis.name = "Visual"
	add_child(vis)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = primary_color
	mat.metallic = 0.85
	mat.roughness = 0.35
	_primary_mat = mat
	var torso := MeshInstance3D.new()
	var cm := CapsuleMesh.new()
	cm.radius = body_h * 0.2
	cm.height = body_h * 0.85
	torso.mesh = cm
	torso.material_override = mat
	torso.position.y = body_h * 0.5
	vis.add_child(torso)
	# No back tanks (Noa's decision). Only two small thruster nozzles remain.
	var gmat := StandardMaterial3D.new()
	gmat.albedo_color = accent_color
	gmat.metallic = 1.0
	gmat.roughness = 0.3
	_accent_mat = gmat
	for side in [-1.0, 1.0]:
		var nozzle := MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = body_h * 0.05
		cyl.bottom_radius = body_h * 0.07
		cyl.height = body_h * 0.12
		nozzle.mesh = cyl
		nozzle.material_override = gmat
		nozzle.rotation.x = deg_to_rad(90.0)
		nozzle.position = Vector3(side * body_h * 0.1, body_h * 0.6, body_h * 0.22)
		vis.add_child(nozzle)
	var nose := MeshInstance3D.new()           # shows facing direction
	var nm := BoxMesh.new()
	nm.size = Vector3(body_h * 0.12, body_h * 0.08, body_h * 0.2)
	nose.mesh = nm
	nose.material_override = gmat
	nose.position = Vector3(0, body_h * 0.82, -body_h * 0.2)
	vis.add_child(nose)
