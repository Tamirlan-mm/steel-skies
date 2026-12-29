class_name FrontPage extends RefCounted
## The first page of the game, for each side on its own table. It is also the pattern for the others:
## page() writes the sheet, desk() lays the table round it.

const NAMES := ["campaign", "fight", "net", "hangar", "settings", "quit"]
const LINES := {
	"de": [["1.) Кампания", "Малиновка"], ["2.) Свободный бой", "на выбор"], ["3.) Вместе по сети", "до 10"], ["4.) Осмотр танка", "ангар"], ["5.) Настройки", "звук, мышь"], ["6.) Выход", ""]],
	"ru": [["1. Кампания", "МАЛИНОВКА"], ["2. Свободный бой", "на выбор"], ["3. Вместе по сети", "до 10"], ["4. Осмотр танка", "ангар"], ["5. Настройки", "памятка"], ["6. Выход", ""]],
}


## The sheet itself. `then` gets one of NAMES a moment after the click.
static func page(side: String, then: Callable) -> Page:
	var p := Page.new(Page.A5, "de") if side == "de" else Page.new(Page.RU_HALF, "ru")
	var first := 82.0
	var step := 15.0
	if side == "de":
		p.pitch = 2.95
		p.head(18, 17, "s.Panzer-Abteilung 502", "2. Kompanie", "O.U., den\n22.7.1944", 134)
		p.middle(47, "Z e i t e i n t e i l u n g", true, 3.9)
		p.middle(57, "Чем займёмся? Подчеркни, что нужно.", false, 2.95)
		p.seal(88, 186, "Geheim", 7.4, Color(0.50, 0.12, 0.18), -6.0, true)
		p.note(17, 184, "Машина\nзаправлена", 8.4, Mark.NAVY, -4.0)
	else:
		p.pitch = 2.95
		p.typed(112, 12, "Лист 1-й", true)
		p.middle(38, "О П И С Ь", true, 4.4)
		p.middle(47, "бумаг командира танка", false, 3.4)
		p.middle(55.5, "Подчеркни, что нужно.", false, 2.95)
		first = 72.0
		p.seal(80, 176, "3 танковый батальон\n41 танковой бригады", 3.7, Mark.VIOLET, -3.0)
		p.note(20, 178, "Машина\nзаправлена", 8.4, Mark.VIOLET, -3.0)
		p.note(128, 24, "1", 8.0, Mark.LEAD, 2.0)
	for i in 6:
		var name_: String = NAMES[i]
		p.choice(16, first + i * step, LINES[side][i][0], LINES[side][i][1], then.bind(name_), 135 if side == "de" else 132, step, "." if side == "de" else ". ", 3.95)
	return p


## The table round it: the map of the day, a photograph of the tank, what has been left lying there.
static func desk(side: String, then: Callable) -> Desk:
	var d := Desk.new(side)
	var de := side == "de"
	var map := d.chart(Vector2(120, -32), 4.0 if de else 3.0, 0, [], 1.45 if de else 0.95)
	if map: _pencil_on(map.page, side)
	var s := d.put(page(side, then), Vector2(-106, -2), -1.6, 1)
	var print_ := Vector2(146, 50) if de else Vector2(149, 57)
	var turn := -5.0
	d.lay(load(Sheet.TEX + "photo_%s.webp" % side), Vector2(130, 90), print_, turn, 2)
	d.set_down(Things.clip(), print_ + Vector2(-14, -45).rotated(deg_to_rad(turn)), turn + 4.0, 3.2)
	if de:
		d.set_down(Things.pencil(), Vector2(-14, -40), 82.0, 3.5)
		d.set_down(Things.round_("de"), Vector2(28, 101), -24.0)
	else:
		d.set_down(Things.pencil(), Vector2(-14, -40), 97.0, 3.5)
		d.set_down(Things.round_("ru"), Vector2(20, 104), -17.0)
		d.set_down(Things.round_("ru"), Vector2(33, 113), -23.0)
	d.keys(s)
	return d


## What the commander has drawn on his map: where it will be, and how he means to come there.
static func _pencil_on(p: Page, side: String) -> void:
	var k := p.mm.x / float(Chart.sheet(Chart.SIDE[side]).mm[0])
	var at := func(x: float, z: float) -> Vector2: return Chart.on_paper(Vector2(x, z), side_of(side)) * k
	var c: Vector2 = at.call(0.0, 0.0)
	var ring := PackedVector2Array()
	for i in 15:
		var a := -1.9 + i * TAU / 13.0
		ring.append(c + Vector2(cos(a) * 11.0, sin(a) * 16.5).rotated(0.42) * (1.0 + 0.012 * i))
	p.draw(ring, 2.0, Mark.RED)
	var tip: Vector2 = at.call(-330.0, 820.0)
	var tail: Vector2 = at.call(-1750.0, 3650.0) if side == "de" else at.call(-1290.0, 2720.0)
	var way := (tail - tip).normalized()
	p.draw(PackedVector2Array([tail, tail.lerp(tip, 0.5) + way.orthogonal() * 1.0, tip]), 2.6, Mark.BLUE)
	p.draw(PackedVector2Array([tip + way.rotated(0.52) * 11.0, tip + way.rotated(0.4) * 1.5, tip - way * 0.5]), 2.3, Mark.BLUE)
	p.draw(PackedVector2Array([tip - way * 0.5, tip + way.rotated(-0.45) * 12.0]), 2.3, Mark.BLUE)


static func side_of(side: String) -> String: return Chart.SIDE[side]
