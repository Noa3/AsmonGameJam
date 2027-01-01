class_name AnimeToon
extends RefCounted
## Builds materials for the anime look of people (Kite, NPCs). Mechs, world and airship stay
## realistic PBR. Usage:
##   var mat := AnimeToon.material(albedo_tex, light_map, AnimeToon.Kind.SKIN)
##   mesh.material_override = mat        # outline pass is attached as next_pass
## Placeholder (no textures yet): AnimeToon.flat(Color, Kind).

enum Kind { SKIN, CLOTH, HAIR, METAL }   # ramp rows; the light map's B channel picks the row

const SHADER := preload("res://assets/shaders/anime_character.gdshader")
const OUTLINE := preload("res://assets/shaders/anime_outline.gdshader")

static var _ramp: ImageTexture

## Ramp texture: x = light 0..1 (0 = shadow), y = material row. Each row is shadow tint ->
## lit white with a hard step in the middle and a faint second band, like cel shading.
static func default_ramp() -> ImageTexture:
	if _ramp != null:
		return _ramp
	var shadow := [Color(0.93, 0.74, 0.72), Color(0.66, 0.62, 0.80), Color(0.62, 0.62, 0.82), Color(0.55, 0.58, 0.72)]
	var width := 256
	var img := Image.create(width, 4, false, Image.FORMAT_RGBA8)
	for row in 4:
		var s: Color = shadow[row]
		var mid := s.lerp(Color.WHITE, 0.45)
		for x in width:
			var t := float(x) / float(width - 1)
			var c: Color
			if t < 0.05:
				c = s
			elif t < 0.5:
				c = s.lerp(mid, smoothstep(0.05, 0.5, t) * 0.35)
			else:
				c = Color.WHITE
			if t > 0.15 and t < 0.5:
				c = mid if t > 0.3 else s
			img.set_pixel(x, row, c)
	_ramp = ImageTexture.create_from_image(img)
	return _ramp

static func material(albedo: Texture2D, light_map: Texture2D = null, kind: Kind = Kind.CLOTH, outline: bool = true) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("albedo_tex", albedo)
	m.set_shader_parameter("ramp_tex", default_ramp())
	m.set_shader_parameter("material_id", float(kind))
	if light_map != null:
		m.set_shader_parameter("light_map", light_map)
		m.set_shader_parameter("has_light_map", true)
	if outline:
		var o := ShaderMaterial.new()
		o.shader = OUTLINE
		m.next_pass = o
	return m

## Untextured placeholder in a flat colour.
static func flat(color: Color, kind: Kind = Kind.CLOTH, outline: bool = true) -> ShaderMaterial:
	var m := material(null, null, kind, outline)
	m.set_shader_parameter("albedo_tint", color)
	return m

static func face(albedo: Texture2D, face_sdf: Texture2D, light_map: Texture2D = null) -> ShaderMaterial:
	var m := material(albedo, light_map, Kind.SKIN)
	m.set_shader_parameter("is_face", true)
	if face_sdf != null:
		m.set_shader_parameter("face_sdf", face_sdf)
	return m

## Eyes and glowing details: unlit layers so the scene light never greys them.
static func eye_layer(albedo: Texture2D, tint: Color = Color.WHITE) -> ShaderMaterial:
	var m := material(albedo, null, Kind.SKIN, false)
	m.set_shader_parameter("albedo_tint", tint)
	m.set_shader_parameter("unlit_amount", 1.0)
	return m

static func set_outline(m: ShaderMaterial, width: float, color: Color) -> void:
	var o := m.next_pass as ShaderMaterial
	if o != null:
		o.set_shader_parameter("outline_width", width)
		o.set_shader_parameter("outline_color", color)
