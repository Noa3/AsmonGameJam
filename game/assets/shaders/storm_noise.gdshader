shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Renders the noise of the storm once: stage 0 = 128^3 volume as 16 x 8 slices, stage 1 = tile of the cloud sea.
uniform int stage = 0;
uniform vec2 canvas = vec2(2048.0, 1024.0);          // size of the picture, set by StormSky.gd
varying vec2 pic;

void vertex() {
	pic = VERTEX / canvas;                            // the strips have no UV of their own
}

vec3 h33(ivec3 p) {
	uvec3 q = uvec3(p) * uvec3(1597334673u, 3812015801u, 2798796415u);
	uint n = q.x ^ q.y ^ q.z;
	n = (n ^ (n >> 15u)) * 2246822519u;
	n ^= n >> 13u;
	uvec3 r = n * uvec3(1597334673u, 3812015801u, 2798796415u);
	return vec3(r ^ (r >> 16u)) * (1.0 / 4294967295.0);
}

ivec3 wrap(ivec3 p, int f) {
	return (p + 4 * f) % f;                           // % of a negative number is undefined in GLSL
}

// distance to the nearest point, period f
float worley(vec3 x, int f, int seed) {
	x *= float(f);
	ivec3 i = ivec3(floor(x));
	vec3 r = fract(x);
	float d = 9.0;
	for (int a = -1; a <= 1; a++) {
		for (int b = -1; b <= 1; b++) {
			for (int c = -1; c <= 1; c++) {
				ivec3 o = ivec3(a, b, c);
				vec3 v = vec3(o) + h33(wrap(i + o, f) + seed * 131) - r;
				d = min(d, dot(v, v));
			}
		}
	}
	return sqrt(d);
}

float perlin(vec3 x, int f, int seed) {
	x *= float(f);
	ivec3 i = ivec3(floor(x));
	vec3 r = fract(x);
	vec3 u = r * r * r * (r * (r * 6.0 - 15.0) + 10.0);
	float v[8];
	for (int k = 0; k < 8; k++) {
		ivec3 o = ivec3(k & 1, (k >> 1) & 1, (k >> 2) & 1);
		v[k] = dot(normalize(h33(wrap(i + o, f) + seed * 97) - 0.5), r - vec3(o));
	}
	return mix(mix(mix(v[0], v[1], u.x), mix(v[2], v[3], u.x), u.y), mix(mix(v[4], v[5], u.x), mix(v[6], v[7], u.x), u.y), u.z);
}

float pfbm(vec3 x, int f, int seed) {
	return perlin(x, f, seed) + 0.5 * perlin(x, f * 2, seed + 1) + 0.25 * perlin(x, f * 4, seed + 2);
}

float dome(float d) {
	return clamp(1.0 - d * d * 1.15, 0.0, 1.0);
}

// flat tile on the plane z = const: 2D domes that bulge over each other like cauliflower
float billow(vec3 p, int f, int seed) {
	float h = 0.55 * dome(worley(p, f, seed));
	h += 0.26 * dome(worley(p, f * 2 + 1, seed + 1));
	h += 0.13 * dome(worley(p, f * 4 + 3, seed + 2));
	h += 0.06 * dome(worley(p, f * 9 + 1, seed + 3));
	return h;
}

void fragment() {
	vec2 px = floor(pic * canvas);
	if (stage == 0) {
		vec2 cell = floor(px / 128.0);
		vec3 p = vec3((mod(px, 128.0) + 0.5) / 128.0, (cell.y * 16.0 + cell.x + 0.5) / 128.0);
		float w4 = dome(worley(p, 4, 1));
		float w8 = dome(worley(p, 8, 2));
		float w16 = dome(worley(p, 16, 3));
		float w32 = dome(worley(p, 32, 4));
		float pn = clamp(pfbm(p, 3, 11) * 0.62 + 0.5, 0.0, 1.0);
		float wf = w4 * 0.60 + w8 * 0.27 + w16 * 0.13;
		COLOR = vec4(clamp(pn * 0.62 + wf * 0.48 - 0.06, 0.0, 1.0), w4 * 0.62 + w8 * 0.38, w8 * 0.6 + w16 * 0.4, w16 * 0.6 + w32 * 0.4);
	} else {
		vec3 p = vec3(pic, 0.37);
		vec3 w = p + 0.035 * vec3(pfbm(p, 3, 21), pfbm(p, 3, 31), 0.0);
		float broad = clamp(pfbm(p, 3, 41) * 0.75 + 0.5, 0.0, 1.0);
		float a = billow(w, 7, 5);
		float b = billow(w, 6, 15);
		COLOR = vec4(clamp(a * 0.95 + (broad - 0.5) * 0.45 - 0.10, 0.0, 1.0), broad, b, 1.0);
	}
}
