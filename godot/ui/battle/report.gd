class_name Report extends Control
## As long as the key is held the crew report: who is well and who is not, what is broken and what
## is done about it, what lies in the racks, what the task is. The battle goes on behind it, dim.
## The other page is that of the keys: those of the place he sits in, and those that always hold.

const SQUARE := 11.4         ## m, as the shader has it
const AXIS := {"tiger": 0.282, "t34": 0.5}
const REACH := {"tiger": 5.45, "t34": 5.2}     ## m from there to the muzzle
const MIDDLE := 1.2          ## m ahead of the hull's own middle: where the drawing has its middle
const TALL := 9.1955         ## m the drawing is high
## Where a fault is shown that names no part of its own: hull frame, x to the left.
const AT := {
	"engine": Vector2(0, -2.35), "stall": Vector2(0, -2.35), "power": Vector2(0, -2.35), "oil": Vector2(0.3, -2.1), "water": Vector2(-0.3, -2.5), "fan": Vector2(0.9, -2.5), "fuel": Vector2(-0.9, -2.1),
	"drive": Vector2(0, 2.2), "clutch": Vector2(0, 2.0), "gear": Vector2(0, 2.0), "steer": Vector2(0.4, 2.3), "turn_l": Vector2(0.9, 2.4), "turn_r": Vector2(-0.9, 2.4), "brakes": Vector2(0, 2.4),
	"side_l": Vector2(1.5, 0.2), "side_r": Vector2(-1.5, 0.2), "wheels": Vector2(1.45, -0.6), "ring": Vector2(0, 0.3), "bow": Vector2(-0.55, 2.5), "dark": Vector2(-0.5, 0.2), "antenna": Vector2(-0.9, -1.4),
}
const STORE := {"F": "огнетушитель", "H": "аптечка", "G": "дым"}

var hud: Hud
var battle: Battle
var player: Player
var what := ""               ## "crew", "keys" or nothing
var k := 0.0
var _u := 1.0
var _page := "crew"
var _hush := ColorRect.new()
var _plan := ColorRect.new()


func setup(h: Hud) -> Report:
	hud = h
	battle = h.battle
	player = h.player
	name = "report"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	for r: Array in [[_hush, "res://shaders/hush.gdshader"], [_plan, "res://shaders/plan.gdshader"]]:
		var box: ColorRect = r[0]
		box.show_behind_parent = true
		box.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var m := ShaderMaterial.new()
		m.shader = load(r[1])
		box.material = m
		add_child(box)
	_hush.set_anchors_preset(Control.PRESET_FULL_RECT)
	follow()
	(_plan.material as ShaderMaterial).set_shader_parameter("shade", 0.55)
	visible = false
	return self


## It is about the tank he sits in now.
func follow() -> void:
	player = battle.player
	var m := _plan.material as ShaderMaterial
	m.set_shader_parameter("plan", load("res://ui/battle/plan_%s.png" % battle.own.id))
	m.set_shader_parameter("axis", AXIS[battle.own.id])


func step(dt: float) -> void:
	if what != "": _page = what
	k = move_toward(k, 1.0 if what != "" else 0.0, dt * 7.0)
	visible = k > 0.0
	if not visible: return
	_u = size.y / 1080.0
	(_hush.material as ShaderMaterial).set_shader_parameter("k", smoothstep(0.0, 1.0, k))
	_plan.visible = _page == "crew"
	if _plan.visible:
		var side := SQUARE * _scale()
		_plan.size = Vector2(side, side)
		_plan.position = _axis() - _plan.size * 0.5
		var m := _plan.material as ShaderMaterial
		m.set_shader_parameter("yaw", battle.own.turret_yaw)
		m.set_shader_parameter("k", k)
	queue_redraw()


## Screen for a metre.
func _scale() -> float:
	return 836.0 * _u / TALL


func _on(p: Vector2) -> Vector2:
	return Vector2(size.x * 0.5 - 110.0 * _u - p.x * _scale(), size.y * 0.5 - (p.y - MIDDLE) * _scale() - 22.0 * _u)


func _axis() -> Vector2:
	return _on(Vector2(0, AXIS[battle.own.id]))


func _draw() -> void:
	if _page == "keys": _keys()
	else: _crew()


func _fade(c: Color) -> Color:
	return Color(c, c.a * k)


# ---- the crew's report

func _crew() -> void:
	var t := battle.own
	var v := t.vitals
	var stand := t.stands()
	var list: Array = []       # {at, text, col, me}
	var me: String = Player.ROLES[player.seat]
	for r: String in v.roles:
		var p := v.a.place("crew_" + r, stand)
		var h: float = v.crew[r]
		var gone: String = v.gone.get(r, "")
		var who := Battle.first_up(battle.man(r))
		var ails := v.ails(r)
		var text := who
		var col := Letters.INK
		if h <= 0.0:
			text = who + (": место пустое" if gone == "left" else " ранен, работать не может" if gone == "down" else " убит")
			col = Letters.BAD if gone != "left" else Letters.DIM
		elif v.moving(r) >= 0.0: text = who + " пересаживается"
		elif ails != "":
			text = "%s ранен: %s" % [who, ails]
			col = Letters.WARM
		elif h < 0.75:
			text = who + " контужен"
			col = Letters.WARM
		var fear: float = battle.crew.fear.of(r) if r != me and h > 0.0 else 0.0
		if fear >= Fear.LOUD:
			text += ", не помнит себя от страха" if fear >= Fear.WILD else ", напуган"
			if col == Letters.INK: col = Letters.WARM
		if h > 0.0 and v.bleeds.has(r):
			text += ", кровь идёт"
			col = Letters.BAD
		list.append({"at": _on(Vector2(p.x, p.z)), "text": text + (", это ты" if r == me else ""), "col": col, "me": r == me})
	var lost: Array = v.works.losses() if t.alive() else []
	lost.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.bad > b.bad)
	for l: Dictionary in lost.slice(0, 7):
		var text: String = l.text
		if v.repairing != "" and v.works.named_unit(v.repairing) in text: text += ", чинят: ещё %d с" % int(snappedf(v.repair_seconds() + 2.0, 5.0))
		elif l.do != "": text += ". " + String(l.do)
		list.append({"at": _on(_where(l, stand)), "text": text, "col": Letters.BAD if l.bad > 1 else Letters.WARM, "me": false})
	if v.burning: list.append({"at": _on(Vector2(0, -2.2) if v.blaze_at == "bay" else Vector2(0, 0.2)), "text": "Пожар", "col": Letters.BAD, "me": false})
	elif t.alive() and not lost.any(func(l: Dictionary) -> bool: return l.key in ["engine", "stall"]):
		var hot: bool = t.gauges.water > float(t.spec.engine.hot)
		list.append({"at": _on(Vector2(0, -2.35)), "text": "Мотор %s, вода %d°" % ["перегрет" if hot else "в порядке", roundi(t.gauges.water)], "col": Letters.BAD if hot else Letters.INK, "me": false})
	_callouts(list)
	_rounds()
	# what is left of the small things, and what he has been told to do
	var y := size.y - 66 * _u
	var left := size.x * 0.5 - 880.0 * _u
	var say := "Огнетушитель %d, аптечка %d, дым %d" % [v.kit.fpe, v.kit.firstAid, v.kit.smoke]
	Letters.put(self, Vector2(left, y), say, 25 * _u, _fade(Letters.DIM))
	if battle.change != null:
		var s := battle.change
		Letters.put(self, Vector2(left, y - 40 * _u), "Другой танк: по приказу нельзя" if s.allowed == 0 else "Другой танк (U): %s" % s.words(), 25 * _u, _fade(Letters.DIM))
	if t.fumes.toll(0.0).warn: Letters.put(self, Vector2(left, y - (80 if battle.change != null else 40) * _u), "В танке дым: экипаж работает на %d %% медленнее" % roundi((1.0 - t.fumes.toll(0.0).hands) * 100.0), 25 * _u, _fade(Letters.BAD))
	if hud.task != "":
		var rows := Letters.rows(hud.task, 29 * _u, 700 * _u, true)
		for i in rows.size(): Letters.put(self, Vector2(size.x * 0.5 + 880.0 * _u, y - (rows.size() - 1 - i) * 38 * _u), rows[i], 29 * _u, _fade(Letters.INK), true, 2)


## Where on the plan a fault belongs: at the broken part it names, or at a place of its own.
func _where(l: Dictionary, stand: Dictionary) -> Vector2:
	var w := battle.own.vitals.works
	for u: String in w.state:
		if not w.named_unit(u) in String(l.text): continue
		var p := w.a.place(u, stand)
		if p != Vector3.ZERO: return Vector2(p.x, p.z)
	if AT.has(l.key): return AT[l.key]
	var a := battle.own.turret_yaw          # what is left is in the turret, at the gun
	return Vector2(sin(a), cos(a)) * 0.9 + Vector2(0, AXIS[battle.own.id])


## The words left and right of the plan, none over another, each tied to its place by a thin line.
func _callouts(list: Array) -> void:
	var px := 27 * _u
	var line := 33 * _u
	var mid := _on(Vector2.ZERO).x
	var half := 1.9 * _scale() + 46 * _u
	var sides := [[], []]
	list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.at.x < b.at.x)
	for i in list.size(): sides[0 if i < list.size() / 2 or list[i].at.x < mid - 0.5 * _scale() and i < list.size() * 2 / 3 else 1].append(list[i])
	for s in 2:
		var col: Array = sides[s]
		col.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.at.y < b.at.y)
		var tall := 0.0
		for c: Dictionary in col:
			c.rows = Letters.rows(c.text, px, (470.0 if s == 0 else 345.0) * _u)
			c.y = c.at.y
			tall += c.rows.size() * line + 16 * _u
		# the barrel, where it sticks out into this column
		var on := _axis()
		var a := battle.own.turret_yaw
		var to: Vector2 = on - Vector2(sin(a), cos(a)) * REACH[battle.own.id] * _scale()
		var edge := mid + (half if s == 1 else -half)
		var bar := Vector2(INF, -INF)
		if (to.x - edge) * (1.0 if s == 1 else -1.0) > 0.0:
			var at_edge: float = on.y + (to.y - on.y) * (edge - on.x) / (to.x - on.x)
			bar = Vector2(minf(at_edge, to.y) - 16 * _u, maxf(at_edge, to.y) + 16 * _u + px * 0.8)
		# pushed apart downwards, then back up if the last has gone off the picture
		var y := 70 * _u
		for c: Dictionary in col:
			c.y = maxf(c.y, y)
			if c.y + (c.rows.size() - 1) * line > bar.x and c.y < bar.y: c.y = bar.y
			y = c.y + c.rows.size() * line + 16 * _u
		y = size.y - 120 * _u
		for i in range(col.size() - 1, -1, -1):
			var c: Dictionary = col[i]
			c.y = minf(c.y, y - c.rows.size() * line)
			y = c.y - 16 * _u
		var x := mid + (half if s == 1 else -half)
		var way := 1.0 if s == 1 else -1.0
		for c: Dictionary in col:
			var from := Vector2(x - way * 12 * _u, c.y - px * 0.32)
			var tint := _fade(Color(c.col, 0.62))
			draw_polyline(PackedVector2Array([from, from - Vector2(way * 26 * _u, 0), c.at]), Color(0, 0, 0, 0.45 * k), 3.2 * _u, true)
			draw_polyline(PackedVector2Array([from, from - Vector2(way * 26 * _u, 0), c.at]), tint, 1.4 * _u, true)
			draw_circle(c.at, 7.5 * _u, Color(0, 0, 0, 0.5 * k), true, -1.0, true)
			draw_circle(c.at, 5.5 * _u, _fade(c.col), true, -1.0, true)
			if c.me: draw_arc(c.at, 14 * _u, 0, TAU, 40, _fade(c.col), 2.0 * _u, true)
			for i in c.rows.size(): Letters.put(self, Vector2(x, c.y + i * line), c.rows[i], px, _fade(c.col), c.me, 0 if s == 1 else 2)


## The rounds as they stand in the racks, and how many are left of each.
func _rounds() -> void:
	var t := battle.own
	var x := size.x * 0.5 + 524.0 * _u
	var floor_ := size.y * 0.5 + 176.0 * _u
	for i in player.rounds.size():
		var kind: String = player.rounds[i]
		var n: int = t.ammo.get(kind, 0)
		var pic := Hud.picture(t.id, kind)
		var s := 0.46 * _u
		var box := Vector2(pic.get_width(), pic.get_height()) * s
		var at := Vector2(x + i * 154 * _u, floor_)
		draw_texture_rect(pic, Rect2(at - Vector2(box.x * 0.5, box.y), box), false, Color(1, 1, 1, k) if n > 0 else Color(0.25, 0.25, 0.25, 0.8 * k))
		Letters.put(self, at + Vector2(0, 54 * _u), str(n), 44 * _u, _fade(Letters.INK if n > 0 else Letters.BAD), true, 1)
		var say: String = Hud.PLURAL[kind] + (", один в стволе" if t.shell == kind and t.chambered() else ", следующий" if t.orders.shell == kind and t.shell != kind else "")
		var rows := Letters.rows(say, 22 * _u, 150 * _u)
		for j in rows.size(): Letters.put(self, at + Vector2(0, (88 + j * 27) * _u), rows[j], 22 * _u, _fade(Letters.DIM), false, 1)
	Letters.put(self, Vector2(x + 154 * _u, floor_ + 196 * _u), "патронов к пулемётам %d" % t.mg_ammo if t.vitals.works.gun_ok else "пушка не стреляет", 22 * _u, _fade(Letters.DIM if t.vitals.works.gun_ok else Letters.BAD), false, 1)


# ---- the keys

func _keys() -> void:
	var id: String = battle.own.id
	var left := size.x * 0.5 - 830.0 * _u
	var right := size.x * 0.5 + 90.0 * _u
	var y := _list(Vector2(left, 150 * _u), "Карта в руках" if player.chart.on else "Ты " + battle.man(Player.ROLES[player.seat]), hud.now().split("·"), 330.0, 420.0)
	_list(Vector2(left, maxf(y + 44 * _u, 560 * _u)), "С любого места", Array(Hud.ALWAYS).map(func(s: String) -> String: return s % Hud.OWN[id][0] if "%s" in s else s) + (["U — пересесть в другой танк"] if battle.change != null and battle.change.left() != 0 else []), 330.0, 420.0)
	y = _list(Vector2(right, 150 * _u), "Дальность на глаз", Hud.RANGING[id], 0.0, 760.0)
	y = _list(Vector2(right, y + 44 * _u), "Где что в танке", Hud.OWN[id].slice(1), 210.0, 540.0)
	Letters.put(self, Vector2(right, size.y - 66 * _u), "F1 — закрыть", 25 * _u, _fade(Letters.DIM))


## A head and rows under it: "key — what it does".
func _list(at: Vector2, head: String, list: Array, key: float, wide: float) -> float:
	Letters.put(self, at, head, 42 * _u, _fade(Letters.INK), true)
	var y := at.y + 56 * _u
	for s: String in list:
		var cut := s.strip_edges().split(" — ", true, 1)
		if key > 0.0 and cut.size() == 2:
			var names := Letters.rows(cut[0], 26 * _u, (key - 20.0) * _u, true)
			var says := Letters.rows(cut[1], 26 * _u, wide * _u)
			for i in names.size(): Letters.put(self, Vector2(at.x, y + i * 32 * _u), names[i], 26 * _u, _fade(Letters.NAME), true)
			for i in says.size(): Letters.put(self, Vector2(at.x + key * _u, y + i * 32 * _u), says[i], 26 * _u, _fade(Letters.INK))
			y += maxi(names.size(), says.size()) * 32 * _u + 9 * _u
		else:
			for r: String in Letters.rows(s, 26 * _u, wide * _u):
				Letters.put(self, Vector2(at.x, y), r, 26 * _u, _fade(Letters.INK))
				y += 34 * _u
	return y
