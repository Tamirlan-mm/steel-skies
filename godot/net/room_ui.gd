class_name RoomUi extends Control
## What is seen of Online in the hangar: the door (make a room, or go into one of others) and the room itself. It only
## shows what Online knows and hands on what is pressed; which nations and tanks there are, Room says.

signal gone                      ## back to the hangar

const INK := HangarUi.INK
const DIM := HangarUi.DIM
const WARM := HangarUi.WARM
const PLATE := HangarUi.PLATE
const GOOD := Color(0.62, 0.86, 0.52)
const BAD := Color(1.0, 0.55, 0.42)

var net: Online
var menu: Menu
var _bold: Font = load("res://ui/PTSansNarrow-Bold.ttf")
var _door: Control
var _nick: LineEdit
var _code: LineEdit
var _found: VBoxContainer
var _word: Label                 ## what went wrong, or is being tried
var _in: Control                 ## the room
var _head: Label
var _state: Label
var _sides: VBoxContainer
var _right: VBoxContainer
var _foot: VBoxContainer
var _own := false                ## a word of this screen's own stands there, not Online's


func setup(n: Online, m: Menu) -> RoomUi:
	net = n
	menu = m
	visible = false
	net.changed.connect(show_all)
	net.finder.changed.connect(_rooms)
	net.port.answered.connect(show_all)
	return self


func _exit_tree() -> void:
	net.changed.disconnect(show_all)
	net.finder.changed.disconnect(_rooms)
	net.port.answered.disconnect(show_all)
	if net.room == null: net.finder.stop()


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var skin := Theme.new()
	skin.default_font = load("res://ui/PTSansNarrow-Regular.ttf")
	skin.default_font_size = 25
	skin.set_stylebox("normal", "Button", _plate(PLATE))
	skin.set_stylebox("hover", "Button", _plate(Color(0.16, 0.16, 0.13, 0.95)))
	skin.set_stylebox("pressed", "Button", _plate(Color(0.19, 0.165, 0.10, 0.95), 3))
	skin.set_stylebox("hover_pressed", "Button", _plate(Color(0.22, 0.19, 0.115, 0.95), 3))
	skin.set_stylebox("disabled", "Button", _plate(Color(0.045, 0.05, 0.045, 0.5)))
	skin.set_color("font_color", "Button", INK)
	skin.set_color("font_disabled_color", "Button", Color(0.6, 0.6, 0.56, 0.75))
	skin.set_color("font_pressed_color", "Button", WARM)
	skin.set_color("font_hover_pressed_color", "Button", WARM)
	skin.set_color("font_color", "Label", INK)
	skin.set_stylebox("normal", "LineEdit", _plate(Color(0.02, 0.022, 0.02, 0.9), 2, Color(0.4, 0.4, 0.36)))
	skin.set_stylebox("focus", "LineEdit", _plate(Color(0.02, 0.022, 0.02, 0.9), 2))
	skin.set_color("font_color", "LineEdit", INK)
	skin.set_color("font_placeholder_color", "LineEdit", Color(0.55, 0.55, 0.5))
	theme = skin
	var shade := ColorRect.new()
	shade.color = Color(0.02, 0.025, 0.02, 0.72)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	_build_door()
	_build_room()
	show_all()


func open() -> void:
	visible = true
	if net.room == null:
		_nick.text = menu.nick
		net.finder.look()
	show_all()


## Esc. False: there is nothing here to go back from, the room is only left by its button.
func back() -> bool:
	if net.room != null: return false
	net.leave()
	net.why = ""
	visible = false
	gone.emit()
	return true


# ---- the door

func _build_door() -> void:
	_door = _page()
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 28)
	_door.add_child(row)
	var left := _column(row, 520)
	_title(left, "Онлайн")
	_text(left, "Воюйте вместе или друг против друга: каждому свой танк или все в одном, на разных местах. Меньше двоих в танке не бойся, пустые места займёт экипаж.", DIM)
	_text(left, "Как тебя звать", INK)
	_nick = LineEdit.new()
	_nick.max_length = Link.NAME_LONG
	_nick.placeholder_text = "Танкист"
	left.add_child(_nick)
	_warm(_button(left, "Создать бой", _create))
	_text(left, "Бой считает игра того, кто его создал: у кого компьютер сильнее и связь лучше, тому и создавать.", DIM)
	_button(left, "Назад в ангар", back)
	_word = _text(left, "", BAD)
	var right := _column(row, 620)
	_title(right, "Войти")
	_text(right, "Бои в твоей сети", INK)
	_found = VBoxContainer.new()
	_found.add_theme_constant_override("separation", 8)
	right.add_child(_found)
	_text(right, "Или код, который тебе дал друг (можно и адрес)", INK)
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 8)
	right.add_child(line)
	_code = LineEdit.new()
	_code.placeholder_text = "XXXX-XXXX-XXXX"
	_code.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_code.text_submitted.connect(func(_t: String) -> void: _enter_code())
	line.add_child(_code)
	_button(line, "Вставить", func() -> void: _code.text = DisplayServer.clipboard_get().strip_edges().left(80))
	_warm(_button(right, "Войти", _enter_code))
	_rooms()


func _name() -> String:
	var n := Link.clean(_nick.text)
	if n != menu.nick:
		menu.nick = n
		menu.save()
	return n


func _create() -> void:
	net.why = ""
	if not net.create(_name()): _tell("Не могу открыть порт: его занимает другая программа")


func _enter_code() -> void:
	var to := Invite.any(_code.text)
	if to.is_empty(): _tell("В коде ошибка: в нём 12 букв и цифр. Проверь или попроси прислать ещё раз" if _code.text.strip_edges() != "" else "Сначала введи код или адрес")
	else: _go(to.address, to.port)


func _go(address: String, port: int) -> void:
	net.why = ""
	if net.join(address, port, _name()): show_all()
	else: _tell("Такого адреса нет")


func _tell(s: String) -> void:
	_word.text = s
	_word.add_theme_color_override("font_color", BAD)
	_own = true


func _rooms() -> void:
	for c in _found.get_children(): c.free()
	var list: Array = net.finder.rooms.values()
	if list.is_empty(): _text(_found, "Пока никого не слышно. Комнаты тех, кто сидит с тобой в одной сети, появятся здесь сами.", DIM)
	for r: Dictionary in list.slice(0, 6):
		var same: bool = r.protocol == Link.PROTOCOL and r.version == Link.game()
		var b := _button(_found, "%s   ·   %s%s" % [r.name, people(r.people), "   ·   бой идёт" if r.fight else ""] if same else "%s   ·   другая версия игры: %s" % [r.name, r.version], _go.bind(r.address, r.port))
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.disabled = not same


static func people(n: int) -> String:
	return "%d %s" % [n, "человека" if n % 10 in [2, 3, 4] and not n % 100 in [12, 13, 14] else "человек"]


# ---- the room

func _build_room() -> void:
	_in = _page()
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 28)
	_in.add_child(row)
	var left := _column(row, 1290)
	_head = _title(left, "")
	_state = _text(left, "", DIM)
	_sides = VBoxContainer.new()
	_sides.add_theme_constant_override("separation", 6)
	left.add_child(_sides)
	_foot = VBoxContainer.new()
	_foot.add_theme_constant_override("separation", 4)
	left.add_child(_foot)
	_right = _column(row, 380)


## All of it anew: it is small, and changes seldom.
func show_all() -> void:
	if _door == null: return
	var r := net.room
	_door.visible = r == null
	_in.visible = r != null
	if r == null:
		if net.tries:
			_word.text = "Стучусь…"
			_word.add_theme_color_override("font_color", WARM)
			_own = false
		elif net.why != "": _tell(net.why)
		elif not _own: _word.text = ""
		return
	_own = false
	for box: Control in [_sides, _right, _foot]: for c in box.get_children():
		box.remove_child(c)
		c.queue_free()
	var boss := net.hosting() and r.phase == Room.Phase.ROOM
	var me := net.me()
	if me == null: return
	_head.text = "Комната: %s" % r.person(Link.HOST).name if r.person(Link.HOST) != null else "Комната"
	_state.text = ["Выбери себе место в танке. Чужие места заняты, остальные возьмёт экипаж", "Бой загружается", "Бой уже идёт. Сядь на свободное место, и попадёшь прямо в него"][r.phase]
	for side in 2: _side(r, side, me, boss)
	_way()
	_people(r, me)
	if boss: _rules(r)
	else: _text(_right, "%s\nТанки без людей: %s" % ["Вместе против машин" if r.mode == Room.Mode.TOGETHER else "Друг против друга", "ведёт машина" if r.bots else "не выходят"], DIM)
	var gap := Control.new()
	gap.custom_minimum_size.y = 6
	_right.add_child(gap)
	if boss:
		_warm(_button(_right, "Начать бой", net.start)).disabled = r.lacks() != ""
		if r.lacks() != "": _text(_right, r.lacks(), WARM)
	elif not net.hosting() and r.phase == Room.Phase.ROOM:
		var b := _button(_right, "Готов" if not me.ready else "Готов. Ждём хозяина", func() -> void: net.ready(not me.ready))
		b.disabled = me.tank < 0
		if not me.ready: _warm(b)
		if me.tank < 0: _text(_right, "Сначала сядь в танк", WARM)
	_button(_right, "Закрыть комнату" if net.hosting() else "Выйти из комнаты", func() -> void:
		net.leave()
		net.why = ""
		open())


func _side(r: Room, side: int, me: Room.Person, boss: bool) -> void:
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 8)
	_sides.add_child(line)
	var nation := Room.nation(r.nations[side])
	var l := _text(line, nation.name, INK)
	l.add_theme_font_override("font", _bold)
	l.add_theme_font_size_override("font_size", 32)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	if boss:
		_small(_button(line, "Сменить страну", func() -> void: net.change(func(o: Room) -> void:
			var book := Room.book()
			var i := book.find(Room.nation(o.nations[side]))
			o.set_nation(side, book[(i + 1) % book.size()].id))))
		_small(_button(line, "−", func() -> void: net.change(func(o: Room) -> void: o.set_many(side, o.many(side) - 1)))).disabled = r.many(side) <= 1
	var n := _text(line, "Танков: %d" % r.many(side), INK)
	n.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	if boss: _small(_button(line, "+", func() -> void: net.change(func(o: Room) -> void: o.set_many(side, o.many(side) + 1)))).disabled = r.many(side) >= Room.MOST
	for i in r.tanks.size(): if r.tanks[i].side == side: _tank(r, i, me, boss)


func _tank(r: Room, i: int, me: Room.Person, boss: bool) -> void:
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 6)
	_sides.add_child(line)
	var id: String = r.tanks[i].id
	var kinds: Array = Room.nation(r.nations[r.tanks[i].side]).tanks
	var head := _button(line, Room.tank_name(id), func() -> void: net.change(func(o: Room) -> void:
		var k := kinds.find_custom(func(t: Dictionary) -> bool: return t.id == id)
		o.set_kind(i, kinds[(k + 1) % kinds.size()].id)))
	head.disabled = not boss or kinds.size() < 2
	head.custom_minimum_size = Vector2(190, 66)
	head.add_theme_color_override("font_disabled_color", INK)
	var lost: bool = r.tanks[i].lost
	if lost or not r.open(i):
		var b := _button(line, "Подбит" if lost else "Ведёт машина", func() -> void: pass)
		b.disabled = true
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		return
	for s in Room.SEATS:
		var p := r.at(i, s)
		var free_ := "свободно"
		if p == null and r.crew(i).is_empty() and not r.bots: free_ = "никого"
		var b := _button(line, "%s\n%s" % [seat(id, s), p.name if p != null else free_], func() -> void:
			if p == null: net.sit(i, s)
			elif p.id == me.id and net.room.phase == Room.Phase.ROOM: net.sit(-1, -1))
		b.custom_minimum_size = Vector2(212, 66)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.clip_text = true
		b.add_theme_font_size_override("font_size", 23)
		b.add_theme_constant_override("line_spacing", -4)
		b.disabled = p != null and p.id != me.id or r.phase == Room.Phase.LOADING or r.phase == Room.Phase.FIGHT and not me.here
		if p != null:
			if p.id == me.id:
				b.toggle_mode = true
				b.set_pressed_no_signal(true)
				b.tooltip_text = "Встать с этого места"
			else: b.add_theme_color_override("font_disabled_color", GOOD if p.ready or p.id == Link.HOST else INK)
		else: b.add_theme_color_override("font_color", DIM)


static func seat(id: String, s: int) -> String:
	return (HangarUi.SEATS_T34 if id == "t34" else HangarUi.SEATS)[s][0]


func _people(r: Room, me: Room.Person) -> void:
	var l := _text(_right, "Здесь %s" % people(r.people.size()), INK)
	l.add_theme_font_override("font", _bold)
	l.add_theme_font_size_override("font_size", 32)
	for p in r.people:
		var what := "хозяин" if p.id == Link.HOST else "готов" if p.ready else "не готов"
		if r.phase == Room.Phase.LOADING and not p.here: what = "загружает бой"
		elif r.phase == Room.Phase.FIGHT: what = "в комнате" if p.here else "в бою"
		elif p.tank < 0: what = "без места"
		_text(_right, "%s%s  ·  %s" % [p.name, " (ты)" if p.id == me.id else "", what], GOOD if what in ["готов", "хозяин"] else DIM)


## What only the host sets.
func _rules(r: Room) -> void:
	var two := HBoxContainer.new()
	two.add_theme_constant_override("separation", 6)
	_right.add_child(two)
	for m: int in [Room.Mode.TOGETHER, Room.Mode.DUEL]:
		var b := _button(two, ["Вместе\nпротив машин", "Друг\nпротив друга"][m], func() -> void: net.change(func(o: Room) -> void: o.set_mode(m as Room.Mode)))
		b.toggle_mode = true
		b.set_pressed_no_signal(r.mode == m)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_theme_constant_override("line_spacing", -4)
	_button(_right, "Танки без людей: %s" % ("ведёт машина" if r.bots else "не выходят"), func() -> void: net.change(func(o: Room) -> void: o.bots = not o.bots))
	_button(_right, "Распределить всех", func() -> void: net.change(func(o: Room) -> void: o.distribute()))


## How the others get here: at the host's only.
func _way() -> void:
	if not net.hosting(): return
	var port := net.port
	var at := net.link.port
	var code := Invite.write(port.address, at) if Port.public(port.address) else ""
	if port.state == Port.State.ASKING: _text(_foot, "Прошу роутер впустить друзей из интернета…", DIM)
	elif code != "":
		var line := HBoxContainer.new()
		line.add_theme_constant_override("separation", 14)
		_foot.add_child(line)
		var l := _text(line, "Код для друзей из интернета:", INK)
		l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		l.autowrap_mode = TextServer.AUTOWRAP_OFF
		var c := _text(line, code, WARM)
		c.autowrap_mode = TextServer.AUTOWRAP_OFF
		c.add_theme_font_override("font", _bold)
		c.add_theme_font_size_override("font_size", 40)
		var b := _button(line, "Скопировать", func() -> void: DisplayServer.clipboard_set(code))
		b.pressed.connect(func() -> void: b.text = "Скопировано")
	if port.state == Port.State.SHUT:
		_text(_foot, "Через интернет пока не войти. %s." % port.why, BAD)
		_text(_foot, "Что делать: в настройках роутера открой порт UDP %d на этот компьютер (%s) и продиктуй друзьям %s. Или соедините компьютеры общей виртуальной сетью и дай её адрес." % [at, ", ".join(home()) if not home().is_empty() else "его адрес в сети", "этот код" if code != "" else "свой внешний адрес и порт: адрес:%d" % at], DIM)
	_text(_foot, "В одной сети с тобой комната видна сама.%s" % (" Если нет: %s" % ", ".join(home().map(func(a: String) -> String: return "%s:%d" % [a, at])) if not home().is_empty() else ""), DIM)


## This computer's own addresses in the networks at home, the first few.
static func home() -> Array:
	return Array(IP.get_local_addresses()).filter(func(a: String) -> bool: return a.count(".") == 3 and not a.begins_with("127.") and not a.begins_with("169.254.") and not Port.public(a)).slice(0, 3)


# ---- how it is made

static func _plate(c: Color, edge := 0, line := WARM) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(3)
	s.content_margin_left = 16
	s.content_margin_right = 16
	s.content_margin_top = 8
	s.content_margin_bottom = 8
	if edge:
		s.border_width_bottom = edge
		s.border_color = line
	return s


func _page() -> Control:
	var mid := CenterContainer.new()
	mid.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(mid)
	return mid


func _column(box: Control, wide: float) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.custom_minimum_size.x = wide
	v.add_theme_constant_override("separation", 10)
	box.add_child(v)
	return v


func _title(box: Control, s: String) -> Label:
	var l := _text(box, s, INK)
	l.add_theme_font_override("font", _bold)
	l.add_theme_font_size_override("font_size", 46)
	return l


func _text(box: Control, s: String, c: Color) -> Label:
	var l := Label.new()
	l.text = s
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if box is VBoxContainer else TextServer.AUTOWRAP_OFF
	l.add_theme_color_override("font_color", c)
	box.add_child(l)
	return l


func _button(box: Control, s: String, what: Callable) -> Button:
	var b := Button.new()
	b.text = s
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(what)
	box.add_child(b)
	return b


func _small(b: Button) -> Button:
	b.custom_minimum_size.x = 52
	return b


## The one that leads on.
func _warm(b: Button) -> Button:
	b.add_theme_font_override("font", _bold)
	b.add_theme_font_size_override("font_size", 34)
	for k: String in ["font_color", "font_hover_color", "font_pressed_color"]: b.add_theme_color_override(k, Color(0.10, 0.075, 0.03))
	b.add_theme_stylebox_override("normal", _plate(Color(0.93, 0.70, 0.30, 0.96)))
	b.add_theme_stylebox_override("hover", _plate(Color(1.0, 0.79, 0.40, 1.0)))
	b.add_theme_stylebox_override("pressed", _plate(Color(0.80, 0.58, 0.22, 1.0)))
	return b
