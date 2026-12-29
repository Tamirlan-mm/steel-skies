shader_type canvas_item;
// The battle put back a little, so that something can be read before it: dim, soft, without colour.
render_mode unshaded, blend_disabled;
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform float k = 1.0;

void fragment() {
	vec2 px = SCREEN_PIXEL_SIZE * 3.0;
	float lod = 3.0 * k;
	vec3 c = vec3(0.0);
	for (int i = 0; i < 12; i++) {
		float a = float(i) * 2.39996, r = sqrt((float(i) + 0.5) / 12.0) * 2.2 * k;
		c += textureLod(screen, SCREEN_UV + vec2(cos(a), sin(a)) * r * px, lod).rgb;
	}
	c /= 12.0;
	float l = dot(c, vec3(0.3, 0.59, 0.11));
	COLOR = vec4(mix(c, mix(c, vec3(l), 0.5) * 0.2 + vec3(0.006, 0.007, 0.008), k), 1.0);
}
