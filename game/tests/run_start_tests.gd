extends SceneTree
## Headless tests for the start flow:  godot --headless --path game -s tests/run_start_tests.gd

var failures := 0

func _initialize() -> void:
	MechInput.ensure_actions()
	_run.call_deferred()

func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1

func _ticks(n: int) -> void:
	for i in n:
		await physics_frame

func _run() -> void:
	# --- intro script data
	var total := IntroScript.total_duration()
	_check(total >= 12.0 and total <= 20.0, "intro is 12-20 s (%.1f s)" % total)
	var ok := true
	for s in IntroScript.SHOTS:
		for key in ["id", "space", "dur", "cam_from", "cam_to", "look_from", "look_to", "fov_from", "fov_to"]:
			ok = ok and s.has(key)
	_check(ok, "every shot has all fields")
	_check(IntroScript.shot_at(0.0)["index"] == 0 and IntroScript.shot_at(total + 5.0)["index"] == IntroScript.SHOTS.size() - 1, "shot_at clamps at both ends")
	_check(DropSequence.fall_speed_for(400.0) > DropSequence.fall_speed_for(10.0) and DropSequence.fall_speed_for(0.0) >= 20.0, "fall slows near the ground")

	# --- game flow
	_check(GameFlow.mission_scene_path(&"m1_valley") != "", "mission path resolves (fallback when level missing)")
	Autoloads.save().save_path = "user://test_start_save.json"
	Autoloads.save().reset()
	_check(not GameFlow.has_progress(), "fresh save has no progress")
	Autoloads.save().reach_checkpoint(&"m1_valley", &"landing")
	_check(GameFlow.has_progress(), "checkpoint counts as progress")
	GameFlow.drop_handoff = {"from_drop": true}
	_check(GameFlow.consume_drop_handoff().get("from_drop", false) and GameFlow.drop_handoff.is_empty(), "handoff is consumed once")
	Autoloads.save().reset()

	# --- anime shader materials
	var am := AnimeToon.flat(Color.RED, AnimeToon.Kind.SKIN)
	_check(am.shader != null and am.next_pass != null and AnimeToon.default_ramp().get_height() == 4, "anime material has shader, outline pass and 4-row ramp")
	_check(AnimeToon.eye_layer(null).get_shader_parameter("unlit_amount") == 1.0, "eye layer is unlit")

	# --- title screen builds, menu has focus target
	var title := TitleScreen.new()
	root.add_child(title)
	await _ticks(3)
	_check(title._buttons.size() >= 1 and title.ship != null, "title builds with a start button")
	title.queue_free()
	await _ticks(2)

	# --- intro cinematic runs through every shot without errors
	var intro := IntroCinematic.new()
	root.add_child(intro)
	intro.set_process(false)
	var t := 0.0
	while t < total:
		intro._update(t)
		t += 0.1
	_check(intro.cam != null and intro._last_shot == IntroScript.SHOTS.size() - 1, "intro reaches the last shot")
	intro.queue_free()
	await _ticks(2)

	# --- drop: without any input the mech still lands (no dead end), prompt appears
	var drop := DropSequence.new()
	root.add_child(drop)
	var landed := [false]
	drop.landed_in_zone.connect(func(_s: float) -> void: landed[0] = true)
	drop.set_process_input(false)
	await _ticks(50 * 4)
	_check(drop.phase == DropSequence.Phase.FALL, "after release the player has control")
	_check(drop.control_time > 2.0 and not drop.thrust_pressed, "prompt condition: 2 s without THRUST")
	var guard := 0
	while not landed[0] and guard < 50 * 40:
		await _ticks(50)
		guard += 50
	_check(landed[0], "mech lands even with no input")
	_check(drop.max_fall_speed > 30.0, "free fall is fast (%.0f m/s)" % drop.max_fall_speed)
	_check(drop.shells_fired > 0, "cannon fire happened")
	_check(Engine.time_scale > 0.0, "time scale sane")
	Engine.time_scale = 1.0
	drop.queue_free()
	await _ticks(2)

	# --- drop with thrust held: slower descent than free fall
	var drop2 := DropSequence.new()
	root.add_child(drop2)
	await _ticks(50 * 2)
	drop2.mech.in_thrust = true
	drop2.mech.external_input = true   # test drives input
	await _ticks(50 * 3)
	_check(drop2.thrust_pressed, "thrust registers for the prompt")
	_check(-drop2.mech.velocity.y < 20.0, "thrust brakes the fall (%.1f m/s)" % -drop2.mech.velocity.y)
	drop2.queue_free()
	await _ticks(2)
	DirAccess.remove_absolute(Autoloads.save().save_path)
	Autoloads.save().save_path = "user://save.json"
	Autoloads.save().reset()
	print("FAILURES: %d" % failures)
	quit(1 if failures > 0 else 0)
