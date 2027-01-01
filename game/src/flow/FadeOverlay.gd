class_name FadeOverlay
extends CanvasLayer
## Lives under the root so it survives scene changes. Fades to a colour, swaps the scene,
## fades back. Used for every hand-off in the start flow (title -> intro -> drop -> mission).

var _rect: ColorRect
var busy: bool = false

func _init() -> void:
	name = "FadeOverlay"
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	_rect = ColorRect.new()
	_rect.color = Color(0, 0, 0, 0)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_rect)

func transition(path: String, color: Color, t_out: float, t_in: float) -> void:
	if busy:
		return
	busy = true
	var tree := get_tree()
	var c := color
	c.a = 0.0
	_rect.color = c
	var tw := create_tween()
	tw.tween_property(_rect, "color:a", 1.0, maxf(t_out, 0.01))
	await tw.finished
	Engine.time_scale = 1.0
	tree.change_scene_to_file(path)
	await tree.process_frame
	await tree.process_frame
	var tw2 := create_tween()
	tw2.tween_property(_rect, "color:a", 0.0, maxf(t_in, 0.01))
	await tw2.finished
	busy = false
