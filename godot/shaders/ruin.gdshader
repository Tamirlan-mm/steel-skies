shader_type spatial;
// A house that has been hit, out of its own logs, boards and slabs of roof (view/timber.gd). Where every piece is now
// stands in a small picture, so a whole house falls down as one mesh. Shot holes are left out here and show the torn
// wood round them; round a breach it is burnt; and under a roof it is dark.
render_mode cull_disabled;
#include "res://shaders/torn.gdshaderinc"
const int HOLES = 24;
const int BURNT = 8;
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D arm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D poses : filter_nearest, repeat_disable;       // two rows to 512 pieces: where it is and how it shows; how it is turned
uniform vec3 tint = vec3(1.0);
uniform float size = 1.0;
uniform float rough = 1.0;
uniform float deep = 1.0;
uniform float cut = 0.0;                      // straw at the eaves is cut out of its picture
uniform bool torn = false;                    // fresh broken wood, no picture
uniform int holes = 0;
uniform vec4 hole[HOLES];                     // where, and how wide
uniform vec4 hole_way[HOLES];                 // the way of the round, and how far the wood is torn round it
uniform vec4 hole_grain[HOLES];               // the way of the logs there
uniform int burns = 0;
uniform vec4 burn[BURNT];                     // where, and how far
uniform float gloom = 1.0;                    // 1: the roof is on
uniform float dusty = 0.0;                    // what has come down is grey with it
varying vec3 own;                             // in the house as it stood
varying float inner;
varying float charred;

vec3 turn(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }

void vertex() {
	int id = int(CUSTOM0.x + 0.5);
	ivec2 c = ivec2(id % 512, id / 512 * 2);
	vec4 p = texelFetch(poses, c, 0);
	vec4 q = texelFetch(poses, c + ivec2(0, 1), 0);
	own = VERTEX;
	inner = 1.0 - COLOR.a;
	charred = fract(p.w);
	if (p.w < 0.5) VERTEX = vec3(0.0, -1000.0, 0.0);
	else {
		VERTEX = turn(q, VERTEX) + p.xyz;
		NORMAL = turn(q, NORMAL);
	}
}

void fragment() {
	vec3 n = NORMAL;             // turned to the eye already
	float in_ = FRONT_FACING || torn ? inner : max(inner, 0.85);
	vec3 c;
	float r = rough;
	float ao = 1.0;
	if (torn) {
		c = fresh(UV) * mix(0.35, 1.0, COLOR.r);
		r = 0.95;
	} else {
		vec2 uv = UV / size;
		vec4 t = texture(colour, uv);
		if (cut > 0.0 && t.a < cut) discard;
		c = t.rgb * COLOR.rgb * tint;
		vec3 m = texture(arm, uv).rgb;
		r = m.g * rough;
		ao = m.r;
		vec2 e = (texture(relief, uv).rg * 2.0 - 1.0) * deep;
		vec3 px = dFdx(VERTEX), py = dFdy(VERTEX);
		vec2 ux = dFdx(uv), uy = dFdy(uv);
		vec3 a = cross(py, n), b = cross(n, px);
		float s = sign(dot(cross(px, py), n));
		vec3 u = a * ux.x + b * uy.x, v = a * ux.y + b * uy.y;
		n = normalize(n + normalize(u * s + vec3(1e-9)) * e.x - normalize(v * s + vec3(1e-9)) * e.y);
	}
	float light_in = 0.0;
	for (int i = 0; i < holes; i++) {
		vec3 d = own - hole[i].xyz;
		float along = dot(d, hole_way[i].xyz);
		if (abs(along) > 0.42) continue;
		vec3 off = d - hole_way[i].xyz * along;
		float g = dot(off, hole_grain[i].xyz);
		vec3 cross_ = off - hole_grain[i].xyz * g;
		float far = length(cross_);
		float ang = atan(dot(cross(cross_, hole_grain[i].xyz), hole_way[i].xyz), g);
		float k = float(i) * 7.7;
		float jag = 0.78 + 0.34 * noise(vec2(ang * 2.4 + k, k)) + 0.18 * noise(vec2(ang * 8.0, k + 3.0));
		if (length(vec2(g * 0.62, far)) < hole[i].w * jag) discard;
		if (torn) continue;
		// the skin of the wood has flown off in strips along the grain
		float strip = 0.45 + 1.25 * noise(vec2(far * sign(ang) * 42.0 + k, k + 9.0));
		float w = hole_way[i].w;
		float bare = 1.0 - smoothstep(0.86, 1.0, length(vec2(g / (w * 1.9 * strip), far / (w * 0.62))));
		if (bare > 0.0) {
			vec3 f = fresh(vec2(far * sign(ang) + k, g)) * mix(0.45, 1.0, smoothstep(hole[i].w * 0.9, hole[i].w * 2.0, length(off)));
			c = mix(c, f * mix(1.0, 0.75, in_), bare);
			r = mix(r, 0.95, bare);
		}
	}
	for (int i = 0; i < burns; i++) {
		float d = distance(own, burn[i].xyz);
		float w = 0.75 + 0.5 * noise(own.xz * 3.1 + own.y * 4.7 + float(i));
		c *= mix(0.16, 1.0, smoothstep(burn[i].w * 0.35 * w, burn[i].w * w, d));
		light_in = max(light_in, 1.0 - smoothstep(burn[i].w * 0.6, burn[i].w * 2.6, d));
	}
	c *= 1.0 - 0.9 * charred;
	// what sky there is under a roof comes through the breach
	float dark = in_ * gloom * (1.0 - 0.72 * light_in);
	if (dusty > 0.0) {
		float up = (INV_VIEW_MATRIX * vec4(n, 0.0)).y;
		c = mix(c, vec3(0.30, 0.26, 0.205), dusty * smoothstep(-0.2, 0.9, up) * (0.35 + 0.65 * noise(own.xz * 5.0 + own.y * 9.0)));
	}
	ALBEDO = c;
	NORMAL = n;
	ROUGHNESS = r;
	SPECULAR = torn ? 0.12 : 0.3;
	AO = ao * mix(1.0, 0.07, dark);
	AO_LIGHT_AFFECT = 0.25 * dark;
}
