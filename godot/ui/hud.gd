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
const SHELLS := {"AP": ["Z", "Pzgr. 39", "бронебойный"], "HE": ["X", "Sprgr.", "осколочный"], "APCR": ["V", "Pzgr. 40", "подкалиберный"]}
const SEATS := ["Командир", "Наводчик", "Заряжающий", "Мехвод", "Радист"]
const MEN := [["commander", "К"], ["gunner", "Н"], ["loader", "З"], ["driver", "М"], ["radio", "Р"]]
## what the hands do in each seat, as shown on the top line
const HANDS := [
	"T или колёсико — показать цель наводчику   ·   левая кнопка — «Огонь!»   ·   правая — бинокль   ·   O — закрыть или открыть люк",
	"мышь — башня и орудие   ·   колесо — дальность   ·   левая кнопка — выстрел   ·   Пробел — пулемёт   ·   правая — ближе   ·   Shift — от прицела",
	"Z бронебойный   ·   X осколочный   ·   V подкалиберный   ·   O — высунуться из люка",
	"W A S D — ехать   ·   E и Q — передача выше и ниже   ·   R — переключать сам   ·   O — высунуться из люка",
	"мышь — курсовой пулемёт   ·   левая кнопка — очередь   ·   правая — ближе   ·   Shift — от прицела   ·   O — высунуться из люка",
]
const HELP := [
	["1 2 3 4 5", "сесть: командир, наводчик, заряжающий, мехвод, радист"], ["C", "следующее место"], ["Остальные места", "делают своё дело без тебя"],
	["W A S D", "ехать и поворачивать, с любого места"], ["", "мотор тяжёлый: разгон до 20 км/ч занимает 12 с"],
	["Командир: T", "показать наводчику, куда навести"], ["левая кнопка", "«Огонь!»: он выстрелит, как наведёт"], ["правая кнопка", "бинокль, на шкале тысячные"], ["O", "люк: высунуться или закрыть. Открытый люк держит ствол!"],
	["Наводчик: мышь", "педаль и маховики: башня идёт за рукой"], ["колесо", "дальность на прицеле, шаг 50 м"], ["левая кнопка", "выстрел, Пробел — пулемёт"], ["Shift", "оторваться от прицела и вернуться"],
	["Мехвод: E, Q", "передача выше, ниже; R — переключать сам"], ["Z X V", "снаряд: бронебойный, осколочный, подкалиберный"],
	["F  H  G", "огнетушитель, аптечка, дым"], ["F1, Esc", "эта подсказка, пауза"],
]
const RANGING := [
	"Дальность меряют по треугольникам: от вершины до вершины 4 тысячных.",
	"Т-34 шириной 3 м: занял 6 тысячных — 500 м, 4 — 750 м,",
	"3 — 1000 м, 2 — 1500 м. Боком он вдвое длиннее, и цифры вдвое больше.",
	"Поставь дальность колесом, наведи вершину большого треугольника.",
]

var battle: Battle
var player: Player
var help := true
var feed: Array = []        ## [text, colour, age]
var result := ""
var fade := 0.0
var fps := 0.0
var show_fps := false
var _r: Font = load("res://ui/PTSansNarrow-Regular.ttf")
var _b: Font = load("res://ui/PTSansNarrow-Bold.ttf")
var _hurt := 0.0
var _u := 1.0


func setup(b: Battle) -> Hud:
	battle = b
	player = b.player
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.said.connect(say)
	return self


func say(text: String, tone := "plain") -> void:
	feed.push_front([text, {"good": GOOD, "bad": BAD, "warn": WARM}.get(tone, INK), 0.0])
	if feed.size() > 6: feed.pop_back()
	if tone == "bad": _hurt = 1.0


func _process(dt: float) -> void:
	_hurt = maxf(0.0, _hurt - dt * 1.4)
	for i in range(feed.size() - 1, -1, -1):
		feed[i][2] += dt
		if feed[i][2] > 7.0: feed.remove_at(i)
	fps = lerpf(fps, 1.0 / maxf(dt, 1e-4), 0.05)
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
	if battle == null: return
	_u = size.y / 1080.0
	var t := battle.tiger
	if player.sight and player.seat == Player.Seat.GUNNER: _sight(t)
	elif player.sight: _bow_sight()
	elif player.glasses(): _field_glass()
	if player.inside(): _haze(t)
	if _hurt > 0.0:
		var e := Color(0.6, 0.06, 0.02, _hurt * 0.4)
		var no := Color(e.r, e.g, e.b, 0)
		var w := size.x * 0.2
		draw_polygon([Vector2.ZERO, Vector2(w, 0), Vector2(w, size.y), Vector2(0, size.y)], [e, no, no, e])
		draw_polygon([Vector2(size.x - w, 0), Vector2(size.x, 0), size, Vector2(size.x - w, size.y)], [no, e, e, no])
	if player.seat == Player.Seat.GUNNER and t.alive(): _range()
	_state(t)
	_ammo(t)
	_feed()
	_top()
	if help: _help()
	elif battle.clock < 40.0: _text(Vector2(size.x - 24 * _u, 40 * _u), "F1 — управление", 19, DIM, false, 2)
	if result != "": _end()


# ---- aiming

func _tri(a: Vector2, b: Vector2, c: Vector2, col: Color) -> void:
	draw_primitive(PackedVector2Array([a, b, c]), PackedColorArray([col, col, col]), PackedVector2Array())


const BLACK := Color(0.004, 0.004, 0.004)
const ENGRAVED := Color(0.02, 0.02, 0.02, 0.94)


## Black all round a closed outline that can be seen whole from the middle of the screen.
func _mask(ring: PackedVector2Array) -> void:
	var c := size * 0.5
	var far := size.length()
	for i in ring.size():
		var a := ring[i]
		var b := ring[(i + 1) % ring.size()]
		draw_primitive(PackedVector2Array([a, b, c + (b - c).normalized() * far, c + (a - c).normalized() * far]), PackedColorArray([BLACK, BLACK, BLACK, BLACK]), PackedVector2Array())


func _tube(r: float) -> void:
	var c := size * 0.5
	var ring := PackedVector2Array()
	for i in 96: ring.append(c + Vector2.from_angle(TAU * i / 96.0) * r)
	_mask(ring)
	for k in 14:
		draw_arc(c, r - k * 2.4 * _u, 0, TAU, 96, Color(0, 0, 0, 0.42 * pow(1.0 - k / 14.0, 1.6)), 3.4 * _u, true)


## Pixels to a thousandth (Strich, 6400 to the circle).
func _strich() -> float:
	return (TAU / 6400.0) / tan(deg_to_rad(player.cam.fov * 0.5)) * size.y * 0.5


## The TZF 9b: a round picture in the dark, the great triangle with the small ones beside
## it, four Strich apart, and the plate with the ranges turning round the rim.
func _sight(t: Tank) -> void:
	var c := size * 0.5
	var r := size.y * 0.485
	var strich := _strich()
	var p := _on_screen(player.fall)
	if p != Vector2.INF and p.distance_to(c) < r:
		var h := 4.0 * strich
		var w := h * 0.5
		_tri(p, p + Vector2(w, h), p + Vector2(-w, h), ENGRAVED)
		for k in range(1, 7):
			for s: float in [-1.0, 1.0]:
				var q := p + Vector2(s * k * 4.0 * strich, 0)
				if q.distance_to(c) > r * 0.86: continue
				var g := 2.0 * strich
				_tri(q, q + Vector2(g * 0.5, g), q + Vector2(-g * 0.5, g), ENGRAVED)
	_tube(r)
	# the plate: hundreds of metres, the one in use at the top against the index
	var rr := r * 0.93
	var per := deg_to_rad(9.0)
	for h in range(1, 41):
		var a := -PI / 2 + (h * 100.0 - player.hand) / 100.0 * per
		if absf(a + PI / 2) > 1.9: continue
		var d := Vector2.from_angle(a)
		var big := h % 2 == 0
		draw_line(c + d * rr, c + d * (rr - (16 if big else 9) * _u), ENGRAVED, 2.2 * _u, true)
		if big:
			var at := c + d * (rr - 32 * _u)
			draw_set_transform(at, a + PI / 2)
			var s := str(h)
			var px := int(21 * _u)
			var w := _b.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
			draw_string(_b, Vector2(-w * 0.5, 7 * _u), s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, ENGRAVED)
			draw_set_transform(Vector2.ZERO, 0.0)
	var top := c + Vector2(0, -r)
	_tri(top + Vector2(-9, 2) * _u, top + Vector2(9, 2) * _u, top + Vector2(0, 26) * _u, ENGRAVED)
	# how far the pedal is down: the turret still has this way to go
	var off := wrapf(player.lay.x - t.turret_yaw, -PI, PI)
	if absf(off) > 0.006:
		var way := -signf(off)
		for k in 1 + int(absf(off) / Player.LEAD * 3.99):
			var at := c + Vector2(way * (r + (26 + k * 20) * _u), 0)
			_tri(at + Vector2(way * 13, 0) * _u, at + Vector2(0, -13) * _u, at + Vector2(0, 13) * _u, WARM)


## The KZF 2 of the bow gun: a small round picture and one triangle.
func _bow_sight() -> void:
	var c := size * 0.5
	var s := _strich()
	_tri(c, c + Vector2(4, 12) * s, c + Vector2(-4, 12) * s, ENGRAVED)
	draw_line(c + Vector2(-40 * s, 0), c + Vector2(-14 * s, 0), ENGRAVED, 2.0 * _u)
	draw_line(c + Vector2(14 * s, 0), c + Vector2(40 * s, 0), ENGRAVED, 2.0 * _u)
	_tube(size.y * 0.485)


## The 6 x 30 field glass: two fields run into one, and a scale of thousandths.
func _field_glass() -> void:
	var c := size * 0.5
	var r := size.y * 0.5
	var apart := r * 0.42
	var a := acos(-apart / r)
	var ring := PackedVector2Array()
	for i in 49: ring.append(c + Vector2(apart, 0) + Vector2.from_angle(lerpf(-a, a, i / 48.0)) * r)
	for i in 49: ring.append(c - Vector2(apart, 0) + Vector2.from_angle(lerpf(PI - a, PI + a, i / 48.0)) * r)
	var s := _strich()
	for k in range(-8, 9):
		var x := c.x + k * 5.0 * s
		var big := k % 2 == 0
		draw_line(Vector2(x, c.y), Vector2(x, c.y - (4.0 if big else 2.2) * s), ENGRAVED, 2.0 * _u, true)
		if big and k != 0:
			var px := int(20 * _u)
			var word := str(absi(k) * 5)
			draw_string(_b, Vector2(x - _b.get_string_size(word, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x * 0.5, c.y - 5.0 * s), word, HORIZONTAL_ALIGNMENT_LEFT, -1, px, ENGRAVED)
	draw_line(Vector2(c.x - 40 * s, c.y), Vector2(c.x + 40 * s, c.y), ENGRAVED, 2.0 * _u, true)
	_mask(ring)


func _range() -> void:
	var y := size.y - 60 * _u
	var c := size.x * 0.5
	var s := "На прицеле %d м" % int(player.hand)
	var w := _b.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, int(30 * _u)).x
	draw_rect(Rect2(c - w * 0.5 - 16 * _u, y - 31 * _u, w + 32 * _u, 42 * _u), PLATE)
	_text(Vector2(c, y), s, 30, INK, true, 1)
	draw_rect(Rect2(c - 330 * _u, y + 14 * _u, 660 * _u, 34 * _u), PLATE)
	_text(Vector2(c, y + 38 * _u), "Т-34 шириной 3 м:  6 тысячных — 500 м   ·   4 — 750   ·   3 — 1000   ·   2 — 1500", 18, DIM, false, 1)


# ---- the tank

func _state(t: Tank) -> void:
	var x := 28.0 * _u
	var y := size.y - 196 * _u
	var v := t.vitals
	draw_rect(Rect2(x - 10 * _u, y - 34 * _u, 318 * _u, 208 * _u), PLATE)
	if player.seat == Player.Seat.DRIVER:
		# the dials hang before the driver and nobody else
		_text(Vector2(x, y), "%d км/ч" % int(roundf(absf(t.speed) * 3.6)), 32, INK, true)
		var gear := "нейтраль" if t.gear == 0 else ("%d-я" % t.gear if t.gear > 0 else "назад %d-я" % -t.gear)
		if t.orders.gear > 0: gear += ", рычаг на %d" % t.orders.gear
		_text(Vector2(x + 118 * _u, y - 2 * _u), gear, 20, DIM)
		draw_rect(Rect2(x, y + 12 * _u, 200 * _u, 5 * _u), Color(1, 1, 1, 0.14))
		draw_rect(Rect2(x, y + 12 * _u, 200 * _u * clampf(t.rpm, 0, 1), 5 * _u), BAD if t.revs > 2650.0 else INK)
		_text(Vector2(x + 210 * _u, y + 20 * _u), "%d об" % int(snappedf(t.revs, 50.0)), 18, BAD if t.revs > 2650.0 else DIM)
	else: _text(Vector2(x, y), SEATS[player.seat], 30, INK, true)
	# the crew
	for i in MEN.size():
		var role: String = MEN[i][0]
		if not v.crew.has(role): continue
		var h: float = v.crew[role]
		var at := Vector2(x + (18 + i * 44) * _u, y + 50 * _u)
		var col := BAD if h <= 0.0 else WARM if h < 0.75 else INK
		draw_circle(at, 17 * _u, Color(0, 0, 0, 0.45))
		if h > 0.0: draw_arc(at, 17 * _u, -PI / 2, -PI / 2 + TAU * h, 32, col, 3 * _u, true)
		_text(at + Vector2(0, 7 * _u), MEN[i][1] if h > 0.0 else "×", 21, col, true, 1)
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
	var b := v.broken()
	if not b.is_empty():
		var names := PackedStringArray(b.map(func(k: String) -> String: return Battle.PARTS.get(k, k)))
		_text(Vector2(x, line), "Сломано: " + ", ".join(names).left(38), 20, BAD)
		line += 25 * _u
		var mend := b.any(func(k: String) -> bool: return Vitals.REPAIR[k] < INF)
		_text(Vector2(x, line), "Чиним, ещё около %d с" % int(snappedf(v.repair_seconds() + 4.0, 10.0)) if v.repairing != "" else "Встань: устраним сами" if mend else "В бою это не починить", 20, WARM)
	elif t.fumes.toll(0.0).warn and t.alive():
		_text(Vector2(x, line), "Угарный газ %d ppm: экипаж слабеет" % int(t.fumes.co), 20, BAD)
	elif t.fumes.co > 300.0 and t.alive():
		_text(Vector2(x, line), "Пороховые газы: %d ppm" % int(t.fumes.co), 20, WARM)
	elif not v.burning: _text(Vector2(x, line), "Танк исправен", 20, DIM)
	_text(Vector2(x, y + 160 * _u), "F огнетушитель %d · H аптечка %d · G дым %d" % [v.kit.fpe, v.kit.firstAid, v.kit.smoke], 17, DIM)


func _ammo(t: Tank) -> void:
	var w := 268.0 * _u
	var x := size.x - w - 28 * _u
	var y := size.y - 196 * _u
	draw_rect(Rect2(x - 10 * _u, y - 34 * _u, w + 20 * _u, 208 * _u), PLATE)
	var i := 0
	for k: String in ["AP", "HE", "APCR"]:
		var on := t.orders.shell == k
		var at := Vector2(x, y + i * 40 * _u)
		var n: int = t.ammo.get(k, 0)
		var col := INK if on else DIM
		if on: draw_rect(Rect2(at + Vector2(-4, -26) * _u, Vector2(w + 8 * _u, 36 * _u)), Color(1, 1, 1, 0.13))
		_text(at, SHELLS[k][0], 22, WARM if on else DIM, true)
		_text(at + Vector2(24, -3) * _u, SHELLS[k][2], 20, col, on)
		_text(at + Vector2(w, 0), str(n), 24, col if n > 0 else BAD, true, 2)
		i += 1
	var by := y + 100 * _u
	var ready := t.can_fire()
	var why := "Заряжено"
	if not ready:
		if not t.vitals.ok.breech: why = "Затвор сломан"
		elif not t.vitals.staffed("gunner"): why = "Наводчика нет"
		elif t.ammo.get(t.shell, 0) <= 0: why = "Снаряды этого вида кончились"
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
		var n: int = HANDS[player.seat].split("·").size()
		draw_rect(Rect2(Vector2(14, 12) * _u, Vector2(600, 62 + n * 25) * _u), Color(0.03, 0.035, 0.03, 0.5 if player.inside() else 0.25))
	for i in 5:
		var on := i == player.seat
		var alive: float = battle.tiger.vitals.crew.get(MEN[i][0], 1.0)
		var col := BAD if alive <= 0.0 else INK if on else DIM
		x += _text(Vector2(x, 42 * _u), "%d %s" % [i + 1, SEATS[i]], 23, col, on) + 26 * _u
	if not help:
		var rows: PackedStringArray = HANDS[player.seat].split("·")
		for i in rows.size(): _text(Vector2(28 * _u, (74 + i * 25) * _u), rows[i].strip_edges(), 19, DIM)
	if show_fps: _text(Vector2(size.x - 28 * _u, (70 if not help else 24) * _u), "%d кадров/с" % int(roundf(fps)), 18, DIM, false, 2)


func _haze(t: Tank) -> void:
	var h := t.fumes.haze
	if h > 0.01: draw_rect(Rect2(Vector2.ZERO, size), Color(0.5, 0.5, 0.48, h * 0.5))


func _help() -> void:
	var w := 690.0 * _u
	var row := 31.0 * _u
	var h := (HELP.size() + RANGING.size() + 3.2) * row
	var o := Vector2(size.x - w - 28 * _u, 28 * _u)
	draw_rect(Rect2(o, Vector2(w, h)), Color(0.04, 0.045, 0.04, 0.88))
	_text(o + Vector2(22 * _u, row * 1.2), "Управление", 26, WARM, true)
	_text(o + Vector2(w - 22 * _u, row * 1.2), "F1 — скрыть", 19, DIM, false, 2)
	for i in HELP.size():
		var y := o.y + (i + 2.35) * row
		_text(Vector2(o.x + 22 * _u, y), HELP[i][0], 21, INK, true)
		_text(Vector2(o.x + 208 * _u, y), HELP[i][1], 20, INK)
	for i in RANGING.size(): _text(Vector2(o.x + 22 * _u, o.y + (HELP.size() + i + 2.9) * row), RANGING[i], 19, DIM if i else WARM)


func _end() -> void:
	var c := size * 0.5
	draw_rect(Rect2(0, c.y - 150 * _u, size.x, 270 * _u), Color(0.03, 0.035, 0.03, 0.8))
	_text(c + Vector2(0, -62) * _u, result, 64, GOOD if battle.won else BAD, true, 1)
	var n := battle.tally
	_text(c + Vector2(0, -6) * _u, "Выстрелов %d · попаданий %d · пробитий %d · попали в нас %d" % [n.shots, n.hits, n.pens, n.taken], 25, INK, false, 1)
	_text(c + Vector2(0, 28) * _u, "Бой длился %d:%02d" % [int(battle.clock) / 60, int(battle.clock) % 60], 21, DIM, false, 1)
	_text(c + Vector2(0, 84) * _u, "Enter — новый бой   ·   Esc — в ангар и настройки", 28, WARM, true, 1)
