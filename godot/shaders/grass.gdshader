shader_type spatial;
// Tufts on a carpet of tiles that follows the eye; the vertex stage sets each on the
// ground, and lets the field decide what it is.
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;
#include "res://shaders/land.gdshaderinc"
#include "res://shaders/tanks.gdshaderinc"
uniform float reach = 27.0;
uniform float fade_in = 0.0;
uniform float broad = 1.0;
uniform int carpet = 0;              // which kinds of ground have a crop of their own (crop.gdshader): a bit to each
global uniform vec4 land_eye;
global uniform vec4 land_blast;      // where a gun has struck the ground with its breath: x, reach, z, seconds ago
varying vec3 shade;
varying vec3 stands;                 // in the world
varying float up;

void vertex() {
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec2 cell = root.xz;
	float r1 = hash21(cell * 3.17), r2 = hash21(cell * 5.71 + 11.0), r3 = hash21(cell * 2.33 + 29.0);
	vec2 p = root.xz;
	vec2 uv = land_uv(p);
	vec4 a = textureLod(land_a, uv, 0.0);
	vec4 b = textureLod(land_b, land_uv(p + (vec2(r2, r3) - 0.5) * 1.1), 0.0);
	vec2 t = land_worn(p);
	int crop = land_kind(b.r);
	bool other = ((carpet >> crop) & 1) == 1 && b.g > 0.07;      // there only a little grass between the stalks
	float tall = 0.16 + 0.16 * vnoise(p * 0.13) + 0.10 * r1;
	vec3 c = crop_colour(0) * crop_tint(0, p, b.a) * 1.35;
	float keep = 1.0;
	bool inside = b.g > 0.07;
	float stiff = 0.0;
	if (other) { keep = step(0.80, r2); tall *= 0.6; }
	else if (inside && crop != 0) {
		float full = crop_tall(crop);
		vec3 own = crop_colour(crop) * crop_tint(crop, p, b.a) * 1.2;
		if (crop == 1 || crop == 2) { tall = full * (0.88 + 0.2 * r1); c = own; stiff = crop == 1 ? 0.2 : 0.5; }
		else if (crop == 3) { tall = full * (0.8 + 0.4 * r1); c = own; stiff = 1.0; }
		else if (crop == 4) { tall = 0.08 + 0.1 * r1; keep = step(1.0 - 0.6 * smoothstep(0.5, 0.8, vnoise(p * 0.16) * 0.7 + b.a * 0.3), r2); }
		else if (crop == 5) { tall = full * (0.9 + 0.15 * r1); c = own; stiff = 0.4; }
		else if (crop == 6 || crop == 10) {
			float row_a = b.b * 3.14159, w = dot(p, vec2(-sin(row_a), cos(row_a))) * 6.2832 / (crop == 6 ? 0.66 : 1.25);
			tall = full * (0.7 + 0.4 * r1); c = own; keep = smoothstep(-0.35, 0.25, sin(w)); stiff = 0.9;
			if (crop == 10) { keep *= step(0.72, r3); tall *= 0.6; }          // the plants of the beds stand there themselves (view/weeds.gd)
		}
		else if (crop == 9) { tall = full * (0.7 + 0.6 * r1); c = own * 0.95; stiff = 0.8; }
		else if (crop == 13) { tall = 0.05 + 0.06 * r1; keep = 1.0 - smoothstep(0.44, 0.74, vnoise(p * 0.12) * 0.7 + vnoise(p * 0.6) * 0.3); tall = 0.06 + 0.12 * r1; }
		else if (crop == 7 || crop == 8 || crop == 12) { tall = full * (0.65 + 0.55 * r1); c = mix(own, own * vec3(1.25, 1.05, 0.9), r2 * 0.7); }
	}
	else if (!inside) { tall *= 1.6; c = mix(c, vec3(0.24, 0.20, 0.085), 0.4 * r3); }
	float road = a.b * 16.0;
	if (crop >= 17) {
		// the wheels leave the middle and the sides alone
		float wide = crop == 17 ? 3.2 : crop == 18 ? 2.1 : 1.3;
		keep *= smoothstep(wide, wide + 1.2, road + (r2 - 0.5) * 1.0) + (crop == 17 ? 0.0 : step(road, 0.45) * step(crop == 18 ? 0.6 : 0.25, r2));
		tall *= road < wide ? 0.35 : 0.8;
	}
	keep *= 1.0 - smoothstep(0.2, 0.6, a.r + (r3 - 0.5) * 0.3);
	if (a.a > 0.4) { keep *= step(0.72, r2); tall *= 0.8; c *= 0.7; }
	keep *= 1.0 - smoothstep(0.35, 0.8, t.y);
	tall *= 1.0 - 0.82 * clamp(t.r * 1.4, 0.0, 1.0);
	float d = distance(land_eye.xz, p);
	float s = smoothstep(reach, reach * 0.72, d) * smoothstep(fade_in * 0.72, fade_in, d + 0.001);
	if (keep < r1 * 0.9 + 0.08 || max(abs(p.x), abs(p.y)) > land_frame.x - 2.0) s = 0.0;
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
	stands = vec3(q.x, y + h - 0.02, q.y);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(stands, 1.0)).xyz;
	vec3 gn = land_normal(p, 1.5);
	NORMAL = normalize((inverse(MODEL_MATRIX) * vec4(normalize(gn + vec3(v.x, 0.0, v.y) * 1.2), 0.0)).xyz);
	shade = c * mix(0.80, 1.2, r3) * mix(vec3(1.0), vec3(1.18, 1.08, 0.9), up);
}

void fragment() {
	if (in_tank(stands)) discard;          // nothing grows between the men's feet
	if (!FRONT_FACING) NORMAL = -NORMAL;
	ALBEDO = shade * mix(0.32, 1.12, up);
	ROUGHNESS = 0.72;
	SPECULAR = 0.25;
	BACKLIGHT = shade * 0.55 * up;
	AO = mix(0.35, 1.0, up);
}
