extends SceneTree
## "Weiter" from a checkpoint of each mission, through the airship start. Uses its own test save only.
var failures := 0

func _initialize() -> void:
	_run.call_deferred()

func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1

func _run() -> void:
	var sv: Node = root.get_node("SaveSystem")
	sv.save_path = "user://test_resume.json"
	var cases := [["m1_valley", "zone_b"], ["m1_valley", "boss"], ["m2_foundry", "hall"], ["m2_foundry", "boss"], ["m3_fortress", "courtyard"], ["m3_fortress", "finale"]]
	for c in cases:
		sv.reset()
		sv.data["current_mission"] = c[0]
		sv.reach_checkpoint(StringName(c[0]), StringName(c[1]))
		var scn: AirshipStart = (load("res://scenes/start/AirshipStart.tscn") as PackedScene).instantiate()
		root.add_child(scn)
		await physics_frame
		await physics_frame
		var tag := "%s/%s" % [c[0], c[1]]
		_check(scn.resume and String(scn.mission_id) == c[0], tag + ": continue recognised")
		var target: Vector3 = scn.resume_pos
		scn.begin_boarding()
		var t := 0.0
		while t < 60.0 and scn.phase != AirshipStart.Phase.DONE:
			await physics_frame
			t += 1.0 / 60.0
		_check(scn.phase == AirshipStart.Phase.DONE, tag + ": reaches the mission (%.1f s)" % t)
		for i in 240:   # 4 s in the mission: bounds and gravity must leave the mech alone
			await physics_frame
		var d := scn.player.global_position.distance_to(target)
		_check(d < 40.0, tag + ": mech stays at the checkpoint (%.1f m)" % d)
		scn.queue_free()
		await physics_frame
		await physics_frame
	DirAccess.remove_absolute(sv.save_path)
	DirAccess.remove_absolute(sv.save_path + ".bak")
	print("FAILURES: ", failures)
	quit(failures)
