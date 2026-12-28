shader_type spatial;
// Brick, painted oil green to the shoulder and limewashed above, the paint gone in places.
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D arm : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 at;
varying vec3 wn;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}
void fragment() {
	vec3 a = abs(wn);
	vec2 p = a.x > 0.6 ? at.zy : a.z > 0.6 ? at.xy : at.xz;
	vec3 u = a.x > 0.6 ? vec3(0, 0, 1) : vec3(1, 0, 0);
	vec3 v = a.y > 0.6 ? vec3(0, 0, 1) : vec3(0, 1, 0);
	vec2 uv = vec2(p.x, -p.y) * 0.5;
	vec3 brick = texture(colour, uv).rgb;
	vec3 m = texture(arm, uv).rgb;
	vec3 r = texture(relief, uv).rgb * 2.0 - 1.0;
	float n1 = noise(p * 0.8) * 0.5 + noise(p * 3.1) * 0.3 + noise(p * 11.0) * 0.2;
	float gone = smoothstep(0.62, 0.70, n1 + (m.r - 0.8) * 0.25 + 0.10 * (1.0 - smoothstep(0.0, 0.5, at.y)));
	float edge = 1.6 + 0.004 * noise(p * 30.0);
	vec3 lime = vec3(0.60, 0.575, 0.51) * (0.84 + 0.26 * noise(p * 1.7));
	vec3 oil = vec3(0.095, 0.15, 0.115) * (0.85 + 0.3 * noise(p * 2.3));
	float up = smoothstep(edge, edge + 0.004, at.y);
	vec3 paint = mix(oil, lime, up);
	paint = mix(paint, vec3(0.03), (1.0 - smoothstep(0.02, 0.024, abs(at.y - 1.6))));
	paint *= mix(1.0, m.r, 0.7) * (0.75 + 0.5 * dot(brick, vec3(0.33)));
	// soot and streaks run down from above
	paint *= 1.0 - 0.28 * smoothstep(0.45, 0.8, noise(vec2(p.x * 2.6, p.y * 0.13))) * up;
	vec3 c = mix(paint, brick * 0.75, gone * 0.9);
	c *= mix(0.6, 1.0, smoothstep(0.0, 0.55, at.y + 0.25 * noise(p * 4.0)));
	ALBEDO = c;
	ROUGHNESS = mix(mix(0.42, 0.9, up), m.g, gone);
	AO = m.r;
	vec3 n = normalize(wn * (FRONT_FACING ? 1.0 : 1.0) + (u * r.x + v * r.y) * mix(0.55, 1.0, gone));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
