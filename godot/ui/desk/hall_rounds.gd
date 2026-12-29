class_name HallRounds extends RefCounted
## The pieces of the ammunition form.


## A number of the form in pencil. What was there as usual is struck out and can still be read beside it.
class Tally extends Mark:
	signal turned(way: int)         ## one more or one less
	const TALL := 70                ## units
	var value := 0
	var usual := 0
	var shut := false               ## this round does not go in there
	var here := false               ## the keys write into this one
	var _line_: Stroke

	func _init(mm: Vector2, no: bool) -> void:
		super()
		size = mm * U
		shut = no
		material = paint("script")
		chance.seed = hash(mm) + randi()
		if not no: alive()

	func says() -> String: return "" if shut else str(value)

	func ink() -> Rect2: return Rect2(size.x * 0.5 - 60, size.y * 0.5 - 20, 120, 40)

	func put(now: int, first: int) -> void:
		if now == value and first == usual: return
		value = now
		usual = first
		stir()

	func hold(on: bool) -> void:
		if on == here: return
		here = on
		_warm(hot)

	func _warm(on: bool) -> void:
		if _line_ == null: _line_ = stroke(sweep(Vector2(size.x * 0.5 - 62, size.y * 0.5 + 33), Vector2(size.x * 0.5 + 64, size.y * 0.5 + 30), 0.02), 7.0, LEAD, "lead", 0.0)
		_line_.grow(1.0 if on or here else 0.0)

	func _gui_input(e: InputEvent) -> void:
		var b := e as InputEventMouseButton
		if b == null or not b.pressed: return
		if b.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_WHEEL_UP]: turned.emit(1)
		elif b.button_index in [MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_WHEEL_DOWN]: turned.emit(-1)
		else: return
		accept_event()
		if page: page.heard.emit("pencil")

	func _draw() -> void:
		var f := font("quick")           # its figures are all of one height
		var y := size.y * 0.5 + 17.0
		if shut:
			draw_line(Vector2(size.x * 0.5 - 14, y - 19), Vector2(size.x * 0.5 + 14, y - 21), Color(LEAD, 0.5), 3.0, true)
			return
		var now := str(value) if value > 0 else "–"
		var w := f.get_string_size(now, HORIZONTAL_ALIGNMENT_LEFT, -1, TALL).x
		var x := size.x * 0.5 - w * 0.5
		if usual != value and usual > 0:       # a dash struck out would look like a minus
			var old := str(usual)
			var o := f.get_string_size(old, HORIZONTAL_ALIGNMENT_LEFT, -1, TALL - 6).x
			x = size.x * 0.5 - (w - o - 26.0) * 0.5
			var from := x - o - 26.0
			draw_string(f, Vector2(from, y), old, HORIZONTAL_ALIGNMENT_LEFT, -1, TALL - 6, Color(LEAD, 0.6))
			for i in 2: draw_line(Vector2(from - 8.0, y - 13.0 + i), Vector2(from + o + 8.0, y - 24.0 + i), Color(LEAD, 0.85), 3.4, true)
		for i in 2: draw_string(f, Vector2(x + i * 1.2, y + i * 0.8), now, HORIZONTAL_ALIGNMENT_LEFT, -1, TALL, LEAD)


## The rack he has come to, drawn in pencil: a ring for every place as it lies in the tank, a letter for what is in it.
class Sketch extends Mark:
	const LETTER := {"AP": "б", "HE": "о", "APCR": "п", "APHE": "к"}
	var board: StowBoard
	var loose := true
	var rise := 0.0
	var _k := 1.0
	var _from := Vector2.ZERO        ## the corner of the rack in the plan of the tank
	var _wide := Vector2.ONE         ## and how large it is there

	func _init(b: StowBoard, mm: Vector2) -> void:
		super()
		board = b
		size = mm * U
		custom_minimum_size = size
		material = paint("script")
		mouse_filter = Control.MOUSE_FILTER_STOP
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

	func wants() -> Vector2: return size

	func says() -> String: return board._bin

	## The rack as large as there is room, in the middle.
	func fit(cells: Array[Vector2]) -> void:
		var box := Rect2(cells[0], Vector2.ZERO)
		for c: Vector2 in cells: box = box.expand(c)
		box = box.grow(StowBoard.STEP * 0.62)
		_k = minf(4.2, minf(size.x / box.size.x, size.y / box.size.y))
		_from = box.position - (size / _k - box.size) * 0.5
		_wide = box.size
		stir()

	func plan(p: Vector2) -> Vector2: return _from + p / _k
	func place(p: Vector2) -> Vector2: return (p - _from) * _k

	func _gui_input(e: InputEvent) -> void:
		var m := e as InputEventMouse
		if m == null: return
		var q := m.duplicate() as InputEventMouse
		q.position = plan(m.position)
		if m is InputEventMouseButton and m.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			if m.pressed: board.turn(board._bin, board.brush, 1 if m.button_index == MOUSE_BUTTON_WHEEL_UP else -1)
		else: board._on_field(q)
		accept_event()

	func _ring(at: Vector2, r: float, wide: float, a: float, part := 1.0) -> void:
		var p := PackedVector2Array()
		var off := chance.randf() * TAU
		for i in 31:
			var w := off + TAU * 1.02 * i / 30.0
			p.append(at + Vector2(cos(w), sin(w) * 0.985) * r * (1.0 + 0.012 * sin(w * 2.0 + off) + 0.0008 * i))
		if part >= 1.0: draw_polyline(p, Color(LEAD, a), wide, true)
		else: for i in range(0, 30, 3): draw_polyline(p.slice(i, i + 3), Color(LEAD, a), wide, true)

	func _draw() -> void:
		if board == null or board.plan.is_empty() or board._bin == "": return
		chance.seed = hash(board._bin)
		var r := StowBoard.STEP * 0.44 * _k
		var hand := font("hand")
		var px := int(r * 1.30)
		var now: Array[Stowage.Cell] = board.desk.hangar.tank.loader.racks.cells
		# the walls of the rack
		var a := place(_from + (size / _k - _wide) * 0.5) + Vector2(4, 4)
		var b := a + _wide * _k - Vector2(8, 8)
		for q: Array in [[a, Vector2(b.x, a.y)], [Vector2(b.x, a.y), b], [b, Vector2(a.x, b.y)], [Vector2(a.x, b.y), a]]:
			var d: Vector2 = (q[1] - q[0]).normalized() * 9.0
			draw_line(q[0] - d, q[1] + d + Vector2(chance.randf_range(-3, 3), chance.randf_range(-3, 3)), Color(LEAD, 0.5), 3.0, true)
		for i in board._cells.size():
			var c := board._cells[i]
			if c.bin != board._bin: continue
			var at := place(board.spot(c))
			var kind: String = board.plan[c.bin][board._index(i)]
			if kind == "": _ring(at, r * 0.92, 2.4, 0.22 if not board._fits(c.bin, board.brush) else 0.45)
			else:
				var gone := now[i].kind == ""              # this one is in the gun
				if not gone: draw_circle(at, r * 0.90, Color(LEAD, 0.10), true, -1.0, true)
				_ring(at, r * 0.94, 4.2, 0.95, 0.5 if gone else 1.0)
				if not gone: _ring(at, r * 0.90, 2.4, 0.5)
				var t: String = LETTER[kind]
				var w := hand.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
				for k in 2: draw_string(hand, at + Vector2(-w * 0.5 + k * 1.2, px * 0.24), t, HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(LEAD, 0.55 if gone else 1.0))
			if i == board._over: _ring(at, r * 1.10, 5.0, 0.9)
