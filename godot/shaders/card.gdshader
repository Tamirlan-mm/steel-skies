shader_type spatial;
// A far tree: one upright picture turned to the eye. Eight looks round the tree lie side by side; the two
// nearest are mixed, each pushed along its own depth so that they fall on one another.
// relief: r g = the normal in the look's own axes, b = depth, a = share of the sky.
render_mode cull_disabled, specular_disabled, depth_prepass_alpha, alpha_to_coverage;
#include "res://shaders/foliage.gdshaderinc"
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tint = vec3(1.0);
uniform float many = 1.0;         // shapes one above the other in the picture (kit.json: many)
uniform float cut = 0.4;
uniform float grain = 0.6;
const float LOOKS = 8.0;
instance uniform vec4 single = vec4(1.0);       // one that stands alone (Growth.scatter) has here what a group has in INSTANCE_CUSTOM
varying vec3 own;
varying flat vec3 turn_;      // the look before, the look after, how far between
varying flat vec4 axes;       // the tree's own x and z axis on the ground
varying float sky_;
varying float green_;
varying flat vec2 metres;
void vertex() {
	vec3 foot = (MODEL_MATRIX * vec4(VERTEX.x - (UV.x - 0.5) * UV2.x, 0.0, VERTEX.z, 1.0)).xyz;
	float up = VERTEX.y;
	vec3 to = CAMERA_POSITION_WORLD - foot;
	if (PROJECTION_MATRIX[3][3] > 0.5) to = vec3(INV_VIEW_MATRIX[2].x, 0.0, INV_VIEW_MATRIX[2].z);   // the sun's own picture
	to.y = 0.0;
	to = normalize(to + vec3(1e-5, 0.0, 0.0));
	vec2 ax = normalize(MODEL_MATRIX[0].xz), az = normalize(MODEL_MATRIX[2].xz);
	float a = atan(dot(to.xz, ax), dot(to.xz, az)) / 6.2831853 * LOOKS;
	a += a < 0.0 ? LOOKS : 0.0;
	turn_ = vec3(mod(floor(a), LOOKS), mod(floor(a) + 1.0, LOOKS), fract(a));
	axes = vec4(ax, az);
	float sx = length(MODEL_MATRIX[0].xyz), sy = length(MODEL_MATRIX[1].xyz);
	vec3 right = vec3(to.z, 0.0, -to.x);
	vec3 w = foot + right * (UV.x - 0.5) * UV2.x * sx + vec3(0.0, up * sy, 0.0);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
	NORMAL = normalize((inverse(MODEL_MATRIX) * vec4(to, 0.0)).xyz);
	own = (INSTANCE_CUSTOM.r > 0.0 ? INSTANCE_CUSTOM : single).rgb;
	metres = UV2;
}
void look(float k, float off, vec2 uv, vec2 dx, vec2 dy, out vec4 c, out vec4 n) {
	// one step along the depth: the picture was taken `off` turns of the head away
	float d = textureGrad(relief, vec2((k + uv.x) / LOOKS, uv.y), dx, dy).b - 0.5;
	float x = clamp(uv.x + d * off, 0.004, 0.996);
	vec2 q = vec2((k + x) / LOOKS, uv.y);
	c = textureGrad(colour, q, dx, dy);
	n = textureGrad(relief, q, dx, dy);
}
vec3 out_(float k, vec2 n) {
	float a = k / LOOKS * 6.2831853;
	vec2 f = axes.xy * sin(a) + axes.zw * cos(a);          // to the eye that took it
	return vec3(f.y, 0.0, -f.x) * n.x + vec3(0.0, n.y, 0.0) + vec3(f.x, 0.0, f.y) * sqrt(max(0.02, 1.0 - dot(n, n)));
}
void fragment() {
	vec4 c0, c1, n0, n1;
	float step_ = 6.2831853 / LOOKS;
	vec2 dx = dFdx(UV) * vec2(1.0 / LOOKS, 1.0), dy = dFdy(UV) * vec2(1.0 / LOOKS, 1.0);
	look(turn_.x, sin(turn_.z * step_), UV, dx, dy, c0, n0);
	look(turn_.y, -sin((1.0 - turn_.z) * step_), UV, dx, dy, c1, n1);
	float k = smoothstep(0.36, 0.64, turn_.z);
	float a = mix(c0.a, c1.a, k);
	vec3 c = mix(c0.rgb * c0.a, c1.rgb * c1.a, k) / max(a, 0.01);
	vec4 m = mix(n0, n1, k);
	float gr;
	float tall = float(textureSize(colour, 0).y);
	vec2 px = vec2(metres.x / metres.y * tall / many, tall);       // square grains, whatever shape the cell has
	ALPHA = fl_cover(a, vec2(UV.x + turn_.x * 0.37, UV.y), px, dFdx(UV), dFdy(UV), grain, cut, 3.0, gr);
	ALPHA_SCISSOR_THRESHOLD = cut;
	ALPHA_ANTIALIASING_EDGE = cut * 0.75;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(colour, 0)) * vec2(1.0 / LOOKS, 1.0);
	vec3 n = mix(out_(turn_.x, n0.rg * 2.0 - 1.0), out_(turn_.y, n1.rg * 2.0 - 1.0), k);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	sky_ = m.a;
	float sky = 0.34 + 0.66 * m.a;
	c *= tint * own * (1.0 + gr * 0.6);
	ALBEDO = c;
	ROUGHNESS = 0.62;
	green_ = smoothstep(0.12, 0.35, (max(c.g, c.r) - min(c.b, c.r)) / max(c.g, 0.02));      // bark lets nothing through
	BACKLIGHT = vec3(0.62, 0.70, 0.24) * sky * green_;
	AO = sky;
	AO_LIGHT_AFFECT = 0.35;
}
void light() {
	// leaf.gdshader's light; the crown's own shade, which there comes from the shadow map, is read from how much
	// sky a place sees and how it faces the sun
	float nl = dot(NORMAL, LIGHT);
	float d = max(0.0, (nl + ROUGHNESS) / ((1.0 + ROUGHNESS) * (1.0 + ROUGHNESS)));
	float sun = LIGHT_IS_DIRECTIONAL ? mix(0.06, 1.0, smoothstep(0.3, 0.95, sky_) * smoothstep(-0.6, 0.7, nl)) * mix(0.55, 1.0, green_) : 1.0;
	DIFFUSE_LIGHT += (d + (1.0 - d) * BACKLIGHT) * LIGHT_COLOR * ATTENUATION * sun / PI;
}
