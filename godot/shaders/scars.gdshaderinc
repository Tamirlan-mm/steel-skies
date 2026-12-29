// What a round and its splinters have left of the machinery inside: the sheet is beaten in and
// torn, the paint is off, soot lies round it and oil runs down from it. Every scar has a frame
// of its own: z the way the blow went, its reach is 1 (view/ruin.gd).
uniform int scars = 0;
uniform mat4 scar[10];
uniform vec4 scar_is[10];       // reach in m; seed; how wet: oil below it; how black

float scar_hash(vec3 p) {
	p = fract(p * 0.3183099 + vec3(0.11, 0.17, 0.13));
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float scar_noise(vec3 x) {
	vec3 i = floor(x), f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(scar_hash(i), scar_hash(i + vec3(1, 0, 0)), f.x), mix(scar_hash(i + vec3(0, 1, 0)), scar_hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(scar_hash(i + vec3(0, 0, 1)), scar_hash(i + vec3(1, 0, 1)), f.x), mix(scar_hash(i + vec3(0, 1, 1)), scar_hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// how far the metal at this place has given way, in the world
vec3 beaten(vec3 w) {
	vec3 sum = vec3(0.0);
	for (int i = 0; i < scars; i++) {
		vec3 q = (scar[i] * vec4(w, 1.0)).xyz;
		float d = length(q);
		if (d > 1.3) continue;
		vec3 s = vec3(scar_is[i].y * 37.0);
		float k = 1.0 - smoothstep(0.1, 1.2, d);
		vec3 n = vec3(scar_noise(q * 4.1 + s), scar_noise(q * 4.1 + s + 11.3), scar_noise(q * 4.1 + s + 23.7)) - 0.5;
		vec3 o = vec3(0.0, 0.0, 0.42 * k * k) + n * 0.55 * k;
		float r = scar_is[i].x;
		sum += transpose(mat3(scar[i])) * o * r * r;
	}
	return sum;
}

// the look of it: `c` the paint, `shine` how wet; returns the new colour
vec3 scarred(vec3 w, vec3 c, float rough_, inout float shine) {
	for (int i = 0; i < scars; i++) {
		vec3 q = (scar[i] * vec4(w, 1.0)).xyz;
		float r = scar_is[i].x;
		float d = length(q);
		vec3 s = vec3(scar_is[i].y * 37.0);
		if (d < 2.4) {
			float n = scar_noise(q * 3.3 + s) * 0.55 + scar_noise(q * 9.7 + s) * 0.30 + rough_ * 0.15;
			float soot = (1.0 - smoothstep(0.35, 2.2, d + (n - 0.5) * 1.1)) * scar_is[i].w;
			c = mix(c, c * 0.16 + vec3(0.006), soot * 0.88);
			float e = d + (n - 0.5) * 0.95;
			float off = 1.0 - smoothstep(0.62, 0.70, e);
			c = mix(c, vec3(0.34, 0.325, 0.30) * (0.45 + 1.0 * rough_), off * (0.35 + 0.65 * smoothstep(0.42, 0.62, n)));
			float lip = smoothstep(0.17, 0.21, e) * (1.0 - smoothstep(0.21, 0.29, e));
			c = mix(c, vec3(0.52, 0.50, 0.47), lip * 0.8);               // the torn edge is bright
			c *= mix(1.0, 0.035, 1.0 - smoothstep(0.16, 0.20, e));       // torn open: nothing but dark behind
			shine = max(shine, 0.5 * off);
		}
		if (scar_is[i].z > 0.0) {
			// it runs down in threads, broad at first
			vec3 to = (transpose(mat3(scar[i])) * q) * r * r;            // from the scar, in the world, m
			float down = -to.y;
			float aside = length(to.xz);
			if (down > -0.3 * r && down < 0.75 && aside < 1.2 * r) {
				float th = scar_noise(vec3(q.xy * 7.0, 1.0) + s) * 0.6 + scar_noise(vec3(to.x * 60.0, to.z * 60.0, 3.0) + s) * 0.4;
				float wet = smoothstep(0.44, 0.52, th + 0.30 * (1.0 - smoothstep(0.0, 0.30, down)) - 0.35 * smoothstep(0.35, 0.75, down)) * (1.0 - smoothstep(0.8, 1.2, aside / r)) * scar_is[i].z;
				c = mix(c, c * vec3(0.22, 0.17, 0.11), wet);
				shine = max(shine, wet);
			}
		}
	}
	return c;
}
