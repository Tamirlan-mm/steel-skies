shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/land.gdshaderinc"

// layers: 0 grass, 1 meadow, 2 dry, 3 soil, 4 forest, 5 road, 6 mud, 7 rock
uniform sampler2DArray tex_ch : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray tex_nr : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 mean[8];
uniform bool far = false;
uniform sampler2D far_height : filter_linear, repeat_disable;
uniform sampler2D far_cover : filter_linear, repeat_disable;      // 8 m: wood, meadow, distance to a way / 32 m, houses
global uniform vec4 land_eye;
varying vec3 world;
varying float over;                  // how far this is lifted to the top of what grows here

float far_y(vec2 p) { return textureLod(far_height, (p / 16.0 + 256.5) / 513.0, 0.0).r; }

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX.x, 0.0, VERTEX.z, 1.0)).xyz;
	if (far) {
		world.y = far_y(world.xz);
		NORMAL = normalize(vec3(far_y(world.xz - vec2(16, 0)) - far_y(world.xz + vec2(16, 0)), 32.0, far_y(world.xz - vec2(0, 16)) - far_y(world.xz + vec2(0, 16))));
	} else {
		// far off, where the stalks are no longer drawn one by one, the field itself stands as high as they do
		vec4 b = textureLod(land_b, land_uv(world.xz), 0.0);
		over = smoothstep(150.0, 205.0, distance(land_eye.xz, world.xz)) * crop_tall(land_kind(b.r)) * 0.86 * smoothstep(0.02, 0.09, b.g);
		world.y = land_y(world.xz) + over + VERTEX.y;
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
		vec4 c = texture(far_cover, p / 8192.0 + 0.5);
		// long strips, block by block, each block ploughed its own way
		vec2 q = p + (vec2(vnoise(p * 0.004), vnoise(p * 0.004 + 9.0)) - 0.5) * 220.0;
		vec2 block = floor(q / 230.0);
		float turn = hash21(block) * 3.1416;
		float u = dot(p, vec2(cos(turn), sin(turn))) / mix(18.0, 38.0, hash21(block + 5.0));
		float own = hash21(block * 7.0 + floor(u));
		int k = own < 0.27 ? 1 : own < 0.50 ? 2 : own < 0.60 ? 6 : own < 0.70 ? 7 : own < 0.79 ? 4 : own < 0.86 ? 5 : own < 0.94 ? 0 : 8;
		if (c.g > 0.5) k = vnoise(p * 0.006 + 3.0) < 0.55 ? 8 : 9;
		g = look(k == 4 ? 3 : k == 1 || k == 2 || k == 8 ? 2 : 0, p, 23.0, crop_colour(k) * crop_tint(k, p, hash21(block + floor(u) * 3.0)));
		g.c *= mix(0.78, 1.0, smoothstep(0.0, 0.05, 0.5 - abs(fract(u) - 0.5)));
		g.c = mix(g.c, vec3(0.022, 0.032, 0.011), smoothstep(0.3, 0.7, c.r));
		g.c = mix(g.c, crop_colour(13) * 0.8, smoothstep(0.4, 0.8, c.a) * 0.6);
		g.c = mix(g.c, crop_colour(18), smoothstep(7.0, 4.0, c.b * 32.0));
	} else {
		vec2 uv = land_uv(p);
		vec4 a = texture(land_a, uv);
		vec2 warp = (vec2(vnoise(p * 0.45), vnoise(p * 0.45 + 5.0)) - 0.5) * 1.1;
		// one plant here, the other there: no edge is cut by the metre
		if (dist < 40.0) warp += (vec2(vnoise(p * 9.0) + vnoise(p * 23.0) * 0.7, vnoise(p * 9.0 + 17.0) + vnoise(p * 23.0 + 5.0) * 0.7) - 0.85) * 0.8;
		else {
			vec2 grain = floor(p * 14.0);
			warp += (vec2(hash21(grain), hash21(grain + 17.0)) - 0.5) * 1.0;
		}
		vec4 b = texture(land_b, land_uv(p + warp));
		int crop = land_kind(b.r);
		n = land_normal(p, dist < 60.0 ? 0.8 : 2.0);
		vec3 tint = crop_tint(0, p, b.a), own = crop_colour(crop) * crop_tint(crop, p, b.a);
		Layer grass = look(0, p, 2.4, crop_colour(0) * tint);
		g = grass;
		float row_a = b.b * 3.14159;
		vec2 side = vec2(-sin(row_a), cos(row_a));
		float across = dot(p, side);
		float blur = fwidth(across);         // furrows finer than the picture's points are left out: they would swim
		float inner = smoothstep(0.03, 0.11, b.g);
		// under the stalks lies the earth; from afar only their tops are seen
		float tops = max(smoothstep(60.0, 190.0, dist), clamp(over * 2.0, 0.0, 1.0));
		float lines = 1.0 - smoothstep(18.0, 60.0, dist);
		if (crop == 1 || crop == 2 || crop == 5) {
			Layer s = look(3, p, 2.8, vec3(0.105, 0.072, 0.045) * (0.9 + 0.2 * vnoise(p * 0.09)));
			Layer t = look(2, p, 2.6, own);
			s = blend(s, t, clamp(0.35 + tops, 0.0, 1.0), 0.7);
			s.c *= mix(1.0, 0.8 + 0.3 * sin(across * 6.2832 / 0.15), lines * (1.0 - tops) * smoothstep(0.075, 0.03, blur));
			s.c *= mix(1.0, 0.86 + 0.28 * vnoise(vec2(across * 0.9, dot(p, vec2(side.y, -side.x)) * 0.05)), tops);
			g = blend(g, s, inner, 0.6);
		} else if (crop == 3 || crop == 9) {
			Layer s = look(2, p, 2.6, own);
			float row = 0.5 + 0.5 * sin(across * 6.2832 / (crop == 3 ? 0.15 : 1.9));
			s.c *= mix(1.0, 0.76 + 0.4 * row, smoothstep(crop == 3 ? 0.075 : 0.95, crop == 3 ? 0.03 : 0.4, blur));
			g = blend(g, s, inner, 0.6);
		} else if (crop == 4 || crop == 6 || crop == 10) {
			Layer s = look(3, p, 2.8, vec3(0.122, 0.082, 0.051) * mix(0.85, 1.15, b.a));
			float pitch = crop == 4 ? 0.28 : crop == 6 ? 0.66 : 1.25;
			float w = across * 6.2832 / pitch, fade = smoothstep(pitch * 0.5, pitch * 0.2, blur);
			s.c *= mix(1.0, 0.68 + 0.6 * (0.5 + 0.5 * sin(w)), fade);
			s.n += side * cos(w) * (crop == 4 ? 0.35 : 0.8) * fade * vec2(1.0, -1.0);
			if (crop != 4) s = blend(s, look(0, p, 2.1, own), max(tops * 0.9, smoothstep(0.3, 0.9, sin(w)) * 0.6), 0.6);
			else s = blend(s, grass, smoothstep(0.55, 0.85, vnoise(p * 0.16) * 0.7 + b.a * 0.3) * 0.7, 0.8);      // the fallow goes green in patches
			g = blend(g, s, inner, 0.5);
		} else if (crop == 7 || crop == 8 || crop == 12 || crop == 11) {
			g = blend(g, look(crop == 7 || crop == 11 ? 0 : 2, p, 3.1, own), inner * (0.6 + 0.4 * vnoise(p * 0.3)), 0.8);
		} else if (crop == 13) {
			g = blend(g, look(3, p, 3.0, crop_colour(13) * (0.85 + 0.3 * vnoise(p * 0.4))), smoothstep(0.44, 0.74, vnoise(p * 0.12) * 0.7 + vnoise(p * 0.6) * 0.3), 0.9);
		}
		g = blend(g, look(4, p, 3.4, vec3(0.085, 0.062, 0.030)), smoothstep(0.25, 0.8, a.a), 0.8);
		g = blend(g, look(6, p, 2.6, vec3(0.062, 0.056, 0.032)), smoothstep(0.55, 0.95, a.g + (vnoise(p * 0.35) - 0.5) * 0.9) * 0.8, 0.8);
		g = blend(g, look(3, p, 3.0, vec3(0.135, 0.100, 0.064)), smoothstep(0.18, 0.75, a.r + (vnoise(p * 0.8) - 0.5) * 0.35), 0.9);
		if (crop >= 17) {
			float d = a.b * 16.0;
			vec3 c = crop_colour(crop);
			float half_ = crop == 17 ? 3.3 : crop == 18 ? 2.1 : 1.35, edge = (vnoise(p * 0.21) * 0.55 + vnoise(p.yx * 1.3 + 4.0) * 0.27 + vnoise(p * 4.7) * 0.18 - 0.5) * (crop == 17 ? 0.6 : 1.0);
			Layer r = look(crop == 19 ? 3 : 5, p, 2.7, c * (0.85 + 0.3 * vnoise(p * 0.35)));
			if (crop == 17) {
				// broken stone rolled into the crown, dust and horse droppings at the sides
				Layer st = look(7, p, 1.3, c * 1.05);
				r = blend(r, st, 0.45 + 0.3 * vnoise(p * 0.8), 0.5);
				r.c = mix(r.c, dot(r.c, vec3(0.3, 0.5, 0.2)) * vec3(1.10, 1.0, 0.84), 0.6);      // the dust of the road lies on every stone
				r.c *= 1.0 - 0.16 * smoothstep(0.45, 0.1, abs(d - 1.05));
				// what the wheels throw out: a trodden shoulder before the grass begins
				g = blend(g, look(3, p, 2.4, c * vec3(0.86, 0.80, 0.70)), 0.85 * (1.0 - smoothstep(half_ + 0.1, half_ + 1.3, d + edge * 2.0)), 0.6);
			} else {
				r.c *= 1.0 - 0.24 * smoothstep(0.36, 0.1, abs(d - 0.78));
				// between the ruts the grass holds on, in long tufts worn through here and there
				float strip = smoothstep(crop == 18 ? 0.42 : 0.58, 0.12, d + (vnoise(p * 3.1) - 0.5) * 0.30) * smoothstep(crop == 18 ? 0.34 : 0.18, 0.62, vnoise(p * 0.23 + 11.0) * 0.6 + vnoise(p.yx * 2.3) * 0.4);
				r = blend(r, grass, strip * 0.9, 0.9);
			}
			g = blend(g, r, 1.0 - smoothstep(half_ - (crop == 17 ? 0.35 : 0.5), half_ + (crop == 17 ? 0.35 : 0.4), d + edge), crop == 17 ? 0.4 : 0.9);
		}
		// where tracks have gone and shells have landed
		vec2 t = land_worn(p);
		vec2 o = vec2(0.25, 0.0);
		vec2 slope = vec2(land_worn(p + o.xy).r - land_worn(p - o.xy).r, land_worn(p + o.yx).r - land_worn(p - o.yx).r);
		Layer m = look(6, p, 2.2, vec3(0.120, 0.084, 0.052));
		g = blend(g, m, clamp(t.r * (crop == 17 ? 0.25 : 0.75), 0.0, 1.0), 0.9);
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
