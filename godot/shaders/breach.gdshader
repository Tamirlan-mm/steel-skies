shader_type spatial;
// Broken steel round a shot hole, on the outside, in the light of day: grey and coarse where
// it was torn, blue-black where the round rubbed past.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float soot = 0.0;
varying vec3 own;
void vertex() { own = VERTEX; }
void fragment() {
	vec4 a = texture(grain, own.xy * 9.0 + own.zz * 5.0), b = texture(grain, own.yz * 31.0 + own.xx * 13.0);
	float n = a.g * 0.6 + b.r * 0.4;
	vec3 c = mix(vec3(0.075, 0.066, 0.060), vec3(0.46, 0.425, 0.385), smoothstep(0.30, 0.66, n));
	c = mix(c, vec3(0.050, 0.044, 0.040), smoothstep(0.1, 0.85, COLOR.r) * 0.85);
	c = mix(c, vec3(0.16, 0.085, 0.045), 0.35 * smoothstep(0.55, 0.75, b.g));
	ALBEDO = c * (1.0 - 0.7 * soot);
	METALLIC = 0.22;
	ROUGHNESS = mix(0.42, 0.75, n);
	NORMAL = normalize(NORMAL + (vec3(a.r, b.g, a.b) - 0.5) * 0.9);
}
