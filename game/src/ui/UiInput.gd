class_name UiInput
extends RefCounted
## Menu-related input actions, registered at runtime like MechInput.

static func ensure_actions() -> void:
	if not InputMap.has_action(&"pause"):
		InputMap.add_action(&"pause", 0.2)
		var k := InputEventKey.new()
		k.physical_keycode = KEY_ESCAPE
		InputMap.action_add_event(&"pause", k)
		var j := InputEventJoypadButton.new()
		j.button_index = JOY_BUTTON_START
		InputMap.action_add_event(&"pause", j)

## Adds a big, high-contrast button style to a Button (same look in every menu).
static func style_button(b: Button, size: int = 28) -> void:
	b.add_theme_font_size_override("font_size", size)
	b.custom_minimum_size = Vector2(420, 58)
	var normal := HudStyle.panel_style(0.85, Color(1, 1, 1, 0.35))
	var hover := HudStyle.panel_style(0.95, HudStyle.c_gold())
	hover.set_border_width_all(4)
	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("focus", hover)
	b.add_theme_stylebox_override("pressed", hover)
	b.add_theme_color_override("font_color", Color(1, 1, 1))
	b.add_theme_color_override("font_focus_color", HudStyle.c_gold())
	b.add_theme_color_override("font_hover_color", HudStyle.c_gold())
