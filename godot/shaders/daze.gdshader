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
uniform float blur = 0.0;      // how far the eye is out of focus, in parts of the height
uniform vec2 smear = vec2(0.0);   // the picture torn along with the blow, the same measure

// What an eye sees that does not find the sharpness: every point is a small disc, and what is
// bright stands out of it.
vec3 seen(vec2 uv, float away, float px) {
	float r = blur * (0.80 + 0.55 * away), long_ = length(smear);
	float own = 2.6 * daze * daze;
	if (r + long_ < 0.0005) return textureLod(screen, uv, own).rgb;
	float lod = max(own * 0.6, log2(max(1.0, (r * 0.42 + long_ * 0.06) / px)));
	vec3 sum = vec3(0.0);
	float all = 0.0;
	for (int i = 0; i < 22; i++) {
		float a = float(i) * 2.39996, q = sqrt((float(i) + 0.5) / 22.0);
		vec2 o = vec2(cos(a), sin(a)) * q * r + smear * (fract(float(i) * 0.61803) - 0.5);
		vec3 c = textureLod(screen, uv + o / vec2(aspect, 1.0), lod).rgb;
		float w = 1.0 + 1.6 * smoothstep(0.55, 1.0, max(c.r, max(c.g, c.b)));
		sum += c * w;
		all += w;
	}
	return sum / all;
}

void fragment() {
	vec2 k = vec2(aspect, 1.0);
	vec2 p = (SCREEN_UV - 0.5) * k;
	vec3 c = seen(SCREEN_UV, dot(p, p), SCREEN_PIXEL_SIZE.y);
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
