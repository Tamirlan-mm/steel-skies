shader_type spatial;
// A telegraph wire: a ribbon turned to the eye. Four millimetres of iron are thinner than a dot of the picture
// a few metres off, so it is drawn a dot wide and as faint as it is thin.
render_mode cull_disabled, unshaded, shadows_disabled, depth_draw_never;
uniform float thick = 0.004;
uniform vec3 colour : source_color = vec3(0.10, 0.105, 0.11);
varying float share;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 to = CAMERA_POSITION_WORLD - w;
	vec3 side = normalize(cross(mat3(MODEL_MATRIX) * NORMAL, to));
	float dot_ = 2.0 * length(to) / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	float wide = max(thick, dot_ * 1.15);
	share = clamp(thick / wide, 0.0, 1.0);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w + side * UV.x * wide * 0.5, 1.0)).xyz;
}
void fragment() {
	ALBEDO = colour;
	ALPHA = clamp(share * 1.6, 0.0, 1.0);
}
