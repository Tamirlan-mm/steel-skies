class_name Pieces extends RefCounted
## What a page can carry. Nobody makes these by hand: Page has a call for each of them.
## Lengths given to a piece are in mm; `rise` is how far above its first line of writing it begins.


## Typed on a machine of the time: every letter struck a little harder, higher or slanted than the last.
class Typed extends Mark:
	var text := ""
	var pitch := 2.54               ## mm from letter to letter
	var step := 4.25                ## mm from line to line
	var machine := "de"
	var hard := 1.0                 ## how strong the ribbon still is
	var colour := Color.BLACK
	var under := false              ## typed underscores beneath
	var wrong := {}                 ## Vector2i(column, line) -> the letter that was struck first
	var rise := 0.0
	var _ink: Array = []
	var _lost := ""

	func _init(what := "", mach := "de", wide := 2.54, high := 4.25) -> void:
		super()
		text = what
		machine = mach
		pitch = wide
		step = high
		colour = RIBBON[mach]
		material = paint("ribbon")
		_type()

	func big() -> float: return pitch / 0.547 * U          ## size of the letters, units

	func cols() -> int:
		var n := 0
		for l: String in text.split("\n"): n = maxi(n, l.length())
		return n

	func wants() -> Vector2: return Vector2(cols() * pitch, (text.count("\n")) * step + pitch * 1.95) * U

	func _get_minimum_size() -> Vector2: return wants()

	func says() -> String: return text

	func ink() -> Rect2: return Rect2(0.0, rise - big() * 0.60, wants().x, big() * 0.76 + text.count("\n") * step * U)

	func lost() -> String: return _lost

	func write(what: String) -> void:
		if what == text: return
		text = what
		_type()
		stir()

	func _type() -> void:
		chance.seed = hash(text) + int(pitch * 100.0)
		rise = big() * 0.78
		_ink.clear()
		_lost = ""
		var y := 0
		for l: String in text.split("\n"):
			_line(l, y)
			if under and l.strip_edges() != "":
				var from := l.length() - l.lstrip(" ").length()
				_line(" ".repeat(from) + "_".repeat(l.strip_edges().length()), y, big() * 0.03, 0.9)
			for at: Vector2i in wrong: if at.y == y: _line(" ".repeat(at.x) + wrong[at], y, 0.0, 0.85)
			y += 1
		custom_minimum_size = wants()
		size = custom_minimum_size

	func _line(l: String, row: int, down := 0.0, faint := 1.0) -> void:
		if l.strip_edges() == "": return
		var ts := TextServerManager.get_primary_interface()
		var b := ts.create_shaped_text()
		var px := roundi(big())
		ts.shaped_text_add_string(b, l, font(machine).get_rids(), px)
		var kin: Array[RID] = font(machine).get_rids()
		for g: Dictionary in ts.shaped_text_get_glyphs(b):
			var ch := l.substr(g.start, 1)
			if ch == " ": continue
			if ch == "№":                                # a blot in this type, so it comes from the other one
				for i in range(1, kin.size()): if ts.font_get_glyph_index(kin[i], g.font_size, 0x2116, 0) != 0:
					g.font_rid = kin[i]
					g.index = ts.font_get_glyph_index(kin[i], g.font_size, 0x2116, 0)
			if int(g.index) == 0 or not g.font_rid.is_valid():
				_lost += ch
				continue
			# the type bar of a letter is always bent the same way, the finger never hits the same way
			var own := hash(ch + machine) % 1000 / 1000.0
			var at := Vector2(g.start * pitch, row * step) * U + Vector2(chance.randfn(0.0, 0.5), (own - 0.5) * 1.5 + chance.randfn(0.0, 0.55) + down + rise) + (g.offset as Vector2)
			if g.font_rid != kin[0]: at.x -= big() * 0.02
			var a := clampf((0.96 + (own - 0.5) * 0.10 + chance.randfn(0.0, 0.055)) * hard * faint, 0.25, 1.0)
			_ink.append([g.font_rid, int(g.font_size), int(g.index), at, chance.randfn(0.0, 0.009) + (own - 0.5) * 0.012, a])
			if ch != "_" and chance.randf() < 0.02: _ink.append([g.font_rid, int(g.font_size), int(g.index), at + Vector2(1.6, 0.5), 0.0, a * 0.35])      # the ribbon shook
		ts.free_rid(b)

	func _draw() -> void:
		var ts := TextServerManager.get_primary_interface()
		var ci := get_canvas_item()
		for g: Array in _ink:
			RenderingServer.canvas_item_add_set_transform(ci, Transform2D(g[4], g[3]))
			ts.font_draw_glyph(g[0], ci, g[1], Vector2.ZERO, g[2], Color(colour, colour.a * g[5]))
		RenderingServer.canvas_item_add_set_transform(ci, Transform2D.IDENTITY)


## A typed line to be chosen: words, a row of dots, more words. Red crayon goes under it while it is meant.
class Choice extends Typed:
	var left := ""
	var right := ""
	var wide := 40                  ## letters in the whole line
	var dots := "."                 ## what leads the eye: "." or ". "
	var picked := false
	var _line_: Stroke
	var _more: Stroke

	func _init(l: String, r: String, letters: int, mach := "de", wide_ := 2.54, high := 8.7, lead := ".") -> void:
		left = l
		right = r
		wide = letters
		dots = lead
		super(_whole(), mach, wide_, high)
		alive()

	func _whole() -> String:
		var n := wide - left.length() - right.length() - 1 - (1 if right != "" else 0)
		if dots == "": return left
		var row := ""
		while row.length() < n: row += dots
		if dots.length() > 1 and row.length() > n: row = " " + row.substr(0, n - 1) if n > 0 else ""
		return left + " " + row.substr(0, maxi(n, 0)) + (" " + right if right != "" else "")

	func fits() -> bool: return left.length() + right.length() + 5 <= wide or dots == ""

	func wants() -> Vector2: return Vector2(maxi(cols(), left.length()) * pitch, step) * U

	func _type() -> void:
		super()
		rise = step * U * 0.62
		for g: Array in _ink: g[3].y += rise - big() * 0.78
		if _line_ == null: return
		for s: Stroke in _strokes: s.queue_free()
		_strokes.clear()
		_line_ = null

	func says() -> String: return left.strip_edges() + ("" if right == "" else ", " + right)

	func change(l: String, r: String) -> void:
		left = l
		right = r
		write(_whole())

	func _warm(on: bool) -> void:
		if _line_ == null:
			var y := rise + pitch * U * 0.62
			var end := cols() * pitch * U
			_line_ = stroke(sweep(Vector2(-pitch * 4.0, y + 1.0), Vector2(end + pitch * 3.0, y - pitch * U * 0.10)), pitch * U * 0.56, RED, "crayon", 0.0)
			_more = stroke(sweep(Vector2(end * 0.54, y + pitch * U * 0.42), Vector2(end + pitch * 2.0, y + pitch * U * 0.16)), pitch * U * 0.50, RED, "crayon", 0.0)
		_line_.grow(1.0 if on or picked else 0.0)
		if not on and not picked: _more.grow(0.0, 0.05)
		if on and page: page.heard.emit("pencil")

	## Chosen for good, or let go again.
	func pick(on := true) -> void:
		picked = on
		if _line_ == null: _warm(on or hot)
		if not on: _line_.grow(1.0 if hot else 0.0)
		_more.grow(1.0 if on else 0.0)

	func _gui_input(e: InputEvent) -> void:
		if e.is_action_pressed("ui_accept") or e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			accept_event()
			pick()
			if page: page.heard.emit("pencil")
			if is_inside_tree(): await get_tree().create_timer(TIME).timeout
			used.emit()


## What can be changed: a red tick stands before it while it is meant.
class Live extends Mark:
	signal changed(v: Variant)
	var rise := 0.0
	var _tick: Stroke

	func _init() -> void:
		super()
		alive()

	func _warm(on: bool) -> void:
		if _tick == null:
			var y := rise
			_tick = stroke(PackedVector2Array([Vector2(-46, y - 14), Vector2(-37, y - 2), Vector2(-20, y - 30)]), 7.0, RED, "crayon", 0.0)
		_tick.grow(1.0 if on else 0.0)

	func by_key(_way: int) -> void: pass

	func _gui_input(e: InputEvent) -> void:
		for a: Array in [["ui_left", -1], ["ui_right", 1], ["ui_accept", 0]]:
			if e.is_action_pressed(a[0], true):
				accept_event()
				by_key(a[1])
				if page: page.heard.emit("pencil")
				return
		if e is InputEventMouse: by_mouse(e as InputEventMouse)

	func by_mouse(_e: InputEventMouse) -> void: pass

	func tell(v: Variant) -> void:
		stir()
		changed.emit(v)
		used.emit()


## Some words, of which only one holds: the others are struck out. "Ненужное зачеркнуть."
class Strike extends Live:
	var words: PackedStringArray
	var index := 0
	var between := " / "
	var _word: Array[Typed] = []
	var _out: Array[Stroke] = []

	func _init(list: PackedStringArray, now := 0, mach := "de", wide := 2.54) -> void:
		super()
		words = list
		index = now
		var x := 0.0
		for i in list.size():
			var t := Typed.new(list[i] + (between if i < list.size() - 1 else ""), mach, wide)
			t.position.x = x
			add_child(t)
			_word.append(t)
			rise = t.rise
			chance.seed = hash(list[i]) + i
			var w := list[i].length() * wide * U
			var y := rise - wide * U * 0.36
			_out.append(t.stroke(sweep(Vector2(-6, y + 4), Vector2(w + 6, y - 4), 0.03), wide * U * 0.46, BLUE, "crayon", 0.0 if i == now else 1.0))
			_out[-1].show_behind_parent = false
			_out[-1].press = 1.0
			x += t.wants().x
			size.y = t.wants().y
		size.x = x
		custom_minimum_size = size

	func wants() -> Vector2: return Vector2(_word.reduce(func(a: float, t: Typed) -> float: return a + t.wants().x, 0.0), size.y)

	func says() -> String: return words[index]

	func choose(i: int) -> void:
		i = clampi(i, 0, words.size() - 1)
		if i == index: return
		index = i
		for k in _out.size(): _out[k].grow(0.0 if k == i else 1.0)
		tell(i)

	func by_key(way: int) -> void: choose(posmod(index + (way if way != 0 else 1), words.size()))

	func by_mouse(e: InputEventMouse) -> void:
		if not (e is InputEventMouseButton and e.pressed and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT): return
		for i in _word.size(): if e.position.x < _word[i].position.x + _word[i].size.x or i == _word.size() - 1:
			choose(i if words.size() > 2 or i != index else 1 - i)
			return


## Printed squares to be ticked with a pencil: one of them, or as many as you like.
class Boxes extends Live:
	var words: PackedStringArray
	var on: Array[bool] = []
	var many := false
	var side := 3.6                 ## mm
	var _at: PackedFloat32Array = []
	var _v: Array[Stroke] = []
	var _word: Array[Typed] = []

	func _init(list: PackedStringArray, now: Array, several := false, mach := "de", wide := 2.54, gap := 6.0) -> void:
		super()
		words = list
		many = several
		material = paint("print")
		var x := 0.0
		for i in list.size():
			chance.seed = hash(list[i]) + i * 7
			on.append(i in now)
			_at.append(x)
			var t := Typed.new(list[i], mach, wide)
			t.position.x = x + (side + 1.6) * U
			add_child(t)
			_word.append(t)
			rise = t.rise
			var o := Vector2(x, rise - side * U * 0.86)
			var s := side * U
			_v.append(stroke(PackedVector2Array([o + Vector2(s * 0.12, s * 0.45), o + Vector2(s * 0.42, s * 0.95), o + Vector2(s * chance.randf_range(1.25, 1.5), -s * chance.randf_range(0.30, 0.55))]), 8.0, LEAD, "lead", 1.0 if on[i] else 0.0))
			_v[-1].show_behind_parent = false
			x += (side + 1.6 + gap) * U + t.wants().x
			size.y = t.wants().y
		size.x = x - gap * U
		custom_minimum_size = size

	func wants() -> Vector2: return size

	func says() -> String:
		var out: PackedStringArray = []
		for i in words.size(): if on[i]: out.append(words[i])
		return ", ".join(out)

	func choose(i: int, yes := true) -> void:
		if on[i] == yes: return
		for k in on.size():
			if k == i: on[k] = yes
			elif not many: on[k] = false
			_v[k].grow(1.0 if on[k] else 0.0)
		tell(i if not many else on)

	func by_key(way: int) -> void:
		if many or words.size() == 1:
			if way == 0: choose(0, not on[0])
			return
		choose(posmod(on.find(true) + (way if way != 0 else 1), words.size()))

	func by_mouse(e: InputEventMouse) -> void:
		if not (e is InputEventMouseButton and e.pressed and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT): return
		for i in range(_at.size() - 1, -1, -1): if e.position.x >= _at[i] - 8.0:
			choose(i, true if not many and words.size() > 1 else not on[i])
			return

	func _draw() -> void:
		for x: float in _at:
			var r := Rect2(x, rise - side * U * 0.86, side * U, side * U)
			draw_rect(r, PRINT, false, 1.8, true)


## A printed scale; the pencil makes a mark on it that can be drawn along.
class Scale extends Live:
	var lo := 0.0
	var hi := 1.0
	var notch := 0.05
	var value := 0.5
	var long := 60.0                ## mm
	var ends: PackedStringArray
	var show_number := true
	var how := func(v: float) -> String: return String.num(v, 1).replace(".", ",")
	var _mark: Stroke
	var _held := false

	func _init(from: float, to: float, now: float, by := 0.05, mm := 60.0) -> void:
		super()
		lo = from
		hi = to
		notch = by
		value = clampf(now, lo, hi)
		long = mm
		rise = 42.0
		material = paint("print")
		size = wants()
		custom_minimum_size = size
		_mark = stroke(PackedVector2Array([Vector2(-15, -26), Vector2(1, 2), Vector2(19, -36)]), 9.0, LEAD, "lead")
		_mark.show_behind_parent = false
		_mark.position = Vector2(_x(), rise)

	func wants() -> Vector2: return Vector2(long * U + (150.0 if show_number else 0.0), 92.0)

	func says() -> String: return how.call(value)

	func _x() -> float: return (value - lo) / (hi - lo) * long * U

	func put(v: float) -> void:
		v = clampf(snappedf(v, notch), lo, hi)
		if is_equal_approx(v, value): return
		value = v
		_mark.position.x = _x()
		tell(v)

	func by_key(way: int) -> void: put(value + way * maxf(notch, (hi - lo) / 20.0))

	func by_mouse(e: InputEventMouse) -> void:
		var b := e as InputEventMouseButton
		if b and b.button_index == MOUSE_BUTTON_LEFT: _held = b.pressed
		if b and b.pressed and b.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			accept_event()
			by_key(1 if b.button_index == MOUSE_BUTTON_WHEEL_UP else -1)
		if e is InputEventMouseMotion and not e.button_mask & MOUSE_BUTTON_MASK_LEFT: _held = false
		if _held: put(lo + e.position.x / (long * U) * (hi - lo))

	func _draw() -> void:
		var w := long * U
		draw_line(Vector2(0, rise), Vector2(w, rise), PRINT, 2.2, true)
		for i in 21:
			var x := w * i / 20.0
			draw_line(Vector2(x, rise), Vector2(x, rise + (16.0 if i % 10 == 0 else 11.0 if i % 5 == 0 else 7.0)), PRINT, 1.6, true)
		var f := font("book")
		for i in 2:
			var t: String = ends[i] if ends.size() == 2 else how.call([lo, hi][i])
			var l := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 32).x
			draw_string(f, Vector2(clampf(w * i - l * 0.5, -8.0, w), rise + 44.0), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 32, PRINT)
		if show_number: draw_string(font("hand"), Vector2(w + 34.0, rise + 14.0), how.call(value), HORIZONTAL_ALIGNMENT_LEFT, -1, 62, Color(LEAD, 0.95))


## A number written by hand. The old one is struck out and can still be read beside the new.
class Number extends Live:
	var value := 0
	var lo := 0
	var hi := 99
	var was := -1
	var room := 16.0                ## mm for both numbers
	var tall := 5.6                 ## mm
	var _struck: Stroke

	func _init(now: int, least := 0, most := 99, wide := 16.0) -> void:
		super()
		value = now
		lo = least
		hi = most
		room = wide
		rise = tall * U * 0.95
		material = paint("script")
		size = wants()
		custom_minimum_size = size

	func wants() -> Vector2: return Vector2(room, tall * 1.35) * U

	func says() -> String: return str(value)

	func put(v: int) -> void:
		v = clampi(v, lo, hi)
		if v == value: return
		if was < 0: was = value
		value = v
		if was == value: was = -1
		if _struck:
			_strokes.erase(_struck)
			_struck.queue_free()
			_struck = null
		if was >= 0:
			var w := _w(str(was))
			_struck = stroke(sweep(Vector2(-6, rise - 10), Vector2(w + 8, rise - 26), 0.05), 5.0, LEAD, "lead", 0.0)
			_struck.show_behind_parent = false
			_struck.grow()
		tell(v)

	func _w(t: String) -> float: return font("hand").get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, int(tall * U * 1.3)).x

	func by_key(way: int) -> void: put(value + way)

	func by_mouse(e: InputEventMouse) -> void:
		var b := e as InputEventMouseButton
		if b == null or not b.pressed: return
		if b.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_WHEEL_UP]: put(value + 1)
		elif b.button_index in [MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_WHEEL_DOWN]: put(value - 1)
		else: return
		accept_event()

	func _draw() -> void:
		var px := int(tall * U * 1.3)
		var x := 0.0
		if was >= 0:
			draw_string(font("hand"), Vector2(0, rise), str(was), HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(LEAD, 0.75))
			x = _w(str(was)) + 22.0
		for i in 2: draw_string(font("hand"), Vector2(x + i * 0.9, rise + i * 0.6), str(value), HORIZONTAL_ALIGNMENT_LEFT, -1, px, LEAD)


## A dotted line of a form that is written on with the keyboard.
class Field extends Live:
	var text := ""
	var room := 40.0                ## mm
	var most := 24                  ## letters
	var tall := 6.0
	var _was := ""

	func _init(now: String, wide: float, letters := 24, high := 6.0) -> void:
		super()
		text = now
		_was = now
		room = wide
		most = letters
		tall = high
		rise = tall * U * 0.95
		material = paint("script")
		mouse_default_cursor_shape = Control.CURSOR_IBEAM
		size = wants()
		custom_minimum_size = size

	func wants() -> Vector2: return Vector2(room, tall * 1.35) * U

	func says() -> String: return text

	func _w(t: String) -> float: return font("hand").get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, int(tall * U)).x

	func _warm(on: bool) -> void:
		super(on)
		stir()
		if not on: done()

	func done() -> void:
		if text == _was: return
		_was = text
		tell(text)

	func write(t: String) -> void:
		t = t.left(most)
		while t != "" and _w(t) > room * U - 24.0: t = t.left(-1)
		text = t
		stir()

	func _gui_input(e: InputEvent) -> void:
		var k := e as InputEventKey
		if k == null or not k.pressed: return
		if k.is_action_pressed("ui_up") or k.is_action_pressed("ui_down") or k.is_action_pressed("ui_focus_next") or k.is_action_pressed("ui_focus_prev"): return
		accept_event()
		if k.keycode == KEY_BACKSPACE: write("" if k.ctrl_pressed else text.left(-1))
		elif k.keycode == KEY_V and k.ctrl_pressed: write(text + DisplayServer.clipboard_get().get_slice("\n", 0).strip_edges())
		elif k.keycode in [KEY_ENTER, KEY_KP_ENTER]: done()
		elif k.unicode >= 32: write(text + char(k.unicode))

	func _draw() -> void:
		var x := 0.0
		while x < room * U:
			draw_circle(Vector2(x, rise + 8.0), 1.6, PRINT, true, -1.0, true)
			x += 10.0
		for i in 2: draw_string(font("hand"), Vector2(8.0 + i * 0.9, rise + i * 0.6), text, HORIZONTAL_ALIGNMENT_LEFT, -1, int(tall * U), LEAD)
		if hot: draw_line(Vector2(14.0 + _w(text), rise - tall * U * 0.62), Vector2(12.0 + _w(text), rise + 6.0), LEAD, 3.0, true)       # where the pencil stands


## Written by hand: a note in the margin, a name, the number of the sheet.
class Note extends Mark:
	var text := ""
	var tall := 5.0                 ## mm from line to line, about
	var colour := LEAD
	var face := "hand"
	var rise := 0.0
	var loose := true               ## may lie over something else

	func _init(what: String, high := 6.0, ink := LEAD, tilt := -3.0, hand := "hand") -> void:
		super()
		text = what
		tall = high
		colour = ink
		face = hand
		material = paint("script" if ink == LEAD else "wet")
		rotation_degrees = tilt
		chance.seed = hash(what)
		rise = tall * U * 0.82
		size = wants()
		custom_minimum_size = size

	func _px() -> int: return int(tall * U)

	func wants() -> Vector2:
		var w := 0.0
		for l: String in text.split("\n"): w = maxf(w, font(face).get_string_size(l, HORIZONTAL_ALIGNMENT_LEFT, -1, _px()).x)
		return Vector2(w * 1.02 + 4.0, tall * U * (0.35 + text.count("\n") * 1.18 + 1.0))

	func says() -> String: return text

	func write(what: String) -> void:
		text = what
		size = wants()
		custom_minimum_size = size
		stir()

	func _draw() -> void:
		chance.seed = hash(text)
		var y := rise
		for l: String in text.split("\n"):
			var x := chance.randf_range(0.0, 6.0)
			for w: String in l.split(" "):               # a hand never keeps its line
				var up := chance.randfn(0.0, tall * 0.22)
				for i in 2: draw_string(font(face), Vector2(x + i * tall * 0.09, y + up), w + " ", HORIZONTAL_ALIGNMENT_LEFT, -1, _px(), Color(colour, 0.92 if i == 0 else 0.6))
				x += font(face).get_string_size(w + " ", HORIZONTAL_ALIGNMENT_LEFT, -1, _px()).x * chance.randf_range(0.97, 1.02)
			y += tall * U * 1.18


## A name nobody can read, in one go of the pen.
class Sign extends Mark:
	var rise := 0.0
	var loose := true
	var _pen: Stroke
	var _tail: Stroke

	func _init(who := 1, wide := 42.0, ink := NAVY, tilt := -6.0) -> void:
		super()
		chance.seed = who * 7919 + 13
		rotation_degrees = tilt
		size = Vector2(wide, wide * 0.36) * U
		custom_minimum_size = size
		rise = size.y * 0.7
		var h := size.y
		var x := size.x * 0.05
		var first: Array = [[[0.0, 0.75], [0.25, 0.02], [0.38, 0.30], [0.20, 0.92], [0.52, 0.55]],
				[[0.42, 0.10], [0.10, 0.18], [0.02, 0.50], [0.18, 0.78], [0.42, 0.62], [0.50, 0.55]],
				[[0.02, 0.20], [0.20, 0.10], [0.14, 0.85], [0.02, 0.80], [0.30, 0.45], [0.46, 0.08], [0.40, 0.75], [0.54, 0.58]]][absi(who) % 3]
		var p := PackedVector2Array()
		for q: Array in first: p.append(Vector2(x + h * q[0] * chance.randf_range(0.9, 1.15), h * q[1]))
		x += h * 0.60
		while x < size.x * 0.62:
			var tall := h * chance.randf_range(0.12, 0.30) * (2.0 if chance.randf() < 0.22 else 1.0)
			p.append_array([Vector2(x, h * 0.60 - tall), Vector2(x + h * 0.07, h * 0.66), Vector2(x + h * 0.15, h * 0.58)])
			x += h * chance.randf_range(0.17, 0.30)
		p.append_array([Vector2(x + h * 0.10, h * 0.64), Vector2(size.x * 0.80, h * 0.50), Vector2(size.x * 0.97, h * 0.36)])
		_pen = stroke(p, wide * 0.13, ink, "pen")
		_pen.press = 0.95
		if chance.randf() < 0.7:
			_tail = stroke(PackedVector2Array([Vector2(size.x * 0.86, h * 0.86), Vector2(size.x * 0.45, h * 0.96), Vector2(size.x * 0.12, h * 1.02)]), wide * 0.10, ink, "pen")

	## Written before your eyes.
	func write(time := 0.7) -> void:
		for s: Stroke in _strokes: s.grown = 0.0
		_pen.grow(1.0, time)
		if _tail == null: return
		await get_tree().create_timer(time).timeout
		_tail.grow(1.0, 0.2)


## The rubber stamp: the one big button of a page. It hangs over the paper, comes down with its weight and leaves its ink.
class Stamp extends Mark:
	var text := ""
	var tall := 9.0                 ## mm of its letters
	var colour := RED
	var rise := 0.0
	var loose := true
	var down := false
	var framed := true
	var _air := 1.0                 ## 1 it hangs there, 0 it has struck
	var _near := 0.0
	var _way: Tween

	func _init(what: String, high := 9.0, ink := RED, tilt := -5.0, button := true, frame := true) -> void:
		super()
		text = what
		tall = high
		colour = ink
		framed = frame
		rotation_degrees = tilt
		material = paint("stamp")
		size = wants()
		custom_minimum_size = size
		pivot_offset = size * 0.5
		rise = size.y * 0.5
		if button: alive()
		else:
			down = true
			_air = 0.0

	func _px() -> int: return int(tall * U * 1.38)

	func wants() -> Vector2:
		var w := 0.0
		for l: String in text.split("\n"): w = maxf(w, font("block").get_string_size(l, HORIZONTAL_ALIGNMENT_LEFT, -1, _px()).x + l.length() * tall * 0.7)
		return Vector2(w + tall * U * (1.1 if framed else 0.1), tall * U * (1.0 + text.count("\n") * 1.25 + (0.95 if framed else 0.2)))

	func says() -> String: return text

	func _warm(on: bool) -> void:
		if _way: _way.kill()
		_way = create_tween()
		_way.tween_method(func(v: float) -> void:
			_near = v
			stir(), _near, 1.0 if on else 0.0, 0.12)

	func _gui_input(e: InputEvent) -> void:
		if down or not (e.is_action_pressed("ui_accept") or e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT): return
		accept_event()
		strike()

	func strike() -> void:
		down = true
		if _way: _way.kill()
		_way = create_tween()
		_way.tween_method(_fall, 1.0, 0.0, 0.10).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		await _way.finished
		if page:
			page.heard.emit("stamp")
			page.knocked.emit(position + size * 0.5, 1.0)
		await get_tree().create_timer(0.28).timeout
		used.emit()

	## Clean again, for a page that is shown a second time.
	func lift() -> void:
		down = false
		_air = 1.0
		stir()

	func _fall(v: float) -> void:
		_air = v
		stir()

	func _draw() -> void:
		var k := 1.0 + (0.05 * _near + 0.16 * (1.0 - absf(_air * 2.0 - 1.0))) * (1.0 if _air > 0.0 else 0.0)
		draw_set_transform(size * 0.5 * (1.0 - k), 0.0, Vector2(k, k))
		var a := 0.95 if _air <= 0.0 else 0.66 + 0.24 * _near
		var c := Color(colour, a)
		var t := tall * U
		if framed:
			var r := Rect2(Vector2.ZERO, size).grow(-t * 0.07)
			_frame(r, t * 0.14, c)
			_frame(r.grow(-t * 0.17), t * 0.035, c)
		var y := t * (1.36 if framed else 1.0)
		var f := font("block")
		for l: String in text.split("\n"):
			var wide := f.get_string_size(l, HORIZONTAL_ALIGNMENT_LEFT, -1, _px()).x + l.length() * tall * 0.7
			var x := (size.x - wide) * 0.5 + tall * 0.35
			for ch in l:
				draw_string(f, Vector2(x, y), ch, HORIZONTAL_ALIGNMENT_LEFT, -1, _px(), c)
				x += f.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, _px()).x + tall * 0.7
			y += t * 1.25

	func _frame(r: Rect2, w: float, c: Color) -> void:
		for q: Rect2 in [Rect2(r.position, Vector2(r.size.x, w)), Rect2(r.position.x, r.end.y - w, r.size.x, w), Rect2(r.position.x, r.position.y + w, w, r.size.y - w * 2.0), Rect2(r.end.x - w, r.position.y + w, w, r.size.y - w * 2.0)]:
			draw_rect(q, c)


## Printed words of a form: "book" and "title" are book faces, "form" and "block" narrow ones without feet.
class Printed extends Mark:
	var text := ""
	var face := "book"
	var tall := 3.6                 ## mm, the size a printer would call it
	var room := 0.0                 ## mm; nought: as wide as it is, else lines are broken there
	var align := HORIZONTAL_ALIGNMENT_LEFT
	var colour := PRINT
	var rise := 0.0

	func _init(what: String, high := 3.6, kind := "book", wide := 0.0, to := HORIZONTAL_ALIGNMENT_LEFT) -> void:
		super()
		text = what
		tall = high
		face = kind
		room = wide
		align = to
		material = paint("print")
		rise = font(face).get_ascent(_px())
		size = wants()
		custom_minimum_size = size

	func _px() -> int: return int(tall * U)

	func wants() -> Vector2:
		var s := font(face).get_multiline_string_size(text, align, room * U if room > 0.0 else -1.0, _px())
		return Vector2(maxf(s.x, room * U), s.y)

	func says() -> String: return text

	func ink() -> Rect2:
		var w := wants()
		return Rect2(0.0, rise - _px() * 0.72, w.x, w.y - rise + _px() * 0.55)

	func write(what: String) -> void:
		text = what
		size = wants()
		custom_minimum_size = size
		stir()

	func _draw() -> void:
		draw_multiline_string(font(face), Vector2(0, rise), text, align, room * U if room > 0.0 else -1.0, _px(), -1, colour)


## Printed rules. `kinds` for the lines across: "=" double, "-" thin, "." dotted, " " none.
class Ruled extends Mark:
	var across: PackedFloat32Array  ## mm, widths of the columns
	var downs: PackedFloat32Array   ## mm, heights of the rows
	var kinds := ""
	var frame := true
	var upright := true
	var rise := 0.0
	var loose := true

	func _init(columns: PackedFloat32Array, rows: PackedFloat32Array, lines := "", framed := true, uprights := true) -> void:
		super()
		across = columns
		downs = rows
		kinds = lines
		frame = framed
		upright = uprights
		material = paint("print")
		size = wants()
		custom_minimum_size = size

	func wants() -> Vector2:
		var s := Vector2.ZERO
		for w: float in across: s.x += w
		for h: float in downs: s.y += h
		return s * U

	func _rule(a: Vector2, b: Vector2, kind: String) -> void:
		var n := (b - a).normalized().orthogonal()
		match kind:
			"=":
				draw_line(a, b, PRINT, 3.6, true)
				draw_line(a - n * 7.0, b - n * 7.0, PRINT, 1.3, true)
			".":
				var k := 0.0
				while k < a.distance_to(b):
					draw_circle(a.move_toward(b, k), 1.5, PRINT, true, -1.0, true)
					k += 9.0
			"-": draw_line(a, b, PRINT, 1.7, true)

	func _draw() -> void:
		if frame:
			draw_rect(Rect2(Vector2.ZERO, size), PRINT, false, 4.0, true)
			draw_rect(Rect2(Vector2.ZERO, size).grow(-8.0), PRINT, false, 1.3, true)
		var y := 0.0
		for i in downs.size() - 1:
			y += downs[i] * U
			_rule(Vector2(8, y), Vector2(size.x - 8, y), kinds[i] if i < kinds.length() else "-")
		var x := 0.0
		if upright: for i in across.size() - 1:
			x += across[i] * U
			_rule(Vector2(x, 8), Vector2(x, size.y - 8), "-")


## A photograph pasted on the page.
class Glued extends Mark:
	var rise := 0.0
	var loose := true
	var picture: Texture2D

	func _init(what: Texture2D, wide := 60.0, tilt := 1.5) -> void:
		super()
		picture = what
		rotation_degrees = tilt
		size = Vector2(wide, wide * what.get_height() / what.get_width()) * U
		custom_minimum_size = size
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		for i in 6: draw_rect(Rect2(Vector2(-3, 4) * (i * 0.6), size).grow(i * 1.2 - 2.0), Color(0.08, 0.05, 0.02, 0.10))
		draw_texture_rect(picture, Rect2(Vector2.ZERO, size), false)


## A strip of paper pasted on, with typed words.
class Tape extends Mark:
	var rise := 0.0
	var loose := true
	var words: Typed
	var colour := Color(0.88, 0.80, 0.62)

	func _init(what: String, mach := "ru", wide := 2.54, tilt := -0.6) -> void:
		super()
		words = Typed.new(what, mach, wide)
		words.position = Vector2(36, 16)
		add_child(words)
		rotation_degrees = tilt
		chance.seed = hash(what)
		size = wants()
		custom_minimum_size = size
		rise = 16.0 + words.rise

	func wants() -> Vector2: return words.wants() + Vector2(72, 32)

	func says() -> String: return words.text

	func _draw() -> void:
		chance.seed = hash(words.text)
		var p := PackedVector2Array([Vector2(0, 0), Vector2(size.x, 0)])
		for i in range(1, 8): p.append(Vector2(size.x + chance.randf_range(-9.0, 3.0), size.y * i / 8.0))
		p.append_array([size, Vector2(0, size.y)])
		for i in range(7, 0, -1): p.append(Vector2(chance.randf_range(-3.0, 9.0), size.y * i / 8.0))
		for i in 5: draw_colored_polygon(Transform2D(0.0, Vector2(-2, 3) * (i * 0.7)) * p, Color(0.08, 0.05, 0.02, 0.14))
		draw_colored_polygon(p, colour)
		draw_line(Vector2(0, 1), Vector2(size.x, 1), Color(1, 0.97, 0.88, 0.5), 1.5, true)
