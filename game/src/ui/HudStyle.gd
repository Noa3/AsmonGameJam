class_name HudStyle
extends RefCounted
## Colors and text helpers shared by every HUD/menu element.
## Everything has a dark backing and an outline so it stays readable on stream
## (compression, bright sky, small video windows). Minimum font size 18.

const FONT_MIN := 18

static func cb() -> bool:
	var s: Node = null
	var ml := Engine.get_main_loop()
	if ml is SceneTree:
		s = (ml as SceneTree).root.get_node_or_null("Settings")
	return s != null and s.colorblind

static func c_ap() -> Color: return Color(0.25, 0.55, 1.0) if cb() else Color(0.30, 0.90, 0.80)
static func c_thrust() -> Color: return Color(1.0, 0.62, 0.0) if cb() else Color(1.0, 0.78, 0.2)
static func c_mana() -> Color: return Color(0.9, 0.35, 0.8) if cb() else Color(0.72, 0.48, 1.0)
static func c_bad() -> Color: return Color(1.0, 0.35, 0.2)
static func c_warn() -> Color: return Color(1.0, 0.8, 0.2)
static func c_ok() -> Color: return Color(0.85, 0.95, 1.0)
static func c_text() -> Color: return Color(1, 1, 1)
static func c_panel() -> Color: return Color(0.03, 0.05, 0.08, 0.72)
static func c_gold() -> Color: return Color(0.95, 0.76, 0.3)

static func style_label(l: Label, size: int = 22, color: Color = Color(1, 1, 1)) -> void:
	l.add_theme_font_size_override("font_size", maxi(size, FONT_MIN))
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.95))
	l.add_theme_constant_override("outline_size", 6)

static func make_label(text: String, size: int = 22, color: Color = Color(1, 1, 1)) -> Label:
	var l := Label.new()
	l.text = text
	style_label(l, size, color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

static func panel_style(alpha: float = 0.72, border: Color = Color(1, 1, 1, 0.25)) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.03, 0.05, 0.08, alpha)
	sb.border_color = border
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(6)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	return sb

static func draw_text(ci: CanvasItem, text: String, pos: Vector2, size: int, color: Color, width: float = -1.0, align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_LEFT) -> void:
	var font := ThemeDB.fallback_font
	size = maxi(size, FONT_MIN)
	ci.draw_string_outline(font, pos, text, align, width, size, 6, Color(0, 0, 0, 0.95))
	ci.draw_string(font, pos, text, align, width, size, color)
