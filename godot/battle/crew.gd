class_name Crew extends RefCounted
## The eyes and the sight of one tank when no person sits there: a commander who has to
## notice before he can tell, and a gunner who judges the distance by eye, lays, and
## corrects by the fall of his own rounds. He never reads the true range.

const JUDGE := 0.13        ## share of the distance he is out by, one sigma: the better half of
						   ## crews at the ranges guess about ten per cent wrong
const HAND := 0.00035      ## rad, how still the cross lies on the target once he has settled
const BLIND := [1.0, 1.6, 9.0]   ## the same with the front glass cracked, and with the sight gone: he lays along the barrel
const FIRST := 2.6         ## s from seeing the target in the sight to the first shot
const ORDER := 4.0         ## s before that: the commander has picked him out, names him, and the gunner finds him
const SEARCH := 24.0       ## s they look about, on the average, till they pick out a tank that stands still in the
						   ## open 700 m off; some find him at once, others not for a minute. By feel, like all of these:
const SHUT := 0.6          ## what a commander finds through his slits, against one who has his head out: by feel too
const MG_FAR := 600.0      ## m to which a gunner tries for a head with his machine gun, and the man in the bow with his
const BOW_FAR := 350.0
const LOOK := 0.22         ## s between two looks for the same one
const SPARE := 300         ## rounds he keeps
const FLASH := 4.0         ## s a gun that has fired gives its place away

## How long they have been at it. The figures above are those of a crew that has learnt its trade; how
## much better old hands and how much worse men in their first fight are is by feel: nobody measured it.
const TRADE := {
	"new": {"look": 0.6, "judge": 1.6, "first": 1.6, "hand": 1.5},       ## men in their first fight
	"": {"look": 1.0, "judge": 1.0, "first": 1.0, "hand": 1.0},
	"old": {"look": 1.5, "judge": 0.6, "first": 0.75, "hand": 0.8},      ## three years of war in the same company
}

## How good the others are, as the player wants it: this comes on top of their trade.
const LEVEL := ["new", "", "old"]


static func skilled(trade_: String, level: int) -> Dictionary:
	var out: Dictionary = TRADE[trade_].duplicate()
	for k: String in out: out[k] *= float(TRADE[LEVEL[level]][k])
	return out


## What he knows of one of them.
class Sight:
	var seen := false          ## there is a clear line to him now
	var laid := false          ## and one from the sight: without it nobody can lay on him
	var hull := true           ## the hull can be laid on, not the turret alone
	var clear := 1.0           ## 0..1: how little stands before him
	var need := 1.0            ## how long it takes to find him, this time, against the average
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
var fear := Fear.new()
var rng := RandomNumberGenerator.new()
var _met := {}            ## those who have given them a fright by coming in sight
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
var rides := false         ## his commander stands in the hatch whenever he can (Bot); else only if he stood there before he had to duck
var down := 0.0            ## s he still keeps his head in
var prey := Vector3.INF    ## the head of one of theirs, which the machine guns are after
var _react := 0.0          ## s till he has understood that it is he who is shot at
var _out_again := false
var _off := 1.0            ## rad by which the gun is out
var _burst := 0.0
var _pause := 0.0
var _stray := Vector2.ZERO ## rad by which this burst goes astray
var _bursts := 0
var _look := 1.0           ## of how many of them he has yet to look for: the first one at once
var _next := 0
var _hand := Vector2.ZERO
var _hand_t := 0.0


func _init(tank: Tank, enemies: Array, b: Battle) -> void:
	me = tank
	foes = enemies
	if not enemies.is_empty(): foe = enemies[0]
	battle = b
	b.crews.append(self)
	rng.seed = randi()      # so that a fight started from a known seed can be run again
	fear.setup(me.vitals.roles, "", rng.seed ^ 0x5eed)      # no dice of its own out of the common ones
	for f: Tank in foes: _new_sight(f)
	wrong = _misjudge()


## One more of them has come.
func meet(f: Tank) -> void:
	if not f in foes: foes.append(f)
	if not sights.has(f): _new_sight(f)
	if foe == null: foe = f


func _new_sight(f: Tank) -> void:
	sights[f] = Sight.new()
	_luck(sights[f])


## Whoever searches a landscape finds what is in it after no fixed time: the odds are the same every second.
func _luck(s: Sight) -> void:
	s.need = clampf(-log(maxf(rng.randf(), 1e-4)), 0.3, 2.6)


func _misjudge() -> float:
	return clampf(rng.randfn(0.0, JUDGE * float(trade.judge)), -0.35, 0.35)


## Where the gunner's eye is: his sight looks out beside the gun.
func gunner_eye() -> Vector3:
	return me.gun_transform().origin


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
	sharp *= float(trade.look) / fear.toll("commander", "eyes")
	# he looks through the glass of the turret: what is crazed shows him nothing
	var glass := me.vitals.fittings
	if not me.hatches.out.get("commander", false): sharp *= SHUT * (1.0 - 0.7 * float(glass.count("glass")) / maxi(1, glass.many("glass")))
	# each of them is looked for every LOOK seconds, but not all in the same tick: a dozen at once stopped the picture
	_look += dt * foes.size() / LOOK
	var turns := mini(int(_look), foes.size())
	_look -= int(_look)
	var from := _next
	_next = (_next + turns) % maxi(1, foes.size())
	for i in foes.size():
		var f: Tank = foes[i]
		var s: Sight = sights[f]
		if posmod(i - from, foes.size()) < turns:
			s.clear = battle.clear(eye(), f) if f.alive() else 0.0
			s.hull = s.clear > 0.0 and battle.shown(eye(), middle(f)) > 0.0
			s.seen = s.clear > 0.0
			# the commander stands higher than the gunner sits: what he sees the man at the sight need not see
			s.laid = s.seen and (f != foe or battle.clear(gunner_eye(), f) > 0.0)
		if not f.alive():          # they see him go up, or his men run: nobody wastes a round on a wreck
			s.noticed = 0.0
			continue
		if not s.seen:
			if f == foe and s.noticed > 0.0 and s.noticed - dt * 0.05 <= 0.0: wrong = _misjudge()    # a new target, a new guess
			if s.noticed > 0.0 and s.noticed - dt * 0.05 <= 0.0: _luck(s)
			s.noticed = maxf(0.0, s.noticed - dt * 0.05)
			continue
		s.noticed = minf(1.0, s.noticed + finds(f, s) * sharp * dt)
		if s.noticed >= 1.0:
			s.last = f.position
			if not _met.has(f):
				_met[f] = true
				fear.stir("tiger" if f.id == "tiger" else "tank", clampf(700.0 / maxf(me.position.distance_to(f.position), 1.0), 0.5, 1.6))
	if not seen:
		on_target = maxf(0.0, on_target - dt * 2.0)
		masked = 0.0


## How much of the search for him one second is. What is far, half behind leaves or a bank, or off to the side
## of where they look is found late; what moves, sooner; what has just fired, almost at once.
func finds(f: Tank, s: Sight) -> float:
	if s.noticed >= 1.0: return 1.0
	var d := maxf(40.0, me.position.distance_to(f.position))
	var rate := minf(pow(700.0 / d, 1.5), 14.0) * (1.0 + 3.0 * clampf(absf(f.speed) / 4.0, 0.0, 1.0)) * s.clear
	var to := f.position - me.position
	var off := absf(wrapf(atan2(to.x, to.z) - me.heading() - me.turret_yaw, -PI, PI))
	if off > 1.05 and d > 120.0: rate *= 0.35
	if battle.clock - float(battle.flashed.get(f, -99.0)) < FLASH: rate *= 10.0
	# one of the others has him already, and says where
	for c: Crew in battle.crews: if c != self and c.me.team == me.team and c.me.alive() and c.sights.has(f) and c.sights[f].known():
		rate *= 2.0
		break
	return rate / (SEARCH * s.need)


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
		var still := HAND * float(trade.hand) * fear.toll("gunner", "hand")
		_hand = Vector2(rng.randfn(0.0, still), rng.randfn(0.0, still)) * float(BLIND[me.vitals.fittings.how("sight")]) * (1.0 + 6.0 * exp(-on_target / 1.5))
	# he puts the triangle on the target and holds off for its travel, all at the range he believes
	var speed := float(shell.speed)
	if prey != Vector3.INF:         # the breech is empty: meanwhile the machine gun beside the bore
		var m: Dictionary = me.spec.mgMounts.coax
		at = prey - me.gun_transform().basis * Vector3(m.x, m.y, 0.0)
		speed = float(Spec.mg(m.type).speed)
		guess = from.distance_to(at)
	var d := at + foe.linear_velocity * (guess / speed) - from
	var side := d.cross(Vector3.UP).normalized()
	o.by_hand = false
	o.hold_gun = false
	o.aim = from + (d.normalized() + side * _hand.x + Vector3.UP * _hand.y + (side * _stray.x + Vector3.UP * _stray.y if prey != Vector3.INF else Vector3.ZERO)) * guess
	var want := me.lay_solution(o.aim, speed)
	var off := Vector2(wrapf(want.yaw - me.turret_yaw, -PI, PI), want.pitch - me.gun_pitch).length()
	_off = off
	if off < 0.03: on_target += dt
	else: on_target = maxf(0.0, on_target - dt)
	# from the cupola one sees over a bank that the gun, half a metre lower, still points into
	var free: bool = sights[foe].laid and (off > 0.03 or absf(want.short) < 0.0015 and battle.clear_shot(me, at))
	masked = 0.0 if free else masked + dt
	# a turret that is stuck is laid by the driver with the whole tank: near enough has to do
	var fine := 0.0011 if me.vitals.works.jam == 0 and (me.vitals.works.trav_hand or me.vitals.works.trav_power) else maxf(0.0011, 0.8 / maxf(far, 1.0))
	return free and off < fine and on_target > FIRST * float(trade.first) * fear.toll("gunner", "late") and me.can_fire() and me.steady()


## The machine guns: while the big one is being loaded they go for a man who has his head out. The first burst lies
## wide and warns more than it hits, the next ones nearer: he sees where they strike. With nobody to be seen nothing is wasted on armour.
func guns(dt: float, coax := true, bow := true) -> void:
	var o := me.orders
	var on := _off < 0.004
	_off = 1.0                      # as long as nobody lays the gun is not on him
	if coax: o.coax = false
	if bow: o.bow = false
	prey = Vector3.INF
	_pause = maxf(0.0, _pause - dt)
	if not knows() or not foe.alive() or me.mg_ammo < SPARE or me.reload < 1.5: return
	var at := foe.head(gunner_eye())
	var far := me.position.distance_to(foe.position)
	if at == Vector3.INF or far > MG_FAR or not sights[foe].laid: return
	if _burst <= 0.0:
		if _pause > 0.0: return
		_burst = rng.randf_range(0.8, 1.7)
		_pause = _burst + rng.randf_range(1.0, 2.4) * (2.0 if _bursts < 1 else 1.0)
		_bursts += 1
		var wide := (0.0065 if _bursts < 2 else 0.0035 if _bursts < 4 else 0.0022) * float(trade.hand) * fear.toll("gunner", "hand")
		_stray = Vector2(rng.randfn(0.0, wide), rng.randfn(0.0, wide))
	_burst -= dt
	if coax and me.vitals.fittings.how("sight") < 2:
		prey = at
		o.coax = on and me.vitals.staffed("gunner")
	if bow and far < BOW_FAR and me.vitals.staffed("radio") and me.bow_dir(at) != Vector3.ZERO:
		var side := (at - me.position).cross(Vector3.UP).normalized()
		o.bow_aim = at + (side * _stray.y + Vector3.UP * _stray.x) * 1.5 * far
		o.bow = true


## Bullets about their ears: who is out ducks, and they look where it comes from.
func rained(by: Tank, hit: bool) -> void:
	if down <= 0.0 and me.hatches.out.get("commander", false) and _react <= 0.0: _react = rng.randf_range(0.4, 1.1)
	down = maxf(down, rng.randf_range(10.0, 20.0) if down <= 0.0 else 8.0)
	fear.stir("bullets", (1.0 if hit else 0.5) * clampf(1.6 - 3.0 * fear.most(me.vitals.roles), 0.0, 1.0))      # it wears on them, but it drives nobody mad
	if by == null or not sights.has(by) or sights[by].known(): return
	sights[by].noticed = minf(1.0, sights[by].noticed + 0.1)
	sights[by].last = by.position


## The commander and his hatch, while no person has his seat.
func head(dt: float) -> void:
	var h := me.hatches
	down = maxf(0.0, down - dt)
	if me.vitals.held.has("commander") or not me.vitals.staffed("commander"):
		_react = 0.0
		_out_again = false
		return
	var lid: String = h.of.commander
	if _react > 0.0:
		_react -= dt
		if _react > 0.0: return
	var dares := down <= 0.0 and fear.of("commander") < Fear.WILD and not me.vitals.burning
	if h.want[lid] > 0.0 and h.out.get("commander", false):
		if dares: return
		_out_again = true
		h.open("commander", false)
	elif dares and (rides or _out_again):
		h.open("commander", true)
		h.climb("commander", me.turret_yaw, me.gun_pitch)
		if h.out.get("commander", false): _out_again = false


## Turn the gun towards a place without a target in it.
func point(at: Vector3) -> void:
	me.orders.by_hand = false
	me.orders.hold_gun = false
	me.orders.aim = at


## He saw his own round come down beside the target: the next guess is better.
func fell(hit: bool) -> void:
	wrong *= 0.7 if hit else 0.35
	on_target = minf(on_target, FIRST * float(trade.first) - 0.8)
