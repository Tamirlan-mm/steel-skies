class_name RoomPages extends RefCounted
## Playing with others, on paper. The door: a sheet with his name, the call signs that are heard, a message form for the
## code. The room: a crew list for each side, who is there, the order of the day and the slip with the invitation.
## Shows Lobby.state() and calls Lobby's functions, nothing is decided here. A table is laid once; after that only the
## pieces that say something else are written anew, so nothing jumps under his hand.

const SIDE := {"ger": "de", "ussr": "ru"}      ## which army's papers a nation of data/nations.json has
const PITCH := 2.95
const LETTERS := 50                            ## in a line of the advice
const LIST := Vector2(250, 100)                ## mm of a crew list; the next sheet covers all below SHOWN
const SHOWN := 74.0
const PLACES := [[Vector2(-53.5, -48), -0.35], [Vector2(-52.5, 24), 0.3]]      ## where the two lie: middle, turn
const SMALL := 900                             ## px: on a lower screen the keys bend him over the sheet they are on

static var clip_get := func() -> String: return DisplayServer.clipboard_get()
static var clip_set := func(s: String) -> void: DisplayServer.clipboard_set(s)

var lobby: Lobby
var table: TablePages
var sheets: Array[Sheet] = []                  ## in the order the keys go through them; each has a page of class Paper
var _zones := {}                               ## sheet -> what is looked at when he bends over it
var _lists: Array[Sheet] = []                  ## the crew lists, by side
var _scrap: Sheet                              ## what went wrong at the door, or whom he knocks at
var _said := ""
var _code := ""                                ## what he wrote at the door, for the next time it is laid
var _on: Desk                                  ## the table that is being laid


func setup(t: TablePages, l: Lobby) -> RoomPages:
	table = t
	lobby = l
	lobby.changed.connect(_news)
	return self


func here() -> bool: return table.scene in ["door", "room"]


## Lays the door, or the room he is in.
func open() -> void:
	var s := lobby.state()
	if s.page == "room" and s.has("sides"): await _room(s)
	else:
		_door(s)
		lobby.look()


func _news() -> void:
	if not here(): return
	var s := lobby.state()
	if s.page == "room" and not s.has("sides"): return
	if s.page != table.scene: open()
	else: _show(s)


func _show(s: Dictionary) -> void:
	if table.scene == "room": _swap(s)
	for q: Sheet in sheets: (q.page as Paper).show(s)
	if table.scene == "door": _say(s)


# ---- the door

func _door(s: Dictionary) -> void:
	var d := _new()
	var k := d.side
	var me := Name_.new(k, self, s.nick)
	_far(d)
	_lie(me, Vector2(-128, -2), -1.3)
	_lie(Calls.new(k, self), Vector2(73, -58), 0.7)
	_lie(Form.new(k, self, _code), Vector2(76, 52), -0.8)
	d.set_down(Things.pencil(k), Vector2(-49, -40), 86.0)
	d.set_down(Things.round_(k), Vector2(-226, -58), 64.0)
	_said = ""
	_scrap = null
	for q: Sheet in sheets: (q.page as Paper).show(s)
	table._lay(d, "door")
	_say(s)
	if s.nick == "": _to(me.line)


## What went wrong, or that he is knocking: a scrap laid on the empty part of the form.
func _say(s: Dictionary) -> void:
	var text: String = "Стучусь…" if s.busy else s.word
	var help: String = "" if s.busy or text == "" else s.get("help", "")
	if text + help == _said: return
	var had := _said != ""
	_said = text + help
	if _scrap:
		sheets.erase(_scrap)
		_zones.erase(_scrap)
		table.desk.take_away(_scrap)
		table.desk.give_back()
		_scrap = null
	if text == "": return
	var p := Scrap.new(table.desk.side, self, text, help, s.busy)
	_scrap = _lie(p, Vector2(-80, minf(71.0, 117.0 - p.mm.y)) + p.mm * 0.5, 1.2)
	table.desk.make_room(_scrap)
	if not had: table._slide(_scrap, Vector2(10, 140), 9.0)
	table.desk.heard.emit("paper")


# ---- the room

func _room(s: Dictionary) -> void:
	var d := _new()
	var k := d.side
	_far(d)
	_lists.clear()
	for side in 2: _lists.append(_list(s, side))
	_lie(People.new(k, self), Vector2(-54.0, 72), -0.3)
	_lie(Order.new(k, self, s.host), Vector2(127, -38), 0.8)
	if s.host: _lie(Invitation.new(k, self), Vector2(126.5, 60.5), -1.1)
	else:
		d.lay(load(Sheet.TEX + "photo_%s.webp" % k), Vector2(100, 69), Vector2(129.5, 55.5), -3.0)
		d.set_down(Things.clip(), Vector2(170, 19.5), -2.0)
	d.set_down(Things.pencil(k), Vector2(-218, -20), 86.0)
	for q: Sheet in sheets: (q.page as Paper).show(s)
	table._frame(d)
	await table._lay(d, "room")


func _list(s: Dictionary, side: int) -> Sheet:
	var p: Array = PLACES[side]
	return _lie(CrewList.new(SIDE.get(s.sides[side].nation, "ru"), self, side, s.sides[side]), p[0], p[1], SHOWN)


## The sides have changed places: so do their lists. A nation that was not there gets a list of its own.
func _swap(s: Dictionary) -> void:
	var is_: Array = _lists.map(func(q: Sheet) -> String: return (q.page as CrewList).nation)
	var want: Array = s.sides.map(func(o: Dictionary) -> String: return o.nation)
	if is_ == want: return
	if is_ == [want[1], want[0]]:
		_lists.reverse()
		var i := sheets.find(_lists[1])
		sheets[i] = _lists[0]
		sheets[i + 1] = _lists[1]
		for side in 2:
			(_lists[side].page as CrewList).side_ = side
			_move(_lists[side], side)
		_settle()
		return
	for side in 2: if is_[side] != want[side]:
		var i := sheets.find(_lists[side])
		_zones.erase(_lists[side])
		table.desk.take_away(_lists[side])
		_lists[side] = _list(s, side)
		sheets.pop_back()
		sheets[i] = _lists[side]
	_settle()


## They lie on each other in the order in which the keys go through them, whichever came first.
func _settle() -> void:
	var d := table.desk
	var under: Array[Sheet] = d.sheets.filter(func(q: Sheet) -> bool: return not q in sheets)
	for q: Sheet in sheets:
		q.settle(under)
		under.append(q)
	d.sheets = under
	d.stir()


func _move(q: Sheet, side: int) -> void:
	var p: Array = PLACES[side]
	var from := q.position
	var to := Vector3(p[0].x, 0, p[0].y) * Desk.MM
	var way := q.rotation_degrees.y
	var d := table.desk
	var bent: bool = d.on != null and d.on == _zones[q]
	_zones[q] = _seen(p[0], LIST, SHOWN, p[1])
	var step := func(v: float) -> void:
		q.position = from.lerp(to, v) + Vector3(0, 0.09 * sin(v * PI) * (1 + side), 0)
		q.rotation_degrees.y = lerpf(way, -float(p[1]), v)
		d.stir()
	if bent: d.lean(_zones[q])
	if TablePages.still: step.call(1.0)
	else: q.create_tween().tween_method(step, 0.0, 1.0, TablePages.SLIDE).set_trans(Tween.TRANS_SINE)


# ---- the table under them

func _new() -> Desk:
	var d := Desk.new(table.menu.table_side())
	sheets.clear()
	_zones.clear()
	d.gui_input.connect(_pointer.bind(d))
	_on = d
	return d


## `shown`: mm of it from above that no other sheet lies over; the rest is not looked at from near.
func _lie(p: Paper, at: Vector2, turn: float, shown := 0.0) -> Sheet:
	var d := _on
	var s := d.put(p, at, turn)
	sheets.append(s)
	_zones[s] = _seen(at, p.mm, shown if shown > 0.0 else p.mm.y, turn)
	p.gui_focus_changed.connect(_meant.bind(s))
	if table.main_ == null or sheets.size() == 1:
		table.main_ = s
		table.row = []
		d.keys(s)
	return s


func _seen(at: Vector2, mm: Vector2, shown: float, turn: float) -> Sheet: return _frame_at(at - Vector2(0, (mm.y - shown) * 0.5).rotated(deg_to_rad(turn)), Vector2(mm.x, shown), turn)


func _frame_at(at: Vector2, mm: Vector2, turn: float) -> Sheet:
	var f := Sheet.new()
	f.mm = mm
	f.position = Vector3(at.x, 0, at.y) * Desk.MM
	f.rotation_degrees.y = -turn
	_on.tree_exiting.connect(func() -> void: if is_instance_valid(f): f.free())
	return f


## What only a wide screen shows.
func _far(d: Desk) -> void:
	d.chart(Vector2(268, -30), 3.0, 0, [], 1.2 if d.side == "de" else 0.8)
	d.lay(load(Sheet.TEX + "photo_%s.webp" % d.side), Vector2(130, 90), Vector2(-262, 46), 5.0)


## The keys and the red pencil are on one sheet at a time.
func _meant(_m: Control, s: Sheet) -> void:
	table.desk.keys(s)
	for q: Sheet in sheets: if q != s and q.page.gui_get_focus_owner(): q.page.gui_get_focus_owner().release_focus()


# ---- the pointer and the keys

## A click beside everything, or the wheel: down to that sheet; the wheel back or the right button: up again.
func _pointer(e: InputEvent, d: Desk) -> void:
	var b := e as InputEventMouseButton
	if b == null or not b.pressed or table.desk != d or table.top or d.moving(): return
	var u := d.under(b.position)
	var s: Sheet = u[0] if u.size() > 0 else null
	var bent: bool = d.on in _zones.values()
	match b.button_index:
		MOUSE_BUTTON_LEFT, MOUSE_BUTTON_WHEEL_UP:
			if not _zones.has(s) or d.on == _zones[s]: return
			var m := _at(s.page, u[1])
			if m is Pieces.Live and not m is Line or b.button_index == MOUSE_BUTTON_LEFT and m != null: return
			d.lean(_zones[s])
		MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_RIGHT:
			if not bent or _zones.has(s) and _at(s.page, u[1]) is Pieces.Number: return
			_rise()
		_: return
	d.accept_event()


static func _at(p: Page, at: Vector2) -> Control:
	for m: Control in p.live(): if m.mouse_filter == Control.MOUSE_FILTER_STOP and Rect2(Vector2.ZERO, m.size).has_point(m.get_transform().affine_inverse() * (at * Mark.U)): return m
	return null


func _rise() -> void:
	var d := table.desk
	if d.has_meta("frame"): d.lean(d.get_meta("frame"))
	else: d.rest()


## Esc: up from a sheet; at the door away, in the room only to the line that leads out.
func back() -> void:
	if table.desk.on in _zones.values(): _rise()
	elif table.scene == "door":
		if lobby.state().busy: lobby.leave()
		else: _home()
	else: for q: Sheet in sheets: if q.page is Order: _to((q.page as Order).out)


func _home() -> void:
	_keep()
	lobby.leave()
	lobby.shut()
	table.front()


## What he has written stays, wherever he goes from here.
func _keep() -> void:
	for q: Sheet in sheets:
		if q.page is Name_: lobby.call_me((q.page as Name_).line.text)
		if q.page is Form: _code = (q.page as Form).line.text


func _rows() -> Array:
	var out: Array = []
	for q: Sheet in sheets: for r: Array in (q.page as Paper).rows():
		var live := r.filter(func(m: Control) -> bool: return m.visible and m.focus_mode == Control.FOCUS_ALL)
		if not live.is_empty(): out.append(live)
	return out


func _owner() -> Control:
	for q: Sheet in sheets: if q.page.gui_get_focus_owner(): return q.page.gui_get_focus_owner()
	return null


func _sheet_of(m: Control) -> Sheet:
	for q: Sheet in sheets: if q.page.is_ancestor_of(m): return q
	return null


func _to(m: Control) -> void:
	var s := _sheet_of(m)
	if s == null: return
	m.grab_focus()
	table.desk.keys(s)
	if table.desk.on in _zones.values() or table.desk.is_inside_tree() and table.desk.view.size.y < SMALL:
		if table.desk.on != _zones[s]: table.desk.lean(_zones[s])


## Where a thing lies on the table, mm.
func _spot(m: Control) -> Vector2:
	var q := _sheet_of(m).at(m.get_transform() * (m.size * 0.5) / Mark.U)
	return Vector2(q.x, q.z) / Desk.MM


## Up and down go from line to line and from sheet to sheet, left and right along a line and over to the sheet beside it.
## True: nobody else needs this key.
func input(e: InputEvent) -> bool:
	var all := _rows()
	if table.top or all.is_empty(): return false
	var now := _owner()
	if now: table.desk.keys(_sheet_of(now))
	if _short(e as InputEventKey, now): return true
	var way := 0
	for a: Array in [["ui_down", 1], ["ui_up", -1], ["ui_right", 2], ["ui_left", -2], ["ui_focus_next", 3], ["ui_focus_prev", -3]]: if e.is_action_pressed(a[0], true): way = a[1]
	if e is InputEventKey and (e as InputEventKey).keycode == KEY_TAB: way = -3 if (e as InputEventKey).shift_pressed else 3
	if way == 0: return false
	if now == null:
		_to(all[0][0])
		return true
	var i := all.find_custom(func(r: Array) -> bool: return now in r)
	if i < 0: i = 0
	var k: int = maxi(0, (all[i] as Array).find(now))
	if absi(way) == 1:
		var r: Array = all[posmod(i + way, all.size())]
		var x := _spot(now).x
		_to(r.reduce(func(a: Control, b: Control) -> Control: return b if absf(_spot(b).x - x) < absf(_spot(a).x - x) else a) if _sheet_of(r[0]) == _sheet_of(now) else r[0])
	elif absi(way) == 3:
		var flat: Array = []
		for r: Array in all: flat.append_array(r)
		_to(flat[posmod(flat.find(now) + signi(way), flat.size())])
	elif now is Pieces.Live: return false                      # it is changed by these keys itself
	elif k + signi(way) >= 0 and k + signi(way) < all[i].size(): _to(all[i][k + signi(way)])
	else:
		var at := _spot(now)
		var best: Control = null
		var least := INF
		for r: Array in all: for m: Control in r:
			var by := _spot(m) - at
			if _sheet_of(m) == _sheet_of(now) or by.x * way <= 0.0: continue
			var far := absf(by.x) + absf(by.y) * 3.0
			if far < least:
				least = far
				best = m
		if best: _to(best)
	return true


## The keys that stand at the end of a typed line: wherever he is, that line is taken.
func _short(k: InputEventKey, now: Control) -> bool:
	if k == null or not k.pressed or k.echo or now is Line: return false
	var ctrl := k.ctrl_pressed and not k.alt_pressed
	var want := "Ctrl V" if ctrl and KEY_V in [k.keycode, k.physical_keycode] else "Ctrl C" if ctrl and KEY_C in [k.keycode, k.physical_keycode] else "F1" if k.keycode == KEY_F1 else ""
	if want != "": for r: Array in _rows(): for m: Control in r: if m.get_meta("key", "") == want and m.mouse_filter == Control.MOUSE_FILTER_STOP:
		m.emit_signal("used")
		return true
	return false


# ---- what the pages are made of

## A page that is told the state again and again and has lines for the keys.
class Paper extends Page:
	var room: RoomPages

	func show(_s: Dictionary) -> void: pass

	func rows() -> Array: return live().map(func(m: Control) -> Array: return [m])

	## The same words are not written twice.
	static func note_(n: Pieces.Note, text: String) -> void: if n.text != text: n.write(text)

	static func words_(c: Pieces.Choice, left: String, right: String) -> void:
		if c.left == left and c.right == right: return
		c.change(left, right)
		c.pick(false)

	func say(text: String) -> String: return Bits.typist(text, side)

	## A typed line that can be taken again and again: the crayon does not stay under it. Without `right` the dots run on to the end.
	func way(x: float, y: float, what: String, right: String, then: Callable, letters := 30) -> Pieces.Choice:
		var c := choice(x, y, what, right, then, x + letters * pitch + 0.1, 7.4, "." if side == "de" else ". ")
		c.used.connect(func() -> void: c.pick(false))
		c.set_meta("key", right)
		return c

	func pencil(x: float, y: float, tall: float, wide: float) -> Hand: return put(Hand.new(tall, wide, Mark.LEAD, Mark.HANDS[side]), x, y) as Hand


## Whether something can be pressed. What the keys are on just now stays under them, although it does nothing any more.
static func able(m: Control, yes: bool) -> void:
	m.mouse_filter = Control.MOUSE_FILTER_STOP if yes else Control.MOUSE_FILTER_IGNORE
	if yes or not m.has_focus(): m.focus_mode = Control.FOCUS_ALL if yes else Control.FOCUS_NONE
	elif not m.has_meta("goes"):
		m.set_meta("goes", true)
		m.focus_exited.connect(func() -> void:
			m.remove_meta("goes")
			if m.mouse_filter == Control.MOUSE_FILTER_IGNORE: m.set_deferred("focus_mode", Control.FOCUS_NONE), CONNECT_ONE_SHOT)


static func pressed(e: InputEvent) -> bool:
	return e.is_action_pressed("ui_accept") or e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT


static func people(n: int) -> String:
	return "%d %s" % [n, "человека" if n % 10 in [2, 3, 4] and not n % 100 in [12, 13, 14] else "человек"]


static func post(id: String, s: int) -> String:
	return (HangarUi.SEATS_T34 if id == "t34" else HangarUi.SEATS)[s][0]


## One line by hand that has only so much room: what is long is written smaller.
class Hand extends Mark:
	var text := ""
	var tall := 5.2
	var room := 40.0                ## mm
	var colour := LEAD
	var face := "hand"              ## one of HANDS
	var rise := 0.0
	var loose := true

	func _init(high: float, wide: float, ink_: Color, whose: String) -> void:
		super()
		face = whose
		tall = high
		room = wide
		colour = ink_
		material = paint("wet" if ink_ in [VIOLET, NAVY] else "script")
		rise = tall * U * 0.82
		size = Vector2(room, tall * 1.35) * U

	func _wide(t: String, p: int) -> float: return _hand_wide(t, p, face)

	func px() -> int:
		var p := int(tall * U)
		return clampi(int(p * room * U / maxf(1.0, _wide(text, p) * 1.04)), int(p * 0.56), p)

	func long() -> float: return minf(room * U, _wide(text, px()) * 1.02)

	func wants() -> Vector2: return Vector2(long(), size.y)

	func says() -> String: return text

	func write(t: String) -> void:
		if t == text: return
		text = t
		stir()

	func _draw() -> void: scrawl(Vector2(2.0, rise), text, px(), colour, face)


## Broken into lines that are no longer than `room` mm in the hand of that side.
static func by_hand(text: String, tall: float, room_: float, k: String) -> String:
	var m := Hand.new(tall, room_, Mark.LEAD, Mark.HANDS[k])
	var out := ""
	var line := ""
	for w: String in text.split(" ", false):
		if line != "" and m._wide(line + " " + w, int(tall * Mark.U)) * 1.02 > room_ * Mark.U:
			out += line + "\n"
			line = ""
		line += w if line == "" else " " + w
	m.free()
	return out + line


## A line of a form that is written on with the keyboard, by hand or on the machine. A long one is written closer.
class Line extends Pieces.Live:
	signal entered
	var text := ""
	var room := 100.0               ## mm
	var most := 20                  ## letters
	var tall := 8.0
	var machine := ""               ## "de" or "ru": typed; else by hand
	var hint := ""
	var at := 0                     ## before which letter the pencil stands
	var _was := ""

	func _init(now: String, wide: float, letters: int, high: float, mach := "") -> void:
		super()
		text = now.left(letters)
		_was = text
		at = text.length()
		room = wide
		most = letters
		tall = high
		machine = mach
		rise = tall * U * 0.95
		material = paint("script" if mach == "" else "ribbon")
		mouse_default_cursor_shape = Control.CURSOR_IBEAM
		size = Vector2(room, tall * 1.4) * U
		custom_minimum_size = size

	func wants() -> Vector2: return size

	func says() -> String: return text

	func _px() -> int:
		var p := int(tall * U)
		if machine != "": return int(_pitch() * U / 0.547)
		return clampi(int(p * (room * U - 30.0) / maxf(1.0, _wide(text, p))), int(p * 0.4), p)

	func _pitch() -> float: return minf(tall * 0.547, (room - 3.0) / maxi(1, text.length()))

	func _wide(t: String, p: int) -> float: return _hand_wide(t, p) if machine == "" else t.length() * _pitch() * U

	func _warm(on: bool) -> void:
		super(on)
		stir()
		if not on: done()

	func done() -> void:
		if text == _was: return
		_was = text
		tell(text)

	func write(t: String, to := -1) -> void:
		text = t.left(most)
		at = clampi(to if to >= 0 else text.length(), 0, text.length())
		stir()

	func put_in(t: String) -> void:
		t = t.left(maxi(0, most - text.length()))
		write(text.left(at) + t + text.substr(at), at + t.length())

	## The first line of what has been copied somewhere.
	func paste(all := false) -> void:
		var t: String = String(RoomPages.clip_get.call()).strip_edges().get_slice("\n", 0).strip_edges().replace("\t", " ")
		if all: write(t)
		else: put_in(t)

	func _gui_input(e: InputEvent) -> void:
		var b := e as InputEventMouseButton
		if b and b.pressed and b.button_index == MOUSE_BUTTON_LEFT:
			accept_event()
			var to := text.length()
			while to > 0 and _wide(text.left(to), _px()) - _wide(text.substr(to - 1, 1), _px()) * 0.5 > b.position.x - 8.0: to -= 1
			write(text, to)
		var k := e as InputEventKey
		if k == null or not k.pressed: return
		if k.is_action_pressed("ui_up") or k.is_action_pressed("ui_down") or k.keycode in [KEY_TAB, KEY_ESCAPE]: return
		accept_event()
		var ctrl := k.ctrl_pressed and not k.alt_pressed
		if k.keycode in [KEY_ENTER, KEY_KP_ENTER]:
			done()
			entered.emit()
		elif ctrl and (k.keycode == KEY_V or k.physical_keycode == KEY_V) or k.shift_pressed and k.keycode == KEY_INSERT: paste()
		elif k.keycode == KEY_BACKSPACE:
			if ctrl: write(text.substr(at), 0)
			elif at > 0: write(text.left(at - 1) + text.substr(at), at - 1)
		elif k.keycode == KEY_DELETE: write(text.left(at) + text.substr(at + 1), at)
		elif k.keycode in [KEY_LEFT, KEY_RIGHT]: write(text, clampi(at + (1 if k.keycode == KEY_RIGHT else -1), 0, text.length()))
		elif k.keycode == KEY_HOME: write(text, 0)
		elif k.keycode == KEY_END: write(text)
		elif k.unicode >= 32 and k.unicode != 127 and not ctrl: put_in(char(k.unicode))

	func _draw() -> void:
		var x := 0.0
		while x < room * U:
			draw_circle(Vector2(x, rise + 11.0), 1.7, PRINT, true, -1.0, true)
			x += 10.0
		var p := _px()
		var shown := text if text != "" or hot else hint
		var ink_ := LEAD if machine == "" else (RIBBON[machine] as Color)
		if text == "": ink_.a = 0.38
		for i in shown.length():                  # each letter goes by itself: what stands there does not move while he writes on
			chance.seed = hash(shown[i]) + i * 31
			var where := Vector2(8.0 + (_hand_at(shown, i, p) if machine == "" else _wide(shown.left(i), p)) + chance.randfn(0.0, 0.6), rise + chance.randfn(0.0, 0.9))
			var hard := Color(ink_, ink_.a * chance.randf_range(0.86, 1.0))
			if machine != "": draw_string(font(machine), where, shown[i], HORIZONTAL_ALIGNMENT_LEFT, -1, p, hard)
			else: for k in 2: draw_string(_pen(shown[i], ""), where + Vector2(k * p * 0.010, k * p * 0.006), shown[i], HORIZONTAL_ALIGNMENT_LEFT, -1, _tall(shown[i], p, ""), Color(hard, hard.a * (1.0 if k == 0 else 0.55)))
		if hot:
			var c := 10.0 + _wide(text.left(at), p)
			draw_line(Vector2(c + 2.0, rise - tall * U * 0.66), Vector2(c, rise + 7.0), RED, 3.4, true)


## The stamp of a sheet. It can be out of use, and with `twice` a second press takes the ink away again.
class Big extends Pieces.Stamp:
	var on := true
	var twice := false

	func use(yes: bool) -> void:
		if on == yes: return
		on = yes
		self_modulate.a = 1.0 if yes else 0.42
		RoomPages.able(self, yes)
		stir()

	func inked(yes: bool) -> void:
		if yes == down: return
		if not yes: lift()
		else:
			if _way: _way.kill()
			down = true
			_air = 0.0
			stir()

	func says() -> String: return text.replace("\n", " ")

	func _gui_input(e: InputEvent) -> void:
		if not on: return
		if down and twice and RoomPages.pressed(e):
			accept_event()
			used.emit()
		else: super(e)


static func big(p: Page, x: float, y: float, text: String, then: Callable, tall := 9.0, tilt := -4.0) -> Big:
	var m := Big.new(text, tall, Mark.RED, tilt)
	m.used.connect(then)
	return p.put(m, x, y) as Big


## The rules of a printed form: [kind as in Pieces.Ruled or "#" for a black bar, x, y, how long, "|" if it goes down].
class Rules extends Mark:
	var loose := true
	var all: Array

	func _init(list: Array) -> void:
		super()
		all = list
		material = paint("print")
		for a: Array in all: size = size.max(Vector2(a[1] + (0.0 if a.size() > 4 else a[3]), a[2] + (a[3] if a.size() > 4 else 0.0)) * U)

	func _draw() -> void:
		for a: Array in all:
			var from := Vector2(a[1], a[2]) * U
			var to := from + (Vector2.DOWN if a.size() > 4 else Vector2.RIGHT) * float(a[3]) * U
			match a[0]:
				"#": draw_rect(Rect2(from, Vector2(to.x - from.x, 12.0)), PRINT)
				"=":
					draw_line(from, to, PRINT, 3.6, true)
					draw_line(from + Vector2(0, 7), to + Vector2(0, 7), PRINT, 1.3, true)
				".":
					var k := 0.0
					while k < from.distance_to(to):
						draw_circle(from.move_toward(to, k), 1.5, PRINT, true, -1.0, true)
						k += 9.0
				_: draw_line(from, to, PRINT, 1.8, true)


## The squares of a copybook, pale blue as they were ruled.
class Squares extends Mark:
	var loose := true

	func _init(mm: Vector2) -> void:
		super()
		size = mm * U
		material = paint("print")

	func _draw() -> void:
		var c := Color(0.30, 0.37, 0.50, 0.30)
		for i in range(1, int(size.x / 50.0)): draw_line(Vector2(i * 50.0, 0), Vector2(i * 50.0, size.y), c, 1.3, true)
		for i in range(1, int(size.y / 50.0)): draw_line(Vector2(0, i * 50.0), Vector2(size.x, i * 50.0), c, 1.3, true)


# ---- the door: who he is

class Name_ extends Paper:
	var line: Line
	var make: Big

	func _init(k: String, of: RoomPages, nick: String) -> void:
		super(Page.A5 if k == "de" else Page.RU_HALF, k)
		room = of
		pitch = 3.3
		var x := 18.0 if k == "de" else 14.0          # room for the holes
		var end := mm.x - (11.0 if k == "de" else 14.0)
		var n := int((end - x) / pitch)
		if k == "de":
			head(x, 17, "s.Panzer-Abteilung 502", "2. Kompanie", "O.U., den\n22.7.1944", end)
			paper.holes = [65.0, 145.0]
			middle(45, "A n m e l d u n g", true, 3.9, x)
			paper.folds = [["h", 0.497, 0.9]]
			paper.stains = [["water", 132.0, 206.0, 84.0, 2.6, 0.5]]
		else:
			typed(end - 8 * pitch, 12, "Лист 3-й", true)
			middle(34, "З А Я В К А", true, 4.4)
			paper.folds = [["h", 0.503, -0.9]]
			paper.stains = [["thumb", 128.0, 22.0, 26.0, 2.2, 0.7]]
		middle(54 if k == "de" else 43, "Бой вместе по сети", false, 3.38, x if k == "de" else 0.0)
		var y := 66.0 if k == "de" else 57.0
		y = Bits.paragraphs(self, x, y, n, [["Каждому свой танк или все в одном, на разных местах. Пустые места займёт экипаж.", "", ""]], 5.4, 7.0)
		typed(x, y, say("Как тебя звать:"))
		line = Line.new(nick, end - x, Link.NAME_LONG, 9.0)
		line.hint = "Танкист"
		put(line, x, y + 13.5)
		line.changed.connect(func(_v: String) -> void: room.lobby.call_me(line.text))
		line.entered.connect(func() -> void: room._to(make))
		y = Bits.paragraphs(self, x, y + 27.0, n, [["Бой считает игра того, кто его создал. Создавать лучше тому, у кого сильнее компьютер и лучше связь.", "", ""]], 5.4, 7.0)
		make = RoomPages.big(self, 36, y + 11.0, "СОЗДАТЬ БОЙ", func() -> void:
			room.lobby.call_me(line.text)
			room._keep()
			room.lobby.create()
			make.lift(), 9.5)
		way(x, mm.y - 11.0, "Назад к столу", "Esc", room._home, 27)

	func show(s: Dictionary) -> void: make.use(not s.busy)


# ---- the door: whom he hears

class Calls extends Paper:
	const MANY := 6
	var lines: Array[Call] = []
	var none: Pieces.Note
	var more: Pieces.Note
	var _keys: Array = []                ## which room has which line; a line is kept as long as the room is heard

	func _init(k: String, of: RoomPages) -> void:
		super(Vector2(232, 112), "de_grey" if k == "de" else "ru_form", k)
		paper.folds = [["v", 0.5, 0.8 if k == "de" else -0.8]]
		room = of
		pitch = 3.4
		var y := 48.0
		if k == "de":
			middle(13, "R u f z e i c h e n l i s t e", true, 3.6)
			middle(21, "Кого слышно в твоей сети")
			for at: float in [26.0, 37.5]: typed(11, at, "_".repeat(62))
			for a: Array in [[13, "Кто зовёт:"], [122, "Людей:"], [152, "Что там:"]]: typed(a[0], 34, a[1])
		else:
			printed(10, 14, "ТАБЛИЦА ПОЗЫВНЫХ", 8.0, "title", mm.x - 20.0, HORIZONTAL_ALIGNMENT_CENTER)
			printed(10, 21.5, "Кого слышно в твоей сети", 5.2, "book_slant", mm.x - 20.0, HORIZONTAL_ALIGNMENT_CENTER)
			table(10, 25.5, [108, 30, 74], [13, 67], "=")
			for a: Array in [[13, "Кто зовёт"], [121, "Людей"], [151, "Что там"]]: printed(a[0], 34.5, a[1], 5.6, "book_bold")
		for i in MANY:
			var c := Call.new(i + 1, k)
			c.used.connect(func() -> void:
				room._keep()
				room.lobby.enter(c.key))
			lines.append(put(c, 12, y + i * 9.9) as Call)
			_keys.append("")
		# the Soviet table is ruled: the pencil keeps to its first column
		none = note(15, 58, RoomPages.by_hand("Пока никого не слышно. Комнаты тех, кто сидит с тобой в одной сети, появятся здесь сами.", 7.6, 96.0 if k == "ru" else 142.0, k), 7.6, Mark.LEAD, -1.0)
		more = note(172, 104, "", 5.6, Mark.LEAD, -1.0)

	func show(s: Dictionary) -> void:
		var by := {}
		for r: Dictionary in s.found: by[r.key] = r
		for i in MANY: if not by.has(_keys[i]): _keys[i] = ""
		for key: String in by:
			var i := _keys.find("")
			if not key in _keys and i >= 0: _keys[i] = key
		for i in MANY: lines[i].tell(by.get(_keys[i], {}))
		none.visible = by.is_empty()
		note_(more, "слышно ещё %d" % (by.size() - MANY) if by.size() > MANY else "")


## One room that is heard, written down with a pencil. The whole line can be taken.
class Call extends Mark:
	var key := ""
	var rise := 0.0
	var _name: Hand
	var _many: Hand
	var _what: Hand
	var _no: Pieces.Typed
	var _line: Stroke

	func _init(n: int, k: String) -> void:
		super()
		size = Vector2(208, 9.4) * U
		rise = 66.0
		_no = _add(Pieces.Typed.new("%d.)" % n if k == "de" else "%d." % n, k, 3.3), 1.0) as Pieces.Typed
		_name = _add(Hand.new(7.4, 90.0, LEAD, HANDS[k]), 15.0) as Hand
		_many = _add(Hand.new(7.4, 20.0, LEAD, HANDS[k]), 116.0) as Hand
		_what = _add(Hand.new(6.8, 68.0, LEAD, HANDS[k]), 140.0) as Hand
		alive()
		RoomPages.able(self, false)
		_no.visible = false

	func _add(m: Mark, x: float) -> Mark:
		m.position = Vector2(x * U, rise - float(m.get("rise")))
		add_child(m)
		return m

	func _ready() -> void: for m: Mark in [_no, _name, _many, _what]: m.page = page

	func says() -> String: return "%s, %s" % [_name.text, _what.text]

	func tell(r: Dictionary) -> void:
		key = r.get("key", "")
		_name.write(r.get("name", ""))
		_many.write(str(r.people) if r.has("people") else "")
		_what.write("" if r.is_empty() else "другая версия: %s" % r.version if not r.same else "бой идёт, можно войти" if r.fight else "собираются")
		if _no.visible == r.is_empty():
			_no.visible = not r.is_empty()
			stir()
		RoomPages.able(self, not r.is_empty() and r.same)
		if not r.get("same", false): _warm(false)

	func _warm(on: bool) -> void:
		if _line == null: _line = stroke(sweep(Vector2(-14, rise + 20), Vector2(size.x - 20, rise + 14), 0.004), 13.0, RED, "crayon", 0.0)
		_line.grow(1.0 if on and mouse_filter == MOUSE_FILTER_STOP else 0.0)
		if on and page: page.heard.emit("pencil")

	func _gui_input(e: InputEvent) -> void:
		if mouse_filter != MOUSE_FILTER_STOP or not RoomPages.pressed(e): return
		accept_event()
		used.emit()


# ---- the door: the code a friend has sent

class Form extends Paper:
	var line: Line
	var go: Big
	var paste: Pieces.Choice

	func _init(k: String, of: RoomPages, code: String) -> void:
		super(Vector2(232, 96), "de_form" if k == "de" else "ru_radio", k)
		paper.folds = [["v", 0.503, 0.8 if k == "de" else 1.0]]
		if k == "ru": paper.stains = [["thumb", 214.0, 84.0, 26.0, 0.9, 0.6]]
		room = of
		pitch = 3.3
		if k == "de":
			var words := ["Fernspruch", "Fernschreiben", "Funkspruch", "Blinkspruch"]
			var at := 12.0
			var f := Mark.font("block")
			for i in 4:
				printed(at, 13, words[i] + ("  -" if i < 3 else ""), 8.6, "block")
				var w := f.get_string_size(words[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 86).x / Mark.U
				if i != 2: draw(PackedVector2Array([Vector2(at - 1.0, 11.4), Vector2(at + w * 0.5, 10.6), Vector2(at + w + 1.0, 10.2)]), 1.0, Mark.BLUE)
				at += w + 9.0
			put(Rules.new([["-", 10, 17, 212], ["-", 10, 28, 212], ["-", 10, 17, 11, "|"], ["-", 70, 17, 11, "|"], ["-", 98, 17, 11, "|"], ["-", 136, 17, 11, "|"], ["-", 172, 17, 11, "|"], ["-", 222, 17, 11, "|"], ["#", 8, 33, 216]]), 0, 0)
			for a: Array in [[11.5, "Nachr.-Stelle"], [71.5, "Nr."], [99.5, "Tag"], [137.5, "Zeit"], [173.5, "durch"]]: printed(a[0], 20.8, a[1], 4.0, "form")
			note(110, 25.8, "22.7.", 6.4, Mark.LEAD, -2.0)
			typed(12, 45, "Код или адрес, который дал друг:")
		else:
			printed(12, 15, "РАДИОГРАММА", 9.4, "title")
			printed(12, 26, "Принята", 5.0, "book")
			printed(74, 26, "1944 г.", 5.0, "book")
			note(34, 25.4, "22 июля", 6.8, Mark.VIOLET, -1.0)
			printed(112, 13, "Кому", 5.0, "book")
			printed(112, 26, "Принял", 5.0, "book")
			self.sign(136, 25, 5, 28.0, Mark.VIOLET)
			put(Rules.new([["-", 32, 27.5, 40], ["-", 128, 14.5, 92], ["-", 132, 27.5, 88], ["=", 10, 33, 212], ["-", 106, 4, 28.5, "|"]]), 0, 0)
			printed(12, 45, "Код или адрес, который дал друг", 5.8, "book")
		line = Line.new(code, 206, 80, 10.5, k)
		line.hint = "XXXX-XXXX-XXXX"
		put(line, 13, 59)
		line.entered.connect(_join)
		paste = way(143, 45, "Вставить", "Ctrl V", func() -> void:
			line.paste(true)
			paste.release_focus()
			room._to(go), 22)
		go = RoomPages.big(self, 166, 77, "ВОЙТИ", _join, 9.5, -3.0)

	func rows() -> Array: return [[paste], [line], [go]]

	func _join() -> void:
		room._keep()
		go.lift()
		room.lobby.join(line.text)

	func show(s: Dictionary) -> void: go.use(not s.busy)


## A few words on a torn piece of paper: what is wrong in red, what helps against it in pencil.
class Scrap extends Paper:
	func _init(k: String, of: RoomPages, text: String, help: String, busy: bool) -> void:
		var l := RoomPages.by_hand(text, 6.9, 142.0 if help == "" else 164.0, k)
		var m := RoomPages.by_hand(help, 5.7, 164.0, k)
		var many := l.count("\n") + 1
		super(Vector2(80 if busy else 158 if help == "" else 180, 11.0 + many * 8.2 + (m.count("\n") + 1 if help != "" else 0) * 6.8 + (1.5 if help != "" else 0.0) + (10.0 if busy else 0.0)), "de_grey" if k == "de" else "ru_grey", k)
		room = of
		pitch = 3.3
		paper.ragged = 0.55
		paper.curl = 1.6
		dense(9.0)
		put(Squares.new(mm), 0, 0)
		note(8, 10.5, l, 6.9, Mark.LEAD, -0.6)
		if help != "": note(8, 12.0 + many * 8.2, m, 5.7, Mark.LEAD, -0.6)
		if busy: way(8, mm.y - 7.0, "Бросить", "Esc", room.lobby.leave, 19)


# ---- the room: who sits where

class CrewList extends Paper:
	const ROWS := 5
	const X := 49.0                     ## mm where the seats begin
	const WIDE := 39.6
	const STEP := 8.6
	const TOP := 32.0
	var side_ := 0
	var nation := ""
	var land: Pieces.Strike             ## whose tanks these are; the host strikes out what they are not
	var name_: Pieces.Typed             ## the same for whoever may not
	var who: Pieces.Typed
	var many: Pieces.Number
	var tanks: Array[Tank_] = []
	var seats: Array = []               ## of each line the five seats
	var empty: Array[Hand] = []         ## what is written across a line nobody can sit in
	var outs: Array[Mark.Stroke] = []
	var _free := false

	func _init(k: String, of: RoomPages, n: int, o: Dictionary) -> void:
		super(RoomPages.LIST, k)
		paper.folds = [["v", 0.5, 0.8 if k == "de" else -0.9]]
		paper.stains = [["water", 243.0, 60.0, 60.0, 1.9, 0.45]] if k == "de" else [["thumb", 241.0, 66.0, 24.0, 0.4, 0.7]]
		room = of
		side_ = n
		nation = o.nation
		pitch = PITCH
		dense(10.0)
		var id: String = o.tanks[0].id
		if k == "de":
			typed(9, 11, "S t e l l e n b e s e t z u n g", true, 4.25, 2.95)
			for y: float in [15.0, 24.4]: typed(8, y, "_".repeat(80))
		else:
			typed(9, 11, "СПИСОК ЭКИПАЖЕЙ", true, 4.25, 3.5)
			_ruled()
		typed(10, 21.8, "Танк:" if k == "de" else "Танк")
		for s in 5: typed(X + s * WIDE + 3.0, 21.8, say(RoomPages.post(id, s)) + (":" if k == "de" else ""))
		var x := 105.0 if k == "de" else 72.0
		land = strike(x, 11, Room.book().map(func(q: Dictionary) -> String: return say(q.name)), _own(), _other)
		name_ = typed(x, 11, say(o.name))
		who = typed(x + land.wants().x / Mark.U + 4.0, 11, "")
		typed(202, 11, "Танков:")
		many = number(226, 11, o.many, 1, o.most, func(v: int) -> void: if _free: room.lobby.set_many(side_, v), 18.0)
		for i in ROWS:
			var y := TOP + i * STEP
			var t := Tank_.new("", side, PITCH)
			t.used.connect(func() -> void: room.lobby.next_kind(t.index))
			tanks.append(put(t, 10, y) as Tank_)
			var line: Array[Seat] = []
			for s in 5:
				var q := Seat.new(k, WIDE - 0.6, STEP - 0.3)
				q.used.connect(func() -> void:
					if q.mine: room.lobby.stand()
					elif q.can: room.lobby.sit(t.index, s))
				line.append(put(q, X + s * WIDE, y) as Seat)
			seats.append(line)
			empty.append(pencil(X + 7.0, y, 5.6, 120.0))
			outs.append(draw(PackedVector2Array([Vector2(8.5, y - 0.7), Vector2(20, y - 1.5), Vector2(34, y - 1.2), Vector2(X - 1.0, y - 1.9)]), 1.3, Mark.BLUE))
			outs[-1].grown = 0.0

	func _own() -> int: return Room.book().find_custom(func(q: Dictionary) -> bool: return q.id == nation)

	## Another nation is left standing: the book is turned on until it is that one's. The two sides may have to change places for it.
	func _other(i: int) -> void:
		for n in posmod(i - Room.book().find_custom(func(q: Dictionary) -> bool: return q.id == room.lobby.state().sides[side_].nation), Room.book().size()): room.lobby.next_nation(side_)

	## Ruled with a pencil along something that was not quite straight.
	func _ruled() -> void:
		var x0 := 7.0
		var x1 := X + 5.0 * WIDE
		var y0 := 15.2
		var y1 := TOP + 4.0 * STEP + 3.4
		var c := Color(Mark.LEAD, 0.75)
		for y: float in [y0, 24.8] + range(ROWS).map(func(i: int) -> float: return TOP + i * STEP + 3.0): draw(PackedVector2Array([Vector2(x0 - 1.5, y), Vector2(130, y + 0.15), Vector2(x1 + 1.2, y - 0.2)]), 0.32, c, "lead")
		for i in 7:
			var x := x0 if i == 0 else X + (i - 1) * WIDE
			draw(PackedVector2Array([Vector2(x, y0 - 1.0), Vector2(x + 0.2, 45), Vector2(x - 0.1, y1 + 0.6)]), 0.32, c, "lead")

	func rows() -> Array:
		var out: Array = [[land, many]]
		for i in ROWS: out.append(([tanks[i]] as Array) + (seats[i] as Array))
		return out

	func show(s: Dictionary) -> void:
		var o: Dictionary = s.sides[side_]
		_free = s.set
		who.write("" if s.mode == "duel" else say("(наша сторона)" if side_ == 0 else "(противник)"))
		many.put(o.many)
		land.choose(_own())
		for m: Control in [many, land]: RoomPages.able(m, s.set)
		if land.visible != s.set or name_.visible == s.set:
			land.visible = s.set
			name_.visible = not s.set
			who.position.x = (land.position.x + land.wants().x + 4.0 * U if s.set else name_.position.x + name_.wants().x + PITCH * U)
			stir()
		for i in ROWS:
			var t: Dictionary = o.tanks[i] if i < o.tanks.size() else {}
			var off: bool = t.get("out", false)            # it stays away from the fight that is on
			var shut: bool = t.is_empty() or t.lost or off or not t.open
			tanks[i].index = t.get("index", -1)
			tanks[i].write("" if t.is_empty() else ("%d.) %s" if side == "de" else "%d. %s") % [i + 1, t.name])
			tanks[i].use(not t.is_empty() and s.set and t.kinds > 1)
			for k in 5:
				var p: Dictionary = {} if t.is_empty() else t.seats[k]
				(seats[i][k] as Seat).tell(RoomPages.post(t.get("id", "tiger"), k), p if not shut else {}, s.nick, s.phase == "room")
			empty[i].write("" if t.is_empty() else "подбит" if t.lost else "не вышел" if off else "ведут боты" if not t.open else "")
			var gone := 1.0 if t.get("lost", false) else 0.0
			if outs[i].grown != gone and not outs[i].has_meta("to") or outs[i].get_meta("to", gone) != gone:
				outs[i].set_meta("to", gone)
				outs[i].grow(gone, 0.0 if TablePages.still else 0.5)


## Which tank stands in the line; where the nation has several, a click takes the next.
class Tank_ extends Pieces.Typed:
	var index := -1
	var on := false
	var _red: Stroke

	func _init(what: String, mach: String, wide: float) -> void:
		super(what, mach, wide)
		alive()
		RoomPages.able(self, false)

	func use(yes: bool) -> void:
		if yes == on: return
		on = yes
		RoomPages.able(self, yes)

	func _warm(yes: bool) -> void:
		if _red: _red.queue_free()
		_red = null
		_strokes.clear()
		if yes and on: _red = stroke(sweep(Vector2(-8, rise + 14), Vector2(size.x + 8, rise + 9)), 9.0, RED, "crayon", 0.0)
		if _red: _red.grow()
		stir()

	func _gui_input(e: InputEvent) -> void:
		if not on or not RoomPages.pressed(e): return
		accept_event()
		used.emit()


## A place in a tank: whose name stands there. A free one can be taken, one's own is given up by a second click.
class Seat extends Mark:
	var who := ""
	var mine := false
	var set_ := false
	var can := false                    ## a click does something
	var rise := 0.0
	var _me := ""
	var _post := ""
	var _name: Hand
	var _empty: Mark                    ## what stands where nobody sits
	var _under: Stroke
	var _tick: Stroke
	var _out: Stroke
	var _here: Stroke                   ## red, while the pointer or the keys are on it

	func _init(k: String, wide: float, high: float) -> void:
		super()
		size = Vector2(wide, high) * U
		rise = high * U * 0.68
		if k == "de": _empty = Pieces.Typed.new("./.", k, PITCH)
		else:
			_empty = Hand.new(5.0, 30.0, Color(LEAD, 0.55), HANDS[k])
			(_empty as Hand).text = "свободно"
		_name = Hand.new(5.7, wide - 7.6, LEAD if k == "de" else VIOLET, HANDS[k])
		for m: Mark in [_empty, _name]:
			m.position = Vector2(70.0, rise - float(m.get("rise")))
			add_child(m)
		_empty.visible = false
		_tick = stroke(PackedVector2Array([Vector2(24, rise - 19), Vector2(34, rise - 4), Vector2(56, rise - 44)]), 7.0, LEAD, "lead", 0.0)
		_tick.show_behind_parent = false
		alive()
		RoomPages.able(self, false)

	func _ready() -> void: for m: Mark in [_empty, _name]: m.page = page

	func says() -> String: return "%s: %s" % [_post, "" if not visible else who + (", готов" if set_ else "") if who != "" else "свободно" if _empty.visible else ""]

	func tell(post_: String, p: Dictionary, me: String, rests: bool) -> void:
		_post = post_
		_me = me
		var now: String = p.get("who", "")
		var own: bool = p.get("mine", false)
		can = p.get("free", false) or own and rests
		if own != mine or now != who:
			mine = own
			who = now
			if _under: _under.queue_free()
			_under = null
			_strokes.erase(_under)
			if mine: _under = stroke(sweep(Vector2(58, rise + 15), Vector2(80 + _long(), rise + 9)), 10.0, RED, "crayon", 0.0)
			if _under: _under.grow()
			_cross(false)
		var yes: bool = p.get("ready", false) and who != ""
		if yes != set_:
			set_ = yes
			_tick.grow(1.0 if set_ else 0.0)
		RoomPages.able(self, can)
		_write()

	func _long() -> float:
		_name.write(who)
		return _name.long()

	func _write() -> void:
		var ghost := hot and can and who == ""
		_name.write(who if not ghost else _me if _me != "" else "ты")
		var pale := 0.45 if ghost else 1.0
		if _name.modulate.a != pale:
			_name.modulate.a = pale
			stir()
		var bare := who == "" and not ghost and (can or _post != "" and mouse_filter != MOUSE_FILTER_IGNORE)
		if _empty.visible != bare:
			_empty.visible = bare
			stir()

	## His own name is struck out while a click would give the seat up; not at once when he has just sat down.
	func _cross(on: bool) -> void:
		if _out == null and on:
			_out = stroke(sweep(Vector2(60, rise - 10), Vector2(80 + _long(), rise - 17), 0.03), 9.0, BLUE, "crayon", 0.0)
			_out.show_behind_parent = false
		if _out:
			_out.grow(1.0 if on else 0.0)
			if not on:
				_strokes.erase(_out)
				_out.queue_free()
				_out = null
				stir()

	func _warm(on: bool) -> void:
		if mine: _cross(on and can)
		if _here == null and on: _here = stroke(sweep(Vector2(24, rise + 17), Vector2(size.x - 30, rise + 11), 0.006), 10.0, RED, "crayon", 0.0)
		if _here: _here.grow(1.0 if on and can and not mine else 0.0)
		if on and can and page: page.heard.emit("pencil")
		_write()

	func _gui_input(e: InputEvent) -> void:
		if not can or not RoomPages.pressed(e): return
		accept_event()
		used.emit()


# ---- the room: who is there

class People extends Paper:
	const DOWN := 4
	var how_many: Pieces.Note
	var hint: Pieces.Note
	var men: Array[Man] = []
	var _ids: Array = []                ## whose line it is; it stays his as long as he is there

	func _init(k: String, of: RoomPages) -> void:
		super(Vector2(250, 52), "de_grey" if k == "de" else "ru_grey", k)
		paper.folds = [["v", 0.34, 0.7]]
		paper.ragged = 0.4
		room = of
		dense(9.0)
		put(Squares.new(mm), 0, 0)
		how_many = note(9, 10.5, "", 7.4, Mark.LEAD, -0.6)
		hint = note(92, 10.0, "", 5.6, Mark.LEAD, -0.4)
		for i in Link.MOST:
			var m := Man.new(k)
			m.used.connect(func() -> void: if room.lobby.has_method("kick"): room.lobby.call("kick", m.id))
			men.append(put(m, 6.0 + 60.5 * (i / DOWN), 20.0 + 8.0 * (i % DOWN)) as Man)
			_ids.append(0)

	func rows() -> Array: return range(DOWN).map(func(y: int) -> Array: return range(0, men.size(), DOWN).map(func(x: int) -> Man: return men[x + y]))

	func show(s: Dictionary) -> void:
		note_(how_many, "Здесь %s:" % RoomPages.people(s.people.size()))
		var by := {}
		for p: Dictionary in s.people: by[p.id] = p
		for i in men.size(): if not by.has(_ids[i]): _ids[i] = 0
		for id: int in by:
			var i := _ids.find(0)
			if not id in _ids and i >= 0: _ids[i] = id
		var may: bool = s.host and room.lobby.has_method("kick")
		note_(hint, "Лишнего вычеркни: щёлкни по имени, потом ещё раз" if may and by.size() > 1 else "")
		for i in men.size(): men[i].tell(by.get(_ids[i], {}), s.phase, may)


## One of them. The host can strike him out: the first click asks, only the second does it.
class Man extends Mark:
	const SURE := 400                   ## ms between the two, so that a double click is not both
	var id := 0
	var rise := 52.0
	var _state := ""
	var _may := false
	var _asked := 0                     ## when he was asked; 0: not
	var _cut: Stroke
	var _name: Hand
	var _what: Hand
	var _tick: Stroke
	var _under: Stroke

	func _init(k: String) -> void:
		super()
		size = Vector2(60, 7.8) * U
		_name = Hand.new(6.0, 33.0, LEAD, HANDS[k])
		_what = Hand.new(5.0, 18.5, Color(LEAD, 0.80), HANDS[k])
		for a: Array in [[_name, 64.0], [_what, 410.0]]:
			(a[0] as Hand).position = Vector2(a[1], rise - (a[0] as Hand).rise)
			add_child(a[0])
		_tick = stroke(PackedVector2Array([Vector2(16, rise - 20), Vector2(27, rise - 4), Vector2(50, rise - 47)]), 7.0, LEAD, "lead", 0.0)
		_under = stroke(PackedVector2Array(), 9.0, RED, "crayon", 0.0)
		_cut = stroke(PackedVector2Array(), 9.0, BLUE, "crayon", 0.0)
		_cut.show_behind_parent = false
		alive()
		RoomPages.able(self, false)

	func _ready() -> void: for m: Mark in [_name, _what]: m.page = page

	func says() -> String: return "%s, %s" % [_name.text, _what.text]

	func _write() -> void:
		var c := LEAD if _asked else Color(LEAD, 0.80)
		if _what.colour != c:
			_what.colour = c
			stir()
		_what.write("точно?" if _asked else "выгнать?" if hot and _may else _state)
		var to := 1.0 if _asked else 0.0
		if _cut.get_meta("to", 0.0) != to:
			_cut.set_meta("to", to)
			_cut.grow(to)

	## A click on the table takes the keys away for a moment and gives them back: only who has really gone is forgotten.
	func _forget() -> void:
		if hot: return
		_asked = 0
		_write()

	func _warm(on: bool) -> void:
		if not on and _asked:
			_forget.call_deferred()
			return
		if on and _may and page: page.heard.emit("pencil")
		_write()

	func _gui_input(e: InputEvent) -> void:
		if not _may or not RoomPages.pressed(e): return
		accept_event()
		if _asked == 0: _asked = Time.get_ticks_msec()
		elif Time.get_ticks_msec() - _asked >= SURE:
			_asked = 0
			used.emit()
		_write()

	func tell(p: Dictionary, phase: String, may: bool) -> void:
		if p.get("id", 0) != id: _asked = 0
		id = p.get("id", 0)
		_may = may and id != 0 and not p.get("me", false)
		if not _may: _asked = 0
		RoomPages.able(self, _may)
		var what := ""
		if not p.is_empty():
			what = "хозяин" if p.host else "готов" if p.ready else "без места" if not p.seated else "не готов"
			if phase != "room": what = "в комнате" if p.here else "в бою" if phase == "fight" else "загружает"
		if _name.text != p.get("name", ""):
			_name.write(p.get("name", ""))
			var end := 70.0 + _name.long()                    # both lines are as long as he is called
			_under.points = PackedVector2Array([Vector2(52, rise + 14), Vector2(end * 0.6, rise + 11), Vector2(end, rise + 8)])
			_cut.points = PackedVector2Array([Vector2(54, rise - 12), Vector2(end * 0.6, rise - 17), Vector2(end, rise - 15)])
			_under.queue_redraw()
			_cut.queue_redraw()
		_state = what
		_write()
		for a: Array in [[_tick, what in ["готов", "хозяин"]], [_under, p.get("me", false)]]:
			var to := 1.0 if a[1] else 0.0
			if (a[0] as Stroke).get_meta("to", 0.0) == to: continue
			(a[0] as Stroke).set_meta("to", to)
			(a[0] as Stroke).grow(to)


# ---- the room: what will be fought

class Order extends Paper:
	var host := false
	var who: Hand
	var mode: Pieces.Strike
	var bots: Pieces.Strike
	var spread: Pieces.Choice
	var lacks: Pieces.Note
	var go: Big
	var out: Pieces.Choice
	var _set := false

	func _init(k: String, of: RoomPages, host_: bool) -> void:
		super(Vector2(104, 118), "de_form" if k == "de" else "ru_form", k)
		paper.folds = [["h", 0.5, 0.7 if k == "de" else -0.7]]
		room = of
		host = host_
		pitch = PITCH
		var x := 8.0
		middle(12, "B e f e h l" if k == "de" else "Н А Р Я Д", true, 3.8)
		middle(19, "на бой вместе по сети")
		typed(x, 29.5, "Комната:")
		who = pencil(x + 27.0, 29.2, 6.4, 64.0)
		typed(x, 39.5, "Воюем:")
		mode = strike(x, 46.5, ["против ботов", "между собой"], 0, func(i: int) -> void: if _set: room.lobby.set_mode(Lobby.MODES[i]))
		typed(x, 56, "Танки без людей:")
		bots = strike(x, 63, ["ведут боты", "не выходят"], 0, func(i: int) -> void: if _set: room.lobby.set_bots(i == 0))
		spread = way(x, 73, "Рассадить всех", "по местам", func() -> void: room.lobby.distribute())
		lacks = note(x, 83, "", 5.7, Mark.LEAD, -1.0)
		go = RoomPages.big(self, 0, 98.5, "НАЧАТЬ БОЙ" if host else "ГОТОВ", _press, 7.6)
		go.position.x = mm.x * U - go.size.x - 70.0
		go.twice = not host
		out = way(x, 112, "Закрыть комнату" if host else "Выйти из комнаты", "для всех" if host else "", func() -> void: room.lobby.leave(), 30 if host else 27)

	func rows() -> Array: return [[mode], [bots], [spread], [go], [out]]

	func _press() -> void:
		if host:
			go.lift()
			room.lobby.start()
		else: room.lobby.ready(not room.lobby.state().me.ready)

	func show(s: Dictionary) -> void:
		_set = s.set
		who.write(s.owner)
		mode.choose(Lobby.MODES.find(s.mode))
		bots.choose(0 if s.bots else 1)
		for m: Control in [mode, bots, spread]: RoomPages.able(m, s.set)
		var rests: bool = s.phase == "room"
		for a: Array in [[spread, s.set], [go, rests]]: if (a[0] as Control).visible != a[1]:
			(a[0] as Control).visible = a[1]
			stir()
		var sits: bool = s.me.tank >= 0
		go.use(rests and (s.lacks == "" if host else sits))
		if not host: go.inked(s.me.ready)
		var why := "Сядь в танк: щёлкни свободное место. Пустые займёт экипаж"
		if s.phase == "loading": why = "Бой загружается"
		elif s.phase == "fight": why = "Бой уже идёт. Сядь на свободное место, и попадёшь прямо в него"
		elif host and sits: why = s.lacks
		elif sits: why = "Теперь бой начнёт хозяин" if s.me.ready else "Готов? Ставь печать"
		note_(lacks, RoomPages.by_hand(why, lacks.tall, 88.0, side))


# ---- the room: how the others get in

class Invitation extends Paper:
	var label: Pieces.Typed
	var code: Pieces.Typed
	var copy: Pieces.Choice
	var what: Pieces.Note
	var help: Pieces.Choice
	var home: Pieces.Typed
	var _way := {}

	func _init(k: String, of: RoomPages) -> void:
		super(Vector2(104, 80), "de_form" if k == "de" else "ru_radio", k)
		paper.folds = [["v", 0.5, 0.8]]
		room = of
		pitch = PITCH
		if k == "de":
			printed(8, 10, "Funkspruch", 7.4, "block")
			printed(70, 10, "Nr.", 4.4, "form")
		else:
			printed(8, 10, "РАДИОГРАММА", 6.6, "title")
			printed(70, 10, "№", 4.4, "book")
		note(78, 9.6, "1", 6.0, Mark.LEAD if k == "de" else Mark.VIOLET, -2.0)
		put(Rules.new([["#" if k == "de" else "=", 7, 13, 90], ["-", 77, 10.8, 20], ["." , 7, 51.5, 90]]), 0, 0)
		label = typed(8, 21, "")
		code = typed(8, 31, "", false, 4.25, 6.3)
		what = note(8, 23, "", 6.4, Mark.LEAD, -0.8)
		copy = way(8, 40, "Скопировать код", "Ctrl C", func() -> void:
			RoomPages.clip_set.call(_way.code)
			words_(copy, "Скопировать код", "готово"))
		help = way(8, 47.5, "Друг не может войти?", "F1", func() -> void: room.advise(_way))
		home = typed(8, 58.5, "", false, 5.2)

	func rows() -> Array: return [[copy], [help]]

	func show(s: Dictionary) -> void:
		var w: Dictionary = s.way
		if w.is_empty() or w == _way: return
		if w.code != _way.get("code", ""): words_(copy, "Скопировать код", "Ctrl C")
		_way = w
		var shut: bool = w.state == "shut"
		var has: bool = w.code != ""
		label.write("" if not has else say("Код, но роутер закрыт:" if shut else "Код для друзей:"))
		code.write(w.code)
		note_(what, "" if has else "Прошу роутер впустить\nдрузей из интернета…" if w.state == "asking" else "Через интернет\nпока не войти" if shut else "")
		for a: Array in [[copy, has], [help, shut or not w.get("tips", []).is_empty()]]:
			if (a[0] as Control).visible != a[1]: (a[0] as Control).visible = a[1]
			RoomPages.able(a[0], a[1])
		var at: Array = w.home.map(func(q: String) -> String: return "%s:%d" % [q, w.port])
		home.write(say("В одной сети код не нужен." + ("" if at.is_empty() else "\nАдрес: " + "\n       ".join(at.slice(0, 3)))))
		stir()


## What can be done when the router lets nobody in.
func advise(w: Dictionary) -> void:
	var k := table.desk.side
	var own: String = ", ".join(w.home) if not w.home.is_empty() else "его адрес в сети"
	var give := "этот код" if w.code != "" else "свой внешний адрес с портом, вот так: адрес:%d" % w.port
	var shut: bool = w.state == "shut"
	var tips: Array = w.get("tips", [])
	if tips.is_empty(): tips = ["В настройках роутера открой порт UDP %d на этот компьютер (%s) и дай друзьям %s." % [w.port, own, give],
		"Или соедини компьютеры общей виртуальной сетью и дай друзьям её адрес.",
		"Или пусть комнату создаст кто-нибудь другой."]
	var all: Array = [[w.why.trim_suffix(".") + ".", "", ""], ["Что делать:", "", ""]] if shut and w.why != "" else []
	for i in tips.size(): all.append([tips[i], "%d. " % (i + 1), "   "])
	var long := 0.0
	for a: Array in all: long += Bits.broken(Bits.typist(a[0], k), LETTERS, a[1], a[2]).size() * 5.0 + 3.2
	var p := Page.new(Vector2(24.0 + LETTERS * 3.1, 41.0 + long), "de_grey" if k == "de" else "ru_grey", k)
	p.paper.folds = [["h", 0.5, 0.7]]
	p.pitch = 3.1
	p.typed(12, 14, "Через интернет пока не войти" if shut else "Если друг не может войти", true)
	Bits.way(p, 12, Bits.paragraphs(p, 12, 25, LETTERS, all, 5.0, 3.2) + 6.0, "Понятно", "Esc", table._back, 20)
	table._over(p, Vector2(-52, clampf(8.0, p.mm.y * 0.5 - 98.0, 98.0 - p.mm.y * 0.5)), 1.4)
