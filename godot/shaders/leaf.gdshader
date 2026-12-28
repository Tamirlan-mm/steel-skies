shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx, depth_prepass_alpha;
#include "res://shaders/tanks.gdshaderinc"
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tint = vec3(1.0);
uniform float cut = 0.38;
varying vec3 own;
varying vec3 at;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float ph = COLOR.g * 6.28 + w.x * 0.21 + w.z * 0.17;
	float sway = UV2.y;
	VERTEX.x += (sin(TIME * 0.9 + w.x * 0.1 + w.z * 0.07) * 0.22 + 0.12) * sway;
	VERTEX += vec3(sin(TIME * 3.1 + ph), sin(TIME * 2.3 + ph * 1.7) * 0.6, cos(TIME * 2.7 + ph)) * 0.035 * sway;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 to = shoved(at);
	if (to != at) {
		VERTEX = (inverse(MODEL_MATRIX) * vec4(to, 1.0)).xyz;
		at = to;
	}
	own = INSTANCE_CUSTOM.rgb;
}
void fragment() {
	if (in_tank(at)) discard;
	vec4 t = texture(colour, UV);
	ALPHA = t.a;
	ALPHA_SCISSOR_THRESHOLD = cut;
	if (!FRONT_FACING) NORMAL = -NORMAL;
	vec3 c = t.rgb * tint * (own + vec3(0.0)) * mix(0.85, 1.15, COLOR.g);
	ALBEDO = c;
	ROUGHNESS = 0.62;
	SPECULAR = 0.3;
	BACKLIGHT = c * vec3(0.95, 1.05, 0.5) * 0.8 * COLOR.r;
	AO = COLOR.r;
	AO_LIGHT_AFFECT = 0.35;
}
