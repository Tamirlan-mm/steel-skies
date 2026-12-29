extends SceneTree
## No sheet on the table goes through another: the meshes themselves are measured, every millimetre where two of them lie over
## each other, for every table the game lays, at rest, while something is on its way and after a sheet has been taken up.
##   godot --headless --path godot --fixed-fps 60 --script res://tests/sheets.gd [-- <table> ...]

const ALL := ["front", "free", "settings", "note", "folders", "order", "report", "wait", "door", "host", "guest", "full", "advice", "slides", "lifts", "swap", "raise", "pause"]
const LEAST := 0.05              ## mm that must be between two sheets at the very least

var menu: Menu
var t: TablePages
var net: Online
var lobby: Lobby
var bad := 0
var n := 0
var closest := INF
var _maps := {}                  ## sheet -> [its mesh, columns, heights in its own mm]


func _initialize() -> void: _run()


func ok(yes: bool, what: String) -> void:
	n += 1
	if yes: return
	bad += 1
	if bad < 60: print("WRONG: ", what)


func _wait(s: float) -> void: await create_timer(s).timeout


## The heights of a sheet over its own middle, mm by mm, from the triangles that are drawn.
func _map(s: Sheet) -> Array:
	if _maps.has(s) and _maps[s][0] == s.mesh: return _maps[s]
	var a := s.mesh.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var w := ceili(s.mm.x) + 1
	var h := PackedFloat32Array()
	h.resize(w * (ceili(s.mm.y) + 1))
	h.fill(NAN)
	var half := s.mm * 0.5
	for i in range(0, idx.size(), 3):
		var p := v[idx[i]] / Sheet.MM
		var q := v[idx[i + 1]] / Sheet.MM
		var r := v[idx[i + 2]] / Sheet.MM
		var x := [p.x + half.x, q.x + half.x, r.x + half.x]
		var y := [p.z + half.y, q.z + half.y, r.z + half.y]
		var d: float = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
		if absf(d) < 1e-6: continue
		for j in range(ceili(minf(y[0], minf(y[1], y[2]))), floori(maxf(y[0], maxf(y[1], y[2]))) + 1):
			for k in range(ceili(minf(x[0], minf(x[1], x[2]))), floori(maxf(x[0], maxf(x[1], x[2]))) + 1):
				var b0: float = ((y[1] - y[2]) * (k - x[2]) + (x[2] - x[1]) * (j - y[2])) / d
				var b1: float = ((y[2] - y[0]) * (k - x[2]) + (x[0] - x[2]) * (j - y[2])) / d
				if b0 < -1e-4 or b1 < -1e-4 or b0 + b1 > 1.0001 or k < 0 or j < 0 or k >= w: continue
				h[j * w + k] = b0 * p.y + b1 * q.y + (1.0 - b0 - b1) * r.y
	_maps[s] = [s.mesh, w, h]
	return _maps[s]


func _high(s: Sheet, at: Vector2) -> float:
	var m := _map(s)
	var w: int = m[1]
	var h: PackedFloat32Array = m[2]
	var i := int(at.x)
	var j := int(at.y)
	if at.x < 0.0 or at.y < 0.0 or i + 1 >= w or (j + 1) * w + i + 1 >= h.size(): return NAN
	return lerpf(lerpf(h[j * w + i], h[j * w + i + 1], at.x - i), lerpf(h[(j + 1) * w + i], h[(j + 1) * w + i + 1], at.x - i), at.y - j) + s.position.y / Sheet.MM


## Of every two sheets one lies wholly over the other.
func _apart(d: Desk, what: String, step := 1.0) -> void:
	var all := d.sheets
	for i in all.size(): for k in i:
		var a := all[k]
		var b := all[i]
		if (Vector2(a.position.x - b.position.x, a.position.z - b.position.z) / Sheet.MM).length() > (a.mm + b.mm).length() * 0.5: continue
		var least := INF
		var most := -INF
		var where := Vector2.ZERO
		var y := 0.0
		while y < b.mm.y:
			var x := 0.0
			while x < b.mm.x:
				var w := (Vector2(x, y) - b.mm * 0.5).rotated(-b.rotation.y) + Vector2(b.position.x, b.position.z) / Sheet.MM
				var q := (w - Vector2(a.position.x, a.position.z) / Sheet.MM).rotated(a.rotation.y) + a.mm * 0.5
				if q.x > 0.0 and q.y > 0.0 and q.x < a.mm.x and q.y < a.mm.y:
					var gap := _high(b, Vector2(x, y)) - _high(a, q)
					if not is_nan(gap):
						if gap < least:
							least = gap
							where = Vector2(x, y)
						most = maxf(most, gap)
				x += step
			y += step
		if least == INF: continue
		closest = minf(closest, maxf(least, -most))
		ok(least > LEAST or most < -LEAST, "%s: \"%s\" over \"%s\": %.2f mm at %s of it (at most %.1f)" % [what, _name(b), _name(a), least, where.round(), most])


## The same picture by picture while things are on the move.
func _film(s: float, what: String) -> void:
	var left := s
	while left > 0.0:
		await process_frame
		await process_frame
		left -= 2.0 / 60.0
		_apart(t.desk, "%s, %.2f s" % [what, s - left], 4.0)


func _name(s: Sheet) -> String: return "a photograph" if s.page == null else String(s.page.name) if s.page.name == "Chart" else s.page.words(1).left(24).replace("\n", " ")


func _fill(many: int, tanks: Array, host := true) -> void:
	net.leave()
	net.create("Сергей")
	net.port.close()
	net.finder.stop()
	for i in many - 1:
		var p := Room.Person.new()
		p.id = i + 2
		p.name = "Танкист %d" % (i + 1)
		net.room.people.append(p)
	for side in 2: net.room.set_many(side, tanks[side])
	net.room.distribute()
	if not host:
		net.link.hosting = false
		net.link.me = 3


func _lay(what: String, side: String) -> void:
	net.leave()
	net.link.me = 1
	match what:
		"front", "slides", "lifts": await t.front()
		"free", "settings", "note":
			await t.front()
			if what == "note": t.tell("Проверка записки от руки, несколько строк подряд, чтобы их сложить.")
			else: t._chosen("fight" if what == "free" else "settings")
		"folders": await t.folders()
		"order": await t.order(side)
		"report":
			var c := Chapter.new().setup("malinava", side)
			c.end = "won"
			var b := Battle.new()
			b.clock = 700.0
			b.tally = {"shots": 14, "hits": 9, "pens": 6, "taken": 3}
			await t.report(c, b)
			b.free()
		"wait":
			await t.wait(menu.tank, "МАЛИНОВКА", ["Кампания", "", "Латвия"], "Загружаю карту.")
			t.waits("Ждём: Вася, Танкист 3, Очень длинное имя 20")
		"door":
			await t.together(lobby)
			net.finder.stop()
			lobby.join("EYNN-ZGHU-W58Z")
		"host", "swap", "raise", "guest", "full", "advice":
			_fill(16 if what == "full" else 6, [5, 5] if what == "full" else [2, 3], what != "guest")
			await t.together(lobby)
			if what == "advice": t.others.advise({"state": "shut", "why": "Роутер молчит", "home": ["192.168.1.5"], "port": 27341, "code": "ABCD"})


func _run() -> void:
	await process_frame
	Menu.drives = true
	menu = Menu.new()
	root.add_child(menu)
	t = TablePages.new().setup(menu)
	root.add_child(t)
	net = Online.new()
	root.add_child(net)
	lobby = Lobby.new().setup(net, "Сергей")
	var a := OS.get_cmdline_user_args()
	for what: String in (ALL if a.is_empty() else Array(a)): for side: String in ["de", "ru"]:
		menu.tank = "tiger" if side == "de" else "t34"
		menu.whose = side
		var name_ := "%s %s" % [what, side]
		if what == "pause":
			for where: String in ["fight", "hangar", "table"]:
				var d := Desk.new(side, where != "table")
				SettingsPage.lay(d, SettingsPage.pages(side, menu, where, func(_w: String) -> void: pass))
				root.add_child(d)
				await process_frame
				_apart(d, name_)
				d.free()
			continue
		await _lay(what, side)
		await _wait(1.0)
		_apart(t.desk, name_)
		match what:
			"slides":
				for how: String in ["fight", "settings"]:
					t._chosen(how)
					await _film(0.5, name_ + " " + how)
					_apart(t.desk, name_ + " " + how)
				t.tell("Проверка записки от руки, несколько строк подряд, чтобы их сложить.")
				await _film(0.5, name_ + " note")
			"lifts":
				await t.folders()
				await _wait(0.8)
				for i: int in [0, 1, 0]:
					t.row[i].page.first()
					await _film(0.25, "%s folder %d" % [name_, i])
			"swap":
				for i in 2:
					lobby.next_nation(0)
					lobby.changed.emit()
					var from := t.others._lists[0].position
					await _film(0.9, "%s %d" % [name_, i])
					ok(from.distance_to(t.others._lists[0].position) > 0.5, name_ + ": the lists do not change places")
					_apart(t.desk, name_ + " done")
			"raise":
				for q: Sheet in t.others.sheets:
					t.others._bow(q)
					ok(t.desk.picked == q or t.desk._on_it(q).all(func(o: Node3D) -> bool: return not o is Sheet), "%s: what he bends over does not come on top" % name_)
					await _film(0.7, "%s \"%s\" up" % [name_, _name(q)])
					_apart(t.desk, name_ + " up")
					for o: Sheet in t.desk.sheets: if o != q and o.over(q, -1.0) and t.desk.picked == q:
						for i in 5: for k in 5:
							var p := q.mm * Vector2(i + 0.5, k + 0.5) / 5.0
							var w := (p - q.mm * 0.5).rotated(-q.rotation.y) + Vector2(q.position.x, q.position.z) / Sheet.MM
							var u := (w - Vector2(o.position.x, o.position.z) / Sheet.MM).rotated(o.rotation.y) + o.mm * 0.5
							if Rect2(Vector2.ZERO, o.mm).grow(-2.0).has_point(u): ok(_high(q, p) > _high(o, u), "%s: \"%s\" still lies over it" % [name_, _name(o)])
					t.others._rise()
					await _film(0.7, "%s \"%s\" down" % [name_, _name(q)])
	print("sheets: %s, %d pairs, the closest %.2f mm" % ["all right" if bad == 0 else "%d wrong" % bad, n, closest])
	quit(1 if bad else 0)
