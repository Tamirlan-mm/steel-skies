// What grows where: the same answer for the ground, the grass and the dust.
// ground_a: bare, rock, road distance / 16 m, wood. ground_b: crop, distance to the
// field's edge / 10 m, direction of the rows / pi, the field's own number.
global uniform sampler2D land_height : filter_linear, repeat_disable;
global uniform sampler2D land_a : filter_linear, repeat_disable;
global uniform sampler2D land_b : filter_nearest, repeat_disable;
global uniform sampler2D land_trail : filter_linear, repeat_disable;

const float HALF_MAP = 512.0;

vec2 land_uv(vec2 p) { return (p + HALF_MAP) / 1024.0; }
float land_y(vec2 p) { return textureLod(land_height, (p + HALF_MAP + 0.5) / 1025.0, 0.0).r; }
vec3 land_normal(vec2 p, float e) {
	return normalize(vec3(land_y(p - vec2(e, 0)) - land_y(p + vec2(e, 0)), 2.0 * e, land_y(p - vec2(0, e)) - land_y(p + vec2(0, e))));
}
float hash21(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vnoise(vec2 x) {
	vec2 i = floor(x), f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash21(i), hash21(i + vec2(1, 0)), f.x), mix(hash21(i + vec2(0, 1)), hash21(i + vec2(1, 1)), f.x), f.y);
}
// colours of the crops, linear: pasture, wheat, stubble, plough, hay, orchard
vec3 crop_colour(int k) {
	if (k == 1) return vec3(0.43, 0.285, 0.095);
	if (k == 2) return vec3(0.36, 0.25, 0.115);
	if (k == 3) return vec3(0.105, 0.066, 0.040);
	if (k == 4) return vec3(0.155, 0.150, 0.050);
	if (k == 5) return vec3(0.072, 0.105, 0.028);
	return vec3(0.080, 0.112, 0.030);
}
vec3 pasture_tint(vec2 p, float own) {
	float a = vnoise(p * 0.021), b = vnoise(p * 0.11 + 7.0), c = vnoise(p * 0.55 + 3.0);
	vec3 t = mix(vec3(0.80, 0.95, 0.85), vec3(1.25, 1.04, 0.95), a * 0.6 + b * 0.4);
	return t * (0.82 + 0.36 * c) * mix(0.86, 1.14, own);
}
