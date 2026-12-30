class_name Host extends Node
## The game in which the fight really goes on. It writes down everything the others have to know, tick by tick, and
## lets each of them move what he holds in his hands (FarMan). How the tanks stand goes out sixty times a second
## (Say.SNAP); what happens goes out once, in its order, in one letter a tick (Say.LOG) and again in the next snaps, so
## that a lost packet does not hold back a shot; what is broken or used up when it has changed (Say.PART).

const EVERY := 2             ## ticks from one snap to the next
const SAYS_AGAIN := 6        ## ticks a letter is repeated in the snaps
const SHORT := 260           ## bytes: longer ones go out by themselves once more, so many ticks later
const TWICE := 4
const BULLETS := 8           ## ticks a bullet is told of again
const STILL := 30            ## snaps without a change after which a tank is only told of now and then
const LOOK := 4              ## parts looked at every tick for something new
const PRIVATE := ["in_the_way", "loaded", "hot", "cool", "seized", "lost", "started", "broke", "fitted", "repaired", "fire_out", "fire_held", "tied", "bled", "dazed", "burnt", "shot", "killed", "down", "swap", "swap_done", "healed", "throttle", "shift"]

## What a letter is made of.
enum Ev { PART, FIRED, HIT, FILM, FATE, EVENT, SMOKE, BREECH, DID, SAID, FELL, CRUSH, COME, COMING, BITS, END, LINE, TASK, OFF, MARKS, WOUND }

class Seat_:                 ## somebody at another machine who is in this fight
	var id: int
	var man: FarMan
	var on := false          ## he has loaded it and is told everything
	var letter := 0          ## the number of the last one
	var again: Array = []    ## the short letters: [tick, bytes]
	var twice: Array = []    ## the long ones: [tick at which they go out once more, bytes]


var battle: Battle
var link: Link
var tick := 0
var on := false
var guests := {}             ## number -> Seat_
var name_of := {}            ## number -> what he is called
var _all: Array = []         ## what has happened this tick: [bytes, tank whose people only are to know, or null]
var _stir := {}              ## tanks something has happened to
var _sent := {}              ## tank -> what was last told of each part
var _pose := {}              ## tank -> [bytes, how many snaps it has been so]
var _lids := {}              ## tank -> [the lids as they stood, ticks since they moved]
var _fates := {}             ## rounds that struck something this tick: number -> round
var _down := {}              ## trees that lie: key -> [push, where it broke]
var _wounds := 0             ## how many of those of the houses have been told
var _flat: Array = []        ## [tank, how it stood, which way it went] wherever something went down under it
var _tracks := {}            ## tank -> where it has gone, every two metres
var _bullets: Array = []     ## [tick, number, bytes]
var _bullet := 0
var _marks := {}             ## tank -> Marks: what its people have drawn on their map
var _off := {}               ## tanks that are not on the field: not yet, or no more
var _task := ""              ## what the chapter of the campaign asks of our side
var _known := 0              ## tanks the others have been told of
var _coming: Array = []
var _awake := {}             ## tank -> its pieces still fly
var _turn := 0
var _told := {}              ## for the tests: what went out, in bytes, by kind


## Before the battle is set up: what a round did must be written down before Battle goes on with it.
func setup(b: Battle, l: Link) -> Host:
	battle = b
	link = l
	b.far = self
	process_mode = Node.PROCESS_MODE_ALWAYS
	b.shells.impact.connect(_on_impact)
	add_child(Beat.of(_before, -100))
	add_child(Beat.of(_after, 100))
	return self


## And after it.
func begin() -> void:
	battle.crushed.connect(func(t: Tank) -> void:
		var w := Wire.new()
		w.u8(Ev.CRUSH)
		w.u8(_no(t))
		w.frame(t.transform)
		w.s8(signf(t.speed), 1.0)
		_flat.append(w.b)
		_all.append([w.b, null]))
	for t: Tank in battle.tanks:
		_watch(t)
		if t.off: _off[t] = true
	battle.ended.connect(func(won: bool) -> void:
		var w := Wire.new()
		w.u8(Ev.END)
		w.u8(battle.own.team if won else 1 - battle.own.team)
		_all.append([w, null]))
	_marks[battle.own] = Marks.new().setup(battle.player.chart)
	_known = battle.tanks.size()
	_coming = battle.coming.duplicate()
	on = true


func _no(t: Tank) -> int:
	return battle.tanks.find(t)


func _watch(t: Tank) -> void:
	_sent[t] = []
	for i in TankCode.PARTS: _sent[t].append(PackedByteArray())
	_tracks[t] = [t.transform]
	t.fired.connect(_on_fired.bind(t))
	t.mg_fired.connect(_on_bullet)
	t.event.connect(_on_event.bind(t))
	t.smoke_laid.connect(func(p: Vector3, d: Vector3) -> void:
		var w := _say(Ev.SMOKE, t)
		w.v3(p)
		w.v3(d))
	t.breech_open.connect(func() -> void: _say(Ev.BREECH, t, t))
	if t.loader != null: t.loader.did.connect(func(what: String, at: Vector3) -> void:
		var w := _say(Ev.DID, t, t)
		w.any(what)
		w.v3(at))
	if battle.mates.has(t): _hear(battle.mates[t])


func _hear(m: Mates) -> void:
	m.said.connect(func(text: String, tone: String, keys: Array, weight: int) -> void:
		var w := _say(Ev.SAID, m.me, m.me)
		w.text(text)
		w.any(tone)
		w.any(keys)
		w.any(weight))


# ---- writing down

## One more thing that has happened, of that tank; `only`: whose people are to know. What it was goes into the wire that comes back.
func _say(what: Ev, t: Tank, only: Tank = null) -> Wire:
	var w := Wire.new()
	w.tanks = battle.tanks
	w.u8(what)
	w.u8(_no(t))
	_all.append([w, only])
	return w


func _on_fired(r: Dictionary, t: Tank) -> void:
	_stir[t] = true
	var w := _say(Ev.FIRED, t)
	w.u24((battle.shells.live[-1] as Dictionary).id)
	w.any(r.type)
	w.v3(r.pos)
	w.v3(r.dir)
	w.v3(r.bore)


func _on_bullet(b: Dictionary) -> void:
	var w := Wire.new()
	_bullet += 1
	w.u8(_no(b.shooter))
	w.u8(int(b.gun == "bow"))
	w.place(b.pos)
	w.s16(b.dir.x, 1.0)
	w.s16(b.dir.y, 1.0)
	w.s16(b.dir.z, 1.0)
	_bullets.append([tick, _bullet, w.b])


func _on_event(kind: String, data: Dictionary, t: Tank) -> void:
	_stir[t] = true
	var f := t.vitals.film
	var w := _say(Ev.EVENT, t, t if kind in PRIVATE else null)
	w.u8(int(not f.is_empty() and not f.has("after")))          # the round that did it is told of afterwards
	w.any(kind)
	w.any(data)
	if kind == "burst": _awake[t] = true
	if kind in ["killed", "down"] and t.hatches.of.has(data.role): t.hatches.out[data.role] = false      # Battle does it for its own only
	if kind == "swap_done" and battle.mates.has(t):
		for p: Variant in (battle.mates[t] as Mates).people:
			if p is FarMan and p.role() == data.from:
				p.take(Player.ROLES.find(data.to))
				_seat(p)


## Called before Battle's own.
func _on_impact(kind: String, info: Dictionary) -> void:
	if not on: return
	var s: Dictionary = info.shell
	var t: Tank = info.get("target")
	if t != null:
		_stir[t] = true
		var res: String = info.result.result
		if res != "none" and res != "dead":
			var w := _say(Ev.FILM, t)
			var film: Dictionary = t.vitals.film.duplicate()
			film.erase("stock")
			w.raw(_book(film))
	var w := _say(Ev.HIT, s.shooter)
	w.any(kind)
	w.u24(s.id)
	w.any(s.type)
	w.v3(s.pos)
	w.v3(s.vel)
	w.f32(s.life)
	w.f32(s.pen_mul)
	w.f32(s.travel)
	w.u8(s.bounces)
	w.many(s.path.size())
	var rest := info.duplicate()
	rest.erase("shell")
	w.any(rest)
	if kind != "tree" and kind != "blast": _fates[s.id] = s


func _book(d: Dictionary) -> PackedByteArray:
	var w := Wire.new()
	w.tanks = battle.tanks
	w.any(d)
	return Wire.press(w.b)


## A line for the people of one side (or, -1, for all). With words for the crew (keys) it is also called out.
func line(text: String, tone: String, keys: Array = [], weight := -1, team := -1) -> void:
	var w := Wire.new()
	w.u8(Ev.LINE)
	w.s8(team, 127.0)
	w.text(text)
	w.any(tone)
	w.any(keys)
	w.any(weight)
	_all.append([w, null])


## Lines on the map of that tank, for its people; `by` has them already.
func _mark(t: Tank, by: int, lines: PackedByteArray) -> void:
	var w := _say(Ev.MARKS, t, t)
	w.u8(by)
	w.b.append_array(lines)


func _map_of(t: Tank) -> Marks:
	if not _marks.has(t): _marks[t] = Marks.new()
	return _marks[t]


# ---- the seats

## What Player asks of whoever stands behind it (Guest has the same three).

## The name of the other person who sits there, or "".
func who(s: int) -> String:
	for p: Variant in (battle.mates[battle.own] as Mates).people:
		if p is FarMan and p.seat == s and not p.idle: return p.name
	return ""


func held(s: int) -> bool:
	var other := who(s)
	if other != "": battle.said.emit("Там сидит %s" % other, "plain")
	return other != ""


func sit(s: int) -> void:
	var v := battle.own.vitals
	if v.staffed(Player.ROLES[s]): battle.player.take(s as Player.Seat)
	else: v.move(Player.ROLES[battle.player.seat], Player.ROLES[s])


func another() -> void:
	var p := battle.player
	var s := _free(battle.own, p)
	if s < 0: p.look_through(_eyes(battle.own) as Player.Seat)
	else:
		p.take(s as Player.Seat)
		battle.said.emit("Теперь ты %s" % battle.man(Player.ROLES[s]), "plain")


## A living man whom no person plays, the commander first; -1: there is none.
func _free(t: Tank, but: Variant) -> int:
	for s in 5:
		if not t.vitals.staffed(Player.ROLES[s]): continue
		if not (battle.mates[t] as Mates).people.any(func(p: Variant) -> bool: return p != but and p.seat == s and not p.idle): return s
	return -1


## Through whose eyes one looks who has no place.
func _eyes(t: Tank) -> int:
	for s in 5: if t.vitals.staffed(Player.ROLES[s]): return s
	return 0


## Somebody sits down in a tank of this fight: `s` as he wishes, if it can be. Null: there is no place.
func admit(id: int, called: String, t: Tank, s: int) -> FarMan:
	if not t.alive(): return null
	var people: Array = battle.mates[t].people if battle.mates.has(t) else []
	var free_: Array = range(5).filter(func(k: int) -> bool: return t.vitals.staffed(Player.ROLES[k]) and not people.any(func(p: Variant) -> bool: return p.seat == k and not p.idle))
	if free_.is_empty(): return null
	if not s in free_: s = free_[0]
	var m := FarMan.new()
	m.id = id
	m.name = called
	m.tank = t
	m.seat = s
	var fresh := not battle.mates.has(t) or people.is_empty()
	people = people + [m]
	if battle.mates.has(t): battle.mates[t].people = people
	else:
		battle.crewed(t, people)
		_hear(battle.mates[t])
	m.mates = battle.mates[t]
	t.vitals.held[m.role()] = true
	t.vitals.patience = 8.0
	if fresh and t != battle.own and not t.hatches.out.has("commander"):
		# as Player has it: the commander stands in his cupola from the start
		t.hatches.open("commander", true)
		t.hatches.k.cupola_lid = 1.0
		t.hatches.climb("commander", 0.0, 0.0)
	var g := Seat_.new()
	g.id = id
	g.man = m
	guests[id] = g
	name_of[id] = called
	return m


## He is gone: his men take over in the same moment.
func drop(id: int) -> void:
	if not guests.has(id): return
	var g: Seat_ = guests[id]
	guests.erase(id)
	var m: Mates = g.man.mates
	g.man.leave()
	m.people = m.people.filter(func(p: Variant) -> bool: return p != g.man)
	if m.people.is_empty() and g.man.tank != battle.own: battle.crewed(g.man.tank, [])


func _seat(m: FarMan) -> void:
	var w := Wire.new()
	w.u32(tick)
	w.u8(m.seat)
	w.u8(int(m.idle))
	link.send(m.id, Link.Say.SEAT, w)
	seated.emit()


signal seated


# ---- what the guests want

func hear(id: int, what: int, r: Wire) -> void:
	if not guests.has(id) or not on: return
	var m: FarMan = guests[id].man
	if what == Link.Say.WORK: m.hear(r)
	elif what == Link.Say.HAND and m.may(): _hand(m, r)


enum Act { SIT, ANOTHER, SHOW, FIRE, SHELL, EXTINGUISH, AID, SMOKE, HANDS, MARKS }


func _hand(m: FarMan, r: Wire) -> void:
	var t := m.tank
	var act := r.r8()
	if r.bad or not t.alive(): return
	var v := t.vitals
	match act:
		Act.SIT:
			var s := r.r8()
			if r.bad or s > 4 or s == m.seat and not m.idle or v.moving(m.role()) >= 0.0 and not m.idle: return
			if m.mates.people.any(func(p: Variant) -> bool: return p != m and p.seat == s and not p.idle): _seat(m)
			elif v.staffed(Player.ROLES[s]):
				m.take(s)
				_seat(m)
			elif m.able():
				m.lid_shut()
				v.move(m.role(), Player.ROLES[s])
			return
		Act.ANOTHER:
			if m.able(): return
			var s := _free(t, m)
			if s < 0: m.look_through(_eyes(t))
			else: m.take(s)
			_seat(m)
			return
		Act.MARKS:           # he may have fallen since he drew them
			var from := r.at
			if not m.idle and m.seat in [Player.Seat.COMMANDER, Player.Seat.GUNNER] and _map_of(t).take(r): _mark(t, m.id, r.b.slice(from, r.at))
			return
	if not m.able() and (m.idle or not act in [Act.EXTINGUISH, Act.AID, Act.SMOKE]): return      # those three from anywhere, on his way to another seat too
	var o := t.orders
	match act:
		Act.SHOW:
			var p := r.rv3()
			if r.bad or m.seat != Player.Seat.COMMANDER or p.distance_to(t.position) > 5000.0: return
			m.shown = p
			m.mates.show_place(p)
		Act.FIRE: if m.seat == Player.Seat.COMMANDER: m.mates.order_fire()
		Act.SHELL:
			var k := str(r.rany())
			if not r.bad and t.spec.shells.has(k): o.shell = k
		Act.EXTINGUISH: o.extinguish = true
		Act.AID: o.first_aid = true
		Act.SMOKE: o.smoke = true
		Act.HANDS: if m.seat == Player.Seat.LOADER: _handles(m, str(r.rany()), str(r.rany()), r.r8())


## The hands of a loader at another machine: asked for again here, since he looks at what was a moment ago.
func _handles(m: FarMan, what: String, bin: String, cell: int) -> void:
	var l := m.tank.loader
	if l == null or not l.by_hand: return
	var h := Hands.of(m.tank)
	h.what = what
	h.bin = bin
	h.cell = TankCode.cell_of(l, cell) if cell != TankCode.PASS else null
	match what:
		"open", "shut":
			if not l.racks.bins.has(bin): return
			if l is LoaderT34:
				if not StowageT34.BOX.has(bin) or what == "open" and not (l as LoaderT34).near_box(bin): return
			elif bin != "floor" and not Stowage.COVER.has(bin) and not Stowage.LID.has(bin): return        # it has nothing to open
		"take", "back":
			if h.cell == null or h.cell.bin == "k" or (h.cell.kind == "") != (what == "back") or l.racks.bins[h.cell.bin].k < 0.6: return      # "k" lies by the driver: he is asked for those
			if h.cell.bin == "floor" and l.racks.bins.has("floor") and not l is LoaderT34 and not Stowage.under(Stowage.grip(h.cell), m.tank.turret_yaw): return
			if l is LoaderT34 and not (l as LoaderT34).near(h.cell): return
		"load", "ask": pass
		_: return
	h.does()


# ---- every tick

func _before(_dt: float) -> void:
	link.poll()
	if on: tick += 1


func _after(_dt: float) -> void:
	if not on: return
	if tick % Marks.EVERY == 0:
		var lines := _map_of(battle.own).step()
		if lines != null: _mark(battle.own, Link.HOST, lines.b)
	_news()
	_looks()
	_letter()
	for g: Seat_ in guests.values():
		while not g.twice.is_empty() and g.twice[0][0] <= tick: _send(g.id, Link.Say.LOG, g.twice.pop_front()[1], Link.Way.NEWS)
	if tick % EVERY == 0: _snap()
	link.flush()


## What nobody calls out.
func _news() -> void:
	for f: Dictionary in battle.world.scenery.felled:
		if _down.has(f.key) and _down[f.key][1] == f.high: continue
		_down[f.key] = [f.push, f.high]
		var w := Wire.new()
		w.u8(Ev.FELL)
		w.u32(f.key)
		w.u32(f.key >> 32)
		w.v3(f.push)
		w.f32(f.high)
		_all.append([w, null])
	var wounds := battle.world.scenery.wounds
	while _wounds < wounds.size():
		var w := Wire.new()
		w.u8(Ev.WOUND)
		w.any(wounds[_wounds])
		_all.append([w, null])
		_wounds += 1
	for id: int in _fates:
		var w := Wire.new()
		w.u8(Ev.FATE)
		w.u24(id)
		w.u8(int(battle.shells.live.has(_fates[id])))
		_round(w, _fates[id])
		_all.append([w, null])
	_fates.clear()
	while _known < battle.tanks.size():
		var t := battle.tanks[_known]
		_known += 1
		_watch(t)
		_stir[t] = true
		var w := Wire.new()
		w.u8(Ev.COME)
		_entry(w, t)
		_all.push_front([w, null])
	for t: Tank in battle.tanks:
		if t.off == _off.has(t): continue
		if t.off: _off[t] = true
		else: _off.erase(t)
		_say(Ev.OFF, t).u8(int(t.off))
		_all.push_front(_all.pop_back())
	if battle.chapter != null and battle.chapter.task != _task:
		_task = battle.chapter.task
		var w := Wire.new()
		w.u8(Ev.TASK)
		w.text(_task)
		_all.append([w, null])
	if _coming != Array(battle.coming):
		_coming = Array(battle.coming)
		var w := Wire.new()
		w.u8(Ev.COMING)
		w.u8(_coming[0])
		w.u8(_coming[1])
		_all.push_front([w, null])
	for t: Tank in battle.tanks:
		if (_tracks[t][-1] as Transform3D).origin.distance_squared_to(t.position) > 4.0: _tracks[t].append(t.transform)
	for t: Tank in _awake.keys():
		if battle.pyre(t).pieces().all(func(p: Thrown) -> bool: return p.sleeping):
			_awake.erase(t)
			_pieces(_say(Ev.BITS, t), t)


static func _round(w: Wire, s: Dictionary) -> void:
	w.v3(s.pos)
	w.v3(s.vel)
	w.f32(s.pen_mul)
	w.f32(s.travel)
	w.f32(s.life)
	w.u8(s.bounces)


func _entry(w: Wire, t: Tank) -> void:
	w.any(t.id)
	w.u8(t.team)
	w.v3(t.position)
	w.f32(t.heading())


static func skip(r: Wire) -> void:
	r.rany()
	r.r8()
	r.rv3()
	r.rf32()


func _pieces(w: Wire, t: Tank) -> void:
	var list := battle.pyre(t).pieces()
	w.u8(list.size())
	for p: Thrown in list:
		w.place(p.position)
		w.quat(p.quaternion)


## Has any of them changed since they were last told of? A few every tick, those of a tank something happened to at once.
func _looks() -> void:
	var fresh: Array = []
	for t: Tank in _stir:
		for i in TankCode.PARTS:
			var w := _changed(t, i)
			if w != null: fresh.append([w, t if i >= TankCode.FEW else null])
	_stir.clear()
	var at := 0                                 # after the tanks that have come, before what happened to them
	while at < _all.size() and _bytes(_all[at][0])[0] in [Ev.COME, Ev.COMING, Ev.OFF]: at += 1
	for k in fresh.size(): _all.insert(at + k, fresh[k])
	var many := battle.tanks.size() * TankCode.PARTS
	for k in mini(LOOK, many):
		_turn = (_turn + 1) % many
		var t := battle.tanks[_turn / TankCode.PARTS]
		var i := _turn % TankCode.PARTS
		if i >= TankCode.FEW and not guests.values().any(func(g: Seat_) -> bool: return g.man.tank == t): continue
		var w := _changed(t, i)
		if w == null: continue
		var out := Wire.new()
		out.u32(tick)
		out.b.append_array(w.b.slice(1))
		for g: Seat_ in guests.values(): if g.on and (i < TankCode.FEW or g.man.tank == t): _send(g.id, Link.Say.PART, out, Link.Way.STATE)


static func _bytes(o: Variant) -> PackedByteArray:
	return o.b if o is Wire else o


func _changed(t: Tank, i: int) -> Wire:
	var b := TankCode.part_of(t, i)
	if b == _sent[t][i]: return null
	_sent[t][i] = b
	var w := Wire.new()
	w.u8(Ev.PART)
	w.u8(_no(t))
	w.u8(i)
	w.raw(b)
	return w


## All that has happened in this tick, in one piece.
func _letter() -> void:
	if _all.is_empty(): return
	var list := _all
	_all = []
	for g: Seat_ in guests.values():
		if not g.on: continue
		var body := Wire.new()
		var n := 0
		for q: Array in list:
			if q[1] != null and q[1] != g.man.tank: continue
			body.raw(_bytes(q[0]))
			n += 1
		if n == 0: continue
		g.letter += 1
		var w := Wire.new()
		w.u32(tick)
		w.u32(g.letter)
		w.many(n)
		w.b.append_array(body.b)
		_send(g.id, Link.Say.LOG, w)
		if w.b.size() <= SHORT: g.again.append([tick, w.b])
		else: g.twice.append([tick + TWICE, w])


func _snap() -> void:
	var w := Wire.new()
	w.u32(tick)
	w.u8(battle.tanks.size())
	for t: Tank in battle.tanks: _stands(w, t)
	_bullets = _bullets.filter(func(q: Array) -> bool: return tick - int(q[0]) < BULLETS)
	w.u8(_bullets.size())
	for q: Array in _bullets:
		w.u8(tick - int(q[0]))
		w.u24(q[1])
		w.b.append_array(q[2])
	var fly: Array = _awake.keys() if tick % (EVERY * 2) == 0 else []
	w.u8(fly.size())
	for t: Tank in fly:
		w.u8(_no(t))
		_pieces(w, t)
	var inner := {}
	for g: Seat_ in guests.values():
		if not g.on: continue
		var t := g.man.tank
		if not inner.has(t):
			var x := Wire.new()
			TankCode.inner_out(x, TankCode.inner_of(t))
			inner[t] = x.b
		var out := Wire.new(w.b.duplicate())
		out.u32(g.man.last)
		out.raw(inner[t])
		g.again = g.again.filter(func(q: Array) -> bool: return tick - int(q[0]) <= SAYS_AGAIN)
		for q: Array in g.again: if out.b.size() + (q[1] as PackedByteArray).size() < Link.FIT: out.raw(q[1])
		_send(g.id, Link.Say.SNAP, out, Link.Way.NEWS)


func _send(id: int, what: Link.Say, w: Wire, way := Link.Way.ORDER) -> void:
	_told[what] = int(_told.get(what, 0)) + w.b.size()
	link.send(id, what, w, way)


func _stands(w: Wire, t: Tank) -> void:
	var now: Array = t.hatches.k.values()
	if not _lids.has(t): _lids[t] = [now, 0]
	_lids[t][1] = 0 if _lids[t][0] != now else int(_lids[t][1]) + 1
	_lids[t][0] = now
	var x := Wire.new()
	TankCode.pose_out(x, TankCode.pose_of(t, int(_lids[t][1]) < 12))
	if not _pose.has(t): _pose[t] = [x.b, 0]
	_pose[t][1] = int(_pose[t][1]) + 1 if _pose[t][0] == x.b else 0
	_pose[t][0] = x.b
	var n: int = _pose[t][1]
	if n > STILL and n % 20 != 0: w.u8(0)
	else: w.raw(x.b)


# ---- somebody comes in

## Who fights, as he has to build it: every tank as it stands now, and which of them and which seat are his.
func plan(m: FarMan) -> Wire:
	var w := Wire.new()
	w.u8(battle.tanks.size())
	for t: Tank in battle.tanks: _entry(w, t)
	w.u8(_no(m.tank))
	w.u8(m.seat)
	w.u8(battle.coming[0])
	w.u8(battle.coming[1])
	return w


## Everything as it is at this moment. From now on he gets what happens.
func full(id: int) -> void:
	var g: Seat_ = guests[id]
	var w := Wire.new()
	w.tanks = battle.tanks
	w.u32(tick)
	w.f32(battle.clock)
	w.u32(g.letter)
	w.u8(g.man.seat)
	w.u8(int(g.man.idle))
	w.u8(battle.tanks.size())
	for t: Tank in battle.tanks:
		_entry(w, t)                            # some may have come since he was told whom to build
		w.u8(int(t.off))
		var x := Wire.new()
		TankCode.pose_out(x, TankCode.pose_of(t, true))
		w.raw(x.b)
		for i in TankCode.PARTS: w.raw(TankCode.part_of(t, i))
		w.many(t.marks.size())
		for m: Dictionary in t.marks:
			w.u8(int(m.turret))
			w.v3(m.p)
			w.v3(m.n)
			w.v3(m.lie)
			w.any(m.kind)
			w.f32(m.caliber)
			w.f32(m.bite)
		w.any(t.vitals.film.has("after"))
		if t.vitals.film.has("after"):
			var film: Dictionary = t.vitals.film.duplicate()
			film.erase("stock")
			w.any(film)
		w.u8(t.burn.burst)
		if t.burn.burst > 0: _pieces(w, t)
		var way: Array = _tracks.get(t, [])
		w.many(way.size())
		for at: Transform3D in way:
			w.s16(at.origin.x, 2048.0)
			w.s16(at.origin.z, 2048.0)
			w.s8(wrapf(atan2(at.basis.z.x, at.basis.z.z), -PI, PI), PI)
	w.many(_down.size())
	for key: int in _down:
		w.u32(key)
		w.u32(key >> 32)
		w.s8(_down[key][0].x, 1.0)
		w.s8(_down[key][0].z, 1.0)
		w.f32(_down[key][1])
	w.any(battle.world.scenery.wounds.slice(0, _wounds))
	w.many(_flat.size())
	for b: PackedByteArray in _flat: w.b.append_array(b)
	w.any(battle._smokes)
	w.any(battle._pots)
	w.raw(_map_of(g.man.tank).whole().b)
	w.many(battle.shells.live.size())
	for s: Dictionary in battle.shells.live:
		w.u24(s.id)
		w.u8(_no(s.shooter))
		w.any(s.type)
		_round(w, s)
	w.u8(battle.coming[0])
	w.u8(battle.coming[1])
	w.text(_task)
	w.u8(int(battle.over))
	w.u8(int(battle.won) ^ int(battle.own.team != 0))     # 1: side 0 has won
	link.send_raw(id, Link.letter(Link.Say.FULL, _whole(w)))
	g.on = true


func _whole(w: Wire) -> Wire:
	return Wire.new(Wire.press(w.b))
