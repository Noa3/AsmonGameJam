// Shared by all storm shaders (M3-CLOUDS): noise volume, cloud sea height, light of the storm.
// The textures are made at the first frames by src/systems/StormSky.gd; no image files.
uniform sampler3D noise_tex : filter_linear, repeat_enable;            // r perlin-worley, g/b/a worley octaves
uniform sampler2D sea_tex : filter_linear_mipmap, repeat_enable;       // r billows, g broad swell, b small billows
uniform vec3 sun_dir = vec3(0.8695, 0.4695, -0.1533);
uniform vec3 sun_color = vec3(1.0, 0.725, 0.455);
uniform float sun_power = 2.5;
uniform vec3 shade_high = vec3(0.182, 0.214, 0.290);                      // light from the sky above
uniform vec3 shade_low = vec3(0.036, 0.046, 0.069);                    // deep folds and dark bases
uniform float sea_level = -50.0;                                       // mean top of the cloud sea (m)
uniform float sea_relief = 1.0;

const float SEA_UP = 50.0;        // highest head above sea_level
const float SEA_DOWN = 62.0;      // below this the sea is closed

float hash12(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float ign(vec2 px) {
	return fract(52.9829189 * fract(dot(px, vec2(0.06711056, 0.00583715))));
}

// height of the cloud sea; foot = size of the sampled area in metres
float sea_height(vec2 xz, float foot, out float head) {
	float l = log2(max(foot, 1.0));
	float a = textureLod(sea_tex, xz / 1500.0, l - 0.55).r;
	float s = textureLod(sea_tex, mat2(vec2(0.82, 0.57), vec2(-0.57, 0.82)) * xz / 410.0 + 0.31, l + 1.32).b;
	float g = textureLod(sea_tex, mat2(vec2(0.6, -0.8), vec2(0.8, 0.6)) * xz / 6100.0 + 0.17, l - 2.6).g;
	float h = (a - 0.5) * 44.0 + (s - 0.5) * 19.0 + (g - 0.5) * 30.0;
	// heads that grow out of the sea, only away from the flight line (x = 0, z = 60 .. -880) so that decks stay free
	vec2 off = vec2(abs(xz.x), max(abs(xz.y + 410.0) - 470.0, 0.0));
	float free = smoothstep(260.0, 1100.0, length(off));
	head = 0.0;
	if (free > 0.0) {
		float k = textureLod(sea_tex, xz / 2900.0 + vec2(0.71, 0.23), l - 1.5).g;
		head = free * smoothstep(0.46, 0.80, k);
		h += head * (4.0 + 17.0 * s * (0.4 + a));
	}
	return sea_level + h * sea_relief;
}

float sea_height(vec2 xz, float foot) {
	float head;
	return sea_height(xz, foot, head);
}

// only the big swell, for shadows from further away
float sea_rough(vec2 xz, float foot) {
	float l = log2(max(foot, 1.0));
	float a = textureLod(sea_tex, xz / 1500.0, l - 0.55).r;
	float g = textureLod(sea_tex, mat2(vec2(0.6, -0.8), vec2(0.8, 0.6)) * xz / 6100.0 + 0.17, l - 2.6).g;
	return sea_level + ((a - 0.5) * 44.0 + 2.0 + (g - 0.5) * 30.0) * sea_relief;
}

// bright cloud against the sun keeps its colour and its folds
vec3 knee(vec3 c) {
	float l = max(c.r, max(c.g, c.b));
	float over = max(l - 1.0, 0.0);
	return c * ((min(l, 1.0) + over / (1.0 + over * 1.1)) / max(l, 1e-4));
}

// 1 = open sun, 0 = in the shadow of the storm anvil. The sun side is +X, the dark side -X; the edge is broken.
float storm_light(vec3 p) {
	float patches = textureLod(sea_tex, p.xz / 9000.0 + vec2(0.13, 0.61), 2.0).g;
	return 0.07 + 0.93 * smoothstep(0.0, 1.0, (p.x + p.y * 0.8) / 1900.0 + 0.74 + (patches - 0.5) * 1.5);
}

float hg(float c, float g) {
	float g2 = g * g;
	return (1.0 - g2) / (12.566 * pow(max(1.0 + g2 - 2.0 * g * c, 1e-4), 1.5));
}

// several scattering orders: thick cloud stays bright on the lit side and the edge towards the sun glows
float scatter(float tau, float c) {
	float s = 0.0;
	float a = 1.0;
	for (int i = 0; i < 4; i++) {
		s += a * exp(-tau * a) * (mix(hg(c, 0.62 * a), hg(c, -0.22 * a), 0.62));
		a *= 0.5;
	}
	return s * 6.0;
}
