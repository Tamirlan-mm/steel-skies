class_name Chapter extends RefCounted
## One chapter of the campaign: a real place on a real day, for either side. The file says who stood
## where, what each side had been told, and what comes when (data/chapters). It makes the Roster, and
## during the fight it sends the messages, brings up those who come later and says when it is over.
## A place in a message stands as {x,z}, metres of the game, and is said as a square of the map.

const DIR := "res://data/chapters/"
const ALL := ["malinava"]

signal tasked(text: String)     ## what there is to do has changed

var data: Dictionary
var side := "de"                ## whose: "de" or "ru"
var battle: Battle
var task := ""
var end := ""                   ## which of the ends it came to: a key of `ends`; "" while it goes on
var men := {}                   ## name of a unit -> its Roster.Entry
var time := 0.0
var _left: Array = []           ## what has not happened yet
var _done := {}                 ## name of a thing that has happened -> when
var _told := {}                 ## name of a unit -> the last order it was given in this fight


static func read(name_: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(DIR + name_ + ".json"))


func setup(name_: String, whose: String) -> Chapter:
	data = read(name_)
	side = whose
	return self


func mine() -> Dictionary:
	return data.sides[side]


func roster(world: World) -> Roster:
	var r := Roster.new()
	var taken: Array[Vector2] = []
	for k: String in data.units:
		var u: Dictionary = data.units[k]
		# whom the day finds otherwise when it is seen from this side: which place he faces, and what he has been told
		var other: Dictionary = mine().get("start", {}).get(k, {})
		var at := _clear(world, Vector2(u.at[0], u.at[1]), taken)
		var e := r.add(u.tank, 0 if u.side == side else 1, at, atan2(float(other.toward[0]) - at.x, float(other.toward[1]) - at.y) if other.has("toward") else deg_to_rad(float(u.face)))
		taken.append(e.at)
		e.name = u.name
		e.trade = u.get("trade", "")
		e.later = u.get("later", false)
		e.hint = order(other.get("does", u.get("does", {})))
		men[k] = e
	var me: Roster.Entry = men[mine().me]
	r.mine = r.tanks.find(me)
	me.men = {"commander": "me"}
	me.hint = {}
	return r


## The nearest place where a tank can stand: no wall, no trunk and nobody else.
static func _clear(world: World, near: Vector2, taken: Array[Vector2]) -> Vector2:
	for i in 160:
		var p := near + Vector2(cos(i * 2.4), sin(i * 2.4)) * sqrt(float(i)) * 2.2
		if not world.inside(p.x, p.y, 50.0) or taken.any(func(o: Vector2) -> bool: return o.distance_to(p) < 9.0): continue
		var a := Vector3(p.x, world.ground.height(p.x, p.y) + 1.0, p.y)
		# a line that begins within a house meets none of its walls: that is asked first, or he is set down in it and thrown out through the roof
		if world.scenery.holds(a, 4.2): continue
		var free := true
		for k in 8:
			var b := a + Vector3(cos(k * PI / 4.0), 0, sin(k * PI / 4.0)) * 5.5
			if not world.scenery.wall_hit(a, b).is_empty() or not world.scenery.tree_hit(a, b).is_empty(): free = false
		if free: return p
	return near


## From the file to what Bot.told wants.
static func order(d: Dictionary) -> Dictionary:
	var h := d.duplicate()
	if d.has("to"): h.to = (d.to as Array).map(func(q: Array) -> Vector2: return Vector2(q[0], q[1]))
	if d.has("look"): h.look = Vector2(d.look[0], d.look[1])
	return h


func begin(b: Battle) -> void:
	battle = b
	b.chapter = self
	_left = (data.course as Array).filter(func(s: Dictionary) -> bool: return not s.has("side") or s.side == side)


## What it came to. If nobody called the end, all of one side are gone.
func result() -> Dictionary:
	if end == "": end = "won" if battle.won else "lost" if not battle.own.vitals.alive else "alone"
	return mine().ends[end]


func tank(k: String) -> Tank:
	return battle.own if k == "me" else battle.made[men[k]]


func step(dt: float) -> void:
	time += dt
	for s: Dictionary in _left.duplicate():
		if battle.over: return
		if s.has("unless") and _done.has(s.unless):      # too late for that: the fight has moved on
			_left.erase(s)
			continue
		# he sits in the tank that is to leave: for him that is an end of its own
		if s.has("leave") and (s.leave as Array).any(func(k: String) -> bool: return tank(k) == battle.own): continue
		if not s.has("when") or _is(s.when): _do(s)


## What the crew of a tank goes on with that a person has left: the last it was told, or what it had to do from the
## beginning, from the place where it stands now. What they have seen meanwhile they know: `look` and `late` are of no more use.
func goes_on(t: Tank) -> Dictionary:
	for k: String in men:
		if battle.made[men[k]] != t: continue
		var h := order(_told.get(k, data.units[k].get("does", {})))
		h.erase("look")
		h.erase("late")
		if h.has("to"): h.to = _ahead(h.to, Vector2(t.position.x, t.position.z))
		return h
	return {}


## What is left of a way for somebody who stands there: nobody goes back to where it began.
static func _ahead(way: Array, at: Vector2) -> Array:
	var best := way.size() - 1
	var least := INF
	for i in way.size() - 1:
		var far := at.distance_to(Geometry2D.get_closest_point_to_segment(at, way[i], way[i + 1]))
		if far < least:
			least = far
			best = i + 1 if at.distance_to(way[i]) < 12.0 or (at - (way[i] as Vector2)).dot(way[i + 1] - way[i]) > 0.0 else i
	return way.slice(best)


## All that is asked of it holds. "any" is a list of which one is enough.
func _is(w: Dictionary) -> bool:
	for k: String in w:
		match k:
			"t": if time < float(w.t): return false
			"after": if not _done.has(w.after[0]) or time - float(_done[w.after[0]]) < float(w.after[1]): return false
			"near":                           # [who, x, z, metres]
				var t := tank(w.near[0])
				if t.off or not t.vitals.alive or Vector2(t.position.x - float(w.near[1]), t.position.z - float(w.near[2])).length() > float(w.near[3]): return false
			"beyond":                         # [who, "x" or "z", from, 1 or -1]: he has crossed a line
				var t := tank(w.beyond[0])
				if t.off or not t.vitals.alive or (t.position[w.beyond[1]] - float(w.beyond[2])) * float(w.beyond[3]) < 0.0: return false
			"lost":                           # [how many, of whom]: names or a side
				var n := 0
				for q: String in men: if (q in w.lost[1] if w.lost[1] is Array else data.units[q].side == w.lost[1]) and not (battle.made[men[q]] as Tank).vitals.alive: n += 1
				if n < int(w.lost[0]): return false
			"seen":                           # our people have picked him out
				if not battle.seen(tank(w.seen)): return false
			"gone": if not tank(w.gone) in battle.gone: return false
			"any": if not (w.any as Array).any(func(q: Dictionary) -> bool: return _is(q)): return false
	return true


## "by": whose voice it is. The dead say nothing, what there is to do stays. He whose tank the player has taken sits
## in the one the player came from.
func _speaks(t: Tank) -> bool:
	if battle.change != null: t = battle.change.seat_of(t)
	return t != null and t.vitals.alive and not t.off


func _do(s: Dictionary) -> void:
	_left.erase(s)
	if s.has("name"): _done[s.name] = time
	for k: String in s.get("bring", []): battle.bring(men[k])
	for k: String in s.get("order", {}):
		_told[k] = s.order[k]
		for b: Bot in battle.bots: if b.me == tank(k) and b.me.alive(): b.told(order(s.order[k]))
	for k: String in s.get("leave", []): battle.leave(tank(k))
	if s.has("say") and (not s.has("by") or _speaks(tank(s.by))) and (not s.has("silent") or not _speaks(tank(s.silent)) and (battle.change == null or not tank(s.silent) in battle.change.had)): for line: Variant in s.say if s.say is Array else [s.say]: battle.word(Chart.named(line, side), s.get("tone", "plain"))
	if s.has("task"):
		task = s.task
		tasked.emit(task)
	if s.has("end"):
		end = s.end
		battle.finish(mine().ends[end].get("won", false))
