shader_type spatial;
// The red and blue pencil: lacquer, wood where the knife went, lead at both ends. The shape is made by Things.pencil().
uniform vec3 red : source_color = vec3(0.40, 0.055, 0.04);
uniform vec3 blue : source_color = vec3(0.045, 0.085, 0.24);
uniform sampler2D words : repeat_disable, filter_linear_mipmap, hint_default_black;       // what the factory has stamped on it: the upper half on the German one
uniform float whose = 0.0;
uniform float long = 128.0;
uniform sampler2D web : repeat_enable, filter_linear_mipmap;
varying vec3 at;                          // x along it from the red end, mm

void vertex() { at = VERTEX * 100.0; }

void fragment() {
	float h = 0.5 * long - abs(at.x);    // from the nearer point
	float r = length(at.yz);
	float cone = h * 0.19 + 0.45;
	float a = atan(at.z, at.y);
	float side = mod(a, 1.0472) - 0.5236;
	float hex = 3.45 / cos(side);
	float n = texture(web, vec2(at.x * 0.02, a * 0.6)).r;
	float cut = smoothstep(-0.16, 0.10, cone - hex + (n - 0.5) * 0.45 + 0.12 * sin(a * 6.0 + at.x));
	float lead = 1.0 - smoothstep(1.55, 1.75, cone + (n - 0.5) * 0.2);
	vec3 paint = at.x < 0.0 ? red : blue;
	float chip = smoothstep(0.70, 0.78, texture(web, vec2(at.x * 0.011 + 0.3, a * 0.22)).r + 0.16 * smoothstep(0.40, 0.52, abs(side)));
	vec3 grain = vec3(0.60, 0.36, 0.19) * (0.75 + 0.5 * texture(web, vec2(at.x * 0.004, a * 1.4)).r);
	vec3 body = mix(grain, mix(paint * (0.85 + 0.3 * n), grain * 0.8, chip * 0.8), cut);
	float gold = step(abs(at.x), 0.45) * cut;
	vec2 q = vec2((at.x + 47.0) / 40.0, 0.5 - at.z / 3.4);
	if (at.y > 0.0 && q == clamp(q, 0.0, 1.0)) gold = max(gold, texture(words, vec2(q.x, (q.y + whose) * 0.5)).r * cut * (1.0 - chip) * smoothstep(0.25, 0.5, n + 0.1));
	ALBEDO = mix(mix(body, vec3(0.55, 0.36, 0.12), gold), paint * 0.75, lead);
	ROUGHNESS = mix(mix(0.80, mix(0.42 + 0.30 * n, 0.8, chip), cut), 0.5, lead);
	SPECULAR = 0.35;
}
