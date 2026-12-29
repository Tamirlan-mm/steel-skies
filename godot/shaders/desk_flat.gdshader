shader_type canvas_item;
// A page lying flat before the eyes, without the table: the same paper, and a shadow on one side of it only.
#include "desk_paper.gdshaderinc"
#include "desk_lie.gdshaderinc"

float shadow(vec2 p, float soft) {
	vec2 q = abs(p - mm * 0.5) - mm * 0.5 + soft;
	return 1.0 - smoothstep(-soft, soft, length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - soft);
}

void fragment() {
	vec2 p = UV * (mm + rim * 2.0) - rim;
	vec2 uv = p / mm;
	float d = inside(p);
	float px = max(fwidth(p.x), 0.001);
	float a = clamp(d / px + 0.5, 0.0, 1.0) * (1.0 - hole(p, px));
	float dark = 0.46 * shadow(p - vec2(-1.5, 1.9) * drop, 1.7 * drop) + 0.42 * shadow(p - vec2(-0.35, 0.45), 0.45);
	COLOR = vec4(0.0, 0.0, 0.0, clamp(dark, 0.0, 0.85));
	if (a > 0.0) {
		vec3 albedo;
		vec2 slope;
		float rough;
		paper(clamp(uv, 0.0, 1.0), dFdx(uv), dFdy(uv), d, albedo, slope, rough);
		COLOR = vec4(mix(COLOR.rgb, lie(p, slope, albedo), a), max(COLOR.a, a));
	}
}
