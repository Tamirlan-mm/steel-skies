// How a sheet lies before the eyes without a table: the light of the place it is in, from the upper right, and the shadow it throws to the lower left.
uniform float rim = 14.0;                 // mm round the sheet for its shadow
uniform vec3 lit = vec3(1.02, 0.955, 0.85);
uniform float drop = 1.0;                 // how far it stands off what is behind it

// p: mm; the light falls off to the lower left; one corner has risen a little and catches it
vec3 lie(vec2 p, vec2 slope, vec3 albedo) {
	vec2 q = vec2(fract(cut.x * 0.37) < 0.5 ? p.x : mm.x - p.x, mm.y - p.y);
	float c = q.x + q.y;
	slope += vec2(q.x < p.x ? -1.0 : 1.0, 1.0) * -0.10 * (1.0 - smoothstep(0.0, 46.0, c)) * step(1.0, mm.y - 60.0);
	vec3 n = normalize(vec3(-slope, 1.0));
	vec3 to = normalize(vec3(mm.x * 1.15, -mm.y * 0.35, 260.0) - vec3(p, 0.0));
	float light = max(dot(n, to), 0.0) / max(to.z, 0.2);
	float far = 1.08 - 0.30 * length((p / mm - vec2(0.85, 0.1)) * vec2(0.8, 1.0));
	return pow(albedo * light * far * lit, vec3(1.0 / 2.2));
}
