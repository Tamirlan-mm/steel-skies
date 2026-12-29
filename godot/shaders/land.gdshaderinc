// What grows where: the same answer for the ground, the grass, the crops and the dust.
// ground_a: bare, wet, distance to the nearest way / 16 m, wood. ground_b (never blended): kind * 12,
// distance to the field's edge / 10 m, direction of the rows / pi, the field's own number.
// Kinds: 0 pasture, 1 rye, 2 oats and barley, 3 stubble, 4 plough and fallow, 5 flax, 6 potatoes,
// 7 clover, 8 hay standing, 9 hay cut, 10 garden beds, 11 orchard, 12 sedge, 13 yard, 14 wood,
// 17 highway, 18 road, 19 field track.
global uniform sampler2D land_height : filter_linear, repeat_disable;
global uniform sampler2D land_a : filter_linear, repeat_disable;
global uniform sampler2D land_b : filter_nearest, repeat_disable;
global uniform sampler2D land_trail : filter_linear, repeat_disable;
global uniform vec4 land_frame;      // half the map's side, 1 / side, 1 / (side + 1), -
global uniform vec4 land_window;     // what the picture of the tracks shows: its middle x, z, half its side, 1 / side

vec2 land_uv(vec2 p) { return (p + land_frame.x) * land_frame.y; }
float land_y(vec2 p) { return textureLod(land_height, (p + land_frame.x + 0.5) * land_frame.z, 0.0).r; }
vec3 land_normal(vec2 p, float e) {
	return normalize(vec3(land_y(p - vec2(e, 0)) - land_y(p + vec2(e, 0)), 2.0 * e, land_y(p - vec2(0, e)) - land_y(p + vec2(0, e))));
}
vec2 land_worn(vec2 p) {
	vec2 u = (p - land_window.xy) * land_window.w + 0.5;
	return any(greaterThan(abs(u - 0.5), vec2(0.499))) ? vec2(0.0) : textureLod(land_trail, u, 0.0).rg;
}
int land_kind(float r) { return int(r * 21.25 + 0.5); }
float hash21(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vnoise(vec2 x) {
	vec2 i = floor(x), f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash21(i), hash21(i + vec2(1, 0)), f.x), mix(hash21(i + vec2(0, 1)), hash21(i + vec2(1, 1)), f.x), f.y);
}
// how high it stands, m
float crop_tall(int k) {
	const float T[20] = float[20](0.22, 1.42, 0.82, 0.13, 0.10, 0.62, 0.48, 0.30, 0.58, 0.09, 0.34, 0.30, 0.85, 0.10, 0.18, 0.0, 0.0, 0.0, 0.0, 0.06);
	return T[clamp(k, 0, 19)];
}
// the colour of a field seen from the side, linear
vec3 crop_colour(int k) {
	const vec3 C[20] = vec3[20](vec3(0.080, 0.112, 0.030), vec3(0.268, 0.200, 0.076), vec3(0.172, 0.178, 0.062), vec3(0.262, 0.194, 0.090), vec3(0.128, 0.086, 0.054),
		vec3(0.125, 0.165, 0.058), vec3(0.046, 0.078, 0.022), vec3(0.070, 0.118, 0.032), vec3(0.150, 0.150, 0.056), vec3(0.150, 0.160, 0.056),
		vec3(0.060, 0.092, 0.028), vec3(0.076, 0.110, 0.030), vec3(0.108, 0.132, 0.046), vec3(0.150, 0.125, 0.068), vec3(0.045, 0.052, 0.020),
		vec3(0.1), vec3(0.1), vec3(0.300, 0.270, 0.225), vec3(0.255, 0.205, 0.145), vec3(0.200, 0.158, 0.100));
	return C[clamp(k, 0, 19)];
}
// no two fields of a kind are alike: greener or riper, thin here and thick there
vec3 crop_tint(int k, vec2 p, float own) {
	float a = vnoise(p * 0.021), b = vnoise(p * 0.11 + 7.0), c = vnoise(p * 0.55 + 3.0);
	if (k == 1 || k == 2) return mix(vec3(0.80, 1.02, 0.80), vec3(1.14, 1.02, 0.94), clamp(own * 0.7 + a * 0.5 - 0.1, 0.0, 1.0)) * (0.9 + 0.2 * b);
	vec3 t = mix(vec3(0.80, 0.95, 0.85), vec3(1.25, 1.04, 0.95), a * 0.6 + b * 0.4);
	return t * (0.82 + 0.36 * c) * mix(0.86, 1.14, own);
}
