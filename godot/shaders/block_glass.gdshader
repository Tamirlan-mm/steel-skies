shader_type spatial;
// Thick armoured glass before a slit: green in the depth, chipped and clouded at the rim.
render_mode unshaded, cull_disabled, depth_draw_never;
uniform vec2 size = vec2(0.2, 0.05);
uniform float seed = 0.0;
uniform float crazed = 0.0;       // 1: struck close by, 2: something flew through it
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
	vec3 white = vec3(0.0);
	if (crazed > 0.5) {
		// cells that no longer lie in one plane, white where the cracks run: one sees light through it and little else
		vec2 p = m / (crazed > 1.5 ? 5.0 : 11.0) + seed * 40.0, i = floor(p);
		float a1 = 9.0, a2 = 9.0; vec2 id = i;
		for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
			vec2 c = i + vec2(float(x), float(y));
			float d = length(c + vec2(hash(c), hash(c + 7.7)) - p);
			if (d < a1) { a2 = a1; a1 = d; id = c; } else a2 = min(a2, d);
		}
		float line = 1.0 - smoothstep(0.02, 0.10, a2 - a1);
		float fog_ = hash(id + 3.1);
		white = vec3(0.50, 0.56, 0.52) * (line * 0.9 + 0.5 * fog_ * (crazed - 0.4));
		a = max(a, clamp(line * 0.85 + (crazed > 1.5 ? 0.62 + 0.3 * fog_ : 0.45 * fog_), 0.0, 0.96));
	}
	ALBEDO = white + mix(vec3(0.10, 0.15, 0.11), vec3(0.20, 0.17, 0.07), smoothstep(5.0, 0.0, rim)) * 0.55;
	ALPHA = a;
}
