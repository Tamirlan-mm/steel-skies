class_name Chart extends Node3D
## The commander's paper map in its case, held under the eyes of whoever has asked for it: the Red Army's 1:50 000 in a
## planshet, the "Deutsche Heereskarte" 1:100 000 on a board. The commander's pencil keeps on it where they are
## themselves and the way they have come, and nothing of the enemy. What is drawn on it stays for the fight.
## It lies still: all the ground they fight for before his eyes, or the wheel brings it a step nearer. The mouse has the pencil.
## The sheets are made by tools/map/chart_rkka.py and chart_heer.py, the cases by chart_case.py, what is written on them by hand by chart_hand.py.

signal drawn(marks: Array)
signal lettered                  ## he wants the names in another language: `letters`

const DIR := "res://assets/places/malinava/"
const SIDE := {"t34": "rkka", "tiger": "heer", "ru": "rkka", "de": "heer"}      ## by the tank or by the side of a chapter
## the case, mm: its size, the window in it (middle, half the size), whether there is celluloid over
## the sheet; how wide the pencil is and what the rubber takes, mm, for the one sheet is seen twice as large as the other;
## how long the sign of a tank is, mm; and what each army drew with: its own, the enemy
const CASE := {
	"rkka": {"size": Vector2(300, 246), "window": Vector4(0, 3, 122, 95), "glazed": 1.0, "line": 0.56, "rub": 1.6, "sign": 4.6, "own": "red", "foe": "blue"},
	"heer": {"size": Vector2(252, 214), "window": Vector4(0, 0, 124.5, 105.5), "glazed": 0.0, "line": 0.30, "rub": 0.85, "sign": 2.3, "own": "blue", "foe": "red"},
}
const WAX := {"red": Color(0.70, 0.10, 0.08), "blue": Color(0.10, 0.20, 0.62)}
const LOOK := -0.66              ## rad he bends his head down to it
const FOV := 58.0                ## of his eye over the sheet, degrees from top to bottom
const SEES := [4200.0, 800.0]    ## m of the land from the middle of the picture to its top: as he takes it up, and nearest; farthest he has the whole case before him
const FIELD := 1950.0            ## and so many with the whole field and what lies round it: no closer look goes past that
const NOTCH := 1.25              ## times nearer or farther by one notch of the wheel
const LINE := 0.62               ## mm, a pencil no longer sharp, on a sheet that lies on the table
const EVERY := 15.0              ## m between two places of the way they have come
const PAPER := {"rkka": Color(0.87, 0.84, 0.72), "heer": Color(0.865, 0.855, 0.815)}
const TONGUES := {"de": "немецкие", "ru": "русские", "en": "английские"}
const KEYS := ["мышь — вести карандаш   ·   левая кнопка — рисовать   ·   правая — другой цвет: %s   ·   нажать колёсико и вести — стереть",
	"колесо — ближе или дальше   ·   N — надписи: %s   ·   Shift — поднять глаза от карты   ·   M — убрать карту"]

static var _sheets := {}         ## army -> what the .json of its sheet says
static var mine := "rkka"        ## whose sheet our crew reads: the reports go by it
static var letters := ""         ## "ru", "de" or "en": the language the names are written in beside the print; nothing: only what is printed (Menu.letters)

var player: Player
var army := "rkka"
var on := false                  ## he holds it, or is taking it up
var k := 0.0                     ## 0..1 how far it is up
var glance := 0.0                ## 0..1 he looks over it at the field
var colour := "red"
var marks: Array = []            ## what is drawn: {"colour": "red" or "blue", "points": PackedVector2Array in metres of the game, x and z}
var sees: float = SEES[0]         ## m from the middle of the picture to its top; he holds it next time as he did
var at := Vector2.ZERO           ## mm on the sheet: what lies in the middle of the picture
var tip := Vector2.ZERO          ## mm on the sheet: the point of the pencil
var track := PackedVector2Array()  ## the way they have come since the fight began, metres of the game
var pen := false                 ## it touches the paper
var rehearse := false            ## drawn though he does not hold it, behind the sheet of the beginning, so that the first look does not stop the picture
var _at := Vector2.ZERO          ## the same two on the way there
var _reach := 0.0
var _hand := Vector2.ZERO        ## 0..1 how much is to be seen of the first and the second language
var _aside := Vector2.ZERO       ## where he looks when he glances up, off his own yaw and pitch
var _sight := false              ## he was at the telescope before
var _case: MeshInstance3D
var _pencil := {}
var _lines := Node3D.new()
var _mats: Array[ShaderMaterial] = []
var _wax := {}
var _lift := 1.0
var _waits: PackedStringArray = []
var _meshes := {}                ## mark -> its MeshInstance3D, by its place in `marks`
var _out := 0.0
var _own: Array[MeshInstance3D] = []      ## where they are themselves and the way behind them; under each the paper, rubbed clean
var _own_at := Transform2D()
var _way_at := Vector2.INF


# ---- places and squares

static func sheet(of: String) -> Dictionary:
	if not _sheets.has(of):
		var f := DIR + "chart_%s.json" % of
		_sheets[of] = JSON.parse_string(FileAccess.get_file_as_string(f)) if FileAccess.file_exists(f) else {}
	return _sheets[of]


## Metres of the game -> mm on the sheet, from its upper left corner.
static func on_paper(p: Vector2, of: String) -> Vector2:
	var s := sheet(of)
	if s.is_empty(): return Vector2.ZERO
	return Vector2(s.uv[0][0] * p.x + s.uv[0][1] * p.y + s.uv[0][2], s.uv[1][0] * p.x + s.uv[1][1] * p.y + s.uv[1][2]) * Vector2(s.mm[0], s.mm[1])


static func on_land(q: Vector2, of: String) -> Vector2:
	var s := sheet(of)
	if s.is_empty(): return Vector2.ZERO
	var w := Vector2(q.x / s.mm[0] - s.uv[0][2], q.y / s.mm[1] - s.uv[1][2])
	var det: float = s.uv[0][0] * s.uv[1][1] - s.uv[0][1] * s.uv[1][0]
	return Vector2(w.x * s.uv[1][1] - w.y * s.uv[0][1], w.y * s.uv[0][0] - w.x * s.uv[1][0]) / det


## Easting and northing in the grid that is printed on the sheet, m.
static func grid(p: Vector2, of: String) -> Vector2:
	var s := sheet(of)
	if s.is_empty(): return Vector2.ZERO
	return Vector2(s.grid[0][0] * p.x + s.grid[0][1] * p.y + s.grid[0][2], s.grid[1][0] * p.x + s.grid[1][1] * p.y + s.grid[1][2])


## The square of the map as it goes over the radio. The Red Army reads the two figures at the side first,
## then the two at the top: «квадрат 0680», and closer «по улитке», the ninth part of it counted
## round from the upper left corner with 9 in the middle: «квадрат 0680, по улитке 5». The Wehrmacht's
## Planquadrat goes the other way, right and then up, and its lines stand two kilometres apart: «квадрат 80/06».
static func square(x: float, z: float, close := false, of := "") -> String:
	of = mine if of == "" else SIDE.get(of, of)
	var s := sheet(of)
	if s.is_empty(): return "квадрат неизвестен"
	var g := grid(Vector2(x, z), of) / 1000.0
	var step: float = s.km / 1000.0
	var c := (g / step).floor() * step
	var e := posmod(int(c.x), 100)
	var n := posmod(int(c.y), 100)
	if of == "heer": return "квадрат %02d/%02d" % [e, n] + (", точка %s — %s" % [_tenth(g.x), _tenth(g.y)] if close else "")
	if not close: return "квадрат %02d%02d" % [n, e]
	var in_ := ((g - c) * 3.0).floor().clamp(Vector2.ZERO, Vector2(2, 2))
	return "квадрат %02d%02d, по улитке %d" % [n, e, [[1, 2, 3], [8, 9, 4], [7, 6, 5]][2 - int(in_.y)][int(in_.x)]]


static func _tenth(v: float) -> String:
	return ("%04.1f" % fposmod(floorf(v * 10.0) / 10.0, 100.0)).replace(".", ",")


## A message with places in it, {x,z} in metres of the game, as that army says them:
## «Танки, {-500,860}!» -> «Танки, квадрат 0680!»
static func named(text: String, of := "") -> String:
	for m: RegExMatch in RegEx.create_from_string("\\{(-?\\d+), ?(-?\\d+)\\}").search_all(text): text = text.replace(m.get_string(), square(m.get_string(1).to_float(), m.get_string(2).to_float(), false, of))
	return text


## The sheet lying flat with pencil marks on it, for a page of the menu: no tank and nobody to hold it.
## `of`: "ru" or "de"; `marks` as they stand in a player's `marks`; `wide`: px across, nought for all there is.
static func picture(of: String, all: Array = [], wide := 2048) -> Texture2D:
	of = SIDE.get(of, of)
	var f := DIR + "chart_%s.webp" % of
	if not ResourceLoader.exists(f): return null
	var t: Texture2D = load(f)
	if wide <= 0: wide = t.get_width()
	if all.is_empty() and wide >= t.get_width(): return t
	var i := t.get_image()
	if i.is_compressed(): i.decompress()
	while i.get_width() >= wide * 2: i.shrink_x2()
	i.clear_mipmaps()
	i.convert(Image.FORMAT_RGBA8)
	if i.get_width() > wide: i.resize(wide, roundi(float(i.get_height()) * wide / i.get_width()), Image.INTERPOLATE_LANCZOS)
	for m: Dictionary in all: _pencil_on(i, m, of)
	i.generate_mipmaps()
	return ImageTexture.create_from_image(i)


static func _pencil_on(i: Image, m: Dictionary, of: String) -> void:
	var px := i.get_width() / float(sheet(of).mm[0])
	var r := maxf(LINE * 0.5 * px, 0.7) * (1.7 if m.points.size() == 1 else 1.0)
	var cover := {}
	var from := on_paper(m.points[0], of) * px
	for q: Vector2 in m.points:
		var to := on_paper(q, of) * px
		var n := maxi(1, ceili(from.distance_to(to) / 8.0))
		for k in n:
			var a := from.lerp(to, float(k) / n)
			var b := from.lerp(to, float(k + 1) / n)
			var box := Rect2(a, Vector2.ZERO).expand(b).grow(r + 1.0)
			for y in range(maxi(0, floori(box.position.y)), mini(i.get_height(), ceili(box.end.y))):
				for x in range(maxi(0, floori(box.position.x)), mini(i.get_width(), ceili(box.end.x))):
					var p := Vector2(x + 0.5, y + 0.5)
					var c := clampf(r + 0.5 - p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)), 0.0, 1.0)
					if c > cover.get(Vector2i(x, y), 0.0): cover[Vector2i(x, y)] = c
		from = to
	for p: Vector2i in cover:
		var was := i.get_pixelv(p)
		var on_ := was.lerp(WAX.get(m.colour, WAX.red), cover[p] * (0.62 + 0.30 * fposmod(sin(p.x * 41.3 + p.y * 289.1) * 43758.5, 1.0)))
		i.set_pixelv(p, Color(on_, was.a))


# ---- taking it up and putting it down

func setup(p: Player) -> Chart:
	player = p
	army = SIDE.get(p.tank.id, "rkka")
	mine = army
	colour = CASE[army].foe
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	top_level = true
	visible = false
	_lines.position.z = 0.00025
	add_child(_lines)
	var s := sheet(army)
	if s.is_empty(): return self
	at = on_paper(Vector2.ZERO, army)
	tip = at
	_at = at
	_reach = reach()
	# the big pictures are fetched while the fight begins
	_waits = [DIR + "chart_%s.webp" % army, DIR + "chart_%s_n.png" % army, DIR + "chart_%s_case.webp" % army, DIR + "chart_%s_case_n.png" % army, DIR + "chart_%s_hand.png" % army]
	if army == "heer": _waits.append_array([DIR + "chart_heer_board.webp", DIR + "chart_heer_board_n.png"])
	if Array(_waits).any(func(f: String) -> bool: return not ResourceLoader.exists(f)): _waits.clear()
	for f: String in _waits: ResourceLoader.load_threaded_request(f)
	return self


func _exit_tree() -> void:          # what was asked for has to be fetched, or it is never let go
	if _case == null: for f: String in _waits: ResourceLoader.load_threaded_get(f)
	_waits.clear()


## All of it is there: put the case together. Until then the key does nothing yet.
func _ready_to_hold(now := false) -> bool:
	if _case != null: return true
	if _waits.is_empty(): return false
	if not now: for f: String in _waits: if ResourceLoader.load_threaded_get_status(f) == ResourceLoader.THREAD_LOAD_IN_PROGRESS: return false
	var t: Array = []
	for f: String in _waits: t.append(ResourceLoader.load_threaded_get(f))
	var c: Dictionary = CASE[army]
	var m := _mat("chart")
	for a: Array in [["sheet", t[0]], ["sheet_n", t[1]], ["over", t[2]], ["over_n", t[3]], ["hand", t[4]]]: m.set_shader_parameter(a[0], a[1])
	if t.size() > 5: for a: Array in [["board", t[5]], ["board_n", t[6]]]: m.set_shader_parameter(a[0], a[1])
	else: for a: Array in [["board", _plain(Color(0.20, 0.13, 0.08))], ["board_n", _plain(Color(0.5, 0.5, 1.0))]]: m.set_shader_parameter(a[0], a[1])
	m.set_shader_parameter("paper", Vector2(sheet(army).mm[0], sheet(army).mm[1]))
	m.set_shader_parameter("stock", PAPER[army])
	var strip: Array = written(army).rect
	m.set_shader_parameter("hand_at", Vector4(strip[0], strip[1], strip[2], strip[3]))
	_hand = _wanted()
	var q := QuadMesh.new()
	q.size = (c.size as Vector2) * 0.001
	_case = _piece(q, m)
	add_child(_case)
	for w: String in WAX:
		_wax[w] = _pencil_of(WAX[w], t[2], 0)
		_pencil[w] = _piece(_stick(w), _mat("chart_pencil"))
		add_child(_pencil[w])
	for i in 4:
		_own.append(_piece(null, _pencil_of(PAPER[army] if i % 2 == 0 else WAX[c.own], t[2], i + 1)))
		(_own[i].material_override as ShaderMaterial).set_shader_parameter("ground", [0.62, 0.0, 0.92, 0.0][i])
		_lines.add_child(_own[i])
	for x: ShaderMaterial in _mats: for a: String in ["size", "window", "glazed"]: x.set_shader_parameter(a, c[a])
	redraw()
	return true


func _mat(name_: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % name_)
	_mats.append(m)
	player.view.inside_mats.append(m)          # the lamps of the tank burn for it as well
	m.set_shader_parameter("hatch_at", player.view.VENTS[1][1])
	m.set_shader_parameter("lamp_at", Vector3(0.697, 0.80, 0.06) if player.tank.id == "tiger" else Vector3(0.52, 0.78, -0.12))
	return m


## What a line on the sheet is drawn with. `rank`: which lies over which.
func _pencil_of(c: Color, over: Texture2D, rank: int) -> ShaderMaterial:
	var m := _mat("chart_mark")
	m.set_shader_parameter("colour", c)
	m.set_shader_parameter("over", over)
	m.set_shader_parameter("grain", 0.56 / float(CASE[army].line))
	m.render_priority = rank
	return m


static func _plain(c: Color) -> ImageTexture:
	var i := Image.create(4, 4, false, Image.FORMAT_RGBA8)
	i.fill(c)
	return ImageTexture.create_from_image(i)


func _piece(m: Mesh, paint: Material) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = m
	o.material_override = paint
	o.layers = 4
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	o.extra_cull_margin = 1.0
	return o


## A pencil red at one end and blue at the other, six-sided, lying along +z with the end `w` at nought.
static func _stick(w: String) -> ArrayMesh:
	var a: Color = Color(0.52, 0.045, 0.035) if w == "red" else Color(0.035, 0.075, 0.34)
	var b: Color = Color(0.035, 0.075, 0.34) if w == "red" else Color(0.52, 0.045, 0.035)
	var wood := Color(0.50, 0.31, 0.16, 0.1)
	var parts := [[0.0, 0.0003, 0.0035, 0.0010, Color(a, 0.3)], [0.0035, 0.0010, 0.0130, 0.0036, wood], [0.0130, 0.0036, 0.070, 0.0036, Color(a, 0.8)], [0.070, 0.0036, 0.127, 0.0036, Color(b, 0.8)], [0.127, 0.0036, 0.1365, 0.0010, wood], [0.1365, 0.0010, 0.140, 0.0003, Color(b, 0.3)]]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for p: Array in parts:
		for i in 6:
			var u := TAU * i / 6.0
			var v := TAU * (i + 1) / 6.0
			var n := Vector3(cos((u + v) * 0.5), sin((u + v) * 0.5), (float(p[1]) - float(p[3])) / (float(p[2]) - float(p[0]))).normalized()
			for q: Array in [[0, u], [2, v], [2, u], [0, u], [0, v], [2, v]]:
				st.set_color(p[4])
				st.set_normal(n)
				st.add_vertex(Vector3(cos(q[1]) * float(p[q[0] + 1]), sin(q[1]) * float(p[q[0] + 1]), float(p[q[0]])))
	return st.commit()


## Whoever asks for it is handed it: alive, and with whole arms. In truth it stayed with the commander, but
## nobody finds his way without it.
func allowed(say := false) -> bool:
	var p := player
	if p.dead >= 0.0 or p.away or not p.able() or not p.tank.alive(): return false
	for w: Dictionary in p.tank.vitals.wounds.get(Player.ROLES[p.seat], []):
		if w.limb in ["arm", "burn"] and w.how > 1:
			if say: p.battle.said.emit("Карту не удержать: " + ("ранена рука" if w.limb == "arm" else "обожжены руки"), "warn")
			return false
	return true


func take_up() -> void:
	if on or not allowed(true): return
	if not _ready_to_hold():
		player.battle.said.emit("Карта ещё в сумке, подожди" if not _waits.is_empty() else "Карты этого места нет", "plain")
		return
	on = true
	at = on_paper(Vector2.ZERO, army)
	_at = at
	_reach = reach()
	tip = _seen(on_paper(_place(), army) + Vector2(1.1, 0.9) * float(CASE[army].sign))      # the pencil beside his own tank
	_here(true)
	_sight = player.sight
	player.sight = false
	player.zoom = false
	player._near = false
	_aside = Vector2.ZERO


func put_down(at_once := false) -> void:
	if on and _sight and player.seat in [Player.Seat.GUNNER, Player.Seat.RADIO] and not at_once: player.sight = true
	on = false
	pen = false
	if at_once:
		k = 0.0
		visible = false


# ---- the hands

## Whether the event was for the map.
func input(e: InputEvent) -> bool:
	if e.is_action_pressed("chart"):
		if on: put_down()
		else: take_up()
		return true
	if not on: return false
	if e is InputEventMouseMotion:
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and DisplayServer.get_name() != "headless": return true
		if Input.is_action_pressed("sight"): _aside = (_aside + Vector2(-e.relative.x, -e.relative.y) * 0.0021 * player.sens).clamp(Vector2(-2.6, -1.0), Vector2(2.6, 1.2))
		else: slide(e.relative)
		return true
	if e.is_action_pressed("farther"): bring(1)
	elif e.is_action_pressed("nearer"): bring(-1)
	elif e.is_action_pressed("fire"): touch(true)
	elif e.is_action_released("fire"): touch(false)
	elif e.is_action_pressed("zoom"): swap()
	elif e.is_action_pressed("chart_names"): reletter()
	elif e.is_action_pressed("show"): if e is InputEventMouseButton: rub()
	elif not (e.is_action("sight") or e.is_action("zoom") or e.is_action("show")): return false
	return true


## From the middle of the picture to its corner, mm on the sheet.
func half(m := sees) -> Vector2:
	var h: float = m * 1000.0 / float(sheet(army).scale)
	var s := player.get_viewport().get_visible_rect().size if player.is_inside_tree() else Vector2(16, 9)
	return Vector2(h * s.x / maxf(s.y, 1.0), h)


## The distance to the paper, m.
func reach() -> float:
	return half().y * 0.001 / tan(deg_to_rad(FOV * 0.5))


## Farthest: the whole case with some of the turret round it.
func farthest() -> float: return (CASE[army].size as Vector2).y * 0.56 * float(sheet(army).scale) / 1000.0


## So many notches of the wheel nearer, or farther. What lies under the pencil stays under it, as far as the field goes.
func bring(notches: float) -> void:
	var was := half()
	sees = clampf(sees * pow(NOTCH, -notches), SEES[1], farthest())
	if is_equal_approx(half().y, was.y): return
	var room := (half(FIELD) - half()).max(Vector2.ZERO)
	var mid := on_paper(Vector2.ZERO, army)
	at = (tip - (tip - at) * half().y / was.y).clamp(mid - room, mid + room)
	tip = _seen(tip)


## The mouse has gone so many pixels, and the pencil with it.
func slide(px: Vector2) -> void:
	tip = _seen(tip + px * 1.7 * player.sens * reach())
	if pen: _go_on()
	elif Input.is_mouse_button_pressed(MOUSE_BUTTON_MIDDLE): rub()


## The nearest place to it that he sees.
func _seen(p: Vector2) -> Vector2:
	var w: Vector4 = CASE[army].window
	var h := (half() * 0.95).min(Vector2(w.z, w.w) * 0.97)
	return p.clamp(at - h, at + h)


# ---- the names

## What stands on the sheet by hand: where that strip of it lies, in mm, which languages, and each name in all of them.
static func written(of: String) -> Dictionary:
	return sheet(of + "_hand")


## The languages of the sheet, its own first.
static func tongues(of: String) -> Array:
	return [written(of).print] + (written(of).words as Array)


func reads() -> String:
	return letters if letters in tongues(army) else str(tongues(army)[0])


func reletter() -> void:
	var all := tongues(army)
	var to: String = all[(all.find(reads()) + 1) % all.size()]
	letters = "" if to == all[0] else to
	lettered.emit()


func _wanted() -> Vector2:
	return [Vector2.ZERO, Vector2(1, 0), Vector2(0, 1)][tongues(army).find(reads())]


# ---- the pencil and the rubber

func swap() -> void:
	touch(false)
	colour = "blue" if colour == "red" else "red"


func touch(down: bool) -> void:
	if down == pen: return
	pen = down
	if down:
		marks.append({"colour": colour, "points": PackedVector2Array([on_land(tip, army)])})
		_draw_mark(marks.size() - 1)
	else: drawn.emit(marks)


func _go_on() -> void:
	var m: Dictionary = marks[-1]
	var p := on_land(tip, army)
	if on_paper((m.points as PackedVector2Array)[-1], army).distance_to(tip) < float(CASE[army].line) * 0.5: return
	m.points.append(p)
	_draw_mark(marks.size() - 1)


## The rubber takes away what is under it; what is left of a line are two lines.
func rub() -> void:
	var out: Array = []
	var hit := false
	for m: Dictionary in marks:
		var run := PackedVector2Array()
		var whole := true
		for p: Vector2 in _dense(m.points):
			if on_paper(p, army).distance_to(tip) > float(CASE[army].rub):
				run.append(p)
				continue
			whole = false
			if run.size() > 1: out.append({"colour": m.colour, "points": run})
			run = PackedVector2Array()
		if whole: out.append(m)
		elif run.size() > 1: out.append({"colour": m.colour, "points": run})
		hit = hit or not whole
	if not hit: return
	marks = out
	redraw()
	drawn.emit(marks)


## With points every 40 m at least, so that a rubber finds the middle of a long straight line.
func _dense(p: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array([p[0]])
	for i in range(1, p.size()):
		var n := ceili(p[i - 1].distance_to(p[i]) / 40.0)
		for j in range(1, n + 1): out.append(p[i - 1].lerp(p[i], float(j) / n))
	return out


## Marks that came from another place (the net): everything is drawn anew.
func lay(all: Array) -> void:
	marks = all
	redraw()


func redraw() -> void:
	for o: Node in _meshes.values(): o.queue_free()
	_meshes.clear()
	if _case != null: for i in marks.size(): _draw_mark(i)
	if on: _here(true)


func _place() -> Vector2:
	return Vector2(player.tank.position.x, player.tank.position.z)


## He keeps count of the way whether he holds the map or not. A straight piece needs no places between its ends; while they
## stand nothing is added.
func _keep_count() -> void:
	var p := _place()
	var gone := p.distance_to(track[-1]) if not track.is_empty() else INF
	if gone < EVERY: return
	if gone > 200.0: track.clear()          # they have been put there
	var n := track.size()
	if n > 1 and track[n - 2].distance_to(p) < 120.0 and track[n - 1].distance_to(Geometry2D.get_closest_point_to_segment(track[n - 1], track[n - 2], p)) < 1.5: track[n - 1] = p
	else: track.append(p)


## The sign of a tank in the colour of his own side, a lozenge with the Red Army and an oblong with the Wehrmacht, its gun the way
## the hull looks; behind it the way they have come, in small strokes. The paper under them is rubbed clean, or a wood would swallow them.
func _here(now := false) -> void:
	if _case == null: return
	var p := _place()
	var h := player.tank.heading()
	if now or p.distance_to(_own_at.origin) > 0.5 or absf(wrapf(h - _own_at.get_rotation(), -PI, PI)) > 0.01:
		_own_at = Transform2D(h, p)
		_sign(on_paper(p, army), (on_paper(p + Vector2(sin(h), cos(h)) * 100.0, army) - on_paper(p, army)).normalized())
	if now or p.distance_to(_way_at) > 4.0:
		_way_at = p
		var line := track.duplicate()
		if not line.is_empty() and line[-1].distance_to(p) > 1.0: line.append(p)
		for i in line.size(): line[i] = on_paper(line[i], army)
		var w: float = CASE[army].line
		var some := line.size() > 1
		_own[0].mesh = _ribbon([line], w * 2.1) if some else null
		_own[1].mesh = _ribbon(_strokes(line, w * 2.3, w * 1.5), w * 0.75) if some else null


## `c`: mm on the sheet; `f`: the way it looks there.
func _sign(c: Vector2, f: Vector2) -> void:
	var l: float = CASE[army].sign
	var side := Vector2(-f.y, f.x)
	var body := PackedVector2Array()
	for q: Vector2 in [Vector2(0.52, 0), Vector2(0, 0.31), Vector2(-0.52, 0), Vector2(0, -0.31)] if army == "rkka" else [Vector2(0.46, 0.25), Vector2(-0.46, 0.25), Vector2(-0.46, -0.25), Vector2(0.46, -0.25)]:
		body.append(c + (f * q.x + side * q.y) * l)
	var round_ := body.duplicate()
	round_.append_array([body[0], body[1]])
	var gun := PackedVector2Array([c + f * l * 0.3, c + f * l * 1.15])
	_own[2].mesh = _ribbon([round_, gun], l * 0.36, body)
	_own[3].mesh = _ribbon([round_, round_, gun, gun], l * 0.10, body)


## A line in strokes of `long` with `gap` between them, mm.
static func _strokes(p: PackedVector2Array, long: float, gap: float) -> Array:
	var out: Array = []
	var run := PackedVector2Array([p[0]])
	var left := long
	var down := true
	for i in range(1, p.size()):
		var a := p[i - 1]
		while a.distance_to(p[i]) > left:
			a = a.move_toward(p[i], left)
			if down:
				run.append(a)
				out.append(run)
			run = PackedVector2Array([a])
			down = not down
			left = long if down else gap
		left -= a.distance_to(p[i])
		run.append(p[i])
	if down and run.size() > 1: out.append(run)
	return out


func _draw_mark(i: int) -> void:
	if _case == null: return
	var m: Dictionary = marks[i]
	if not _meshes.has(i):
		_meshes[i] = _piece(null, _wax.get(m.colour, _wax.red))
		_lines.add_child(_meshes[i])
	var p := PackedVector2Array()
	for q: Vector2 in m.points: p.append(on_paper(q, army))
	var w: float = CASE[army].line
	if p.size() == 1:                # a dot
		p = PackedVector2Array([p[0] - Vector2(w * 0.5, 0), p[0], p[0] + Vector2(w * 0.5, 0)])
		w *= 1.7
	(_meshes[i] as MeshInstance3D).mesh = _ribbon([p], w)


## Lines on the sheet, all in mm, `w` wide; `full`: a figure that is filled as well.
static func _ribbon(lines: Array, w: float, full := PackedVector2Array()) -> ArrayMesh:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for q in full:
		v.append(Vector3(q.x, -q.y, 0.0) * 0.001)
		uv.append(Vector2(0.0, q.y))
	for i in range(2, full.size()): idx.append_array([0, i - 1, i])
	for p: PackedVector2Array in lines:
		var way := 0.0
		for i in p.size():
			var d := (p[mini(i + 1, p.size() - 1)] - p[maxi(i - 1, 0)]).normalized()
			var side := Vector2(-d.y, d.x)
			if i > 0: way += p[i].distance_to(p[i - 1])
			for s: float in [-1.0, 1.0]:
				var q := p[i] + side * s * w * 0.75 + (d * w * 0.3 if i == p.size() - 1 else -d * w * 0.3 if i == 0 else Vector2.ZERO)
				v.append(Vector3(q.x, -q.y, 0.0) * 0.001)
				uv.append(Vector2(s, way))
			var n := v.size()
			if i > 0: idx.append_array([n - 4, n - 3, n - 2, n - 2, n - 3, n - 1])
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = idx
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	out.custom_aabb = AABB(Vector3(-1, -1, -1), Vector3(2, 2, 2))
	return out


# ---- every frame

func step(dt: float) -> void:
	if _case == null: _ready_to_hold(rehearse)
	if player.tank.alive() and not player.away: _keep_count()
	if on and not allowed(): put_down(player.dead >= 0.0)
	k = move_toward(k, 1.0 if on else 0.0, dt / 0.42)
	if rehearse: k = 1.0
	visible = k > 0.0 and _case != null
	if on:
		_here()
		if not Input.is_action_pressed("fire") and DisplayServer.get_name() != "headless": touch(false)
	else: _aside = _aside.lerp(Vector2.ZERO, 1.0 - exp(-dt * 9.0))
	var up_ := on and Input.is_action_pressed("sight")
	glance = move_toward(glance, 1.0 if up_ else 0.0, dt / 0.25)
	if not up_ and glance <= 0.0: _aside = Vector2.ZERO
	var soon := 1.0 - exp(-dt * 11.0)
	_reach = lerpf(_reach, reach(), soon)          # both by the same share: then the paper under the pencil does not stir
	_at = _at.lerp(at, soon)
	if _case != null: _hand = _hand.move_toward(_wanted(), dt * 5.0)
	_lift = lerpf(_lift, 0.0 if pen else 1.0, 1.0 - exp(-dt * 22.0))


## Where he looks while he holds it: down at it, and over it when he glances up.
func gaze(yaw: float, pitch: float) -> Vector2:
	var s := smoothstep(0.0, 1.0, k)
	var g := smoothstep(0.0, 1.0, glance)
	return Vector2(yaw + _aside.x * g, clampf(lerpf(lerpf(pitch, LOOK, s), pitch + _aside.y, g * s), -1.2, 1.1))


## The case goes with his body, and his head is knocked about before it. `eye`: his eye without the
## knocks; `off`: how far they have thrown it; `lean`: what he feels as up.
func place(eye: Vector3, off: Vector3, yaw: float, lean: Vector3, sway: Vector3) -> void:
	if not visible: return
	var s := smoothstep(0.0, 1.0, k)
	var down := LOOK - (1.0 - s) * 0.75
	var q := Basis(Quaternion(Vector3.UP, lean)) if lean.dot(Vector3.UP) < 0.99999 else Basis.IDENTITY
	var f := q * Vector3(sin(yaw) * cos(down), sin(down), cos(yaw) * cos(down))
	var right := f.cross(q * Vector3.UP).normalized()
	var b := Basis(right, right.cross(f).normalized(), -f)
	var far := _reach
	var c4: Vector4 = CASE[army].window
	b = b * Basis(Vector3.RIGHT, -0.05) * Basis.from_euler(sway * 0.8)
	global_transform = Transform3D(b, eye - off * 0.75 * minf(1.0, far * 4.0) + f * far - b * Vector3(c4.x, -c4.y, 0.0) * 0.001)      # the middle of the window before the eye
	_out = 1.0 if player.head_out() else 0.0
	var to: Transform3D = (player.view.frames.turret.global_transform as Transform3D).affine_inverse()
	for m: ShaderMaterial in _mats:
		m.set_shader_parameter("at", _at)
		m.set_shader_parameter("outside", _out)
		m.set_shader_parameter("used", 2.6)
		m.set_shader_parameter("to_turret", to)
	(_case.material_override as ShaderMaterial).set_shader_parameter("hand_on", _hand)
	for w: String in _pencil:
		var o: MeshInstance3D = _pencil[w]
		o.visible = rehearse or w == colour and on and k > 0.8
		if not o.visible: continue
		var hand := Vector3(0.52, -0.50, 0.95).normalized()
		var size_ := far * 2.2
		var z := hand
		var x := z.cross(Vector3.UP).normalized()
		o.transform = Transform3D(Basis(x, z.cross(x), z) * size_, Vector3(tip.x - _at.x + c4.x, _at.y - tip.y - c4.y, 0.35 * minf(1.0, size_ * 5.0)) * 0.001 + (hand * 0.6 + Vector3(0, 0, 0.6)) * 0.012 * _lift * size_)


## What the keys do, for the top of the screen.
func words() -> String:
	return KEYS[0] % ["красный" if colour == "red" else "синий"] + "   ·   " + KEYS[1] % TONGUES[reads()]
