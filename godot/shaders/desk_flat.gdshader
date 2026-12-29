shader_type canvas_item;
// A page lying flat before the eyes, without the table: the same paper under the same lamp at the upper right.
#include "desk_paper.gdshaderinc"
uniform float rim = 14.0;                 // mm round the sheet for its shadow
uniform float lamp = 1.0;

float shadow(vec2 p, float soft) {
	vec2 q = abs(p - mm * 0.5) - mm * 0.5 + soft;
	return 1.0 - smoothstep(-soft, soft, length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - soft);
}

void fragment() {
	vec2 p = UV * (mm + rim * 2.0) - rim;
	vec2 uv = p / mm;
	float d = inside(p);
	float a = clamp(d / max(fwidth(p.x), 0.001) + 0.5, 0.0, 1.0);
	float dark = 0.55 * shadow(p - vec2(-3.4, 4.2), 6.0) + 0.40 * shadow(p - vec2(-0.6, 0.8), 1.2);
	COLOR = vec4(0.0, 0.0, 0.0, clamp(dark, 0.0, 0.85));
	if (a > 0.0) {
		vec3 albedo;
		vec2 slope;
		float rough;
		paper(clamp(uv, 0.0, 1.0), dFdx(uv), dFdy(uv), d, albedo, slope, rough);
		vec3 n = normalize(vec3(-slope, 1.0));
		vec3 to = normalize(vec3(mm.x * 1.15, -mm.y * 0.35, 260.0) - vec3(p, 0.0));
		float light = max(dot(n, to), 0.0) / max(to.z, 0.2);
		float far = 1.10 - 0.34 * length((uv - vec2(0.85, 0.1)) * vec2(0.8, 1.0));
		vec3 c = albedo * light * far * vec3(1.0, 0.955, 0.87) * lamp;
		COLOR = vec4(mix(COLOR.rgb, pow(c, vec3(1.0 / 2.2)), a), max(COLOR.a, a));
	}
}
