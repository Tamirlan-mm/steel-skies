class_name ReportPages extends RefCounted
## After a fight of the campaign: what the commander reports, as his army wrote it, and beside it what
## really happened there, with where it is known from.

const PITCH := CampaignPages.PITCH
const BACK := "к столу"


## The figures of a fight that is over: [what, at yours, on the real day].
static func figures(c: Chapter, b: Battle, then: Dictionary) -> Array:
	var lost := {"de": 0, "ru": 0}
	var all := {"de": 0, "ru": 0}
	for k: String in c.men:
		var t: Tank = b.made[c.men[k]]
		all[c.data.units[k].side] += 1
		if not t.vitals.alive: lost[c.data.units[k].side] += 1
	var got := b.reel.filter(func(f: Dictionary) -> bool: return f.shooter == b.own and f.target != b.own and not (f.target as Tank).vitals.alive).size()
	return [["Советские танки", "%d из %d" % [lost.ru, all.ru], then.get("ru", "")], ["«Тигры»", "%d из %d" % [lost.de, all.de], then.get("de", "")],
		["Бой длился", "%d мин %02d с" % [int(b.clock) / 60, int(b.clock) % 60], then.get("long", "")],
		["Подбил экипаж", str(got), ""], ["Выстрелов", str(b.tally.shots), ""], ["Попаданий", str(b.tally.hits), ""], ["Пробитий", str(b.tally.pens), ""], ["Попали в тебя", str(b.tally.taken), ""]]


static func report(c: Chapter, b: Battle, again: Callable, other: Callable, back: Callable) -> Page:
	var side := c.side
	var q := CampaignPages.papers(c.data.place, c.data)
	var e := c.result()
	var p := Page.new(Page.A5 if side == "de" else Page.RU_HALF, side)
	p.pitch = PITCH
	var x := 11.0
	var n := int((p.mm.x - x * 2.0 + 0.5) / PITCH)
	var y := 0.0
	if side == "de":
		p.head(x + 1.0, 15, q.de.who, q.de.part, q.de.when, p.mm.x - x)
		p.middle(37, "E r f o l g e", true, 3.6)
		p.middle(44, "(чем кончился бой)")
		p.typed(x, 55, "И с х о д :")
		p.typed(x + 13.0 * PITCH, 55, e.title, true, 4.25, 3.4)
		y = 63.0
	else:
		p.typed(x, 14, "БОЕВОЕ ДОНЕСЕНИЕ", true, 4.25, 3.7)
		p.typed(x, 23, q.ru.from.replace("13.00 ", _hour(b)), false, 4.6)
		p.typed(x, 37, "   1. " + Bits.typist(e.title, side) + ".", false, 4.25, 3.3)
		y = 44.0
	y = Bits.paragraphs(p, x, y, n, [[e.text, "", ""]], 4.6, 3.0)
	if side == "ru":
		p.typed(x, y + 1.0, "   2. Потеряно танков и твой счет:")
		y += 5.0
	# the table: rules typed with underscores, three columns
	var cols := [x, x + 16.0 * PITCH, p.mm.x - x - 14.0 * PITCH]
	p.typed(x, y, "_".repeat(n))
	p.typed(cols[1], y + 6.0, "У тебя" if side == "de" else "У ТЕБЯ")
	p.typed(cols[2], y + 6.0, String(q.then.get("day", "")) if side == "de" else "КАК БЫЛО")
	p.typed(x, y + 7.6, "_".repeat(n))
	y += 15.0
	# what the superior has marked is one figure only: what the other side has lost
	var mark := y + (0.0 if side == "de" else 6.0) + 1.6
	var w := 8.0 * PITCH
	p.draw(PackedVector2Array([Vector2(cols[1] - 2.0, mark + 0.4), Vector2(cols[1] + w * 0.5, mark - 0.2), Vector2(cols[1] + w, mark)]), 1.2, Mark.RED)
	for row: Array in figures(c, b, q.then):
		for i in 3: if row[i] != "": p.typed(cols[i], y, Bits.typist(row[i], side))
		y += 6.0
	p.typed(x, y - 3.6, "_".repeat(n))
	Bits.word(p, x + 1.0, p.mm.y - 17.0, "за другую сторону", other)
	Bits.word(p, x + 1.0, p.mm.y - 7.0, BACK, back)
	Bits.press(p, p.mm.x - 62.0, p.mm.y - 25.0, "ЕЩЁ РАЗ", again)
	p.sign(x + 62.0, p.mm.y - 37.0, 2 if side == "de" else 5, 38.0, Mark.NAVY if side == "de" else Mark.VIOLET)
	p.typed(x, p.mm.y - 31.0, Bits.typist("Командир танка", side))
	Bits.chain(p.live())
	return p


## The hour the report was written: the fight began about thirteen.
static func _hour(b: Battle) -> String: return "%02d.%02d " % [13 + int(b.clock) / 3600, int(b.clock) / 60 % 60]


## As the day really went.
static func truth(side: String, data: Dictionary) -> Page:
	var p := Page.new(Page.A5 if side == "de" else Page.RU_HALF, "de_grey" if side == "de" else "ru_grey", side)
	p.pitch = PITCH
	var x := 11.0
	var n := int((p.mm.x - x * 2.0 + 0.5) / PITCH)
	var y := 0.0
	if side == "de":
		p.middle(17, "Z u s a t z", true, 3.6)
		p.middle(24, "(дополнение)")
		p.middle(34, "Как было на самом деле", true, 3.4)
		y = 45.0
	else:
		p.middle(15, "ЖУРНАЛ БОЕВЫХ ДЕЙСТВИЙ", true, 3.5)
		p.middle(24, "Как было на самом деле", false, 3.4)
		y = 34.0
	var all: Array = []
	var i := 0
	for t: String in String(data.was).split("\n\n"):
		i += 1
		all.append([t, "%d.) " % i, "    "] if side == "de" else [t, "   ", ""])
	y = Bits.paragraphs(p, x, y, n, all, 4.7, 3.0)
	p.typed(x, y + 2.0, Bits.typist("По чему восстановлено:", side), true)
	Bits.paragraphs(p, x, y + 9.0, n, [[String(data.sources) + ".", "", ""]], 4.7)
	return p
