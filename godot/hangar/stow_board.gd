class_name StowBoard extends PanelContainer
## The page on which he fills the racks himself: every place for a round is a ring where it
## lies in the tank, the bow up. What is chosen above goes where he clicks or draws; the tank
## beside the page shows the same at once.

const PAINT := {"AP": Color(0.42, 0.47, 0.52), "HE": Color(0.80, 0.63, 0.25), "APCR": Color(0.86, 0.40, 0.30), "APHE": Color(0.56, 0.68, 0.45)}
const STEP := 31.0
const R := 12.5
## place of each bin on the page, what stands over it, how many beside each other, and whether its
## first column (the one nearest to the men) is the right one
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
const HEADS := {
	"tiger": [[0, 0, "ЛЕВЫЙ БОРТ"], [590, 0, "ПРАВЫЙ БОРТ"], [310, 0, "НОС ТАНКА"]],
	"t34": [[0, 0, "ПОД НОГАМИ"], [470, 0, "ПРАВЫЙ БОРТ"], [140, 322, "В БАШНЕ, ПОД РУКОЙ"]],
}

var desk: HangarUi
var plan := {}              ## bin -> what lies in each place, and "gun"
var brush := "AP"
var _usual := {}
var _kinds: Array = []
var _cells: Array[Stowage.Cell] = []
var _field: Control
var _head: Label
var _sum: Label
var _word: Label
var _gun: Button
var _brushes := {}
var _row: HBoxContainer
var _drawing := 0           ## 1 he puts rounds in, -1 he takes them out, while the button is down
var _over := -1             ## the place under the pointer
var _bin := ""              ## and the bin
var _dirty := false


func setup(d: HangarUi) -> StowBoard:
	desk = d
	var card: StyleBoxFlat = d._card()
	card.bg_color.a = 0.90          # the tank behind it is full of round things too
	add_theme_stylebox_override("panel", card)
	position = Vector2(40, 40)
	custom_minimum_size = Vector2(Hangar.PAGE - 60, 0)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 10)
	add_child(box)
	_head = d._label(box, 46, HangarUi.INK)
	_head.add_theme_font_override("font", load("res://ui/PTSansNarrow-Bold.ttf"))
	_sum = d._label(box, 23, HangarUi.DIM)
	_row = HBoxContainer.new()
	_row.add_theme_constant_override("separation", 6)
	box.add_child(_row)
	_field = Control.new()
	_field.custom_minimum_size = Vector2(740, 500)
	_field.draw.connect(_paint_field)
	_field.gui_input.connect(_on_field)
	_field.mouse_exited.connect(func() -> void:
		_over = -1
		_drawing = 0
		_field.queue_redraw())
	box.add_child(_field)
	_word = d._label(box, 23, HangarUi.WARM)
	_word.custom_minimum_size.y = 60
	var low := HBoxContainer.new()
	low.add_theme_constant_override("separation", 6)
	box.add_child(low)
	_gun = d._button(low, "", _next_gun)
	d._button(low, "По умолчанию", func() -> void: _all(_usual))
	d._button(low, "Всё пусто", func() -> void: _all({"gun": plan.gun}))
	d._button(low, "Готово", func() -> void: desk.stow(false))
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
	_head.text = "Боекомплект " + ("Т-34-85" if id == "t34" else "Tiger 131")
	for c in _row.get_children():
		_row.remove_child(c)
		c.queue_free()
	_brushes.clear()
	var group := ButtonGroup.new()
	for i in _kinds.size() + 1:
		var k: String = _kinds[i] if i < _kinds.size() else ""
		var b := desk._button(_row, "", func() -> void: _take(k))
		b.toggle_mode = true
		b.button_group = group
		if k != "":
			for s: String in ["font_color", "font_pressed_color", "font_hover_color", "font_hover_pressed_color"]: b.add_theme_color_override(s, PAINT[k].lightened(0.35))
		_brushes[k] = b
	_take("AP")
	_bin = ""
	_over = -1
	_dirty = false
	_tell()
	desk.hangar.show_bin("bustle" if id == "t34" else "rf")


func _take(k: String) -> void:
	brush = k
	_brushes[k].button_pressed = true


## Z X V as in the fight, Delete for an empty place.
func key(code: Key) -> bool:
	var i := [KEY_Z, KEY_X, KEY_V, KEY_DELETE].find(code)
	if i < 0: return false
	_take("" if i == 3 else str(_kinds[i]))
	return true


func total(k: String) -> int:
	var n := 0
	for b: String in plan: if b != "gun": n += (plan[b] as Array).count(k)
	return n


func _tell() -> void:
	var all := 0
	for i in _kinds.size():
		var n := total(_kinds[i])
		all += n
		_brushes[_kinds[i]].text = "%s  %s %d" % ["ZXV"[i], HangarUi.short(_kinds[i]), n]
	_brushes[""].text = "Del  Убрать"
	_sum.text = "Снарядов %d из %d. Левая кнопка кладёт выбранный, правая убирает, щелчок по названию заполняет всю укладку. Цветное кольцо: этот уже в стволе." % [all, _cells.size()]
	var in_: String = plan.gun
	if total(in_) == 0:
		in_ = ""
		for k: String in _kinds: if in_ == "" and total(k) > 0: in_ = k
	_gun.text = "В стволе: " + (HangarUi.short(in_).to_lower() if in_ != "" else "пусто")
	if all == 0: _word.text = "Танк пуст: стрелять будет нечем"
	elif _over >= 0 or _bin != "": _about()
	else: _word.text = ""
	_field.queue_redraw()


func _about() -> void:
	var t := desk.hangar.tank
	var r := t.loader.racks
	var full: int = plan[_bin].size() - (plan[_bin] as Array).count("")
	var s: String = str(r.titles()[_bin])
	s = "%s%s: %d из %d" % [s.left(1).to_upper(), s.substr(1), full, plan[_bin].size()]
	if _over >= 0:
		var more: float = t.loader.extra(_cells[_over]) if desk.hangar.kind == "tiger" else t.loader.deep(_cells[_over])
		s += ". Отсюда %s" % ("под рукой" if more < 0.6 else "дольше на %d с" % roundi(maxf(1.0, more)))
	if not r.fits(_bin, brush): s += ". Осколочный длиной 93 см сюда не входит"
	_word.text = s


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


## Where a place stands on the page.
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
		var wide := get_theme_default_font().get_string_size(q[2], HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x
		if Rect2(q[0] - 4, q[1] - 2, maxf(wide, STEP * q[3]) + 8, 26).has_point(p): return b
	return ""


func _on_field(e: InputEvent) -> void:
	if e is InputEventMouseMotion:
		var i := at(e.position)
		var b: String = _cells[i].bin if i >= 0 else _title_at(e.position)
		if i == _over and b == _bin: return
		_over = i
		if b != "":
			_bin = b
			desk.hangar.show_bin(b)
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


func _paint_field() -> void:
	if plan.is_empty(): return
	var id := desk.hangar.kind
	var f := get_theme_default_font()
	for h: Array in HEADS[id]: _field.draw_string(f, Vector2(h[0], h[1] + 15), h[2], HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color(HangarUi.DIM, 0.75))
	for b: String in PLACE[id]:
		var p: Array = PLACE[id][b]
		_field.draw_string(f, Vector2(p[0], p[1] + 18), p[2], HORIZONTAL_ALIGNMENT_LEFT, -1, 20, HangarUi.WARM if b == _bin else HangarUi.INK)
	var now: Array[Stowage.Cell] = desk.hangar.tank.loader.racks.cells
	for i in _cells.size():
		var c := _cells[i]
		var k: String = plan[c.bin][_index(i)]
		var at_ := spot(c)
		var shut := not _fits(c.bin, brush)
		if k == "": _field.draw_arc(at_, R - 1.0, 0, TAU, 28, Color(1, 1, 1, 0.13 if shut else 0.32), 1.5, true)
		elif now[i].kind == "":            # this one is in the gun
			_field.draw_arc(at_, R - 1.5, 0, TAU, 28, PAINT[k], 3.0, true)
		else:
			_field.draw_circle(at_, R, PAINT[k], true, -1.0, true)
			_field.draw_circle(at_, R * 0.36, PAINT[k].darkened(0.45), true, -1.0, true)
		if i == _over: _field.draw_arc(at_, R + 2.0, 0, TAU, 32, HangarUi.WARM, 2.0, true)
