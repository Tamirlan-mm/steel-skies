shader_type spatial;
// Inside the Tiger the light is baked, in three layers: the lamps, the day through the
// slits with the lids shut, the day through open lids. The game sets how strong each is.
render_mode unshaded;
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D orm : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D light : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 layers;
uniform vec3 lamps = vec3(1.0, 0.86, 0.66);
uniform vec3 shut = vec3(0.8, 0.9, 1.0);
uniform vec3 open = vec3(0.0);
uniform float haze = 0.0;

// the slits: while the eye is inside, whatever stands in one of these boxes is cut away
uniform mat4 slit[8];
uniform float looking_out = 0.0;
bool in_slit(vec3 w) {
	if (looking_out < 0.5) return false;
	for (int i = 0; i < 8; i++) {
		vec3 q = abs((slit[i] * vec4(w, 1.0)).xyz);
		if (max(q.x, max(q.y, q.z)) < 1.0) return true;
	}
	return false;
}
// seen from outside through the hatches: by the gun's mask, where the turret has a gap over
// it and round the trunnions, the lamps hung inside must not shine through
uniform mat4 ring;
uniform float from_outside = 0.0;
varying vec3 own;
varying vec3 in_world;
void vertex() {
	own = VERTEX;
	in_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	if (in_slit(in_world)) discard;
	vec3 c = texture(colour, UV).rgb;
	vec3 m = texture(orm, UV).rgb;
	vec3 l = texture(light, UV).rgb;
	l = l * l * layers;
	vec3 e = lamps * l.x + shut * l.y + open * l.z;
	float g = texture(grain, own.xz * 4.0 + own.yy).g;
	c *= 1.0 + (g - 0.5) * 0.2;
	vec3 lit = c * e * mix(1.0, m.r, 0.45);
	float far = length(VERTEX);
	lit = mix(lit, vec3(0.32, 0.31, 0.29) * (e * 0.25 + 0.03), clamp(haze * (1.0 - exp(-far * 1.6)), 0.0, 0.85));
	if (from_outside > 0.5) {
		vec3 t = (ring * vec4(in_world, 1.0)).xyz;
		lit *= mix(1.0, 0.03, smoothstep(0.20, 0.70, t.z) * smoothstep(0.02, 0.10, t.y));
	}
	ALBEDO = lit;
}
