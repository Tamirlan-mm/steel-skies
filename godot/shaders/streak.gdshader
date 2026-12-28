shader_type spatial;
// Glowing things: trails, sparks, the flash. Colour and strength in the vertices, UV.x across.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform float round_ = 0.0;
void fragment() {
	float d = round_ > 0.5 ? length(UV * 2.0 - 1.0) : abs(UV.x * 2.0 - 1.0);
	float k = pow(max(0.0, 1.0 - d), 1.6);
	ALBEDO = COLOR.rgb * (1.0 + 2.5 * k * k) * COLOR.a * k * 2.2;
}
