extends SceneTree
## Headless UI tests:  godot --headless --path game -s tests/run_ui_tests.gd
var failures := 0

func _check(ok: bool, msg: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + msg)
	if not ok:
		failures += 1

func _initialize() -> void:
	MechInput.ensure_actions()
	UiInput.ensure_actions()
	_run.call_deferred()

func _ticks(n: int) -> void:
	for i in n:
		await physics_frame

func _run() -> void:
	Loc.install()
	TranslationServer.set_locale("en")
	_check(Loc.t("HUD_KO") == "K.O.", "english string")
	_check(Loc.t("HUD_COMBO", {"n": 3}) == "COMBO x3", "placeholder")
	TranslationServer.set_locale("de")
	_check(Loc.t("HUD_GEL") == "ÄTHER-GEL", "german string")
	TranslationServer.set_locale("en")
	for key: String in Loc.S:
		_check(Loc.S[key].size() == Loc.LOCALES.size() and not (Loc.S[key][1] as String).is_empty(), "complete translation " + key) if false else null
	var incomplete := 0
	for key: String in Loc.S:
		if Loc.S[key].size() != Loc.LOCALES.size() or (Loc.S[key][1] as String) == "":
			incomplete += 1
	_check(incomplete == 0, "all strings have every language")

	# --- hint logic
	var h := HintSystem.new()
	var ctx := {"on_ground": false, "thrust_used": false}
	var r := h.tick(1.0, ctx)
	_check(r.is_empty(), "no thrust tip before 2 s of falling")
	r = h.tick(1.5, ctx)
	_check(r.get("id", &"") == &"thrust", "thrust tip after 2 s of falling without thrust")
	ctx["thrust_used"] = true
	r = h.tick(0.1, ctx)
	_check(r.is_empty() and h.is_seen(&"thrust"), "thrust tip vanishes once thrust is used")
	r = h.tick(0.1, {"on_ground": true, "enemy_dist": 10.0, "thrust_used": true})
	_check(r.is_empty(), "gap between tips respected")
	r = h.tick(3.5, {"on_ground": true, "enemy_dist": 10.0, "thrust_used": true})
	_check(r.get("id", &"") == &"light", "light attack tip when an enemy is near")
	var h2 := HintSystem.new()
	h2.enabled = false
	_check(h2.tick(30.0, {"on_ground": true, "enemy_dist": 5.0}).is_empty(), "tips can be switched off")
	var h3 := HintSystem.new()
	h3.seen = ["thrust", "glide", "boost", "light", "heavy"]
	r = h3.tick(1.0, {"on_ground": true, "part_damaged": true, "gel": 2})
	_check(r.get("id", &"") == &"repair", "repair tip when a part is damaged and gel is left")
	r = h3.tick(1.0, {"on_ground": true, "part_damaged": true, "gel": 2, "repaired_ever": true})
	_check(r.is_empty(), "repair tip ends after repairing")

	# --- settings persistence
	var s := root.get_node("Settings")
	s.path = "user://test_settings.cfg"
	s.language = "en"
	s.set_option(&"colorblind", true)
	s.set_option(&"ui_scale", 1.2)
	s.mark_hint_seen(&"thrust")
	s.colorblind = false
	s.ui_scale = 1.0
	s.hints_seen = []
	s.load_settings()
	_check(s.colorblind and absf(s.ui_scale - 1.2) < 0.001 and s.hint_seen(&"thrust"), "settings persist across load")
	s.colorblind = false
	s.ui_scale = 1.0
	s.apply_all()
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_settings.cfg"))

	# --- objectives
	var ob := root.get_node("Objectives")
	ob.set_sector("VALLEY", 7)
	ob.set_objective("Clear the pass")
	ob.set_progress(12, 40)
	_check(ob.goal_text() == "Clear the pass   12 / 40", "goal text with progress")
	_check(ob.sector_text() == "SECTOR 07 / VALLEY", "sector text")

	# --- prompts
	Prompts.gamepad = false
	_check(Prompts.label(&"attack_light") == "LMB", "keyboard label for light attack")
	Prompts.gamepad = true
	_check(Prompts.label(&"attack_light") == "X", "gamepad label for light attack")
	Prompts.gamepad = false

	# --- remap
	var saved := Remap.serialize()
	var lmb := Remap.current(&"attack_light", Remap.Kind.KEYBOARD)
	var k := InputEventKey.new()
	k.physical_keycode = KEY_F
	Remap.bind(&"repair", Remap.Kind.KEYBOARD, k)
	_check(Remap.current(&"repair", Remap.Kind.KEYBOARD).physical_keycode == KEY_F, "rebind repair to F")
	var k2 := InputEventKey.new()
	k2.physical_keycode = KEY_F
	Remap.bind(&"special", Remap.Kind.KEYBOARD, k2)
	_check(Remap.current(&"repair", Remap.Kind.KEYBOARD).physical_keycode == KEY_Q, "conflicting binding swaps with the other action")
	var data := Remap.serialize()
	Remap.deserialize(saved)
	_check(Remap.current(&"repair", Remap.Kind.KEYBOARD).physical_keycode == KEY_R, "deserialize restores defaults")
	Remap.deserialize(data)
	_check(Remap.current(&"special", Remap.Kind.KEYBOARD).physical_keycode == KEY_F, "deserialize applies saved binding")
	Remap.deserialize(saved)
	_check(Remap.current(&"attack_light", Remap.Kind.KEYBOARD) != null and lmb != null, "mouse binding still present")
	_check(not Remap.can_rebind(&"move_forward", Remap.Kind.PAD), "stick movement not rebindable on pad")

	# --- subtitles
	s.subtitles = true
	ob.subtitle("Kite", "Hold on!", 1.0)
	ob.subtitle("Kite", "Second line", 1.0)
	_check(ob.subtitles.current_text == "Hold on!", "first subtitle shows")
	ob.clear_subtitles()
	_check(ob.subtitles.current_text == "", "subtitles can be cleared")

	# --- reward choice + workshop
	var sv := root.get_node("SaveSystem")
	sv.save_path = "user://test_ui_save.json"
	sv.reset()
	var rc := RewardChoice.open(root, &"iron_paladin")
	await _ticks(3)
	_check(rc != null and paused, "reward screen opens and pauses")
	_check(rc._buttons.size() == 2, "two reward cards")
	rc._take(&"boss_updraft_leg")
	await _ticks(2)
	_check(sv.owns_part(&"boss_updraft_leg") and not paused, "reward saved, game resumes")
	_check(RewardChoice.open(root, &"iron_paladin") == null, "choice is final")
	var ws := Workshop.new()
	root.add_child(ws)
	await _ticks(3)
	_check(ws.options_for(int(MechPartData.SlotType.L_LEG)).size() == 2, "workshop offers standard + owned boss part")
	_check(ws.options_for(int(MechPartData.SlotType.HELM)).size() == 1, "workshop: only standard part for other slots")
	ws._equip(int(MechPartData.SlotType.L_LEG), &"")
	_check(not sv.data["equipped"].has(str(int(MechPartData.SlotType.L_LEG))), "unequip to standard part")
	ws._equip(int(MechPartData.SlotType.L_LEG), &"boss_updraft_leg")
	_check(sv.is_ability_active(&"updraft"), "equipping boss part activates ability")
	ws._set_mech("bastion")
	_check(sv.data["mech"] == "bastion" and ws._preview_mech is Bastion, "workshop switches mech class and preview")
	s.set_option(&"resolution", 0)
	_check(s.resolution == 0, "resolution option stored")
	s.resolution = 2
	ws._set_color("primary", Color("#C8463C"))
	_check(sv.data["colors"]["primary"] == "#C8463C", "colour saved")
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_ui_save.json"))

	# --- HUD with a real mech
	var floor_body := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(500, 2, 500)
	col.shape = box
	floor_body.add_child(col)
	floor_body.position.y = -1.0
	root.add_child(floor_body)
	var mech := Klinge.new()
	mech.external_input = true
	root.add_child(mech)
	mech.global_position = Vector3(0, 0.1, 0)
	var combat := MechCombat.new()
	combat.body = mech
	combat.external_input = true
	mech.add_child(combat)
	var hud := MechHUD.new()
	root.add_child(hud)
	await _ticks(3)
	hud.bind(mech, combat)
	await _ticks(3)
	# the bars are filled in _process: under load several physics ticks can pass before the first drawn frame
	await process_frame
	await process_frame
	_check(hud.ap_bar.value == mech.max_ap, "AP bar full at start")
	_check(not hud.mana_bar.visible, "MANA bar hidden on first load")
	mech.take_damage(600.0)
	await _ticks(3)
	_check(hud.ap_bar.value == mech.ap and hud.ap_bar.is_low() == false, "AP bar follows damage")
	mech.take_damage(200.0)
	await _ticks(3)
	_check(hud.ap_bar.is_low() and hud.low_ap_label.visible, "low AP warning appears")
	mech.parts.reset()
	mech.parts.damage_part(MechPartData.SlotType.L_ARM, 60.0)
	await _ticks(2)
	_check(hud.diagram.conditions[MechPartData.SlotType.L_ARM] == MechParts.Condition.DAMAGED, "parts diagram shows damage")
	_check(hud.repair_chip.visible, "repair chip shown when a part is damaged")
	mech.parts.start_repair()
	mech.parts.tick(2.0)
	await _ticks(2)
	_check(hud.diagram.conditions[MechPartData.SlotType.L_ARM] == MechParts.Condition.INTACT, "diagram shows repaired part")
	_check(hud.gel_label.text.contains("2/3"), "gel count shown")
	root.get_node("GameState").add_ko()
	await _ticks(2)
	_check(hud.ko_label.text == str(root.get_node("GameState").ko_count), "K.O. counter updates")
	ob.set_objective("Reach the tower")
	await _ticks(2)
	_check(hud.goal_label.text == "Reach the tower" and hud.goal_box.visible, "goal banner visible")
	# everything inside the 5 % safe area
	var vp := hud.root.get_viewport_rect().size
	var safe := Rect2(vp * 0.05, vp * 0.9).grow(1.0)
	var inside := true
	for c: Control in [hud.sector_label, hud.ap_bar, hud.thrust_bar, hud.diagram, hud.ko_label]:
		if not safe.encloses(Rect2(c.position, c.size)):
			inside = false
			print("outside safe area: ", c.name, " ", c.position, c.size)
	_check(inside, "core HUD elements inside 5 % safe area")
	# tiny text check
	_check(HudStyle.FONT_MIN >= 18, "minimum font size 18")

	# --- menus build
	var pause := PauseMenu.new()
	root.add_child(pause)
	await _ticks(2)
	pause.open_menu()
	_check(paused and pause.open, "pause menu pauses the game")
	pause.close()
	_check(not paused, "resume unpauses")
	var mm: MainMenu = load("res://scenes/ui/MainMenu.tscn").instantiate()
	root.add_child(mm)
	await _ticks(2)
	_check(mm.get_child_count() > 0, "main menu builds")
	print("FAILURES: %d" % failures)
	quit(failures)
