extends SceneTree
## Headless tests for the Mission 3 finale:  godot --headless --path game -s tests/run_finale_tests.gd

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

func _wait(sec: float) -> void:
	await create_timer(sec, true, false, true).timeout

func _run() -> void:
	var f := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(400, 2, 400)
	col.shape = box
	f.add_child(col)
	f.position.y = -1.0
	root.add_child(f)
	var mech := Klinge.new()
	mech.external_input = true
	root.add_child(mech)
	mech.global_position = Vector3(0, 0.1, 0)

	# --- the three fights feel different
	var claw := CrimsonClaw.new()
	var rap := BlueRapier.new()
	var core := AetherCore.new()
	var ids := func(b: BossBase) -> Array:
		return b._attack_defs(1).map(func(d): return d["id"])
	_check(ids.call(claw) != ids.call(rap) and ids.call(rap) != ids.call(core), "attack sets differ between Claw, Rapier and Core")
	_check(claw.move_speed > IronPaladin.new().move_speed and rap.move_speed > claw.move_speed, "Rapier is faster than Claw, Claw faster than the Paladin")
	_check(core.move_speed == 0.0, "the core does not move")
	for b: BossBase in [claw, rap, core]:
		for d in b._attack_defs(1):
			_check(float(d["tell"]) >= BossBase.TELL_TIME, "%s / %s tell >= 0.6 s" % [b.boss_name, d["id"]])
	claw.free()
	rap.free()
	core.free()

	# --- riposte stance
	var r := BlueRapier.new()
	r.cinematic_scale = 0.05
	r.auto_start = false
	r.mark_seen = false
	r.honor_save = false
	root.add_child(r)
	r.global_position = Vector3(0, 0.1, -12)
	await _ticks(5)
	r._set_state(BossBase.State.CHASE)
	r._cooldown = 99.0
	r.phase = 1
	r.start_attack(&"riposte_stance")
	var tn := 0
	while r.state != BossBase.State.ATTACK and tn < 200:
		await _ticks(1)
		tn += 1
	var ap0 := r.ap
	var pap := mech.ap
	var cnt := [0]
	r.countered.connect(func(): cnt[0] += 1)
	var killed := r.take_damage(300.0, mech.global_position)
	_check(r.ap == ap0 and not killed, "hits during the riposte stance are refused")
	_check(cnt[0] == 1 and mech.ap < pap, "and punished with a counter (%.0f AP)" % (pap - mech.ap))
	tn = 0
	while r.state != BossBase.State.CHASE and tn < 300:
		await _ticks(1)
		tn += 1
	r._set_state(BossBase.State.CHASE)
	r.take_damage(100.0, mech.global_position)
	_check(r.ap < ap0, "after the stance the Rapier can be hurt again")
	r.queue_free()
	await _ticks(2)

	# --- whole encounter
	var enc := FinaleEncounter.new()
	enc.cinematic_scale = 0.05
	enc.honor_save = false
	enc.mark_seen = false
	enc.offer_reward = false
	root.add_child(enc)
	var stages: Array[int] = []
	var done := [0]
	enc.stage_changed.connect(func(s): stages.append(s))
	enc.finished.connect(func(): done[0] += 1)
	enc.start(Vector3.ZERO)
	await _wait(3.5)
	_check(enc.claw.state != BossBase.State.ENTRANCE and enc.rapier.state != BossBase.State.ENTRANCE, "both duelists are in the fight")
	for b: BossBase in [enc.claw, enc.rapier]:
		b._cooldown = 99.0
	enc.claw.ap = 10.0
	var t0 := Time.get_ticks_msec()
	enc.claw.take_damage(500.0, mech.global_position)
	_check(enc.rapier.enraged and not enc.claw.enraged and stages == [1, 2], "first fall enrages the survivor (%s)" % [stages])
	_check(enc.claw.finisher_short and not enc.rapier.finisher_short, "first death is short, the last duelist gets the full finisher")
	await _wait(1.8)
	_check(enc.claw.state == BossBase.State.DEAD, "short death ends quickly")
	_check(enc.core == null, "the core waits for the second duelist")
	enc.rapier._set_state(BossBase.State.CHASE)
	enc.rapier._cooldown = 99.0
	enc.rapier.ap = 10.0
	enc.rapier.take_damage(500.0, mech.global_position)
	await _wait(6.0)
	_check(enc.rapier.state == BossBase.State.DEAD and enc.core != null and stages == [1, 2, 3], "second fall brings the core (%s)" % [stages])
	enc.core._set_state(BossBase.State.CHASE)
	enc.core._cooldown = 99.0
	enc.core.ap = 10.0
	enc.core.take_damage(500.0, mech.global_position)
	await _wait(5.0)
	_check(enc.core.state == BossBase.State.DEAD and done[0] == 1, "core defeat finishes the encounter once")
	_check(is_equal_approx(Engine.time_scale, 1.0), "time scale normal at the end")
	print("--- %d failure(s)" % failures)
	quit(1 if failures > 0 else 0)
