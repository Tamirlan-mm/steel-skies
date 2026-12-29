shader_type spatial;
// Wood from afar: every tree of the piece is one upright card turned to the eye, over a dark body.
// Vertex data: uv; uv2 = (metres from the card's own middle, phase); colour r = light, g = phase, b = shade of green.
// relief: r g = the normal in the card's own axes, b = depth, a = share of the sky.
render_mode cull_disabled, specular_disabled, depth_prepass_alpha, alpha_to_coverage;
#include "res://shaders/foliage.gdshaderinc"
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tint = vec3(1.0);
uniform float cut = 0.4;
uniform float grain = 0.6;
varying float sky_;
varying float green_;
varying vec3 way;
void vertex() {
	vec3 foot = (MODEL_MATRIX * vec4(VERTEX.x - UV2.x, VERTEX.y, VERTEX.z, 1.0)).xyz;
	vec3 to = CAMERA_POSITION_WORLD - foot;
	if (PROJECTION_MATRIX[3][3] > 0.5) to = vec3(INV_VIEW_MATRIX[2].x, 0.0, INV_VIEW_MATRIX[2].z);
	to.y = 0.0;
	to = normalize(to + vec3(1e-5, 0.0, 0.0));
	way = to;
	if (abs(UV2.x) > 0.001) {
		vec3 w = foot + vec3(to.z, 0.0, -to.x) * UV2.x * length(MODEL_MATRIX[0].xyz);
		VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
		NORMAL = normalize((inverse(MODEL_MATRIX) * vec4(to, 0.0)).xyz);
	}
}
void fragment() {
	vec4 c = texture(colour, UV), n = texture(relief, UV);
	float gr;
	ALPHA = fl_cover(c.a, UV, vec2(textureSize(colour, 0)), dFdx(UV), dFdy(UV), grain, cut, 3.0, gr);
	ALPHA_SCISSOR_THRESHOLD = cut;
	ALPHA_ANTIALIASING_EDGE = cut * 0.75;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(colour, 0));
	vec2 m = n.rg * 2.0 - 1.0;
	vec3 w = normalize(way);
	vec3 up = vec3(w.z, 0.0, -w.x) * m.x + vec3(0.0, m.y, 0.0) + w * sqrt(max(0.02, 1.0 - dot(m, m)));
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
	sky_ = n.a * COLOR.r;
	float sky = 0.34 + 0.66 * sky_;
	vec3 own = mix(vec3(0.82, 0.92, 0.95), vec3(1.16, 1.06, 0.90), COLOR.b) * mix(0.88, 1.12, COLOR.g);
	c.rgb *= tint * own * (1.0 + gr * 0.6) * mix(0.55, 1.0, COLOR.r);
	ALBEDO = c.rgb;
	ROUGHNESS = 0.62;
	green_ = smoothstep(0.12, 0.35, (max(c.g, c.r) - min(c.b, c.r)) / max(c.g, 0.02));
	BACKLIGHT = vec3(0.62, 0.70, 0.24) * sky * green_;
	AO = sky;
	AO_LIGHT_AFFECT = 0.35;
}
void light() {
	float nl = dot(NORMAL, LIGHT);
	float d = max(0.0, (nl + ROUGHNESS) / ((1.0 + ROUGHNESS) * (1.0 + ROUGHNESS)));
	float sun = LIGHT_IS_DIRECTIONAL ? mix(0.06, 1.0, smoothstep(0.3, 0.95, sky_) * smoothstep(-0.6, 0.7, nl)) * mix(0.55, 1.0, green_) : 1.0;
	DIFFUSE_LIGHT += (d + (1.0 - d) * BACKLIGHT) * LIGHT_COLOR * ATTENUATION * sun / PI;
}
