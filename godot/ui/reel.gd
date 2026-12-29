class_name Reel extends Control
## What is written over the kill cam: whose tank, what came how far, what it struck.

const INK := Color(0.93, 0.92, 0.88)
const DIM := Color(0.70, 0.70, 0.66)
var show_: Replay
var many := 1                 ## films there are to choose from
var which := 0
var _thin: Font = load("res://ui/PTSansNarrow-Regular.ttf")
var _bold: Font = load("res://ui/PTSansNarrow-Bold.ttf")
var _u := 1.0


func setup(r: Replay) -> Reel:
	show_ = r
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	process_mode = Node.PROCESS_MODE_ALWAYS
	return self


func _process(_dt: float) -> void:
	if visible: queue_redraw()


func _text(at: Vector2, s: String, px: float, c: Color, bold := false, right := false) -> float:
	var f := _bold if bold else _thin
	var n := int(px * _u)
	var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, n).x
	if right: at.x -= w
	draw_string_outline(f, at, s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, int(5 * _u), Color(0, 0, 0, 0.55 * c.a))
	draw_string(f, at, s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, c)
	return w


func _draw() -> void:
	if not show_.on: return
	_u = size.y / 1080.0
	var t := show_.t
	var m := show_.marks_at
	var bar := size.y * 0.085 * smoothstep(0.0, 0.4, t)
	draw_rect(Rect2(0, 0, size.x, bar), Color.BLACK)
	draw_rect(Rect2(0, size.y - bar, size.x, bar), Color.BLACK)
	var edge := 60.0 * _u
	var a := smoothstep(0.1, 0.6, t)
	_text(Vector2(edge, bar - 30 * _u), "Повтор", 30, Color(DIM, a), true)
	if many > 1: _text(Vector2(edge + 130 * _u, bar - 30 * _u), "%d из %d" % [which + 1, many], 26, Color(DIM, a))
	_text(Vector2(size.x - edge, bar - 30 * _u), "Пробел — дальше" + ("   ·   ← → — другой танк" if many > 1 else ""), 26, Color(DIM, a), false, true)
	var y := size.y - bar + 38 * _u
	var facts := show_.facts()
	_text(Vector2(edge, y), "   ·   ".join(facts if t > m.touch else facts.slice(0, 2)), 26, Color(INK, a))
	if t > m.touch: _labels()
	if t > m.last:
		var k := smoothstep(0.0, 0.5, t - m.last)
		_text(Vector2(edge, bar + 78 * _u), show_.headline(), 58, Color(Replay.RED.lerp(INK, 0.15), k), true)
		_text(Vector2(edge, bar + 118 * _u), show_.outcome(), 30, Color(INK, k))
	if t < 0.35: draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 1.0 - t / 0.35))
	var left: float = m.end - t
	if left < 0.35: draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 1.0 - maxf(0.0, left) / 0.35))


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
		var y := size.y * 0.52 - list.size() * step * 0.5
		var x := size.x * (0.235 if side == 0 else 0.765)
		for q: Array in list:
			var n: Dictionary = q[1]
			var k: float = clampf((show_.t - n.born) / 0.25, 0.0, 1.0)
			var c := Color(n.tone, k)
			var from := Vector2(x, y)
			var knee := Vector2(x + (34.0 if side == 0 else -34.0) * _u, y)
			var w := _text(Vector2(x + (-10.0 if side == 0 else 10.0) * _u, y + 9 * _u), n.text, 30 if n.bad > 0 else 26, c, n.bad == 2, side == 0)
			if n.sub != "": w = maxf(w, _text(Vector2(x + (-10.0 if side == 0 else 10.0) * _u, y + 41 * _u), n.sub, 22, Color(INK, 0.85 * k), false, side == 0))
			draw_line(from + Vector2((-w - 14.0 * _u) if side == 0 else (w + 14.0 * _u), 17 * _u), from + Vector2(0, 17 * _u), Color(c, 0.35 * k), 1.5 * _u, true)
			draw_polyline(PackedVector2Array([from, knee, knee.lerp(q[0], k)]), Color(c, 0.85 * k), 1.8 * _u, true)
			draw_circle(q[0], 5.0 * _u * k, c, true, -1.0, true)
			y += step
