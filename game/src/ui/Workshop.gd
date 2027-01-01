class_name Workshop
extends Control
## Workshop (GDD §10): pick a slot, choose between the standard part and the boss parts you own,
## and recolour the mech. Everything saves at once through SaveSystem (equipped / colors).
## Hick's Law: at most 4 choices per slot. Live 3D preview in a SubViewport.
## Open it from the main menu or between missions:  add_child(Workshop.new()); connect `closed`.

signal closed

const SLOT_KEYS := ["HELM", "TORSO", "L_SHOULDER", "R_SHOULDER", "L_ARM", "R_ARM", "L_LEG", "R_LEG"]
const PALETTE: Array[Color] = [Color("#EDE3C7"), Color("#D9A833"), Color("#C8463C"), Color("#3C7CC8"), Color("#3FA66B"), Color("#7B4FC8"), Color("#2B2F36"), Color("#E8E8EE")]

var _slot: int = -1
var _slot_buttons: Array[Button] = []
var _options_box: VBoxContainer
var _preview_mech: MechBody
var _pivot: Node3D
var _first: Button
var _mech_buttons: Array[Button] = []

func _ready() -> void:
	Loc.install()
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.06, 0.1, 0.97)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right"]:
		margin.add_theme_constant_override("margin_" + side, 96)
	for side in ["top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 60)
	add_child(margin)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 12)
	margin.add_child(col)
	col.add_child(HudStyle.make_label(Loc.t("WS_TITLE"), 56, HudStyle.c_gold()))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 30)
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	col.add_child(row)
	row.add_child(_build_preview())
	row.add_child(_build_slots())
	row.add_child(_build_right())
	var back := Button.new()
	back.text = Loc.t("MENU_BACK")
	UiInput.style_button(back)
	back.pressed.connect(func(): closed.emit())
	col.add_child(back)
	_refresh_slots()
	_refresh_mech_buttons()
	_first.call_deferred("grab_focus")

func _sv() -> Node:
	return get_node("/root/SaveSystem")

func _build_preview() -> Control:
	var svc := SubViewportContainer.new()
	svc.custom_minimum_size = Vector2(440, 560)
	svc.stretch = true
	var vp := SubViewport.new()
	vp.size = Vector2i(440, 560)
	vp.own_world_3d = true
	vp.transparent_bg = false
	svc.add_child(vp)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.07, 0.09, 0.14)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.65, 0.8)
	vp.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, 40, 0)
	vp.add_child(sun)
	_pivot = Node3D.new()
	vp.add_child(_pivot)
	_spawn_preview()
	_cam = Camera3D.new()
	_cam.fov = 38.0
	vp.add_child(_cam)
	_frame_camera()
	return svc

var _cam: Camera3D

func _spawn_preview() -> void:
	if _preview_mech != null:
		_preview_mech.queue_free()
	var cls: Script = Klinge
	match str(_sv().data.get("mech", "klinge")):
		"falke": cls = Falke
		"bastion": cls = Bastion
	_preview_mech = cls.new()
	_preview_mech.external_input = true
	_pivot.add_child(_preview_mech)
	_preview_mech.set_physics_process(false)
	_apply_colors()

func _frame_camera() -> void:
	var h := _preview_mech.height_m
	_cam.look_at_from_position(Vector3(0, h * 0.6, h * 1.9), Vector3(0, h * 0.5, 0))

func _set_mech(id: String) -> void:
	_sv().data["mech"] = id
	_sv().save_game()
	_spawn_preview()
	_frame_camera()
	_refresh_mech_buttons()

func _refresh_mech_buttons() -> void:
	var ids := ["klinge", "falke", "bastion"]
	for i in 3:
		var on: bool = str(_sv().data.get("mech", "klinge")) == ids[i]
		_mech_buttons[i].add_theme_color_override("font_color", HudStyle.c_gold() if on else Color(1, 1, 1))
		_mech_buttons[i].text = ("✓ " if on else "") + Loc.t("MECH_" + ids[i])

func _apply_colors() -> void:
	var c: Dictionary = _sv().data.get("colors", {})
	_preview_mech.set_colors(Color(c.get("primary", "#EDE3C7")), Color(c.get("accent", "#D9A833")))

func _process(delta: float) -> void:
	if _pivot != null:
		_pivot.rotate_y(delta * 0.5)

func _build_slots() -> Control:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	v.add_child(HudStyle.make_label(Loc.t("WS_PARTS"), 26, HudStyle.c_gold()))
	for i in 8:
		var b := Button.new()
		UiInput.style_button(b, 22)
		b.custom_minimum_size = Vector2(420, 48)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.pressed.connect(_select_slot.bind(i))
		v.add_child(b)
		_slot_buttons.append(b)
	_first = _slot_buttons[0]
	return v

func _build_right() -> Control:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_child(HudStyle.make_label(Loc.t("WS_MECH"), 26, HudStyle.c_gold()))
	var mr := HBoxContainer.new()
	for id in ["klinge", "falke", "bastion"]:
		var mb := Button.new()
		UiInput.style_button(mb, 20)
		mb.custom_minimum_size = Vector2(250, 48)
		mb.pressed.connect(_set_mech.bind(id))
		mr.add_child(mb)
		_mech_buttons.append(mb)
	v.add_child(mr)
	_options_box = VBoxContainer.new()
	_options_box.add_theme_constant_override("separation", 8)
	v.add_child(_options_box)
	v.add_child(HudStyle.make_label(Loc.t("WS_COLORS"), 26, HudStyle.c_gold()))
	for pair in [["primary", "WS_PRIMARY"], ["accent", "WS_ACCENT"]]:
		v.add_child(HudStyle.make_label(Loc.t(pair[1]), 20))
		var r := HBoxContainer.new()
		for col in PALETTE:
			var b := Button.new()
			b.custom_minimum_size = Vector2(44, 44)
			var sb := StyleBoxFlat.new()
			sb.bg_color = col
			sb.set_border_width_all(2)
			sb.border_color = Color(1, 1, 1, 0.5)
			var f := sb.duplicate()
			f.border_color = HudStyle.c_gold()
			f.set_border_width_all(5)
			b.add_theme_stylebox_override("normal", sb)
			b.add_theme_stylebox_override("hover", f)
			b.add_theme_stylebox_override("focus", f)
			b.add_theme_stylebox_override("pressed", f)
			b.pressed.connect(_set_color.bind(pair[0], col))
			r.add_child(b)
		v.add_child(r)
	return v

func _set_color(which: String, col: Color) -> void:
	var c: Dictionary = _sv().data["colors"]
	c[which] = "#" + col.to_html(false).to_upper()
	_sv().save_game()
	_apply_colors()

func _slot_title(i: int) -> String:
	var pid: String = _sv().data["equipped"].get(str(i), "")
	var part := Loc.t("REWARD_" + pid) if pid != "" else Loc.t("WS_STANDARD")
	return "%s: %s" % [Loc.t("PART_" + SLOT_KEYS[i]), part]

func _refresh_slots() -> void:
	for i in 8:
		var equipped: bool = _sv().data["equipped"].has(str(i))
		_slot_buttons[i].text = _slot_title(i)
		_slot_buttons[i].add_theme_color_override("font_color", HudStyle.c_gold() if equipped else Color(1, 1, 1))

## Choices for a slot: the standard part plus owned boss parts (max 4).
func options_for(slot: int) -> Array:
	var out: Array = [{"part_id": &"", "name": Loc.t("WS_STANDARD"), "desc": ""}]
	for pid: String in _sv().data["inventory"]:
		var info := BossRewards.find_part(StringName(pid))
		if not info.is_empty() and int(info["slot"]) == slot and out.size() < 4:
			out.append({"part_id": StringName(pid), "name": Loc.t("REWARD_" + pid), "desc": Loc.t("REWARD_DESC_" + pid)})
	return out

func _select_slot(i: int) -> void:
	_slot = i
	for c in _options_box.get_children():
		c.queue_free()
	_options_box.add_child(HudStyle.make_label(Loc.t("PART_" + SLOT_KEYS[i]), 26, HudStyle.c_gold()))
	var opts := options_for(i)
	var cur: String = _sv().data["equipped"].get(str(i), "")
	var first_btn: Button = null
	for o: Dictionary in opts:
		var b := Button.new()
		var is_cur: bool = String(o["part_id"]) == cur
		b.text = "%s%s" % [o["name"], ("  ✓ " + Loc.t("WS_EQUIPPED")) if is_cur else ""]
		UiInput.style_button(b, 22)
		b.custom_minimum_size = Vector2(520, 48)
		b.pressed.connect(_equip.bind(i, o["part_id"]))
		_options_box.add_child(b)
		if o["desc"] != "":
			var d := HudStyle.make_label(o["desc"], 18, Color(0.85, 0.9, 1))
			d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			d.custom_minimum_size = Vector2(520, 0)
			_options_box.add_child(d)
		if first_btn == null:
			first_btn = b
	if opts.size() == 1:
		var n := HudStyle.make_label(Loc.t("WS_NO_BOSS_PARTS"), 18, Color(0.85, 0.9, 1))
		n.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		n.custom_minimum_size = Vector2(520, 0)
		_options_box.add_child(n)
	first_btn.call_deferred("grab_focus")

func _equip(slot: int, part_id: StringName) -> void:
	if part_id == &"":
		_sv().unequip_slot(slot as MechPartData.SlotType)
	else:
		_sv().equip(part_id)
	_refresh_slots()
	_select_slot(slot)

func _unhandled_input(event: InputEvent) -> void:
	if visible and (event.is_action_pressed(&"ui_cancel") or event.is_action_pressed(&"pause")):
		get_viewport().set_input_as_handled()
		closed.emit()
