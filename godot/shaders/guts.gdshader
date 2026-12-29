shader_type spatial;
// What stands behind the armour, under lamps that go along with the eye. Colour in the
// vertices; their fourth number is how much light finds its way there.
render_mode unshaded, cull_back, shadows_disabled, fog_disabled;
uniform float hurt = 0.0;               // 0 whole .. 1 just struck
uniform vec3 hot : source_color = vec3(1.0, 0.16, 0.05);
uniform float gone = 0.0;               // dead or broken before this round came
uniform float glow = 0.0;
varying float open_;
vec3 real(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }
void fragment() {
	vec3 n = normalize(NORMAL), v = normalize(VIEW);
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	vec3 key = normalize(vec3(-0.45, 0.35, 0.75) + up * 0.6), back = normalize(vec3(0.7, 0.1, -0.55) + up * 0.3);
	// at the rim of a small face the smoothing of edges reads its colour beyond the face: below nought
	vec4 own = clamp(COLOR, 0.0, 1.0);
	vec3 c = real(own.rgb);
	float ao = own.a, k = max(dot(n, key), 0.0), b = max(dot(n, back), 0.0), f = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 3.0);
	float shine = pow(max(dot(n, normalize(key + v)), 0.0), 38.0) * (0.25 + 1.3 * dot(c, vec3(0.33)));
	vec3 lit = c * (mix(vec3(0.16, 0.17, 0.20), vec3(0.55, 0.60, 0.68), 0.5 + 0.5 * dot(n, up)) * ao * ao + vec3(1.75, 1.60, 1.38) * k * mix(0.45, 1.0, ao) + vec3(0.42, 0.62, 0.90) * b * ao)
		+ vec3(1.0, 0.95, 0.88) * shine * ao + vec3(0.30, 0.42, 0.55) * f * 0.28 * ao;
	lit = mix(lit, vec3(dot(lit, vec3(0.3, 0.6, 0.1))) * 0.35, gone);
	float l = dot(lit, vec3(0.3, 0.6, 0.1));
	lit = mix(lit, hot * (0.16 + 1.25 * l + 0.9 * f), hurt * 0.86);
	ALBEDO = lit + hot * glow * (0.5 + f) * 3.0;
}
