shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
// Needles, leaves, fern, grass and flowers: alpha cards on one atlas
// (assets/textures/foliage, rendered by blender/env/atlas.py).
//   COLOR.r  ambient occlusion (dark inside the crown)   COLOR.b  phase, one value per branch or tuft
//   COLOR.g  sway weight (0 = fixed to the ground)       COLOR.a  random value for the colour
// The normals of the cards point out of the crown, so a tree is lit as one body.

uniform sampler2D atlas_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
/// rg = normal, b = light that shines through
uniform sampler2D atlas_normal : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float alpha_cut : hint_range(0.05, 0.9) = 0.42;
uniform vec3 tint : source_color = vec3(1.0);
/// Second tone that single plants and branches drift to (dry or young growth).
uniform vec3 tint_b : source_color = vec3(0.84, 0.80, 0.62);
uniform float tint_mix : hint_range(0.0, 1.0) = 0.25;
uniform float normal_depth : hint_range(0.0, 2.0) = 0.8;
uniform float translucency : hint_range(0.0, 2.0) = 0.6;
uniform vec3 translucent_color : source_color = vec3(0.60, 0.68, 0.34);
/// Direction (x, z) in world space and strength of the wind in metres at weight 1.
uniform vec2 wind_direction = vec2(0.8, 0.6);
uniform float wind_strength : hint_range(0.0, 3.0) = 0.45;
uniform float wind_speed : hint_range(0.0, 4.0) = 1.0;
/// Extra push, for example below the thrusters of a mech: xyz position, w radius in metres.
uniform vec4 gust_point = vec4(0.0, -1000.0, 0.0, 0.0);
uniform float soot : hint_range(0.0, 1.0) = 0.0;
/// Per-instance fade by distance from the camera to the plant root, in metres (set by FoliageField.gd).
/// Both 0 disables it. ALPHA falls from 1 to 0 between start and end, so the cards thin out without popping.
uniform float fade_start = 0.0;
uniform float fade_end = 0.0;

varying float rnd;
varying float patch_tone;
varying float fade_k;

void vertex() {
	rnd = COLOR.a;
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float phase = COLOR.b * TAU;
	float t = TIME * wind_speed;
	vec2 dir = normalize(wind_direction + vec2(1e-4));
	// slow gusts travel over the land, every branch answers a little later
	float gust = 0.55 + 0.45 * sin(t * 0.55 - dot(root.xz, dir) * 0.11) * sin(t * 0.23 + root.x * 0.05);
	float swing = sin(t * 1.7 + phase + dot(wp.xz, dir) * 0.35) * 0.5 + 0.5;
	float flutter = sin(t * 6.1 + phase * 3.0 + dot(wp, vec3(1.3, 1.9, 1.1))) * 0.16;
	float w = COLOR.g * wind_strength * gust;
	vec3 push = vec3(dir.x, 0.0, dir.y) * (swing * 0.9 + flutter) * w;
	push.y -= (swing * 0.28 + flutter * 0.7) * w;
	if (gust_point.w > 0.0) {
		vec3 d = wp - gust_point.xyz;
		float f = 1.0 - smoothstep(0.0, gust_point.w, length(d));
		push += normalize(d + vec3(1e-4)) * vec3(1.0, 0.25, 1.0) * f * f * COLOR.g * 1.2;
	}
	VERTEX += push * mat3(MODEL_MATRIX) / max(dot(MODEL_MATRIX[0].xyz, MODEL_MATRIX[0].xyz), 1e-4);
	patch_tone = sin(root.x * 0.13 + 1.7) * sin(root.z * 0.11 + 0.6) * 0.5 + 0.5;
	fade_k = fade_end > 0.0 ? 1.0 - smoothstep(fade_start, fade_end, distance(root, CAMERA_POSITION_WORLD)) : 1.0;
}

void fragment() {
	vec4 tex = texture(atlas_albedo, UV);
	vec3 nm = texture(atlas_normal, UV).xyz;
	// pale grey bark and flowers keep their own colour
	float green = smoothstep(0.0, 0.05, tex.g - max(tex.b, tex.r * 0.80));
	float drift = clamp((rnd * 0.65 + patch_tone * 0.35) * tint_mix * 1.6, 0.0, 1.0) * green;
	vec3 col = tex.rgb * mix(vec3(1.0), tint, green) * mix(vec3(1.0), tint_b * 1.35, drift);
	float ao = COLOR.r;
	col *= mix(0.42, 1.06, ao) * mix(0.84, 1.14, rnd);
	col = mix(col, vec3(0.020, 0.0185, 0.0175) * mix(0.6, 1.6, rnd), soot * 0.85);
	ALBEDO = col;
	ROUGHNESS = 0.82;
	SPECULAR = 0.25;
	AO = ao;
	AO_LIGHT_AFFECT = 0.35;
	NORMAL_MAP = vec3(nm.xy, 1.0);
	NORMAL_MAP_DEPTH = normal_depth;
	// keep the soft crown normals on both sides of a card
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	BACKLIGHT = col * translucent_color * translucency * nm.z * ao * 2.2 * (1.0 - soot);
	ALPHA = tex.a * fade_k;
	ALPHA_SCISSOR_THRESHOLD = alpha_cut;
	ALPHA_ANTIALIASING_EDGE = 0.28;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(atlas_albedo, 0));
}
