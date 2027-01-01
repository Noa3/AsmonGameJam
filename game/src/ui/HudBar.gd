class_name HudBar
extends Control
## One resource bar: dark backing, coloured fill, white "ghost" trail when the value drops
## (so a hit is visible even in a small stream window), 10 % ticks, warning stripes when low
## (shape cue, not color only), label left, number right.

var label_text: String = ""
var color: Color = Color(0.3, 0.9, 0.8)
var value: float = 1.0
var max_value: float = 1.0
var ghost: float = 1.0
var low_below: float = 0.25
var show_number: bool = true
var font_size: int = 22

func set_value(v: float, m: float) -> void:
	max_value = maxf(m, 0.001)
	value = clampf(v, 0.0, max_value)
	if ghost < value:
		ghost = value
	queue_redraw()

func ratio() -> float:
	return value / max_value

func is_low() -> bool:
	return ratio() <= low_below

func _process(delta: float) -> void:
	if ghost > value:
		ghost = maxf(value, ghost - max_value * 0.5 * delta)
		queue_redraw()
	if is_low():
		queue_redraw()   # blinking

func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	draw_rect(r, Color(0.02, 0.03, 0.05, 0.75))
	var inner := r.grow(-3)
	var gw := inner.size.x * ghost / max_value
	draw_rect(Rect2(inner.position, Vector2(gw, inner.size.y)), Color(1, 1, 1, 0.55))
	var fw := inner.size.x * ratio()
	var col := color
	if is_low():
		var blink := 0.5 + 0.5 * sin(Time.get_ticks_msec() * 0.012)
		col = color.lerp(HudStyle.c_bad(), 0.6 + 0.4 * blink)
	draw_rect(Rect2(inner.position, Vector2(fw, inner.size.y)), col)
	if is_low() and fw > 2.0:
		var x := inner.position.x
		while x + inner.size.y < inner.position.x + fw:
			draw_line(Vector2(x, inner.end.y), Vector2(x + inner.size.y, inner.position.y), Color(0, 0, 0, 0.35), 3.0)
			x += 14.0
	for i in range(1, 10):
		var x2 := inner.position.x + inner.size.x * i / 10.0
		draw_line(Vector2(x2, inner.end.y - 6), Vector2(x2, inner.end.y), Color(0, 0, 0, 0.5), 2.0)
	draw_rect(r, Color(1, 1, 1, 0.55), false, 2.0)
	HudStyle.draw_text(self, label_text, Vector2(10, size.y * 0.5 + font_size * 0.36), font_size, Color(1, 1, 1))
	if show_number:
		HudStyle.draw_text(self, str(int(round(value))), Vector2(0, size.y * 0.5 + font_size * 0.36), font_size, Color(1, 1, 1), size.x - 10, HORIZONTAL_ALIGNMENT_RIGHT)
