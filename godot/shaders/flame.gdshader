shader_type spatial;
// Burning powder gas: the smoke puffs again (tools/godot/puffs.py), glowing by themselves.
// The thick middle is white-yellow, the skin a dull orange, and it cools as it swells.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_add, fog_disabled;
#include "res://shaders/tanks.gdshaderinc"
uniform sampler2D puff_a : filter_linear_mipmap, repeat_disable;
uniform sampler2D puff_b : filter_linear_mipmap, repeat_disable;
uniform float bright = 7.0;
varying flat vec2 cell;
varying float age;
varying float amount;
varying vec3 at;

void vertex() {
	float s = length(MODEL_MATRIX[0].xyz);
	float a = INSTANCE_CUSTOM.x;
	float r = fract(float(INSTANCE_ID) * 0.754877 + 0.37);
	vec2 q = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * (VERTEX.xy * s * 1.45);
	vec3 centre = (VIEW_MATRIX * MODEL_MATRIX[3]).xyz;
	MODELVIEW_MATRIX = mat4(1.0);
	VERTEX = centre + vec3(q, 0.0);
	at = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float k = floor(r * 16.0);
	cell = vec2(mod(k, 4.0), floor(k / 4.0));
	age = INSTANCE_CUSTOM.y;
	amount = COLOR.a;
}

void fragment() {
	if (in_tank(at)) discard;
	vec4 a = texture(puff_a, (cell + UV) / 4.0);
	vec4 b = texture(puff_b, (cell + UV) / 4.0);
	float hot = clamp(b.a * 1.25 * (1.15 - 0.75 * age), 0.0, 1.0);
	vec3 c = mix(vec3(0.55, 0.12, 0.02), vec3(1.0, 0.50, 0.13), smoothstep(0.10, 0.55, hot));
	c = mix(c, vec3(1.0, 0.86, 0.58), smoothstep(0.55, 1.0, hot));
	ALBEDO = c * bright * a.a * (0.12 + hot * hot) * amount;
	ALPHA = 1.0;
}
