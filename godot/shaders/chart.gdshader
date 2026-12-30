shader_type spatial;
// The map in its case: the board, the sheet that lies on it and what is over the sheet (the
// leather frame and the celluloid, or the clip), all on one flat piece. In mm from its middle.
#include "res://shaders/chart.gdshaderinc"
uniform sampler2D sheet : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D sheet_n : filter_linear_mipmap, repeat_disable, hint_default_transparent;
uniform sampler2D over : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D over_n : filter_linear_mipmap, repeat_disable;
uniform sampler2D board : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D board_n : filter_linear_mipmap, repeat_disable;
uniform vec2 size = vec2(300.0, 246.0);        // the case
uniform vec2 paper = vec2(274.0, 264.0);       // the sheet
uniform vec2 at = vec2(137.0, 132.0);          // which place of it lies in the middle of the window
uniform vec4 window = vec4(0.0, 3.0, 122.0, 95.0);      // its middle and half its size: the sheet is folded round to this
uniform float glazed = 0.0;                    // celluloid over it
uniform sampler2D hand : filter_linear_mipmap_anisotropic, repeat_disable, hint_default_black;      // written on it: red and green the names in two languages, blue the squares
uniform vec4 hand_at = vec4(0.0, 0.0, 1.0, 1.0);        // where that strip lies on the sheet, mm
uniform vec2 hand_on = vec2(0.0);              // which of the two is to be read
uniform vec3 stock : source_color = vec3(0.86, 0.85, 0.80);      // the bare paper
uniform vec3 aniline : source_color = vec3(0.29, 0.05, 0.46);     // an indelible pencil
varying vec3 right;
varying vec3 top;
varying vec3 out_;

void vertex() {
	right = normalize((MODELVIEW_MATRIX * vec4(1.0, 0.0, 0.0, 0.0)).xyz);
	top = normalize((MODELVIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	out_ = normalize((MODELVIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz);
	POSITION = before_all(PROJECTION_MATRIX, (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

vec3 bump(vec4 t, float how) { return normalize(vec3((t.xy * 2.0 - 1.0) * how, max(t.z * 2.0 - 1.0, 0.2))); }

void fragment() {
	vec2 q = (UV - 0.5) * size;                    // mm, down the sheet as it is read
	vec4 base = texture(board, UV);
	vec4 o = texture(over, UV);
	vec3 n = bump(texture(board_n, UV), 1.0);
	vec3 c = base.rgb;
	float gloss = 0.5, rough = 0.42;
	// the paper
	vec2 w = q - window.xy;
	vec2 s = (at + w) / paper;
	vec4 p = texture(sheet, s, -0.55);
	float px = max(fwidth(q.x), 0.02);
	vec2 rim = window.zw - abs(w);                 // mm to the fold
	vec2 lip = min(at + w, paper - at - w);
	float on = clamp(min(rim.x, rim.y) / px + 0.5, 0.0, 1.0) * clamp(min(lip.x, lip.y) / px + 0.5, 0.0, 1.0) * p.a;
	float off = max(max(-lip.x, -lip.y), 0.0);
	c *= 1.0 - 0.45 * exp(-off / 1.6) * step(0.001, off);              // it throws a small shadow on the board
	vec2 h = (s * paper - hand_at.xy) / (hand_at.zw - hand_at.xy);
	vec3 pick = vec3(hand_on, 1.0) * step(0.0, min(min(h.x, h.y), min(1.0 - h.x, 1.0 - h.y)));
	float clean = max(dot(textureLod(hand, h, 3.3).rgb, pick), dot(textureLod(hand, h, 4.3).rgb, pick) * 1.3);
	p.rgb = mix(p.rgb, stock, clamp(clean * 3.0, 0.0, 1.0) * 0.72);       // rubbed clean where something is written
	p.rgb = mix(p.rgb, aniline, 1.0 - pow(1.0 - min(dot(texture(hand, h, -0.4).rgb, pick), 1.0) * 0.96, 2.2));      // as the eye counts, not as the light does
	c = mix(c, p.rgb, on);
	n = mix(n, bump(texture(sheet_n, s), 1.4), on);
	gloss = mix(gloss, 0.04, on);
	rough = mix(rough, 0.95, on);
	// over it
	float film = glazed * step(0.0, min(rim.x, rim.y));
	float frame = o.a * (1.0 - film);
	c *= 1.0 - 0.40 * (1.0 - frame) * glazed * exp(-min(rim.x, rim.y) / 1.7) * film;
	c = mix(c, o.rgb, mix(o.a, o.a * 0.55, film));
	n = mix(n, bump(texture(over_n, UV), 1.0), frame);
	gloss = mix(gloss, glazed > 0.5 ? 0.55 : 0.9, frame);
	rough = mix(rough, 0.52, frame);
	ALPHA = max(base.a, max(o.a, film));
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	n = normalize(n);
	vec3 seen = normalize(right * n.x + top * n.y + out_ * n.z);
	mat3 turret = mat3(to_turret) * mat3(INV_VIEW_MATRIX);
	vec3 place = (to_turret * INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 sheen, coat;
	vec3 e = fallen(place, normalize(turret * seen), normalize(turret * VIEW), gloss * (1.0 - film), sheen);
	fallen(place, normalize(turret * normalize(seen * 0.12 + out_)), normalize(turret * VIEW), film, coat);
	EMISSION = (c * e + sheen + coat) * (1.0 - outside);
	NORMAL = seen;
	ALBEDO = c * outside;
	ROUGHNESS = rough;
	SPECULAR = 0.5 * outside * mix(1.0, 0.05, on * (1.0 - frame));
	CLEARCOAT = film * outside * 0.12;            // he holds it so that the sun does not shine back into his eyes
	CLEARCOAT_ROUGHNESS = 0.4;
}
