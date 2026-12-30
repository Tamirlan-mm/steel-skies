class_name Fear extends RefCounted
## What each man of a tank has left of his nerve. It wears off with the first enemy tank they see, faster with
## every round that comes near, strikes or goes through and with every mate who falls; it comes back in the quiet, and
## when it is the other one who burns. A frightened man works worse: the loader fumbles, the gunner's hand shakes and he
## fires late, the commander sees less. And he can be heard: he shouts, swears and screams.
## Soldiers' own words are the source for what frightens and what helps (Drabkin's and Degen's talks); how much each
## thing weighs and how fast it passes nobody has measured: these figures are by feel.

## 0..1 put on every man in there by what happens to them
const BLOW := {"tank": 0.10, "tiger": 0.22, "near": 0.14, "ricochet": 0.18, "nonpen": 0.24, "blast": 0.20, "pen": 0.50, "kill": 0.60, "hurt": 0.14, "down": 0.24, "killed": 0.30, "fire": 0.45, "mate": 0.12, "stuck": 0.10, "bullets": 0.035}
const EASE := {"dead": 0.30, "hit": 0.06, "fire_out": 0.20, "word": 0.10}      ## what gives it back
const NERVE := {"new": 1.35, "": 1.0, "old": 0.62}      ## how hard it strikes men by how long they have been at it
const HALF := 38.0           ## s of quiet in which half of it passes
const LOUD := 0.35           ## from here on it is to be heard in his voice
const WILD := 0.65           ## and from here on he screams
const EVERY := [5.0, 11.0]   ## s between two such cries of a crew
const WORST := {"load": 0.45, "hand": 1.6, "late": 0.6, "eyes": 0.4}      ## at the very worst: loading takes that much longer, the cross wanders that much more...

var men := {}                ## role -> 0..1
var trade := ""
var _own := {}               ## role -> how easily this one is frightened
var _since := 99.0           ## s since something last frightened them
var _next := 0.0             ## s till one of them may cry out again
var _rng := RandomNumberGenerator.new()      # its own: the dice of the fight fall as they did


func setup(roles: Array, trade_: String, seed_: int) -> Fear:
	_rng.seed = seed_
	trade = trade_
	for r: String in roles:
		men[r] = 0.0
		_own[r] = _rng.randf_range(0.75, 1.3) * (0.8 if r == "commander" else 1.0)
	return self


## Something has happened to them; `k`: how near or how bad, `who`: to one of them alone.
func stir(what: String, k := 1.0, who := "") -> void:
	_since = 0.0
	for r: String in men:
		if who != "" and r != who: continue
		var add: float = float(BLOW[what]) * k * float(NERVE[trade]) * float(_own[r])
		men[r] = minf(1.0, men[r] + add * (1.0 - 0.35 * float(men[r])))
	# at a blow somebody cries out at once, not at the end of a pause
	if what in ["nonpen", "blast", "pen", "kill", "fire", "killed", "down"]: _next = minf(_next, 1.2)


func ease(what: String) -> void:
	for r: String in men: men[r] = maxf(0.0, men[r] - float(EASE[what]))


func step(dt: float) -> void:
	_since += dt
	_next = maxf(0.0, _next - dt)
	var k := pow(0.5, dt / HALF * clampf(_since / 4.0, 0.0, 1.0))
	for r: String in men: men[r] *= k


## He has gone over to another place, and takes it with him.
func move(from: String, to: String) -> void:
	if not men.has(from) or not men.has(to): return
	men[to] = men[from]
	_own[to] = _own[from]


func of(role: String) -> float:
	return men.get(role, 0.0)


## The worst off of these.
func most(roles: Array) -> float:
	var m := 0.0
	for r: String in roles: m = maxf(m, of(r))
	return m


## How much longer or worse a man's work goes: 1 when he is calm. A little fright costs nothing.
func toll(role: String, what: String) -> float:
	var f := clampf((of(role) - 0.15) / 0.85, 0.0, 1.0)
	return 1.0 + float(WORST[what]) * f * f * (3.0 - 2.0 * f)


## Whether one of these cries out now, and who: {} or {role, wild}. The more frightened, the likelier it is he.
func cry(roles: Array) -> Dictionary:
	if _next > 0.0 or roles.is_empty(): return {}
	var sum := 0.0
	for r: String in roles: sum += maxf(0.0, of(r) - LOUD)
	if sum <= 0.0: return {}
	_next = _rng.randf_range(EVERY[0], EVERY[1])
	var at := _rng.randf() * sum
	for r: String in roles:
		at -= maxf(0.0, of(r) - LOUD)
		if at <= 0.0: return {"role": r, "wild": of(r) >= WILD}
	return {}
