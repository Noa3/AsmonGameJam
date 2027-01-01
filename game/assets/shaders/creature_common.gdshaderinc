// Flesh, skin and fur of every creature. Two thin shaders use this file:
//   creature_part.gdshader   skin, flesh, teeth, claws, eyes (opaque)
//   creature_fur.gdshader    cards and shells of the coat (#define HAIR, cut out by alpha)
// The models carry the data in their vertices (blender/creatures/flesh.py):
//   COLOR.r ambient occlusion              COLOR.g tone: coat 0 dark, 0.5 base, 1 pale; tooth 0 root, 1 tip; eye 1 blind
//   COLOR.b kind / 255                     COLOR.a height in the hair, 0 root, 1 tip
//   UV  metres, U along the hair           UV2.x amount of hair (cards: -1 .. 1 across the lock), UV2.y + blood / - mud
//   CUSTOM0  xy place in the frame of the nearest wound (1 = half its length, y down), z outside its reach, w code

const int HIDE = 0;
const int CARD = 1;
const int SHELL = 2;
const int TOOTH = 3;
const int CLAW = 4;
const int EYE = 5;
const int MUCOSA = 6;
const int SALIVA = 7;
const int WHISKER = 8;
const int TONGUE = 9;

/// 0 as modelled (old scars, the two open gashes), 1 fought to the end: more cuts open, more blood runs.
instance uniform float wound : hint_range(0.0, 1.0) = 0.0;
/// Warning before a dangerous attack, same name as on the machines. Here only the eyes light up (eyeshine).
instance uniform vec4 tell_color : source_color = vec4(1.0, 0.55, 0.12, 0.0);

// small tiling noises made at the start by NoiseTexture2D (creature_*.tres), no image files
uniform sampler2D strands : filter_linear_mipmap_anisotropic, repeat_enable;     // distance to the middle of a hair
uniform sampler2D strand_id : filter_linear_mipmap_anisotropic, repeat_enable;   // one value per hair
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;       // soft clouds
// machine detail layers of SurfaceLibrary; layer 2 (leather) gives the pores
uniform sampler2DArray detail_data : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray detail_normal : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray detail_orm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_detail = false;

/// Size of the animal, 1 = 4 m at the shoulder: keeps the relief of wounds and wet skin in proportion.
uniform float body_scale = 1.0;

group_uniforms coat;
uniform vec3 fur_root : source_color = vec3(0.060, 0.043, 0.033);
uniform vec3 fur_tip : source_color = vec3(0.43, 0.33, 0.23);
uniform vec3 fur_dark : source_color = vec3(0.072, 0.049, 0.036);
uniform vec3 fur_pale : source_color = vec3(0.64, 0.56, 0.45);
/// Hairs per metre on the shells and cards. Larger animals may have coarser hair.
uniform float hair_density = 210.0;
uniform float stripe_frequency = 5.2;
uniform float stripe_amount : hint_range(0.0, 1.0) = 0.8;
uniform float sheen : hint_range(0.0, 2.0) = 0.7;
uniform float wind : hint_range(0.0, 3.0) = 1.0;
group_uniforms flesh;
uniform vec3 skin_dark : source_color = vec3(0.075, 0.062, 0.06);
uniform vec3 skin_pink : source_color = vec3(0.33, 0.235, 0.195);
uniform vec3 gum : source_color = vec3(0.36, 0.135, 0.13);
uniform vec3 muscle : source_color = vec3(0.45, 0.045, 0.034);
uniform vec3 blood_wet : source_color = vec3(0.27, 0.010, 0.008);
uniform vec3 blood_dry : source_color = vec3(0.095, 0.020, 0.014);
uniform vec3 mud : source_color = vec3(0.27, 0.215, 0.155);
/// Cracked hide of old animals on bare skin.
uniform float leather : hint_range(0.0, 1.0) = 0.0;
group_uniforms hard;
uniform vec3 ivory : source_color = vec3(0.86, 0.79, 0.64);
uniform vec3 tooth_root : source_color = vec3(0.45, 0.30, 0.15);
uniform vec3 claw_color : source_color = vec3(0.17, 0.135, 0.115);
uniform vec3 iris_a : source_color = vec3(0.95, 0.56, 0.08);
uniform vec3 iris_b : source_color = vec3(0.42, 0.13, 0.02);
/// Half width of the pupil (slit of a cat 0.115, round 0.3), size of the iris, colour of the white of the eye (linear).
uniform float pupil_width = 0.115;
uniform float iris_size = 1.0;
uniform vec3 sclera = vec3(0.16, 0.045, 0.035);
uniform vec3 blind_color : source_color = vec3(0.50, 0.57, 0.63);

varying flat int kind;
varying vec4 wd;
// set in fragment(), read in light()
varying vec3 fiber;
varying float is_hair;
varying vec3 bleed;
varying float gloss;
varying float hair_rnd;

void vertex() {
	kind = int(COLOR.b * 255.0 + 0.5);
	wd = CUSTOM0;
#ifdef HAIR
	// the coat stirs: long tips move, the roots stay
	float h = COLOR.a * COLOR.a;
	float t = TIME * 1.6;
	float gust = 0.6 + 0.4 * sin(t * 0.37 + VERTEX.z * 0.5);
	VERTEX += vec3(sin(t + UV.x * 2.1 + VERTEX.z), 0.35 * sin(t * 1.7 + UV.y * 3.0), cos(t * 0.8 + UV.x * 1.7)) * h * gust * wind * (kind == SHELL ? 0.004 : 0.014);
#endif
}

float hash11(float p) {
	p = fract(p * 0.1031);
	p *= p + 33.33;
	p *= p + p;
	return fract(p);
}

// Direction on the surface in which x grows, 1 / metres (view space). Smooth inside a triangle, unlike a bump from dFdx(height).
vec3 slope(vec3 n, vec3 p, float x) {
	vec3 sx = dFdx(p);
	vec3 sy = dFdy(p);
	vec3 r1 = cross(sy, n);
	vec3 r2 = cross(n, sx);
	float det = dot(sx, r1);
	return (dFdx(x) * r1 + dFdy(x) * r2) * sign(det) / max(abs(det), 1e-9);
}

// Strands of muscle that run along a cut: x bundles, y fibres.
vec2 meat_strands(vec2 g, float wave) {
	float y = g.y + wave + 0.16 * g.x;
	return vec2(texture(strands, vec2(g.x * 0.016, y * 0.36)).r, texture(strands, vec2(g.x * 0.045, y * 1.5)).r);
}

float ggx(float nh, float a) {
	float a2 = a * a;
	float d = nh * nh * (a2 - 1.0) + 1.0;
	return a2 / (PI * d * d);
}

// One cut along x through the origin. Below 1 = inside the flesh.
float cut_line(vec2 g, float aspect, float grow, float n1, float n2) {
	float u = g.x / max(grow, 0.001);
	float w = aspect * sqrt(max(1.0 - u * u, 0.0)) * (0.35 + 0.65 * grow);
	float d = abs(g.y + (n1 - 0.5) * aspect * 1.1) / max(w, 0.0005);
	return abs(u) >= 1.0 || grow < 0.02 ? 99.0 : d * (1.0 + (n2 - 0.5) * 0.75);
}

struct Wound {
	float d;        // distance from the cut, 1 = its rim, 99 = none
	float run;      // blood that ran down
	float soak;     // matted fur around the cut
	float scar;     // healed skin without hair
	vec2 g;         // along and across the cut
	float fresh;    // 0 dried .. 1 wet
};

Wound read_wound() {
	Wound o = Wound(99.0, 0.0, 0.0, 0.0, vec2(0.0), 0.0);
	float valid = 1.0 - smoothstep(0.05, 0.45, wd.z);
	if (valid < 0.01) {
		return o;
	}
	int code = int(wd.w + 0.5);
	int type = code % 4;
	float onset = float((code / 4) % 16) / 15.0;
	float a = float((code / 64) % 32) / 32.0 * PI;
	float aspect = float(code / 2048) / 20.0;
	float seed = fract(float(code) * 0.0173);
	vec2 q = wd.xy;
	vec2 cs = vec2(cos(a), sin(a));
	o.g = vec2(dot(q, cs), dot(q, vec2(-cs.y, cs.x)));
	float n1 = textureLod(grain, o.g * vec2(0.34, 0.20) + seed, 1.0).r;
	float n2 = texture(grain, o.g * 1.7 + seed * 3.0).r;
	float grow = 1.0;
	float flow = 0.62 + 0.38 * wound;
	if (type == 0) {
		o.d = cut_line(o.g, aspect * (1.0 + 0.20 * wound), 1.0, n1, n2);
	} else if (type == 1) {
		grow = smoothstep(onset, onset + 0.14, wound);
		flow = smoothstep(onset + 0.04, onset + 0.34, wound);
		for (int i = -1; i < 2; i++) {
			float k = float(i);
			vec2 g = o.g - vec2(0.16 * k + 0.06, 0.36 * k);
			o.d = min(o.d, cut_line(g, aspect * (1.0 - 0.25 * abs(k)), grow * (0.95 - 0.18 * abs(k + 0.3)), n1, n2));
		}
	} else {
		for (int i = (type == 3 ? 0 : -1); i < (type == 3 ? 1 : 2); i++) {
			float k = float(i);
			o.scar = max(o.scar, 1.0 - smoothstep(0.40, 1.15, cut_line(o.g - vec2(0.13 * k, 0.34 * k), aspect, 1.0 - 0.15 * abs(k), n1, n2)));
		}
		o.scar *= valid;
		return o;
	}
	o.soak = (1.0 - smoothstep(1.0, 2.6, o.d)) * valid * grow;
	o.fresh = mix(0.35, 1.0, wound);
	// blood follows gravity: columns of different length start at the cut
	float side = clamp(q.x / max(abs(cs.x), 0.12), -1.0, 1.0);
	float below = q.y - side * cs.y * sign(cs.x + 0.0001);
	float column = q.x * 1.15 + (textureLod(grain, vec2(q.y * 0.23 + seed, q.x * 0.1), 0.0).r - 0.5) * 0.22;
	float thin = textureLod(grain, vec2(column * 0.62 + seed * 7.0, 0.37), 0.0).r;
	float fine = textureLod(grain, vec2(column * 2.3 + seed * 5.0, 0.81), 0.0).r;
	float reach = flow * (0.15 + 2.7 * smoothstep(0.46, 0.80, thin * 0.62 + fine * 0.38));
	o.run = smoothstep(-0.05, 0.05, below) * (1.0 - smoothstep(reach * 0.72, reach + 0.03, below));
	o.run *= 1.0 - smoothstep(0.80, 1.0, abs(q.x) / max(abs(cs.x), 0.16));
	float e = max(abs(q.x) / 1.6, abs(q.y - 0.7) / 2.1);
	o.run *= (1.0 - smoothstep(0.72, 0.98, e)) * valid * grow;
	if (valid < 0.5) {
		o.d = 99.0;
	}
	return o;
}

// Colour of the coat at height h of the hair.
vec3 coat(vec2 uv, float tone, float h, float id) {
	float cloud = texture(grain, uv * vec2(0.11, 0.17) + 0.3).r;
	float s = sin(uv.x * stripe_frequency + (cloud - 0.5) * 9.0 + sin(uv.y * 1.7) * 0.9);
	float broken = texture(grain, uv * vec2(0.55, 0.23)).r;
	float stripe = smoothstep(0.30, 0.85, s) * smoothstep(0.34, 0.56, broken) * stripe_amount * (1.0 - smoothstep(0.60, 0.85, tone));
	vec3 tip = mix(fur_tip, fur_pale, smoothstep(0.5, 1.0, tone));
	float white = smoothstep(0.88, 0.98, tone);            // muzzle, chin, eye patch: pale down to the root
	tip = mix(tip, fur_pale * 1.22, white);
	tip = mix(tip, fur_dark, clamp((1.0 - smoothstep(0.0, 0.5, tone)) * 0.92 + stripe * 0.85, 0.0, 0.95));
	tip *= mix(0.80, 1.16, cloud) * mix(0.66, 1.28, id);
	return mix(mix(fur_root * mix(0.8, 1.2, tone), tip * 0.62, white), tip, smoothstep(0.02, 0.72, h));
}

void stain(inout vec3 col, inout float rough, float amount, float fresh, float n) {
	vec3 b = mix(blood_dry, blood_wet, clamp(fresh * 1.1 * smoothstep(0.25, 0.9, amount) + (n - 0.5) * 0.5, 0.0, 1.0));
	col = mix(col, b * mix(0.75, 1.15, n), clamp(amount, 0.0, 1.0) * 0.93);
	rough = mix(rough, mix(0.58, 0.20, fresh * smoothstep(0.45, 0.95, amount)), clamp(amount * 1.3, 0.0, 1.0));
}

void fragment() {
	vec3 n = normalize(NORMAL);
#ifdef HAIR
	float shell_alpha = 1.0;
	float shell_id = 0.5;
	if (kind == SHELL) {       // first of all: is there a hair here? Most of the outer layers is empty
		vec2 suv = UV * vec2(0.085, 1.0) * hair_density / 64.0;             // 64 hairs per tile, they lie along U
		float lock = 1.0 - texture(strands, UV * vec2(0.030, 0.15) * hair_density / 64.0 + 0.3).r;
		vec2 drift = vec2(0.0, (lock - 0.5) * 0.05 * COLOR.a);             // hairs lean together
		shell_id = texture(strand_id, suv + drift).r;
		float height = (1.0 - texture(strands, suv + drift).r) * mix(0.45, 1.0, shell_id) * 0.66 + lock * 0.52;
		shell_alpha = clamp((height - COLOR.a * 0.97) / max(fwidth(height), 0.02) + 0.5, 0.0, 1.0);
		if (shell_alpha < 0.05) {
			discard;
		}
	}
	if (!FRONT_FACING) {
		n = -n;     // the normals of the coat follow the body on both sides
	}
#endif
	vec3 t = normalize(TANGENT - n * dot(TANGENT, n));
	vec3 b = normalize(BINORMAL - n * dot(BINORMAL, n));
	vec3 v = normalize(VIEW);
	float ao = COLOR.r;
	float tone = COLOR.g;
	float h = COLOR.a;
	float bloody = max(UV2.y, 0.0);
	float muddy = max(-UV2.y, 0.0);
	float px = max(length(dFdx(UV)), length(dFdy(UV)));
	Wound w = read_wound();
	float n_big = texture(grain, UV * 0.55 + 0.17).r;
	float n_mid = texture(grain, UV * 2.1).r;
	vec3 col = vec3(0.5);
	float rough = 0.7;
	float spec = 0.35;
	fiber = t;
	is_hair = 0.0;
	bleed = vec3(0.0);
	gloss = 1.0;
	hair_rnd = 0.5;
	// matted patches of blood and mud: the noise decides where, the vertex mask how much
	float blood = smoothstep(0.05, 0.75, bloody * 1.5 - 0.75 + 0.75 * mix(n_big, n_mid, 0.45));
	blood = max(blood, max(w.run * 0.96, w.soak * smoothstep(0.25, 0.55, n_mid + w.soak * 0.4)));
	float dirt = smoothstep(0.0, 0.30, muddy * 1.5 - 0.85 + 0.85 * mix(n_big, n_mid, 0.5));
	float fresh = max(w.fresh * max(w.run, w.soak), 0.25 * bloody + 0.4 * wound);

#ifdef HAIR
	float alpha = 1.0;
	float id = 0.5;
	if (kind == SHELL) {
		alpha = shell_alpha * step(0.03, UV2.x) * step(w.scar, 0.5);
		id = shell_id;
		n = normalize(n + b * (id - 0.5) * 0.5 + t * (id - 0.5) * 0.3);
	} else if (kind == CARD) {
		// a lock: about four thin wisps, each with its own length and bend, that split into single hairs at the tip
		float c = UV2.x;
		float seed = hash11(floor(COLOR.g * 255.0 + 0.5) * 3.7 + 1.0);
		float s = (c * 0.5 + 0.5) * 4.0 + (texture(grain, vec2(UV.x * 0.30 + seed * 5.0, seed * 9.0)).r - 0.5) * 2.6 * h + seed;
		float wisp = floor(s);
		float r1 = hash11(wisp + seed * 91.0);
		float r2 = hash11(wisp * 1.7 + seed * 37.0 + 3.0);
		float hh = clamp(h / mix(0.55, 1.0, r1), 0.0, 1.0);
		float l = (fract(s) - 0.5) * 2.0 + (r2 - 0.5) * 0.9 * h * h;
		float hair_gap = texture(strands, vec2(UV.x * 0.025, UV.y * hair_density * 0.5 / 64.0 + 0.4)).r;
		float half_w = mix(1.40, 0.10, pow(hh, 1.2)) * (1.0 - 0.95 * hair_gap * smoothstep(0.15, 0.9, hh));
		alpha = clamp((half_w - abs(l)) / max(fwidth(s) * 2.0, 0.10) + 0.5, 0.0, 1.0);
		alpha *= 1.0 - smoothstep(0.70, 1.0, abs(c) + 0.25 * hair_gap * hh);
		alpha *= mix(1.0, 0.50, smoothstep(0.60, 1.0, hh));
		id = mix(0.30, 0.75, r1);
		ao *= mix(1.10, 0.66, hair_gap);
		n = normalize(n + b * ((hair_gap - 0.4) * 0.35 + l * 0.15));
		ao *= mix(0.45, 1.0, smoothstep(0.0, 0.55, h));
	} else {
		id = 0.9;
	}
	if (w.d < 1.05 && kind != WHISKER) {
		discard;                // no hair grows out of open flesh
	}
	if (w.scar > 0.45 && kind == CARD) {
		discard;
	}
	float seen = kind == WHISKER ? 1.0 : h;
	col = kind == WHISKER ? mix(vec3(0.05), vec3(0.52, 0.49, 0.44), smoothstep(0.1, 0.5, h)) : coat(UV, tone, seen, id);
	col *= kind == SHELL ? mix(0.42, 1.0, smoothstep(0.0, 0.8, h)) : kind == CARD ? clamp(ao * 1.25, 0.30, 1.25) * mix(0.85, 1.35, smoothstep(0.3, 1.0, h)) : 1.0;
	rough = 0.78;
	spec = 0.12;             // the sky must not turn dark hair grey
	is_hair = 1.0;
	hair_rnd = id;
	gloss = sheen * (1.0 - 0.8 * dirt);
	blood = clamp(blood * mix(0.55, 1.25, id), 0.0, 1.0);
	stain(col, rough, blood, fresh, mix(n_mid, id, 0.4));
	gloss = mix(gloss, 1.5 * fresh, blood);
	col = mix(col, mud * mix(0.55, 1.2, mix(n_mid, id, 0.5)), dirt * 0.9);
	bleed = col * 0.5 * smoothstep(0.2, 1.0, h);
	ALPHA = alpha;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.30;
	ALPHA_TEXTURE_COORDINATE = UV * 1024.0;
#else
	float near = 1.0 - smoothstep(0.0015, 0.006, px);
	if (kind == HIDE) {
		// short coat painted along the hair; the shells stand above it
		vec2 suv = UV * vec2(0.085, 1.0) * hair_density / 64.0;
		float e = 0.004;
		float s0 = texture(strands, suv).r;
		float s1 = texture(strands, suv + vec2(0.0, e)).r;
		float id = texture(strand_id, suv).r;
		float lock0 = texture(strands, suv * vec2(0.5, 0.22) + 0.3).r;
		float lock1 = texture(strands, suv * vec2(0.5, 0.22) + vec2(0.3, 0.3 + e)).r;
		float hair = smoothstep(0.20, 0.55, UV2.x + (id - 0.5) * 0.35 + (n_big - 0.5) * 1.3 * leather * step(0.02, UV2.x) * step(UV2.x, 0.98)) * (1.0 - w.scar);
		vec3 fur = coat(UV, tone, h * mix(0.95, (1.15 - 0.55 * s0) * (1.1 - 0.4 * lock0), 0.35 + 0.65 * near), mix(0.55, id, 0.35 + 0.65 * near));
		// bare skin: black nose and lips (tone 0), grey pads, pink scars (tone 1)
		vec3 skin = mix(skin_dark, skin_pink, max(smoothstep(0.35, 1.0, tone) * (1.0 - smoothstep(0.2, 0.5, UV2.x)), w.scar * 0.85));
		skin = mix(skin, skin_pink * mix(0.55, 1.35, n_mid), w.scar * 0.8);
		skin *= mix(0.72, 1.2, n_mid);
		float pore = texture(strands, UV * 3.1).r;
		skin *= mix(1.0, 0.72 + 0.5 * pore, 0.22 * near * (1.0 - w.scar));
		col = mix(skin, fur, hair);
		rough = mix(mix(mix(0.34, 0.50, n_mid), 0.52, max(smoothstep(0.1, 0.5, tone), w.scar * 1.5)), 0.74, hair);
		spec = mix(0.5, 0.12, hair);
		is_hair = hair;
		hair_rnd = id;
		gloss = mix(1.0, sheen, hair);
		vec3 bump = b * ((s1 - s0) * 5.0 + (lock1 - lock0) * 7.0) * hair * mix(0.18, 1.0, near);
		float pore_x = texture(strands, UV * 3.1 + vec2(e * 2.0, 0.0)).r - pore;
		float pore_y = texture(strands, UV * 3.1 + vec2(0.0, e * 2.0)).r - pore;
		bump -= (t * pore_x + b * pore_y) * 1.5 * (1.0 - hair) * near * (1.0 - 0.9 * w.scar);
		if (leather > 0.0) {
			vec2 luv = UV * vec2(0.20, 0.13) + (n_big - 0.5) * 0.02;
			float l0 = texture(strands, luv).r;
			float fine = texture(strands, UV * 0.62).r;
			float bare = leather * (1.0 - hair);
			col *= mix(1.0, mix(1.06, 0.74, smoothstep(0.50, 0.85, l0)) * mix(1.06, 0.86, fine * near), bare);
			bump -= (t * (texture(strands, luv + vec2(0.004, 0.0)).r - l0) + b * (texture(strands, luv + vec2(0.0, 0.004)).r - l0)) * 1.6 * bare;
			rough = mix(rough, mix(0.58, 0.78, l0), bare * 0.9);
			spec = mix(spec, 0.22, bare);
		}
		n = normalize(n + bump * smoothstep(0.95, 1.25, w.d));
		bleed = mix(vec3(0.20, 0.06, 0.04), col * 0.25, hair);
		// torn rim, then open muscle
		if (w.d < 1.45) {
			float inside = 1.0 - smoothstep(0.90, 1.02, w.d);
			float rim = smoothstep(0.98, 1.05, w.d) * (1.0 - smoothstep(1.10, 1.42, w.d));
			col = mix(col, vec3(0.40, 0.20, 0.155) * mix(0.55, 1.3, n_mid), rim * 0.85);      // pale edge of the hide
			is_hair *= 1.0 - max(inside, rim);
			rough = mix(rough, 0.34, rim);
			if (inside > 0.0) {
				// bundles of muscle along the cut, fine fibres on them, clots
				float wave = (n_big - 0.5) * 0.05;
				vec2 m0 = meat_strands(w.g, wave);
				vec2 m1 = meat_strands(w.g + vec2(0.0, 0.012), wave);
				float f0 = m0.x;
				float f1 = m0.y;
				float clot = texture(grain, w.g * 1.5 + 0.4).r;
				float deep = sqrt(max(1.0 - w.d * w.d, 0.0));
				vec3 meat = muscle * mix(1.45, 0.30, f0) * mix(1.15, 0.72, f1 * near) * mix(1.20, 0.60, deep);
				meat = mix(meat, vec3(0.62, 0.43, 0.33), smoothstep(0.62, 0.78, clot) * (1.0 - deep) * 0.7);    // fat and sinew at the rim
				meat = mix(meat, blood_wet * 0.45, smoothstep(0.50, 0.30, clot) * 0.85);                         // pooled blood
				col = mix(col, meat, inside);
				rough = mix(rough, mix(0.20, 0.52, smoothstep(0.35, 0.65, clot)), inside);
				spec = mix(spec, 0.45, inside);
				bleed = mix(bleed, vec3(0.42, 0.03, 0.02), inside);
				ao *= mix(1.0, 0.72, inside * deep);
				float dh = ((m1.x - m0.x) * 0.020 + (m1.y - m0.y) * 0.004 * near) / 0.012 * body_scale;
				n = normalize(n + slope(n, VERTEX, w.g.y) * dh * inside);
				blood *= 1.0 - inside;
			}
		}
		blood = clamp(blood * mix(1.0, mix(0.55, 1.25, id), hair), 0.0, 1.0);
		stain(col, rough, blood, fresh, n_mid);
		gloss = mix(gloss, 1.0, blood);
		col = mix(col, mud * mix(0.6, 1.2, n_mid), dirt * 0.9);
		rough = mix(rough, 0.85, dirt * 0.9);
		col *= mix(1.0, 0.78, hair * s0);
	} else if (kind == MUCOSA || kind == TONGUE) {
		float blot = texture(grain, UV * 1.3 + 0.6).r;
		col = mix(skin_dark * 0.7, gum, smoothstep(0.38, 0.58, tone + (blot - 0.5) * 0.9));
		float bump0 = texture(strands, UV * (kind == TONGUE ? 2.6 : 0.9)).r;
		float bx = texture(strands, UV * (kind == TONGUE ? 2.6 : 0.9) + vec2(0.006, 0.0)).r - bump0;
		float by = texture(strands, UV * (kind == TONGUE ? 2.6 : 0.9) + vec2(0.0, 0.006)).r - bump0;
		n = normalize(n - (t * bx + b * by) * (kind == TONGUE ? 2.2 : 1.2) * mix(0.35, 1.0, body_scale));
		col *= mix(0.72, 1.15, n_mid);
		rough = mix(0.14, 0.34, blot);
		spec = 0.6;
		bleed = vec3(0.30, 0.05, 0.04);
		stain(col, rough, blood * 0.8, 0.9, n_mid);
		col = mix(col, mud * mix(0.35, 0.9, n_mid), dirt * 0.8);
		rough = mix(rough, 0.7, dirt * 0.8);
	} else if (kind == TOOTH) {
		float crack = smoothstep(0.80, 0.95, texture(strands, UV * vec2(0.35, 2.6)).r) * smoothstep(0.45, 0.7, n_big);
		float band = texture(grain, UV * vec2(1.2, 5.0)).r;
		col = mix(tooth_root, ivory, smoothstep(0.02, 0.62, tone + (n_mid - 0.5) * 0.35));
		col *= mix(0.78, 1.10, band);
		col = mix(col, tooth_root * 0.35, crack * 0.7);
		rough = mix(0.22, 0.48, band);
		spec = 0.55;
		bleed = vec3(0.16, 0.10, 0.05);
		stain(col, rough, blood, 0.6, n_mid);
	} else if (kind == CLAW) {
		float band = texture(strands, UV * vec2(0.3, 2.0)).r;
		col = mix(claw_color * 0.5, claw_color * 1.9, smoothstep(0.25, 1.0, tone)) * mix(1.15, 0.7, band);
		rough = mix(0.28, 0.50, band);
		spec = 0.5;
		stain(col, rough, blood, 0.5, n_mid);
		col = mix(col, mud * 0.7, dirt * 0.8);
		rough = mix(rough, 0.85, dirt * 0.9 * (1.0 - body_scale));
	} else if (kind == EYE) {
		// UV: place on the ball seen from the front, 1 = its outline
		vec2 q = UV - vec2(dot(v, t), dot(v, b)) * 0.16;
		float r = length(q) / iris_size;
		float a = atan(q.y, q.x);
		float rays = texture(grain, vec2(a * 0.9549, r * 0.35)).r;
		float slit = abs(q.x) / max(pupil_width * sqrt(max(1.0 - q.y * q.y * 3.4, 0.0)), 0.001);
		vec3 iris = mix(iris_a, iris_b, smoothstep(0.18, 0.66, r + (rays - 0.5) * 0.30));
		iris *= mix(0.55, 1.35, rays);
		iris = mix(iris * 0.10, iris, 1.0 - smoothstep(0.54, 0.68, r));
		float pupil = 1.0 - smoothstep(0.85, 1.15, slit);
		vec3 sees = mix(iris, vec3(0.004), pupil);
		// clouded lens: the old iris and slit still show faintly through the milk
		vec3 blind = blind_color * mix(0.70, 1.15, rays);
		blind = mix(blind, blind * vec3(0.42, 0.50, 0.60), smoothstep(0.34, 0.60, r + (rays - 0.5) * 0.25));
		blind = mix(blind, blind * 0.62, pupil * 0.7);
		float rim = smoothstep(0.66, 0.80, r);
		col = mix(mix(sees, blind, step(0.5, tone)), sclera * mix(0.7, 1.3, rays), rim);
		EMISSION = iris_a * (1.0 - step(0.5, tone)) * (1.0 - pupil) * (1.0 - rim) * 0.10
				+ tell_color.rgb * tell_color.a * (1.0 - step(0.5, tone)) * (1.0 - rim) * (2.5 + 5.0 * pupil);
		rough = 0.05;
		spec = 0.7;
	} else { // saliva
		col = vec3(0.50, 0.45, 0.42);
		rough = 0.06;
		spec = 0.8;
		ao = 1.0;
		if (tone > 0.75) {       // froth
			float bubble = texture(strands, UV * 0.8).r;
			col = mix(vec3(0.66, 0.63, 0.56), vec3(0.30, 0.22, 0.19), smoothstep(0.30, 0.85, bubble));
			rough = mix(0.18, 0.5, bubble);
			bleed = vec3(0.25);
		}
	}
#endif
	NORMAL = n;
	ALBEDO = col;
	ROUGHNESS = clamp(rough, 0.04, 1.0);
	SPECULAR = spec;
	METALLIC = 0.0;
	AO = mix(1.0, ao, 0.90);
	AO_LIGHT_AFFECT = 0.45;
}

void light() {
	vec3 n = normalize(NORMAL);
	vec3 l = normalize(LIGHT);
	vec3 v = normalize(VIEW);
	vec3 hv = normalize(l + v);
	vec3 power = LIGHT_COLOR * ATTENUATION / PI;
	float nl = dot(n, l);
	float lit = max(nl, 0.0);
	float nv = max(dot(n, v), 0.001);
	// skin and flesh let red light through where the shade begins
	vec3 soft = vec3(lit) + bleed * (smoothstep(-0.45, 0.35, nl) * (1.0 - lit));
	// hair: light reaches around the body, and through the tips against the light
	float around = clamp((nl + 0.32) / 1.32, 0.0, 1.0);
	float through = pow(clamp(dot(v, -l), 0.0, 1.0), 3.0) * (1.0 - nv) * 2.2;
	vec3 hair = vec3(around * around * 1.05 + through);
	DIFFUSE_LIGHT += power * mix(soft, hair, is_hair);
	// wet and hard surfaces
	float a = max(ROUGHNESS * ROUGHNESS, 0.002);
	float nh = max(dot(n, hv), 0.0);
	float f0 = 0.08 * SPECULAR_AMOUNT;
	float k = a * 0.5;
	float vis = 0.25 / ((lit * (1.0 - k) + k) * (nv * (1.0 - k) + k));
	float fres = 0.04 + 0.96 * pow(1.0 - max(dot(l, hv), 0.0), 5.0);
	float s_skin = ggx(nh, a) * vis * fres * lit * PI * gloss;
	// two highlights along the strand (Kajiya and Kay): a white one near the root side, a coloured one towards the tip
	vec3 t1 = normalize(fiber + n * (0.10 + (hair_rnd - 0.5) * 0.45));
	vec3 t2 = normalize(fiber + n * (-0.18 + (hair_rnd - 0.5) * 0.45));
	float h1 = dot(t1, hv);
	float h2 = dot(t2, hv);
	float s1 = pow(max(1.0 - h1 * h1, 0.0), 60.0);
	float s2 = pow(max(1.0 - h2 * h2, 0.0), 14.0);
	float gate = smoothstep(-0.10, 0.40, nl);
	vec3 s_hair = (vec3(0.018 * s1) + ALBEDO * 0.60 * s2) * gate * gloss;
	SPECULAR_LIGHT += power * mix(vec3(s_skin), s_hair, is_hair);
}
