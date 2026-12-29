class_name FarMan extends RefCounted
## A person at another machine, in the game of the host: one of Mates.people like the Player. He holds a seat, and out
## of what comes over the wire he may move what the man in that seat has his hands on, nothing else.

const SILENT := 0.5          ## s without a word from him: his hands are off the levers
const PRESS := 0.35          ## s a short press of the trigger waits for the gun

var id := 0
var name := ""
var tank: Tank
var mates: Mates
var seat := 0
var shown := Vector3.INF
var away := true             ## a film runs before his eyes, or he is still loading the fight and has not said a word: his men do his work
var idle := false            ## there is no place for him: he looks on through the eyes of the one who sits there
var silent := 0.0
var last := 0                ## the number of the newest word
var _throttle := 0.0
var _steer := 0.0
var _gear := 0
var _lay := Vector2.ZERO
var _bow := Vector2.ZERO
var _fire := false
var _coax := false
var _bows := false
var _lid := false
var _out := false
var _spoke := false          ## he has said something since he took this seat
var _count := 0              ## how often he has pressed the trigger
var _press := 0.0
var _acts := 20.0            ## how many single acts he may still do just now


func role() -> String:
	return Player.ROLES[seat]


func able() -> bool:
	return not idle and tank.vitals.staffed(role())


## He sits down there: see Player.take.
func take(s: int) -> void:
	var v := tank.vitals
	if not idle:
		if s != seat: lid_shut()
		v.held.erase(role())
		if seat == Player.Seat.DRIVER: tank.orders.gear = 0
		if seat == Player.Seat.GUNNER: tank.orders.by_hand = false
	idle = false
	seat = s
	v.held[role()] = true
	_neutral()


## As Player has it: whoever leaves his seat, the commander excepted, closes the hatch behind him.
func lid_shut() -> void:
	if seat != Player.Seat.COMMANDER and tank.hatches.of.has(role()) and tank.vitals.staffed(role()): tank.hatches.open(role(), false)


func look_through(s: int) -> void:
	if not idle: tank.vitals.held.erase(role())
	idle = true
	seat = s
	_neutral()


func leave() -> void:
	if idle: return
	lid_shut()
	tank.vitals.held.erase(role())
	if seat == Player.Seat.GUNNER: tank.orders.by_hand = false
	if seat == Player.Seat.DRIVER: tank.orders.gear = 0


func _neutral() -> void:
	_spoke = false
	_throttle = 0.0
	_steer = 0.0
	_gear = 0
	_fire = false
	_coax = false
	_bows = false
	_press = 0.0


# ---- what comes from him

## Writer and reader of the same.
static func word(w: Wire, n: int, view_tick: int, p: Player, trigger: int) -> void:
	var o := p.tank.orders
	var h := p.tank.hatches
	var lid: String = h.of.get(Player.ROLES[p.seat], "")
	w.u32(n)
	w.u32(view_tick)
	w.u8(p.seat)
	w.u8(int(o.fire) | int(o.coax) << 1 | int(o.bow) << 2 | int(lid != "" and h.want[lid] > 0.5) << 3 | int(h.out.get(Player.ROLES[p.seat], false)) << 4 | int(p.away) << 5)
	w.u8(trigger)
	w.s8(o.throttle, 1.0)
	w.s8(o.steer, 1.0)
	w.u8(o.gear)
	w.f32(p.lay.x)
	w.f32(p.lay.y)
	w.f32(p.bow.x)
	w.f32(p.bow.y)


## False: this is no word of an honest game.
func hear(r: Wire) -> bool:
	var n := r.r32()
	var _seen := r.r32()
	var s := r.r8()
	var flags := r.r8()
	var trigger := r.r8()
	var throttle := r.rs8(1.0)
	var steer := r.rs8(1.0)
	var gear := r.r8()
	var lay := Vector2(r.rf32(), 0.0)
	lay.y = r.rf32()
	var bow := Vector2(r.rf32(), 0.0)
	bow.y = r.rf32()
	if r.bad or r.left() > 0: return false
	if n <= last or n > last + 100000: return true         # overtaken by a newer one
	last = n
	silent = 0.0
	away = flags & 32
	if s != seat or idle: return true                       # he speaks of a seat that is not his (any more)
	if not _spoke:
		_spoke = true
		_count = trigger
	_throttle = clampf(throttle, -1.0, 1.0)
	_steer = clampf(steer, -1.0, 1.0)
	_gear = clampi(gear, 0, tank.spec.gears.forward.size())
	_lay = Vector2(wrapf(clampf(lay.x, -100.0, 100.0), -PI, PI), clampf(lay.y, -1.5, 1.5))
	_bow = bow.clampf(-1.5, 1.5)
	_fire = flags & 1
	_coax = flags & 2
	_bows = flags & 4
	_lid = flags & 8
	_out = flags & 16
	if trigger != _count:
		_count = trigger
		_press = PRESS
	return true


## One act of his: true when he may do it now. More than a hand can do is let fall.
func may(cost := 1.0) -> bool:
	if _acts < cost: return false
	_acts -= cost
	return true


## Called by Mates before every step: his hands on what his seat has.
func command() -> void:
	silent += 1.0 / Engine.physics_ticks_per_second
	_acts = minf(20.0, _acts + 10.0 / Engine.physics_ticks_per_second)
	_press = maxf(0.0, _press - 1.0 / Engine.physics_ticks_per_second)
	if not able() or not _spoke: return
	var o := tank.orders
	var live := silent < SILENT and not away
	if mates.drives() == self:
		o.throttle = _throttle if live else 0.0
		o.steer = _steer if live else 0.0
	if seat == Player.Seat.DRIVER: o.gear = _gear
	var h := tank.hatches
	if h.of.has(role()):
		h.want[h.of[role()]] = 1.0 if _lid else 0.0
		if _out: h.climb(role(), tank.turret_yaw, tank.gun_pitch)
		else: h.out[role()] = false
	if away: return
	if seat == Player.Seat.GUNNER:
		o.by_hand = true
		o.lay = Vector2(tank.turret_yaw + clampf(wrapf(_lay.x - tank.turret_yaw, -PI, PI), -Player.LEAD, Player.LEAD),
			clampf(_lay.y, maxf(tank.elev_min(tank.turret_yaw), tank.gun_pitch - 0.08), minf(tank.spec.elevMax, tank.gun_pitch + 0.08)))
		o.fire = live and (_fire or _press > 0.0)
		if _press > 0.0 and tank.can_fire(): _press = 0.0
		o.coax = live and _coax
	elif seat == Player.Seat.RADIO and tank.spec.mgMounts.has("hull"):
		var m: Dictionary = tank.spec.mgMounts.hull
		var b := Vector2(clampf(_bow.x, -m.yaw, m.yaw), clampf(_bow.y, -m.down, m.up))
		o.bow = live and _bows
		o.bow_aim = tank.transform * Spec.v3(m) + tank.basis * Vector3(sin(b.x) * cos(b.y), sin(b.y), cos(b.x) * cos(b.y)) * Player.BOW_ZERO
