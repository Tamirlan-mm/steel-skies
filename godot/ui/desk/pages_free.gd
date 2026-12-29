class_name FreePage extends RefCounted
## The small sheet of a fight by itself: which tank, how many against it, and off.

const TANKS := ["tiger", "t34"]
const NAMES := ["Тигр", "Т-34-85"]


static func page(side: String, menu: Menu, start: Callable, back: Callable) -> Page:
	var de := side == "de"
	var p := Page.new(Vector2(148, 105), "de_grey" if de else "ru_form", side)
	p.pitch = 3.3
	p.middle(17, "M a r s c h b e f e h l" if de else "Н А Р Я Д", true, 3.6)
	p.middle(25, "на свободный бой")
	p.typed(14, 39, "Твой танк:")
	p.typed(14, 51, "Против тебя:")
	p.typed(14, 63, "Сколько их:")
	var them := p.typed(56, 51, "")
	var racks := p.note(14, 76, "", 6.2, Mark.LEAD, -1.5)
	var tell := func() -> void:
		them.write("Т-34-85" if menu.tank == "tiger" else "Тигр")
		racks.write("Снаряды лежат, как ты уложил в ангаре" if menu.racks.has(menu.tank) else "")
	p.strike(56, 39, NAMES, TANKS.find(menu.tank), func(i: int) -> void:
		menu.choose_tank(TANKS[i])
		tell.call())
	p.boxes(56, 63, range(1, Menu.MOST + 1).map(func(n: int) -> String: return str(n)), [menu.foes - 1], func(i: int) -> void: menu.choose_foes(i + 1), false, 5.5)
	tell.call()
	Bits.word(p, 14, 95, "назад", back)
	Bits.press(p, 92, 77, "В БОЙ", start)
	Bits.chain(p.live())
	return p
