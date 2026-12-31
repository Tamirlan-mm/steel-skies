class_name Vitals extends RefCounted
## The men and the machinery of one tank: what a round meets on its way through it, who is hurt
## and where, what is broken (Works) and what burns. All in the tank's own frame. The line of the
## round and of what it tears loose is followed through the parts as they stand in the tank
## (Anatomy), through each cartridge where it lies, and through the men limb by limb.
## How often men were hit, and where, is held against the counts of the war: tests/harm.gd.

signal event(kind: String, data: Dictionary)

const BY_IMPORTANCE := ["driver", "gunner", "loader", "commander", "radio"]
const MODULES := ["tracks", "breech", "engine", "transmission", "traverse", "elevation", "radiator", "barrel"]
const SWAP_TIME := 5.0        ## s to pull a dead man aside and get into his place, within the turret or within the hull
const SWAP_FAR := 9.0         ## and from the one into the other, past the gun and the floor of the turret: both by feel
const HULL := ["driver", "radio"]
const STUN := 15.0            ## s till a hand is steady again after a start (tests on pilots)
const FIRE_SMOTHER := 25.0
const FIRE_TICK := 3.0
const BLAST_PEN := 9.0
const DRESS := 18.0           ## s a neighbour needs to stop the blood
const BLEED := 0.005          ## of a man's strength in a second from a wound nobody has seen to
const STRANGE := 0.85         ## how well a man does another's work
const AUTO := {"tiger": 5}    ## charges of the extinguisher that looks after the engine by itself

## What is torn loose does not fly as one line but as a sheaf: this wide where it starts, and so
## much wider with every metre. The one number in here that is set by the counts of the war and by
## nothing else.
const SHEAF := [0.06, 0.42]
## in the head, the chest ...: how many a full blow kills, how many it puts out of the fight
const REGION := {"head": [0.50, 0.35], "chest": [0.45, 0.40], "belly": [0.30, 0.50], "arm": [0.03, 0.45], "leg": [0.06, 0.50]}
const LIMB := {"head": "голову", "chest": "грудь", "belly": "живот", "arm": "руку", "leg": "ногу", "burn": "ожоги"}

## How a part takes it: [what it is to Internals.RESIST, the share of that it takes out of the blow,
## the blow that breaks it for sure, the least chance, the kind of scar it shows]
const TAKES := {
	"engine": ["engine", 1.0, 10.0, 0.3, "engine"], "heads_l": ["engine", 0.4, 10.0, 0.3, "engine"], "heads_r": ["engine", 0.4, 10.0, 0.3, "engine"],
	"gearbox": ["transmission", 1.0, 10.0, 0.3, "transmission"], "clutch": ["transmission", 0.6, 14.0, 0.3, "transmission"], "steer_unit": ["transmission", 0.8, 12.0, 0.3, "transmission"],
	"steer_l": ["transmission", 0.5, 14.0, 0.3, "transmission"], "steer_r": ["transmission", 0.5, 14.0, 0.3, "transmission"],
	"final_l": ["transmission", 0.8, 24.0, 0.25, "transmission"], "final_r": ["transmission", 0.8, 24.0, 0.25, "transmission"],
	"brake_l": ["transmission", 0.4, 16.0, 0.3, "transmission"], "brake_r": ["transmission", 0.4, 16.0, 0.3, "transmission"],
	"shaft_rear": ["transmission", 0.4, 30.0, 0.15, "transmission"], "shaft_front": ["transmission", 0.4, 30.0, 0.15, "transmission"],
	"breech": ["breech", 1.0, 20.0, 0.2, "breech"], "cradle": ["breech", 0.8, 45.0, 0.1, "breech"], "recoil": ["traverse", 0.6, 14.0, 0.3, "breech"], "barrel": ["barrel", 1.0, 60.0, 0.1, ""],
	"ring": ["traverse", 1.0, 40.0, 0.1, "traverse"], "trav_gear": ["traverse", 1.0, 18.0, 0.35, "traverse"], "trav_power": ["traverse", 0.6, 12.0, 0.35, "traverse"],
	"elev": ["elevation", 0.6, 18.0, 0.35, "elevation"], "balance": ["elevation", 0.6, 14.0, 0.4, "elevation"],
	"water": ["radiator", 0.6, 6.0, 0.5, "radiator"], "fan_l": ["radiator", 0.6, 12.0, 0.3, "radiator"], "fan_r": ["radiator", 0.6, 12.0, 0.3, "radiator"], "oil": ["radiator", 0.6, 7.0, 0.5, "radiator"],
	"battery": ["fuel", 0.8, 8.0, 0.5, "engine"], "battery_l": ["fuel", 0.8, 8.0, 0.5, "engine"], "generator": ["fuel", 0.8, 12.0, 0.35, "engine"], "starter": ["fuel", 0.8, 14.0, 0.3, "engine"],
	"magneto_l": ["fuel", 0.3, 7.0, 0.5, "engine"], "magneto_r": ["fuel", 0.3, 7.0, 0.5, "engine"], "inject": ["fuel", 0.8, 8.0, 0.5, "engine"], "carbs": ["fuel", 0.5, 7.0, 0.5, "engine"],
	"station": ["barrel", 0.8, 50.0, 0.1, "transmission"], "wheel": ["barrel", 0.6, 25.0, 0.25, ""], "sprocket": ["barrel", 1.0, 60.0, 0.1, ""], "idler": ["barrel", 0.8, 50.0, 0.1, ""], "track": ["barrel", 0.4, 90.0, 0.1, ""],
	"coax": ["crew", 1.0, 10.0, 0.4, "breech"], "bow": ["crew", 1.0, 10.0, 0.4, "breech"], "radio": ["crew", 1.0, 5.0, 0.6, "radio"], "mg_ammo": ["crew", 0.6, 9.0, 0.4, "ammo"],
	"exhaust": ["radiator", 0.8, 12.0, 0.4, "radiator"], "air_start": ["radiator", 0.8, 10.0, 0.4, "radiator"], "lid": ["barrel", 0.6, 30.0, 0.15, ""],
}
const LIGHT := ["crew", 0.4, 6.0, 0.55, "board"]       ## wires, rods, pedals, glass and all the small things
## what hides a man from a charge that goes off
const SCREEN := ["engine", "heads_l", "heads_r", "gearbox", "steer_unit", "breech", "cradle"]

var spec: Dictionary
var rng: RandomNumberGenerator
var a: Anatomy
var works: Works
var alive := true
var holes := 0             ## rounds that came through
var exploded := false
var crew := {}          ## role -> 0..1, what is left of the man's strength; 0: nobody works there
var roles: Array
var swaps: Array = []   ## {from, to, t}
var gone := {}          ## role -> "dead": he was killed there; "down": he lives but is out of it; "left": he went to another's place
var wounds := {}        ## role -> [{limb, how: 1 light 2 bad}]
var blood := {}         ## role -> what he has lost of it, 0..1
var bleeds := {}        ## role -> he still does: how fast
var strain := {}        ## role -> the rest that ails him: gas, blows
var strange := {}       ## role -> true: he sits in another man's place
var aside: Array = []   ## those pulled out of their seats alive: {role, blood, bleeds}
var fallen := 0         ## killed, all told
var hurt_out := 0       ## wounded while they got out
var held := {}          ## role -> true: a person plays that man, and nobody but that person sends him anywhere
var patience := 0.0     ## s the crew wait for that person's word before they fill a place themselves
var _wait := 0.0
var ok := {}            ## the old, coarse names for what works: see `_sum`
var kit := {"repair": 3, "fpe": 1, "firstAid": 1, "smoke": 1}
var auto := 0
var burning := false
var burn_tick := 0.0
var smother := 0.0
var repairing := ""     ## the part they are at
var left := 0.0         ## s of work still to do on it
var speed := 0.0        ## the tank tells: a crew mends only what stands still
## What the last round did in here, step by step, for whoever wants to see it again. Written
## down on the way; it throws no dice and changes nothing.
var film := {}
var hands := 1.0        ## how well the men can work: fouled air takes it down
var fittings: Fittings  ## the sight, the glass, the lamps, the radio
var blaze_at := "bay"   ## and where
var blaze := 0.0        ## 0..1 how big the fire is, as Burn has it
var numb := 0.0         ## s for which nobody aboard can do anything yet: hands and feet do not obey after a blow
var _worn := 0.0        ## s for which the next blow finds them ready for it
var stun := 0.0         ## 0..1: a blow on the armour has knocked the wits out of them for a while

# what the crew and the machinery leave of the tank's abilities
var command := 1.0
var traverse := 0.0     ## 0..1 of what the drive gives
var pitch_speed := 0.0  ## 0..1 of what a fit gunner winds
var load_time := 8.0    ## s this round takes a fit loader
var fumble := 1.0        ## how much longer a frightened loader takes (Fear)
var reload_time := 0.0
var can_drive := true
var drive := 1.0
var _dress := 0.0
var _look := 0.0
var why := ""           ## what made the crew leave: "fire" "rack" "useless" "holes" "nerves" "men"
var _idle := 0.0        ## s the crew have sat in a tank that neither goes nor shoots
var _auto_t := 0.0

# what the tank tells
var within: Callable        ## is this place, in the hull's frame, still inside?
var wall: Callable          ## how far from there to the armour on the other side
var stand: Callable         ## how turret, gun and men stand: Anatomy.along
var rounds: Callable        ## the cartridges as they lie now: {a, b, r, kind, bin, cell}, hull frame
var spoil: Callable         ## that one is of no use any more
var hell: Callable          ## how the fire stands: {bay, room, burst}


func _init(s: Dictionary, r: RandomNumberGenerator) -> void:
	spec = s
	rng = r
	a = Anatomy.about(s)
	works = Works.new(s)
	works.news.connect(_on_news)
	roles = Internals.crew_of(s)
	fittings = Fittings.new(s)
	auto = AUTO.get("tiger" if works.tiger else "t34", 0)
	for role: String in roles:
		crew[role] = 1.0
		wounds[role] = []
	for k: String in kit: kit[k] = int(s.consumables.get(k, kit[k]))
	ok["ammoRack"] = true
	recount()


# ---- the men

## Those at work.
func men() -> int:
	var n := 0
	for r: String in roles: if crew[r] > 0.0: n += 1
	return n


func living() -> int:
	return men() + aside.size()


func fitness() -> float:
	var s := 0.0
	for r: String in roles: s += crew[r]
	return s / roles.size()


func _swap(field: String, seat: String) -> Dictionary:
	for s: Dictionary in swaps: if s[field] == seat: return s
	return {}


func staffed(role: String) -> bool:
	if not role in roles: return true
	return crew[role] > 0.0 and _swap("from", role).is_empty()


func seat_health(role: String) -> float:
	return crew.get(role, 1.0) if staffed(role) else 0.0


## How well he can do what needs these parts of him: 0..1.
func able(role: String, parts: Array) -> float:
	if not staffed(role): return 0.0
	var k := 0.85 if strange.get(role, false) else 1.0
	for w: Dictionary in wounds.get(role, []):
		var limb: String = w.limb
		if limb == "burn": k *= 0.85 if w.how == 1 else 0.55        # it is the hands and the face that burn
		elif limb in ["head", "chest", "belly"]: k *= 0.88 if w.how == 1 else 0.5
		elif limb in parts: k *= 0.82 if w.how == 1 else 0.45
	return maxf(0.12, k * (1.0 - 0.5 * float(blood.get(role, 0.0)) - 0.5 * float(strain.get(role, 0.0))))


func swap_left(s: Dictionary) -> float:
	return maxf(0.0, (1.0 - s.t) * _swap_time(s))


func _swap_time(s: Dictionary) -> float:
	return (SWAP_TIME if (s.from in HULL) == (s.to in HULL) else SWAP_FAR) * (1.0 + 0.6 * (1.0 - clampf(crew[s.from], 0, 1)))


## He gets up and goes to a place where nobody is left.
func move(from: String, to: String) -> bool:
	if not alive or crew.get(from, 0.0) <= 0.0 or crew.get(to, 1.0) > 0.0 or not _swap("from", from).is_empty(): return false
	var other := _swap("to", to)
	if not other.is_empty(): swaps.erase(other)
	swaps.append({"from": from, "to": to, "t": 0.0})
	event.emit("swap", {"from": from, "to": to})
	recount()
	return true


## He is on his way to another place: 0..1, or -1.
func moving(role: String) -> float:
	var s := _swap("from", role)
	return -1.0 if s.is_empty() else float(s.t)


## Somebody can put a round into the gun: the loader, or for want of him whoever else is in the turret.
func can_load() -> bool:
	return staffed("loader") or staffed("gunner") or staffed("commander")


func recount() -> void:
	command = (1.0 - 0.2 * (1.0 - able("commander", []))) * hands * (1.0 if works.talk else 0.93)
	var goes := works.trav_power or works.trav_hand
	if staffed("gunner"):
		var g := able("gunner", ["leg_l", "leg_r"] if works.trav_power and works.tiger else ["arm_l", "arm_r"])
		traverse = (0.55 + 0.45 * g if works.trav_power else 0.25 + 0.75 * g) * command * (1.0 if goes and works.jam < 2 else 0.0)
		pitch_speed = (0.35 + 0.65 * able("gunner", ["arm_l", "arm_r"])) * command * works.elev
	else:
		traverse = 0.0
		pitch_speed = 0.0
	reload_time = (load_time + works.load_more) / maxf(0.5, hands) * (1.0 / (0.25 + 0.75 * able("loader", ["arm_l", "arm_r", "leg_l", "leg_r"])) * fumble if staffed("loader") else 2.0)
	can_drive = alive and staffed("driver")
	drive = 0.45 + 0.55 * able("driver", ["arm_l", "arm_r", "leg_l", "leg_r"]) if can_drive else 0.0
	_sum()


## The coarse words the rest of the game knows a tank's state by.
func _sum() -> void:
	ok.tracks = works.side[0] and works.side[1]
	ok.engine = works.engine_ok and works.stall < INF
	ok.transmission = works.drive_ok
	ok.breech = works.gun_ok
	ok.barrel = not works.is_out("barrel")
	ok.traverse = works.jam == 0 and (works.trav_power or works.trav_hand)
	ok.elevation = works.elev > 0.0
	ok.radiator = works.water > 0.5 and works.cool > 0.4


func step(dt: float, orders: Orders) -> void:
	if not alive: return
	_wait = maxf(0.0, _wait - dt)
	stun = maxf(0.0, stun - dt / STUN)
	numb = maxf(0.0, numb - dt)
	_worn = maxf(0.0, _worn - dt)
	_bleed(dt)
	if not alive: return
	_plan_swaps()
	for s: Dictionary in swaps.duplicate():
		s.t += dt / _swap_time(s)
		if s.t >= 1.0:
			for of_: Dictionary in [crew, wounds, blood, bleeds, strain]:
				if of_.has(s.from): of_[s.to] = of_[s.from]
				else: of_.erase(s.to)
			crew[s.from] = 0.0
			wounds[s.from] = []
			for of_: Dictionary in [blood, bleeds, strain, strange]: of_.erase(s.from)
			strange[s.to] = true
			gone.erase(s.to)
			gone[s.from] = "left"
			swaps.erase(s)
			event.emit("swap_done", {"from": s.from, "to": s.to})
	_plan_swaps()
	recount()
	if not burning:
		for k: String in fittings.mend(dt, men()): event.emit("fitted", {"key": k, "what": fittings.of[k][0]})
	if orders.extinguish: use_extinguisher()
	if orders.first_aid: use_first_aid()
	_step_repair(dt)
	_step_fire(dt)
	if not alive: return
	_look -= dt
	if _look <= 0.0:
		_look = 0.5
		var news := works.fresh()
		if not news.is_empty(): event.emit("lost", {"losses": news})
	# a tank that neither goes nor shoots is a target: they get out
	_idle = _idle + dt if works.useless() else 0.0
	if _idle > (9.0 if held.is_empty() else 12.0): give_up("useless")


func _plan_swaps() -> void:
	for s: Dictionary in swaps.duplicate():
		if crew[s.from] <= 0.0 or crew[s.to] > 0.0: swaps.erase(s)
	if _wait > 0.0: return
	for i in BY_IMPORTANCE.size():
		var seat: String = BY_IMPORTANCE[i]
		if not seat in roles or crew[seat] > 0.0 or not _swap("to", seat).is_empty(): continue
		for k in range(BY_IMPORTANCE.size() - 1, i, -1):
			var r: String = BY_IMPORTANCE[k]
			if held.has(r) or not r in roles or crew[r] <= 0.0 or not _swap("from", r).is_empty(): continue
			swaps.append({"from": r, "to": seat, "t": 0.0})
			event.emit("swap", {"from": r, "to": seat})
			break


## What is left of him, out of all that ails him.
func _weigh(role: String) -> void:
	if crew.get(role, 0.0) <= 0.0: return
	var h := 1.0 - float(blood.get(role, 0.0)) - float(strain.get(role, 0.0))
	for w: Dictionary in wounds[role]: h -= 0.14 if w.how == 1 else 0.38
	crew[role] = clampf(h, 0.03, 1.0)


## Gas, or a blow: nothing one could bandage.
func hurt(role: String, amount: float) -> String:
	if not role in roles or crew[role] <= 0.0: return ""
	strain[role] = float(strain.get(role, 0.0)) + amount
	_weigh(role)
	if crew[role] > 0.1:
		recount()
		return "wounded"
	fall(role)
	return "down"


func kill_man(role: String) -> bool:
	if not role in roles or crew[role] <= 0.0: return false
	fallen += 1
	_empty(role, "dead")
	event.emit("killed", {"role": role})
	_after_loss()
	return true


## He lives, but there will be no more work from him in this fight.
func fall(role: String) -> void:
	if not role in roles or crew[role] <= 0.0: return
	aside.append({"role": role, "blood": blood.get(role, 0.0), "bleeds": bleeds.get(role, 0.0), "wounds": wounds[role]})
	_empty(role, "down")
	event.emit("down", {"role": role})
	_after_loss()


func _empty(role: String, how: String) -> void:
	crew[role] = 0.0
	wounds[role] = []
	for of_: Dictionary in [blood, bleeds, strain, strange]: of_.erase(role)
	gone[role] = how
	_wait = patience


func _after_loss() -> void:
	if men() <= 2:          # two men cannot fight a tank: they get out
		give_up("men")
		return
	_plan_swaps()
	recount()


func _some_man() -> String:
	var up: Array = roles.filter(func(r: String) -> bool: return crew[r] > 0.0)
	return "" if up.is_empty() else up[rng.randi_range(0, up.size() - 1)]


## Something has struck him there. `k`: 1 a full blow, less for a small splinter; `main`: the round
## itself. Returns "killed", "down" or "wounded".
func wound(role: String, limb: String, k: float, main := false) -> String:
	if crew.get(role, 0.0) <= 0.0: return ""
	var region := limb.get_slice("_", 0)
	var p: Array = REGION[region]
	var dice := rng.randf()
	var dead: float = (0.97 if region in ["head", "chest", "belly"] else 0.3) if main else float(p[0]) * pow(k, 1.5)
	if dice < dead:
		kill_man(role)
		return "killed"
	var bad: bool = main or dice < dead + float(p[1]) * (0.4 + 0.6 * k)
	wounds[role].append({"limb": limb, "how": 2 if bad else 1})
	if bad: bleeds[role] = float(bleeds.get(role, 0.0)) + BLEED
	_weigh(role)
	var worse: int = wounds[role].filter(func(w: Dictionary) -> bool: return w.how == 2).size()
	if bad and (worse > 1 or rng.randf() < {"head": 0.65, "chest": 0.55, "belly": 0.55}.get(region, 0.12)) or crew[role] <= 0.15:
		fall(role)
		return "down"
	recount()
	return "wounded"


## A bullet has found a man who had his head out.
func shot(role: String, limb: String) -> String:
	var got := wound(role, limb, 0.9)
	if got == "wounded": event.emit("shot", {"role": role})
	return got


func burn_man(role: String, bad: bool) -> void:
	if crew.get(role, 0.0) <= 0.0: return
	for w: Dictionary in wounds[role]:
		if w.limb != "burn": continue
		if w.how == 2 and bad:
			fall(role)
			return
		if w.how == 2 or not bad: return
		w.how = 2
		_weigh(role)
		recount()
		event.emit("burnt", {"role": role, "bad": true})
		return
	wounds[role].append({"limb": "burn", "how": 2 if bad else 1})
	_weigh(role)
	if crew[role] <= 0.15: fall(role)
	else:
		recount()
		event.emit("burnt", {"role": role, "bad": bad})


## What ails him, in words.
func ails(role: String) -> String:
	var out: PackedStringArray = []
	for w: Dictionary in wounds.get(role, []):
		var s: String = LIMB[(w.limb as String).get_slice("_", 0)]
		if w.limb == "burn": s = "ожоги" if w.how == 1 else "сильные ожоги"
		else: s = ("в " if w.how == 1 else "тяжело в ") + s
		if not s in out: out.append(s)
	for l: String in LIMB.values(): if "тяжело в " + l in out and "в " + l in out: out.remove_at(out.find("в " + l))
	return ", ".join(out)


func _bleed(dt: float) -> void:
	for r: String in bleeds.keys():
		blood[r] = float(blood.get(r, 0.0)) + float(bleeds[r]) * dt
		_weigh(r)
		if crew[r] <= 0.08: fall(r)
		if not alive: return
	for m: Dictionary in aside.duplicate():
		m.blood += float(m.bleeds) * dt
		if m.blood >= 1.0:
			aside.erase(m)
			fallen += 1
			if gone.get(m.role, "") == "down": gone[m.role] = "dead"
			event.emit("bled", {"role": m.role})
	# whoever sits next to him ties it off, when somebody has his hands free
	var worst := _bleeding()
	var who: String = worst.get("role", "")
	var free := roles.any(func(r: String) -> bool: return crew[r] > 0.35 and (r != who or not worst.man.is_empty()) and not held.has(r) and not bleeds.has(r) and moving(r) < 0.0)
	_dress = _dress + dt if who != "" and free and not burning else 0.0
	if _dress >= DRESS:
		_dress = 0.0
		_tie(worst)
		event.emit("tied", {"role": who, "lies": not worst.man.is_empty()})


## Who loses the most blood: {role, man}. `man`: he is one of those that lie aside, and somebody
## else may sit in his old place by now; empty: he is still at work. Nobody bleeds: {}.
func _bleeding() -> Dictionary:
	var who := {}
	var most := 0.0
	for r: String in bleeds: if bleeds[r] > most:
		most = bleeds[r]
		who = {"role": r, "man": {}}
	for m: Dictionary in aside: if float(m.bleeds) > most * 1.5:
		most = m.bleeds
		who = {"role": m.role, "man": m}
	return who


func _tie(who: Dictionary) -> void:
	if who.man.is_empty(): bleeds.erase(who.role)
	else: who.man.bleeds = 0.0


## They leave it, and for that reason.
func give_up(reason: String) -> void:
	if alive: why = reason
	destroy(false)


func destroy(blown: bool) -> void:
	if not alive: return
	alive = false
	if blown: why = "rack"
	exploded = blown
	var fire := burning
	burning = false
	repairing = ""
	swaps.clear()
	recount()
	event.emit("destroyed", {"exploded": blown})
	_flee(fire)


## They get out: 5 to 8 seconds, when the lid opens. Out of a fire not without burns; out of a
## burning ammunition rack not all of them; out of one that has burst none.
func _flee(fire: bool) -> void:
	var h: Dictionary = hell.call() if hell.is_valid() else {"room": 1.0 if exploded else 0.0, "burst": false}
	var hot := 1.0 if exploded else 0.55 if fire and blaze_at == "room" else 0.15 if fire else 0.0
	hot = maxf(hot, clampf(float(h.room), 0.0, 1.0) * 0.8)
	var dead: Array = []
	var hurt_: Array = []
	for r: String in roles:
		if crew[r] <= 0.0: continue
		var slow: float = 1.0 + (1.0 - float(crew[r])) + (0.8 if fast(r) else 0.0)
		if h.burst or rng.randf() < 0.17 * hot * slow or rng.randf() < 0.035:
			crew[r] = 0.0
			gone[r] = "dead"
			fallen += 1
			dead.append(r)
		elif rng.randf() < 0.55 * hot * slow or rng.randf() < 0.07:
			if wounds[r].is_empty(): hurt_out += 1
			wounds[r].append({"limb": "burn" if hot > 0.1 else "leg_l", "how": 2 if rng.randf() < 0.4 * hot else 1})
			hurt_.append(r)
	# those who lay wounded in there; another may have sat in the old place of one of them
	var left_: Array = []
	for m: Dictionary in aside.duplicate():
		if h.burst or rng.randf() < 0.05 + 0.45 * hot:
			aside.erase(m)
			fallen += 1
			if gone.get(m.role, "") == "down": gone[m.role] = "dead"
			left_.append(m.role)
	event.emit("fled", {"dead": dead, "lay": left_, "hurt": hurt_, "blown": exploded})


## His own lid does not open: he has to go out by another's.
func fast(role: String) -> bool:
	var lid: String = Hatches.BOOK["tiger" if works.tiger else "t34"].of.get(role, "")
	return lid == "" or lids_fast().has(lid)


func lids_fast() -> Array:
	return works.state.keys().filter(func(u: String) -> bool: return works.fn_of(u) == "lid" and a.units[u].size() > 2).map(func(u: String) -> String: return a.units[u][2])


## How the crew came out of it: [killed, hurt, unhurt].
func toll() -> Array:
	var dead := fallen
	var hurt_ := aside.size()
	var whole := 0
	for r: String in roles:
		if crew[r] <= 0.0: continue
		if wounds[r].is_empty() and float(strain.get(r, 0.0)) < 0.2: whole += 1
		else: hurt_ += 1
	return [dead, hurt_, whole]


## Another round has come in. A crew that is hit through and through and cannot move does not
## sit and wait for the next one; and one in ten left a tank that could still have fought.
func pierced() -> void:
	holes += 1
	if holes >= 3 and not works.can_go(): give_up("holes")
	elif held.is_empty() and men() < 5 and rng.randf() < 0.1: give_up("nerves")


## The blow of a round on the plates is felt by everyone inside, more when it came through.
func shaken(result: String, caliber: float) -> void:
	stun = minf(1.0, stun + {"ricochet": 0.08, "nonpen": 0.22, "pen": 0.7, "kill": 0.7}.get(result, 0.0) * clampf(caliber / 88.0, 0.3, 1.2))
	benumb(float(NUMB.get(result, 0.0)) * clampf(caliber / 88.0, 0.4, 1.2))


## Both sides, people and machines alike. Whoever is struck again soon after it is out for half the time only: rounds coming
## one upon the other must not keep a crew from ever doing anything.
const NUMB := {"ricochet": 0.5, "nonpen": 1.6, "pen": 4.0, "kill": 4.0}      ## s, by a round of 88 mm: my own measure

func benumb(secs: float) -> void:
	if secs <= 0.0: return
	numb = maxf(numb, secs * (0.5 if _worn > 0.0 else 1.0))
	_worn = numb + 7.0


## The coarse names, for what breaks something without a round: an engine run too hot, the tests.
func break_module(key: String) -> void:
	match key:
		"engine": works.seizing = 1.0
		"tracks": works.smash("track_l" if works.tiger else "track_lower_l")
		"transmission": works.smash("gearbox" if works.tiger else "gearbox_case")
		"breech": works.smash("breech_block" if works.tiger else "gun_breech_block")
		"barrel": works.smash("barrel" if works.tiger else "gun_barrel")
		"traverse": works.smash("trav_gearbox")
		"elevation": works.smash("elev_worm")
		"radiator": works.smash("radiator_l" if works.tiger else "cool_radiator_l")
	works.reckon()
	recount()


# ---- mending and fire

func repair_rate() -> float:
	if not alive: return 0.0
	var some := float(maxi(0, men() - swaps.size())) / roles.size()
	return (0.4 + 0.6 * some) * (1.0 if kit.repair > 0 else 0.45) * hands


func repair_seconds() -> float:
	var r := repair_rate()
	return left / r if repairing != "" and r > 0.02 else 0.0


func broken() -> Array:
	return MODULES.filter(func(k: String) -> bool: return not ok[k])


func _step_repair(dt: float) -> void:
	var job := works.job()
	if job == "" or burning:
		repairing = ""
		return
	if job != repairing:
		repairing = job
		left = works.job_time(job)
	left -= dt * repair_rate() * (1.0 if absf(speed) < 0.6 else 0.5)
	if left > 0.0: return
	var was: Array = works.losses().map(func(l: Dictionary) -> String: return l.key)
	works.mend(job)
	recount()
	if kit.repair > 0: kit.repair -= 1
	var now: Array = works.losses().map(func(l: Dictionary) -> String: return l.key)
	repairing = ""
	event.emit("repaired", {"unit": job, "keys": was.filter(func(k: String) -> bool: return not k in now)})
	works.fresh()


func ignite(seat := "bay") -> void:
	burning = true
	smother = 0.0
	burn_tick = 2.0
	_auto_t = 3.0
	event.emit("fire", {"seat": seat})


func use_extinguisher() -> bool:
	if not alive or not burning or kit.fpe <= 0: return false
	kit.fpe -= 1
	if blaze > 0.55:
		# one bottle does not put out a fire that has taken its room, it only holds it down
		smother = maxf(smother, 0.4)
		event.emit("fire_held", {})
		return true
	burning = false
	event.emit("fire_out", {})
	return true


## A proper dressing for the one who needs it most. It stops the blood and eases the pain; it does
## not give him his arm back.
func use_first_aid() -> String:
	if not alive or kit.firstAid <= 0: return ""
	var who := _bleeding()
	if who.is_empty():
		var h := 0.99
		for r: String in roles:
			if crew[r] > 0.0 and crew[r] < h and not wounds[r].is_empty():
				h = crew[r]
				who = {"role": r, "man": {}}
	if who.is_empty(): return ""
	kit.firstAid -= 1
	_tie(who)
	var worst: String = who.role
	if who.man.is_empty():
		wounds[worst] = wounds[worst].filter(func(w: Dictionary) -> bool: return w.how == 2)
		blood[worst] = float(blood.get(worst, 0.0)) * 0.5
		strain[worst] = 0.0
		_weigh(worst)
	recount()
	event.emit("healed", {"role": worst, "lies": not who.man.is_empty()})
	return worst


func _step_fire(dt: float) -> void:
	if not burning: return
	burn_tick -= dt
	var h: Dictionary = hell.call() if hell.is_valid() else {"room": 0.5 if blaze_at == "room" else 0.0, "bay": 0.5}
	if burn_tick <= 0.0:
		burn_tick = FIRE_TICK
		for r: String in roles:
			if alive and crew[r] > 0.0 and rng.randf() < 0.30 * float(h.room): burn_man(r, rng.randf() < 0.35)
		if not alive: return
		if blaze_at != "room" and rng.randf() < 0.2:
			# hoses and leads go first
			var soft: Array = a.of.keys().filter(func(u: String) -> bool: return a.units[u][0] in ["feed", "carbs", "inject_pipes", "magneto_l", "magneto_r", "water", "oil", "fan_l"])
			works.smash(soft[rng.randi_range(0, soft.size() - 1)])
			works.reckon()
	_auto_t -= dt
	if auto > 0 and _auto_t <= 0.0 and blaze_at != "room" and not works.dark:
		auto -= 1
		_auto_t = 7.0
		if blaze < 0.7 and rng.randf() < 0.35:
			burning = false
			event.emit("fire_out", {"auto": true})
			return
		event.emit("fire_held", {})
	var rate := (1.0 if absf(speed) < 1.2 else 0.22) * fitness()
	smother += dt / FIRE_SMOTHER * rate
	if smother >= 1.0:
		burning = false
		event.emit("fire_out", {})


func _on_news(kind: String, data: Dictionary) -> void:
	recount()
	event.emit(kind, data)


# ---- hits

func _stands(yaw: float) -> Dictionary:
	return stand.call() if stand.is_valid() else {"yaw": yaw}


## `hit`: {turret, zone, p, dir (frame of the part that was struck), hp, hdir (hull frame),
## yaw (turret), dist, pen_mul}. Returns {result, events, losses, impact, deflect?}.
func apply_hit(hit: Dictionary, shell: Dictionary) -> Dictionary:
	if not alive: return {"result": "dead", "events": [], "losses": [], "impact": 0.0}
	_open_film(shell.kind, shell.caliber)
	var was := ok.duplicate()
	var ev: Array = []
	var r := _strike(hit, shell, ev)
	r.events = ev
	return _sum_up(r, was)


## What it comes to, in the coarse words and in the exact ones.
func _sum_up(r: Dictionary, was: Dictionary) -> Dictionary:
	works.reckon()
	recount()
	for k: String in MODULES: if was[k] and not ok[k] and not k in r.events: r.events.append(k)
	r.losses = works.fresh()
	if not alive and r.result != "kill":
		r.events.append("crew_out")
		r.result = "kill"
	return r


func _strike(hit: Dictionary, shell: Dictionary, ev: Array) -> Dictionary:
	var fresh: bool = hit.pen_mul >= 1.0
	var kind: String = shell.kind
	_outer(hit, shell)
	if hit.zone == "gear":        # through the track and the wheels, and past the hull
		ev.append("nonpen")
		if kind == "HE" and fresh: return _overpressure(hit, shell, spec.armor.hull.side, ev)
		return {"result": "nonpen", "impact": 0.0}
	var s := Armour.solve(spec, hit.turret, hit.zone, hit.p, hit.dir, shell, hit.dist, rng.randf() * 2.0 - 1.0, hit.get("nl", Vector3.ZERO))
	kind = s.kind
	var skids: bool = s.ricochet > 0.0 and rng.randf() < s.ricochet
	if skids or s.eff_pen < s.eff_armor:
		var r := "ricochet" if skids else "nonpen"
		ev.append(r)
		var res := {"result": r}
		if kind == "HE" and fresh:
			res = _overpressure(hit, shell, s.eff_armor, ev)
			if res.result == "nonpen": res.result = r
		if res.result == r:
			_jolt(hit, float(shell.caliber) / 88.0 * (0.4 if skids else 1.0))
			if skids: res.deflect = _deflect(hit.dir, s.normal, s.impact)
		res.impact = s.impact
		return res
	ev.append("pen")
	var r := _inside(hit, s.eff_pen - s.eff_armor, kind, ev, shell.caliber)
	r.impact = s.impact
	return r


func _open_film(kind: String, caliber: float) -> void:
	film = {"kind": kind, "caliber": caliber, "rays": [], "hits": [], "near": [], "burst": false, "reach": 0.0, "before": record()}


## How everything stands, for the film.
func record() -> Dictionary:
	return {"crew": crew.duplicate(), "gone": gone.duplicate(), "wounds": wounds.duplicate(true), "ok": ok.duplicate(), "state": works.state.duplicate(), "burning": burning, "alive": alive}


## Where a skidding round goes, in the frame of the struck part, and what speed it keeps.
func _deflect(dir: Vector3, n: Vector3, impact: float) -> Dictionary:
	var d := dir - n * 2.0 * dir.dot(n)
	return {"dir": Tank.scatter(rng, d, 0.12), "energy": clampf(0.35 + (impact - 1.0) * 1.1, 0.3, 0.85)}


func _takes(fn: String) -> Array:
	if TAKES.has(fn): return TAKES[fn]
	return TAKES.get(fn.get_slice("_", 0), LIGHT) if fn.get_slice("_", 0) in ["station", "wheel", "sprocket", "idler", "track"] else LIGHT


## Does a blow like that break it? Some things are hurt before they are broken.
func _break(p: Anatomy.Part, e: float) -> bool:
	if p.fn == "fixture" or p.fn == "crew": return false
	var t := _takes(p.fn)
	if rng.randf() >= clampf(e / float(t[2]), t[3], 1.0): return false
	var half: float = {"clutch": 0.4, "breech": 0.35, "mains": 0.5, "slip": 0.5, "coax": 0.4, "bow": 0.4, "trav_power": 0.3, "elev": 0.35, "gear_lever": 0.4, "lid": 0.6}.get(p.fn, 0.0)
	if p.fn == "ring":
		if works.by.get("ring", 0): return false
		works.jam_ring(film.get("yaw", 0.0), rng, 1 if rng.randf() < 0.35 else 2, p.unit)
		return true
	var fit: String = a.units[p.unit][2] if a.units[p.unit].size() > 2 else ""
	if not works.smash(p.unit, 1 if rng.randf() < half else 2): return false
	match p.fn:
		"bottle":
			if p.unit == "fire_bottle_r": auto = 0          # that one puts itself out; nobody can carry it anywhere
			else: kit.fpe = maxi(0, kit.fpe - 1)
		"smoke": kit.smoke = maxi(0, kit.smoke - 1)
	if fit != "" and fittings.of.has(fit): fittings.smash(fit, film.get("news", []))
	return true


## What stands before the armour on its way: tracks, wheels, the exhaust, the aerial.
func _outer(hit: Dictionary, shell: Dictionary) -> void:
	film.yaw = hit.yaw
	film.news = []
	var way: Vector3 = hit.hdir
	var past: bool = hit.zone == "gear"
	var o: Vector3 = hit.hp if past else hit.hp - way * 2.6
	var e: float = shell.caliber
	var met := a.along(o - way * (0.4 if past else 0.0), way, 5.0 if past else 2.66, _stands(hit.yaw))
	for m: Array in met:
		var p: Anatomy.Part = m[1]
		if p.fn == "crew" or m[2] > 0.0 or e <= 0.0 or works.state.has(p.unit): continue
		if _break(p, e): film.hits.append({"key": p.unit, "kind": p.fn, "t": m[0], "at": o + way * (float(m[0]) - (0.4 if past else 0.0)), "energy": e, "out": true})
		e -= Internals.RESIST[_takes(p.fn)[0]] * float(_takes(p.fn)[1]) * 0.4
	if shell.kind != "HE": return
	# a high explosive round tears the track it goes off beside
	var reach := 0.25 + float(shell.caliber) * 0.0045
	for s: String in ["l", "r"]:
		var near := INF
		for p: Anatomy.Part in a.of["track_l" if works.tiger and s == "l" else "track_r" if works.tiger else "track_lower_" + s]: near = minf(near, maxf(0.0, p.mid.distance_to(hit.hp) - p.reach * 0.7))
		if near < reach and rng.randf() < 0.75 * (1.0 - near / reach) and works.smash("track_l" if works.tiger and s == "l" else "track_r" if works.tiger else "track_lower_" + s):
			film.hits.append({"key": "track_" + s if works.tiger else "track_lower_" + s, "kind": "track_" + s, "t": 0.0, "at": hit.hp, "energy": shell.caliber, "out": true})


## A round that stayed outside: the blow goes through the plate into what is bolted to it. `k` 1 for 88 mm.
func _jolt(hit: Dictionary, k: float) -> void:
	k = clampf(k, 0.1, 1.2)
	var st := _stands(hit.yaw)
	var news: Array = film.news
	for q: Array in [["ring", 0.28, 0.30], ["lid", 0.45, 0.25], ["trav_gear", 0.35, 0.12], ["final_l", 0.35, 0.10], ["final_r", 0.35, 0.10], ["cradle", 0.30, 0.06], ["recoil", 0.35, 0.08], ["elev", 0.35, 0.10], ["coax", 0.4, 0.12], ["bow", 0.35, 0.2], ["mains", 0.6, 0.08], ["slip", 0.6, 0.08], ["intercom", 0.7, 0.2], ["antenna", 0.8, 0.3]]:
		for u: String in a.of:
			if a.units[u][0] != q[0]: continue
			var near := INF
			for p: Anatomy.Part in a.of[u]: near = minf(near, maxf(0.0, a.into(p.frame, hit.hp, st).distance_to(p.mid) - p.reach * 0.6))
			if near >= q[1] or rng.randf() >= q[2] * k * (1.0 - near / float(q[1])): continue
			if q[0] == "ring": works.jam_ring(hit.yaw, rng, 1 if rng.randf() < 0.4 else 2, u)
			else: works.smash(u, 1 if q[0] in ["lid", "mains", "slip", "elev", "coax", "bow"] else 2)
			film.hits.append({"key": u, "kind": q[0], "d": near, "energy": 0.0, "blow": true})
			break
	news.append_array(fittings.shaken(hit.hp, hit.yaw, k))
	if not news.is_empty(): event.emit("broke", {"keys": news})


func _overpressure(hit: Dictionary, shell: Dictionary, armor: float, ev: Array) -> Dictionary:
	var pen := float(shell.get("splash", maxf(2.0, shell.caliber * 0.05))) * BLAST_PEN
	if pen >= armor:
		ev.append("overpressure")
		return _inside(hit, pen - armor, "HE", ev, shell.caliber)
	var shock := clampf((pen / armor - 0.4) * 1.2, 0.0, 0.55)
	if shock > 0.0 and rng.randf() < shock:
		var who := _some_man()
		if hurt(who, 0.3) != "":
			ev.append("man_wounded")
			if crew[who] > 0.0: event.emit("dazed", {"roles": [who]})
	return {"result": "nonpen", "impact": 0.0}


func _behind_armour(p: Vector3, _yaw: float) -> bool:
	return within.is_valid() and within.call(p)


## A line through the inside: all it meets while it has anything left, the men in their sheaf, the
## cartridges one by one.
func _ray(o: Vector3, d: Vector3, power: float, reach: float, st: Dictionary, main: bool, caliber: float) -> Array:
	var far := minf(reach, 9.0)
	if wall.is_valid(): far = minf(far, wall.call(o, d))
	var met := a.along(o, d, far, st, caliber * 0.0005 if main else float(SHEAF[0]), 0.03 if main else float(SHEAF[1]))
	for c: Dictionary in film.stock:
		var n := Anatomy.near(o, d, far, c.a, c.b)
		if n.y < float(c.r) + (caliber * 0.0004 if main else 0.0): met.append([maxf(0.0, n.x - c.r), c, 0.0])
	met.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
	var out: Array = []
	var left_ := power
	var his := {}
	var i: int = film.rays.size()
	for m: Array in met:
		if left_ <= 0.0: break
		var h := {"t": m[0], "energy": left_, "ray": i, "main": main, "gap": m[2]}
		if m[1] is Dictionary:
			h.merge({"key": m[1].bin, "kind": "ammo", "round": m[1]})
			left_ -= Internals.RESIST.ammo
		else:
			var p: Anatomy.Part = m[1]
			h.merge({"key": p.unit, "kind": p.fn, "part": p})
			if p.fn == "crew":
				var role := Anatomy.role_of(p.unit)
				var limb := Anatomy.limb_of(p.unit)
				if his.has(role):
					# the rest of the sheaf may strike him elsewhere besides
					h.also = his[role].also
					h.also[limb] = minf(m[2], h.also.get(limb, 1.0))
					if his[role].gap <= m[2]: continue
					out.erase(his[role])
				else:
					h.also = {limb: m[2]}
					if m[2] <= 0.0: left_ -= Internals.RESIST.crew
				his[role] = h
			elif m[2] <= 0.0: left_ -= Internals.RESIST[_takes(p.fn)[0]] * float(_takes(p.fn)[1]) * (0.0 if p.fn == "fixture" else 1.0)
		out.append(h)
	film.rays.append({"o": o, "d": d, "power": power, "far": far, "end": out[-1].t if left_ <= 0.0 and not out.is_empty() else far, "main": main})
	return out


func _inside(hit: Dictionary, budget: float, kind: String, ev: Array, caliber: float) -> Dictionary:
	var o: Vector3 = hit.hp
	var dir: Vector3 = hit.hdir
	var st := _stands(hit.yaw)
	var fuse: Array = Internals.FUSE.get(kind, [])
	var armed: bool = not fuse.is_empty() and budget > fuse[1]
	film.merge({"o": o, "dir": dir, "yaw": hit.yaw, "at": o, "stock": rounds.call() if rounds.is_valid() else [], "news": []}, true)
	var all := _ray(o + dir * 0.02, dir, budget, fuse[0] if armed else INF, st, true, caliber)
	var at := o
	var open_ := true
	if armed:
		at = o + dir * float(fuse[0])
		film.at = at
		film.burst = true
		open_ = _behind_armour(at, hit.yaw)       # else it went off outside again
		if open_ and kind == "APHE": ev.append("burst")
	if open_:
		var sp: Array = Internals.SPALL.get(kind, Internals.SPALL.AP)
		for d: Vector3 in Internals.cone(rng, dir, sp[0], sp[1]): all.append_array(_ray(at + d * 0.02, d, budget * sp[2], sp[3], st, false, caliber))
		if armed and Internals.FILLER.has(kind):
			var f: Array = Internals.FILLER[kind]
			var reach: float = f[0] + caliber * f[1]
			film.reach = reach
			film.near = _burst(at, reach, caliber * float(f[2]), f[3], st)
			all.append_array(film.near)
	return _wreck(all, ev, kind)


## What a charge that goes off at `p` reaches: the men it can see, and the small things close by.
func _burst(p: Vector3, reach: float, force: float, least: float, st: Dictionary) -> Array:
	var out: Array = []
	var bay: bool = in_bay(p)
	for role: String in roles:
		if crew[role] <= 0.0: continue
		var best: Anatomy.Part = null
		var d := INF
		for q: Anatomy.Part in a.body(role, st):
			var at := a.into(q.frame, p, st)
			var u := q.b - q.a
			var g := maxf(0.0, at.distance_to(q.a + u * clampf((at - q.a).dot(u) / maxf(1e-9, u.dot(u)), 0.0, 1.0)) - q.r)
			if g < d:
				d = g
				best = q
		if best == null or d >= reach: continue
		var e := force * (1.0 - d / reach)
		var to := a.back(best.frame, best.mid, st)
		if bay != in_bay(to): continue
		if e < least or _hidden(p, to, st): continue
		out.append({"key": best.unit, "kind": "crew", "part": best, "d": d, "energy": e, "gap": 0.0, "main": false})
	for u: String in a.of:
		if a.units[u][0] in ["crew", "fixture"] or _takes(a.units[u][0]) != LIGHT: continue
		var q: Anatomy.Part = a.of[u][0]
		var d := maxf(0.0, a.into(q.frame, p, st).distance_to(q.mid) - q.reach)
		if d < 0.3 + reach * 0.3 and bay == in_bay(a.back(q.frame, q.mid, st)): out.append({"key": u, "kind": q.fn, "part": q, "d": d, "energy": force * (1.0 - d / reach) * 0.4, "gap": 0.0, "main": false})
	return out


func _hidden(p: Vector3, to: Vector3, st: Dictionary) -> bool:
	for m: Array in a.along(p, (to - p).normalized(), p.distance_to(to) - 0.15, st): if m[1].fn in SCREEN and m[0] > 0.02: return true
	return false


## Behind the wall that divides the engine from the men?
func in_bay(p: Vector3) -> bool:
	return p.z < (-0.80 if works.tiger else -0.33) and p.y < float(spec.hull.trackH) + float(spec.hull.h)


## The place in the machinery where it went home.
func _scar(h: Dictionary) -> void:
	var p: Anatomy.Part = h.get("part")
	if p == null or p.fn == "crew": return
	var k: String = _takes(p.fn)[4]
	if k == "" or not h.has("ray") or p.fn in ["antenna", "smoke", "exhaust"]: return
	var r: Dictionary = film.rays[h.ray]
	var st := _stands(film.yaw)
	var turret := p.frame > 0
	var at: Vector3 = r.o + (r.d as Vector3) * (float(h.t) + 0.03)
	if p.fn == "fixture": k = "board"
	fittings.scar(a.into(mini(p.frame, 1), at, st), a.turned(mini(p.frame, 1), r.d, st), turret, {"engine": 0.34, "transmission": 0.30, "radiator": 0.30, "breech": 0.17, "fuel": 0.26, "ammo": 0.20}.get(k, 0.18), k)


func _wreck(hits: Array, ev: Array, kind: String) -> Dictionary:
	hits.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return x.energy > y.energy)
	var shown := {}
	var fire := 0.88          # the chance that nothing catches: there is always oil, paint and cloth about
	var seat := "bay"
	var men_hit := {}
	for h: Dictionary in hits:
		if not alive: break
		if h.kind == "crew":
			if h.gap > 0.0 and rng.randf() > 1.0 - float(h.gap) * 0.9: continue
			var role := Anatomy.role_of(h.key)
			if crew[role] <= 0.0: continue
			var k := clampf(float(h.energy) / 26.0, 0.2, 1.0)
			var limb := Anatomy.limb_of(h.key)
			men_hit[role] = wound(role, limb, k, h.main and h.gap < 0.5)
			for l: String in h.get("also", {}):
				if l != limb and crew[role] > 0.0 and rng.randf() < (1.0 - float(h.also[l])) * (1.0 if l == "head" else 0.5): men_hit[role] = wound(role, l, k * 0.3)
			_show(shown, h)
			continue
		if h.kind == "ammo":
			h.lit = _powder(h, kind)
			_show(shown, h, h.lit)
			if h.lit:
				ev.append("rack")
				film.hits.append_array(shown.values())
				_count_men(men_hit, ev)
				destroy(true)
				return {"result": "kill"}
			# it did not catch at once, but the powder lies spilt on the floor among hot steel
			if rng.randf() < 0.3: seat = "room"
			fire *= 0.85
			continue
		if h.gap > 0.0 and rng.randf() > 0.4: continue
		_scar(h)
		var p: Anatomy.Part = h.part
		if p.fn == "fixture": continue
		var broke := _break(p, h.energy)
		h.broke = broke
		if broke or h.gap <= 0.0: _show(shown, h)
		if p.fn.begins_with("tank_") and broke:
			fire *= 1.0 - 0.5
			if not in_bay(a.back(p.frame, p.mid, _stands(film.yaw))): seat = "room"
		elif broke:
			fire *= 1.0 - float({"carbs": 0.35, "feed": 0.30, "inject": 0.15, "inject_pipes": 0.20, "engine": 0.20, "heads_l": 0.15, "heads_r": 0.15, "oil": 0.15, "fuel_line": 0.30, "battery": 0.05, "battery_l": 0.05, "mains": 0.05, "exhaust": 0.04, "mg_ammo": 0.06, "gear_oil": 0.05}.get(p.fn, 0.0))
			if p.fn == "mg_ammo" and seat == "bay" and rng.randf() < 0.3: seat = "room"
			if p.fn == "engine" or p.fn.begins_with("heads"): works.knock_out()
	film.hits.append_array(shown.values())
	if not film.news.is_empty(): event.emit("broke", {"keys": film.news})
	if alive and not burning and rng.randf() > fire:
		ignite(seat)
		ev.append("fire")
	if alive and shown.is_empty() and rng.randf() < 0.2:
		# chips of paint and rivets
		var who := _some_man()
		men_hit[who] = wound(who, ["head", "arm_l", "arm_r", "leg_l", "leg_r"][rng.randi_range(0, 4)], 0.1)
	_count_men(men_hit, ev)
	if shown.is_empty() and men_hit.is_empty(): ev.append("nothing")
	return {"result": "pen" if alive else "kill"}


func _count_men(hit_: Dictionary, ev: Array) -> void:
	film.men = hit_
	for r: String in hit_: ev.append("man_killed" if hit_[r] == "killed" else "man_wounded")


## Kept for the film: of each part the hardest blow, of each man every place he was struck.
func _show(shown: Dictionary, h: Dictionary, sure := false) -> void:
	var q := h.duplicate()
	q.erase("part")
	if q.has("round"): q.merge({"a": q.round.a, "b": q.round.b})
	q.erase("round")
	if sure or not shown.has(h.key) or shown[h.key].energy < h.energy: shown[h.key] = q


## Through a cartridge: the powder in the case catches, or it is only spoiled. A blow on the shell
## in front of the case seldom does more.
func _powder(h: Dictionary, kind: String) -> bool:
	var c: Dictionary = h.round
	var r: Dictionary = film.rays[h.ray]
	var at: Vector3 = r.o + (r.d as Vector3) * float(h.t)
	var u: Vector3 = c.b - c.a
	var along_ := clampf((at - (c.a as Vector3)).dot(u) / maxf(1e-6, u.length()), 0.0, u.length())
	var base := 0.62 if kind == "APHE" or kind == "HE" else 0.45 if kind == "HEAT" else 0.5
	if along_ > a.case_len: base *= 0.15
	ok.ammoRack = false
	if rng.randf() < base * clampf(float(h.energy) / 60.0, 0.5 if h.main else 0.12, 1.0): return true
	if spoil.is_valid(): spoil.call(c)
	return false


## A charge that went off beside the tank. `p` in the hull frame, `radius` in metres.
func apply_blast(p: Vector3, radius: float) -> Dictionary:
	if not alive: return {"result": "dead", "events": [], "losses": []}
	var hull: Dictionary = spec.hull
	var c := Vector3(0, hull.trackH + hull.h * 0.5, 0)
	var travel := (c - p).normalized()
	var lie := travel.abs()
	var zone := "side"
	if lie.y >= lie.x and lie.y >= lie.z: zone = "top"
	elif lie.z >= lie.x: zone = "rear" if travel.z > 0 else "front"
	var half: float = lie.x * hull.w * 0.5 + lie.y * (hull.trackH + hull.h) * 0.5 + lie.z * absf(spec.hullBox[0 if travel.z > 0 else 1][2])
	var off := maxf(0.0, c.distance_to(p) - half)
	if off >= radius: return {"result": "none", "events": [], "losses": []}
	_open_film("HE", radius * 14.0)
	film.news = []
	var was := ok.duplicate()
	var k := 1.0 - off / radius
	var ev: Array = []
	# of the parts of that kind the one nearest to it
	var smash := func(fns: Array, chance: float) -> void:
		if rng.randf() >= chance: return
		var best := ""
		var near := INF
		for u: String in a.of:
			if not a.units[u][0] in fns or works.state.has(u): continue
			var d: float = (a.of[u][0] as Anatomy.Part).mid.distance_to(p)
			if d < near:
				near = d
				best = u
		if best != "": works.smash(best)
	var plate := Armour.face(spec, false, zone, Vector3.ZERO, travel, false)
	var wrap := acos(clampf(absf(travel.dot(plate.normal)), 0, 1)) * 0.5
	var face_a: float = plate.thickness / maxf(0.5, cos(wrap))
	var roof_a: float = spec.armor.hull.top
	var engulf := clampf(radius * 0.25 / (hull.trackH + hull.h) - 0.5, 0, 1)
	var wash := 1.0 if zone == "top" and travel.y < 0 else engulf * 0.7
	var pen := radius * BLAST_PEN * pow(k, 2.2)
	var through_roof := pen * wash - roof_a > pen - face_a
	var budget := pen * wash - roof_a if through_roof else pen - face_a
	var shock := clampf((pen * wash if through_roof else pen) / maxf(8.0, roof_a if through_roof else face_a), 0, 2)
	smash.call(["track_l", "track_r"], k * 1.7 - 0.12)
	smash.call(["water", "fan_l", "fan_r"], (k - 0.3) * 0.85)
	smash.call(["oil", "feed", "intake", "magneto_l", "magneto_r", "inject_pipes"], (k - 0.55) * 0.7)
	smash.call(["gear_lever", "final_l", "final_r"], (k - 0.65) * 0.5)
	if rng.randf() < (k - 0.5) * 0.4: works.jam_ring(float(_stands(0.0).yaw), rng, 1)
	smash.call(["antenna"], k)
	smash.call(["lamp"], k)
	var conc := clampf((shock - 0.5) * 0.55, 0, 0.7)
	var dazed: Array = []
	for r: String in roles:
		if not alive or crew[r] <= 0.0 or rng.randf() > conc: continue
		if hurt(r, 0.12 + shock * 0.28) != "": ev.append("man_wounded")
		if crew[r] > 0.0: dazed.append(r)
	if not dazed.is_empty(): event.emit("dazed", {"roles": dazed})
	var res := {"result": "pen"}
	if alive and budget >= 8.0:
		var h := {"hp": c + travel * -half, "hdir": Vector3.DOWN if through_roof else travel, "yaw": _stands(0.0).yaw}
		if through_roof: h.hp = Vector3(0, hull.trackH + hull.h, 0)
		res = _inside(h, budget, "HE", ev, radius * 14.0)
	else: res.result = ""
	res.events = ev
	res = _sum_up(res, was)
	if res.result == "": res.result = "none" if ev.is_empty() and res.losses.is_empty() else "damaged"
	return res
