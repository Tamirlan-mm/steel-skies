class_name Crew extends RefCounted
## The eyes and the sight of one tank when no person sits there: a commander who has to
## notice before he can tell, and a gunner who judges the distance by eye, lays, and
## corrects by the fall of his own rounds. He never reads the true range.

const JUDGE := 0.13        ## share of the distance he is out by, one sigma: the better half of
						   ## crews at the ranges guess about ten per cent wrong
const HAND := 0.00035      ## rad, how still the cross lies on the target once he has settled
const BLIND := [1.0, 1.6, 9.0]   ## the same with the front glass cracked, and with the sight gone: he lays along the barrel
const FIRST := 2.6         ## s from seeing the target in the sight to the first shot

## How long they have been at it. The figures above are those of a crew that has learnt its trade; how
## much better old hands and how much worse men in their first fight are is by feel: nobody measured it.
const TRADE := {
	"new": {"look": 0.6, "judge": 1.6, "first": 1.6, "hand": 1.5},       ## men in their first fight
	"": {"look": 1.0, "judge": 1.0, "first": 1.0, "hand": 1.0},
	"old": {"look": 1.5, "judge": 0.6, "first": 0.75, "hand": 0.8},      ## three years of war in the same company
}

## What he knows of one of them.
class Sight:
	var seen := false          ## there is a clear line to him now
	var hull := true           ## the hull can be laid on, not the turret alone
	var noticed := 0.0         ## 0..1: he has been picked out
	var last := Vector3.INF

	func known() -> bool: return seen and noticed >= 1.0


var me: Tank
var foes: Array            ## all he may meet
var foe: Tank              ## the one the gunner works on; null while there is nobody at all
var sights := {}           ## each of them -> Sight
var battle: Battle
var trade: Dictionary = TRADE[""]:
	set(x):
		trade = x
		wrong = _misjudge()
var rng := RandomNumberGenerator.new()
var seen: bool:
	get: return foe != null and sights[foe].seen
var noticed: float:
	get: return sights[foe].noticed if foe != null else 0.0
	set(x): sights[foe].noticed = x
var last_seen: Vector3:
	get: return sights[foe].last if foe != null else Vector3.INF
	set(x): sights[foe].last = x
var on_target := 0.0       ## s the gunner has had him in the sight
var wrong := 0.0           ## the share by which he misjudges the range
var guess := 0.0           ## m he believes it is
var masked := 0.0          ## s the gun has pointed at him with a bank, a wall or a house in its way
var _look := 0.0
var _hand := Vector2.ZERO
var _hand_t := 0.0


func _init(tank: Tank, enemies: Array, b: Battle) -> void:
	me = tank
	foes = enemies
	if not enemies.is_empty(): foe = enemies[0]
	for f: Tank in foes: sights[f] = Sight.new()
	battle = b
	b.crews.append(self)
	rng.seed = randi()      # so that a fight started from a known seed can be run again
	wrong = _misjudge()


## One more of them has come.
func meet(f: Tank) -> void:
	if not f in foes: foes.append(f)
	if not sights.has(f): sights[f] = Sight.new()
	if foe == null: foe = f


func _misjudge() -> float:
	return clampf(rng.randfn(0.0, JUDGE * float(trade.judge)), -0.35, 0.35)


func eye() -> Vector3:
	return me.turret_transform() * Vector3(0, 1.1, 0)


static func middle(t: Tank) -> Vector3:
	return t.position + t.basis.y * (float(t.spec.hull.trackH) + float(t.spec.hull.h) * 0.6)


func knows() -> bool:
	return foe != null and sights[foe].known()


func turn_to(f: Tank) -> void:
	if f == foe: return
	foe = f
	on_target = 0.0
	masked = 0.0
	wrong = _misjudge()


## Whom to lay on: he stays with the one he has while that one lives and can be reached;
## else the nearest of those he has picked out, else the nearest he remembers. `shown` is
## the place his commander points at: then the one who stands there.
func choose(shown := Vector3.INF) -> void:
	if foes.size() < 2: return
	if shown != Vector3.INF:
		var near: Tank
		var least := 0.2
		for f: Tank in foes:
			var a := battle._off(shown, f.position, me)
			if f.alive() and sights[f].known() and a < least:
				least = a
				near = f
		if near != null: turn_to(near)
		return
	if foe.alive() and knows() and masked < 2.0: return
	var best: Tank
	var cost := INF
	for f: Tank in foes:
		if not f.alive() or f == foe and masked >= 2.0: continue
		var s: Sight = sights[f]
		if not s.known() and s.last == Vector3.INF: continue
		var c := me.position.distance_to(s.last) + (0.0 if s.known() else 5000.0)
		if c < cost:
			cost = c
			best = f
	if best == null: return
	if sights[best].known() or not foe.alive(): turn_to(best)


func watch(dt: float, sharp := 1.0) -> void:
	sharp *= float(trade.look)
	# he looks through the glass of the turret: what is crazed shows him nothing
	var glass := me.vitals.fittings
	if not glass.state.is_empty() and not me.hatches.out.get("commander", false): sharp *= 1.0 - 0.7 * float(glass.count("glass")) / maxi(1, glass.many("glass"))
	_look -= dt
	var again := _look <= 0.0
	if again: _look = 0.22
	for f: Tank in foes:
		var s: Sight = sights[f]
		if again:
			s.hull = f.alive() and battle.sees(eye(), middle(f))
			s.seen = s.hull or f.alive() and battle.sees(eye(), f.turret_transform() * Vector3(0, 0.5, 0))
		if not s.seen:
			if f == foe and s.noticed > 0.0 and s.noticed - dt * 0.05 <= 0.0: wrong = _misjudge()    # a new target, a new guess
			s.noticed = maxf(0.0, s.noticed - dt * 0.05)
			continue
		# a big thing that moves or fires is picked out sooner than one that sits still
		var d := me.position.distance_to(f.position)
		var rate := clampf(420.0 / maxf(60.0, d), 0.25, 3.0) * (1.6 if absf(f.speed) > 2.0 else 0.8) * sharp
		s.noticed = minf(1.0, s.noticed + rate * dt * 0.7)
		if s.noticed >= 1.0: s.last = f.position
	if not seen:
		on_target = maxf(0.0, on_target - dt * 2.0)
		masked = 0.0


## The distance as he would call it out.
func called(f: Tank = foe) -> int:
	var far := me.position.distance_to(f.position) * (1.0 + wrong)
	if f == foe: guess = far
	return int(snappedf(far, 50.0 if far < 1000.0 else 100.0))


## Lay on the enemy. True when the round may go.
func lay(dt: float) -> bool:
	var o := me.orders
	var shell: Dictionary = me.spec.shells[me.shell]
	var from := me.gun_transform().origin
	var at := middle(foe)
	if not sights[foe].hull: at = foe.turret_transform() * Vector3(0, 0.45, 0)      # the turret alone shows
	var far := from.distance_to(at)
	guess = far * (1.0 + wrong)
	_hand_t -= dt
	if _hand_t <= 0.0:
		_hand_t = rng.randf_range(0.7, 1.3)
		var still := HAND * float(trade.hand)
		_hand = Vector2(rng.randfn(0.0, still), rng.randfn(0.0, still)) * float(BLIND[me.vitals.fittings.how("sight")]) * (1.0 + 6.0 * exp(-on_target / 1.5))
	# he puts the triangle on the target and holds off for its travel, all at the range he believes
	var d := at + foe.linear_velocity * (guess / float(shell.speed)) - from
	var side := d.cross(Vector3.UP).normalized()
	o.by_hand = false
	o.hold_gun = false
	o.aim = from + (d.normalized() + side * _hand.x + Vector3.UP * _hand.y) * guess
	var want := me.lay_solution(o.aim, shell.speed)
	var off := Vector2(wrapf(want.yaw - me.turret_yaw, -PI, PI), want.pitch - me.gun_pitch).length()
	if off < 0.03: on_target += dt
	else: on_target = maxf(0.0, on_target - dt)
	# from the cupola one sees over a bank that the gun, half a metre lower, still points into
	var free: bool = off > 0.03 or absf(want.short) < 0.0015 and battle.clear_shot(me, at)
	masked = 0.0 if free else masked + dt
	# a turret that is stuck is laid by the driver with the whole tank: near enough has to do
	var fine := 0.0011 if me.vitals.works.jam == 0 and (me.vitals.works.trav_hand or me.vitals.works.trav_power) else maxf(0.0011, 0.8 / maxf(far, 1.0))
	return free and off < fine and on_target > FIRST * float(trade.first) and me.can_fire() and me.steady()


## Turn the gun towards a place without a target in it.
func point(at: Vector3) -> void:
	me.orders.by_hand = false
	me.orders.hold_gun = false
	me.orders.aim = at


## He saw his own round come down beside the target: the next guess is better.
func fell(hit: bool) -> void:
	wrong *= 0.7 if hit else 0.35
	on_target = minf(on_target, FIRST * float(trade.first) - 0.8)
