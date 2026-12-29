class_name Reel extends Control
## What is written over the kill cam, like the titles of a film of the time: whose tank, what came how
## far, what it struck.

const INK := Color(0.955, 0.935, 0.875)
const DIM := Color(0.80, 0.78, 0.72)
const RATE := 14.0            ## times a second the film shifts in its gate
var show_: Replay
var many := 1                 ## films there are to choose from
var which := 0
var _u := 1.0
var _weave := Vector2.ZERO
var _light := 1.0
var _tick := -1


func setup(r: Replay) -> Reel:
	show_ = r
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	process_mode = Node.PROCESS_MODE_ALWAYS
	return self


func _process(_dt: float) -> void:
	if visible: queue_redraw()


func _wide(s: String, px: float, face: String) -> float:
	return Mark.font(face).get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, int(px * _u)).x


## Letters let through the film: a little light runs out round them, and under it a shadow, so that they can be read on
## a bright field. `to`: -1 they begin at `at`, 0 they stand in the middle of it, 1 they end there.
func _text(at: Vector2, s: String, px: float, c: Color, face := "book_bold", to := -1) -> float:
	var f := Mark.font(face)
	var n := int(px * _u)
	var w := _wide(s, px, face)
	at += _weave - Vector2(w * (to + 1) * 0.5, 0)
	for q: Array in [[9.0, 0.16], [5.0, 0.30], [2.4, 0.42]]: draw_string_outline(f, at + Vector2(0.8, 1.4) * _u, s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, int(q[0] * _u), Color(0, 0, 0, q[1] * c.a))
	draw_string(f, at, s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, Color(c * _light, c.a))
	return w


func _draw() -> void:
	if not show_.on: return
	_u = size.y / 1080.0
	var t := show_.t
	var m := show_.marks_at
	if int(t * RATE) != _tick:
		_tick = int(t * RATE)
		_weave = Vector2(randf_range(-0.35, 0.35), randf_range(-0.55, 0.55)) * _u
		_light = randf_range(0.965, 1.0)
	var bar := size.y * 0.085 * smoothstep(0.0, 0.4, t)
	_gate(bar)
	var edge := 60.0 * _u
	var a := smoothstep(0.1, 0.6, t)
	var x := edge + _text(Vector2(edge, bar - 31 * _u), "Повтор", 33, Color(INK, a), "title")
	if many > 1: _text(Vector2(x + 22 * _u, bar - 31 * _u), "%d из %d" % [which + 1, many], 25, Color(DIM, a))
	_text(Vector2(size.x - edge, bar - 31 * _u), "Пробел — дальше" + ("   ·   ← → — другой танк" if many > 1 else ""), 25, Color(DIM, a), "book_bold", 1)
	var facts := show_.facts()
	_text(Vector2(size.x * 0.5, size.y - bar + 55 * _u), "   ·   ".join(facts if t > m.touch else facts.slice(0, 2)), 26, Color(INK, a), "book_bold", 0)
	if t > m.touch: _labels()
	if t > m.last:
		var k := smoothstep(0.0, 0.5, t - m.last)
		var mid := size.x * 0.5
		var w := _text(Vector2(mid, bar + 74 * _u), show_.headline(), 64, Color(INK, k), "title", 0)
		w = maxf(w, _text(Vector2(mid, bar + 122 * _u), show_.outcome(), 30, Color(INK, k), "book_bold", 0))
		var y := bar + 88 * _u
		draw_line(Vector2(mid - w * 0.5 * k, y) + _weave, Vector2(mid + w * 0.5 * k, y) + _weave, Color(INK, 0.75 * k), 1.6 * _u, true)
	if t < 0.35: draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 1.0 - t / 0.35))
	var left: float = m.end - t
	if left < 0.35: draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 1.0 - maxf(0.0, left) / 0.35))


## The window of the projector: black round the picture, its corners round.
func _gate(bar: float) -> void:
	draw_rect(Rect2(0, 0, size.x, bar), Color.BLACK)
	draw_rect(Rect2(0, size.y - bar, size.x, bar), Color.BLACK)
	var r := 26.0 * _u * minf(1.0, bar / (40.0 * _u))
	if r < 1.0: return
	for i in 4:
		var c := Vector2(size.x if i % 2 else 0.0, size.y - bar if i > 1 else bar)
		var d := Vector2(-1.0 if i % 2 else 1.0, -1.0 if i > 1 else 1.0)
		var p := PackedVector2Array([c])
		for k in 9:
			var w := k / 8.0 * PI * 0.5
			p.append(c + d * r * (Vector2.ONE - Vector2(sin(w), cos(w))))
		draw_colored_polygon(p, Color.BLACK)


## Captions stand in two columns beside the tank, in the order of height of what they name.
func _labels() -> void:
	var cols := [[], []]
	var many_ := [0, 0]
	for n: Dictionary in show_.notes: if n.has("side") and n.text != "": many_[n.side] += 1
	var mid := size.x * 0.5
	# the eye has come to rest: every caption goes once more to the side it is nearer to
	if show_.t >= show_.marks_at.last - 0.35 and show_.notes.any(func(n: Dictionary) -> bool: return not n.has("rest")):
		for n: Dictionary in show_.notes:
			n.erase("side")
			n.rest = true
		many_ = [0, 0]
	for n: Dictionary in show_.notes:
		if show_.t < n.born or n.text == "": continue
		if show_.cam.is_position_behind(n.at): continue
		var p := show_.cam.unproject_position(n.at) * (size / show_.cam.get_viewport().get_visible_rect().size)
		# a caption keeps the side it has come up on; that is the nearer one, unless it is full
		if not n.has("side"):
			n.side = 0 if p.x < mid else 1
			if many_[n.side] >= 5 and many_[1 - n.side] < 5: n.side = 1 - n.side
			many_[n.side] += 1
		cols[n.side].append([p, n])
	for side in 2:
		var list: Array = cols[side]
		list.sort_custom(func(a: Array, b: Array) -> bool: return a[0].y < b[0].y)
		var step := 78.0 * _u
		var y := size.y * 0.54 - list.size() * step * 0.5
		var x := size.x * (0.235 if side == 0 else 0.765)
		for q: Array in list:
			var n: Dictionary = q[1]
			var k: float = clampf((show_.t - n.born) / 0.25, 0.0, 1.0)
			var c := Color(n.tone, k)                 # the colour of the thing itself in the picture
			var words := Color(INK.lerp(n.tone, 0.45 if n.bad == 2 else 0.25), k)
			var from := Vector2(x, y)
			var knee := Vector2(x + (34.0 if side == 0 else -34.0) * _u, y)
			var at := x + (-10.0 if side == 0 else 10.0) * _u
			var to := 1 if side == 0 else -1
			var w := _text(Vector2(at, y + 9 * _u), n.text, 31 if n.bad > 0 else 27, words, "book_bold", to)
			if n.sub != "": w = maxf(w, _text(Vector2(at, y + 42 * _u), n.sub, 25, Color(INK, 0.9 * k), "book_bold", to))
			draw_line(from + Vector2((-w - 14.0 * _u) if side == 0 else (w + 14.0 * _u), 17 * _u), from + Vector2(0, 17 * _u), Color(c, 0.45 * k), 1.5 * _u, true)
			draw_polyline(PackedVector2Array([from, knee, knee.lerp(q[0], k)]), Color(c, 0.85 * k), 1.8 * _u, true)
			draw_circle(q[0], 5.0 * _u * k, c, true, -1.0, true)
			y += step
