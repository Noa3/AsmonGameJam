shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// The giant Aether crystal of the finale (ENM-AETHERCORE), its shards and the crystals that grow out of its furnace.
// Opaque: everything inside is drawn from the surface alone. The view ray is refracted into the crystal, reflected once
// at the far side, and meets healed fractures, veins of light and the overloaded core on its way. No texture.
//   CUSTOM0.xyz  place in crystal space (metres, y up, origin in the middle; small crystals are scaled to the same size)
//   CUSTOM0.w    0 the crystal itself and its shards, 1..99 other crystals, 100.. burnt out ones
//   UV, UV2      centre and radius of a shard (radius 0: no shard)
//   COLOR        r occlusion, g 0 facet / 0.5 chamfer / 1 fracture face, a random value
// Tables (hull, cells, fractures, veins): aether_core_data.gdshaderinc, written by blender/enemies/aethercrystal.py.
#include "aether_core_data.gdshaderinc"

uniform vec3 clear_color : source_color = vec3(0.42, 0.90, 1.0);
uniform vec3 deep_color : source_color = vec3(0.01, 0.19, 0.47);
uniform vec3 vein_color : source_color = vec3(0.50, 0.96, 1.0);
/// The overloaded middle: a pale violet heart in a dark bruise.
uniform vec3 core_color : source_color = vec3(0.80, 0.66, 1.0);
uniform vec3 bruise_color : source_color = vec3(0.17, 0.03, 0.36);
/// Brightness of everything that shines by itself.
uniform float glow : hint_range(0.0, 3.0) = 1.0;
// Both surfaces live in one mesh: tell_color needs the index it has in mech_part.gdshader (there: the fifth instance uniform),
// charge and dying come after it. The engine warns about "different indices" when somebody adds one there before tell_color.
/// Warning glow before an attack, the same parameter as on every machine part.
instance uniform vec4 tell_color : source_color, instance_index(4) = vec4(1.0, 0.25, 0.08, 0.0);
/// Build-up before the pulse: 0 rest .. 1 about to burst out.
instance uniform float charge : hint_range(0.0, 1.0), instance_index(5) = 0.0;
/// 0 whole .. 1 cracked along the walls of all 24 shards.
instance uniform float dying : hint_range(0.0, 1.0), instance_index(6) = 0.0;

const vec3 SUN = vec3(-0.42, 0.66, 0.62);
const float IOR = 1.52;

varying vec3 rest;
varying flat float number;
varying flat vec4 shard;
varying flat float face_kind;

void vertex() {
	rest = CUSTOM0.xyz;
	number = CUSTOM0.w;
	shard = vec4(UV, UV2);
	face_kind = COLOR.g;
}

float hash13(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

float vnoise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash13(i), hash13(i + vec3(1, 0, 0)), f.x), mix(hash13(i + vec3(0, 1, 0)), hash13(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(hash13(i + vec3(0, 0, 1)), hash13(i + vec3(1, 0, 1)), f.x), mix(hash13(i + vec3(0, 1, 1)), hash13(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// What the crystal sees around itself: dark below, a bright cloudy sky above, one hot break.
vec3 around(vec3 d) {
	float up = smoothstep(-0.30, 0.95, d.y + 0.35 * d.x);
	vec3 c = mix(vec3(0.004, 0.016, 0.040), vec3(0.42, 0.86, 1.0), up * up);
	return c + vec3(1.0, 1.0, 0.95) * pow(max(dot(d, normalize(SUN)), 0.0), 18.0) * 2.2;
}

// Deep water: red is gone after half a metre, blue lasts through the whole crystal.
vec3 absorb(float s) {
	return exp(-vec3(2.9, 0.92, 0.36) * s);
}

// Way to the far side of the hull; `next` is the way to the second plane, equal at an inner edge.
// slim: the crystals of the growth are half as thick as the large one.
void leave(vec3 p, vec3 d, float slim, out float t, out float next, out vec3 n) {
	t = 50.0;
	next = 50.0;
	n = -d;
	for (int i = 0; i < HULL_COUNT; i++) {
		float c = dot(HULL[i].xyz, d);
		if (c > 0.0001) {
			float s = max((HULL[i].w * (i < 6 ? slim : 1.0) - dot(HULL[i].xyz, p)) / c, 0.015);
			if (s < t) {
				next = t;
				t = s;
				n = HULL[i].xyz;
			} else {
				next = min(next, s);
			}
		}
	}
}

// The same warp as in aethercrystal.py, or the cracks miss the shards.
vec3 warp(vec3 p) {
	float m = smoothstep(0.0, 1.0, (sin(p.y * 1.3 + p.x * 0.9 + 0.5) + 0.5) / 1.1);
	return (0.085 * sin(p.yzx * vec3(2.1, 2.6, 1.9) + vec3(0.3, 1.7, 4.1)) + 0.026 * sin(p.zxy * vec3(5.3, 4.7, 6.1) + vec3(2.2, 0.4, 5.0))) * m;
}

// x distance to the nearest wall between two shards, y random value of that wall.
vec2 wall(vec3 p) {
	vec3 g = CELL_STRETCH * (p + warp(p));
	float a = 1e5;
	float b = 1e5;
	int ia = 0;
	int ib = 0;
	for (int i = 0; i < CELL_COUNT; i++) {
		vec3 q = g - CELL[i].xyz;
		float s = dot(q, q) - CELL[i].w;
		if (s < a) {
			b = a;
			ib = ia;
			a = s;
			ia = i;
		} else if (s < b) {
			b = s;
			ib = i;
		}
	}
	return vec2((b - a) * 0.5 / max(length(CELL[ia].xyz - CELL[ib].xyz), 0.05), fract(float((ia + 3) * (ib + 3)) * 0.6180));
}

// The overloaded heart along a stretch of the ray: rgb light, a how much it hides what lies behind it.
vec4 heart(vec3 p, vec3 d, float len, out float at) {
	vec3 ax = vec3(0.50, 1.22, 0.46) * (1.0 + 0.20 * charge + 0.30 * dying);
	vec3 c = p - vec3(0.03, -0.10, 0.0);
	vec3 q = c / ax;
	vec3 e = d / ax;
	at = clamp(-dot(q, e) / dot(e, e), 0.0, len);
	vec3 h = c + d * at;
	vec3 flow = vec3(0.0, -TIME * 0.30, 0.0);
	float torn = vnoise(h * vec3(3.1, 1.6, 3.1) + flow);
	float fine = vnoise(h * vec3(8.0, 4.5, 8.0) + flow * 2.0);
	vec3 r = q + e * at;
	float r2 = dot(r, r) * (0.55 + 1.1 * torn);
	float beat = 0.5 + 0.5 * sin(TIME * (2.1 + 7.0 * charge)) * sin(TIME * 3.7 + 1.0);
	float bruise = exp(-r2 * 1.15) * smoothstep(0.0, 0.35, len);
	float mid = exp(-r2 * 4.2) * (0.55 + 0.9 * fine);
	float hot = smoothstep(0.30, 0.95, exp(-r2 * 11.0) * (0.70 + 0.60 * fine));
	vec3 glowing = core_color * hot * (2.6 + 0.8 * beat + 3.0 * charge) + vec3(0.34, 0.09, 0.80) * mid * (1.25 + 1.3 * charge);
	return vec4(bruise_color * bruise * 0.40 + glowing * glow, bruise);
}

void fragment() {
	// ---- frames: the crystal turns with its bone, so the way back into crystal space comes from the surface itself
	vec3 ax = dFdx(VERTEX);
	vec3 ay = dFdy(VERTEX);
	vec3 rx = dFdx(rest);
	vec3 ry = dFdy(rest);
	vec3 t_v = normalize(ax);
	vec3 n_v = normalize(cross(ax, ay));
	vec3 b_v = cross(n_v, t_v);
	vec3 t_r = normalize(rx);
	vec3 n_r = normalize(cross(rx, ry));
	vec3 b_r = cross(n_r, t_r);
	float px = max(length(rx), length(ry));          // size of a pixel in crystal space
	vec3 see = -VIEW;
	vec3 ray = t_r * dot(see, t_v) + b_r * dot(see, b_v) + n_r * dot(see, n_v);
	vec3 n = t_r * dot(NORMAL, t_v) + b_r * dot(NORMAL, b_v) + n_r * dot(NORMAL, n_v);
	n = dot(n, ray) > 0.0 ? -n : n;
	vec3 flat_n = n;
	float facing = clamp(-dot(n, ray), 0.0, 1.0);

	bool body = number < 0.5;
	bool dead = number > 99.5;
	bool piece = shard.w > 0.0;
	bool fracture = face_kind > 0.75;
	float chamfer = face_kind > 0.25 && !fracture ? 1.0 : 0.0;
	float seed = number * 7.13;
	float far = smoothstep(0.004, 0.020, px);

	// ---- skin: fine growth lines across the prism, shell ripples on broken faces, frosted patches
	float patchy = vnoise(rest * vec3(1.7, 1.1, 1.7) + seed);
	float rough = mix(0.07, 0.17, smoothstep(0.45, 0.80, patchy));
	float frost = 0.0;
	if (fracture) {
		vec3 c = vec3(CELL[int(fract(seed + shard.x * 3.7 + shard.y) * 23.0)].xyz) * 0.9;
		float r = length(rest - c);
		float w = r * 21.0 + 1.6 * vnoise(rest * 3.1);
		n = normalize(n + normalize(rest - c) * sin(w) * 0.13 * (1.0 - far) + (vec3(vnoise(rest * 9.0), vnoise(rest * 9.0 + 7.0), vnoise(rest * 9.0 + 13.0)) - 0.5) * 0.22);
		rough = 0.10 + 0.16 * patchy;
		frost = 0.10 + 0.14 * smoothstep(0.4, 0.9, sin(w) * 0.5 + 0.5) * (1.0 - far);
	} else {
		// growth lines: short, uneven, never across a whole face
		float turn = atan(n.x, n.z) * 2.0;
		float band = vnoise(vec3(rest.x * 2.3 + seed, rest.y * 3.1, rest.z * 2.3));
		float lines = vnoise(vec3(rest.x * 1.4 + turn, rest.y * 31.0, rest.z * 1.4)) - 0.5;
		n = normalize(n + vec3(0.0, 1.0, 0.0) * lines * 0.11 * smoothstep(0.50, 0.80, band) * (1.0 - smoothstep(0.35, 0.60, abs(n.y))) * (1.0 - far));
	}
	// ---- cracks along the walls of the shards
	float crack = 0.0;
	float crack_near = 0.0;
	if (dying > 0.001 && body && !piece) {
		vec2 w = wall(rest);
		float front = smoothstep(0.0, 0.16, dying * 1.18 - w.y * 0.72 - 0.25 * vnoise(rest * 1.3));
		float wide = mix(0.004, 0.020, dying) * front * (0.45 + 0.9 * vnoise(rest * 11.0));
		float jag = w.x + (vnoise(rest * 23.0) - 0.5) * 0.010;
		crack = (1.0 - smoothstep(wide * 0.5, wide + px, jag)) * front * min(wide / max(px * 0.6, 0.0001), 1.0);
		crack_near = exp(-w.x * mix(30.0, 15.0, dying)) * front;
		n = normalize(n + (vec3(vnoise(rest * 6.0 + 40.0), vnoise(rest * 6.0 + 50.0), vnoise(rest * 6.0 + 60.0)) - 0.5) * 0.35 * crack_near);
	}

	// ---- into the crystal
	vec3 d = refract(ray, n, 1.0 / IOR);
	d = dot(d, d) < 0.1 ? normalize(ray - n * 0.3) : d;
	float t1;
	float t1b;
	vec3 n1;
	float slim = number > 0.5 && number < 39.5 || dead ? 0.47 : 1.0;
	leave(rest, d, slim, t1, t1b, n1);
	if (piece) {                                    // a loose shard ends at its own far side
		vec3 q = rest - shard.xyz;
		float b = dot(q, d);
		float s = max(-b + sqrt(max(b * b - dot(q, q) + shard.w * shard.w, 0.0)), 0.06);
		if (s < t1) {
			t1b = t1;
			t1 = s;
			n1 = normalize(floor((q + d * s) / shard.w * 1.7 + 0.5) + vec3(0.13, 0.21, 0.17));
		}
	}
	float cos1 = clamp(dot(d, n1), 0.0, 1.0);
	float through = smoothstep(1.10, 0.62, (1.0 - cos1 * cos1) * IOR * IOR);     // above 1: total reflection
	vec3 d2 = reflect(d, n1);
	vec3 p2 = rest + d * t1;
	float t2;
	float t2b;
	vec3 n2;
	leave(p2 - n1 * 0.01, d2, slim, t2, t2b, n2);
	float cos2 = clamp(dot(d2, n2), 0.0, 1.0);
	float size = body ? 1.0 : 0.50;                 // small crystals are clearer
	float facet = 1.0 + 0.38 * sin(dot(flat_n, vec3(7.1, 3.3, 5.7)) + seed);       // every face has its own depth of colour
	vec3 behind = around(d) * through * absorb(t1 * size)
			+ mix(around(reflect(d2, n2)), around(d2), smoothstep(0.35, 0.80, cos2)) * (1.0 - through) * absorb((t1 + t2) * size);
	behind *= facet;
	// edges of the far side, seen through the body
	float line = 1.0 - smoothstep(0.008, 0.020 + px, t1b - t1);
	float line2 = (1.0 - smoothstep(0.010, 0.030 + px, t2b - t2)) * (1.0 - through);
	float seam = body || piece ? 1.0 : 0.22;        // on the small ones they would look like wire
	behind += clear_color * seam * (line * 0.30 * absorb(t1 * size * 0.8) + line2 * 0.14 * absorb((t1 + t2) * size * 0.8));

	// ---- milky roots: clouds in the lower end, three samples of the way through
	vec3 inside = behind + deep_color * (body ? 0.16 + 0.34 * smoothstep(0.6, 2.4, rest.y) : 0.58) * (1.0 - absorb(t1).b) * facet;
	float root_from = body ? -1.0 : 0.3;
	for (int i = 0; i < 3; i++) {
		float s = t1 * (float(i) + 0.3 + 0.4 * patchy) / 3.0;
		vec3 q = rest + d * s;
		float root = smoothstep(root_from, root_from - 1.7, q.y);
		if (root > 0.0) {
			float c = smoothstep(0.30, 0.85, vnoise(q * vec3(2.3, 1.5, 2.3) + seed) * 0.7 + 0.3 * vnoise(q * 7.1));
			inside += mix(deep_color, clear_color, 0.25 + 0.5 * c) * (0.35 + c) * root * absorb(s * size) * (body ? 0.24 : 0.40);
		}
	}

	// ---- the overloaded heart, seen directly and once more in the far side
	float heart_at = 1e5;
	float hide = 1.0;
	if (body) {
		vec4 h1 = heart(rest, d, t1, heart_at);
		float at2;
		vec4 h2 = heart(p2, d2, t2, at2);
		hide = 1.0 - 0.90 * h1.a;
		// the violet light gets out farther than the daylight gets in
		inside = inside * hide + h1.rgb * exp(-vec3(0.30, 0.55, 0.16) * heart_at);
		inside += h2.rgb * (1.0 - through) * 0.55 * hide * exp(-vec3(0.55, 0.75, 0.25) * (t1 + at2));
	}

	// ---- healed fractures: a few large broken mirrors, bright only where they catch the light
	for (int i = 0; i < FRACTURE_COUNT && number < 0.5; i++) {
		vec3 fn = FRACTURE[i].xyz;
		float c = dot(fn, d);
		float s = (FRACTURE[i].w - dot(fn, rest)) / (abs(c) < 0.001 ? 0.001 : c);
		if (s > 0.01 && s < t1) {
			vec3 h = rest + d * s;
			float l = length(h - FRACTURE_AT[i].xyz) / FRACTURE_AT[i].w;
			float ragged = vnoise(h * 2.3 + float(i) * 9.0) * 0.7 + vnoise(h * 7.0 + float(i) * 5.0) * 0.3;
			float mask = smoothstep(0.0, 0.30, 1.0 - l + (ragged - 0.5) * 0.9);
			float ripple = 0.5 + 0.5 * sin(l * 11.0 + ragged * 5.0);
			float glance = pow(1.0 - abs(c), 2.0);
			vec3 film = 0.75 + 0.25 * cos(6.283 * (vec3(0.0, 0.33, 0.62) + abs(c) * 1.3 + ragged * 0.6));
			vec3 mirror = around(reflect(d, fn * -sign(c))) * 0.55 + clear_color * 0.22;
			inside += mirror * film * mask * (0.20 + 1.7 * glance) * (0.40 + 0.60 * ripple) * absorb(s * 0.75) * (s < heart_at ? 1.0 : hide);
		}
	}

	// ---- veins of light
	vec3 vein_light = mix(vein_color, tell_color.rgb * 1.3, tell_color.a);
	if (body) {
		vec3 sum = vec3(0.0);
		for (int i = 0; i < VEIN_A_COUNT; i++) {
			vec3 a = VEIN_A[i].xyz;
			vec3 u = VEIN_B[i].xyz - a;
			vec3 w = rest - a;
			float bb = dot(d, u);
			float cc = dot(u, u);
			float dd = dot(d, w);
			float k = clamp((dot(u, w) - bb * dd) / max(cc - bb * bb, 0.0001), 0.0, 1.0);
			float s = clamp(bb * k - dd, 0.0, t1);
			vec3 at = a + u * k;
			at += 0.10 * (vec3(vnoise(at * 3.0), vnoise(at * 3.0 + 17.0), vnoise(at * 3.0 + 31.0)) - 0.5);
			vec3 gap = rest + d * s - at;
			float g2 = dot(gap, gap);
			float wd = 0.0075 * (1.0 + 1.6 * charge) * (0.5 + 0.9 * VEIN_A[i].w) + px * 0.35;
			float run = 0.5 + 0.5 * sin(at.y * 2.2 - TIME * (1.5 + 5.0 * charge) + float(i) * 0.4);
			float seen = (s < heart_at ? 1.0 : mix(hide, 1.0, 0.25)) * smoothstep(0.0, 0.10, t1 - s);
			sum += absorb(s * 0.6) * VEIN_A[i].w * seen * ((wd * wd) / (g2 + wd * wd) * (0.6 + 2.6 * run * run) + 0.0016 / (g2 + 0.012) * (0.2 + run));
		}
		inside += sum * mix(vein_light, vec3(1.0), 0.20) * (0.60 + 1.9 * charge) * glow;
	}

	// ---- cracks seen in depth: sheets of light where the ray crosses a wall
	if (dying > 0.001 && body && !piece) {
		float sheets = 0.0;
		for (int i = 1; i < 5; i++) {
			float s = t1 * float(i) * 0.19;
			vec2 w = wall(rest + d * s);
			sheets += exp(-w.x * 42.0) * smoothstep(0.0, 0.3, dying * 1.15 - w.y * 0.75) * exp(-s * 0.8);
		}
		float flick = 0.72 + 0.28 * sin(TIME * 23.0 + rest.y * 4.0) * sin(TIME * 9.0);
		inside *= 1.0 - 0.45 * dying * (1.0 - crack_near);
		inside += mix(clear_color, core_color, 0.55) * sheets * 0.42 * flick;
		inside += core_color * (crack * (1.2 + 5.5 * dying * flick) + crack_near * 0.35 * dying) * glow;
	}
	if (dead) {
		inside = inside * vec3(0.10, 0.11, 0.14) + vec3(0.006, 0.008, 0.012);
	}

	// ---- skin over it
	float fres = 0.04 + 0.96 * pow(1.0 - facing, 5.0);
	float worn = chamfer * (0.45 + 0.55 * patchy) * (number > 0.5 && number < 39.5 ? 0.26 : 1.0);
	inside = mix(inside, clear_color * (0.16 + 0.6 * dot(inside, vec3(0.33))), frost);
	// sharp edges: cut glass lights up where two faces meet
	inside = mix(inside, clear_color * (0.55 + 0.9 * max(dot(flat_n, normalize(SUN)), 0.0)) + inside * 0.5, worn * 0.85);
	inside *= mix(0.55, 1.0, COLOR.r);
	// the build-up climbs from the collar to the tip and lights the edges, never the whole face
	float climb = body ? smoothstep(-2.6, 2.4, charge * 6.5 - 2.6 - rest.y + 0.8 * patchy) * charge : 0.0;
	inside += clear_color * climb * (0.10 + worn * 1.9 + line * 0.55);
	// the warning drives the blue out, or orange on cyan would read as pink
	inside *= mix(vec3(1.0), vec3(0.55, 0.14, 0.10), 0.9 * tell_color.a);
	inside += tell_color.rgb * tell_color.a * (0.16 + 0.55 * worn + 0.50 * line + 0.75 * pow(1.0 - facing, 2.0)) * 1.7;

	NORMAL = normalize(t_v * dot(n, t_r) + b_v * dot(n, b_r) + n_v * dot(n, n_r));
	ALBEDO = dead ? vec3(0.018, 0.022, 0.028) : mix(deep_color * 0.10, clear_color * 0.30, max(frost, worn * 0.5));
	EMISSION = inside * (1.0 - fres);
	ROUGHNESS = clamp(mix(rough, 0.30, worn * 0.6) + 0.20 * far * smoothstep(0.5, 0.8, patchy), 0.04, 1.0);
	METALLIC = 0.0;
	SPECULAR = 0.45;
	AO = mix(1.0, COLOR.r, 0.6);
}
