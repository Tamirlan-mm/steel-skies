class_name Tips extends RefCounted
## One key at a time, when it is of use, until he has it in his fingers: whoever has done a thing
## twice is not told again. What cannot wait (fire, blood, smoke in the tank) is always said.

const FILE := "user://learnt.cfg"
const ENOUGH := 2
const SHOWN := 9.0           ## s one of them stays
const REST := 5.0            ## s of nothing then
## seat -> [what the engine calls it, the key, what it does]
const SEAT := [
	[["show", "T", "показать наводчику, куда навести"], ["fire", "Левая кнопка", "«Огонь!»: выстрелит, как наведёт"], ["zoom", "Правая кнопка", "бинокль"], ["hatch", "O", "спрятаться в башню или высунуться"]],
	[["range", "Колесо", "дальность на прицеле"], ["fire", "Левая кнопка", "выстрел"], ["zoom", "Правая кнопка", "приблизить"], ["coax", "Пробел", "пулемёт"], ["mg_scale", "B", "шкала пулемёта"], ["sight", "Shift", "оторваться от прицела"]],
	[["fire", "Левая кнопка", "взять снаряд, дослать в ствол"], ["hatch", "O", "высунуться из люка"], ["lid", "L", "открыть люк, не высовываясь"]],
	[["ahead", "W A S D", "ехать и поворачивать"], ["up", "E и Q", "передача выше и ниже"], ["own_gear", "R", "снова переключать сам"], ["hatch", "O", "высунуться из люка, когда стоишь"]],
	[["fire", "Левая кнопка", "очередь из курсового"], ["zoom", "Правая кнопка", "приблизить"], ["sight", "Shift", "оторваться от прицела"]],
]
const CHART := ["chart", "M", "карта: где ты и куда ехать"]
const ANY := [CHART, ["report", "Tab", "доклад экипажа: люди, поломки, снаряды"], ["round", "Z X V", "какой снаряд следующий"], ["place", "1 2 3 4 5", "пересесть на другое место"], ["change", "U", "пересесть в другой танк"], ["help", "F1", "все клавиши этого места"]]
const MAP := [["look", "Колесо", "ближе или вся карта"], ["fire", "Левая кнопка", "рисовать, правая меняет цвет"], ["chart_names", "N", "надписи на другом языке"], ["chart", "M", "убрать карту"]]
## what the hands do -> the keys that count as having done it
const DOES := {"range": ["farther", "nearer"], "up": ["up", "down"], "round": ["ap", "he", "third"], "place": ["seat", "seat_0", "seat_1", "seat_2", "seat_3", "seat_4"], "look": ["farther", "nearer"]}

static var mode := 1         ## 0 none, 1 until learnt, 2 all the time (the menu)

var done := {}               ## which of them he has done, and how often
var player: Player
var battle: Battle
var now: Array = []          ## [key, what it does], or nothing
var k := 0.0                 ## 0..1 how far it has come up
var _id := ""
var _t := -3.0
var _seat := -1
var _said := {}              ## already shown since he sat down
var _last: Array = []


func _init(b: Battle) -> void:
	battle = b
	player = b.player
	var c := ConfigFile.new()
	if c.load(FILE) == OK and c.has_section("done"): for i: String in c.get_section_keys("done"): done[i] = int(c.get_value("done", i, 0))


func _write() -> void:
	var c := ConfigFile.new()
	for i: String in done: c.set_value("done", i, done[i])
	c.save(FILE)


## The rows that go with what he has before him.
func _rows() -> Array:
	if player.chart.on: return MAP
	var out: Array = SEAT[player.seat].filter(func(r: Array) -> bool:
		if r[0] in ["hatch", "lid"]: return player.view.OUT.has(player.seat)
		return true)
	return [CHART] + out + ANY.slice(1).filter(func(r: Array) -> bool: return r[0] != "change" or battle.change != null and battle.change.may())


func _name(id: String) -> String:
	return "%s %s" % ["map" if player.chart.on else "any" if ANY.any(func(r: Array) -> bool: return r[0] == id) else str(player.seat), id]


## He sits in another tank.
func follow() -> void:
	player = battle.player
	_seat = -1


## What does not wait.
func pressing() -> Array:
	var t := battle.own
	var v := t.vitals
	if not t.alive() or battle.over: return []
	if v.burning and v.kit.fpe > 0: return ["F", "тушить! огнетушителей %d" % v.kit.fpe]
	var me: String = Player.ROLES[player.seat]
	if v.kit.firstAid > 0:
		if v.bleeds.has(me): return ["H", "перевязать себя"]
		for r: String in v.bleeds: if v.crew.get(r, 0.0) > 0.0: return ["H", "перевязать: %s истекает кровью" % battle.man(r)]
	if t.fumes.toll(0.0).warn and t.hatches.count() == 0:
		return ["L", "открыть люк: в танке дым, экипаж задыхается"] if t.hatches.of.has(me) else ["1, потом L", "открыть люк командира: экипаж задыхается"]
	if battle.change != null and battle.change.offer > 0.0 and battle.change.may(): return ["U", "пересесть в другой танк (%s)" % battle.change.words()]
	return []


func step(dt: float, quiet: bool) -> void:
	if player.seat != _seat or _said.is_empty():
		_seat = player.seat
		_said = {"-": true}
		_t = -2.0
		_id = ""
	for r: Array in _rows():
		for a: String in DOES.get(r[0], [r[0]]):
			if not Input.is_action_just_pressed(a): continue
			var n := _name(r[0])
			if int(done.get(n, 0)) < ENOUGH:
				done[n] = int(done.get(n, 0)) + 1
				_write()
			_said[n] = true
			if _id == n: _t = maxf(_t, SHOWN - 0.7)
	var must := pressing()
	var want: Array = must
	if must.is_empty() and mode > 0 and not quiet and player.able():
		_t += dt
		if _id != "" and _t > SHOWN:
			_id = ""
			_t = -REST
		if _id == "" and _t >= 0.0:
			for r: Array in _rows():
				var n := _name(r[0])
				if _said.has(n) or mode == 1 and int(done.get(n, 0)) >= ENOUGH: continue
				_id = n
				_said[n] = true
				_last = [r[1], r[2]]
				break
			if _id == "" and mode == 2: _said = {}
			_t = 0.0 if _id != "" else -REST
		if _id != "": want = _last
	if not want.is_empty(): now = want
	k = move_toward(k, 0.0 if want.is_empty() else 1.0, dt * 4.0)
