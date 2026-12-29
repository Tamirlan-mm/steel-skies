class_name SettingsPage extends RefCounted
## All that can be set, on paper: a typed list on the German side, the printed "Памятка экипажу" on the
## Soviet one. The same sheet lies on the table, over a fight that stands still and over the hangar.
## The values and the file belong to Menu.

## Rows: [key in Menu, words, kind, what goes with it]. "scale": from, to, notch, words at its ends;
## "words": what can be chosen, first value; "yes": yes or no.
const LEFT := [
	["Мышь, звук, подсказки"],
	["sens", "Чувствительность мыши", "scale", 0.2, 3.0, 0.05, ["0,2", "3"]],
	["sound", "Громкость", "scale", 0.0, 1.0, 0.05, ["0", "1"]],
	["speech", "Экипаж говорит", "words", ["на своём языке", "по-русски", "только текст"], 0],
	["tips", "Подсказки клавиш", "words", ["нет", "пока учусь", "всегда"], 0],
]
const RIGHT := [
	["Когда в тебя попали"],
	["shake", "Тряска при выстреле,\nпопадании и на ходу", "scale", 0.0, 2.0, 0.05, ["0", "2"]],
	["ring", "Глухота и звон в ушах\nпосле попадания", "scale", 0.0, 1.0, 0.05, ["0", "1"]],
	["night", "Чёрный экран\nпосле гибели, секунд", "scale", 0.0, 15.0, 0.5, ["0", "15"]],
	["flash", "Белая вспышка при пробитии", "yes"],
	["own_film", "Показывать, что тебя убило", "yes"],
	["films", "Повтор подбитых танков", "words", ["после каждого", "в конце боя", "нет"], 0],
	["Картинка и бой"],
	["quality", "Графика", "words", ["быстрая", "средняя", "лучшая"], 0],
	["driver", "Видеодвижок", "words", ["Vulkan", "DirectX 12"], 0],
	["show_fps", "Кадры в секунду на экране", "yes"],
	["hud", "На экране в бою", "words", ["только экипаж", "ещё схема и снаряды"], 0],
	["foes", "Врагов в следующем бою", "words", ["1", "2", "3", "4", "5"], 1],
]
## What can be done from here: [name, words, at the right end], and where the page lies when it has them.
const DO := [
	["go_on", "Продолжить бой", "Esc", ["fight", "among", "host"]],
	["go_on", "Обратно в ангар", "Esc", ["hangar"]],
	["go_on", "Обратно к столу", "Esc", ["table"]],
	["free", "Осмотреться свободной камерой", "P", ["fight"]],
	["again", "Новый бой", "сначала", ["fight"]],
	["home", "В ангар", "к танку", ["fight"]],
	["home", "Выйти из боя", "к столу", ["among"]],
	["home", "Закончить бой для всех", "в комнату", ["host"]],
	["table", "К столу", "бумаги", ["fight", "hangar"]],
	["quit", "Выйти из игры", "", ["fight", "hangar", "among", "host"]],
]


## Two columns that the arrows go through one after the other, from the first line on the left.
class Both extends Page:
	var start: Control

	func first() -> void: start.grab_focus()

	func chain() -> void:
		var all := live()
		all.sort_custom(func(a: Control, b: Control) -> bool:
			var l := [a.position.x + a.size.x > mm.x * U * 0.6, b.position.x + b.size.x > mm.x * U * 0.6]
			return a.position.y < b.position.y if l[0] == l[1] else l[1])
		start = all[0]
		Bits.chain(all)


## `where`: "fight", "among" others or as their "host", "hangar" or "table"; `then` gets the name of what was chosen. The lines come back in
## `lines` and the settings in `pieces`, by their names.
static func page(side: String, menu: Menu, where: String, then: Callable, lines := {}, pieces := {}) -> Page:
	var de := side == "de"
	var p := Both.new(Vector2(297, 210), "de") if de else Both.new(Vector2(288, 203), "ru_form")
	p.pitch = 3.05
	var x := 14.0
	var wide := p.mm.x * 0.5 - x - 6.0
	var mid := p.mm.x * 0.5 + 7.0
	var y := 0.0
	var paused := where in ["fight", "among", "host"]
	var head := "Бой остановлен. Настройки ниже и справа." if where == "fight" else "Остальные воюют дальше: паузы тут нет."
	if de:
		p.typed(x, 15, "E i n s t e l l u n g e n", true, 4.25, 3.6)
		p.typed(x, 24, head if paused else "Настройки. Отметь карандашом, как надо.")
	else:
		p.printed(x, 18, "ПАМЯТКА ЭКИПАЖУ", 9.4, "title")
		p.printed(x, 26, head if paused else "Как настроить игру под себя", 4.6, "book_slant")
	y = 38.0
	for a: Array in DO: if where in a[3]:
		lines[a[0]] = p.choice(x, y, a[1], a[2], then.bind(a[0]), x + wide, 9.4, "." if de else ". ")
		y += 9.4
	y = maxf(y + 9.0, 112.0) if paused else y + 14.0
	_rows(p, x, y, wide, LEFT, menu, pieces)
	_rows(p, mid, 17.0 if de else 18.0, wide, RIGHT, menu, pieces)
	p.chain()
	return p


static func _rows(p: Page, x: float, y: float, wide: float, rows: Array, menu: Menu, pieces: Dictionary) -> void:
	var de := p.side == "de"
	for r: Array in rows:
		if r[0] == "driver" and not menu.can_drive(): continue
		if r.size() == 1:
			if de: p.typed(x, y, r[0] + ":", true)
			else:
				p.printed(x, y, r[0], 5.4, "book_bold")
				p.table(x, y + 1.6, [wide], [0.01, 0.01], "=", false, false)
			y += 12.0
			continue
		var many: int = (r[1] as String).count("\n") + 1
		_say(p, x, y - (2.3 if many > 1 else 0.0), r[1])
		var key: String = r[0]
		match String(r[2]):
			"scale":
				var s := p.scale(x + wide - 58.0, y, r[3], r[4], menu.get(key), func(v: float) -> void: menu.put(key, v), r[5], 43.0)
				s.ends = r[6]
				s.how = func(v: float) -> String: return String.num(v, 2).replace(".", ",")
				pieces[key] = s
				y += 14.5
			"yes":
				pieces[key] = _pick(p, x + wide, y, ["да", "нет"], 0 if menu.get(key) else 1, func(i: int) -> void: menu.put(key, i == 0))
				y += 9.6
			"words":
				var list := PackedStringArray(r[3])
				var from: int = r[4]
				var long := "".join(list).length() + list.size() * 3 + (r[1] as String).length() > 40
				if long: y += 7.6
				pieces[key] = _pick(p, x + wide, y, list, int(menu.get(key)) - from, func(i: int) -> void: menu.put(key, i + from))
				if key == "driver":
					y += 5.6
					_say(p, x, y, "(игра запустится заново)")
				y += 10.0 if not long else 10.6


static func _say(p: Page, x: float, y: float, text: String) -> void:
	if p.side == "de": p.typed(x, y, text, false, 4.6)
	else: p.printed(x, y, text, 4.8)


## Words to choose from, flush with the right end `x1`.
static func _pick(p: Page, x1: float, y: float, words: PackedStringArray, now: int, then: Callable) -> Control:
	var m: Control
	if p.side == "de": m = p.boxes(x1, y, words, [now], then, false, 3.4)
	else: m = Bits.pick(p, x1, y, words, now, then, 4.8)
	m.position.x -= m.size.x
	return m
