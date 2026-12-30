class_name HallMarks extends RefCounted
## What the sheets of the hall can carry besides the pieces of every page.


## Words, dots, the key that does it. The pencil goes under it while the pointer is there.
class Line extends Pieces.Choice:
	signal other                    ## the right button
	signal rolled(way: int)         ## the wheel
	var usable := true
	var _ring: Stroke

	func _warm(on: bool) -> void:
		if _line_ == null:
			var y := rise + pitch * U * 0.50
			var end := cols() * pitch * U
			_line_ = stroke(sweep(Vector2(-pitch * 4.0, y), Vector2(end + pitch * 2.0, y - pitch * U * 0.06), 0.008), pitch * U * 0.22, LEAD, "lead", 0.0)
		_line_.grow(1.0 if on else 0.0)

	## A red ring: this one holds.
	func pick(on := true) -> void:
		if on == picked: return
		picked = on
		_round()
		if on and page and is_inside_tree(): page.heard.emit("ring")

	func _round(at_once := false) -> void:
		if _ring and is_instance_valid(_ring): _ring.leave()
		_ring = null
		if not picked: return
		var n := left.length() if dots == "" or right == "" else cols()
		_ring = ring(Rect2(0.0, rise - pitch * U * 0.92, n * pitch * U, pitch * U * 1.06), pitch * U * 0.30)
		if at_once: _ring.grown = 1.0
		else: _ring.grow(1.0, ROUND)

	## Can it be used here? If not it is pale; paler still where there is `none` of the kind.
	func can(yes: bool, none := false) -> void:
		var a := 1.0 if yes else 0.32 if none else 0.55
		if yes == usable and is_equal_approx(colour.a, a): return
		usable = yes
		mouse_filter = Control.MOUSE_FILTER_STOP if yes else Control.MOUSE_FILTER_IGNORE
		focus_mode = Control.FOCUS_ALL if yes else Control.FOCUS_NONE
		colour.a = a
		stir()

	func change(l: String, r: String) -> void:
		if Tongue.typed(l) == left and Tongue.typed(r) == right: return
		if _line_ == null: _warm(false)          # so that the parent clears all strokes, which are as long as the old words
		super(l, r)
		_ring = null
		_round(true)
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
	var text := "":
		set(v): text = Tongue.say(v)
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
