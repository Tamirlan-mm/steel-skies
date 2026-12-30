// The light on what the commander holds. Inside the armour there are no lamps of the engine's:
// the walls carry baked light, and a thing in the hands reckons its own from the lamp, the slits
// of the cupola and the open lid. With his head out it lies in the light of the world.
uniform vec3 lamps = vec3(1.0, 0.86, 0.66);
uniform vec3 shut = vec3(2.4);
uniform vec3 open = vec3(0.0);
uniform float haze = 0.0;
uniform float outside = 0.0;          // 0..1 how far his head is out
uniform float used = 1.0;             // bent close over the paper the eye gets used to its light
uniform mat4 to_turret;
uniform vec3 lamp_at = vec3(0.7, 0.8, 0.06);
uniform vec3 hatch_at = vec3(0.545, 1.1, -0.39);
const float HATCH = 0.24;             // m, the radius of the opening

// It is in his hands, so nothing stands before it: its depth is squeezed into the space just before the eye.
vec4 before_all(mat4 projection, vec3 v) {
	vec4 p = projection * vec4(v, 1.0);
	p.z = 0.90 * p.w + 0.02 * p.z;             // z / w is the near plane over the distance: no more than 1 comes out of it down to a fifth of that plane
	return p;
}

// What falls on it at p, facing n (both in the turret), and what a smooth surface throws back at the eye along v.
vec3 fallen(vec3 p, vec3 n, vec3 v, float gloss, out vec3 sheen) {
	vec3 to = lamp_at - p;
	float d2 = dot(to, to);
	vec3 l = to / sqrt(d2);
	vec3 e = lamps * (0.10 * max(dot(n, l), 0.0) / (d2 + 0.03) + 0.115 * (0.7 + 0.3 * n.y));      // the walls are ivory: much comes back from them
	vec3 up = hatch_at - p;
	float h2 = dot(up, up);
	vec3 u = up / sqrt(h2);
	float round_ = HATCH * HATCH / (h2 + HATCH * HATCH);
	e += open * 0.62 * round_ * max(dot(n, u), 0.0) + open * 0.05;
	e += shut * (0.075 * round_ * max(dot(n, u), 0.0) + 0.024);
	vec3 r = reflect(-v, n);
	float f = 0.04 + 0.96 * pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 5.0);
	vec2 at = p.xz + r.xz * (hatch_at.y - p.y) / max(r.y, 0.05) - hatch_at.xz;
	float sees = r.y > 0.05 ? smoothstep(HATCH * 1.15, HATCH * 0.85, length(at)) : 0.0;
	sheen = gloss * f * (sees * (open * 0.8 + shut * 0.10) + lamps * 9.0 * pow(max(dot(r, l), 0.0), 900.0) + lamps * 0.35 * pow(max(dot(r, l), 0.0), 40.0));
	return e * used;
}
