class_name Menu extends Control
## Esc: stop, change what matters, go on.

signal go_on
signal again
signal home
signal changed
signal free
signal other                ## the other way to the video card is wanted

const MOST := 5
const FILE := "user://settings.cfg"
var sens := 1.0
var sound := 0.8
var quality := 2            ## 0 fast, 1 middle, 2 best
var show_fps := true
var tank := "tiger"         ## which of the two is ours in the next fight; the other one is the enemy
var foes := 1               ## how many stand against us there
var shake := 1.0            ## how much of the jolts the eye is given
var ring := 1.0             ## deafness and ringing after a hit: for those whose ears ring anyway
var flash := true           ## the white flash of a round coming in
var racks := {}             ## tank -> what lies where in it (Stowage.laid) and "gun"; a tank that is not in it is filled as usual
var films := 0              ## the kill cam: after every tank, only at the end, never
var night := 5.0            ## s it stays dark after the death of the man who is played
var own_film := true        ## then he sees what killed him
var driver := 1             ## how the picture gets to the card: Vulkan, or DirectX 12 (the first choice: under Vulkan the card's driver fell over three times); from the next start
var nick := ""              ## what the others see him by when they play together
var done := {}               ## the campaign: chapter -> {side: which end he came to}
var speech := 0            ## the crew speaks as it did (German in the Tiger, Russian in the T-34), always Russian, or only in letters
var _head: Label
var _again: Button
var _home: Button
var _free: Button
var _foes: OptionButton


func _init() -> void:
	var c := ConfigFile.new()
	if c.load(FILE) == OK:
		sens = c.get_value("a", "sens", sens)
		sound = c.get_value("a", "sound", sound)
		quality = c.get_value("a", "quality", quality)
		show_fps = c.get_value("a", "fps", show_fps)
		speech = c.get_value("a", "speech", speech)
		nick = str(c.get_value("a", "nick", nick))
		foes = clampi(c.get_value("a", "foes", foes), 1, MOST)
		tank = "t34" if c.get_value("a", "tank", tank) == "t34" else "tiger"
		shake = c.get_value("a", "shake", shake)
		ring = c.get_value("a", "ring", ring)
		flash = c.get_value("a", "flash", flash)
		films = c.get_value("a", "films", films)
		night = clampf(c.get_value("a", "night", night), 0.0, 15.0)
		own_film = c.get_value("a", "own_film", own_film)
		driver = c.get_value("a", "driver", driver)
		var r: Variant = c.get_value("a", "racks", {})
		if r is Dictionary: racks = r
		var d: Variant = c.get_value("a", "done", {})
		if d is Dictionary: done = d


func save() -> void:
	var c := ConfigFile.new()
	c.set_value("a", "sens", sens)
	c.set_value("a", "sound", sound)
	c.set_value("a", "quality", quality)
	c.set_value("a", "fps", show_fps)
	c.set_value("a", "speech", speech)
	c.set_value("a", "nick", nick)
	c.set_value("a", "foes", foes)
	c.set_value("a", "tank", tank)
	c.set_value("a", "shake", shake)
	c.set_value("a", "ring", ring)
	c.set_value("a", "flash", flash)
	c.set_value("a", "films", films)
	c.set_value("a", "night", night)
	c.set_value("a", "own_film", own_film)
	c.set_value("a", "driver", driver)
	c.set_value("a", "racks", racks)
	c.set_value("a", "done", done)
	c.save(FILE)
	changed.emit()


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)      # in the tree already: without the offsets it stays a point
	process_mode = Node.PROCESS_MODE_ALWAYS
	var skin := Theme.new()
	skin.default_font = load("res://ui/PTSansNarrow-Regular.ttf")
	skin.default_font_size = 26
	theme = skin
	var shade := ColorRect.new()
	shade.color = Color(0.02, 0.025, 0.02, 0.72)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	var mid := CenterContainer.new()
	mid.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(mid)
	var box := VBoxContainer.new()
	box.custom_minimum_size.x = 520
	box.add_theme_constant_override("separation", 11)
	mid.add_child(box)
	var head := Label.new()
	_head = head
	head.add_theme_font_override("font", load("res://ui/PTSansNarrow-Bold.ttf"))
	head.add_theme_font_size_override("font_size", 48)
	box.add_child(head)
	_button(box, "Продолжить", func() -> void: go_on.emit())
	_free = _button(box, "Осмотреться свободной камерой (P)", func() -> void: free.emit())
	_again = _button(box, "Новый бой", func() -> void: again.emit())
	_home = _button(box, "В ангар", func() -> void: home.emit())
	_slider(box, "Чувствительность мыши", 0.2, 3.0, sens, func(v: float) -> void: sens = v)
	_slider(box, "Тряска при выстреле, попадании и на ходу", 0.0, 2.0, shake, func(v: float) -> void: shake = v)
	_slider(box, "Глухота и звон в ушах после попадания", 0.0, 1.0, ring, func(v: float) -> void: ring = v)
	_slider(box, "Громкость", 0.0, 1.0, sound, func(v: float) -> void: sound = v)
	_slider(box, "Чёрный экран после гибели: %s с", 0.0, 15.0, night, func(v: float) -> void: night = v, 0.5)
	_foes = _choice(box, "Врагов в следующем бою", range(1, MOST + 1).map(func(n: int) -> String: return str(n)), foes - 1, func(i: int) -> void: foes = i + 1)
	_choice(box, "Графика", ["Быстрая", "Средняя", "Лучшая"], quality, func(i: int) -> void: quality = i)
	if OS.get_name() == "Windows": _choice(box, "Видеодвижок (игра перезапустится)", ["Vulkan", "DirectX 12"], driver, func(i: int) -> void:
		driver = i
		other.emit.call_deferred())
	_choice(box, "Повтор подбитых танков", ["После каждого танка", "Только в конце боя", "Выключен"], films, func(i: int) -> void: films = i)
	_choice(box, "Экипаж говорит", ["На своём языке", "По-русски", "Только текстом"], speech, func(i: int) -> void: speech = i)
	var w := CheckButton.new()
	w.text = "Белая вспышка при пробитии"
	w.button_pressed = flash
	w.toggled.connect(func(on: bool) -> void:
		flash = on
		save())
	box.add_child(w)
	var d := CheckButton.new()
	d.text = "После гибели показывать, что тебя убило"
	d.button_pressed = own_film
	d.toggled.connect(func(on: bool) -> void:
		own_film = on
		save())
	box.add_child(d)
	var f := CheckButton.new()
	f.text = "Показывать кадры в секунду"
	f.button_pressed = show_fps
	f.toggled.connect(func(on: bool) -> void:
		show_fps = on
		save())
	box.add_child(f)
	_button(box, "Выйти из игры", func() -> void: get_tree().quit())


func choose_foes(n: int) -> void:
	foes = clampi(n, 1, MOST)
	_foes.selected = foes - 1
	save()


## In a fight it is a pause; in the hangar there is nothing to go back to but the hangar.
## Among others it is no pause: they fight on.
func show_for(fight: bool, others := false, host := false) -> void:
	_head.text = "Бой продолжается" if fight and others else "Пауза" if fight else "Настройки"
	_again.visible = fight and not others
	_free.visible = fight and not others
	_home.visible = fight
	_home.text = "Закончить бой для всех" if host else "Выйти из боя" if others else "В ангар"


func _button(box: Control, text: String, what: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size.y = 52
	b.pressed.connect(what)
	box.add_child(b)
	return b


func _choice(box: Control, text: String, list: Array, now: int, what: Callable) -> OptionButton:
	var row := HBoxContainer.new()
	box.add_child(row)
	var l := Label.new()
	l.text = text
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(l)
	var o := OptionButton.new()
	for s: String in list: o.add_item(s)
	o.selected = now
	o.custom_minimum_size.x = 250
	o.item_selected.connect(func(i: int) -> void:
		what.call(i)
		save())
	row.add_child(o)
	return o


func _slider(box: Control, text: String, lo: float, hi: float, now: float, what: Callable, notch := 0.05) -> void:
	var l := Label.new()
	var tell := func(v: float) -> void: l.text = text % String.num(v, 1).replace(".", ",") if "%s" in text else text
	tell.call(now)
	box.add_child(l)
	var s := HSlider.new()
	s.min_value = lo
	s.max_value = hi
	s.step = notch
	s.value = now
	s.value_changed.connect(func(v: float) -> void:
		what.call(v)
		tell.call(v)
		save())
	box.add_child(s)
