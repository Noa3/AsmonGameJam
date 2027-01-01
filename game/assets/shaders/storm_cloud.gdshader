shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled, fog_disabled;
// M3-CLOUDS: near clouds and veils (cloud_01 .. cloud_08, cloud_wall). The mesh is only the hull of a small volume:
// the cloud is marched inside it, so there is no card, no edge and nothing to clip when the camera flies through.
// Lit like the far storm (storm_common.gdshaderinc); soft against decks and rock through the scene depth.
#include "res://assets/shaders/storm_common.gdshaderinc"
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform float density = 0.055;                        // 1 / m in the core
uniform float cover : hint_range(0.0, 1.0) = 0.70;    // share of the hull that holds cloud
uniform float grain = 70.0;                           // size of the noise tile (m)
uniform float flash = 0.0;
uniform vec3 flash_pos = vec3(-3800.0, 2300.0, -13000.0);
uniform vec3 flash_color = vec3(0.70, 0.80, 1.0);
uniform int steps = 14;
uniform float clock = 0.0;
instance uniform vec3 box_center = vec3(0.0);         // set by StormSky.gd from the bounds of the mesh
instance uniform vec3 box_half = vec3(10.0);
instance uniform float seed = 0.0;
instance uniform float fade = 1.0;

varying vec3 lpos;
varying vec3 leye;
varying vec3 wpos;
varying flat vec3 lsun;

void vertex() {
	mat4 inv = inverse(MODEL_MATRIX);
	lpos = VERTEX - box_center;
	leye = (inv * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz - box_center;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	lsun = mat3(inv) * sun_dir;
}

// q: -1..1 in the hull, p: local metres. Noise decides where there is cloud, the hull only thins it out to nothing.
float body(vec3 q, vec3 p) {
	// bend the body first: otherwise every piece shows the ellipsoid of its hull
	vec3 bend = textureLod(noise_tex, p / (grain * 2.6) + seed * vec3(0.23, 0.11, 0.57), 0.0).rgb - vec3(0.53, 0.52, 0.56);
	vec3 e = q + bend * vec3(1.9, 1.5, 1.9);
	e.y = e.y < -0.2 ? (e.y + 0.2) * 1.6 - 0.2 : e.y;          // flat base, rounded top
	float s = pow(max(1.0 - dot(e, e) * 1.15, 0.0), 0.75) * smoothstep(0.0, 0.30, 1.0 - dot(q, q));
	vec3 w = p * vec3(1.0, 1.5, 1.0) / grain + seed * vec3(0.37, 0.71, 0.13) + vec3(clock * 0.005, -clock * 0.003, 0.0);
	vec4 a = textureLod(noise_tex, w, 0.0);
	float n = smoothstep(0.34, 0.74, a.r * 0.5 + a.g * 0.5);
	float f = textureLod(noise_tex, w * 2.9 + 0.4, 0.0).b;
	return (n * 0.70 + f * 0.30) * smoothstep(0.0, 0.25, s) - (1.0 - s * cover);
}

void fragment() {
	vec3 ro = CAMERA_POSITION_WORLD;
	float len = length(wpos - ro);
	vec3 rd = (wpos - ro) / len;
	vec3 ld = (lpos - leye) / len;                    // local step per metre of the world
	float raw = textureLod(depth_tex, SCREEN_UV, 0.0).r;
	vec4 vp = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, max(raw, 1e-7), 1.0);
	float solid = raw <= 1e-7 ? 1e7 : length(vp.xyz / vp.w);
	vec3 a = leye / box_half;
	vec3 b = ld / box_half;
	float A = dot(b, b);
	float B = dot(a, b);
	float D = B * B - A * (dot(a, a) - 1.0);
	if (D <= 0.0) {
		discard;
	}
	D = sqrt(D);
	float t0 = max((-B - D) / A, 0.0);
	float t1 = min((-B + D) / A, solid);
	if (t1 <= t0) {
		discard;
	}
	float dt = (t1 - t0) / float(steps);
	float t = t0 + dt * ign(FRAGCOORD.xy);
	float mu = dot(rd, sun_dir);
	float T = 1.0;
	vec3 col = vec3(0.0);
	float open = storm_light(wpos);
	float size = min(box_half.x, min(box_half.y, box_half.z));
	vec3 fd = flash_pos - wpos;
	float fl = flash / (1.0 + dot(fd, fd) / 3.0e7);
	vec3 to_sun = lsun / box_half;
	float sA = dot(to_sun, to_sun);
	for (int i = 0; i < steps; i++) {
		vec3 lp = leye + ld * t;
		vec3 q = lp / box_half;
		float d = body(q, lp);
		if (d > 0.0) {
			float rho = min(d * 3.2, 1.0) * density * smoothstep(0.0, 6.0, t) * smoothstep(sea_level + 10.0, sea_level + 30.0, ro.y + rd.y * t);
			float k = 1.0 - exp(-rho * dt);
			float lit = clamp(0.5 + (d - body(q + to_sun * size * 0.20, lp + lsun * size * 0.20)) * 1.5, 0.0, 1.0);
			// way to the sun through the rest of the body
			float sB = dot(q, to_sun);
			float way = (-sB + sqrt(max(sB * sB - sA * (dot(q, q) - 1.0), 0.0))) / sA;
			float tau = way * density * 0.30;
			vec3 li = sun_color * sun_power * open * scatter(tau, mu) * (0.34 + 1.20 * lit);
			float up = clamp(q.y * 0.5 + 0.5, 0.0, 1.0);
			li += mix(shade_low * 1.5, shade_high, clamp(up * 0.75 + lit * 0.35, 0.0, 1.0));
			li += flash_color * fl * (0.50 + 0.90 * lit);
			col += T * k * li;
			T *= 1.0 - k;
			if (T < 0.02) {
				break;
			}
		}
		t += dt;
	}
	float alpha = 1.0 - T;
	if (alpha < 0.003) {
		discard;
	}
	ALBEDO = knee(col / alpha);
	// a camera inside the cloud sea sees nothing beyond it
	ALPHA = alpha * fade * smoothstep(sea_level - 2.0, sea_level + 16.0, ro.y);
}
