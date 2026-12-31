class_name Pieces extends RefCounted
## What a page can carry. Nobody makes these by hand: Page has a call for each of them.
## Lengths given to a piece are in mm; `rise` is how far above its first line of writing it begins.


## Typed on a machine of the time: every letter struck a little harder, higher or slanted than the last.
class Typed extends Mark:
	var text := "":
		set(v): text = Tongue.typed(v)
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
		if Tongue.typed(what) == text: return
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
		if machine == "ru": l = l.replace("ё", "е").replace("Ё", "Е")       # it had no such letter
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
	var left := "":
		set(v): left = Tongue.typed(v)
	var right := "":
		set(v): right = Tongue.typed(v)
	var wide := 40                  ## letters in the whole line
	var dots := "."                 ## what leads the eye: "." or ". "
	var picked := false
	var _line_: Stroke
	var _more: Stroke
	var _going := false             ## clicked already: the second click of a double one does nothing

	func _init(l: String, r: String, letters: int, mach := "de", wide_ := 2.54, high := 8.7, lead := ".") -> void:
		left = l
		right = r
		wide = letters
		dots = lead
		super(_whole(), mach, wide_, high)
		alive()

	func _whole() -> String: return line(left, right, wide, dots)

	## Words, a row of dots, more words: `letters` in all.
	static func line(l: String, r: String, letters: int, lead := ".") -> String:
		l = Tongue.typed(l)
		r = Tongue.typed(r)
		if lead == "": return l
		var n := letters - l.length() - r.length() - 1 - (1 if r != "" else 0)
		var row_ := ""
		while row_.length() < n: row_ += lead
		if lead.length() > 1 and row_.length() > n: row_ = " " + row_.substr(0, n - 1) if n > 0 else ""
		return l + " " + row_.substr(0, maxi(n, 0)) + (" " + r if r != "" else "")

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
		_more.grow(1.0 if on or picked else 0.0)

	## Chosen for good, or let go again.
	func pick(on := true) -> void:
		picked = on
		if _line_ == null: _warm(on or hot)
		_warm_line(on or hot)

	func _warm_line(on: bool) -> void:
		for l: Stroke in [_line_, _more]: l.grow(1.0 if on else 0.0)

	func _gui_input(e: InputEvent) -> void:
		if e.is_action_pressed("ui_accept") or e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			accept_event()
			if _going: return
			_going = true
			pick()
			if page: page.heard.emit("pencil")
			if is_inside_tree(): await get_tree().create_timer(TIME).timeout
			_going = false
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
				return
		if e is InputEventMouse: by_mouse(e as InputEventMouse)

	func by_mouse(_e: InputEventMouse) -> void: pass

	func tell(v: Variant) -> void:
		stir()
		changed.emit(v)
		used.emit()


## Words of which one holds: it has a ring of red crayon round it. The old ring goes away when another word is taken.
class Among extends Live:
	var words: PackedStringArray:
		set(v): words = Tongue.all(v)
	var index := 0
	var _spots: Array[Rect2] = []       ## where each of them is written
	var _ring: Stroke

	func _init(list: PackedStringArray, now: int) -> void:
		super()
		words = list
		index = now

	func _round(at_once := false) -> void:
		if _ring: _ring.leave()
		_ring = null
		if index < 0 or index >= _spots.size(): return
		chance.seed = hash(words[index]) + index
		_ring = ring(_spots[index])
		if at_once: _ring.grown = 1.0
		else: _ring.grow(1.0, ROUND)

	func says() -> String: return words[index] if index >= 0 else ""

	func choose(i: int) -> void:
		i = clampi(i, 0, words.size() - 1)
		if i == index: return
		index = i
		_round(not is_inside_tree())
		if hot and page: page.heard.emit("ring")
		tell(i)

	## Something else has changed it: it says so, and tells nobody. -1: none of them.
	func set_to(i: int) -> void:
		if i == index: return
		index = i
		_round(not is_inside_tree())
		if page: page.stir()

	func by_key(way: int) -> void: choose(posmod(index + (way if way != 0 else 1), words.size()))

	func by_mouse(e: InputEventMouse) -> void:
		if not (e is InputEventMouseButton and e.pressed and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT): return
		var best := 0                    # what is nearest, for the hand is not exact
		for i in _spots.size(): if _far(i, e.position.x) < _far(best, e.position.x): best = i
		choose(best)

	func _far(i: int, x: float) -> float: return maxf(_spots[i].position.x - x, x - _spots[i].end.x)


## Typed words with room between them.
class Strike extends Among:
	const ROOM := 3                     ## letters between two of them
	var _word: Array[Typed] = []

	func _init(list: PackedStringArray, now := 0, mach := "de", wide := 2.54) -> void:
		super(list, now)
		var x := 0.0
		for i in list.size():
			var t := Typed.new(list[i], mach, wide)
			t.position.x = x
			add_child(t)
			_word.append(t)
			rise = t.rise
			_spots.append(Rect2(x, rise - t.big() * 0.52, t.wants().x, t.big() * 0.60))
			x += t.wants().x + (ROOM * wide * U if i < list.size() - 1 else 0.0)
			size.y = t.wants().y
		size.x = x
		custom_minimum_size = size
		_round(true)

	func wants() -> Vector2: return Vector2(_word[-1].position.x + _word[-1].wants().x, size.y)


## The same with room to one's liking. Typed if `machine` is told, else printed.
class Pick extends Among:
	var _x := PackedFloat32Array()
	var _face := "book"
	var _px := 44
	var _typed := false

	func _init(list: PackedStringArray, now := 0, mach := "", wide := 2.54, gap := 4.5, tall := 4.4, kind := "book") -> void:
		super(list, now)
		list = words
		_typed = mach != ""
		_face = kind
		_px = int(tall * U)
		material = paint("print")
		rise = tall * U * 0.95
		var x := 0.0
		for i in list.size():
			var w := font(_face).get_string_size(list[i], HORIZONTAL_ALIGNMENT_LEFT, -1, _px).x
			var high := _px * 0.70
			if _typed:
				var t := Typed.new(list[i], mach, wide)
				t.position.x = x
				add_child(t)
				rise = t.rise
				w = t.wants().x
				high = t.big() * 0.55
				size.y = t.wants().y + 8.0
			_x.append(x)
			_spots.append(Rect2(x, rise - high, w, high * 1.12))
			x += w + gap * U
		size.x = x - gap * U
		if not _typed: size.y = tall * U * 1.5
		custom_minimum_size = size
		_round(true)

	func wants() -> Vector2: return size

	func _draw() -> void:
		if not _typed: for i in words.size(): draw_string(font(_face), Vector2(_x[i], rise), words[i], HORIZONTAL_ALIGNMENT_LEFT, -1, _px, PRINT)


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

	func wants() -> Vector2: return Vector2(long * U + (186.0 if show_number else 0.0), 92.0)

	func says() -> String: return Tongue.say(how.call(value))

	func _x() -> float: return (value - lo) / (hi - lo) * long * U

	func put(v: float) -> void:
		v = clampf(snappedf(v, notch), lo, hi)
		if is_equal_approx(v, value): return
		value = v
		_mark.position.x = _x()
		if hot and page: page.heard.emit("pencil")
		tell(v)

	func set_to(v: float) -> void:
		value = clampf(v, lo, hi)
		_mark.position.x = _x()
		queue_redraw()
		if page: page.stir()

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
			var t := Tongue.say(ends[i] if ends.size() == 2 else how.call([lo, hi][i]))
			var l := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 32).x
			draw_string(f, Vector2(clampf(w * i - l * 0.5, -8.0, w), rise + 44.0), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 32, PRINT)
		if show_number: scrawl(Vector2(w + 66.0, rise + 12.0), says(), 62, LEAD, "quick")


## A long printed box that is hatched in crayon as far as something has got.
class Bar extends Mark:
	var long := 80.0                ## mm
	var tall := 6.0
	var share := 0.0
	var wax_ := RED

	func _init(mm := 80.0, high := 6.0, wax := RED) -> void:
		super()
		long = mm
		tall = high
		wax_ = wax
		size = Vector2(long, tall) * U
		custom_minimum_size = size
		chance.seed = 41

	func fill(k: float) -> void:
		share = clampf(k, 0.0, 1.0)
		queue_redraw()

	func wants() -> Vector2: return Vector2(long, tall) * U

	func _draw() -> void:
		var w := long * U
		var h := tall * U
		chance.seed = 41
		# one stroke after another up and down between the lines, as one fills in a box
		var line := PackedVector2Array()
		var x := 3.0
		var up := false
		while x < w * share:
			line.append(Vector2(minf(x + (5.0 if up else 0.0), w - 3.0), (4.0 if up else h - 4.0) + chance.randf_range(-3.0, 3.0)))
			x += 4.6 + chance.randf_range(-0.9, 0.9)
			up = not up
		if line.size() > 1: draw_polyline(line, Color(wax_, 0.82), 6.5, true)
		draw_rect(Rect2(Vector2.ZERO, size), PRINT, false, 2.4)
		for i in range(1, 10): draw_line(Vector2(w * i / 10.0, h), Vector2(w * i / 10.0, h + (12.0 if i == 5 else 7.0)), PRINT, 1.6, true)


## A number written by hand. The old one is rubbed out when another is written.
class Number extends Live:
	var value := 0
	var lo := 0
	var hi := 99
	var room := 16.0                ## mm
	var tall := 5.6                 ## mm
	var _old := 0                   ## what has just been rubbed out, and how much of it is still there
	var _left := 0.0
	var _gone: Tween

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
		_old = value
		value = v
		if _gone: _gone.kill()
		_left = 0.0
		if is_inside_tree():
			_gone = create_tween()
			_gone.tween_method(func(a: float) -> void:
				_left = a
				stir(), 1.0, 0.0, PALE)
		if hot and page: page.heard.emit("pencil")
		tell(v)

	func _w(t: String) -> float: return _hand_wide(t, int(tall * U * 1.3), "quick")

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
		if _left > 0.0: scrawl(Vector2(0, rise), str(_old), px, Color(LEAD, 0.55 * _left), "quick")
		scrawl(Vector2(0, rise), str(value), px, Color(LEAD, 1.0 - _left * 0.8), "quick")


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

	func _w(t: String) -> float: return _hand_wide(t, int(tall * U))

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
		scrawl(Vector2(8.0, rise), text, int(tall * U), LEAD)
		if hot: draw_line(Vector2(14.0 + _w(text), rise - tall * U * 0.62), Vector2(12.0 + _w(text), rise + 6.0), LEAD, 3.0, true)       # where the pencil stands


## Written by hand: a note in the margin, a name, the number of the sheet.
class Note extends Mark:
	var text := "":
		set(v): text = Tongue.say(v)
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
			scrawl(Vector2(chance.randf_range(0.0, 6.0), y), l, _px(), colour, face)
			y += tall * U * 1.18


## A name nobody can read, in one go of the pen. Every man has his own: `who` 0 to 5.
class Sign extends Mark:
	## Strokes of each man, in parts of the height of his writing; y downwards, the line he writes on is at 0.7
	const MEN := [
		# upright, narrow, ends in a long pull to the right
		[[[0.16, 0.06], [0.10, 0.40], [0.03, 0.86]], [[0.46, 0.04], [0.26, 0.34], [0.10, 0.48], [0.24, 0.56], [0.36, 0.78], [0.47, 0.70], [0.56, 0.52], [0.52, 0.72], [0.66, 0.66], [0.76, 0.50], [0.74, 0.72], [0.90, 0.58], [0.98, 0.72], [1.10, 0.56], [1.16, 0.70], [1.32, 0.60], [1.62, 0.62], [2.10, 0.50]]],
		# a round C, small even waves, the tail thrown back under it
		[[[0.52, 0.18], [0.40, 0.04], [0.14, 0.24], [0.06, 0.60], [0.24, 0.80], [0.52, 0.68], [0.64, 0.50], [0.58, 0.70], [0.72, 0.68], [0.80, 0.52], [0.84, 0.70], [0.98, 0.52], [1.02, 0.70], [1.18, 0.50], [1.24, 0.24], [1.18, 0.70], [1.36, 0.58], [1.42, 0.72], [1.66, 0.60], [1.84, 0.78], [1.50, 0.98], [0.96, 0.96]]],
		# large and hurried: two tall loops, the rest hardly more than a line
		[[[0.04, 0.30], [0.30, 0.02], [0.38, 0.20], [0.22, 0.62], [0.12, 1.02], [0.02, 0.94], [0.20, 0.72], [0.54, 0.54], [0.70, 0.18], [0.64, 0.06], [0.56, 0.34], [0.58, 0.70], [0.78, 0.60], [0.88, 0.70], [1.06, 0.62], [1.30, 0.68], [1.58, 0.60], [1.96, 0.64]], [[0.92, 0.36], [1.04, 0.30]]],
		# a clerk: letter by letter, a bar over the first
		[[[0.02, 0.10], [0.30, 0.06], [0.56, 0.02]], [[0.30, 0.10], [0.26, 0.44], [0.16, 0.76], [0.05, 0.70]], [[0.44, 0.50], [0.38, 0.70], [0.54, 0.62], [0.60, 0.50], [0.58, 0.98], [0.50, 1.04], [0.64, 0.74], [0.80, 0.52], [0.76, 0.72], [0.92, 0.62], [0.96, 0.50], [1.00, 0.72], [1.14, 0.54], [1.16, 0.72], [1.34, 0.50], [1.30, 0.70], [1.52, 0.64]], [[1.62, 0.66], [1.66, 0.67]]],
		# heavy hand, slanting, struck through once
		[[[0.40, 0.00], [0.22, 0.36], [0.02, 0.90]], [[0.12, 0.20], [0.52, 0.02], [0.60, 0.20], [0.34, 0.44], [0.50, 0.56], [0.54, 0.80], [0.70, 0.60], [0.82, 0.46], [0.76, 0.72], [0.96, 0.52], [0.94, 0.72], [1.16, 0.48], [1.14, 0.72], [1.44, 0.40], [1.70, 0.22]], [[0.50, 0.92], [1.10, 0.80], [1.86, 0.62]]],
		# small, low, one g that goes deep
		[[[0.10, 0.34], [0.26, 0.18], [0.20, 0.52], [0.10, 0.74], [0.30, 0.62], [0.44, 0.50], [0.42, 0.70], [0.58, 0.56], [0.62, 0.70], [0.78, 0.54], [0.72, 0.64], [0.84, 0.66], [0.86, 0.52], [0.80, 1.10], [0.62, 1.16], [0.78, 0.86], [1.06, 0.62], [1.12, 0.72], [1.28, 0.58], [1.32, 0.70], [1.60, 0.56], [1.76, 0.42]]],
	]
	var rise := 0.0
	var loose := true

	func _init(who := 1, wide := 42.0, ink := NAVY, tilt := -6.0) -> void:
		super()
		chance.seed = who * 7919 + 13
		rotation_degrees = tilt
		size = Vector2(wide, wide * 0.52) * U
		custom_minimum_size = size
		rise = size.y * 0.66
		var h := size.x * 0.94 / 2.1
		for l: Array in MEN[posmod(who, MEN.size())]:
			var p := PackedVector2Array()
			for q: Array in l: p.append(Vector2(q[0] + 0.03, q[1]) * h)
			_strokes_of(p, wide, ink)

	func _strokes_of(p: PackedVector2Array, wide: float, ink: Color) -> void:
		stroke(p, maxf(4.4, wide * 0.165), ink, "pen").press = 0.95

	## Written before your eyes.
	func write(time := 0.7) -> void:
		for s: Stroke in _strokes: s.grown = 0.0
		for s: Stroke in _strokes:
			s.grow(1.0, time / _strokes.size())
			await get_tree().create_timer(time / _strokes.size()).timeout


## The rubber stamp: the one big button of a page. At rest there is only the dry trace of an old one, and the tool lies beside
## the sheet; pressed, that comes down with its weight and leaves its ink, never quite on the trace.
class Stamp extends Mark:
	var text := "":
		set(v): text = Tongue.say(v)
	var tall := 9.0                 ## mm of its letters
	var colour := RED
	var rise := 0.0
	var loose := true
	var down := false
	var framed := true              ## else it has a heavy line under it
	var _air := 1.0                 ## 1 it hangs there, 0 it has struck
	var _near := 0.0
	var tool: Stamper               ## the thing itself, where there is one
	var slip := Vector2.ZERO        ## how far beside its place it has come down, units
	var skew_ := 0.0                ## and how much askew
	var _wet := 0.0                 ## how much of the last impression is still there once it may be used again
	var _dry: Tween
	var _blot := 0                  ## which of its impressions this is: each takes the ink otherwise
	var _way: Tween                 ## how it comes nearer under the pointer; the blow has one of its own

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

	func _px() -> int: return int(tall * U / 0.81)          # so that a capital is `tall` high

	func _gap() -> float: return tall * U * 0.13

	func _over() -> float: return tall * U * ((0.50 if "Й" in text or "Ё" in text else 0.34) if framed else 0.10)

	func _wide(l: String) -> float: return font("block").get_string_size(l, HORIZONTAL_ALIGNMENT_LEFT, -1, _px()).x + maxi(0, l.length() - 1) * _gap()

	func wants() -> Vector2:
		var w := 0.0
		for l: String in text.split("\n"): w = maxf(w, _wide(l))
		return Vector2(w + tall * U * (0.95 if framed else 0.1), tall * U * (1.0 + text.count("\n") * 1.42 + (0.40 if framed else 0.44)) + _over())

	func says() -> String: return text

	func _warm(on: bool) -> void:
		if _way: _way.kill()
		if down or not is_inside_tree():
			_near = 1.0 if on else 0.0
			return
		_way = create_tween()
		_way.tween_method(func(v: float) -> void:
			_near = v
			stir(), _near, 1.0 if on else 0.0, 0.12)

	func _gui_input(e: InputEvent) -> void:
		if down or not (e.is_action_pressed("ui_accept") or e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT): return
		accept_event()
		strike()

	func strike() -> void:
		if down: return
		down = true
		if _way: _way.kill()
		if _dry: _dry.kill()
		_wet = 0.0
		slip = Vector2(randf_range(-9.0, 9.0), randf_range(-6.0, 6.0))
		skew_ = randf_range(-0.026, 0.026)
		_blot = randi()
		if is_instance_valid(tool): await tool.press()
		else:
			var blow := create_tween()
			blow.tween_method(_fall, 1.0, 0.0, 0.10).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
			await blow.finished
		_fall(0.0)
		if page:
			page.heard.emit("stamp")
			page.knocked.emit(position + size * 0.5, 1.0)
		await get_tree().create_timer(0.24).timeout
		used.emit()

	## To be used again, for a page that is shown a second time. The impression goes slowly.
	func lift() -> void:
		if _dry: _dry.kill()
		if down and _air <= 0.0 and is_visible_in_tree():
			_wet = 1.0
			_dry = create_tween()
			_dry.tween_interval(0.8)
			_dry.tween_method(func(v: float) -> void:
				_wet = v
				stir(), 1.0, 0.0, 0.5)
		down = false
		_air = 1.0
		stir()

	func _fall(v: float) -> void:
		_air = v
		stir()

	## The hand never comes down quite level: one side takes more ink than the other.
	func _press(at: Vector2) -> float:
		var way := Vector2.from_angle((hash(text) + _blot) % 628 / 100.0)
		return 1.0 - 0.46 * smoothstep(-0.15, 0.75, way.dot((at - size * 0.5) / maxf(size.x, size.y)))

	func _draw() -> void:
		if _air > 0.0 or focus_mode != Control.FOCUS_NONE and slip != Vector2.ZERO:
			var k := 1.0 + 0.16 * (1.0 - absf(_air * 2.0 - 1.0))
			draw_set_transform(size * 0.5 * (1.0 - k), 0.0, Vector2(k, k))
			_print(Color(colour, 0.44 + 0.26 * _near if _air > 0.0 else 0.10))
		if _air <= 0.0 or _wet > 0.0:
			draw_set_transform_matrix(Transform2D(skew_, size * 0.5 + slip) * Transform2D(0.0, -size * 0.5))
			_print(Color(colour, 1.0 if _air <= 0.0 else _wet))

	func _print(c: Color) -> void:
		var t := tall * U
		if framed:
			var r := Rect2(Vector2.ZERO, size).grow(-t * 0.07)
			var e := [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]
			for i in 4: _bar(e[i], e[(i + 1) % 4], t * 0.095, c)
		else: _bar(Vector2(0, size.y - t * 0.09), Vector2(size.x, size.y - t * 0.09), t * 0.15, c)
		var y := t + _over()
		var f := font("block")
		for l: String in text.split("\n"):
			var x := (size.x - _wide(l)) * 0.5
			for ch in l:
				var w := f.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, _px()).x
				var a := _press(Vector2(x + w * 0.5, y - t * 0.5))
				draw_string(f, Vector2(x, y), ch, HORIZONTAL_ALIGNMENT_LEFT, -1, _px(), Color(c, c.a * 0.80 * a))
				_rim(ch, Vector2(x, y), t * 0.050, Color(c, c.a * 0.62 * a))
				x += w + _gap()
			y += t * 1.42

	## A rule of rubber: its ends a little over the corner, its edges not quite straight, and more ink at them than between.
	func _bar(a: Vector2, b: Vector2, wide: float, c: Color) -> void:
		var n := (b - a).normalized().orthogonal()
		var out := (b - a).normalized() * wide * 0.5
		chance.seed = hash(text) + int(a.x + b.y)
		var p := PackedVector2Array()
		var tone := PackedColorArray()
		for i in 17:
			var q := (a - out).lerp(b + out, i / 16.0) + n * chance.randfn(0.0, wide * 0.035)
			p.append(q)
			tone.append(Color(c, c.a * 0.80 * _press(q)))
		draw_polyline_colors(p, tone, wide, true)
		for s: float in [-0.44, 0.44]: draw_polyline_colors(Transform2D(0.0, n * wide * s) * p, tone, wide * 0.16, true)

	## Ink is pressed out to the edges of a letter and dries there darker.
	func _rim(ch: String, at: Vector2, wide: float, c: Color) -> void:
		var ts := TextServerManager.get_primary_interface()
		var f := font("block").get_rids()[0]
		var g := ts.font_get_glyph_contours(f, _px(), ts.font_get_glyph_index(f, _px(), ch.unicode_at(0), 0))
		var from := 0
		var pts: PackedVector3Array = g.get("points", PackedVector3Array())
		for last: int in g.get("contours", PackedInt32Array()):
			var ring := PackedVector2Array()
			var n := last - from + 1
			for i in n:
				var p := pts[from + i]
				var q := Vector2(p.x, p.y)
				var before := pts[from + (i + n - 1) % n]
				var after := pts[from + (i + 1) % n]
				if p.z == TextServer.CONTOUR_CURVE_TAG_ON:
					ring.append(q)
					continue
				var p0 := Vector2(before.x, before.y)
				var p2 := Vector2(after.x, after.y)
				if before.z != TextServer.CONTOUR_CURVE_TAG_ON: p0 = (p0 + q) * 0.5
				if after.z != TextServer.CONTOUR_CURVE_TAG_ON: p2 = (p2 + q) * 0.5
				for k in range(1, 6): ring.append(p0.lerp(q, k / 6.0).lerp(q.lerp(p2, k / 6.0), k / 6.0))
				ring.append(p2)
			from = last + 1
			if ring.size() < 3: continue
			ring.append(ring[0])
			draw_polyline(Transform2D(0.0, at) * ring, c, wide, true)


## Printed words of a form: "book" and "title" are book faces, "form" and "block" narrow ones without feet.
class Printed extends Mark:
	var text := "":
		set(v): text = Tongue.say(v)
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
