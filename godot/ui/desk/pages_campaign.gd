class_name CampaignPages extends RefCounted
## The papers of a chapter: its folder, one for each side, the order that lies in it, what is drawn on
## the map, and what is missing in the chapter. The words come from data/chapters and data/papers.

const DIR := "res://data/papers/"
const CARD := {
	"de": {"tint": Color("9a9878"), "wear": "sheet_c", "worn": 0.55, "holes": [], "ragged": 0.10, "curl": 1.6},
	"ru": {"tint": Color("a98a63"), "wear": "sheet_d", "worn": 0.60, "holes": [], "ragged": 0.16, "curl": 1.8},
}
const PITCH := 2.95                 ## mm: the capitals are 15 px high when 216 mm of the table are seen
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

## The cover: the print of the office, a label with the place and the day, and whose papers they are.
static func cover(side: String, size_mm: Vector2, place: String, when: String, lines: PackedStringArray, pencil := "") -> Page:
	var p := Page.new(size_mm, CARD[side], side)
	p.pitch = 3.35
	p.dense(8.0)
	var w := size_mm.x
	if side == "de":
		p.printed(12, 17, "Schwere Panzer-Abteilung 502", 6.6, "title")
		p.table(12, 22, [w - 24.0], [0.01, 0.01], "=", false, false)
		p.printed(12, 31, "Akte:", 4.4, "book")
		p.typed(30, 31, "2. Kompanie")
	else:
		p.printed(6, 15, "НАРОДНЫЙ КОМИССАРИАТ ОБОРОНЫ", 4.6, "book", w - 12.0, HORIZONTAL_ALIGNMENT_CENTER)
		p.printed(6, 30, "Д Е Л О", 11.0, "title", w - 12.0, HORIZONTAL_ALIGNMENT_CENTER)
	p.put(Label_.new(Vector2(w - 34.0, 34.0)), 17, 39)
	p.middle(52, place, false, minf(6.2, (w - 44.0) / place.length()))
	p.middle(65, when, false, 3.5)
	var y := 90.0
	for i in lines.size():
		if lines[i] == "": y -= 3.0
		else: p.middle(y, Bits.typist(lines[i], side))
		y += 8.0
	if side == "de": p.seal(w - 52.0, size_mm.y - 18.0, "Geheim", 7.0, Color(0.50, 0.12, 0.18), -5.0, true)
	else:
		p.printed(14, size_mm.y - 21.0, "Начато", 4.4, "book")
		p.printed(14, size_mm.y - 12.0, "Окончено", 4.4, "book")
		p.table(36, size_mm.y - 20.0, [42.0], [9.0, 0.01], "..", false, false)
		p.note(37, size_mm.y - 22.0, short_day(when.get_slice(",", 0)) + " г.", 6.4, Mark.VIOLET, -1.0)
	if pencil != "": p.note(14, size_mm.y - 46.0, pencil, 7.4, Mark.LEAD, -2.0)
	return p


## A label of white paper pasted on the cover.
class Label_ extends Mark:
	var rise := 0.0
	var loose := true

	func _init(mm: Vector2) -> void:
		super()
		size = mm * U
		custom_minimum_size = size

	func _draw() -> void:
		for i in 5: draw_rect(Rect2(Vector2(-3, 4) * (i * 0.6), size).grow(i * 1.0 - 1.5), Color(0.08, 0.05, 0.02, 0.10))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.90, 0.85, 0.72))
		draw_rect(Rect2(Vector2.ZERO, size).grow(-14.0), PRINT, false, 3.0, true)
		draw_rect(Rect2(Vector2.ZERO, size).grow(-21.0), PRINT, false, 1.2, true)


static func folder(side: String, data: Dictionary, done: Dictionary, name_: String, size_mm := Vector2(150, 192)) -> Page:
	var me: Dictionary = data.sides[side]
	var lines := PackedStringArray([Bits.typist(String(me.army).to_upper(), side), ""])
	lines.append_array(Bits.broken(Bits.typist(me.unit, side), int((size_mm.x - 24.0) / 3.35)))
	lines.append("")
	lines.append(Bits.typist("Твой танк: " + String(TANK[data.units[me.me].tank]), side))
	var was := earlier(data, done, name_, side)
	return cover(side, size_mm, String(data.title).to_upper(), Bits.typist(data.day, side), lines, "Твой прошлый итог:\n" + was if was != "" else "")


## The slip under the folders: which day it is, and the way back.
static func slip(side: String, data: Dictionary, back: Callable, to := "к столу") -> Page:
	var p := Page.new(Vector2(286, 36), {"tint": Page.PAPERS[side].tint, "wear": "", "worn": 0.0, "holes": [], "ragged": 0.14, "curl": 2.0}, side)
	p.pitch = 3.35
	p.typed(12, 11, Bits.typist("Кампания 1944–1945. %s, %s, %s." % [data.title, data.day, data.hour], side))
	p.typed(12, 19, Bits.typist(String(data.where) + ". Чью папку возьмёшь?", side))
	Bits.word(p, 12, 29.5, "назад, " + to, back)
	return p


# ---- the order

static func order(side: String, data: Dictionary, name_: String, was: String, start: Callable, back: Callable) -> Page:
	var p := Page.new(Page.A5 if side == "de" else Page.RU_HALF, side)
	p.pitch = PITCH
	var q: Dictionary = papers(name_, data)[side]
	var x := 11.0
	var n := int((p.mm.x - x * 2.0 + 0.5) / PITCH)
	var all: Array = []
	var i := 0
	if side == "de":
		p.head(x + 1.0, 15, q.who, q.part, q.when, p.mm.x - x)
		p.middle(37, "M ü n d l i c h e r   B e f e h l", true, 3.3)
		p.middle(44, "(устный приказ командира роты)")
		all.append([data.about, "", ""])
		for t: String in q.points:
			i += 1
			all.append([t, "%d.) " % i, "    "])
		if q.seat != "": all.append([q.seat, "", ""])
		Bits.paragraphs(p, x, 54, n, all, 4.7, 2.3)
	else:
		p.typed(p.mm.x - x - 8.0 * PITCH, 12, "СЕКРЕТНО", true)
		p.typed(x, 12, q.to, false, 4.6)
		p.middle(28, "БОЕВОЕ РАСПОРЯЖЕНИЕ", true, 3.7)
		p.typed(x, 36.5, q.from, false, 4.6)
		for t: String in q.points:
			i += 1
			all.append([t, "   %d. " % i, ""])
		if q.seat != "": all.append([q.seat, "   ", ""])
		var y := Bits.paragraphs(p, x, 49, n, all, 4.6, 1.9)
		p.typed(x, y + 5.0, q.sign)
		p.sign(x + 21.0 * PITCH, y + 0.5, 4, 32.0, Mark.VIOLET)
	Bits.word(p, x + 1.0, p.mm.y - 7.0, "назад, к папкам", back)
	if was != "": p.note(x + 1.0, p.mm.y - 18.0, "Прошлый раз: " + was[0].to_lower() + was.substr(1), 6.0, Mark.LEAD, -1.5)
	Bits.press(p, p.mm.x - 50.0, p.mm.y - 25.0, "В БОЙ", start)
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
				if m.what == "arrow": p.draw(way, 2.6, c, "crayon", time)
				else: _dashes(p, way, c, time)
				var tip := way[-1]
				var back := (way[-2] - tip).normalized()
				for s: float in [0.5, -0.45]: p.draw(PackedVector2Array([tip - back * 0.4, tip + back.rotated(s) * 8.0]), 2.3, c, "crayon", time)


static func _dashes(p: Page, way: PackedVector2Array, c: Color, time: float) -> void:
	var curve := Curve2D.new()
	for i in way.size():
		var t := (way[mini(i + 1, way.size() - 1)] - way[maxi(i - 1, 0)]) / 6.0
		curve.add_point(way[i], -t, t)
	var long := curve.get_baked_length()
	var n := maxi(2, roundi(long / 11.0))
	for i in n:
		var a := long * i / n
		p.draw(PackedVector2Array([curve.sample_baked(a), curve.sample_baked(a + long * 0.33 / n), curve.sample_baked(a + long * 0.66 / n)]), 2.3, c, "crayon", time)
