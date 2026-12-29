class_name HangarUi extends Control
## What stands beside the tank: whose seat this is, what the documents say of it, and the
## way out to the fight. The page is as wide as the battle's: 1920 units.

signal fight
signal menu
signal online                    ## to play with others
signal campaign
signal foes_chosen(n: int)
signal stowed(kind: String, plan: Dictionary)     ## he has filled the racks anew; an empty plan: as usual
signal shown(kind: String)       ## the other tank has been put on the stand: the next fight is his who stands there

const INK := Color(0.93, 0.92, 0.87)
const DIM := Color(0.70, 0.70, 0.64)
const WARM := Color(1.0, 0.80, 0.42)
const PLATE := Color(0.045, 0.05, 0.045, 0.80)
## Every figure here stands in data/real.json with its source, or is counted there.
const TIGER := [
	["Масса", "57 т"], ["Скорость", "45,4 км/ч на восьмой передаче"], ["Коробка", "8 передач вперёд, 4 назад"], ["Поворот", "радиус 3,4 м на первой, 165 м на восьмой"],
	["Подъём", "35°"], ["Башня", "полный круг за 19 с при 2000 об/мин"], ["Орудие", "8,8 см, вниз 6,5°, вверх 17°"], ["Заряжание", "6–16 с, по британским испытаниям"], ["Экипаж", "5 человек"],
]
const T34 := [
	["Масса", "32 т"], ["Скорость", "48,3 км/ч на пятой передаче"], ["Коробка", "5 передач вперёд, 1 назад"], ["Подъём", "30°"], ["Башня", "до 25–30° в секунду, электропривод"], ["Орудие", "85 мм, вниз 5°, вверх 22°"], ["Экипаж", "5 человек"],
	["Образец", "№ 340, Кубинка; внутри по руководству 1945 года"],
]
const SEATS := [
	["Командир", "Сидит в башенке за наводчиком. Из закрытого танка видит только через пять щелей с толстым стеклом, поэтому обычно стоит в открытом люке.", "Ищет цель, показывает её наводчику и командует «Огонь!»."],
	["Наводчик", "Прицел TZF 9b приближает в 2,5 раза, дальность ставится рукой. Педаль крутит башню от мотора, маховики доводят точно: на полный круг около 700 оборотов.", "Без мотора башню поворачивают только руками."],
	["Заряжающий", "Стоит справа от орудия, патрон длиной 87 см достаёт из ниш по бортам. Чем дальше укладка и чем неудобнее стоит башня, тем дольше заряжание.", "Выбирает снаряд: бронебойный, осколочный или подкалиберный."],
	["Мехвод", "Правит штурвалом, смотрит вперёд через щель. Мотор тяжёлый, скорость набирается передачами.", "Его люк откидывается вверх и держит ствол: башня в него упрётся."],
	["Радист", "Стреляет из курсового пулемёта через прицел KZF 2 и держит связь.", "Его люк тоже не даёт стволу пройти, пока открыт."],
]
const SEATS_T34 := [
	["Командир", "Сидит слева в башне, за спиной наводчика. Вокруг головы пять щелей со стеклоблоками, в крышке башенки вращается перископ МК-4. Рядом с ним радиостанция 9-РС: связь держит он сам.", "Люк башенки стволу не мешает."],
	["Наводчик", "Прицел ТШ-16 приближает в 4 раза и видит 16°. Башню крутит электромотор, точно доводят маховики: левый поворачивает башню, правый поднимает ствол.", "Своего люка у него нет: выходит через командирский."],
	["Заряжающий", "Стоит справа от пушки. 16 патронов лежат в нише башни, 4 на правой стенке, остальные в ящиках под ногами и у бортов.", "Его люк круглый, над самой головой."],
	["Мехвод", "Два рычага, три педали, пять передач. Люк прямо перед лицом: закрыт, и дорогу видно только в два зеркальных перископа в крышке.", "С открытым люком он не высовывается, а смотрит в проём."],
	["Пулемётчик", "Стреляет из курсового ДТ через прицел с полем 25°. Других приборов у него нет, по сторонам он слеп.", "Своего люка нет: выходит через люк мехвода или через люк в полу."],
]

var hangar: Hangar
var _seats: Array[Button] = []
var board: StowBoard
var _lids: Button
var _out: Button
var _other: Button
var _title: Label
var _under: Label
var _rows: GridContainer
var _text: Label
var _note: Label
var _keys: Label
var _tell: Label
var _tell_t := 0.0
var free := false:
	get: return hangar.free
var _plain: Array[Control] = []     ## what makes room while the eye flies
var _beside: Array[Control] = []    ## and while the racks are being filled
var _air: AirHint
var _many: Label
var _n := 1


func setup(h: Hangar) -> HangarUi:
	hangar = h
	h.said.connect(func(t: String) -> void:
		_tell.text = t
		_tell_t = 4.0)
	return self


static func short(k: String) -> String:
	return {"AP": "Бронебойный", "HE": "Осколочный", "APCR": "Подкалиберный", "APHE": "Каморный", "": "Пусто"}[k]


func _plate(c: Color, edge := 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(3)
	s.content_margin_left = 20
	s.content_margin_right = 20
	s.content_margin_top = 10
	s.content_margin_bottom = 10
	if edge:
		s.border_width_bottom = edge
		s.border_color = WARM
	return s


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)      # in the tree already: without the offsets it stays a point
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var skin := Theme.new()
	skin.default_font = load("res://ui/PTSansNarrow-Regular.ttf")
	skin.default_font_size = 25
	skin.set_stylebox("normal", "Button", _plate(PLATE))
	skin.set_stylebox("hover", "Button", _plate(Color(0.16, 0.16, 0.13, 0.9)))
	skin.set_stylebox("pressed", "Button", _plate(Color(0.19, 0.165, 0.10, 0.92), 3))
	skin.set_stylebox("hover_pressed", "Button", _plate(Color(0.22, 0.19, 0.115, 0.94), 3))
	skin.set_stylebox("disabled", "Button", _plate(Color(0.045, 0.05, 0.045, 0.45)))
	skin.set_color("font_color", "Button", INK)
	skin.set_color("font_disabled_color", "Button", Color(0.6, 0.6, 0.56, 0.6))
	skin.set_color("font_pressed_color", "Button", WARM)
	skin.set_color("font_hover_pressed_color", "Button", WARM)
	skin.set_color("font_color", "Label", INK)
	theme = skin
	var bold: Font = load("res://ui/PTSansNarrow-Bold.ttf")

	# the card
	var card := PanelContainer.new()
	card.add_theme_stylebox_override("panel", _card())
	card.position = Vector2(40, 40)
	card.custom_minimum_size.x = 500
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(card)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 10)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(box)
	_title = _label(box, 46, INK)
	_title.add_theme_font_override("font", bold)
	_under = _label(box, 23, DIM)
	_rows = GridContainer.new()
	_rows.columns = 2
	_rows.add_theme_constant_override("h_separation", 18)
	_rows.add_theme_constant_override("v_separation", 5)
	_rows.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(_rows)
	_text = _label(box, 25, INK)
	_note = _label(box, 25, WARM)
	_keys = _label(box, 22, DIM)

	# the seats along the foot
	var foot := HBoxContainer.new()
	foot.add_theme_constant_override("separation", 8)
	foot.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	foot.grow_horizontal = Control.GROW_DIRECTION_BOTH
	foot.grow_vertical = Control.GROW_DIRECTION_BEGIN
	foot.offset_bottom = -76
	foot.offset_top = -76
	add_child(foot)
	var group := ButtonGroup.new()
	for i in 6:
		var b := _button(foot, "0  Снаружи" if i == 0 else "%d  %s" % [i, SEATS[i - 1][0]], go.bind(i - 1))
		b.toggle_mode = true
		b.button_group = group
		_seats.append(b)
	_seats[0].button_pressed = true
	var tip := Label.new()
	tip.text = "Мышь с нажатой кнопкой — смотреть   ·   колесо — ближе и дальше, в открытом люке — выше и ниже   ·   Q E — башня   ·   R F — ствол   ·   Esc — настройки"
	tip.add_theme_font_size_override("font_size", 21)
	tip.add_theme_color_override("font_color", Color(0.82, 0.82, 0.77))
	tip.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	tip.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tip.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	tip.grow_vertical = Control.GROW_DIRECTION_BEGIN
	tip.offset_bottom = -30
	tip.offset_top = -30
	tip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(tip)

	# what can be done
	var side := VBoxContainer.new()
	side.add_theme_constant_override("separation", 8)
	side.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	side.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	side.offset_left = -340
	side.offset_right = -40
	side.offset_top = 40
	add_child(side)
	var go_ := _button(side, "В бой", func() -> void:
		stow(false)
		fight.emit())
	go_.add_theme_font_override("font", bold)
	go_.add_theme_font_size_override("font_size", 40)
	go_.add_theme_color_override("font_color", Color(0.10, 0.075, 0.03))
	go_.add_theme_color_override("font_hover_color", Color(0.10, 0.075, 0.03))
	go_.add_theme_color_override("font_pressed_color", Color(0.10, 0.075, 0.03))
	go_.add_theme_stylebox_override("normal", _plate(Color(0.93, 0.70, 0.30, 0.96)))
	go_.add_theme_stylebox_override("hover", _plate(Color(1.0, 0.79, 0.40, 1.0)))
	go_.add_theme_stylebox_override("pressed", _plate(Color(0.80, 0.58, 0.22, 1.0)))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	side.add_child(row)
	_button(row, "−", func() -> void: foes_chosen.emit(_n - 1)).custom_minimum_size.x = 68
	_many = Label.new()
	_many.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_many.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_many.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_many.size_flags_vertical = Control.SIZE_FILL
	_many.add_theme_stylebox_override("normal", _plate(PLATE))
	row.add_child(_many)
	_button(row, "+", func() -> void: foes_chosen.emit(_n + 1)).custom_minimum_size.x = 68
	count(_n)
	_button(side, "Онлайн", func() -> void:
		fly(false)
		stow(false)
		online.emit())
	_button(side, "K  Кампания", func() -> void:
		stow(false)
		campaign.emit())
	_button(side, "B  Боекомплект", func() -> void: stow(true))
	_button(side, "P  Свободный полёт", func() -> void: fly(true))
	_lids = _button(side, "", func() -> void: hangar.turn_lid())
	_out = _button(side, "", func() -> void: hangar.look_out(not hangar.up))
	_other = _button(side, "", func() -> void:
		hangar.stand("t34" if hangar.kind == "tiger" else "tiger")
		shown.emit(hangar.kind)
		_seats[0].button_pressed = true
		_card_for()
		if board.visible: board.fill())
	_button(side, "Настройки", func() -> void: menu.emit())

	_tell = Label.new()
	_tell.add_theme_font_size_override("font_size", 30)
	_tell.add_theme_color_override("font_color", WARM)
	_tell.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	_tell.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_tell.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	_tell.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_tell.offset_bottom = -160
	_tell.offset_top = -160
	_tell.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_tell)
	_plain = [card, foot, tip, side]
	board = StowBoard.new().setup(self)
	board.visible = false
	add_child(board)
	_beside = [card, foot, tip]
	_air = AirHint.new().setup(hangar.wing, [["W A S D", "лететь, куда смотришь, и сквозь броню"], ["мышь", "смотреть"], ["Пробел, Ctrl", "вверх, вниз"], ["Shift", "быстрее"], ["колесо", ""], ["правая кнопка", "приблизить"],
		["Q E   R F", "башня, ствол"], ["L", "открыть и закрыть люки"], ["T", "другой танк"], ["0–5", "сесть на место"], ["P или Esc", "вернуться"]])
	_air.visible = false
	add_child(_air)
	_card_for()


func _card() -> StyleBoxFlat:
	var s := _plate(PLATE)
	s.content_margin_left = 26
	s.content_margin_right = 26
	s.content_margin_top = 18
	s.content_margin_bottom = 22
	return s


func _label(box: Control, px: int, c: Color) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", px)
	l.add_theme_color_override("font_color", c)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(l)
	return l


func _button(box: Control, text: String, what: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(what)
	box.add_child(b)
	return b


## How many of them the next fight has.
func count(n: int) -> void:
	_n = n
	if _many: _many.text = "Врагов: %d" % n


## The page of the racks, with the tank looked into beside it.
func stow(on: bool) -> void:
	if on == board.visible: return
	if on: fly(false)
	board.visible = on
	for c in _beside: c.visible = not on
	if on: board.fill()
	else:
		board.done()
		hangar.show_bin("")
		_seats[0].button_pressed = true
		_card_for()


func fly(on: bool) -> void:
	if on == hangar.free: return
	if on: stow(false)
	hangar.fly(on)
	for c in _plain: c.visible = not on
	_air.visible = on
	if DisplayServer.get_name() != "headless": Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if on else Input.MOUSE_MODE_VISIBLE
	if not on:
		_seats[0].button_pressed = true
		_card_for()


func go(s: int) -> void:
	fly(false)
	stow(false)
	hangar.go(s)
	_seats[s + 1].button_pressed = true
	_card_for()


func _card_for() -> void:
	var s := hangar.seat
	for c in _rows.get_children(): c.queue_free()
	_rows.visible = s < 0
	_text.visible = s >= 0
	_note.visible = s >= 0
	if s < 0:
		_title.text = "Tiger 131" if hangar.kind == "tiger" else "Т-34-85"
		_under.text = "Числа из документов и отчётов об испытаниях" if hangar.kind == "tiger" else "Числа из руководства по матчасти"
		for q: Array in TIGER if hangar.kind == "tiger" else T34:
			for i in 2:
				var l := Label.new()
				l.text = q[i]
				l.add_theme_font_size_override("font_size", 23)
				l.add_theme_color_override("font_color", INK if i else DIM)
				l.mouse_filter = Control.MOUSE_FILTER_IGNORE
				_rows.add_child(l)
		_keys.visible = false
	else:
		var seats: Array = SEATS if hangar.kind == "tiger" else SEATS_T34
		_title.text = seats[s][0]
		_under.text = "Место %d" % (s + 1)
		_text.text = seats[s][1]
		_note.text = seats[s][2]
		_keys.visible = true
		_keys.text = "В бою:\n" + "\n".join(Array(Hud.hands(hangar.kind, s).split("·")).map(func(x: String) -> String: return x.strip_edges()))


func _process(dt: float) -> void:
	var tiger := hangar.kind == "tiger"
	var inside := hangar.has_inside()
	for i in 5: _seats[i + 1].text = "%d  %s" % [i + 1, (SEATS if tiger or not inside else SEATS_T34)[i][0]]
	var own := hangar.own_lid()
	if hangar.seat == Hangar.OUTSIDE: _lids.text = "L  Закрыть люки" if hangar.lids else "L  Открыть люки"
	else: _lids.text = "Своего люка нет" if own == "" else "L  Закрыть свой люк" if hangar.tank.hatches.want[own] > 0.5 and not hangar.up else "L  Сесть, люк открыт" if hangar.up else "L  Открыть свой люк"
	_lids.disabled = hangar.seat != Hangar.OUTSIDE and own == ""
	_out.visible = hangar.can_look_out()
	_out.text = ("O  Закрыть люк" if hangar.up else "O  Открыть люк") if not tiger and hangar.seat == Player.Seat.DRIVER else "O  Сесть вниз" if hangar.up else "O  Высунуться из люка"
	_other.text = "T  Показать Т-34-85" if tiger else "T  Вернуть Tiger 131"
	_tell_t = maxf(0.0, _tell_t - dt)
	_tell.modulate.a = minf(1.0, _tell_t)
	if hangar.free: _air.note = "Внутри Т-34-85 пусто: нет файла с его нутром" if not inside and Fly.near_to(hangar.cam.global_position, [hangar.tank]) > 0.97 else ""


func input(e: InputEvent) -> void:
	if not (e is InputEventKey and e.is_pressed() and not e.is_echo()):
		if not board.visible: hangar.input(e)
		return
	var k := (e as InputEventKey).physical_keycode
	if board.visible and board.key(k): return
	match k:
		KEY_B: stow(not board.visible)
		KEY_K:
			stow(false)
			campaign.emit()
		KEY_0, KEY_1, KEY_2, KEY_3, KEY_4, KEY_5: go(k - KEY_1)
		KEY_P: fly(not hangar.free)
		KEY_MINUS, KEY_KP_SUBTRACT: foes_chosen.emit(_n - 1)
		KEY_EQUAL, KEY_KP_ADD: foes_chosen.emit(_n + 1)
		KEY_L: if not _lids.disabled: _lids.pressed.emit()
		KEY_O: if _out.visible: _out.pressed.emit()
		KEY_T: _other.pressed.emit()
		KEY_ENTER, KEY_KP_ENTER:
			stow(false)
			fight.emit()
