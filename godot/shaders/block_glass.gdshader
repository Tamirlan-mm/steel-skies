shader_type spatial;
// Thick armoured glass before a slit: green in the depth, chipped and clouded at the rim.
render_mode unshaded, cull_disabled, depth_draw_never;
uniform vec2 size = vec2(0.2, 0.05);
uniform float seed = 0.0;
float hash(vec2 p) { p = fract(p * vec2(0.1031, 0.1030) + seed); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x * 43.7); }
float noise(vec2 x) {
	vec2 i = floor(x), f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void fragment() {
	vec2 m = (UV - 0.5) * size * 1000.0;
	vec2 e = size * 500.0 - abs(m);
	float rim = min(e.x, e.y);
	float cloud = noise(m * 0.55) * 0.6 + noise(m * 1.9) * 0.4;
	float a = 0.10 + 0.80 * smoothstep(3.2, 0.0, rim - cloud * 2.4) + 0.05 * noise(m * 0.08);
	ALBEDO = mix(vec3(0.10, 0.15, 0.11), vec3(0.20, 0.17, 0.07), smoothstep(5.0, 0.0, rim)) * 0.55;
	ALPHA = a;
}
