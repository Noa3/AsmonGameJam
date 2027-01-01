extends SceneTree
## Headless tests for the Foundry Colossus:  godot --headless --path game -s tests/run_colossus_tests.gd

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
	var boss := FoundryColossus.new()
	boss.cinematic_scale = 0.05
	boss.auto_start = false
	boss.mark_seen = false
	boss.honor_save = false
	boss.use_model = false   # these tests count the placeholder weak points
	boss.offer_reward = false
	root.add_child(boss)
	boss.global_position = Vector3(0, 0.1, -25)
	await _ticks(5)
	_check(is_equal_approx(boss.height_m, 12.0), "Colossus is 12 m tall")
	_check(boss.weak_points.size() == 4 and boss.remaining_weak_points() == 4, "2 pipes and 2 knees as weak points")
	boss.begin_entrance()
	await _wait(2.5)
	boss._set_state(BossBase.State.CHASE)
	boss._cooldown = 99.0

	# --- weak point damage
	var far := Vector3(60, 0, 60)
	boss.ap = float(boss.max_ap)
	boss.take_damage(100.0, far)
	_check(is_equal_approx(float(boss.max_ap) - boss.ap, 100.0), "normal hit does normal damage")
	boss.ap = float(boss.max_ap)
	var knee: Node3D = boss.weak_points[0]["node"]
	var near := knee.global_position + Vector3(0, -2.5, -2.0)
	boss.take_damage(100.0, near)
	_check(is_equal_approx(float(boss.max_ap) - boss.ap, 200.0), "hit near a weak point does double damage")
	# --- burst
	var broken: Array = []
	boss.weak_point_broken.connect(func(k): broken.append(k))
	for i in 3:
		boss.take_damage(100.0, near)
	_check(broken == [&"knee"], "weak point bursts when worn down (%s)" % [broken])
	_check(boss.state == BossBase.State.STAGGER and boss.remaining_weak_points() == 3, "burst staggers the boss")
	var sp := boss._speed_mult()
	_check(sp < 1.0, "broken knee slows the Colossus (%.2f)" % sp)
	boss.ap = float(boss.max_ap)
	var before := boss.ap
	var probe := knee.global_position + Vector3(5.0, -2.5, -2.0)
	boss.take_damage(50.0, probe)
	_check(is_equal_approx(before - boss.ap, 50.0 * boss.recover_bonus), "broken weak point no longer gives the bonus")

	# --- tells
	var tf := {}
	var gaps: Array[int] = []
	boss.tell_started.connect(func(id, _l, _d): tf[id] = Engine.get_physics_frames())
	boss.attack_started.connect(func(id): gaps.append(Engine.get_physics_frames() - int(tf.get(id, 0))))
	var total := 0
	for ph in [1, 2]:
		boss.phase = ph
		for dd in boss._attack_defs(ph):
			total += 1
			boss._set_state(BossBase.State.CHASE)
			boss._cooldown = 99.0
			mech.ap = mech.max_ap
			mech.global_position = Vector3(0, 0.1, boss.global_position.z + 10.0)
			await _ticks(3)
			boss.start_attack(dd["id"])
			var n := 0
			while boss.state != BossBase.State.RECOVER and n < 400:
				await _ticks(1)
				n += 1
			boss.global_position = Vector3(0, 0.1, -25)
			boss.velocity = Vector3.ZERO
	var mn := 9999
	for g in gaps:
		mn = mini(mn, g)
	_check(gaps.size() == total and mn >= int(0.6 * Engine.physics_ticks_per_second) - 1, "all %d attacks keep their tell (min %d frames)" % [total, mn])
	_check(boss._attack_defs(2).size() > boss._attack_defs(1).size(), "phase 2 adds attacks")

	# --- phase change restores weak points, exactly once
	boss._set_state(BossBase.State.CHASE)
	boss._cooldown = 99.0
	boss.phase = 1
	var changes: Array[int] = []
	boss.phase_changed.connect(func(p): changes.append(p))
	boss.ap = float(boss.max_ap) * 0.6 + 10.0
	boss.take_damage(200.0, far)
	_check(boss.phase == 2 and changes == [2], "phase 2 at 60 % AP, once")
	_check(boss.remaining_weak_points() == 4, "weak points are rebuilt for phase 2")
	await _wait(2.5)
	boss._set_state(BossBase.State.CHASE)
	boss._cooldown = 99.0

	# --- finisher
	var dead := [0]
	boss.defeated.connect(func(_id): dead[0] += 1)
	boss.ap = 20.0
	_check(boss.take_damage(500.0, far) and boss.state == BossBase.State.DYING, "lethal hit starts the finisher")
	await _wait(3.5)
	_check(boss.state == BossBase.State.DEAD and dead[0] == 1 and is_equal_approx(Engine.time_scale, 1.0), "defeated once, time normal")
	print("--- %d failure(s)" % failures)
	quit(1 if failures > 0 else 0)
