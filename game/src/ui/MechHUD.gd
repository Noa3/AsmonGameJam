class_name MechHUD
extends CanvasLayer
## In-game HUD (GDD §13). Usage:   var hud := MechHUD.new(); add_child(hud); hud.bind(mech)
## (call bind again after a mech swap). It reads the mech, its MechParts and MechCombat by
## polling, so it never changes gameplay code. It also listens to GameState.ko_changed and
## the Objectives autoload.
##
## Layout (all inside a 5 % safe margin, see GDD §13):
##   top-left   sector label          top-center  GOAL banner + toasts      top-right  target distance
##   center     target reticle, waypoint marker, repair ring, hint bar (lower third)
##   bottom-left parts diagram, gel canisters, AP / THRUST / MANA      bottom-right  combo, K.O.
## Bosses: any node in group "boss" with `ap`/`max_ap` (and optional `display_name`) gets a bar.

const SAFE := 0.05
const MANA_SHOW_ONCE := true

var mech: MechBody
var combat: MechCombat
var parts: MechParts
var hints := HintSystem.new()

var root: Control
var sector_label: Label
var goal_box: PanelContainer
var goal_title: Label
var goal_label: Label
var toast_label: Label
var reticle: Control
var marker: Control
var ap_bar: HudBar
var thrust_bar: HudBar
var mana_bar: HudBar
var diagram: PartsDiagram
var gel_box: Control
var gel_label: Label
var repair_chip: Label
var ko_label: Label
var ko_caption: Label
var combo_label: Label
var parry_label: Label
var hint_panel: PanelContainer
var hint_text: RichTextLabel
var boss_bar: HudBar
var boss_name: Label
var low_ap_label: Label
var vignette: TextureRect
var repair_ring: Control

var _flash := 0.0
var _last_ap := -1.0
var _toast_time := 0.0
var _goal_pulse := 0.0
var _ko_pop := 0.0
var _mana_seen := false
var _thrust_used := false
var _boost_used := false
var _light_count := 0
var _heavy_count := 0
var _repaired_ever := false
var _states_seen: Dictionary = {}
var _hint_key := ""
var _time := 0.0

func _init() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS

func _ready() -> void:
	Loc.install()
	_build()
	var s := get_node_or_null("/root/Settings")
	hints.enabled = s == null or s.hints_enabled
	if s != null:
		hints.seen = s.hints_seen.duplicate()
		s.changed.connect(_on_setting_changed)
	hints.finished.connect(_on_hint_finished)
	var gs := get_node_or_null("/root/GameState")
	if gs != null:
		gs.ko_changed.connect(_on_ko)
		_on_ko(gs.ko_count, false)
	var ob := get_node_or_null("/root/Objectives")
	if ob != null:
		ob.objective_changed.connect(_refresh_goal)
		ob.toast_requested.connect(show_toast)
	_refresh_goal()
	get_viewport().size_changed.connect(_layout)
	_layout()

func _on_setting_changed(key: StringName) -> void:
	if key == &"hints_enabled":
		hints.enabled = get_node("/root/Settings").hints_enabled

func _on_hint_finished(id: StringName) -> void:
	var s := get_node_or_null("/root/Settings")
	if s != null:
		s.mark_hint_seen(id)

func _input(event: InputEvent) -> void:
	Prompts.note_event(event)

# ------------------------------------------------------------------ binding
func bind(new_mech: MechBody, new_combat: MechCombat = null) -> void:
	_unbind()
	mech = new_mech
	combat = new_combat
	if mech == null:
		return
	parts = mech.parts
	_last_ap = mech.ap
	_thrust_used = false
	_boost_used = false
	_states_seen.clear()
	mech.state_changed.connect(_on_state_changed)
	if combat == null:
		combat = mech.get_node_or_null("MechCombat") as MechCombat
		if combat == null:
			for c in mech.get_children():
				if c is MechCombat:
					combat = c
	if combat != null:
		combat.attack_started.connect(_on_attack)
	_bind_parts()

func _bind_parts() -> void:
	if mech == null:
		return
	if mech.parts == null:
		call_deferred("_bind_parts")   # MechBody creates parts in _ready
		return
	parts = mech.parts
	parts.condition_changed.connect(_on_condition)
	parts.repaired.connect(_on_repaired)
	parts.repair_failed.connect(_on_repair_failed)
	for s in MechParts.SLOT_COUNT:
		diagram.set_condition(s, parts.condition(s))

func _unbind() -> void:
	if mech != null and is_instance_valid(mech):
		if mech.state_changed.is_connected(_on_state_changed):
			mech.state_changed.disconnect(_on_state_changed)
	if parts != null and is_instance_valid(parts):
		for pair in [[parts.condition_changed, _on_condition], [parts.repaired, _on_repaired], [parts.repair_failed, _on_repair_failed]]:
			if pair[0].is_connected(pair[1]):
				pair[0].disconnect(pair[1])
	if combat != null and is_instance_valid(combat) and combat.attack_started.is_connected(_on_attack):
		combat.attack_started.disconnect(_on_attack)
	mech = null
	combat = null
	parts = null

func _on_state_changed(_old: int, new_state: int) -> void:
	_states_seen[new_state] = true
	if new_state == MechBody.State.LAUNCH:
		_thrust_used = true
	elif new_state == MechBody.State.BOOST:
		_boost_used = true

func _on_attack(kind: int, _aerial: bool, _step: int) -> void:
	if kind == MechCombat.Kind.LIGHT:
		_light_count += 1
	elif kind == MechCombat.Kind.HEAVY:
		_heavy_count += 1

func _on_condition(slot: int, cond: int) -> void:
	diagram.set_condition(slot, cond)
	var names := ["HELM", "TORSO", "L_SHOULDER", "R_SHOULDER", "L_ARM", "R_ARM", "L_LEG", "R_LEG"]
	if cond != MechParts.Condition.INTACT:
		var key := "COND_BROKEN" if cond == MechParts.Condition.BROKEN else "COND_DAMAGED"
		show_toast(Loc.t(key, {"part": Loc.t("PART_" + names[slot])}), HudStyle.c_bad() if cond == MechParts.Condition.BROKEN else HudStyle.c_warn())

func _on_repaired(gel_left: int) -> void:
	_repaired_ever = true
	show_toast(Loc.t("TOAST_REPAIRED", {"n": gel_left}), HudStyle.c_ok())

func _on_repair_failed(reason: StringName) -> void:
	show_toast(Loc.t("TOAST_NO_GEL" if reason == &"no_gel" else "TOAST_NOTHING"), HudStyle.c_warn())

func _on_ko(count: int, pop: bool = true) -> void:
	if ko_label != null:
		ko_label.text = str(count)
		if pop:
			_ko_pop = 1.0

func show_toast(text: String, color: Color = Color(1, 1, 1)) -> void:
	toast_label.text = text
	toast_label.add_theme_color_override("font_color", color)
	toast_label.visible = true
	_toast_time = 3.0

# ------------------------------------------------------------------ build
func _build() -> void:
	root = Control.new()
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(root)
	# damage vignette (red edges), behind everything else
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 0, 0, 0))
	grad.set_color(1, Color(1, 0.05, 0.05, 0.85))
	grad.set_offset(0, 0.55)
	grad.set_offset(1, 1.0)
	var gt := GradientTexture2D.new()
	gt.gradient = grad
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(1.0, 0.5)
	gt.width = 256
	gt.height = 256
	vignette = TextureRect.new()
	vignette.texture = gt
	vignette.stretch_mode = TextureRect.STRETCH_SCALE
	vignette.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vignette.set_anchors_preset(Control.PRESET_FULL_RECT)
	vignette.modulate.a = 0.0
	root.add_child(vignette)

	sector_label = HudStyle.make_label("", 24)
	root.add_child(sector_label)

	goal_box = PanelContainer.new()
	goal_box.add_theme_stylebox_override("panel", HudStyle.panel_style(0.7, HudStyle.c_gold()))
	goal_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var gv := VBoxContainer.new()
	gv.add_theme_constant_override("separation", 0)
	goal_box.add_child(gv)
	goal_title = HudStyle.make_label(Loc.t("HUD_GOAL"), 18, HudStyle.c_gold())
	goal_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	goal_label = HudStyle.make_label("", 28)
	goal_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	gv.add_child(goal_title)
	gv.add_child(goal_label)
	root.add_child(goal_box)

	toast_label = HudStyle.make_label("", 24)
	toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast_label.visible = false
	root.add_child(toast_label)

	diagram = PartsDiagram.new()
	root.add_child(diagram)
	gel_box = Control.new()
	gel_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(gel_box)
	gel_label = HudStyle.make_label("", 20, HudStyle.c_ok())
	root.add_child(gel_label)
	repair_chip = HudStyle.make_label("", 22, HudStyle.c_warn())
	root.add_child(repair_chip)

	ap_bar = _bar(Loc.t("HUD_AP"), HudStyle.c_ap(), 30)
	thrust_bar = _bar(Loc.t("HUD_THRUST"), HudStyle.c_thrust(), 22)
	thrust_bar.show_number = false
	mana_bar = _bar(Loc.t("HUD_MANA"), HudStyle.c_mana(), 22)
	mana_bar.show_number = false
	mana_bar.visible = false

	ko_caption = HudStyle.make_label(Loc.t("HUD_KO"), 24, HudStyle.c_gold())
	ko_caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	root.add_child(ko_caption)
	ko_label = HudStyle.make_label("0", 64)
	ko_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	root.add_child(ko_label)
	combo_label = HudStyle.make_label("", 32, HudStyle.c_gold())
	combo_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	root.add_child(combo_label)

	parry_label = HudStyle.make_label("", 36, HudStyle.c_warn())
	parry_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	parry_label.visible = false
	root.add_child(parry_label)
	low_ap_label = HudStyle.make_label(Loc.t("HUD_LOW_AP"), 28, HudStyle.c_bad())
	low_ap_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	low_ap_label.visible = false
	root.add_child(low_ap_label)

	hint_panel = PanelContainer.new()
	hint_panel.add_theme_stylebox_override("panel", HudStyle.panel_style(0.82, Color(1, 1, 1, 0.6)))
	hint_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hint_text = RichTextLabel.new()
	hint_text.bbcode_enabled = true
	hint_text.fit_content = true
	hint_text.scroll_active = false
	hint_text.autowrap_mode = TextServer.AUTOWRAP_OFF
	hint_text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hint_text.add_theme_font_size_override("normal_font_size", 28)
	hint_text.add_theme_font_size_override("bold_font_size", 28)
	hint_text.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	hint_text.add_theme_constant_override("outline_size", 4)
	hint_panel.add_child(hint_text)
	hint_panel.visible = false
	root.add_child(hint_panel)

	boss_name = HudStyle.make_label("", 24)
	boss_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	boss_name.visible = false
	root.add_child(boss_name)
	boss_bar = _bar("", HudStyle.c_bad(), 22)
	boss_bar.show_number = false
	boss_bar.low_below = 0.0
	boss_bar.visible = false

	reticle = Control.new()
	reticle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	reticle.draw.connect(_draw_reticle)
	root.add_child(reticle)
	marker = Control.new()
	marker.mouse_filter = Control.MOUSE_FILTER_IGNORE
	marker.draw.connect(_draw_marker)
	root.add_child(marker)
	repair_ring = Control.new()
	repair_ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
	repair_ring.draw.connect(_draw_repair_ring)
	root.add_child(repair_ring)
	for c in [reticle, marker, repair_ring]:
		c.set_anchors_preset(Control.PRESET_FULL_RECT)

func _bar(text: String, color: Color, font: int) -> HudBar:
	var b := HudBar.new()
	b.label_text = text
	b.color = color
	b.font_size = font
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(b)
	return b

func _layout() -> void:
	if root == null:
		return
	var vp := root.get_viewport_rect().size
	var m := Vector2(vp.x * SAFE, vp.y * SAFE)
	var area := Rect2(m, vp - m * 2.0)
	sector_label.position = area.position
	goal_box.size = Vector2.ZERO
	goal_box.position = Vector2(vp.x * 0.5 - goal_box.get_combined_minimum_size().x * 0.5, area.position.y)
	toast_label.size = Vector2(900, 34)
	toast_label.position = Vector2(vp.x * 0.5 - 450, area.position.y + 120)
	# bottom-left stack
	var bw := clampf(vp.x * 0.24, 360.0, 560.0)
	var x0 := area.position.x
	var yb := area.end.y
	mana_bar.size = Vector2(bw, 30)
	mana_bar.position = Vector2(x0 + 140, yb - 30)
	thrust_bar.size = Vector2(bw, 32)
	thrust_bar.position = Vector2(x0 + 140, yb - 30 - 8 - 32)
	ap_bar.size = Vector2(bw, 46)
	ap_bar.position = Vector2(x0 + 140, yb - 30 - 8 - 32 - 8 - 46)
	diagram.position = Vector2(x0, yb - 150 - 40)
	gel_box.position = Vector2(x0, yb - 34)
	gel_label.position = Vector2(x0 + 0, yb - 34)
	repair_chip.position = Vector2(x0 + 140, ap_bar.position.y - 36)
	# bottom-right
	ko_label.size = Vector2(300, 80)
	ko_label.position = Vector2(area.end.x - 300, yb - 88)
	ko_caption.size = Vector2(300, 30)
	ko_caption.position = Vector2(area.end.x - 300, yb - 118)
	combo_label.size = Vector2(400, 40)
	combo_label.position = Vector2(area.end.x - 400, yb - 168)
	parry_label.size = Vector2(500, 44)
	parry_label.position = Vector2(vp.x * 0.5 - 250, vp.y * 0.58)
	low_ap_label.size = Vector2(700, 36)
	low_ap_label.position = Vector2(vp.x * 0.5 - 350, vp.y * 0.76)
	boss_name.size = Vector2(700, 30)
	boss_name.position = Vector2(vp.x * 0.5 - 350, area.position.y + 96)
	boss_bar.size = Vector2(minf(vp.x * 0.5, 800.0), 22)
	boss_bar.position = Vector2(vp.x * 0.5 - boss_bar.size.x * 0.5, area.position.y + 130)
	_place_hint(vp)

func _place_hint(vp: Vector2) -> void:
	var sz := hint_panel.get_combined_minimum_size()
	hint_panel.size = sz
	hint_panel.position = Vector2(vp.x * 0.5 - sz.x * 0.5, vp.y * 0.68)

# ------------------------------------------------------------------ per frame
func _process(delta: float) -> void:
	_time += delta
	if mech == null or not is_instance_valid(mech):
		return
	_update_bars(delta)
	_update_parts_ui()
	_update_goal(delta)
	_update_toast(delta)
	_update_combat_ui(delta)
	_update_boss()
	_update_hints(delta)
	reticle.queue_redraw()
	marker.queue_redraw()
	repair_ring.queue_redraw()

func _update_bars(delta: float) -> void:
	ap_bar.set_value(mech.ap, mech.max_ap)
	thrust_bar.set_value(mech.thrust, mech.max_thrust)
	# MANA: hidden until the class actually has / uses it (GDD progressive disclosure)
	var mana: Variant = mech.get("mana")
	if mana != null:
		var mm: Variant = mech.get("max_mana")
		var mx: float = float(mm) if mm != null else 100.0
		mana_bar.set_value(float(mana), mx)
		if not _mana_seen and float(mana) > 0.0:
			_mana_seen = true
			mana_bar.visible = true
			show_toast(Loc.t("HUD_MANA"), HudStyle.c_mana())
	if _last_ap >= 0.0 and mech.ap < _last_ap - 0.01:
		_flash = clampf((_last_ap - mech.ap) / maxf(mech.max_ap * 0.08, 1.0), 0.35, 1.0)
	_last_ap = mech.ap
	_flash = maxf(0.0, _flash - delta * 2.0)
	var low := ap_bar.is_low()
	var pulse := (0.25 + 0.15 * sin(_time * 7.0)) if low else 0.0
	vignette.modulate.a = maxf(_flash * 0.8, pulse)
	low_ap_label.visible = low and mech.ap > 0.0
	if low_ap_label.visible:
		low_ap_label.modulate.a = 0.6 + 0.4 * sin(_time * 8.0)

func _update_parts_ui() -> void:
	if parts == null:
		return
	var total := float(parts.max_gel)
	gel_label.text = "%s  %d/%d" % [Loc.t("HUD_GEL"), parts.gel, parts.max_gel]
	gel_label.position.y = diagram.position.y + diagram.size.y + 6
	var damaged := parts.worst_slot() >= 0
	repair_chip.visible = damaged or parts.repairing
	if parts.repairing:
		repair_chip.text = Loc.t("HUD_REPAIRING")
	elif damaged:
		repair_chip.text = "%s: %s" % [Loc.t("HUD_REPAIR"), Loc.t("HUD_HOLD") + " [" + Prompts.label(&"repair") + "]"]
		repair_chip.modulate.a = 0.75 + 0.25 * sin(_time * 6.0)
	if total <= 0.0:
		return

func _update_goal(delta: float) -> void:
	sector_label.text = _sector()
	_goal_pulse = maxf(0.0, _goal_pulse - delta)
	goal_box.modulate = Color(1, 1, 1).lerp(Color(1.6, 1.4, 0.8), _goal_pulse)

func _sector() -> String:
	var ob := get_node_or_null("/root/Objectives")
	return ob.sector_text() if ob != null else ""

func _refresh_goal() -> void:
	var ob := get_node_or_null("/root/Objectives")
	var text: String = ob.goal_text() if ob != null else ""
	goal_box.visible = text != ""
	if goal_label.text != text and text != "":
		_goal_pulse = 1.0
	goal_label.text = text
	goal_box.size = Vector2.ZERO
	_layout()

func _update_toast(delta: float) -> void:
	if _toast_time > 0.0:
		_toast_time -= delta
		toast_label.modulate.a = clampf(_toast_time, 0.0, 1.0)
		if _toast_time <= 0.0:
			toast_label.visible = false

func _nearest_enemy() -> Node3D:
	var best: Node3D = null
	var best_d := INF
	for n in get_tree().get_nodes_in_group(&"enemy"):
		var e := n as Node3D
		if e == null:
			continue
		var d := mech.global_position.distance_to(e.global_position)
		if d < best_d:
			best_d = d
			best = e
	return best

func _update_combat_ui(delta: float) -> void:
	_ko_pop = maxf(0.0, _ko_pop - delta * 3.0)
	ko_label.scale = Vector2.ONE * (1.0 + 0.35 * _ko_pop)
	ko_label.pivot_offset = Vector2(ko_label.size.x, ko_label.size.y * 0.5)
	if combat != null and combat.combo_step >= 2 and (combat.is_attacking() or combat.chain_timer > 0.0):
		combo_label.text = Loc.t("HUD_COMBO", {"n": combat.combo_step})
	else:
		combo_label.text = ""
	# contextual PARRY prompt: Klinge only, enemy within 4 m, and only if a parry action exists
	parry_label.visible = false
	if mech.mech_name == &"Klinge" and InputMap.has_action(&"parry"):
		var e := _nearest_enemy()
		if e != null and mech.global_position.distance_to(e.global_position) <= 4.0:
			parry_label.text = "%s  [%s]" % [Loc.t("HUD_PARRY"), Prompts.label(&"parry")]
			parry_label.visible = true

func _update_boss() -> void:
	var boss: Node = null
	for n in get_tree().get_nodes_in_group(&"boss"):
		var st: Variant = n.get("state")   # BossBase: hide during DORMANT (0) / ENTRANCE (1)
		if st != null and int(st) <= 1:
			continue
		if n.get("ap") != null and n.get("max_ap") != null and float(n.get("ap")) > 0.0:
			boss = n
			break
	boss_bar.visible = boss != null
	boss_name.visible = boss != null
	if boss != null:
		boss_bar.set_value(float(boss.get("ap")), float(boss.get("max_ap")))
		var dn: Variant = boss.get("boss_name")
		if dn == null:
			dn = boss.get("display_name")
		boss_name.text = tr(str(dn)) if dn != null else String(boss.name)

func _context() -> Dictionary:
	var enemy := _nearest_enemy()
	var state: int = mech.state
	return {
		"on_ground": state == MechBody.State.GROUND or state == MechBody.State.LAND,
		"state_glide": state == MechBody.State.GLIDE,
		"thrust_used": _thrust_used,
		"boost_used": _boost_used,
		"light_count": _light_count,
		"heavy_count": _heavy_count,
		"enemy_dist": mech.global_position.distance_to(enemy.global_position) if enemy != null else INF,
		"part_damaged": parts != null and parts.worst_slot() >= 0,
		"gel": parts.gel if parts != null else 0,
		"repaired_ever": _repaired_ever,
	}

func _update_hints(delta: float) -> void:
	var h := hints.tick(delta, _context())
	if h.is_empty():
		hint_panel.visible = false
		_hint_key = ""
		return
	var args := {}
	for ph: String in h["actions"]:
		args[ph] = Prompts.cap(h["actions"][ph])
	var txt := "[center]" + Loc.t(h["key"], args) + "[/center]"
	if txt != _hint_key:
		_hint_key = txt
		hint_text.text = txt
		hint_text.custom_minimum_size = Vector2(minf(get_viewport().get_visible_rect().size.x * 0.7, 1100.0), 0)
		hint_panel.size = Vector2.ZERO
	hint_panel.visible = true
	hint_panel.modulate.a = clampf(hints.active_time * 3.0, 0.0, 1.0)
	_place_hint(get_viewport().get_visible_rect().size)

# ------------------------------------------------------------------ drawing
func _hex(ci: Control, c: Vector2, r: float, col: Color, w: float) -> void:
	var pts := PackedVector2Array()
	for i in 7:
		var a := TAU * i / 6.0
		pts.append(c + Vector2(cos(a), sin(a)) * r)
	ci.draw_polyline(pts, Color(0, 0, 0, 0.8), w + 3.0)
	ci.draw_polyline(pts, col, w)

func _draw_reticle() -> void:
	if mech == null or not is_instance_valid(mech):
		return
	var cam := get_viewport().get_camera_3d()
	var e := _nearest_enemy()
	if cam == null or e == null:
		return
	var head := e.global_position + Vector3.UP * 1.2
	if cam.is_position_behind(head):
		return
	var dist := mech.global_position.distance_to(e.global_position)
	if dist > 120.0:
		return
	var p := cam.unproject_position(head)
	_hex(reticle, p, 28.0, HudStyle.c_warn() if dist > 8.0 else HudStyle.c_bad(), 3.0)
	HudStyle.draw_text(reticle, "%d m" % int(dist), p + Vector2(-60, 56), 20, Color(1, 1, 1), 120.0, HORIZONTAL_ALIGNMENT_CENTER)

func _draw_marker() -> void:
	var ob := get_node_or_null("/root/Objectives")
	if ob == null or not ob.marker_active or mech == null:
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var vp := marker.get_viewport_rect().size
	var wp: Vector3 = ob.marker_world_position()
	var dist := mech.global_position.distance_to(wp)
	var center := vp * 0.5
	var p := cam.unproject_position(wp)
	var behind := cam.is_position_behind(wp)
	var inner := Rect2(vp * SAFE + Vector2(40, 60), vp * (1.0 - 2.0 * SAFE) - Vector2(80, 120))
	var on_screen := not behind and inner.has_point(p)
	if not on_screen:
		var dir := (p - center)
		if behind:
			dir = -dir
		if dir.length() < 1.0:
			dir = Vector2.UP
		dir = dir.normalized()
		var k := minf(inner.size.x * 0.5 / maxf(absf(dir.x), 0.001), inner.size.y * 0.5 / maxf(absf(dir.y), 0.001))
		p = center + dir * k
		var tri := PackedVector2Array([p + dir * 20.0, p + dir.orthogonal() * 14.0 - dir * 10.0, p - dir.orthogonal() * 14.0 - dir * 10.0])
		marker.draw_colored_polygon(tri, HudStyle.c_gold())
		marker.draw_polyline(PackedVector2Array([tri[0], tri[1], tri[2], tri[0]]), Color(0, 0, 0, 0.9), 2.0)
	else:
		var d := PackedVector2Array([p + Vector2(0, -22), p + Vector2(16, 0), p + Vector2(0, 22), p + Vector2(-16, 0)])
		marker.draw_colored_polygon(d, HudStyle.c_gold())
		marker.draw_polyline(PackedVector2Array([d[0], d[1], d[2], d[3], d[0]]), Color(0, 0, 0, 0.9), 2.0)
	HudStyle.draw_text(marker, "%d m" % int(dist), p + Vector2(-60, 46 if on_screen else 36), 20, HudStyle.c_gold(), 120.0, HORIZONTAL_ALIGNMENT_CENTER)

func _draw_repair_ring() -> void:
	if parts == null or not parts.repairing:
		return
	var vp := repair_ring.get_viewport_rect().size
	var c := Vector2(vp.x * 0.5, vp.y * 0.5)
	var f := clampf(parts.repair_progress / parts.repair_time, 0.0, 1.0)
	repair_ring.draw_arc(c, 54.0, 0, TAU, 48, Color(0, 0, 0, 0.6), 12.0)
	repair_ring.draw_arc(c, 54.0, -PI * 0.5, -PI * 0.5 + TAU * f, 48, HudStyle.c_ok(), 8.0)
	HudStyle.draw_text(repair_ring, Loc.t("HUD_REPAIRING"), c + Vector2(-120, 100), 24, Color(1, 1, 1), 240.0, HORIZONTAL_ALIGNMENT_CENTER)
