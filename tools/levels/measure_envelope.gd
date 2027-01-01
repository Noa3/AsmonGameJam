extends SceneTree
## Measures how far and high each mech class can travel on one full THRUST bar, on flat ground,
## without any mech parts, plus the height reached with the "Updraft" boss part. Level layouts (docs/LEVEL_LAYOUTS.md) use these numbers for gaps,
## ledges and walls. Run:
##   godot --headless --path game -s "$PWD/tools/levels/measure_envelope.gd"

const LIMIT := 60 * 60   # physics frames, safety stop


func _initialize() -> void:
	MechInput.ensure_actions()
	_run.call_deferred()


func _floor() -> void:
	var body := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(6000, 2, 6000)
	col.shape = box
	body.add_child(col)
	body.position.y = -1.0
	root.add_child(body)


## mode: "glide" (hold thrust), "boost" (launch, then boost), "climb" (launch, then boost + thrust),
## "pulse" (tap thrust again after each launch to gain height)
func _flight(cls: Script, mode: String) -> Dictionary:
	var m: MechBody = cls.new()
	m.external_input = true
	root.add_child(m)
	m.global_position = Vector3(0, 0.1, 0)
	for i in 30:
		await physics_frame
	var start := m.global_position
	var top := 0.0
	var left_ground := false
	var frames := 0
	m.in_move = Vector2(0, 1)
	m.in_thrust = true
	while frames < LIMIT:
		await physics_frame
		frames += 1
		var launching := m.state == MechBody.State.LAUNCH
		match mode:
			"boost":
				if not launching and left_ground:
					m.in_boost = true
					m.in_thrust = false
			"climb":
				if not launching and left_ground:
					m.in_boost = true
			"pulse":
				m.in_thrust = launching or not left_ground or not m.in_thrust
		top = maxf(top, m.global_position.y - start.y)
		if not m.is_on_floor() and m.global_position.y - start.y > 0.5:
			left_ground = true
		elif left_ground and m.is_on_floor():
			break
	var flat := m.global_position - start
	flat.y = 0.0
	var result := {"distance": flat.length(), "height": top,
		"seconds": float(frames) / Engine.physics_ticks_per_second}
	m.queue_free()
	await physics_frame
	return result


func _run() -> void:
	_floor()
	print("physics ticks per second: ", Engine.physics_ticks_per_second)
	for entry in [["Klinge", Klinge], ["Falke", Falke], ["Bastion", Bastion]]:
		for mode in ["glide", "boost", "climb", "pulse"]:
			var r: Dictionary = await _flight(entry[1], mode)
			print("ENVELOPE %s %s distance=%.0f height=%.1f seconds=%.1f"
				% [entry[0], mode, r.distance, r.height, r.seconds])
	# Updraft boss part: tapping thrust for 60 s, without ever landing
	var save := root.get_node("SaveSystem")
	save.save_path = "user://measure_envelope.json"
	save.reset()
	save.data["equipped"] = {"updraft": "boss_updraft_leg"}
	print("ENVELOPE updraft active: ", BossAbilities.active(&"updraft"))
	for entry in [["Klinge", Klinge], ["Falke", Falke], ["Bastion", Bastion]]:
		var r: Dictionary = await _flight(entry[1], "pulse")
		print("ENVELOPE %s updraft-pulse height=%.0f seconds=%.0f" % [entry[0], r.height, r.seconds])
	quit()
