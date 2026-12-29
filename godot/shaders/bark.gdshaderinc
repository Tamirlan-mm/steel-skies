// Bark of two ages: rough below, young above (COLOR.b), and twigs in their own colour (COLOR.g).
#include "res://shaders/tanks.gdshaderinc"
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D young : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D young_relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool two = false;                 // has a young bark of its own
uniform vec3 twig : source_color = vec3(0.55, 0.5, 0.48);
uniform vec3 tint = vec3(1.0);
varying vec3 at;
#ifdef PIECE
uniform vec2 keep = vec2(-1000.0, 1000.0);        // a broken tree is drawn in two pieces, each from here to there
varying vec3 grown;
#endif
void vertex() {
#ifdef PIECE
	grown = VERTEX;
#endif
	VERTEX.x += (sin(TIME * 0.9 + MODEL_MATRIX[3].x * 0.1 + MODEL_MATRIX[3].z * 0.07) * 0.22 + 0.12) * UV2.y;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	if (in_tank(at)) discard;
#ifdef PIECE
	if (grown.y < keep.x || grown.y > keep.y) discard;
#endif
	vec3 c = texture(colour, UV).rgb;
	vec2 n = texture(relief, UV).rg * 2.0 - 1.0;
	if (two) {
		// the old bark climbs in tongues, along its own ridges
		float k = smoothstep(0.35, 0.65, COLOR.b + (0.5 - dot(c, vec3(0.6))) * 0.5 * (1.0 - abs(COLOR.b * 2.0 - 1.0)) + sin(UV.x * 18.85) * 0.12 * (1.0 - abs(COLOR.b * 2.0 - 1.0)));
		c = mix(c, texture(young, UV).rgb, k);
		n = mix(n, texture(young_relief, UV).rg * 2.0 - 1.0, k);
	}
	c *= mix(vec3(1.0), twig, COLOR.g);
	vec3 px = dFdx(VERTEX), py = dFdy(VERTEX);
	vec2 ux = dFdx(UV), uy = dFdy(UV);
	vec3 a = cross(py, NORMAL), b = cross(NORMAL, px);
	float s = sign(dot(cross(px, py), NORMAL));
	vec3 u = a * ux.x + b * uy.x, v = a * ux.y + b * uy.y;
	NORMAL = normalize(NORMAL + (normalize(u * s + vec3(1e-9)) * n.x + normalize(v * s + vec3(1e-9)) * n.y) * (1.0 - COLOR.g));
	ALBEDO = c * tint;
	ROUGHNESS = 0.92;
	SPECULAR = 0.2;
	AO = COLOR.r;
	AO_LIGHT_AFFECT = 0.2;
}
