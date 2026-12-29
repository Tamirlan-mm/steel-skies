class_name Reel extends Control
## What is written with the kill cam, as in a training film of the time: the picture in a straight black gate, on it only thin
## white lines and numbers, and every word on the black: whose tank and why above, what came and what it struck below.

const INK := Color(0.955, 0.935, 0.875)
const DIM := Color(0.80, 0.78, 0.72)
const TOP := 112.0
const LOW := 76.0
const ROW := 44.0
var show_: Replay
var many := 1                 ## films there are to choose from
var which := 0
var _u := 1.0
var _rows := 0.0              ## how far the lower black has come up, in lines of the list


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


## `to`: -1 it begins at `at`, 0 it stands in the middle of it, 1 it ends there.
func _text(at: Vector2, s: String, px: float, c: Color, face := "book_bold", to := -1) -> float:
	var w := _wide(s, px, face)
	draw_string(Mark.font(face), at - Vector2(w * (to + 1) * 0.5, 0), s, HORIZONTAL_ALIGNMENT_LEFT, -1, int(px * _u), c)
	return w


func _draw() -> void:
	if not show_.on: return
	_u = size.y / 1080.0
	var t := show_.t
	var m := show_.marks_at
	var come := smoothstep(0.0, 0.4, t)
	var a := smoothstep(0.1, 0.6, t)
	var list := _struck()
	var edge := 60.0 * _u
	var cols := _columns(show_.notes.filter(func(n: Dictionary) -> bool: return n.text != ""), size.x - 2.0 * edge)
	var across := cols.size()
	var want := float(ceili(list.size() / float(across)))
	_rows = want if t > m.last + 0.5 else 0.0 if t <= m.touch else move_toward(_rows, want, get_process_delta_time() * 3.0)
	var top := TOP * _u * come
	var low := size.y - (LOW + _rows * ROW + (14.0 if _rows > 0.0 else 0.0)) * _u * come
	if t > m.touch: _numbers(list, Rect2(0, top, size.x, low - top))
	draw_rect(Rect2(0, 0, size.x, top), Color.BLACK)
	draw_rect(Rect2(0, low, size.x, size.y - low), Color.BLACK)
	var x := edge + _text(Vector2(edge, top - 44 * _u), "Повтор", 33, Color(INK, a), "title")
	if many > 1: _text(Vector2(x + 18 * _u, top - 44 * _u), "%d из %d" % [which + 1, many], 25, Color(DIM, a))
	_text(Vector2(size.x - edge, top - (62 if many > 1 else 44) * _u), "Дальше: Пробел", 25, Color(DIM, a), "book_bold", 1)
	if many > 1: _text(Vector2(size.x - edge, top - 28 * _u), "Другой танк: ← →", 25, Color(DIM, a), "book_bold", 1)
	if t > m.last:
		var k := smoothstep(0.0, 0.5, t - m.last)
		_text(Vector2(size.x * 0.5, top - 58 * _u), show_.headline(), 46, Color(INK, k), "title", 0)
		_text(Vector2(size.x * 0.5, top - 20 * _u), show_.outcome(), 27, Color(INK, k), "book_bold", 0)
	var facts := show_.facts()
	_text(Vector2(size.x * 0.5, low + 49 * _u), ".   ".join(facts if t > m.touch else facts.slice(0, 2)) + ".", 26, Color(INK, a), "book_bold", 0)
	for i in list.size():
		var n: Dictionary = list[i]
		var at := Vector2(edge + cols[i % across], low + (LOW + 26.0 + floorf(i / float(across)) * ROW) * _u)
		if at.y > size.y - 8.0 * _u: continue                # the black has not come up that far yet
		var c := Color(INK if n.bad > 0 else DIM, clampf((t - n.born) / 0.25, 0.0, 1.0))
		_text(at + Vector2(30 * _u, 0), "%d" % (i + 1), 30, c, "title", 1)
		var w := _text(at + Vector2(44 * _u, 0), n.text, 26, c, "book_bold" if n.bad > 0 else "book")
		if n.sub != "": _text(at + Vector2(44 * _u + w, 0), ", " + n.sub, 25, c, "book")
	if t < 0.35: draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 1.0 - t / 0.35))
	var left: float = m.end - t
	if left < 0.35: draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 1.0 - maxf(0.0, left) / 0.35))


## As many columns as the words let stand side by side, each as wide as the longest line in it: where they begin.
func _columns(all: Array, room: float) -> PackedFloat32Array:
	for across in range(clampi(all.size(), 1, 4), 0, -1):
		var wide := PackedFloat32Array()
		wide.resize(across)
		for i in all.size():
			var n: Dictionary = all[i]
			var w := 44.0 * _u + _wide(n.text, 26, "book_bold" if n.bad > 0 else "book") + (_wide(", " + n.sub, 25, "book") if n.sub != "" else 0.0)
			wide[i % across] = maxf(wide[i % across], w)
		var over := room
		for w in wide: over -= w
		if over < 40.0 * _u * across and across > 1: continue
		var at := PackedFloat32Array([0.0])
		for i in across - 1: at.append(at[i] + wide[i] + over / across)
		return at
	return PackedFloat32Array([0.0])


## What has been struck so far and has a name, in the order it was struck: its place in this list is its number.
func _struck() -> Array:
	return show_.notes.filter(func(n: Dictionary) -> bool: return n.text != "" and show_.t >= n.born)


## The numbers stand in two columns, left and right of all that was struck, in the order of height of what they name.
func _numbers(list: Array, frame: Rect2) -> void:
	var seen := []
	var box := Rect2()
	for i in list.size():
		var n: Dictionary = list[i]
		if show_.cam.is_position_behind(n.at): continue
		var p := show_.cam.unproject_position(n.at) * (size / show_.cam.get_viewport().get_visible_rect().size)
		box = Rect2(p, Vector2.ZERO) if seen.is_empty() else box.expand(p)
		seen.append([p, i, n])
	box = box.grow_individual(110.0 * _u, 0.0, 110.0 * _u, 0.0)
	var cols := [[], []]
	for q: Array in seen:
		# a number keeps the side it has come up on, until the eye comes to rest
		var rest: bool = show_.t >= show_.marks_at.last - 0.35
		if not q[2].has("side") or rest and not q[2].has("rest"): q[2].side = 0 if q[0].x < box.get_center().x else 1
		if rest: q[2].rest = true
		cols[q[2].side].append(q)
	for side in 2:
		var col: Array = cols[side]
		col.sort_custom(func(a: Array, b: Array) -> bool: return a[0].y < b[0].y)
		var step := 58.0 * _u
		var x := maxf(box.position.x, 60.0 * _u) if side == 0 else minf(box.end.x, size.x - 60.0 * _u)
		var y := frame.position.y + 50.0 * _u
		for i in col.size():
			var p: Vector2 = col[i][0]
			y = clampf(p.y - 18.0 * _u, y, maxf(y, frame.end.y - 40.0 * _u - step * (col.size() - 1 - i)))
			var k := clampf((show_.t - col[i][2].born) / 0.25, 0.0, 1.0)
			var c := Color(1, 1, 1, 0.95 * k)
			_text(Vector2(x, y + 13 * _u), "%d" % (col[i][1] + 1), 40, c, "title", 0)
			var from := Vector2(x + (22.0 if side == 0 else -22.0) * _u, y)
			var bow := (p - from).orthogonal() * 0.03
			var line := PackedVector2Array()
			for j in 13: line.append(from.lerp(p, j / 12.0 * k) + bow * sin(j / 12.0 * PI) * k)
			draw_polyline(line, c, 2.0 * _u, true)
			y += step
