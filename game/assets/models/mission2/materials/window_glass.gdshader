shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_burley, specular_schlick_ggx;
// Old works glass: thin, wavy, dusty and streaked by rain. One sheet per pane, seen from both sides.
//   UV  metres on the pane   COLOR.r  ambient occlusion   COLOR.a  random value per group of panes
// Lets the sky and the sun through (blended surfaces cast no shadow). It never glows by itself.

/// 0 freshly cleaned, 1 blind with soot.
uniform float grime : hint_range(0.0, 1.0) = 0.5;
uniform vec3 glass_color : source_color = vec3(0.20, 0.25, 0.22);
uniform vec3 dust_color : source_color = vec3(0.36, 0.33, 0.28);

varying flat float piece;

void vertex() {
	piece = COLOR.a;
}

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	float far = smoothstep(0.02, 0.10, max(fwidth(UV.x), fwidth(UV.y)));
	float cloud = noise(UV * 0.9 + piece * 9.0) * 0.6 + noise(UV * 3.7 + piece * 5.0) * 0.4;
	float run = mix(noise(vec2(UV.x * 26.0, UV.y * 1.3)), 0.5, far);
	float speck = mix(noise(UV * 70.0), 0.5, far);
	float dirt = clamp(grime * (0.35 + 0.55 * cloud + 0.35 * run * run + 0.15 * speck + 0.45 * (piece - 0.3)) + (1.0 - COLOR.r) * 0.45, 0.0, 1.0);
	vec2 wave = vec2(noise(UV * 2.3 + piece * 31.0), noise(UV * 2.3 + 17.0 + piece * 31.0)) - 0.5;
	// the soot sits on the inner side: seen from the front (outside) it lies behind clear glass
	float outside = FRONT_FACING ? 1.0 : 0.0;
	ALBEDO = mix(glass_color * 0.25, dust_color, dirt) * mix(1.0, 0.34, outside);
	ALPHA = clamp(mix(0.16, 0.80, dirt) + 0.10 * outside, 0.0, 0.95);
	ROUGHNESS = mix(mix(0.05, 0.70, dirt * dirt), mix(0.04, 0.22, run * dirt), outside);
	METALLIC = 0.0;
	SPECULAR = 0.65;
	BACKLIGHT = dust_color * dirt * 0.8;
	NORMAL = normalize(NORMAL + vec3(wave * 0.035 * (1.0 - far), 0.0));
}
