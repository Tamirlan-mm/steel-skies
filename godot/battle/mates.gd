class_name Mates extends RefCounted
## The men of a tank with people in it, in the seats that no person has taken: the commander
## looks out and calls, the gunner lays on what he is shown and fires on the word. A tank with
## nobody but them is a Bot's.

const EYES := 2.5            ## a man who is played wants to be told of what there is to see: his crew finds it sooner than the others do

signal said(text: String, tone: String, keys: Array, weight: int)

var me: Tank
var battle: Battle
var crew: Crew
var people: Array = []      ## who plays in this tank: Player, or whoever else has `seat`, `shown`, `away` and `able()`
var _slow := -99.0          ## when the gunner last asked for the hull to be turned
var _masked := -100.0
var _told := {}             ## enemy -> [when the commander last called him out, the hour he gave]
var _spoke := -100.0
var _order := 0.0           ## s an order to fire stands
var _called_for := false    ## the commander has named the round he wants


func _init(c: Crew, b: Battle) -> void:
	crew = c
	me = c.me
	c.rides = false
	battle = b


## The person in that seat, if he is at his work: who looks on from outside has left it to his men.
func at(s: Player.Seat) -> Variant:
	for p: Variant in people: if p.seat == s and not p.away and p.able(): return p
	return null


func tell(text: String, tone: String, keys: Array = [], weight := -1) -> void:
	if me == battle.own: battle.tell(text, tone, keys, weight)
	said.emit(text, tone, keys, weight)


## The bearing of a place as the crew calls it: the hull is the clock face, its bow twelve.
func hour(p: Vector3) -> int:
	var d := p - me.position
	return posmod(roundi(-wrapf(atan2(d.x, d.z) - me.heading(), -PI, PI) / (PI / 6.0)), 12)


## Who has the levers: the driver, and while no person sits there the first of the others.
func drives() -> Variant:
	for s: Player.Seat in [Player.Seat.DRIVER, Player.Seat.COMMANDER, Player.Seat.GUNNER, Player.Seat.RADIO, Player.Seat.LOADER]:
		var p: Variant = at(s)
		if p != null: return p
	return null


## What those who play from other machines ask of their seats (net/far_man.gd).
func _far_men() -> void:
	if me != battle.own:
		var o := me.orders
		o.throttle = 0.0
		o.steer = 0.0
		o.fire = false
		o.coax = false
		o.bow = false
		if me.loader != null: me.loader.sit(at(Player.Seat.LOADER) != null)
	for p: Variant in people: if p != battle.player: p.command()


func step(dt: float) -> void:
	if people.size() > 1 or me != battle.own: _far_men()
	if battle.over or not me.alive(): return
	var v := me.vitals
	_order = maxf(0.0, _order - dt)
	crew.head(dt)
	# the commander looks out unless a person does; buttoned up he sees half as well
	crew.watch(dt, EYES if v.staffed("commander") else 0.35 * EYES)
	var boss: Variant = at(Player.Seat.COMMANDER)
	var commands := boss != null
	if not commands and v.staffed("commander"):
		for f: Tank in crew.foes: _call_out(f)
	# a person loads: the commander names the round once the breech is empty
	if me.loader != null and me.loader.by_hand and me.loader.chamber == "" and me.loader.hands == "":
		if not _called_for and me.loader.spent > 0.7:
			_called_for = true
			var kind := "HE"
			for k: String in Spec.rounds(me.id): if k != "HE" and int(me.ammo[k]) > 0 and kind == "HE": kind = k
			tell("Командир: %s!" % Spec.ROUNDS[kind], "warn", ["want_" + Battle.spoken(kind)])
	else: _called_for = false
	var shown: Vector3 = boss.shown if commands else Vector3.INF
	crew.choose(shown)
	crew.guns(dt, at(Player.Seat.GUNNER) == null, at(Player.Seat.RADIO) == null)
	if at(Player.Seat.GUNNER) != null: return
	# the gunner lays on what he is shown; he fires on the commander's word
	var o := me.orders
	o.fire = false
	if not v.staffed("gunner"): return
	var on_him := crew.knows()
	if commands:
		on_him = on_him and shown != Vector3.INF and battle._off(shown, crew.foe.position, me) < 0.2
	if on_him:
		var ready := crew.lay(dt)
		if ready and (not commands or _order > 0.0):
			o.fire = true
			_order = 0.0
		if crew.masked > 2.0 and battle.clock - _masked > 12.0:
			_masked = battle.clock
			tell("Наводчик: орудием не достаю, смени место", "warn", ["masked"])
	elif shown != Vector3.INF: crew.point(shown)
	else: o.hold_gun = true
	# the Tigerfibel's own advice: a turret that slow is helped with the hull
	var far := me.to_go()
	if absf(far) > 0.7 and v.ok.traverse and battle.clock - _slow > 20.0:
		_slow = battle.clock
		tell("Наводчик: башне идти ещё %d с. Доверни корпус %s!" % [roundi(absf(far) / maxf(0.02, me.traverse_top())), "влево" if far > 0.0 else "вправо"], "warn", [])


## The commander calls out whom he has picked out, and again when that one has gone round.
func _call_out(f: Tank) -> void:
	var s: Crew.Sight = crew.sights[f]
	if s.known():
		var h := hour(f.position)
		var new_ := not _told.has(f)
		if not new_:
			var was: int = _told[f][1]
			if f != crew.foe or battle.clock - float(_told[f][0]) <= 14.0 or mini(posmod(h - was, 12), posmod(was - h, 12)) < 2: return
		elif battle.clock - _spoke < 2.5: return
		var far := crew.called(f)
		var one := "Цель" if not new_ else "Танк" if _told.is_empty() else "Ещё танк"
		tell("Командир: %s! На %s, метров %d" % [one, Battle.HOURS[h], far], "warn", ["target" if not new_ else "tiger_f" if f.id == "tiger" and battle._voice("tank") == "tank_f" else battle._voice("tank"), "h%d" % (h if h > 0 else 12), "d%d" % clampi(roundi(far / 100.0), 1, 10)])
		_told[f] = [battle.clock, h]
		_spoke = battle.clock
	elif _told.has(f) and s.noticed <= 0.0:
		_told.erase(f)
		if f.alive(): tell("Командир: потерял его из виду", "plain", ["lost"])


## The commander shows the gunner where to lay.
func show_place(p: Vector3) -> void:
	var h := hour(p)
	tell("Наводчик, на %s!" % Battle.HOURS[h], "plain", ["gunner", "h%d" % (h if h > 0 else 12)])


func order_fire() -> void:
	if _order <= 0.0: tell("Огонь!", "plain", ["fire"])
	_order = 8.0


## Where our round came down beside the enemy, for whoever is laying.
func fall(at_: Vector3) -> void:
	if battle.over: return
	var foe: Tank
	var least := 0.12
	for f: Tank in crew.foes:
		var a := battle._off(at_, f.position, me)
		if f.alive() and crew.sights[f].seen and a < least:
			least = a
			foe = f
	if foe == null: return
	var to := foe.position - me.position
	var far := Vector2(to.x, to.z).length()
	var n := Vector3(to.x, 0, to.z) / far
	var d := at_ - foe.position
	var along := d.dot(n)
	var aside := d.dot(Vector3(n.z, 0, -n.x))       # to the left, as he looks
	var words: PackedStringArray = []
	var keys: Array = []
	if absf(along) > 6.0:
		words.append("недолёт" if along < 0.0 else "перелёт")
		keys.append("short" if along < 0.0 else "over")
	if absf(aside) * far / maxf(20.0, far + along) > 2.5:
		words.append("левее" if aside > 0.0 else "правее")
		keys.append("left" if aside > 0.0 else "right")
	if words.is_empty():
		words.append("рядом")
		keys.append("close")
	tell(Battle.first_up(", ".join(words)), "plain", keys)
