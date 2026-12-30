class_name HallCard extends HallSheet
## The tank's card, as its own army kept it: typed points for the Tiger, a printed form with a clerk's
## violet ink for the T-34. In front lies the leaf of the seat he sits in, the tabs of the others stand
## behind it. Only as much of the leaf is drawn up from the edge of the screen as is written on.

signal turned_to(seat: int)                  ## a tab was clicked; -1: the tank itself

const TAB := 11.5                            ## mm of a tab over its leaf
const WIDE := 124.0
const HIGH := 176.0
const LEFT := 7.5                            ## margin, mm
const EDGE := 12.5                           ## mm of the leaf that can be seen when it is put away
const ROOM := 34                             ## letters in a typed line

static var away := false                     ## he has put it away; so it stays till he takes it out again

var kind := ""
var seat := -2
var title: Mark                              ## "Tiger 131", "Командир"
var text: Array[Mark] = []                   ## the pieces of what is written of a seat, for the tests
var tabs: Array[HallMarks.Tab] = []
var need := 150.0                            ## mm of the leaf that are written on
var _hide: HallMarks.Line
var _up := -1.0                              ## how far it is drawn up, mm; under nought: at once where it belongs
var _dip := 0.0


func _init() -> void:
	super()
	missed.connect(func(e: InputEventMouse) -> void:
		if away and e is InputEventMouseButton and e.pressed and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT: put_away(false))


func put_away(on: bool) -> void:
	away = on
	_hide.change("достать" if on else "убрать", "C")


## `w`: tabs, title, under, rows [[what, how much]], note, says, more, keys; whatever is not there is left out.
func write(k: String, s: int, w: Dictionary) -> void:
	if s != seat and seat != -2: _dip = 1.0
	kind = k
	seat = s
	var de := k == "tiger"
	var p := Page.new(Vector2(WIDE, TAB + HIGH), "de_form" if de else "ru_form")
	p.pitch = PITCH
	text = []
	lay(p, "hall_card")
	_put_tabs(w.tabs)
	_hide = HallMarks.Line.new("достать" if away else "убрать", "C", 13, p.side, PITCH, 7.0, ".")
	_hide.used.connect(func() -> void: put_away(not away))
	p.put(_hide, WIDE - 5.0 - 13 * PITCH, TAB + 8.0)
	need = (_typed(w) if de else _printed(w)) - TAB + 5.0


func _put_tabs(names: PackedStringArray) -> void:
	tabs = []
	var all := 0.0
	for i in names.size():
		var t := HallMarks.Tab.new(str(i), names[i], page.side)
		tabs.append(t)
		all += t.needs()
	var room := WIDE - 3.0 - all                     # what is left goes to them in unequal parts
	var part := [1.0, 0.6, 1.5, 0.8, 1.3, 0.9]
	var sum := 0.0
	for i in names.size(): sum += part[i]
	var x := 1.5
	var ends := PackedVector2Array()
	for i in names.size():
		var t := tabs[i]
		t.front = i == seat + 1
		var wide: float = t.needs() + room * part[i] / sum
		t.size = Vector2(wide, TAB) * Mark.U
		t.used.connect(func() -> void: turned_to.emit(i - 1))
		page.put(t, x, 0.0)
		ends.append(Vector2(x - 0.4, x + wide + 0.4))
		x += wide
	_shade.set_shader_parameter("tabs", ends)
	_shade.set_shader_parameter("front", seat + 1)
	_shade.set_shader_parameter("top", TAB)


# ---- the Tiger: a typed report, points a) to i)

## Each of these gives back how far down it has written, mm.
func _typed(w: Dictionary) -> float:
	var p := page
	title = p.typed(LEFT, TAB + 8.4, w.title, true, 4.25, 4.3)
	var y := TAB + 17.5
	p.typed(LEFT, y, w.under, false, LINE)
	y += LINE * (w.under.count("\n") + 1) + 3.0
	if w.has("rows"):
		for i in (w.rows as Array).size():
			var q: Array = w.rows[i]
			p.typed(LEFT, y, "%s) %s" % ["abcdefghiklm"[i], q[0]])
			var v := fold(typeable(q[1]), ROOM - 13)
			p.typed(LEFT + 13 * PITCH, y, v, false, LINE)
			y += LINE * (v.count("\n") + 1) + 0.9
		y += 2.0
	for q: String in ["says", "more"]:
		if not w.has(q): continue
		var v := fold(typeable(w[q]), ROOM)
		text.append(p.typed(LEFT, y, v, false, LINE))
		y += LINE * (v.count("\n") + 1) + 2.6
	if w.has("keys"):
		y += 1.0
		p.typed(LEFT, y, "В бою:", true)
		y += LINE + 1.4
		for q: String in w.keys:
			var v := fold(typeable(q), ROOM, 2)
			text.append(p.typed(LEFT, y, v, false, LINE))
			y += LINE * (v.count("\n") + 1)
	if w.has("note"):
		var v := fold(typeable(w.note), ROOM)
		p.typed(LEFT, y, v, false, LINE)
		y += LINE * (v.count("\n") + 1)
	return y - LINE + 2.0


# ---- the T-34: a printed form

func _printed(w: Dictionary) -> float:
	var p := page
	title = p.printed(LEFT, TAB + 8.4, w.title, 8.0, "title")
	var y := TAB + 16.5
	p.printed(LEFT, y, w.under, 4.75, "book_slant")
	y += 5.0
	var room := WIDE - LEFT * 2.0
	if w.has("rows"):
		var n: int = (w.rows as Array).size()
		var tall := 7.6
		var downs := PackedFloat32Array()
		for i in n: downs.append(tall * (1.0 + (w.rows[i][1] as String).count("\n") * 0.84))
		p.table(LEFT, y, [8.5, 31.0, room - 39.5], downs, ".".repeat(n - 1))
		for i in n:
			p.printed(LEFT + (3.4 if i < 9 else 2.0), y + 5.4, str(i + 1), 4.75)
			p.printed(LEFT + 10.5, y + 5.4, w.rows[i][0], 4.75)
			p.note(LEFT + 42.0, y + 5.6, w.rows[i][1], 5.2, Mark.VIOLET, 0.0, "quick")
			y += downs[i]
		y += 8.0
	else: y += 4.0
	for q: String in ["says", "more"]:
		if not w.has(q): continue
		y = _print(y, w[q], "book") + 2.4
	if w.has("keys"):
		p.printed(LEFT, y + 1.4, "В бою:", 4.9, "book_bold")
		y += 1.4 + LINE * 1.12
		for q: String in w.keys: y = _print(y, q, "book")
	if w.has("note"): y = _print(y, w.note, "book_slant")
	return y - LINE + 2.0


func _print(y: float, what: String, face: String) -> float:
	what = Tongue.say(what)
	var em := 4.75
	var f := Mark.font(face)
	var room := (WIDE - LEFT - 5.5) * Mark.U
	var line := ""
	var first := true
	for word: String in (what + " \n").split(" ", false):
		var more := word if line == "" else line + " " + word
		if word != "\n" and f.get_string_size(more, HORIZONTAL_ALIGNMENT_LEFT, -1, int(em * Mark.U)).x <= room - (0.0 if first else 30.0):
			line = more
			continue
		text.append(page.printed(LEFT + (0.0 if first or face != "book" or not " — " in what else 3.0), y, line, em, face))
		y += LINE * 1.06
		first = false
		line = word
	return y


# ---- where it lies

func paper_at(at: Vector2) -> bool:
	if at.y >= TAB: return Rect2(Vector2.ZERO, page.mm).has_point(at)
	for t: HallMarks.Tab in tabs: if at.y > 1.0 and at.x >= t.position.x / Mark.U and at.x <= (t.position.x + t.size.x) / Mark.U: return true
	return false


func _process(dt: float) -> void:
	if page == null: return
	var to := TAB + (EDGE if away else need)
	if _up < 0.0: _up = to
	_up = lerpf(_up, to, 1.0 - exp(-dt * 11.0))
	if absf(_up - to) < 0.05: _up = to
	_dip = maxf(0.0, _dip - dt / 0.22)
	var room := (get_parent() as Control).size.y
	position = Vector2(26.0, room - (_up - 7.0 * _dip * _dip) * close)
