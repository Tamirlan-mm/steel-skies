shader_type spatial;
// Poured concrete: slabs with joints, years of oil and rubber, a worn yellow line round the
// stand. Everything from the place on the floor, so no picture has to be loaded.
render_mode diffuse_burley, specular_schlick_ggx;
uniform float inside = 1.0;
varying vec3 at;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float many(vec2 p) {
	float s = 0.0, a = 0.5;
	for (int i = 0; i < 5; i++) { s += a * noise(p); p = mat2(vec2(1.6, 1.2), vec2(-1.2, 1.6)) * p + 7.3; a *= 0.5; }
	return s;
}
void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec2 p = at.xz;
	float px = max(length(dFdx(p)), length(dFdy(p)));
	float broad = many(p * 0.35), fine = mix(many(p * 9.0), 0.47, smoothstep(0.01, 0.08, px)), grit = mix(noise(p * 240.0), 0.5, smoothstep(0.001, 0.004, px));
	vec2 slab = floor(p / 4.5);
	vec3 c = vec3(0.215, 0.203, 0.183) * (0.55 + 0.75 * broad) * (0.86 + 0.28 * fine) * (0.93 + 0.14 * grit) * (0.94 + 0.12 * hash(slab));
	float rough = 0.66 + 0.3 * fine - 0.42 * smoothstep(0.35, 0.65, broad);
	// the joints, filled with dirt, their edges chipped
	vec2 j = abs(fract(p / 4.5 + 0.5) - 0.5) * 4.5;
	float w = 0.006 + 0.010 * smoothstep(0.55, 0.8, noise(p * 6.0));
	float gap = 1.0 - smoothstep(w, w + max(0.004, px), min(j.x, j.y));
	c *= 1.0 - 0.72 * gap;
	// oil that dripped and was walked about
	float under = exp(-dot(p * vec2(0.55, 0.28), p * vec2(0.55, 0.28)));
	float oil = smoothstep(0.56, 0.74, many(p * 0.9 + 3.1) + under * 0.16 - 0.03) * inside;
	c = mix(c, c * vec3(0.30, 0.27, 0.23), oil * 0.8);
	rough = mix(rough, 0.24 + 0.2 * fine, oil * 0.85);
	// the way the tracks come in from the gates
	float lane = exp(-(abs(p.x) - 1.42) * (abs(p.x) - 1.42) / 0.1156) * smoothstep(-3.4, 3.0, p.y);
	float bite = step(0.45, fract(p.y / 0.13)) * (1.0 - smoothstep(0.02, 0.06, px)) + 0.55 * smoothstep(0.02, 0.06, px);
	c *= 1.0 - lane * (0.16 + 0.22 * bite) * (0.55 + 0.6 * broad);
	// the line round the stand
	vec2 q = abs(p - vec2(0.0, 0.55)) - vec2(3.0, 5.6);
	float rim = max(q.x, q.y);
	float line = (1.0 - smoothstep(0.05, 0.05 + max(0.004, px), abs(rim))) * inside;
	float worn = smoothstep(0.30, 0.52, many(p * 5.0) + 0.10 * grit - lane * 0.35);
	c = mix(c, vec3(0.55, 0.38, 0.045) * (0.7 + 0.5 * fine), line * worn * 0.85);
	rough = mix(rough, 0.6, line * worn * 0.6);
	if (inside < 0.5) { c = mix(c, vec3(0.17, 0.18, 0.09), smoothstep(0.62, 0.72, many(p * 0.7 + 9.0))); rough = 0.95; }
	ALBEDO = c;
	ROUGHNESS = clamp(rough, 0.18, 1.0);
	SPECULAR = 0.45;
	float e = 0.02;
	float h0 = many(p * 9.0), hx = many((p + vec2(e, 0)) * 9.0), hy = many((p + vec2(0, e)) * 9.0);
	vec3 n = normalize(vec3((h0 - hx) * 0.09 / e * 0.35, 1.0, (h0 - hy) * 0.09 / e * 0.35));
	n = normalize(mix(vec3(0, 1, 0), n, 1.0 - smoothstep(0.01, 0.06, px)));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
