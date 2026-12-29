shader_type canvas_item;
// Letters on a page: typed, printed, stamped or written. The web of the paper takes the ink unevenly.
uniform sampler2D web : repeat_enable, filter_linear_mipmap;
uniform float tooth = 0.3;          // how much of the web stays bare: print 0.1, ribbon 0.35, stamp 0.6, lead 0.9
uniform float cloth = 0.0;          // the weave of a ribbon
uniform float patch = 0.0;          // a stamp pad gives here more and there less
varying vec2 at;

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy * 0.1; }

void fragment() {
	float h = texture(web, at / 71.0).r * 0.62 + texture(web, at.yx / 43.0 + 0.31).r * 0.38;
	float big = texture(web, at / 640.0 + 0.7, 3.0).r;
	float a = COLOR.a;
	a *= mix(1.0, smoothstep(0.12, 0.58, h), tooth);
	a *= 1.0 - cloth * (0.5 + 0.25 * (sin(at.x * 24.0) + sin(at.y * 24.0)));
	a *= mix(1.0, smoothstep(0.30, 0.56, big + (h - 0.5) * 0.35), patch);
	COLOR.a = a;
}
