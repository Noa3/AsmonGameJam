shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// One material for rocks, cliffs, ruins, wood and everything else that belongs to the land.
// The models carry the surface in their vertices, the textures are generated at the first start
// (src/systems/SurfaceLibrary.gd, recipes env_*.ptex).
//   COLOR.r  ambient occlusion            UV  metres on the surface (masonry, wood, tiles)
//   COLOR.g  worn edge or convex ridge    COLOR.a  random value per stone or board
//   COLOR.b  surface id / 255, table: env_palette.gdshaderinc (generated, do not edit)
// Rocks and single stones use triplanar mapping in object space, in real metres at any scale.
#include "env_palette.gdshaderinc"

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
uniform float slag_amount : hint_range(0.0, 1.0) = 0.0;
uniform vec3 slag_color : source_color = vec3(0.115, 0.108, 0.102);
uniform vec3 global_tint : source_color = vec3(1.0);

varying flat int surf;
varying flat float piece;
varying vec3 o_pos;
varying vec3 o_nrm;
varying vec3 w_pos;
varying flat vec3 ax_x;
varying flat vec3 ax_y;
varying flat vec3 ax_z;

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
	float h = l.col.a;
	float cavity = smoothstep(0.08, 0.80, 1.0 - ao);

	vec4 tint = ETINT[id];
	vec3 col = mix(l.col.rgb * tint.rgb, tint.rgb * (0.45 + 1.5 * dot(l.col.rgb, vec3(0.30, 0.55, 0.15))), tint.a);
	col *= 1.0 + (piece - 0.5) * phys.w;
	col *= mix(vec3(1.0), mix(vec3(0.95, 0.99, 1.04), vec3(1.05, 1.0, 0.92), fract(piece * 7.7)), min(phys.w * 1.6, 1.0));
	col *= mix(1.0, mix(0.72, 1.24, big * 0.6 + mid * 0.4), macro_strength * (1.0 - 0.6 * phys.y));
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

	// slag dust from the smelters: pale ash lying on flat ledges, in cavities and at the foot
	if (slag_amount > 0.0) {
		float ledge = clamp(flat_top * 0.90 + cavity * 0.50 + foot * 0.45 + (big - 0.5) * 0.35, 0.0, 1.0);
		float slag = smoothstep(0.32, 0.86, ledge + (h - 0.5) * 0.25) * slag_amount;
		col = mix(col, slag_color * mix(0.55, 1.75, h) * mix(0.8, 1.2, mid), slag * 0.88);
		rough = mix(rough, 0.96, slag);
		metal *= 1.0 - slag;
	}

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
