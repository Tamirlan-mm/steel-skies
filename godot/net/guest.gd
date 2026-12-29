class_name Guest extends Node
## The game of one who fights in another's: it decides nothing. What the host tells is shown a little later than it
## comes, so that what is late or lost on the way is not missed (`view`); what this player's own hands do goes to the host.

const RATE := 2              ## ticks between two words about his hands
const SPARE := 3.0           ## ticks more than nearly every packet needs
const MANY := 40             ## tanks: no fight has more
const LEAP := 600            ## ticks caught up with at once: no round flies longer
const KEEP := 1.0            ## s the player's own choice of a round stands against older news

class Snap:
	var tick: int
	var poses: Array         ## TankCode.Pose of every tank; null: as in the one before
	var inner: TankCode.Inner


signal seated
signal over_there(why: String)     ## it cannot go on
signal tasked(text: String)        ## what the campaign asks of him now

var battle: Battle
var link: Link
var on := false
var view := 0.0              ## the host's tick that is being shown
var newest := 0
var names: Callable          ## (seat) -> the other person there, "": nobody
var tight := 0.0             ## ticks between the host and what is seen here
var _now := 0                ## this game's own ticks
var _snaps: Array[Snap] = []
var _late: PackedFloat32Array = []     ## how much later than the first ones each of the last snaps came, ticks
var _late_at := 0
var _lag := 0.0
var _bare := {}              ## tank -> the last bytes of its pose, for those that are not told of
var _letters := {}           ## number -> [tick, Wire]
var _next := 1
var _parts: Array = []       ## [tick, tank, part, bytes]
var _part_at := {}           ## [tank, part] -> tick of the news
var _bullets := {}           ## number -> [tick, Wire]
var _bullet := 0
var _pieces := {}            ## tank -> [[tick, poses], ...]
var _word := 0
var _trigger := 0
var _was_fire := false
var _was := ""               ## what his buttons were in the last word
var _shell := ""             ## the round he has just called for
var _shell_t := 0.0
var _asked := 0.0            ## s since he asked for a seat
var _seen_word := 0
var _marks: Marks            ## what is drawn on the map of this tank
var _held: Array = []        ## what came before the battle stood: [what, Wire]
var _lost := 0
var _count := 0
var stats := {"snaps": 0, "lost": 0, "late": 0, "held": 0, "bytes": 0}


func setup(b: Battle, l: Link) -> Guest:
	battle = b
	link = l
	b.far = self
	b.mirror = true
	b.shells.ghost = true
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(Beat.of(_before, -100))
	add_child(Beat.of(_after, 100))
	return self


## Once the battle has been built out of the host's plan.
func begin() -> void:
	for t: Tank in battle.tanks: _still(t)
	var m := FarMates.new(battle.crew, battle, self)
	m.people = [battle.player]
	battle.mates[battle.own] = m
	if battle.player.hands != null: battle.player.hands.far = _handle
	_marks = Marks.new().setup(battle.player.chart)


## Nothing pushes it any more: it stands where it is said to stand.
func _still(t: Tank) -> void:
	t.freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
	t.freeze = true


## The host's plan, as a Roster to build it with.
static func plan(r: Wire) -> Roster:
	var out := Roster.new()
	for i in r.r8():
		var id := str(r.rany())
		var team := r.r8()
		var p := r.rv3()
		var face := r.rf32()
		if i >= MANY or not p.is_finite() or not is_finite(face) or not id in ["tiger", "t34"]: r.bad = true
		if r.bad: return null
		out.add(id, mini(team, 1), Vector2(p.x, p.z), face)
	out.mine = r.r8()
	out.seat = mini(r.r8(), 4)
	out.coming = [r.r8(), r.r8()]
	if r.bad or out.mine >= out.tanks.size(): return null
	out.tanks[out.mine].men = {"commander": "me"}
	return out


# ---- what Player asks of whoever stands behind it

func who(s: int) -> String:
	return names.call(s) if names.is_valid() else ""


func held(s: int) -> bool:
	var other := who(s)
	if other != "": battle.said.emit("Там сидит %s" % other, "plain")
	return other != ""


func sit(s: int) -> void:
	var w := act(Host.Act.SIT)
	w.u8(s)
	send(w)


func another() -> void:
	send(act(Host.Act.ANOTHER))


func act(what: int) -> Wire:
	var w := Wire.new()
	w.u8(what)
	return w


func send(w: Wire) -> void:
	link.send(Link.HOST, Link.Say.HAND, w)


func _handle(what: String, bin: String, cell: Stowage.Cell) -> void:
	var w := act(Host.Act.HANDS)
	w.any(what)
	w.any(bin)
	w.u8(TankCode.cell_no(battle.own.loader, cell))
	send(w)


# ---- what comes

func hear(what: int, r: Wire) -> void:
	r.tanks = battle.tanks
	match what:
		Link.Say.FULL:
			_full(r)
			for q: Array in _held: hear(q[0], q[1])
			_held.clear()
		Link.Say.SNAP: if on: _snap(r)
		Link.Say.LOG:
			if on: _letter(r)
		Link.Say.PART:
			if not on:
				_held.append([what, r])
				return
			var tick := r.r32()
			var t := r.r8()
			var i := r.r8()
			var b := r.rraw()
			if not r.bad: _parts.append([tick, t, i, b])
		Link.Say.SEAT:
			if not on: return
			var _tick := r.r32()
			var s := r.r8()
			var idle := r.r8() != 0
			if r.bad or s > 4: return
			_sits(s, idle)


func _sits(s: int, idle: bool) -> void:
	var p := battle.player
	if idle: p.look_through(s as Player.Seat)
	else:
		var other := p.idle or not battle.own.vitals.staffed(Player.ROLES[p.seat])
		p.take(s as Player.Seat)
		p._veil = minf(p._veil, 1.0)
		if other: battle.said.emit("Теперь ты %s" % battle.man(Player.ROLES[s]), "plain")
	seated.emit()


func _letter(r: Wire) -> void:
	var tick := r.r32()
	var n := r.r32()
	if r.bad or n < _next or _letters.has(n): return
	_letters[n] = [tick, r]


func _snap(r: Wire) -> void:
	var s := Snap.new()
	s.tick = r.r32()
	if s.tick <= view - 4.0 or _snaps.any(func(o: Snap) -> bool: return o.tick == s.tick): return
	stats.snaps += 1
	stats.bytes += r.b.size()
	var many := r.r8()
	for i in many:
		var b := r.rraw()
		s.poses.append(TankCode.pose_in(Wire.new(b)) if not b.is_empty() else null)
	for i in r.r8():
		var at := s.tick - r.r8()
		var n := r.r24()
		var w := Wire.new(r.b.slice(r.at, r.at + 17))
		r.at += 17
		if n > _bullet and not _bullets.has(n): _bullets[n] = [at, w]
	for i in r.r8():
		var t := r.r8()
		var list: Array = []
		for k in r.r8():
			var p := r.rplace()
			list.append(Transform3D(Basis(r.rquat()), p))
		if t < battle.tanks.size():
			if not _pieces.has(t): _pieces[t] = []
			_pieces[t].append([s.tick, list])
	_seen_word = maxi(_seen_word, r.r32())
	s.inner = TankCode.inner_in(Wire.new(r.rraw()))
	while r.left() > 0 and not r.bad: _letter(Wire.new(r.rraw()))
	if r.bad: return
	_put(s)
	if s.tick > newest:
		if newest > 0: _lost += (s.tick - newest) / Host.EVERY - 1
		newest = s.tick
	_count += 1
	_hears(float(_now - s.tick))


func _put(s: Snap) -> void:
	var i := _snaps.size()
	while i > 0 and _snaps[i - 1].tick > s.tick: i -= 1
	_snaps.insert(i, s)
	# whoever is not told of stands as he stood
	for k in range(maxi(i, 1), _snaps.size()):
		for t in _snaps[k].poses.size():
			if _snaps[k].poses[t] == null and t < _snaps[k - 1].poses.size(): _snaps[k].poses[t] = _snaps[k - 1].poses[t]


# ---- the clock

## A packet has come so many ticks after it was sent, by two clocks that have nothing in common but their pace.
func _hears(late: float) -> void:
	if _late.size() < 150: _late.append(late)
	else:
		_late[_late_at] = late
		_late_at = (_late_at + 1) % _late.size()


func _clock() -> void:
	_now += 1
	if _late.is_empty(): return
	if _now % 12 == 0 or _late.size() < 10:
		var q := _late.duplicate()
		q.sort()
		# where nothing gets lost the slowest few may hold the picture for a moment; where something does, one more snap is waited for
		_lag = q[mini(q.size() - 1, int(q.size() * 0.97))] + SPARE + (Host.EVERY if _lost * 200 > _count else 0)
		if _count > 600:
			_count /= 2
			_lost /= 2
	var err := _now - _lag - view
	if absf(err) > 60.0: view = _now - _lag
	else: view += 1.0 if absf(err) < 0.4 else clampf(1.0 + err / 40.0, 0.6, 1.4)
	if view > newest:
		view = newest
		stats.held += 1
	tight = lerpf(tight, newest - view, 0.02)


func _before(_dt: float) -> void:
	link.poll()
	if not on or battle == null: return
	var from := floori(view)
	_clock()
	_show()
	_news(from, floori(view))
	_flies()


# ---- what is seen

func _show() -> void:
	while _snaps.size() > 2 and _snaps[1].tick <= view: _snaps.pop_front()
	if _snaps.is_empty(): return
	var a := _snaps[0]
	var b := _snaps[mini(1, _snaps.size() - 1)]
	if b.tick < view: a = b
	var k := clampf((view - a.tick) / maxf(1.0, b.tick - a.tick), 0.0, 1.0) if a != b else 1.0
	for i in mini(battle.tanks.size(), mini(a.poses.size(), b.poses.size())):
		if a.poses[i] != null and b.poses[i] != null: TankCode.pose_on(battle.tanks[i], a.poses[i], b.poses[i], k)
	var p := battle.player
	TankCode.inner_on(battle.own, a.inner, b.inner, k, -1 if p.idle else p.seat, not p.idle and p.seat == Player.Seat.DRIVER)
	for i in range(_parts.size() - 1, -1, -1):
		var q: Array = _parts[i]
		if q[0] > view: continue
		_parts.remove_at(i)
		_part(q[0], q[1], q[2], q[3])
	if battle.own.loader != null: battle.own.loader.racks.step(1.0 / Engine.physics_ticks_per_second)
	_shell_t = maxf(0.0, _shell_t - 1.0 / Engine.physics_ticks_per_second)


func _part(tick: int, t: int, i: int, b: PackedByteArray) -> void:
	if t >= battle.tanks.size() or tick < int(_part_at.get(t * 16 + i, -1)): return
	_part_at[t * 16 + i] = tick
	var tank := battle.tanks[t]
	var own := tank == battle.own
	var mine: String = Player.ROLES[battle.player.seat] if own and not battle.player.idle and battle.player.dead < 0.0 else ""
	TankCode.part_on(tank, i, b, mine)
	if own and i == TankCode.Part.GUN and _shell_t > 0.0: tank.orders.shell = _shell


## The rounds fly on, and what has happened by now is told: tick by tick, as it went.
func _news(from: int, to: int) -> void:
	battle.shells.listener = battle.eye()
	for tick in range(maxi(from, to - LEAP) + 1, to + 1):
		battle.shells.step(1.0 / Engine.physics_ticks_per_second)
		_tell(tick)
	if to == from: _tell(to)            # what comes too late is told at once
	for n: int in _bullets.keys():
		if _bullets[n][0] > to: continue
		var r: Wire = _bullets[n][1]
		_bullets.erase(n)
		_bullet = maxi(_bullet, n)
		var t := r.r8()
		var gun := "bow" if r.r8() else "coax"
		var p := r.rplace()
		var d := Vector3(r.rs16(1.0), 0, 0)
		d.y = r.rs16(1.0)
		d.z = r.rs16(1.0)
		if r.bad or t >= battle.tanks.size(): continue
		var tank := battle.tanks[t]
		var m: Dictionary = tank.spec.mgMounts.get("hull" if gun == "bow" else "coax", {})
		if m.is_empty(): continue
		tank.mg_fired.emit({"pos": p, "dir": d.normalized(), "speed": float(Spec.mg(m.type).speed), "shooter": tank, "gun": gun})


func _tell(tick: int) -> void:
	while _letters.has(_next) and _letters[_next][0] <= tick:
		var q: Array = _letters[_next]
		_letters.erase(_next)
		_next += 1
		var r: Wire = q[1]
		if tick - int(q[0]) > 2: stats.late += 1
		for i in r.rmany():
			var one := Wire.new(r.rraw())
			one.tanks = battle.tanks
			if r.bad: return
			_one(one, q[0], tick)


func _one(r: Wire, tick: int, now: int) -> void:
	var what := r.r8()
	match what:
		Host.Ev.FELL:
			var key := r.r32()
			key |= r.r32() << 32
			var push := r.rv3()
			_fell(key, push, true, r.rf32())
			return
		Host.Ev.WOUND:
			_wound(r.rbook())
			return
		Host.Ev.FATE:
			_fate(r)
			return
		Host.Ev.COMING:
			battle.coming = [r.r8(), r.r8()]
			return
		Host.Ev.COME:
			_come(r)
			return
		Host.Ev.LINE:
			var team := roundi(r.rs8(127.0))
			var text := r.rtext(300)
			var tone := str(r.rany())
			var keys := r.rlist()
			var weight: Variant = r.rany()
			if r.bad or team >= 0 and team != battle.own.team: return
			if keys.is_empty(): battle.said.emit(text, tone)
			else: battle.tell(text, tone, keys, int(weight))
			return
		Host.Ev.TASK:
			var task := r.rtext(300)
			if not r.bad: tasked.emit(task)
			return
		Host.Ev.END:
			_end(r.r8())
			return
	var n := r.r8()
	if n >= battle.tanks.size(): return
	var t := battle.tanks[n]
	match what:
		Host.Ev.PART:
			var i := r.r8()
			_part(tick, n, i, r.rraw())
		Host.Ev.FIRED: _fired(r, t, now - tick)
		Host.Ev.FILM:
			var film := Wire.new(Wire.unpress(r.rraw()))
			film.tanks = battle.tanks
			var f := film.rbook()
			if not film.bad: t.vitals.film = f
		Host.Ev.HIT: _hit(r, t)
		Host.Ev.EVENT:
			var early := r.r8() != 0
			var kind := str(r.rany())
			var data := r.rbook()
			if r.bad: return
			# it was done by a round that is told of right after it: Battle keeps it till then
			var film := t.vitals.film
			if early: t.vitals.film = {"kind": "yet"}
			t.event.emit(kind, data)
			if early: t.vitals.film = film
			if kind == "burst": _hold_pieces(t)
		Host.Ev.SMOKE:
			var p := r.rv3()
			t.smoke_laid.emit(p, r.rv3())
		Host.Ev.BREECH: t.breech_open.emit()
		Host.Ev.DID:
			var did := str(r.rany())
			if t.loader != null: t.loader.did.emit(did, r.rv3())
		Host.Ev.SAID:
			var text := r.rtext(300)
			var tone := str(r.rany())
			var keys := r.rlist()
			var weight: Variant = r.rany()
			if not r.bad: battle.tell(text, tone, keys, int(weight))
		Host.Ev.CRUSH:
			var at := r.rframe()
			_crush(t, at, r.rs8(1.0))
			battle.rustle(t)
		Host.Ev.OFF: _off(t, r.r8() != 0)
		Host.Ev.MARKS: if r.r8() != link.me and t == battle.own: _marks.take(r)
		Host.Ev.BITS: _pieces[n] = [[tick, _read_pieces(r)]]


func _fell(key: int, push: Vector3, heard: bool, high := 0.0) -> void:
	var s := battle.world.scenery.find_tree(key)
	if s == null or not s.up and s.stump <= 0.0 or not is_finite(high): return
	battle.world.scenery.fell(key, push, 1e9, high)
	if heard: battle.sound.play("clang", s.pos, -14.0, 0.5, 200.0)


## A house has been hit, over there.
func _wound(w: Dictionary) -> void:
	for q: Array in [["h", TYPE_INT], ["how", TYPE_STRING], ["at", TYPE_VECTOR3], ["d", TYPE_VECTOR3], ["cal", TYPE_FLOAT], ["seed", TYPE_INT], ["hp", TYPE_FLOAT], ["stage", TYPE_INT]]:
		if typeof(w.get(q[0])) != q[1]: return
	if w.h < 0 or w.h >= battle.world.scenery.houses.size() or not (w.at as Vector3).is_finite(): return
	battle.world.scenery.take(w)


func _crush(t: Tank, at: Transform3D, ahead: float) -> void:
	battle.world.crush(at, Vector2(t.spec.hull.w * 0.5 + 0.05, t.spec.hull.len * 0.5), signf(ahead))


func _fired(r: Wire, t: Tank, late: int) -> void:
	var id := r.r24()
	var type := str(r.rany())
	var p := r.rv3()
	var d := r.rv3()
	var bore := r.rv3()
	if r.bad or not t.spec.shells.has(type): return
	battle.shells._next_id = id
	t.fired.emit({"pos": p, "dir": d, "shell": t.spec.shells[type], "type": type, "shooter": t, "bore": bore})
	var s := _of(id)
	for i in mini(late, LEAP):
		if s.is_empty(): break
		s.life -= 1.0 / Engine.physics_ticks_per_second
		for k in Shells.SUBSTEPS: battle.shells._advance(s, 1.0 / Engine.physics_ticks_per_second / Shells.SUBSTEPS)
		s.path.append(s.pos)


func _of(id: int) -> Dictionary:
	for s: Dictionary in battle.shells.live: if s.id == id: return s
	return {}


func _hit(r: Wire, by: Tank) -> void:
	var kind := str(r.rany())
	var id := r.r24()
	var type := str(r.rany())
	var p := r.rv3()
	var v := r.rv3()
	var life := r.rf32()
	var mul := r.rf32()
	var travel := r.rf32()
	var bounces := r.r8()
	var steps := r.rmany()
	var info := r.rbook()
	if r.bad or not by.spec.shells.has(type): return
	var s := _of(id)
	if s.is_empty():          # it was fired before this game came in, or has flown out its time here
		battle.shells._next_id = id
		s = battle.shells.fire({"pos": p, "dir": v.normalized(), "shell": by.spec.shells[type], "type": type, "shooter": by})
	if s.path.size() > steps and steps > 0: s.path = s.path.slice(0, steps)
	s.merge({"pos": p, "vel": v, "life": life, "pen_mul": mul, "travel": travel, "bounces": bounces}, true)
	info.shell = s
	var t: Tank = info.get("target")
	if kind == "tank" and t != null and info.get("hit") is Dictionary and info.hit.has_all(["dir", "p", "turret"]): t._mark(info.hit, info.result.result, s.shell.caliber, info.hit.dir)
	battle.shells.impact.emit(kind, info)


## What became of a round that has struck something.
func _fate(r: Wire) -> void:
	var s := _of(r.r24())
	if s.is_empty(): return
	if r.r8() == 0:
		battle.shells.live.erase(s)
		return
	(s.path as PackedVector3Array).append(s.pos)
	_round(r, s)


static func _round(r: Wire, s: Dictionary) -> void:
	s.pos = r.rv3()
	s.vel = r.rv3()
	s.pen_mul = r.rf32()
	s.travel = r.rf32()
	s.life = r.rf32()
	s.bounces = r.r8()


## It has left the field, or comes up only now.
func _off(t: Tank, yes: bool) -> void:
	if t.off == yes: return
	t.set_off(yes)
	_still(t)
	if yes and t.vitals.alive and not t in battle.gone: battle.gone.append(t)
	for q: Dictionary in battle.running: if q.tank == t: q.erase("was")
	t.reset_physics_interpolation()


func _come(r: Wire) -> void:
	var e := Roster.Entry.new()
	e.id = str(r.rany())
	e.team = mini(r.r8(), 1)
	var p := r.rv3()
	e.at = Vector2(p.x, p.z)
	e.face = r.rf32()
	if r.bad or battle.tanks.size() >= MANY or not p.is_finite() or not is_finite(e.face) or not e.id in ["tiger", "t34"]: return
	_still(battle.reinforce(e))


## The host's word that it is decided, for a fight that ends otherwise than by the last tank.
func _end(team: int) -> void:
	if battle._ended: return
	battle.over = true
	battle.won = team == battle.own.team
	battle._end()


# ---- the pieces of a tank that has burst

func _hold_pieces(t: Tank) -> void:
	for p: Thrown in battle.pyre(t).pieces():
		p.freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
		p.freeze = true


func _read_pieces(r: Wire) -> Array:
	var out: Array = []
	for k in r.r8():
		var p := r.rplace()
		out.append(Transform3D(Basis(r.rquat()), p))
	return out


func _flies() -> void:
	for n: int in _pieces.keys():
		var list: Array = _pieces[n]
		while list.size() > 1 and list[1][0] <= view: list.pop_front()
		var t := battle.tanks[n]
		if t.burn.burst == 0 or not battle.fires.has(t): continue
		var a: Array = list[0]
		var b: Array = list[mini(1, list.size() - 1)]
		if a[0] > view: continue
		var k := clampf((view - a[0]) / maxf(1.0, b[0] - a[0]), 0.0, 1.0)
		var bits := battle.pyre(t).pieces()
		for i in mini(bits.size(), mini(a[1].size(), b[1].size())): bits[i].global_transform = (a[1][i] as Transform3D).interpolate_with(b[1][i], k)
		if list.size() == 1 and a[0] < view - 120.0: _pieces.erase(n)


# ---- everything at once

func _full(r_: Wire) -> void:
	var r := Wire.new(Wire.unpress(r_.b.slice(r_.at)))
	r.tanks = battle.tanks
	var tick := r.r32()
	battle.clock = r.rf32()
	_next = r.r32() + 1
	var seat := r.r8()
	var idle := r.r8() != 0
	var snap := Snap.new()
	snap.tick = tick
	for n in r.r8():
		if n >= battle.tanks.size(): _come(r)
		else: Host.skip(r)
		if n >= battle.tanks.size(): return
		var t := battle.tanks[n]
		var off := r.r8() != 0
		var pose := TankCode.pose_in(Wire.new(r.rraw()))
		snap.poses.append(pose)
		TankCode.pose_on(t, pose, pose, 1.0)
		_off(t, off)
		t.reset_physics_interpolation()
		for i in TankCode.PARTS:
			_part_at[n * 16 + i] = tick
			TankCode.part_on(t, i, r.rraw())
		for i in r.rmany():
			var m := {"turret": r.r8() != 0, "p": r.rv3(), "n": r.rv3(), "lie": r.rv3(), "kind": str(r.rany()), "caliber": r.rf32(), "bite": r.rf32(), "at": Time.get_ticks_msec() * 0.001}
			if r.bad: return
			t.marks.append(m)
			battle.effects.mark(battle.views[t], m)
		if r.rany(): t.vitals.film = r.rbook()
		var burst := r.r8()
		if burst > 0:
			seed(7 + n)
			battle.pyre(t).burst(burst, true)
			randomize()
			_hold_pieces(t)
			_pieces[n] = [[tick, _read_pieces(r)]]
		elif t.burn.alight or t.burn.jet > 0.0: battle.pyre(t)
		var was := Transform3D.IDENTITY
		var v: Node3D = battle.views[t]
		for i in r.rmany():
			var x := r.rs16(2048.0)
			var z := r.rs16(2048.0)
			var at := Transform3D(Basis(Vector3.UP, r.rs8(PI)), Vector3(x, battle.world.ground.height(x, z), z))
			if i > 0: for s: float in [1.0, -1.0]: battle.world.trail.press(was.origin + was.basis.x * s * float(v.TRACK[0]), at.origin + at.basis.x * s * float(v.TRACK[0]), at.basis.x, v.TRACK[1])
			was = at
			if r.bad: return
	for i in r.rmany():
		var key := r.r32()
		key |= r.r32() << 32
		var push := Vector3(r.rs8(1.0), 0, 0)
		push.z = r.rs8(1.0)
		var high := r.rf32()
		if r.bad: return
		_fell(key, push, false, high)
	for w: Variant in r.rlist(): if w is Dictionary: _wound(w)
	battle.havoc.catch_up()
	for i in r.rmany():
		if r.r8() != Host.Ev.CRUSH: return
		var t := battle.tanks[mini(r.r8(), battle.tanks.size() - 1)]
		var at := r.rframe()
		_crush(t, at, r.rs8(1.0))
	battle._smokes = r.rlist().filter(func(q: Variant) -> bool: return q is Array and q.size() == 2 and q[0] is Vector3 and q[1] is float)
	battle._pots = r.rlist().filter(func(q: Variant) -> bool: return q is Array and q.size() == 3 and q[0] is Tank and q[1] is float and q[2] is float)
	for q: Array in battle._smokes: battle.effects.smoke_stands(q[0], q[1])
	for q: Array in battle._pots: battle.effects.smoke_pot(battle.views[q[0]].frames.hull, Tank.STERN, q[1])
	_marks.take(Wire.new(r.rraw()))
	for i in r.rmany():
		var id := r.r24()
		var by := battle.tanks[mini(r.r8(), battle.tanks.size() - 1)]
		var type := str(r.rany())
		if r.bad or not by.spec.shells.has(type): return
		battle.shells._next_id = id
		var s := battle.shells.fire({"pos": Vector3.ZERO, "dir": Vector3.BACK, "shell": by.spec.shells[type], "type": type, "shooter": by})
		_round(r, s)
		s.origin = s.pos
		s.path = PackedVector3Array([s.pos])
	battle.coming = [r.r8(), r.r8()]
	var task := r.rtext(300)
	var over := r.r8() != 0
	var side0 := r.r8() != 0
	if r.bad: return
	snap.inner = TankCode.inner_of(battle.own)
	_snaps = [snap]
	newest = tick
	view = tick
	on = true
	var p := battle.player
	if idle: p.look_through(seat as Player.Seat)
	elif seat != p.seat: p.take(seat as Player.Seat)
	p.back()
	if task != "": tasked.emit(task)
	if over: _end(0 if side0 else 1)


# ---- what his hands do

func _after(dt: float) -> void:
	if not on or battle == null: return
	_word += 1
	var p := battle.player
	var o := battle.own.orders
	for q: Array in [[o.extinguish, Host.Act.EXTINGUISH], [o.first_aid, Host.Act.AID], [o.smoke, Host.Act.SMOKE]]: if q[0]: send(act(q[1]))
	o.clear_buttons()
	if o.fire and not _was_fire: _trigger = (_trigger + 1) & 255
	_was_fire = o.fire
	var now := "%d%d%d%d%d" % [int(o.fire), int(o.coax), int(o.bow), p.seat, int(p.away)]
	if _word % RATE == 0 or now != _was:
		_was = now
		var w := Wire.new()
		FarMan.word(w, _word, floori(view), p, _trigger)
		link.send(Link.HOST, Link.Say.WORK, w, Link.Way.NEWS)
		link.flush()
	if _word % Marks.EVERY == 0:
		var lines := _marks.step()
		if lines != null:
			var x := act(Host.Act.MARKS)
			x.b.append_array(lines.b)
			send(x)


## He has called for a round: Player says so.
func call_round(k: String) -> void:
	_shell = k
	_shell_t = KEEP
	var w := act(Host.Act.SHELL)
	w.any(k)
	send(w)
