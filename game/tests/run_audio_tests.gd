extends SceneTree
## Headless audio tests:  godot --headless --path game -s tests/run_audio_tests.gd
var failures := 0
func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1

func _initialize() -> void:
	_run.call_deferred()

func _run_rules(r: MusicRules, sit: Dictionary, seconds: float) -> void:
	var t := 0.0
	while t < seconds:
		r.update(sit, 0.1)
		t += 0.1

func _run() -> void:
	var S := MusicRules.State
	# --- rules (GDD Task 5.1)
	var r := MusicRules.new()
	_run_rules(r, {"nearest_enemy": 200.0}, 1.0)
	_check(r.state == S.EXPLORATION, "default is Exploration")
	_run_rules(r, {"nearest_enemy": 50.0}, 0.5)
	_check(r.state == S.TENSION, "enemies at 50 m -> Tension")
	r.report_contact()
	_run_rules(r, {"nearest_enemy": 50.0}, 0.2)
	_check(r.state == S.COMBAT, "hit -> Combat immediately")
	_run_rules(r, {"nearest_enemy": 9999.0}, 7.0)
	_check(r.state == S.COMBAT, "7 s without contact -> still Combat")
	_run_rules(r, {"nearest_enemy": 9999.0}, 1.5)
	_check(r.state == S.EXPLORATION, "8 s without contact -> Exploration")
	r.report_contact()
	_run_rules(r, {"boss_active": true, "boss_ap": 0.9}, 0.2)
	_check(r.state == S.BOSS_1, "boss active beats Combat")
	var phases := []
	r.stinger.connect(func(k): phases.append(k))
	_run_rules(r, {"boss_active": true, "boss_ap": 0.4}, 0.2)
	_check(r.state == S.BOSS_2 and phases.has(&"boss_phase"), "boss below 50 % -> phase 2 + stinger")
	_run_rules(r, {"victory": true}, 0.2)
	_check(r.state == S.VICTORY, "victory cue")
	_run_rules(r, {"victory": true}, 7.0)
	_check(r.state != S.VICTORY, "victory cue ends after its length")
	_run_rules(r, {"cutscene": true}, 0.2)
	_check(r.state == S.CUTSCENE, "cutscene wins")
	# low AP, flight, menu, min hold
	var r2 := MusicRules.new()
	_run_rules(r2, {"ap": 0.1}, 0.2)
	_check(r2.low_ap, "AP < 20 % flags low_ap (muffled mix)")
	_run_rules(r2, {"menu": true}, 0.2)
	_check(r2.state == S.HANGAR, "menu -> Hangar at once")
	_run_rules(r2, {"flying": true}, 0.2)
	_check(r2.state == S.FLIGHT, "leaving the menu is immediate")
	_run_rules(r2, {"nearest_enemy": 10.0}, 0.2)
	_check(r2.state == S.TENSION, "enemy near -> Tension at once (up-switch)")
	_run_rules(r2, {"flying": true}, 2.0)
	_check(r2.state == S.TENSION, "down-switch waits: state holds at least 8 s")
	_run_rules(r2, {"flying": true}, 7.0)
	_check(r2.state == S.FLIGHT, "then back to Flight")
	var kos := []
	r2.stinger.connect(func(k): kos.append(k))
	for i in 100:
		r2.report_kill()
	_check(kos.size() == 2, "K.O. stinger every 50 kills")
	# intensity: up fast, down slow
	var r3 := MusicRules.new()
	r3.report_contact(5.0)
	_run_rules(r3, {"enemy_weight": 6.0}, 2.0)
	var hi := r3.intensity
	_run_rules(r3, {"enemy_weight": 0.0}, 2.0)
	_check(hi > 0.5 and r3.intensity > hi * 0.6, "intensity rises quickly and falls slowly (%.2f -> %.2f)" % [hi, r3.intensity])

	# --- stem levels
	var ms := MusicSet.stem_set()
	var lv := ms.stem_levels(&"combat", S.COMBAT, 0.0)
	_check(lv[0] == 1.0 and lv[4] == 0.0, "combat at 0 intensity: only base layer")
	lv = ms.stem_levels(&"combat", S.COMBAT, 1.0)
	_check(lv.all(func(x): return x == 1.0), "combat at full intensity: all stems")
	_check(ms.stem_levels(&"boss", S.BOSS_2, 0.0).all(func(x): return x == 1.0), "boss phase 2: all layers")
	_check(ms.bar_seconds(&"combat") > 1.5 and ms.bar_seconds(&"combat") < 2.0, "bar length from BPM")

	# --- thruster
	_check(ThrusterAudio.pitch_for(1.0, 1.0) > ThrusterAudio.pitch_for(0.35, 1.0), "thruster pitch rises with boost")
	_check(ThrusterAudio.target_level(MechBody.State.GROUND, 1.0) == 0.0, "thruster silent on ground")

	# --- SFXPool: 100 hits at once -> at most 32 voices, no crash (Task 5.2)
	var pool := SFXPool.new()
	root.add_child(pool)
	await process_frame
	for i in 100:
		pool.play(&"hit_light", Vector3(i, 0, 0), SFXPool.Priority.MOB)
	_check(pool.busy_count() <= SFXPool.VOICES, "100 simultaneous hits -> %d voices (max 32)" % pool.busy_count())
	_check(pool.played > 0, "sounds were actually started (%d)" % pool.played)
	# priority stealing: boss sound must get a voice even when full of mob sounds
	var boss := pool.play(&"hit_heavy", Vector3.ZERO, SFXPool.Priority.BOSS)
	_check(boss != null, "boss sound steals a mob voice")
	for i in 40:
		pool.play(&"hit_light", Vector3.ZERO, SFXPool.Priority.BOSS)
	var mob := pool.play(&"hit_light", Vector3.ZERO, SFXPool.Priority.MOB)
	_check(mob == null, "a mob sound cannot steal from boss sounds")
	var vr: Array = []
	for i in 6:
		vr.append(pool._pick_stream(&"hit_light"))
	_check(vr[0] != vr[1] and vr[0] == vr[3], "variants alternate")

	_check(MusicSet.default_set().themes[&"boss"].has("track"), "mission 1 uses finished tracks")
	_check(MusicSet.default_set().stem_levels(&"boss", S.BOSS_2, 0.5) == [1.0], "track theme: single level")
	# --- every asset file used by the set exists
	var missing := []
	for th in ms.themes:
		for st in ms.themes[th]["stems"]:
			if not ResourceLoader.exists("%s/%s.ogg" % [ms.folder, st]):
				missing.append(st)
	_check(missing.is_empty(), "all music stems present " + str(missing))
	# --- director smoke test: streams load, a theme starts, crossfade waits for the bar
	var md := MusicDirector.new()
	root.add_child(md)
	await process_frame
	_check(md.loaded_themes == 4, "director loaded 4 themes (%d)" % md.loaded_themes)
	md.situation = {"nearest_enemy": 999.0}
	for i in 5:
		await process_frame
	_check(md.current_theme() == &"explore", "starts with the explore theme")
	md.rules.report_contact(3.0)
	for i in 5:
		await process_frame
	_check(md.rules.state == MusicRules.State.COMBAT, "director follows rules into Combat")
	var waited := 0.0
	while md.current_theme() != &"combat" and waited < 4.0:
		await create_timer(0.1).timeout
		waited += 0.1
	_check(md.current_theme() == &"combat", "cross-fades to combat theme on the next bar (%.1f s)" % waited)
	print("FAILURES: ", failures)
	quit(1 if failures > 0 else 0)
