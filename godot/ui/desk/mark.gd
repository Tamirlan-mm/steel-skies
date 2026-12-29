class_name Mark extends Control
## Whatever stands on a Page: typed, printed, stamped or drawn by hand. The pieces themselves are in
## pieces.gd and are put down by the calls of Page. Everything here is in units of a tenth of a mm.

signal used                     ## the player has done something with it

const U := 10.0                 ## units in one mm of paper
const RIBBON := {"de": Color("1d1923"), "ru": Color("1f1a16")}
const RED := Color(0.71, 0.10, 0.07)          ## crayon: what you have chosen
const BLUE := Color(0.10, 0.20, 0.58)         ## crayon: our own way on the map
const LEAD := Color(0.17, 0.17, 0.19)         ## pencil: numbers and names the player writes
const VIOLET := Color(0.27, 0.19, 0.46)       ## stamps and the ink of Soviet clerks
const NAVY := Color(0.13, 0.18, 0.33)
const PRINT := Color(0.13, 0.115, 0.105)
const FONTS := "res://ui/desk/fonts/"
const TIME := 0.15              ## s a stroke of the pencil takes
const ROUND := 0.24             ## s a ring takes
const PALE := 0.22              ## s in which a ring that holds no more goes away
const HANDS := {"de": "hand", "ru": "quick"}  ## each army has its own handwriting

static var _fonts := {}
static var _paints := {}

var page: Page
var chance := RandomNumberGenerator.new()
var hot := false                ## the pointer or the keys are on it
var _strokes: Array[Stroke] = []


static func font(name_: String) -> Font:
	if not _fonts.has(name_):
		var f: Font
		match name_:
			"de", "ru":
				var v := FontVariation.new()
				v.base_font = load(FONTS + ("TT2020StyleE-Regular.woff2" if name_ == "de" else "TT2020StyleB-Regular.woff2"))
				v.fallbacks = [load("res://ui/PTMono-latin.woff"), load("res://ui/PTMono-cyrillic.woff")]
				f = v
			"hand": f = load(FONTS + "BadScript-Regular.ttf")
			"quick": f = load(FONTS + "MarckScript-Regular.ttf")
			"book": f = load(FONTS + "OldStandard-Regular.ttf")
			"book_bold": f = load(FONTS + "OldStandard-Bold.ttf")
			"book_slant": f = load(FONTS + "OldStandard-Italic.ttf")
			"title": f = load(FONTS + "Oranienbaum-Regular.ttf")
			_:                            # its Cyrillic is the Russian one whatever tongue the system has
				var s := FontVariation.new()
				s.base_font = load(FONTS + "Oswald.ttf")
				s.variation_opentype = {"wght": 700 if name_ == "block" else 400}
				f = s
		_fonts[name_] = f
	return _fonts[name_]


## The material of a stroke ("crayon", "lead", "pen", "rule") or of letters ("ribbon", "print", "stamp", "script", "wet").
static func paint(kind: String) -> ShaderMaterial:
	if not _paints.has(kind):
		var m := ShaderMaterial.new()
		var stroke := kind in ["crayon", "lead", "pen", "rule"]
		m.shader = load("res://shaders/desk_%s.gdshader" % ("stroke" if stroke else "ink"))
		m.set_shader_parameter("web", load("res://ui/desk/tex/web.webp"))
		for a: Array in {"crayon": [["tooth", 1.0], ["soft", 0.45]], "lead": [["tooth", 0.50], ["soft", 0.5]], "pen": [["tooth", 0.10], ["soft", 0.35]], "rule": [["tooth", 0.12], ["soft", 0.3]],
				"ribbon": [["tooth", 0.34], ["cloth", 0.10]], "print": [["tooth", 0.12]], "stamp": [["tooth", 0.55], ["patch", 0.75]], "script": [["tooth", 0.80]], "wet": [["tooth", 0.10]]}[kind]:
			m.set_shader_parameter(a[0], a[1])
		_paints[kind] = m
	return _paints[kind]


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	focus_mode = Control.FOCUS_NONE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR


## The sheet has to be drawn anew.
func stir() -> void:
	queue_redraw()
	if page: page.stir()


## Something to be clicked and reached by the keys. The pointer takes the keys with it, so there is one mark and never two.
func alive() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	mouse_entered.connect(grab_focus)
	focus_entered.connect(func() -> void:
		hot = true
		if page: page.heard.emit("hover")
		_warm(true))
	focus_exited.connect(func() -> void:
		hot = false
		_warm(false))


func _warm(_on: bool) -> void: pass


## What it is for a player who has it read out, and for the tests.
func says() -> String: return ""


## Where its letters are, units from its own corner.
func ink() -> Rect2: return Rect2(Vector2.ZERO, call("wants") if has_method("wants") else size)


## Letters that could not be written because the type has none.
func lost() -> String: return ""


## A line by hand through `points` (units, from the left upper corner of this piece), under the letters.
func stroke(points: PackedVector2Array, wide: float, colour: Color, kind := "crayon", grown := 1.0) -> Stroke:
	var s := Stroke.new()
	s.points = points
	s.wide = wide
	s.colour = colour
	s.grown = grown
	s.material = paint(kind)
	if kind == "lead": s.press = 1.0
	s.nib = kind == "pen"
	s.show_behind_parent = kind != "pen"
	s.of = self
	s.chance = chance.randi()
	add_child(s)
	_strokes.append(s)
	return s


## A long stroke as the hand draws it from left to right: a little uphill, a little bent.
func sweep(from: Vector2, to: Vector2, bow := 0.012) -> PackedVector2Array:
	var out := PackedVector2Array()
	var d := to - from
	var n := Vector2(-d.y, d.x)
	var b := chance.randf_range(0.5, 1.0) * bow
	var w := chance.randf_range(-0.4, 0.4) * bow
	for i in 13:
		var t := i / 12.0
		out.append(from + d * t + n * (b * sin(t * PI) + w * sin(t * TAU)))
	return out


## A ring round what is written in `r`, as a hand draws it that is in a hurry: begun at the left above, once round, over its
## own beginning and out.
func ring(r: Rect2, wide := 11.0) -> Stroke:
	var c := r.get_center()
	var a := Vector2(maxf(r.size.x * 0.5 + 19.0, 32.0), maxf(r.size.y * 0.5 + 13.0, 30.0))
	var full := 2.0 + 0.9 * clampf((a.x / a.y - 1.0) / 3.0, 0.0, 1.0)         # round a long word it is no true oval
	var from := -2.25 + chance.randf_range(-0.25, 0.25)
	var tilt := chance.randf_range(-0.8, 0.3) * 6.0 / a.x
	var out := PackedVector2Array()
	for i in 27:
		var k := i / 26.0
		var w := from - TAU * 1.09 * k
		var p := Vector2(signf(cos(w)) * pow(absf(cos(w)), 2.0 / full), signf(sin(w)) * pow(absf(sin(w)), 2.0 / full)) * a
		p *= 1.0 + 0.035 * sin(k * 5.0 + from * 3.0)
		p += Vector2(0.0, lerpf(3.0, -6.0, k))
		out.append(c + p.rotated(tilt))
	return stroke(out, wide, RED, "crayon", 0.0)


## Which hand writes on this page.
func hand() -> String: return HANDS[page.side] if page else "hand"


func _hand_wide(t: String, px: int, face := "") -> float:
	var f := font(face if face != "" else hand())
	var x := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	for c: String in t: if c in "0123456789": x += _pen(c, face).get_char_size(c.unicode_at(0), _tall(c, px, face)).x - f.get_char_size(c.unicode_at(0), px).x
	return x


## The six of one hand looks like a letter: numbers are always written in the other.
func _pen(c: String, face: String) -> Font: return font("quick" if c in "0123456789" else face if face != "" else hand())


func _tall(c: String, px: int, face: String) -> int: return int(px * 1.25) if c in "0123456789" and (face if face != "" else hand()) == "hand" else px


## Where the letter `i` begins: what is drawn together with the one before it (Та, Го, Wo) stands nearer to that.
func _hand_at(t: String, i: int, px: int, face := "") -> float: return _hand_wide(t.left(i + 1), px, face) - _hand_wide(t[i], px, face)


## Words by hand: no letter stands quite on the line, none is pressed like the last, and the line itself climbs and sinks.
func scrawl(at: Vector2, t: String, px: int, c: Color, face := "") -> void:
	var r := RandomNumberGenerator.new()
	r.seed = hash(t)
	var up := r.randfn(0.0, px * 0.012)
	var hard := r.randf_range(0.78, 1.0)
	for i in t.length():
		if t[i] == " ":
			up = up * 0.5 + r.randfn(0.0, px * 0.030)
			hard = r.randf_range(0.74, 1.0)
			continue
		var x := _hand_at(t, i, px, face)
		hard = clampf(hard + r.randfn(0.0, 0.07), 0.62, 1.0)
		up += r.randfn(0.0, px * 0.007)
		for k in 2: draw_string(_pen(t[i], face), at + Vector2(x + k * px * 0.010, up + k * px * 0.006), t[i], HORIZONTAL_ALIGNMENT_LEFT, -1, _tall(t[i], px, face), Color(c, c.a * hard * (1.0 if k == 0 else 0.55)))


# ---- a line drawn by hand

class Stroke extends Node2D:
	var points: PackedVector2Array
	var wide := 6.0                 ## units
	var colour := Mark.RED
	var press := 0.86
	var grown := 1.0                ## how much of it is drawn already, 0..1
	var of: Mark
	var chance := 1
	var nib := false                ## a pen: thin upwards, broad downwards
	var _way: Tween

	func grow(to := 1.0, time := Mark.TIME) -> void:
		if _way: _way.kill()
		if not is_inside_tree() or time <= 0.0:
			_at(to)
			return
		_way = create_tween()
		_way.tween_method(_at, grown, to, time * absf(to - grown)).set_trans(Tween.TRANS_SINE)

	## It goes away softly, and is then no more.
	func leave() -> void:
		if of: of._strokes.erase(self)
		if _way: _way.kill()
		if not is_inside_tree() or grown <= 0.0:
			queue_free()
			if of: of.stir()
			return
		_way = create_tween()
		_way.tween_method(func(a: float) -> void:
			modulate.a = a
			if of and of.page: of.page.stir(), modulate.a, 0.0, Mark.PALE)
		_way.tween_callback(queue_free)

	func _at(k: float) -> void:
		grown = k
		queue_redraw()
		if of and of.page: of.page.stir()

	func _draw() -> void:
		if grown <= 0.0 or points.size() < 2: return
		var q := _smooth()
		var all := 0.0
		for i in range(1, q.size()): all += q[i].distance_to(q[i - 1])
		var r := RandomNumberGenerator.new()
		r.seed = chance
		var phase := r.randf() * 50.0
		var v := PackedVector2Array()
		var uv := PackedVector2Array()
		var c := PackedColorArray()
		var idx := PackedInt32Array()
		var way := 0.0
		for i in q.size():
			if i > 0: way += q[i].distance_to(q[i - 1])
			if way > all * grown + 4.0: break
			var d := (q[mini(i + 1, q.size() - 1)] - q[maxi(i - 1, 0)]).normalized()
			var side := Vector2(-d.y, d.x)
			# the hand leans on it in the middle and lets go at the end
			var ends := smoothstep(0.0, wide * 1.2, way + wide * 0.35) * smoothstep(0.0, minf(wide * 3.5, all * 0.2), all - way + wide * 0.4)
			var w := wide * 0.5 * (0.88 + 0.20 * sin(way * 0.013 + phase) + 0.07 * sin(way * 0.11 + phase)) * (0.55 + 0.45 * ends)
			if nib: w *= lerpf(0.42, 1.30, smoothstep(-0.7, 0.9, d.y))
			var a := clampf(press * (0.92 + 0.14 * sin(way * 0.021 + phase * 1.7)) * (0.6 + 0.4 * ends), 0.0, 1.0)
			for s: float in [-1.0, 1.0]:
				v.append(q[i] + side * s * w)
				uv.append(Vector2(way / Mark.U, s))
				c.append(Color(colour, a))
			var n := v.size() / 2
			if n > 1: idx.append_array([n * 2 - 4, n * 2 - 3, n * 2 - 2, n * 2 - 2, n * 2 - 3, n * 2 - 1])
		if v.size() > 3: RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), idx, v, c, uv)

	## Points close together on a soft curve through the given ones.
	func _smooth() -> PackedVector2Array:
		var out := PackedVector2Array()
		var n := points.size()
		for i in n - 1:
			var a := points[maxi(i - 1, 0)]
			var b := points[i]
			var c := points[i + 1]
			var d := points[mini(i + 2, n - 1)]
			var m := maxi(2, ceili(b.distance_to(c) / 6.0))
			for k in m: out.append(b.cubic_interpolate(c, a, d, float(k) / m))
		out.append(points[n - 1])
		return out
