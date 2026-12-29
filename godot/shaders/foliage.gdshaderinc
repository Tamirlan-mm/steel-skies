// Leaves smaller than a pixel. The averaged picture only says what share of a pixel the leaves cover; cut at a threshold it
// turns a far twig into one lobed blot, like a giant leaf. So the share is thrown as dice instead: a grain that sits still on
// the twig (its cells stay about a pixel wide at any distance) decides pixel by pixel, and a far crown is a stipple of leaves,
// light and sky with the right cover. early: whole twigs are in the picture, not leaves; begin so many halvings sooner.
// Near by, where a leaf has pixels of its own, nothing changes.
float fl_hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float fl_cover(float a, vec2 uv, vec2 size, vec2 dx, vec2 dy, float much, float cut, float early, out float grain_) {
	float l = log2(max(max(length(dx * size), length(dy * size)), 1e-4));
	float lo = floor(l), k = smoothstep(0.2, 0.8, l - lo);
	vec2 q = uv * size;
	float h = mix(fl_hash(floor(q / exp2(lo)) + 17.0 * lo), fl_hash(floor(q / exp2(lo + 1.0)) + 17.0 * (lo + 1.0)), k) - 0.5;
	h /= sqrt(k * k + (1.0 - k) * (1.0 - k));                      // the mix of two is narrower than one
	float far_ = smoothstep(0.5 - early, 2.2 - early, l);
	grain_ = h * far_;                                             // and leaves in light and shade within a pixel
	return a + (h + cut - 0.5) * much * far_ * smoothstep(0.02, 0.12, a) * (1.0 - smoothstep(0.72, 0.94, a));      // bare air stays air, a trunk stays whole
}
