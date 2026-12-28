class_name Crew extends RefCounted
## The eyes and the sight of one tank when no person sits there: a commander who has to
## notice before he can tell, and a gunner who judges the distance by eye, lays, and
## corrects by the fall of his own rounds. He never reads the true range.

const JUDGE := 0.13        ## share of the distance he is out by, one sigma: the better half of
						   ## crews at the ranges guess about ten per cent wrong
const HAND := 0.00035      ## rad, how still the cross lies on the target once he has settled
const FIRST := 2.6         ## s from seeing the target in the sight to the first shot

var me: Tank
var foe: Tank
var battle: Battle
var rng := RandomNumberGenerator.new()
var seen := false          ## there is a clear line to him now
var noticed := 0.0         ## 0..1: he has been picked out
var last_seen := Vector3.INF
var on_target := 0.0       ## s the gunner has had him in the sight
var wrong := 0.0           ## the share by which he misjudges the range
var guess := 0.0           ## m he believes it is
var masked := 0.0          ## s the gun has pointed at him with a bank, a wall or a house in its way
var _look := 0.0
var _hull := true          ## the hull can be laid on, not the turret alone
var _hand := Vector2.ZERO
var _hand_t := 0.0


func _init(tank: Tank, enemy: Tank, b: Battle) -> void:
	me = tank
	foe = enemy
	battle = b
	b.crews.append(self)
	rng.seed = randi()      # so that a fight started from a known seed can be run again
	wrong = _misjudge()


func _misjudge() -> float:
	return clampf(rng.randfn(0.0, JUDGE), -0.3, 0.3)


func eye() -> Vector3:
	return me.turret_transform() * Vector3(0, 1.1, 0)


static func middle(t: Tank) -> Vector3:
	return t.position + t.basis.y * (float(t.spec.hull.trackH) + float(t.spec.hull.h) * 0.6)


func knows() -> bool:
	return seen and noticed >= 1.0


func watch(dt: float, sharp := 1.0) -> void:
	_look -= dt
	if _look <= 0.0:
		_look = 0.22
		_hull = foe.alive() and battle.sees(eye(), middle(foe))
		seen = _hull or foe.alive() and battle.sees(eye(), foe.turret_transform() * Vector3(0, 0.5, 0))
	if not seen:
		if noticed > 0.0 and noticed - dt * 0.05 <= 0.0: wrong = _misjudge()    # a new target, a new guess
		noticed = maxf(0.0, noticed - dt * 0.05)
		on_target = maxf(0.0, on_target - dt * 2.0)
		masked = 0.0
		return
	# a big thing that moves or fires is picked out sooner than one that sits still
	var d := me.position.distance_to(foe.position)
	var rate := clampf(420.0 / maxf(60.0, d), 0.25, 3.0) * (1.6 if absf(foe.speed) > 2.0 else 0.8) * sharp
	noticed = minf(1.0, noticed + rate * dt * 0.7)
	if noticed >= 1.0: last_seen = foe.position


## The distance as he would call it out.
func called() -> int:
	guess = me.position.distance_to(foe.position) * (1.0 + wrong)
	return int(snappedf(guess, 50.0 if guess < 1000.0 else 100.0))


## Lay on the enemy. True when the round may go.
func lay(dt: float) -> bool:
	var o := me.orders
	var shell: Dictionary = me.spec.shells[me.shell]
	var from := me.gun_transform().origin
	var at := middle(foe)
	if not _hull: at = foe.turret_transform() * Vector3(0, 0.45, 0)      # the turret alone shows
	var far := from.distance_to(at)
	guess = far * (1.0 + wrong)
	_hand_t -= dt
	if _hand_t <= 0.0:
		_hand_t = rng.randf_range(0.7, 1.3)
		_hand = Vector2(rng.randfn(0.0, HAND), rng.randfn(0.0, HAND)) * (1.0 + 6.0 * exp(-on_target / 1.5))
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
	return free and off < 0.0011 and on_target > FIRST and me.can_fire() and me.steady()


## Turn the gun towards a place without a target in it.
func point(at: Vector3) -> void:
	me.orders.by_hand = false
	me.orders.hold_gun = false
	me.orders.aim = at


## He saw his own round come down beside the target: the next guess is better.
func fell(hit: bool) -> void:
	wrong *= 0.7 if hit else 0.35
	on_target = minf(on_target, FIRST - 0.8)
