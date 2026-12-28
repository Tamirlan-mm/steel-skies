shader_type spatial;
// The Tiger from outside: painted atlas, a paint grain close by, and a baked table of
// how much sky every point sees (hull and turret each have their own, so the shade
// under the turret turns with it).
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D orm : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler3D sky_hull : filter_linear, repeat_disable;
uniform sampler3D sky_turret : filter_linear, repeat_disable;
uniform vec3 hull_lo;
uniform vec3 hull_size;
uniform vec3 turret_lo;
uniform vec3 turret_size;
uniform mat4 to_hull;
uniform mat4 to_turret;
uniform float is_turret = 0.0;
uniform float links = 0.0;
uniform float burn = 0.0;
uniform float dust = 0.35;
uniform vec3 dust_colour : source_color = vec3(0.47, 0.40, 0.30);
// what the lamps of the fighting compartment leave on the armour's own inner sides: the undersides
// of the lids, the cupola's roof, the walls round an opening. Baked with the lids shut
uniform sampler2D glow : hint_default_black, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 glow_by = vec3(0.0);
instance uniform float glow_on = 1.0;


// the slits: while the eye is inside, whatever stands in one of these boxes is cut away
uniform mat4 slit[10];
uniform float looking_out = 0.0;
bool in_slit(vec3 w) {
	if (looking_out < 0.5) return false;
	for (int i = 0; i < 10; i++) {
		vec3 q = abs((slit[i] * vec4(w, 1.0)).xyz);
		if (max(q.x, max(q.y, q.z)) < 1.0) return true;
	}
	return false;
}

#include "res://shaders/breach.gdshaderinc"

varying vec3 in_world;
varying vec3 at_hull;
varying vec3 at_turret;
varying vec3 n_hull;
varying vec3 n_turret;
varying vec3 own;
varying vec3 own_n;
varying float one;

void vertex() {
	vec4 w = MODEL_MATRIX * vec4(VERTEX, 1.0);
	in_world = w.xyz;
	vec3 n = normalize(mat3(MODEL_MATRIX) * NORMAL);
	at_hull = (to_hull * w).xyz;
	at_turret = (to_turret * w).xyz;
	n_hull = mat3(to_hull) * n;
	n_turret = mat3(to_turret) * n;
	one = fract(float(INSTANCE_ID) * 0.754877 + 0.31);
	own = VERTEX + fract(vec3(0.3719, 0.6187, 0.8303) * float(INSTANCE_ID)) * 2.0;
	own_n = NORMAL;
}

float hash(vec3 p) {
	p = fract(p * 0.3183099 + vec3(0.11, 0.17, 0.13));
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float noise(vec3 x) {
	vec3 i = floor(x), f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

float sky_at(sampler3D t, vec3 lo, vec3 size, vec3 p, vec3 n, float mine) {
	vec3 q = vec3(p.x, -p.z, p.y) - lo, w = q / size, r = size - q;
	if (any(lessThan(w, vec3(0.0))) || any(greaterThan(w, vec3(1.0)))) return 1.0;
	float e = mine > 0.5 ? q.y / 0.3 : min(min(min(q.x, r.x), min(q.y, r.y)), min(q.z, r.z)) / 0.45;
	vec4 s = textureLod(t, w, 0.0);
	return mix(1.0, clamp(s.x + dot(s.yzw * 2.0 - 1.004, vec3(n.x, -n.z, n.y)), 0.0, 1.0), smoothstep(0.0, 1.0, e));
}

vec4 grain_at(vec3 o, vec3 dx, vec3 dy) {
	vec3 a = abs(own_n), p = (own + o) * 4.0;
	return a.x > a.y && a.x > a.z ? textureGrad(grain, p.zy, dx.zy, dy.zy) : a.y > a.z ? textureGrad(grain, p.xz, dx.xz, dy.xz) : textureGrad(grain, p.xy, dx.xy, dy.xy);
}

void fragment() {
	if (in_slit(in_world)) discard;
	if (holes > 0 && breached(in_world, false)) discard;
	float edge = bare.w > 0.0 ? bared(in_world) : 0.0;
	if (edge > 0.98) discard;
	EMISSION = vec3(0.35, 0.75, 1.0) * edge * edge * 5.0;
	vec3 c = texture(colour, UV).rgb;
	vec3 m = texture(orm, UV).rgb;
	vec3 gx = dFdx(own), gy = dFdy(own);
	float near = 1.0 - smoothstep(1.2, 5.0, length(VERTEX));
	vec4 g = grain_at(vec3(0.0), gx * 4.0, gy * 4.0);
	c *= 1.0 + (g.g - 0.5) * 0.34 * near;
	if (glow_by.x > 0.0 && glow_on > 0.0) {
		float l = texture(glow, UV).r;
		EMISSION += c * l * l * glow_by * glow_on * mix(1.0, m.r, 0.45);
	}
	float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
	float soft = 1.0 - smoothstep(0.2, 0.5, m.b);
	float pad = soft * (1.0 - smoothstep(0.03, 0.07, lum));
	float rough = clamp(m.g * (1.0 + (g.b - 0.5) * 0.45 * near * (1.0 - pad)), 0.04, 1.0);
	rough = mix(rough, max(rough, 0.72), pad);
	float metal = m.b;
	c *= 1.0 + links * (one - 0.5) * vec3(-0.34, -0.42, -0.52);
	vec3 nh = normalize(n_hull), nt = normalize(n_turret);
	vec2 sky = vec2(sky_at(sky_hull, hull_lo, hull_size, at_hull + nh * 0.05, nh, 1.0 - is_turret), sky_at(sky_turret, turret_lo, turret_size, at_turret + nt * 0.05, nt, is_turret));
	// the dust of the road: on the running gear, on everything flat, in the corners
	float low = is_turret > 0.5 ? 0.0 : 1.0 - smoothstep(0.35, 1.35, at_hull.y);
	float lies = smoothstep(0.5, 0.95, nh.y) * 0.55;
	float n1 = noise(at_hull * vec3(7.0, 3.0, 7.0)) * 0.6 + noise(at_hull * 23.0) * 0.4;
	float d = dust * clamp(low * 0.95 + lies, 0.0, 1.0) * smoothstep(0.18, 0.78, n1 + (1.0 - m.r) * 0.5);
	c = mix(c, dust_colour * (0.8 + 0.4 * g.g), d);
	metal *= 1.0 - d;
	rough = mix(rough, 0.94, d);
	if (burn > 0.0) {
		float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
		float n = noise(at_hull * 1.7) * 0.65 + noise(at_hull * 6.3) * 0.35;
		c = mix(c, l * vec3(1.12, 0.98, 0.88), 0.55 * burn) * mix(1.0, mix(0.1, 0.42, n), burn);
		float r = smoothstep(0.52, 0.74, noise(at_hull * 3.1 + 7.0) * 0.7 + g.g * 0.3);
		c = mix(c, l * vec3(1.1, 0.45, 0.2), 0.5 * r * burn);
		rough = mix(rough, 0.95, burn);
		metal *= 1.0 - 0.8 * burn;
	}
	ALBEDO = c;
	ROUGHNESS = rough;
	METALLIC = metal;
	NORMAL_MAP = texture(relief, UV).rgb;
	AO = mix(1.0, m.r, 0.85) * sky.x * sky.y;
	AO_LIGHT_AFFECT = 0.0;
	SPECULAR = mix(0.5, 0.18, smoothstep(0.42, 0.7, rough));
}
