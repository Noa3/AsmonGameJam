extends SceneTree
## Headless simulation of the seamless start:  godot --headless --path game -s tests/run_airship_start_tests.gd -- fresh=1

var failures := 0

func _initialize() -> void:
	_run.call_deferred()

func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1

func _run() -> void:
	Autoloads.save().save_path = "user://start_test_save.json"   # own empty save, never the player's
	Autoloads.save().reset()
	var scn: AirshipStart = (load("res://scenes/start/AirshipStart.tscn") as PackedScene).instantiate()
	root.add_child(scn)
	await physics_frame
	await physics_frame
	_check(scn.phase == AirshipStart.Phase.MENU, "starts in menu inside the airship")
	_check(scn.player != null and scn.player.process_mode == Node.PROCESS_MODE_DISABLED, "mech is parked while in the menu")
	scn.begin_boarding()
	var released := [false]
	scn.released.connect(func(): released[0] = true)
	var t := 0.0
	while t < 120.0 and scn.phase != AirshipStart.Phase.DONE:
		await physics_frame
		t += 1.0 / 60.0
	_check(released[0], "player was released in the air")
	_check(scn.phase == AirshipStart.Phase.DONE, "mech landed within 120 s (%.1f s)" % t)
	var p: Vector3 = scn.player.global_position
	var d := Vector2(p.x - scn.landing_point.x, p.z - scn.landing_point.z).length()
	print("landed at ", p, " distance to LZ ", d)
	_check(d < 60.0, "landed near the landing zone (%.0f m)" % d)
	print("FAILURES: ", failures)
	quit(failures)
