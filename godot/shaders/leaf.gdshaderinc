// Leaves on twig cards. The picture's own relief is laid over a normal that swells with the crown,
// so a card is never seen as a sheet; light comes through from behind.
#include "res://shaders/tanks.gdshaderinc"
#include "res://shaders/foliage.gdshaderinc"
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tint = vec3(1.0);
uniform float cut = 0.4;
uniform float grain = 1.0;
uniform float round_ : hint_range(0.0, 1.0) = 0.55;     // how much the crown's swell counts against the leaf's own face
instance uniform vec4 single = vec4(1.0);       // as in card.gdshader
varying vec3 own;
varying vec3 at;
#ifdef PIECE
uniform vec2 keep = vec2(-1000.0, 1000.0);
varying float grown;
#endif
void vertex() {
#ifdef PIECE
	grown = VERTEX.y;
#endif
	vec3 w = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float ph = COLOR.g * 6.28 + w.x * 0.21 + w.z * 0.17;
	float sway = UV2.y;
	VERTEX.x += (sin(TIME * 0.9 + w.x * 0.1 + w.z * 0.07) * 0.22 + 0.12) * sway;
	VERTEX += vec3(sin(TIME * 3.1 + ph), sin(TIME * 2.3 + ph * 1.7) * 0.6, cos(TIME * 2.7 + ph)) * 0.035 * sway;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 to = shoved(at);
	if (to != at) {
		VERTEX = (inverse(MODEL_MATRIX) * vec4(to, 1.0)).xyz;
		at = to;
	}
	vec4 mine = INSTANCE_CUSTOM.r > 0.0 ? INSTANCE_CUSTOM : single;
	own = mine.rgb;
	// a shell that has burst beside it leaves so much of its foliage
	if (fract(COLOR.g * 7.13) > mine.a) VERTEX = vec3(0.0);
}
void fragment() {
	if (in_tank(at)) discard;
#ifdef PIECE
	if (grown < keep.x || grown > keep.y) discard;
#endif
	vec4 t = texture(colour, UV);
	vec2 ux = dFdx(UV), uy = dFdy(UV);
	float gr;
	ALPHA = fl_cover(t.a, UV, vec2(textureSize(colour, 0)), ux, uy, grain, cut, 0.0, gr);
	ALPHA_SCISSOR_THRESHOLD = cut;
	ALPHA_ANTIALIASING_EDGE = cut * 0.75;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(colour, 0));
	vec3 crown = FRONT_FACING ? NORMAL : -NORMAL;
	// the card's own axes, from how the picture runs over the screen
	vec3 px = dFdx(VERTEX), py = dFdy(VERTEX);
	vec3 g = normalize(cross(py, px) + vec3(0.0, 0.0, 1e-12));
	g *= sign(dot(g, VIEW));
	vec3 a = cross(py, g), b = cross(g, px);
	vec3 u = a * ux.x + b * uy.x, v = a * ux.y + b * uy.y;
	float flip_ = sign(dot(cross(px, py), g));
	u = normalize(u * flip_ + vec3(1e-9));
	v = normalize(v * flip_ + vec3(1e-9));
	vec2 n = texture(relief, UV).rg * 2.0 - 1.0;
	vec3 face = normalize(u * n.x - v * n.y + g * sqrt(max(0.05, 1.0 - dot(n, n))));
	NORMAL = normalize(mix(face, crown, round_));
	vec3 c = t.rgb * tint * own * mix(0.86, 1.14, COLOR.g) * (1.0 + gr * 0.3);
	ALBEDO = c;
	ROUGHNESS = 0.62;
	SPECULAR = 0.16;
	BACKLIGHT = vec3(0.62, 0.70, 0.24) * COLOR.r;      // the renderer multiplies it by the leaf's own colour
	AO = COLOR.r;
	AO_LIGHT_AFFECT = 0.35;
}
