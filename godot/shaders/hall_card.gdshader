shader_type canvas_item;
// A stack of index cards lying flat: the one in front whole, of the others the tabs. The page is as high as card and tab together.
#include "desk_paper.gdshaderinc"
#include "desk_lie.gdshaderinc"
uniform vec2 tabs[6];                     // from and to, mm from the left edge
uniform int front = 0;
uniform float top = 11.5;                 // where the cards begin under their tabs

float box_in(vec2 p, vec2 a, vec2 b, float r) {
	vec2 q = abs(p - (a + b) * 0.5) - (b - a) * 0.5 + r;
	return r - length(max(q, 0.0)) - min(max(q.x, q.y), 0.0);
}

float tab_in(vec2 p, int i) {
	float lean = (top - p.y) * (0.10 + 0.05 * float((i * 3) % 4));         // cut by hand, a little narrower upwards
	float up = i == front ? 0.2 : 2.0 + 0.55 * float((i * 5 + 2) % 4) + (p.x - tabs[i].x) * 0.012 * float((i * 7) % 3 - 1);
	return box_in(p, vec2(tabs[i].x + lean, up), vec2(tabs[i].y - lean * 0.7, top + 9.0), 1.2);
}

float worn_rim(vec2 p) { return ragged * max((textureLod(web, p / 330.0, 2.5).r + textureLod(web, p / 60.0, 1.0).r * 0.35 - 0.45) * 2.6, 0.0); }

float card_in(vec2 p) { return max(box_in(p, vec2(0.0, top), mm, 0.5), tab_in(p, front)); }

float back_in(vec2 p) {
	float d = box_in(p, vec2(0.5, top - 0.9), mm - vec2(0.8, 0.0), 0.5);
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
	float dark = 0.48 * shade(back_in(p - vec2(-1.8, 2.2)), 1.7) + 0.42 * shade(back_in(p - vec2(-0.4, 0.5)), 0.5);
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
			for (int i = mine + 1; i < 6; i++) if (i != front) gap *= 1.0 - 0.50 * shade(tab_in(p, i), 0.7);
			gap *= 1.0 - 0.60 * shade(card_in(p + vec2(0.3, 0.5)), 1.2);
		}
		vec3 albedo;
		vec2 slope;
		float rough;
		paper(clamp(uv, 0.0, 1.0), dx, dy, max(a < 0.5 ? back_in(p) : d, 0.3), albedo, slope, rough);
		if (a < 0.5) {                     // each card has been handled in its own way
			vec3 own = pow(lin(texture(wear, (p.yx * vec2(1.0, -1.0) + float(mine) * vec2(67.0, 41.0)) / 300.0).rgb) / 0.612, vec3(1.5));
			albedo *= clamp(own, 0.5, 1.2) * (0.86 - 0.075 * float((mine * 7) % 3)) * mix(vec3(1.0), vec3(1.0, 0.95, 0.84), float((mine * 5) % 3) * 0.5) * gap;
		}
		COLOR = vec4(mix(COLOR.rgb, lie(p, slope, albedo), max(a, b)), max(COLOR.a, max(a, b)));
	}
}
