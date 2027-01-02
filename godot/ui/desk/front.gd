class_name FrontPage extends RefCounted
## The first page of the game, for each side on its own table. It is also the pattern for the others:
## page() writes the sheet, desk() lays the table round it.

const NAMES := ["campaign", "fight", "net", "hangar", "archive", "settings", "tongue", "quit"]
const LINES := {
	"de": [["1.) Кампания", "Малиновка"], ["2.) Свободный бой", "на выбор"], ["3.) Вместе по сети", "до 16"], ["4.) Осмотр танка", "ангар"], ["5.) Архив игры", "фото, видео"], ["6.) Настройки", "звук, мышь"], ["7.) Язык/Language", "English"], ["8.) Выход", ""]],
	"ru": [["1. Кампания", "МАЛИНОВКА"], ["2. Свободный бой", "на выбор"], ["3. Вместе по сети", "до 16"], ["4. Осмотр танка", "ангар"], ["5. Архив игры", "фото, видео"], ["6. Настройки", "памятка"], ["7. Язык/Language", "English"], ["8. Выход", ""]],
}


## The sheet itself. `then` gets one of NAMES a moment after the click.
static func page(side: String, then: Callable) -> Page:
	var p := Page.new(Page.A5, "de") if side == "de" else Page.new(Page.RU_HALF, "ru")
	var first := 82.0
	var step := 11.5
	if side == "de":
		p.pitch = 3.3
		p.paper.folds = [["h", 0.497, 1.0], ["v", 0.505, 0.7]]
		p.paper.holes = [65.0, 145.0]
		p.paper.stains = [["water", 128.0, 207.0, 88.0, 0.7, 0.55]]
		p.head(18, 17, "s.Panzer-Abteilung 502", "2. Kompanie", "O.U., den\n22.7.1944", 137)
		p.middle(47, "D i e n s t p l a n", true, 3.9, 18)
		p.middle(57, "Чем займёмся? Подчеркни, что нужно.", false, 3.3, 18)
		p.seal(86, 188, "GEHEIM!", 7.0, Color(0.50, 0.10, 0.13), -6.0, true)
		p.note(20, 184, "Машина\nзаправлена", 8.8, Mark.NAVY, -4.0)
	else:
		p.pitch = 3.3
		p.paper.folds = [["h", 0.503, -1.0], ["v", 0.49, 0.8]]
		p.paper.stains = [["thumb", 131.0, 190.0, 28.0, 0.5, 0.8]]
		p.typed(107, 12, "Лист 1-й", true)
		p.middle(38, "О П И С Ь", true, 4.4)
		p.middle(47, "бумаг командира танка", false, 3.4)
		p.middle(56.5, "Подчеркни, что нужно.", false, 3.38)
		first = 72.0
		p.seal(80, 176, "3 танковый батальон\n41 танковой бригады", 3.7, Mark.VIOLET, -3.0, true)
		p.note(20, 178, "Машина\nзаправлена", 9.4, Mark.VIOLET, -3.0)
	for i in NAMES.size():
		var name_: String = NAMES[i]
		p.choice(18 if side == "de" else 16, first + i * step, LINES[side][i][0], "Русский" if name_ == "tongue" and Tongue.to == Tongue.EN else LINES[side][i][1], then.bind(name_), 137 if side == "de" else 132, step, "." if side == "de" else ". ", 3.95)
	return p


## The table round it: the map of the day, a photograph of the tank, what has been left lying there.
static func desk(side: String, then: Callable) -> Desk:
	var d := Desk.new(side)
	var de := side == "de"
	var map := d.chart(Vector2(120, -32), 4.0 if de else 3.0, 0, [], 1.45 if de else 0.95)
	if map: _pencil_on(map.page, side)
	var s := d.put(page(side, then), Vector2(-106, -2), -1.6, 1)
	if de:                                  # clipped to the lower edge of the map
		d.lay(load(Sheet.TEX + "photo_de.webp"), Vector2(130, 90), Vector2(142, 58), -5.0)
		d.set_down(Things.clip(), Vector2(108, 13.5), -3.0)
		d.set_down(Things.pencil("de"), Vector2(25, 80), -30.0)
	else:                                   # it only lies there, half over the margin of the map
		d.lay(load(Sheet.TEX + "photo_ru.webp"), Vector2(130, 90), Vector2(150, 62), 3.5)
		d.set_down(Things.pencil("ru"), Vector2(23, 90), -40.0)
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
	p.draw(ring, 2.7, Mark.RED)
	var tip: Vector2 = at.call(-330.0, 820.0)
	var tail: Vector2 = at.call(-1750.0, 3650.0) if side == "de" else at.call(-1290.0, 2720.0)
	var way := (tail - tip).normalized()
	CampaignPages.arrow(p, PackedVector2Array([tail, tail.lerp(tip, 0.5) + way.orthogonal() * 1.0, tip]), Mark.BLUE, false, 0.0, 3.8)
	var round_ := PackedVector2Array()
	for q: Array in ([[-2700.0, 3300.0], [-2850.0, 1700.0], [-2250.0, 200.0], [-1300.0, -1000.0], [-250.0, -1650.0]] if side == "de" else [[2600.0, 1500.0], [2300.0, 700.0], [1550.0, 150.0], [620.0, -120.0]]): round_.append(at.call(q[0], q[1]))
	CampaignPages.arrow(p, round_, Mark.BLUE if side == "de" else Mark.RED, true, 0.0, 3.8)


static func side_of(side: String) -> String: return Chart.SIDE[side]
