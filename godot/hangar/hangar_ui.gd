class_name HangarUi extends Control
## What lies beside the tank: its card with a leaf for every seat, the slip with all that can be done,
## the list of its rounds. The hall itself stays free: what the hand does beside the papers is for the tank.

signal fight
signal menu
signal campaign
signal desk                      ## back to the commander's table
signal foes_chosen(n: int)
signal stowed(kind: String, plan: Dictionary)     ## he has filled the racks anew; an empty plan: as usual
signal shown(kind: String)       ## the other tank has been put on the stand: the next fight is his who stands there

## Every figure here stands in data/real.json with its source, or is counted there.
const TIGER := [
	["Масса", "57 т"], ["Скорость", "45,4 км/ч на восьмой"], ["Коробка", "8 передач вперёд, 4\u00a0назад"], ["Поворот", "радиус 3,4\u00a0м на\u00a0первой, 165\u00a0м на\u00a0восьмой"],
	["Подъём", "35°"], ["Башня", "полный круг за 19\u00a0с при 2000\u00a0об/мин"], ["Орудие", "8,8 см, вниз\u00a06,5°, вверх\u00a017°"], ["Заряжание", "6–16 с, по британским испытаниям"], ["Экипаж", "5 человек"],
]
const T34 := [
	["Масса", "32 т"], ["Скорость", "48,3 км/ч на пятой передаче"], ["Коробка", "5 передач вперёд, 1 назад"], ["Подъём", "30°"], ["Башня", "до 25–30° в секунду,\nэлектропривод"], ["Орудие", "85 мм, вниз 5°, вверх 22°"], ["Экипаж", "5 человек"],
]
const SEATS := [
	["Командир", "Сидишь в башенке за наводчиком. Из закрытого танка видишь только через пять щелей с толстым стеклом, поэтому обычно стоишь в открытом люке.", "Ищешь цель, показываешь её наводчику и командуешь «Огонь!»."],
	["Наводчик", "Прицел TZF 9b приближает в 2,5 раза, дальность ставишь рукой. Педаль крутит башню от мотора, маховики доводят точно: на полный круг около 700 оборотов.", "Без мотора башню крутишь только руками."],
	["Заряжающий", "Стоишь справа от орудия, патрон длиной 87 см достаёшь из ниш по бортам. Чем дальше укладка и чем неудобнее стоит башня, тем дольше заряжаешь.", "Выбираешь снаряд: бронебойный, осколочный или подкалиберный."],
	["Мехвод", "Правишь штурвалом, смотришь вперёд через щель. Мотор тяжёлый, скорость набираешь передачами.", "Твой люк откидывается вверх и держит ствол: башня в него упрётся."],
	["Радист", "Стреляешь из курсового пулемёта через прицел KZF 2 и держишь связь.", "Твой люк тоже не даёт стволу пройти, пока открыт."],
]
const SEATS_T34 := [
	["Командир", "Сидишь слева в башне, за спиной наводчика. Вокруг головы пять щелей со стеклоблоками, в крышке башенки вращается перископ МК-4. Рядом с тобой радиостанция 9-РС: связь держишь ты сам.", "Люк башенки стволу не мешает."],
	["Наводчик", "Прицел ТШ-16 приближает в 4 раза и видит 16°. Башню крутит электромотор, точно доводят маховики: левый поворачивает башню, правый поднимает ствол.", "Своего люка у тебя нет: выходишь через командирский."],
	["Заряжающий", "Стоишь справа от пушки. 16 патронов лежат в нише башни, 4 на правой стенке, остальные в ящиках под ногами и у бортов.", "Твой люк круглый, над самой головой."],
	["Мехвод", "Два рычага, три педали, пять передач. Люк прямо перед лицом: закрыт, и дорогу видно только в два зеркальных перископа в крышке.", "С открытым люком ты не высовываешься, а смотришь в проём."],
	["Пулемётчик", "Стреляешь из курсового ДТ через прицел с полем 25°. Других приборов у тебя нет, по сторонам ты слеп.", "Своего люка нет: выходишь через люк мехвода или через люк в полу."],
]
const POSTS := ["Kommandant", "Richtschütze", "Ladeschütze", "Fahrer", "Funker"]
const AIR := [["W A S D", "лететь, куда смотришь, и сквозь броню"], ["мышь", "смотреть"], ["Пробел, Ctrl", "вверх, вниз"], ["Shift", "быстрее"], ["колесо", ""], ["правая кнопка", "приблизить"],
	["Q E   R F", "башня, ствол"], ["L", "открыть и закрыть люки"], ["T", "другой танк"], ["0–5", "сесть на место"], ["P или Esc", "вернуться"]]

var hangar: Hangar
var board: StowBoard
var card: HallCard
var list: HallList
var free := false:
	get: return hangar.free
var _title: Mark:                ## what the card in front is headed with
	get: return card.title
var _lids: HallMarks.Line:       ## and what it says of his own lid
	get: return list.lines.lids
var _tell: HallSlip
var _air: AirHint
var _n := 1
var _read := Tongue.to          ## the language it is all written in


func setup(h: Hangar) -> HangarUi:
	hangar = h
	h.said.connect(func(t: String) -> void: _tell.say(t, side()))
	return self


func side() -> String: return "de" if hangar.kind == "tiger" else "ru"


static func short(k: String) -> String:
	return {"AP": "Бронебойный", "HE": "Осколочный", "APCR": "Подкалиберный", "APHE": "Каморный", "": "Пусто"}[k]


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)      # in the tree already: without the offsets it stays a point
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	HallSheet.dragging = false
	_tell = HallSlip.new()
	add_child(_tell)
	card = HallCard.new()
	add_child(card)
	card.turned_to.connect(go)
	card.missed.connect(_past)
	list = HallList.new()
	add_child(list)
	list.missed.connect(_past)
	list.more.connect(func(way: int) -> void: foes_chosen.emit(_n + way))
	board = StowBoard.new().setup(self)
	board.visible = false
	add_child(board)
	_air = AirHint.new().setup(hangar.wing, AIR)
	_air.visible = false
	add_child(_air)
	_dress()
	resized.connect(_place)
	_place()


## All papers in the manner of the army whose tank stands there.
func _dress() -> void:
	list.write(side(), _do)
	list.rotation_degrees = 0.7 if side() == "de" else -0.6
	list.foes.put(_n)
	_air.side = side()
	_card_for()
	_tick()


func _place() -> void:
	list.position = Vector2(size.x - list.size.x - 30.0, 26.0)
	board.position = Vector2(28.0, (size.y - board.size.y) * 0.5)


## The hand was on bare paper, or behind it: that is for the tank.
func _past(e: InputEventMouse) -> void:
	if not board.visible: hangar.input(e)


func _do(what: String) -> void:
	match what:
		"fight":
			stow(false)
			fight.emit()
		"campaign":
			stow(false)
			campaign.emit()
		"racks": stow(not board.visible)
		"fly": fly(true)
		"lids": hangar.turn_lid()
		"out": hangar.look_out(not hangar.up)
		"other":
			hangar.stand("t34" if hangar.kind == "tiger" else "tiger")
			shown.emit(hangar.kind)
			_dress()
			if board.visible: board.fill()
		"menu": menu.emit()
		"desk":
			fly(false)
			stow(false)
			desk.emit()


## How many of them the next fight has.
func count(n: int) -> void:
	_n = n
	if list and list.foes: list.foes.put(n)


## The page of the racks, with the tank looked into beside it.
func stow(on: bool) -> void:
	if on == board.visible: return
	if on: fly(false)
	board.visible = on
	card.visible = not on
	list.lines.racks.pick(on)
	_tell.beside = board.position.x + board.size.x if on else 0.0
	if on: board.fill()
	else:
		board.done()
		hangar.show_bin("")
		_card_for()


func fly(on: bool) -> void:
	if on == hangar.free: return
	if on: stow(false)
	hangar.fly(on)
	for c: Control in [card, list]: c.visible = not on
	_air.visible = on
	if DisplayServer.get_name() != "headless": Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if on else Input.MOUSE_MODE_VISIBLE
	if not on: _card_for()


func go(s: int) -> void:
	var was := hangar.kind
	fly(false)
	stow(false)
	hangar.go(s)
	if hangar.kind != was: _dress()          # without its inside the T-34 has made room for the other
	_card_for()


## The leaf of the seat he sits in; -1 the one of the tank.
func _card_for() -> void:
	var s := hangar.seat
	var tiger := hangar.kind == "tiger"
	var seats: Array = SEATS if tiger or not hangar.has_inside() else SEATS_T34
	var w := {"tabs": PackedStringArray(["Снаружи"] + seats.map(func(q: Array) -> String: return q[0]))}
	if s < 0:
		w.title = "Tiger 131" if tiger else "Т-34-85"
		w.under = "Betr.: Zustandsbericht\n(что это за танк)" if tiger else "Формуляр: что это за танк"
		w.rows = TIGER if tiger else T34
		w.note = "Числа из документов и отчётов об испытаниях." if tiger else "Числа из руководства по матчасти. Снаружи это № 340 из музея в Кубинке, внутри танк по руководству 1945 года."
	else:
		w.title = seats[s][0]
		w.under = "%s. Место %d" % [POSTS[s], s + 1] if tiger else "Танк Т-34-85. Место %d" % (s + 1)
		w.says = seats[s][1]
		w.more = seats[s][2]
		w.keys = Array(Hud.hands(hangar.kind, s).split("·")).map(func(x: String) -> String: return x.strip_edges())
	card.write(hangar.kind, s, w)


## What the slip says of the lids and of the other tank.
func _tick() -> void:
	var tiger := hangar.kind == "tiger"
	var own := hangar.own_lid()
	var l: Dictionary = list.lines
	if hangar.seat == Hangar.OUTSIDE: l.lids.change("Закрыть люки" if hangar.lids else "Открыть люки", "L")
	else: l.lids.change("Своего люка нет" if own == "" else "Закрыть свой люк" if hangar.tank.hatches.want[own] > 0.5 and not hangar.up else "Сесть, люк открыт" if hangar.up else "Открыть свой люк", "L")
	l.lids.can(hangar.seat == Hangar.OUTSIDE or own != "")
	l.out.can(hangar.can_look_out(), true)
	l.out.change(("Закрыть люк" if hangar.up else "Открыть люк") if not tiger and hangar.seat == Player.Seat.DRIVER else "Сесть вниз" if hangar.up else "Высунуться из люка", "O")
	l.other.change("Показать Т-34-85" if tiger else "Вернуть Tiger 131", "T")


func _process(_dt: float) -> void:
	if _read != Tongue.to:
		_read = Tongue.to
		_dress()
		if board.visible: board.fill()
	_tick()
	if hangar.free: _air.note = "Внутри Т-34-85 пусто: нет файла с его нутром" if not hangar.has_inside() and Fly.near_to(hangar.cam.global_position, [hangar.tank]) > 0.97 else ""


func input(e: InputEvent) -> void:
	if e is InputEventMouseButton: HallSheet.dragging = e.is_pressed() and (e as InputEventMouseButton).button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE]
	if not (e is InputEventKey and e.is_pressed() and not e.is_echo()):
		if not board.visible: hangar.input(e)
		elif e is InputEventKey and e.is_pressed(): board.key(e as InputEventKey)
		return
	var k := e as InputEventKey
	if k.alt_pressed or k.meta_pressed: return      # he is on his way to another window
	if board.visible and board.key(k): return
	match k.physical_keycode:
		KEY_B: _do("racks")
		KEY_K: _do("campaign")
		KEY_0, KEY_1, KEY_2, KEY_3, KEY_4, KEY_5: go(k.physical_keycode - KEY_1)
		KEY_P: fly(not hangar.free)
		KEY_C: if card.visible: card.put_away(not HallCard.away)
		KEY_TAB: _do("desk")
		KEY_MINUS, KEY_KP_SUBTRACT: foes_chosen.emit(_n - 1)
		KEY_EQUAL, KEY_KP_ADD: foes_chosen.emit(_n + 1)
		KEY_L: if list.lines.lids.usable: _do("lids")
		KEY_O: if list.lines.out.usable: _do("out")
		KEY_T: _do("other")
		KEY_ENTER, KEY_KP_ENTER:
			if list.visible: list.strike()
			else: _do("fight")
