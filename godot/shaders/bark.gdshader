shader_type spatial;
#include "res://shaders/tanks.gdshaderinc"
varying vec3 at;
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
void vertex() {
	VERTEX.x += (sin(TIME * 0.9 + MODEL_MATRIX[3].x * 0.1 + MODEL_MATRIX[3].z * 0.07) * 0.22 + 0.12) * UV2.y;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	if (in_tank(at)) discard;
	ALBEDO = texture(colour, UV).rgb * vec3(0.72, 0.68, 0.62);
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
}
