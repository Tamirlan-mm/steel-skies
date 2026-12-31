shader_type spatial;
// Smoke, dust and fire as puffs turned to the eye. Each was a small cloud in three
// dimensions (tools/godot/puffs.py) and holds how it looks lit from six sides: the sun and
// the sky are mixed from those, so that one side is bright and the folds are deep, wherever
// the puff has turned to. With age its edges wear away and it tears instead of fading.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_mix;
#include "res://shaders/tanks.gdshaderinc"
uniform bool indoors = false;     // the powder smoke inside the turret
uniform sampler2D puff_a : filter_linear_mipmap, repeat_disable;      // right, left, above, how thick
uniform sampler2D puff_b : filter_linear_mipmap, repeat_disable;      // below, from the eye, from behind, core
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform vec3 sun_dir = vec3(0.3775, 0.7415, -0.5547);
uniform vec3 sun = vec3(2.35, 2.2, 1.98);
uniform vec3 sky = vec3(0.50, 0.60, 0.80);
uniform vec3 earth = vec3(0.20, 0.20, 0.13);
uniform float heat = 0.0;
uniform float soft = 0.8;
uniform int halves = 0;           // so many times half of the puffs go while they thin out, and the others grow as much thicker
varying vec4 tone;
varying flat vec2 cell;
varying flat vec3 sun_v;
varying flat vec3 up_v;
varying float age;
varying float wide;
varying vec3 at;

void vertex() {
	float s = length(MODEL_MATRIX[0].xyz);
	float a = INSTANCE_CUSTOM.x;
	float r = fract(float(INSTANCE_ID) * 0.754877 + 0.13);
	// the cloud fills two thirds of its tile; no two are of one shape
	vec2 q = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * (VERTEX.xy * s * 1.45 * vec2(mix(0.85, 1.2, fract(r * 7.3)), 1.0));
	vec3 centre = (VIEW_MATRIX * MODEL_MATRIX[3]).xyz;
	MODELVIEW_MATRIX = mat4(1.0);
	VERTEX = centre + vec3(q, 0.0);
	at = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float k = floor(r * 16.0);
	cell = vec2(mod(k, 4.0), floor(k / 4.0));
	mat2 back = mat2(vec2(cos(a), -sin(a)), vec2(sin(a), cos(a)));
	vec3 v = (VIEW_MATRIX * vec4(sun_dir, 0.0)).xyz;
	sun_v = vec3(back * v.xy, v.z);
	v = VIEW_MATRIX[1].xyz;
	up_v = vec3(back * v.xy, v.z);
	tone = COLOR;
	// a big cloud ends as a hundred and more wide faint sheets one behind another. All together hide as much when some
	// are gone and the rest have what those took of the light. The puff's own length of life tells which one goes
	float lot = fract(INSTANCE_CUSTOM.w * 977.3);
	float share = 1.0;
	for (int i = 0; i < halves; i++) {
		float gone = smoothstep(0.10 + 0.16 * float(i), 0.28 + 0.16 * float(i), INSTANCE_CUSTOM.y);
		lot *= 2.0;
		share *= lot >= 1.0 ? 1.0 - gone : 1.0 + gone;
		lot = fract(lot);
	}
	tone.a = 1.0 - pow(1.0 - min(tone.a, 0.98), share);
	age = INSTANCE_CUSTOM.y;
	wide = s;
	if (tone.a < 0.003) VERTEX = vec3(0.0, 0.0, 1.0);      // nothing left to see: not a point of it is drawn
}

float from_side(vec4 a, vec4 b, vec3 d) {
	vec3 w = d * d;
	return w.x * (d.x > 0.0 ? a.r : a.g) + w.y * (d.y > 0.0 ? a.b : b.r) + w.z * (d.z > 0.0 ? b.g : b.b);
}

void fragment() {
	// it goes on boiling: the picture is bent a little, more as it grows old
	vec2 uv = clamp(UV + 0.018 * vec2(sin(UV.y * 9.0 + age * 5.0 + cell.x), cos(UV.x * 8.0 - age * 4.0 + cell.y)), 0.004, 0.996);
	vec4 a = texture(puff_a, (cell + uv) / 4.0);
	vec4 b = texture(puff_b, (cell + uv) / 4.0);
	float worn = smoothstep(0.15, 1.0, age);
	float thick = a.a * smoothstep(worn * 0.55 - 0.15, worn * 0.55 + 0.35, b.a + 0.12);
	// half of the square and more is empty, and a hundred and fifty of them lie one behind another before the gun:
	// what cannot be seen goes before the light is reckoned and mixed in
	if (thick * tone.a < 0.002) discard;
	if (!indoors && in_tank(at)) discard;
	float day = pow(from_side(a, b, sun_v), 1.25) * 1.12 + 0.06;
	float dome = from_side(a, b, up_v);
	vec3 c = tone.rgb * (sun * day + sky * dome + earth * (0.4 + 0.6 * b.r));
	float hot = heat * smoothstep(0.30, 0.95, b.a * (1.3 - age * 1.2));
	c = mix(c, vec3(9.0, 3.0, 0.55) * (0.35 + b.a), clamp(hot, 0.0, 1.0));
	float z = texture(depth_tex, SCREEN_UV).r;
	vec4 p = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	float gap = VERTEX.z - p.z / p.w;
	ALBEDO = c;
	ALPHA = thick * tone.a * smoothstep(0.0, max(min(soft, 0.12), wide * 0.55), gap) * smoothstep(0.15, 1.2, -VERTEX.z);
}
