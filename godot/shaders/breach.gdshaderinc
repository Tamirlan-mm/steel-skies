// The holes shot through a tank: whatever lies in the way of the round is cut out of the
// picture, plate, lining and stowage alike. The edge is as ragged as the mesh that fills it
// (view/breach.gd builds that by the same rule).
uniform vec4 bare = vec4(0.0);  // the kill cam: within this ball (middle, radius) the armour is left out
uniform int holes = 0;
uniform mat4 hole[8];           // from the world to the hole: its middle on the outer face, z the way the round went
uniform vec4 hole_size[8];      // radius of the bore, of the crater outside, of the one inside; how deep the inner face lies
uniform vec4 hole_face[8];      // the outer face's normal seen from the hole; w: the seed of its edge
uniform vec4 hole_back[8];      // the inner face's normal; w: 1 if there is an inside behind it

float ragged(float a, float s, float k) {
	return 1.0 + k * (0.10 * sin(2.0 * a + s * 6.3) + 0.08 * sin(3.0 * a + s * 11.7 + 1.0) + 0.06 * sin(5.0 * a + s * 17.1 + 2.0)
		+ 0.045 * sin(9.0 * a + s * 23.9) + 0.03 * sin(14.0 * a + s * 31.3 + 4.0) + 0.02 * sin(23.0 * a + s * 41.7));
}

float hole_far(vec3 q, vec3 n, float s) {        // how far from the middle, along the plate, in parts of the edge there
	q -= n * dot(q, n);
	vec3 u = normalize(vec3(1.0, 0.0, 0.0) - n * n.x), v = cross(n, u);
	return length(q) / ragged(atan(dot(q, v), dot(q, u)), s, 1.0);
}

// 0 where the armour stands, 1 where it is gone, between them the glowing edge
float bared(vec3 w) {
	vec3 d = w - bare.xyz;
	return smoothstep(0.10, 0.0, length(d) + 0.05 * sin(d.x * 9.0) * sin(d.y * 11.0) * sin(d.z * 8.0) - bare.w);
}

bool breached(vec3 w, bool within) {
	for (int i = 0; i < holes; i++) {
		vec3 p = (hole[i] * vec4(w, 1.0)).xyz;
		vec4 r = hole_size[i];
		if (dot(p, p) > 0.7 || p.z < -0.3) continue;
		float s = hole_face[i].w;
		if (p.z > -0.12 && p.z < r.w + 0.13 && length(p.xy) < r.x * ragged(atan(p.y, p.x), s + 0.37, 0.35)) return true;
		if (!within && abs(dot(p, hole_face[i].xyz)) < 0.05 && hole_far(p, hole_face[i].xyz, s) < r.y) return true;
		if (hole_back[i].w > 0.5) {
			vec3 q = p - vec3(0.0, 0.0, r.w);
			if (abs(dot(q, hole_back[i].xyz)) < 0.035 && hole_far(q, hole_back[i].xyz, s + 0.61) < r.z) return true;
		}
	}
	return false;
}
