class_name Reel extends Control
## What is written with the kill cam, as in a training film of the time: the picture in a straight black gate, and on the
## black whose tank it is and what came. What the round has done to it is for the eye alone to find.

const INK := Color(0.955, 0.935, 0.875)
const DIM := Color(0.80, 0.78, 0.72)
const TOP := 112.0
const LOW := 76.0
var show_: Replay
var many := 1                 ## films there are to choose from
var which := 0
var _u := 1.0


func setup(r: Replay) -> Reel:
	show_ = r
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	process_mode = Node.PROCESS_MODE_ALWAYS
	return self


func _process(_dt: float) -> void:
	if visible: queue_redraw()


func _wide(s: String, px: float, face: String) -> float:
	return Mark.font(face).get_string_size(Tongue.say(s), HORIZONTAL_ALIGNMENT_LEFT, -1, int(px * _u)).x


## `to`: -1 it begins at `at`, 0 it stands in the middle of it, 1 it ends there.
func _text(at: Vector2, s: String, px: float, c: Color, face := "book_bold", to := -1) -> float:
	s = Tongue.say(s)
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
	var edge := 60.0 * _u
	var top := TOP * _u * come
	var low := size.y - LOW * _u * come
	draw_rect(Rect2(0, 0, size.x, top), Color.BLACK)
	draw_rect(Rect2(0, low, size.x, size.y - low), Color.BLACK)
	var x := edge + _text(Vector2(edge, top - 44 * _u), "Повтор", 33, Color(INK, a), "title")
	if many > 1: _text(Vector2(x + 18 * _u, top - 44 * _u), "%d из %d" % [which + 1, many], 25, Color(DIM, a))
	_text(Vector2(size.x - edge, top - (62 if many > 1 else 44) * _u), "Дальше: Пробел", 25, Color(DIM, a), "book_bold", 1)
	if many > 1: _text(Vector2(size.x - edge, top - 28 * _u), "Другой танк: ← →", 25, Color(DIM, a), "book_bold", 1)
	_text(Vector2(size.x * 0.5, top - 44 * _u), show_.whose(), 40, Color(INK, a), "title", 0)
	var facts := show_.facts()
	_text(Vector2(size.x * 0.5, low + 49 * _u), ".   ".join(facts if t > m.touch else facts.slice(0, 2)) + ".", 26, Color(INK, a), "book_bold", 0)
	if t < 0.35: draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 1.0 - t / 0.35))
	var left: float = m.end - t
	if left < 0.35: draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 1.0 - maxf(0.0, left) / 0.35))
