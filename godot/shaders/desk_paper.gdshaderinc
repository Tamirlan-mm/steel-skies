// A sheet of paper: its colour, the web of fibres, the piece of the common wear it was cut from, its own folds and stains,
// and what is written on it. All pictures are read as they are and made linear here, so that the table and the flat page look alike.
uniform sampler2D web : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ink : filter_linear, repeat_disable, hint_default_transparent;       // what Page draws, colour times cover
uniform sampler2D face : filter_linear_mipmap_anisotropic, repeat_disable;             // printed on all of it: a map, a photograph
uniform sampler2D wear : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D wear_n : filter_linear_mipmap_anisotropic, repeat_enable, hint_normal;
uniform sampler2D stains : filter_linear_mipmap_anisotropic, repeat_disable, hint_default_black;
uniform sampler2D relief : filter_linear_mipmap_anisotropic, repeat_disable, hint_normal;      // of one sheet alone: the folds of a map
uniform float relieved = 0.0;
uniform vec3 tint = vec3(0.89, 0.80, 0.66);
uniform vec2 mm = vec2(148.0, 210.0);
uniform vec4 cut = vec4(0.0);             // where in the wear this sheet lies, mm; quarter turns; 1: turned over
uniform float worn = 1.0;
uniform vec4 folds[3];                    // 1 across or 2 down; at how many mm; how sharp, up or down; its own number
uniform vec4 stain_at[3];                 // where, mm; how large, mm; turned by
uniform vec4 stain_is[3];                 // which of the four (0..3), how strong
uniform float faced = 0.0;
uniform float gloss = 0.0;                // 1 a photograph
uniform float ragged = 0.3;               // mm the rim has lost
uniform vec4 holes = vec4(-99.0);         // mm from the upper edge
uniform float holes_at = 11.0;
uniform float hole_wide = 2.75;           // mm from its middle to its rim
uniform float torn = 0.0;                 // how far they are torn out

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
	vec2 q = abs(p - mm * 0.5) - mm * 0.5 + 0.25;
	float d = 0.25 - length(max(q, 0.0)) - min(max(q.x, q.y), 0.0);
	vec2 c = p + cut.xy;
	return d - ragged * max((textureLod(web, c / 330.0, 2.5).r + textureLod(web, c / 90.0, 2.0).r * 0.35 - 0.45) * 2.6, 0.0);
}

// a punched hole, torn a little towards the rim: 1 in it. Through it one sees what the sheet lies on
float hole(vec2 p, float px) {
	float w = web_at(p + cut.xy);
	float k = 0.0;
	for (int i = 0; i < 4; i++) if (holes[i] > 0.0) {
		vec2 h = p - vec2(holes_at, holes[i]);
		float r = length(h) - hole_wide - (w - 0.5) * (0.5 + 2.0 * torn);
		float slit = max(abs(h.y + (w - 0.5) * 2.0 + h.x * 0.2 * sin(float(i) * 2.0)) - 0.35 - 0.10 * -h.x, h.x) + (abs(sin(float(i) * 5.0 + cut.x)) > 0.45 ? 0.0 : 9.0);     // torn to the rim, some of them
		if (torn > 0.0) r = min(r, slit);
		k = max(k, 1.0 - smoothstep(-px, px, r));
	}
	return k;
}

float sq(float x) { return x * x; }

// what time has done to this one sheet: how brown (x), how dark (y), rust (z); slope as in paper()
vec3 past(vec2 p, inout vec2 slope) {
	vec3 k = vec3(0.0);
	vec2 e2 = min(p, mm - p);
	float e = min(e2.x, e2.y);
	float soft = textureLod(web, (p + cut.yx) / 420.0, 3.0).r * 2.0 - 1.0;
	float fine = textureLod(web, (p + cut.xy) / 130.0, 2.0).r * 2.0 - 1.0;
	float near = max(e + 5.0 * soft + 3.0 * fine, 0.0);
	k.x += worn * (0.45 * exp(-near / 3.0) + 0.75 * exp(-near / 21.0) + 0.55 * exp(-length(e2) / 30.0));
	k.y += worn * 0.10 * exp(-max(e + 1.4 * fine, 0.0) / 0.9);
	for (int i = 0; i < 3; i++) if (folds[i].x > 0.0) {
		bool down = folds[i].x > 1.5;
		float along = down ? p.y : p.x;
		float n = textureLod(web, vec2(along / 150.0 + folds[i].w, folds[i].w * 3.1), 2.0).r - 0.5;
		float d = (down ? p.x : p.y) - folds[i].y - n * 1.3;
		float a = abs(d);
		float r = textureLod(web, p / 21.0 + folds[i].w, 1.0).r;
		float skin = exp(-sq(d / 0.42)) * clamp((r + 0.5 * n - 0.52) * 3.0, 0.0, 1.0);           // the top of the fold has lost it
		k.x += 0.42 * exp(-sq(d / (0.55 + 0.5 * n))) + 0.20 * exp(-a / 2.6) * (0.7 + 0.8 * n) - 0.5 * skin;
		k.y += 0.055 * exp(-sq(d / 0.28)) * (0.4 + 1.2 * r) - 0.12 * skin;
		float s = -sign(d) * folds[i].z * (0.29 * exp(-a / 0.55) + 0.042 * exp(-a / 2.4)) * smoothstep(0.0, 0.15, a);
		slope += down ? vec2(s, 0.0) : vec2(0.0, s);
	}
	for (int i = 0; i < 3; i++) if (stain_is[i].y > 0.0) {
		float c = cos(stain_at[i].w);
		float s = sin(stain_at[i].w);
		vec2 q = (p - stain_at[i].xy) / stain_at[i].z;
		q = vec2(q.x * c + q.y * s, q.y * c - q.x * s) + 0.5;
		if (q == clamp(q, 0.0, 1.0)) k += textureLod(stains, (q + vec2(mod(stain_is[i].x, 2.0), floor(stain_is[i].x * 0.5))) * 0.5, 0.5).rgb * stain_is[i].y * vec3(1.6, 0.1, 1.0);
	}
	return k;
}

// d: mm from the rim; slope: how the paper rises to the right and downwards, mm in mm
void paper(vec2 uv, vec2 dx, vec2 dy, float d, out vec3 albedo, out vec2 slope, out float rough) {
	vec2 p = uv * mm;
	vec2 q = p + cut.xy;                  // no two sheets have the same fibres
	float w = web_at(q);
	float px = length(dx * mm);
	float turn = cut.z * 1.5707963;
	mat2 by = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * mat2(vec2(cut.w > 0.5 ? -1.0 : 1.0, 0.0), vec2(0.0, 1.0));
	vec2 wuv = (by * p + cut.xy) / 300.0;
	slope = vec2(0.0);
	albedo = lin(tint);
	if (worn > 0.0) {
		vec2 r = textureGrad(wear_n, wuv, by * (dx * mm) / 300.0, by * (dy * mm) / 300.0).rg - 0.5;
		slope = transpose(by) * vec2(-r.x, r.y) / 1.2 * worn;
		vec3 own = pow(lin(textureGrad(wear, wuv, by * (dx * mm) / 300.0, by * (dy * mm) / 300.0).rgb) / 0.612, vec3(worn));
		vec3 k = past(p, slope);
		albedo *= own * lin((1.0 - k.y) * (1.0 - clamp(k.x, -0.3, 1.7) * vec3(0.090, 0.180, 0.285)) * (1.0 - clamp(k.z, 0.0, 1.0) * vec3(0.34, 0.60, 0.80)));
	}
	if (relieved > 0.0) {
		vec2 r = texture(relief, uv).rg - 0.5;
		slope += vec2(-r.x, r.y) * 2.0;
	}
	rough = 0.88;
	if (faced > 0.0) {
		vec3 f = lin(texture(face, uv).rgb);
		albedo = mix(albedo, f, faced);
		float smear = textureLod(web, p / 420.0 + 0.2, 3.0).r;
		rough = mix(rough, 0.16 + 0.22 * smear + 0.05 * (w - 0.5), gloss);
	}
	albedo *= 1.0 + (w - 0.5) * mix(0.42, 0.05, gloss);
	float e = max(0.09, px * 0.7);
	slope += (vec2(web_at(q + vec2(e, 0.0)), web_at(q + vec2(0.0, e))) - w) * mix(0.016, 0.001, gloss) / e;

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
}
