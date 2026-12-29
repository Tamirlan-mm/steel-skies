shader_type spatial;
// Inside the Tiger the light is baked, in three layers: the lamps, the day through the
// slits with the lids shut, the day through open lids. The game sets how strong each is.
render_mode unshaded;
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D orm : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D light : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 layers;
uniform vec3 lamps = vec3(1.0, 0.86, 0.66);
uniform vec3 shut = vec3(0.8, 0.9, 1.0);
uniform vec3 open = vec3(0.0);
uniform float haze = 0.0;
uniform float study = 0.0;             // the kill cam: seen from where nobody ever stands, by a lamp at the eye
uniform float open_sky = 3.0;          // how bright the sky stands before a shot hole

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
#include "res://shaders/scars.gdshaderinc"
// seen from outside through the hatches: by the gun's mask, where the turret has a gap over
// it and round the trunnions, the lamps hung inside must not shine through
uniform mat4 ring;
uniform float from_outside = 0.0;
// the covers of the racks: every corner of the mesh knows by its number which one it is part of
uniform int lids = 0;
uniform sampler2D lid_ids : filter_nearest, repeat_disable;
uniform mat4 lid_move[20];
uniform vec4 bin_open = vec4(0.0);     // right front rack, right rear rack, front box, rear box
uniform vec4 bin_left = vec4(1.0, 1.0, 0.0, 0.0);     // the same on the left
uniform vec3 hatch = vec3(0.0, 1.0, 0.0);             // the hatch in the turret floor: how far open, and where the turret looks
uniform float black_nose = 0.0;
// what moves about in here: 1 the rounds in their places, 2 one thing on the move
uniform int loose = 0;
uniform float lift = 0.0;              // how much of the lamps reaches it now
varying float fill;
varying float turned;                  // a cover on its way down: its dark side sees the light
varying float burns;                   // the lens of the driver's lamp when it is lit
uniform float shine = 0.0;
varying vec3 own;
varying vec3 in_world;
uniform float burn = 0.0;               // 0..1 what the fire has left of it
varying vec3 whole;                    // where it was before it was beaten in
void vertex() {
	own = VERTEX;
	turned = 0.0;
	burns = 0.0;
	if (lids > 0) {
		int id = int(texelFetch(lid_ids, ivec2(VERTEX_ID & 1023, VERTEX_ID >> 10), 0).r * 255.0 + 0.5);
		if (id > 0 && lids == 2) {
			VERTEX = (lid_move[id - 1] * vec4(VERTEX, 1.0)).xyz;
			if (id == 1) turned = bin_open.x;
			if (id == 6) burns = shine;
		}
		else if (id > 0) {
			VERTEX = (lid_move[id - 1] * vec4(VERTEX, 1.0)).xyz;
			turned = id <= 4 ? bin_open.x : id <= 8 ? bin_open.y : id == 9 ? bin_open.z : id == 10 ? bin_open.w :
				id <= 14 ? 1.0 - bin_left.x : id <= 18 ? 1.0 - bin_left.y : id == 19 ? bin_left.z : bin_left.w;
		}
	}
	in_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	whole = in_world;
	if (scars > 0) {
		vec3 way = beaten(in_world);
		in_world += way;
		VERTEX += transpose(mat3(MODEL_MATRIX)) * way;
	}
	fill = 0.0;
	if (loose == 1) {
		// how far its cover is open, how deep it lies, and which way the opening is; the
		// fall of the light into a rack was measured on the left side, where they stand open
		vec4 q = INSTANCE_CUSTOM;
		float deep = max(0.0, q.y - dot(VERTEX.xy, q.zw));
		fill = q.x * (0.70 * exp(-deep / 0.085) + 0.03) * (0.62 + 0.38 * dot(NORMAL.xy, q.zw));
	} else if (loose == 2) {
		vec3 n = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
		fill = lift * (0.72 + 0.28 * n.y);
	}
}
void fragment() {
	if (in_slit(in_world)) discard;
	if (holes > 0 && breached(in_world, true)) discard;
	vec3 c = texture(colour, UV).rgb;
	vec3 m = texture(orm, UV).rgb;
	vec3 l = texture(light, UV).rgb;
	// eight bits are coarse in the dark: half a step of noise, still as the wall, hides the edge
	l += (fract(sin(dot(floor(FRAGCOORD.xy), vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
	l = max(l, 0.0);
	if (loose == 1) l = vec3(fill, 0.1 * fill, 0.35 * fill);
	else if (loose == 2) l = max(l, vec3(fill, 0.1 * fill, 0.35 * fill));
	l.x = max(l.x, turned * (lids == 1 ? 0.52 : 0.34));
	if (lids == 1) {
		// baked with these covers shut. What an open one lets in was measured on the left side,
		// where the racks stand open: it is gone within the first two rounds
		if (own.x < -0.983 && own.y > 1.24) {
			float k = own.z > 0.385 ? bin_open.x : bin_open.y;
			l.x = max(l.x, k * (0.46 * exp((own.x + 0.985) / 0.075) + 0.03));
		} else if (abs(own.x) > 0.742 && abs(own.x) < 0.90 && own.y > 0.75 && own.y < 1.235) {
			bool ahead = own.z > 0.325;
			vec4 bins = own.x < 0.0 ? bin_open : bin_left;
			l.x = max(l.x, (ahead ? bins.z : bins.w) * 0.42 * exp((own.y - (ahead ? 1.23 : 1.19)) / 0.16));
		} else if (hatch.x > 0.0 && own.y > 0.69 && own.y < 1.0 && own.x > -0.72 && own.x < -0.32) {
			// under the floor: what stands below the open hatch
			vec2 p = own.xz - vec2(0.0, 0.282);
			p = vec2(hatch.y * p.x - hatch.z * p.y, hatch.z * p.x + hatch.y * p.y);
			l.x = max(l.x, hatch.x * smoothstep(-0.18, -0.30, p.x) * (1.0 - smoothstep(0.60, 0.78, length(p))) * 0.40 * exp((own.y - 0.96) / 0.30));
		}
	}
	l = l * l * layers;
	vec3 e = lamps * l.x + shut * l.y + open * l.z;
	float g = texture(grain, own.xz * 4.0 + own.yy).g;
	c *= 1.0 + (g - 0.5) * 0.2;
	c *= mix(1.0, 0.16, black_nose * smoothstep(0.715, 0.720, own.z));
	float wet = 0.0;
	if (scars > 0) c = scarred(whole, c, g, wet);
	if (burn > 0.0) {
		// soot from the roof down, pale ash on what lies low, the paint in scales
		float n = scar_noise(own * 5.0) * 0.6 + scar_noise(own * 17.0) * 0.4;
		float off = smoothstep(0.0, 0.06, burn * 1.3 - 0.35 - 0.6 * n);
		c = mix(c, mix(c * vec3(0.30, 0.24, 0.20), vec3(0.30, 0.27, 0.24) * (0.5 + g), off), smoothstep(0.0, 0.35, burn));
		c = mix(c, vec3(0.036, 0.033, 0.030) * (0.5 + g), smoothstep(0.1, 0.7, burn) * smoothstep(0.25, 0.75, n + 0.22 * (own.y - 0.9)) * 0.92);
	}
	vec3 lit = c * e * mix(1.0, m.r, 0.45);
	if (wet > 0.0) {
		// facets of torn metal, and oil: the picture has no normals of its own for what has been bent
		vec3 n = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)) + vec3(0.0, 0.0, 1e-12));
		n *= sign(dot(n, VIEW));
		vec3 h = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz + VIEW);
		lit += e * pow(max(dot(n, h), 0.0), 20.0) * wet * 0.30;
	}
	if (loose > 0) {
		// lacquer on steel: the lamps under the roof run along the case
		vec3 h = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz + VIEW);
		lit += lamps * l.x * pow(max(dot(normalize(NORMAL), h), 0.0), 26.0) * (1.0 - m.g) * 0.55;
	}
	if (holes > 0) {
		// the daylight a shot hole lets in, and the paint that came off round it
		vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
		for (int i = 0; i < holes; i++) {
			if (hole_back[i].w < 0.5) continue;
			vec3 q = (hole[i] * vec4(in_world, 1.0)).xyz - vec3(0.0, 0.0, hole_size[i].w);
			float d = length(q), on = 1.0 - smoothstep(0.02, 0.05, abs(dot(q, hole_back[i].xyz)));
			if (on > 0.0 && d < hole_size[i].z * 2.6) {
				float k = hole_far(q, hole_back[i].xyz, hole_face[i].w + 0.61) / hole_size[i].z;
				vec3 steel = vec3(0.30, 0.285, 0.27) * (0.6 + 0.8 * g) * e * m.r;
				lit = mix(lit, steel, on * (1.0 - smoothstep(1.06, 1.16 + 0.22 * g, k)));
				lit *= mix(1.0, 0.55 + 0.45 * smoothstep(1.0, 2.3, k + (g - 0.5) * 0.5), on);
			}
			if (q.z > 0.0) {
				vec3 to = (hole[i] * vec4(n, 0.0)).xyz;
				lit += c * vec3(0.62, 0.70, 0.80) * open_sky * hole_size[i].x * hole_size[i].x * smoothstep(0.45, 0.95, q.z / d) * max(dot(to, -q / d), 0.0) / (d * d + 0.01);
			}
		}
	}
	lit += burns * vec3(0.85, 0.045, 0.02) * (0.35 + 0.65 * pow(max(dot(normalize(NORMAL), normalize(VIEW)), 0.0), 2.0));
	float far = length(VERTEX);
	lit = mix(lit, vec3(0.32, 0.31, 0.29) * (e * 0.25 + 0.03), clamp(haze * (1.0 - exp(-far * 1.6)), 0.0, 0.85));
	if (from_outside > 0.5) {
		vec3 t = (ring * vec4(in_world, 1.0)).xyz;
		lit *= mix(1.0, 0.03, smoothstep(0.20, 0.70, t.z) * smoothstep(0.02, 0.10, t.y));
	}
	if (study > 0.0) lit = max(lit, study * c * mix(1.0, m.r, 0.6) * (0.10 + 0.42 * abs(dot(normalize(NORMAL), normalize(VIEW)))));
	ALBEDO = lit;
}
