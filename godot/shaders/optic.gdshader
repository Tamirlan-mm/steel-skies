shader_type canvas_item;
// What a man sees through the telescopes of the two tanks: the gunner's TZF 9b or TSh-16, the
// bow gunner's KZF 2 or PPU-8T, the commander's 6 x 30. Everything lies on one path of light, in the
// order it is met: dirt on the outer glass, stray light in the tube, the engraved plates
// and the field stop, the eyepiece that bends them all together, and the eye, which has to
// stand in a beam 6 mm wide: when the tank throws the head about, that side goes dark.
// Lengths on the plates are Strich, 1/6400 of a circle, in the Russian ones 1/6000; on the screen, parts of its height
// from the middle, x right, y up. Carried over from the first game (src/core/optic.js).
render_mode unshaded, blend_disabled;

uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D plate_ring : filter_linear, repeat_disable;
uniform sampler2D scales : filter_linear, repeat_disable;
uniform int kind = 1;               // 1 TZF 9b, 2 KZF 2, 3 field glasses, 4 TSh-16, 5 PPU-8T
uniform float aspect = 1.7778;
uniform float more = 1.0;           // the picture drawn is that much wider than the one shown
uniform vec2 slip = vec2(0.0);      // the eyepiece has jumped before the eye
uniform float gaze = 0.0;           // he looks that far above the middle of the glass
uniform float lines = 1080.0;       // height of the picture, px
uniform float field = 0.74;         // radius of the field stop
uniform float apart = 0.0;          // half the distance of two fields run into one
uniform float strich = 0.002;
uniform vec2 ring = vec2(1.0, 0.0); // cos, sin of the angle the range plate is turned to
uniform float plate = 0.0;          // Strich the triangle's plate has slid down
uniform vec2 line = vec2(1.0, 1.0); // half widths, px: marks, ring
uniform vec3 eye = vec3(0.0);       // mm: x right, y up, z back
uniform vec2 pupil = vec2(3.0, 1.5);// mm: the beam, the eye
uniform float tan_a = 0.554;        // tangent of the half field the eye sees
uniform vec3 blaze = vec3(0.0);     // his own muzzle flash: xy in field radii, z strength
uniform float tired = 0.0;          // the eye just after it
uniform vec3 sun = vec3(0.0, 9.0, 0.0);     // xy in field radii, z how much of it reaches the outer glass

const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

vec3 lin_of(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c)); }
vec3 srgb_of(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c)); }

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
	vec2 i = floor(p), g = fract(p);
	g = g * g * (3.0 - 2.0 * g);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), g.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), g.x), g.y);
}

vec3 pic(vec2 q, float lod) { return clamp(textureLod(screen, vec2(0.5 + q.x / (aspect * more), 0.5 - (q.y - gaze) / more), lod).rgb, 0.0, 1.0); }

float seg(vec2 p, vec2 a, vec2 b) {
	vec2 q = p - a, d = b - a;
	return length(q - d * clamp(dot(q, d) / dot(d, d), 0.0, 1.0));
}

// a line of half width w at the distance d, px; y: the same with the shoulders of the groove
vec2 ink_of(float d, float w, float soft) {
	return 1.0 - smoothstep(vec2(w - soft, w + 1.0 - soft), vec2(w + soft, w + 1.0 + soft), vec2(d));
}

// The lenses of this sight are coated, the two engraved plates are not (British report on the
// very tank): 1.5 % and 4.3 % of the light come back from a surface, and what two of them
// have thrown reaches the eye again, out of focus. Each such path gives the
// overlap of two round openings, the front glass and the eye's pupil, whose middles move in
// step with the sun. Middle and radius of both, in field radii, and how many times brighter
// than the sky it is: tools/godot/ghosts.py. Only the last gets past the field stop when
// the sun itself is outside.
const vec4 GHOST[8] = vec4[8](vec4(-1.32, 0.53, -0.68, 0.18), vec4(-1.32, 0.53, -0.76, 0.20), vec4(1.32, 0.67, 0.76, 0.25), vec4(1.32, 0.67, 0.89, 0.30),
	vec4(-2.70, 1.59, -0.43, 0.34), vec4(0.62, 0.92, -0.92, 0.42), vec4(0.48, 0.89, 1.36, 0.60), vec4(0.05, 1.50, 0.61, 0.46));
const float TIMES[8] = float[8](9.0, 7.9, 5.0, 3.4, 1.6, 1.5, 0.7, 1.0);
const float USED = 1.0 / 60.0;      // the eye narrows with the sun in the glass: set by eye

float disc(vec2 p, float r) { return 1.0 - smoothstep(r - 0.035, r + 0.035, length(p)); }

// x: sharp light, the sun and its ghosts; y: the haze over everything
vec2 sunlight(vec2 fr, float dirt) {
	if (sun.z <= 0.0) return vec2(0.0);
	float off = length(sun.xy);
	float inside = 1.0 - smoothstep(0.98, 1.03, off);
	float g = 0.0;
	for (int i = 0; i < 8; i++) {
		float open = i == 7 ? max(0.0, 1.0 - off / 1.85) : inside * (1.0 - 0.6 * off);
		g += open * TIMES[i] * disc(fr - GHOST[i].x * sun.xy, GHOST[i].y) * disc(fr - GHOST[i].z * sun.xy, GHOST[i].w);
	}
	float ds = length(fr - sun.xy);
	float disk = inside * (1.0 - smoothstep(0.020, 0.030, ds)) * 6.0;
	// what the eye itself and the lenses scatter round a light too strong for them, and the
	// dust on the outer glass, lit up as long as the sun still reaches it
	float round_ = inside * 0.95 / (1.0 + pow(ds / 0.15, 2.0)) + 0.10 * inside;
	return vec2(g * USED + disk, round_ + (0.035 + 0.16 * dirt) * exp(-0.55 * off)) * sun.z;
}

vec2 marks(vec2 p, float ps, float soft) {
	vec2 m = vec2(p.x, p.y + plate);
	vec2 a = vec2(abs(m.x), m.y);
	if (kind == 1) {
		// the sliding plate: a triangle 4 high and 4.6 wide, three open teeth a side with
		// their tips 4 Strich apart, and the line under them
		float d = min(seg(a, vec2(0.0), vec2(2.3, -4.0)), seg(a, vec2(0.0, -4.0), vec2(2.3, -4.0)));
		float tooth = clamp(floor(a.x / 4.0 + 0.5), 1.0, 3.0) * 4.0;
		d = min(d, seg(vec2(abs(a.x - tooth), a.y), vec2(0.0), vec2(1.15, -2.0)));
		d = min(d, seg(a, vec2(0.0, -8.0), vec2(0.0, -260.0)));
		vec2 ink = ink_of(d / ps, line.x, soft);
		// the fixed pointer over the ring
		float w = (abs(p.x) - (p.y - 137.0) * 0.1539) * 0.988;
		ink = max(ink, step(137.0, p.y) * 1.06 * ink_of(w / ps, 0.0, soft).x);
		// the ring, turned back under the pointer
		if (abs(length(p) - 130.0) < 19.0) {
			vec2 t = vec2(p.x * ring.x + p.y * ring.y, p.y * ring.x - p.x * ring.y);
			float s = textureLod(plate_ring, vec2(0.5 + t.x / 304.0, 0.5 - t.y / 304.0), 0.0).r * 3.0;
			ink = max(ink, ink_of(s / ps, line.y, soft));
		}
		return ink;
	}
	if (kind == 2) {
		// KZF 2: an open triangle, two level lines, a post
		float d = min(seg(a, vec2(0.0), vec2(8.0, -13.3)), seg(a, vec2(8.9, 0.0), vec2(300.0, 0.0)));
		return ink_of(min(d, seg(a, vec2(0.0, -13.3), vec2(0.0, -300.0))) / ps, line.x, soft);
	}
	if (kind == 4) {
		// TSh-16. One plate goes up and down with everything on it: the middle chevron, 7.5 wide and
		// 6.3 high; four small ones a side, 8 thousandths apart, with a stroke half way between; the
		// stem; the scales of range over them, one for the gun and one for its machine gun
		float d = seg(a, vec2(0.0), vec2(3.75, -6.3));
		float at = clamp(floor(a.x / 8.0 + 0.5), 1.0, 4.0) * 8.0;
		d = min(d, seg(vec2(abs(a.x - at), a.y), vec2(0.0), vec2(0.65, -2.2)));
		at = clamp(floor(a.x / 8.0), 0.0, 3.0) * 8.0 + 4.0;
		d = min(d, seg(a, vec2(at, 0.0), vec2(at, -1.2)));
		d = min(d, seg(a, vec2(0.0, -2.0), vec2(0.0, -95.0)));
		vec2 ink = ink_of(d / ps, line.x, soft);
		vec2 t = vec2(a.x - 40.0, 41.0 - (m.y - 23.5)) / vec2(20.0, 52.0);
		if (m.x < 0.0) t.x = 1.0 - t.x;
		if (t.x > 0.0 && t.x < 1.0 && t.y > 0.0 && t.y < 1.0) {
			float s = textureLod(scales, vec2(0.5 * t.x + (m.x > 0.0 ? 0.5 : 0.0), t.y), 0.0).r * 2.0;
			ink = max(ink, ink_of(s / ps, line.x * 0.8, soft));
		}
		// the hair across the field that stays where it is: the range is read under it
		return max(ink, ink_of(abs(p.y - 85.0) / ps, line.x * 0.9, soft));
	}
	if (kind == 5) {
		// PPU-8T. The manual gives strokes for 400, 600, 800 and 1000 m and a scale to the sides of 8
		// thousandths a stroke; how they looked is not known: a guess. The heights are the bullet's drop
		float d = seg(a, vec2(0.0), vec2(0.0, -300.0));
		float r = clamp(floor(-m.y / 1.326 + 0.5), 2.0, 5.0);
		d = min(d, seg(a, vec2(0.0, -r * 1.326), vec2(4.8 - 0.7 * r, -r * 1.326)));
		float k = clamp(floor(a.x / 8.0 + 0.5), 1.0, 5.0);
		d = min(d, seg(a, vec2(k * 8.0, 0.0), vec2(k * 8.0, 3.2)));
		d = min(d, seg(a, vec2(4.0, 0.0), vec2(40.0, 0.0)));
		return ink_of(d / ps, line.x, soft);
	}
	// 6 x 30: a scale to 50 Strich either side, every 5, the tens taller
	float k = min(floor(a.x / 5.0 + 0.5), 10.0);
	float h = k < 0.5 ? 7.0 : mod(k, 2.0) < 0.5 ? 5.0 : 2.5;
	return 0.8 * ink_of(min(seg(a, vec2(k * 5.0, 0.0), vec2(k * 5.0, h)), seg(m, vec2(-50.0, 0.0), vec2(50.0, 0.0))) / ps, line.x, soft);
}

uniform float cracked = 0.0;      // 1: a crack through the front glass, 2: smashed
uniform float crack_seed = 0.0;

// a blow at the rim: the cracks run out from it nearly straight, with small kinks, and some run
// across between them. x: the crack itself, y: which piece of glass this is
vec2 crack_at(vec2 u) {
	vec2 from = vec2(cos(crack_seed * 6.28), sin(crack_seed * 6.28)) * 0.62, d = u - from;
	float r = length(d), a = atan(d.y, d.x) / 6.2832 + 0.5;
	float many = cracked > 1.5 ? 19.0 : 7.0;
	a = fract(a + 0.010 * (noise(d * 7.0 + crack_seed * 9.0) - 0.5) + 0.004 * (noise(d * 31.0) - 0.5));
	float k = floor(a * many), f = fract(a * many), w = 0.62 * (hash(vec2(k, crack_seed + 1.0)) - 0.5);
	float rift = 1.0 - smoothstep(0.0, 0.007, abs(f - 0.5 + w) / many * 6.2832 * r - 0.0012);
	float half_ = step(0.5 - w, f), piece = mod(k + half_, many);
	float long_ = 0.5 + 1.3 * hash(vec2(k, crack_seed + 5.0));
	if (cracked < 1.5) return vec2(rift * (1.0 - smoothstep(long_ * 0.7, long_, r)), piece);
	// smashed: two rings of cracks across, each step at its own place
	float one = 0.16 + 0.16 * hash(vec2(piece, crack_seed + 3.0)) + 0.02 * noise(d * 9.0), two = 0.55 + 0.45 * hash(vec2(piece, crack_seed + 7.0)) + 0.03 * noise(d * 7.0);
	float across = max(1.0 - smoothstep(0.0, 0.007, abs(r - one) - 0.0012), 1.0 - smoothstep(0.0, 0.007, abs(r - two) - 0.0012));
	return vec2(max(rift, across), piece * 3.0 + step(one, r) + step(two, r));
}

void fragment() {
	float px = 1.0 / lines;
	vec2 q = vec2((SCREEN_UV.x - 0.5) * aspect, 0.5 - SCREEN_UV.y + gaze) - slip;
	vec2 at = vec2(sign(q.x) * max(abs(q.x) - apart, 0.0), q.y) / field;
	float rho2 = dot(at, at);
	// where in the straight picture this pixel looks; the edge of the field stays in place
	vec2 s = q * (1.0 - 0.02 * min(rho2, 1.6)) / (1.0 - 0.02 * min(1.0, 0.25 / (field * field)));
	vec2 fr = vec2(sign(s.x) * max(abs(s.x) - apart, 0.0), s.y) / field;
	float rs = length(fr);
	// the light of the whole picture: for the stray light, the lamp and the tube
	float wide = min(field * 0.55, 0.3);
	vec3 top = (lin_of(pic(vec2(-wide, 0.24), 7.0)) + lin_of(pic(vec2(0.0, 0.3), 7.0)) + lin_of(pic(vec2(wide, 0.24), 7.0))) / 3.0;
	vec3 low = (lin_of(pic(vec2(-wide, -0.24), 7.0)) + lin_of(pic(vec2(0.0, -0.3), 7.0)) + lin_of(pic(vec2(wide, -0.24), 7.0))) / 3.0;
	vec3 mean = 0.5 * (top + low);
	float mean_y = dot(mean, LUMA);
	vec3 c = vec3(0.0);
	vec2 split = vec2(0.0), etched = s;       // the engraved plates lie deeper in the tube: they stay whole
	if (cracked > 0.5) {
		// every piece of the glass looks a little aside
		split = crack_at(fr);
		s += (vec2(hash(vec2(split.y, 1.7)), hash(vec2(split.y, 5.3))) - 0.5) * field * (cracked > 1.5 ? 0.16 : 0.010);
	}
	if (rs < 1.02) {
		// the picture: sharp to a third of the field, poor at the rim, red drawn outward
		vec2 ur = s / max(length(s), 1e-5);
		float e2 = smoothstep(0.33, 1.0, rs);
		e2 *= e2;
		vec2 dr = ur * (px + 2.2 / 1440.0 * e2);
		vec2 dt = vec2(-dr.y, dr.x);
		vec3 c0 = pic(s, 0.0), a = pic(s + dr, 0.0), b = pic(s - dr, 0.0);
		vec3 soft = c0 * 0.28 + (a + b) * 0.20 + (pic(s + dt, 0.0) + pic(s - dt, 0.0)) * 0.16;
		soft.r = mix(soft.r, b.r, 0.55 * e2);
		soft.b = mix(soft.b, a.b, 0.55 * e2);
		c = lin_of(mix(c0, soft, smoothstep(0.0, 0.12, e2)));
		// dirt on the outer window is far out of focus: slow shade, never spots
		float dirt = 0.35 * (0.65 * noise(fr * 1.3 + 3.7) + 0.35 * noise(fr * 2.9 + 11.0));
		c *= 1.0 - 0.16 * dirt;
		c *= pow(max(dot(c, LUMA), 1e-4) / clamp(mean_y, 0.004, 0.3), 0.20);
		// stray light in the tube, the sun, and the flash of his own gun
		float veil = 0.04 + 0.04 * dirt;
		vec2 shine = sunlight(fr, dirt);
		float sky = max(dot(top, LUMA), 0.15);
		vec3 glare = mean * veil + vec3(1.0, 0.95, 0.86) * (shine.x * sky + shine.y * 0.75);
		glare += vec3(1.0, 0.90, 0.74) * blaze.z * (0.16 + 0.95 / (1.0 + pow(length(fr - blaze.xy) / 0.30, 2.0)));
		c = (c + glare * 0.8) / (1.0 + 0.6 * veil);
		c = c / (1.0 + 0.35 * max(dot(glare, LUMA) - 0.1, 0.0)) * (1.0 - 0.38 * tired);
		if (cracked > 0.5) {
			c = mix(c, mean * (0.7 + 0.8 * hash(vec2(split.y, 9.1))), split.x * 0.75);
			// smashed glass is white with its own powder; where a piece fell out there is only the dark lens behind
			if (cracked > 1.5) {
				float h = hash(vec2(split.y, 4.4));
				c = h < 0.16 ? mean * 0.10 : mix(c, mean * (0.55 + 0.5 * h) * (0.8 + 0.25 * noise(mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * fr * 47.0) + 0.15 * noise(fr * 131.0)), 0.45 + 0.5 * hash(vec2(split.y, 2.2)));
			}
		}
		// the plates: a groove cut in glass is black, its two shoulders catch a little light
		vec2 ink = marks(etched / strich, px / strich, 0.55 + 0.8 * e2);
		float dark = 1.0 - smoothstep(0.004, 0.030, mean_y);        // the little lamp at the plates: only at dusk
		c += (mean * 0.35 + vec3(0.105, 0.058, 0.020) * smoothstep(0.0, 0.5, dark)) * max(ink.y - ink.x, 0.0) * (1.0 - smoothstep(0.022, 0.085, dot(lin_of(soft), LUMA)));
		c = mix(c, mix(c * 0.03, c * 1.6 + vec3(0.105, 0.058, 0.020), smoothstep(0.55, 0.95, dark)), min(ink.x, 1.0));
		c += glare * 0.2;
		// the eyepiece, the eye in its beam, the stop
		c *= vec3(0.99, 1.0, 0.965) * (1.0 - 0.24 * rs * rs * rs * rs);
		c *= 1.0 - smoothstep(pupil.x - pupil.y, pupil.x + pupil.y, length(eye.xy + eye.z * tan_a * at));
		float w = max(0.0035, px / field);
		c *= 1.0 - smoothstep(vec3(1.0 - w), vec3(1.0 + w), vec3(rs) + vec3(-0.0006, 0.0, 0.0006));
	}
	// the blackened tube: one soft arc, lit by the far side of the field
	float x = rs - 1.0;
	if (x > -0.01 && x < 0.10) {
		vec2 n = at / sqrt(max(rho2, 1e-6));
		float side = pow(clamp(0.5 + 0.5 * (0.28 * n.x - 0.96 * n.y), 0.0, 1.0), 1.6);
		float arc = exp(-(x - 0.030) * (x - 0.030) / 0.000289) + 0.35 * exp(-max(x, 0.0) / 0.03);
		// the sun just out of sight is pictured on the metal of the stop: that side of the rim shines
		float off = length(sun.xy);
		float rim = sun.z * smoothstep(0.96, 1.08, off) * (1.0 - smoothstep(1.25, 1.95, off)) * pow(max(dot(n, sun.xy / max(off, 1e-4)), 0.0), 7.0);
		c += vec3(1.0, 0.90, 0.72) * rim * 0.30 * exp(-max(x, 0.0) / 0.022) * smoothstep(-0.002, 0.004, x) * (1.0 - smoothstep(0.05, 0.10, x));
		c += mix(top, low, 0.5 + 0.5 * n.y) * 0.010 * arc * (0.18 + 0.82 * side) * (1.0 - smoothstep(4.0, 16.0, eye.z)) * smoothstep(-0.002, 0.012, x) * (1.0 - smoothstep(0.05, 0.10, x));
	}
	COLOR = vec4(srgb_of(clamp(c, 0.0, 1.0)) + (hash(FRAGCOORD.xy) - 0.5) / 255.0, 1.0);
}
