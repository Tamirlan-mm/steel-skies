shader_type canvas_item;
// A line drawn by hand on a page: UV.x mm along it, UV.y -1..1 across it, COLOR.a how hard it was pressed.
// The tooth of the paper catches the lead; ink fills it.
uniform sampler2D web : repeat_enable, filter_linear_mipmap;
uniform float tooth = 1.0;          // 1 crayon, 0.6 lead, 0.1 ink
uniform float soft = 0.35;          // how much of the width is its edge
varying vec2 at;

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy * 0.1; }

void fragment() {
	float h = texture(web, at / 71.0).r * 0.62 + texture(web, at.yx / 43.0 + 0.31).r * 0.38;
	float in_ = 1.0 - smoothstep(1.0 - soft, 1.0, abs(UV.y) + (h - 0.5) * 0.5 * tooth);
	float hard = COLOR.a * in_;
	float caught = smoothstep(-0.13, 0.13, h - mix(0.86, 0.30, hard));
	COLOR.a = mix(hard, caught * in_ * (0.62 + 0.34 * COLOR.a), tooth);
}
