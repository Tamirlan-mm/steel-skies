shader_type spatial;
// Skin, cloth and leather of the man in the hatch. COLOR: the paint; UV.x: how much sky the place sees; UV.y: roughness.
render_mode cull_disabled;

varying vec3 at;

float hash(vec3 p) { return fract(sin(dot(floor(p), vec3(127.1, 311.7, 74.7))) * 43758.5453); }

void vertex() { at = VERTEX; }

void fragment() {
	// the weave, gone long before it could flicker
	float near = 1.0 - smoothstep(1.0, 4.0, length(VERTEX));
	float cloth = step(0.7, UV.y);
	ALBEDO = COLOR.rgb * (1.0 + cloth * near * 0.35 * (hash(at * 900.0) - 0.5)) * mix(0.55, 1.0, UV.x);
	ROUGHNESS = UV.y;
	SPECULAR = mix(0.45, 0.2, cloth);
	AO = UV.x;
	AO_LIGHT_AFFECT = 0.35;
	SSS_STRENGTH = (1.0 - cloth) * step(0.5, UV.y) * step(0.1, COLOR.r) * 0.25;
}
