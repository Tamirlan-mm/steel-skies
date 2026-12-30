class_name StowBoard extends HallSheet
## The form on which he fills the racks himself: a line for every rack, a column for every kind of round,
## the numbers in pencil. Beside them the rack he has come to is drawn, a ring for each place in it. The
## tank beside the page shows the same at once.

const MM := Vector2(178, 224)
const STEP := 31.0
## The plan of the tank the rings are taken from: place of each bin on it, what stands over it, how many beside each
## other, and whether its first column (the one nearest to the men) is the right one
const PLACE := {
	"tiger": {
		"k": [0, 26, "у мехвода", 2, false], "lf": [0, 176, "передняя левая", 4, true], "gf": [186, 176, "ящик", 1, false], "lr": [0, 348, "задняя левая", 4, true], "gr": [186, 348, "ящик", 1, false],
		"floor": [310, 238, "под полом", 3, false],
		"bf": [494, 176, "ящик", 1, false], "rf": [590, 176, "передняя правая", 4, false], "br": [494, 348, "ящик", 1, false], "rr": [590, 348, "задняя правая", 4, false],
	},
	"t34": {
		"f1": [0, 26, "пол, первый", 2, false], "f2": [140, 26, "второй", 2, false], "f3": [280, 26, "третий", 2, false], "f4": [140, 166, "четвёртый", 2, false], "f5": [280, 166, "пятый", 2, false],
		"bow": [470, 26, "у пулемётчика", 2, false], "side": [470, 140, "у правого борта", 3, false],
		"back_l": [0, 236, "у перегородки", 1, false], "back_r": [470, 236, "у перегородки", 2, false],
		"bustle": [140, 348, "ниша башни", 4, false], "wall": [350, 348, "стенка башни", 1, false],
	},
}
## The lines of the form: a heading, or a bin and its name there
const ROWS := {
	"tiger": ["Над гусеницами, входят любые", ["rf", "справа впереди"], ["rr", "справа сзади"], ["lf", "слева впереди"], ["lr", "слева сзади"],
		"В ящиках и коробах, осколочный не входит", ["bf", "ящик справа впереди"], ["br", "ящик справа сзади"], ["gf", "ящик слева впереди"], ["gr", "ящик слева сзади"], ["k", "короб у мехвода"], ["floor", "короб под полом"]],
	"t34": ["В башне, под рукой", ["bustle", "ниша башни"], ["wall", "правая стенка"],
		"В корпусе", ["bow", "у пулемётчика"], ["back_r", "у перегородки справа"], ["back_l", "у перегородки слева"], ["side", "у правого борта"],
		"На полу, под ногами", ["f1", "первый ящик"], ["f2", "второй ящик"], ["f3", "третий ящик"], ["f4", "четвёртый ящик"], ["f5", "пятый ящик"]],
}
const PRINTED := {"AP": ["Pzgr. 39", "бронебойный"], "HE": ["Sprgr.", "осколочный"], "APCR": ["Pzgr. 40", "подкалиб."], "APHE": ["", "каморный"]}
const X := [7.0, 86.0, 99.0, 123.0, 147.0, 171.0]        ## edges of the columns, mm
const HEAD := 33.0                                       ## where the form begins
const ROWS_HIGH := {"tiger": 7.4, "t34": 6.35}            ## 12 lines or 14 have to go on

var desk: HangarUi
var plan := {}              ## bin -> what lies in each place, and "gun"
var brush := "AP"
var _usual := {}
var _kinds: Array = []
var _cells: Array[Stowage.Cell] = []
var _field: HallRounds.Sketch
var _word: Pieces.Note
var _gun: HallMarks.Line
var _brushes := {}          ## kind -> the line at the head of its column; "": what takes rounds out
var _rows := {}             ## bin -> its line
var _tallies := {}          ## bin -> kind -> its number
var _sums := {}             ## kind -> the number at the foot; "": all of them
var _drawing := 0           ## 1 he puts rounds in, -1 he takes them out, while the button is down
var _over := -1             ## the place under the pointer
var _bin := ""              ## and the bin
var _dirty := false
var _line_h := 7.4


func setup(d: HangarUi) -> StowBoard:
	desk = d
	size = MM * close
	mouse_exited.connect(func() -> void:
		_over = -1
		_drawing = 0
		if _field: _field.stir())
	return self


## Take up what lies in the tank on the stand.
func fill() -> void:
	var t := desk.hangar.tank
	var id := desk.hangar.kind
	_kinds = Spec.rounds(id)
	var full := {}
	for k: String in _kinds: full[k] = int(t.spec.shells[k].count)
	var usual: Stowage = StowageT34.new(full, "") if id == "t34" else Stowage.new(full, "")
	_usual = usual.laid()
	_usual["gun"] = "AP"
	var own: Dictionary = desk.hangar.racks.get(id, {})
	if not own.is_empty(): usual.lay(own)
	plan = usual.laid()
	plan["gun"] = own.get("gun", "AP")
	_cells = usual.cells
	_over = -1
	_dirty = false
	_bin = "bustle" if id == "t34" else "rf"
	_write(id)
	_take("AP")
	_go_to(_bin)
	_tell()


# ---- the form

func _write(id: String) -> void:
	var de := id == "tiger"
	_line_h = ROWS_HIGH[id]
	var p := Page.new(MM, "de_form" if de else "ru_form")
	p.pitch = PITCH
	lay(p)
	rotation_degrees = -0.5 if de else 0.4
	_brushes = {}
	_rows = {}
	_tallies = {}
	_sums = {}
	if de:
		p.printed(X[0], 12.5, "Munitionsunterbringung im Pz.Kpfwg. VI", 7.2, "title", MM.x - X[0] * 2.0, HORIZONTAL_ALIGNMENT_CENTER)
		p.middle(20.0, "Где лежат снаряды. Впиши карандашом, сколько.", false, PITCH)
	else:
		p.printed(X[0], 12.5, "ВЕДОМОСТЬ БОЕКОМПЛЕКТА", 8.4, "title", MM.x - X[0] * 2.0, HORIZONTAL_ALIGNMENT_CENTER)
		p.middle(20.0, "танк Т-34-85, № 340. Впиши карандашом, сколько.", false, PITCH)
	p.middle(26.6, "Левая кнопка кладёт, правая убирает, колесо тоже.", false, PITCH)
	var list: Array = ROWS[id]
	var downs := PackedFloat32Array([14.0])
	for q: Variant in list: downs.append(_line_h)
	downs.append(_line_h + 1.6)
	var across := PackedFloat32Array()
	for i in 5: across.append(X[i + 1] - X[i])
	p.table(X[0], HEAD, across, downs, "=" + ".".repeat(list.size() - 1) + "=", true)
	p.printed(X[0] + 3.0, HEAD + 6.4, "Укладка", 5.2, "form")
	p.printed(X[1] + 1.5, HEAD + 6.4, "Мест", 5.2, "form", 11.0, HORIZONTAL_ALIGNMENT_CENTER)
	for i in 3:
		var k: String = _kinds[i]
		var wide: float = X[i + 3] - X[i + 2]
		var b := Head.new("ZXV"[i], PRINTED[k][0] if de else "", PRINTED[k][1], wide)
		b.used.connect(func() -> void: _take(k))
		_brushes[k] = p.put(b, X[i + 2], HEAD + 0.8)
	var y := HEAD + 14.0
	var n := 0
	for q: Variant in list:
		if q is String: p.printed(X[0] + 3.0, y + 5.2, q, 5.1, "block")
		else:
			n += 1
			_row(q[0], "%d%s %s" % [n, ".)" if de else ".", q[1]], y)
		y += _line_h
	p.printed(X[0] + 3.0, y + 6.0, "Всего", 5.2, "block")
	for i in 4:
		var k: String = "" if i == 0 else _kinds[i - 1]
		var t := HallRounds.Tally.new(Vector2(X[i + 2] - X[i + 1], _line_h + 1.0), false)
		t.mouse_filter = Control.MOUSE_FILTER_IGNORE
		t.focus_mode = Control.FOCUS_NONE
		_sums[k] = p.put(t, X[i + 1], y + 0.3)
	y += _line_h + 1.6
	# below it the rack itself and what else there is to say
	_field = HallRounds.Sketch.new(self, Vector2(74, 52))
	p.put(_field, X[0], y + 3.0)
	_word = p.note(X[1] + 1.0, y + 9.0, "", 5.7, Mark.LEAD, 0.0)
	var none := HallMarks.Line.new("Стирать", "Del", 26, p.side, PITCH, 7.2, "." if de else ". ")
	none.used.connect(func() -> void: _take(""))
	_brushes[""] = p.put(none, X[1] + 1.0, y + 40.0)
	_gun = HallMarks.Line.new("В стволе", "", 26, p.side, PITCH, 7.2, "." if de else ". ")
	_gun.used.connect(_next_gun)
	p.put(_gun, X[1] + 1.0, y + 48.5)
	y = MM.y - 5.6
	p.typed(X[0] + 2.0, y - 14.2, "Щелчок по названию открывает укладку, второй её\nзаполняет. Стрелки: какая укладка и сколько в ней.", false, LINE)
	for q: Array in [["Как обычно", X[0] + 2.0, func() -> void: _all(_usual)], ["Выложить всё", 68.0, func() -> void: _all({"gun": plan.gun})], ["Готово (B)", 135.0, func() -> void: desk.stow(false)]]:
		var l := HallMarks.Line.new(q[0], "", (q[0] as String).length(), p.side, PITCH, 8.0, "")
		l.used.connect(q[2])
		p.put(l, q[1], y)


func _row(b: String, name_: String, y: float) -> void:
	var l := HallMarks.Line.new(name_, "", name_.length(), page.side, PITCH, _line_h - 0.4, "")
	l.used.connect(_named.bind(b, false))
	l.other.connect(_named.bind(b, true))
	l.rolled.connect(func(way: int) -> void:
		_come(b)
		turn(b, brush, way))
	_rows[b] = page.put(l, X[0] + 3.0, y + 5.0)
	page.typed(X[1] + 4.0, y + 5.0, "%2d" % (plan[b] as Array).size())
	_tallies[b] = {}
	for i in 3:
		var k: String = _kinds[i]
		var t := HallRounds.Tally.new(Vector2(X[i + 3] - X[i + 2], _line_h), not _fits(b, k))
		t.turned.connect(func(way: int) -> void:
			_come(b)
			_take(k)
			turn(b, k, way))
		_tallies[b][k] = page.put(t, X[i + 2], y)


## The head of a column: the kind of round and its key. The red one is what he puts in now.
class Head extends Mark:
	const TALL := 5.1
	var key_ := ""
	var text := "":
		set(v): text = Tongue.say(v)
	var army := ""                  ## what the army itself calls it
	var on := false
	var _line_: Stroke
	var _ring: Stroke

	func _init(k: String, own: String, what: String, wide: float) -> void:
		super()
		key_ = k
		text = what
		army = own
		size = Vector2(wide, 13.0) * U
		material = paint("print")
		alive()

	func says() -> String: return text + ", " + key_

	func ink() -> Rect2: return Rect2(12, 8, size.x - 24, 98)

	func _under(w: float, c: Color, kind: String) -> Stroke: return stroke(sweep(Vector2(14, 115), Vector2(size.x - 10, 111), 0.02), w, c, kind, 0.0)

	func _warm(yes: bool) -> void:
		if _line_ == null: _line_ = _under(7.0, LEAD, "lead")
		_line_.grow(1.0 if yes and not on else 0.0)

	func pick(yes := true) -> void:
		if yes == on: return
		on = yes
		if _ring: _ring.leave()
		_ring = null
		if yes:
			_ring = ring(Rect2(18, 12, size.x - 36, 92), 9.0)
			_ring.grow(1.0, ROUND)
			if page: page.heard.emit("ring")
		if _line_ and yes: _line_.grow(0.0)

	func _gui_input(e: InputEvent) -> void:
		if not (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT): return
		accept_event()
		used.emit()

	func _draw() -> void:
		var f := font("form")
		var px := int(TALL * U)
		var w := f.get_string_size(army, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x + (18.0 if army != "" else 0.0)
		var h := font("block").get_string_size(key_, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
		var x := (size.x - w - h) * 0.5
		draw_string(font("block"), Vector2(x, 44), key_, HORIZONTAL_ALIGNMENT_LEFT, -1, px, RED)
		draw_string(f, Vector2(x + h + 18.0, 44), army, HORIZONTAL_ALIGNMENT_LEFT, -1, px, PRINT)
		var all := f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
		draw_string(f, Vector2(0, 98), text, HORIZONTAL_ALIGNMENT_CENTER, size.x, int(px * minf(1.0, (size.x - 22.0) / all)), PRINT)


# ---- what he does

func _take(k: String) -> void:
	brush = k
	for b: String in _brushes: _brushes[b].pick(b == k)
	_hold()
	if _field: _field.stir()


## The rack he has come to: it is opened in the tank, drawn on the page, and the keys write into its line.
func _go_to(b: String) -> void:
	_bin = b
	desk.hangar.show_bin(b)
	for q: String in _rows: _rows[q].pick(q == b)
	var spots: Array[Vector2] = []
	for c: Stowage.Cell in _cells: if c.bin == b: spots.append(spot(c))
	_field.fit(spots)
	_hold()
	_tell()


func _come(b: String) -> void: if b != _bin: _go_to(b)


## A click on the name of a rack: the first one opens it, and only the next one fills or empties it.
func _named(b: String, empty: bool) -> void:
	if b != _bin: _go_to(b)
	else: _whole(b, "" if empty else brush)


func _hold() -> void:
	for b: String in _tallies: for k: String in _tallies[b]: (_tallies[b][k] as HallRounds.Tally).hold(b == _bin and k == brush)


## Z X V as in the fight, Delete for an empty place; the arrows go from rack to rack and write one more or one less.
func key(e: InputEventKey) -> bool:
	var i := [KEY_Z, KEY_X, KEY_V, KEY_DELETE].find(e.physical_keycode)
	if i >= 0:
		_take("" if i == 3 else str(_kinds[i]))
		return true
	var at_ := _rows.keys().find(_bin)
	match e.keycode:
		KEY_UP, KEY_DOWN: _go_to(_rows.keys()[posmod(at_ + (1 if e.keycode == KEY_DOWN else -1), _rows.size())])
		KEY_RIGHT: turn(_bin, brush, 1)
		KEY_LEFT: turn(_bin, brush, -1)
		_: return false
	return true


## One round of a kind more in a rack, or one less. In a full rack it takes the place of one of the others.
func turn(b: String, kind: String, way: int) -> void:
	var best := -1
	var other := ""
	if way > 0 and kind != "" and not (plan[b] as Array).has(""):
		for k: String in _kinds: if k != kind and (plan[b] as Array).count(k) > (plan[b] as Array).count(other): other = k
	for i in _cells.size():
		var c := _cells[i]
		if c.bin != b: continue
		var there: String = plan[b][_index(i)]
		if way > 0:
			if there == other and there != kind and (best < 0 or (c.row > _cells[best].row if other != "" else c.row < _cells[best].row)): best = i
		elif there != "" and (there == kind or kind == "") and (best < 0 or c.row > _cells[best].row): best = i
	if best >= 0 and (way < 0 or kind != ""): _set_at(best, kind if way > 0 else "")
	done()


## The same in every place of a rack.
func _whole(b: String, kind: String) -> void:
	if not _fits(b, kind): return
	plan[b].fill(kind)
	_put_in()
	done()


func total(k: String) -> int:
	var n := 0
	for b: String in plan: if b != "gun": n += (plan[b] as Array).count(k)
	return n


## Which round is in the gun, or the first there is of another kind.
func _in_gun() -> String:
	if total(plan.gun) > 0: return plan.gun
	for k: String in _kinds: if total(k) > 0: return k
	return ""


func _tell() -> void:
	if page == null or plan.is_empty(): return
	var all := 0
	for k: String in _kinds:
		var was := 0
		for b: String in _tallies:
			var u: int = (_usual[b] as Array).count(k)
			was += u
			_tallies[b][k].put((plan[b] as Array).count(k), u)
		_sums[k].put(total(k), was)
		all += total(k)
	_sums[""].put(all, all)
	var in_ := _in_gun()
	_gun.change("В стволе", HangarUi.short(in_).to_lower() if in_ != "" else "пусто")
	_word.write(_about() if all > 0 else "Танк пуст:\nстрелять будет нечем.")
	_field.stir()


func _about() -> String:
	var t := desk.hangar.tank
	var full: int = plan[_bin].size() - (plan[_bin] as Array).count("")
	var s: String = str(t.loader.racks.titles()[_bin])
	var out := PackedStringArray(["%s%s:" % [s.left(1).to_upper(), s.substr(1)], "занято %d из %d." % [full, plan[_bin].size()]])
	if _over >= 0:
		var more: float = t.loader.extra(_cells[_over]) if desk.hangar.kind == "tiger" else t.loader.deep(_cells[_over])
		out.append("Этот под рукой." if more < 0.6 else "Отсюда дольше на %d с." % roundi(maxf(1.0, more)))
	if not _fits(_bin, brush): out.append("Осколочный длиной 93 см\nсюда не входит.")
	elif plan.gun != "" and _bin == _gun_from(): out.append("Пунктиром тот, что в стволе.")
	return "\n".join(out)


## The rack the round in the gun has come from.
func _gun_from() -> String:
	var now: Array[Stowage.Cell] = desk.hangar.tank.loader.racks.cells
	for i in _cells.size(): if now[i].kind == "" and plan[_cells[i].bin][_index(i)] != "": return _cells[i].bin
	return ""


func _next_gun() -> void:
	var i := _kinds.find(plan.gun)
	for n in _kinds.size():
		var k: String = _kinds[(i + 1 + n) % _kinds.size()]
		if total(k) > 0:
			plan.gun = k
			break
	_put_in()
	done()


func _all(what: Dictionary) -> void:
	var s: Stowage = desk.hangar.tank.loader.racks
	var fresh := {"gun": what.gun}
	for c: Stowage.Cell in s.cells:
		if not fresh.has(c.bin): fresh[c.bin] = []
		fresh[c.bin].append(what[c.bin][fresh[c.bin].size()] if what.has(c.bin) else "")
	plan = fresh
	_put_in()
	done()


## Into the tank on the stand, so that it is seen there.
func _put_in() -> void:
	_dirty = true
	desk.hangar.tank.stow(plan)
	_tell()


## Remember it, when the button is up again.
func done() -> void:
	if not _dirty: return
	_dirty = false
	desk.stowed.emit(desk.hangar.kind, {} if plan == _usual else plan.duplicate(true))


func _index(i: int) -> int:
	var n := 0
	for j in i: if _cells[j].bin == _cells[i].bin: n += 1
	return n


## Where a place stands on the plan.
func spot(c: Stowage.Cell) -> Vector2:
	var p: Array = PLACE[desk.hangar.kind][c.bin]
	var rows := 1
	for o: Stowage.Cell in _cells: if o.bin == c.bin: rows = maxi(rows, o.row + 1)
	var x: float = (int(p[3]) - 1 - c.col) if p[4] else c.col
	if c.bin == "side" and c.row == 1: x += 0.5
	return Vector2(p[0], p[1]) + Vector2(STEP * (x + 0.5), 26 + STEP * (rows - c.row - 0.5))


func at(p: Vector2) -> int:
	for i in _cells.size(): if spot(_cells[i]).distance_to(p) < STEP * 0.52: return i
	return -1


func _title_at(p: Vector2) -> String:
	for b: String in PLACE[desk.hangar.kind]:
		var q: Array = PLACE[desk.hangar.kind][b]
		if Rect2(q[0] - 4, q[1] - 2, STEP * maxi(3, q[3]) + 8, 26).has_point(p): return b
	return ""


## The mouse over the drawn rack, in units of the plan.
func _on_field(e: InputEvent) -> void:
	if e is InputEventMouseMotion:
		var i := at(e.position)
		var b: String = _cells[i].bin if i >= 0 else _title_at(e.position)
		if i == _over and (b == _bin or b == ""): return
		_over = i
		if b != "" and b != _bin: _go_to(b)
		if _drawing != 0 and i >= 0: _set_at(i, brush if _drawing > 0 else "")
		_tell()
	elif e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
		if not e.pressed:
			_drawing = 0
			done()
			return
		var kind := brush if e.button_index == MOUSE_BUTTON_LEFT else ""
		var i := at(e.position)
		if i >= 0:
			_drawing = 1 if kind != "" else -1
			_set_at(i, kind)
			return
		var b := _title_at(e.position)
		if b == "" or not _fits(b, kind): return
		plan[b].fill(kind)
		_put_in()


func _fits(b: String, kind: String) -> bool:
	return desk.hangar.tank.loader.racks.fits(b, kind)


func _set_at(i: int, kind: String) -> void:
	var b := _cells[i].bin
	var n := _index(i)
	if not _fits(b, kind) or plan[b][n] == kind: return
	plan[b][n] = kind
	# what lies on another sinks when that one goes, and does not hang over an empty place
	var s: Stowage = StowageT34.new({}, "") if desk.hangar.kind == "t34" else Stowage.new({}, "")
	s.lay(plan)
	plan[b] = s.laid()[b]
	_put_in()
