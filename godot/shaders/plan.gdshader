shader_type canvas_item;
// The tank from above in white lines, its turret turned as it stands (tools/hud/lines.py): red the hull,
// green the turret, blue the shape of the turret, which hides what is under it.
render_mode unshaded;
uniform sampler2D plan : filter_linear_mipmap, repeat_disable;
uniform float yaw = 0.0;         // of the turret, rad, to the left
uniform float axis = 0.28;       // m ahead of the hull's middle: what the turret turns on, the middle of this square
uniform float side = 11.4;       // m the square is wide
uniform float shade = 0.4;       // how dark it is round the lines
uniform float k = 1.0;

vec2 at(vec2 p) { return vec2(0.5 + p.x / 4.4, 0.5 - (axis - p.y - 1.2) / 9.1955); }
vec3 seen(vec2 p, float lod) {
	vec2 uv = at(p);
	vec2 in_ = step(vec2(0.0), uv) * step(uv, vec2(1.0));
	return textureLod(plan, uv, lod).rgb * in_.x * in_.y;
}

void fragment() {
	vec2 p = (UV - 0.5) * side;
	float c = cos(yaw), s = sin(yaw);
	vec2 q = vec2(c * p.x - s * p.y, s * p.x + c * p.y);
	// as sharp as the screen can show it, whatever its size there
	float lod = max(0.0, log2(length(dFdx(p)) / 4.4 * float(textureSize(plan, 0).x)));
	vec3 hull = seen(p, lod), up = seen(q, lod);
	float line = max(hull.r * (1.0 - 0.88 * up.b) * 0.8, up.g);
	line = clamp(line * (1.0 + 0.45 * lod), 0.0, 1.0);
	float dark = clamp((seen(p, lod + 3.0).r + seen(q, lod + 3.0).g) * 2.2, 0.0, 1.0) * shade;
	float a = line + dark * (1.0 - line);
	COLOR = vec4(vec3(0.97, 0.955, 0.90) * line / max(a, 0.001), a * k);
}
