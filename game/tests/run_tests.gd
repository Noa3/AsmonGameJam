extends SceneTree
## Headless tests:  godot --headless --path game -s tests/run_tests.gd
## Exit code 0 = all pass.

var failures := 0

func _initialize() -> void:
	MechInput.ensure_actions()
	_run.call_deferred()

func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1

func _world(mech: MechBody) -> void:
	var floor_body := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(2000, 2, 2000)
	col.shape = box
	floor_body.add_child(col)
	floor_body.position.y = -1.0
	root.add_child(floor_body)
	mech.external_input = true
	root.add_child(mech)
	mech.global_position = Vector3(0, 0.1, 0)

func _ticks(n: int) -> void:
	for i in n:
		await physics_frame

func _run() -> void:
	# --- state order BOOST -> GLIDE -> HOVER -> LAND (and launch first)
	var m := Klinge.new()
	_world(m)
	var seen: Array[int] = []
	m.state_changed.connect(func(_o, n): seen.append(n))
	await _ticks(10)
	_check(m.state == MechBody.State.GROUND, "starts on GROUND")
	m.in_thrust = true
	await _ticks(5)
	_check(m.state == MechBody.State.LAUNCH, "thrust press -> LAUNCH")
	await _ticks(25)   # 0.5 s, still held -> still launching or already gliding
	m.in_boost = true
	m.in_move = Vector2(0, 1)
	await _ticks(10)
	_check(m.state == MechBody.State.BOOST, "sprint in air -> BOOST")
	m.in_boost = false
	await _ticks(5)
	_check(m.state == MechBody.State.GLIDE, "release boost, thrust held -> GLIDE")
	m.in_thrust = false
	m.in_move = Vector2.ZERO
	await _ticks(5)
	_check(m.state == MechBody.State.HOVER, "release all -> HOVER")
	await _ticks(400)   # 8 s, slow descent
	_check(seen.has(MechBody.State.LAND) or m.state == MechBody.State.GROUND, "HOVER -> LAND happened")
	await _ticks(20)
	_check(m.state == MechBody.State.GROUND, "LAND -> GROUND")
	var order_ok := true
	var want := [MechBody.State.LAUNCH, MechBody.State.BOOST, MechBody.State.GLIDE, MechBody.State.HOVER, MechBody.State.LAND, MechBody.State.GROUND]
	# seen may contain GLIDE between LAUNCH and BOOST; check subsequence
	var idx := 0
	for s in seen:
		if idx < want.size() and s == want[idx]:
			idx += 1
	order_ok = idx == want.size()
	_check(order_ok, "transition order LAUNCH,BOOST,GLIDE,HOVER,LAND,GROUND (saw %s)" % [seen])
	m.queue_free()

	# --- thrust depletes and regens
	var k := Klinge.new()
	_world(k)
	await _ticks(5)
	var start := k.thrust
	k.in_thrust = true
	await _ticks(30)
	_check(k.thrust < start, "THRUST depletes while launching (%.1f -> %.1f)" % [start, k.thrust])
	k.in_thrust = false
	await _ticks(600)
	_check(k.thrust > 99.0 and k.state == MechBody.State.GROUND, "THRUST regens on ground (%.1f)" % k.thrust)
	k.queue_free()

	# --- boost top speeds per class (GDD 6.2)
	for pair in [[Klinge, 40.0], [Falke, 28.0], [Bastion, 18.0]]:
		var b: MechBody = pair[0].new()
		_world(b)
		b.max_thrust = 10000.0
		b.thrust = 10000.0
		await _ticks(3)
		b.in_thrust = true
		await _ticks(10)
		b.in_boost = true
		b.in_move = Vector2(0, 1)
		await _ticks(200)
		var sp := Vector2(b.velocity.x, b.velocity.z).length()
		_check(absf(sp - pair[1]) < 0.5, "%s boost top speed %.1f m/s (want %.0f)" % [b.mech_name, sp, pair[1]])
		b.queue_free()

	print("FAILURES: %d" % failures)
	quit(1 if failures > 0 else 0)
