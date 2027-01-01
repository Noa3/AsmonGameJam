shader_type spatial;
render_mode blend_premul_alpha, cull_back, diffuse_burley, specular_schlick_ggx;
// Glass cylinder with Aether gel: cartridge (ITM-REPAIR, ITM-REPAIR-EMPTY) and the tank of SHP-REPAIRSTATION.
// The mesh is only the outside of the glass. The shader follows the view ray through the wall into the cylinder:
// colour and opacity come from the way through the gel, so it is thin at the rim and deep in the middle; the
// surface is a real plane seen from above or below, bubbles sit on three nested shells and shift against each other.
// No image file. Model space, metres, +Y up.
//   fill       material parameter 0..1 (repair_gel.tres = 1, repair_gel_empty.tres = 0: a film is left at the bottom)
//   gel_fill   per instance override (shown in the HUD; negative = use fill)
//   axis_at    foot point of the cylinder axis, radius = outside of the glass, wall = its thickness / radius
uniform float fill : hint_range(0.0, 1.0) = 1.0;
instance uniform float gel_fill : hint_range(-1.0, 1.0) = -1.0;
uniform float level_lo = 0.050;
uniform float level_hi = 0.250;
uniform vec3 axis_at = vec3(0.0);
uniform float radius = 0.064;
uniform float wall : hint_range(0.02, 0.3) = 0.10;
/// Number of bubbles around the glass, 1 = cartridge.
uniform float bubble_density = 1.0;
uniform vec3 gel_deep : source_color = vec3(0.004, 0.235, 0.275);
uniform vec3 gel_light : source_color = vec3(0.090, 0.690, 0.670);
uniform vec3 glass_tint : source_color = vec3(0.50, 0.66, 0.64);
uniform float gel_glow = 0.30;

varying vec3 opos;
varying vec3 ocam;

void vertex() {
	opos = VERTEX;
	ocam = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
}

vec3 hash3(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.xxy + p.yxx) * p.zyx);
}

float swirl(vec3 p) {
	p += 0.55 * sin(p.yzx * 1.9 + vec3(0.0, TIME * 0.11, 1.3));
	return 0.5 + 0.25 * (sin(p.x * 2.6 + sin(p.y * 1.3 + TIME * 0.16) * 1.7) + sin(p.z * 2.9 + sin(p.x * 1.7 + p.y * 1.1) * 1.9));
}

// Ring of light, dark middle and a small spark: one shell of bubbles that the ray meets at q (radii).
float bubble_shell(vec3 q, float r, float seed) {
	float around = floor(r * 15.0 * bubble_density);
	vec2 uv = vec2((atan(q.z, q.x) / TAU + 0.5) * around, q.y * around / (TAU * r) - TIME * (0.05 + 0.03 * seed));
	vec2 cell = floor(uv);
	vec3 h = hash3(vec3(mod(cell.x, around), cell.y, seed * 17.0) + 3.1);
	if (h.z < 0.66) {
		return 0.0;
	}
	float size = mix(0.045, 0.17, pow((h.z - 0.66) * 2.9, 2.0));
	vec2 d = fract(uv) - mix(vec2(0.25), vec2(0.75), h.xy);
	float l = length(d) / size;
	float body = l * l * (1.0 - smoothstep(0.80, 1.10, l));     // brighter towards its rim, no hard outline
	return body * 0.55 + 1.1 * (1.0 - smoothstep(0.05, 0.34, length(d / size - vec2(-0.35, 0.40))));
}

void fragment() {
	float f = clamp(gel_fill > -0.5 ? gel_fill : fill, 0.0, 1.0);
	vec3 p = (opos - axis_at) / radius;                       // radii from the axis
	vec3 rd = normalize(opos - ocam);
	vec3 n = normalize(vec3(p.x, 0.0, p.z));
	float lo = (level_lo - axis_at.y) / radius;
	float lv = max(mix(lo, (level_hi - axis_at.y) / radius, f), lo + 0.10);
	float rim = abs(p.x * rd.z - p.z * rd.x) / max(length(rd.xz), 0.001);   // 0 middle .. 1 outline
	float band = smoothstep(1.0 - wall - 0.02, 1.0 - wall + 0.02, rim);     // only glass in the way
	vec3 d = refract(rd, n, 0.82);
	d = dot(d, d) < 0.1 ? rd : d;
	float ri = 1.0 - wall;
	float a = max(dot(d.xz, d.xz), 0.0001);
	float b = dot(p.xz, d.xz);
	float root = sqrt(max(b * b - a * (dot(p.xz, p.xz) - ri * ri), 0.0));
	float t0 = max((-b - root) / a, 0.0);
	float t1 = max((-b + root) / a, t0);
	// part of the ray below the surface and above the bottom
	float dy = abs(d.y) < 0.0005 ? 0.0005 : d.y;
	float ts = (lv - p.y) / dy;
	float tb = (lo - p.y) / dy;
	float g0 = max(t0, min(ts, tb));
	float g1 = min(t1, max(ts, tb));
	float path = max(g1 - g0, 0.0);
	float gel = 1.0 - exp(-path * 5.0);
	float top = float(ts > t0 && ts < t1);                    // the ray crosses the surface inside the glass

	float deep = 1.0 - exp(-path * 0.95);
	float s1 = swirl((p + d * (g0 + path * 0.15)) * 1.2);
	float s2 = swirl((p + d * (g0 + path * 0.55)) * 0.9 + 4.0);
	float veil = clamp(0.62 * s1 + 0.38 * s2, 0.0, 1.0);
	vec3 col = mix(gel_light, gel_deep, clamp(deep * 0.98 - (veil - 0.40) * 0.55, 0.0, 1.0));
	float bubbles = 0.0;
	for (int i = 0; i < 3; i++) {
		float r = 0.84 - 0.25 * float(i);
		float q = b * b - a * (dot(p.xz, p.xz) - r * r);
		if (q > 0.0) {
			float t = (-b - sqrt(q)) / a;
			vec3 at = p + d * t;
			float in_gel = smoothstep(lo + 0.06, lo + 0.14, at.y) * (1.0 - smoothstep(lv - 0.16, lv - 0.06, at.y));
			bubbles += bubble_shell(at, r, float(i)) * in_gel * exp(-t * 0.9) * float(t > 0.0);
		}
	}
	// surface: pale from above, a bright mirror from below; a fine edge where the gel climbs the glass
	float sheen = top * (d.y < 0.0 ? 0.55 : 0.35);
	col = mix(col, gel_light * 1.25, sheen * gel);
	float climb = (1.0 - smoothstep(0.012, 0.045, abs(p.y - lv + 0.02))) * (1.0 - band);
	col = mix(col, gel_light * 1.5, climb * 0.65);

	// old blown glass: the face leans a little to and fro, so lamps and sky draw long uneven streaks on it
	float ang = atan(p.z, p.x);
	vec3 up = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	vec3 side = normalize(cross(up, NORMAL));
	NORMAL = normalize(NORMAL + up * (0.14 + 0.20 * sin(p.y * 0.9 + 0.7 * sin(ang * 3.0)) * sin(ang * 2.0 + 0.6)) + side * 0.05 * sin(ang * 5.0 + p.y * 0.8));
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	float clear = 0.05 + 0.34 * band + 0.18 * smoothstep(0.55, 0.95, rim);          // empty glass in front of the scene
	float wet = gel * (1.0 - 0.55 * band);
	vec3 c = mix(glass_tint * mix(0.9, 0.45, band), col, wet);
	float al = clamp(mix(clear, 0.975, wet) + fres * 0.25, 0.0, 1.0);
	ALBEDO = c * al;
	ALPHA = al;
	ROUGHNESS = 0.07;
	METALLIC = 0.0;
	SPECULAR = 0.95;
	EMISSION = wet * (col * gel_glow * (0.55 + 0.9 * veil) + gel_light * (climb * 0.55 + bubbles * 0.6));
}
