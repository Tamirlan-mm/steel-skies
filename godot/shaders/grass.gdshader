shader_type spatial;
// Tufts on a carpet of tiles that follows the eye; the vertex stage sets each on the
// ground, and lets the field decide what it is.
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;
#include "res://shaders/land.gdshaderinc"
#include "res://shaders/tanks.gdshaderinc"
uniform float reach = 27.0;
uniform float fade_in = 0.0;
uniform float broad = 1.0;
global uniform vec4 land_eye;
global uniform vec4 land_blast;      // where a gun has struck the ground with its breath: x, reach, z, seconds ago
varying vec3 shade;
varying float up;

void vertex() {
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec2 cell = root.xz;
	float r1 = hash21(cell * 3.17), r2 = hash21(cell * 5.71 + 11.0), r3 = hash21(cell * 2.33 + 29.0);
	vec2 p = root.xz;
	vec2 uv = land_uv(p);
	vec4 a = textureLod(land_a, uv, 0.0);
	vec4 b = textureLod(land_b, uv, 0.0);
	vec4 t = textureLod(land_trail, uv, 0.0);
	int crop = int(b.r * 255.0 / 40.0 + 0.5);
	float tall = 0.20 + 0.20 * vnoise(p * 0.13) + 0.12 * r1;
	vec3 c = crop_colour(0) * pasture_tint(p, b.a) * 1.35;
	float keep = 1.0;
	bool inside = b.g > 0.07;
	float stiff = 0.0;
	if (inside && crop == 1) { tall = 0.72 + 0.12 * r1; c = crop_colour(1) * mix(0.85, 1.15, b.a) * 1.15; stiff = 0.8; }
	else if (inside && crop == 2) { tall = 0.13 + 0.05 * r1; c = crop_colour(2) * mix(0.85, 1.15, b.a) * 1.1; stiff = 1.0; }
	else if (inside && crop == 3) { tall = 0.10; keep = step(0.94, r2); }
	else if (inside && crop == 4) { tall = 0.34 + 0.2 * r1; c = mix(c, vec3(0.30, 0.24, 0.10), 0.35 + 0.4 * r2); }
	else if (!inside) { tall *= 1.5; c = mix(c, vec3(0.24, 0.20, 0.085), 0.4 * r3); }
	float road = a.b * 16.0;
	keep *= smoothstep(2.9, 4.6, road + (r2 - 0.5) * 1.4) + step(road, 0.42) * step(0.7, r2);
	if (road < 2.9) tall *= 0.35;
	keep *= 1.0 - smoothstep(0.2, 0.6, a.r + (r3 - 0.5) * 0.3);
	keep *= 1.0 - smoothstep(0.3, 0.6, a.g);
	if (a.a > 0.4) { keep *= step(0.72, r2); tall *= 0.8; c *= 0.7; }
	keep *= 1.0 - smoothstep(0.35, 0.8, t.g);
	tall *= 1.0 - 0.82 * clamp(t.r * 1.4, 0.0, 1.0);
	float d = distance(land_eye.xz, p);
	float s = smoothstep(reach, reach * 0.72, d) * smoothstep(fade_in * 0.72, fade_in, d + 0.001);
	if (keep < r1 * 0.9 + 0.08 || abs(p.x) > 510.0 || abs(p.y) > 510.0) s = 0.0;
	float ang = r2 * 6.2832;
	vec2 v = mat2(vec2(cos(ang), sin(ang)), vec2(-sin(ang), cos(ang))) * VERTEX.xz;
	up = VERTEX.y;
	// the belly presses down what stands under it
	vec3 over = vec3(p.x, land_y(p) + 1.0, p.y);
	if (in_box(tank_hull_a, over, 1.0) || in_box(tank_hull_b, over, 1.0)) tall = min(tall, 0.32);
	float h = VERTEX.y * tall * s;
	vec2 wind = vec2(0.8, 0.45) * (sin(TIME * 1.7 + p.x * 0.35 + p.y * 0.22) * 0.5 + sin(TIME * 3.9 + p.x * 1.3 - p.y * 0.9) * 0.22 + 0.35);
	vec2 q = p + v * broad * mix(0.55, 1.0, tall) * step(0.001, s) + wind * up * up * tall * 0.28 * (1.0 - stiff * 0.7);
	// the blast lays the grass away from it; it springs back and swings once or twice
	vec2 from = p - land_blast.xz;
	float gone = land_blast.w - length(from) / 340.0;
	if (gone > 0.0 && gone < 2.5 && land_blast.y > 0.0) {
		float hit = exp(-length(from) / land_blast.y * 1.6) * (gone < 0.12 ? smoothstep(0.0, 0.03, gone) : exp(-(gone - 0.12) * 2.6) * cos((gone - 0.12) * 9.0));
		q += from / max(length(from), 0.3) * hit * up * tall * 0.95;
		h *= 1.0 - 0.75 * abs(hit) * up;
	}
	float y = land_y(q);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(q.x, y + h - 0.02, q.y, 1.0)).xyz;
	vec3 gn = land_normal(p, 1.5);
	NORMAL = normalize((inverse(MODEL_MATRIX) * vec4(normalize(gn + vec3(v.x, 0.0, v.y) * 1.2), 0.0)).xyz);
	shade = c * mix(0.80, 1.2, r3) * mix(vec3(1.0), vec3(1.18, 1.08, 0.9), up);
}

void fragment() {
	if (!FRONT_FACING) NORMAL = -NORMAL;
	ALBEDO = shade * mix(0.32, 1.12, up);
	ROUGHNESS = 0.72;
	SPECULAR = 0.25;
	BACKLIGHT = shade * 0.55 * up;
	AO = mix(0.35, 1.0, up);
}
