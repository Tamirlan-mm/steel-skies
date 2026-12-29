class_name Room extends RefCounted
## Who is there, what will be fought, who sits where. Only the host changes it; the others ask him to and are sent the
## whole of it again. Which nations there are and what they drive stands in data/nations.json: nothing here counts them.

enum Mode { TOGETHER, DUEL }
enum Phase { ROOM, LOADING, FIGHT }

const MOST := 5              ## tanks a side
const SEATS := 5
const ORDER := [Player.Seat.DRIVER, Player.Seat.GUNNER, Player.Seat.COMMANDER, Player.Seat.LOADER, Player.Seat.RADIO]     ## who is needed first

class Person:
	var id := 0
	var name := ""
	var ready := false
	var tank := -1
	var seat := -1
	var here := true         ## in the room; false: he fights, or loads the fight
	var asks := 20.0         ## how many wishes he may still utter just now, and when it was last counted, ms
	var asked := 0


var mode := Mode.TOGETHER
var phase := Phase.ROOM
var bots := true             ## tanks without people are driven by the machine
var nations := ["ger", "ussr"]          ## of the two sides
var tanks: Array = []        ## {side, id, lost, out: it is not in this fight at all}; those of the first side come first
var people: Array[Person] = []
static var _nations: Array = []


func _init() -> void:
	set_many(0, 1)
	set_many(1, 1)


static func book() -> Array:
	if _nations.is_empty(): _nations = JSON.parse_string(FileAccess.get_file_as_string("res://data/nations.json"))
	return _nations


static func nation(id: String) -> Dictionary:
	for n: Dictionary in book(): if n.id == id: return n
	return book()[0]


static func tank_name(id: String) -> String:
	for n: Dictionary in book(): for t: Dictionary in n.tanks: if t.id == id: return t.name
	return id


func person(id: int) -> Person:
	for p in people: if p.id == id: return p
	return null


func at(tank: int, seat: int) -> Person:
	for p in people: if p.tank == tank and p.seat == seat and seat >= 0: return p
	return null


func crew(tank: int) -> Array[Person]:
	return people.filter(func(p: Person) -> bool: return p.tank == tank)


func many(side: int) -> int:
	return tanks.filter(func(t: Dictionary) -> bool: return t.side == side).size()


## Which tanks people may sit in: against the machine all are on one side.
func open(tank: int) -> bool:
	return tank >= 0 and tank < tanks.size() and (mode == Mode.DUEL or tanks[tank].side == 0)


## A wish of somebody at another machine: may he? Twenty at once and ten a second are more than a hand can do.
func heard(p: Person) -> bool:
	var now := Time.get_ticks_msec()
	p.asks = minf(20.0, p.asks + (now - p.asked) * 0.01)
	p.asked = now
	if p.asks < 1.0: return false
	p.asks -= 1.0
	return true


# ---- what the host sets

func set_many(side: int, n: int) -> void:
	n = clampi(n, 1, MOST)
	var own := [_of(0), _of(1)]
	while own[side].size() > n: own[side].pop_back()
	while own[side].size() < n: own[side].append({"side": side, "id": nation(nations[side]).tanks[0].id, "lost": false, "out": false})
	_replace(own[0] + own[1])


func set_nation(side: int, id: String) -> void:
	var other: String = nations[1 - side]
	if other == id: nations[1 - side] = nations[side]
	nations[side] = id
	for t: Dictionary in tanks:
		var has: Array = nation(nations[t.side]).tanks.map(func(k: Dictionary) -> String: return k.id)
		if not t.id in has: t.id = has[0]


func set_kind(tank: int, id: String) -> void:
	if tank >= 0 and tank < tanks.size() and nation(nations[tanks[tank].side]).tanks.any(func(k: Dictionary) -> bool: return k.id == id): tanks[tank].id = id


func set_mode(m: Mode) -> void:
	mode = m
	for p in people: if p.tank >= 0 and not open(p.tank): _up(p)


func _of(side: int) -> Array:
	return tanks.filter(func(t: Dictionary) -> bool: return t.side == side)


## Everybody stays in the tank he has, as long as it is still there.
func _replace(now: Array) -> void:
	for p in people:
		if p.tank < 0: continue
		var i := -1
		for k in now.size(): if is_same(now[k], tanks[p.tank]): i = k
		p.tank = i
		if i < 0: _up(p)
	tanks = now


func _up(p: Person) -> void:
	_clear(p)
	p.ready = false


## False: somebody sits there, or there is no such place.
func sit(p: Person, tank: int, seat: int) -> bool:
	if tank < 0:
		_up(p)
		return true
	if not open(tank) or seat < 0 or seat >= SEATS or at(tank, seat) != null: return false
	p.tank = tank
	p.seat = seat
	return true


## Everybody gets a sensible place. In a duel the sides are made even first. Two are a crew, so a tank is begun for every
## two of a side; who is more than that fills them up evenly. With `keep` whoever has chosen a place stays in it.
func distribute(keep := false) -> void:
	if not keep: for p in people: _clear(p)
	var left := people.filter(func(p: Person) -> bool: return p.tank < 0)
	var there := [0, 0]
	for p in people: if p.tank >= 0: there[tanks[p.tank].side] += 1
	var to := [[], []]
	for p: Person in left:
		var side := 1 if mode == Mode.DUEL and there[1] < there[0] else 0
		there[side] += 1
		to[side].append(p)
	for side in 2:
		var own := range(tanks.size()).filter(func(i: int) -> bool: return tanks[i].side == side)
		own.sort_custom(func(a: int, b: int) -> bool: return crew(a).size() > crew(b).size() if crew(a).size() != crew(b).size() else a < b)
		var use := own.slice(0, clampi(int(there[side]) / 2, 1, own.size()))
		for p: Person in to[side]:
			var best := _emptiest(use)
			if best < 0: best = _emptiest(own)
			if best < 0: break
			for s: int in ORDER:
				if at(best, s) != null: continue
				p.tank = best
				p.seat = s
				break


func _clear(p: Person) -> void:
	p.tank = -1
	p.seat = -1


func _emptiest(of: Array) -> int:
	var best := -1
	for i: int in of: if crew(i).size() < SEATS and (best < 0 or crew(i).size() < crew(best).size()): best = i
	return best


## Why it cannot start yet; "": it can.
func lacks() -> String:
	if phase != Phase.ROOM: return "Бой уже идёт"
	for p in people:
		if p.tank < 0: return "Не у всех есть место: %s" % p.name
	for p in people: if not p.ready and p.id != Link.HOST: return "Ещё не готов: %s" % p.name
	for side in 2:
		var filled := range(tanks.size()).any(func(i: int) -> bool: return tanks[i].side == side and not crew(i).is_empty())
		if not filled and not (bots or mode == Mode.TOGETHER and side == 1): return "На стороне «%s» никого, а танки без людей выключены" % nation(nations[side]).name
	return ""


## What will be fought, with the places of the roster's tanks in `index` (room's tank -> roster's).
func roster(index: Dictionary) -> Roster:
	var r := Roster.new()
	for i in tanks.size():
		var men := {}
		for p in crew(i): men[Player.ROLES[p.seat]] = p.id
		if men.is_empty() and not bots and not (mode == Mode.TOGETHER and tanks[i].side == 1): continue
		index[i] = r.tanks.size()
		r.add(tanks[i].id, tanks[i].side).men = men
	return r


# ---- over the wire

func out(w: Wire) -> void:
	w.u8(mode)
	w.u8(phase)
	w.u8(int(bots))
	w.any(nations)
	w.u8(tanks.size())
	for t: Dictionary in tanks:
		w.u8(int(t.side) | int(t.lost) << 1 | int(t.out) << 2)
		w.any(t.id)
	w.u8(people.size())
	for p in people:
		w.u8(p.id)
		w.text(p.name)
		w.u8(int(p.ready) | int(p.here) << 1)
		w.u8(p.tank + 1)
		w.u8(p.seat + 1)


static func read(r: Wire) -> Room:
	var o := Room.new()
	o.mode = mini(r.r8(), 1) as Mode
	o.phase = mini(r.r8(), 2) as Phase
	o.bots = r.r8() != 0
	var n := r.rlist()
	if n.size() == 2 and n[0] is String and n[1] is String: o.nations = n
	o.tanks = []
	for i in mini(r.r8(), MOST * 2):
		var side := r.r8()
		o.tanks.append({"side": side & 1, "id": str(r.rany()), "lost": side & 2 != 0, "out": side & 4 != 0})
	for i in mini(r.r8(), Link.MOST):
		var p := Person.new()
		p.id = r.r8()
		p.name = Link.clean(r.rtext(60))
		var flags := r.r8()
		p.ready = flags & 1
		p.here = flags & 2
		p.tank = r.r8() - 1
		p.seat = r.r8() - 1
		o.people.append(p)
	return null if r.bad else o
