extends SceneTree
## Headless:  godot --headless --path game -s tests/mission03_tests.gd
var failures := 0
func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1
func _initialize() -> void:
	_run.call_deferred()
func _ticks(n: int) -> void:
	for i in n:
		await physics_frame
func _run() -> void:
	var ss := root.get_node("SaveSystem")
	ss.save_path = "user://test_m3.json"
	ss.reset()
	var m: Mission03 = load("res://scenes/mission_03/Mission03.tscn").instantiate()
	root.add_child(m)
	await _ticks(2)
	_check(m.terrain.nav_region.navigation_mesh.get_polygon_count() > 0, "starts in DROP, navmesh baked (%d polys, section %d)" % [m.terrain.nav_region.navigation_mesh.get_polygon_count(), m.section])
	m.player.global_position = Vector3(0, 0.3, -20)
	await _ticks(20)
	_check(m.section == Mission03.Section.DOCKS, "landing -> docks")
	var killed := 0
	for i in 200:
		for e in get_nodes_in_group(&"enemy"):
			e.take_damage(9999)
			killed += 1
		await _ticks(10)
		if m.section != Mission03.Section.DOCKS:
			break
	_check(killed == 44 and m.section == Mission03.Section.BRIDGE, "docks cleared (%d) -> bridge" % killed)
	m.player.global_position = Vector3(0, 0.3, FortressTerrain.BRIDGE1_Z)
	await _ticks(10)
	_check(ss.current_checkpoint(&"m3_fortress") == &"bridge", "checkpoint on the first bridge")
	m.player.global_position = Vector3(0, -200, -300)
	await _ticks(5)
	_check(m.player.global_position.y > -50, "falling off the fortress respawns at the checkpoint")
	m.player.global_position = Vector3(0, 0.3, FortressTerrain.COURTYARD_Z + 75)
	await _ticks(10)
	_check(m.section == Mission03.Section.COURTYARD and ss.current_checkpoint(&"m3_fortress") == &"courtyard", "courtyard gate -> courtyard zone + checkpoint")
	killed = 0
	for i in 200:
		for e in get_nodes_in_group(&"enemy"):
			e.take_damage(9999)
			killed += 1
		await _ticks(10)
		if m.section != Mission03.Section.COURTYARD:
			break
	_check(killed == 36 and m.section == Mission03.Section.FINALE, "courtyard cleared (%d) -> finale" % killed)
	_check(m.encounter == null, "finale waits for the player to reach its platform")
	m.player.global_position = Vector3(0, FortressTerrain.FINALE_Y + 0.3, FortressTerrain.FINALE_Z + 55)
	await _ticks(10)
	_check(ss.current_checkpoint(&"m3_fortress") == &"finale" and m.encounter != null and m.encounter.claw != null and m.encounter.rapier != null, "finale platform spawns Crimson Claw and Blue Rapier")
	m.encounter.finished.emit()
	_check(ss.is_mission_done(&"m3_fortress"), "finale finished completes mission 3")
	ss.reset()
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_m3.json"))
	print("FAILURES: %d" % failures)
	quit(1 if failures > 0 else 0)
