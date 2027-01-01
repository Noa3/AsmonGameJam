shader_type sky;
// Outdoor light for ModelReview: broken clouds, a dark tree line and a soft sun. Metal needs something to mirror.
uniform vec3 sun_dir = vec3(0.45, 0.67, 0.59);
uniform float energy = 1.0;
uniform float trees = 1.0;           // dark tree line on the horizon (0 = open sky, e.g. high platforms)

// integer hash: a float hash gives different values on both sides of a cell border
float hash(vec2 p) {
	uvec2 q = uvec2(ivec2(p + 4096.0));
	uint h = q.x * 1597334677u ^ q.y * 3812015801u;
	h = (h ^ (h >> 15u)) * 2246822519u;
	h ^= h >> 13u;
	return float(h & 0xffffffu) / 16777215.0;
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 6; i++) {
		v += a * noise(p);
		p = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * p * 2.03 + 17.1;
		a *= 0.5;
	}
	return v;
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float around = atan(d.x, d.z);
	vec3 col;
	if (d.y > 0.0) {
		vec2 p = d.xz / (d.y + 0.16);
		float cover = fbm(p * 1.1);
		float cloud = smoothstep(0.42, 0.66, cover);
		float thick = smoothstep(0.52, 0.85, fbm(p * 1.1 + normalize(sun_dir).xz * 0.18));
		vec3 blue = mix(vec3(0.40, 0.50, 0.62), vec3(0.11, 0.22, 0.42), pow(d.y, 0.55));
		vec3 white = mix(vec3(1.02, 0.99, 0.94), vec3(0.32, 0.34, 0.38), thick);
		col = mix(blue, white, cloud * smoothstep(0.0, 0.12, d.y));
		float s = max(dot(d, normalize(sun_dir)), 0.0);
		col += vec3(1.0, 0.86, 0.66) * (pow(s, 24.0) * 0.5 + pow(s, 900.0) * 9.0) * (1.0 - cloud * 0.6);
	} else if (trees > 0.5) {
		col = mix(vec3(0.15, 0.14, 0.11), vec3(0.075, 0.07, 0.06), clamp(-d.y * 2.0, 0.0, 1.0));
	} else {
		// high platform: haze at the horizon that opens into a sunlit sea of cloud far below
		vec2 q = d.xz / (-d.y + 0.14);
		float sea = fbm(q * 0.85 + 3.0);
		float lit = 0.5 + 0.5 * max(dot(normalize(d.xz), normalize(sun_dir.xz + vec2(1e-4, 1e-4))), 0.0);
		vec3 haze = mix(vec3(0.62, 0.67, 0.74), vec3(0.88, 0.87, 0.86), fbm(q * 0.35 + 7.0));
		vec3 deep = mix(vec3(0.40, 0.46, 0.57), vec3(0.95, 0.92, 0.87), smoothstep(0.30, 0.70, sea) * (0.50 + 0.50 * lit));
		col = mix(haze, deep, smoothstep(0.0, 0.14, -d.y));
	}
	float line = 0.012 + 0.045 * noise(vec2(around * 4.0, 1.0)) + 0.016 * noise(vec2(around * 31.0, 4.0))
			+ 0.012 * noise(vec2(around * 160.0, 9.0));
	vec3 ground = mix(vec3(0.030, 0.038, 0.026), col, smoothstep(line, line + 0.01, abs(d.y + 0.01)));
	col = mix(col, ground, trees);
	COLOR = col * energy;
}
