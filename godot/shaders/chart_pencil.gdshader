shader_type spatial;
// The pencil in his hand, sharpened at both ends: COLOR says what is paint, wood and lead.
#include "res://shaders/chart.gdshaderinc"

void vertex() { POSITION = before_all(PROJECTION_MATRIX, (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz); }

void fragment() {
	mat3 turret = mat3(to_turret) * mat3(INV_VIEW_MATRIX);
	vec3 sheen;
	vec3 e = fallen((to_turret * INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, normalize(turret * NORMAL), normalize(turret * VIEW), COLOR.a * 0.22, sheen);
	EMISSION = (COLOR.rgb * e + sheen) * (1.0 - outside);
	ALBEDO = COLOR.rgb * outside;
	ROUGHNESS = 0.45;
	SPECULAR = 0.5 * outside;
}
