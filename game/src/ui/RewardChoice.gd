class_name RewardChoice
extends CanvasLayer
## Boss reward screen (docs/BOSS-REWARDS.md): two parts side by side, one short line each,
## pick ONE, it is saved and equipped at once. Final per playthrough.
##   var rc := RewardChoice.open(self, &"iron_paladin"); await rc.chosen
## Returns null if there is nothing to choose (already chosen / unknown boss).
## Pauses the tree while open. Gamepad: left/right moves between the two cards, A takes it.

signal chosen(part_id: StringName)

const SLOT_KEYS := ["HELM", "TORSO", "L_SHOULDER", "R_SHOULDER", "L_ARM", "R_ARM", "L_LEG", "R_LEG"]

var boss: StringName
var _buttons: Array[Button] = []

static func open(parent: Node, boss_id: StringName) -> RewardChoice:
	var opts := BossRewards.options(boss_id)
	var sv: Node = parent.get_node("/root/SaveSystem")
	if opts.is_empty() or sv.data["rewards"].has(String(boss_id)):
		return null
	var rc := RewardChoice.new()
	rc.boss = boss_id
	parent.add_child(rc)
	return rc

func _init() -> void:
	layer = 80
	process_mode = Node.PROCESS_MODE_ALWAYS

func _ready() -> void:
	Loc.install()
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var dim := ColorRect.new()
	dim.color = Color(0, 0.01, 0.03, 0.85)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 18)
	center.add_child(col)
	var title := HudStyle.make_label(Loc.t("REWARD_TITLE"), 56, HudStyle.c_gold())
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(title)
	var sub := HudStyle.make_label(Loc.t("REWARD_SUB"), 24)
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(sub)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 40)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	col.add_child(row)
	for o: Dictionary in BossRewards.options(boss):
		row.add_child(_card(o))
	_buttons[0].call_deferred("grab_focus")

func _card(o: Dictionary) -> Control:
	var pid := String(o["part_id"])
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", HudStyle.panel_style(0.92, HudStyle.c_gold()))
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	p.add_child(v)
	var name_l := HudStyle.make_label(Loc.t("REWARD_" + pid), 40, HudStyle.c_gold())
	name_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(name_l)
	var slot_l := HudStyle.make_label(Loc.t("REWARD_SLOT", {"slot": Loc.t("PART_" + SLOT_KEYS[int(o["slot"])])}), 22, Color(0.85, 0.9, 1))
	slot_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(slot_l)
	var d := HudStyle.make_label(Loc.t("REWARD_DESC_" + pid), 26)
	d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	d.custom_minimum_size = Vector2(520, 130)
	d.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(d)
	var b := Button.new()
	b.text = Loc.t("REWARD_TAKE")
	UiInput.style_button(b)
	b.custom_minimum_size = Vector2(420, 64)
	b.pressed.connect(_take.bind(StringName(pid)))
	v.add_child(b)
	_buttons.append(b)
	return p

func _take(part_id: StringName) -> void:
	var sv := get_node("/root/SaveSystem")
	if sv.choose_reward(boss, part_id):
		get_tree().paused = false
		chosen.emit(part_id)
		queue_free()
