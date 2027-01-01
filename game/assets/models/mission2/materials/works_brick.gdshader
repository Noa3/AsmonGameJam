shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Masonry of the works in Mission 2: brick in Flemish bond at its real size (255 x 70 mm, 10 mm joints),
// sandstone trim and granite setts. Computed from UV in metres, no textures, sharp at any distance.
//   COLOR.r  ambient occlusion   COLOR.g  worn edge   COLOR.a  random value per piece
//   COLOR.b  surface id / 255 of palette.ENV: 22 brick, 2 limestone (dressed stone), 4 ashlar (setts),
//            3 core (track ballast), 17 terracotta (bricks on edge of an arch: UV.x along the arch, UV.y across the rings)
// Builders use it with material = "works_brick".

/// Smoke of the furnaces on walls and ledges.
uniform float soot : hint_range(0.0, 1.0) = 0.45;
/// Water that ran down from sills, gutters and girders.
uniform float streaks : hint_range(0.0, 1.0) = 0.6;
/// Rising damp and salt at the foot of a wall, height in metres.
uniform float damp_height : hint_range(0.0, 5.0) = 1.6;
uniform vec3 brick_color : source_color = vec3(0.405, 0.245, 0.195);
uniform vec3 stone_color : source_color = vec3(0.47, 0.44, 0.385);
uniform vec3 sett_color : source_color = vec3(0.40, 0.385, 0.36);
uniform vec3 mortar_color : source_color = vec3(0.42, 0.385, 0.33);

varying flat int surf;
varying flat float piece;
varying vec3 w_pos;
varying vec3 w_nrm;

void vertex() {
	surf = int(COLOR.b * 255.0 + 0.5);
	piece = COLOR.a;
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	w_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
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

float fbm(vec2 p) {
	return noise(p) * 0.5 + noise(p * 2.13 + 7.1) * 0.3 + noise(p * 4.57 + 3.3) * 0.2;
}

// Distance to the nearest joint (x along, y across the course), two random values of the brick.
// The bond repeats every 0.4 x 0.16 m, so it runs on across modules of the 2 m grid.
vec4 flemish(vec2 uv, out float header) {
	const float H = 0.08;
	const float P = 0.4;
	const float S = 0.2667;
	float r = floor(uv.y / H + 0.001);
	float x = uv.x + mod(r, 2.0) * 0.2;
	float c = floor(x / P);
	float a = x - c * P;
	header = step(S, a);
	float len = mix(S, P - S, header);
	a -= header * S;
	float b = uv.y - r * H;
	return vec4(a < len - a ? a : a - len, b < H - b ? b : b - H, hash(vec2(c * 2.0 + header, r)), hash(vec2(r, c * 2.0 + header + 91.0)));
}

vec4 grid(vec2 uv, vec2 s, float shift) {
	float r = floor(uv.y / s.y);
	float x = uv.x + mod(r, 2.0) * s.x * 0.5 + hash(vec2(r, 5.0)) * shift;
	float c = floor(x / s.x);
	float a = x - c * s.x;
	float b = uv.y - r * s.y;
	return vec4(a < s.x - a ? a : a - s.x, b < s.y - b ? b : b - s.y, hash(vec2(c, r)), hash(vec2(r, c + 47.0)));
}

void fragment() {
	float ao = COLOR.r;
	float px = max(max(fwidth(UV.x), fwidth(UV.y)), 1e-5);
	vec3 n = normalize(w_nrm);
	// coordinates that run over the whole wall, so that stains cross the borders of the modules
	vec2 wall = vec2(abs(n.z) > abs(n.x) ? w_pos.x : w_pos.z, w_pos.y);
	if (abs(n.y) > 0.7) {
		wall = w_pos.xz;
	}
	float big = fbm(wall * 0.23 + 11.0);
	float mid = fbm(wall * 1.3);
	float fine = noise(UV * 90.0) * (1.0 - smoothstep(0.004, 0.02, px)) + 0.5 * smoothstep(0.004, 0.02, px);
	float grain = mix(0.5, fbm(UV * 23.0), 1.0 - smoothstep(0.012, 0.06, px));

	vec3 col;
	float rough = 0.88;
	vec2 bump = vec2(0.0);
	float joint = 0.0;
	if (surf == 22 || surf == 17 || surf == 4) {
		float header = 0.0;
		vec4 b = surf == 22 ? flemish(UV, header) : grid(UV, surf == 4 ? vec2(0.20, 0.125) : vec2(0.08, 0.125), surf == 4 ? 0.05 : 0.0);
		float half_joint = surf == 4 ? 0.007 : 0.005;
		vec2 d = abs(b.xy) + (grain - 0.5) * 0.004;
		float e = min(d.x, d.y);
		float near = 1.0 - smoothstep(0.03, 0.11, px);
		joint = mix(0.16, 1.0 - smoothstep(half_joint - px * 0.5, half_joint + px * 0.5 + 0.0015, e), 1.0 - smoothstep(0.010, 0.035, px));
		float id = mix(0.5, b.z, near);
		if (surf == 4) {
			col = sett_color * mix(0.72, 1.25, id) * mix(vec3(1.0), vec3(1.05, 0.98, 0.92), b.w);
			float dome = smoothstep(half_joint, 0.05, e);
			rough = mix(0.9, mix(0.62, 0.42, dome), 0.5 + 0.5 * mid);
			col *= mix(0.75, 1.0, dome);
		} else {
			col = brick_color * mix(0.74, 1.20, id);
			col = mix(col, col * vec3(1.14, 1.06, 0.92), b.w * near);
			float burnt = step(0.90 - header * 0.16, b.w) * near;
			col = mix(col, vec3(0.085, 0.062, 0.058), burnt * 0.72);
			rough = mix(0.90, 0.72, burnt);
		}
		col *= mix(0.78, 1.18, grain) * mix(0.90, 1.08, fine);
		vec3 mortar = (surf == 4 ? vec3(0.055, 0.047, 0.040) : mortar_color * 0.62) * mix(0.72, 1.15, grain);
		col = mix(col, mortar, joint);
		rough = mix(rough, 0.96, joint);
		// arris of the brick towards the joint
		float w = surf == 4 ? 0.030 : 0.009;
		vec2 s = vec2(1.0 - smoothstep(half_joint, half_joint + w, d.x), 1.0 - smoothstep(half_joint, half_joint + w, d.y));
		bump = -sign(b.xy) * s * (1.0 - joint) * (1.0 - smoothstep(0.004, 0.02, px)) * 0.55;
	} else if (surf == 3) {      // crushed slag and stone ballast, 6 cm
		vec2 g = UV * 16.0;
		vec2 c = floor(g);
		float d1 = 9.0;
		float d2 = 9.0;
		vec2 id = vec2(0.0);
		vec2 to = vec2(0.0);
		for (int i = 0; i < 9; i++) {
			vec2 o = vec2(float(i % 3) - 1.0, float(i / 3) - 1.0) + c;
			vec2 q = o + vec2(hash(o), hash(o + 57.0)) - g;
			float d = dot(q, q);
			if (d < d1) {
				d2 = d1;
				d1 = d;
				id = o;
				to = q;
			} else if (d < d2) {
				d2 = d;
			}
		}
		float near = 1.0 - smoothstep(0.02, 0.06, px);
		float gap = mix(0.55, smoothstep(0.02, 0.35, sqrt(d2) - sqrt(d1)), near);
		float tone = mix(0.5, hash(id + 13.0), near);
		col = mix(vec3(0.115, 0.108, 0.10), vec3(0.27, 0.25, 0.225), tone * tone) * mix(0.30, 1.0, gap) * mix(0.85, 1.1, fine);
		col = mix(col, vec3(0.16, 0.085, 0.05), 0.30 * mid);      // rust from wheels and brake blocks
		rough = 0.93;
		bump = (vec2(hash(id), hash(id + 3.0)) - 0.5) * 1.3 * near - to * 0.5 * near;
	} else {                     // dressed sandstone
		float bed = fbm(vec2(UV.x * 1.5, UV.y * 9.0) + piece * 17.0);
		col = stone_color * mix(0.78, 1.14, piece) * mix(0.84, 1.14, bed) * mix(0.86, 1.10, grain) * mix(0.92, 1.06, fine);
		col *= mix(vec3(1.0), vec3(1.06, 0.99, 0.90), fract(piece * 5.3));
		rough = 0.86;
	}
	float relief = (fine - 0.5) * 0.25;
	bump += vec2(relief, (grain - 0.5) * 0.35) * (1.0 - smoothstep(0.004, 0.02, px));

	// weather: large pale and dark fields, water streaks, damp foot, soot from above
	float upright = 1.0 - smoothstep(0.4, 0.8, abs(n.y));
	col *= mix(0.74, 1.20, big) * mix(0.90, 1.08, mid);
	float cavity = smoothstep(0.10, 0.85, 1.0 - ao);
	float run = smoothstep(0.52, 0.80, fbm(vec2(wall.x * 2.6, wall.y * 0.16) + 3.0)) * upright;
	col *= 1.0 - run * streaks * (0.30 + 0.45 * cavity);
	float foot = damp_height > 0.0 ? 1.0 - smoothstep(0.0, damp_height * (0.45 + big), w_pos.y) : 0.0;
	foot *= upright * step(0.0, w_pos.y + 0.5);
	col = mix(col, col * vec3(0.58, 0.56, 0.50), foot * 0.75);
	float salt = smoothstep(0.58, 0.82, fbm(wall * vec2(1.1, 1.9) + 31.0)) * smoothstep(0.1, 0.45, foot) * (1.0 - foot);
	col = mix(col, vec3(0.50, 0.48, 0.44), salt * 0.45 * upright);
	float smoke = clamp(soot * (0.30 + 0.75 * cavity + 0.9 * (big - 0.35) + 0.25 * mid + 0.30 * max(n.y, 0.0)), 0.0, 0.92);
	smoke *= surf == 4 ? 0.45 : 1.0;             // the floor is swept and walked on
	col = mix(col, vec3(0.030, 0.027, 0.025), smoke);
	col = mix(col, col * 1.25 + 0.01, COLOR.g * (1.0 - smoke) * 0.5 * grain);
	rough = mix(rough, 0.93, smoke);

	ALBEDO = col;
	ROUGHNESS = rough;
	METALLIC = 0.0;
	SPECULAR = 0.4;
	AO = ao;
	AO_LIGHT_AFFECT = 0.25;
	NORMAL_MAP = vec3(clamp(0.5 + bump * 0.5, 0.0, 1.0), 1.0);
	NORMAL_MAP_DEPTH = 1.0;
}
