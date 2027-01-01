class_name DropSequence
extends Node3D
## The drop (GDD §9.1 step 4-5): the mech leaves the airship bay and falls toward the valley.
## Teaches THRUST and glide by doing. Cannot be failed: no damage, no dead end, and the
## landing is always a "hard landing" cinematic. The prompt only appears if the player has not
## pressed THRUST after 2 s. After the landing the flow continues at Mission 1 (GameFlow).
##
## Fall model: while the mech is in HOVER (not thrusting) this script holds its fall speed
## (fast high up, gentler near the ground). Thrusting uses the normal MechBody physics, so
## the thruster brakes the fall and the glide feels earned.

signal landed_in_zone(impact_speed: float)
signal finished

enum Phase { RELEASE, FALL, LANDED, DONE }

const START_ALT := 420.0
const SHIP_POS := Vector3(10, 432.0, 330.0)
const LZ_POS := Vector3(0, 0, 0)
const RELEASE_TIME := 1.3
const PROMPT_DELAY := 2.0

var phase: Phase = Phase.RELEASE
var mech: MechBody
var cam: MechCamera
var ship: AirshipModel
var phase_time: float = 0.0
var control_time: float = 0.0
var thrust_pressed: bool = false
var max_fall_speed: float = 0.0
var shells_fired: int = 0
var _prompt: Label
var _objective: Label
var _flash: ColorRect
var _batteries: Array[Vector3] = []
var _battery_timers: Array[float] = []
var _shells: Array[Dictionary] = []
var _gamepad := false
var _done_timer: float = 0.0

func _ready() -> void:
	process_physics_priority = 10   # after the mech, so the fall override wins the frame
	MechInput.ensure_actions()
	AudioBridge.situation({"cutscene": false})
	SkyStage.build(self, 0.0005)
	SkyStage.add_clouds(self, Vector3(0, 230, 0), 900.0, 70, 3)
	_build_ground()
	ship = AirshipModel.new()
	add_child(ship)
	ship.position = SHIP_POS
	ship.set_bay_open(1.0)
	_spawn_mech()
	_build_ui()
	_build_batteries()
	mech.landed.connect(_on_landed)

func _mech_class() -> GDScript:
	match String(Autoloads.save().data.get("mech", "klinge")):
		"falke": return Falke
		"bastion": return Bastion
		_: return Klinge

func _spawn_mech() -> void:
	mech = _mech_class().new()
	mech.external_input = true   # locked while it is pushed out of the bay
	add_child(mech)
	mech.global_position = ship.to_global(ship.bay_point.position) + Vector3(0, 0, 3)
	mech.velocity = Vector3(0, 0, 14.0)
	var c: Dictionary = Autoloads.save().data["colors"]
	mech.set_colors(Color(c["primary"]), Color(c["accent"]))
	cam = MechCamera.new()
	cam.pitch = -0.55
	add_child(cam)
	cam.target = mech
	cam.global_position = mech.global_position
	cam.arm_default = 12.0

# ---------------------------------------------------------------- world
func _build_ground() -> void:
	var body := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(8000, 2, 8000)
	col.shape = box
	body.add_child(col)
	body.position.y = -1.0
	add_child(body)
	var grass := MechStandIn._mat(Color(0.33, 0.42, 0.22), 0.0, 1.0)
	var gm := MeshInstance3D.new()
	var gb := BoxMesh.new()
	gb.size = box.size
	gm.mesh = gb
	gm.material_override = grass
	body.add_child(gm)
	var river_m := MechStandIn._mat(Color(0.2, 0.42, 0.55), 0.3, 0.15)
	var river := MeshInstance3D.new()
	var rb := BoxMesh.new()
	rb.size = Vector3(70, 0.2, 3000)
	river.mesh = rb
	river.position = Vector3(-140, 1.05, 0)
	river.material_override = river_m
	add_child(river)
	var rng := RandomNumberGenerator.new()
	rng.seed = 42
	var rock := MechStandIn._mat(Color(0.55, 0.45, 0.36), 0.0, 1.0)
	for i in 14:   # valley walls and distant cliffs
		var side := -1.0 if i % 2 == 0 else 1.0
		var c := MeshInstance3D.new()
		var cb := BoxMesh.new()
		cb.size = Vector3(rng.randf_range(120, 260), rng.randf_range(120, 320), rng.randf_range(160, 320))
		c.mesh = cb
		c.position = Vector3(side * rng.randf_range(520, 900), cb.size.y * 0.5 - 2.0, rng.randf_range(-1100, 700))
		c.material_override = rock
		add_child(c)
	var trunk_mesh := CylinderMesh.new()
	trunk_mesh.top_radius = 0.0
	trunk_mesh.bottom_radius = 3.0
	trunk_mesh.height = 16.0
	trunk_mesh.radial_segments = 6
	trunk_mesh.material = MechStandIn._mat(Color(0.14, 0.27, 0.15), 0.0, 1.0)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = trunk_mesh
	mm.instance_count = 500
	for i in 500:
		var p := Vector3(rng.randf_range(-700, 700), 8.0, rng.randf_range(-800, 500))
		if absf(p.x + 140.0) < 50.0 or p.length() < 60.0:
			p.x += 120.0   # keep river and landing zone clear
		var s := rng.randf_range(0.7, 1.6)
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3(s, s, s)), p))
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	add_child(mmi)
	# landing zone: ring on the ground and a tall beam you can see from the bay
	var beam_m := StandardMaterial3D.new()
	beam_m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	beam_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	beam_m.albedo_color = Color(0.2, 0.95, 1.0, 0.35)
	beam_m.cull_mode = BaseMaterial3D.CULL_DISABLED
	var beam := MeshInstance3D.new()
	var bc := CylinderMesh.new()
	bc.top_radius = 2.0
	bc.bottom_radius = 5.0
	bc.height = 520.0
	beam.mesh = bc
	beam.material_override = beam_m
	beam.position = LZ_POS + Vector3(0, 260, 0)
	beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(beam)
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 17.0
	tm.outer_radius = 19.0
	ring.mesh = tm
	ring.material_override = beam_m
	ring.position = Vector3(0, 0.3, 0)
	add_child(ring)

func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	_objective = Label.new()
	_objective.add_theme_font_size_override("font_size", 26)
	_objective.add_theme_color_override("font_outline_color", Color.BLACK)
	_objective.add_theme_constant_override("outline_size", 6)
	_objective.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_objective.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_objective.position.y = 40.0
	_objective.modulate.a = 0.0
	layer.add_child(_objective)
	_prompt = Label.new()
	_prompt.add_theme_font_size_override("font_size", 52)
	_prompt.add_theme_color_override("font_color", Color(1.0, 0.92, 0.6))
	_prompt.add_theme_color_override("font_outline_color", Color.BLACK)
	_prompt.add_theme_constant_override("outline_size", 10)
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_prompt.position.y = -220.0
	_prompt.modulate.a = 0.0
	layer.add_child(_prompt)
	_flash = ColorRect.new()
	_flash.color = Color(1, 1, 1, 1)   # arrives white from the intro, fades out
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(_flash)

func _build_batteries() -> void:
	for p in [Vector3(-90, 3, -60), Vector3(110, 3, 40), Vector3(20, 3, -150)]:
		_batteries.append(p)
		_battery_timers.append(1.5 + randf() * 1.5)
		var m := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 1.0
		cm.bottom_radius = 2.5
		cm.height = 6.0
		m.mesh = cm
		m.material_override = MechStandIn._mat(Color(0.3, 0.28, 0.27), 0.7, 0.5)
		m.position = p
		add_child(m)

# ---------------------------------------------------------------- loop
func _input(event: InputEvent) -> void:
	if event is InputEventJoypadButton or event is InputEventJoypadMotion:
		_gamepad = true
	elif event is InputEventKey or event is InputEventMouseButton:
		_gamepad = false

func altitude() -> float:
	return mech.global_position.y

## Fall speed wanted while not thrusting: fast above 150 m, easing to 20 m/s at the ground.
static func fall_speed_for(alt: float) -> float:
	return lerpf(20.0, 45.0, clampf((alt - 15.0) / 135.0, 0.0, 1.0))

func _physics_process(delta: float) -> void:
	phase_time += delta
	_flash.color.a = maxf(0.0, _flash.color.a - delta * 1.6)
	match phase:
		Phase.RELEASE:
			mech.in_move = Vector2.ZERO
			mech.in_thrust = false
			mech.in_boost = false
			if phase_time >= RELEASE_TIME:
				mech.external_input = false
				phase = Phase.FALL
				phase_time = 0.0
		Phase.FALL:
			control_time += delta
			_hold_fall(delta)
			_update_prompt()
			_update_flak(delta)
		Phase.LANDED:
			_done_timer -= delta
			if _done_timer <= 0.0:
				_finish()
	_update_objective()

func _hold_fall(delta: float) -> void:
	if mech.state == MechBody.State.HOVER:
		var v := -fall_speed_for(altitude())
		mech.velocity.y = minf(mech.velocity.y, v)
	elif mech.state == MechBody.State.LAUNCH or mech.state == MechBody.State.GLIDE:
		thrust_pressed = true
	max_fall_speed = maxf(max_fall_speed, -mech.velocity.y)
	if mech.state != MechBody.State.GLIDE and mech.state != MechBody.State.LAUNCH:
		mech.thrust = minf(mech.thrust + 12.0 * delta, 40.0)   # mercy regen in the air
	if Input.is_action_pressed(&"thrust"):
		thrust_pressed = true

func _update_prompt() -> void:
	var show := not thrust_pressed and control_time > PROMPT_DELAY
	_prompt.modulate.a = move_toward(_prompt.modulate.a, 1.0 if show else 0.0, 0.06)
	if show:
		var key := "A" if _gamepad else "SPACE"
		_prompt.text = "Hold THRUST  [%s]" % key

func _update_objective() -> void:
	if phase == Phase.DONE or phase == Phase.LANDED:
		_objective.modulate.a = move_toward(_objective.modulate.a, 0.0, 0.05)
		return
	var d := Vector2(mech.global_position.x, mech.global_position.z).distance_to(Vector2(LZ_POS.x, LZ_POS.z))
	_objective.text = "Land at the drop zone  —  %d m" % int(d)
	_objective.modulate.a = move_toward(_objective.modulate.a, 1.0 if control_time > 0.5 else 0.0, 0.05)

# ---------------------------------------------------------------- cannon fire
## Flak shells lead the mech along its current velocity, so steering (glide, sidestep)
## dodges them. They never do damage: a hit only shakes the camera and throws sparks.
func _update_flak(delta: float) -> void:
	if altitude() < 50.0 or control_time < 3.0:
		pass
	else:
		for i in _batteries.size():
			_battery_timers[i] -= delta
			if _battery_timers[i] <= 0.0:
				_battery_timers[i] = randf_range(1.8, 2.8)
				_fire(_batteries[i])
	var keep: Array[Dictionary] = []
	for s in _shells:
		var node: MeshInstance3D = s["node"]
		s["t"] += delta
		node.global_position = (s["from"] as Vector3).lerp(s["to"], clampf(s["t"] / s["flight"], 0.0, 1.0))
		if node.global_position.distance_to(mech.global_position) < 5.0 and not s["hit"]:
			s["hit"] = true
			Autoloads.hit_feedback().on_hit(node.global_position, 1.2)
			cam.shake(0.25, 0.3)
		if s["t"] >= s["flight"]:
			node.queue_free()
		else:
			keep.append(s)
	_shells = keep

func _fire(from: Vector3) -> void:
	var flight := 1.6
	var aim := mech.global_position + mech.velocity * flight
	aim.y = maxf(aim.y, 5.0)
	var n := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.7
	sm.height = 1.4
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(1.0, 0.55, 0.15)
	sm.material = m
	n.mesh = sm
	add_child(n)
	n.global_position = from
	shells_fired += 1
	_shells.append({"node": n, "from": from, "to": aim, "t": 0.0, "flight": flight, "hit": false})

# ---------------------------------------------------------------- landing
func _on_landed(impact_speed: float) -> void:
	if phase != Phase.FALL:
		return
	phase = Phase.LANDED
	phase_time = 0.0
	_done_timer = 2.4
	landed_in_zone.emit(impact_speed)
	_prompt.modulate.a = 0.0
	cam.shake(0.6, 0.9)
	AudioBridge.sfx(&"land_hard", mech.global_position, 3.0)
	_spawn_impact(mech.global_position)
	Engine.time_scale = 0.3
	get_tree().create_timer(0.25, true, false, true).timeout.connect(func() -> void: Engine.time_scale = 1.0)

func _spawn_impact(pos: Vector3) -> void:
	var p := GPUParticles3D.new()
	p.one_shot = true
	p.amount = 60
	p.lifetime = 1.6
	p.explosiveness = 1.0
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3.UP
	pm.spread = 80.0
	pm.initial_velocity_min = 6.0
	pm.initial_velocity_max = 16.0
	pm.gravity = Vector3(0, -3, 0)
	pm.scale_min = 1.5
	pm.scale_max = 3.5
	p.process_material = pm
	var mesh := SphereMesh.new()
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.75, 0.68, 0.55, 0.6)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mesh.material = mat
	p.draw_pass_1 = mesh
	add_child(p)
	p.global_position = pos
	p.emitting = true
	var crater := Decal.new()   # scorch mark: shows how hard the landing was
	crater.size = Vector3(14, 4, 14)
	var grad := Gradient.new()
	grad.colors = PackedColorArray([Color(0.05, 0.04, 0.03, 0.9), Color(0.05, 0.04, 0.03, 0.0)])
	var gt := GradientTexture2D.new()
	gt.gradient = grad
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(1.0, 0.5)
	crater.texture_albedo = gt
	add_child(crater)
	crater.global_position = pos + Vector3(0, 0.5, 0)

func _finish() -> void:
	if phase == Phase.DONE:
		return
	phase = Phase.DONE
	Engine.time_scale = 1.0
	finished.emit()
	GameFlow.finish_drop()

func _exit_tree() -> void:
	Engine.time_scale = 1.0
