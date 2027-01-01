extends SceneTree
## Checks the built mission blockouts against the rules in docs/LEVEL_LAYOUTS.md.
## It drives the real mission scenes / terrain and uses its own save file. Run:
##   XDG_DATA_HOME=/tmp/aegis-check godot --headless --path game -s "$PWD/tools/levels/check_missions.gd"


func _initialize() -> void:
	MechInput.ensure_actions()
	_run.call_deferred()


func _save() -> Node:
	return root.get_node("SaveSystem")


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


## Holds the player at a point long enough for the area triggers.
func _visit(m: Node, at: Vector3) -> void:
	for i in 15:
		m.player.global_position = at
		m.player.velocity = Vector3.ZERO
		await physics_frame


func _clear_zone(m: Node, section: int) -> void:
	for i in 300:
		for e in get_nodes_in_group(&"enemy"):
			e.take_damage(9999)
		await _ticks(10)
		if m.section != section:
			return


func _mission(script_path: String) -> Node:
	_save().reset()
	var m: Node = load(script_path).new()
	if "spawn_boss" in m:
		m.spawn_boss = false
	if "spawn_finale" in m:
		m.spawn_finale = false
	root.add_child(m)
	await _ticks(5)
	return m


func _drop(m: Node) -> void:
	m.queue_free()
	await _ticks(5)


func _ground_below(world_of: Node3D, x: float, z: float) -> float:
	var from := Vector3(x, 0.5, z)
	var query := PhysicsRayQueryParameters3D.create(from, from + Vector3(0, -500, 0))
	var hit := world_of.get_world_3d().direct_space_state.intersect_ray(query)
	return hit.position.y if hit else -INF


## Takes off at `start` toward -Z and reports whether the mech reaches ground beyond `goal_z`
## without dropping below it. "hold" = hold thrust; "expert" = launch, then boost + thrust.
func _cross(cls: Script, mode: String, start: Vector3, goal_z: float, floor_y: float) -> String:
	var mech: MechBody = cls.new()
	mech.external_input = true
	root.add_child(mech)
	mech.global_position = start
	await _ticks(30)
	mech.in_move = Vector2(0, 1)
	mech.in_thrust = true
	var left := false
	var result := "timeout"
	for i in 60 * 50:
		await physics_frame
		if mode == "expert" and left and mech.state != MechBody.State.LAUNCH:
			mech.in_boost = true
		var p := mech.global_position
		if not mech.is_on_floor():
			left = true
		elif left:
			result = "arrives" if p.z <= goal_z else "lands short at z=%.0f" % p.z
			break
		if p.y < floor_y - 3.0:
			result = "falls at z=%.0f" % p.z
			break
	mech.queue_free()
	await _ticks(2)
	return result


func _run() -> void:
	_save().save_path = "user://check_layout.json"

	# ---------------- Mission 1
	var m: Node = await _mission("res://src/mission/Mission01.gd")
	print("CHECK m1 ground_below_camp=%.1f (camp base 0.0)"
		% _ground_below(m, ValleyTerrain.CAMP_POS.x, ValleyTerrain.CAMP_POS.z))
	var gate_b := Vector3(0, 0.3, ValleyTerrain.RIVER_Z - 45)
	var gate_boss := Vector3(0, 0.3, ValleyTerrain.BOSS_Z + 60)
	await _visit(m, Vector3(0, 0.3, -30))
	await _visit(m, gate_b)                  # fly over the river before Zone A is cleared
	await _visit(m, Vector3(0, 0.3, -200))
	await _clear_zone(m, Mission01.Section.ZONE_A)
	await _visit(m, Vector3(0, 0.3, -200))
	await _visit(m, gate_b)
	print("CHECK m1 early_river_crossing -> %s" % Mission01.Section.keys()[m.section])
	await _drop(m)
	m = await _mission("res://src/mission/Mission01.gd")
	await _visit(m, Vector3(0, 0.3, -30))
	await _clear_zone(m, Mission01.Section.ZONE_A)
	await _visit(m, gate_b)
	await _visit(m, gate_boss)               # visit the castle before Zone B is cleared
	await _visit(m, Vector3(0, 0.3, -540))
	await _clear_zone(m, Mission01.Section.ZONE_B)
	var asked := [false]
	m.boss_fight_requested.connect(func(_s, _a): asked[0] = true)
	await _visit(m, Vector3(0, 0.3, -540))
	await _visit(m, gate_boss)
	print("CHECK m1 early_boss_gate -> boss requested: %s" % asked[0])
	await _drop(m)
	m = await _mission("res://src/mission/Mission01.gd")
	await _visit(m, Vector3(0, 0.3, -30))
	await _clear_zone(m, Mission01.Section.ZONE_A)
	await _visit(m, Vector3(150, 0.3, ValleyTerrain.RIVER_Z - 45))
	print("CHECK m1 crossing_at_x150 -> %s" % Mission01.Section.keys()[m.section])
	await _drop(m)

	# ---------------- Mission 2
	m = await _mission("res://src/mission/Mission02.gd")
	for z in [-358.0, -378.0, -420.0, -462.0, -482.0]:
		print("CHECK m2 ground_at z=%.0f -> %.0f" % [z, _ground_below(m, 0.0, z)])
	var hall_gate := Vector3(0, 0.3, FoundryTerrain.CRANES_Z - 90)
	await _visit(m, Vector3(0, 0.3, -30))
	await _visit(m, hall_gate)
	await _visit(m, Vector3(0, 0.3, -200))
	await _clear_zone(m, Mission02.Section.YARD)
	await _visit(m, Vector3(0, 0.3, -200))
	await _visit(m, hall_gate)
	print("CHECK m2 early_hall_gate -> %s" % Mission02.Section.keys()[m.section])
	await _drop(m)

	# gap crossing on the terrain alone, from the edge of the rail yard
	var foundry := FoundryTerrain.new()
	root.add_child(foundry)
	foundry.build()
	await _ticks(5)
	for entry in [["Klinge", Klinge], ["Falke", Falke], ["Bastion", Bastion]]:
		for mode in ["hold", "expert"]:
			print("CHECK m2 cross %s %s -> %s" % [entry[0], mode,
				await _cross(entry[1], mode, Vector3(0, 0.1, -357), -480.0, 0.0)])
	foundry.queue_free()
	await _ticks(5)

	# ---------------- Mission 3
	m = await _mission("res://src/mission/Mission03.gd")
	var court := Vector3(0, 0.3, FortressTerrain.COURTYARD_Z + 70)
	await _visit(m, Vector3(0, 0.3, -10))
	await _visit(m, court)                   # glide to the courtyard before the docks are clear
	await _visit(m, Vector3(0, 0.3, -140))
	await _clear_zone(m, Mission03.Section.DOCKS)
	await _visit(m, Vector3(0, 0.3, -140))
	await _visit(m, court)
	print("CHECK m3 early_courtyard_gate -> %s" % Mission03.Section.keys()[m.section])
	await _drop(m)

	var fortress := FortressTerrain.new()
	root.add_child(fortress)
	fortress.build()
	await _ticks(5)
	# from the edge of Bridge1 to Bridge2 (35 m gap, 10 m higher); thrust is released
	# once the mech is over the target, as a player would
	for entry in [["Klinge", Klinge], ["Falke", Falke], ["Bastion", Bastion]]:
		for mode in ["hold", "expert"]:
			var mech: MechBody = entry[1].new()
			mech.external_input = true
			root.add_child(mech)
			mech.global_position = Vector3(8, 0.1, -327)
			await _ticks(30)
			var aim := Vector3(30, 10, -390) - mech.global_position
			mech.view_yaw = atan2(-aim.x, -aim.z)
			mech.in_move = Vector2(0, 1)
			mech.in_thrust = true
			var left := false
			var result := "timeout"
			for i in 60 * 50:
				await physics_frame
				var p := mech.global_position
				if mode == "expert" and left and mech.state != MechBody.State.LAUNCH:
					mech.in_boost = true
				if p.z < -372.0 and p.y > 10.0:
					mech.in_thrust = false
					mech.in_boost = false
					mech.in_move = Vector2.ZERO
				if not mech.is_on_floor():
					left = true
				elif left:
					result = "arrives" if p.y > 8.0 and p.z < -364.0 else "lands at y=%.0f z=%.0f" % [p.y, p.z]
					break
				if p.y < -40.0:
					result = "falls"
					break
			print("CHECK m3 bridge1_to_bridge2 %s %s -> %s" % [entry[0], mode, result])
			mech.queue_free()
			await _ticks(2)
	quit()
