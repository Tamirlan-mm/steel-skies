shader_type sky;
// What metal and lacquer on the table see: a dark room, the shade of the lamp, a small grey window.
uniform vec3 lamp = vec3(0.45, 0.80, -0.40);
uniform vec3 warm = vec3(1.0, 0.72, 0.42);

void sky() {
	vec3 d = EYEDIR;
	vec3 c = mix(vec3(0.020, 0.016, 0.013), vec3(0.055, 0.046, 0.038), smoothstep(-0.2, 1.0, d.y));
	float l = dot(d, normalize(lamp));
	c += warm * (6.0 * smoothstep(0.965, 0.985, l) + 0.35 * smoothstep(0.55, 1.0, l));
	vec3 w = vec3(-0.80, 0.55, -0.25);
	vec3 q = d / max(dot(d, normalize(w)), 0.001) - normalize(w);
	float pane = smoothstep(0.20, 0.17, abs(q.y)) * smoothstep(0.16, 0.13, abs(q.z)) * step(0.0, dot(d, w));
	c += vec3(0.42, 0.50, 0.60) * pane * (1.0 - 0.8 * smoothstep(0.012, 0.004, abs(q.z)));
	COLOR = c;
}
