shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
// Anime characters: Kite and every NPC. One shader, one material file per kind of surface
// (assets/materials/toon_*.tres). How to author a model for it: docs/CHARACTER_SHADING.md
//   COLOR.rgb  colour as sRGB values       UV   metres on the surface; hair: (lock number + place across, ring)
//   COLOR.a    width of the ink line       UV2  (occlusion, response); face: 2 + octahedral head-space normal
//   TANGENT    face only: the head's left-hand direction laid on the surface (rebuilds the head's axes)

#include "toon_filmic.gdshaderinc"

const int SKIN = 0;
const int HAIR = 1;
const int CLOTH = 2;
const int LEATHER = 3;
const int METAL = 4;
const int EYE = 5;
const int CRYSTAL = 6;

uniform int kind : hint_enum("Skin", "Hair", "Cloth", "Leather", "Metal", "Eye", "Crystal") = 2;
/// Recolours a whole surface (NPC variants). White = the colours of the model.
uniform vec3 tint : source_color = vec3(1.0);
uniform float saturation : hint_range(0.5, 2.0) = 1.0;
/// 1 = model colours arrive on the screen as authored under the AgX tone mapper, 0 = no correction (linear tone mapper).
uniform float filmic_match : hint_range(0.0, 1.0) = 0.85;
/// Limit for bright colours in the scene, so that skin does not bloom in the sun.
uniform float brightest : hint_range(0.5, 4.0) = 1.4;

group_uniforms ramp;
/// The colour is multiplied with this where the light does not reach.
uniform vec3 shade_tint : source_color = vec3(0.62, 0.52, 0.66);
/// Thin warm line between light and shade.
uniform vec3 band_tint : source_color = vec3(1.0, 0.75, 0.7);
uniform float band_strength : hint_range(0.0, 1.0) = 0.0;
/// Second step, only in deep folds (from the occlusion in the model).
uniform vec3 deep_tint : source_color = vec3(0.55, 0.48, 0.66);
uniform float edge : hint_range(-1.0, 1.0) = 0.08;
uniform float softness : hint_range(0.001, 0.5) = 0.04;
/// How far occlusion pulls a place into the shade.
uniform float fold_shift : hint_range(0.0, 2.0) = 0.7;
uniform vec2 deep_range = vec2(0.30, 0.48);
/// Share of the key light that reaches the shade (bounce).
uniform float shade_level : hint_range(0.0, 1.0) = 0.22;
/// A daylight sun (energy about 2) and its sky add up to exposure 1 on the lit side.
uniform float key_level : hint_range(0.0, 2.0) = 0.34;
uniform float ambient_level : hint_range(0.0, 2.0) = 0.45;
/// 1 = the same ambient light all around (no grey gradients), 0 = real ambient.
uniform float flat_ambient : hint_range(0.0, 1.0) = 0.85;
uniform float receive_shadow : hint_range(0.0, 1.0) = 1.0;

group_uniforms rim;
uniform float rim_strength : hint_range(0.0, 2.0) = 0.35;
uniform vec2 rim_range = vec2(0.66, 0.78);

group_uniforms surface;
uniform float roughness_base : hint_range(0.0, 1.0) = 0.7;
uniform float metal : hint_range(0.0, 1.0) = 0.0;
uniform float specular_level : hint_range(0.0, 1.0) = 0.0;
uniform float glow : hint_range(0.0, 8.0) = 0.0;
/// Layer of the shared detail textures (SurfaceLibrary): 1 metal, 2 leather, 3 cloth. -1 = none.
uniform float detail_layer = -1.0;
uniform float detail_tiles = 14.0;
uniform float detail_depth : hint_range(0.0, 2.0) = 0.5;
uniform float detail_tone : hint_range(0.0, 1.0) = 0.15;
uniform sampler2DArray detail_data : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray detail_normal : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray detail_orm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_detail = false;

group_uniforms hair_ring;
uniform vec3 ring_color : source_color = vec3(0.42, 0.42, 0.85);
uniform float ring_strength : hint_range(0.0, 2.0) = 0.9;
/// The ring slides over the head when the camera rises or sinks.
uniform float ring_follow : hint_range(0.0, 1.0) = 0.35;

/// Strength of the thin dark strand lines inside a lock.
uniform float strand_lines : hint_range(0.0, 1.0) = 0.45;

group_uniforms face;
/// How much the height of the light counts on a face: low = upright, calm shadow edge.
uniform float face_height : hint_range(0.0, 1.0) = 0.35;
uniform float nose_shadow : hint_range(0.0, 2.0) = 0.9;
uniform float cheek_light : hint_range(0.0, 2.0) = 0.55;
/// Drawn light on the tip of the nose.
uniform float nose_light : hint_range(0.0, 1.0) = 0.7;

varying vec3 base_color;
varying vec3 head_x;
varying vec3 head_y;
varying vec3 head_z;
varying float is_face;
varying vec3 n_light;     // normal for the light, fragment -> light
varying vec3 n_face;
varying float occl;
varying float shine;      // specular response of this pixel
varying float rough_px;

vec3 from_octa(vec2 e) {
	vec2 p = e * 2.0 - 1.0;
	vec3 n = vec3(p, 1.0 - abs(p.x) - abs(p.y));
	float t = max(-n.z, 0.0);
	n.x += n.x >= 0.0 ? -t : t;
	n.y += n.y >= 0.0 ? -t : t;
	return normalize(n);
}

void vertex() {
	float grey = dot(COLOR.rgb, vec3(0.3, 0.6, 0.1));
	vec3 chosen = clamp(mix(vec3(grey), COLOR.rgb, saturation), vec3(0.0), vec3(1.0)) * pow(tint, vec3(1.0 / 2.2));
	base_color = scene_color(chosen, filmic_match, brightest);
	is_face = kind == SKIN ? step(1.5, UV2.x) : 0.0;
	head_x = vec3(1.0, 0.0, 0.0);
	head_y = vec3(0.0, 1.0, 0.0);
	head_z = vec3(0.0, 0.0, 1.0);
	n_face = vec3(0.0, 0.0, 1.0);
	if (is_face > 0.5) {
		// the same tangent frame before skinning (known) and after skinning (given): that is the head's turn
		n_face = from_octa(UV2 - 2.0);
		vec3 t = normalize(vec3(1.0, 0.0, 0.0) - n_face * n_face.x);
		vec3 b = cross(n_face, t);
		vec3 n2 = normalize(NORMAL);
		vec3 t2 = normalize(TANGENT - n2 * dot(TANGENT, n2));
		vec3 b2 = cross(n2, t2);
		head_x = normalize(MODELVIEW_NORMAL_MATRIX * (n2 * n_face.x + t2 * t.x + b2 * b.x));
		head_y = normalize(MODELVIEW_NORMAL_MATRIX * (n2 * n_face.y + t2 * t.y + b2 * b.y));
		head_z = normalize(MODELVIEW_NORMAL_MATRIX * (n2 * n_face.z + t2 * t.z + b2 * b.z));
	}
}

vec3 bump(vec3 n, vec3 pos, vec2 uv, vec2 slope) {
	// surface gradient from screen derivatives: needs no tangents in the model
	vec3 dx = dFdx(pos);
	vec3 dy = dFdy(pos);
	vec2 ux = dFdx(uv);
	vec2 uy = dFdy(uv);
	float det = ux.x * uy.y - ux.y * uy.x;
	if (abs(det) < 1e-14) {
		return n;
	}
	vec3 t = (dx * uy.y - dy * ux.y) / det;
	vec3 b = (dy * ux.x - dx * uy.x) / det;
	t = normalize(t - n * dot(n, t));
	b = normalize(b - n * dot(n, b));
	return normalize(n + t * slope.x + b * slope.y);
}

void fragment() {
	vec3 col = base_color;
	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	occl = is_face > 0.5 ? 1.0 : UV2.x;
	float resp = is_face > 0.5 ? 0.0 : UV2.y;
	rough_px = roughness_base;
	shine = specular_level * resp;
	float metal_px = 0.0;
	EMISSION = vec3(0.0);

	if (detail_layer > -0.5 && has_detail) {
		vec3 at = vec3(UV * detail_tiles, detail_layer);
		vec4 d = texture(detail_data, at);
		vec3 dn = texture(detail_normal, at).xyz * 2.0 - 1.0;
		float near = clamp(1.6 - length(VERTEX) * 0.16, 0.0, 1.0);
		n = bump(n, VERTEX, UV, dn.xy * detail_depth * near);
		col *= 1.0 + (d.r - 0.5) * 2.0 * detail_tone;
		rough_px = clamp(rough_px + (texture(detail_orm, at).g - 0.5) * 0.35, 0.08, 1.0);
	}
	if (kind == METAL) {
		metal_px = metal;
		// worn and dark in the corners, like the brass of the mechs
		col *= mix(0.45, 1.0, smoothstep(0.25, 0.8, occl));
		rough_px = clamp(rough_px + (1.0 - occl) * 0.25, 0.08, 1.0);
	} else if (kind == HAIR) {
		float lock_id = floor(UV.x);
		float across = fract(UV.x) - 0.5;
		float chance = fract(sin(lock_id * 12.9898) * 43758.547);
		vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
		float ring = UV.y - 0.5 - dot(v, up) * ring_follow + (chance - 0.5) * 0.16;
		// soft upper border, lower border torn into strands, a gap between the locks
		float strand = abs(fract(across * (3.0 + 2.0 * chance) + chance * 5.0) - 0.5) * 2.0;
		float aa = fwidth(ring) + 0.006;
		float low = -0.05 - 0.13 * strand * (0.4 + chance);
		float on = smoothstep(low - aa, low + aa, ring) * smoothstep(0.10, 0.015, ring) * step(0.02, UV.y);
		on *= step(0.10, fract(chance * 7.31)) * smoothstep(0.25, 0.6, dot(n, v)) * smoothstep(0.35, 0.7, occl);
		float fa = fwidth(UV.x);
		on *= smoothstep(0.47, 0.40, abs(across));
		// drawn strands: two thin dark lines per lock that run into the tip
		float l1 = abs(across - 0.10 - 0.16 * chance);
		float l2 = abs(across + 0.24 - 0.14 * chance);
		float thin = min(l1, l2 + 0.004);
		float ink_line = (1.0 - smoothstep(0.008, 0.016 + fa, thin)) * clamp(0.05 / max(fa, 0.001), 0.0, 1.0);
		col *= 1.0 - strand_lines * ink_line;
		shine = on * ring_strength;
	} else if (kind == EYE) {
		EMISSION = col * (0.05 + 0.30 * resp);
	} else if (kind == CRYSTAL) {
		float facing = clamp(dot(n, v), 0.0, 1.0);
		// cut stone: every facet has its own brightness, which changes with the view
		vec3 key = floor(n * 5.0 + 0.5);
		float cell = fract(sin(dot(key, vec3(12.99, 78.23, 37.72))) * 43758.5);
		float l = clamp(cell * 0.72 + facing * facing * 0.25, 0.0, 1.0);
		vec3 deep = col * vec3(0.10, 0.34, 0.42);
		vec3 hi = mix(col, vec3(0.85, 1.0, 1.0), 0.75);
		col = mix(mix(deep, col, smoothstep(0.1, 0.45, l)), hi, smoothstep(0.62, 0.80, l));
		EMISSION = col * glow * 0.55 + hi * pow(1.0 - facing, 3.0) * glow * 0.3;
		col *= 0.35;
		shine = 1.0;
	}
	if (is_face > 0.5) {
		vec2 tip = (UV - vec2(0.0, -0.0270)) / vec2(0.0034, 0.0024);
		col = mix(col, col * vec3(1.10, 1.9, 2.7), nose_light * smoothstep(1.10, 0.85, length(tip)));
	}
	n_light = n;
	ALBEDO = col;
	METALLIC = metal_px;
	ROUGHNESS = rough_px;
	SPECULAR = kind == METAL || kind == LEATHER || kind == CRYSTAL ? 0.5 * specular_level : 0.0;
	vec3 all_around = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz * 0.65 + v * 0.75);
	NORMAL = normalize(mix(n, all_around, flat_ambient));
	AO = mix(1.0, occl, kind == METAL || kind == LEATHER ? 0.7 : 0.35) * (kind == METAL ? 1.0 : ambient_level);
	AO_LIGHT_AFFECT = 0.0;
}

void light() {
	vec3 n = normalize(n_light);
	vec3 l = normalize(LIGHT);
	vec3 v = normalize(VIEW);
	vec3 power = LIGHT_COLOR / PI * key_level;
	float reach = LIGHT_IS_DIRECTIONAL ? 1.0 : ATTENUATION;
	float seen = LIGHT_IS_DIRECTIONAL ? mix(1.0, smoothstep(0.05, 0.95, ATTENUATION), receive_shadow) : 1.0;
	float nl = dot(n, l);
	seen = mix(1.0, seen, smoothstep(0.05, 0.35, nl));    // no shadow-map grain where the ramp turns anyway
	float x = nl;
	if (is_face > 0.5) {
		vec3 lh = vec3(dot(l, head_x), dot(l, head_y), dot(l, head_z));
		vec3 nh = normalize(n_face);
		x = dot(normalize(vec3(nh.x, nh.y * face_height, nh.z)), normalize(vec3(lh.x, lh.y * face_height, lh.z)));
		// wedge of shade beside and below the nose, on the side away from the light
		float s = lh.x > 0.0 ? -1.0 : 1.0;
		float aside = smoothstep(0.25, 0.60, abs(lh.x)) * smoothstep(-0.25, 0.25, lh.z);
		vec2 p = vec2(UV.x * s, UV.y + 0.0362);
		float wedge = min(min(p.x - 0.0004, p.y), 0.0062 - p.x * 0.80 - p.y * 0.85) / 0.0010;
		x -= clamp(wedge, 0.0, 1.0) * nose_shadow * 1.6 * aside;
		// light that gets past the nose onto the far cheek
		float t = (UV.y + 0.0365) / 0.0225;
		float cheek = min(0.0145 * t - abs(UV.x * s - 0.0300 + 0.0070 * (1.0 - t)), (1.0 - t) * 0.0225) / 0.0040;
		x += clamp(cheek, 0.0, 1.0) * cheek_light * aside;
	}
	if (kind == EYE) {
		float lit = mix(0.62, 1.0, smoothstep(-0.35, 0.25, nl)) * mix(0.8, 1.0, seen);
		DIFFUSE_LIGHT += power * reach * lit;
	} else {
		x -= (1.0 - occl) * fold_shift;
		float lit = smoothstep(edge - softness, edge + softness, x) * seen;
		float band = 4.0 * lit * (1.0 - lit) * band_strength;
		vec3 shade = shade_tint * mix(deep_tint, vec3(1.0), smoothstep(deep_range.x, deep_range.y, occl));
		float bounce = LIGHT_IS_DIRECTIONAL ? shade_level * mix(0.6, 1.0, seen) : shade_level * 0.5 * smoothstep(-1.0, 0.2, nl);
		vec3 tone = mix(shade * bounce, vec3(1.0), lit);
		tone = mix(tone, band_tint * mix(bounce, 1.0, 0.72), band);
		DIFFUSE_LIGHT += power * reach * tone;

		// highlights
		vec3 h = normalize(l + v);
		float nh2 = max(dot(n, h), 0.0);
		if (kind == HAIR) {
			SPECULAR_LIGHT += ring_color * ring_color * 0.6 * shine * power * reach * mix(0.25, 1.0, lit);
		} else if (shine > 0.0) {
			float a = rough_px * rough_px;
			float q = nh2 * nh2 * (a * a - 1.0) + 1.0;
			float d = a * a / (q * q);
			vec3 f0 = mix(vec3(0.05), ALBEDO, METALLIC);
			// drawn highlight: the lobe gets a firmer border, metal keeps a soft foot
			float lobe = mix(d * 0.25, smoothstep(0.25, 0.55, d * 0.25) * min(d * 0.25, 3.0), 0.5);
			SPECULAR_LIGHT += f0 * min(lobe, 6.0) * shine * power * reach * lit;
		}
		float rim = smoothstep(rim_range.x, rim_range.y, 1.0 - max(dot(n, v), 0.0));
		rim *= smoothstep(-0.15, 0.35, nl) * mix(0.35, 1.0, seen) * smoothstep(0.35, 0.7, occl);
		SPECULAR_LIGHT += mix(ALBEDO, vec3(dot(ALBEDO, vec3(0.333))) + 0.12, 0.35) * rim * rim_strength * power * reach;
	}
}
