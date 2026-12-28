shader_type spatial;
// The shadow a pointer throws on its face: the lamps are under the roof, so it falls a little below.
render_mode unshaded, blend_mul, depth_draw_never, cull_disabled, fog_disabled;
instance uniform vec4 state = vec4(0.0);  // the pointer's turn, tip, tail and half its width, in parts of the face
void fragment() {
	vec2 q = UV2 + vec2(0.0, 0.05), d = vec2(sin(state.x), cos(state.x));
	float t = clamp(dot(q, d), -state.z, state.y);
	ALBEDO = vec3(mix(0.5, 1.0, max(smoothstep(state.w * 0.4, state.w * 0.4 + 0.045, length(q - d * t)), smoothstep(0.93, 0.99, length(UV2)))));
}
