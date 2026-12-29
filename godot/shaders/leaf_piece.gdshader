shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx, depth_prepass_alpha, alpha_to_coverage;
#define PIECE
#include "res://shaders/leaf.gdshaderinc"
