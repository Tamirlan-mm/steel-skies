class_name SettingsPage extends RefCounted
## All that can be set, on two sheets side by side: a typed "Merkblatt" on the German side, the printed "Памятка
## экипажу" on the Soviet one. The same sheets lie on the table, over a fight that stands still and over the hangar.
## The values and the file belong to Menu.

## Rows: [key in Menu, words, kind, what goes with it]. "scale": from, to, notch, words at its ends;
## "words": what can be chosen, first value; "yes": yes or no.
const LEFT := [
	["Мышь, звук, подсказки"],
	["tongue", "Язык / Language", "words", ["Русский", "English"], 0],
	["sens", "Чувствительность\nмыши", "scale", 0.2, 3.0, 0.05, ["0,2", "3"]],
	["sound", "Громкость", "scale", 0.0, 1.0, 0.05, ["0", "1"]],
	["music", "Музыка в меню", "scale", 0.0, 1.0, 0.05, ["нет", "1"]],
	["speech", "Экипаж говорит", "words", ["на своём языке", "по-русски", "только текст"], 0],
	["tips", "Подсказки клавиш", "words", ["нет", "пока учусь", "всегда"], 0],
]
const RIGHT := [
	["Когда в тебя попали"],
	["shake", "Тряска при выстреле,\nпопадании и на ходу", "scale", 0.0, 2.0, 0.05, ["0", "2"]],
	["ring", "Глухота и звон в ушах\nпосле попадания", "scale", 0.0, 1.0, 0.05, ["0", "1"]],
	["night", "Чёрный экран\nпосле гибели", "scale", 0.0, 15.0, 0.5, ["0", "15"], " с"],
	["flash", "Белая вспышка при пробитии", "yes"],
	["own_film", "Показывать, что тебя убило", "yes"],
	["films", "Повтор подбитых танков", "words", ["после каждого", "в конце боя", "нет"], 0],
	["Картинка и бой"],
	["level", "Графика, от 1 до 5", "words", ["1", "2", "3", "4", "5"], 1],
	["show_fps", "Кадры в секунду на экране", "yes"],
	["hud", "На экране в бою", "words", ["только экипаж", "ещё схема танка"], 0],
	["foes", "Врагов в следующем бою", "words", ["1", "2", "3", "4", "5"], 1],
	["skill", "Экипажи врага", "words", ["новички", "обычные", "опытные"], 0],
]
## The two sheets of the picture.
const PICTURE := [
	["Картинка"],
	["level", "Всё сразу: 1 быстрее,\n5 красивее", "words", ["1", "2", "3", "4", "5"], 1],
	["sharp", "Чёткость, доля\nточек экрана", "scale", 0.4, 1.0, 0.05, ["0,4", "1"]],
	["upscale", "Как её дополнять", "words", ["FSR 1", "FSR 2"], 0],
	["smooth", "Края без лесенок", "words", ["нет", "FXAA", "MSAA 2x", "MSAA 4x"], 0],
	["cap", "Кадров не больше", "words", ["нет", "30", "60", "90", "120", "144"], 0],
	["vsync", "Ждать экран (VSync)", "yes"],
	["driver", "Видеодвижок", "words", ["Vulkan", "DirectX 12"], 0],
]
const FIELD := [
	["Что видно вокруг"],
	["shadows", "Тени от солнца", "words", ["нет", "рядом", "средние", "все"], 0],
	["shade", "Тень в углах и щелях", "words", ["нет", "простая", "полная"], 0],
	["plants", "Трава и хлеб", "words", ["редко", "средне", "густо"], 0],
	["trees", "Деревья подробно", "words", ["вблизи", "средне", "далеко"], 0],
	["textures", "Поверхности", "words", ["грубые", "средние", "чёткие"], 0],
	["", "(со следующего боя)"],
	["Что сколько стоит"],
	["", "Дороже всего чёткость, тень\nв углах, хлеб и MSAA.\nПоверхности занимают память\nвидеокарты: до 4 ГБ бери\nгрубые, до 8 ГБ средние."],
	["", "Врага на всех ступенях видно\nодинаково: хлеб реже, но шире."],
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
	["picture", "Настроить картинку", "подробно", ["fight", "hangar", "among", "host", "table"]],
	["quit", "Выйти из игры", "", ["fight", "hangar", "among", "host"]],
]


const PLACES := [Vector2(-76, 0), Vector2(77, 1)]        ## where the two lie, mm from the middle
const TURNS := [-0.7, 0.6]


## `where`: "fight", "among" others or as their "host", "hangar" or "table"; `then` gets the name of what was chosen. The lines come back in
## `lines` and the settings in `pieces`, by their names.
static func pages(side: String, menu: Menu, where: String, then: Callable, lines := {}, pieces := {}) -> Array[Page]:
	var de := side == "de"
	var paused := where in ["fight", "among", "host"]
	var out: Array[Page] = []
	for i in 2:
		var p := Page.new(Page.A5 if de else Page.RU_HALF, "de" if de else "ru_form", side)
		p.pitch = 3.05
		out.append(p)
	var p := out[0]
	var x := 18.0 if de else 14.0
	var wide := p.mm.x - x - (9.0 if de else 12.0)
	if de:
		p.paper.holes = [65.0, 145.0]
		out[1].paper.holes = [65.0, 145.0]
		p.typed(x, 16, "M e r k b l a t t", true, 4.25, 3.6)
		p.typed(x, 24, "(памятка экипажу)")
	else:
		p.printed(x, 18, "ПАМЯТКА ЭКИПАЖУ", 9.4, "title")
	_say(p, x, 32.0 if de else 27.0, "Бой остановлен." if where == "fight" else "Остальные воюют дальше: паузы тут нет." if paused else "Как настроить игру под себя.")
	var y := 45.0 if de else 42.0
	if menu.picture:
		lines.back = p.choice(x, y, "К остальным настройкам", "Esc", then.bind("picture"), x + wide, 9.4, "." if de else ". ")
		_rows(p, x, y + 20.0, wide, PICTURE, menu, pieces)
		_rows(out[1], x, 18.0, wide, FIELD, menu, pieces)
		for q: Page in out: Bits.chain(q.live())
		return out
	var step := 9.4 if DO.filter(func(a: Array) -> bool: return where in a[3]).size() < 7 else 8.2
	for a: Array in DO: if where in a[3]:
		lines[a[0]] = p.choice(x, y, a[1], a[2], then.bind(a[0]), x + wide, step, "." if de else ". ")
		y += step
	y = maxf(y + 7.5, 108.0 if paused else 68.0)
	_rows(p, x, y, wide, LEFT, menu, pieces)
	_rows(out[1], x, 18.0, wide, RIGHT, menu, pieces)
	for q: Page in out: Bits.chain(q.live())
	return out


## Lays them on a table or on the board.
static func lay(d: Desk, all: Array[Page]) -> Array[Sheet]:
	var out: Array[Sheet] = []
	for i in all.size(): out.append(d.put(all[i], PLACES[i], TURNS[i]))
	d.row = out.duplicate()
	d.keys(out[0])
	return out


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
		if r.size() == 2:                    # words only
			_say(p, x, y, r[1])
			y += 4.0 + 5.4 * ((r[1] as String).count("\n") + 1)
			continue
		var many: int = (r[1] as String).count("\n") + 1
		var what := _say(p, x, y - (2.3 if many > 1 else 0.0), r[1])
		var key: String = r[0]
		match String(r[2]):
			"scale":
				var s := p.scale(x + wide - (56.0 if de else 60.0), y, r[3], r[4], menu.get(key), func(v: float) -> void: menu.put(key, v), r[5], 41.0)
				var unit: String = r[7] if r.size() > 7 else ""
				s.ends = (r[6] as Array).map(func(q: String) -> String: return Tongue.of(key, q))
				s.how = func(v: float) -> String: return String.num(v, 2).trim_suffix(".0").replace(".", ",") + unit
				pieces[key] = s
				y += 14.5
			"yes":
				pieces[key] = _pick(p, x + wide, y, ["да", "нет"], 0 if menu.get(key) else 1, func(i: int) -> void: menu.put(key, i == 0))
				y += 9.6
			"words":
				var list := PackedStringArray((r[3] as Array).map(func(q: String) -> String: return Tongue.of(key, q)))
				var from: int = r[4]
				var one := _pick(p, x + wide, y, list, int(menu.get(key)) - from, func(i: int) -> void: menu.put(key, i + from))
				var long := one.position.x < what.position.x + what.ink().end.x + 30.0
				if long:
					one.position.y += 7.6 * Mark.U
					y += 7.6
				pieces[key] = one
				if key == "driver":
					y += 5.6
					var note := _say(p, x, y, "(игра запустится заново)")
					var over := one.position.y + one.size.y + 5.0 - note.position.y - note.ink().position.y
					if over > 0.0:                    # the typed choice reaches deeper than the printed one
						note.position.y += over
						y += over / Mark.U
				y += 10.0 if not long else 10.6


## What a piece shows after its value has changed without it.
static func shows(c: Control, key: String, menu: Menu) -> void:
	if c is Pieces.Scale: (c as Pieces.Scale).set_to(float(menu.get(key)))
	elif c is Pieces.Among: (c as Pieces.Among).set_to(int(menu.get(key)) - (1 if key == "level" else 0))


static func _say(p: Page, x: float, y: float, text: String) -> Mark:
	return p.typed(x, y, text, false, 4.6) if p.side == "de" else p.printed(x, y, text, 4.8)


## Words to choose from, flush with the right end `x1`.
static func _pick(p: Page, x1: float, y: float, words: PackedStringArray, now: int, then: Callable) -> Control:
	var m := p.pick(x1, y, words, now, then, 0.0 if p.side == "de" else 4.8, 5.0)
	m.position.x -= m.size.x
	return m
