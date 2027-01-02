class_name CampaignPages extends RefCounted
## The papers of a chapter: its folder, one for each side, the order that lies in it, what is drawn on
## the map, and what is missing in the chapter. The words come from data/chapters and data/papers.

const DIR := "res://data/papers/"
const CARD := {
	"de": {"tint": Color("979272"), "worn": 0.7, "holes": [], "ragged": 0.05, "curl": 0.8, "stiff": true},
	"ru": {"tint": Color("a98457"), "worn": 0.8, "holes": [], "ragged": 0.09, "curl": 0.9, "stiff": true},
}
const PITCH := 2.95                 ## mm: the capitals are 15 px high when 216 mm of the table are seen
const CLOSER := "Карту ближе"
const TANK := {"tiger": "«Тигр»", "t34": "Т-34-85"}


## What stands on the papers of a chapter. One that has no such file yet gets the plain words of the chapter itself.
static func papers(name_: String, data: Dictionary) -> Dictionary:
	var f := DIR + name_ + ".json"
	if FileAccess.file_exists(f): return JSON.parse_string(FileAccess.get_file_as_string(f))
	var out := {"then": {}}
	for k: String in ["de", "ru"]:
		var me: Dictionary = data.sides[k]
		out[k] = {"who": "Befehl", "part": "", "when": data.day, "to": me.unit, "from": "%s, %s" % [data.title, data.day], "sign": "", "points": String(me.order).split("\n\n"), "seat": String(me.seat) + ".", "marks": []}
	return out


## The end he came to in this chapter before, in words; nothing if he never fought it.
static func earlier(data: Dictionary, done: Dictionary, name_: String, side: String) -> String:
	var had: String = (done.get(name_, {}) as Dictionary).get(side, "")
	var ends: Dictionary = data.sides[side].ends
	return ends[had].title if ends.has(had) else ""


static func short_day(day: String) -> String:
	return day.replace(" года", "").replace(" июля ", ".7.").replace("1944", "44")


# ---- the folder

## The cover: the print of the office, a label with the place and the day, and whose papers they are. `number`: by hand.
static func cover(side: String, size_mm: Vector2, place: String, when: String, lines: PackedStringArray, pencil := "", number := "", file := "Gefechtsberichte 2. Kp.") -> Page:
	var p := Page.new(size_mm, CARD[side], side)
	p.paper = CARD[side].duplicate()
	p.pitch = 3.35
	p.dense(8.0)
	var w := size_mm.x
	if side == "de":
		p.printed(12, 17, "Schwere Panzer-Abteilung 502", 6.6, "title")
		p.table(12, 22, [w - 24.0], [0.01, 0.01], "=", false, false)
		p.printed(12, 31, "Akte:", 4.4, "book")
		p.typed(28, 31, file)
	else:
		p.printed(6, 14, "НАРОДНЫЙ КОМИССАРИАТ ОБОРОНЫ", 4.4, "book", w - 12.0, HORIZONTAL_ALIGNMENT_CENTER)
		p.printed(w * 0.5 - 40.0, 29, "Д Е Л О  №", 10.0, "title")
		p.table(w * 0.5 + 21.0, 30, [22.0], [0.01, 0.01], ".", false, false)
		p.note(w * 0.5 + 25.0, 28.6, number if number != "" else "17", 9.0, Mark.VIOLET, -2.0)
	var at := Rect2(17, 38, w - 34.0, 35) if side == "de" else Rect2(13, 38, w - 29.0, 34)
	p.put(Label_.new(at.size, side), at.position.x, at.position.y).rotation_degrees = -0.7 if side == "de" else 0.6
	place = Tongue.say(place)
	var tall := minf(6.0, (at.size.x - 12.0) / place.length())
	p.middle(52.5, place, false, tall, at.position.x, at.end.x)
	p.middle(65, when, false, 3.4, at.position.x, at.end.x)
	var y := 90.0
	for i in lines.size():
		if lines[i] == "": y -= 3.0
		else: p.middle(y, Bits.typist(lines[i], side))
		y += 8.0
	if side == "de": p.seal(w - 56.0, size_mm.y - 18.0, "Geheim!", 7.0, Color(0.50, 0.12, 0.14), -4.0)
	else:
		p.printed(14, size_mm.y - 21.0, "Начато", 4.4, "book")
		p.printed(14, size_mm.y - 12.0, "Окончено", 4.4, "book")
		p.table(36, size_mm.y - 20.0, [42.0], [9.0, 0.01], "..", false, false)
		if "19" in when: p.note(37, size_mm.y - 22.0, short_day(when.get_slice(",", 0)).replace(".", ". ") + " г.", 6.0, Mark.VIOLET, -1.0)
	if pencil != "": p.note(14, size_mm.y - 46.0, pencil, 7.4, Mark.LEAD, -2.0)
	return p


## A label pasted on the cover: a printed one with a double frame, or a strip cut from a sheet with scissors. It has gone
## brown at its rim, and one end of it has let go.
class Label_ extends Mark:
	var rise := 0.0
	var loose := true
	var german := true

	func _init(mm: Vector2, side := "de") -> void:
		super()
		size = mm * U
		german = side == "de"
		chance.seed = hash(side) + 3
		custom_minimum_size = size

	func _draw() -> void:
		var p := PackedVector2Array()
		var rough := 1.2 if german else 4.0
		var ends := [Vector2.ZERO, Vector2(size.x, 0), size, Vector2(0, size.y)]
		for i in 4:
			var a: Vector2 = ends[i]
			var b: Vector2 = ends[(i + 1) % 4]
			var cut := 0.0 if german else chance.randf_range(-7.0, 7.0)
			for k in 24: p.append(a.lerp(b, k / 24.0) + (b - a).normalized().orthogonal() * (chance.randfn(0.0, rough * 0.22) + cut * sin(k / 24.0 * PI)))
		for i in 4: draw_colored_polygon(Transform2D(0.0, Vector2(-1.2, 1.5) * (i * 0.8 + 0.6)) * p, Color(0.05, 0.03, 0.01, 0.16))
		var paper_ := Color(0.89, 0.84, 0.70) if german else Color(0.82, 0.675, 0.53)
		draw_colored_polygon(p, paper_)
		for i in 7: draw_polyline(_in(p, i * 3.0), Color(0.55, 0.38, 0.16, 0.075), 7.0, true)
		draw_polyline(PackedVector2Array([p[72], p[95], p[0], p[23]]), Color(1.0, 0.97, 0.86, 0.35), 1.6, true)
		if german:
			draw_rect(Rect2(Vector2.ZERO, size).grow(-14.0), PRINT, false, 3.0, true)
			draw_rect(Rect2(Vector2.ZERO, size).grow(-21.0), PRINT, false, 1.2, true)

	func _in(p: PackedVector2Array, by: float) -> PackedVector2Array:
		var out := PackedVector2Array()
		for q: Vector2 in p: out.append((q - size * 0.5) * (Vector2.ONE - Vector2(by, by) * 2.0 / size) + size * 0.5)
		out.append(out[0])
		return out


static func folder(side: String, data: Dictionary, done: Dictionary, name_: String, size_mm := Vector2(150, 192)) -> Page:
	var me: Dictionary = data.sides[side]
	var lines := PackedStringArray([Bits.typist(String(me.army).to_upper(), side), ""])
	lines.append_array(Bits.broken(Bits.typist(me.unit, side), int((size_mm.x - 24.0) / 3.35)))
	lines.append("")
	lines.append(Bits.typist("Твой танк: " + String(TANK[data.units[me.me].tank]), side))
	var was := earlier(data, done, name_, side)
	var p := cover(side, size_mm, String(data.title).to_upper(), Bits.typist(data.day, side), lines, "Твой прошлый итог:\n" + was if was != "" else "")
	var had: Dictionary = (done.get(name_, {}) as Dictionary).get("stars", {})
	if had.has(side): p.put(Stars.new(int(had[side]), side, 5.6), 14, size_mm.y - 29.5).rotation_degrees = -1.0
	return p


## The slip under the folders: which day it is, and the way back.
static func slip(side: String, data: Dictionary, back: Callable, to := "к столу") -> Page:
	var p := Page.new(Vector2(286, 36), {"tint": Page.PAPERS[side].tint, "worn": 0.7, "holes": [], "ragged": 0.10, "curl": 1.6}, side)
	p.pitch = 3.35
	p.typed(12, 11, Bits.typist("Кампания 1944–1945. %s, %s, %s." % [data.title, data.day, data.hour], side))
	p.typed(12, 19, Bits.typist(String(data.where) + ". Чью папку возьмёшь?", side))
	Bits.way(p, 12, 29.5, "Назад " + to, "Esc", back, 30)
	return p


# ---- the order

static func order(side: String, data: Dictionary, name_: String, was: String, start: Callable, back: Callable) -> Page:
	var de := side == "de"
	var p := Page.new(Page.A5 if de else Page.RU_HALF, side)
	p.pitch = PITCH
	var q: Dictionary = papers(name_, data)[side]
	var x := 18.0 if de else 21.0                    # room for the holes and for whoever binds it
	var n := int((p.mm.x - x - (8.5 if de else 7.5)) / PITCH)
	var all: Array = []
	var i := 0
	if de:
		p.paper.holes = [65.0, 145.0]
		p.paper.folds = [["h", 0.497, 0.9]]
		p.head(x, 15, q.who, q.part, q.when, p.mm.x - 9.0)
		p.middle(36, "M ü n d l i c h e r   B e f e h l", true, 3.3, x)
		p.middle(43, "(устный приказ командира роты)", false, 0.0, x)
		all.append([data.about, "", ""])
		for t: String in q.points:
			i += 1
			all.append([t, "%d.) " % i, "    "])
		if q.seat != "": all.append([q.seat, "", ""])
		var y := Bits.paragraphs(p, x, 52, n, all, 4.7, 1.9)
		if q.sign != "":
			var end := p.mm.x - 9.0 - String(q.sign).length() * PITCH
			p.sign(end + 2.0, y + 4.0, 0, 44.0, Mark.NAVY, -4.0)
			p.typed(end, y + 10.5, q.sign)
	else:
		p.paper.folds = [["h", 0.503, -1.0], ["v", 0.49, 0.7]]
		p.paper.holes = [82.0, 121.0]
		p.paper.hole = 1.7
		p.paper.torn = 1.0
		p.paper.holes_at = 6.5
		p.typed(p.mm.x - 7.5 - 10.0 * PITCH, 13, "СЕКРЕТНО", true)
		p.typed(p.mm.x - 7.5 - 10.0 * PITCH, 19.5, "Экз. №")
		p.note(p.mm.x - 7.5 - 3.0 * PITCH, 19.0, "2", 6.4, Mark.VIOLET, 0.0)
		p.typed(x, 19.5, q.to)
		p.typed(x, 32, q.get("title", "БОЕВОЕ РАСПОРЯЖЕНИЕ"), true, 4.25, 3.5)
		p.typed(x, 40, q.from, false, 5.0)
		for t: String in q.points:
			i += 1
			all.append([t, "%d. " % i, ""])
		if q.seat != "": all.append([q.seat, "", ""])
		var y := Bits.paragraphs(p, x, 54, n, all, 5.2, 2.6)
		p.typed(x, y + 5.0, q.sign)
		p.sign(x + (Tongue.typed(q.sign).length() + 1) * PITCH, y + 4.0, 4, 34.0, Mark.VIOLET, -5.0)
	Bits.way(p, x, p.mm.y - 9.0, "Назад к папкам", "Esc", back, 23)
	if was != "": p.note(x, p.mm.y - (19.0 if de else 26.0), "Прошлый раз: " + was[0].to_lower() + was.substr(1), 6.0, Mark.LEAD, -1.5)
	p.stamp(p.mm.x - 48.0, p.mm.y - 14.0, "В БОЙ", start, 9.6)
	Bits.chain(p.live())
	return p


## An honest word on what the chapter does not have.
static func lacks(side: String, data: Dictionary) -> Page:
	var l := Bits.broken(Bits.typist(data.lacks, side), 39)
	var p := Page.new(Vector2(130, 17.0 + l.size() * 4.7), "de_grey" if side == "de" else "ru_grey")
	p.pitch = PITCH
	p.typed(8, 10, Bits.typist("Чего здесь пока нет:", side), true)
	p.typed(8, 17.5, "\n".join(l), false, 4.7)
	return p


## The scrap that lies on the map and says that it can be taken closer; when it has been, the way back.
static func handle(side: String, then: Callable) -> Page:
	var p := Page.new(Vector2(82, 13), "de_grey" if side == "de" else "ru_grey", side)
	p.pitch = PITCH * 1.03
	p.choice(5, 8.6, CLOSER, "M", then, 78, 7.4, "." if side == "de" else ". ")
	return p


# ---- pencil on the map

## Draws the marks of the chapter on a sheet laid by Desk.chart(). With `time` they grow one after another.
static func pencil(p: Page, side: String, marks: Array, time := 0.0) -> void:
	var of: String = Chart.SIDE[side]
	var sheet := Chart.sheet(of)
	if sheet.is_empty(): return
	var k := p.mm.x / float(sheet.mm[0])
	var at := func(q: Array) -> Vector2: return Chart.on_paper(Vector2(q[0], q[1]), of) * k
	var one: float = (at.call([1000, 0]) as Vector2).distance_to(at.call([0, 0])) / 1000.0        # mm of this sheet in a metre
	for m: Dictionary in marks:
		if time > 0.0:
			await p.get_tree().create_timer(time * 0.8).timeout
			if not is_instance_valid(p) or not p.is_inside_tree(): return
		var c := Mark.RED if m.colour == "red" else Mark.BLUE
		match String(m.what):
			"ring":
				var ring := PackedVector2Array()
				var mid: Vector2 = at.call(m.at)
				for i in 15:
					var a := -1.9 + i * TAU / 13.0
					ring.append(mid + (Vector2(cos(a) * float(m.half[0]), sin(a) * float(m.half[1])) * one).rotated(deg_to_rad(float(m.turn))) * (1.0 + 0.012 * i))
				p.draw(ring, 2.0, c, "crayon", time)
			"arrow", "dashes":
				var way := PackedVector2Array()
				for q: Array in m.points: way.append(at.call(q))
				arrow(p, way, c, m.what == "dashes", time)


## An arrow as a man draws it who has to be understood: one firm stroke or a row of them, and two for its head that start at the point.
static func arrow(p: Page, way: PackedVector2Array, c: Color, dashed := false, time := 0.0, wide := 3.4) -> void:
	if dashed: _dashes(p, way, c, time, wide * 0.92)
	else: p.draw(way, wide, c, "crayon", time).press = 1.0
	var tip := way[-1]
	var back := (way[-2] - tip).normalized()
	for s: float in [0.52, -0.47]: p.draw(PackedVector2Array([tip - back * 0.8, tip + back.rotated(s * 0.93) * wide * 1.9, tip + back.rotated(s) * wide * (4.0 - s)]), wide * 0.92, c, "crayon", time).press = 1.0


static func _dashes(p: Page, way: PackedVector2Array, c: Color, time: float, wide: float) -> void:
	var curve := Curve2D.new()
	for i in way.size():
		var t := (way[mini(i + 1, way.size() - 1)] - way[maxi(i - 1, 0)]) / 6.0
		curve.add_point(way[i], -t, t)
	var long := curve.get_baked_length()
	var n := maxi(2, roundi(long / (wide * 4.8)))
	for i in n:
		var a := long * i / n
		var to := 0.64 if i < n - 1 else 1.0
		p.draw(PackedVector2Array([curve.sample_baked(a), curve.sample_baked(a + long * to * 0.5 / n), curve.sample_baked(a + long * to / n)]), wide, c, "crayon", time).press = 1.0
