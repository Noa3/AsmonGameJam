class_name PartsDiagram
extends Control
## Small mech figure showing the condition of all 8 parts (GDD §13 + Noa's part damage).
## INTACT: pale with outline. DAMAGED: amber + diagonal hatching. BROKEN: red + cross.
## Shape patterns mean it is readable without color. A damaged part also pulses briefly.

const S := MechPartData.SlotType

const RECTS := {
	S.HELM: Rect2(47, 0, 26, 24),
	S.TORSO: Rect2(38, 28, 44, 48),
	S.L_SHOULDER: Rect2(14, 28, 22, 18),
	S.R_SHOULDER: Rect2(84, 28, 22, 18),
	S.L_ARM: Rect2(12, 50, 22, 50),
	S.R_ARM: Rect2(86, 50, 22, 50),
	S.L_LEG: Rect2(37, 80, 22, 66),
	S.R_LEG: Rect2(61, 80, 22, 66),
}

var conditions: Dictionary = {}   ## slot -> MechParts.Condition
var flash: Dictionary = {}        ## slot -> seconds left
var boss_slots: Dictionary = {}   ## slot -> true (gold trim)

func _init() -> void:
	custom_minimum_size = Vector2(120, 150)
	size = custom_minimum_size
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	for s in RECTS:
		conditions[s] = 0

func set_condition(slot: int, cond: int) -> void:
	if conditions.get(slot, 0) != cond and cond != 0:
		flash[slot] = 1.0
	conditions[slot] = cond
	queue_redraw()

func _process(delta: float) -> void:
	var dirty := false
	for s in flash.keys():
		flash[s] -= delta
		dirty = true
		if flash[s] <= 0.0:
			flash.erase(s)
	if dirty:
		queue_redraw()

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), HudStyle.c_panel())
	var off := Vector2(0, 2)
	for slot in RECTS:
		var r: Rect2 = RECTS[slot]
		r.position += off
		var cond: int = conditions.get(slot, 0)
		var fill := Color(0.78, 0.86, 0.92, 0.85)
		if cond == 1:
			fill = HudStyle.c_warn()
		elif cond == 2:
			fill = HudStyle.c_bad()
		if flash.has(slot) and int(Time.get_ticks_msec() / 90) % 2 == 0:
			fill = Color(1, 1, 1)
		draw_rect(r, fill)
		if cond == 1:
			var x := r.position.x - r.size.y
			while x < r.end.x:
				var a := Vector2(maxf(x, r.position.x), r.end.y - maxf(0.0, r.position.x - x))
				var b := Vector2(minf(x + r.size.y, r.end.x), r.position.y + maxf(0.0, x + r.size.y - r.end.x))
				draw_line(a, b, Color(0, 0, 0, 0.55), 2.5)
				x += 8.0
		elif cond == 2:
			draw_line(r.position, r.end, Color(0, 0, 0, 0.85), 3.0)
			draw_line(Vector2(r.end.x, r.position.y), Vector2(r.position.x, r.end.y), Color(0, 0, 0, 0.85), 3.0)
		draw_rect(r, HudStyle.c_gold() if boss_slots.get(slot, false) else Color(0, 0, 0, 0.9), false, 2.0)
