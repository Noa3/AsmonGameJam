shader_type sky;
// Storm sky of Mission 3. The clouds come from the panorama that StormSky.gd marches once at the start
// (storm_panorama.gdshader), so the sky costs two texture reads per pixel and brass mirrors the same storm.
uniform sampler2D panorama : filter_linear, repeat_enable;     // rgb radiance, a = clear sky
uniform sampler2D bolts : filter_linear, repeat_enable;        // answer to lightning in three cells
uniform vec3 sun_dir = vec3(0.8695, 0.4695, -0.1533);
uniform float energy = 1.0;
uniform vec3 flash = vec3(0.0);                                // strength per cell: front, dark side, sun side
uniform vec3 flash_color = vec3(0.70, 0.80, 1.0);
uniform vec3 sea_color = vec3(0.25, 0.265, 0.315);               // mean colour of the cloud sea, straight down

void sky() {
	vec3 d = normalize(EYEDIR);
	float el = asin(clamp(d.y, -1.0, 1.0));
	float e = asinh(el / 1.5707963 * 6.0502045) / 2.5;
	vec2 uv = vec2(atan(d.x, -d.z) / 6.2831853 + 0.5, clamp((1.0 - e) / 1.25, 0.001, 0.999));
	vec4 c = textureLod(panorama, uv, 0.0);
	vec3 col = mix(c.rgb, sea_color, smoothstep(-0.13, -0.45, d.y));
	float s = max(dot(d, sun_dir), 0.0);
	if (!AT_CUBEMAP_PASS) {                                   // the disc would bleach ambient light; metal gets it from the sun light
		col += vec3(1.0, 0.88, 0.70) * (26.0 * smoothstep(0.99988, 0.99996, s) + 0.9 * pow(s, 900.0)) * c.a;
	}
	vec3 b = textureLod(bolts, uv, 0.0).rgb;
	col += flash_color * (dot(b, flash) * 7.0 + dot(flash, vec3(0.07)) * (1.0 - c.a));
	COLOR = col * energy;
}
