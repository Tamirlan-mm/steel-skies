shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/land.gdshaderinc"

// layers: 0 grass, 1 meadow, 2 dry, 3 soil, 4 forest, 5 road, 6 mud, 7 rock
uniform sampler2DArray tex_ch : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray tex_nr : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 mean[8];
uniform bool far = false;
uniform sampler2D far_height : filter_linear, repeat_disable;
varying vec3 world;

float far_y(vec2 p) { return textureLod(far_height, (p / 16.0 + 256.5) / 513.0, 0.0).r; }

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX.x, 0.0, VERTEX.z, 1.0)).xyz;
	if (far) {
		world.y = far_y(world.xz);
		NORMAL = normalize(vec3(far_y(world.xz - vec2(16, 0)) - far_y(world.xz + vec2(16, 0)), 32.0, far_y(world.xz - vec2(0, 16)) - far_y(world.xz + vec2(0, 16))));
	} else {
		world.y = land_y(world.xz) + VERTEX.y;
		NORMAL = vec3(0, 1, 0);
	}
	VERTEX.y = world.y;
}

struct Layer { vec3 c; float h; vec2 n; float r; };

Layer look(int k, vec2 p, float size, vec3 tint) {
	// the photo twice, turned and at another size, so its tile is never seen
	vec2 a = p / size, b = mat2(vec2(0.819, 0.574), vec2(-0.574, 0.819)) * p / (size * 3.7) + 0.37;
	vec4 ca = texture(tex_ch, vec3(a, float(k))), cb = texture(tex_ch, vec3(b, float(k)));
	vec3 na = texture(tex_nr, vec3(a, float(k))).rgb;
	Layer l;
	l.c = mix(ca.rgb, ca.rgb * cb.rgb / mean[k], 0.55) / mean[k] * tint;
	l.h = ca.a * 0.7 + cb.a * 0.3;
	l.n = na.xy * 2.0 - 1.0;
	l.r = na.b;
	return l;
}
Layer blend(Layer a, Layer b, float t, float sharp) {
	float k = clamp((t * (1.0 + sharp) - sharp * 0.5) + (b.h - a.h) * sharp, 0.0, 1.0) * step(0.001, t);
	k = mix(k, 1.0, step(0.999, t));
	Layer o;
	o.c = mix(a.c, b.c, k); o.h = mix(a.h, b.h, k); o.n = mix(a.n, b.n, k); o.r = mix(a.r, b.r, k);
	return o;
}

void fragment() {
	vec2 p = world.xz;
	float dist = length(CAMERA_POSITION_WORLD - world);
	vec3 n;
	Layer g;
	if (far) {
		n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
		// fields without end: strips and squares, woods on the slopes
		vec2 q = p + (vec2(vnoise(p * 0.004), vnoise(p * 0.004 + 9.0)) - 0.5) * 260.0;
		vec2 cell = floor(q / vec2(170.0, 120.0));
		float h = hash21(cell);
		int k = h < 0.42 ? 0 : h < 0.56 ? 1 : h < 0.68 ? 2 : h < 0.76 ? 3 : 4;
		vec2 e = abs(fract(q / vec2(170.0, 120.0)) - 0.5) * vec2(170.0, 120.0);
		float hedge = smoothstep(4.0, 1.5, min(85.0 - e.x, 60.0 - e.y));
		g = look(k == 3 ? 3 : k == 0 ? 0 : 2, p, 23.0, crop_colour(k) * (0.8 + 0.4 * hash21(cell + 3.0)));
		g.c = mix(g.c, vec3(0.022, 0.036, 0.012), hedge);
	} else {
		vec2 uv = land_uv(p);
		vec4 a = texture(land_a, uv);
		vec2 warp = (vec2(vnoise(p * 0.7), vnoise(p * 0.7 + 5.0)) - 0.5) * 1.6;
		vec4 b = texture(land_b, land_uv(p + warp));
		int crop = int(b.r * 255.0 / 40.0 + 0.5);
		float e = dist < 60.0 ? 0.8 : 2.0;
		n = land_normal(p, e);
		vec3 tint = pasture_tint(p, b.a);
		Layer grass = look(0, p, 2.4, crop_colour(0) * tint);
		g = grass;
		float row_a = b.b * 3.14159;
		float across = dot(p, vec2(cos(row_a + 1.5708), sin(row_a + 1.5708)));
		float inner = smoothstep(0.03, 0.12, b.g);
		if (crop == 1 || crop == 2) {
			Layer s = look(2, p, 2.6, crop_colour(crop) * mix(0.85, 1.12, b.a) * (0.9 + 0.2 * vnoise(p * 0.09)));
			float row = 0.5 + 0.5 * sin(across * 6.2832 / (crop == 1 ? 0.17 : 0.24));
			s.c *= mix(1.0, 0.72 + 0.5 * row, 1.0 - smoothstep(12.0, 45.0, dist));
			g = blend(g, s, inner, 0.6);
		} else if (crop == 3) {
			Layer s = look(3, p, 2.8, crop_colour(3) * mix(0.85, 1.15, b.a));
			float w = across * 6.2832 / 0.75;
			float fade = 1.0 - smoothstep(40.0, 160.0, dist);
			s.c *= mix(1.0, 0.68 + 0.6 * (0.5 + 0.5 * sin(w)), fade);
			s.n += vec2(cos(row_a + 1.5708), sin(row_a + 1.5708)) * cos(w) * 0.55 * fade * vec2(-1.0, 1.0);
			g = blend(g, s, inner, 0.5);
		} else if (crop == 4) {
			g = blend(g, look(2, p, 3.1, crop_colour(4) * tint), inner * (0.45 + 0.4 * vnoise(p * 0.3)), 0.8);
		}
		g = blend(g, look(4, p, 3.4, vec3(0.085, 0.062, 0.030)), smoothstep(0.25, 0.8, a.a), 0.8);
		g = blend(g, look(3, p, 3.0, vec3(0.135, 0.092, 0.056)), smoothstep(0.18, 0.75, a.r + (vnoise(p * 0.8) - 0.5) * 0.35), 0.9);
		g = blend(g, look(7, p, 6.0, vec3(0.24, 0.21, 0.165)), smoothstep(0.35, 0.8, a.g), 0.9);
		float d = a.b * 16.0 + (vnoise(p * 0.9) - 0.5) * 0.9;
		float road = 1.0 - smoothstep(2.5, 3.5, d);
		Layer r = look(5, p, 2.7, vec3(0.255, 0.205, 0.145) * (0.85 + 0.3 * vnoise(p * 0.35)));
		float rut = smoothstep(0.34, 0.1, abs(a.b * 16.0 - 0.95));
		r.c *= 1.0 - 0.22 * rut;
		float strip = smoothstep(0.42, 0.12, a.b * 16.0) * smoothstep(0.35, 0.62, vnoise(p * 1.7));
		r = blend(r, grass, strip * 0.85, 0.7);
		g = blend(g, r, road, 0.9);
		// where tracks have gone and shells have landed
		vec4 t = texture(land_trail, uv);
		vec2 o = vec2(1.0 / 4096.0, 0.0);
		vec2 slope = vec2(texture(land_trail, uv + o.xy).r - texture(land_trail, uv - o.xy).r, texture(land_trail, uv + o.yx).r - texture(land_trail, uv - o.yx).r);
		Layer m = look(6, p, 2.2, vec3(0.120, 0.084, 0.052));
		g = blend(g, m, clamp(t.r * 0.75, 0.0, 1.0), 0.9);
		g.n += slope * vec2(1.0, -1.0) * 0.9;
		g = blend(g, look(3, p, 1.7, vec3(0.052, 0.038, 0.028)), clamp(t.g, 0.0, 1.0), 0.8);
	}
	float flat_far = 1.0 - smoothstep(25.0, 140.0, dist) * 0.75;
	vec3 tn = normalize(vec3(g.n.x * flat_far, 1.0, -g.n.y * flat_far));
	n = normalize(vec3(n.xz + tn.xz * n.y, n.y).xzy);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = g.c;
	ROUGHNESS = clamp(mix(0.8, 1.0, g.r), 0.0, 1.0);
	SPECULAR = 0.22;
	AO = mix(1.0, clamp(0.45 + g.h * 1.1, 0.0, 1.0), flat_far * 0.7);
}
