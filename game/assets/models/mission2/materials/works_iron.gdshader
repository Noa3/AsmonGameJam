shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Iron of the works in Mission 2: old paint on rolled sections, rust where water stands and runs, soot and dust on
// ledges, worn rail heads, melt under a broken skin of slag. Reads the same vertex data and detail textures as
// mech_part.gdshader (UV in metres, COLOR: occlusion, edge, surface id, random), but has no rarity and no player colours.
#include "res://assets/shaders/aegis_palette.gdshaderinc"

uniform sampler2DArray detail_data : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray detail_normal : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray detail_orm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_detail = false;
/// True: stains lie in world space and run across modules. False for everything that moves.
uniform bool world_stains = true;
uniform float rust_amount : hint_range(0.0, 1.0) = 0.38;
/// Water runs below ledges and joints.
uniform float streaks : hint_range(0.0, 1.0) = 0.55;
/// Soot and ash on upper sides and in corners.
uniform float soot : hint_range(0.0, 1.0) = 0.45;
/// Brightness of molten metal and embers.
uniform float melt_energy : hint_range(0.0, 20.0) = 5.0;

const float TILES[5] = {0.8, 1.1, 2.0, 2.85, 1.0};

varying flat int surf;
varying flat float piece;
varying vec3 pos;
varying vec3 nrm_s;

void vertex() {
	surf = int(COLOR.b * 255.0 + 0.5);
	piece = COLOR.a;
	pos = world_stains ? (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz : VERTEX;
	nrm_s = world_stains ? normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz) : NORMAL;
}

void fragment() {
	int id = clamp(surf, 0, SURFACE_COUNT - 1);
	vec4 phys = PHYS[id];
	int kind = int(KIND[id].x + 0.5);
	int glow = int(KIND[id].y + 0.5);
	float layer = KIND[id].z;
	float ao = COLOR.r;
	float edge = COLOR.g;
	vec3 n = normalize(nrm_s);
	float cavity = smoothstep(0.08, 0.80, 1.0 - ao);

	vec2 uv = UV * TILES[int(layer + 0.5)] + vec2(piece * 7.31, piece * 3.77);
	// place on the wall: across and up; on flat tops the two horizontal axes
	float across = abs(n.z) > abs(n.x) ? pos.x : pos.z;
	vec2 wall = abs(n.y) > 0.75 ? pos.xz : vec2(across, pos.y);
	vec4 data = vec4(0.5);
	float rough_var = 0.5;
	vec3 bump = vec3(0.5, 0.5, 1.0);
	float big = 0.5;
	float mid = 0.5;
	float run = 0.0;
	if (has_detail) {
		data = texture(detail_data, vec3(uv, layer));
		rough_var = texture(detail_orm, vec3(uv, layer)).g;
		bump = texture(detail_normal, vec3(uv, layer)).xyz;
		big = smoothstep(0.25, 0.75, texture(detail_data, vec3(wall * 0.045 + 0.31, 0.0)).r);
		mid = smoothstep(0.20, 0.80, texture(detail_data, vec3(wall * 0.27 + 0.67, 0.0)).r);
		run = smoothstep(0.50, 0.82, texture(detail_data, vec3(wall * vec2(0.95, 0.045) + 0.13, 0.0)).r) * (1.0 - smoothstep(0.5, 0.8, abs(n.y)));
	}
	float tone = data.r;
	float grime = data.g;
	float field = data.b;

	vec3 col = mix(C1[id], C2[id], clamp(tone * 0.6 + big * 0.4 + (piece - 0.5) * 0.35, 0.0, 1.0));
	float rough = mix(phys.x, phys.y, rough_var);
	float metal = phys.z;
	float depth = 1.0;
	vec3 glow_out = vec3(0.0);
	vec3 rust = mix(vec3(0.060, 0.026, 0.015), vec3(0.118, 0.054, 0.027), clamp(grime * 0.5 + tone * 0.6, 0.0, 1.0));

	if (kind == 0 || id == 5 || id == 7) {       // painted and black iron
		depth = 0.6;
		if (id == 18) {                          // lead paint, chalky and slightly uneven from plate to plate
			col *= mix(vec3(1.18, 1.10, 1.00), vec3(0.86, 0.90, 0.94), piece) * mix(0.80, 1.18, mid);
		}
		float wet = big * 0.42 + mid * 0.24 + field * 0.20 + cavity * 0.30 + edge * 0.10 + run * 0.34 * streaks;
		float r = smoothstep(0.98 - rust_amount * 0.62, 1.16 - rust_amount * 0.62, wet);
		if (id == 29) {
			r = mix(0.75, 1.0, field);
		}
		col = mix(col, col * vec3(1.05, 0.86, 0.72) + vec3(0.012, 0.005, 0.002), smoothstep(0.0, 0.5, r + run * 0.35 * streaks));
		col = mix(col, rust, r * 0.90);
		rough = mix(rough, 0.90, r);
		metal = 0.0;
		float bare = edge * smoothstep(0.52, 0.72, field) * (1.0 - r) * step(0.2, phys.w);
		col = mix(col, vec3(0.17, 0.16, 0.15), bare * 0.55);
		metal = mix(metal, 0.8, bare * 0.55);
		col *= 1.0 - run * streaks * 0.35 * (1.0 - r);
	} else if (kind == 1) {                      // steel, brass, copper
		float dirt = clamp(cavity * mix(0.55, 1.0, grime) + big * 0.35, 0.0, 1.0);
		col = mix(col, CDIRT[id], dirt * 0.55);
		float dull = smoothstep(0.35, 0.75, big * 0.5 + field * 0.5);
		col = mix(col, id == 6 ? rust * 1.6 : col * vec3(0.52, 0.46, 0.38), dull * 0.45);
		rough = clamp(rough + dirt * 0.25 + dull * 0.15, 0.05, 1.0);
		metal = 1.0 - dirt * 0.45 - dull * 0.25;
	} else if (kind == 4) {
		if (glow == 4) {                         // melt: bright metal between plates of dark skin
			float skin = 0.0;
			if (has_detail) {
				vec2 drift = pos.xz * 0.35 + vec2(TIME * 0.012, TIME * 0.007);
				float a = texture(detail_data, vec3(drift, 0.0)).r;
				float c = texture(detail_data, vec3(drift * 2.7 + a * 0.15, 0.0)).b;
				skin = smoothstep(0.42, 0.62, a * 0.65 + c * 0.35);
			}
			vec3 hot = mix(vec3(1.0, 0.42, 0.10), vec3(0.42, 0.045, 0.006), skin);
			glow_out = hot * melt_energy * mix(1.0, 0.16, skin);
			col = vec3(0.03, 0.025, 0.022);
			rough = 0.8;
			metal = 0.0;
		} else {
			glow_out = col * (glow == 3 ? 3.0 : 0.35);
			metal = 0.0;
		}
		depth = 0.1;
	} else {                                     // oak, enamel
		col = mix(col, CDIRT[id], cavity * 0.70);
		if (id == 25) {                          // weathered grey, oil between the rails
			col = mix(col, vec3(dot(col, vec3(0.33))) * vec3(1.05, 1.0, 0.95), 0.45 * big);
			col *= mix(0.72, 1.12, mid);
		}
	}
	if (kind != 4) {
		float up = smoothstep(0.35, 0.95, n.y);
		float ash = clamp(soot * (up * (0.35 + 0.65 * mid) + cavity * 0.75 + (big - 0.5) * 0.6), 0.0, 0.9);
		col = mix(col, mix(vec3(0.022, 0.020, 0.019), vec3(0.085, 0.078, 0.070), up * 0.8), ash * (kind == 1 ? 0.55 : 0.75));
		rough = mix(rough, 0.94, ash);
		metal *= 1.0 - ash * 0.7;
	}

	ALBEDO = col;
	ROUGHNESS = clamp(rough, 0.05, 1.0);
	METALLIC = metal;
	SPECULAR = 0.45;
	AO = mix(1.0, ao, 0.9);
	AO_LIGHT_AFFECT = 0.25;
	NORMAL_MAP = bump;
	NORMAL_MAP_DEPTH = depth;
	EMISSION = glow_out;
}
