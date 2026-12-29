shader_type canvas_item;
// The eyes of a man whose tank has just been struck: the flash of a round coming in and what
// stays of it in the eye, a dim picture, harsh light, and the lids that shut by themselves.
// No double picture, no dark edges, no red: no crew tells of those.
render_mode unshaded, blend_disabled;
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform float daze = 0.0;
uniform float blaze = 0.0;
uniform float after = 0.0;
uniform vec2 spot = vec2(0.5);
uniform float lids = 0.0;
uniform float aspect = 1.7778;

void fragment() {
	vec2 k = vec2(aspect, 1.0);
	vec2 p = (SCREEN_UV - 0.5) * k;
	vec3 c = textureLod(screen, SCREEN_UV, 2.6 * daze * daze).rgb;
	c = mix(c, c * c * (3.0 - 2.0 * c) * 1.18, 0.5 * daze);
	float far = length((SCREEN_UV - spot) * k);
	// what the light has burnt out sees nothing: a blot with a pale green rim
	float blot = after * (1.0 - smoothstep(0.10, 0.34, far));
	float rim = after * smoothstep(0.12, 0.30, far) * (1.0 - smoothstep(0.30, 0.52, far));
	c = mix(c, c * 0.35 + vec3(0.05, 0.03, 0.09), 0.8 * blot) + vec3(0.03, 0.07, 0.03) * rim;
	c = mix(c, vec3(1.0, 0.985, 0.95), clamp(blaze * (1.7 - 0.7 * far), 0.0, 1.0));
	float open_ = mix(0.75, -0.06, lids) - 0.10 * p.x * p.x;
	c *= smoothstep(-0.05, 0.05, open_ - abs(p.y));
	COLOR = vec4(c, 1.0);
}
