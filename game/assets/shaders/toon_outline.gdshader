shader_type spatial;
render_mode cull_front, diffuse_lambert, specular_disabled;
// Ink line of the anime characters: next pass of every toon material. Inverted hull, drawn in a darker tone
// of the local colour. Width = COLOR.a of the model, kept between two sizes in the world and steady in pixels.

#include "toon_filmic.gdshaderinc"

uniform vec3 ink_tint : source_color = vec3(0.44, 0.30, 0.48);
uniform float filmic_match : hint_range(0.0, 1.0) = 0.85;
uniform float width_px : hint_range(0.0, 8.0) = 1.35;
/// Limits in millimetres, so that the line neither swallows a close face nor a distant figure.
uniform float min_mm : hint_range(0.0, 5.0) = 0.30;
uniform float max_mm : hint_range(0.0, 20.0) = 5.5;

varying vec3 ink;

void vertex() {
	ink = scene_color(COLOR.rgb, filmic_match, 1.0) * ink_tint + vec3(0.004, 0.002, 0.005);
	vec4 p = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	vec3 n = normalize(MODELVIEW_NORMAL_MATRIX * NORMAL);
	float px = 2.0 * -p.z / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y) * (VIEWPORT_SIZE.y / 1080.0);
	float w = clamp(width_px * px, min_mm * 0.001, max_mm * 0.001) * COLOR.a;
	p.xyz += n * w;
	p.xyz += normalize(p.xyz) * mix(0.006, 0.0012, smoothstep(0.0, 0.3, COLOR.a));  // behind the surface: no ink on flat seams
	POSITION = PROJECTION_MATRIX * p;
}

void fragment() {
	ALBEDO = ink;
	AO = 0.4;
	SPECULAR = 0.0;
	ROUGHNESS = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz * 0.65 + normalize(VIEW) * 0.75);
}

void light() {
	DIFFUSE_LIGHT += LIGHT_COLOR / PI * 0.20 * (LIGHT_IS_DIRECTIONAL ? 1.0 : ATTENUATION);
}
