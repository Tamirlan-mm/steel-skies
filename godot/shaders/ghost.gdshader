shader_type spatial;
// Armour one can see through: drawn over the plates, within the ball the real ones left.
render_mode unshaded, blend_mix, cull_back, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec4 bare = vec4(0.0);
uniform vec3 tint : source_color = vec3(0.62, 0.78, 0.90);
uniform float body = 0.045;
uniform float rim = 0.55;
varying vec3 at;
void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	if (distance(at, bare.xyz) > bare.w) discard;
	float f = pow(1.0 - clamp(abs(dot(normalize(NORMAL), normalize(VIEW))), 0.0, 1.0), 2.6);
	ALBEDO = tint * (0.45 + 0.75 * f);
	ALPHA = clamp(body + rim * f, 0.0, 0.8);
}
