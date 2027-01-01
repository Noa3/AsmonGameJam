shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// One material for every mech, enemy, weapon and machine part. The models carry the surface in
// their vertices, the detail textures are generated at start (src/systems/SurfaceLibrary.gd).
//   COLOR.r  ambient occlusion            UV   metres on the surface
//   COLOR.g  worn edge (chamfers)         UV2  plate size in metres, 0 = no inlay line
//   COLOR.b  surface id / 255             COLOR.a  random value per piece
// Table of surfaces: aegis_palette.gdshaderinc (generated, do not edit).
#include "aegis_palette.gdshaderinc"

uniform sampler2DArray detail_data : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray detail_normal : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray detail_orm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_detail = false;
/// Size of the machine relative to the 5 m Klinge: larger machines get larger wear patterns.
uniform float machine_scale = 1.0;
/// 0 grey, 1 blue, 2 gold (GDD 5.2.6).
uniform float rarity : hint_range(0.0, 2.0) = 0.0;
/// 0 intact, 1 wreck. Driven by the AP ratio.
uniform float wear_ratio : hint_range(0.0, 1.0) = 0.0;
/// Per mesh instance, for parts of mixed rarity and single damaged enemies. Below 0: use the material's value.
instance uniform float part_rarity : hint_range(-1.0, 2.0) = -1.0;
instance uniform float part_wear : hint_range(-1.0, 1.0) = -1.0;
/// 0 idle (amber), 1 full boost (turquoise), GDD 6.3.
uniform float thrust_level : hint_range(0.0, 1.0) = 0.0;
/// Warning glow before a dangerous attack (GDD 8.2), set per mesh instance.
instance uniform vec4 tell_color : source_color = vec4(1.0, 0.25, 0.08, 0.0);
/// Glow of cores and eyes that stays on at grey rarity, so the part never looks dead.
uniform float glow_floor : hint_range(0.0, 2.0) = 0.35;
uniform vec3 rarity_blue : source_color = vec3(0.2, 0.6, 1.0);
uniform vec3 rarity_gold : source_color = vec3(1.0, 0.8, 0.1);
/// Player colours (model list 4.7a). Joints, pipes, leather and crystals never change.
uniform bool recolor = false;
uniform vec3 primary_color : source_color = vec3(0.894, 0.867, 0.816);
uniform vec3 secondary_color : source_color = vec3(0.776, 0.643, 0.408);
uniform vec3 tertiary_color : source_color = vec3(0.44, 0.10, 0.11);

// tiles per metre: enamel, metal, leather, cloth, wood (grain along U)
const float TILES[5] = {0.8, 1.1, 2.0, 2.85, 1.0};
const float INLAY_INSET = 0.046;
const float INLAY_WIDTH = 0.0036;
const vec3 RUST = vec3(0.105, 0.036, 0.014);

varying flat int surf;
varying flat float piece;

void vertex() {
	surf = int(COLOR.b * 255.0 + 0.5);
	piece = COLOR.a;
}

// Puts the chosen colour into a surface and keeps its tone steps, so the detail stays neutral.
void paint_group(float group, inout vec3 a, inout vec3 b, inout vec3 e) {
	if (!recolor || group < 0.5) {
		return;
	}
	vec3 want = group < 1.5 ? primary_color : (group < 2.5 ? secondary_color : tertiary_color);
	const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);
	float base = max(dot(a, LUMA), 0.001);
	b = want * clamp(dot(b, LUMA) / base, 0.0, 1.0);
	if (group > 1.5) {
		e = mix(want, vec3(1.0), 0.35);
	}
	a = want;
}

// Engraved line along the border of a plate. Returns its cover; `slope` tilts the normal into the groove.
float inlay_line(vec2 p, vec2 size, out vec2 slope) {
	slope = vec2(0.0);
	float s = machine_scale;
	if (min(size.x, size.y) < 0.17 * s) {
		return 0.0;
	}
	vec2 d2 = min(p, size - p);
	bool along_x = d2.x < d2.y;
	float d = (along_x ? d2.x : d2.y) - INLAY_INSET * s;
	float px = max(fwidth(p.x), fwidth(p.y));
	float w = max(INLAY_WIDTH * s, px * 0.6);
	float cover = clamp(INLAY_WIDTH * s / w, 0.0, 1.0); // fade instead of flicker in the distance
	float line = (1.0 - smoothstep(w * 0.45, w * 0.55 + max(px, 0.0008), abs(d))) * cover;
	float side = along_x ? sign(size.x * 0.5 - p.x) : sign(size.y * 0.5 - p.y);
	float tilt = clamp(d / w, -1.0, 1.0) * line * side;
	slope = along_x ? vec2(tilt, 0.0) : vec2(0.0, tilt);
	return line;
}

void fragment() {
	float tier = part_rarity < -0.5 ? rarity : part_rarity;
	float wear_now = part_wear < -0.5 ? wear_ratio : part_wear;
	int id = clamp(surf, 0, SURFACE_COUNT - 1);
	vec4 phys = PHYS[id];
	vec4 kind4 = KIND[id];
	int kind = int(kind4.x + 0.5);
	int glow = int(kind4.y + 0.5);
	float layer = kind4.z;
	float ao = COLOR.r;
	float edge = COLOR.g;

	vec2 uv = UV * TILES[int(layer + 0.5)] / machine_scale + vec2(piece * 7.31, piece * 3.77);
	vec4 data = vec4(0.5);
	float rough_var = 0.5;
	vec3 nrm = vec3(0.5, 0.5, 1.0);
	float big = 0.5;
	if (has_detail) {
		data = texture(detail_data, vec3(uv, layer));
		big = texture(detail_data, vec3(uv * 0.21 + 0.37, layer)).r;
		rough_var = texture(detail_orm, vec3(uv, layer)).g;
		nrm = texture(detail_normal, vec3(uv, layer)).xyz;
		// second, finer octave that only exists close to the camera
		float near = 1.0 - smoothstep(0.0006, 0.0022, max(fwidth(UV.x), fwidth(UV.y)) / machine_scale);
		if (near > 0.01) {
			nrm.xy += (texture(detail_normal, vec3(uv * 4.7 + 0.13, layer)).xy - 0.5) * 0.5 * near;
			rough_var = mix(rough_var, texture(detail_orm, vec3(uv * 4.7 + 0.13, layer)).g, 0.30 * near);
		}
	}
	float tone = mix(data.r, big, 0.55);
	float grime = data.g;
	float field = data.b;
	float cavity = smoothstep(0.05, 0.75, 1.0 - ao);
	// wear follows use: some edges are rubbed bright, most keep their patina
	float rubbed = smoothstep(0.42, 0.70, big * 0.6 + field * 0.4);

	vec3 tone_a = C1[id];
	vec3 tone_b = C2[id];
	vec3 tone_edge = CEDGE[id];
	paint_group(kind4.w, tone_a, tone_b, tone_edge);
	vec3 col = mix(tone_a, tone_b, clamp(tone + (piece - 0.5) * 0.25, 0.0, 1.0));
	float rough = mix(phys.x, phys.y, rough_var);
	float metal = phys.z;
	float coat = 0.0;
	float normal_depth = 1.0;
	vec3 emission = vec3(0.0);
	float worn = wear_now;

	if (kind == 0) { // armour plate: pearl metal or enamel
		normal_depth = 0.45;
		float dirt = cavity * mix(0.45, 1.0, grime);
		col = mix(col, CDIRT[id], clamp(grime * grime * 0.20 + dirt * 0.78, 0.0, 1.0));
		vec2 slope;
		float line = inlay_line(UV, UV2, slope);
		// chips start at the chamfers and eat inwards as the part takes damage
		float limit = 0.94 - 0.34 * edge * phys.w * rubbed - 0.50 * worn;
		float chip = smoothstep(limit, limit + 0.035, field);
		float primer = smoothstep(limit - 0.05, limit, field) * (1.0 - chip);
		// bare steel in fresh chips, rust where water stays, a brown run below
		col = mix(col, mix(CDIRT[id] * 1.2, RUST * 2.0, big), primer * 0.55);
		vec3 bare = mix(vec3(0.24, 0.23, 0.215), RUST, smoothstep(0.35, 0.75, grime));
		col = mix(col, bare, chip);
		rough = mix(rough + dirt * 0.25, mix(0.42, 0.85, smoothstep(0.35, 0.75, grime)), chip);
		metal = mix(metal, mix(1.0, 0.15, smoothstep(0.35, 0.75, grime)), chip);
		vec3 gold_a = C1[2];
		vec3 gold_b = C2[2];
		vec3 gold_e = CEDGE[2];
		paint_group(2.0, gold_a, gold_b, gold_e);
		// grey parts have a bare groove full of soot; better parts keep more of the gold in it
		float gilt = smoothstep(0.62, 0.50, field) * step(0.5, tier);
		gilt = max(gilt, step(1.5, tier) * smoothstep(0.90, 0.80, field));
		vec3 groove = mix(CDIRT[id] * 0.8, mix(gold_a, gold_b, grime), gilt);
		col = mix(col, groove, line * mix(0.75, 1.0, gilt));
		rough = mix(rough, mix(0.8, 0.36, gilt), line);
		metal = mix(metal, gilt, line);
		nrm.xy += slope * 0.30;
		float soot = smoothstep(0.35, 0.95, worn * 1.25 * (0.35 + big));
		col *= 1.0 - 0.55 * soot;
		// pearl: metal that turns from warm to cool towards the silhouette
		float turn = 1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
		col *= mix(vec3(1.0), mix(vec3(1.03, 1.0, 0.95), vec3(0.93, 0.97, 1.06), turn), phys.z * (1.0 - chip) * (1.0 - line));
		coat = (0.22 + 0.30 * step(1.5, tier)) * (1.0 - chip) * (1.0 - soot) * (1.0 - dirt);
		emission += rarity_gold * line * gilt * step(1.5, tier) * 0.45;
	} else if (kind == 1) { // bare metal
		float polish = clamp(edge * phys.w * rubbed * 0.75, 0.0, 1.0);
		col = mix(col, tone_edge, polish);
		float dirt = cavity * mix(0.55, 1.0, grime);
		col = mix(col, CDIRT[id], dirt * 0.80);
		rough = clamp(rough - polish * 0.14 + dirt * 0.32 + worn * 0.18, 0.08, 1.0);
		metal = 1.0 - dirt * 0.45;
		col *= 1.0 - 0.45 * worn * grime;
		if (glow == 2) {
			emission += rarity_gold * step(1.5, tier) * mix(0.25, 0.8, edge) * ao;
		}
	} else if (kind == 2) { // leather, rubber, wood
		col = mix(col, CEDGE[id], clamp(edge * phys.w * (0.25 + 0.75 * rubbed) * (0.4 + field), 0.0, 0.8));
		if (layer > 3.5) { // wood: dark pores and cracks, worn paler where hands and feet go
			col = mix(col, CDIRT[id], clamp(grime * 0.85, 0.0, 1.0));
			col *= mix(0.86, 1.10, field) * mix(0.85, 1.12, fract(piece * 7.7));
		}
		col = mix(col, CDIRT[id], cavity * 0.75);
	} else if (kind == 3) { // cloth
		col = mix(tone_a, tone_b, 0.25 + 0.35 * tone);
		col *= mix(0.84, 1.08, grime);
		col = mix(col, CEDGE[id], smoothstep(0.60, 1.0, field) * 0.18);
		col = mix(col, CDIRT[id], clamp(cavity * 0.55 + worn * 0.5 * big, 0.0, 1.0));
		normal_depth = 0.8;
	} else { // crystal, eyes, heat
		normal_depth = 0.10;
		float level = glow_floor + step(0.5, tier) * 0.45;
		if (glow == 1) {
			// cut stone: clear body with absorption, back facets, clouds and a few flat fractures
			vec3 n = normalize(NORMAL);
			vec3 v = normalize(VIEW);
			float facing = clamp(dot(n, v), 0.0, 1.0);
			vec3 inside = refract(-v, n, 0.63);
			vec2 at = UV * 2.4 / machine_scale + vec2(piece * 3.1, piece * 5.7);
			// light that comes back from the far side: brightest where the ray meets a back facet head on
			vec3 ray = normalize(inside + 0.30 * vec3(sin(at.x * 3.1 + n.x * 7.0), cos(at.y * 2.7 + n.y * 7.0), 0.0));
			float back = 0.0;
			for (int i = 0; i < 6; i++) {
				float a = 1.0472 * float(i) + piece * 6.0;
				back = max(back, dot(ray, normalize(vec3(cos(a), sin(a), -0.9))));
			}
			back = pow(clamp(back, 0.0, 1.0), 9.0);
			float cloud = 0.0;
			float crack = 0.0;
			if (has_detail) {
				cloud = texture(detail_data, vec3(at * 0.13 + inside.xy * 0.10, 0.0)).r * 0.6
						+ texture(detail_data, vec3(at * 0.31 + inside.xy * 0.34 + 0.3, 0.0)).r * 0.4;
				float plane = texture(detail_data, vec3(at * 0.11 + inside.xy * 0.20 + 0.6, 1.0)).b;
				crack = (1.0 - smoothstep(0.0, 0.012, abs(plane - 0.46))) * smoothstep(0.50, 0.75, cloud);
			}
			float path = facing * (1.0 - 0.45 * edge); // long way through the middle, short at the rim
			vec3 body = C1[id] * mix(vec3(1.0), C1[id] * 1.6, 0.75 * path);
			col = body * (0.12 + 1.2 * back) + C2[id] * (smoothstep(0.45, 0.85, cloud) * 0.28 + crack * 0.5);
			emission = (body * (0.18 + 1.5 * back) + C2[id] * (smoothstep(0.48, 0.92, cloud) * 0.34 + crack * 0.3)) * level * 1.2;
			col *= 0.40;
			rough = mix(0.04, 0.16, smoothstep(0.55, 0.85, field) * 0.6 + edge * 0.4);
			coat = 0.0;
		} else if (glow == 3) {
			emission = col * 1.5;
		} else {
			vec3 hot = mix(C1[id], vec3(0.06, 0.75, 0.95), thrust_level);
			col = hot;
			emission = hot * mix(0.9, 7.0, thrust_level);
		}
	}
	if (kind == 0 && tier > 0.5 && tier < 1.5) { // slight rim on blue parts
		float rim = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 4.0);
		emission += rarity_blue * rim * 0.10;
	}
	emission += tell_color.rgb * tell_color.a * (0.55 + 0.9 * edge) * 2.2;

	ALBEDO = col;
	ROUGHNESS = clamp(rough, 0.04, 1.0);
	METALLIC = metal;
	SPECULAR = kind == 4 ? 0.75 : 0.5;
	AO = mix(1.0, ao, 0.85);
	AO_LIGHT_AFFECT = 0.25;
	CLEARCOAT = coat;
	CLEARCOAT_ROUGHNESS = 0.22;
	NORMAL_MAP = clamp(nrm, 0.0, 1.0);
	NORMAL_MAP_DEPTH = normal_depth;
	EMISSION = emission;
}
