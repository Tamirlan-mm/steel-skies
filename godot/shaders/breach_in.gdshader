shader_type spatial;
// The bore and the scab torn off the inner face, as seen from the inside: lit by the lamps
// and by the daylight that comes in through the hole itself.
render_mode cull_disabled, unshaded;
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 lamps = vec3(0.0);
uniform vec3 sky : source_color = vec3(0.62, 0.70, 0.80);
uniform float day = 1.0;
varying vec3 own;
varying vec3 world_n;
void vertex() {
	own = VERTEX;
	world_n = normalize(mat3(MODEL_MATRIX) * NORMAL);
}
void fragment() {
	vec4 a = texture(grain, own.xy * 9.0 + own.zz * 5.0), b = texture(grain, own.yz * 31.0 + own.xx * 13.0);
	float n = a.g * 0.6 + b.r * 0.4;
	// COLOR.r: how far in along the bore, 0 at the outer end; COLOR.g: 1 where the scab broke away
	vec3 torn = mix(vec3(0.17, 0.155, 0.14), vec3(0.62, 0.595, 0.555), smoothstep(0.28, 0.66, n));
	vec3 bore = mix(vec3(0.045, 0.043, 0.047), vec3(0.17, 0.16, 0.16), smoothstep(0.35, 0.75, texture(grain, vec2(atan(own.y, own.x) * 3.0, own.z * 2.0)).g));
	vec3 c = mix(bore, torn, COLOR.g);
	vec3 bump = normalize(world_n + (vec3(a.r, b.g, a.b) - 0.5) * 0.9);
	float up = 0.55 + 0.45 * bump.y;
	vec3 h = normalize(vec3(0.0, 1.0, 0.0) + (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 e = lamps * (0.85 * up + 0.9 * pow(max(dot(bump, h), 0.0), 18.0) * COLOR.g);
	float s = COLOR.r;
	e += sky * day * 1.5 / (1.0 + 9.0 * s * s) * mix(1.0, 0.35, COLOR.g);
	ALBEDO = c * e;
}
