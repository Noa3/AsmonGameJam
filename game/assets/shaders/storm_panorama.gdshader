shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Far storm of Mission 3, marched once into a panorama: cumulonimbus towers 7 to 20 km away, the cloud sea up to the
// horizon, the high anvil sheet and the sky behind them. StormSky.gd renders it in strips during the first frames.
//   stage 0  rgb = radiance, a = how much of the sky shines through (sun disc)
//   stage 1  rgb = answer of the clouds to lightning in three cells (front, dark side, sun side)
#include "res://assets/shaders/storm_common.gdshaderinc"
uniform int stage = 0;
uniform vec2 canvas = vec2(2048.0, 1024.0);          // size of the picture, set by StormSky.gd
varying vec2 pic;

void vertex() {
	pic = VERTEX / canvas;                            // the strips have no UV of their own
}
uniform vec3 eye = vec3(0.0, 30.0, -400.0);

// azimuth from the flight direction (degrees, + = sun side), distance, radius, height in metres
const int N = 13;
const vec4 TOWER[13] = vec4[13](
	vec4(-17.0, 14500.0, 2500.0, 6700.0),
	vec4(21.0, 15500.0, 1900.0, 4300.0),
	vec4(50.0, 19000.0, 2300.0, 4700.0),
	vec4(-58.0, 12500.0, 2900.0, 5900.0),
	vec4(-101.0, 16000.0, 3000.0, 6600.0),
	vec4(-146.0, 17500.0, 2500.0, 5200.0),
	vec4(168.0, 15000.0, 2200.0, 5000.0),
	vec4(128.0, 18500.0, 2100.0, 3900.0),
	vec4(4.0, 9000.0, 900.0, 1500.0),
	vec4(-36.0, 8200.0, 1000.0, 1900.0),
	vec4(38.0, 9500.0, 950.0, 1450.0),
	vec4(92.0, 12500.0, 1300.0, 1700.0),
	vec4(-82.0, 8800.0, 1100.0, 1700.0));
const vec3 CELL_A = vec3(-17.0, 13600.0, 2500.0);      // azimuth, distance, height of the lightning cells
const vec3 CELL_B = vec3(-58.0, 11600.0, 2100.0);
const vec3 CELL_C = vec3(21.0, 14700.0, 1700.0);

vec3 place(float az, float dist, float y) {
	az = radians(az);
	return vec3(eye.x + sin(az) * dist, y, eye.z - cos(az) * dist);
}

float h11(float n) {
	return fract(sin(n * 12.9898) * 43758.5453);
}

float smin(float a, float b, float k) {
	float h = max(k - abs(a - b), 0.0) / k;
	return min(a, b) - h * h * k * 0.25;
}

// distance to the clouds before the noise; soft = width of the edge
float shape(vec3 p, out float soft, out float kind) {
	float d = 1e6;
	soft = 90.0;
	kind = 0.0;
	for (int i = 0; i < N; i++) {
		vec4 t = TOWER[i];
		float R = t.z;
		float H = t.w;
		vec3 q = p - place(t.x, t.y, 0.0);
		float away = max(length(q.xz) - (H > 6000.0 ? 8.0 : 2.4) * R, q.y - 1.25 * H);
		if (away > 1200.0) {
			d = min(d, away);
			continue;
		}
		float di = 1e6;
		for (int j = 0; j < 13; j++) {
			float f = float(j) / 12.0;
			float s = float(i) * 17.0 + float(j) * 3.7;
			float r = R * mix(0.64, 0.30, f) * (0.70 + 0.60 * h11(s + 2.0));
			float an = h11(s) * 6.283;
			float off = R * mix(1.15, 0.18, pow(f, 0.7)) * sqrt(h11(s + 1.0));
			vec3 o = vec3(cos(an) * off, mix(0.06 * H, H - r * 0.9, pow(f, 0.85)), sin(an) * off);
			o.x -= f * f * R * 0.35;                 // the wind leans the tower
			vec3 e = q - o;
			e.y *= 0.86;
			di = smin(di, length(e) - r, 0.16 * R);
		}
		if (H > 6000.0) {                            // grown out: the top is blown to the dark side as a flat anvil
			vec2 a = q.xz - vec2(-2.6 * R, 0.9 * R);
			a.x *= a.x > 0.0 ? 1.45 : 0.72;
			float torn = textureLod(noise_tex, vec3(q.x / 16000.0, 0.4 + float(i) * 0.1, q.z / 11000.0), 0.0).r;
			float ra = length(a);
			float rim = R * (3.3 + 3.6 * (torn - 0.5));
			float u = clamp(1.0 - ra / rim, 0.0, 1.0);
			float root = exp(-dot(q.xz, q.xz) / (1.9 * R * R));             // funnel above the tower
			float under = H * (0.985 - 0.05 * u - 0.30 * root);
			float slab = max(max(q.y - H * (1.0 + 0.05 * root), under - q.y) * 0.7, (ra - rim) * 0.45);
			kind = max(kind, clamp((di - slab) / 400.0, 0.0, 1.0) * (1.0 - 0.9 * root));
			di = smin(di, slab, 900.0);
		}
		if (di < d) {
			d = di;
		}
	}
	soft = mix(70.0, 420.0, kind);
	return d;
}

float field(vec3 p, int detail, out float soft) {
	float kind;
	float d = shape(p, soft, kind);
	// cloud sea with turrets that grow with the distance from the fortress
	float r = length(p.xz - eye.xz);
	float sea = sea_height(p.xz, 4.0 + r * 0.004);
	float grow = smoothstep(900.0, 7000.0, r);
	if (p.y < 1500.0) {
		float c = textureLod(noise_tex, vec3(p.x, 900.0, p.z) / 9000.0, 0.0).r;
		float c2 = textureLod(noise_tex, vec3(p.x, 300.0, p.z) / 3100.0, 0.0).r;
		sea += grow * (900.0 * pow(smoothstep(0.42, 0.95, c * 0.65 + c2 * 0.35), 1.5) + 130.0 * c2);
		float ds = (p.y - sea) * 0.62;
		if (ds < d) {
			soft = mix(soft, 14.0 + 60.0 * grow, clamp((d - ds) / 200.0, 0.0, 1.0));
		}
		d = smin(d, ds, 60.0 + 500.0 * grow);
	} else {
		d = min(d, p.y - 250.0);
	}
	if (d < 900.0) {
		float amp = mix(0.03, 1.0, clamp(grow * 1.1, 0.0, 1.0));
		vec3 s = mix(vec3(1.0), vec3(0.35, 1.0, 0.35), kind);
		float n1 = textureLod(noise_tex, p * s / 5200.0, 0.0).g;
		d -= (n1 - 0.45) * 820.0 * amp * (1.0 - 0.7 * kind);
		float n2 = textureLod(noise_tex, p * s / 1900.0 + 0.3, 0.0).g;
		d -= (n2 - 0.45) * 340.0 * amp;
		if (detail > 0 && d < 260.0) {
			float n3 = textureLod(noise_tex, p * s / 1120.0 + 0.7, 0.0).b;
			d -= (n3 - 0.45) * 250.0 * amp;
			float n4 = textureLod(noise_tex, p * s / 560.0 + 0.1, 0.0).a;
			d -= (n4 - 0.45) * 95.0 * amp;
		}
	}
	return d;
}

float dens(vec3 p, int detail) {
	float soft;
	float d = field(p, detail, soft);
	return clamp(-d / soft, 0.0, 1.0);
}

// how open the cloud is towards a direction, 0 deep inside .. 1 free (smooth, so that shaded folds keep their shape)
float open(vec3 p, vec3 dir, float l) {
	float soft;
	return clamp(field(p + dir * l, 1, soft) / l * 0.62 + 0.42, 0.0, 1.0);
}

vec3 haze(vec3 rd) {
	vec2 a = normalize(rd.xz);
	float s = clamp(dot(a, normalize(sun_dir.xz)) * 0.5 + 0.5, 0.0, 1.0);
	return mix(vec3(0.100, 0.130, 0.190), vec3(0.92, 0.555, 0.27), pow(s, 3.2)) * mix(0.9, 1.0, s);
}

vec3 sky_base(vec3 rd) {
	float y = max(rd.y, 0.0);
	float s = max(dot(rd, sun_dir), 0.0);
	vec3 zen = vec3(0.060, 0.105, 0.205);
	vec3 col = mix(haze(rd), zen, 1.0 - exp(-y * 4.2));
	col += vec3(1.0, 0.50, 0.19) * (0.17 * pow(s, 6.0) + 0.42 * pow(s, 24.0) + 1.3 * pow(s, 160.0));
	return col;
}

// high sheet spreading from the storm: closed and dark on the far side, torn open around the sun
vec4 sheet(vec3 rd) {
	if (rd.y < 0.03) {
		return vec4(0.0);
	}
	vec3 p = eye + rd * (7600.0 / (rd.y + 0.04));
	vec3 q = vec3(p.x / 21000.0, 0.21, p.z / 14000.0);
	float n = textureLod(noise_tex, q, 0.0).r * 0.60 + textureLod(noise_tex, q * 2.9 + 0.2, 0.0).r * 0.27 + textureLod(noise_tex, q * 8.1 + 0.4, 0.0).g * 0.13;
	vec3 q2 = q + vec3(sun_dir.x / 21000.0, 0.0, sun_dir.z / 14000.0) * 1500.0;
	float n2 = textureLod(noise_tex, q2, 0.0).r * 0.66 + textureLod(noise_tex, q2 * 2.9 + 0.2, 0.0).r * 0.34;
	float side = dot(rd, normalize(vec3(-0.80, 0.30, 0.25)));
	float c = n + side * 0.24 - 0.44;
	float a = smoothstep(0.0, 0.26, c);
	float thick = smoothstep(0.02, 0.50, c);
	float s = max(dot(rd, sun_dir), 0.0);
	vec3 dark = mix(vec3(0.135, 0.162, 0.220), vec3(0.045, 0.057, 0.086), thick);
	vec3 lit = mix(vec3(0.55, 0.52, 0.52), vec3(1.85, 1.10, 0.56), pow(s, 2.5));
	float glow = (1.0 - thick) * (0.30 + 0.70 * pow(s, 2.0)) + clamp((n - n2) * 2.6, 0.0, 0.6) * (1.0 - thick * 0.6);
	return vec4(mix(dark, lit, clamp(glow, 0.0, 1.0)), a * smoothstep(0.03, 0.16, rd.y) * 0.96);
}

// distance to a crooked lightning channel inside the cloud
float channel(vec3 p, vec3 c) {
	float y = clamp(p.y, c.y - 1500.0, c.y + 1700.0);
	vec2 bend = vec2(sin(y * 0.0031 + c.x), cos(y * 0.0024 + c.z)) * 420.0;
	return distance(p, vec3(c.x + bend.x, y, c.z + bend.y));
}

void fragment() {
	float az = (pic.x - 0.5) * 6.2831853;                       // middle of the picture = flight direction
	float e = mix(1.0, -0.25, pic.y);
	float el = 1.5707963 * sinh(2.5 * e) / 6.0502045;          // fine rows at the horizon
	vec3 rd = vec3(sin(az) * cos(el), sin(el), -cos(az) * cos(el));
	vec3 back = sky_base(rd);
	vec4 sh = sheet(rd);
	back = mix(back, sh.rgb, sh.a);
	float clear = 1.0 - sh.a * 0.97;

	float t = 500.0;
	float T = 1.0;
	float mu = dot(rd, sun_dir);
	vec3 col = vec3(0.0);
	vec3 bolt = vec3(0.0);
	float far = 0.0;
	float wsum = 0.0;
	vec3 ca = place(CELL_A.x, CELL_A.y, CELL_A.z);
	vec3 cb = place(CELL_B.x, CELL_B.y, CELL_B.z);
	vec3 cc = place(CELL_C.x, CELL_C.y, CELL_C.z);
	t += 30.0 * hash12(pic * 7919.0);
	for (int i = 0; i < 460; i++) {
		vec3 p = eye + rd * t;
		if (T < 0.012 || t > 52000.0 || (rd.y > 0.0 && p.y > 8600.0)) {
			break;
		}
		float soft;
		float d = field(p, 1, soft);
		float fine = 7.0 + t * 0.0019;
		if (d < 0.0) {
			float rho = clamp(-d / soft, 0.0, 1.0) * 0.022;
			float a = 1.0 - exp(-rho * fine);
			float tau = 0.0;
			if (stage == 0) {
				float s = 32.0;
				float last = 0.0;
				for (int k = 0; k < 9; k++) {
					vec3 q = p + sun_dir * s;
					tau += dens(q, k < 4 ? 1 : 0) * (s - last) * 0.022;
					last = s;
					s *= 1.9;
				}
				float up = 1.0 - (open(p, vec3(0.45, 0.80, -0.40), 70.0) * 0.30 + open(p, vec3(-0.50, 0.84, 0.20), 260.0) * 0.34 + open(p, vec3(0.0, 1.0, 0.0), 850.0) * 0.36);
				float high = smoothstep(-100.0, 5200.0, p.y);
				vec3 amb = mix(shade_low, shade_high, clamp(0.45 * high + 0.62 * (1.0 - up) - 0.04, 0.0, 1.0));
				vec3 li = sun_color * sun_power * scatter(tau, mu) * storm_light(p);
				float gloom = mix(0.62, 1.0, storm_light(p));          // heavy slate below the anvil
				li += amb * (0.35 + 0.80 * (1.0 - up)) * gloom;
				// the bright side of the sky models the folds that the sun does not reach
				float side = 1.0 - open(p, vec3(0.90, 0.32, -0.28), 110.0) * 0.5 - open(p, vec3(0.90, 0.32, -0.28), 420.0) * 0.5;
				li += vec3(0.270, 0.245, 0.240) * gloom * (1.0 - side) * (1.0 - side) * (0.35 + 0.65 * high);
				col += T * a * li;
			} else {
				vec3 dl = vec3(channel(p, ca), channel(p, cb), channel(p, cc));
				bolt += T * a * exp(-dl / 1500.0) / (0.30 + dl * dl / 2.2e6);
			}
			far += T * a * t;
			wsum += T * a;
			T *= 1.0 - a;
			t += fine;
		} else {
			t += max(d * 0.55, fine);
		}
	}
	if (stage == 0) {
		float cover = 1.0 - T;
		if (wsum > 0.0) {
			float air = 1.0 - exp(-max(far / wsum - 1500.0, 0.0) / 30000.0);
			col = mix(col, haze(rd) * cover, air);
		}
		COLOR = vec4(knee(col) + back * T, clear * T);
	} else {
		COLOR = vec4(bolt * 0.16, 1.0);
	}
}
