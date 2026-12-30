class_name Page extends SubViewport
## A sheet of paper with something on it. The content is a tree of Controls laid out in mm of the real
## sheet and drawn only when it changes; Desk lays the page on the table, flat() shows it without one.
## x and y of every call are mm from the left upper corner; y is the line the letters stand on.

signal back                                  ## Esc, or whatever means: put it away
signal drawn                                 ## it looks different now
signal knocked(at: Vector2, force: float)    ## something came down on it, units
signal heard(what: String)                   ## for whoever has sounds: see DeskSound

const U := Mark.U
const A4 := Vector2(210, 297)
const A5 := Vector2(148, 210)
const A5_LYING := Vector2(210, 148)
const RU := Vector2(203, 288)                ## the sheet of Soviet staffs
const RU_HALF := Vector2(144, 203)
const DENSE := 11.0                          ## px in a mm

## The kinds of paper: its colour, how much time has done to it, the holes at the left (mm from the upper edge), how ragged
## its rim is and how much it has curled, mm. A page may add to its own `paper`: "folds" [["h" across or "v" down, at which part
## of it, how sharp]], "stains" [[name in Sheet.STAINS, x, y, mm across, turned by, how strong]], "hole", "holes_at", "torn",
## "stiff", "seed". Which piece of the common wear it shows goes by what is written on it.
const PAPERS := {
	"de": {"tint": Color("f3e5cf"), "worn": 0.95, "holes": [], "ragged": 0.06, "curl": 3.6},
	"de_grey": {"tint": Color("e8dfcd"), "worn": 0.8, "holes": [], "ragged": 0.06, "curl": 3.0},
	"de_form": {"tint": Color("ede0c8"), "worn": 0.8, "holes": [], "ragged": 0.05, "curl": 2.6},
	"ru": {"tint": Color("ecd8b4"), "worn": 1.0, "holes": [], "ragged": 0.13, "curl": 4.0},
	"ru_form": {"tint": Color("e9d9b9"), "worn": 0.95, "holes": [], "ragged": 0.10, "curl": 3.0},
	"ru_radio": {"tint": Color("e9d393"), "worn": 0.9, "holes": [], "ragged": 0.12, "curl": 2.6},      # the thin yellow sheets of the signallers
	"ru_grey": {"tint": Color("dbceb3"), "worn": 0.95, "holes": [], "ragged": 0.12, "curl": 3.0},
	"plain": {"tint": Color("e9e5da"), "worn": 0.12, "holes": [], "ragged": 0.0, "curl": 1.4},      # of our own day
}

var mm := A5
var paper := {}
var side := "de"
var pitch := 2.54                            ## mm, the letters of the machine this page was typed on
var face: Texture2D                          ## what was printed on the whole of it before: a map
var relief: Texture2D                        ## and the folds of that
var body := Control.new()
var _over: Mark
var _in := false


## `size_mm`: the real sheet; `kind`: one of PAPERS, or such a dictionary; `machine`: "de" or "ru".
func _init(size_mm := A5, kind: Variant = "de", machine := "") -> void:
	mm = size_mm
	paper = PAPERS[kind].duplicate(true) if kind is String else kind
	side = machine if machine != "" else "ru" if kind is String and (kind as String).begins_with("ru") else "de"
	name = "Page"
	disable_3d = true
	transparent_bg = true
	size_2d_override = Vector2i(mm * U)
	size_2d_override_stretch = true
	dense(DENSE)
	render_target_update_mode = SubViewport.UPDATE_ONCE
	canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR
	process_mode = Node.PROCESS_MODE_ALWAYS
	body.size = mm * U
	body.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(body)


## Px of a screen 1080 high in one mm, so that the capitals typed on this page are 15 px high.
func near() -> float: return 14.6 / pitch


## Px in a mm of this sheet: more for a small one that is held close, less for a map.
func dense(px: float) -> void: size = Vector2i(mm * px)


func stir() -> void:
	render_target_update_mode = SubViewport.UPDATE_ONCE
	drawn.emit()


# ---- what the hand of the time can do; every call gives back the piece, so that it can be changed later

func put(m: Control, x: float, y: float) -> Control:
	if m is Mark: (m as Mark).page = self
	m.position = Vector2(x, y) * U - Vector2(0, m.get("rise") if "rise" in m else 0.0)
	body.add_child(m)
	stir()
	return m


## Typed words, any number of lines. `under`: with typed underscores.
func typed(x: float, y: float, text: String, under := false, step := 4.25, wide := 0.0) -> Pieces.Typed:
	var t := Pieces.Typed.new(text, side, wide if wide > 0.0 else pitch, step)
	if under:
		t.under = true
		t._type()
	return put(t, x, y) as Pieces.Typed


## The same in the middle of the sheet; of what is left of it beside a margin x0; or of the stretch from x0 to x1.
func middle(y: float, text: String, under := false, wide := 0.0, x0 := 0.0, x1 := 0.0) -> Pieces.Typed:
	text = Tongue.typed(text)
	var w := wide if wide > 0.0 else pitch
	var n := 0
	for l: String in text.split("\n"): n = maxi(n, l.length())
	return typed((x0 + (x1 if x1 > 0.0 else mm.x - x0 * 0.5) - n * w) * 0.5, y, text, under, 4.25, w)


## The head of a German letter: who writes, his part of it, a row of "="; place and date at the right end `x1`.
func head(x: float, y: float, who: String, part: String, when: String, x1 := 0.0) -> void:
	if x1 <= 0.0: x1 = mm.x - x
	var n := who.length()
	typed(x, y, who + "\n" + " ".repeat(maxi(0, (n - part.length()) / 2)) + part + "\n" + "=".repeat(n), false, pitch * 1.68)
	var far := 0
	for l: String in when.split("\n"): far = maxi(far, l.length())
	typed(x1 - far * pitch, y, when, false, pitch * 1.68)


## A line that can be chosen: words, dots, words. It reaches from x to x1 and calls `then` a moment after the click.
func choice(x: float, y: float, left: String, right: String, then: Callable, x1 := 0.0, step := 8.7, dots := ".", wide := 0.0) -> Pieces.Choice:
	var w := wide if wide > 0.0 else pitch
	var c := Pieces.Choice.new(left, right, int(((x1 if x1 > 0.0 else mm.x - x) - x) / w + 0.01), side, w, step, dots)
	c.used.connect(then)
	return put(c, x, y) as Pieces.Choice


## Some words of which one holds: it has a red ring round it. `then` gets its place in the list.
func strike(x: float, y: float, words: PackedStringArray, now: int, then: Callable) -> Pieces.Strike:
	var s := Pieces.Strike.new(words, now, side, pitch)
	s.changed.connect(then)
	return put(s, x, y) as Pieces.Strike


## The same with more room between them. `then` gets its place. Typed, or printed `tall` mm high.
func pick(x: float, y: float, words_: PackedStringArray, now: int, then: Callable, tall := 0.0, gap := 4.5) -> Pieces.Pick:
	var m := Pieces.Pick.new(words_, now, side if tall <= 0.0 else "", pitch, gap, tall if tall > 0.0 else 4.4)
	m.changed.connect(then)
	return put(m, x, y) as Pieces.Pick


## A printed scale with a pencil mark on it. `then` gets the number.
func scale(x: float, y: float, lo: float, hi: float, now: float, then: Callable, notch := 0.05, long := 60.0) -> Pieces.Scale:
	var s := Pieces.Scale.new(lo, hi, now, notch, long)
	s.changed.connect(then)
	return put(s, x, y) as Pieces.Scale


## A number in pencil: the left button adds, the right one takes away. `then` gets it.
func number(x: float, y: float, now: int, lo: int, hi: int, then: Callable, room := 16.0) -> Pieces.Number:
	var n := Pieces.Number.new(now, lo, hi, room)
	n.changed.connect(then)
	return put(n, x, y) as Pieces.Number


## A line to be written on by hand with the keyboard: a name, an address. `then` gets the words when they are left or Enter is pressed.
func field(x: float, y: float, now: String, room: float, then: Callable, most := 24, tall := 6.0) -> Pieces.Field:
	var f := Pieces.Field.new(now, room, most, tall)
	f.changed.connect(then)
	return put(f, x, y) as Pieces.Field


## THE button of a page. `then` is called when it has struck.
func stamp(x: float, y: float, text: String, then: Callable, tall := 9.0, colour := Mark.RED, tilt := -5.0) -> Pieces.Stamp:
	var s := Pieces.Stamp.new(text, tall, colour, tilt)
	s.used.connect(then)
	return put(s, x, y) as Pieces.Stamp


## Only the ink of an office, nothing to press.
func seal(x: float, y: float, text: String, tall := 4.0, colour := Mark.VIOLET, tilt := -2.0, framed := false) -> Pieces.Stamp:
	return put(Pieces.Stamp.new(text, tall, colour, tilt, false, framed), x, y) as Pieces.Stamp


func sign(x: float, y: float, who := 1, wide := 42.0, ink := Mark.NAVY, tilt := -6.0) -> Pieces.Sign:
	return put(Pieces.Sign.new(who, wide, ink, tilt), x, y) as Pieces.Sign


func note(x: float, y: float, text: String, tall := 6.0, ink := Mark.LEAD, tilt := -3.0, hand := "") -> Pieces.Note:
	return put(Pieces.Note.new(text, tall, ink, tilt, hand if hand != "" else Mark.HANDS[side]), x, y) as Pieces.Note


## Printed words of a form: face "book", "book_bold", "book_slant", "title", "form" or "block".
func printed(x: float, y: float, text: String, tall := 3.6, kind := "book", room := 0.0, align := HORIZONTAL_ALIGNMENT_LEFT) -> Pieces.Printed:
	return put(Pieces.Printed.new(text, tall, kind, room, align), x, y) as Pieces.Printed


## Printed rules, y is the upper edge. The writing in the fields is put down by the other calls.
func table(x: float, y: float, columns: PackedFloat32Array, rows: PackedFloat32Array, lines := "", frame := true, upright := true) -> Pieces.Ruled:
	return put(Pieces.Ruled.new(columns, rows, lines, frame, upright), x, y) as Pieces.Ruled


func photo(x: float, y: float, what: Texture2D, wide := 60.0, tilt := 1.5) -> Pieces.Glued:
	return put(Pieces.Glued.new(what, wide, tilt), x, y) as Pieces.Glued


func tape(x: float, y: float, text: String, tilt := -0.6) -> Pieces.Tape:
	return put(Pieces.Tape.new(text, side, pitch, tilt), x, y) as Pieces.Tape


## A free line with crayon ("crayon"), pencil ("lead") or ink ("pen") through points in mm. With `time` it is drawn before your eyes.
func draw(points: PackedVector2Array, wide := 1.2, colour := Mark.RED, kind := "crayon", time := 0.0) -> Mark.Stroke:
	if _over == null:
		_over = Mark.new()
		_over.page = self
		body.add_child(_over)
	var p := PackedVector2Array()
	for q: Vector2 in points: p.append(q * U)
	var s := _over.stroke(p, wide * U, colour, kind, 1.0 if time <= 0.0 else 0.0)
	s.show_behind_parent = false
	if time > 0.0: s.grow(1.0, time)
	stir()
	return s


## A ring of red crayon round a part of the page, mm.
func ring(r: Rect2, wide := 1.1) -> Mark.Stroke:
	draw(PackedVector2Array(), 0.0)
	var s := _over.ring(Rect2(r.position * U, r.size * U), wide * U)
	s.show_behind_parent = false
	s.grown = 1.0
	return s


# ---- mouse and keys

## The pointer over the sheet, `at` in mm. Whoever shows the page calls this.
func mouse(e: InputEventMouse, at: Vector2) -> void:
	if not _in: notify_mouse_entered()
	_in = true
	var m := e.duplicate() as InputEventMouse
	m.position = at * U
	m.global_position = m.position
	var b := e as InputEventMouseButton
	if b and b.pressed and b.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT] and live_at(at): heard.emit("tap")
	push_input(m, true)


func left() -> void:
	if _in: notify_mouse_exited()
	_in = false


## True if the page had a use for this key.
func key(e: InputEvent) -> bool:
	if e.is_action_pressed("ui_cancel"):
		back.emit()
		return true
	var way := _wants(e)
	if gui_get_focus_owner() == null and way:
		first()
		return true
	if e.is_action_pressed("ui_accept") and gui_get_focus_owner(): heard.emit("tap")
	push_input(e, true)
	return way or is_input_handled()


func _wants(e: InputEvent) -> bool:
	for a: String in ["ui_up", "ui_down", "ui_left", "ui_right", "ui_focus_next", "ui_focus_prev"]: if e.is_action_pressed(a): return true
	return false


## The keys go to the first thing that can be chosen.
func first() -> void:
	for m: Control in live():
		m.grab_focus()
		return


## Everything that can be clicked, from the top.
func live() -> Array[Control]:
	var out: Array[Control] = []
	for m: Node in body.get_children(): if m is Control and (m as Control).focus_mode == Control.FOCUS_ALL and (m as Control).visible: out.append(m)
	out.sort_custom(func(a: Control, b: Control) -> bool: return a.position.y < b.position.y - 4.0 or absf(a.position.y - b.position.y) <= 4.0 and a.position.x < b.position.x)
	return out


## The first `n` things written on it, for whoever has to tell it from the others.
func words(n: int) -> String:
	var out := PackedStringArray()
	for m: Node in body.get_children():
		if m is Mark and (m as Mark).says() != "": out.append((m as Mark).says())
		if out.size() >= n: break
	return "|".join(out)


## What can be used at a place of the sheet, mm.
func live_at(at: Vector2) -> Control:
	for n: Node in body.get_children():
		var m := n as Control
		if m and m.visible and m.mouse_filter == Control.MOUSE_FILTER_STOP and not m.is_queued_for_deletion() and Rect2(Vector2.ZERO, m.size).has_point(m.get_transform().affine_inverse() * (at * U)): return m
	return null


## The shape of the pointer there.
func pointer(at: Vector2) -> Control.CursorShape:
	var m := live_at(at)
	return m.mouse_default_cursor_shape if m else Control.CURSOR_ARROW


## Where something is written, mm: nothing should be laid there.
func inked() -> Array[Rect2]:
	var out: Array[Rect2] = []
	for n: Node in body.get_children():
		var m := n as Mark
		if m == null or m == _over or not m.visible or m is Pieces.Ruled: continue
		var r := m.get_transform() * m.ink()
		out.append(Rect2(r.position / U, r.size / U).grow(3.0))
	return out


## What is wrong with the page, in words: text that is cut, that runs off the sheet or over other text. Empty if all is well.
func faults() -> PackedStringArray:
	var out := PackedStringArray()
	var seen: Array = []
	for m: Node in body.get_children():
		var k := m as Mark
		if k == null or k == _over or not k.visible: continue
		var what := "\"%s\" " % k.says().left(40).replace("\n", " ")
		var w := k.ink()
		if w.size.x > k.size.x + 1.0 or w.size.y > k.size.y + 1.0: out.append(what + "is cut")
		if not k.lost().is_empty(): out.append(what + "has letters the type does not have: " + k.lost())
		if k is Pieces.Choice and not (k as Pieces.Choice).fits(): out.append(what + "is too long for its line")
		var r := k.get_transform() * w
		if not Rect2(Vector2.ZERO, body.size).grow(-20.0).encloses(r): out.append(what + "runs off the sheet")
		var loose: bool = "loose" in k and k.get("loose") and k.focus_mode == Control.FOCUS_NONE
		if loose: continue
		if r.size.x > 2.0 and r.size.y > 2.0: for o: Array in seen: if r.grow(-1.0).intersects(o[0]): out.append(what + "lies over " + o[1])
		seen.append([r, what])
	return out


# ---- without the table

## The page as an ordinary Control lying flat on the screen, lit as on the table. Give it any size: the sheet keeps its shape.
func flat() -> Control:
	if get_parent(): get_parent().remove_child(self)
	return Flat.new(self)


class Flat extends Control:
	var page: Page
	var _shade: ShaderMaterial

	func _init(p: Page) -> void:
		page = p
		process_mode = Node.PROCESS_MODE_ALWAYS
		focus_mode = Control.FOCUS_ALL
		add_child(p)
		_shade = ShaderMaterial.new()
		_shade.shader = load("res://shaders/desk_flat.gdshader")
		Sheet.dress(_shade, p)
		material = _shade
		p.drawn.connect(queue_redraw)
		mouse_exited.connect(p.left)

	func place() -> Rect2:
		var k := minf(size.x / page.mm.x, size.y / page.mm.y)
		return Rect2((size - page.mm * k) * 0.5, page.mm * k)

	func _draw() -> void:
		var r := place()
		var k := r.size.x / page.mm.x
		_shade.set_shader_parameter("rim", 14.0)
		draw_rect(r.grow(14.0 * k), Color.WHITE)

	func _ready() -> void: grab_focus()

	func _gui_input(e: InputEvent) -> void:
		if not e is InputEventMouse:
			if page.key(e): accept_event()
		else:
			var r := place()
			var at := ((e as InputEventMouse).position - r.position) / r.size * page.mm
			page.mouse(e as InputEventMouse, at)
			mouse_default_cursor_shape = page.pointer(at)
			accept_event()

	func _unhandled_key_input(e: InputEvent) -> void:
		if not is_visible_in_tree(): return
		if page.key(e) and is_inside_tree(): get_viewport().set_input_as_handled()
