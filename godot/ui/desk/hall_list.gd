class_name HallList extends HallSheet
## What can be done in the hall, typed on a slip of paper: words, dots, the key. "В бой" is the stamp.

signal more(way: int)                        ## one enemy more or less

const WIDE := 93.5
const LEFT := 7.5
const N := 24                                ## letters in a line
const ROW := 8.5
const HANDS := [["Башня", "Q E"], ["Ствол", "R F"], ["Осмотреть", "тяни мышью"], ["Ближе, дальше", "колесо"], ["Из люка выше", "колесо"]]

var lines := {}                              ## name -> HallMarks.Line
var stamp: Pieces.Stamp
var foes: HallNumber
var _then: Callable


## `then` gets the name of the line.
func write(side: String, then: Callable) -> void:
	_then = then
	lines = {}
	var de := side == "de"
	var paper: Dictionary = Page.PAPERS[side].duplicate()
	paper.flip = Vector2(-1, 1) if de else Vector2.ONE      # the rust of a clip goes to the right, out of the words
	var p := Page.new(Vector2(WIDE, 169.0), paper, side)
	p.pitch = PITCH
	lay(p)
	if de:
		p.typed(LEFT, 11.5, "D i e n s t p l a n", true)
		p.typed(LEFT, 18.0, "что делаем")
	else:
		p.typed(LEFT, 11.5, "Н А Р Я Д", true)
		p.typed(LEFT, 18.0, "что делаем")
	var y := 29.0
	p.typed(LEFT, y, "Врагов:")
	foes = HallNumber.new()
	foes.used.connect(func() -> void: more.emit(foes.way))
	p.put(foes, LEFT + 7.0 * PITCH, y)
	p.typed(LEFT + 11.0 * PITCH, y, "........")
	for i in 2:
		var b := HallMarks.Line.new("-+"[i], "", 1, side, PITCH, ROW, "")
		b.used.connect(func() -> void: more.emit(i * 2 - 1))
		p.put(b, LEFT + (20.0 + i * 3.0) * PITCH, y)
		lines["less" if i == 0 else "more"] = b
	for q: Array in [["campaign", "Кампания", "K"], ["racks", "Боекомплект", "B"], ["fly", "Свободный полёт", "P"], ["lids", "Открыть люки", "L"], ["out", "Высунуться из люка", "O"], ["other", "Другой танк", "T"], ["menu", "Настройки", "Esc"], ["desk", "Назад к столу", "Tab"]]:
		y += ROW
		var l := HallMarks.Line.new(q[1], q[2], N, side, PITCH, ROW, "." if de else ". ")
		l.used.connect(then.bind(q[0]))
		lines[q[0]] = p.put(l, LEFT, y)
	y += ROW * 0.92
	p.typed(LEFT, y, "- ".repeat(12).strip_edges())
	y += 6.4
	for q: Array in HANDS:
		var c := Pieces.Choice.new(q[0], q[1], N, side, PITCH, LINE, "." if de else ". ")      # only for how it is spaced
		p.typed(LEFT, y, c.text)
		c.free()
		y += LINE + 0.3
	p.typed(LEFT, 155.0, "Enter")
	stamp = p.stamp(LEFT + 6.6 * PITCH, 151.5, "В БОЙ", _go, 12.5, Mark.RED, -3.5)


func _go() -> void:
	_then.call("fight")
	stamp.lift()                              # the fight may not have come about


## By the key: the stamp comes down all the same.
func strike() -> void:
	if not stamp.down: stamp.strike()


## How many of them are awaited, in pencil. The left button and the wheel add, the right one takes away.
class HallNumber extends Mark:
	var value := 1
	var way := 1
	var rise := 46.0
	var _line_: Stroke

	func _init() -> void:
		super()
		material = paint("script")
		size = Vector2(130, 72)
		alive()

	func says() -> String: return str(value)

	func ink() -> Rect2: return Rect2(20, 0, 50, 50)

	func put(n: int) -> void:
		if n == value: return
		value = n
		stir()

	func _warm(on: bool) -> void:
		if _line_ == null: _line_ = stroke(sweep(Vector2(4, 58), Vector2(92, 55), 0.02), 7.0, LEAD, "lead", 0.0)
		_line_.grow(1.0 if on else 0.0)

	func _gui_input(e: InputEvent) -> void:
		var b := e as InputEventMouseButton
		if b == null or not b.pressed: return
		if b.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_WHEEL_UP]: way = 1
		elif b.button_index in [MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_WHEEL_DOWN]: way = -1
		else: return
		accept_event()
		if page: page.heard.emit("pencil")
		used.emit()

	func _draw() -> void:
		for i in 2: draw_string(font("quick"), Vector2(26 + i * 1.2, rise + i * 0.8), str(value), HORIZONTAL_ALIGNMENT_LEFT, -1, 72, LEAD)
