extends SceneTree
## Headless:  godot --headless --path game -s tests/mission01_tests.gd
var failures := 0

func _initialize() -> void:
	_run.call_deferred()

func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1

func _ticks(n: int) -> void:
	for i in n:
		await physics_frame

func _run() -> void:
	var ss := root.get_node("SaveSystem")
	ss.save_path = "user://test_m1.json"
	ss.reset()
	var m: Mission01 = load("res://scenes/mission_01/Mission01.tscn").instantiate()
	var objs: Array = []
	m.objective_changed.connect(func(k, _t): objs.append(k))
	root.add_child(m)
	await _ticks(2)
	_check(m.section == Mission01.Section.DROP and objs == [&"obj_drop"], "starts in DROP with drop objective")
	_check(m.player.global_position.y > 200.0, "player starts high for the drop")
	var nm := m.terrain.nav_region.navigation_mesh
	_check(nm.get_polygon_count() > 0, "navmesh baked (%d polygons)" % nm.get_polygon_count())
	m.player.global_position = Vector3(0, 0.3, -30)
	m.player.velocity = Vector3(0, -30, 0)
	await _ticks(30)
	_check(ss.current_checkpoint(&"m1_valley") == &"landing" , "landing checkpoint saved")
	_check(m.section == Mission01.Section.ZONE_A, "landing starts Zone A (section %d)" % m.section)
	m.player.global_position = Vector3(0, 0.3, -180)
	await _ticks(200)
	var alive := get_nodes_in_group(&"enemy")
	_check(alive.size() > 0 and alive.size() <= 14, "wave 1 spawned and capped (%d)" % alive.size())
	_check(alive.size() > 0 and alive[0].passive, "FTUE: enemies passive during first 90 s")
	var aggro0: float = alive[0].aggro_range
	_check(alive.size() > 0 and alive[0].nav_agent != null, "mobs use navigation")
	var total_killed := 0
	for i in 200:   # kill everything until the zone clears
		for e in get_nodes_in_group(&"enemy"):
			e.take_damage(9999)
			total_killed += 1
		await _ticks(10)
		if m.section != Mission01.Section.ZONE_A:
			break
	_check(total_killed == 34 and m.section == Mission01.Section.TRAVERSE, "Zone A: 34 enemies over 3 waves, then TRAVERSE (killed %d)" % total_killed)
	m.player.global_position = Vector3(150, 0.3, ValleyTerrain.RIVER_Z - 45)   # gate spans the full width
	await _ticks(10)
	_check(m.section == Mission01.Section.ZONE_B and ss.current_checkpoint(&"m1_valley") == &"zone_b", "crossing river -> Zone B + checkpoint")
	total_killed = 0
	for i in 200:
		for e in get_nodes_in_group(&"enemy"):
			e.take_damage(9999)
			total_killed += 1
		await _ticks(10)
		if m.section != Mission01.Section.ZONE_B:
			break
	_check(m.section == Mission01.Section.BOSS, "Zone B cleared -> BOSS (killed %d)" % total_killed)
	# --- play area: no punishment, soft push, marker, enemies keep coming
	_check(aggro0 >= 400.0, "mobs aggro from far away (%.0f)" % aggro0)
	_check(root.get_node("Objectives").marker_active, "objective marker active in Zone A")
	var hp0: float = float(m.player.ap)
	m.player.global_position = Vector3(400, 60, -200)
	m.player.velocity = Vector3(80, 0, 0)
	await _ticks(60)
	_check(m.bounds.warnings == 1, "leaving the area shows one warning")
	_check(m.player.velocity.x < 80.0 and float(m.player.ap) >= hp0, "soft push back, no damage")
	m.player.global_position = Vector3(0, -300, -200)
	await _ticks(4)
	_check(m.player.global_position.y > -50.0, "falling out of the world respawns without penalty")
	m.player.parts.gel = 0
	m._on_camp()
	_check(m.player.parts.gel == m.player.parts.max_gel and ss.data["flags"].get("m1_camp_looted", false), "camp chest refills Aether Gel and is remembered")
	var requested := [false]
	m.boss_fight_requested.connect(func(_s, _a): requested[0] = true)
	m.player.global_position = Vector3(0, 0.3, ValleyTerrain.BOSS_Z + 60)
	await _ticks(10)
	_check(requested[0] and ss.current_checkpoint(&"m1_valley") == &"boss", "boss gate saves checkpoint and requests boss fight")
	await _ticks(2)
	_check(m.boss != null and m.boss is IronPaladin, "Iron Paladin spawned in the arena")
	m.boss.reward_done.emit(&"")
	_check(ss.is_mission_done(&"m1_valley") and m.section == Mission01.Section.DONE, "boss defeated completes mission")
	# --- flow: after the intro drop the mission starts on the ground in Zone A (no second drop)
	ss.reset()
	GameFlow.drop_handoff = {"from_drop": true, "mech": "klinge", "pos": Vector3(12, 0.3, -25)}
	var mh: Mission01 = load("res://scenes/mission_01/Mission01.tscn").instantiate()
	root.add_child(mh)
	await _ticks(3)
	_check(mh.section == Mission01.Section.ZONE_A and mh.player.global_position.distance_to(Vector3(12, 0.3, -25)) < 3.0, "drop handoff: Zone A, player where the mech landed")
	_check(GameFlow.drop_handoff.is_empty(), "handoff is consumed exactly once")
	mh.queue_free()
	ss.reset()
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_m1.json"))
	print("FAILURES: %d" % failures)
	quit(1 if failures > 0 else 0)
