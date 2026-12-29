class_name Works extends RefCounted
## The machinery of one tank as a net of things that need each other. A hit breaks a part, not an
## "ability": what stops working follows from what hung on that part, and every loss knows the part
## that is to blame and what the crew have instead of it. Who needs whom is out of the Tigerfibel, the
## British survey of the Tiger, and the manual of the T-34-85 (1948). How long oil or water takes to run
## out of a hole nobody wrote down for a fight: those times are estimates.

signal news(kind: String, data: Dictionary)

const OIL := 70.0            ## s till a holed oil system is empty, at full revolutions; at idle four times as long
const SEIZE := 25.0          ## s an engine lives without oil at full revolutions
const WATER := 90.0          ## s till a holed cooling system is empty
const FUEL := 1.6            ## litres a second out of a holed tank
const LINE := 9.0            ## s the engine runs on what is still in the pipe
const START := 4.0           ## s to start an engine that was knocked out of its stride
const ONE_GEAR := {"tiger": 3, "t34": 2}     ## the one that is put in by hand when the lever does nothing any more
const SECTOR := 0.30         ## rad a turret with a bent ring may still turn either way, at most

## What can be put right under fire, s of work: [state it has, seconds]. All else is for the workshop
const JOBS := {"firing": [2, 25.0], "breech": [1, 45.0], "mains": [1, 30.0], "slip": [1, 30.0], "coax": [1, 20.0], "bow": [1, 20.0], "ring": [1, 60.0], "lid": [1, 25.0], "trav_power": [1, 40.0], "elev": [1, 40.0], "gear_lever": [1, 35.0]}
const ORDER := ["firing", "breech", "ring", "mains", "slip", "elev", "trav_power", "gear_lever", "lid", "coax", "bow"]

var a: Anatomy
var tiger: bool
var state := {}              ## unit -> 1 hurt, 2 broken
var by := {}                 ## work -> the worst of its units
var oil := 1.0               ## 0..1 what is left of it
var water := 1.0
var litres := {}
var line := LINE
var seizing := 0.0           ## 0..1
var stall := 0.0             ## s till the engine turns again
var starter := true          ## somebody sits at the controls who can start it
var fed := true              ## the batteries or the generator give something
var dark := false            ## no current in the hull
var dark_up := false         ## none in the turret
var sector := Vector2.ZERO   ## from and to, when the ring lets the turret turn a little way only
var _seen := {}

# what follows from all that
var engine_ok := true
var power := 1.0
var drive_ok := true
var clutch := 1.0
var stuck := 0               ## the only gear there is; 0: all of them
var wheel_ok := true         ## the Tiger's steering wheel; without it the two brake levers
var turn := [1.0, 1.0]       ## how well it turns left, right
var side := [true, true]     ## whether the left, the right track pulls
var brakes := 1.0
var roll := 0.0              ## how much harder it rolls
var sunk := {}               ## springs that hold nothing: their number in Tank.wheels
var cool := 1.0
var trav_power := true
var trav_hand := true
var jam := 0                 ## 1: turns within `sector` only, 2: not at all
var elev := 1.0
var gun_ok := true
var spread := 1.0
var load_more := 0.0
var cord := false            ## fired by hand or off the reserve battery
var coax_ok := true
var bow_ok := true
var talk := true             ## the men hear each other
var _wheels := 0


func _init(spec: Dictionary) -> void:
	a = Anatomy.about(spec)
	tiger = String(spec.id).begins_with("tiger")
	litres = a.litres.duplicate()
	_wheels = int(spec.chassis.road.count)
	reckon()


func is_out(fn: String) -> bool:
	return int(by.get(fn, 0)) >= 2


func fn_of(unit: String) -> String:
	return a.units[unit][0]


## The part to blame, of the first of these works that has one; `least` 1 counts what is only hurt.
func blame(fns: Array, least := 2) -> String:
	for f: String in fns: for u: String in state: if state[u] >= least and fn_of(u) == f: return u
	return ""


func named(fns: Array, least := 2) -> String:
	var u := blame(fns, least)
	if u == "": return ""
	var n := a.name_of(u)
	# "ТНВД" stays as it is, all else goes on in the middle of a sentence
	return n if n.length() > 1 and n[1] == n[1].to_upper() and n[1] != n[1].to_lower() else n[0].to_lower() + n.substr(1)


## Breaks a part. `how`: 1 hurt, 2 broken. True when that is news.
func smash(unit: String, how := 2) -> bool:
	if not a.units.has(unit) or int(state.get(unit, 0)) >= how: return false
	state[unit] = how
	by[fn_of(unit)] = maxi(how, int(by.get(fn_of(unit), 0)))
	return true


func mend(unit: String) -> void:
	state.erase(unit)
	by = {}
	for u: String in state: by[fn_of(u)] = maxi(state[u], int(by.get(fn_of(u), 0)))
	reckon()


## Everything that follows, anew.
func reckon() -> void:
	# the engine
	engine_ok = not (is_out("engine") or is_out("inject") or seizing >= 1.0 or line <= 0.0 or is_out("magneto_l") and is_out("magneto_r") or is_out("heads_l") and is_out("heads_r"))
	power = 1.0
	for f: String in ["heads_l", "heads_r"]: if is_out(f): power -= 0.45
	for f: String in ["magneto_l", "magneto_r"]: if is_out(f): power *= 0.55
	for f: Array in [["carbs", 0.5], ["inject_pipes", 0.7], ["governor", 0.7], ["intake", 0.9], ["exhaust", 0.95], ["gas", 0.35]]: if is_out(f[0]): power *= float(f[1])
	cool = (0.0 if is_out("fan_l") else 0.5) + (0.0 if is_out("fan_r") else 0.5) if tiger else 0.15 if is_out("fan_l") else 1.0

	# current: the batteries, or the generator while the engine turns; and what leads it away
	var cells: bool = not is_out("battery") if tiger else not (is_out("battery") and is_out("battery_l"))
	if tiger and is_out("battery"): cells = int(state.get("battery_l", 0)) < 2 or int(state.get("battery_r", 0)) < 2
	var turns := engine_ok and stall <= 0.0
	fed = cells or not is_out("generator") and turns
	dark = int(by.get("mains", 0)) >= 1 or not fed
	dark_up = dark or int(by.get("slip", 0)) >= 1

	# from there to the tracks
	drive_ok = not (is_out("clutch") or is_out("gearbox") or is_out("shaft_rear") or is_out("shaft_front"))
	clutch = 0.6 if int(by.get("clutch", 0)) == 1 else 1.0
	stuck = ONE_GEAR["tiger" if tiger else "t34"] if by.get("gear_lever", 0) or is_out("gear_oil") or is_out("clutch_link") else 0
	side = [not (is_out("final_l") or is_out("sprocket_l") or is_out("track_l")), not (is_out("final_r") or is_out("sprocket_r") or is_out("track_r"))]
	if tiger:
		wheel_ok = not (is_out("steer_unit") or is_out("gear_oil"))
		turn = [1.0, 1.0] if wheel_ok else [0.0 if is_out("brake_l") else 1.0, 0.0 if is_out("brake_r") else 1.0]
	else: turn = [0.0 if is_out("steer_l") else 0.45 if is_out("brake_l") else 1.0, 0.0 if is_out("steer_r") else 0.45 if is_out("brake_r") else 1.0]
	brakes = maxf(0.12, (1.0 - (0.45 if is_out("brake_l") else 0.0) - (0.45 if is_out("brake_r") else 0.0)) * (0.5 if is_out("pedal_brake") else 1.0))
	roll = 0.0
	sunk = {}
	for i in _wheels: for s in 2:
		var k := "lr"[s] + str(i + 1)
		if int(by.get("wheel_" + k, 0)) >= 1: roll += 0.05 if tiger else 0.12
		if is_out("station_" + k):
			roll += 0.08
			sunk[s * _wheels + i] = true
	for f: String in ["idler_l", "idler_r"]: if is_out(f): roll += 0.35

	# the turret and the gun
	trav_power = not (int(by.get("trav_power", 0)) >= 1 or is_out("trav_gear"))
	if tiger: trav_power = trav_power and not is_out("shaft_rear") and turns       # the oil gear hangs on the main shaft
	else: trav_power = trav_power and not dark_up and cells                       # the motor is too much for the generator alone
	trav_hand = not is_out("trav_gear") and not (is_out("trav_hand") and (is_out("trav_aux") or not tiger))
	jam = 2 if int(by.get("ring", 0)) >= 1 and sector == Vector2.ZERO else 1 if int(by.get("ring", 0)) >= 1 else 0
	elev = 0.0 if int(by.get("elev", 0)) >= 1 or is_out("cradle") else (0.3 if is_out("elev_wheel") else 1.0) * (0.4 if is_out("balance") else 1.0)
	cord = false
	gun_ok = not (int(by.get("breech", 0)) >= 1 or is_out("cradle") or is_out("barrel"))
	if tiger:
		if is_out("firing") or is_out("recoil"): gun_ok = false      # it fires by current alone, and its safety holds it back with the buffer empty
		elif dark_up:
			cord = true
			if is_out("reserve"): gun_ok = false
	elif is_out("firing") or dark_up: cord = true
	spread = 1.0
	load_more = 2.5 if is_out("breech_spring") else 0.0
	coax_ok = not by.get("coax", 0)
	bow_ok = not by.get("bow", 0)
	talk = not (dark or is_out("intercom"))


## What runs out, runs hot, or starts again. `share`: of the most revolutions; `running`: the engine turns.
func step(dt: float, share: float, running: bool) -> void:
	if state.is_empty() and stall <= 0.0: return
	var was := engine_ok
	if is_out("oil") and oil > 0.0: oil = maxf(0.0, oil - dt / OIL * ((0.05 + share) if running else 0.05))
	if oil < 0.08 and running and seizing < 1.0:
		seizing += dt / SEIZE * (0.15 + share)
		if seizing >= 1.0: news.emit("seized", {"why": "oil"})
	if (is_out("water") or is_out("heads_l") or is_out("heads_r")) and water > 0.0: water = maxf(0.0, water - dt / WATER * ((0.3 + share) if running else 0.3))
	var some := false
	for k: String in litres:
		if is_out(k): litres[k] = maxf(0.0, float(litres[k]) - FUEL * dt)
		some = some or litres[k] > 0.0
	if (not some or is_out("feed")) and running and line > 0.0:
		line -= dt * (0.4 + share)
		if line <= 0.0: news.emit("starved", {})
	if stall > 0.0 and engine_ok and starter:
		stall -= dt
		if stall <= 0.0:
			if can_start(): news.emit("started", {})
			else: stall = INF
			reckon()
			return
	if was != engine_ok or seizing >= 1.0 and engine_ok or line <= 0.0 and engine_ok: reckon()


## A starter with current, or the T-34's bottles of air. The Tiger's crank is turned from outside.
func can_start() -> bool:
	var cells := int(state.get("battery_l", 0)) < 2 and int(state.get("battery_r", 0)) < 2 if tiger else not (is_out("battery") and is_out("battery_l"))
	return cells and not is_out("starter") and not is_out("mains") or not tiger and not is_out("air_start")


## The blow has stopped it: the driver starts it again if he can.
func knock_out() -> void:
	if not engine_ok or stall > 0.0: return
	stall = START if can_start() else INF
	reckon()


## The ring is bent or a splinter sits in it. `yaw`: where the turret stands; `unit`: what was struck.
func jam_ring(yaw: float, rng: RandomNumberGenerator, how: int, unit := "") -> void:
	if by.get("ring", 0): return
	var units: Array = a.of.keys().filter(func(u: String) -> bool: return a.units[u][0] == "ring" and u != "trav_stopper")
	smash(unit if unit != "" else units[0], how)
	sector = Vector2.ZERO if rng.randf() < 0.5 else Vector2(yaw - rng.randf_range(0.02, SECTOR), yaw + rng.randf_range(0.02, SECTOR))


## The next job: the part, or "".
func job() -> String:
	for f: String in ORDER:
		for u: String in state:
			if fn_of(u) == f and state[u] == JOBS[f][0] and not (f == "firing" and not tiger): return u
	return ""


func job_time(unit: String) -> float:
	return JOBS[fn_of(unit)][1]


## Every loss there is now: {key, text, do, bad}. `key` stays the same while it lasts; `do` is what
## is left to the crew; `bad` 2 for what takes the fight out of the tank, 1 for a nuisance, 0 for the record.
func losses() -> Array:
	var out: Array = []
	var say := func(key: String, text: String, who: String, do: String, bad: int) -> void:
		out.append({"key": key, "text": text + (": " + who if who != "" else ""), "do": do, "bad": bad})
	# what the crew are told to do instead has to be something this tank can still do
	var pulls := engine_ok and stall != INF and drive_ok
	var goes: bool = pulls and side[0] and side[1]
	var comes_round: bool = pulls and (side[0] or side[1]) and (turn[0] > 0.0 or turn[1] > 0.0)
	var by_hull := "Наводи корпусом" if comes_round else ""
	var crank := "Мотор башни работает от аккумуляторов" if not tiger and trav_power and jam < 2 else "Башню крути вручную" if trav_hand and jam < 2 else ""
	if not engine_ok:
		var why := named(["engine", "inject"])
		if why == "": why = "нет масла" if seizing >= 1.0 and oil < 0.08 else "перегрев" if seizing >= 1.0 else "нет топлива" if line <= 0.0 else named(["magneto_l", "heads_l"]) + " и " + named(["magneto_r", "heads_r"])
		say.call("engine", "Двигатель встал", why, crank, 2)
	elif stall == INF: say.call("engine", "Двигатель заглох, не завести", named(["starter", "battery", "mains"]), crank, 2)
	else:
		if stall > 0.0: say.call("stall", "Двигатель заглох", "", "Мехвод заводит" if starter else "Завести некому: место мехвода пустое", 1)
		if power < 0.96: say.call("power", "Двигатель тянет на %d %%" % roundi(power * 100.0), named(["heads_l", "heads_r", "magneto_l", "magneto_r", "carbs", "inject_pipes", "governor", "gas", "intake", "exhaust"]), "", 1)
		if is_out("oil"): say.call("oil", "Уходит масло" if oil > 0.08 else "Масла нет", named(["oil"]), "Скоро мотор заклинит" + (": уходи в укрытие сейчас" if goes else ""), 2)
		if is_out("water") or is_out("heads_l") or is_out("heads_r"): say.call("water", "Уходит вода" if water > 0.08 else "Воды нет", named(["water", "heads_l", "heads_r"]), "Не гони: мотор перегреется" if goes else "Мотор скоро перегреется", 1)
		if cool < 0.9: say.call("fan", "Обдув слабее", named(["fan_l", "fan_r"]), "Следи за температурой воды", 1)
		var holed: Array = litres.keys().filter(func(k: String) -> bool: return is_out(k))
		if is_out("feed"): say.call("fuel", "Топливо не идёт к мотору", named(["feed"]), "Мотор вот-вот заглохнет", 2)
		elif not holed.is_empty(): say.call("fuel", "Течёт топливо", named(holed), "Мотор ест из целого бака" if holed.size() < litres.size() else "Целых баков нет: мотор скоро заглохнет", 1 if holed.size() < litres.size() else 2)
		if not drive_ok: say.call("drive", "Хода нет", named(["gearbox", "clutch", "shaft_rear", "shaft_front"]), "", 2)
		elif clutch < 1.0: say.call("clutch", "Сцепление пробуксовывает", named(["clutch"], 1), "Трогайся на низкой передаче", 1)
	for s in 2:
		if side[s]: continue
		var l: String = "lr"[s]
		var left_: String = ["Левая", "Правая"][s]
		var track := is_out("track_" + l)
		say.call("side_" + l, left_ + (" гусеница перебита" if track else " сторона не тянет"), "" if track else named(["final_" + l, "sprocket_" + l]), "Можно только разворачиваться на месте" if side[1 - s] and pulls else "Танк стоит", 2)
	if engine_ok and drive_ok:
		if stuck > 0: say.call("gear", "Осталась одна передача", named(["gear_oil", "clutch_link", "gear_lever"], 1), "Быстрее уже не поедешь", 1)
		if tiger and not wheel_ok: say.call("steer", "Штурвал не поворачивает", named(["gear_oil", "steer_unit"]), "Поворачивай тормозами: только на ходу, на месте не развернуться" if turn[0] > 0.0 or turn[1] > 0.0 else "Тормоза тоже разбиты: только прямо", 1)
		for s in 2:
			var l2: String = "lr"[s]
			var to: String = ["Влево", "Вправо"][s]
			if turn[s] == 0.0: say.call("turn_" + l2, to + " не поворачивает", named(["steer_" + l2, "brake_" + l2]), "Разворачивайся через другую сторону" if turn[1 - s] > 0.0 else "", 1)
			elif turn[s] < 1.0: say.call("turn_" + l2, to + " только широкой дугой", named(["brake_" + l2]), "", 1)
	if brakes < 0.7: say.call("brakes", "Тормоза держат слабо", named(["pedal_brake", "brake_l", "brake_r"]), "Тормози заранее" if goes else "", 1)
	if not sunk.is_empty() or roll >= 0.05: say.call("wheels", "Ходовая побита", named(state.keys().map(func(u: String) -> String: return fn_of(u)).filter(func(f: String) -> bool: return f.begins_with("wheel_") or f.begins_with("station_") or f.begins_with("idler_")), 1), "Ехать можно, но тяжелее" if goes else "", 1)
	if jam == 2: say.call("ring", "Башню заклинило", named(["ring"], 1), by_hull, 2)
	elif not trav_hand and not trav_power: say.call("ring", "Башня не поворачивается", named(["trav_gear", "trav_hand", "trav_power"], 1), by_hull, 2)
	elif jam == 1: say.call("ring", "Башня ходит только в узком секторе", named(["ring"], 1), by_hull, 2)
	elif not trav_power and (not tiger or engine_ok and stall <= 0.0):
		say.call("traverse", "Привод башни не работает", named(["trav_power", "shaft_rear", "slip", "mains", "battery", "battery_l"], 1), "Башню крутят вручную, медленно", 1)
	elif not trav_hand: say.call("traverse_hand", "Ручной поворот башни сломан", named(["trav_hand"]), "Башню ведёт только привод", 1)
	if elev == 0.0: say.call("elev", "Пушка не идёт вверх и вниз", named(["cradle", "elev"], 1), "Наводи ходом танка" if goes else "", 2)
	elif elev < 0.95: say.call("elev", "Пушка поднимается с трудом", named(["elev_wheel", "balance"]), "", 1)
	if not gun_ok:
		var who := named(["barrel", "cradle", "breech"], 1)
		if who == "" and tiger: who = named(["recoil", "firing"]) if is_out("recoil") or is_out("firing") else "нет тока, " + named(["reserve"])
		say.call("gun", "Пушка не стреляет", who, "Заряжающий чинит" if mends_gun() else "Остались пулемёты" if coax_ok or bow_ok else "", 2)
	else:
		if cord: say.call("cord", "Электроспуск не работает", named(["firing", "slip", "mains", "battery"], 1), "Стреляет от запасной батареи" if tiger else "Стреляют рукой, за шнур", 0)
		if not tiger and is_out("recoil"): say.call("recoil", "Откатники пробиты", named(["recoil"]), "Каждый выстрел может добить пушку", 1)
		if load_more > 0.0: say.call("breech_hand", "Затвор открывают рукой", named(["breech_spring"]), "Заряжать дольше", 1)
	if not coax_ok: say.call("coax", "Спаренный пулемёт молчит", named(["coax"], 1), "", 0)
	if not bow_ok: say.call("bow", "Курсовой пулемёт молчит", named(["bow"], 1), "", 0)
	if dark: say.call("dark", "В танке нет тока", named(["mains", "battery", "generator"], 1), "", 1)
	elif dark_up: say.call("dark_up", "В башне нет тока", named(["slip"], 1), "", 1)
	elif is_out("intercom"): say.call("talk", "Внутренняя связь молчит", named(["intercom"]), "Команды голосом и рукой", 1)
	if is_out("antenna"): say.call("antenna", "Рация никого не слышит", named(["antenna"]), "", 0)
	if by.get("lid", 0):
		for u: String in state: if fn_of(u) == "lid" and u != "hatch_engine": say.call(u, "Люк заклинило", named_unit(u), "Выбивают ломом" if state[u] == 1 else "Выходить через другой", 1)
	if is_out("vent"): say.call("vent", "Вентилятор разбит", named(["vent"]), "Открывай люки после стрельбы", 0)
	return out


func named_unit(u: String) -> String:
	var n := a.name_of(u)
	return n[0].to_lower() + n.substr(1)


## What has been lost since this was last asked.
func fresh() -> Array:
	var now := {}
	var out: Array = []
	for l: Dictionary in losses():
		now[l.key] = true
		if not _seen.has(l.key): out.append(l)
	_seen = now
	return out


## Neither a way to go nor a gun: nothing keeps the men in there.
func useless() -> bool:
	return not can_go() and not gun_ok and not mends_gun()


## Is the gun silent for nothing but what can be put right in here?
func mends_gun() -> bool:
	if is_out("barrel") or is_out("cradle") or is_out("breech") or tiger and is_out("recoil"): return false
	var starved := tiger and dark_up and is_out("reserve")         # no current for its trigger from anywhere
	if starved and (is_out("mains") or is_out("slip") or not fed): return false
	return starved or int(by.get("breech", 0)) == 1 or tiger and is_out("firing")


func can_go() -> bool:
	return engine_ok and stall != INF and drive_ok and side[0] and side[1]
