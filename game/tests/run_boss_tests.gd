extends SceneTree
## Headless tests for the boss framework:
##   godot --headless --path game -s tests/run_boss_tests.gd
## Exit code 0 = all pass.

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

func _floor() -> StaticBody3D:
	var f := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(400, 2, 400)
	col.shape = box
	f.add_child(col)
	f.position.y = -1.0
	root.add_child(f)
	return f

func _run() -> void:
	await _test_time_scale()
	await _test_cinematic_camera()
	var st := root.get_node_or_null("Settings")
	if st != null:
		var old: bool = st.motion_comfort
		st.motion_comfort = true
		_check(CinematicCamera.comfort_scale(self) < 1.0, "motion comfort lowers boss camera shake")
		st.motion_comfort = false
		_check(is_equal_approx(CinematicCamera.comfort_scale(self), 1.0), "normal shake without comfort")
		st.motion_comfort = old
	await _test_boss()
	print("--- %d failure(s)" % failures)
	quit(1 if failures > 0 else 0)

# ------------------------------------------------------------------ TimeScaleFX
func _test_time_scale() -> void:
	var fx := TimeScaleFX.new()
	root.add_child(fx)
	fx.set_process(false)
	fx.clock_override = 10.0
	fx.add_effect(0.05, 1.0, 0.5)
	_check(is_equal_approx(Engine.time_scale, 0.05), "dip sets the time scale (%.2f)" % Engine.time_scale)
	fx.clock_override = 10.9
	_check(is_equal_approx(fx.evaluate(), 0.05), "dip holds for its real duration")
	fx.clock_override = 11.25
	var mid := fx.evaluate()
	_check(mid > 0.05 and mid < 1.0, "dip ramps back (%.2f)" % mid)
	fx.add_effect(0.3, 0.2, 0.1)
	_check(fx.evaluate() <= 0.3 + 0.001, "effects stack, the slowest wins")
	fx.clock_override = 13.0
	_check(is_equal_approx(fx.evaluate(), 1.0) and is_equal_approx(Engine.time_scale, 1.0) and fx.active_count() == 0,
			"time scale returns to exactly 1.0 and effects are gone")
	fx.add_effect(0.0, 1.0, 0.1)
	_check(Engine.time_scale >= 0.02, "scale is clamped, the game never freezes")
	fx.clear()
	_check(is_equal_approx(Engine.time_scale, 1.0), "clear() restores normal speed")
	fx.queue_free()

# ------------------------------------------------------------------ CinematicCamera
func _test_cinematic_camera() -> void:
	var floor_body := _floor()
	var mech := Klinge.new()
	root.add_child(mech)
	mech.global_position = Vector3(0, 0.1, 0)
	var gameplay_cam := Camera3D.new()
	root.add_child(gameplay_cam)
	gameplay_cam.global_position = Vector3(0, 5, 10)
	gameplay_cam.make_current()
	var cam := CinematicCamera.new()
	root.add_child(cam)
	cam.manual_clock = true
	cam.blend_in = 0.2
	cam.blend_out = 0.2
	var done: Array = []
	var shots_seen: Array[int] = []
	cam.finished.connect(func(s): done.append(s))
	cam.shot_changed.connect(func(i): shots_seen.append(i))
	var shots: Array[Dictionary] = [
		CinematicCamera.shot_push_in(Vector3(0, 2, 20), Vector3(0, 2, 10), Vector3(0, 3, 0), 1.0),
		CinematicCamera.shot_orbit(Vector3(0, 3, 0), 12.0, 2.0, 0.0, 90.0, 1.0),
	]
	cam.play(shots, {"skippable": false, "title": "TEST"})
	_check(cam.playing and root.get_viewport().get_camera_3d() != gameplay_cam, "cinematic camera takes over the view")
	_check(mech.external_input, "player input is locked during the cinematic")
	for i in 5:
		cam.advance(0.1)
	cam.skip()
	_check(cam.playing, "a non-skippable cinematic ignores skip()")
	for i in 4:
		cam.advance(0.1)   # now 0.9 s: inside shot 0
	cam.advance(0.3)        # shot 0 ends -> shot 1
	_check(shots_seen == [0, 1], "shots play in order (%s)" % [shots_seen])
	var orbit_pos := cam._cam.global_position
	var d := Vector2(orbit_pos.x, orbit_pos.z).length()
	cam.advance(0.2)
	orbit_pos = cam._cam.global_position
	d = Vector2(orbit_pos.x, orbit_pos.z).length()
	_check(absf(d - 12.0) < 1.5, "orbit keeps its radius around the centre (%.1f)" % d)
	for i in 14:
		cam.advance(0.1)
	_check(not cam.playing and done.size() == 1 and done[0] == false, "finished fires once, not skipped")
	_check(root.get_viewport().get_camera_3d() == gameplay_cam, "gameplay camera is current again")
	_check(not mech.external_input, "player input is unlocked after the cinematic")
	# skippable and skip delay
	cam.play(shots, {"skippable": true, "skip_after": 0.5})
	cam.advance(0.1)
	cam.skip() if cam.can_skip_now() else null
	_check(cam.playing and not cam.can_skip_now(), "skip only works after the skip delay")
	cam.advance(0.5)
	_check(cam.can_skip_now(), "skip becomes available")
	cam.skip()
	for i in 6:
		cam.advance(0.1)
	_check(not cam.playing and done.size() == 2 and done[1] == true, "skipping finishes early with skipped = true")
	_check(not mech.external_input, "input unlocked after a skip too")
	mech.queue_free()
	cam.queue_free()
	gameplay_cam.queue_free()
	floor_body.queue_free()
	await _ticks(2)

# ------------------------------------------------------------------ boss
func _test_boss() -> void:
	var floor_body := _floor()
	var mech := Klinge.new()
	root.add_child(mech)
	mech.global_position = Vector3(0, 0.1, 0)
	var boss := IronPaladin.new()
	boss.cinematic_scale = 0.05
	boss.auto_start = false
	boss.mark_seen = false
	boss.honor_save = false
	boss.offer_reward = false
	root.add_child(boss)
	boss.global_position = Vector3(0, 0.1, -16)
	boss.rng.seed = 7
	await _ticks(5)
	_check(boss.is_in_group(&"enemy") and boss.is_in_group(&"boss"), "boss is an enemy so MechCombat can hit it")
	_check(is_equal_approx(boss.height_m, 6.0) and boss.max_ap > 0, "Iron Paladin is 6 m tall")
	_check(boss.state == BossBase.State.DORMANT, "boss waits dormant before the entrance")
	var ap0 := boss.ap
	_check(not boss.take_damage(500.0) and boss.ap == ap0, "dormant boss takes no damage")

	# --- entrance
	var entrance_events := [0, 0]
	boss.entrance_started.connect(func(): entrance_events[0] += 1)
	boss.entrance_finished.connect(func(): entrance_events[1] += 1)
	boss.begin_entrance()
	boss.begin_entrance()
	_check(boss.state == BossBase.State.ENTRANCE, "entrance starts")
	_check(mech.external_input, "player is locked during the entrance")
	await _wait(2.5)
	_check(boss.state != BossBase.State.ENTRANCE and boss.state != BossBase.State.DORMANT, "entrance ends in the fight (state %s)" % BossBase.State.keys()[boss.state])
	_check(entrance_events == [1, 1], "entrance signals fire exactly once (%s)" % [entrance_events])
	_check(not mech.external_input, "player control is back after the entrance")
	_check(is_equal_approx(Engine.time_scale, 1.0), "time scale normal after the entrance")

	# --- shield and damage
	mech.external_input = true
	boss._set_state(BossBase.State.CHASE)
	boss._cooldown = 99.0
	boss.ap = float(boss.max_ap)
	var ap_before := boss.ap
	boss.take_damage(100.0)
	_check(is_equal_approx(ap_before - boss.ap, 100.0 * IronPaladin.SHIELD_DAMAGE_MULT), "phase 1 shield absorbs part of the damage (%.0f)" % (ap_before - boss.ap))

	# --- tells never skip, both phases reachable
	var tell_frames := {}
	var gaps: Array[int] = []
	boss.tell_started.connect(func(id, _limb, _dur): tell_frames[id] = Engine.get_physics_frames())
	boss.attack_started.connect(func(id): gaps.append(Engine.get_physics_frames() - int(tell_frames.get(id, 0))))
	var all_ids: Array[StringName] = []
	for ph in [1, 2]:
		for dd in boss._attack_defs(ph):
			all_ids.append(dd["id"])
	boss.phase = 1
	var seen_danger := false
	var hurt := 0.0
	for ph in [1, 2]:
		boss.phase = ph
		boss.shield_up = ph == 1
		for dd in boss._attack_defs(ph):
			boss.ap = float(boss.max_ap)
			boss._set_state(BossBase.State.CHASE)
			mech.ap = mech.max_ap
			mech.global_position = Vector3(0, 0.1, boss.global_position.z + 6.0)
			boss._cooldown = 99.0   # no random attacks, only the one we start
			await _ticks(3)
			_check(boss.start_attack(dd["id"]), "phase %d: %s starts" % [ph, dd["id"]])
			await _ticks(10)
			seen_danger = seen_danger or boss._danger.visible
			var tmax := 0
			while boss.state == BossBase.State.TELL and tmax < 200:
				await _ticks(1)
				tmax += 1
			_check(not boss._danger.visible, "danger zone hides once %s strikes" % dd["id"])
			var sw := 0
			while boss.state == BossBase.State.ATTACK and sw < 200:
				await _ticks(1)
				sw += 1
			hurt += mech.max_ap - mech.ap
			var rw := 0
			while boss.state == BossBase.State.RECOVER and rw < 300:
				await _ticks(1)
				rw += 1
			boss.global_position = Vector3(0, 0.1, -16)
			boss.velocity = Vector3.ZERO
	_check(seen_danger, "danger zone is visible during the tell")
	var min_gap := 9999
	for g in gaps:
		min_gap = mini(min_gap, g)
	_check(gaps.size() == all_ids.size() and min_gap >= int(0.6 * Engine.physics_ticks_per_second) - 1, "every attack waited >= 0.6 s after its tell (%d attacks, min %d frames)" % [gaps.size(), min_gap])
	_check(hurt > 0.0, "attacks can hurt the player (%.0f AP lost)" % hurt)

	# --- aerial advantage: ground-only attacks miss a flying player
	boss.phase = 2
	boss.global_position = Vector3(0, 0.1, -16)
	mech.global_position = Vector3(0, 0.0, -10)
	await _ticks(3)
	var stomp: Dictionary = {}
	for dd in boss._attack_defs(2):
		if dd["id"] == &"stomp":
			stomp = dd
	_check(boss._in_shape(stomp), "stomp hits a grounded player")
	mech.global_position = Vector3(0, 14.0, -10)
	mech.velocity = Vector3.ZERO
	_check(not boss._in_shape(stomp), "stomp misses a player in the air (aerial advantage)")

	# --- parry interface
	boss.phase = 1
	boss.shield_up = true
	boss._set_state(BossBase.State.CHASE)
	boss._cooldown = 99.0
	mech.global_position = Vector3(0, 0.1, -9.0)
	await _ticks(2)
	_check(not boss.notify_parried(), "parry with nothing to parry does nothing")
	boss.start_attack(&"slash")
	await _ticks(10)
	var parried := [0]
	boss.parried.connect(func(): parried[0] += 1)
	_check(boss.notify_parried() and boss.state == BossBase.State.STAGGER and parried[0] == 1, "parry during a tell staggers the boss")
	await _wait(0.6)
	TimeScaleFX.instance(root.get_tree()).clear()
	boss.ap = float(boss.max_ap)
	await _ticks(5)

	# --- phase change fires exactly once
	boss._set_state(BossBase.State.CHASE)
	boss.phase = 1
	boss.phase_changes = 0
	boss.shield_up = true
	var changes: Array[int] = []
	boss.phase_changed.connect(func(p): changes.append(p))
	boss.ap = float(boss.max_ap) * 0.5 + 20.0
	boss.take_damage(500.0)
	_check(boss.state == BossBase.State.PHASE_CHANGE and boss.phase == 2, "crossing 50 % AP starts the phase change")
	_check(is_equal_approx(boss.ap, float(boss.max_ap) * 0.5), "damage stops exactly at the threshold (%.0f)" % boss.ap)
	_check(not boss.shield_up, "shield is gone in phase 2")
	_check(Engine.time_scale < 0.2, "phase change dips time (%.2f)" % Engine.time_scale)
	var ap_pc := boss.ap
	boss.take_damage(300.0)
	_check(boss.ap == ap_pc, "boss is invulnerable during the phase change")
	await _wait(2.2)
	var left_pc := boss.state != BossBase.State.PHASE_CHANGE
	boss._set_state(BossBase.State.CHASE)
	boss._cooldown = 99.0
	_check(left_pc and is_equal_approx(Engine.time_scale, 1.0), "phase change ends, fight and time resume")
	boss.take_damage(80.0)
	_check(changes == [2] and boss.phase_changes == 1, "phase transition fired exactly once (%s)" % [changes])
	_check(is_equal_approx(ap_pc - boss.ap, 80.0), "phase 2 takes full damage")

	# --- finisher
	var defeated := [0]
	boss.defeated.connect(func(id): defeated[0] += 1)
	var rew := [0]
	boss.reward_done.connect(func(_p): rew[0] += 1)
	_check(boss.reward_id == &"iron_paladin", "boss knows its reward id")
	var fin := [0]
	boss.finisher_started.connect(func(): fin[0] += 1)
	mech.external_input = false
	boss.ap = 30.0
	var killed := boss.take_damage(200.0)
	_check(killed and boss.state == BossBase.State.DYING and fin[0] == 1, "lethal hit starts the finisher")
	_check(not boss.is_in_group(&"enemy"), "dying boss is no target any more")
	_check(mech.external_input, "player watches the finisher (input locked)")
	_check(not boss.take_damage(50.0) and fin[0] == 1, "no second finisher")
	await _wait(3.0)
	_check(boss.state == BossBase.State.DEAD and defeated[0] == 1, "boss ends DEAD and defeated fires once")
	_check(rew[0] == 1, "reward_done fires once (no choice screen in tests)")
	_check(not mech.external_input, "player gets control back after the finisher")
	_check(is_equal_approx(Engine.time_scale, 1.0), "time scale normal after the finisher")

	boss.queue_free()
	mech.queue_free()
	floor_body.queue_free()
	await _ticks(2)
