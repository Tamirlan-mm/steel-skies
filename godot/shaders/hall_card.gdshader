shader_type canvas_item;
// A stack of index cards lying flat: the one in front whole, of the others the tabs. The page is as high as card and tab together.
#include "desk_paper.gdshaderinc"
uniform float rim = 14.0;                 // mm round the sheet for its shadow
uniform float lamp = 1.0;
uniform vec2 tabs[6];                     // from and to, mm from the left edge
uniform int front = 0;
uniform float top = 11.5;                 // where the cards begin under their tabs

float box_in(vec2 p, vec2 a, vec2 b, float r) {
	vec2 q = abs(p - (a + b) * 0.5) - (b - a) * 0.5 + r;
	return r - length(max(q, 0.0)) - min(max(q.x, q.y), 0.0);
}

float tab_in(vec2 p, int i) {
	float lean = (top - p.y) * 0.16;       // cut a little narrower upwards
	float up = 0.35 * float((i * 5) % 4);  // no two stand quite alike
	return box_in(vec2(p.x, p.y), vec2(tabs[i].x + lean, i == front ? 0.2 : 0.9 + up), vec2(tabs[i].y - lean, top + 9.0), 1.7);
}

float worn_rim(vec2 p) {
	return ragged * max((textureLod(web, p / 330.0, 2.5).r + textureLod(web, p / 60.0, 1.0).r * 0.35 - 0.45) * 2.6, 0.0);
}

float card_in(vec2 p) { return max(box_in(p, vec2(0.0, top), mm, 1.6), tab_in(p, front)); }

float back_in(vec2 p) {
	float d = box_in(p, vec2(0.5, top - 0.7), mm - vec2(0.6, 0.0), 1.4);
	for (int i = 0; i < 6; i++) d = max(d, tab_in(p, i));
	return d;
}

float shade(float d, float soft) { return smoothstep(-soft, soft * 0.6, d); }

void fragment() {
	vec2 p = UV * (mm + rim * 2.0) - rim;
	vec2 uv = p / mm;
	float px = max(fwidth(p.x), 0.001);
	float rag = worn_rim(p);
	float d = card_in(p) - rag;
	float a = clamp(d / px + 0.5, 0.0, 1.0);
	float b = clamp((back_in(p) - rag) / px + 0.5, 0.0, 1.0);
	float dark = 0.50 * shade(back_in(p - vec2(-2.6, 3.4)), 7.0) + 0.42 * shade(back_in(p - vec2(-0.5, 0.7)), 1.3);
	vec2 dx = dFdx(uv);
	vec2 dy = dFdy(uv);
	COLOR = vec4(0.0, 0.0, 0.0, clamp(dark, 0.0, 0.85));
	if (max(a, b) > 0.0) {
		// where the tab in front of this one begins, a thin shadow
		float gap = 1.0;
		int mine = front;
		if (a < 0.5) {
			for (int i = 0; i < 6; i++) if (i != front) {
				float t = tab_in(p, i);
				if (t > 0.0) mine = i;
			}
			for (int i = mine + 1; i < 6; i++) if (i != front) gap *= 1.0 - 0.45 * shade(tab_in(p, i), 0.9);
			gap *= 1.0 - 0.55 * shade(card_in(p + vec2(0.3, 0.5)), 1.6);
		}
		vec3 albedo;
		vec2 slope;
		float rough;
		vec2 q = a < 0.5 ? uv * vec2(0.9, 1.0) + vec2(0.03 * float(mine), 0.21 + 0.09 * float(mine)) : uv;      // each card has its own wear
		paper(clamp(uv, 0.0, 1.0), dx, dy, max(a < 0.5 ? back_in(p) : d, 0.3), albedo, slope, rough);
		vec3 own = pow(lin(texture(wear, q).rgb) / 0.612, vec3(worn));
		if (a < 0.5) albedo *= mix(vec3(1.0), clamp(own, 0.6, 1.2), 0.6) * (0.80 - 0.035 * float((mine * 7) % 3)) * gap;
		vec3 n = normalize(vec3(-slope, 1.0));
		vec3 to = normalize(vec3(mm.x * 1.15, -mm.y * 0.35, 260.0) - vec3(p, 0.0));
		float light = max(dot(n, to), 0.0) / max(to.z, 0.2);
		float far = 1.10 - 0.34 * length((uv - vec2(0.85, 0.1)) * vec2(0.8, 1.0));
		vec3 c = pow(albedo * light * far * vec3(1.0, 0.955, 0.87) * lamp, vec3(1.0 / 2.2));
		COLOR = vec4(mix(COLOR.rgb, c, max(a, b)), max(COLOR.a, max(a, b)));
	}
}
