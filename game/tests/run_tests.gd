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

	# --- combat: combo chain L,L,R,M completes at 30 FPS without hanging (Task 2.1)
	var cm := Klinge.new()
	_world(cm)
	var combat := MechCombat.new()
	combat.body = cm
	combat.external_input = true
	cm.add_child(combat)
	await _ticks(10)
	var started: Array = []
	combat.attack_started.connect(func(k, _a, step): started.append([k, step]))
	var dt := 1.0 / 30.0
	var seq := [MechCombat.Kind.LIGHT, MechCombat.Kind.LIGHT, MechCombat.Kind.HEAVY, MechCombat.Kind.SPECIAL]
	var si := 0
	combat.press(seq[si])
	si += 1
	for i in 150:
		combat.tick(dt)
		if si < seq.size() and started.size() == si and combat.attack != MechCombat.Kind.NONE and combat.attack_time >= 0.05:
			combat.press(seq[si])   # buffered while attacking
			si += 1
	_check(started.size() == 4, "combo L,L,R,M: 4 attacks started (%d)" % started.size())
	_check(started.size() == 4 and started[3][1] == 4, "combo step counts up to 4")
	_check(not combat.is_attacking(), "combat returns to idle, no hang")
	for i in 30:
		combat.tick(dt)
	_check(combat.combo_step == 0, "combo resets after chain window")
	# heavy cannot cancel into itself
	started.clear()
	combat.press(MechCombat.Kind.HEAVY)
	for i in 5:
		combat.tick(dt)
	combat.press(MechCombat.Kind.HEAVY)
	for i in 60:
		combat.tick(dt)
	_check(started.size() == 1, "heavy does not chain into heavy (%d starts)" % started.size())

	# --- hit + kill + feedback layers in the same physics frame (Task 2.3)
	var hf := root.get_node("HitFeedback")
	var gs := root.get_node("GameState")
	var mob := MobSoldier.new()
	mob.passive = true
	root.add_child(mob)
	mob.global_position = cm.global_position + Vector3(0, 0, -2.0)
	cm.rotation.y = 0.0
	mob.set_physics_process(false)
	var ko0: int = gs.ko_count
	var hits0: int = hf.visual_count
	combat.press(MechCombat.Kind.HEAVY)
	for i in 30:
		combat.tick(dt)
	_check(mob.ap < 50, "heavy hit damaged the mob (AP %d)" % mob.ap)
	_check(hf.visual_count == hits0 + 1 and hf.camera_count == hf.visual_count and hf.audio_count == hf.visual_count,
			"one hit fired visual + camera + audio layers")
	_check(hf.last_frame_visual == hf.last_frame_camera and hf.last_frame_camera == hf.last_frame_audio,
			"all three feedback layers fired in the same frame")
	for i in 3:
		combat.press(MechCombat.Kind.LIGHT)
		for j in 20:
			combat.tick(dt)
	_check(mob.state == MobSoldier.State.DEAD and gs.ko_count == ko0 + 1, "mob died, K.O. counter +1")
	cm.queue_free()

	# --- part damage and repair gel
	var pm := Falke.new()
	_world(pm)
	await _ticks(3)
	var pp: MechParts = pm.parts
	_check(pp.condition(MechPartData.SlotType.L_ARM) == MechParts.Condition.INTACT, "part starts INTACT")
	pp.damage_part(MechPartData.SlotType.L_ARM, 60.0)
	_check(pp.condition(MechPartData.SlotType.L_ARM) == MechParts.Condition.DAMAGED, "part below 50 HP is DAMAGED")
	pp.damage_part(MechPartData.SlotType.L_ARM, 60.0)
	_check(pp.condition(MechPartData.SlotType.L_ARM) == MechParts.Condition.BROKEN, "part at 0 HP is BROKEN")
	_check(pp.attack_mult() < 1.0, "broken arm lowers attack (%.2f)" % pp.attack_mult())
	pp.damage_part(MechPartData.SlotType.L_LEG, 200.0)
	_check(pp.speed_mult() < 1.0, "broken leg lowers speed (%.2f)" % pp.speed_mult())
	pp.start_repair()
	pm.external_input = true
	for i in 100:
		pp.tick(0.02)
	var all_ok := true
	for sl in MechParts.SLOT_COUNT:
		all_ok = all_ok and pp.condition(sl) == MechParts.Condition.INTACT
	_check(pp.gel == 2 and all_ok, "one gel repairs ALL parts (left %d)" % pp.gel)
	pp.damage_part(MechPartData.SlotType.L_ARM, 10.0)
	pp.start_repair()
	pp.damage_part(MechPartData.SlotType.R_ARM, 5.0)
	_check(not pp.repairing and pp.gel == 2, "hit during repair cancels it without using gel")
	for i in 2:
		pp.damage_part(MechPartData.SlotType.TORSO, 20.0)
		pp.start_repair()
		for j in 100:
			pp.tick(0.02)
	_check(pp.gel == 0, "gel is limited (0 left)")
	pp.damage_part(MechPartData.SlotType.HELM, 30.0)
	_check(not pp.start_repair(), "no repair without gel")
	pp.refill_gel()
	_check(pp.gel == pp.max_gel, "checkpoint refills gel")
	pm.queue_free()

	# --- save system
	var ss := root.get_node("SaveSystem")
	ss.save_path = "user://test_save.json"
	DirAccess.remove_absolute(ss.save_path)
	DirAccess.remove_absolute(ss.save_path + ".bak")
	ss.reset()
	_check(ss.is_unlocked(&"m1_valley") and not ss.is_unlocked(&"m2_foundry"), "only mission 1 unlocked at start")
	ss.reach_checkpoint(&"m1_valley", &"before_boss")
	_check(ss.has_save(), "checkpoint autosaves to disk")
	ss.mark_boss_seen(&"iron_paladin")
	ss.data["gel"] = 1
	ss.save_game()
	ss.reset()
	ss.load_game()
	_check(ss.current_checkpoint(&"m1_valley") == &"before_boss" and ss.data["gel"] == 1, "checkpoint and gel survive reload")
	_check(ss.can_skip_boss_entrance(&"iron_paladin"), "boss entrance skippable after first watch")
	ss.complete_mission(&"m1_valley")
	ss.reset()
	ss.load_game()
	_check(ss.is_mission_done(&"m1_valley") and ss.is_unlocked(&"m2_foundry") and ss.data["current_mission"] == "m2_foundry", "finished mission and unlock persist")
	_check(ss.current_checkpoint(&"m1_valley") == &"", "checkpoint cleared after mission done")
	ss.mark_boss_seen(&"foundry_colossus")
	_check(ss.reward_pending(&"foundry_colossus"), "reward pending after boss")
	_check(not ss.choose_reward(&"foundry_colossus", &"boss_spark_shoulder"), "part from another boss is refused")
	_check(ss.choose_reward(&"foundry_colossus", &"boss_ember_arm"), "reward choice accepted")
	_check(not ss.choose_reward(&"foundry_colossus", &"boss_boiler_torso"), "choice is final")
	_check(ss.is_ability_active(&"ember_edge"), "ability active while part equipped")
	ss.unequip_slot(MechPartData.SlotType.R_ARM)
	_check(not ss.is_ability_active(&"ember_edge") and ss.owns_part(&"boss_ember_arm"), "ability off when unequipped, part stays owned")
	ss.equip(&"boss_ember_arm")
	ss.reset()
	ss.load_game()
	_check(ss.is_ability_active(&"ember_edge") and not ss.is_ability_active(&"boiler_pressure") and not ss.reward_pending(&"foundry_colossus"), "reward and equip state persist")
	ss.save_game()   # .bak now holds the state above; the next line corrupts the main file
	var bad := FileAccess.open(ss.save_path, FileAccess.WRITE)
	bad.store_string("{broken")
	bad.close()
	_check(ss.load_game() and ss.is_ability_active(&"ember_edge") and ss.is_mission_done(&"m1_valley"), "corrupt save falls back to the backup copy")
	DirAccess.remove_absolute(ss.save_path)
	DirAccess.remove_absolute(ss.save_path + ".bak")
	ss.save_path = "user://save.json"
	ss.reset()

	# --- Klinge parry (Task 2.4): 0.20 s window at 30, 50 and 120 FPS
	for fps in [30, 50, 120]:
		var dtp: float = 1.0 / float(fps)
		for hit_at in [0.15, 0.30]:
			var kp := Klinge.new()
			_world(kp)
			await _ticks(2)
			var kc := MechCombat.new()
			kc.body = kp
			kc.external_input = true
			kp.add_child(kc)
			var ap0 := kp.ap
			kp.on_special()
			var elapsed := 0.0
			while elapsed < hit_at:
				kp.tick_parry(dtp)
				elapsed += dtp
			kp.take_damage(50.0, Vector3(0, 0, -3))
			if hit_at < 0.2:
				_check(kp.ap == ap0 and kp.recovery_timer == 0.0, "parry success at %.2fs with %d FPS" % [hit_at, fps])
			else:
				_check(kp.ap < ap0 and kp.recovery_timer > 0.0 and kp.action_locked, "parry missed at %.2fs with %d FPS (recovery 0.5 s)" % [hit_at, fps])
			kp.queue_free()
	# parry success queues a x2 riposte
	var kr := Klinge.new()
	_world(kr)
	await _ticks(2)
	var krc := MechCombat.new()
	krc.body = kr
	krc.external_input = true
	kr.add_child(krc)
	var rip := MobSoldier.new()
	rip.passive = true
	root.add_child(rip)
	rip.global_position = kr.global_position + Vector3(0, 0, -2.0)
	rip.set_physics_process(false)
	kr.on_special()
	kr.take_damage(10.0, rip.global_position)
	for i in 20:
		krc.tick(0.02)
	# a normal light hit does 26 (mob keeps 24 AP); the x2 riposte does 52 and kills the 50 AP mob
	_check(rip.ap == 0, "riposte hits for double damage (AP %d)" % rip.ap)
	# the parry started a real-time slow-down; clear it so later tests run at normal speed
	var tsfx := root.get_node_or_null("TimeScaleFX")
	if tsfx != null:
		tsfx.free()
	Engine.time_scale = 1.0
	kr.queue_free()

	# --- Falke hook (Task 2.5)
	var fk := Falke.new()
	_world(fk)
	await _ticks(3)
	var mob_near := MobSoldier.new()
	mob_near.passive = true
	root.add_child(mob_near)
	mob_near.global_position = fk.global_position + Vector3(0, 0, -3.0)
	await _ticks(2)
	var d0 := fk.global_position.distance_to(mob_near.global_position)
	var kind := fk.fire_hook(Vector3(0, 0.3, -1).normalized() if false else (mob_near.global_position + Vector3.UP - (fk.global_position + Vector3.UP * fk.height_m * 0.7)))
	_check(kind == &"enemy_pull", "hook on enemy < 4 m pulls the enemy (%s)" % kind)
	await _ticks(10)
	_check(fk.global_position.distance_to(mob_near.global_position) < d0, "pulled enemy moved toward Falke")
	mob_near.queue_free()
	var mob_far := MobSoldier.new()
	mob_far.passive = true
	root.add_child(mob_far)
	mob_far.global_position = fk.global_position + Vector3(0, 0, -20.0)
	mob_far.set_physics_process(false)
	await _ticks(2)
	var aim := (mob_far.global_position + Vector3.UP - (fk.global_position + Vector3.UP * fk.height_m * 0.7))
	kind = fk.fire_hook(aim)
	_check(kind == &"enemy_zip", "hook on enemy >= 4 m zips Falke to the enemy (%s)" % kind)
	await _ticks(60)
	_check(fk.global_position.distance_to(mob_far.global_position) < 8.0, "Falke arrived at the far enemy")
	mob_far.queue_free()
	await _ticks(60)
	kind = fk.fire_hook(Vector3(0.3, -0.5, -1.0))
	_check(kind == &"terrain" and fk.zipping, "hook on terrain zips to the contact point")
	await _ticks(80)
	_check(not fk.zipping, "zip ends")
	_check(fk.fire_hook(Vector3.UP) == &"miss", "hook into the sky misses")
	fk.queue_free()

	# --- Bastion shield + heavy (Task 2.6)
	var bt := Bastion.new()
	_world(bt)
	await _ticks(2)
	var bc := MechCombat.new()
	bc.body = bt
	bc.external_input = true
	bt.add_child(bc)
	var ap_b := bt.ap
	bt.take_damage(100.0)
	var unshielded := ap_b - bt.ap
	bt.ap = ap_b
	bt.set_shield(true)
	bt.take_damage(100.0)
	var shielded := ap_b - bt.ap
	_check(absf(shielded - unshielded * 0.3) < 0.01, "shield takes -70%% damage (%.0f vs %.0f)" % [shielded, unshielded])
	_check(bt.speed_scale == 0.5 and not bt.can_glide, "shield: -50%% speed, no glide")
	bt.set_shield(false)
	_check(bt.speed_scale == 1.0 and bt.can_glide, "shield down restores speed and glide")
	var sm := MobSoldier.new()
	sm.passive = true
	sm.has_shield = true
	root.add_child(sm)
	sm.global_position = bt.global_position + Vector3(0, 0, -3.0)
	sm.set_physics_process(false)
	bc.press(MechCombat.Kind.HEAVY)
	for i in 30:
		bc.tick(0.02)
	_check(not sm.has_shield, "heavy attack removes the enemy shield flag")
	bt.queue_free()

	# --- trail decals: fixed pool, oldest reused (performance with hundreds of hits)
	var td := TrailDecals.instance(self)
	await _ticks(2)
	td.clock_override = 100.0
	for i in 500:
		TrailDecals.place(self, TrailDecals.Kind.FOOTPRINT, Vector3(i * 0.1, 0, 0))
	_check(td.pool_size() == TrailDecals.MAX_DECALS and td.active_count() == TrailDecals.MAX_DECALS, "500 marks fit the fixed pool of %d" % TrailDecals.MAX_DECALS)
	td.clock_override = 100.0 + TrailDecals.LIFETIME + 1.0
	td._process(0.0)
	_check(td.active_count() == 0, "marks fade out after their lifetime")
	var tk := Klinge.new()
	_world(tk)
	tk.global_position = Vector3(600, 0.1, 600)   # away from mobs left by earlier tests
	await _ticks(3)
	var before := td.placed_total
	td.clock_override = -1.0
	tk.external_input = true
	tk.in_move = Vector2(0, 1)
	await _ticks(120)
	_check(td.placed_total > before, "running leaves footprints (%d new)" % (td.placed_total - before))
	tk.queue_free()

	# --- boss-part abilities (docs/BOSS-REWARDS.md); active only while equipped
	var sv := root.get_node("SaveSystem")
	sv.save_path = "user://test_abilities.json"
	sv.reset()
	# updraft: launch is free while the part is equipped
	var ua := Klinge.new()
	_world(ua)
	ua.global_position = Vector3(900, 0.1, 900)
	await _ticks(3)
	ua.in_thrust = true
	await _ticks(20)
	var spent_without := ua.max_thrust - ua.thrust
	ua.in_thrust = false
	ua.queue_free()
	sv.data["rewards"]["iron_paladin"] = "boss_updraft_leg"
	sv.data["inventory"].append("boss_updraft_leg")
	sv.equip(&"boss_updraft_leg")
	var ub := Klinge.new()
	_world(ub)
	ub.global_position = Vector3(950, 0.1, 950)
	await _ticks(3)
	ub.in_thrust = true
	await _ticks(20)
	var spent_with := ub.max_thrust - ub.thrust
	_check(spent_without > 5.0 and spent_with < 0.5, "Aufwind: launch free when equipped (%.1f vs %.1f)" % [spent_without, spent_with])
	ub.queue_free()
	sv.unequip_slot(MechPartData.SlotType.L_LEG)
	# last spark: survive one deadly hit per mission
	sv.data["inventory"].append("boss_spark_shoulder")
	sv.equip(&"boss_spark_shoulder")
	var ls := Klinge.new()
	_world(ls)
	await _ticks(2)
	ls.take_damage(5000.0)
	_check(ls.ap == 1.0 and ls.last_spark_spent, "Letzter Funke: survives a deadly hit with 1 AP")
	ls.take_damage(5000.0)
	_check(ls.ap == 0.0, "Letzter Funke works only once")
	ls.queue_free()
	sv.unequip_slot(MechPartData.SlotType.L_SHOULDER)
	var ln := Klinge.new()
	_world(ln)
	await _ticks(2)
	ln.take_damage(5000.0)
	_check(ln.ap == 0.0, "no Letzter Funke when not equipped")
	ln.queue_free()
	# ember edge: heavy attacks ignite
	sv.data["inventory"].append("boss_ember_arm")
	sv.equip(&"boss_ember_arm")
	var eb := Klinge.new()
	_world(eb)
	eb.global_position = Vector3(-900, 0.1, -900)
	var ec := MechCombat.new()
	ec.body = eb
	ec.external_input = true
	eb.add_child(ec)
	var em := MobSoldier.new()
	em.passive = true
	root.add_child(em)
	em.global_position = eb.global_position + Vector3(0, 0, -2.0)
	await _ticks(2)
	em.max_ap = 500
	em.ap = 500
	ec.press(MechCombat.Kind.HEAVY)
	for i in 30:
		ec.tick(0.02)
	var ap_after_hit := em.ap
	for i in 150:
		em._physics_process(0.02)
	_check(em.burn_time > 0.0 or em.ap < ap_after_hit, "Glutklinge: heavy hit ignites (AP %d -> %d)" % [ap_after_hit, em.ap])
	eb.queue_free()
	em.queue_free()
	sv.unequip_slot(MechPartData.SlotType.R_ARM)
	# landing slam knocks enemies down
	sv.data["inventory"].append("boss_stomper_leg")
	sv.equip(&"boss_stomper_leg")
	var sl := Bastion.new()
	_world(sl)
	sl.global_position = Vector3(-800, 0.1, 800)
	var sm2 := MobSoldier.new()
	sm2.passive = true
	root.add_child(sm2)
	sm2.global_position = sl.global_position + Vector3(4, 0, 0)
	sm2.set_physics_process(false)
	sl._landing_slam(12.0)
	_check(sm2.state == MobSoldier.State.STAGGER and sm2.velocity.x > 1.0, "Hammerschlag: landing knocks nearby enemies away")
	var far := MobSoldier.new()
	root.add_child(far)
	far.global_position = sl.global_position + Vector3(60, 0, 0)
	far.set_physics_process(false)
	sl._landing_slam(12.0)
	_check(far.state != MobSoldier.State.STAGGER, "Hammerschlag: far enemies unaffected")
	sl.queue_free()
	sm2.queue_free()
	far.queue_free()
	sv.unequip_slot(MechPartData.SlotType.R_LEG)
	# boiler pressure: glide nets THRUST instead of costing it
	sv.data["inventory"].append("boss_boiler_torso")
	sv.equip(&"boss_boiler_torso")
	var bp := Klinge.new()
	_world(bp)
	bp.global_position = Vector3(800, 0.1, -800)
	await _ticks(3)
	bp.thrust = 50.0
	bp._set_state(MechBody.State.GLIDE)
	bp.in_thrust = true
	var t0 := bp.thrust
	bp._update_thrust(1.0)
	_check(bp.thrust > t0, "Kesseldruck: THRUST grows while gliding (%.1f -> %.1f)" % [t0, bp.thrust])
	bp.queue_free()
	sv.unequip_slot(MechPartData.SlotType.TORSO)
	# blade dance: parry speeds up the combo
	sv.data["inventory"].append("boss_dance_arm")
	sv.equip(&"boss_dance_arm")
	var bd := Klinge.new()
	_world(bd)
	bd.global_position = Vector3(0, 0.1, 1200)
	await _ticks(2)
	var bdc := MechCombat.new()
	bdc.body = bd
	bdc.external_input = true
	bd.add_child(bdc)
	bd.on_special()
	bd.take_damage(10.0, Vector3.ZERO)
	var t_fast := 0.0
	bdc.tick(0.02)
	while bdc.is_attacking() and t_fast < 2.0:
		bdc.tick(0.02)
		t_fast += 0.02
	_check(bdc._haste_timer > 0.0 and t_fast < 0.25, "Klingentanz: parry hastens attacks (riposte took %.2f s)" % t_fast)
	bd.queue_free()
	sv.unequip_slot(MechPartData.SlotType.L_ARM)
	var tsfx2 := root.get_node_or_null("TimeScaleFX")
	if tsfx2 != null:
		tsfx2.free()
	Engine.time_scale = 1.0
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_abilities.json"))
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_abilities.json.bak"))
	sv.save_path = "user://save.json"
	sv.reset()

	# --- real 3D models replace the placeholder (when the files exist)
	for cid in ["klinge", "falke", "bastion"]:
		var mm: MechBody = {"klinge": Klinge, "falke": Falke, "bastion": Bastion}[cid].new()
		_world(mm)
		mm.global_position = Vector3(1500, 0.1, 1500)
		await _ticks(3)
		_check(mm.model != null and mm.model.meshes.size() >= 8, "%s: real model with %d parts" % [cid, mm.model.meshes.size() if mm.model != null else 0])
		if mm.model != null:
			var sk := mm.model.skeleton
			var toe := sk.global_transform * sk.get_bone_global_pose(sk.find_bone("toe.L")).origin
			var foot := sk.global_transform * sk.get_bone_global_pose(sk.find_bone("foot.L")).origin
			_check(toe.z < foot.z - 0.1, "%s: model faces forward (-Z), toe z %.2f foot z %.2f" % [cid, toe.z, foot.z])
			mm.set_colors(Color(1, 0, 0), Color(0, 1, 0))
			_check(mm.model.material.get_shader_parameter("primary_color") == Color(1, 0, 0), "%s: recolour reaches the shader" % cid)
			mm.parts.damage_part(MechPartData.SlotType.L_ARM, 80.0)
			mm.model.sync_wear(mm.parts)
			_check(absf(float(mm.model.meshes["l_arm"].get_instance_shader_parameter("part_wear")) - 0.8) < 0.01, "%s: part damage reaches the shader" % cid)
		mm.queue_free()

	# --- procedural animation of the real model
	var am := Klinge.new()
	_world(am)
	am.global_position = Vector3(1800, 0.1, 1800)
	await _ticks(3)
	if am.model != null:
		var mdl := am.model
		var sk2 := mdl.skeleton
		var ti := sk2.find_bone("thigh.L")
		var rest_q := sk2.get_bone_rest(ti).basis.get_rotation_quaternion()
		for i in 30:
			mdl.animate(0.02, MechBody.State.GROUND, 0.0, 0.0)
		var idle_q := sk2.get_bone_pose_rotation(ti)
		for i in 40:
			mdl.animate(0.02, MechBody.State.GROUND, 12.0, 0.0)
		_check(sk2.get_bone_pose_rotation(ti).angle_to(idle_q) > 0.05, "run cycle swings the legs")
		var sp := sk2.find_bone("spine_upper")
		var spine_run := sk2.get_bone_global_pose(sp).basis.get_rotation_quaternion()   # the lean comes from the hips: look at the chest in the model
		for i in 60:
			mdl.animate(0.02, MechBody.State.BOOST, 30.0, 0.0)
		_check(sk2.get_bone_global_pose(sp).basis.get_rotation_quaternion().angle_to(spine_run) > 0.4, "boost leans the body forward")
		for i in 3:
			mdl.animate(0.02, MechBody.State.LAND, 0.0, -10.0)
		for i in 120:
			mdl.animate(0.02, MechBody.State.GROUND, 0.0, 0.0)
		_check(sk2.get_bone_pose_rotation(ti).angle_to(idle_q) < 0.03, "returns to the stand pose when still")
		mdl.set_attack(2, 0.3)
		for i in 30:
			mdl.animate(0.02, MechBody.State.GROUND, 0.0, 0.0)
		var uai := sk2.find_bone("upper_arm.R")
		var arm_attack := sk2.get_bone_pose_rotation(uai)
		mdl.set_attack(0, 0.0)
		for i in 60:
			mdl.animate(0.02, MechBody.State.GROUND, 0.0, 0.0)
		_check(sk2.get_bone_pose_rotation(uai).angle_to(arm_attack) > 0.3, "attack raises the sword arm, then relaxes")
	am.queue_free()

	print("FAILURES: %d" % failures)
	quit(1 if failures > 0 else 0)
