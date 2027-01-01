shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, diffuse_burley, specular_schlick_ggx;
// Second pass of hulk.tres: what years in the open leave on a dead machine. Lies on top of mech_part.gdshader.
// Rust runs down from edges and cavities, brass turns green, soil and moss climb up from the ground.
// COLOR.g is the burn around a hole here, not a chamfer. Height is measured from the origin of the model, so a wreck may stand anywhere.
#include "env_palette.gdshaderinc"

uniform sampler2DArray env_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable; // a = height
uniform sampler2DArray env_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray env_orm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_env = false;
uniform float moss_amount : hint_range(0.0, 1.0) = 0.6;
/// Up to this height in metres moss grows on anything; above it only a little in sheltered places.
uniform float moss_height : hint_range(0.1, 6.0) = 1.5;
uniform float soil_height : hint_range(0.0, 3.0) = 0.7;
uniform float rust_amount : hint_range(0.0, 1.0) = 0.6;
uniform vec3 rust_dark : source_color = vec3(0.235, 0.125, 0.075);
uniform vec3 rust_light : source_color = vec3(0.40, 0.235, 0.145);
uniform vec3 verdigris : source_color = vec3(0.285, 0.365, 0.315);
uniform vec3 soil_color : source_color = vec3(0.36, 0.305, 0.235);
uniform vec3 moss_tint : source_color = vec3(0.70, 0.66, 0.56);
/// Chalky skin of old paint and dust over everything: takes the polish away.
uniform float film : hint_range(0.0, 1.0) = 0.7;
uniform vec3 film_paint : source_color = vec3(0.525, 0.475, 0.39);
uniform vec3 film_metal : source_color = vec3(0.33, 0.295, 0.25);

/// Burnt paint around the holes (COLOR.g of the wrecks, see hulkkit.hole) and old soot in large patches.
uniform float soot : hint_range(0.0, 1.0) = 0.85;
uniform vec3 soot_color : source_color = vec3(0.155, 0.135, 0.12);

varying vec3 at;
varying vec3 up_n;
varying float high;
varying flat int surf;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up_n = MODEL_NORMAL_MATRIX * NORMAL;
	high = VERTEX.y;
	surf = int(COLOR.b * 255.0 + 0.5);
}

vec4 tri(float layer, float per_metre, vec3 p, vec3 w) {
	p *= per_metre;
	return texture(env_albedo, vec3(p.zy, layer)) * w.x + texture(env_albedo, vec3(p.xz, layer)) * w.y + texture(env_albedo, vec3(p.xy, layer)) * w.z;
}

void fragment() {
	if (!has_env) {
		discard;
	}
	vec3 n = normalize(up_n);
	vec3 w = pow(abs(n), vec3(4.0));
	w /= w.x + w.y + w.z;
	float cavity = 1.0 - COLOR.r;
	bool soil_bank = surf == 34;
	bool brass = surf == 2 || surf == 3 || surf == 4 || surf == 15;
	bool cloth = surf == 22 || surf == 23;
	bool stone = surf == 31;                           // dead crystal stays clean glass

	float big = tri(LAYER_LIMESTONE, 0.17, at + 3.1, w).a;
	float big2 = tri(LAYER_LIMESTONE, 0.085, at.zxy + 7.7, w).a;
	float mid = tri(LAYER_RUBBLE, 0.55, at, w).a;
	vec4 soil = tri(LAYER_SOIL, 0.45, at, w);
	// streaks: noise drawn out along the vertical, only on steep faces
	vec2 side = abs(n.x) > abs(n.z) ? at.zy : at.xy;
	float run = texture(env_albedo, vec3(side * vec2(1.30, 0.11), LAYER_SOIL)).a;
	float steep = 1.0 - smoothstep(0.55, 0.95, abs(n.y));

	// ---- rust on iron and paint, green on brass
	float r = big * 0.55 + mid * 0.30 + cavity * 0.55 + (run - 0.5) * 0.55 * steep;
	float limit = mix(1.05, 0.40, rust_amount);
	float rust = smoothstep(limit - 0.10, limit + 0.16, r);
	vec3 rust_c = mix(rust_dark, rust_light, smoothstep(0.30, 0.75, mid * 0.6 + run * 0.4));
	rust *= brass ? 0.55 : 0.88;
	rust_c = brass ? mix(verdigris, rust_dark, smoothstep(0.35, 0.65, run)) : rust_c;
	rust *= cloth || stone || soil_bank ? 0.0 : 1.0;

	// ---- soil that splashed up and lies on flat places
	float low = 1.0 - smoothstep(0.0, soil_height, high + (mid - 0.5) * 0.7);
	float lie = smoothstep(0.55, 0.95, n.y) * (1.0 - smoothstep(0.5, 4.5, high));
	float earth = clamp(max(low * 0.75, lie * smoothstep(0.35, 0.62, soil.a * 0.5 + big * 0.5) * 0.75), 0.0, 1.0);
	earth = soil_bank ? 1.0 : earth * (stone ? 0.5 : 1.0);
	vec3 earth_c = mix(soil.rgb, soil_color * (0.6 + 0.8 * soil.a), 0.55);

	// ---- moss: on top, in the shade, near the ground
	vec4 m = tri(LAYER_MOSS, 0.55, at, w);
	float want = smoothstep(-0.15, 0.85, n.y) * (1.0 - smoothstep(moss_height * 0.35, moss_height, high + (big - 0.5) * 1.2));
	want += 0.35 * cavity * smoothstep(0.0, 0.6, n.y) + (soil_bank ? 0.45 : 0.0);
	float t = want * (0.55 + 0.9 * moss_amount) - (1.0 - big) * 0.55 - (1.0 - m.a) * 0.45;
	float moss = smoothstep(0.0, 0.14, t) * step(0.001, moss_amount) * (stone ? 0.0 : cloth ? 0.45 : 1.0);

	// layers from below: film, rust, soil, moss (premultiplied)
	float a = clamp(film * (0.55 + 0.9 * big), 0.0, 0.92) * (stone || cloth ? 0.35 : 1.0);
	vec3 col = (surf < 2 ? film_paint * (0.72 + 0.50 * big) : film_metal * (0.6 + 0.7 * big)) * mix(1.0, 0.55, cavity) * a;
	float black = smoothstep(0.15, 0.75, COLOR.g * 1.15 + (big - 0.5) * 1.1 * step(0.01, COLOR.g));
	black = max(black, 0.55 * smoothstep(0.60, 0.85, big2 * 0.7 + cavity * 0.5)) * soot * (soil_bank || stone ? 0.0 : 1.0);
	col = mix(col, soot_color * (0.6 + 0.8 * mid), black);
	a = mix(a, 1.0, black);
	rust *= 1.0 - 0.5 * black;
	col = mix(col, rust_c, rust);
	a = mix(a, 1.0, rust);
	col = mix(col, earth_c, earth);
	a = mix(a, 1.0, earth);
	col = mix(col, m.rgb * moss_tint, moss);
	a = mix(a, 1.0, moss);
	col /= max(a, 0.001);

	// thickness of moss and crust
	float h = (m.a * 0.030 + 0.012) * moss + rust * mid * 0.004 + earth * soil.a * 0.010;
	vec3 gn = normalize(NORMAL);
	vec3 rx = cross(dFdy(VERTEX), gn);
	vec3 ry = cross(gn, dFdx(VERTEX));
	float det = dot(dFdx(VERTEX), rx);
	vec3 slope = abs(det) > 1e-12 ? (dFdx(h) * rx + dFdy(h) * ry) / det : vec3(0.0);
	NORMAL = normalize(gn - clamp(slope, vec3(-1.2), vec3(1.2)));

	ALBEDO = col;
	ALPHA = a;
	ROUGHNESS = 0.94;
	METALLIC = 0.0;
	SPECULAR = 0.25;
	AO = mix(1.0, COLOR.r, 0.85);
	AO_LIGHT_AFFECT = 0.25;
}
