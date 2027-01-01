// Colours of the anime characters are authored as they shall look on the screen. The scene goes through a filmic
// curve (AgX) that bends them: red turns to orange, skin to grey. This is the way back through that curve.
//   display colour (linear) -> scene colour that shows it at exposure 1
const mat3 AGX_OUT_INV = mat3(vec3(0.57087, 0.13064, 0.08908), vec3(0.37761, 0.84293, 0.18741), vec3(0.05160, 0.02642, 0.72346));
const mat3 AGX_IN_INV = mat3(vec3(2.11411, -0.37052, -0.16595), vec3(-1.02722, 1.55299, -0.25476), vec3(-0.08706, -0.18243, 1.42078));
const float AGX_CURVE[17] = {0.0000, 0.2481, 0.3693, 0.4312, 0.4769, 0.5152, 0.5494, 0.5811, 0.6116, 0.6416, 0.6718, 0.7033, 0.7372, 0.7756, 0.8237, 0.8989, 0.9999};

vec3 before_filmic(vec3 display) {
	vec3 c = pow(clamp(AGX_OUT_INV * display, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.4)) * 16.0;
	vec3 k;
	for (int i = 0; i < 3; i++) {
		int a = min(int(c[i]), 15);
		k[i] = mix(AGX_CURVE[a], AGX_CURVE[a + 1], c[i] - float(a));
	}
	return max(AGX_IN_INV * exp2(k * 16.5 - 12.47393), vec3(0.0));
}

/// amount 0 = plain colour, 1 = the full way back. Bright colours stay below `top`, so that they do not bloom.
vec3 scene_color(vec3 srgb, float amount, float top) {
	vec3 display = pow(max(srgb, vec3(0.0)), vec3(2.2));
	vec3 c = mix(display, before_filmic(display * 0.94), amount);
	float m = max(c.r, max(c.g, c.b));
	float soft = m > top * 0.5 ? top * 0.5 + top * 0.5 * (1.0 - exp(-(m - top * 0.5) / (top * 0.5))) : m;
	return c * soft / max(m, 1e-4);
}
