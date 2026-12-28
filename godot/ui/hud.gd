class_name Hud extends Control
## Everything on the glass between the player and the fight, in Russian. It is drawn, not
## built of widgets: one look at the state each frame, nothing to keep in step.

const INK := Color(0.93, 0.92, 0.86)
const DIM := Color(0.93, 0.92, 0.86, 0.78)
const GOOD := Color(0.66, 0.86, 0.5)
const WARM := Color(1.0, 0.76, 0.3)
const BAD := Color(1.0, 0.42, 0.32)
const PLATE := Color(0.05, 0.055, 0.05, 0.62)
const SHELLS := {"AP": ["1", "Pzgr. 39", "бронебойный"], "HE": ["2", "Sprgr.", "осколочно-фугасный"], "APCR": ["3", "Pzgr. 40", "подкалиберный"]}
const SEATS := ["Вид снаружи", "Командир", "Наводчик", "Мехвод"]
const MEN := [["commander", "К"], ["gunner", "Н"], ["loader", "З"], ["driver", "М"], ["radio", "Р"]]
const HELP := [
	["W A S D", "ехать и поворачивать"], ["Мышь", "куда смотришь, туда идёт орудие"], ["Левая кнопка", "выстрел"], ["Пробел", "спаренный пулемёт"],
	["Shift", "прицел: включить и выключить"], ["Правая кнопка", "держать: приблизить"], ["Колесо в прицеле", "дальность вручную, шаг 50 м"],
	["Z или колёсико", "вернуть дальность «авто»"], ["1  2  3", "снаряд: бронебойный, фугасный, подкалиберный"], ["C", "место: снаружи, командир, наводчик, мехвод"],
	["Alt", "осмотреться, орудие стоит"], ["F", "огнетушитель"], ["H", "аптечка"], ["G", "дымовая завеса"], ["Стоять на месте", "экипаж сам чинит поломки"], ["F1", "эта подсказка"], ["Esc", "пауза"],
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
	feed.push_front([text, {"good": GOOD, "bad": BAD}.get(tone, INK), 0.0])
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
	if player.sight: _sight(t)
	elif t.alive() and not player.inside(): _cross(t)
	if player.inside(): _haze(t)
	if _hurt > 0.0:
		var e := Color(0.6, 0.06, 0.02, _hurt * 0.4)
		var no := Color(e.r, e.g, e.b, 0)
		var w := size.x * 0.2
		draw_polygon([Vector2.ZERO, Vector2(w, 0), Vector2(w, size.y), Vector2(0, size.y)], [e, no, no, e])
		draw_polygon([Vector2(size.x - w, 0), Vector2(size.x, 0), size, Vector2(size.x - w, size.y)], [no, e, e, no])
	_range(t)
	_state(t)
	_ammo(t)
	_feed()
	_top()
	if help: _help()
	elif battle.clock < 40.0: _text(Vector2(size.x - 24 * _u, 40 * _u), "F1 — управление", 19, DIM, false, 2)
	if result != "": _end()


# ---- aiming

func _ring(c: Vector2, r: float, share: float, col: Color, w: float) -> void:
	draw_arc(c, r, 0, TAU, 48, Color(0, 0, 0, 0.4), w + 2.0 * _u, true)
	draw_arc(c, r, -PI / 2, -PI / 2 + TAU * clampf(share, 0.0, 1.0), 48, col, w, true)


func _load_share(t: Tank) -> float:
	return 1.0 - t.reload / maxf(0.01, t.reload_total)


## Outside: a small cross where he looks, and the ring where the round will really go.
func _cross(t: Tank) -> void:
	var c := size * 0.5
	var near: Vector2 = _on_screen(player.target) if player.lays() else c
	if player.lays() and near != Vector2.INF: c = c
	var col := BAD if player.over_foe else INK
	for d: Vector2 in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
		draw_line(c + d * 5 * _u, c + d * 13 * _u, Color(0, 0, 0, 0.6), 4 * _u)
		draw_line(c + d * 5 * _u, c + d * 13 * _u, col, 2 * _u)
	var p := _on_screen(player.predicted)
	if p != Vector2.INF:
		var r := maxf(9 * _u, tan(t.dispersion) / tan(deg_to_rad(player.cam.fov * 0.5)) * size.y * 0.5)
		var ready := t.can_fire()
		_ring(p, r, 1.0 if ready else _load_share(t), GOOD if ready else WARM, 2.5 * _u)
		draw_circle(p, 2 * _u, INK)


## The TZF 9b: a round picture in the dark, the great triangle with the small ones beside
## it, four Strich apart, and the plate with the ranges turning round the rim.
func _tri(a: Vector2, b: Vector2, c: Vector2, col: Color) -> void:
	draw_primitive(PackedVector2Array([a, b, c]), PackedColorArray([col, col, col]), PackedVector2Array())


func _sight(t: Tank) -> void:
	var c := size * 0.5
	var r := size.y * 0.485
	var dark := Color(0.004, 0.004, 0.004)
	var ring := PackedVector2Array()
	for i in 97: ring.append(c + Vector2.from_angle(TAU * i / 96.0) * r)
	var far := size.length()
	for i in 96: draw_primitive(PackedVector2Array([ring[i], ring[i + 1], c + (ring[i + 1] - c).normalized() * far, c + (ring[i] - c).normalized() * far]), PackedColorArray([dark, dark, dark, dark]), PackedVector2Array())
	for k in 14:
		draw_arc(c, r - k * 2.4 * _u, 0, TAU, 96, Color(0, 0, 0, 0.42 * pow(1.0 - k / 14.0, 1.6)), 3.4 * _u, true)
	var strich := (TAU / 6400.0) / tan(deg_to_rad(player.cam.fov * 0.5)) * size.y * 0.5
	var p := _on_screen(player.predicted)
	var ink := Color(0.02, 0.02, 0.02, 0.94)
	if p != Vector2.INF and p.distance_to(c) < r:
		var h := 4.0 * strich
		var w := h * 0.5
		_tri(p, p + Vector2(w, h), p + Vector2(-w, h), ink)
		for k in range(1, 9):
			for s: float in [-1.0, 1.0]:
				var q := p + Vector2(s * k * 4.0 * strich, 0)
				if q.distance_to(c) > r * 0.86: continue
				var g := 2.0 * strich
				_tri(q, q + Vector2(g * 0.5, g), q + Vector2(-g * 0.5, g), ink)
		# the round's own scatter round the tip
		draw_arc(p, maxf(4 * _u, t.dispersion / (TAU / 6400.0) * strich), 0, TAU, 40, Color(0.02, 0.02, 0.02, 0.35), 1.5 * _u, true)
	# the plate: hundreds of metres, the one in use at the top against the index
	var rng := player.range_now()
	var rr := r * 0.93
	var per := deg_to_rad(9.0)
	for h in range(1, 41):
		var a := -PI / 2 + (h * 100.0 - rng) / 100.0 * per
		if absf(a + PI / 2) > 1.9: continue
		var d := Vector2.from_angle(a)
		var big := h % 2 == 0
		draw_line(c + d * rr, c + d * (rr - (16 if big else 9) * _u), ink, 2.2 * _u, true)
		if big:
			var at := c + d * (rr - 32 * _u)
			draw_set_transform(at, a + PI / 2)
			var s := str(h)
			var px := int(21 * _u)
			var w := _b.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
			draw_string(_b, Vector2(-w * 0.5, 7 * _u), s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, ink)
			draw_set_transform(Vector2.ZERO, 0.0)
	var top := c + Vector2(0, -r)
	_tri(top + Vector2(-9, 2) * _u, top + Vector2(9, 2) * _u, top + Vector2(0, 26) * _u, WARM if not player.auto_range else ink)
	var ready := t.can_fire()
	_ring(c + Vector2(r + 48 * _u, 0), 22 * _u, 1.0 if ready else _load_share(t), GOOD if ready else WARM, 5 * _u)
	_text(c + Vector2(r + 48 * _u, 54 * _u), "готово" if ready else "%.1f с" % t.reload, 20, GOOD if ready else WARM, true, 1)


func _range(t: Tank) -> void:
	if not player.lays() or not t.alive(): return
	var y := size.y - 54 * _u
	var c := size.x * 0.5
	var m := player.range_now()
	var how := "авто" if player.auto_range else "вручную"
	var s := "Дальность: %s %d м" % [how, int(roundf(m / 10.0) * 10.0)]
	if player.auto_range and m > 1750.0: s = "Дальность: авто, далеко"
	var w := _b.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, int(30 * _u)).x
	draw_rect(Rect2(c - w * 0.5 - 16 * _u, y - 31 * _u, w + 32 * _u, 42 * _u), PLATE)
	_text(Vector2(c, y), s, 30, INK if player.auto_range else WARM, true, 1)
	var tip := "Z — вернуть авто   ·   колесо — ±50 м" if not player.auto_range else ("колесо — поставить вручную" if player.sight else "")
	if tip != "": _text(Vector2(c, y + 34 * _u), tip, 18, DIM, false, 1)


# ---- the tank

func _state(t: Tank) -> void:
	var x := 28.0 * _u
	var y := size.y - 196 * _u
	var v := t.vitals
	draw_rect(Rect2(x - 10 * _u, y - 34 * _u, 318 * _u, 208 * _u), PLATE)
	_text(Vector2(x, y), "%d км/ч" % int(roundf(absf(t.speed) * 3.6)), 32, INK, true)
	var gear := "нейтраль" if t.gear == 0 else ("%d передача" % t.gear if t.gear > 0 else "задний ход")
	_text(Vector2(x + 118 * _u, y - 2 * _u), gear, 20, DIM)
	# revolutions
	draw_rect(Rect2(x, y + 12 * _u, 296 * _u, 5 * _u), Color(1, 1, 1, 0.14))
	draw_rect(Rect2(x, y + 12 * _u, 296 * _u * clampf(t.rpm, 0, 1), 5 * _u), WARM if t.rpm > 0.93 else INK)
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
		_text(Vector2(x, line), "Чинит экипаж: %d с" % int(ceil(v.repair_seconds())) if v.repairing != "" else "Остановись: экипаж починит", 20, WARM)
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
	var by := y + 104 * _u
	var ready := t.can_fire()
	draw_rect(Rect2(x, by, w, 8 * _u), Color(1, 1, 1, 0.14))
	draw_rect(Rect2(x, by, w * clampf(_load_share(t), 0, 1), 8 * _u), GOOD if ready else WARM)
	var why := "Готово к выстрелу"
	if not ready:
		if not t.vitals.ok.breech: why = "Затвор сломан"
		elif not t.vitals.staffed("gunner"): why = "Наводчика нет"
		elif t.ammo.get(t.shell, 0) <= 0: why = "Снаряды этого вида кончились"
		else: why = "Заряжаю: %.1f с" % t.reload
	_text(Vector2(x, by + 32 * _u), why, 21, GOOD if ready else WARM, true)
	_text(Vector2(x, by + 56 * _u), "Пробел — пулемёт, %d патронов" % t.mg_ammo, 17, DIM)


func _feed() -> void:
	var y := size.y * 0.2
	for m: Array in feed:
		var c: Color = m[1]
		c.a = clampf((7.0 - m[2]) / 1.5, 0.0, 1.0)
		_text(Vector2(size.x * 0.5, y), m[0], 25, c, true, 1)
		y += 32 * _u


func _top() -> void:
	if player.seat != Player.Seat.OUTSIDE or player.sight:
		_text(Vector2(28 * _u, 44 * _u), ("Прицел наводчика, TZF 9b" if player.sight else SEATS[player.seat]), 22, DIM, true)
		_text(Vector2(28 * _u, 70 * _u), "Shift — выйти из прицела" if player.sight else "C — следующее место   ·   Shift — прицел", 18, DIM)
	if show_fps: _text(Vector2(size.x * 0.5, 30 * _u), "%d кадров/с" % int(roundf(fps)), 18, DIM, false, 1)


func _haze(t: Tank) -> void:
	var h := t.fumes.haze
	if h > 0.01: draw_rect(Rect2(Vector2.ZERO, size), Color(0.5, 0.5, 0.48, h * 0.5))


func _help() -> void:
	var w := 610.0 * _u
	var row := 31.0 * _u
	var h := (HELP.size() + 2.4) * row
	var o := Vector2(size.x - w - 28 * _u, 28 * _u)
	draw_rect(Rect2(o, Vector2(w, h)), Color(0.04, 0.045, 0.04, 0.84))
	_text(o + Vector2(22 * _u, row * 1.2), "Управление", 26, WARM, true)
	_text(o + Vector2(w - 22 * _u, row * 1.2), "F1 — скрыть", 19, DIM, false, 2)
	for i in HELP.size():
		var y := o.y + (i + 2.35) * row
		_text(Vector2(o.x + 22 * _u, y), HELP[i][0], 21, INK, true)
		_text(Vector2(o.x + 200 * _u, y), HELP[i][1], 20, INK)


func _end() -> void:
	var c := size * 0.5
	draw_rect(Rect2(0, c.y - 150 * _u, size.x, 270 * _u), Color(0.03, 0.035, 0.03, 0.8))
	_text(c + Vector2(0, -62) * _u, result, 64, GOOD if battle.won else BAD, true, 1)
	var n := battle.tally
	_text(c + Vector2(0, -6) * _u, "Выстрелов %d · попаданий %d · пробитий %d · попали в нас %d" % [n.shots, n.hits, n.pens, n.taken], 25, INK, false, 1)
	_text(c + Vector2(0, 28) * _u, "Бой длился %d:%02d" % [int(battle.clock) / 60, int(battle.clock) % 60], 21, DIM, false, 1)
	_text(c + Vector2(0, 84) * _u, "Enter — новый бой", 28, WARM, true, 1)
