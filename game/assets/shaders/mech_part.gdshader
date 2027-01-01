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
/// Repair gel overlay, 0 idle .. 1 spread, cracks closed, faded (model list 4.7b).
uniform float repair_ratio : hint_range(0.0, 1.0) = 0.0;
/// Per mesh instance, for parts of mixed rarity and single damaged enemies. Below 0: use the material's value.
instance uniform float part_rarity : hint_range(-1.0, 2.0) = -1.0;
instance uniform float part_wear : hint_range(-1.0, 1.0) = -1.0;
instance uniform float part_repair : hint_range(-1.0, 1.0) = -1.0;
/// Crowd soldiers: 0..1 changes cloth tone, soot and rust and hides some loose parts (UV3.x >= 2). Below 0: off.
instance uniform float variant : hint_range(-1.0, 1.0) = -1.0;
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
varying float tear_expose;
varying vec3 wound;            // place in the frame of the nearest wound (1 = its edge), 4 * seed + 2 + depth; 0 = no mech part

/// What is left of the damage when the gel has faded: afterwards set part_wear to wear * REPAIR_KEEP and part_repair to 0.
const float REPAIR_KEEP = 0.45;

void vertex() {
	surf = int(COLOR.b * 255.0 + 0.5);
	piece = COLOR.a;
	tear_expose = CUSTOM0.x;   // UV3.x from the builder: 0 protected, 1 exposed plate
	wound = CUSTOM0.yzw;
	if (variant >= 0.0 && wound.z < 0.5 && tear_expose > 1.5 && fract(variant * 7.13 + tear_expose * 0.618) < 0.42) {
		VERTEX = vec3(0.0);    // this soldier has lost the part
	}
}

float hash12(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

vec3 hash32(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	p3 += dot(p3, p3.yxz + 33.33);
	return fract((p3.xxy + p3.yzz) * p3.zyx);
}

// Broken outline of a tear around q = 0: long corners where the plate split, short ones where a flap broke off.
// corner: angle to the nearest long corner in radians and its random value (cracks start there).
float tear_outline(vec2 q, float sd, float ragged, out vec2 corner) {
	float n = mod(sd, 3.0) < 0.5 ? 6.0 : 8.0;
	float a = atan(q.y, q.x);
	float t = (a / TAU + 0.5 + 0.045 * sin(a * 2.0 + sd) + 0.020 * sin(a * 3.0 + sd * 1.7)) * n;
	float i = floor(t);
	float f = t - i;
	float h0 = hash12(vec2(mod(i, n) + 3.0, sd));
	float h1 = hash12(vec2(mod(i + 1.0, n) + 3.0, sd));
	bool first = mod(i, 2.0) < 0.5;
	float r0 = first ? mix(0.85, 1.25, h0) : mix(0.42, 0.74, h0);
	float r1 = first ? mix(0.42, 0.74, h1) : mix(0.85, 1.25, h1);
	corner = first ? vec2(f, h0) : vec2(f - 1.0, h1);
	corner.x *= TAU / n;
	return mix(r0, r1, f) * (1.0 + (ragged - 0.5) * 0.55);
}

// One scratch or gouge per cell of the plate: x cover, yz slope of the groove in UV, w place across it.
vec4 scar(vec2 p, float cell, float prob, float width, float px, float sd) {
	p += vec2(sd * 13.7, sd * 5.3);
	vec2 c = floor(p / cell);
	vec3 h = hash32(c + sd * 91.0);
	if (h.x > prob) {
		return vec4(0.0);
	}
	float a = (h.y - 0.5) * 1.9 + (h.z > 0.45 ? 0.9 : -0.9);   // slanting blows
	vec2 dir = vec2(cos(a), sin(a));
	vec2 l = p - (c + 0.5 + (h.zy - 0.5) * 0.18) * cell;
	float along = dot(l, dir);
	float s = along / (cell * mix(0.18, 0.40, fract(h.x * 17.7 + h.z)));
	if (abs(s) >= 1.0) {
		return vec4(0.0);
	}
	vec2 side = vec2(-dir.y, dir.x);
	float ac = dot(l, side) - (h.z - 0.5) * 0.5 * along * along / cell;
	float w = width * sqrt(1.0 - abs(s)) * (0.75 + 0.25 * s);
	float wp = max(w, px * 0.75);
	float cover = (1.0 - smoothstep(wp * 0.55, wp, abs(ac))) * min(w / wp, 1.0);
	return vec4(cover, side * sign(ac) * cover, clamp(ac / wp, -1.0, 1.0));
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
	wear_now = clamp(wear_now, 0.0, 1.0);
	float repair = clamp(part_repair < -0.5 ? repair_ratio : part_repair, 0.0, 1.0);
	// UV3.x: 0 protected (connectors, crystal, mount patch), 0.1 inner hull, 1 exposed outer plate
	float expose = clamp(tear_expose, 0.0, 1.0);
	bool mech = wound.z > 0.5;                       // player mech part with damage data
	bool inner_hull = mech && expose > 0.02 && expose < 0.25;
	float ex_out = mech ? smoothstep(0.30, 0.80, expose) : 0.0;   // only outer plates tear, crack and dent deeply
	if (mech) {
		wear_now *= mix(1.0, REPAIR_KEEP, smoothstep(0.35, 0.85, repair));
	}
	// gradients on the surface in view space: turn slopes (rise per metre) into a tilted normal
	vec3 geo_n = normalize(NORMAL);
	vec3 rowx = cross(dFdy(VERTEX), geo_n);
	vec3 rowy = cross(geo_n, dFdx(VERTEX));
	float det = dot(dFdx(VERTEX), rowx);
	float idet = abs(det) > 1e-14 ? 1.0 / det : 0.0;
	vec3 grad_u = (dFdx(UV.x) * rowx + dFdy(UV.x) * rowy) * idet;
	vec3 grad_v = (dFdx(UV.y) * rowx + dFdy(UV.y) * rowy) * idet;
	vec2 wdx = dFdx(wound.xy);
	vec2 wdy = dFdy(wound.xy);
	float uv_px = max(length(dFdx(UV)), length(dFdy(UV))) / machine_scale;
	vec3 bump = vec3(0.0);
	int id = clamp(surf, 0, SURFACE_COUNT - 1);
	vec4 phys = PHYS[id];
	vec4 kind4 = KIND[id];
	int kind = int(kind4.x + 0.5);
	int glow = int(kind4.y + 0.5);
	float layer = kind4.z;
	float ao = COLOR.r;
	float edge = COLOR.g;

	vec2 uv = UV * TILES[int(layer + 0.5)] / machine_scale + vec2(piece * 7.31, piece * 3.77);
	bool fine_grain = id == 44 || id == 45 || id == 51;   // oxblood, harness, saddle: seen from 2 m on man-sized figures
	if (fine_grain) {
		uv *= 2.6;
	}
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
	// inner hull machinery sits in baked shadow under the plates: lift its occlusion so ribs, pipes
	// and cables stay readable through a torn hole
	float opened = inner_hull && wound.z > 3.5 ? smoothstep(0.50, 0.62, wear_now) * (1.0 - smoothstep(1.3, 2.3, length(wound.xy))) : 0.0;
	ao = mix(ao, max(ao, 0.90), opened);
	float cavity = smoothstep(0.05, 0.75, 1.0 - ao);
	grime *= 1.0 - 0.6 * opened;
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
	float crack_mask = 0.0;

	if (kind == 0) { // armour plate: pearl metal or enamel
		normal_depth = 0.45;
		float dirt = cavity * mix(0.45, 1.0, grime);
		col = mix(col, CDIRT[id], clamp(grime * grime * 0.20 + dirt * 0.78, 0.0, 1.0));
		vec2 slope;
		float line = inlay_line(UV, UV2, slope);
		// chips start at the chamfers and eat inwards as the part takes damage
		float limit = 0.94 - 0.34 * edge * phys.w * rubbed;
		if (mech) { // player mechs: the paint flakes along the borders, the middle of a plate stays calm
			vec2 b2 = min(UV, UV2 - UV);
			float border = min(UV2.x, UV2.y) > 0.05 ? max(min(b2.x, b2.y), 0.0) / machine_scale : 1.0;
			limit -= worn * (0.03 + 0.42 * exp(-border * 15.0) * smoothstep(0.38, 0.60, big));
		} else {
			limit -= 0.50 * worn;
		}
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
		float soot = smoothstep(0.35, 0.95, worn * 1.25 * (0.35 + big)) * (mech ? 0.70 : 1.0);
		col *= 1.0 - 0.55 * soot;
		// pearl: metal that turns from warm to cool towards the silhouette
		float turn = 1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
		col *= mix(vec3(1.0), mix(vec3(1.03, 1.0, 0.95), vec3(0.93, 0.97, 1.06), turn), phys.z * (1.0 - chip) * (1.0 - line));
		coat = (0.22 + 0.30 * step(1.5, tier)) * (1.0 - chip) * (1.0 - soot) * (1.0 - dirt);
		emission += rarity_gold * line * gilt * step(1.5, tier) * 0.45;

		// ---- channels R and G on player mechs: scratches, gouges and dents in groups, calm metal in between
		if (mech && worn > 0.03) {
			vec2 p = UV / machine_scale;
			float sd = floor(piece * 255.0 + 0.5) * 0.173;
			float group = smoothstep(0.40, 0.58, big);
			float much = min(worn * 1.3, 1.0) * (0.45 + 0.55 * ex_out);
			vec4 fine = scar(p, 0.085, 0.75 * much * group, 0.0011, uv_px, sd);
			vec4 mid = scar(p.yx, 0.19, 0.80 * much * (0.3 + 0.7 * group), 0.0036, uv_px, sd + 3.1);
			vec4 deep = scar(p, 0.43, 0.72 * smoothstep(0.20, 0.80, much), 0.0120, uv_px, sd + 7.7);
			float cut_in = max(fine.x * 0.45, mid.x * 0.8);
			col = mix(col, vec3(0.11, 0.098, 0.085), cut_in * 0.9);
			metal = mix(metal, 0.9, cut_in);
			bump += (mid.y * grad_v + mid.z * grad_u) * 0.5;
			// a gouge: bright steel ploughed up on one flank, soot on the other
			col = mix(col, mix(vec3(0.07, 0.062, 0.055), vec3(0.56, 0.54, 0.51), smoothstep(-0.55, 0.35, deep.w)), deep.x);
			metal = mix(metal, 1.0, deep.x);
			rough = mix(rough, 0.34, deep.x);
			coat *= 1.0 - max(deep.x, cut_in);
			bump += (deep.y * grad_u + deep.z * grad_v) * 0.9;
			// shallow dents of blunt hits
			vec2 dp = p / 0.34 + sd;
			vec3 dh = hash32(floor(dp) + sd);
			if (dh.x < 0.55 * smoothstep(0.15, 0.80, much)) {
				vec2 dl = fract(dp) - 0.5 - (dh.yz - 0.5) * 0.45;
				float dr = length(dl) / mix(0.13, 0.27, dh.z);
				if (dr < 1.0) {
					float slope = dr * (1.0 - dr * dr) * 0.85;
					vec2 dd = dl / max(length(dl), 1e-4) * slope;
					bump += dd.x * grad_u + dd.y * grad_v;
					col *= 1.0 - 0.16 * (1.0 - dr * dr);
					ao *= 1.0 - 0.18 * (1.0 - dr);
				}
			}
		}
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
		if (variant >= 0.0) { // washed out, soaked or brown cloth
			col *= mix(0.60, 1.30, fract(variant * 5.7));
			col = mix(col, dot(col, vec3(0.45, 0.45, 0.10)) * vec3(1.30, 0.95, 0.70), 0.50 * fract(variant * 11.3));
		}
		col = mix(col, CDIRT[id], clamp(cavity * 0.55 + worn * 0.5 * big, 0.0, 1.0));
		normal_depth = 0.8;
	} else { // crystal, eyes, heat
		normal_depth = 0.10;
		float level = glow_floor + step(0.5, tier) * 0.45;
		// the crystal never tears; it only flickers as the part takes damage
		level *= 1.0 - float(mech) * smoothstep(0.30, 1.0, worn) * (0.28 + 0.28 * sin(TIME * 27.0 + piece * 19.0) * sin(TIME * 9.3 + 2.1));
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
		} else if (glow == 5) { // bed of coals: glowing cracks in a black crust, breathes slowly
			float hot = smoothstep(0.34, 0.60, 0.45 * big + 0.55 * field) * (0.82 + 0.18 * sin(TIME * 1.7 + piece * 40.0 + UV.x * 9.0));
			col = mix(CDIRT[id], C2[id], hot);
			emission = mix(C2[id] * 1.2, C1[id] * 3.6, hot * hot);
			rough = 0.9;
		} else {
			vec3 hot = mix(C1[id], vec3(0.06, 0.75, 0.95), thrust_level);
			col = hot;
			emission = hot * mix(0.9, 7.0, thrust_level);
		}
	}
	if (fine_grain) {
		normal_depth = 0.30;
	}
	if (variant >= 0.0 && kind < 3) { // soot and rust differ from soldier to soldier
		float s_ = fract(variant * 3.1) * 0.50 * smoothstep(0.35, 0.65, big);
		float r_ = smoothstep(0.60 - 0.20 * fract(variant * 17.9), 0.95, big * 0.6 + grime * 0.4) * 0.65;
		col = mix(col * (1.0 - s_), RUST * 0.75, r_);
		rough = mix(rough, 0.88, max(s_, r_));
		metal *= 1.0 - max(s_ * 0.5, r_ * 0.85);
	}
	if (kind == 0 && tier > 0.5 && tier < 1.5) { // slight rim on blue parts
		float rim = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 4.0);
		emission += rarity_blue * rim * 0.10;
	}

	// ---- repair gel (model list 4.7b): spreads over the part, cracks and holes close below it, then it fades
	float gel_a = 0.0;
	float gel_n = 0.5;
	if (repair > 0.001) {
		if (has_detail) {
			gel_n = texture(detail_data, vec3(UV / machine_scale * 0.55 + vec2(4.2, 9.1), 2.0)).r;
		}
		float spread = smoothstep(0.0, 0.45, repair);
		gel_a = smoothstep(0.0, 0.14, spread * 1.20 - (1.0 - smoothstep(0.25, 0.70, gel_n)) * 1.05) * (1.0 - smoothstep(0.55, 1.0, repair));
		gel_a *= kind < 3 ? 1.0 : 0.0;   // not on cloth, crystal and eyes
	}

	// ---- channels G and B: the one to three large wounds of a part. The builder placed them (Build.wound);
	// everything here is measured in wound radii, so it grows with the machine.
	float seed = floor(wound.z * 0.25);
	if (mech && seed > 0.5 && worn > 0.15 && has_detail && kind != 4) {
		vec2 q = wound.xy;
		float ql = max(length(q), 1e-4);
		float off_side = max(abs(wound.z - seed * 4.0 - 2.0) - 0.8, 0.0) * 2.5;
		float r = ql + off_side;
		if (r < 3.3) {
			vec3 gqx = (wdx.x * rowx + wdy.x * rowy) * idet;
			vec3 gqy = (wdx.y * rowx + wdy.y * rowy) * idet;
			vec3 outward = (q.x * gqx + q.y * gqy) / ql;      // away from the hole, 1 / radius in metres
			float inv_r = max(length(outward), 0.5);
			outward /= inv_r;
			float onset = 0.56 + 0.11 * mod(seed, 4.0);
			float q_px = max(length(wdx), length(wdy));
			float texels = log2(max(q_px * float(textureSize(detail_data, 0).x), 1e-3));
			vec2 shift_n = vec2(fract(seed * 0.377), fract(seed * 0.619));
			float n1 = textureLod(detail_data, vec3(q * 0.19 + shift_n, 1.0), max(texels - 2.4, 0.0)).b;
			float n2 = textureLod(detail_data, vec3(q * 0.62 + shift_n.yx, 3.0), max(texels - 0.7, 0.0)).g;
			if (inner_hull) {
				// embers and a few sparks behind the first tear of some parts
				float ember = exp(-ql * ql * 3.6) * smoothstep(onset, onset + 0.25, worn) * (1.0 - gel_a);
				if (mod(seed, 4.0) < 0.5 && ember > 0.01) {
					emission += vec3(1.0, 0.27, 0.05) * ember * (0.17 + 0.05 * sin(TIME * 5.0 + seed)) * smoothstep(0.35, 0.75, n1);
					float spark = hash12(floor(q * 13.0) + floor(TIME * 9.0) * 0.731 + seed);
					emission += vec3(1.0, 0.72, 0.34) * 5.0 * step(0.988, spark) * ember * (1.0 - smoothstep(0.10, 0.34, length(fract(q * 13.0) - 0.5)));
				}
			} else if (ex_out > 0.0) {
				float hurt = smoothstep(onset - 0.32, onset, worn) * ex_out;
				float grow = worn > onset ? sqrt(smoothstep(onset, 1.0, worn)) * ex_out : 0.0;
				float ragged = n1 * 0.55 + n2 * 0.45;
				vec2 corner;
				float u = r - tear_outline(q, seed, ragged, corner) * grow;
				float broken = -1.0;         // 0 front .. 1 back of the broken face, -1 elsewhere
				if (grow > 0.02 && u < 0.0) {
					// the view ray enters the hole: does it meet the broken face of the plate before it is through?
					vec3 v = normalize(VIEW);
					float nv = dot(geo_n, v);
					vec3 slide = (geo_n * nv - v) / max(nv, 0.20) * clamp(0.24 / inv_r, 0.018, 0.070);
					vec2 q2 = q + vec2(dot(gqx, slide), dot(gqy, slide));
					vec2 unused;
					float u2 = length(q2) + off_side - tear_outline(q2, seed, ragged, unused) * grow;
					if (u2 < 0.0) {
						if (gel_a < 0.35) {
							discard;
						}
						gel_a = 1.0;         // the gel spans the hole like a skin
						col = vec3(0.01, 0.06, 0.055);
						metal = 0.0;
					} else {
						broken = clamp(u / (u - u2), 0.0, 1.0);
					}
				}
				if (broken >= 0.0) {
					col = mix(vec3(0.52, 0.49, 0.45), vec3(0.13, 0.115, 0.10), smoothstep(0.0, 0.9, broken + (n2 - 0.5) * 0.5));
					metal = 1.0;
					rough = 0.38 + 0.25 * n2;
					coat = 0.0;
					ao = mix(0.95, 0.55, broken);
					NORMAL = normalize(-outward + geo_n * 0.45);
					bump = vec3(0.0);
				} else if (u >= 0.0) {
					// soot thrown outwards in streaks
					float ray = textureLod(detail_data, vec3(q / ql * 0.33 + shift_n + ql * 0.03, 2.0), 2.0).r;
					float soot = hurt * (exp(-pow(u / 0.50, 1.5)) + 0.50 * exp(-u * u / 1.1)) * mix(0.25, 1.35, smoothstep(0.30, 0.68, ray * 0.6 + n1 * 0.4));
					soot = clamp(soot, 0.0, 0.94);
					col = mix(col, col * vec3(0.10, 0.085, 0.07) + vec3(0.006, 0.005, 0.004), soot);   // keeps the hue of the paint
					rough = mix(rough, 0.90, soot * 0.9);
					metal = mix(metal, 0.25, soot * 0.8);
					coat *= 1.0 - soot;
					// paint burnt off around the hole, steel with temper colours
					float bare = (1.0 - smoothstep(0.17, 0.25, u + (ragged - 0.5) * 0.55)) * hurt;
					float heat = clamp(u * 3.0 + (n1 - 0.5) * 0.9, 0.0, 1.0);
					vec3 temper = mix(vec3(0.42, 0.28, 0.12), vec3(0.24, 0.12, 0.15), smoothstep(0.10, 0.45, heat));
					temper = mix(temper, vec3(0.13, 0.17, 0.27), smoothstep(0.45, 0.85, heat));
					if (kind == 0) {
						col = mix(col, temper * (0.75 + 0.5 * n2), bare * 0.92);
						metal = mix(metal, 1.0, bare);
						rough = mix(rough, 0.40, bare);
						coat *= 1.0 - bare;
					}
					// the blow pushed the plate inwards, the rim of the tear stands up again
					bump += outward * 0.50 * hurt * exp(-u * u / 0.30) * smoothstep(0.0, 0.3, ql);
					ao *= 1.0 - 0.35 * hurt * exp(-u * u / 0.12);
					if (grow > 0.02) {
						float lip_w = 0.060 + 0.11 * smoothstep(0.35, 0.65, n1);
						float lip = 1.0 - smoothstep(lip_w * 0.75, lip_w + q_px, u);
						col = mix(col, mix(vec3(0.66, 0.63, 0.59), vec3(0.36, 0.33, 0.30), smoothstep(0.45, 0.70, n2)), lip);
						metal = mix(metal, 1.0, lip);
						rough = mix(rough, 0.27, lip);
						ao = mix(ao, 1.0, lip * 0.6);
						bump -= outward * 1.25 * lip;
					}
					// cracks run on from the long corners
					float reach = mix(0.45, 1.80, fract(corner.y * 5.3)) * smoothstep(onset - 0.18, onset + 0.22, worn);
					float cw = 0.050 * (1.0 - u / max(reach, 0.01)) * (1.0 - smoothstep(0.05, 0.50, repair));
					if (cw > 0.0 && corner.y > 0.22) {
						float across = corner.x * max(r, 0.15) + (n1 - 0.5) * 0.55 * min(u, 1.0) + (n2 - 0.5) * 0.10 * min(u * 4.0, 1.0);
						float cp = max(cw, q_px * 0.8);
						float crack = (1.0 - smoothstep(cp * 0.45, cp, abs(across))) * cw / cp * ex_out;
						float ridge = (1.0 - smoothstep(cp, cp * 2.4, abs(across))) * step(0.0, across) * cw / cp * ex_out;
						col = mix(col, vec3(0.50, 0.47, 0.43), ridge * 0.65 * float(kind == 0));
						metal = mix(metal, 1.0, ridge * 0.65);
						col *= 1.0 - 0.94 * crack;
						metal *= 1.0 - 0.7 * crack;
						ao *= 1.0 - 0.6 * crack;
					}
				}
			}
		}
	}
	if (inner_hull) { // machinery behind torn armour: lift it out of the shadow, warm metal
		col = mix(col, col * vec3(2.0, 1.86, 1.66) + vec3(0.036, 0.032, 0.027), opened);
		emission += col * vec3(1.0, 0.86, 0.68) * 0.20 * opened;
	}
	if (mech) {
		NORMAL = normalize(NORMAL - bump);
	}
	if (gel_a > 0.001) {
		float fres = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.2);
		vec3 gel = vec3(0.05, 0.62, 0.55);
		float front = gel_a * (1.0 - gel_a) * 4.0 * step(repair, 0.5);   // thick bright rim while it spreads
		// clear film: tints what lies below, thicker and milkier towards the silhouette
		col = mix(col, col * vec3(0.20, 0.92, 0.84) + gel * (0.05 + 0.35 * fres), gel_a * 0.85);
		rough = mix(rough, 0.08, gel_a * 0.85);
		metal = mix(metal, 0.25, gel_a * 0.6);
		coat = max(coat, gel_a);
		emission += gel * (gel_a * (0.05 + 0.55 * fres) + front * 0.35);
		normal_depth = mix(normal_depth, 0.25, gel_a);
	}
	if (tell_color.a > 0.0) {
		// heat from inside: seams, recesses, edges and the outline glow, the plates in between stay readable
		float outline = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 3.0);
		float seam = smoothstep(0.35, 0.95, 1.0 - ao);
		vec3 hot = tell_color.rgb * tell_color.rgb * 2.4;
		col = mix(col, col * vec3(0.55, 0.30, 0.24), 0.8 * tell_color.a);   // the plate goes dark red, so the glow has contrast
		emission += hot * tell_color.a * (0.1 + 1.0 * edge + 0.9 * seam + 1.6 * outline);
	}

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
