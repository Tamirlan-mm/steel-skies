shader_type spatial;
// The air inside the tank. One sheet before the eye, and along every line of sight the
// smoke that really lies between the eye and what it looks at: thick under the roof, thin
// by the floor, a cloud behind the breech after a shot, a draught to the fan and the open
// lids. So it hangs in the turret and has depth, and is not a film over the screen.
render_mode unshaded, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled, fog_disabled, blend_mix;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler3D air : filter_linear, repeat_enable;
uniform mat4 into;                // the world -> the hull
uniform float t = 0.0;
uniform float haze = 0.0;         // sim/fumes.gd: how much hangs in the whole room
uniform float core = 0.0;         // and in the middle of the last round's cloud
uniform vec3 heart = vec3(0.0);   // where that cloud is now
uniform float wide = 0.3;         // and how far it has spread, m
uniform vec4 pull[3];             // the fan, the cupola, the loader's lid: where, and how strong
uniform vec3 lamps = vec3(0.46, 0.44, 0.365);
uniform vec3 day = vec3(0.95, 1.0, 1.05);
const vec3 LOW = vec3(-1.72, 0.45, -1.75);
const vec3 HIGH = vec3(1.72, 3.05, 2.80);
const float STEP = 0.10;          // m; and no more than this many of them:
const int MOST = 24;
const float DENSE = 1.25;         // how much of the light a metre of it takes, at 1

void vertex() { POSITION = vec4(VERTEX.xy, 1.0, 1.0); }

// `up` is the height as the smoke feels it, `soft` the big slow lumps at this place
float thick(vec3 p, float up, out float soft) {
	vec4 n = texture(air, p * 0.40 + vec3(0.004, -0.010, 0.007) * t);
	soft = n.r;
	float bend = n.g - 0.5;
	// it hangs in layers that slide over one another, and tears into strands
	float sheet = texture(air, vec3(p.x * 0.30, p.y * 1.7, p.z * 0.30) + vec3(0.006, -0.012, -0.004) * t + bend * 0.45).b;
	float fine = texture(air, p * vec3(1.1, 1.5, 1.1) + vec3(0.02, -0.05, 0.013) * t + bend * 0.35).a;
	float w = smoothstep(0.40, 0.63, n.r * 0.40 + fine * 0.22 + sheet * 0.38);
	float d = haze * mix(0.30, 1.35, up) * (0.14 + 2.3 * w * w);
	vec3 o = p - heart;
	o.xz *= 0.85;                 // it spreads along the roof sooner than down
	float near = core * exp(-0.5 * dot(o, o) / (wide * wide));
	if (near > 0.01) {
		float roll = texture(air, (p - heart) * 0.42 / max(wide, 0.3) + vec3(0.0, -0.03, 0.02) * t + bend * 0.3).r * 0.62 + fine * 0.38;
		d += near * smoothstep(0.42, 0.60, roll) * 2.2;
	}
	for (int i = 0; i < 3; i++) {
		float under = pull[i].y - p.y;
		if (pull[i].w < 0.02 || under > 0.9) continue;
		vec2 r = (p.xz - pull[i].xz) / (0.10 + 0.35 * max(0.0, under));
		float in_ = pull[i].w * exp(-dot(r, r)) * (1.0 - smoothstep(0.0, 0.9, under));
		if (in_ < 0.02) continue;
		d += (haze + core * 0.15) * in_ * smoothstep(0.35, 0.7, texture(air, vec3(p.x * 1.6, p.y * 0.9 - t * 0.55, p.z * 1.6)).r) * 1.2;
	}
	return d;
}

void fragment() {
	float z = texture(depth_tex, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, max(z, 1e-6), 1.0);
	vec3 end = (into * INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).xyz;
	vec3 eye = (into * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	vec3 dir = end - eye;
	float far = length(dir);
	dir /= far;
	// no further than the walls: what is seen past them is out of doors
	vec3 a = (mix(LOW, HIGH, step(0.0, dir)) - eye) / (dir + vec3(equal(dir, vec3(0.0))) * 1e-5);
	// and not before them either, should the eye be out of doors itself
	vec3 b = (mix(HIGH, LOW, step(0.0, dir)) - eye) / (dir + vec3(equal(dir, vec3(0.0))) * 1e-5);
	float from = max(0.0, max(b.x, max(b.y, b.z)));
	far = clamp(min(far, min(a.x, min(a.y, a.z))) - from, 0.0, 5.0);
	if (far <= 0.0) discard;
	float jump = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	int steps = clamp(int(ceil(far / STEP)), 3, MOST);
	float dl = far / float(steps);
	float clear = 1.0;
	vec3 sum = vec3(0.0);
	for (int i = 0; i < steps; i++) {
		vec3 p = eye + dir * (from + dl * (float(i) + 0.27 + 0.46 * jump));
		float up = smoothstep(0.75, 2.65, p.y);
		float lump;
		float d = thick(p, up, lump);
		if (d < 0.002) continue;
		// the lamps hang under the roof, so a fold is bright above and dull below
		float above = texture(air, (p + vec3(0.0, 0.14, 0.0)) * 0.40 + vec3(0.004, -0.010, 0.007) * t).r;
		float over = d * clamp(1.0 + (above - lump) * 9.0, 0.15, 2.4);
		vec3 s = lamps * mix(0.55, 1.12, up) * (0.30 + 0.90 * exp(-over * 1.3));
		for (int k = 1; k < 3; k++) {
			if (pull[k].w < 0.02) continue;
			vec2 r = (p.xz - pull[k].xz) / (0.26 + 0.12 * max(0.0, pull[k].y - p.y));
			s += day * pull[k].w * exp(-dot(r, r)) * exp(0.9 * (p.y - pull[k].y));
		}
		float took = 1.0 - exp(-d * DENSE * dl);
		sum += clear * took * s;
		clear *= 1.0 - took;
		if (clear < 0.02) break;
	}
	ALPHA = 1.0 - clear;
	ALBEDO = sum / max(1.0 - clear, 1e-4);
}
