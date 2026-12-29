class_name RoomUi extends Control
## The online screens drawn plainly: it shows Lobby.state() and calls Lobby's functions, nothing is decided here. To
## give it another look, only this file has to be written anew.

signal gone                      ## back to the hangar

const INK := Color(0.93, 0.92, 0.86)
const DIM := Color(0.70, 0.70, 0.64)
const WARM := Color(1.0, 0.80, 0.42)
const GOOD := Color(0.62, 0.86, 0.52)
const BAD := Color(1.0, 0.55, 0.42)

var lobby: Lobby
var _door: Control
var _nick: LineEdit
var _code: LineEdit
var _found: VBoxContainer
var _word: Label
var _in: Control
var _left: VBoxContainer
var _right: VBoxContainer


func setup(l: Lobby) -> RoomUi:
	lobby = l
	visible = false
	return self


func _exit_tree() -> void:
	lobby.shut()


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var skin := Theme.new()
	skin.default_font = load("res://ui/PTSansNarrow-Regular.ttf")
	skin.default_font_size = 25
	theme = skin
	var shade := ColorRect.new()
	shade.color = Color(0.02, 0.025, 0.02, 0.8)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	_door = _page()
	var row := _row(_door, 40)
	var left := _column(row, 520)
	_text(left, "Онлайн", INK, 44)
	_text(left, "Воюйте вместе или друг против друга: каждому свой танк или все в одном, на разных местах. Пустые места займёт экипаж.", DIM)
	_text(left, "Как тебя звать")
	_nick = _field(left, "Танкист", Link.NAME_LONG)
	_button(left, "Создать бой", func() -> void:
		lobby.call_me(_nick.text)
		lobby.create())
	_text(left, "Бой считает игра того, кто его создал: создавать лучше тому, у кого сильнее компьютер и лучше связь.", DIM)
	_button(left, "Назад в ангар", back)
	_word = _text(left, "")
	var right := _column(row, 620)
	_text(right, "Войти", INK, 44)
	_text(right, "Бои в твоей сети")
	_found = _column(right, 0)
	_text(right, "Или код, который дал друг (можно адрес)")
	var line := _row(right, 8)
	_code = _field(line, "XXXX-XXXX-XXXX", 80)
	_code.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_code.text_submitted.connect(func(_t: String) -> void: _join())
	_button(line, "Вставить", func() -> void: _code.text = DisplayServer.clipboard_get().strip_edges().left(80))
	_button(right, "Войти", _join)
	_in = _page()
	row = _row(_in, 30)
	_left = _column(row, 1290)
	_right = _column(row, 380)
	lobby.changed.connect(draw_all)
	draw_all()


func open() -> void:
	visible = true
	_nick.text = lobby.nick
	lobby.look()


## Esc. False: there is nothing here to go back from, a room is only left by its button.
func back() -> bool:
	if lobby.state().page == "room": return false
	lobby.leave()
	lobby.shut()
	visible = false
	gone.emit()
	return true


func _join() -> void:
	lobby.call_me(_nick.text)
	lobby.join(_code.text)


func draw_all() -> void:
	var s := lobby.state()
	_door.get_parent().visible = s.page == "door"
	_in.get_parent().visible = s.page == "room" and s.has("sides")
	for box: Control in [_found, _left, _right]: for c in box.get_children():
		box.remove_child(c)
		c.queue_free()
	if _in.is_visible_in_tree(): _draw_room(s)
	elif s.page == "door": _draw_door(s)


func _draw_door(s: Dictionary) -> void:
	_word.text = "Стучусь…" if s.busy else s.word
	_word.add_theme_color_override("font_color", WARM if s.busy else BAD)
	if s.found.is_empty(): _text(_found, "Пока никого не слышно. Комнаты тех, кто сидит с тобой в одной сети, появятся здесь сами.", DIM)
	for r: Dictionary in s.found.slice(0, 6):
		var b := _button(_found, "%s  ·  %s%s" % [r.name, people(r.people), "  ·  бой идёт" if r.fight else ""] if r.same else "%s  ·  другая версия игры: %s" % [r.name, r.version], func() -> void:
			lobby.call_me(_nick.text)
			lobby.enter(r.key))
		b.disabled = not r.same


static func people(n: int) -> String:
	return "%d %s" % [n, "человека" if n % 10 in [2, 3, 4] and not n % 100 in [12, 13, 14] else "человек"]


static func seat(id: String, s: int) -> String:
	return (HangarUi.SEATS_T34 if id == "t34" else HangarUi.SEATS)[s][0]


func _draw_room(s: Dictionary) -> void:
	_text(_left, "Комната: %s" % s.owner, INK, 44)
	_text(_left, {"room": "Выбери себе место в танке: пустые места займёт экипаж", "loading": "Бой загружается", "fight": "Бой уже идёт. Сядь на свободное место, и попадёшь прямо в него"}[s.phase], DIM)
	for side in 2: _draw_side(s, side)
	_text(_right, "Здесь %s" % people(s.people.size()), INK, 32)
	for p: Dictionary in s.people:
		var what := "хозяин" if p.host else "готов" if p.ready else "без места" if not p.seated else "не готов"
		if s.phase != "room": what = "в комнате" if p.here else "в бою" if s.phase == "fight" else "загружает бой"
		_text(_right, "%s%s  ·  %s" % [p.name, " (ты)" if p.me else "", what], GOOD if what in ["готов", "хозяин"] else DIM)
	var together: bool = s.mode == "together"
	if s.set:
		_button(_right, "Вместе против ботов", lobby.set_mode.bind("together"), together)
		_button(_right, "Друг против друга", lobby.set_mode.bind("duel"), not together)
		_button(_right, "Танки без людей: %s" % ("ведут боты" if s.bots else "не выходят"), func() -> void: lobby.set_bots(not s.bots))
		_button(_right, "Распределить всех", lobby.distribute)
		_button(_right, "Начать бой", lobby.start).disabled = s.lacks != ""
		if s.lacks != "": _text(_right, s.lacks, WARM)
	else:
		_text(_right, "%s\nТанки без людей: %s" % ["Вместе против ботов" if together else "Друг против друга", "ведут боты" if s.bots else "не выходят"], DIM)
		if not s.host and s.phase == "room":
			_button(_right, "Готов", func() -> void: lobby.ready(not s.me.ready), s.me.ready).disabled = s.me.tank < 0
			_text(_right, "Сначала сядь в танк" if s.me.tank < 0 else "Начинает хозяин" if s.me.ready else "", WARM)
	_button(_right, "Закрыть комнату" if s.host else "Выйти из комнаты", func() -> void:
		lobby.leave()
		open())
	if s.host: _draw_way(s.way)


func _draw_side(s: Dictionary, side: int) -> void:
	var o: Dictionary = s.sides[side]
	var line := _row(_left, 8)
	_text(line, o.name, INK, 32).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if s.set:
		_button(line, "Сменить страну", lobby.next_nation.bind(side))
		_button(line, " − ", lobby.set_many.bind(side, o.many - 1)).disabled = o.many <= 1
	_text(line, "Танков: %d" % o.many)
	if s.set: _button(line, " + ", lobby.set_many.bind(side, o.many + 1)).disabled = o.many >= o.most
	for t: Dictionary in o.tanks:
		line = _row(_left, 6)
		var head := _button(line, t.name, lobby.next_kind.bind(t.index))
		head.disabled = not s.set or t.kinds < 2
		head.custom_minimum_size = Vector2(190, 60)
		if t.lost or not t.open:
			var l := _text(line, "Подбит" if t.lost else "Ведут боты", DIM)
			l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			continue
		for i in t.seats.size():
			var p: Dictionary = t.seats[i]
			var b := _button(line, "%s\n%s" % [seat(t.id, i), p.who if p.who != "" else "свободно"], lobby.stand if p.mine else lobby.sit.bind(t.index, i), p.mine)
			b.custom_minimum_size = Vector2(210, 60)
			b.clip_text = true
			b.disabled = not p.free and not (p.mine and s.phase == "room")
			if p.who != "": b.add_theme_color_override("font_disabled_color", GOOD if p.ready else INK)


func _draw_way(w: Dictionary) -> void:
	if w.state == "asking": _text(_right, "Прошу роутер впустить друзей из интернета…", DIM)
	if w.code != "":
		_text(_right, "Код для друзей из интернета")
		var line := _row(_right, 14)
		_text(line, w.code, WARM, 36)
		var b := _button(line, "Скопировать", func() -> void: DisplayServer.clipboard_set(w.code))
		b.pressed.connect(func() -> void: b.text = "Скопировано")
	if w.state == "shut":
		_text(_right, "Через интернет пока не войти. %s." % w.why, BAD)
		_text(_right, "Что делать: в настройках роутера открой порт UDP %d на этот компьютер (%s) и продиктуй друзьям %s. Или соедините компьютеры общей виртуальной сетью и дай её адрес." % [w.port, ", ".join(w.home) if not w.home.is_empty() else "его адрес в сети", "этот код" if w.code != "" else "свой внешний адрес с портом, вот так: адрес:%d" % w.port], DIM)
	_text(_right, "В одной сети с тобой комната видна сама.%s" % (" Если нет, вот адрес: %s" % ", ".join(w.home.map(func(a: String) -> String: return "%s:%d" % [a, w.port])) if not w.home.is_empty() else ""), DIM)


# ---- what it is made of

## In the middle of the screen, or, where that is too small for it, to be rolled through.
func _page() -> Control:
	var roll := ScrollContainer.new()
	roll.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(roll)
	var mid := CenterContainer.new()
	mid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mid.size_flags_vertical = Control.SIZE_EXPAND_FILL
	roll.add_child(mid)
	return mid


func _row(box: Control, gap: int) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", gap)
	box.add_child(h)
	return h


func _column(box: Control, wide: float) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.custom_minimum_size.x = wide
	v.add_theme_constant_override("separation", 8)
	box.add_child(v)
	return v


func _text(box: Control, s: String, c := INK, px := 25) -> Label:
	var l := Label.new()
	l.text = s
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if box is VBoxContainer else TextServer.AUTOWRAP_OFF
	l.add_theme_color_override("font_color", c)
	l.add_theme_font_size_override("font_size", px)
	box.add_child(l)
	return l


func _field(box: Control, hint: String, most: int) -> LineEdit:
	var f := LineEdit.new()
	f.placeholder_text = hint
	f.max_length = most
	box.add_child(f)
	return f


## `down`: it is chosen, and shown pressed in.
func _button(box: Control, s: String, what: Callable, down := false) -> Button:
	var b := Button.new()
	b.text = s
	b.focus_mode = Control.FOCUS_NONE
	b.toggle_mode = down
	b.set_pressed_no_signal(down)
	if down: for k: String in ["font_color", "font_pressed_color", "font_hover_pressed_color"]: b.add_theme_color_override(k, WARM)
	b.pressed.connect(what)
	box.add_child(b)
	return b
