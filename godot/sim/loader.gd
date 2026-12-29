class_name Loader extends RefCounted
## The loader's work, step by step: the block drops, the case flies out, a cover is folded
## down, a round comes out of its place, goes into the chamber and the block snaps shut
## behind it. When no person does it the same steps follow the time the trials give.

signal did(what: String, at: Vector3)          ## at: in the hull's own frame

const MOUTH := Vector3(0, 2.215, 0.281)        ## middle of the breech's rear face, gun level
const SEAT := 0.252                            ## the base of a chambered round lies that far inside
const TAKE := 0.9                              ## s to draw a round out of a good place
## s more than from a good place, by the British trials on Tiger 131. A box beside the floor
## took 5.5, 7.7, 10.6 and 18.8 s from the top round to the bottom one, a good place in a rack
## 7 to 8. The farther back in a rack, the worse: the last ones took 24 s with the way to them.
const BOX := [-2.2, 0.0, 2.9, 11.1]
const RACK := [0.0, 1.5, 4.5, 9.5]
const LOW := 0.8                               ## s a row, for each one under the uppermost (by feel)
const UNDER := -1.3                            ## the box under the floor: 6.4 s, the hatch standing open
const RAM := 0.5
const ROUND := 0.87
const HANDED := 4.0                            ## s the driver needs to draw one out, turn and hold it back (a guess)
const STAND := Vector3(-0.55, 1.75, 0.10)      ## where he works, gun ahead
const PASS := Vector3(0.06, 1.43, 0.66)        ## the base of the round the driver holds out, over the gearbox

var tank: Tank
var racks: Stowage
var by_hand := false        ## a person does the work
var chamber := ""           ## what lies in the gun
var wedge := 1.0            ## 1 shut, 0 down
var shut := true
var hands := ""             ## what he carries
var from: Stowage.Cell      ## the place it came out of
var taking := 0.0           ## 1 when it has just been touched, 0 when it is in his arms
var draw := TAKE            ## s that takes
var ram := -1.0             ## 0..1 on its way into the chamber
var spent := INF            ## s since the empty case flew out
var next: Stowage.Cell
var passing: Stowage.Cell   ## the place by the driver a round is coming from
var passed := 0.0           ## 0..1 on its way back to the loader
var _ready := 0.0
var _step := 0


func _init(t: Tank) -> void:
	tank = t
	chamber = t.shell
	racks = _stow()


## The places for the rounds; a T-34 has its own (LoaderT34).
func _stow() -> Stowage:
	return Stowage.new(tank.ammo, chamber)


## Where a round's place is now, in the hull's own frame.
func where(c: Stowage.Cell) -> Transform3D:
	return c.at


## The mouth of the breech in the hull's own frame, wherever the turret has turned it.
func mouth(back := 0.0) -> Vector3:
	var up := Basis(Vector3.RIGHT, -tank.gun_pitch) * (MOUTH - Vector3(0, 2.215, 1.462) - Vector3(0, 0, back)) + Vector3(0, 2.215, 1.462)
	return Vector3(0, 0, 0.282) + Basis(Vector3.UP, tank.turret_yaw) * (up - Vector3(0, 0, 0.282))


func fired() -> void:
	chamber = ""
	_step = 0
	next = null


## The block goes down by itself as the gun runs home, and the case is thrown out.
func breech_open() -> void:
	shut = false
	spent = 0.0
	did.emit("breech_open", mouth())


func busy() -> bool:
	return taking > 0.0 or ram >= 0.0 or _ready > 0.0


func take(c: Stowage.Cell) -> bool:
	if hands != "" or busy() or c.kind == "" or not racks.loose(c): return false
	hands = c.kind
	from = c
	c.kind = ""
	racks.version += 1
	taking = 1.0
	# the man's own way there is in his time already; a person feels how deep it lies
	draw = TAKE + maxf(0.0, deep(c)) if by_hand else TAKE
	did.emit("take", where(c).origin)
	return true


func driver_free() -> bool:
	return tank.vitals.staffed("driver") and absf(tank.speed) < 0.4


## The driver draws a round out of the box beside him and holds it back over the gearbox.
func ask() -> bool:
	if passing != null or hands != "" or busy() or not driver_free(): return false
	for c: Stowage.Cell in racks.cells:
		if c.bin == "k" and c.kind != "" and racks.loose(c) and (passing == null or c.row > passing.row): passing = c
	if passing == null: return false
	passed = 0.0
	did.emit("ask", STAND)
	return true


func _handing(dt: float) -> void:
	if passing == null: return
	if passing.kind == "":
		passing = null
		return
	if passed < 1.0:
		if driver_free(): passed = minf(1.0, passed + dt / HANDED)
		return
	if not by_hand or hands != "" or busy(): return       # he holds it until the loader's arms are free
	hands = passing.kind
	passing.kind = ""
	from = Stowage.Cell.new()
	from.bin = "pass"
	from.at = Transform3D(Basis.IDENTITY, PASS)
	passing = null
	racks.version += 1
	taking = 1.0
	draw = TAKE
	did.emit("pass", PASS)


## Seconds more than from a good place that the round itself takes to come out.
func deep(c: Stowage.Cell) -> float:
	if Stowage.RACKS.has(c.bin): return RACK[c.col] + LOW * (3 - c.row)
	return BOX[3 - c.row] if Stowage.BOXES.has(c.bin) else 0.0


## And with the way to it: across the gun his mates pass it. The box under the floor and the
## one beside the driver were for filling up, not for the fight: he turns to them last. With
## the turret not at twelve he has to wait for it, which is a guess, as are the driver's times.
func extra(c: Stowage.Cell) -> float:
	if c.bin == "k": return HANDED + 1.0 if driver_free() else 14.0
	var g := Stowage.grip(c)
	if c.bin == "floor": return UNDER if Stowage.under(g, tank.turret_yaw) else 12.0
	var man := Stowage.MIDDLE + Basis(Vector3.UP, tank.turret_yaw) * (STAND - Stowage.MIDDLE)
	return deep(c) + maxf(0.0, Vector2(g.x - man.x, g.z - man.z).length() - 1.25) * 3.0


## What he goes by: the racks first, the boxes under their folded covers after them.
func _cost(c: Stowage.Cell) -> float:
	var s := extra(c) + Stowage.grip(c).distance_to(mouth(0.5)) * 0.3
	if Stowage.BOXES.has(c.bin): s += 4.0
	elif c.bin in ["floor", "k"]: s += 15.0
	return s


func put_back(c: Stowage.Cell) -> bool:
	if hands == "" or busy() or c == null: return false
	c.kind = hands
	hands = ""
	racks.version += 1
	did.emit("back", where(c).origin)
	return true


func load_gun() -> bool:
	if hands == "" or busy() or chamber != "" or wedge > 0.02: return false
	ram = 0.0
	did.emit("ram", mouth())
	return true


## Another kind is called for while the gun is still empty: he begins again.
func other() -> void:
	_step = 0
	next = null


func _take_over(person: bool) -> void:
	by_hand = person
	if person: return
	# the man himself goes on where the person left off
	if chamber == "":
		_step = 2 if hands != "" else 0
		if hands != "":
			tank.shell = hands
			tank.orders.shell = hands
		elif int(tank.ammo.get(tank.orders.shell, 0)) > 0: tank.shell = tank.orders.shell
		tank.reload = 2.0 if hands != "" else tank.vitals.reload_time
		tank.reload_total = maxf(tank.reload, 0.1)


func sit(person: bool) -> void:
	if person != by_hand and not tank.mirror: _take_over(person)


func step(dt: float) -> void:
	var v := tank.vitals
	racks.step(dt)
	_handing(dt)
	spent += dt
	wedge = move_toward(wedge, 1.0 if shut else 0.0, dt / 0.09)
	if not v.staffed("loader"): dt *= 0.5 if v.can_load() else 0.0
	elif by_hand: dt *= v.hands            # the man's own time has the foul air in it already
	taking = maxf(0.0, taking - dt / draw)
	if ram >= 0.0:
		ram += dt / RAM
		if ram >= 1.0:
			ram = -1.0
			chamber = hands
			hands = ""
			shut = true
			_ready = 0.35            # and his hand on the safety
			did.emit("block", mouth())
	elif _ready > 0.0:
		_ready = maxf(0.0, _ready - dt)
	if by_hand: _person()
	else: _man()


func _person() -> void:
	var loaded := chamber != "" and _ready <= 0.0
	if chamber != "": tank.shell = chamber
	var was := tank.reload
	tank.reload = 0.0 if loaded else 1.0
	tank.reload_total = 1.0
	if was > 0.0 and loaded: tank.event.emit("loaded", {"shell": chamber})


## The same work done by the man himself, spread over the time the tank gives him.
func _man() -> void:
	if tank.reload <= 0.0:
		# made ready from outside, or the last tenth of a second
		if chamber == "" and int(tank.ammo.get(tank.shell, 0)) > 0:
			if hands != "": chamber = hands
			elif next != null and next.kind == tank.shell: chamber = _out(next)
			else:
				var c := racks.nearest(tank.shell, _cost)
				chamber = tank.shell if c == null else _out(c)
			hands = ""
			ram = -1.0
			shut = true
		_step = 0
		return
	if chamber != "": return
	if hands != "" and hands != tank.shell and ram < 0.0:
		_away(hands)
		hands = ""
		_step = 0
	var gone := tank.reload_total - tank.reload
	match _step:
		0:
			if gone > maxf(0.8, tank.reload_total * 0.12):
				_step = 1
				next = racks.nearest(tank.shell, _cost)
				if next == null: return
				if racks.bins[next.bin].want < 1.0:
					racks.open(next.bin, true)
					did.emit("open", where(next).origin)
				var more := extra(next)
				if absf(more) > 0.3:
					tank.reload += more
					tank.reload_total += more
		1:
			if gone > tank.reload_total * 0.35 and _bared(next, gone):
				_step = 2
				if next == null or next.kind != tank.shell or not racks.loose(next): next = racks.nearest(tank.shell, _cost)
				if next == null or not take(next): hands = tank.shell
		2:
			if tank.reload < RAM + 0.1 and taking <= 0.0 and ram < 0.0:
				shut = false
				if load_gun(): _step = 3         # else the block is still on its way down


## Is the cover out of the way of his hand? The Tiger's always are by then.
func _bared(_c: Stowage.Cell, _gone: float) -> bool:
	return true


func _away(kind: String) -> void:
	for b: String in ["rf", "rr", "lr", "lf", "bf", "br", "gf", "gr", "floor", "k"]:
		var c := racks.room(b, kind)
		if c == null: continue
		c.kind = kind
		racks.version += 1
		return


## The first round of the fight, put into the gun before it began.
func lift(kind: String) -> String:
	var c := racks.nearest(kind, _cost)
	return _out(c) if c != null else ""


func _out(c: Stowage.Cell) -> String:
	var k := c.kind
	c.kind = ""
	racks.version += 1
	return k
