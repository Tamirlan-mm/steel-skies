// A tank that has burnt (after photos of 1941-45; view/pyre.gd). In the first hours nothing on it is
// orange: black soot lies over and about the openings the flame came out of, elsewhere the paint
// scorches brown, blisters and falls off in scales, under it the red-brown primer and pale plate.
// The rubber of the wheels is gone and has left white ash.
uniform float burn = 0.0;               // 0..1 how far the paint has gone
uniform float ash = 0.0;                // 0..1 how far the rubber has
uniform int flues = 0;
uniform vec4 flue[9];                   // the openings in the frame of the model; w: how far the soot reaches, less than 0 on the turret
instance uniform vec2 tyre = vec2(0.0); // of a wheel: radius over the rubber, radius of the rim under it

vec3 burnt(vec3 c, vec3 p, vec3 at, float turret, vec3 n, float g, float pad, inout float rough, inout float metal) {
	float n1 = noise(p * 1.9 + 3.0) * 0.55 + noise(p * 6.7) * 0.30 + noise(p * 19.0) * 0.15;
	float n2 = noise(p * 31.0 + 5.0) * 0.5 + g * 0.5;
	float soot = 0.0, near = 0.0;
	for (int i = 0; i < flues; i++) {
		if (flue[i].w == 0.0 || (flue[i].w < 0.0) != (turret > 0.5)) continue;
		vec3 d = at - flue[i].xyz;
		float reach = abs(flue[i].w);
		d.y *= d.y > 0.0 ? 0.55 : 1.5;                  // it goes up
		float k = length(d) / reach + (n1 - 0.5) * 0.9;
		soot = max(soot, 1.0 - smoothstep(0.35, 1.0, k));
		near = max(near, 1.0 - smoothstep(0.6, 2.2, k));
	}
	// the tyres burnt under the side and blackened it; what ran down draws it out in streaks
	float streak = noise(vec3(at.x * 9.0, at.y * 1.3, at.z * 9.0));
	if (turret < 0.5) soot = max(soot, ash * smoothstep(0.62, 0.85, at.y) * (1.0 - smoothstep(0.95, 1.55, at.y + (n1 - 0.5) * 0.7)) * 0.9);
	soot = clamp(soot * (0.75 + 0.5 * streak), 0.0, 1.0) * smoothstep(0.05, 0.45, burn);
	// the paint: scorched first, then off in scales; under half of it goes for good
	float took = burn * (0.78 + 0.30 * near) - 0.42 - 0.75 * n1;
	float scorched = smoothstep(-0.34, -0.08, took), off = smoothstep(0.0, 0.05, took + (n2 - 0.5) * 0.16);
	c = mix(c, c * vec3(0.40, 0.31, 0.24) + vec3(0.006, 0.004, 0.003), scorched);
	vec3 pale = vec3(0.190, 0.158, 0.122) * (0.45 + 0.95 * n2) * (0.6 + 0.8 * noise(p * 3.7 + 9.0));
	vec3 primer = vec3(0.105, 0.043, 0.028) * (0.7 + 0.6 * g);
	float red = 1.0 - smoothstep(0.0, 0.13, took + (n2 - 0.5) * 0.12);
	c = mix(c, mix(pale, primer, red * 0.85), off);
	c = mix(c, vec3(0.013, 0.012, 0.011) * (0.7 + 0.8 * g), min(1.0, soot * 0.95 + burn * (0.12 + 0.45 * smoothstep(0.35, 0.75, streak))));
	rough = mix(rough, 0.96, max(scorched, soot));
	metal *= 1.0 - 0.92 * max(scorched, soot);
	if (tyre.x > 0.0 && ash > 0.0) {
		float white = ash * clamp(pad + smoothstep(tyre.y - 0.03, tyre.y, length(own_wheel.yz)), 0.0, 1.0);
		c = mix(c, vec3(0.60, 0.59, 0.57) * (0.45 + 0.75 * noise(p * 26.0) + 0.2 * g), white * (0.45 + 0.5 * smoothstep(0.35, 0.6, n1)));
		rough = mix(rough, 1.0, white);
		metal *= 1.0 - white;
	}
	return c;
}
