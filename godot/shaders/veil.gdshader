shader_type spatial;
// Lowers the light on everything but the tank.
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, shadows_disabled, fog_disabled, cull_disabled;
uniform sampler2D depth : hint_depth_texture, filter_nearest;
uniform vec3 mid;
uniform float dark = 0.0;
void vertex() { POSITION = vec4(VERTEX.xy, 1.0, 1.0); }
void fragment() {
	vec4 p = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth, SCREEN_UV).x, 1.0);
	vec3 w = (INV_VIEW_MATRIX * vec4(p.xyz / p.w, 1.0)).xyz;
	vec3 d = (w - mid) * vec3(1.0, 0.6, 1.0);
	ALBEDO = vec3(0.012, 0.016, 0.022);
	ALPHA = dark * mix(0.42, 1.0, smoothstep(3.3, 7.5, length(d)));
}
