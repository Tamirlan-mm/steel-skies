// A sheet of paper: its colour, the web of fibres, the wear of that one sheet, and what is written on it.
// All pictures are read as they are and made linear here, so that the table and the flat page look alike.
uniform sampler2D web : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ink : filter_linear, repeat_disable, hint_default_transparent;       // what Page draws, colour times cover
uniform sampler2D face : filter_linear_mipmap_anisotropic, repeat_disable;             // printed on all of it: a map, a photograph
uniform sampler2D wear : filter_linear_mipmap_anisotropic, repeat_disable, hint_default_white;
uniform sampler2D relief : filter_linear_mipmap_anisotropic, repeat_disable, hint_normal;
uniform vec3 tint = vec3(0.89, 0.80, 0.66);
uniform vec2 mm = vec2(148.0, 210.0);
uniform vec2 flip = vec2(1.0, 1.0);       // the same sheet lying the other way
uniform float worn = 1.0;
uniform float steep = 1.2;                // how large the slopes are written in `relief`
uniform float faced = 0.0;
uniform float gloss = 0.0;                // 1 a photograph
uniform float ragged = 0.3;               // mm the rim has lost
uniform vec4 holes = vec4(-99.0);         // mm from the upper edge
uniform float holes_at = 11.0;

vec3 lin(vec3 c) { return pow(max(c, vec3(0.0)), vec3(2.2)); }

float web_at(vec2 p) { return texture(web, p / 110.0).r * 0.6 + texture(web, vec2(p.y * 0.8 + p.x * 0.6, p.x * 0.8 - p.y * 0.6) / 87.0 + 0.37).r * 0.4; }

// letters are thin: the box of one pixel is filled with sixteen looks, so that they stay sharp without shimmering
vec4 ink_at(vec2 uv, vec2 dx, vec2 dy) {
	vec4 s = vec4(0.0);
	for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) s += textureLod(ink, uv + dx * (float(i) * 0.25 - 0.375) + dy * (float(j) * 0.25 - 0.375), 0.0);
	return s / 16.0;
}

// how far inside the sheet, mm. On the table the rim is cut in the mesh, this is for the flat page
float inside(vec2 p) {
	vec2 q = abs(p - mm * 0.5) - mm * 0.5 + 1.2;
	float d = 1.2 - length(max(q, 0.0)) - min(max(q.x, q.y), 0.0);
	float n = textureLod(web, p / 330.0, 2.5).r + textureLod(web, p / 60.0, 1.0).r * 0.35 - 0.45;
	d -= ragged * max(n * 2.6, 0.0);
	return d;
}

// a punched hole, torn a little towards the rim: 1 in it
float hole(vec2 p, float w, float px) {
	float k = 0.0;
	for (int i = 0; i < 4; i++) if (holes[i] > 0.0) {
		vec2 h = p - vec2(holes_at, holes[i]);
		h.x *= h.x < 0.0 ? 0.86 : 1.0;
		k = max(k, 1.0 - smoothstep(-px, px, length(h) - 2.9 - (w - 0.5) * 1.4));
	}
	return k;
}

// d: mm from the rim; slope: how the paper rises to the right and downwards, mm in mm
void paper(vec2 uv, vec2 dx, vec2 dy, float d, out vec3 albedo, out vec2 slope, out float rough) {
	vec2 p = uv * mm;
	vec2 wuv = (uv - 0.5) * flip + 0.5;
	float w = web_at(p);
	float px = length(dx * mm);
	vec3 old = pow(lin(texture(wear, wuv).rgb) / 0.612, vec3(worn));
	albedo = lin(tint) * mix(vec3(1.0), old, step(0.001, worn));
	vec2 r = texture(relief, wuv).rg - 0.5;
	slope = vec2(-r.x, r.y) * flip / steep;
	rough = 0.88;
	if (faced > 0.0) {
		vec3 f = lin(texture(face, uv).rgb);
		albedo = mix(albedo, f, faced);
		float smear = textureLod(web, p / 420.0 + 0.2, 3.0).r;
		rough = mix(rough, 0.16 + 0.22 * smear + 0.05 * (w - 0.5), gloss);
	}
	albedo *= 1.0 + (w - 0.5) * mix(0.42, 0.05, gloss);
	float e = max(0.09, px * 0.7);
	slope += (vec2(web_at(p + vec2(e, 0.0)), web_at(p + vec2(0.0, e))) - w) * mix(0.016, 0.001, gloss) / e;

	vec4 k = ink_at(uv, dx, dy);
	vec3 c = k.a > 0.003 ? k.rgb / k.a : vec3(0.0);
	float wax = clamp((max(c.r, max(c.g, c.b)) - min(c.r, min(c.g, c.b))) * 2.2, 0.0, 1.0);
	albedo = lin(mix(pow(albedo, vec3(1.0 / 2.2)), c * (0.88 + 0.24 * w), clamp(k.a, 0.0, 1.0)));      // as the eye mixes, not as light does
	rough = mix(rough, mix(0.70, 0.46, wax), k.a * (1.0 - gloss));
	// the types have bitten into the paper
	vec2 s = vec2(max(0.06, px * 0.6)) / mm;
	float a1 = textureLod(ink, uv + vec2(s.x, 0.0), 0.0).a - textureLod(ink, uv - vec2(s.x, 0.0), 0.0).a;
	float a2 = textureLod(ink, uv + vec2(0.0, s.y), 0.0).a - textureLod(ink, uv - vec2(0.0, s.y), 0.0).a;
	slope -= vec2(a1, a2) * 0.10 * (1.0 - wax);
	// the rim bends down and its cut is pale
	vec2 out_ = normalize((uv - 0.5) * mm / max(mm * 0.5 - abs(p - mm * 0.5), vec2(0.05)) + 1e-4);
	slope -= out_ * 0.30 * (1.0 - smoothstep(0.0, 0.55, d));
	albedo = mix(albedo, min(albedo * 1.35, vec3(0.85)), (1.0 - smoothstep(0.05, 0.30, d)) * 0.5 * (1.0 - gloss));
	float o = hole(p, w, px);
	albedo = mix(albedo, vec3(0.006, 0.004, 0.003), o);
}
