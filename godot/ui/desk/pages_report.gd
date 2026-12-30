class_name ReportPages extends RefCounted
## After a fight of the campaign: what the commander reports, as his army wrote it and with what he knew
## that day; and beside it a card of our own time that says how it really went and where that is known from.

const PITCH := CampaignPages.PITCH


## The figures of a fight that is over: [what, how it went for him, how it went that day]. An empty one stands over the next two.
static func figures(c: Chapter, b: Battle, then: Dictionary) -> Array:
	var lost := {"de": 0, "ru": 0}
	var all := {"de": 0, "ru": 0}
	for k: String in c.men:
		var t: Tank = b.made[c.men[k]]
		all[c.data.units[k].side] += 1
		if not t.vitals.alive: lost[c.data.units[k].side] += 1
	var got := b.reel.filter(func(f: Dictionary) -> bool: return f.get("ours", false) and f.target != b.own and not (f.target as Tank).vitals.alive).size()
	return [["Потеряно танков:", "", ""], ["  советских", "%d из %d" % [lost.ru, all.ru], then.get("ru", "")], ["  «Тигров»", "%d из %d" % [lost.de, all.de], then.get("de", "")],
		["Бой длился", "%d мин %02d с" % [int(b.clock) / 60, int(b.clock) % 60], then.get("long", "")],
		["Подбил экипаж", str(got), ""], ["Выстрелов", str(b.tally.shots), ""], ["Попаданий", str(b.tally.hits), ""], ["Пробитий", str(b.tally.pens), ""], ["Попали в тебя", str(b.tally.taken), ""]] + ([["Сменил танк", b.change.account(), ""]] if b.change != null else [])


static func report(c: Chapter, b: Battle, again: Callable, other: Callable, back: Callable) -> Page:
	var side := c.side
	var de := side == "de"
	var q := CampaignPages.papers(c.data.place, c.data)
	var e := c.result()
	var p := Page.new(Page.A5 if de else Page.RU_HALF, side)
	p.pitch = PITCH
	var x := 18.0 if de else 21.0
	var end := p.mm.x - (9.0 if de else 8.0)
	var n := int((end - x) / PITCH)
	var y := 0.0
	if de:
		p.paper.holes = [65.0, 145.0]
		p.paper.folds = [["h", 0.503, -0.8]]
		p.head(x, 15, q.de.who, q.de.part, q.de.when, end)
		p.middle(37, "G e f e c h t s b e r i c h t", true, 3.4, x)
		p.middle(44, "(донесение о бое)", false, 0.0, x)
		p.typed(x, 56, "Исход:")
		p.typed(x + 8.0 * PITCH, 56, e.title, true, 4.25, 3.4)
		y = 65.0
	else:
		p.paper.folds = [["h", 0.497, 1.0], ["v", 0.50, -0.7]]
		p.paper.stains = [["mug", 112.0, 178.0, 96.0, 2.4, 0.5]]
		p.typed(x, 15, "КОМАНДИРУ 3 ТБ 41 ТБР")
		p.typed(x, 27, "БОЕВОЕ ДОНЕСЕНИЕ", true, 4.25, 3.7)
		p.typed(x, 35, q.ru.get("back", "").replace("13.00", _hour(b)), false, 5.0)
		p.typed(x, 50, "1. " + Bits.typist(e.title, side) + ".", false, 4.25, 3.3)
		y = 57.0
	y = Bits.paragraphs(p, x, y, n, [[e.text, "", ""]], 5.0, 3.6)
	if not de:
		p.typed(x, y + 1.0, "2. Потери и твой счет:")
		y += 8.0
	else: y += 2.0
	var far := x + 22.0 * PITCH
	var at := y
	var step := 5.9 if de or b.change == null else 5.1            # his sheet is shorter, and the stamp wants its place
	for row: Array in figures(c, b, {}):
		if row[1] == "": p.typed(x, y, Bits.typist(row[0], side), de)
		else:
			p.typed(x, y, Pieces.Choice.line(Bits.typist(row[0], side), "", 21, "." if de else ". "))
			p.typed(far, y, Bits.typist(row[1], side))
		y += step
	if b.change != null:
		p.typed(x, y + 1.2, Pieces.Choice.line("Звёзд за бой" if de else "Звезд за бой", "", 21, "." if de else ". "))
		p.put(Stars.new(b.change.earned(e.get("won", false)), side, 5.4), far, y + 1.8)
		y += 8.0 if de else 6.4
	# whoever has read it has marked one figure only: what the other side has lost
	var mark := at + step * (1.0 if de else 2.0) + 1.7
	p.draw(PackedVector2Array([Vector2(far - 2.0, mark + 0.4), Vector2(far + 4.0 * PITCH, mark - 0.2), Vector2(far + 9.0 * PITCH, mark)]), 1.2, Mark.RED)
	var low := p.mm.y - 9.0
	if de:                                           # the name goes over the typed rank
		p.sign(end - 53.0, low - 31.0, 1, 40.0, Mark.NAVY, -5.0)
		p.typed(end - 17.0 * PITCH, low - 25.5, "Feldwebel u. Kdt.")
	else:
		p.typed(x, y + 5.0, "Командир танка")
		p.sign(x + 15.0 * PITCH, y + 4.0, 5, 32.0, Mark.VIOLET, -5.0)
	Bits.way(p, x, low - 8.6, "За другую сторону", "", other, 21)
	Bits.way(p, x, low, "К столу", "Esc", back, 21)
	p.stamp(p.mm.x - 59.0, low - 5.0, "ЕЩЁ РАЗ" if de else "ЕЩЕ РАЗ", again, 8.6)
	Bits.chain(p.live())
	return p


## The hour the report was written: the fight began about thirteen.
static func _hour(b: Battle) -> String: return "%02d.%02d" % [13 + int(b.clock) / 3600, int(b.clock) / 60 % 60]


## How it really went: no paper of 1944 but a card of today, white and printed, that somebody has laid beside it.
static func truth(c: Chapter, b: Battle) -> Page:
	var data := c.data
	var p := Page.new(Vector2(148, 206), "plain", "ru")
	var x := 13.0
	var room := p.mm.x - x * 2.0
	p.printed(x, 17, "АРХИВНАЯ СПРАВКА", 7.4, "block")
	p.printed(x, 24.5, "Составлена в наши дни, к игре", 4.5, "form")
	p.table(x, 28.0, [room], [0.01, 0.01], "-", false, false)
	p.printed(x, 37, "%s, %s" % [data.title, data.day], 5.6, "book_bold")
	var y := 45.0
	for t: String in String(data.was).split("\n\n"):
		var m := p.printed(x, y, t, 4.5, "book", room)
		y += m.size.y / Mark.U + 1.8
	var then: String = c.result().get("then", "")
	if then != "":
		var m := p.printed(x, y, then, 4.5, "book_bold", room)
		y += m.size.y / Mark.U + 1.8
	y += 3.0
	var cols := [x, x + 42.0, x + 78.0]
	p.printed(cols[1], y, "в тот день", 4.4, "book_slant")
	p.printed(cols[2], y, "в твоём бою", 4.4, "book_slant")
	p.table(x, y + 2.0, [room], [0.01, 0.01], "-", false, false)
	y += 8.0
	for r: Array in figures(c, b, CampaignPages.papers(data.place, data).then):
		if r[2] == "": continue
		p.printed(cols[0], y, {"  советских": "Советских танков", "  «Тигров»": "«Тигров»"}.get(r[0], r[0]), 4.5)
		p.printed(cols[1], y, r[2], 4.5)
		p.printed(cols[2], y, r[1], 4.5)
		y += 6.4
	p.table(x, p.mm.y - 36.0, [room], [0.01, 0.01], "-", false, false)
	p.printed(x, p.mm.y - 30.0, "По каким источникам:", 4.4, "book_bold")
	p.printed(x, p.mm.y - 24.4, String(data.sources) + ".", 4.2, "book", room)
	return p
