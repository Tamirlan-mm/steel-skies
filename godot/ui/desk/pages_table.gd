class_name TablePages extends Control
## The commander's table as the game uses it: which papers lie there, what lies on top of them, and
## where one goes from each. The papers themselves are written in the other pages_*.gd.

signal went(what: String)                      ## "fight", "net", "hangar", "quit": lines of the first page; "leave": Esc while a fight is being made ready
signal go(chapter: String, side: String)       ## into the day of the campaign
signal home                                    ## all is put away here: back to where he came from

const FRAME := Vector2(100.0, 201.8)           ## mm of the table that is looked at for typing of 2.95 mm
const FADE := 0.28                             ## s from one table to the next
const HIGH := 4                                ## sheets under the cover of a folder, about
const SLIDE := 0.34                            ## s a sheet takes to come from the edge

static var still := false                      ## no sheet slides and no line grows, for pictures

var menu: Menu
var desk: Desk
var side := "de"
var scene := ""                                ## "front", "door", "room", "folders", "order", "report", "wait"; "": nothing lies there
var chapter := "malinava"
var from_hangar := false                       ## the campaign was asked for beside the tank: Esc goes back there
var main_: Sheet                               ## the sheet that has the keys here
var top: Sheet                                 ## what lies over all of it for the moment: a small form, a note
var row: Array[Sheet] = []                     ## sheets side by side, the arrows go from one to the next
var _data := {}
var _old: Desk
var _note: Sheet                               ## who is still being waited for
var _waited := ""                              ## and what is written on it
var _after := Callable()                       ## what is done when `top` is put away
var others: RoomPages                          ## the papers of those who play together


func setup(m: Menu) -> TablePages:
	menu = m
	return self


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	process_mode = Node.PROCESS_MODE_ALWAYS
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false


# ---- which table

## A new table comes under the old one, which then fades.
func _lay(d: Desk, what: String) -> void:
	if _old: _old.free()
	_old = desk
	if _old: _still(_old)
	desk = d
	scene = what
	side = d.side
	top = null
	visible = true
	d.back.connect(_back)
	add_child(d)
	move_child(d, 0)
	for i in 3: await get_tree().process_frame
	if _old and desk == d:
		var o := _old
		_old = null
		_fade(o)


func _still(d: Desk) -> void:
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	d.focus_mode = Control.FOCUS_NONE
	d.set_process_unhandled_key_input(false)
	if d.back.is_connected(_back): d.back.disconnect(_back)


func _fade(d: Desk) -> void:
	var t := d.create_tween()
	t.tween_property(d, "modulate:a", 0.0, FADE)
	t.tween_callback(func() -> void:
		d.tree_exited.connect(func() -> void: if desk and desk.is_inside_tree(): desk._cover(), CONNECT_DEFERRED)
		d.queue_free())


## Everything off the screen: the fight or the hangar has the picture again.
func put_away() -> void:
	scene = ""
	top = null
	main_ = null
	row = []
	if _old: _old.queue_free()
	_old = null
	if desk == null:
		visible = false
		return
	var d := desk
	desk = null
	_still(d)
	d._exit_tree()                  # what lies behind it is drawn again, while it fades
	var t := d.create_tween()
	t.tween_property(d, "modulate:a", 0.0, FADE)
	t.tween_callback(func() -> void:
		if desk == null: visible = false
		d.queue_free())


## The world behind the table is drawn too: before a fight begins it has to be seen once by the video card.
func let_through() -> void: get_viewport().disable_3d = false


# ---- the first page

func front() -> void:
	from_hangar = false
	var d := FrontPage.desk(menu.table_side(), _chosen)
	main_ = _page_of(d)
	row = []
	await _lay(d, "front")


func _page_of(d: Desk) -> Sheet:
	for s: Sheet in d.sheets: if s.page and s.page.name != "Chart": return s
	return null


func _chosen(what: String) -> void:
	if top: _off(true)
	match what:
		"campaign": folders()
		"fight": _over(FreePage.page(side, menu, func() -> void: went.emit("fight"), _back), Vector2(-28, 26), 2.2, func() -> void:
			if menu.table_side() != side: front())
		"settings": _over(SettingsPage.page(side, menu, "table", func(w: String) -> void: (_back if w == "go_on" else went.emit.bind(w)).call()), Vector2(0, 0), -0.4, Callable(), true, 20)
		_: went.emit(what)


# ---- something on top

## Lays a page over the rest; it comes in from the right lower edge. `close`: he bends over it.
func _over(p: Page, at: Vector2, turn: float, after := Callable(), close := false, high := 9) -> void:
	if top: _off(true)
	top = desk.put(p, at, turn, high)
	_after = after
	desk.keys(top)
	if close: desk.lean(top)
	_slide(top, Vector2(330, 160), 7.0)
	desk.heard.emit("paper")


func _slide(s: Sheet, by: Vector2, turn: float) -> void:
	var to := s.position
	var way := s.rotation_degrees.y
	var from := to + Vector3(by.x, 6.0, by.y) * Desk.MM
	var d := desk
	var step := func(k: float) -> void:
		s.position = from.lerp(to, k)
		s.rotation_degrees.y = way - turn * (1.0 - k)
		d.stir()
	if still: return
	step.call(0.0)
	var t := s.create_tween()
	t.tween_method(step, 0.0, 1.0, SLIDE).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


## Takes the top sheet away. `quiet`: something else follows at once.
func _off(quiet := false) -> void:
	var s := top
	top = null
	if desk.on == s: _straighten(desk)
	if s: desk.take_away(s)
	desk.keys(main_)
	if main_ and main_.page: for m: Control in main_.page.live(): if m is Pieces.Choice: (m as Pieces.Choice).pick(false)
	var then := _after
	_after = Callable()
	if then.is_valid() and not quiet: then.call()


## A few words by hand on a scrap of paper: something is not there yet, or went wrong.
func tell(text: String) -> void:
	var l := Bits.broken(text, 27)
	var p := Page.new(Vector2(122, 34.0 + l.size() * 8.6), "ru_grey" if side == "ru" else "de_grey", side)
	p.note(12, 16, "\n".join(l), 7.3, Mark.LEAD if side == "ru" else Mark.NAVY, -1.0)
	Bits.word(p, 12, p.mm.y - 8.0, "понятно", _back)
	_over(p, Vector2(-24, 30), 3.0)


# ---- with others

## The door to a room, or the room he is in.
func together(l: Lobby) -> void:
	if others == null: others = RoomPages.new().setup(self, l)
	from_hangar = false
	await others.open()


# ---- the campaign

func folders(beside_tank := from_hangar) -> void:
	from_hangar = beside_tank
	_data = Chapter.read(chapter)
	var d := Desk.new(menu.table_side())
	row = []
	for i in 2:
		var k: String = ["de", "ru"][i]
		var at := Vector2(-86.0 + 172.0 * i, -17.0 - 3.0 * i)
		var turn: float = [-1.7, 1.2][i]
		_filled(d, k, at, turn)
		var p := CampaignPages.folder(k, _data, menu.done, chapter)
		var s := d.put(p, at, turn, HIGH)
		var line := p.draw(PackedVector2Array([Vector2(40, 57.5), Vector2(75, 56.6), Vector2(112, 56.8)]), 1.9, Mark.RED)
		line.grow(0.0, 0.0)
		Bits.whole(p, k, _open.bind(k), _lift.bind(d, s, line))
		row.append(s)
	main_ = d.put(CampaignPages.slip(d.side, _data, _back, "в ангар" if from_hangar else "к столу"), Vector2(0, 98), -0.4, 1)
	d.set_down(Things.pencil(), Vector2(0, -20), 88.0, 1.0)
	d.keys(row[0] if d.side == "de" else row[1])
	await _lay(d, "folders")


## Papers that look out of a folder.
func _filled(d: Desk, k: String, at: Vector2, turn: float) -> void:
	for n in 2:
		var p := Page.new(Vector2(145, 192), {"tint": (Page.PAPERS[k].tint as Color).darkened(0.06 * n), "wear": "", "worn": 0.0, "holes": [], "ragged": 0.12, "curl": 0.2}, k)
		p.dense(1.0)
		d.put(p, at + Vector2(1.8 - n * 3.0, 3.4 - n * 1.6), turn + 0.9 - n * 1.5, n)


## A folder that is meant comes up a little from the table.
func _lift(on: bool, d: Desk, s: Sheet, line: Mark.Stroke) -> void:
	if on: d.keys(s)
	line.grow(1.0 if on else 0.0)
	var from := s.position.y
	var to := (HIGH * 1.1 + (7.0 if on else 0.0)) * Desk.MM
	var t := s.create_tween()
	t.tween_method(func(v: float) -> void:
		s.position.y = v
		d.stir(), from, to, 0.16).set_trans(Tween.TRANS_SINE)


func _open(k: String) -> void:
	menu.whose = k
	menu.save()
	order(k)


func order(k: String) -> void:
	_data = Chapter.read(chapter)
	var q: Dictionary = CampaignPages.papers(chapter, _data)[k]
	var d := Desk.new(k)
	row = []
	var large := 1.75 if k == "de" else 1.02
	var map := d.chart(Vector2(-62, -6) if k == "de" else Vector2(-78, -12), -2.0, 0, [], large)
	main_ = d.put(CampaignPages.order(k, _data, chapter, CampaignPages.earlier(_data, menu.done, chapter, k), func() -> void: go.emit(chapter, k), _back), Vector2(110, 0), 1.3, 2)
	d.put(CampaignPages.lacks(k, _data), Vector2(-124, 78), -2.2, 2)
	d.set_down(Things.pencil(), Vector2(26, -34), 96.0, 4.5)
	if map: Bits.whole(map.page, "карта", _bend.bind(d, map))
	d.keys(main_)
	_frame(d)
	await _lay(d, "order")
	if map and desk == d: CampaignPages.pencil(map.page, k, q.marks, 0.0 if still else 0.45)


## The table seen from a little nearer than Desk does by itself.
func _frame(d: Desk) -> void:
	var f := Sheet.new()
	f.mm = FRAME
	d.lean(f, 0.0, true)
	d.set_meta("frame", f)
	d.tree_exiting.connect(f.free)


## Down to the map and up again.
func _bend(d: Desk, s: Sheet) -> void:
	if d.on == s: _straighten(d)
	else:
		var close := 9.0 if side == "de" else 8.0
		d.lean(s, close)
		d.slide((s.mm.y * 1.05 - 1080.0 / close) * 0.5)


func _straighten(d: Desk) -> void:
	if d.has_meta("frame"): d.lean(d.get_meta("frame"))
	else: d.rest()
	d.keys(main_)


# ---- after the fight

func report(c: Chapter, b: Battle) -> void:
	_data = c.data
	var k := c.side
	var other := "ru" if k == "de" else "de"
	var d := Desk.new(k)
	main_ = d.put(ReportPages.report(c, b, func() -> void: go.emit(chapter, k), _open.bind(other), _back), Vector2(-82, 0), -1.1, 1)
	d.put(ReportPages.truth(k, _data), Vector2(82, 2), 1.4, 1)
	d.set_down(Things.pencil(), Vector2(0, -26), 86.0, 1.0)
	d.set_down(Things.round_(k), Vector2(176, 88), -28.0)
	row = []
	d.keys(main_)
	_frame(d)
	await _lay(d, "report")


# ---- while the land is fetched

## A closed folder with the name of the place on it. It is there when this comes back.
func wait(kind: String, text: String, lines: PackedStringArray, note: String) -> void:
	var k: String = Menu.SIDE[kind]
	var d := Desk.new(k)
	_filled(d, k, Vector2.ZERO, -1.0)
	var p := CampaignPages.cover(k, Vector2(150, 192), text, "22 июля 1944 года" if k == "de" else "22 июля 1944 года", lines, note)
	d.put(p, Vector2.ZERO, -1.0, HIGH)
	d.set_down(Things.pencil(), Vector2(98, -10), 80.0, 0.0)
	main_ = null
	row = []
	_note = null
	await _lay(d, "wait")
	for i in 2: await get_tree().process_frame


## Who is still being waited for, pencilled on a scrap that lies on the folder.
func waits(text: String) -> void:
	if scene != "wait" or desk == null or _note and _waited == text: return
	_waited = text
	if _note: desk.take_away(_note)
	_note = null
	if text == "": return
	var l := Bits.broken(text, 27)
	var p := Page.new(Vector2(122, 32.0 + l.size() * 8.6), "ru_grey" if side == "ru" else "de_grey", side)
	p.note(12, 16, "\n".join(l), 7.3, Mark.LEAD if side == "ru" else Mark.NAVY, -1.0)
	Bits.word(p, 12, p.mm.y - 9.0, "выйти из комнаты (Esc)", func() -> void: went.emit("leave"), 6.6)
	_note = desk.put(p, Vector2(66, 87), 2.5, HIGH + 6)


# ---- back, and from sheet to sheet

func _back() -> void:
	if scene == "": return
	if top: _off()
	elif scene == "wait": went.emit("leave")
	elif others and others.here(): others.back()
	elif desk.on and desk.on != desk.get_meta("frame", null): _straighten(desk)
	elif scene == "order": folders()
	elif scene == "front":                 # nowhere to go back to: the way out is shown
		var all := main_.page.live()
		all[-1].grab_focus()
	else: home.emit()


func _input(e: InputEvent) -> void:
	if not visible or desk == null or top or not e is InputEventKey or not e.is_pressed(): return
	if scene == "folders": _between(e)
	elif others and others.here() and others.input(e): get_viewport().set_input_as_handled()


## The arrows go from folder to folder, and down to the slip with the way back.
func _between(e: InputEvent) -> void:
	var i := row.find(desk._keys)
	var to: Sheet = null
	if e.is_action_pressed("ui_left") or e.is_action_pressed("ui_up"): to = row[maxi(0, i - 1)] if i >= 0 else row[1]
	elif e.is_action_pressed("ui_right") or e.is_action_pressed("ui_down") or e.is_action_pressed("ui_focus_next"): to = (row[i + 1] if i + 1 < row.size() else main_) if i >= 0 else main_
	else: return
	if i >= 0 and row[i].page.gui_get_focus_owner() == null: to = row[i]      # nothing is meant yet
	get_viewport().set_input_as_handled()
	for s: Sheet in row + ([main_] as Array[Sheet]): if s != to and s.page.gui_get_focus_owner(): s.page.gui_get_focus_owner().release_focus()
	desk.keys(to)
	to.page.first()
