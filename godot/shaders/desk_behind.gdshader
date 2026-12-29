shader_type canvas_item;
// What lies behind a sheet that is read: the picture that stands still, out of focus and dark.
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform float dark = 0.34;
uniform float soft = 2.6;

void fragment() {
	vec3 c = vec3(0.0);
	vec2 px = SCREEN_PIXEL_SIZE * exp2(soft);
	for (int i = 0; i < 9; i++) {
		vec2 o = vec2(float(i % 3) - 1.0, float(i / 3) - 1.0);
		c += textureLod(screen, SCREEN_UV + o * px * 0.7, soft).rgb * (o.x == 0.0 ? 2.0 : 1.0) * (o.y == 0.0 ? 2.0 : 1.0);
	}
	c /= 16.0;
	float g = dot(c, vec3(0.3, 0.6, 0.1));
	vec2 q = SCREEN_UV - 0.5;
	COLOR = vec4(mix(vec3(g), c, 0.7) * dark * (1.0 - 0.7 * dot(q, q)) * vec3(1.0, 0.97, 0.92), 1.0);
}
