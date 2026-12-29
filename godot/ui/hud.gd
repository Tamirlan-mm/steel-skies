class_name Hud extends Control
## What the player reads, in Russian: the glasses of his seat, the instruments that hang
## before it, and what the others call out. Nothing here a man in that seat could not know:
## no mark on the enemy, no measured range, no seconds to the next round.

const INK := Color(0.93, 0.92, 0.86)
const DIM := Color(0.93, 0.92, 0.86, 0.78)
const GOOD := Color(0.66, 0.86, 0.5)
const WARM := Color(1.0, 0.76, 0.3)
const BAD := Color(1.0, 0.42, 0.32)
const PLATE := Color(0.05, 0.055, 0.05, 0.62)
const SEATS := ["Командир", "Наводчик", "Заряжающий", "Мехвод", "Радист"]
const MEN := [["commander", "К"], ["gunner", "Н"], ["loader", "З"], ["driver", "М"], ["radio", "Р"]]
## what the hands do in each seat, as shown on the top line
const HANDS := [
	"T или нажать колёсико — показать цель наводчику   ·   левая кнопка — «Огонь!»   ·   правая — бинокль   ·   M — карта   ·   O — высунуться или сесть, крутить колёсико — выше и ниже   ·   L — открыть или закрыть люк, не высовываясь",
	"мышь — башня и орудие   ·   колесо — дальность, B — шкала пулемёта   ·   левая кнопка — выстрел   ·   Пробел — пулемёт   ·   правая — приблизить   ·   Shift — от прицела",
	"точка в центре — твоя рука   ·   левая кнопка — открыть укладку, взять снаряд, дослать в ствол   ·   посмотри вниз — нагнёшься к укладкам   ·   O — высунуться из люка, колесо — выше и ниже   ·   L — открыть люк, не высовываясь",
	"W A S D — ехать   ·   E и Q — передача выше и ниже   ·   R — переключать сам   ·   O — высунуться из люка, только стоя, колесо — выше и ниже   ·   L — открыть люк, не высовываясь",
	"мышь — курсовой пулемёт   ·   левая кнопка — очередь   ·   правая — приблизить   ·   Shift — от прицела   ·   O — высунуться из люка, колесо — выше и ниже   ·   L — открыть люк, не высовываясь",
]
## where the T-34's differ
const HANDS_T34 := {
	2: "точка в центре — твоя рука   ·   левая кнопка — открыть ящик, взять снаряд, дослать в ствол   ·   посмотри вниз — нагнёшься к ящикам на полу   ·   O — высунуться из люка, колесо — выше и ниже   ·   L — открыть люк, не высовываясь",
	3: "W A S D — ехать   ·   E и Q — передача выше и ниже   ·   R — переключать сам   ·   O или L — люк перед лицом: с открытым видно дорогу и можно ехать",
	4: "мышь — курсовой пулемёт   ·   левая кнопка — очередь   ·   правая — приблизить   ·   Shift — от прицела   ·   своего люка на этом месте нет",
}
const HELP := [
	["1 2 3 4 5", "сесть: командир, наводчик, заряжающий, мехвод, %s"], ["C", "следующее место"], ["Место убитого", "нажми его цифру дважды: пересядешь туда, это время"],
	["W A S D", "ехать и поворачивать, с любого места"], ["O", "высунуться из своего люка и сесть; колесо — выше и ниже"], ["L", "только свой люк: открыть или закрыть, сидя внутри"],
	["Командир: T", "показать наводчику, куда навести"], ["левая кнопка", "«Огонь!»: он выстрелит, как наведёт"], ["правая кнопка", "бинокль, на шкале тысячные"], ["M", "карта и карандаш: красный и синий"],
	["Наводчик: мышь", "%s и маховики: башня идёт за рукой"], ["колесо", "дальность на прицеле, шаг 50 м, с Ctrl 25 м"], ["левая кнопка", "выстрел, Пробел — пулемёт"], ["B", "шкала пулемёта в прицеле"],
	["Заряжающий", "сам берёт снаряд: точка на %s"], ["левая кнопка", "взять снаряд, дослать в ствол"], ["Ещё снаряды", "%s"],
	["Мехвод: E, Q", "передача выше, ниже; R — переключать сам"], ["Z X V", "следующий снаряд: бронебойный, осколочный, %s"],
	["Приборы", "%s"], ["", "%s"],
	["F  H  G", "огнетушитель, аптечка, дым"], ["P", "пауза и свободная камера: летай и смотри; T — время"], ["F1, Esc", "эта подсказка, меню"],
]
## what goes into the gaps above, tank by tank
const OWN := {
	"tiger": ["радист", "педаль", "крышку, на снаряд, на казённик", "слева — разверни башню, люк в полу, короб у мехвода", "подкалиберный", "мехвод: щиток справа, курс слева; наводчик: часы башни", "командир: взгляд круто вверх — кольцо с часами башни"],
	"t34": ["пулемётчик", "электромотор", "снаряд или ящик, на казённик", "16 в нише башни, 4 на стенке, 40 внизу", "каморный", "мехвод: щитки слева и справа; наводчик: указатель на погоне", "командир: щели башенки и перископ в её крышке"],
}
const RANGING := {
	"tiger": ["Дальность меряют по треугольникам: от вершины до вершины 4 тысячных.", "Т-34 шириной 3 м: занял 6 тысячных — 500 м, 4 — 750 м,", "3 — 1000 м, 2 — 1500 м. Боком он вдвое длиннее, и цифры вдвое больше.", "Поставь дальность колесом, наведи вершину большого треугольника."],
	"t34": ["Дальность меряют по угольникам и штрихам: между соседними 4 тысячных.", "«Тигр» шириной 3,7 м: занял 7 тысячных — 500 м, 5 — 700 м,", "4 — 900 м, 3 — 1200 м, 2 — 1800 м. Боком он в полтора раза длиннее.", "Поставь дальность колесом, наведи вершину среднего угольника."],
}
const RULE := {"tiger": "Т-34 шириной 3 м:  6 тысячных — 500 м   ·   4 — 750   ·   3 — 1000   ·   2 — 1500", "t34": "«Тигр» шириной 3,7 м:  7 тысячных — 500 м   ·   5 — 700   ·   4 — 900   ·   3 — 1200   ·   2 — 1800"}

var battle: Battle
var player: Player
var help := true
var feed: Array = []        ## [text, colour, age]
var result := ""
var task := ""              ## what he has been told to do, in the campaign
var next := "Enter — новый бой"
var _task_t := -1.0
var fade := 0.0
var fps := 0.0
var show_fps := false
var bare := false           ## only the glasses, for clean pictures
var _r: Font = load("res://ui/PTSansNarrow-Regular.ttf")
var _b: Font = load("res://ui/PTSansNarrow-Bold.ttf")
var _hurt := 0.0
var _sheet: Array = []      ## HELP with its gaps filled
var _u := 1.0
var _copy: BackBufferCopy
var _daze: ColorRect        ## his eyes after a blow, over the glass and under the letters


func setup(b: Battle) -> Hud:
	battle = b
	player = b.player
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.said.connect(say)
	var gaps: Array = OWN[b.own.id].duplicate()
	for row: Array in HELP: _sheet.append([row[0], row[1] % gaps.pop_front() if "%s" in row[1] else row[1]])
	add_child(Optic.new().setup(player))
	_copy = BackBufferCopy.new()
	_copy.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT
	_copy.show_behind_parent = true
	add_child(_copy)
	_daze = ColorRect.new()
	_daze.show_behind_parent = true
	_daze.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_daze.set_anchors_preset(Control.PRESET_FULL_RECT)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/daze.gdshader")
	_daze.material = m
	add_child(_daze)
	return self


func order(what: String) -> void:
	task = what
	_task_t = 22.0


static func hands(id: String, s: int) -> String:
	return HANDS_T34.get(s, HANDS[s]) if id == "t34" else HANDS[s]


## The same just now: with the map in his hands the mouse and the keys are for that.
func _now() -> String:
	return player.chart.words() if player.chart.on else hands(battle.own.id, player.seat)


static func seat_name(id: String, s: int) -> String:
	return "Пулемётчик" if id == "t34" and s == Player.Seat.RADIO else SEATS[s]


func say(text: String, tone := "plain") -> void:
	feed.push_front([text, {"good": GOOD, "bad": BAD, "warn": WARM}.get(tone, INK), 0.0, {"bad": 2, "warn": 1, "good": 1}.get(tone, 0)])
	if feed.size() > 9:                       # the least weighty goes, of those alike the oldest
		var drop := feed.size() - 1
		for i in range(feed.size() - 1, 0, -1): if feed[i][3] < feed[drop][3]: drop = i
		feed.remove_at(drop)
	if tone == "bad": _hurt = 1.0


func _process(dt: float) -> void:
	_hurt = maxf(0.0, _hurt - dt * 1.4)
	_task_t -= dt
	var k := player.shock
	var white := k.blaze if player.dazzle else k.blaze * 0.25
	_daze.visible = battle.onlooker == null and (k.daze > 0.02 or white > 0.01 or k.after > 0.0 or k.lids > 0.0 or k.blur > 0.0004)
	_copy.visible = _daze.visible
	if _daze.visible:
		var m := _daze.material as ShaderMaterial
		for a: Array in [["daze", k.daze], ["blaze", white], ["after", k.after], ["spot", k.spot], ["lids", k.lids], ["blur", k.blur], ["smear", player.thrown * k.smear], ["aspect", size.x / size.y]]: m.set_shader_parameter(a[0], a[1])
	for i in range(feed.size() - 1, -1, -1):
		feed[i][2] += dt
		if feed[i][2] > 7.0: feed.remove_at(i)
	if dt > 0.0: fps = lerpf(fps, Engine.time_scale / dt, 0.05)
	queue_redraw()


func _text(at: Vector2, s: String, size_ := 20, c := INK, bold := false, mid := 0) -> float:
	var f := _b if bold else _r
	var px := int(size_ * _u)
	var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	var p := at - Vector2(w * 0.5 * mid, 0)
	draw_string(f, p + Vector2(1, 1.5) * _u, s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(0, 0, 0, 0.75 * c.a))
	draw_string(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, c)
	return w


func _on_screen(p: Vector3) -> Vector2:
	if player.cam.is_position_behind(p): return Vector2.INF
	return player.cam.unproject_position(p)


func _draw() -> void:
	if battle == null or bare: return
	_u = size.y / 1080.0
	if battle.onlooker != null:           # outside there are no instruments, only words
		_feed()
		if result != "": _end()
		elif help: _help()
		if not battle.over: _text(Vector2(size.x * 0.5, size.y - 34 * _u), "Свои ещё в бою. %s, Esc — в ангар" % next, 24, DIM, false, 1)
		return
	var t := battle.own
	var night := player.dark()
	if player.dead >= 0.0:                # the dead read nothing
		draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, night))
		return
	if night > 0.0:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.012, 0.01, 0.01, night))
		_text(size * Vector2(0.5, 0.46), _why(t), 34, Color(INK, night), true, 1)
	if player.sight and night <= 0.0 and player.seat == Player.Seat.GUNNER: _pedal(t)
	if _hurt > 0.0:
		var e := Color(0.6, 0.06, 0.02, _hurt * 0.4)
		var no := Color(e.r, e.g, e.b, 0)
		var w := size.x * 0.2
		draw_polygon([Vector2.ZERO, Vector2(w, 0), Vector2(w, size.y), Vector2(0, size.y)], [e, no, no, e])
		draw_polygon([Vector2(size.x - w, 0), Vector2(size.x, 0), size, Vector2(size.x - w, size.y)], [no, e, e, no])
	if player.seat == Player.Seat.GUNNER and t.alive() and night <= 0.0: _range()
	if player.works(): _dot()
	_state(t)
	_ammo(t)
	_feed()
	_top()
	_orders()
	if help and result == "": _help()
	elif battle.clock < 40.0: _text(Vector2(size.x - 24 * _u, 40 * _u), "F1 — управление", 19, DIM, false, 2)
	if result != "": _end()


## What stands in the dark.
func _why(t: Tank) -> String:
	var me: String = Player.ROLES[player.seat]
	if not t.vitals.staffed(me) and t.vitals.moving(me) < 0.0: return "Ты убит: %s" % battle.man(me)
	for s: Dictionary in t.vitals.swaps:
		if s.from == me: return "Пересаживаешься на место: %s · ещё %d с" % [battle.man(s.to), ceili(t.vitals.swap_left(s))]
	return "Теперь ты %s" % battle.man(me)


# ---- aiming

func _tri(a: Vector2, b: Vector2, c: Vector2, col: Color) -> void:
	draw_primitive(PackedVector2Array([a, b, c]), PackedColorArray([col, col, col]), PackedVector2Array())


## How far the pedal is down: the turret still has this way to go.
func _pedal(t: Tank) -> void:
	var c := size * 0.5
	var off := wrapf(player.lay.x - t.turret_yaw, -PI, PI)
	if absf(off) <= 0.006: return
	var way := -signf(off)
	for k in 1 + int(absf(off) / Player.LEAD * 3.99):
		var at := c + Vector2(way * (size.y * 0.79 + k * 20 * _u), 0)
		_tri(at + Vector2(way * 13, 0) * _u, at + Vector2(0, -13) * _u, at + Vector2(0, 13) * _u, WARM)


## The loader's hand: a dot, and what the left button does there.
func _dot() -> void:
	var c := size * 0.5
	var h := player.hands
	var can := h.what != "" and h.what != "none"
	draw_circle(c, (6.5 if can else 4.0) * _u, Color(0, 0, 0, 0.55), true, -1.0, true)
	draw_circle(c, (4.5 if can else 2.5) * _u, WARM if can else INK, true, -1.0, true)
	if can: draw_arc(c, 13 * _u, 0, TAU, 40, WARM, 1.6 * _u, true)
	if h.hint == "": return
	var w := _r.get_string_size(h.hint, HORIZONTAL_ALIGNMENT_LEFT, -1, int(23 * _u)).x
	draw_rect(Rect2(c.x - w * 0.5 - 12 * _u, c.y + 34 * _u, w + 24 * _u, 36 * _u), PLATE)
	_text(c + Vector2(0, 59 * _u), h.hint, 23, INK if can else DIM, false, 1)


func _range() -> void:
	var y := size.y - 60 * _u
	var c := size.x * 0.5
	var s := "На прицеле, пулемёт: %d м" % int(player.mg_hand) if player.on_mg else "На прицеле %d м" % int(player.hand)
	var w := _b.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, int(30 * _u)).x
	draw_rect(Rect2(c - w * 0.5 - 16 * _u, y - 31 * _u, w + 32 * _u, 42 * _u), PLATE)
	_text(Vector2(c, y), s, 30, INK, true, 1)
	draw_rect(Rect2(c - 330 * _u, y + 14 * _u, 660 * _u, 34 * _u), PLATE)
	_text(Vector2(c, y + 38 * _u), RULE[battle.own.id], 18, DIM, false, 1)


## The task, for a while after it was given and whenever he looks at the page of keys.
func _orders() -> void:
	if task == "" or result != "" or _task_t < 0.0 and not help: return
	var a := 1.0 if help else clampf(_task_t / 2.0, 0.0, 1.0)
	var s := "Задача: " + task
	var w := _b.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, int(27 * _u)).x
	var at := Vector2(size.x * 0.5, size.y * 0.135)
	draw_rect(Rect2(at.x - w * 0.5 - 20 * _u, at.y - 34 * _u, w + 40 * _u, 48 * _u), Color(PLATE, PLATE.a * a))
	_text(at, s, 27, Color(WARM, a), true, 1)


# ---- the tank

func _state(t: Tank) -> void:
	var x := 28.0 * _u
	var y := size.y - 196 * _u
	var v := t.vitals
	draw_rect(Rect2(x - 10 * _u, y - 34 * _u, 318 * _u, 208 * _u), PLATE)
	if player.seat == Player.Seat.DRIVER:
		# the dials hang before the driver and nobody else
		var red: float = float(t.spec.engine.max) - (350.0 if t.id == "tiger" else 60.0)
		_text(Vector2(x, y), "%d км/ч" % int(roundf(absf(t.speed) * 3.6)), 32, INK, true)
		var gear := "нейтраль" if t.gear == 0 else ("%d-я" % t.gear if t.gear > 0 else "назад %d-я" % -t.gear)
		if t.orders.gear > 0: gear += ", рычаг на %d" % t.orders.gear
		_text(Vector2(x + 118 * _u, y - 2 * _u), gear, 20, DIM)
		draw_rect(Rect2(x, y + 12 * _u, 200 * _u, 5 * _u), Color(1, 1, 1, 0.14))
		draw_rect(Rect2(x, y + 12 * _u, 200 * _u * clampf(t.rpm, 0, 1), 5 * _u), BAD if t.revs > red else INK)
		_text(Vector2(x + 210 * _u, y + 20 * _u), "%d об" % int(snappedf(t.revs, 50.0)), 18, BAD if t.revs > red else DIM)
	else: _text(Vector2(x, y), seat_name(t.id, player.seat), 30, INK, true)
	# the crew
	for i in MEN.size():
		var role: String = MEN[i][0]
		if not v.crew.has(role): continue
		var h: float = v.crew[role]
		var at := Vector2(x + (18 + i * 44) * _u, y + 50 * _u)
		var col := BAD if h <= 0.0 else WARM if h < 0.75 else INK
		draw_circle(at, 17 * _u, Color(0, 0, 0, 0.45))
		if h > 0.0: draw_arc(at, 17 * _u, -PI / 2, -PI / 2 + TAU * h, 32, col, 3 * _u, true)
		_text(at + Vector2(0, 7 * _u), ("П" if i == 4 and t.id == "t34" else MEN[i][1]) if h > 0.0 else "–" if v.gone.get(role, "") == "left" else "+" if v.gone.get(role, "") == "down" else "×", 21, col, true, 1)
		if h > 0.0 and v.bleeds.has(role): draw_circle(at + Vector2(13, -13) * _u, 5 * _u, BAD)          # he is losing blood
	# where the turret points, seen from above
	var c := Vector2(x + 268 * _u, y + 60 * _u)
	draw_set_transform(c, 0.0, Vector2(_u, _u))
	draw_rect(Rect2(-11, -20, 22, 40), DIM, false, 2.0)
	draw_circle(Vector2.ZERO, 8, INK)
	draw_line(Vector2.ZERO, Vector2(-sin(t.turret_yaw), -cos(t.turret_yaw)) * 32.0, INK, 3.0)
	draw_set_transform(Vector2.ZERO)
	# broken things and what is being done about them
	var line := y + 100 * _u
	if v.burning:
		_text(Vector2(x, line), "Пожар! F — огнетушитель (%d)" % v.kit.fpe, 21, BAD, true)
		line += 25 * _u
	var lost: Array = v.works.losses() if t.alive() else []
	_losses(lost, Vector2(x, y - 48 * _u))
	if v.repairing != "": _text(Vector2(x, line), "Чиним: %s, ещё %d с" % [v.works.named_unit(v.repairing).left(24), int(snappedf(v.repair_seconds() + 2.0, 5.0))], 20, WARM)
	elif not lost.is_empty(): _text(Vector2(x, line), "Повреждений: %d" % lost.size(), 20, BAD)
	elif t.fumes.toll(0.0).warn and t.alive():
		_text(Vector2(x, line), "Дым и газы: экипаж работает на %d %% медленнее" % roundi((1.0 - t.fumes.toll(0.0).hands) * 100.0), 20, BAD)
	elif t.fumes.co > 300.0 and t.alive():
		_text(Vector2(x, line), "Пороховые газы: %d ppm" % int(t.fumes.co) + ("" if t.hatches.count() > 0 else ". Открой люк (L)"), 20, WARM)
	elif not t.alive(): _text(Vector2(x, line), "Танк брошен", 20, BAD)
	elif not v.burning: _text(Vector2(x, line), "Танк исправен", 20, DIM)
	_text(Vector2(x, y + 160 * _u), "F огнетушитель %d · H аптечка %d · G дым %d" % [v.kit.fpe, v.kit.firstAid, v.kit.smoke], 17, DIM)


## What is out of order, over the plate: the thing, the part to blame, and what is left to do.
func _losses(lost: Array, from: Vector2) -> void:
	if lost.is_empty(): return
	lost.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.bad > b.bad)
	var rows := lost.slice(0, 5)
	var h := 0.0
	var w := 0.0
	for l: Dictionary in rows:
		h += (46.0 if l.do != "" else 26.0) * _u
		w = maxf(w, maxf(_b.get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, int(20 * _u)).x, _r.get_string_size(l.do, HORIZONTAL_ALIGNMENT_LEFT, -1, int(17 * _u)).x))
	if lost.size() > rows.size(): h += 24.0 * _u
	draw_rect(Rect2(from.x - 10 * _u, from.y - h - 8 * _u, w + 24 * _u, h + 14 * _u), PLATE)
	var y := from.y - h + 14 * _u
	for l: Dictionary in rows:
		_text(Vector2(from.x, y), l.text, 20, BAD if l.bad > 1 else WARM if l.bad > 0 else DIM, true)
		if l.do != "": _text(Vector2(from.x, y + 20 * _u), l.do, 17, INK)
		y += (46.0 if l.do != "" else 26.0) * _u
	if lost.size() > rows.size(): _text(Vector2(from.x, y), "и ещё %d" % (lost.size() - rows.size()), 17, DIM)


func _ammo(t: Tank) -> void:
	var w := 268.0 * _u
	var x := size.x - w - 28 * _u
	var y := size.y - 196 * _u
	draw_rect(Rect2(x - 10 * _u, y - 34 * _u, w + 20 * _u, 208 * _u), PLATE)
	var i := 0
	for k: String in player.rounds:
		var on := t.shell == k                       # in the gun, or on its way there
		var then_ := t.orders.shell == k and not on
		var at := Vector2(x, y + i * 40 * _u)
		var n: int = t.ammo.get(k, 0)
		var col := INK if on else DIM
		if on: draw_rect(Rect2(at + Vector2(-4, -26) * _u, Vector2(w + 8 * _u, 36 * _u)), Color(1, 1, 1, 0.13))
		if then_: draw_rect(Rect2(at + Vector2(-4, -26) * _u, Vector2(w + 8 * _u, 36 * _u)), WARM, false, 1.5 * _u)
		_text(at, "ZXV"[i], 22, WARM if on or then_ else DIM, true)
		_text(at + Vector2(24, -3) * _u, Spec.ROUNDS[k], 20, col, on)
		if then_ or on and t.chambered(): _text(at + Vector2(w - 40 * _u, -4 * _u), "следующий" if then_ else "в стволе", 16, WARM if then_ else GOOD, false, 2)
		_text(at + Vector2(w, 0), str(n), 24, col if n > 0 else BAD, true, 2)
		i += 1
	var by := y + 100 * _u
	var ready := t.can_fire()
	var why := "Заряжено"
	if not ready:
		if not t.vitals.works.gun_ok: why = "Пушка не стреляет"
		elif not t.vitals.staffed("gunner"): why = "Наводчика нет"
		elif t.ammo.get(t.shell, 0) <= 0: why = "Снаряды этого вида кончились"
		elif t.loader != null and t.loader.by_hand: why = "Снаряд в руках: к казённику" if t.loader.hands != "" else "Казённик пуст: заряжай"
		else: why = "Заряжаю…"
	_text(Vector2(x, by + 32 * _u), why, 21, GOOD if ready else WARM, true)
	_text(Vector2(x, by + 58 * _u), "Патронов к пулемётам %d" % t.mg_ammo, 17, DIM)


func _feed() -> void:
	var y := size.y * 0.2
	for m: Array in feed:
		var c: Color = m[1]
		c.a = clampf((7.0 - m[2]) / 1.5, 0.0, 1.0)
		_text(Vector2(size.x * 0.5, y), m[0], 25, c, true, 1)
		y += 32 * _u


func _top() -> void:
	var x := 28.0 * _u
	# light paint behind the letters, when he looks about inside
	if not help and not player.sight and not player.glasses():
		var n: int = _now().split("·").size()
		draw_rect(Rect2(Vector2(14, 12) * _u, Vector2(600, 62 + n * 25) * _u), Color(0.03, 0.035, 0.03, 0.5 if player.inside() else 0.25))
	for i in 5:
		var on := i == player.seat
		var alive: float = battle.own.vitals.crew.get(MEN[i][0], 1.0)
		var how: String = battle.own.vitals.gone.get(MEN[i][0], "")
		var left_: bool = how == "left"
		var col := (Color(DIM, 0.45) if left_ else BAD) if alive <= 0.0 else INK if on else DIM
		var what := "" if alive > 0.0 else " пусто" if left_ else " ранен, выбыл" if how == "down" else " убит"
		x += _text(Vector2(x, 42 * _u), "%d %s%s" % [i + 1, seat_name(battle.own.id, i), what], 23, col, on) + 26 * _u
	if not help:
		var rows: PackedStringArray = _now().split("·")
		for i in rows.size(): _text(Vector2(28 * _u, (74 + i * 25) * _u), rows[i].strip_edges(), 19, DIM)
	if show_fps: _text(Vector2(size.x - 28 * _u, (70 if not help else 24) * _u), "%d кадров/с" % int(roundf(fps)), 18, DIM, false, 2)


func _help() -> void:
	var w := 690.0 * _u
	var row := 31.0 * _u
	var h: float = (_sheet.size() + RANGING[battle.own.id].size() + 3.2) * row
	var o := Vector2(size.x - w - 28 * _u, 28 * _u)
	draw_rect(Rect2(o, Vector2(w, h)), Color(0.04, 0.045, 0.04, 0.88))
	_text(o + Vector2(22 * _u, row * 1.2), "Управление", 26, WARM, true)
	_text(o + Vector2(w - 22 * _u, row * 1.2), "F1 — скрыть", 19, DIM, false, 2)
	for i in _sheet.size():
		var y := o.y + (i + 2.35) * row
		_text(Vector2(o.x + 22 * _u, y), _sheet[i][0], 21, INK, true)
		_text(Vector2(o.x + 208 * _u, y), _sheet[i][1], 20, INK)
	for i in RANGING[battle.own.id].size(): _text(Vector2(o.x + 22 * _u, o.y + (_sheet.size() + i + 2.9) * row), RANGING[battle.own.id][i], 19, DIM if i else WARM)


func _end() -> void:
	var c := size * (Vector2(0.5, 0.5) if battle.onlooker == null else Vector2(0.5, 0.84))      # the wreck stands in the middle
	draw_rect(Rect2(0, c.y - 150 * _u, size.x, 270 * _u), Color(0.03, 0.035, 0.03, 0.8))
	_text(c + Vector2(0, -62) * _u, result, 64, GOOD if battle.won else BAD, true, 1)
	var n := battle.tally
	_text(c + Vector2(0, -6) * _u, "Подбито %d из %d · %sвыстрелов %d · попаданий %d · пробитий %d · попали в нас %d" % [Battle.lost(battle.foes), battle.foes.size(), "" if battle.friends.is_empty() else "своих потеряно %d из %d · " % [Battle.lost(battle.sides[battle.own.team]), battle.friends.size() + 1], n.shots, n.hits, n.pens, n.taken], 25, INK, false, 1)
	_text(c + Vector2(0, 28) * _u, "Бой длился %d:%02d" % [int(battle.clock) / 60, int(battle.clock) % 60], 21, DIM, false, 1)
	_text(c + Vector2(0, 84) * _u, next + "   ·   " + ("K — повтор   ·   " if not battle.reel.is_empty() else "") + "Esc — в ангар и настройки", 28, WARM, true, 1)
