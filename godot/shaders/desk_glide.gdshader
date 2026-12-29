shader_type canvas_item;
// The eye goes from one table to the next: the one it leaves is seen on its own side of a soft line between the two.
uniform vec2 way = vec2(1.0, 0.0);     // where the eye goes
uniform float edge = 2.0;              // where the line is, parts of the screen from its middle
uniform float soft = 0.16;

void fragment() {
	COLOR = texture(TEXTURE, UV);
	COLOR.a *= 1.0 - smoothstep(edge - soft, edge + soft, dot(UV - 0.5, way));
}
