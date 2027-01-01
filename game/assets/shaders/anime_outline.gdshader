shader_type spatial;
render_mode cull_front, unshaded, shadows_disabled;
// Inverted-hull outline for anime_character.gdshader. Needs a closed mesh; line width comes
// from vertex COLOR.r (1 = full width, 0 = none, e.g. on eyelids). Width is in metres at ~2 m
// and grows gently with distance so lines stay readable in wide shots without getting fat.

uniform float outline_width : hint_range(0.0, 0.05) = 0.006;
uniform vec4 outline_color : source_color = vec4(0.09, 0.05, 0.07, 1.0);
uniform float distance_scale : hint_range(0.0, 1.0) = 0.5;

void vertex() {
	vec4 pos = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	vec3 n = normalize(mat3(MODELVIEW_MATRIX) * NORMAL);
	float d = max(-pos.z, 0.1);
	float w = outline_width * COLOR.r * mix(1.0, clamp(d / 2.0, 1.0, 6.0), distance_scale);
	pos.xyz += n * w;
	POSITION = PROJECTION_MATRIX * pos;
}

void fragment() {
	ALBEDO = outline_color.rgb;
}
