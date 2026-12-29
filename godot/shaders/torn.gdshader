shader_type spatial;
// The broken end of a tree.
render_mode cull_disabled;
#include "res://shaders/torn.gdshaderinc"
void fragment() {
	ALBEDO = fresh(UV) * mix(0.35, 1.0, COLOR.r);
	ROUGHNESS = 0.95;
	SPECULAR = 0.12;
}
