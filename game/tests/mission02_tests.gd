extends SceneTree
## Headless:  godot --headless --path game -s tests/mission02_tests.gd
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
func _clear(m: Mission02, from: int) -> int:
	var killed := 0
	for i in 200:
		for e in get_nodes_in_group(&"enemy"):
			e.take_damage(9999)
			killed += 1
		await _ticks(10)
		if m.section != from:
			break
	return killed
func _run() -> void:
	var ss := root.get_node("SaveSystem")
	ss.save_path = "user://test_m2.json"
	ss.reset()
	var m: Mission02 = load("res://scenes/mission_02/Mission02.tscn").instantiate()
	root.add_child(m)
	await _ticks(2)
	_check(m.section == Mission02.Section.DROP and m.terrain.nav_region.navigation_mesh.get_polygon_count() > 0, "starts in DROP, navmesh baked")
	m.player.global_position = Vector3(0, 0.3, -30)
	await _ticks(20)
	_check(m.section == Mission02.Section.YARD and ss.current_checkpoint(&"m2_foundry") == &"landing", "landing -> rail yard + checkpoint")
	_check(await _clear(m, Mission02.Section.YARD) == 34 and m.section == Mission02.Section.CRANES, "yard cleared (34) -> cranes")
	var ap0: float = m.player.ap
	m.player.global_position = Vector3(30, -1.5, FoundryTerrain.CRANES_Z)   # in the slag, beside the bridge
	await _ticks(30)
	_check(m.player.ap < ap0, "slag river hurts the player")
	m.player.ap = ap0
	m.player.global_position = Vector3(0, 0.3, FoundryTerrain.CRANES_Z)   # on the rail bridge
	await _ticks(30)
	_check(m.player.ap >= ap0 - 0.01, "the bridge over the slag is safe")
	m.player.global_position = Vector3(0, 0.3, FoundryTerrain.CRANES_Z - 90)
	await _ticks(10)
	_check(m.section == Mission02.Section.HALL and ss.current_checkpoint(&"m2_foundry") == &"hall", "crossing -> hall + checkpoint")
	_check(await _clear(m, Mission02.Section.HALL) == 50 and m.section == Mission02.Section.BOSS, "hall cleared (50) -> boss")
	var req := [false]
	m.boss_fight_requested.connect(func(_s, _a): req[0] = true)
	m.player.global_position = Vector3(0, 0.3, FoundryTerrain.BOSS_Z + 70)
	await _ticks(10)
	_check(req[0] and ss.current_checkpoint(&"m2_foundry") == &"boss", "boss gate saves and requests boss")
	await _ticks(2)
	_check(m.boss != null and m.boss is FoundryColossus, "Foundry Colossus spawned")
	m.boss.reward_done.emit(&"")
	_check(ss.is_mission_done(&"m2_foundry") and ss.is_unlocked(&"m3_fortress"), "boss defeated completes mission 2, unlocks 3")
	ss.reset()
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_m2.json"))
	print("FAILURES: %d" % failures)
	quit(1 if failures > 0 else 0)
