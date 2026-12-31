// The two tanks as boxes, so that leaves and grass bend round them and never grow inside.
// Each matrix takes the world to a box from -1 to 1; all noughts while there is no tank.
global uniform mat4 tank_hull_a;
global uniform mat4 tank_turret_a;
global uniform mat4 tank_hull_b;
global uniform mat4 tank_turret_b;

bool in_box(mat4 m, vec3 w, float k) {
	vec3 q = abs((m * vec4(w, 1.0)).xyz);
	return m[3][3] > 0.5 && max(q.x, max(q.y, q.z)) < k;
}

bool in_tank(vec3 w) {
	return in_box(tank_hull_a, w, 0.985) || in_box(tank_turret_a, w, 0.985) || in_box(tank_hull_b, w, 0.95) || in_box(tank_turret_b, w, 0.95);
}

// is a corner of a leaf so near that a part of the leaf may be inside? The boxes are no thinner than two metres
bool close_to_tank(vec3 w) {
	return in_box(tank_hull_a, w, 3.0) || in_box(tank_turret_a, w, 3.0) || in_box(tank_hull_b, w, 3.0) || in_box(tank_turret_b, w, 3.0);
}

// what springs gives way to the nearest side of the armour, but no branch goes further than it can bend
vec3 aside(mat4 m, vec3 w) {
	if (m[3][3] < 0.5) return w;
	vec3 q = (m * vec4(w, 1.0)).xyz;
	if (max(abs(q.x), max(abs(q.y), abs(q.z))) >= 1.0) return w;
	vec3 x = vec3(m[0][0], m[1][0], m[2][0]), y = vec3(m[0][1], m[1][1], m[2][1]), z = vec3(m[0][2], m[1][2], m[2][2]);
	vec3 far = vec3((1.0 - abs(q.x)) / length(x), (1.0 - q.y) / length(y), (1.0 - abs(q.z)) / length(z));
	vec3 out_ = far.x < far.y && far.x < far.z ? normalize(x) * sign(q.x) * far.x : far.y < far.z ? normalize(y) * far.y : normalize(z) * sign(q.z) * far.z;
	return w + out_ * min(1.0, 0.9 / max(length(out_), 1e-3));
}

vec3 shoved(vec3 w) {
	return aside(tank_turret_b, aside(tank_hull_b, aside(tank_turret_a, aside(tank_hull_a, w))));
}
