class_name AirshipStart
extends Node3D
## Seamless start (Noa, 2027-01-01): the game opens INSIDE the airship, the main menu lies over
## the hangar with Kite sitting on a stool, and "New game / Continue" flows without any cut into
## boarding, the gate opening and the jump into the mission's real valley. There is no separate
## intro or drop scene any more: this scene instantiates the real mission (Mission01 and
## friends), puts the airship into its world above the drop point and lets the mission's own
## DROP section carry on when the mech lands.
##
## Hand-over to the mission: the mission's player and camera are parked (process disabled) in the
## hangar, then released at the jump, so position, speed and camera stay continuous.
## Mission interface used: `player`, `camera`, constants LANDING_POINT, DROP_HEIGHT and optionally
## DROP_SHIP_POS. Run for screenshots/tests:  -- shots=/abs/dir  (plays the whole start)

signal boarding_started
signal jumped
signal released   ## the player has control in the open air

enum Phase { MENU, BOARD, RUN, AIR, DONE }

const FALL_TOP := 45.0
const SEAT := Vector3(-11.4, 0.0, 9.6)        ## stool, hangar frame
const KITE_BOARD_POINT := Vector3(-13.9, 2.7, 10.6)   ## where she steps onto the cradle bridge

var mission: Node3D
var mission_id: StringName = &"m1_valley"
var player: MechBody
var mcam: MechCamera
var rig: AirshipRig
var cam: Camera3D
var kite: KiteModel
var flak: DropFlak
var menu: Control
var phase: Phase = Phase.MENU
var t: float = 0.0
var landing_point := Vector3(0, 0, -20)
var gate_world := Vector3(0, 430, 150)
var resume_pos := Vector3.ZERO
var resume := false
var shot_dir := ""
var max_fall_speed := 0.0
var _hud: Array[Node] = []
var _handoff_t := -1.0
var _cam_from := Transform3D.IDENTITY
var _swapped := false
var _fade: ColorRect
var _menu_layer: CanvasLayer
var _jump_t := 0.0
var _landed_links: Array[Dictionary] = []
var _beam: MeshInstance3D
var _drift := Vector3.ZERO
const MAX_FALL := 70.0

static var autostart_new_game := false   ## set when the menu had to reload the scene for another mission

func _ready() -> void:
	process_physics_priority = 10           # after the mech: the fall override wins the frame
	MechInput.ensure_actions()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("shots="):
			shot_dir = a.substr(6)
	var sv := Autoloads.save()
	if "fresh=1" in OS.get_cmdline_user_args():   # test runs never touch the player's real save
		sv.save_path = "user://start_test_save.json"
		sv.reset()
	var has := GameFlow.has_progress()
	mission_id = StringName(sv.data["current_mission"]) if has else &"m1_valley"
	var path := GameFlow.mission_scene_path(mission_id)
	mission = (load(path) as PackedScene).instantiate()
	add_child(mission)
	player = mission.get("player")
	mcam = mission.get("camera")
	_read_mission_constants()
	resume_pos = player.global_position
	resume = has and String(sv.current_checkpoint(mission_id)) not in ["", "landing"]
	rig = AirshipRig.new()
	rig.name = "Airship"
	add_child(rig)
	rig.place(gate_world, Vector3(0, 0, -1))
	cam = Camera3D.new()
	cam.name = "StartCamera"
	cam.near = 0.05
	cam.far = 4000.0
	add_child(cam)
	cam.make_current()
	_park_player()
	_build_kite()
	_park_hud()
	flak = DropFlak.new()
	flak.name = "Flak"
	add_child(flak)
	flak.setup(player, [landing_point + Vector3(-70, 3, -40), landing_point + Vector3(90, 3, 60), landing_point + Vector3(15, 3, -130)])
	_fade = ColorRect.new()
	_fade.color = Color(0, 0, 0, 0)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	var fl := CanvasLayer.new()
	fl.layer = 90
	fl.add_child(_fade)
	add_child(fl)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_place_cam_menu(0.0)
	if shot_dir != "" or autostart_new_game:
		autostart_new_game = false
		_auto.call_deferred()
	else:
		_build_menu()

func _read_mission_constants() -> void:
	var consts: Dictionary = (mission.get_script() as Script).get_script_constant_map()
	landing_point = consts.get("LANDING_POINT", landing_point)
	var drop_h: float = consts.get("DROP_HEIGHT", 260.0)
	gate_world = consts.get("DROP_SHIP_POS", landing_point + Vector3(0, drop_h + 170.0, 170.0))

# ------------------------------------------------------------------ setup
func _park_player() -> void:
	var dir := rig.hangar_dir_to_world(Vector3.RIGHT)
	var yaw := atan2(-dir.x, -dir.z)
	# the mission listens for the first landing: it must not take the hangar floor for it
	for c in player.landed.get_connections():
		_landed_links.append(c)
		player.landed.disconnect(c["callable"])
	player.process_mode = Node.PROCESS_MODE_DISABLED
	player.global_transform = Transform3D(Basis(Vector3.UP, yaw), rig.hangar_to_world(AirshipRig.CRADLE_KLINGE + Vector3(0, 0.05, 0)))
	player.velocity = Vector3.ZERO
	player.external_input = true
	player.view_yaw = yaw
	mcam.process_mode = Node.PROCESS_MODE_DISABLED

func _build_kite() -> void:
	kite = KiteModel.create()
	rig.interior.add_child(kite)
	kite.position = SEAT + Vector3(0, 0.0, 0)
	kite.rotation.y = atan2(1.0, 0.4)   # faces the gate side, a little toward the camera
	kite.seated()
	kite.set_expression(&"neutral")
	rig.stool.position = SEAT + Vector3(0.0, 0.0, 0.0)

func _park_hud() -> void:
	for c in mission.get_children():
		if c is MechHUD:
			(c as MechHUD).visible = false
			_hud.append(c)
		elif c is PauseMenu:
			c.process_mode = Node.PROCESS_MODE_DISABLED
			_hud.append(c)

func _release_hud() -> void:
	for c in _hud:
		if c is CanvasLayer:
			c.visible = true
		c.process_mode = Node.PROCESS_MODE_INHERIT

func _build_menu() -> void:
	_menu_layer = CanvasLayer.new()
	add_child(_menu_layer)
	var scene := load("res://scenes/ui/MainMenu.tscn") as PackedScene
	var mm := scene.instantiate() as MainMenu
	mm.start_requested.connect(_on_start_requested)
	_menu_layer.add_child(mm)           # _ready builds the children: adjust them afterwards
	for c in mm.get_children():
		if c is ColorRect:               # no flat background: the hangar is the backdrop
			(c as ColorRect).color.a = 0.0
		elif c is MarginContainer:       # keep the menu on the left third, Kite gets the right side
			c.add_theme_constant_override("margin_right", 1250)
	var shade := TextureRect.new()       # soft dark gradient behind the menu text
	var grad := Gradient.new()
	grad.colors = PackedColorArray([Color(0.03, 0.03, 0.04, 0.8), Color(0, 0, 0, 0)])
	grad.offsets = PackedFloat32Array([0.0, 0.85])
	var gt := GradientTexture2D.new()
	gt.gradient = grad
	gt.fill_from = Vector2(0, 0.5)
	gt.fill_to = Vector2(1, 0.5)
	shade.texture = gt
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.anchor_right = 0.6
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	mm.add_child(shade)
	mm.move_child(shade, 0)
	menu = mm

func _on_start_requested(new_game: bool) -> void:
	if new_game and mission_id != &"m1_valley":
		# another mission's world is loaded: reload as a fresh game (only case with a visible cut)
		autostart_new_game = true
		get_tree().reload_current_scene()
		return
	begin_boarding()

func _auto() -> void:
	if shot_dir == "":
		begin_boarding()
		return
	if "menu=1" in OS.get_cmdline_user_args():
		_build_menu()
	await get_tree().create_timer(1.5).timeout
	await _snap("01_menu")
	if "only=menu" in OS.get_cmdline_user_args():
		get_tree().quit()
		return
	begin_boarding()
	for step in [[1.4, "02_stand"], [1.6, "03_walk"], [1.6, "04_bridge"], [1.4, "05_doors"], [1.6, "06_gate"], [1.2, "07_run"], [1.0, "08_jump"],
			[0.9, "09_out"], [1.2, "10_air1"], [2.0, "11_air2"], [3.0, "12_air3"], [4.0, "13_air4"]]:
		await get_tree().create_timer(step[0]).timeout
		await _snap(step[1])
	get_tree().quit()

# ------------------------------------------------------------------ flow
func begin_boarding() -> void:
	if phase != Phase.MENU:
		return
	phase = Phase.BOARD
	t = 0.0
	boarding_started.emit()
	AudioBridge.situation({"menu": false, "cutscene": true})
	if menu != null:
		var tw := create_tween()
		tw.tween_property(menu, "modulate:a", 0.0, 0.5)
		tw.tween_callback(func() -> void: _menu_layer.queue_free())
	kite.relaxed()
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN

func _process(delta: float) -> void:
	match phase:
		Phase.MENU:
			t += delta
			_place_cam_menu(t)
		Phase.BOARD:
			t += delta
			_update_board(delta)
		Phase.RUN:
			t += delta
			_update_run(delta)
		Phase.AIR:
			_update_air(delta)

func _physics_process(delta: float) -> void:
	if phase == Phase.RUN or phase == Phase.AIR:
		_drive_run(delta)
	if phase == Phase.AIR:
		_hold_fall(delta)

# ------------------------------------------------------------------ cameras
func _hp(p: Vector3) -> Vector3:
	return rig.hangar_to_world(p)

func _aim(pos_h: Vector3, look_h: Vector3, fov: float) -> void:
	cam.global_position = _hp(pos_h)
	cam.look_at(_hp(look_h), Vector3.UP)
	cam.fov = fov

func _place_cam_menu(time: float) -> void:
	var sway := sin(time * 0.35) * 0.25
	_aim(Vector3(-6.2, 1.3, 7.0 + sway), Vector3(-12.6, 1.5, 11.6), 38.0)

func _keyframes(frames: Array, time: float) -> Array:
	## frames: [[t, pos, look, fov], ...] -> [pos, look, fov] smoothly interpolated
	if time <= frames[0][0]:
		return [frames[0][1], frames[0][2], frames[0][3]]
	for i in frames.size() - 1:
		var a: Array = frames[i]
		var b: Array = frames[i + 1]
		if time <= b[0]:
			var k := smoothstep(0.0, 1.0, (time - a[0]) / (b[0] - a[0]))
			return [(a[1] as Vector3).lerp(b[1], k), (a[2] as Vector3).lerp(b[2], k), lerpf(a[3], b[3], k)]
	var l: Array = frames[frames.size() - 1]
	return [l[1], l[2], l[3]]

const BOARD_END := 7.5
const DOORS_AT := 5.2

func _update_board(delta: float) -> void:
	# Kite stands, walks to the cradle bridge, vanishes into the chest; clamps open, visor glows
	var stand := clampf((t - 0.3) / 0.8, 0.0, 1.0)
	var walk := clampf((t - 1.1) / 2.6, 0.0, 1.0)
	var from := SEAT + Vector3(0.6, 0.0, 0.2)
	var to := KITE_BOARD_POINT
	kite.position = from.lerp(to, smoothstep(0.0, 1.0, walk)) + Vector3(0, 0.0, 0.0)
	var face := (to - from)
	face.y = 0.0
	kite.rotation.y = lerp_angle(kite.rotation.y, atan2(face.x, face.z), delta * 6.0)
	if walk >= 1.0:
		kite.visible = false
	var glow := clampf((t - 3.9) / 1.0, 0.0, 1.0)
	if player.model != null:
		player.model.set_thrust(glow * 0.6)
	var clamp_deg := 70.0 * clampf((t - 4.2) / 1.0, 0.0, 1.0)
	var cl := rig.cradle.find_child("clamp_l", true, false) as Node3D
	var cr := rig.cradle.find_child("clamp_r", true, false) as Node3D
	if cl != null and cr != null:
		cl.rotation.y = deg_to_rad(clamp_deg)
		cr.rotation.y = -deg_to_rad(clamp_deg)
	rig.set_doors(clampf((t - DOORS_AT) / 2.2, 0.0, 1.0))
	var f := _keyframes([
		[0.0, Vector3(-6.6, 1.55, 6.4), Vector3(-12.2, 1.0, 13.2), 42.0],
		[1.2, Vector3(-7.4, 1.5, 7.2), Vector3(-12.6, 1.2, 11.6), 46.0],
		[3.6, Vector3(-9.4, 2.6, 6.0), Vector3(-14.2, 2.6, 11.0), 50.0],
		[5.0, Vector3(-9.0, 2.6, 13.5), Vector3(-15.6, 3.0, 12.0), 56.0],
		[BOARD_END, Vector3(-19.5, 3.1, 12.5), Vector3(0.0, 2.6, 6.0), 70.0],
	], t)
	_aim(f[0], f[1], f[2])
	if t >= BOARD_END:
		_start_run()

func _start_run() -> void:
	phase = Phase.RUN
	t = 0.0
	player.process_mode = Node.PROCESS_MODE_INHERIT
	player.external_input = true
	player.in_move = Vector2.ZERO
	_jump_t = 0.0

# ------------------------------------------------------------------ run and jump
func _drive_run(_delta: float) -> void:
	if phase != Phase.RUN:
		return
	var local := rig.interior.global_transform.affine_inverse() * player.global_position
	var target_h := Vector3(-3.0, 0.0, 0.0) if local.x < -5.0 else Vector3(14.0, 0.0, 0.0)
	var target := _hp(target_h)
	var d := target - player.global_position
	d.y = 0.0
	if d.length() > 0.1:
		d = d.normalized()
		player.view_yaw = atan2(-d.x, -d.z)
		player.in_move = Vector2(0, 1)
	# one big push off the edge: thrust a moment before the gate
	player.in_thrust = local.x > -3.4
	if local.x > -0.4 and not _swapped and _jump_t == 0.0:
		_jump_t = t
		jumped.emit()

func _update_run(delta: float) -> void:
	var local := rig.interior.global_transform.affine_inverse() * player.global_position
	# camera behind the mech, looking out of the gate
	var back := Vector3(-8.0, 3.2, local.z * 0.5)
	var ahead := Vector3(local.x + 8.0, 2.4, 0.0)
	var pos := Vector3(maxf(-19.5, local.x - 9.0), 3.0 + maxf(0.0, local.y * 0.4), local.z * 0.6)
	_aim(pos, Vector3(local.x + 6.0, 2.8 + local.y * 0.6, 0.0), 72.0)
	if _jump_t > 0.0 and t - _jump_t > 0.55 and not _swapped:
		_swap_to_exterior()
	if _swapped and not (phase == Phase.AIR):
		_begin_air()

func _swap_to_exterior() -> void:
	_swapped = true
	rig.show_interior(false)
	rig.set_doors(1.0)

func _begin_air() -> void:
	phase = Phase.AIR
	t = 0.0
	_cam_from = cam.global_transform
	player.external_input = false
	player.in_thrust = false
	mcam.process_mode = Node.PROCESS_MODE_INHERIT
	mcam.global_position = player.global_position + Vector3.UP * player.height_m * 0.8
	var fwd := -_cam_from.basis.z
	mcam.yaw = atan2(-fwd.x, -fwd.z)
	mcam.pitch = clampf(asin(clampf(fwd.y, -1.0, 1.0)) - 0.25, -1.0, 0.3)
	mcam.idle_time = 0.0
	_handoff_t = 0.0
	for c in _landed_links:
		player.landed.connect(c["callable"], int(c["flags"]))
	_landed_links.clear()
	_make_beam()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	_release_hud()
	flak.active = true
	AudioBridge.situation({"cutscene": false})
	if resume:
		var tw := create_tween()
		tw.tween_property(_fade, "color:a", 1.0, 0.35)
		tw.tween_callback(_teleport_to_resume)
		tw.tween_property(_fade, "color:a", 0.0, 0.6)
	released.emit()

func _make_beam() -> void:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = Color(0.2, 0.95, 1.0, 0.3)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	_beam = MeshInstance3D.new()
	var c := CylinderMesh.new()
	c.top_radius = 2.0
	c.bottom_radius = 5.0
	c.height = 600.0
	_beam.mesh = c
	_beam.material_override = m
	_beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_beam)
	_beam.global_position = landing_point + Vector3(0, 300, 0)

func _teleport_to_resume() -> void:
	player.global_position = resume_pos
	player.velocity = Vector3.ZERO
	mcam.global_position = resume_pos + Vector3.UP * 4.0
	flak.active = false
	phase = Phase.DONE

func _update_air(delta: float) -> void:
	# blend our camera into the mission's mech camera over a short moment, then hand over
	if _handoff_t >= 0.0:
		_handoff_t += delta
		var mc := mcam.find_children("*", "Camera3D", true, false)[0] as Camera3D
		var k := smoothstep(0.0, 1.0, _handoff_t / 0.7)
		cam.global_transform = _cam_from.interpolate_with(mc.global_transform, k)
		cam.fov = lerpf(cam.fov, mc.fov, k)
		if k >= 1.0:
			mc.make_current()
			_handoff_t = -1.0
			cam.queue_free()
	if player.is_on_floor() and player.state == MechBody.State.GROUND or player.state == MechBody.State.LAND:
		phase = Phase.DONE
		flak.active = false
		if _beam != null:
			_beam.queue_free()

func _hold_fall(delta: float) -> void:
	var st := player.state
	var airborne := st == MechBody.State.HOVER or st == MechBody.State.GLIDE or st == MechBody.State.BOOST or st == MechBody.State.LAUNCH
	if airborne:
		player.velocity.y = maxf(player.velocity.y, -MAX_FALL)   # never fast enough to tunnel through the ground
	if st == MechBody.State.HOVER:
		var alt := player.global_position.y
		var v := -lerpf(20.0, FALL_TOP, clampf((alt - 15.0) / 135.0, 0.0, 1.0))
		player.velocity.y = minf(player.velocity.y, v)
	if airborne and player.in_move.length() < 0.1 and not player.in_thrust:
		# nobody steering: drift toward the landing zone. The mech damps its own horizontal
		# speed (or glides straight on), so the assist moves the body directly.
		var to_lz := Vector3(landing_point.x - player.global_position.x, 0.0, landing_point.z - player.global_position.z)
		if to_lz.length() > 12.0:
			_drift = _drift.move_toward(to_lz.normalized() * 11.0, 9.0 * delta)
			player.velocity.x = 0.0
			player.velocity.z = 0.0
			player.move_and_collide(_drift * delta)
		else:
			_drift = _drift.move_toward(Vector3.ZERO, 9.0 * delta)
	else:
		_drift = Vector3.ZERO
	max_fall_speed = maxf(max_fall_speed, -player.velocity.y)
	if player.state != MechBody.State.GLIDE and player.state != MechBody.State.LAUNCH:
		player.thrust = minf(player.thrust + 12.0 * delta, 40.0)   # mercy regen in the air

# ------------------------------------------------------------------ screenshots
func _snap(tag: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [shot_dir, tag])
	print("SHOT ", tag)
