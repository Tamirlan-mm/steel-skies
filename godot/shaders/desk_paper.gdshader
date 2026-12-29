shader_type spatial;
#include "desk_paper.gdshaderinc"
// UV2.x: mm from the rim, which the mesh knows

void fragment() {
	if (holes.x > 0.0 && UV.x * mm.x < 24.0 && hole(UV * mm, fwidth(UV.x) * mm.x) > 0.5) discard;
	vec3 albedo;
	vec2 slope;
	float rough;
	paper(UV, dFdx(UV), dFdy(UV), UV2.x, albedo, slope, rough);
	NORMAL = normalize(normalize(NORMAL) - normalize(TANGENT) * slope.x - normalize(BINORMAL) * slope.y);
	ALBEDO = albedo;
	ROUGHNESS = rough;
	SPECULAR = mix(0.20, 0.42, gloss);
}
