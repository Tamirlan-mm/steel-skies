shader_type spatial;
// Thick armoured glass before a slit: green in the depth, chipped and clouded at the rim. Struck, it breaks
// as laminated glass does: long rays from the blow, short arcs between them, white meal where it was hit,
// and the plies behind cracked along with the first, so that every ray is seen to go down into the block.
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
// a fan of rays: x how white the line is here, y which piece this is, z how far in mm to the next ray
vec3 rays(vec2 d, float many, float salt, float from, float px) {
	float r = length(d);
	float a = atan(d.y, d.x) / 6.28318 + 0.5;
	// they run nearly straight, with a kink now and then
	a += (3.4 * (noise(d * 0.035 + salt) - 0.5) + 0.7 * (noise(d * 0.16 + salt * 3.0) - 0.5) + 0.16 * (noise(d * 0.9) - 0.5)) / (6.28318 * max(r, 7.0));
	a = fract(a);
	float k = floor(a * many), f = fract(a * many), line = 0.0, gap = 1e3;
	for (int j = 0; j <= 1; j++) {
		float n = mod(k + float(j), many);
		float at = float(j) + 0.56 * (hash(vec2(n, salt)) - 0.5);
		float off = abs(f - at) / many * 6.28318 * r;
		float reach = from + (22.0 + 150.0 * pow(hash(vec2(n, salt + 5.0)), 1.6)) * (0.6 + 0.4 * crazed);
		float wide = mix(0.55, 0.10, clamp(r / reach, 0.0, 1.0)) * (0.5 + hash(vec2(n, salt + 9.0)));
		float here = (1.0 - smoothstep(wide * 0.5, wide * 0.5 + px, off)) * min(1.0, (wide + 0.12) / px);
		line = max(line, here * (1.0 - smoothstep(reach * 0.75, reach, r)) * smoothstep(from, from + 3.0, r));
		gap = min(gap, off);
	}
	float at0 = 0.56 * (hash(vec2(k, salt)) - 0.5), at1 = 1.0 + 0.56 * (hash(vec2(mod(k + 1.0, many), salt)) - 0.5);
	return vec3(line, k + (f < at0 ? -1.0 : f > at1 ? 1.0 : 0.0), gap);
}
float breaks(vec2 d, float px, float salt, out float piece) {
	float many = crazed > 1.5 ? 15.0 : 8.0, r = length(d);
	vec3 a = rays(d, many, 1.0 + salt, 0.0, px);
	vec3 b = rays(d, many * 2.0 + 1.0, 4.0 + salt, 9.0, px);
	piece = a.y;
	// arcs from ray to ray, each piece at its own distance from the blow
	float arc = 0.0;
	for (int j = 0; j < (crazed > 1.5 ? 4 : 2); j++) {
		float own = hash(vec2(a.y, 11.0 + float(j) + salt));
		float at = (5.0 + 13.0 * float(j)) * (0.7 + 0.7 * own) + 0.8 * noise(d * 0.35);
		float there = step(float(j) * 0.17, hash(vec2(a.y, 21.0 + float(j) + salt)) * 0.95);
		arc = max(arc, there * (1.0 - smoothstep(0.10, 0.10 + px, abs(r - at))) * min(1.0, 0.3 / px));
	}
	return max(max(a.x, b.x * 0.65), arc * 0.75);
}
void fragment() {
	vec2 m = (UV - 0.5) * size * 1000.0;
	vec2 e = size * 500.0 - abs(m);
	float rim = min(e.x, e.y);
	float cloud = noise(m * 0.55) * 0.6 + noise(m * 1.9) * 0.4;
	float a = 0.10 + 0.80 * smoothstep(3.2, 0.0, rim - cloud * 2.4) + 0.05 * noise(m * 0.08);
	vec3 white = vec3(0.0);
	if (crazed > 0.5) {
		vec2 blow = (vec2(hash(vec2(3.0, 1.0)), hash(vec2(5.0, 2.0))) - 0.5) * size * 1000.0 * vec2(0.55, 0.5);
		vec2 d = m - blow;
		float r = length(d), px = max(length(dFdx(m)), length(dFdy(m))) * 0.75, piece, other;
		vec2 slant = vec2(dot(VIEW, TANGENT), -dot(VIEW, BINORMAL)) / max(0.25, abs(dot(VIEW, NORMAL)));
		float line = breaks(d, px, 0.0, piece);
		// the same rays in the plies behind, a little off and dimmer: the crack has depth
		float deep = 0.0;
		for (int j = 1; j <= 4; j++) deep = max(deep, breaks(d - slant * float(j) * 3.2 + vec2(0.25, 0.4) * float(j), px * 1.5, 0.0, other) * (0.50 - 0.09 * float(j)));
		// where it was struck there is meal instead of glass, and round it the plies have let go of each other
		float hole = crazed > 1.5 ? 11.0 : 4.0;
		float meal = smoothstep(hole * 1.5, hole * 0.4, r + 5.0 * (noise(d * 0.45) - 0.5)) * (0.55 + 0.45 * noise(d * 2.6));
		float loose = smoothstep(hole * 5.5, hole, r + 22.0 * (noise(d * 0.09 + 3.0) - 0.5)) * (0.35 + 0.65 * hash(vec2(piece, 31.0)));
		// no two pieces lie in one plane any more: each takes the light its own way
		float turn = hash(vec2(piece, 41.0)) * smoothstep(120.0, 10.0, r);
		float lit = clamp(max(line, deep) * (0.75 + 0.5 * noise(d * 0.8)) + meal, 0.0, 1.0);
		white = vec3(0.60, 0.66, 0.63) * lit + vec3(0.30, 0.34, 0.32) * loose * 0.45 * crazed + vec3(0.10) * turn;
		a = max(a, clamp(lit * 0.92 + loose * 0.28 * crazed + turn * 0.10, 0.0, 0.97));
	}
	ALBEDO = white + mix(vec3(0.10, 0.15, 0.11), vec3(0.20, 0.17, 0.07), smoothstep(5.0, 0.0, rim)) * 0.55;
	ALPHA = a;
}
