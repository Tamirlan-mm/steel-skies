shader_type spatial;
// Smoke, dust and fire as billboards with a shape of their own: the sheet holds which way
// each point of the puff faces, so the sun lights one side of it.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_mix;
uniform sampler2D sheet : filter_linear_mipmap, repeat_disable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform vec3 sun_dir = vec3(0.3775, 0.7415, -0.5547);
uniform vec3 sun = vec3(2.1, 1.98, 1.78);
uniform vec3 sky = vec3(0.42, 0.50, 0.66);
uniform float heat = 0.0;
uniform float soft = 0.6;
varying vec4 tone;
varying flat vec2 cell;
varying flat vec3 sun_v;
varying float age;

void vertex() {
	float s = length(MODEL_MATRIX[0].xyz);
	float a = INSTANCE_CUSTOM.x;
	vec2 q = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * VERTEX.xy * s;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(1, 0, 0, 0), vec4(0, 1, 0, 0), vec4(0, 0, 1, 0), MODEL_MATRIX[3]);
	vec3 centre = MODELVIEW_MATRIX[3].xyz;
	MODELVIEW_MATRIX = mat4(1.0);
	VERTEX = centre + vec3(q, 0.0);
	float r = fract(float(INSTANCE_ID) * 0.754877 + 0.13);
	float k = floor(r * 16.0);
	cell = vec2(mod(k, 4.0), floor(k / 4.0));
	vec3 v = (VIEW_MATRIX * vec4(sun_dir, 0.0)).xyz;
	sun_v = vec3(mat2(vec2(cos(a), -sin(a)), vec2(sin(a), cos(a))) * v.xy, v.z);
	tone = COLOR;
	age = INSTANCE_CUSTOM.y;
}

void fragment() {
	vec4 t = texture(sheet, (cell + clamp(UV, 0.01, 0.99)) / 4.0);
	vec3 n = vec3(t.rg * 2.0 - 1.0, 0.0);
	n.y = n.y;
	n.z = sqrt(max(0.05, 1.0 - dot(n.xy, n.xy)));
	float d = dot(normalize(n), sun_v);
	float lit = 0.22 + 0.78 * smoothstep(-0.55, 1.0, d);
	// seen against the sun the edge of a puff glows
	lit += 0.35 * smoothstep(0.2, 1.0, -sun_v.z) * (1.0 - t.a);
	vec3 c = tone.rgb * (sun * lit + sky * (0.55 + 0.45 * n.y)) * mix(0.55, 1.0, t.b);
	float hot = heat * smoothstep(0.35, 1.0, t.b * (1.25 - age * 1.15));
	c = mix(c, vec3(9.0, 3.0, 0.55) * (0.35 + t.b), clamp(hot, 0.0, 1.0));
	float z = texture(depth_tex, SCREEN_UV).r;
	vec4 p = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	float gap = VERTEX.z - p.z / p.w;
	ALBEDO = c;
	ALPHA = t.a * tone.a * smoothstep(0.0, soft, gap) * smoothstep(0.25, 1.4, -VERTEX.z);
}
