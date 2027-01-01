shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Stone of the sky fortress (Mission 3). Walls, rocks and copings work like env_part.gdshader and read the same vertex
// data and textures. Level faces of `slate` and `ashlar` are paving: the slabs are drawn here, so that no two bays repeat.
//   UV       counts courses (1 = height of one course), see slabs() in blender/mission3/common.py
//   COLOR.g  worn walkway 0..1      slate = long slabs in running bond, ashlar = pale court slabs of mixed size
// Oil, standing water, replaced and cracked slabs and the large patches lie in world space and run across modules.
#include "res://assets/shaders/env_palette.gdshaderinc"

uniform sampler2DArray env_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable; // a = height
uniform sampler2DArray env_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;  // rg
uniform sampler2DArray env_orm : filter_linear_mipmap_anisotropic, repeat_enable;                  // r = AO, g = roughness
uniform bool has_env = false;
/// Moss and short grass on ledges, tops and in joints. 0 none, 1 overgrown.
uniform float moss_amount : hint_range(0.0, 1.0) = 0.5;
uniform vec3 moss_tint : source_color = vec3(1.0, 1.0, 1.0);
/// Earth and dust in cavities, at the foot and on flat tops.
uniform float dirt_amount : hint_range(0.0, 1.0) = 0.6;
uniform vec3 dirt_color : source_color = vec3(0.29, 0.255, 0.205);
/// Dark splash zone just above the origin of the model, in metres. 0 = off.
uniform float foot_height : hint_range(0.0, 4.0) = 0.7;
/// Light and dark patches over many metres, hides the tiling.
uniform float macro_strength : hint_range(0.0, 1.0) = 0.65;
/// Smoke and ash. Mission 2 uses 0.7 for its gorge.
uniform float soot : hint_range(0.0, 1.0) = 0.0;
uniform vec3 soot_color : source_color = vec3(0.075, 0.068, 0.064);
/// Rain: darker and smoother.
uniform float wetness : hint_range(0.0, 1.0) = 0.0;
/// World height of a water line: stones below it are wet.
uniform float water_line = -1000.0;
/// Dark run-off marks on steep faces.
uniform float streak_strength : hint_range(0.0, 1.0) = 0.65;
/// Mission 2 gorge: rust run-off on steep faces and pale slag dust on ledges. 0 = off.
uniform float rust_amount : hint_range(0.0, 1.0) = 0.0;
uniform vec3 rust_color : source_color = vec3(0.40, 0.19, 0.085);
/// Oil and grease on the paving.
uniform float oil_amount : hint_range(0.0, 1.0) = 0.5;
/// Standing rain water on the paving.
uniform float puddles : hint_range(0.0, 1.0) = 0.45;
uniform vec3 dock_dark : source_color = vec3(0.33, 0.355, 0.385);
uniform vec3 dock_light : source_color = vec3(0.47, 0.49, 0.51);
uniform vec3 court_dark : source_color = vec3(0.52, 0.49, 0.44);
uniform vec3 court_light : source_color = vec3(0.70, 0.66, 0.59);
uniform vec3 global_tint : source_color = vec3(1.0);

varying flat int surf;
varying flat float piece;
varying vec3 o_pos;
varying vec3 o_nrm;
varying vec3 w_pos;
varying flat vec3 ax_x;
varying flat vec3 ax_y;
varying flat vec3 ax_z;
varying flat float place;   // another number for every module

void vertex() {
	surf = int(COLOR.b * 255.0 + 0.5);
	piece = COLOR.a;
	vec3 s = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	o_pos = VERTEX * s;
	o_nrm = normalize(NORMAL / s);
	ax_x = MODEL_MATRIX[0].xyz / s.x;
	ax_y = MODEL_MATRIX[1].xyz / s.y;
	ax_z = MODEL_MATRIX[2].xyz / s.z;
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	place = fract(sin(dot(floor(MODEL_MATRIX[3].xz + 0.5), vec2(12.9898, 78.233))) * 437.585) * 91.0;
}

struct Layer {
	vec4 col;   // rgb, a = height
	vec2 orm;   // AO, roughness
	vec3 bump;  // object space offset of the normal
};

void plane(inout Layer l, float w, float id, vec2 uv, vec2 dx, vec2 dy, vec3 t, vec3 up) {
	vec2 n = textureGrad(env_normal, vec3(uv, id), dx, dy).xy * 2.0 - 1.0;
	l.col += textureGrad(env_albedo, vec3(uv, id), dx, dy) * w;
	l.orm += textureGrad(env_orm, vec3(uv, id), dx, dy).xy * w;
	l.bump += (t * n.x + up * n.y) * w;
}

Layer sample_tri(float id, vec3 p, vec3 dx, vec3 dy, vec3 n) {
	Layer l = Layer(vec4(0.0), vec2(0.0), vec3(0.0));
	vec3 w = pow(abs(n), vec3(5.0));
	w = max(w / (w.x + w.y + w.z) - 0.06, 0.0);
	w /= w.x + w.y + w.z;
	if (w.x > 0.0) {
		plane(l, w.x, id, vec2(p.z, -p.y) + 0.37, vec2(dx.z, -dx.y), vec2(dy.z, -dy.y), vec3(0, 0, 1), vec3(0, 1, 0));
	}
	if (w.y > 0.0) {
		plane(l, w.y, id, p.xz + 0.71, dx.xz, dy.xz, vec3(1, 0, 0), vec3(0, 0, -1));
	}
	if (w.z > 0.0) {
		plane(l, w.z, id, vec2(p.x, -p.y), vec2(dx.x, -dx.y), vec2(dy.x, -dy.y), vec3(1, 0, 0), vec3(0, 1, 0));
	}
	return l;
}

// Colour only, for the second and larger scale.
vec4 sample_col(float id, vec3 p, vec3 dx, vec3 dy, vec3 n) {
	vec3 w = pow(abs(n), vec3(5.0));
	w = max(w / (w.x + w.y + w.z) - 0.12, 0.0);
	w /= w.x + w.y + w.z;
	vec4 c = vec4(0.0);
	if (w.x > 0.0) {
		c += textureGrad(env_albedo, vec3(p.z, -p.y, id), vec2(dx.z, -dx.y), vec2(dy.z, -dy.y)) * w.x;
	}
	if (w.y > 0.0) {
		c += textureGrad(env_albedo, vec3(p.zx, id), dx.zx, dy.zx) * w.y;
	}
	if (w.z > 0.0) {
		c += textureGrad(env_albedo, vec3(p.x, -p.y, id), vec2(dx.x, -dx.y), vec2(dy.x, -dy.y)) * w.z;
	}
	return c;
}

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

// One slab: xy = name, zw = signed distance to the nearest joint along u and v (units of a course).
vec4 running_bond(vec2 uv) {
	float row = floor(uv.y);
	float x = uv.x * 0.60 + hash(vec2(row, place)) * 7.0;
	float c = floor(x);
	float f = x - c;
	float j0 = (hash(vec2(c, row + place)) - 0.5) * 0.44;
	float j1 = (hash(vec2(c + 1.0, row + place)) - 0.5) * 0.44;
	if (f < j0) {
		j1 = j0;
		c -= 1.0;
		j0 = (hash(vec2(c, row + place)) - 0.5) * 0.44;
		f += 1.0;
	} else if (f > 1.0 + j1) {
		c += 1.0;
		j0 = j1;
		j1 = (hash(vec2(c + 1.0, row + place)) - 0.5) * 0.44;
		f -= 1.0;
	}
	float l = (f - j0) / 0.60;
	float r = (1.0 + j1 - f) / 0.60;
	float fy = uv.y - row;
	return vec4(c, row, l < r ? -l : r, fy < 0.5 ? -fy : 1.0 - fy);
}

vec4 court_bond(vec2 uv) {
	vec2 g = floor(uv * 0.5);
	vec2 p = uv - g * 2.0;
	float k = hash(g + place);
	vec2 s = k < 0.30 ? vec2(2.0) : (k < 0.55 ? vec2(2.0, 1.0) : (k < 0.80 ? vec2(1.0, 2.0) : vec2(1.0)));
	vec2 c = floor(p / s);
	vec2 q = p - c * s;
	return vec4(g * 2.0 + c, q.x < s.x * 0.5 ? -q.x : s.x - q.x, q.y < s.y * 0.5 ? -q.y : s.y - q.y);
}

void paving(int id, vec2 uv, float lane, float ao, vec3 t, vec3 b, vec3 n, float big, float mid,
		out vec3 col, out float rough, out vec3 nrm) {
	vec4 s = id == 26 ? running_bond(uv) : court_bond(uv);
	float fw = max(length(dFdx(uv)), length(dFdy(uv)));
	float near = 1.0 - smoothstep(0.10, 0.45, fw);         // joints melt into the tone before they flicker
	float r0 = hash(s.xy + place * 1.7);
	float r1 = hash(s.yx + place * 0.9 + 17.0);
	vec2 wp = w_pos.xz;
	float huge = smoothstep(0.34, 0.62, texture(env_albedo, vec3(wp * 0.0041 + 0.2, LAYER_MOSS)).a);
	float fine = texture(env_albedo, vec3(wp * 0.21 + 0.6, LAYER_MOSS)).a;

	// grain of the slab: turned and shifted from stone to stone
	vec2 g = (r0 < 0.5 ? wp : vec2(-wp.y, wp.x)) * 0.34 + vec2(r0, r1) * 7.0;
	vec2 gx = (r0 < 0.5 ? dFdx(wp) : vec2(-dFdx(wp).y, dFdx(wp).x)) * 0.34;
	vec2 gy = (r0 < 0.5 ? dFdy(wp) : vec2(-dFdy(wp).y, dFdy(wp).x)) * 0.34;
	vec4 tex = textureGrad(env_albedo, vec3(g, LAYER_LIMESTONE), gx, gy);
	vec2 tn = textureGrad(env_normal, vec3(g, LAYER_LIMESTONE), gx, gy).xy * 2.0 - 1.0;
	float grain = dot(tex.rgb, vec3(0.3, 0.55, 0.15));

	col = id == 26 ? mix(dock_dark, dock_light, r0) : mix(court_dark, court_light, r0);
	col *= mix(vec3(0.94, 0.99, 1.05), vec3(1.06, 1.0, 0.92), r1);
	float fresh = step(0.955, r1) * (1.0 - lane);          // a replaced slab now and then
	col = mix(col, col * 1.28 + 0.02, fresh);
	col *= mix(1.0, 0.55 + 1.15 * grain, 0.75);
	// patches: 80 m, 18 m, 250 m
	col *= mix(1.0, mix(0.50, 1.26, big * 0.45 + mid * 0.30 + huge * 0.25), macro_strength);
	col = mix(col, col * vec3(1.08, 0.98, 0.88), 0.45 * smoothstep(0.45, 0.9, mid * 0.5 + fine * 0.5) * (1.0 - fresh));
	rough = 0.80 - 0.10 * r0 + 0.12 * (1.0 - grain);

	// joints: open, earth filled, washed out in places
	float e = min(abs(s.z), abs(s.w));
	float w = mix(0.010, 0.022, r1);
	float joint = (1.0 - smoothstep(w, w + max(0.012, fw), e)) * near;
	float rim = (1.0 - smoothstep(w, w + 0.055 + fw, e)) * near;
	col *= 1.0 - 0.16 * (1.0 - near) * 0.6;
	col = mix(col, dirt_color * mix(0.30, 0.75, fine), joint * 0.82);
	col *= 1.0 - 0.14 * rim;
	rough = mix(rough, 0.95, joint);

	// a cracked slab: one wandering line
	float ck = step(r0, 0.075) * near;
	vec2 cd = vec2(s.z, s.w) + vec2(r1 - 0.5, 0.5 - r1);
	float crack = ck * (1.0 - smoothstep(0.004, 0.012 + fw, abs(cd.x * (r1 - 0.3) + cd.y * 0.7 + (fine - 0.5) * 0.35)));
	col *= 1.0 - 0.6 * crack;

	// dust and soil where nobody walks, stone polished where everybody does
	float soil = smoothstep(0.52, 0.95, fine * 0.55 + big * 0.35 + 0.35 * smoothstep(0.05, 0.6, 1.0 - ao)) * dirt_amount * (1.0 - lane * 0.85);
	col = mix(col, dirt_color * mix(0.7, 1.2, grain), soil * 0.42);
	float trod = lane * smoothstep(0.10, 0.70, grain * 0.6 + mid * 0.5);
	col = mix(col, min(col * 1.42 + 0.014, vec3(0.62)), trod * 0.8);
	rough = mix(rough, 0.46, trod * 0.6);

	// oil: drips and smears around a few places of an 8 m grid
	vec2 oc = floor(wp / 8.0);
	vec2 oq = fract(wp / 8.0) - 0.5 - (vec2(hash(oc), hash(oc + 31.0)) - 0.5) * 0.5;
	float od = length(oq * vec2(1.0, mix(0.35, 1.5, hash(oc + 7.0)))) * 8.0 / mix(0.6, 3.4, hash(oc + 3.0) * hash(oc + 5.0) * 1.5);
	float oil = (1.0 - smoothstep(0.35, 1.0, od + (fine - 0.5) * 1.5)) * step(1.0 - oil_amount * 1.05 * smoothstep(0.30, 0.95, big * 0.55 + huge * 0.55), hash(oc + 11.0)) * (id == 26 ? 1.0 : 0.35);
	col = mix(col, vec3(0.018, 0.016, 0.014), oil * 0.74);
	rough = mix(rough, 0.30, oil * 0.8);

	// bevel of the slab edge, a slight tilt per slab, grain
	vec2 k = (1.0 - smoothstep(vec2(w), vec2(w + 0.05), abs(s.zw))) * sign(s.zw) * near;
	nrm = n + (t * k.x + b * k.y) * 0.55 + t * ((r0 - 0.5) * 0.030) + b * ((r1 - 0.5) * 0.030);
	nrm += (t * tn.x + b * tn.y) * 0.38 * mix(1.0, 0.5, trod);

	// rain water: wide damp patches, mirrors in the hollows
	float low = big * 0.30 + mid * 0.42 + fine * 0.30 + (r1 - 0.5) * 0.10 - oil * 0.1;
	float damp = smoothstep(0.66 - puddles * 0.34, 0.86 - puddles * 0.34, low);
	float pool = smoothstep(0.84 - puddles * 0.30, 0.90 - puddles * 0.30, low + rim * 0.03);
	col *= mix(1.0, 0.54, damp);
	rough = mix(rough, rough * 0.62, damp);
	rough = mix(rough, 0.07, pool);
	nrm = mix(nrm, n, pool * 0.94);
}

void fragment() {
	int id = clamp(surf, 0, ENV_COUNT - 1);
	vec4 map = EMAP[id];
	vec4 phys = EPHYS[id];
	vec2 grow = EGROW[id].xy;
	float ao = COLOR.r;
	float edge = COLOR.g;
	vec3 n = normalize(o_nrm);
	vec3 dpx = dFdx(o_pos);
	vec3 dpy = dFdy(o_pos);
	vec3 wn0 = ax_x * n.x + ax_y * n.y + ax_z * n.z;

	// patches over 9 and 40 m, in world space so that neighbours and instances differ
	float big = 0.5;
	float mid = 0.5;
	if (has_env) {
		vec2 wp = w_pos.xz + w_pos.y * vec2(0.83, -0.61);
		big = smoothstep(0.30, 0.66, texture(env_albedo, vec3(wp * 0.0125, LAYER_MOSS)).a);
		mid = smoothstep(0.28, 0.68, texture(env_albedo, vec3(wp * 0.055 + 0.3, LAYER_MOSS)).a);
	}

	if (has_env && (id == 26 || id == 4) && wn0.y > 0.88) {
		vec2 ux = dFdx(UV);
		vec2 uy = dFdy(UV);
		float s = dot(n, cross(dpx, dpy)) < 0.0 ? -1.0 : 1.0;
		vec3 t = normalize((cross(dpy, n) * ux.x + cross(n, dpx) * uy.x) * s + vec3(1e-7));
		vec3 b = normalize((cross(dpy, n) * ux.y + cross(n, dpx) * uy.y) * s + vec3(1e-7));
		vec3 pc;
		vec3 pn;
		float pr;
		paving(id, UV, edge, ao, t, b, n, big, mid, pc, pr, pn);
		ALBEDO = mix(pc, soot_color, soot * 0.35) * global_tint;
		ROUGHNESS = clamp(pr, 0.05, 1.0);
		METALLIC = 0.0;
		SPECULAR = 0.45;
		AO = ao;
		AO_LIGHT_AFFECT = 0.22;
		vec3 wn = ax_x * pn.x + ax_y * pn.y + ax_z * pn.z;
		NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wn), 0.0)).xyz);
	} else {

	Layer l = Layer(vec4(0.45, 0.42, 0.36, 0.5), vec2(1.0, 0.85), vec3(0.0));
	if (has_env) {
		if (map.y > 0.5) {
			// every stone shows another part of the texture
			vec3 off = vec3(piece * 7.31, piece * 3.77, piece * 5.13) * step(0.101, phys.w);
			l = sample_tri(map.x, o_pos * map.z + off, dpx * map.z, dpy * map.z, n);
			if (EGROW[id].z > 0.0) {
				float k = map.z * 0.233;
				vec4 wide = sample_col(map.x, o_pos * k + 0.5, dpx * k, dpy * k, n);
				l.col = mix(l.col, wide, EGROW[id].z * vec4(1.0, 1.0, 1.0, 0.4));
			}
		} else {
			vec2 uv = vec2(UV.x, -UV.y) * map.z;
			uv.y += piece * 7.31 * step(0.11, phys.w);
			vec2 ux = dFdx(UV);
			vec2 uy = dFdy(UV);
			float s = dot(n, cross(dpx, dpy)) < 0.0 ? -1.0 : 1.0;
			vec3 t = (cross(dpy, n) * ux.x + cross(n, dpx) * uy.x) * s;
			vec3 b = (cross(dpy, n) * ux.y + cross(n, dpx) * uy.y) * s;
			l = Layer(vec4(0.0), vec2(0.0), vec3(0.0));
			plane(l, 1.0, map.x, uv, dFdx(UV) * vec2(1, -1) * map.z, dFdy(UV) * vec2(1, -1) * map.z,
					normalize(t + vec3(1e-7)), normalize(b + vec3(1e-7)));
		}
	}
	// bare rock of the keels: relief of several metres, dipping beds, ochre and dark bands, black clefts
	float beds = 1.0;
	if (has_env && id == 0) {
		float k = 0.047;
		Layer far_l = sample_tri(map.x, o_pos * k + 0.31, dpx * k, dpy * k, n);
		l.bump = l.bump * 1.15 + far_l.bump * 1.7;
		float st = dot(o_pos, vec3(0.34, 0.91, 0.22)) * 0.30 + (far_l.col.a - 0.5) * 1.5;
		float f = fract(st);
		float b0 = hash(vec2(floor(st), 3.0));
		float b1 = hash(vec2(floor(st) + 1.0, 3.0));
		float bd = mix(b0, b1, smoothstep(0.86, 1.0, f));
		beds = mix(0.66, 1.26, bd) * mix(0.62, 1.14, smoothstep(0.22, 0.58, far_l.col.a)) * (1.0 - 0.28 * smoothstep(0.90, 0.99, f));
		beds *= 1.0 - 0.50 * smoothstep(0.25, 0.85, 1.0 - COLOR.r);
		l.col.rgb = mix(l.col.rgb, l.col.rgb * vec3(1.24, 0.98, 0.72), 0.75 * smoothstep(0.58, 0.95, bd));
	}
	float h = l.col.a;
	float cavity = smoothstep(0.08, 0.80, 1.0 - ao);

	vec4 tint = ETINT[id];
	vec3 col = mix(l.col.rgb * tint.rgb, tint.rgb * (0.45 + 1.5 * dot(l.col.rgb, vec3(0.30, 0.55, 0.15))), tint.a);
	col *= 1.0 + (piece - 0.5) * phys.w;
	col *= mix(vec3(1.0), mix(vec3(0.95, 0.99, 1.04), vec3(1.05, 1.0, 0.92), fract(piece * 7.7)), min(phys.w * 1.6, 1.0));
	col *= mix(1.0, mix(0.72, 1.24, big * 0.6 + mid * 0.4), macro_strength * (1.0 - 0.6 * phys.y));
	col *= beds;
	float rough = clamp(l.orm.y + phys.x, 0.05, 1.0);

	// worn, lighter ridges, broken up by the height of the texture
	float worn = edge * phys.z * smoothstep(0.15, 0.65, h + mid * 0.25);
	col = mix(col, min(col * 1.30 + 0.012, vec3(0.62)), worn * 0.60);
	rough = mix(rough, mix(0.90, 0.34, phys.y), worn * 0.5);

	// water runs down steep faces: dark algae streaks, a little lighter lime between them
	if (has_env) {
		vec2 su = abs(wn0.x) > abs(wn0.z) ? w_pos.zy : w_pos.xy;
		float run = texture(env_albedo, vec3(su * vec2(0.62, 0.030) + 0.17, LAYER_MOSS)).a;
		float steep = 1.0 - smoothstep(0.35, 0.75, abs(wn0.y));
		float streak = smoothstep(0.47, 0.66, run + (mid - 0.5) * 0.14) * steep * streak_strength * (1.0 - phys.y);
		col = mix(col, col * vec3(0.66, 0.67, 0.67), streak);
		rough = mix(rough, rough * 0.90, streak);
		// rust bleeding down blasted faces (Mission 2)
		float rust = smoothstep(0.50, 0.70, run * 0.85 + 0.15 * mid) * steep * rust_amount;
		col = mix(col, rust_color * mix(0.55, 1.6, h) * mix(0.8, 1.2, mid), rust * 0.80);
		rough = mix(rough, 0.88, rust * 0.6);
	}
	col *= 1.0 - 0.22 * cavity * mid;

	vec3 bumped = normalize(n + l.bump * map.w);
	vec3 wn = ax_x * bumped.x + ax_y * bumped.y + ax_z * bumped.z;

	// earth: cavities, flat tops, splash zone at the foot
	float foot = foot_height > 0.0 ? 1.0 - smoothstep(0.0, foot_height * (0.4 + mid), o_pos.y) : 0.0;
	float flat_top = smoothstep(0.72, 0.95, wn0.y);
	float dirt = clamp(cavity * 0.85 + flat_top * 0.40 + foot * 0.65 * (1.0 - max(wn0.y, 0.0)), 0.0, 1.0) * grow.y * dirt_amount;
	dirt *= smoothstep(-0.25, 0.45, dirt * 0.9 + 0.35 - h * 0.7);
	col = mix(col, dirt_color * mix(0.65, 1.25, h) * mix(0.8, 1.15, mid), clamp(dirt, 0.0, 0.92));
	rough = mix(rough, 0.95, dirt);
	float metal = phys.y * (1.0 - dirt);

	// moss and grass settle where water and earth stay
	float up = smoothstep(0.18, 0.92, wn.y * 0.65 + wn0.y * 0.35);
	float want = up * 0.84 + cavity * 0.30 * smoothstep(0.10, 0.55, wn.y) + foot * 0.10 + (big - 0.5) * 0.50 + (mid - 0.5) * 0.55;
	want += flat_top * 0.14;
	float moss = want * grow.x - (1.0 - moss_amount * (1.0 - soot * 0.9)) * 0.95 + 0.06;
	moss = smoothstep(0.0, 0.34, moss + (0.5 - h) * 0.50) * step(0.001, moss_amount);
	if (has_env && moss > 0.003) {
		vec2 mp = w_pos.xz / (SIZE_MOSS * 0.62) + w_pos.y * 0.13;
		vec4 mc = texture(env_albedo, vec3(mp, LAYER_MOSS));
		vec2 mn = texture(env_normal, vec3(mp, LAYER_MOSS)).xy * 2.0 - 1.0;
		moss = smoothstep(0.0, 0.95, moss * 1.60 - 0.66 + mc.a * 0.85);
		vec3 mossy = mc.rgb * moss_tint * mix(0.72, 1.12, mid);
		mossy = mix(mossy, dirt_color * 0.8, 0.25 * smoothstep(0.35, 0.8, big)); // dry, earthy patches
		col = mix(col, mossy, moss * 0.94);
		rough = mix(rough, 0.95, moss);
		metal *= 1.0 - moss;
		vec3 m_n = normalize(wn0 + vec3(mn.x, 0.0, -mn.y) * 0.9);
		wn = mix(wn, m_n, moss * 0.85);
	}
	if (id == 10) {
		col *= moss_tint;
	}

	float wet = clamp(max(wetness, 1.0 - smoothstep(-0.05, 0.25, w_pos.y - water_line - mid * 0.25)), 0.0, 1.0);
	col *= mix(1.0, 0.52, wet * (1.0 - metal));
	rough = mix(rough, rough * 0.38, wet);

	float ash = clamp(soot * (0.72 + 0.35 * up + 0.35 * cavity + 0.45 * (mid - 0.5) - 0.30 * worn), 0.0, 1.0);
	col = mix(col, soot_color * mix(0.55, 1.7, h) * mix(0.8, 1.2, big), ash * 0.90);
	metal *= 1.0 - ash * 0.8;

	ALBEDO = col * global_tint;
	ROUGHNESS = clamp(rough, 0.05, 1.0);
	METALLIC = metal;
	SPECULAR = 0.42;
	AO = ao * mix(1.0, l.orm.x, 0.8);
	AO_LIGHT_AFFECT = 0.22;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wn), 0.0)).xyz);
	}
}
