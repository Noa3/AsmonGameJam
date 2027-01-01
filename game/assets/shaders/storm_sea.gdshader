shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled, fog_disabled;
// Cloud sea below the sky fortress (cloud_sea.glb, a flat box that follows the camera). Marches the billows of
// storm_common.gdshaderinc, swallows everything that hangs into them and fades into the panorama of the sky.
#include "res://assets/shaders/storm_common.gdshaderinc"
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec2 drift = vec2(0.0);                       // metres, moved by StormSky.gd
uniform float far_from = 1500.0;                      // fade into the sky panorama
uniform float far_to = 4600.0;
uniform float flash = 0.0;
uniform vec3 flash_pos = vec3(-3800.0, 2300.0, -13000.0);
uniform vec3 flash_color = vec3(0.70, 0.80, 1.0);
uniform int steps = 52;

varying vec3 wpos;

float wisps(vec3 p) {
	vec4 n = textureLod(noise_tex, p * vec3(1.0, 1.4, 1.0) / 104.0, 0.0);
	return n.g * 0.62 + n.b * 0.26 + n.a * 0.12;
}

void vertex() {
	wpos = mat3(MODEL_MATRIX) * VERTEX;
	wpos.xz += CAMERA_POSITION_WORLD.xz;
	wpos.y += sea_level + 0.5 * (SEA_UP - SEA_DOWN);             // the box is 160 m high
	POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(wpos, 1.0));
	POSITION.z = POSITION.w * 1e-6;                   // never cut by the far plane of the camera (reversed depth)
}

// height of the sea with the torn wisps near the camera and the overhanging lumps of the heads
float billows(vec3 p, float foot, float near, out float head) {
	float h = sea_height(p.xz, foot, head);
	if (near > 0.0) {
		h += (wisps(p) - 0.5) * 17.0 * near;
	}
	if (head > 0.02) {
		h += (textureLod(noise_tex, p / vec3(330.0, 260.0, 330.0), 0.0).g - 0.45) * 30.0 * head;
	}
	return h;
}

void fragment() {
	vec3 ro = CAMERA_POSITION_WORLD;
	vec3 rd = normalize(wpos - ro);
	// GodotN keeps reversed depth: 1 at the near plane, 0 at infinity. The built-in inverse projection knows that.
	float raw = textureLod(depth_tex, SCREEN_UV, 0.0).r;
	vec4 vp = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, max(raw, 1e-7), 1.0);
	float solid = raw <= 1e-7 ? 1e7 : length(vp.xyz / vp.w);

	float top = sea_level + SEA_UP * sea_relief;
	float floor_y = sea_level - SEA_DOWN;
	float t0 = 0.0;
	float t1 = min(solid, far_to * 1.05);
	if (ro.y > top) {
		if (rd.y >= -1e-4) {
			discard;
		}
		t0 = (top - ro.y) / rd.y;
	} else if (rd.y > 1e-4) {
		t1 = min(t1, (top - ro.y) / rd.y);
	}
	if (t0 >= t1) {
		discard;
	}
	float flat_d = abs(rd.y);
	float mu = dot(rd, sun_dir);
	float t = t0 + ign(FRAGCOORD.xy) * (0.7 + t0 * 0.004);
	float T = 1.0;
	float mean_t = 0.0;
	float wide = 0.0;
	float lit = 0.0;                                   // sun, sky and lightning, summed along the ray
	vec3 amb = vec3(0.0);
	float bolt = 0.0;
	vec3 shift = vec3(drift.x, 0.0, drift.y);
	for (int i = 0; i < steps; i++) {
		if (t > t1 || T < 0.06) {
			break;
		}
		vec3 p = ro + rd * t - shift;
		float foot = 1.0 + t * 0.0036;
		float near = 1.0 - smoothstep(150.0, 800.0, t);
		float head;
		float h = billows(p, foot, near, head);
		float over = p.y - h;
		float soft = 9.0 + t * 0.010 + head * 8.0;
		float dt = max(over * 0.58 / (flat_d + 0.34), 2.2 + t * 0.0064);
		float rho = smoothstep(soft * 0.35, -soft, over) * 0.21;
		float a = 1.0 - exp(-rho * min(dt, t1 - t));
		if (p.y < floor_y) {
			a = 1.0;
		}
		if (a > 0.003) {
			if (wide == 0.0) {
				wide = sea_rough(p.xz, 110.0 + foot * 6.0);
			}
			// towards the sun: does the cloud open (lit flank) or close (own shadow, shadow of the next billow)?
			float hd;
			float s1 = 7.0 + foot * 2.5;
			float gain = (sun_dir.y * s1 - billows(p + sun_dir * s1, foot, near, hd) + h) / s1;
			float lam = clamp(mix(0.06, 0.30, smoothstep(300.0, 2600.0, t)) + gain * mix(1.45, 0.75, smoothstep(300.0, 2600.0, t)), 0.03, 1.5);
			float tau = 0.45 + max(-over, 0.0) * 0.045;
			tau += max(sea_rough(p.xz + sun_dir.xz * 46.0, 12.0 + foot) - p.y - sun_dir.y * 46.0, 0.0) * 0.07;
			tau += max(sea_rough(p.xz + sun_dir.xz * 150.0, 40.0 + foot) - p.y - sun_dir.y * 150.0, 0.0) * 0.07;
			float fold = clamp((min(h, p.y + 4.0) - wide) / 24.0 + 0.5, 0.0, 1.0);
			lit += T * a * lam * scatter(tau + (1.0 - fold) * 0.6, mu) * 1.35;
			amb += T * a * mix(shade_low * 1.15, shade_high, smoothstep(0.05, 0.95, fold) * (0.72 + 0.28 * clamp(gain, 0.0, 1.0)));
			bolt += T * a * (0.25 + 1.30 * fold);
			mean_t += T * a * t;
			T *= 1.0 - a;
		}
		t += dt;
	}
	float alpha = 1.0 - T;
	if (alpha < 0.003) {
		discard;
	}
	mean_t /= alpha;
	float cover = min(alpha / 0.94, 1.0);              // the march stops at 6 percent
	vec3 p = ro + rd * mean_t - shift;
	vec3 col = (sun_color * sun_power * storm_light(p) * lit + amb) / alpha;
	vec3 fd = flash_pos - p;
	col += flash_color * flash / (1.0 + dot(fd, fd) / 3.0e7) * bolt / alpha * 0.8;
	// air between camera and cloud
	float az = clamp(dot(normalize(rd.xz), normalize(sun_dir.xz)) * 0.5 + 0.5, 0.0, 1.0);
	vec3 haze = mix(vec3(0.100, 0.130, 0.190), vec3(0.92, 0.555, 0.27), pow(az, 3.2));
	col = mix(col, haze, 1.0 - exp(-max(mean_t - 300.0, 0.0) / 30000.0));
	ALBEDO = knee(col);
	ALPHA = clamp(cover * (1.0 - smoothstep(far_from, far_to, mean_t)), 0.0, 1.0);
}
