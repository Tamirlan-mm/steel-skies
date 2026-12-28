shader_type spatial;
// The T-34 of the old game: plain parts, painted here. Its tracks run round the belt and
// its wheels turn in the vertex stage.
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
uniform vec3 paint : source_color = vec3(0.30, 0.32, 0.20);
uniform float rough = 0.78;
uniform float metal = 0.0;
uniform int kind = 0;            // 0 plain, 1 belt, 2 wheels
uniform sampler2D path : filter_linear, repeat_enable;
uniform float perimeter = 1.0;
uniform float run_l = 0.0;       // m the track has run, left and right
uniform float run_r = 0.0;
uniform mat4 to_hull;
uniform float burn = 0.0;
uniform float dust = 0.5;
uniform float worn = 1.0;
uniform bool vertex_paint = false;
varying vec3 own;
varying vec3 at;
#include "res://shaders/breach.gdshaderinc"
varying vec3 in_world;
varying vec3 n_own;

void vertex() {
	own = VERTEX;
	n_own = NORMAL;
	float run = VERTEX.x > 0.0 ? run_l : run_r;
	if (kind == 1) {
		// UV: metres along the belt, height above it; the path holds (z, y, normal z, normal y)
		vec4 p0 = texture(path, vec2(fract(UV.x / perimeter) + 0.5 / 1024.0, 0.5));
		vec4 p1 = texture(path, vec2(fract((UV.x - run) / perimeter) + 0.5 / 1024.0, 0.5));
		vec2 n0 = normalize(p0.zw), n1 = normalize(p1.zw);
		VERTEX.zy = p1.xy + n1 * UV.y;
		float c = dot(n0, n1), s = n0.x * n1.y - n0.y * n1.x;
		NORMAL.zy = vec2(NORMAL.z * c - NORMAL.y * s, NORMAL.z * s + NORMAL.y * c);
	} else if (kind == 2) {
		float a = run / UV2.x;
		float s = sin(a), c = cos(a);
		vec2 d = VERTEX.yz - UV;
		VERTEX.yz = UV + vec2(d.x * c - d.y * s, d.x * s + d.y * c);
		NORMAL.yz = vec2(NORMAL.y * c - NORMAL.z * s, NORMAL.y * s + NORMAL.z * c);
	}
	in_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	at = (to_hull * vec4(in_world, 1.0)).xyz;
}

float hash(vec3 p) { p = fract(p * 0.3183099 + vec3(0.11, 0.17, 0.13)); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) {
	vec3 i = floor(x), f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void fragment() {
	if (holes > 0 && breached(in_world, false)) discard;
	float edge = bare.w > 0.0 ? bared(in_world) : 0.0;
	if (edge > 0.98) discard;
	EMISSION = vec3(0.35, 0.75, 1.0) * edge * edge * 5.0;
	vec3 c = vertex_paint ? COLOR.rgb : paint;
	float n = noise(own * 2.1) * 0.5 + noise(own * 9.0) * 0.3 + noise(own * 37.0) * 0.2;
	float fine = noise(own * 120.0);
	c *= 0.78 + 0.44 * n;
	float r = clamp(rough + (n - 0.5) * 0.25, 0.1, 1.0);
	float m = metal;
	// rubbed through to the metal here and there, streaked below
	float rub = worn * smoothstep(0.80, 0.86, noise(own * 48.0) * 0.55 + noise(own * 6.0) * 0.45);
	c = mix(c, vec3(0.16, 0.15, 0.14), rub);
	m = mix(m, 0.8, rub);
	float streak = smoothstep(0.62, 0.8, noise(own * vec3(16.0, 1.3, 16.0))) * (1.0 - abs(n_own.y)) * 0.35 * worn;
	c = mix(c, c * vec3(0.62, 0.52, 0.42), streak);
	float low = 1.0 - smoothstep(0.3, 1.3, at.y);
	float d = dust * clamp(low + smoothstep(0.6, 0.95, n_own.y) * 0.5, 0.0, 1.0) * smoothstep(0.2, 0.8, n + 0.12);
	c = mix(c, vec3(0.19, 0.135, 0.08) * (0.7 + 0.6 * fine), d);
	r = mix(r, 0.95, d);
	m *= 1.0 - d;
	if (burn > 0.0) {
		float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
		c = mix(c, vec3(l) * mix(0.12, 0.5, n), burn);
		c = mix(c, l * vec3(1.0, 0.42, 0.2), 0.45 * burn * smoothstep(0.5, 0.7, noise(own * 3.3 + 5.0)));
		r = mix(r, 0.96, burn);
		m *= 1.0 - 0.8 * burn;
	}
	ALBEDO = c;
	ROUGHNESS = r;
	METALLIC = m;
	SPECULAR = 0.35;
	AO = mix(0.45, 1.0, smoothstep(0.1, 1.1, at.y));
}
