shader_type spatial;
// Oiled silk in the wings of the wasp drone: thin, amber, darker along the wires, a faint oil film at flat angles.
// Needs the vertex data of the builder: COLOR.r = occlusion (dirt beside the wires), COLOR.a = value per piece, UV in metres.
// No instance uniforms here: the mesh shares its slots with mech_part.gdshader.
render_mode blend_mix, cull_disabled, depth_draw_never, diffuse_burley, specular_schlick_ggx;

uniform vec3 silk : source_color = vec3(0.50, 0.33, 0.16);
uniform vec3 oil : source_color = vec3(0.10, 0.06, 0.03);
uniform float opacity : hint_range(0.0, 1.0) = 0.40;
uniform float film : hint_range(0.0, 1.0) = 0.35;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	float facing = clamp(abs(dot(normalize(NORMAL), normalize(VIEW))), 0.0, 1.0);
	float blot = noise(UV * 17.0) * 0.65 + noise(UV * 46.0) * 0.35;
	float stain = smoothstep(0.52, 0.80, blot);
	float wires = 1.0 - smoothstep(0.25, 0.85, COLOR.r);
	// thickness of the oil film in wave lengths, longer way at flat angles
	float way = (0.9 + 1.3 * blot) * (1.0 + 1.2 * (1.0 - facing));
	vec3 rainbow = 0.5 + 0.5 * cos(6.2832 * way * vec3(1.00, 1.22, 1.48));
	ALBEDO = mix(mix(silk, silk * rainbow * 1.9, film), oil, clamp(stain * 0.55 + wires * 0.5, 0.0, 0.85));
	ALPHA = clamp(mix(opacity, 0.92, pow(1.0 - facing, 3.0)) + stain * 0.25 + wires * 0.22, 0.0, 0.95);
	ROUGHNESS = 0.24 + 0.30 * stain;
	SPECULAR = 0.6;
	BACKLIGHT = silk * (0.75 - 0.5 * stain);
}
