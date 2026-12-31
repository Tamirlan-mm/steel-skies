class_name TankCode extends RefCounted
## What one has to know of a tank to see it, hear it and sit in it, as bytes. How it stands (Pose) goes out many times
## a second and may get lost; what is broken, who lives, what lies in the racks (the parts below) goes out when it
## changes and must arrive. Writer and reader of a thing stand one under the other, so that they stay the same.

enum Part { MEN, WORKS, FITTINGS, BURN, LIDS, GUN, RACKS }
const PARTS := 7
const FEW := 6               ## those before this one everybody gets, the racks only who sits in the tank
const PASS := 254            ## a round out of the driver's hand comes from no cell
const NO_CELL := 255

enum Has { RUNNING = 1, RECOIL = 2, LIDS = 4, APART = 8 }


## How a tank stands at one tick.
class Pose:
	var at: Vector3
	var turn: Quaternion
	var yaw: float
	var pitch: float
	var speed: float
	var revs: float
	var effort: float
	var gear: int
	var throttle: float
	var wheel: float
	var belts: PackedFloat32Array       ## the two tracks, then the same as they would have run whole
	var recoil: float
	var wheels: PackedFloat32Array
	var lids: PackedFloat32Array        ## empty: they rest as they are
	var running: bool


static func pose_of(t: Tank, lids_move: bool) -> Pose:
	var p := Pose.new()
	p.at = t.position
	p.turn = t.basis.get_rotation_quaternion()
	p.yaw = t.turret_yaw
	p.pitch = t.gun_pitch
	p.speed = t.speed
	p.revs = t.revs
	p.effort = t.effort
	p.gear = t.gear
	p.throttle = t.orders.throttle
	p.wheel = t.wheel
	p.belts = PackedFloat32Array([t.belt_l, t.belt_r, t.run_l, t.run_r])
	p.recoil = t.recoil_z
	for q: Dictionary in t.wheels: p.wheels.append(q.d)
	if lids_move: for l: String in t.hatches.lids: p.lids.append(t.hatches.k[l])
	p.running = t.running
	return p


static func pose_out(w: Wire, p: Pose) -> void:
	var apart := p.belts[0] != p.belts[2] or p.belts[1] != p.belts[3]
	w.u8((Has.RUNNING if p.running else 0) | (Has.RECOIL if p.recoil != 0.0 else 0) | (Has.LIDS if not p.lids.is_empty() else 0) | (Has.APART if apart else 0))
	w.place(p.at)
	w.quat(p.turn)
	w.angle(p.yaw)
	w.angle(p.pitch)
	w.s16(p.speed, 40.0)
	w.u16(roundi(clampf(p.revs, 0.0, 4000.0) * 16.0))
	w.share(p.effort)
	w.s8(p.gear, 127.0)
	w.s8(p.throttle, 1.0)
	w.s8(p.wheel, 1.0)
	for i in 4 if apart else 2: w.s24(p.belts[i], 500.0)
	if p.recoil != 0.0: w.s16(p.recoil, 2.0)
	w.u8(p.wheels.size())
	for d in p.wheels: w.s8(d, Tank.TRAVEL)
	if not p.lids.is_empty():
		w.u8(p.lids.size())
		for k in p.lids: w.share(k)


static func pose_in(r: Wire) -> Pose:
	var p := Pose.new()
	var has := r.r8()
	p.running = has & Has.RUNNING
	p.at = r.rplace()
	p.turn = r.rquat()
	p.yaw = r.rangle()
	p.pitch = r.rangle()
	p.speed = r.rs16(40.0)
	p.revs = r.r16() / 16.0
	p.effort = r.rshare()
	p.gear = roundi(r.rs8(127.0))
	p.throttle = r.rs8(1.0)
	p.wheel = r.rs8(1.0)
	for i in 4 if has & Has.APART else 2: p.belts.append(r.rs24(500.0))
	if p.belts.size() < 4: p.belts.append_array([p.belts[0], p.belts[1]])
	if has & Has.RECOIL: p.recoil = r.rs16(2.0)
	for i in mini(r.r8(), 32): p.wheels.append(r.rs8(Tank.TRAVEL))
	if has & Has.LIDS: for i in mini(r.r8(), 16): p.lids.append(r.rshare())
	return p


## Sets the tank down between two of them.
static func pose_on(t: Tank, a: Pose, b: Pose, k: float) -> void:
	var was := t.position
	t.transform = Transform3D(Basis(a.turn.slerp(b.turn, k)), a.at.lerp(b.at, k))
	t.turret_yaw = wrapf(a.yaw + wrapf(b.yaw - a.yaw, -PI, PI) * k, -PI, PI)
	t.gun_pitch = lerpf(a.pitch, b.pitch, k)
	t.speed = lerpf(a.speed, b.speed, k)
	t.vitals.speed = t.speed
	t.revs = lerpf(a.revs, b.revs, k)
	t.rpm = t.revs / float(t.spec.engine.max)
	t.effort = lerpf(a.effort, b.effort, k)
	var last := b if k > 0.5 else a
	t.gear = last.gear
	t.running = last.running
	t.orders.throttle = last.throttle
	t.wheel = lerpf(a.wheel, b.wheel, k)
	t.belt_l = _round(a.belts[0], b.belts[0], k)
	t.belt_r = _round(a.belts[1], b.belts[1], k)
	t.run_l = _round(a.belts[2], b.belts[2], k)
	t.run_r = _round(a.belts[3], b.belts[3], k)
	t.recoil_z = lerpf(a.recoil, b.recoil, k)
	for i in mini(t.wheels.size(), mini(a.wheels.size(), b.wheels.size())): t.wheels[i].d = lerpf(a.wheels[i], b.wheels[i], k)
	if not b.lids.is_empty():
		var lids: Array = t.hatches.lids
		for i in mini(lids.size(), b.lids.size()): t.hatches.k[lids[i]] = b.lids[i] if a.lids.size() != b.lids.size() else lerpf(a.lids[i], b.lids[i], k)
	t.floor_ = t.basis.y
	t.linear_velocity = (t.position - was) * Engine.physics_ticks_per_second if was.distance_squared_to(t.position) < 1.0 else Vector3.ZERO


## The counters of the tracks begin again at 500 m either way.
static func _round(a: float, b: float, k: float) -> float:
	if absf(b - a) > 250.0: return b
	return lerpf(a, b, k)


# ---- what only those inside feel and read

## In the order in which it goes out; see the two functions.
class Inner:
	var v: Vector3                      ## how the tank moves: the head feels it
	var spin: Vector3
	var turning: float
	var calls: float
	var reload: float
	var reload_all: float
	var needles: PackedFloat32Array     ## water, oil, oil_heat, creep, ordered, co, sting, haze, plume, load
	var way: float
	var trip: float
	var hand: PackedFloat32Array        ## wedge, taking, draw, ram, spent, passed, ready
	var next_gear: int
	var shift: float
	var belt: int
	var shots: Array[int] = [0, 0]
	var flags: int                      ## 1 gun held, 2 bow gun fires, 4 the gyro has tipped, 8 the fan runs
	var lever: int
	var bow: Vector2


static func inner_of(t: Tank) -> Inner:
	var i := Inner.new()
	i.v = t.linear_velocity
	i.spin = t.angular_velocity
	i.turning = t.turret_vel
	i.calls = t.call_revs
	i.reload = t.reload
	i.reload_all = t.reload_total
	var g := t.gauges
	var f := t.fumes
	i.needles = PackedFloat32Array([g.water, g.oil, g.oil_heat, g.creep, g.ordered, f.co, f.sting, f.haze, f.plume, f.load])
	i.way = g.way
	i.trip = g.trip
	var l := t.loader
	if l != null: i.hand = PackedFloat32Array([l.wedge, l.taking, l.draw, l.ram, minf(l.spent, 99.0), l.passed, l._ready])
	i.next_gear = t._next_gear
	i.shift = t._shift
	i.belt = t.mg_ammo
	i.shots = [int(t.mg_shots.coax), int(t.mg_shots.bow)]
	i.flags = int(t.orders.hold_gun) | int(t.orders.bow) << 1 | int(g.lost) << 2 | int(f.fan) << 3
	i.lever = t.orders.gear
	var m: Dictionary = t.spec.mgMounts.get("hull", {})
	if not m.is_empty():
		var d := t.basis.inverse() * (t.orders.bow_aim - t.transform * Spec.v3(m))
		i.bow = Vector2(atan2(d.x, d.z), atan2(d.y, maxf(1e-6, Vector2(d.x, d.z).length())))
	return i


static func inner_out(w: Wire, i: Inner) -> void:
	for k in 3: w.s16(i.v[k], 25.0)
	for k in 3: w.s16(i.spin[k], 5.0)
	w.s16(i.turning, 1.0)
	w.share(i.calls)
	w.u16(roundi(clampf(i.reload, 0.0, 60.0) * 1000.0))
	w.u16(roundi(clampf(i.reload_all, 0.0, 60.0) * 1000.0))
	for q in i.needles: w.f32(q)
	w.u32(roundi(i.way * 100.0))
	w.u32(roundi(i.trip * 100.0))
	w.u8(i.hand.size())
	for q in i.hand: w.u16(roundi(clampf(q + 1.0, 0.0, 100.0) * 655.0))
	w.s8(i.next_gear, 127.0)
	w.share(minf(1.0, i.shift))
	w.u16(i.belt)
	w.u16(i.shots[0])
	w.u16(i.shots[1])
	w.u8(i.flags)
	w.u8(i.lever)
	w.s16(i.bow.x, PI)
	w.s16(i.bow.y, PI)


static func inner_in(r: Wire) -> Inner:
	var i := Inner.new()
	for k in 3: i.v[k] = r.rs16(25.0)
	for k in 3: i.spin[k] = r.rs16(5.0)
	i.turning = r.rs16(1.0)
	i.calls = r.rshare()
	i.reload = r.r16() / 1000.0
	i.reload_all = r.r16() / 1000.0
	for k in 10: i.needles.append(r.rf32())
	i.way = r.r32() / 100.0
	i.trip = r.r32() / 100.0
	for k in mini(r.r8(), 7): i.hand.append(r.r16() / 655.0 - 1.0)
	i.next_gear = roundi(r.rs8(127.0))
	i.shift = r.rshare()
	i.belt = r.r16()
	i.shots = [r.r16(), r.r16()]
	i.flags = r.r8()
	i.lever = r.r8()
	i.bow.x = r.rs16(PI)
	i.bow.y = r.rs16(PI)
	return i


## `seat`: whose orders this machine's own person gives himself: those are not written over.
static func inner_on(t: Tank, a: Inner, b: Inner, k: float, seat: int, drives: bool) -> void:
	t.linear_velocity = a.v.lerp(b.v, k)
	t.angular_velocity = a.spin.lerp(b.spin, k)
	t.turret_vel = lerpf(a.turning, b.turning, k)
	t.turret_rate = absf(t.turret_vel)
	t.call_revs = b.calls
	t.reload = b.reload
	t.reload_total = maxf(0.001, b.reload_all)
	var g := t.gauges
	var f := t.fumes
	var n := PackedFloat32Array()
	for i in 10: n.append(lerpf(a.needles[i], b.needles[i], k))
	g.water = n[0]
	g.oil = n[1]
	g.oil_heat = n[2]
	g.creep = n[3]
	g.ordered = n[4]
	f.co = n[5]
	f.sting = n[6]
	f.haze = n[7]
	f.plume = n[8]
	f.load = n[9]
	g.way = lerpf(a.way, b.way, k)
	g.trip = lerpf(a.trip, b.trip, k)
	g.lost = b.flags & 4
	f.fan = b.flags & 8
	f.speed = t.speed
	var l := t.loader
	if l != null and b.hand.size() == 7:
		var h := b.hand
		var flows := a.hand.size() == 7
		l.wedge = lerpf(a.hand[0], h[0], k) if flows else h[0]
		l.taking = lerpf(a.hand[1], h[1], k) if flows and a.hand[1] >= h[1] else h[1]
		l.draw = h[2]
		l.ram = lerpf(a.hand[3], h[3], k) if flows and h[3] >= a.hand[3] and a.hand[3] >= 0.0 else -1.0 if h[3] < 0.0 else h[3]
		l.spent = INF if h[4] >= 98.9 else h[4]
		l.passed = h[5]
		l._ready = h[6]
	t._next_gear = b.next_gear
	t._shift = b.shift
	t.mg_ammo = b.belt
	t.mg_shots.coax = b.shots[0]
	t.mg_shots.bow = b.shots[1]
	var o := t.orders
	if seat != Player.Seat.GUNNER: o.hold_gun = b.flags & 1
	if not drives: o.gear = b.lever
	if seat != Player.Seat.RADIO and t.spec.mgMounts.has("hull"):
		o.bow = b.flags & 2
		o.bow_aim = t.transform * Spec.v3(t.spec.mgMounts.hull) + t.basis * Vector3(sin(b.bow.x) * cos(b.bow.y), sin(b.bow.y), cos(b.bow.x) * cos(b.bow.y)) * 200.0


# ---- what changes seldom

static func part_of(t: Tank, which: int) -> PackedByteArray:
	var w := Wire.new()
	match which:
		Part.MEN: _men_out(w, t.vitals)
		Part.WORKS: _works_out(w, t.vitals.works)
		Part.FITTINGS: _fittings_out(w, t.vitals.fittings)
		Part.BURN: _burn_out(w, t)
		Part.LIDS: _lids_out(w, t.hatches)
		Part.GUN: _gun_out(w, t)
		Part.RACKS: if t.loader != null: _racks_out(w, t.loader)
	return w.b


## `mine`: the role of this machine's own person, whose lid follows his own hand.
static func part_on(t: Tank, which: int, bytes: PackedByteArray, mine := "") -> bool:
	var r := Wire.new(bytes)
	match which:
		Part.MEN: _men_in(r, t.vitals)
		Part.WORKS: _works_in(r, t.vitals)
		Part.FITTINGS: _fittings_in(r, t.vitals.fittings)
		Part.BURN: _burn_in(r, t)
		Part.LIDS: _lids_in(r, t.hatches, mine)
		Part.GUN: _gun_in(r, t)
		Part.RACKS: if t.loader != null: _racks_in(r, t.loader)
		_: return false
	return not r.bad


static func _men_out(w: Wire, v: Vitals) -> void:
	w.u8(int(v.alive) | int(v.exploded) << 1 | int(v.burning) << 2)
	for r: String in v.roles: w.share(v.crew[r])
	w.any(v.gone)
	w.any(v.wounds)
	w.any(v.bleeds.keys())
	w.any(v.strange.keys())
	w.any(v.held.keys())
	var strain := {}
	for r: String in v.strain: strain[r] = snappedf(v.strain[r], 0.05)
	w.any(strain)
	w.any(v.aside.map(func(m: Dictionary) -> Dictionary: return {"role": m.role, "blood": 0.0, "bleeds": 1.0 if float(m.bleeds) > 0.0 else 0.0, "wounds": m.wounds}))
	w.any(v.swaps.map(func(s: Dictionary) -> Dictionary: return {"from": s.from, "to": s.to, "t": snappedf(s.t, 0.1)}))
	w.any(v.why)
	w.any(v.blaze_at)
	for k: String in ["repair", "fpe", "firstAid", "smoke"]: w.u8(v.kit[k])
	w.u8(v.auto)
	w.u8(v.fallen)
	w.u8(v.hurt_out)
	w.u8(v.holes)
	w.u8(roundi(v.stun * 20.0))
	w.u8(roundi(minf(v.numb, 12.0) * 20.0))
	w.u8(roundi(clampf(v.hands, 0.0, 1.0) * 20.0))
	w.any(v.repairing)
	w.u16(roundi(maxf(0.0, v.left) * 2.0))


static func _men_in(r: Wire, v: Vitals) -> void:
	var flags := r.r8()
	v.alive = flags & 1
	v.exploded = flags & 2
	v.burning = flags & 4
	for role: String in v.roles: v.crew[role] = r.rshare()
	v.gone = r.rbook()
	var wounds := r.rbook()
	for role: String in v.roles: v.wounds[role] = wounds[role] if wounds.get(role) is Array else []
	v.bleeds = _keys(r.rlist())
	v.strange = _keys(r.rlist())
	v.held = _keys(r.rlist())
	v.strain = r.rbook()
	v.aside = r.rlist().filter(func(m: Variant) -> bool: return m is Dictionary and m.has_all(["role", "bleeds", "wounds"]))
	v.swaps = r.rlist().filter(func(s: Variant) -> bool: return s is Dictionary and v.crew.has(s.get("from")) and v.crew.has(s.get("to")) and s.get("t") is float)
	v.why = str(r.rany())
	v.blaze_at = str(r.rany())
	for k: String in ["repair", "fpe", "firstAid", "smoke"]: v.kit[k] = r.r8()
	v.auto = r.r8()
	v.fallen = r.r8()
	v.hurt_out = r.r8()
	v.holes = r.r8()
	v.stun = r.r8() / 20.0
	v.numb = r.r8() / 20.0
	v.hands = r.r8() / 20.0
	v.repairing = str(r.rany())
	if not v.a.units.has(v.repairing): v.repairing = ""
	v.left = r.r16() / 2.0
	v.recount()


static func _keys(keys: Array) -> Dictionary:
	var out := {}
	for k: Variant in keys: if k is String: out[k] = true
	return out


static func _works_out(w: Wire, s: Works) -> void:
	w.any(s.state)
	w.share(s.oil)
	w.share(s.water)
	w.share(s.seizing)
	w.u8(roundi(clampf(s.line, 0.0, 25.0) * 10.0))
	w.u8(255 if s.stall == INF else ceili(clampf(s.stall, 0.0, 60.0) * 4.0))
	w.u8(int(s.starter))
	w.angle(s.sector.x)
	w.angle(s.sector.y)
	for k: String in s.litres: w.u8(ceili(clampf(float(s.litres[k]) / 5.0, 0.0, 255.0)))


static func _works_in(r: Wire, v: Vitals) -> void:
	var s := v.works
	var state := r.rbook()
	s.state = {}
	s.by = {}
	for u: Variant in state:
		if not s.a.units.has(u) or not state[u] is int: continue
		s.state[u] = clampi(state[u], 1, 2)
		s.by[s.fn_of(u)] = maxi(s.state[u], int(s.by.get(s.fn_of(u), 0)))
	s.oil = r.rshare()
	s.water = r.rshare()
	s.seizing = r.rshare()
	s.line = r.r8() / 10.0
	var stall := r.r8()
	s.stall = INF if stall == 255 else stall / 4.0
	s.starter = r.r8() != 0
	s.sector = Vector2(r.rangle(), r.rangle())
	for k: String in s.litres: s.litres[k] = r.r8() * 5.0
	s.reckon()
	v.recount()


static func _fittings_out(w: Wire, f: Fittings) -> void:
	w.any(f.state)
	w.any(f.scars)
	w.f32(f.luck)


static func _fittings_in(r: Wire, f: Fittings) -> void:
	var state := r.rbook()
	f.state = {}
	for k: Variant in state: if f.of.has(k) and state[k] is int: f.state[k] = clampi(state[k], 1, 2)
	f.scars = r.rlist().filter(func(s: Variant) -> bool: return s is Dictionary and s.has_all(["turret", "p", "d", "r", "what", "seed"]) and s.p is Vector3 and s.d is Vector3)
	f.luck = r.rf32()


static func _burn_out(w: Wire, t: Tank) -> void:
	var q := t.burn
	w.u8(int(q.alight) | int(q.popping) << 1 | q.burst << 2)
	w.u8(q.left)
	w.u8(q.he)
	for x: float in [q.bay, q.room, q.cook, q.jet, q.soot, q.sag, q.rims]: w.share(x)


static func _burn_in(r: Wire, t: Tank) -> void:
	var q := t.burn
	var flags := r.r8()
	q.alight = flags & 1
	q.popping = flags & 2
	q.burst = mini(flags >> 2 & 3, 2)
	q.left = r.r8()
	q.he = r.r8()
	q.bay = r.rshare()
	q.room = r.rshare()
	q.cook = r.rshare()
	q.jet = r.rshare()
	q.soot = r.rshare()
	q.sag = r.rshare()
	q.rims = r.rshare()
	t.vitals.blaze = maxf(q.bay, q.room)


static func _lids_out(w: Wire, h: Hatches) -> void:
	for l: String in h.lids:
		w.share(h.k[l])
		w.u8(int(h.want[l] > 0.5) | int(l in h.fast) << 1 | int(l == h.stuck) << 2)
	for role: String in h.of: w.u8(int(h.out.get(role, false)))
	w.u8(int(h.shutting))
	w.any(h.jam)


static func _lids_in(r: Wire, h: Hatches, mine: String) -> void:
	var own: String = h.of.get(mine, "")
	h.fast = []
	h.stuck = ""
	for l: String in h.lids:
		h.k[l] = r.rshare()
		var flags := r.r8()
		if l != own: h.want[l] = 1.0 if flags & 1 else 0.0
		if flags & 2: h.fast.append(l)
		if flags & 4: h.stuck = l
	for role: String in h.of:
		var out := r.r8() != 0
		if role != mine: h.out[role] = out
	h.shutting = r.r8() != 0
	h.jam = str(r.rany())


static func _gun_out(w: Wire, t: Tank) -> void:
	w.any(t.shell)
	w.any(t.orders.shell)
	w.any(t.ammo)
	w.u16(t.fired_n)


static func _gun_in(r: Wire, t: Tank) -> void:
	var now := str(r.rany())
	var next := str(r.rany())
	if t.spec.shells.has(now): t.shell = now
	if t.spec.shells.has(next): t.orders.shell = next
	var ammo := r.rbook()
	for k: String in t.ammo: if ammo.get(k) is int: t.ammo[k] = ammo[k]
	t.fired_n = r.r16()


const KINDS := ["", "AP", "HE", "APCR", "APHE", "HEAT"]


static func _racks_out(w: Wire, l: Loader) -> void:
	w.u8(int(l.by_hand) | int(l.shut) << 1)
	w.any(l.chamber)
	w.any(l.hands)
	w.u8(cell_no(l, l.from))
	w.u8(cell_no(l, l.next))
	w.u8(cell_no(l, l.passing))
	for b: String in l.racks.bins:
		w.share(l.racks.bins[b].k)
		w.u8(int(l.racks.bins[b].want > 0.5))
	w.u8(l.racks.cells.size())
	for i in range(0, l.racks.cells.size(), 2):
		var c := KINDS.find(l.racks.cells[i].kind)
		var d := KINDS.find(l.racks.cells[i + 1].kind) if i + 1 < l.racks.cells.size() else 0
		w.u8(maxi(c, 0) | maxi(d, 0) << 4)


static func _racks_in(r: Wire, l: Loader) -> void:
	var flags := r.r8()
	l.by_hand = flags & 1
	l.shut = flags & 2
	l.chamber = str(r.rany())
	l.hands = str(r.rany())
	if not l.chamber in KINDS: l.chamber = ""
	if not l.hands in KINDS: l.hands = ""
	l.from = cell_of(l, r.r8())
	l.next = cell_of(l, r.r8())
	l.passing = cell_of(l, r.r8())
	for b: String in l.racks.bins:
		var k := r.rshare()
		var o: Stowage.Bin = l.racks.bins[b]
		var want := 1.0 if r.r8() else 0.0
		# between two reports the lid goes on by itself (Mirror): it is only put right where it rests
		if want == o.want and absf(k - o.k) < 0.35 and k != want: continue
		o.k = k
		o.want = want
	var n := r.r8()
	if n != l.racks.cells.size(): return
	var changed := false
	for i in range(0, n, 2):
		var both := r.r8()
		for j in 2:
			if i + j >= n: continue
			var kind: String = KINDS[mini((both >> (4 * j)) & 15, KINDS.size() - 1)]
			if l.racks.cells[i + j].kind == kind: continue
			l.racks.cells[i + j].kind = kind
			changed = true
	if changed: l.racks.version += 1


static func cell_no(l: Loader, c: Stowage.Cell) -> int:
	if c == null: return NO_CELL
	if c.bin == "pass": return PASS
	var i := l.racks.cells.find(c)
	return i if i >= 0 else NO_CELL


static func cell_of(l: Loader, i: int) -> Stowage.Cell:
	if i == PASS:
		var c := Stowage.Cell.new()
		c.bin = "pass"
		c.at = Transform3D(Basis.IDENTITY, Loader.PASS)
		return c
	return l.racks.cells[i] if i < l.racks.cells.size() else null
