class_name Bits extends RefCounted
## What the pages of the game share: how a machine writes, the line that leads away from a sheet,
## a whole sheet that can be taken.

static var _places := RegEx.create_from_string("(Малиновк|Двинск|Резекне)[а-я]*")


## As a typewriter puts it: straight quotes, a hyphen for the dash; the Soviet one has no ё, and a staff wrote places in capitals.
static func typist(text: String, side: String) -> String:
	text = Tongue.typed(text)
	for a: Array in [["«", "\""], ["»", "\""], ["—", "-"], ["–", "-"]]: text = text.replace(a[0], a[1])
	if side != "ru": return text
	for m: RegExMatch in _places.search_all(text): text = text.replace(m.get_string(), m.get_string().to_upper())
	return text.replace("ё", "е").replace("Ё", "Е")


## Lines of at most `n` letters; the first is moved in by `first`, the rest by `rest`.
static func broken(text: String, n: int, first := "", rest := "") -> PackedStringArray:
	text = Tongue.say(text)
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


## A typed line that leads away from here: words, dots, the key. `letters` in all.
static func way(p: Page, x: float, y: float, what: String, key: String, then: Callable, letters := 27) -> Pieces.Choice:
	return p.choice(x, y, what, key, then, x + letters * p.pitch + 0.1, 7.4, "" if key == "" else "." if p.side == "de" else ". ")


## The arrows go from each to the next, and from the last to the first, wherever they lie.
static func chain(all: Array[Control]) -> void:
	for i in all.size():
		var to := all[(i + 1) % all.size()]
		all[i].focus_neighbor_bottom = all[i].get_path_to(to)
		all[i].focus_next = all[i].focus_neighbor_bottom
		to.focus_neighbor_top = to.get_path_to(all[i])
		to.focus_previous = to.focus_neighbor_top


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
	w.used.connect(func() -> void: p.heard.emit("page"))
	if lifted.is_valid(): w.warmed.connect(lifted)
	return p.put(w, 0, 0) as Whole
