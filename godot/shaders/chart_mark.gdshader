shader_type spatial;
// A line of a coloured pencil: wax on the teeth of the paper. UV.x across it, -1..1; UV.y along it, mm.
render_mode blend_mix, cull_disabled, depth_draw_never;
#include "res://shaders/chart.gdshaderinc"
uniform vec3 colour : source_color = vec3(0.62, 0.05, 0.04);
uniform sampler2D over : filter_linear_mipmap, repeat_disable;
uniform vec2 size = vec2(300.0, 246.0);
uniform vec2 at = vec2(137.0, 132.0);
uniform vec4 window = vec4(0.0, 3.0, 122.0, 95.0);
uniform float glazed = 0.0;
uniform float grain = 1.0;               // the teeth, finer where the sheet is seen larger
uniform float ground = 0.0;              // no line: the paper rubbed clean under one, so much of it
varying vec3 out_;
varying vec2 mm;

float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
float teeth(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	mm = vec2(VERTEX.x, -VERTEX.y) * 1000.0;      // on the sheet
	VERTEX.xy -= vec2(at.x, -at.y) * 0.001;        // the sheet lies with this place in the middle of the window
	VERTEX.xy += vec2(window.x, -window.y) * 0.001;
	out_ = normalize((MODELVIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz);
	POSITION = before_all(PROJECTION_MATRIX, (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec2 w = mm - at;
	vec2 rim = window.zw - abs(w);
	float cover = glazed > 0.5 ? 0.0 : texture(over, (w + window.xy) / size + 0.5).a;
	float t = 0.62 * teeth(mm * 9.0 * grain) + 0.38 * teeth(mm * 23.0 * grain);
	float press = 0.80 + 0.16 * teeth(vec2(UV.y * 0.35, 3.0));
	float edge = 1.0 - smoothstep(0.55, 1.0, abs(UV.x) + (t - 0.5) * 0.7);
	ALPHA = edge * smoothstep(0.98 - press, 1.25 - press, t + 0.30) * 0.90;
	if (ground > 0.0) ALPHA = ground * (1.0 - smoothstep(0.45, 1.0, abs(UV.x) + (t - 0.5) * 0.25));
	ALPHA *= (1.0 - cover) * step(0.0, min(rim.x, rim.y));
	mat3 turret = mat3(to_turret) * mat3(INV_VIEW_MATRIX);
	vec3 none;
	vec3 e = fallen((to_turret * INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, normalize(turret * out_), normalize(turret * VIEW), 0.0, none);
	NORMAL = out_;
	EMISSION = colour * e * (1.0 - outside);
	ALBEDO = colour * outside;
	ROUGHNESS = 0.7;
	SPECULAR = 0.2 * outside;
}
