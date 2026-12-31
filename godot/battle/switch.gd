class_name Switch extends Node
## In the campaign the player may go over into another tank of his side, at any moment: his own may be whole, on fire or
## lost. How often he may, he has said before the fight; the fewer, the more stars for a day that was won. Here are the
## choice, the short dark on the way, and the going over itself: the men of the new tank become his mates, a Bot takes over
## the old one with its men, its harm and its orders. What is seen of the choice: ui/battle/change_list.gd.

signal moved                     ## he sits in another tank: battle.own and battle.player are others now

const ALWAYS := -1               ## as often as he likes
const CHOICES := [0, 1, 2, 3, ALWAYS]      ## as they stand on the order (Menu.changes is the place in this row)
const STARS := [5, 4, 3, 2, 1]
const MOST := 5
const DARK := 0.35               ## s till it is quite black, and back
const SHUT := 0.25               ## s it stays so
const OFFER := 12.0              ## s the key is shown to him after a blow that asks for it
const SIDES := ["к северу", "к северо-востоку", "к востоку", "к юго-востоку", "к югу", "к юго-западу", "к западу", "к северо-западу"]

var battle: Battle
var allowed := 0
var used := 0
var open := false                ## the list is up
var list: Array[Tank] = []       ## what he can choose from: as it was when he asked, so that no number changes its tank
var mark := 0                    ## which of them the wheel stands on
var k := 0.0                     ## how dark it is, 0..1
var offer := 0.0                 ## s the key is still shown
var had: Array[Tank] = []        ## the tanks he has sat in
var _sits := {}                  ## tank -> where the man sits now who began the fight as its commander; null: he has no tank any more
var _to: Tank                    ## where he is going
var _shut := 0.0
var _fit := true
var _dead := false


func setup(b: Battle, many: int) -> Switch:
	battle = b
	allowed = many
	b.change = self
	had = [b.own]
	b.add_child(self)
	return self


static func stars(many: int) -> int:
	return STARS[CHOICES.find(many)]


## What a day has brought that ended so.
func earned(won: bool) -> int:
	return stars(allowed) if won else 0


## How often he still may; ALWAYS: no end of it.
func left() -> int:
	return ALWAYS if allowed == ALWAYS else allowed - used


func may() -> bool:
	return left() != 0 and not battle.over and _to == null


## The tanks of his side that are in the fight, the nearest first.
func others() -> Array[Tank]:
	var out: Array[Tank] = []
	for t: Tank in battle.friends: if t.alive() and not battle.mates.has(t): out.append(t)
	out.sort_custom(func(a: Tank, b: Tank) -> bool: return far(a) < far(b))
	return out


func far(t: Tank) -> float:
	return Vector2(t.position.x - battle.own.position.x, t.position.z - battle.own.position.z).length()


# ---- in words

static func times(n: int) -> String:
	return "%d %s" % [n, "раза" if n % 10 in [2, 3, 4] and not n % 100 in [12, 13, 14] else "раз"]


func words() -> String:
	return "сколько угодно раз" if left() == ALWAYS else "больше нельзя" if left() <= 0 else "ещё " + times(left())


## For the report: how often he did, and how often he could have.
func account() -> String:
	if allowed == 0: return "нельзя было"
	return ("ни разу" if used == 0 else times(used)) + (", без счета" if allowed == ALWAYS else " из %d" % allowed)


func name_of(t: Tank) -> String:
	var e: Roster.Entry = battle.made.find_key(t)
	return (e.name if e != null and e.name != "" else String(battle.views[t].NAME)) + (", твой прежний" if t in had else "")


func place_of(t: Tank) -> String:
	var d := t.position - battle.own.position
	return "%d м %s" % [int(snappedf(maxf(far(t), 10.0), 10.0)), SIDES[posmod(roundi(atan2(d.x, -d.z) / (PI / 4.0)), 8)]]


## What one hears of it over the radio: [words, how bad 0..2].
func state_of(t: Tank) -> Array:
	var v := t.vitals
	if not v.alive: return ["подбит", 2]
	if t.off: return ["ушёл", 2]
	if v.burning: return ["горит", 2]
	var out: PackedStringArray = []
	if not v.works.can_go(): out.append("не едет")
	if not v.works.gun_ok: out.append("не стреляет")
	if v.men() < v.roles.size(): out.append("экипаж %d из %d" % [v.men(), v.roles.size()])
	return ["цел", 0] if out.is_empty() else [", ".join(out), 1]


# ---- the choice

## True if the key was for this and for nothing else.
func input(e: InputEvent) -> bool:
	if _to != null: return e.is_action_pressed("change")
	if e.is_action_pressed("change"):
		if open: open = false
		else: ask()
		return true
	if not open: return false
	if e.is_action_pressed("ui_cancel"): open = false
	elif e.is_action_pressed("farther"): mark = posmod(mark - 1, list.size())
	elif e.is_action_pressed("nearer"): mark = posmod(mark + 1, list.size())
	elif e.is_action_pressed("again"): go(list[mark])
	elif e is InputEventKey and (e as InputEventKey).physical_keycode in range(KEY_1, KEY_9 + 1):
		var i := (e as InputEventKey).physical_keycode - KEY_1
		if e.is_pressed() and not e.is_echo() and i < list.size(): go(list[i])
	else: return false
	return true


func ask() -> void:
	var p := battle.player
	if battle.over or p.dead >= 0.0: return
	if left() == 0:
		battle.said.emit("По приказу ты воюешь в одном танке" if allowed == 0 else "Сменить танк больше нельзя: можно было %s" % times(allowed), "warn")
		return
	list = others()
	if list.is_empty():
		battle.said.emit("Пересесть не в кого: свои танки ещё в пути" if battle.coming[battle.own.team] > 0 else "Пересесть не в кого: своих танков в бою больше нет", "warn")
		return
	mark = 0
	offer = 0.0
	open = true


func go(t: Tank) -> void:
	if not may() or not t.alive() or not t in battle.friends: return
	open = false
	_to = t
	_shut = SHUT


func _physics_process(dt: float) -> void:
	offer = maxf(0.0, offer - dt)
	if battle.over or battle.player.dead >= 0.0:      # too late: it is decided, or he has been killed on the way
		open = false
		_to = null
	_ask_him()
	# whoever looks through a camera of his own just now, or at a film, is not torn away from it
	var elsewhere := battle.filming or battle.watcher != null and (battle.onlooker == null or battle.watcher != battle.onlooker.cam)
	if _to != null and not elsewhere:
		if not _to.alive():
			battle.said.emit("Поздно: этот танк уже потерян", "bad")
			_to = null
			return
		k = minf(1.0, k + dt / DARK)
		if k < 1.0: return
		over_to(_to)
		_to = null
	elif k > 0.0:
		_shut -= dt
		if _shut <= 0.0: k = maxf(0.0, k - dt / DARK)


## His tank goes or shoots no more, or the man he was is dead: he is reminded that there are others.
func _ask_him() -> void:
	var v := battle.own.vitals
	var fit := v.works.can_go() and v.works.gun_ok
	var dead := battle.player.dead >= 0.0
	if (_fit and not fit or _dead and not dead) and may() and not others().is_empty(): offer = OFFER
	_fit = fit
	_dead = dead


# ---- going over

## Where he sits now who commanded that tank when the fight began; null: nowhere.
func seat_of(t: Tank) -> Tank:
	return _sits.get(t, t)


## At once, without the dark. The player is made anew for the other tank: nothing of the old eyes, ears and hands stays.
func over_to(t: Tank) -> void:
	var b := battle
	var from := b.own
	var was := b.player
	used += 1
	b._tell_rest()
	# whoever led that one takes over ours, if there is anything to take over
	for q: Tank in b.tanks: if q != had[0] and seat_of(q) == t: _sits[q] = from if from.alive() else null
	if not t in had: had.append(t)
	_leave_seat(from, was)
	b.live_in(false)
	var place := b.friends.find(t)
	b.friends[place] = from
	b.own = t
	b.own_view = b.views[t]
	b.shells.ears = t
	var crew: Crew
	for q: Bot in b.bots.duplicate(): if q.me == t:
		place = q.place
		crew = q.crew
		b.bots.erase(q)
	var men: Mates = b.mates[from]
	b.mates.erase(from)
	if from.alive():
		var bot := Bot.new(from, b.foes, b, men.crew)
		bot.place = place
		if b.chapter != null: bot.told(b.chapter.goes_on(from))
		b.bots.append(bot)
	var o := t.orders
	for f: String in ["throttle", "steer"]: o.set(f, 0.0)
	for f: String in ["fire", "coax", "bow", "by_hand", "repair", "extinguish", "first_aid", "smoke"]: o.set(f, false)
	o.gear = 0
	b.crew = crew
	b.mates[t] = Mates.new(crew, b)
	_sit_down(t, was)
	b.mates[t].people = [b.player]
	b.live_in(true)
	b._his = ""
	b._his_film = {}
	b._doubt = 0.0
	b._near = -99.0
	b._lids.clear()
	if b.sound._hum != null and is_instance_valid(b.sound._hum): b.sound._hum.queue_free()
	b.sound._hum = null
	b.voices.hush()
	b.voices.wired = t.vitals.fittings.how("radio") == 0
	offer = 0.0
	_fit = t.vitals.works.can_go() and t.vitals.works.gun_ok
	_dead = false
	moved.emit()
	b.said.emit("Теперь твой танк: %s. Сменить можно %s" % [name_of(t).trim_suffix(", твой прежний"), words()] if left() != 0 else "Теперь твой танк: %s. Больше менять нельзя" % name_of(t).trim_suffix(", твой прежний"), "plain")


## He gets out: the men are left to themselves, nothing of his hands stays on the levers and at the breech.
func _leave_seat(from: Tank, was: Player) -> void:
	was.chart.put_down(true)
	for m: ShaderMaterial in was.chart._mats: was.view.inside_mats.erase(m)
	if was.view.loading != null: was.view.loading.arms = false
	var v := from.vitals
	v.held.clear()
	v.patience = 0.0
	if from.loader != null: from.loader.sit(false)
	if from.alive(): for r: String in from.hatches.of: from.hatches.open(r, false)
	var o := from.orders
	for f: String in ["throttle", "steer"]: o.set(f, 0.0)
	for f: String in ["fire", "coax", "bow", "by_hand", "hold_gun"]: o.set(f, false)
	o.gear = 0
	if battle._visited != null: battle._visited.set_inside(false)
	battle._visited = null
	was.view.set_inside(false)


## The place of its commander is his. If that one is dead he is one of the others, as after a death of his own.
func _sit_down(t: Tank, was: Player) -> void:
	var b := battle
	var h := t.hatches
	var lid: String = h.of.commander
	var stood: float = h.k[lid]
	var wanted: float = h.want[lid]
	var p := Player.new().setup(t, b.own_view, b)
	for f: String in ["sens", "jolt", "ring", "dazzle", "night"]: p.set(f, was.get(f))
	b.player = p
	b.add_child(p)
	b.move_child(p, was.get_index())
	# what he has drawn on his map goes with him
	p.chart.lay(was.chart.marks)
	p.chart.sees = was.chart.sees
	if lid in h.fast or not t.vitals.staffed("commander"):
		h.k[lid] = stood
		h.want[lid] = wanted
		h.out.commander = false
		p._settle(p.seat)
	if not t.vitals.staffed("commander"): p._another()
	var looker := b.onlooker
	b.onlooker = null
	b.watch_from(null)
	if looker != null: looker.queue_free()
	b.remove_child(was)
	was.queue_free()
