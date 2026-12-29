shader_type spatial;
// The faces, figures and pointers of the instruments and the belts of the machine guns: small
// things of their own in the baked inside, lit by what the bake left on the place they are in.
render_mode unshaded;
uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 lamps = vec3(1.0, 0.86, 0.66);
uniform vec3 shut = vec3(0.8, 0.9, 1.0);
uniform vec3 open = vec3(0.0);
uniform float haze = 0.0;
uniform float study = 0.0;
uniform vec4 drum;                      // where the figures of the counters are in the picture
uniform vec4 order;                     // the gyro's two rings, unrolled
uniform vec4 course;
uniform vec4 window;                    // half its width, the ring's radius and an hour in the same units; where the two meet
#include "res://shaders/breach.gdshaderinc"
instance uniform vec3 baked = vec3(0.3, 0.0, 0.01);
instance uniform int kind = 0;          // 0 a picture, 1 a counter's drum, 2 the gyro's window, 4 metal
instance uniform vec4 state = vec4(0.0);  // 1: the figure; 2: both courses in hours
instance uniform vec3 glow = vec3(0.0);
varying vec3 in_world;
void vertex() { in_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	if (holes > 0 && breached(in_world, true)) discard;
	vec3 c = COLOR.rgb;
	float shade = 1.0;
	if (kind == 1) c = texture(picture, drum.xy + drum.zw * vec2(UV.x, (state.x + UV.y) / 11.0)).rgb * (1.0 - 1.6 * (UV.y - 0.5) * (UV.y - 0.5));
	else if (kind == 2) {
		float s = clamp((UV.x * 2.0 - 1.0) * window.x / window.y, -1.0, 1.0);
		float off = asin(s) * window.y / window.z;
		bool up = UV.y < window.w;
		vec4 r = up ? order : course;
		float u = -((up ? state.x : state.y) - off) / 12.0;
		vec2 at = r.xy + r.zw * vec2(fract(u), up ? UV.y / window.w : (UV.y - window.w) / (1.0 - window.w));
		vec2 dx = vec2(dFdx(off) / 12.0, dFdx(UV.y) * r.w * 2.0), dy = vec2(dFdy(off) / 12.0, dFdy(UV.y) * r.w * 2.0);
		c = textureGrad(picture, at, dx, dy).rgb;
		shade = sqrt(1.0 - s * s);
	} else if (kind != 4) c = texture(picture, UV).rgb * COLOR.rgb;
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	if (kind == 4) shade = 0.42 + 0.58 * max(0.0, 0.25 + 0.75 * n.y);
	vec3 e = lamps * baked.x + shut * baked.y + open * baked.z;
	vec3 lit = c * e * shade;
	vec3 h = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz + VIEW);
	float shine = pow(max(dot(normalize(NORMAL), h), 0.0), kind == 4 ? 18.0 : 60.0);
	lit += lamps * baked.x * shine * (kind == 4 ? 0.9 * c : vec3(0.05));
	lit += glow;
	lit = mix(lit, vec3(0.32, 0.31, 0.29) * (e * 0.25 + 0.03), clamp(haze * (1.0 - exp(-length(VERTEX) * 1.6)), 0.0, 0.85));
	if (study > 0.0) lit = max(lit, study * c * (0.10 + 0.42 * abs(dot(normalize(NORMAL), normalize(VIEW)))));
	ALBEDO = lit;
}
