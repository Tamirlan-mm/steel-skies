shader_type spatial;
// Corn, meadow and weeds: tufts of pictured stalks or real leaves.
// field > 0: a carpet of tiles that follows the eye, drawn only where the map says this crop stands (land.gdshaderinc);
// field = 0: planted one by one, the instance says where and how big (weeds, garden rows).
// Vertex data: uv; uv2 = (phase, share of the height); colour r = light down in the stand, g = phase.
render_mode world_vertex_coords, cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx, alpha_to_coverage;
#include "res://shaders/land.gdshaderinc"
#include "res://shaders/tanks.gdshaderinc"
#include "res://shaders/foliage.gdshaderinc"
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tint = vec3(1.0);
uniform float cut = 0.4;
uniform float grain = 1.0;
uniform vec3 mean = vec3(0.0);   // what the whole stand comes to from afar
uniform int field = 0;            // the kind of ground it grows on
uniform float high = 1.0;         // how high the tuft was built, m
uniform float reach = 1e6;        // ring of the carpet: up to
uniform float fade_in = 0.0;      // and from
uniform float broad = 1.0;         // thinner sown, as much wider
uniform float stiff = 0.4;
uniform vec2 share = vec2(0.0, 2.0);   // of the fields of its kind it has those with numbers from, to
uniform float row = 0.0;          // metres between rows (potatoes, beds)
uniform float lodge = 0.0;        // how much of it the rain has laid (rye)
uniform float clock = 0.0;             // for pictures of the wind: seconds later
global uniform vec4 land_eye;
global uniform vec4 land_blast;   // where a gun has struck the ground with its breath: x, reach, z, seconds ago
instance uniform vec4 single = vec4(1.0);       // as in card.gdshader
varying vec3 shade;
varying vec3 stands;                 // in the world
varying flat float near_tank;        // only then does it matter where every point of it is

void vertex() {
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec2 p = root.xz;
	float r1 = hash21(p * 3.17), r2 = hash21(p * 5.71 + 11.0), r3 = hash21(p * 2.33 + 29.0);
	float keep = 1.0, tall = high, base = root.y;
	float s = 1.0, lay = 0.0;
	vec2 fall = vec2(0.8, 0.6);
	vec3 v = VERTEX - root;             // turned and as large as the instance is
	shade = vec3(1.0);
	near_tank = 0.0;
	stands = vec3(0.0);
	vec3 w = vec3(p.x, base - 50.0, p.y);      // a point: nothing is drawn
	vec4 b = vec4(0.0);
	if (field > 0) {
		// most of the tufts of a tile do not grow, for the field ends there or the next ring has them: they go before anything else is
		// asked, and every point of every tuft comes this way
		float off = distance(land_eye.xz, p) * mix(0.93, 1.07, r2);
		if (off > reach + 1.0 || off < fade_in * 0.97 - 1.0) keep = 0.0;      // to a metre: into its row it may yet be moved
		else {
			b = textureLod(land_b, land_uv(p + (vec2(r2, r3) - 0.5) * 0.6), 0.0);
			if (land_kind(b.r) != field || b.g < 0.02 || max(abs(p.x), abs(p.y)) > land_frame.x - 2.0) keep = 0.0;
			if (b.a < share.x || b.a >= share.y) keep = 0.0;
		}
	}
	if (keep > 0.5) {
	vec2 t = land_worn(p);
	if (field > 0) {
		vec4 a = textureLod(land_a, land_uv(p), 0.0);
		tall = high * mix(0.86, 1.04, r1) * mix(0.92, 1.05, vnoise(p * 0.09 + b.a * 40.0));
		tall *= mix(0.80, 1.0, smoothstep(0.0, 0.14, b.g + (r2 - 0.5) * 0.06));      // the edge stands lower and thinner
		if (b.g < 0.10) keep *= step(0.25, r3);
		if (row > 0.0) {
			// into the nearest row, whatever the tile says
			float ra = b.b * 3.14159;
			vec2 across = vec2(-sin(ra), cos(ra));
			float along = dot(p, across);
			float to = (floor(along / row) + 0.25) * row - along;
			p += across * (to + (r1 - 0.5) * row * 0.12);
			keep *= step(r2, 0.94);
		}
		keep *= 1.0 - smoothstep(0.45, 0.8, a.r + (r3 - 0.5) * 0.3);
		shade = crop_tint(field, p, b.a) * mix(0.90, 1.10, r3);
		lay = lodge * smoothstep(0.66, 0.78, vnoise(p * 0.055 + b.a * 17.0) * 0.8 + vnoise(p * 0.31) * 0.2);
		float la = vnoise(p * 0.03 + 5.0) * 6.2832;
		fall = vec2(cos(la), sin(la));
		base = land_y(p);
		float d = distance(land_eye.xz, p) * mix(0.93, 1.07, r2);
		s = smoothstep(reach, reach * 0.97, d) * smoothstep(fade_in * 0.97, fade_in, d + 0.001);
		keep *= step(0.01, s);
		float ang = r2 * 6.2832;
		v.xz = mat2(vec2(cos(ang), sin(ang)), vec2(-sin(ang), cos(ang))) * v.xz;
		v *= tall / high * vec3(mix(1.0, 1.15, r3) * broad, 1.0, mix(1.0, 1.15, r3) * broad);
	}
	else {
		shade = (INSTANCE_CUSTOM.r > 0.0 ? INSTANCE_CUSTOM : single).rgb;
		tall = high * length(MODEL_MATRIX[1].xyz);
	}
	float up = UV2.y;
	// where a track has gone, or a belly stands, it is laid the way the wheel went and stays down
	vec3 over = vec3(p.x, base + 0.7, p.y);
	float under = in_box(tank_hull_a, over, 1.0) || in_box(tank_hull_b, over, 1.0) ? 0.86 : 0.0;
	float press = clamp(t.r * 1.5, 0.0, 1.0);
	lay = max(lay * 0.8, max(under, press * 0.95));
	if (press > 0.3 || under > 0.0) { float la = r1 * 1.4 + (r3 < 0.5 ? 0.0 : 3.1416); fall = vec2(cos(la), sin(la)); }
	keep *= 1.0 - smoothstep(0.5, 0.9, t.y);
	float la2 = lay * 1.45, len = v.y;
	v.xz += fall * sin(la2 * smoothstep(0.0, 0.35, up)) * len;
	v.y = max(0.02 + 0.05 * up * r1, len * cos(la2));
	vec2 wind = vec2(0.8, 0.45) * (sin((TIME + clock) * 1.7 + p.x * 0.35 + p.y * 0.22) * 0.5 + sin((TIME + clock) * 3.9 + p.x * 1.3 - p.y * 0.9 + UV2.x * 2.0) * 0.22 + 0.35);
	vec2 q = p + v.xz + wind * up * up * tall * 0.17 * (1.0 - stiff * 0.7) * (1.0 - lay);
	float h = v.y;
	// the blast lays it away from the gun; it springs back and swings once or twice
	vec2 from = p - land_blast.xz;
	float gone = land_blast.w - length(from) / 340.0;
	if (gone > 0.0 && gone < 2.5 && land_blast.y > 0.0) {
		float hit = exp(-length(from) / land_blast.y * 1.6) * (gone < 0.12 ? smoothstep(0.0, 0.03, gone) : exp(-(gone - 0.12) * 2.6) * cos((gone - 0.12) * 9.0)) * (1.0 - lay);
		q += from / max(length(from), 0.3) * hit * up * tall * 0.8;
		h *= 1.0 - 0.6 * abs(hit) * up;
	}
	w = vec3(q.x, base + h - 0.02 + (field > 0 ? land_y(q) - base : 0.0), q.y);
	w = shoved(w);
	if (keep < 0.5) w = vec3(p.x, base - 50.0, p.y);
	near_tank = close_to_tank(w) ? 1.0 : 0.0;
	}
	stands = w;
	VERTEX = w;
	vec3 gn = field > 0 ? land_normal(p, 1.5) : vec3(0.0, 1.0, 0.0);
	NORMAL = normalize(normalize(NORMAL) + gn * 0.6);
}

void fragment() {
	if (near_tank > 0.5 && in_tank(stands)) discard;          // nothing grows between the men's feet
	vec4 t = texture(colour, UV);
	vec2 ux = dFdx(UV), uy = dFdy(UV);
	float gr;
	ALPHA = fl_cover(t.a, UV, vec2(textureSize(colour, 0)), ux, uy, grain, cut, -0.5, gr);
	ALPHA_SCISSOR_THRESHOLD = cut;
	ALPHA_ANTIALIASING_EDGE = cut * 0.75;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(colour, 0));
	vec3 stand = FRONT_FACING ? NORMAL : -NORMAL;
	vec3 px = dFdx(VERTEX), py = dFdy(VERTEX);
	vec3 g = normalize(cross(py, px) + vec3(0.0, 0.0, 1e-12));
	g *= sign(dot(g, VIEW));
	vec3 a = cross(py, g), b = cross(g, px);
	float flip_ = sign(dot(cross(px, py), g));
	vec3 u = normalize((a * ux.x + b * uy.x) * flip_ + vec3(1e-9)), v = normalize((a * ux.y + b * uy.y) * flip_ + vec3(1e-9));
	vec2 n = texture(relief, UV).rg * 2.0 - 1.0;
	vec3 face = normalize(u * n.x - v * n.y + g * sqrt(max(0.05, 1.0 - dot(n, n))));
	NORMAL = normalize(mix(face, stand, 0.65));
	vec3 c = t.rgb * tint * shade * (1.0 + gr * 0.35);
	// who looks down into a stand sees what the sky sees: the lit tops and the leaves under open sky, not the dark between the stalks
	// and so the near ring comes over into the next, whose stalks throw no shadow on each other
	float from_above = max(smoothstep(0.12, 0.5, (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).y), fade_in < 1.0 ? 0.9 * smoothstep(5.0, 22.0, length(VERTEX)) : 0.0);
	float light = field > 0 ? pow(max(COLOR.r, 0.02), mix(1.0, 0.35, from_above)) : COLOR.r;
	if (field > 0 && mean.g > 0.0) c = mix(c, mean * shade, from_above * 0.65 * (1.0 - COLOR.r * 0.6));
	// the shadow the near ring throws on itself would show as a dark ring round the eye
	if (field > 0 && fade_in < 1.0) c *= 1.0 + from_above * (0.35 + 1.5 * (1.0 - COLOR.r));
	ALBEDO = c * mix(0.55, 1.0, light);
	ROUGHNESS = 0.7;
	SPECULAR = 0.2;
	BACKLIGHT = vec3(0.34, 0.33, 0.15) * light;
	AO = light;
	AO_LIGHT_AFFECT = 0.5;
}
