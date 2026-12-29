class_name CampaignPage extends Control
## The table with the papers: which day, which side, what was ordered; and after the fight what came
## of it beside what really happened there. The page is 1920 units wide, as the hangar's.

signal go(name_: String, side: String)
signal home

const INK := Color(0.93, 0.92, 0.87)
const DIM := Color(0.72, 0.71, 0.65)
const WARM := Color(1.0, 0.80, 0.42)
const GOOD := Color(0.70, 0.88, 0.54)
const BAD := Color(1.0, 0.50, 0.40)
const PAPER := Color(0.87, 0.83, 0.72)
const TYPED := Color(0.13, 0.12, 0.13)
const SIDES := ["de", "ru"]

var chapter := "malinava"
var side := "de"
var done := {}                  ## name -> {side: which end he came to}, from the settings
var data: Dictionary
var _left: VBoxContainer
var _sheet: PanelContainer
var _text: VBoxContainer
var _r: Font = load("res://ui/PTSansNarrow-Regular.ttf")
var _b: Font = load("res://ui/PTSansNarrow-Bold.ttf")
var _typed: FontVariation


func _init() -> void:
	_typed = FontVariation.new()
	_typed.base_font = load("res://ui/PTMono-latin.woff")
	_typed.fallbacks = [load("res://ui/PTMono-cyrillic.woff"), _r]


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	process_mode = Node.PROCESS_MODE_ALWAYS
	var skin := Theme.new()
	skin.default_font = _r
	skin.default_font_size = 26
	for q: Array in [["normal", Color(0.16, 0.155, 0.13, 0.92), 0], ["hover", Color(0.23, 0.22, 0.17, 0.96), 0], ["pressed", Color(0.24, 0.205, 0.12, 0.98), 3], ["hover_pressed", Color(0.27, 0.23, 0.14, 1.0), 3]]:
		var s := StyleBoxFlat.new()
		s.bg_color = q[1]
		s.set_corner_radius_all(3)
		s.set_content_margin_all(14)
		s.content_margin_left = 22
		s.content_margin_right = 22
		s.border_width_left = q[2]
		s.border_color = WARM
		skin.set_stylebox(q[0], "Button", s)
	skin.set_color("font_color", "Button", INK)
	skin.set_color("font_pressed_color", "Button", WARM)
	skin.set_color("font_hover_pressed_color", "Button", WARM)
	theme = skin
	var under := ColorRect.new()                 # the hangar or the field stays dimly there
	under.color = Color(0.03, 0.032, 0.028, 0.90)
	under.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(under)
	_left = VBoxContainer.new()
	_left.add_theme_constant_override("separation", 12)
	_left.position = Vector2(90, 74)
	_left.custom_minimum_size.x = 780
	_left.size.x = 780
	add_child(_left)
	_sheet = PanelContainer.new()
	var p := StyleBoxFlat.new()
	p.bg_color = PAPER
	p.set_content_margin_all(52)
	p.content_margin_top = 44
	p.shadow_color = Color(0, 0, 0, 0.6)
	p.shadow_size = 26
	p.shadow_offset = Vector2(6, 10)
	_sheet.add_theme_stylebox_override("panel", p)
	_sheet.position = Vector2(980, 70)
	_sheet.custom_minimum_size = Vector2(840, 0)
	_sheet.rotation_degrees = 0.5
	add_child(_sheet)
	_text = VBoxContainer.new()
	_text.add_theme_constant_override("separation", 16)
	_sheet.add_child(_text)


func _line(box: Control, text: String, px: int, c := INK, font: Font = null) -> Label:
	var l := Label.new()
	l.text = text
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", px)
	l.add_theme_color_override("font_color", c)
	if font != null: l.add_theme_font_override("font", font)
	l.custom_minimum_size.x = 780 if box == _left else 736
	box.add_child(l)
	return l


func _button(box: Control, text: String, what: Callable, main := false) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.pressed.connect(what)
	if main:
		for q: Array in [["normal", Color(0.93, 0.70, 0.30)], ["hover", Color(1.0, 0.79, 0.40)], ["pressed", Color(0.80, 0.58, 0.22)]]:
			var s := StyleBoxFlat.new()
			s.bg_color = q[1]
			s.set_corner_radius_all(3)
			s.set_content_margin_all(14)
			s.content_margin_left = 34
			s.content_margin_right = 34
			b.add_theme_stylebox_override(q[0], s)
		for k: String in ["font_color", "font_hover_color", "font_pressed_color"]: b.add_theme_color_override(k, Color(0.10, 0.075, 0.03))
		b.add_theme_font_override("font", _b)
		b.add_theme_font_size_override("font_size", 38)
	box.add_child(b)
	return b


func _clear() -> void:
	for box: Control in [_left, _text]: for c in box.get_children():
		box.remove_child(c)
		c.queue_free()


func _gap(box: Control, px: float) -> void:
	var g := Control.new()
	g.custom_minimum_size.y = px
	box.add_child(g)


## Before the fight.
func brief(name_ := "", whose := "") -> void:
	if name_ != "": chapter = name_
	if whose != "": side = whose
	data = Chapter.read(chapter)
	_clear()
	_line(_left, "Кампания 1944–1945", 26, DIM)
	_line(_left, data.title, 84, INK, _b)
	_line(_left, "%s, %s. %s" % [data.day, data.hour, data.where], 28, WARM)
	_line(_left, data.about, 27)
	_gap(_left, 14)
	var both := ButtonGroup.new()
	for k: String in SIDES:
		var q: Dictionary = data.sides[k]
		var had: String = (done.get(chapter, {}) as Dictionary).get(k, "")
		var b := _button(_left, "%s\n%s%s" % [q.army, q.unit, "\nТвой прошлый итог: " + String(q.ends[had].title) if had != "" and (q.ends as Dictionary).has(had) else ""], brief.bind(chapter, k))
		b.toggle_mode = true
		b.button_group = both
		b.button_pressed = k == side
		b.custom_minimum_size.x = 780
	_gap(_left, 14)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	_left.add_child(row)
	_button(row, "В бой", func() -> void: go.emit(chapter, side), true)
	_button(row, "Esc  В ангар", func() -> void: home.emit())
	_gap(_left, 10)
	_line(_left, data.lacks, 22, DIM)
	var me: Dictionary = data.sides[side]
	_line(_text, me.unit, 25, TYPED, _typed)
	_line(_text, "%s, %s" % [data.title, data.day], 25, TYPED, _typed)
	_gap(_text, 6)
	_line(_text, me.order, 24, TYPED, _typed)
	_gap(_text, 6)
	_line(_text, me.seat + ".", 24, Color(0.45, 0.12, 0.08), _typed)


## After it: his fight beside the real one.
func outcome(c: Chapter, b: Battle) -> void:
	data = c.data
	side = c.side
	var e := c.result()
	_clear()
	_line(_left, "%s, %s" % [data.title, data.day], 28, WARM)
	_line(_left, e.title, 76, GOOD if e.get("won", false) else BAD, _b)
	_line(_left, e.text, 28)
	_gap(_left, 10)
	var lost := {"de": 0, "ru": 0}
	var all := {"de": 0, "ru": 0}
	for k: String in c.men:
		var t: Tank = b.made[c.men[k]]
		all[data.units[k].side] += 1
		if not t.vitals.alive: lost[data.units[k].side] += 1
	var got := b.reel.filter(func(f: Dictionary) -> bool: return f.shooter == b.own and f.target != b.own and not (f.target as Tank).vitals.alive).size()
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 34)
	grid.add_theme_constant_override("v_separation", 8)
	_left.add_child(grid)
	for row: Array in [["", "У тебя", "22 июля 1944"], ["Потеряно советских танков", "%d из %d" % [lost.ru, all.ru], "13, ушли двое"], ["Потеряно «Тигров»", "%d из %d" % [lost.de, all.de], "ни одного"],
			["Бой длился", "%d мин %02d с" % [int(b.clock) / 60, int(b.clock) % 60], "до 15 минут"], ["Подбил твой экипаж", str(got), ""], ["Выстрелов, попаданий, пробитий", "%d, %d, %d" % [b.tally.shots, b.tally.hits, b.tally.pens], ""], ["Попали в тебя", str(b.tally.taken), ""]]:
		for i in 3:
			var l := Label.new()
			l.text = row[i]
			l.add_theme_font_size_override("font_size", 27 if row[0] != "" else 23)
			l.add_theme_color_override("font_color", DIM if i != 1 or row[0] == "" else INK)
			if i == 1 and row[0] != "": l.add_theme_font_override("font", _b)
			l.custom_minimum_size.x = [360, 170, 190][i]
			grid.add_child(l)
	_gap(_left, 16)
	var foot := HBoxContainer.new()
	foot.add_theme_constant_override("separation", 14)
	_left.add_child(foot)
	_button(foot, "Ещё раз", func() -> void: go.emit(chapter, side), true)
	var other: String = "ru" if side == "de" else "de"
	_button(foot, "Сыграть за другую сторону", brief.bind(chapter, other))
	_button(foot, "Esc  В ангар", func() -> void: home.emit())
	_line(_text, "Как было на самом деле", 34, TYPED, _b)
	_line(_text, data.was, 25, TYPED)
	_gap(_text, 4)
	_line(_text, "По чему восстановлено: " + String(data.sources) + ".", 20, Color(0.32, 0.30, 0.28))


func input(e: InputEvent) -> bool:
	if e.is_action_pressed("ui_cancel"):
		home.emit()
		return true
	return false
