// Fresh broken wood: pale fibres. fibre: across them and along them, m.
float hash(float n) { return fract(sin(n * 91.3458) * 47453.5453); }

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float n = i.x + i.y * 57.0;
	return mix(mix(hash(n), hash(n + 1.0), f.x), mix(hash(n + 57.0), hash(n + 58.0), f.x), f.y);
}

vec3 fresh(vec2 fibre) {
	float a = noise(vec2(fibre.x * 170.0, fibre.y * 5.0));
	float b = noise(vec2(fibre.x * 560.0, fibre.y * 14.0));
	vec3 c = mix(vec3(0.34, 0.20, 0.095), vec3(0.72, 0.52, 0.30), smoothstep(0.15, 0.85, a * 0.7 + b * 0.45));
	return c * (0.72 + 0.4 * b);
}
