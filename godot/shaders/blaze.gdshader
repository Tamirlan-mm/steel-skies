shader_type spatial;
// The open flame of burning fuel (photos of burning T-34s, 1941 and 1943): torn tongues with a pale
// yellow-white heart and orange edges, lying over with the wind. Each particle is one tongue that
// stands on its root and is torn upwards by the noise that runs through it.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_mix, fog_disabled;
#include "res://shaders/tanks.gdshaderinc"
#include "res://shaders/noise.gdshaderinc"
uniform float bright = 2.6;
uniform vec3 wind = vec3(0.8, 0.0, 0.45);
uniform float tall = 1.55;
varying flat float own_seed;
varying float age;
varying float amount;
varying vec3 at;

void vertex() {
	float s = length(MODEL_MATRIX[0].xyz);
	own_seed = fract(float(INSTANCE_ID) * 0.754877 + 0.37) * 40.0;
	float h = VERTEX.y + 0.5;
	vec3 side = INV_VIEW_MATRIX[0].xyz;
	vec3 up = normalize(vec3(0.0, 0.85, 0.0) + INV_VIEW_MATRIX[1].xyz * 0.25);
	at = MODEL_MATRIX[3].xyz + side * VERTEX.x * s * 1.7 + up * (h * tall - 0.22) * s + wind * s * h * h * 0.75;
	MODELVIEW_MATRIX = mat4(1.0);
	VERTEX = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
	age = INSTANCE_CUSTOM.y;
	amount = COLOR.a;
}

void fragment() {
	if (in_tank(at)) discard;
	float h = 1.0 - UV.y, x = UV.x * 2.0 - 1.0;
	float t = TIME * 1.9;
	float slow = noise(vec3(x * 1.3 + own_seed, h * 1.6 - t, own_seed));
	float mid = noise(vec3(x * 3.4 + own_seed, h * 3.2 - t * 1.8, own_seed + t * 0.3));
	float tiny = noise(vec3(x * 9.0 + own_seed, h * 6.0 - t * 3.0, own_seed));
	float q = x + (slow - 0.5) * 1.5 * h + (mid - 0.5) * 0.9 * h + (tiny - 0.5) * 0.25;
	float wide = mix(0.72, 0.16, h);
	float body = 0.72 - abs(q) / wide * 0.72 + (mid - 0.5) * 1.5 + (tiny - 0.5) * 1.0 - h * 0.55 - age * age * 0.8 + 0.18;
	body *= smoothstep(0.0, 0.14, h) * smoothstep(1.0, 0.7, h) * smoothstep(1.0, 0.7, abs(x));
	float hot = clamp(body * 1.25 - h * 0.2, 0.0, 1.0);
	vec3 c = mix(vec3(0.62, 0.10, 0.012), vec3(1.0, 0.36, 0.05), smoothstep(0.05, 0.30, hot));
	c = mix(c, vec3(1.0, 0.78, 0.42), smoothstep(0.28, 0.75, hot));
	ALBEDO = c * bright * (0.55 + 0.75 * hot);
	ALPHA = clamp(smoothstep(0.02, 0.30, body) * amount * smoothstep(0.0, 0.12, age + 0.02), 0.0, 1.0);
}
