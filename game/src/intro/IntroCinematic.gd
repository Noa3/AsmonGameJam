class_name IntroCinematic
extends Node3D
## Boarding cutscene (GDD §9.1 steps 1-3). Title -> here -> Drop. About 18 s, skippable by
## holding any key. In-engine only (no video), so it costs no install size and scales to any
## resolution. Emits `beat(name)` at scripted moments so the audio task can hook music and SFX.

signal beat(beat_name: StringName)
signal finished

var t: float = 0.0
var cam: Camera3D
var ship: AirshipModel
var hangar: Node3D
var mech: MechStandIn
var kite: Node3D
var door: Node3D
var _last_shot: int = -1
var _bar_top: ColorRect
var _bar_bottom: ColorRect
var _caption: Label
var _flash: ColorRect
var _ending := false
const HANGAR_ORIGIN := Vector3(0, 3000, 0)
const SHIP_SPEED := 9.0

func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN
	AudioBridge.situation({"cutscene": true})   # docs/AUDIO.md
	SkyStage.build(self)
	SkyStage.add_clouds(self, Vector3(0, -70, 0), 900.0, 60)
	SkyStage.add_clouds(self, HANGAR_ORIGIN + Vector3(0, -90, 0), 700.0, 40, 11)
	ship = AirshipModel.new()
	add_child(ship)
	_build_hangar()
	cam = Camera3D.new()
	cam.current = true
	cam.far = 6000.0
	add_child(cam)
	_build_ui()
	_update(0.0)

func _build_hangar() -> void:
	hangar = Node3D.new()
	hangar.position = HANGAR_ORIGIN
	add_child(hangar)
	var floor_m := MechStandIn._mat(Color(0.22, 0.2, 0.19), 0.6, 0.5)
	var wall_m := MechStandIn._mat(Color(0.62, 0.55, 0.45), 0.2, 0.8)
	var brass := MechStandIn._mat(Color(0.72, 0.53, 0.22), 0.9, 0.35)
	MechStandIn._box(hangar, Vector3(26, 1, 50), Vector3(0, -0.5, 2), floor_m)
	MechStandIn._box(hangar, Vector3(1, 14, 50), Vector3(-13, 6.5, 2), wall_m)
	MechStandIn._box(hangar, Vector3(1, 14, 50), Vector3(13, 6.5, 2), wall_m)
	MechStandIn._box(hangar, Vector3(26, 1, 50), Vector3(0, 13.5, 2), wall_m)
	MechStandIn._box(hangar, Vector3(26, 14, 1), Vector3(0, 6.5, -23), wall_m)
	for z in [-16.0, -6.0, 4.0, 14.0]:
		MechStandIn._box(hangar, Vector3(26, 0.5, 0.6), Vector3(0, 13.0, z), brass)   # ceiling beams
		var l := OmniLight3D.new()
		l.position = Vector3(0, 11.5, z)
		l.light_color = Color(1.0, 0.82, 0.58)
		l.light_energy = 2.2
		l.omni_range = 16.0
		hangar.add_child(l)
	# gantry, crates and a glowing aether tank for scale and depth
	MechStandIn._box(hangar, Vector3(1.2, 8, 1.2), Vector3(-9, 4, -10), brass)
	MechStandIn._box(hangar, Vector3(1.2, 8, 1.2), Vector3(9, 4, -10), brass)
	MechStandIn._box(hangar, Vector3(4, 2.5, 3), Vector3(-9.5, 1.25, 2), wall_m)
	MechStandIn._box(hangar, Vector3(3, 2, 3), Vector3(9.5, 1, 4), wall_m)
	var glow := StandardMaterial3D.new()
	glow.albedo_color = Color(0.1, 0.7, 0.8)
	glow.emission_enabled = true
	glow.emission = Color(0.1, 0.85, 0.95)
	glow.emission_energy_multiplier = 2.0
	MechStandIn._box(hangar, Vector3(0.6, 5, 0.6), Vector3(-12, 3, -4), glow)
	MechStandIn._box(hangar, Vector3(0.6, 5, 0.6), Vector3(12, 3, -4), glow)
	# rear doors: a ramp hinged at the floor edge
	door = Node3D.new()
	door.position = Vector3(0, 0, 24)
	hangar.add_child(door)
	MechStandIn._box(door, Vector3(26, 12, 0.6), Vector3(0, 6, 0), brass)
	mech = MechStandIn.create(5.0, Color(Autoloads.save().data["colors"]["primary"]), Color(Autoloads.save().data["colors"]["accent"]))
	mech.position = Vector3(0, 0, -6)
	hangar.add_child(mech)
	kite = MechStandIn.create_kite()
	hangar.add_child(kite)

func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	_bar_top = ColorRect.new()
	_bar_bottom = ColorRect.new()
	for b: ColorRect in [_bar_top, _bar_bottom]:
		b.color = Color.BLACK
		b.mouse_filter = Control.MOUSE_FILTER_IGNORE
		layer.add_child(b)
	_caption = Label.new()
	_caption.add_theme_font_size_override("font_size", 34)
	_caption.add_theme_color_override("font_outline_color", Color.BLACK)
	_caption.add_theme_constant_override("outline_size", 8)
	_caption.add_theme_color_override("font_color", Color(1.0, 0.92, 0.75))
	_caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_caption.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_caption.position.y = -190.0
	_caption.modulate.a = 0.0
	layer.add_child(_caption)
	_flash = ColorRect.new()
	_flash.color = Color(1, 1, 1, 0)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(_flash)
	var skip := SkipHold.new()
	skip.skipped.connect(_finish)
	layer.add_child(skip)

func _process(delta: float) -> void:
	if _ending:
		return
	t += delta
	_update(t)
	if t >= IntroScript.total_duration():
		_finish()

func _update(time: float) -> void:
	var s := IntroScript.shot_at(time)
	var i: int = s["index"]
	var shot: Dictionary = IntroScript.SHOTS[i]
	if i != _last_shot:
		_last_shot = i
		if shot["beat"] != "":
			beat.emit(StringName(shot["beat"]))
			_subtitle_for(String(shot["beat"]))
	var k := IntroScript.smooth(s["k"])
	var local_t: float = time - float(s["start"])
	var cam_pos: Vector3 = (shot["cam_from"] as Vector3).lerp(shot["cam_to"], k)
	var look: Vector3 = (shot["look_from"] as Vector3).lerp(shot["look_to"], k)
	ship.position = Vector3(0, 0, -time * SHIP_SPEED)
	var origin: Vector3 = ship.position if shot["space"] == "ship" else HANGAR_ORIGIN
	cam.global_position = origin + cam_pos
	cam.look_at(origin + look, Vector3.UP)
	cam.fov = lerpf(shot["fov_from"], shot["fov_to"], k)
	cam.h_offset = 0.0
	_animate_actors(String(shot["id"]), local_t, s["k"])
	var bar_h := get_viewport().get_visible_rect().size.y * 0.1 * clampf(time / 1.2, 0.0, 1.0)
	_bar_top.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_bar_top.size.y = bar_h
	_bar_bottom.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_bar_bottom.size.y = bar_h
	_bar_bottom.position.y = get_viewport().get_visible_rect().size.y - bar_h
	var cap: String = shot["caption"]
	if cap != "":
		_caption.text = cap
	var dur: float = shot["dur"]
	var fade: float = minf(clampf(local_t / 0.6, 0.0, 1.0), clampf((dur - local_t) / 0.6, 0.0, 1.0))
	_caption.modulate.a = fade if cap != "" else 0.0
	if time < 0.8:
		_flash.color = Color(0, 0, 0, 1.0 - time / 0.8)   # fade in from black

func _animate_actors(id: String, lt: float, k: float) -> void:
	# defaults for shots that do not show the hangar
	mech.set_visor(0.0)
	match id:
		"hangar":
			kite.visible = true
			kite.position = Vector3(6, 0, -18).lerp(Vector3(1.6, 0, -7.2), IntroScript.smooth(k))
			kite.rotation.y = atan2(-(1.6 - 6.0), -(-7.2 + 18.0)) if false else 0.0
			kite.look_at(kite.global_position + Vector3(-4.4, 0, 10.8), Vector3.UP)
			mech.hatch.rotation_degrees.x = 100.0
		"board":
			# climb up the torso in the first 1.1 s, vanish into the cockpit, hatch swings shut
			var climb := clampf(lt / 1.1, 0.0, 1.0)
			kite.visible = lt < 1.2
			kite.position = Vector3(1.6, 0, -7.2).lerp(Vector3(0.0, 3.5, -5.6), IntroScript.smooth(climb))
			mech.hatch.rotation_degrees.x = lerpf(100.0, 0.0, IntroScript.smooth(clampf((lt - 1.0) / 1.0, 0.0, 1.0)))
			mech.set_visor(clampf((lt - 1.9) / 0.6, 0.0, 1.0))
		"launch":
			kite.visible = false
			mech.hatch.rotation_degrees.x = 0.0
			mech.set_visor(1.0)
			door.rotation_degrees.x = lerpf(0.0, 90.0, IntroScript.smooth(clampf(lt / 1.6, 0.0, 1.0)))
			var run := clampf((lt - 1.8) / 1.4, 0.0, 1.0)
			mech.position = Vector3(0, 4.0 * sin(clampf((lt - 2.6) / 0.6, 0.0, 1.0) * PI), lerpf(-6.0, 28.0, run * run))
			if lt > 2.9:
				_flash.color = Color(1, 1, 1, clampf((lt - 2.9) / 0.3, 0.0, 1.0))
			cam.h_offset = randf_range(-0.03, 0.03) * clampf(lt / 1.6, 0.0, 1.0)   # bay rumble
		_:
			kite.visible = false
			mech.hatch.rotation_degrees.x = 100.0

func _subtitle_for(beat_name: String) -> void:
	var o := Autoloads.objectives()
	if o == null:
		return
	match beat_name:
		"hangar": o.subtitle("Kite", "Systems green. Klinge, time to wake up.", 3.5)
		"bay_open": o.subtitle("Kite", "Bay doors open. Dropping in three... two...", 3.0)

func _finish() -> void:
	if _ending:
		return
	_ending = true
	var o := Autoloads.objectives()
	if o != null:
		o.clear_subtitles()
	finished.emit()
	GameFlow.goto_drop()
