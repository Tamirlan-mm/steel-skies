shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_never, cull_disabled;
// The dark line between a sheet and what it lies on. UV.x: how dark.

void fragment() {
	ALBEDO = vec3(0.012, 0.007, 0.004);
	ALPHA = UV.x;
}
