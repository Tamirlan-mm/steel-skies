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
const WHERE := {"front": Vector2(0, 0), "folders": Vector2(1, 0), "order": Vector2(2, 0), "report": Vector2(3, 0), "door": Vector2(-1, 0), "room": Vector2(-2, 0), "wait": Vector2(0, 1), "archive": Vector2(0, -1), "shelf": Vector2(1, -1), "file": Vector2(2, -1), "part": Vector2(3, -1)}      ## where which papers lie on the long table
const HIGH := 12                               ## sheets under the cover of a folder that nobody sees
const SLIDE := 0.34                            ## s a sheet takes to come from the edge

static var still := false                      ## no sheet slides and no line grows, for pictures

var menu: Menu
var desk: Desk
var side := "de"
var scene := ""                                ## "front", "door", "room", "folders", "order", "report", "wait", "archive", "shelf", "file", "part"; "": nothing lies there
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
var _shelf_ := ""                               ## whose two folders of the archive lie here: "tanks", "days"
var _bits: Array[Sheet] = []                   ## the pieces out of a folder of the archive that lie here now
var _file_ := []                               ## the folder that is open: [whose, its key, its name]
var _parts := []                               ## what lies in it
var _part := 0                                 ## and which of those is open
var _from := 0                                 ## the first piece on the table, of all in it
var loupe: Loupe                               ## the piece he has in his hands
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
	_put_back()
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
	_put_back()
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
		"archive": archive()
		"settings": _settings()
		"tongue": menu.put("tongue", Tongue.EN if Tongue.to == Tongue.RU else Tongue.RU)
		_: went.emit(what)


# ---- something on top

## Lays a page over the rest; it comes in from the right lower edge.
func _over(p: Page, at: Vector2, turn: float, after := Callable()) -> void:
	if top: _off(true)
	top = desk.put(p, at, turn)
	tops = [top]
	for s: Sheet in row:                   # what was held up goes down under it
		if s.page and s.page.gui_get_focus_owner(): s.page.gui_get_focus_owner().release_focus()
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
	desk.forget()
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


## A folder that is meant comes up a little from the table: one at a time, and none while something lies over them.
func _lift(on: bool, d: Desk, s: Sheet, line: Mark.Stroke) -> void:
	if on:
		for q: Sheet in row: if q != s and q.page and q.page.gui_get_focus_owner(): q.page.gui_get_focus_owner().release_focus()
		if top == null: d.keys(s)
	line.grow(1.0 if on else 0.0)
	d.hoist(s, 6.0 if on and top == null else 0.0)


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


# ---- the archive

## First: tanks or the campaign.
func archive() -> void:
	var k := menu.table_side()
	await _two_folders("archive", k, [
		[k, ArchivePages.cover(k, "ТАНКИ", "фото, фильмы, чертежи", ["ТАНКИ НАШЕЙ ИГРЫ", "", "\"Тигр\"", "Т-34-85"], "Panzerkampfwagen", "1"), _shelf.bind("tanks")],
		[k, ArchivePages.cover(k, "КАМПАНИЯ", "карты, приказы, фото", ["МЕСТА И ДНИ", "", "Малиновка", "22 июля 1944 года"], "Lagekarten, Befehle", "2"), _shelf.bind("days")]],
		ArchivePages.slip(k, "Архив: из чего сделана игра.", "Что смотрим: танки или кампанию?", "Назад к столу", _back))


## Then whose: each folder is as its own army had it.
func _shelf(which: String) -> void:
	_shelf_ = which
	var tanks := which == "tanks"
	var all := []
	for k: String in ["de", "ru"]:
		var key: String = ("tiger" if k == "de" else "t34") if tanks else "malinava_" + k
		var n := ArchivePages.parts(key).size()
		var lines := ["ТЯЖЁЛЫЙ ТАНК" if k == "de" else "СРЕДНИЙ ТАНК", "", "Tiger 131, Ausf. E" if k == "de" else "№ 340, Кубинка"] if tanks else ["ГЕРМАНСКАЯ СТОРОНА" if k == "de" else "СОВЕТСКАЯ СТОРОНА", "", "22 июля 1944 года"]
		var what := ("\"ТИГР\"" if k == "de" else "Т-34-85") if tanks else "МАЛИНОВКА"
		all.append([k, ArchivePages.cover(k, what, "фото, фильмы, чертежи" if tanks else "карты, приказы, фото", lines, "Pz.Kpfw. VI" if tanks else "Lagekarten, Befehle", "34" if tanks else "17", "" if n > 0 else "ещё не разобрано"), _file.bind(k, key, what)])
	await _two_folders("shelf", menu.table_side(), all, ArchivePages.slip(menu.table_side(), "Архив: танки." if tanks else "Архив: кампания.", "Чью папку возьмёшь?", "Назад к папкам", _back))


## `all`: [whose, its cover, what happens when it is taken], twice.
func _two_folders(name_: String, whose: String, all: Array, slip_: Page) -> void:
	var d := Desk.new(whose)
	row = []
	for i in 2:
		var at := Vector2(-86.0 + 172.0 * i, -17.0 - 3.0 * i)
		var turn: float = [-1.7, 1.2][i]
		_filled(d, all[i][0], at, turn)
		var p: Page = all[i][1]
		var s := d.put(p, at, turn, HIGH)
		var line := p.draw(PackedVector2Array([Vector2(40, 57.0), Vector2(75, 56.2), Vector2(112, 56.5)]), 1.9, Mark.RED)
		line.grow(0.0, 0.0)
		Bits.whole(p, ["левая папка", "правая папка"][i], all[i][2], _lift.bind(d, s, line))
		row.append(s)
	main_ = d.put(slip_, Vector2(-14, 98), -0.4)
	d.set_down(Things.pencil(d.side), Vector2(0, -20), 93.0)
	d.keys(row[0] if d.side == "de" else row[1])
	await _lay(d, name_)


## An open folder: smaller ones lie in it, one for each matter.
func _file(k: String, key: String, title: String) -> void:
	_parts = ArchivePages.parts(key)
	if _parts.is_empty():
		tell("Эту папку ещё не разобрали." if ArchivePages.home() != "" else "Здесь пусто: рядом с игрой нет папки «Архив».")
		return
	_file_ = [k, key, title]
	var d := Desk.new(k)
	row = []
	_bits = []
	var rows := ceili(_parts.size() / float(ArchivePages.ROWS))
	for i in _parts.size():
		var j := i / ArchivePages.ROWS
		var many := mini(ArchivePages.ROWS, _parts.size() - j * ArchivePages.ROWS)
		var at := Vector2(((i % ArchivePages.ROWS) - (many - 1) * 0.5) * 102.0, -64.0 + j * 95.0 + [0.0, 1.6, -1.2, 0.8][i % 4])
		if rows == 1: at.y = -20.0
		var turn: float = [-1.1, 0.7, -0.5, 1.2, 0.8, -0.9, 1.1, -0.6][i % 8]
		var p := ArchivePages.part(k, i, _parts[i])
		var s := d.put(p, at, turn, 5)
		var line := p.draw(PackedVector2Array([Vector2(16, 86.4), Vector2(48, 85.7), Vector2(81, 86.1)]), 1.7, Mark.RED)
		line.grow(0.0, 0.0)
		Bits.whole(p, _parts[i].name, _inside.bind(i), _lift.bind(d, s, line))
		row.append(s)
	main_ = d.put(ArchivePages.slip(k, Tongue.say("В папке:") + " " + Tongue.say(title), "Что смотрим?", "Закрыть папку", _back), Vector2(0, 100), -0.4)
	d.keys(row[mini(_part, row.size() - 1)])
	await _lay(d, "file")


## One of those: the list of what is in it, and the things themselves beside it, six at a time.
func _inside(n: int, from := 0) -> void:
	var turned := scene == "part" and n == _part
	_part = n
	_from = from
	var k: String = _file_[0]
	var a: Dictionary = _parts[n]
	var d := Desk.new(k)
	row = []
	var under_ := Page.new(Vector2(146, 206), CampaignPages.CARD[k], k)
	under_.dense(2.0)
	d.put(under_, Vector2(-141, 2), -0.9)
	main_ = d.put(ArchivePages.contents(k, a, from, _take_up, _leaf, _back), Vector2(-140, 1), 0.6)
	_bits = []
	for i in mini(ArchivePages.PLACES.size(), (a.items as Array).size() - from):
		var p := ArchivePages.piece(k, from + i, a.items[from + i], _take_up.bind(from + i))
		_bits.append(d.put(p, ArchivePages.PLACES[i], ArchivePages.TURNS[i]))
	d.keys(main_)
	if turned: sound.play("page")
	await _lay(d, "part")


## The next six, or those before; after the last come the first.
func _leaf(by: int) -> void:
	var n := ArchivePages.PLACES.size()
	var leaves := ((_parts[_part].items as Array).size() - 1) / n + 1
	if scene == "part" and leaves > 1: _inside(_part, posmod(_from / n + by, leaves) * n)


## A piece comes into the hands: from there it is brought nearer, moved, and the next one taken.
func _take_up(i: int) -> void:
	if scene != "part" or loupe: return
	var s := _bits[i - _from]
	var at := Rect2(desk.on_screen(s, Vector2.ZERO), Vector2.ZERO)
	for c: Vector2 in [Vector2(s.mm.x, 0), s.mm, Vector2(0, s.mm.y)]: at = at.expand(desk.on_screen(s, c))
	loupe = Loupe.new().setup(side, _parts[_part].items, i, at)
	loupe.gone.connect(_put_back)
	loupe.turned.connect(func(_to: int) -> void: sound.play("page"))
	add_child(loupe)
	desk.heard.emit("paper")


## And lies on the table again, among those it belongs to.
func _put_back() -> void:
	if loupe == null: return
	var i := loupe.i
	loupe.queue_free()
	loupe = null
	var n := ArchivePages.PLACES.size()
	if scene == "part" and i / n * n != _from: _inside(_part, i / n * n)
	else: sound.play("page")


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
	elif desk.on and not (desk.has_meta("frame") and desk.on == desk.get_meta("frame")): _straighten(desk)
	elif scene == "order": folders()
	elif scene == "archive": front()
	elif scene == "shelf": archive()
	elif scene == "part": _file.callv(_file_)
	elif scene == "file": _shelf(_shelf_)
	elif scene == "front":                 # nowhere to go back to: the way out is shown
		var all := main_.page.live()
		all[-1].grab_focus()
	else: home.emit()


func _input(e: InputEvent) -> void:
	if loupe and visible:                  # what is in the hands has all the keys
		if e is InputEventKey or e is InputEventJoypadButton:
			loupe.key(e)
			get_viewport().set_input_as_handled()
		return
	if not visible or desk == null or top or not e is InputEventKey or not e.is_pressed(): return
	if scene in ["folders", "archive", "shelf", "file"]: _between(e)
	elif scene == "part" and (e as InputEventKey).physical_keycode in [KEY_PAGEDOWN, KEY_PAGEUP, KEY_RIGHT, KEY_LEFT]:
		get_viewport().set_input_as_handled()
		_leaf(1 if (e as InputEventKey).physical_keycode in [KEY_PAGEDOWN, KEY_RIGHT] else -1)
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
