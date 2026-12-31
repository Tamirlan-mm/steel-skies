class_name TablePages extends Control
## The commander's table as the game uses it: which papers lie there, what lies on top of them, and
## where one goes from each. The papers themselves are written in the other pages_*.gd.

signal went(what: String)                      ## "fight", "net", "hangar", "quit": lines of the first page; "leave": Esc while a fight is being made ready
signal go(chapter: String, side: String)       ## into the day of the campaign
signal home                                    ## all is put away here: back to where he came from

const FRAME := Vector2(362.0, 201.8)           ## mm of the table that is looked at for typing of 2.95 mm, on a screen of any shape
const FADE := 0.28                             ## s from one table to another that lies in the same place
const GLIDE := 0.46                            ## s along the table to the next papers
const APART := 60.0                            ## mm of bare wood between the two pictures
const WHERE := {"front": Vector2(0, 0), "folders": Vector2(1, 0), "order": Vector2(2, 0), "report": Vector2(3, 0), "door": Vector2(-1, 0), "room": Vector2(-2, 0), "wait": Vector2(0, 1)}      ## where which papers lie on the long table
const HIGH := 12                               ## sheets under the cover of a folder that nobody sees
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
var tops: Array[Sheet] = []                    ## and all the sheets of that, if they are two
var map: Sheet                                 ## the map of an order
var last := ""                                 ## what was chosen on the first page before
var row: Array[Sheet] = []                     ## sheets side by side, the arrows go from one to the next
var _data := {}
var _old: Desk
var _note: Sheet                               ## who is still being waited for
var _waited := ""                              ## and what is written on it
var _scrap: Sheet                              ## what lies on the map and says how to come nearer to it
var _after := Callable()                       ## what is done when `top` is put away
var sound := DeskSound.new()
var _ready_: Readiness                           ## how far the next fight has got
var _way: Tween                                ## along the table
var others: RoomPages                          ## the papers of those who play together


func setup(m: Menu) -> TablePages:
	menu = m
	m.translated.connect(_anew)
	return self


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	process_mode = Node.PROCESS_MODE_ALWAYS
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	add_child(sound)


# ---- which table

## A new table comes under the old one; then the eye goes over to it.
func _lay(d: Desk, what: String) -> void:
	var way := Vector2.ZERO
	if desk and WHERE.has(scene): way = WHERE[what] - WHERE[scene]
	way = Vector2(0, signf(way.y)) if way.y != 0.0 else Vector2(signf(way.x), 0)
	if _way: _way.kill()
	if _old: _old.queue_free()
	_old = desk
	if _old: _still(_old)
	desk = d
	scene = what
	side = d.side
	top = null
	tops = []
	visible = true
	d.back.connect(_back)
	d.heard.connect(sound.play)
	add_child(d)
	move_child(d, 0)
	for i in 3: await get_tree().process_frame
	if _old and desk == d:
		var o := _old
		_old = null
		if way == Vector2.ZERO or still: _fade(o)
		else: _glide(o, d, way)


func _still(d: Desk) -> void:
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	d.focus_mode = Control.FOCUS_NONE
	d.set_process_unhandled_key_input(false)
	if d.back.is_connected(_back): d.back.disconnect(_back)


## Along the table from one to the other: both eyes go the same way, and between them is only wood.
func _glide(o: Desk, d: Desk, way: Vector2) -> void:
	sound.play("glide")
	var far := (absf(way.dot(Vector2(o.seen().size.x, o.seen().size.y))) + APART)
	var from := o.pan
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/desk_glide.gdshader")
	m.set_shader_parameter("way", way)
	o.glass().material = m
	_old = o
	var step := func(k: float) -> void:
		var p := from.lerp(way * far, k)
		o.dip = 0.22 * sin(k * PI)
		d.dip = o.dip
		o.pan = p
		d.pan = p - way * far
		var edge := (far * 0.5 - p.dot(way)) / absf(way.dot(o.seen().size))
		m.set_shader_parameter("edge", edge)
		d.veil = Vector3(way.x, way.y, edge) if k < 1.0 else Vector3.ZERO
		o.look()
		d.look()
	step.call(0.0)
	_way = create_tween().set_ignore_time_scale()
	_way.tween_method(step, 0.0, 1.0, GLIDE).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	_way.tween_callback(func() -> void:
		_old = null
		o.tree_exited.connect(func() -> void: if desk and desk.is_inside_tree(): desk._cover(), CONNECT_DEFERRED)
		o.queue_free())


func _fade(d: Desk) -> void:
	var t := d.create_tween().set_ignore_time_scale()        # the clock of the fight may be stopped at that very moment
	t.tween_property(d, "modulate:a", 0.0, FADE)
	t.tween_callback(func() -> void:
		d.tree_exited.connect(func() -> void: if desk and desk.is_inside_tree(): desk._cover(), CONNECT_DEFERRED)
		d.queue_free())


## Everything off the screen: the fight or the hangar has the picture again.
func put_away() -> void:
	scene = ""
	top = null
	tops = []
	map = null
	main_ = null
	row = []
	if _way: _way.kill()
	if _old: _old.queue_free()
	_old = null
	if desk == null:
		visible = false
		return
	var d := desk
	desk = null
	d.veil = Vector3.ZERO
	d.pan = Vector2.ZERO
	d.dip = 0.0
	d.look()
	sound.play("page")
	_still(d)
	d._exit_tree()                  # what lies behind it is drawn again, while it fades
	var t := d.create_tween().set_ignore_time_scale()        # the clock of the fight may be stopped at that very moment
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
	if desk != d or main_ == null or main_.page.gui_get_focus_owner(): return
	for m: Control in main_.page.live(): if last in ["", FrontPage.NAMES[main_.page.live().find(m)]]:       # the crayon lies ready under a line
		m.grab_focus()
		return


## The other language: the first page again, and the settings if they lie on it.
func _anew() -> void:
	if scene != "front" or menu.board: return
	var set_ := tops.size() == 2
	var was := still
	still = true
	front()
	if set_: _settings()
	still = was


func _settings() -> void:
	var pieces := {}
	menu.pieces = pieces
	_two(SettingsPage.pages(side, menu, "table", func(w: String) -> void: (_back if w == "go_on" else _turn_over if w == "picture" else went.emit.bind(w)).call(), {}, pieces))
	if still and pieces.has("tongue"): (pieces.tongue as Control).grab_focus()


## The other pair of the settings: those of the picture, or back.
func _turn_over() -> void:
	menu.picture = not menu.picture
	_settings()


func _page_of(d: Desk) -> Sheet:
	for s: Sheet in d.sheets: if s.page and s.page.name != "Chart": return s
	return null


func _chosen(what: String) -> void:
	if top: _off(true)
	last = what
	match what:
		"campaign": folders()
		"fight": _over(FreePage.page(side, menu, func() -> void: went.emit("fight"), _back), Vector2(-24, -16), 2.2, func() -> void:
			if menu.table_side() != side: front())
		"settings": _settings()
		"tongue": menu.put("tongue", Tongue.EN if Tongue.to == Tongue.RU else Tongue.RU)
		_: went.emit(what)


# ---- something on top

## Lays a page over the rest; it comes in from the right lower edge.
func _over(p: Page, at: Vector2, turn: float, after := Callable()) -> void:
	if top: _off(true)
	top = desk.put(p, at, turn)
	tops = [top]
	desk.make_room(top)
	_after = after
	desk.keys(top)
	_slide(top, Vector2(330, 160), 7.0)
	desk.heard.emit("paper")


## The two sheets of the settings, seen from a little nearer.
func _two(all: Array[Page]) -> void:
	if top: _off(true)
	tops = SettingsPage.lay(desk, all)
	for s: Sheet in tops: desk.make_room(s)
	top = tops[0]
	_after = Callable()
	_frame(desk, still)
	for i in 2: _slide(tops[i], Vector2(330 + 60 * i, 160), 7.0)
	desk.heard.emit("paper")


func _slide(s: Sheet, by: Vector2, turn: float) -> void:
	if not still: desk.bring(s, by, turn, SLIDE)


## Takes the top sheet away. `quiet`: something else follows at once.
func _off(quiet := false) -> void:
	var all := tops
	if not quiet: menu.picture = false
	top = null
	tops = []
	if scene == "front" and desk.on:
		desk.remove_meta("frame")
		desk.rest(still)
	for s: Sheet in all: desk.take_away(s)
	if not all.is_empty():
		desk.give_back()
		if not quiet: desk.heard.emit("page")
	desk.keys(main_)
	if main_ and main_.page: for m: Control in main_.page.live(): if m is Pieces.Choice: (m as Pieces.Choice).pick(false)
	var then := _after
	_after = Callable()
	if then.is_valid() and not quiet: then.call()


## A few words by hand on a scrap of paper: something is not there yet, or went wrong.
func tell(text: String) -> void:
	var l := Bits.broken(text, 27)
	var p := Page.new(Vector2(122, 34.0 + l.size() * 8.6), "ru_grey" if side == "ru" else "de_grey", side)
	p.pitch = 3.3
	p.note(12, 16, "\n".join(l), 7.3, Mark.LEAD if side == "ru" else Mark.NAVY, -1.0)
	Bits.way(p, 12, p.mm.y - 8.0, "Понятно", "Esc", _back, 20)
	_over(p, Vector2(-24, -14), 3.0)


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
		var line := p.draw(PackedVector2Array([Vector2(40, 57.0), Vector2(75, 56.2), Vector2(112, 56.5)]), 1.9, Mark.RED)
		line.grow(0.0, 0.0)
		Bits.whole(p, k, _open.bind(k), _lift.bind(d, s, line))
		row.append(s)
	main_ = d.put(CampaignPages.slip(d.side, _data, _back, "в ангар" if from_hangar else "к столу"), Vector2(-14, 98), -0.4)
	d.set_down(Things.pencil(d.side), Vector2(0, -20), 93.0)
	d.keys(row[0] if d.side == "de" else row[1])
	await _lay(d, "folders")


## Papers that look out of a folder.
func _filled(d: Desk, k: String, at: Vector2, turn: float) -> void:
	for n in 2:
		var p := Page.new(Vector2(145, 192), {"tint": (Page.PAPERS[k].tint as Color).darkened(0.06 * n), "worn": 0.6, "holes": [], "ragged": 0.12, "curl": 0.2, "seed": n + 3}, k)
		p.dense(1.0)
		d.put(p, at + Vector2(1.8 - n * 3.0, 3.4 - n * 1.6), turn + 0.9 - n * 1.5)


## A folder that is meant comes up a little from the table.
func _lift(on: bool, d: Desk, s: Sheet, line: Mark.Stroke) -> void:
	if on: d.keys(s)
	line.grow(1.0 if on else 0.0)
	d.hoist(s, 6.0 if on else 0.0)


func _open(k: String) -> void:
	menu.choose_tank("tiger" if k == "de" else "t34")          # his papers, his tank: the first page and the hangar go by it too
	order(k)


func order(k: String) -> void:
	_data = Chapter.read(chapter)
	var q: Dictionary = CampaignPages.papers(chapter, _data)[k]
	var d := Desk.new(k)
	row = []
	var large := 1.75 if k == "de" else 1.02
	map = d.chart(Vector2(-62, -6) if k == "de" else Vector2(-78, -12), -2.0, 0, [], large)
	main_ = d.put(CampaignPages.order(k, _data, chapter, CampaignPages.earlier(_data, menu.done, chapter, k), func() -> void: go.emit(chapter, k), _back), Vector2(110, 0), 1.3)
	d.put(CampaignPages.lacks(k, _data), Vector2(-124, 78), -2.2)
	d.row = [d.put(Stars.slip(k, menu), Vector2(-25, -87), 1.6), main_]
	if map:
		d.set_down(Things.pencil(d.side), Vector2(-32, 66) if k == "de" else Vector2(-34, 72), -68.0 if k == "de" else 58.0)
		Bits.whole(map.page, "карта", _bend)
		_scrap = d.put(CampaignPages.handle(k, _bend), Vector2(-118, -52) if k == "de" else Vector2(-126, -56), -3.0)
	d.keys(main_)
	_frame(d)
	await _lay(d, "order")
	if map and desk == d: CampaignPages.pencil(map.page, k, q.marks, 0.0 if still else 0.45)


## The table seen from a little nearer than Desk does by itself.
func _frame(d: Desk, at_once := true) -> void:
	var f := Sheet.new()
	f.mm = FRAME
	d.lean(f, 0.0, at_once)
	d.set_meta("frame", f)
	d.tree_exiting.connect(f.free)


## Down to the map and up again. The second click of a double one does not call the eye back.
func _bend() -> void:
	if map == null: return
	if desk.on == map:
		if desk.gone() > 0.4: _straighten(desk)
		return
	var close := 9.0 if side == "de" else 8.0
	desk.lean(map, close, still, (map.mm.y * 1.05 - 1080.0 / close) * 0.5)
	_scrap_says("Назад к приказу", "Esc")


func _scrap_says(what: String, key: String) -> void:
	if _scrap and is_instance_valid(_scrap): for m: Control in _scrap.page.live(): (m as Pieces.Choice).change(what, key)


func _straighten(d: Desk) -> void:
	if d.has_meta("frame"): d.lean(d.get_meta("frame"), 0.0, still)
	else: d.rest()
	d.keys(main_)
	_scrap_says(CampaignPages.CLOSER, "M")


# ---- after the fight

func report(c: Chapter, b: Battle) -> void:
	_data = c.data
	var k := c.side
	var other := "ru" if k == "de" else "de"
	var d := Desk.new(k)
	main_ = d.put(ReportPages.report(c, b, func() -> void: go.emit(chapter, k), _open.bind(other), _back), Vector2(-82, 0), -1.1)
	d.put(ReportPages.truth(c, b), Vector2(82, 0), 1.4)
	d.set_down(Things.round_(k), Vector2(-178, 62), -68.0)
	row = []
	d.keys(main_)
	_frame(d)
	await _lay(d, "report")


# ---- while the land is fetched

## A closed folder with the name of the place on it. It is there when this comes back.
func wait(kind: String, text: String, lines: PackedStringArray, note: String) -> void:
	from_hangar = false              # whatever comes now, it is not the campaign asked for beside a tank
	var k: String = Menu.SIDE[kind]
	var d := Desk.new(k)
	var at := Vector2(-46, 2)
	d.chart(Vector2(108, -18), 5.0, 0, [], 1.45 if k == "de" else 0.95)
	d.lay(load(Sheet.TEX + "photo_%s.webp" % k), Vector2(130, 90), Vector2(-168, 66), -9.0)
	_filled(d, k, at, -1.0)
	var p := CampaignPages.cover(k, Vector2(150, 192), text, "22 июля 1944 года", lines, note)
	d.put(p, at, -1.0, HIGH)
	d.set_down(Things.pencil(k), Vector2(168, 84), 68.0)
	_ready_ = Readiness.page(k)
	d.put(_ready_, Vector2(94, 12), 1.6, HIGH + 2)
	main_ = null
	row = []
	_note = null
	await _lay(d, "wait")
	for i in 2: await get_tree().process_frame


## How far it has got: 0..1, and which line of the sheet is being done.
func got(share: float, line: int) -> void: if is_instance_valid(_ready_): _ready_.got(share, line)


## Who is still being waited for, pencilled on a scrap that lies on the folder.
func waits(text: String) -> void:
	if scene != "wait" or desk == null or _note and _waited == text: return
	_waited = text
	if _note:
		desk.take_away(_note)
		desk.give_back()
	_note = null
	if text == "": return
	var l := Bits.broken(text, 27)
	var p := Page.new(Vector2(122, 32.0 + l.size() * 8.6), "ru_grey" if side == "ru" else "de_grey", side)
	p.pitch = 3.3
	p.note(12, 16, "\n".join(l), 7.3, Mark.LEAD if side == "ru" else Mark.NAVY, -1.0)
	Bits.way(p, 12, p.mm.y - 9.0, "Выйти из комнаты", "Esc", func() -> void: went.emit("leave"), 30)
	_note = desk.put(p, Vector2(82, 87), 2.5, HIGH + 9)
	desk.make_room(_note)


# ---- back, and from sheet to sheet

func _back() -> void:
	if scene == "": return
	if top and menu.picture: _turn_over()
	elif top: _off()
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
	elif scene == "order" and (e as InputEventKey).physical_keycode == KEY_M and not e.is_echo():
		get_viewport().set_input_as_handled()
		_bend()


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
