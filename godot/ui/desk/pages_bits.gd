class_name Bits extends RefCounted
## What the pages of the game share: how a machine writes, words by hand that can be chosen,
## a whole sheet that can be taken, printed words of which one is underlined.


## As a typewriter puts it: straight quotes, a hyphen for the dash; the Soviet one has no ё.
static func typist(text: String, side: String) -> String:
	for a: Array in [["«", "\""], ["»", "\""], ["—", "-"], ["–", "-"]]: text = text.replace(a[0], a[1])
	return text.replace("ё", "е").replace("Ё", "Е") if side == "ru" else text


## Lines of at most `n` letters; the first is moved in by `first`, the rest by `rest`.
static func broken(text: String, n: int, first := "", rest := "") -> PackedStringArray:
	var out := PackedStringArray()
	for part: String in text.split("\n"):
		if part.strip_edges() == "": continue
		var line := first if out.is_empty() else rest
		var bare := true
		for w: String in part.split(" ", false):
			if not bare and line.length() + 1 + w.length() > n:
				out.append(line)
				line = rest
				bare = true
			line += w if bare else " " + w
			bare = false
		out.append(line)
	return out


## Types paragraphs one under another and gives back where the next one would stand, mm. An entry: [text, first, rest].
static func paragraphs(p: Page, x: float, y: float, n: int, all: Array, step := 4.6, gap := 2.6) -> float:
	for a: Array in all:
		var l := broken(typist(a[0], p.side), n, a[1], a[2])
		p.typed(x, y, "\n".join(l), false, step)
		y += l.size() * step + gap
	return y


## Pencil words at the foot of a sheet that can be chosen, for all that needs no form of its own.
class Word extends Pieces.Note:
	var _line: Mark.Stroke

	func _init(what: String, high := 6.0, ink_ := LEAD, tilt := -2.0) -> void:
		super(what, high, ink_, tilt)
		alive()

	func ink() -> Rect2: return Rect2(Vector2.ZERO, size)

	func _warm(on: bool) -> void:
		if _line == null: _line = stroke(sweep(Vector2(-10, rise + 14), Vector2(size.x + 12, rise + 8)), 11.0, RED, "crayon", 0.0)
		_line.grow(1.0 if on else 0.0)
		if on and page: page.heard.emit("pencil")

	func _gui_input(e: InputEvent) -> void:
		if e.is_action_pressed("ui_accept") or e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			accept_event()
			if is_inside_tree(): await get_tree().create_timer(TIME).timeout
			used.emit()


## The arrows go from each to the next, and from the last to the first, wherever they lie.
static func chain(all: Array[Control]) -> void:
	for i in all.size():
		var to := all[(i + 1) % all.size()]
		all[i].focus_neighbor_bottom = all[i].get_path_to(to)
		all[i].focus_next = all[i].focus_neighbor_bottom
		to.focus_neighbor_top = to.get_path_to(all[i])
		to.focus_previous = to.focus_neighbor_top


## A stamp whose letters leave room under the frame: "В БОЙ" would lose the mark over its Й otherwise.
class Press extends Pieces.Stamp:
	func _px() -> int: return int(tall * U * 1.17)


static func press(p: Page, x: float, y: float, text: String, then: Callable, tall := 10.0) -> Press:
	var m := Press.new(text, tall)
	m.used.connect(then)
	return p.put(m, x, y) as Press


static func word(p: Page, x: float, y: float, what: String, then: Callable, high := 6.4, ink := Mark.LEAD, tilt := -2.0) -> Word:
	var w := Word.new(what, high, ink, tilt)
	w.used.connect(then)
	return p.put(w, x, y) as Word


## The whole sheet is one thing to be taken: a folder, a map to bend over.
class Whole extends Control:
	signal used
	signal warmed(on: bool)
	var hot := false
	var text := ""

	func _init(p: Page, says_: String) -> void:
		text = says_
		size = p.body.size
		focus_mode = Control.FOCUS_ALL
		mouse_filter = Control.MOUSE_FILTER_STOP
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		mouse_entered.connect(grab_focus)
		focus_entered.connect(_warm.bind(true))
		mouse_exited.connect(release_focus)
		focus_exited.connect(_warm.bind(false))

	func says() -> String: return text

	func _warm(on: bool) -> void:
		if hot == on: return
		hot = on
		warmed.emit(on)

	func _gui_input(e: InputEvent) -> void:
		if e.is_action_pressed("ui_accept") or e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			accept_event()
			used.emit()


static func whole(p: Page, says: String, then: Callable, lifted := Callable()) -> Whole:
	var w := Whole.new(p, says)
	w.used.connect(then)
	if lifted.is_valid(): w.warmed.connect(lifted)
	return p.put(w, 0, 0) as Whole


## Printed words of a form, the one that holds is underlined in ink: "нужное подчеркнуть".
class Pick extends Pieces.Live:
	var words: PackedStringArray
	var index := 0
	var tall := 4.4
	var face := "book"
	var _x := PackedFloat32Array()
	var _line: Array[Mark.Stroke] = []

	func _init(list: PackedStringArray, now := 0, high := 4.4, kind := "book", gap := 4.5) -> void:
		super()
		words = list
		index = now
		tall = high
		face = kind
		material = paint("print")
		rise = tall * U * 0.95
		var x := 0.0
		for i in list.size():
			chance.seed = hash(list[i]) + i
			var w := _w(list[i])
			_x.append(x)
			var s := stroke(sweep(Vector2(x - 4.0, rise + 11.0), Vector2(x + w + 5.0, rise + 8.0), 0.02), 7.0, VIOLET, "pen", 1.0 if i == now else 0.0)
			_line.append(s)
			x += w + gap * U
		size = Vector2(x - gap * U, tall * U * 1.5)
		custom_minimum_size = size

	func wants() -> Vector2: return size

	func _w(t: String) -> float: return font(face).get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, int(tall * U)).x

	func says() -> String: return words[index]

	func choose(i: int) -> void:
		i = clampi(i, 0, words.size() - 1)
		if i == index: return
		index = i
		for k in _line.size(): _line[k].grow(1.0 if k == i else 0.0)
		tell(i)

	func by_key(way: int) -> void: choose(posmod(index + (way if way != 0 else 1), words.size()))

	func by_mouse(e: InputEventMouse) -> void:
		if not (e is InputEventMouseButton and e.pressed and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT): return
		for i in range(_x.size() - 1, -1, -1): if e.position.x >= _x[i] - 18.0:
			choose(i)
			return

	func _draw() -> void:
		for i in words.size(): draw_string(font(face), Vector2(_x[i], rise), words[i], HORIZONTAL_ALIGNMENT_LEFT, -1, int(tall * U), PRINT)


static func pick(p: Page, x: float, y: float, words: PackedStringArray, now: int, then: Callable, high := 4.4) -> Pick:
	var s := Pick.new(words, now, high)
	s.changed.connect(then)
	return p.put(s, x, y) as Pick
