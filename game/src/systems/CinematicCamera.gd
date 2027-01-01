class_name CinematicCamera
extends Node3D
## Scripted camera for boss entrances, phase changes and finishers (docs/DESIGN-COMPASS.md,
## "impressive moments"). Plays a list of shots, blends in from the gameplay camera and
## back out, draws letterbox bars, a title card and a flash, and locks player input while
## it runs. Runs on REAL time, so it keeps moving while TimeScaleFX slows the world.
##
## Shots are dictionaries (build them with the static helpers below):
##   from, to: Vector3 (camera position at start / end)   look_at, look_to: Vector3 or Node3D
##   fov, fov_to: float   duration: float   ease: bool (smoothstep)
##   orbit: {center: Vector3|Node3D, radius, height, from_deg, to_deg}  replaces from/to
##
## var cam := CinematicCamera.new(); add_child(cam)
## cam.play([CinematicCamera.shot_push_in(a, b, boss, 3.0)], {"title": "IRON PALADIN"})
## await cam.finished

signal started
signal shot_changed(index: int)
signal finished(skipped: bool)

const SKIP_ACTION := &"cutscene_skip"

@export var blend_in: float = 0.4
@export var blend_out: float = 0.5
@export var letterbox_ratio: float = 0.12   ## bar height as a fraction of the screen

var playing: bool = false
var skippable: bool = true
var lock_player: bool = true
var shot_index: int = -1
var elapsed: float = 0.0
var skipped: bool = false

var _shots: Array[Dictionary] = []
var _shot_time: float = 0.0
var _phase: StringName = &"idle"   ## idle, in, shots, out
var _phase_time: float = 0.0
var _cam: Camera3D
var _prev_cam: Camera3D
var _from_xform: Transform3D
var _from_fov: float = 70.0
var _last_xform: Transform3D
var _last_fov: float = 70.0
var _skip_after: float = 0.0
var _locked: Array[Dictionary] = []
var _layer: CanvasLayer
var _bar_top: ColorRect
var _bar_bottom: ColorRect
var _hint: Label
var _title: Label
var _subtitle: Label
var _flash: ColorRect
var _bars: float = 0.0
var _last_us: int = 0
var manual_clock: bool = false   ## tests call advance() themselves

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	ensure_action()
	_cam = Camera3D.new()
	_cam.name = "Camera"
	add_child(_cam)
	_layer = CanvasLayer.new()
	_layer.layer = 50
	add_child(_layer)
	_bar_top = _make_bar()
	_bar_bottom = _make_bar()
	_hint = Label.new()
	_hint.text = "ENTER  skip"
	_hint.modulate = Color(1, 1, 1, 0.0)
	_hint.add_theme_font_size_override("font_size", 20)
	_layer.add_child(_hint)
	_title = Label.new()
	_title.add_theme_font_size_override("font_size", 64)
	_title.modulate.a = 0.0
	_layer.add_child(_title)
	_subtitle = Label.new()
	_subtitle.add_theme_font_size_override("font_size", 26)
	_subtitle.modulate.a = 0.0
	_layer.add_child(_subtitle)
	_flash = ColorRect.new()
	_flash.color = Color(1, 1, 1, 0)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	_layer.add_child(_flash)
	_last_us = Time.get_ticks_usec()
	set_process(true)

static func ensure_action() -> void:
	if InputMap.has_action(SKIP_ACTION):
		return
	InputMap.add_action(SKIP_ACTION, 0.5)
	for k: Key in [KEY_ENTER, KEY_KP_ENTER]:
		var ev := InputEventKey.new()
		ev.physical_keycode = k
		InputMap.action_add_event(SKIP_ACTION, ev)
	var jb := InputEventJoypadButton.new()
	jb.button_index = JOY_BUTTON_START
	InputMap.action_add_event(SKIP_ACTION, jb)

## The shared camera of the running scene (created on first use).
static func shared(tree: SceneTree) -> CinematicCamera:
	var existing := tree.get_first_node_in_group(&"cinematic_camera") as CinematicCamera
	if existing != null:
		return existing
	var cam := CinematicCamera.new()
	cam.name = "CinematicCamera"
	cam.add_to_group(&"cinematic_camera")
	tree.root.add_child(cam)
	return cam

## Motion comfort (Settings.shake_scale): 1.0 normally, less with the comfort option.
static func comfort_scale(tree: SceneTree) -> float:
	var st := tree.root.get_node_or_null("Settings")
	if st != null and st.has_method(&"shake_scale"):
		return st.shake_scale()
	return 1.0

## Camera shake that respects the comfort option. Use this instead of calling the group directly.
static func shake(tree: SceneTree, intensity: float, duration: float) -> void:
	tree.call_group(&"mech_camera", &"shake", intensity * comfort_scale(tree), duration)

func _make_bar() -> ColorRect:
	var r := ColorRect.new()
	r.color = Color.BLACK
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_layer.add_child(r)
	return r

# ------------------------------------------------------------------ shot builders
static func shot(from: Vector3, to: Vector3, look_at: Variant, duration: float,
		fov: float = 60.0, fov_to: float = -1.0, look_to: Variant = null) -> Dictionary:
	return {"from": from, "to": to, "look_at": look_at, "look_to": look_to if look_to != null else look_at,
		"duration": duration, "fov": fov, "fov_to": fov if fov_to < 0.0 else fov_to, "ease": true}

## Slow move towards a target (entrances).
static func shot_push_in(from: Vector3, to: Vector3, look_at: Variant, duration: float,
		fov: float = 60.0, fov_to: float = 45.0) -> Dictionary:
	return shot(from, to, look_at, duration, fov, fov_to)

## Camera moves away from a target, wider and wider (phase change).
static func shot_pull_back(from: Vector3, to: Vector3, look_at: Variant, duration: float,
		fov: float = 50.0, fov_to: float = 75.0) -> Dictionary:
	return shot(from, to, look_at, duration, fov, fov_to)

## Circles around `center` (finisher). Angles in degrees, 0 = +Z side.
static func shot_orbit(center: Variant, radius: float, height: float, from_deg: float,
		to_deg: float, duration: float, fov: float = 55.0, fov_to: float = 40.0,
		radius_to: float = -1.0) -> Dictionary:
	return {"orbit": {"center": center, "radius": radius, "radius_to": radius if radius_to < 0.0 else radius_to,
		"height": height, "from_deg": from_deg, "to_deg": to_deg},
		"look_at": center, "look_to": center, "duration": duration, "fov": fov, "fov_to": fov_to, "ease": true}

# ------------------------------------------------------------------ playback
## options: title, subtitle, skippable (bool), skip_after (s before ENTER works), lock_player (bool)
func play(shots: Array[Dictionary], options: Dictionary = {}) -> void:
	if playing:
		stop(true)
	_shots = shots
	skippable = options.get("skippable", true)
	_skip_after = options.get("skip_after", 0.0)
	lock_player = options.get("lock_player", true)
	skipped = false
	elapsed = 0.0
	shot_index = -1
	_prev_cam = get_viewport().get_camera_3d() if is_inside_tree() else null
	if _prev_cam != null and _prev_cam != _cam:
		_from_xform = _prev_cam.global_transform
		_from_fov = _prev_cam.fov
	else:
		_prev_cam = null
		_from_xform = global_transform
		_from_fov = 70.0
	_last_xform = _from_xform
	_last_fov = _from_fov
	playing = true
	_phase = &"in"
	_phase_time = 0.0
	_cam.make_current()
	_cam.global_transform = _from_xform
	_cam.fov = _from_fov
	blend_in = options.get("blend_in", blend_in)
	blend_out = options.get("blend_out", blend_out)
	if options.has("title"):
		show_title(options["title"], options.get("subtitle", ""), options.get("title_time", 3.0))
	if lock_player:
		_lock_inputs()
	started.emit()
	if _shots.is_empty():
		_begin_out()

## Ends the cinematic. `was_skipped` only changes the signal argument.
func stop(was_skipped: bool = false) -> void:
	if not playing:
		return
	_restore_camera()
	playing = false
	_phase = &"idle"
	_unlock_inputs()
	_bars = 0.0
	_apply_overlay()
	finished.emit(was_skipped)

func skip() -> void:
	if not playing or not skippable or _phase == &"out":
		return
	skipped = true
	_begin_out()

func can_skip_now() -> bool:
	return playing and skippable and elapsed >= _skip_after and _phase != &"out"

func _process(_delta: float) -> void:
	if manual_clock:
		return
	var now := Time.get_ticks_usec()
	var real_dt := minf((now - _last_us) / 1000000.0, 0.1)
	_last_us = now
	if playing and InputMap.has_action(SKIP_ACTION) and Input.is_action_just_pressed(SKIP_ACTION) and can_skip_now():
		skip()
	advance(real_dt)

## Moves the cinematic forward by `real_dt` seconds (tests call this directly).
func advance(real_dt: float) -> void:
	_tick_overlay(real_dt)
	if not playing:
		_bars = move_toward(_bars, 0.0, real_dt * 4.0)
		_apply_overlay()
		return
	elapsed += real_dt
	_phase_time += real_dt
	_bars = move_toward(_bars, 1.0 if _phase != &"out" else 0.0, real_dt / 0.5)
	match _phase:
		&"in":
			if _shots.is_empty():
				_begin_out()
			else:
				var first := _pose_at(_shots[0], 0.0)
				var k := clampf(_phase_time / maxf(blend_in, 0.001), 0.0, 1.0)
				k = k * k * (3.0 - 2.0 * k)
				_set_pose(_from_xform.interpolate_with(first[0], k), lerpf(_from_fov, first[1], k))
				if _phase_time >= blend_in:
					_phase = &"shots"
					_phase_time = 0.0
					_shot_time = 0.0
					shot_index = 0
					shot_changed.emit(0)
		&"shots":
			_shot_time += real_dt
			var s: Dictionary = _shots[shot_index]
			var dur: float = maxf(float(s["duration"]), 0.001)
			var t := clampf(_shot_time / dur, 0.0, 1.0)
			var pose := _pose_at(s, t)
			_set_pose(pose[0], pose[1])
			if _shot_time >= dur:
				if shot_index + 1 < _shots.size():
					shot_index += 1
					_shot_time = 0.0
					shot_changed.emit(shot_index)
				else:
					_begin_out()
		&"out":
			var target := _return_pose()
			var k := clampf(_phase_time / maxf(blend_out, 0.001), 0.0, 1.0)
			k = k * k * (3.0 - 2.0 * k)
			_set_pose(_out_from.interpolate_with(target[0], k), lerpf(_out_fov, target[1], k))
			if _phase_time >= blend_out:
				stop(skipped)
	_apply_overlay()

var _out_from: Transform3D
var _out_fov: float = 70.0

func _begin_out() -> void:
	_phase = &"out"
	_phase_time = 0.0
	_out_from = _last_xform
	_out_fov = _last_fov

func _return_pose() -> Array:
	if _prev_cam != null and is_instance_valid(_prev_cam):
		return [_prev_cam.global_transform, _prev_cam.fov]
	return [_out_from, _out_fov]

func _restore_camera() -> void:
	if _prev_cam != null and is_instance_valid(_prev_cam) and _prev_cam.is_inside_tree():
		_prev_cam.make_current()

func _set_pose(xf: Transform3D, fov: float) -> void:
	_last_xform = xf
	_last_fov = fov
	_cam.global_transform = xf
	_cam.fov = fov

static func _pos(v: Variant) -> Vector3:
	if v is Node3D and is_instance_valid(v):
		return (v as Node3D).global_position
	if v is Vector3:
		return v
	return Vector3.ZERO

## [Transform3D, fov] of a shot at progress t (0..1).
func _pose_at(s: Dictionary, t: float) -> Array:
	var e := t * t * (3.0 - 2.0 * t) if s.get("ease", true) else t
	var pos: Vector3
	if s.has("orbit"):
		var o: Dictionary = s["orbit"]
		var c := _pos(o["center"])
		var a := deg_to_rad(lerpf(float(o["from_deg"]), float(o["to_deg"]), e))
		var r := lerpf(float(o["radius"]), float(o["radius_to"]), e)
		pos = c + Vector3(sin(a) * r, float(o["height"]), cos(a) * r)
	else:
		pos = Vector3(s["from"]).lerp(Vector3(s["to"]), e)
	var look := _pos(s["look_at"]).lerp(_pos(s.get("look_to", s["look_at"])), e)
	var xf := Transform3D(Basis.IDENTITY, pos)
	if pos.distance_to(look) > 0.01:
		xf = xf.looking_at(look, Vector3.UP)
	return [xf, lerpf(float(s["fov"]), float(s["fov_to"]), e)]

# ------------------------------------------------------------------ overlay
var _title_time: float = -1.0
var _title_total: float = 0.0
var _flash_time: float = 0.0
var _flash_total: float = 0.0

## Full-screen flash (finisher hit, phase change). Works without a playing cinematic.
func flash(color: Color = Color.WHITE, duration: float = 0.35) -> void:
	_flash.color = Color(color.r, color.g, color.b, 1.0)
	duration *= maxf(comfort_scale(get_tree()), 0.4)   # shorter flashes with motion comfort
	_flash_time = duration
	_flash_total = maxf(duration, 0.001)

func show_title(text: String, subtitle: String = "", duration: float = 3.0) -> void:
	_title.text = text
	_subtitle.text = subtitle
	_title_time = 0.0
	_title_total = duration

func _tick_overlay(real_dt: float) -> void:
	if _title_time >= 0.0:
		_title_time += real_dt
	_flash_time = maxf(0.0, _flash_time - real_dt)

func _apply_overlay() -> void:
	if _layer == null:
		return
	var vp := get_viewport().get_visible_rect().size if is_inside_tree() else Vector2(1920, 1080)
	var bar_h := vp.y * letterbox_ratio * _bars
	_bar_top.position = Vector2.ZERO
	_bar_top.size = Vector2(vp.x, bar_h)
	_bar_bottom.position = Vector2(0, vp.y - bar_h)
	_bar_bottom.size = Vector2(vp.x, bar_h)
	_hint.position = Vector2(vp.x - 190.0, vp.y - 44.0)
	var show_hint := can_skip_now() and _skip_after >= 0.0
	_hint.modulate.a = move_toward(_hint.modulate.a, 0.85 if show_hint else 0.0, 0.08)
	# title card: fades in and out over its lifetime
	if _title_time >= 0.0:
		var a := 1.0
		if _title_time < 0.4:
			a = _title_time / 0.4
		elif _title_time > _title_total - 0.6:
			a = clampf((_title_total - _title_time) / 0.6, 0.0, 1.0)
		if _title_time >= _title_total:
			_title_time = -1.0
			a = 0.0
		_title.modulate.a = a
		_subtitle.modulate.a = a
	_title.position = Vector2(vp.x * 0.5 - _title.size.x * 0.5, vp.y * 0.62)
	_subtitle.position = Vector2(vp.x * 0.5 - _subtitle.size.x * 0.5, vp.y * 0.62 + 80.0)
	_flash.color.a = (_flash_time / _flash_total) if _flash_total > 0.0 and _flash_time > 0.0 else 0.0

# ------------------------------------------------------------------ player lock
func _lock_inputs() -> void:
	_locked.clear()
	for n: Node in get_tree().get_nodes_in_group(&"player"):
		_lock_node(n)
		for c: Node in n.get_children():
			_lock_node(c)

func _lock_node(n: Node) -> void:
	if "external_input" in n:
		_locked.append({"node": n, "old": n.get("external_input")})
		n.set("external_input", true)
		if "in_move" in n:
			n.set("in_move", Vector2.ZERO)
			n.set("in_thrust", false)
			n.set("in_boost", false)

func _unlock_inputs() -> void:
	for d in _locked:
		var n: Node = d["node"]
		if is_instance_valid(n):
			n.set("external_input", d["old"])
	_locked.clear()

func is_locking_player() -> bool:
	return not _locked.is_empty()
