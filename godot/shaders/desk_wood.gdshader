shader_type spatial;
// The boards of the table. UV in mm, u along the grain; COLOR.r how dark this board is, COLOR.g where on the picture it was cut.
uniform sampler2D wood : filter_linear_mipmap_anisotropic, repeat_enable, source_color;
uniform sampler2D wood_n : filter_linear_mipmap_anisotropic, repeat_enable;       // slope right, slope up, how rough
uniform vec2 tile = vec2(600.0);          // mm of the table the picture covers, across the grain and along it
uniform float deep = 1.0;
uniform vec3 stain = vec3(1.0);
uniform float rough_at = 0.62;
uniform float rough_by = 0.8;

void fragment() {
	vec2 uv = vec2(UV.y, UV.x) / tile;                  // the grain of the picture runs down
	vec3 n = texture(wood_n, uv).rgb;
	float big = textureLod(wood_n, UV / 1900.0, 4.0).b;
	ALBEDO = texture(wood, uv).rgb * stain * COLOR.r * (0.80 + 0.45 * big);
	vec2 s = (n.rg - 0.5) * 2.0 * deep;
	vec3 t = normalize(TANGENT);
	vec3 b = normalize(BINORMAL);
	NORMAL = normalize(NORMAL + t * s.y + b * s.x);
	ROUGHNESS = clamp(rough_at + (n.b - 0.55) * rough_by, 0.18, 1.0);
	SPECULAR = 0.42;
	AO = COLOR.b;
	AO_LIGHT_AFFECT = 0.7;
}
