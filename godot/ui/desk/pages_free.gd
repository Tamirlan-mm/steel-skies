class_name FreePage extends RefCounted
## The small sheet of a fight by itself: which tank, how many against it, and off.

const TANKS := ["tiger", "t34"]
const NAMES := ["Тигр", "Т-34-85"]


static func page(side: String, menu: Menu, start: Callable, back: Callable) -> Page:
	var de := side == "de"
	var p := Page.new(Vector2(152, 112), "de_grey" if de else "ru_form", side)
	p.pitch = 3.36
	var x := 19.0
	p.middle(18, "G e f e c h t s a u f t r a g" if de else "Н А Р Я Д", true, 3.6, x)
	p.middle(26, "на свободный бой", false, 0.0, x)
	p.typed(x, 41, "Твой танк:")
	p.typed(x, 53, "Против тебя:")
	p.typed(x, 65, "Сколько их:")
	var them := p.typed(x + 43.0, 53, "")
	p.typed(x, 77, "Экипажи врага:")
	p.pick(x + 43.0, 77, ["новички", "обычные", "опытные"], menu.skill, func(i: int) -> void: menu.put("skill", i), 0.0, 9.0)
	var racks := p.note(x, 87, "", 6.2, Mark.LEAD, -1.5)
	var tell := func() -> void:
		them.write("Т-34-85" if menu.tank == "tiger" else "Тигр")
		racks.write("Снаряды лежат, как ты уложил в ангаре" if menu.racks.has(menu.tank) else "")
	p.strike(x + 43.0, 41, NAMES, TANKS.find(menu.tank), func(i: int) -> void:
		menu.choose_tank(TANKS[i])
		tell.call())
	p.pick(x + 43.0, 65, range(1, Menu.MOST + 1).map(func(n: int) -> String: return str(n)), menu.foes - 1, func(i: int) -> void: menu.choose_foes(i + 1), 0.0, 9.0)
	tell.call()
	Bits.way(p, x, 101, "Назад", "Esc", back, 17)
	p.stamp(97, 95, "В БОЙ", start, 10.0)
	Bits.chain(p.live())
	return p
