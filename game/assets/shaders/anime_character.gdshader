shader_type spatial;
render_mode specular_disabled, cull_back;
// Anime cel shader for Kite and NPCs ("only people are anime", GDD §2). Style reference only.
// It reacts to the REAL scene lights (colour, energy, shadows, ambient) through a toon ramp, so
// people sit inside the realistic world instead of looking pasted on. See docs/ANIME-SHADER.md.
//
// Inputs (modelling list v1.6):
//   albedo_tex  flat painted colour, no baked light
//   light_map   R = specular mask   G = shadow bias (0.5 neutral)   B = material id / 3 (grey 0, 85, 170, 255)
//   face_sdf    face shadow threshold map (light from the character's right; mirrored for left)
//   vertex COLOR.r = outline width (used by anime_outline.gdshader, closed mesh)

group_uniforms base;
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform vec4 albedo_tint : source_color = vec4(1.0);
uniform bool has_light_map = false;
uniform sampler2D light_map : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform float material_id = 0.0;         // used when there is no light map
uniform sampler2D ramp_tex : source_color, filter_linear, repeat_disable;
uniform int ramp_rows = 4;
uniform sampler2D emission_tex : source_color, hint_default_black;
uniform float emission_energy = 1.0;

group_uniforms shading;
uniform float shadow_center : hint_range(0.0, 1.0) = 0.5;   // where the terminator sits
uniform float shadow_softness : hint_range(0.001, 0.3) = 0.03;
uniform float ambient_floor : hint_range(0.0, 1.0) = 0.35;  // painterly shadow colour, added to real ambient

group_uniforms scene_light;
uniform float light_influence : hint_range(0.0, 1.0) = 0.75; // 0 = fixed white light, 1 = full scene light
uniform float max_light : hint_range(0.5, 3.0) = 1.35;      // stops a HDR sun from blowing out the cel look
uniform float shadow_receive : hint_range(0.0, 1.0) = 0.85; // how much cast shadows darken

group_uniforms specular;
uniform float spec_size : hint_range(0.0, 1.0) = 0.15;
uniform float spec_strength : hint_range(0.0, 2.0) = 0.6;
uniform vec4 spec_color : source_color = vec4(1.0, 0.96, 0.9, 1.0);

group_uniforms rim;
uniform float rim_strength : hint_range(0.0, 2.0) = 0.5;
uniform float rim_width : hint_range(0.01, 1.0) = 0.35;

group_uniforms face;
uniform bool is_face = false;
uniform sampler2D face_sdf : hint_default_white, filter_linear, repeat_disable;
uniform vec3 face_forward = vec3(0.0, 0.0, -1.0);  // world space, set by AnimeFaceDriver
uniform vec3 face_right = vec3(1.0, 0.0, 0.0);
uniform float face_softness : hint_range(0.001, 0.2) = 0.04;

group_uniforms special;
uniform float unlit_amount : hint_range(0.0, 1.0) = 0.0;   // 1 for eye layers and glow

varying vec3 v_face_fwd;
varying vec3 v_face_right;
varying vec3 v_lm;         // x spec mask, y shadow bias, z ramp row (0..1)
varying vec2 v_uv;

void vertex() {
	v_face_fwd = normalize((VIEW_MATRIX * vec4(face_forward, 0.0)).xyz);
	v_face_right = normalize((VIEW_MATRIX * vec4(face_right, 0.0)).xyz);
}

vec3 ramp_color(float x, float row_id) {
	float rows = float(max(ramp_rows, 1));
	float v = (clamp(floor(row_id * max(rows - 1.0, 1.0) + 0.5), 0.0, rows - 1.0) + 0.5) / rows;
	return texture(ramp_tex, vec2(clamp(x, 0.0, 1.0), v)).rgb;
}

void fragment() {
	vec4 a = texture(albedo_tex, UV) * albedo_tint;
	ALBEDO = a.rgb;
	ALPHA = a.a;
	ROUGHNESS = 1.0;
	float spec_mask = 0.0;
	float bias = 0.5;
	float row = material_id / max(float(ramp_rows - 1), 1.0);   // B channel = id / 3
	if (has_light_map) {
		vec3 lm = texture(light_map, UV).rgb;
		spec_mask = lm.r;
		bias = lm.g;
		row = lm.b;
	}
	v_lm = vec3(spec_mask, bias, row);
	v_uv = UV;
	// painterly shadow colour = ramp's darkest entry, fed in as a floor so that
	// several lights never double it (per-light code adds only the lit difference)
	vec3 dark = ramp_color(0.0, row);
	EMISSION = a.rgb * dark * ambient_floor * (1.0 - unlit_amount);
	EMISSION += texture(emission_tex, UV).rgb * emission_energy;
	EMISSION += a.rgb * unlit_amount;
	// ALBEDO is multiplied by diffuse light; unlit parts must not be darkened twice
	ALBEDO *= (1.0 - unlit_amount);
}

void light() {
	vec3 n = normalize(NORMAL);
	vec3 l = normalize(LIGHT);
	float ndl = dot(n, l);
	float lit;
	if (is_face) {
		vec3 f = normalize(v_face_fwd);
		vec3 r = normalize(v_face_right);
		float lf = dot(l, f);
		float lr = dot(l, r);
		float ang = atan(abs(lr), max(lf, 0.0001)) / 1.5708;
		vec2 fuv = v_uv;
		if (lr < 0.0) fuv.x = 1.0 - fuv.x;
		float t = texture(face_sdf, fuv).r;
		lit = smoothstep(ang - face_softness, ang + face_softness, t) * step(0.0, lf);
	} else {
		float x = ndl * 0.5 + 0.5 + (v_lm.y - 0.5) * 0.6;
		lit = smoothstep(shadow_center - shadow_softness, shadow_center + shadow_softness, x);
	}
	// cast shadows from the real light (ATTENUATION holds distance falloff and shadow map)
	float att = clamp(ATTENUATION, 0.0, 1.0);
	float shadowed = mix(1.0, att, shadow_receive);
	float k = lit * shadowed;
	vec3 col = ramp_color(mix(0.0, 1.0, k), v_lm.z) - ramp_color(0.0, v_lm.z);
	vec3 lc = LIGHT_COLOR / 3.14159265;
	lc = mix(vec3(1.0), min(lc, vec3(max_light)), light_influence);
	DIFFUSE_LIGHT += max(col, vec3(0.0)) * lc * (1.0 - unlit_amount);
	// stylised hard specular, gated by the light map
	vec3 h = normalize(l + normalize(VIEW));
	float hd = max(dot(n, h), 0.0);
	float s = smoothstep(1.0 - spec_size - 0.02, 1.0 - spec_size + 0.02, hd) * step(0.0, ndl);
	DIFFUSE_LIGHT += spec_color.rgb * s * spec_strength * v_lm.x * k * lc * 0.5;
	// soft rim from the light, only on the lit side
	float rim = pow(1.0 - clamp(dot(n, normalize(VIEW)), 0.0, 1.0), 1.0 / rim_width);
	DIFFUSE_LIGHT += rim * rim_strength * 0.25 * lc * clamp(ndl * 2.0, 0.0, 1.0) * shadowed * (1.0 - unlit_amount);
}
