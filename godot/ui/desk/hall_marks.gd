class_name HallMarks extends RefCounted
## What the sheets of the hall can carry besides the pieces of every page.


## Words, dots, the key that does it. The pencil goes under it while the pointer is there.
class Line extends Pieces.Choice:
	signal other                    ## the right button
	signal rolled(way: int)         ## the wheel
	var usable := true
	var out := false                ## struck out with blue: there is nothing of the kind here
	var _blue: Stroke
	var _red: Stroke

	func _warm(on: bool) -> void:
		if _line_ == null:
			var y := rise + pitch * U * 0.50
			var end := cols() * pitch * U
			_line_ = stroke(sweep(Vector2(-pitch * 4.0, y), Vector2(end + pitch * 2.0, y - pitch * U * 0.06), 0.008), pitch * U * 0.22, LEAD, "lead", 0.0)
		_line_.grow(1.0 if on else 0.0)
		if on and page: page.heard.emit("pencil")

	## Red: this one holds.
	func pick(on := true) -> void:
		if on == picked: return
		picked = on
		if _red == null or not is_instance_valid(_red): _red = _across(pitch * U * 0.62, RED, 0.40, 0.0)
		_red.grow(1.0 if on else 0.0)

	func _across(y: float, ink_: Color, wide_: float, grown: float) -> Stroke:
		var n := left.length() if dots == "" or right == "" else cols()
		return stroke(sweep(Vector2(-pitch * 3.0, rise + y), Vector2(n * pitch * U + pitch * 2.0, rise + y - pitch * 0.8), 0.010), pitch * U * wide_, ink_, "crayon", grown)

	## Can it be used here? If not it is pale, and struck out where `strike` says so.
	func can(yes: bool, strike := false) -> void:
		strike = strike and not yes
		if yes == usable and strike == out: return
		usable = yes
		mouse_filter = Control.MOUSE_FILTER_STOP if yes else Control.MOUSE_FILTER_IGNORE
		focus_mode = Control.FOCUS_ALL if yes else Control.FOCUS_NONE
		colour.a = 1.0 if yes else 0.55
		out = strike
		_strike()
		stir()

	func _strike() -> void:
		if out == (_blue != null and is_instance_valid(_blue)): return
		if out:
			_blue = _across(-pitch * U * 0.34, BLUE, 0.40, 1.0)
			_blue.show_behind_parent = false
		else:
			_strokes.erase(_blue)
			_blue.queue_free()
			_blue = null

	func change(l: String, r: String) -> void:
		if l == left and r == right: return
		if _line_ == null: _warm(false)          # so that the parent clears all strokes, which are as long as the old words
		super(l, r)
		_blue = null
		_red = null
		_strike()
		if picked:
			picked = false
			pick()
		if hot: _warm(true)

	func _gui_input(e: InputEvent) -> void:
		var b := e as InputEventMouseButton
		if b and b.double_click and b.button_index == MOUSE_BUTTON_LEFT and dots != "":      # one click too many, not a second wish
			accept_event()
			return
		if e.is_action_pressed("ui_accept") or b and b.pressed and b.button_index == MOUSE_BUTTON_LEFT: used.emit()
		elif b and b.pressed and b.button_index == MOUSE_BUTTON_RIGHT: other.emit()
		elif b and b.pressed and b.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]: rolled.emit(1 if b.button_index == MOUSE_BUTTON_WHEEL_UP else -1)
		else: return
		accept_event()


## The tab of an index card: its number and what it is about, printed for the one army, written by the clerk of the other.
class Tab extends Mark:
	const TALL := {"de": 3.95, "ru": 3.6}         ## mm; the letters of the hand fill all of theirs
	var number := ""
	var text := ""
	var side := "de"
	var front := false
	var low := 0.0                  ## mm it stands lower than the next one
	var _line_: Stroke

	func _init(n: String, what: String, whose := "de") -> void:
		super()
		number = n
		text = what
		side = whose
		chance.seed = hash(what)
		low = chance.randf_range(-0.35, 0.35)
		material = paint("print" if side == "de" else "script")
		alive()

	func says() -> String: return number + " " + text

	func _px() -> int: return int(TALL[side] * U)

	func _w(t: String) -> float: return font("form" if side == "de" else "hand").get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, _px()).x

	## What it needs in width, mm.
	func needs() -> float: return _w(number + " " + text) / U + 1.0

	func _base() -> float: return size.y * (0.70 if front else 0.80) + low * U

	func ink() -> Rect2: return Rect2((size.x - needs() * U) * 0.5, _base() - 36.0, needs() * U, 42.0)

	func _warm(on: bool) -> void:
		if _line_ == null:
			var r := ink()
			_line_ = stroke(sweep(Vector2(r.position.x - 2.0, r.end.y + 4.0), Vector2(r.end.x + 5.0, r.end.y), 0.02), 7.0, LEAD, "lead", 0.0)
		_line_.grow(1.0 if on and not front else 0.0)

	func _gui_input(e: InputEvent) -> void:
		if not (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT): return
		accept_event()
		used.emit()

	func _draw() -> void:
		var at := Vector2(ink().position.x, _base())
		if side == "de":
			draw_string(font("form"), at, number, HORIZONTAL_ALIGNMENT_LEFT, -1, _px(), RED if front else PRINT)
			draw_string(font("form"), at + Vector2(_w(number + " "), 0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, _px(), PRINT)
		else:
			scrawl(at, number, _px(), RED if front else VIOLET, "hand")
			scrawl(at + Vector2(_w(number + " "), 0), text, _px(), VIOLET, "hand")
