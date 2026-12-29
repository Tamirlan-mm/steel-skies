extends SceneTree
## People play together over a bad line, each in a process of his own: the whole way from the room through the fight
## and out of it, with main.gd as it is. Every process writes down what it sees and when; then they are compared
## with the host, whose word is the truth: how the tanks stood at the same tick, every shot, hit, penetration, death and
## fire in the same order with the same outcome, what went over the wire, how long a shot takes from the trigger to the eye.
##   godot --headless --path godot --script res://tests/online.gd -- <one|two|duel> <delay ms> <jitter ms> <loss %> <seconds> [guests=1] [late] [drop] [gone] [junk] [seats] [out=folder]
## one: all in one tank. two: together, a tank for each. duel: against each other. late: one more comes after 15 s.
## drop: the first guest falls out in the middle. gone: the host does. junk: the first guest also sends rubbish and
## asks for what is not his. dead: with drop or gone, without a word: the plug is pulled. seats: he changes his place in the middle.
## land: with all that grows and stands there; else on the bare land (tests/bare.gd), which is quicker and smaller.
## kill: after 6 s the first tank of the other side is shot at point-blank until it is dead.
## look: the first guest draws what he sees, a picture every few seconds into the folder (through xvfb, slow);
## seat=1..5: where the guests want to sit. paper (with seat=1): the first guest unfolds the map and asks the crew for its report.
## day (with tanks=3): as in the campaign, one tank comes later, one leaves the field, words and a task are sent. tanks=N: so many a side. dolls=N: so many more
## people who are nothing but a wire (a game takes two gigabytes): they sit down, say they are ready and move levers.
## ruin (with land): the host shoots houses and trees to pieces; whoever is there at the end, and whoever came late, has the same ruins.
## draws: what the first guest and the host pencil on the map has to be on everybody's sheet in that tank.
## Three more ways, each in one process, the others nothing but wires:
##   ... -- loads      a guest is still loading when the host calls the fight off, starts another, closes the room, puts him out
##   ... -- compare <folder> <guests> <seconds>     where nothing can be started from here (packs on Windows): host and guests are started by hand,
##                     host <one|two|duel> <port> <guests> <seconds> <folder>/0.log [flags], guest <...> <port> <i> <seconds> <folder>/<i>.log [flags]
##   ... -- leaves     at the host: who leaves with what in his hands, who never gets done with the loading, whose tank it is then
var bad := 0
var a: PackedStringArray
var out: FileAccess
var m: Node
var net: Online
var secs := 40.0
var t0 := 0
var flags: PackedStringArray = []


func _initialize() -> void:
	a = OS.get_cmdline_user_args()
	Engine.max_fps = 60
	if a[0] == "host": _host()
	elif a[0] == "guest": _guest()
	elif a[0] == "loads": _loads()
	elif a[0] == "leaves": _leaving()
	elif a[0] == "compare": _afterwards()
	else: _parent()


func _fault(s: String) -> void:
	bad += 1
	print("  <<< ", s)


func _wait_for(what: Callable, s: float) -> bool:
	var end := Time.get_ticks_msec() + int(s * 1000.0)
	while Time.get_ticks_msec() < end:
		if what.call(): return true
		await process_frame
	return false


# ---- the one that starts the others and compares

func _parent() -> void:
	flags = a.slice(5)
	var guests := 1
	var dir := OS.get_cache_dir().path_join("online_test")
	for f in flags:
		if f.begins_with("guests="): guests = int(f.get_slice("=", 1))
		if f.begins_with("out="): dir = f.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(dir)
	for f in DirAccess.get_files_at(dir): DirAccess.remove_absolute(dir.path_join(f))
	secs = float(a[4])
	var port := 28000 + (Time.get_ticks_usec() / 7 + OS.get_process_id() * 13) % 2000
	var pids: Array[int] = []
	var all := guests + (1 if "late" in flags else 0)
	pids.append(_start(["host", a[0], str(port), str(guests), a[4], dir.path_join("0.log")] + Array(flags)))
	for i in all:
		pids.append(OS.create_process("python3", [OS.get_environment("LOSSY") if OS.has_environment("LOSSY") else ProjectSettings.globalize_path("res://tests/lossy.py"), str(port + 100 + i), str(port), a[1], a[2], a[3], str(secs + 140.0)]))
		pids.append(_start(["guest", a[0], str(port + 100 + i), str(i + 1), a[4], dir.path_join("%d.log" % (i + 1))] + Array(flags) + (["comes_late"] if i >= guests else [])))
	print("%s: %s мс туда и обратно, ± %s, потери %s %%, гостей %d %s" % [a[0], a[1], a[2], a[3], all, " ".join(flags)])
	await _wait_for(func() -> bool: return range(all + 1).all(func(i: int) -> bool: return FileAccess.file_exists(dir.path_join("%d.log.done" % i))), secs + 100.0)
	for p in pids: if OS.is_process_running(p): OS.kill(p)
	_compare(dir, all)
	print("faults: %d" % bad)
	quit(1 if bad else 0)


func _afterwards() -> void:
	var n := int(a[2])
	await _wait_for(func() -> bool: return range(n + 1).all(func(i: int) -> bool: return FileAccess.file_exists(a[1].path_join("%d.log.done" % i))), float(a[3]) + 200.0)
	_compare(a[1], n)
	print("faults: %d" % bad)
	quit(mini(bad, 1))


func _start(args: Array) -> int:
	var draws: bool = "look" in flags and args[0] == "guest" and args[3] == "1"
	var words: Array = [OS.get_executable_path()] + (["--resolution", "800x450"] if draws else ["--headless"]) + ["--path", ProjectSettings.globalize_path("res://"), "--audio-driver", "Dummy", "--script", "res://tests/online.gd", "--"] + args
	return OS.create_process("bash", ["-c", "exec %s > '%s.txt' 2>&1 < /dev/null" % [" ".join(words.map(func(w: String) -> String: return "'%s'" % w)), args[5]]])


func _read(f: String) -> Dictionary:
	var o := {"poses": {}, "news": [], "notes": [], "stat": {}, "parts": {}}
	for line in FileAccess.get_file_as_string(f).split("\n", false):
		var q: Array = JSON.parse_string(line)
		match q[0]:
			"p": o.poses[q[1]] = q[2]
			"n": o.news.append(q.slice(1))
			"s": o.stat[q[1]] = q[2]
			"off": o.notes.append(["off", [q[1][0], q[1][1]], q[1][2]])
			"w": o.parts["%d %d %d" % [q[1], q[2], q[3]]] = q[4]
			_: o.notes.append(q)
	return o


func _compare(dir: String, guests: int) -> void:
	var truth := _read(dir.path_join("0.log"))
	for f in DirAccess.get_files_at(dir):
		if not f.ends_with(".txt"): continue
		var told := {}
		for line in FileAccess.get_file_as_string(dir.path_join(f)).split("\n"):
			if not "ERROR" in line or told.has(line) or "resources still in use" in line or "were leaked at exit" in line or "create an ENet host" in line: continue      # the last: another game has the usual port
			told[line] = true
			_fault("%s: %s" % [f, line.left(220)])
	for q: Array in truth.notes: if q[0] == "bad": _fault("хозяин: %s" % q[1])
	print("  хозяин: %s" % JSON.stringify(truth.stat))
	for i in range(1, guests + 1):
		var g := _read(dir.path_join("%d.log" % i))
		for q: Array in g.notes: if q[0] == "bad": _fault("гость %d: %s" % [i, q[1]])
		# the same tick here and there
		var worst := [0.0, 0.0, 0.0]
		var sum := 0.0
		var many := 0
		var all_: Array[float] = []
		var last: float = truth.poses.keys().max() if not truth.poses.is_empty() else 0.0
		for at: float in g.poses:
			if not truth.poses.has(floorf(at)) or not truth.poses.has(floorf(at) + 1.0) or at > last - 2.0: continue
			var k := at - floorf(at)
			var x: Array = truth.poses[floorf(at)]
			var y: Array = truth.poses[floorf(at) + 1.0]
			for t in mini(x.size(), g.poses[at].size()):
				var p := Vector3(x[t][0], x[t][1], x[t][2]).lerp(Vector3(y[t][0], y[t][1], y[t][2]), k)
				var off := p.distance_to(Vector3(g.poses[at][t][0], g.poses[at][t][1], g.poses[at][t][2])) * 1000.0
				all_.append(off)
				sum += off
				many += 1
				worst[0] = maxf(worst[0], off)
				for c in 2: worst[c + 1] = maxf(worst[c + 1], absf(wrapf(lerp_angle(x[t][3 + c], y[t][3 + c], k) - float(g.poses[at][t][3 + c]), -PI, PI)) * 1000.0)
		all_.sort()
		print("  гость %d: поз сверено %d, корпус в среднем %.2f мм, 99 %% %.2f, худшее %.1f мм; башня до %.2f, орудие до %.2f тысячных" % [i, many, sum / maxi(1, many), all_[int(all_.size() * 0.99)] if many else 0.0, worst[0], worst[1], worst[2]])
		if many < 100: _fault("гость %d почти ничего не видел" % i)
		if many and all_[int(all_.size() * 0.99)] > 40.0: _fault("танки стоят не там")
		# the state of men and works: what changes by the tick may be a little behind, no more
		var same := {}
		for k: String in g.parts:
			if not truth.parts.has(k): continue
			var part: String = TankCode.Part.keys()[int(k.get_slice(" ", 2))]
			if int(k.get_slice(" ", 2)) >= TankCode.FEW and int(k.get_slice(" ", 1)) != int(g.stat.get("tank", -1)): continue
			var q: Array = same.get_or_add(part, [0, 0, 0])
			q[0] += 1
			if g.parts[k] == truth.parts[k]: q[1] += 1
			else: q[2] = maxi(q[2], _unlike(g.parts[k], truth.parts[k]))
		print("  гость %d: состояние (сверено, совпало до байта, больше всего разных байтов): %s" % [i, JSON.stringify(same)])
		var went: Array = truth.notes.filter(func(q: Array) -> bool: return q[0] == "off")
		var left: Array = g.notes.filter(func(q: Array) -> bool: return q[0] == "off")
		if went.size() != left.size() or range(went.size()).any(func(k: int) -> bool: return went[k][1] != left[k][1] or absf(went[k][2] - left[k][2]) > 3.0): _fault("гость %d: кто пришёл и ушёл: %s, а у него %s" % [i, went, left])
		if not went.is_empty(): print("  гость %d: пришли и ушли: %s" % [i, left])
		# what happened, in its order
		var from: int = g.stat.get("from", 0)
		var to: int = g.stat.get("to", 1 << 30)
		var own: int = g.stat.get("tank", -1)
		var here: Array = truth.news.filter(func(q: Array) -> bool: return q[0] > from and q[0] <= to and (q[2] < 0 or q[2] == own))
		var there: Array = g.news.filter(func(q: Array) -> bool: return q[0] <= to)
		# what happened a tick or two before he began to write, and was told just after that
		for q: Array in truth.news: if q[0] <= from and q[0] > from - 5 and not there.is_empty() and there[0][0] <= from + 2 and there[0][1] == q[1]: there.pop_front()
		var n := mini(here.size(), there.size())
		var kinds := {}
		for q: Array in here: kinds[q[1].get_slice(" ", 0)] = int(kinds.get(q[1].get_slice(" ", 0), 0)) + 1
		for k in n:
			if here[k][1] == there[k][1]: continue
			_fault("гость %d, событие %d: у хозяина «%s» (%d), у него «%s» (%d)" % [i, k, here[k][1], here[k][0], there[k][1], there[k][0]])
			break
		if absi(here.size() - there.size()) > 0: _fault("гость %d: событий %d, у хозяина %d" % [i, there.size(), here.size()])
		print("  гость %d: событий %d %s" % [i, n, JSON.stringify(kinds)])
		print("  гость %d: %s" % [i, JSON.stringify(g.stat)])
		if truth.stat.has("sheet") and (g.stat.get("sheet") != truth.stat.sheet or int(truth.stat.sheet[0]) < 5): _fault("гость %d: на карте %s, у хозяина %s" % [i, g.stat.get("sheet"), truth.stat.sheet])
		if truth.stat.has("wrecks") and (g.stat.get("wrecks") != truth.stat.wrecks or int(truth.stat.wrecks[0]) < 5): _fault("гость %d: развалины %s, у хозяина %s" % [i, g.stat.get("wrecks"), truth.stat.wrecks])
		if float(g.stat.get("kb_s", 0.0)) > 60.0: _fault("слишком много байтов")


static func _unlike(p: String, q: String) -> int:
	var n := absi(p.length() - q.length()) / 2
	for i in range(0, mini(p.length(), q.length()), 2): if p.substr(i, 2) != q.substr(i, 2): n += 1
	return n


# ---- what every one of them does

## One round more at the houses, and every third at a tree.
func _knock(b: Battle, n: int) -> void:
	var sc := b.world.scenery
	var type := "HE" if n % 4 else "AP"
	var at := Vector3.ZERO
	if n % 3 == 0:
		var t: Scenery.Stem = sc.trees[(n * 37) % sc.trees.size()]
		at = t.pos + Vector3.UP * 1.4
		type = "AP"
	else:
		var h := sc.houses[int(n / 12.0) % sc.houses.size()]
		at = h.at * Vector3(h.foot.get_center().x, 1.5, h.foot.get_center().y)
	var spec: Dictionary = Spec.of("tiger")
	b.shells.fire({"pos": at + Vector3(9.0, 1.5, 0.5), "dir": Vector3(-9.0, -1.5, -0.5).normalized(), "shell": spec.shells[type], "type": type, "shooter": b.own})


## [wounds, houses by their state, heaps, trees down, stumps' heights]
static func _wrecks(b: Battle) -> Array:
	var sc := b.world.scenery
	var high := 0.0
	var many := 0
	for t: Scenery.Stem in sc.trees:
		if t.up: continue
		many += 1
		high += t.stump
	return [sc.wounds.size(), JSON.stringify(sc.houses.map(func(h: Scenery.House) -> int: return h.stage)), b.world.ground.heaps.size(), many, snappedf(high, 0.1)]


func _say(q: Array) -> void:
	out.store_line(JSON.stringify(q))


func _note(kind: String, what: Variant) -> void:
	_say([kind, what])
	out.flush()


func _open() -> void:
	out = FileAccess.open(a[5], FileAccess.WRITE)
	secs = float(a[4])
	flags = a.slice(6)


func _flag(k: String) -> int:
	for f in flags: if f.begins_with(k + "="): return int(f.get_slice("=", 1))
	return 0


func _done() -> void:
	for l in _dolls: l.close()
	out.close()
	FileAccess.open(a[5] + ".done", FileAccess.WRITE).close()
	quit()


## Out of the game, politely or (dead) as if the plug had been pulled.
func _leaves() -> void:
	if not "dead" in flags:
		_done()
		return
	out.close()
	FileAccess.open(a[5] + ".done", FileAccess.WRITE).close()
	OS.kill(OS.get_process_id())


## `whole`: with the rehearsal behind the folder, which else only a window has: many frames in which something may come.
func _game(whole := false) -> void:
	Port.mute = true           # no router is asked, nobody called outside this machine
	Finder.near = true
	if whole:
		var g := GDScript.new()
		g.source_code = FileAccess.get_file_as_string("res://main.gd")
		for q: Array in [["if rehearsal and DisplayServer.get_name() != \"headless\": await", "if rehearsal: await"], ["not T34View.has_inside()", "(has_meta(\"no_t34\") or not T34View.has_inside())"]]:
			if not q[0] in g.source_code: _fault("main.gd уже другой: %s" % q[0])
			g.source_code = g.source_code.replace(q[0], q[1])
		g.reload()
		m = g.new()
	else: m = load("res://main.gd").new()
	m.rehearsal = whole
	if not "land" in flags and not ("look" in flags and a[0] == "guest"): m.land = load("res://tests/bare.gd")
	root.add_child(m)
	await _wait_for(func() -> bool: return m.desk != null and not m._busy, 60.0)
	net = m.net


## Out of the fight and back at the table.
func _home() -> bool:
	return not m._busy and m.battle == null and m.table.scene != "wait"


## The tick that is shown here.
func _tick() -> float:
	return net.host.tick if net.host != null else net.guest.view if net.guest != null else -1.0      # it runs on for some frames after the end


func _index(t: Variant) -> int:
	return m.battle.tanks.find(t)


## Writes down everything this game sees.
func _watch() -> void:
	var b: Battle = m.battle
	# before Battle hears of it: what it does then (the crew gives up) comes after the blow
	var others := b.shells.impact.get_connections()
	for q: Dictionary in others: b.shells.impact.disconnect(q.callable)
	b.shells.impact.connect(func(kind: String, i: Dictionary) -> void:
		var res: String = i.result.result if i.has("result") else ""
		var film: Dictionary = i.target.vitals.film if i.has("target") else {}
		_say(["n", floori(_tick()), "%s %d>%d %s %.1f %.1f %s %d/%d" % [kind, _index(i.shell.shooter), _index(i.get("target")), res, i.point.x, i.point.z, i.shell.type, film.get("rays", []).size(), film.get("hits", []).size()], -1]))
	for q: Dictionary in others: b.shells.impact.connect(q.callable)
	for t: Tank in b.tanks:
		var n := _index(t)
		t.fired.connect(func(r: Dictionary) -> void: _say(["n", floori(_tick()), "fired %d %s %.1f" % [n, r.type, r.pos.x], -1]))
		t.event.connect(func(kind: String, _d: Dictionary) -> void: _say(["n", floori(_tick()), "event %d %s" % [n, kind], n if kind in Host.PRIVATE else -1]))
	b.ended.connect(func(won: bool) -> void: _note("s2", won))
	b.said.connect(func(text: String, _tone: String) -> void: if text.begins_with("День: "): _say(["n", floori(_tick()), "line " + text, -1]))
	var away := {}
	for t: Tank in b.tanks: away[t] = t.off
	var late := func(_dt: float) -> void:
		if net.battle == null: return
		var row: Array = []
		for t: Tank in b.tanks:
			row.append([t.position.x, t.position.y, t.position.z, t.turret_yaw, t.gun_pitch])
			if t.off != away.get(t, false): _note("off", [_index(t), t.off, floori(_tick())])
			away[t] = t.off
		if net.host != null and net.host.on: _say(["p", net.host.tick, row])
		elif net.guest != null and net.guest.on and Engine.get_physics_frames() % 7 == 0: _say(["p", net.guest.view, row])
		# what is broken, burning, open, loaded: now and then all of it
		var now := floori(_tick())
		if now / PARTS_EVERY == _looked or not (net.host if net.host != null else net.guest).on: return
		_looked = now / PARTS_EVERY
		for t: Tank in b.tanks: for i in TankCode.PARTS: _say(["w", _looked, _index(t), i, TankCode.part_of(t, i).hex_encode()])
	# after the tanks have been set down for this tick, before the next one
	b.add_child(Beat.of(late, 50))
	var hands := Beat.of(_hands, 0)
	b.add_child(hands)
	b.move_child(hands, 0)


var _seen := 0
const PARTS_EVERY := 180
var _looked := -1
var _pulled := 0
var _took: Array = []


## Whoever this is does his work: drives at the enemy, lays, fires.
func _hands(_dt: float) -> void:
	var b: Battle = m.battle
	if b == null: return
	var p := b.player
	if b.over or not p.able() or p.away: return
	var o := b.own.orders
	var foe: Tank
	for f in b.foes: if f.alive() and (foe == null or f.position.distance_to(b.own.position) < foe.position.distance_to(b.own.position)): foe = f
	if foe == null: return
	var d := foe.position - b.own.position
	if p.seat != Player.Seat.GUNNER:
		var off := wrapf(atan2(d.x, d.z) - b.own.heading(), -PI, PI)
		o.throttle = 0.6 if d.length() > 150.0 or fmod(b.clock, 9.0) < 3.0 else 0.0
		o.steer = clampf(off * 2.0, -1.0, 1.0) if o.throttle > 0.0 else 0.0
	if p.seat == Player.Seat.COMMANDER:
		if fmod(b.clock, 5.0) < 0.01:
			p.shown = Crew.middle(foe)
			b.show_place(p.shown)
			b.order_fire()
	if p.seat != Player.Seat.GUNNER: return
	var s := b.own.lay_solution(Crew.middle(foe), b.own.spec.shells[b.own.shell].speed)
	p.sight = not "look" in flags or int(b.clock / 5.0) % 2 == 0
	p.lay = Vector2(s.yaw, s.pitch)
	if net.host != null:
		o.by_hand = true
		o.lay = p.lay
	var on := absf(wrapf(s.yaw - b.own.turret_yaw, -PI, PI)) < 0.0015 and absf(s.pitch - b.own.gun_pitch) < 0.0015
	if on and b.own.can_fire() and b.clear_shot(b.own, Crew.middle(foe)) and _pulled == 0:
		_pulled = Time.get_ticks_msec()
		o.fire = true
	elif _pulled > 0:
		o.fire = Time.get_ticks_msec() - _pulled < 60
		if Time.get_ticks_msec() - _pulled > 1500: _pulled = 0


func _shot(_r: Dictionary) -> void:
	if _pulled > 0 and m.battle.player.seat == Player.Seat.GUNNER: _took.append(Time.get_ticks_msec() - _pulled)


func _stat(k: String, v: Variant) -> void:
	_say(["s", k, v])


var _pencilled := 0


## Three lines and a dot, one of the lines longer than a letter; then the dot is rubbed out.
func _pencil(b: Battle) -> void:
	_pencilled += 1
	var c := b.player.chart
	for i in 3:
		var p := PackedVector2Array()
		for k in [450, 30, 2][i]: p.append(Vector2(-400.0 + k * 1.5, 100.0 * i + sin(k * 0.1) * 40.0 + (0.0 if net.host != null else 300.0)))
		c.marks.append({"colour": "red" if i else "blue", "points": p})
	c.marks.append({"colour": "red", "points": PackedVector2Array([Vector2(5, 5)])})
	c.drawn.emit(c.marks)
	await create_timer(1.0).timeout
	if not is_instance_valid(c): return
	c.marks = c.marks.filter(func(q: Dictionary) -> bool: return q.points.size() > 1)
	c.drawn.emit(c.marks)


## How many pieces of lines lie on his map, how many bytes they are, and a print of them.
func _sheet(b: Battle, x: Marks) -> Array:
	var k := Marks.pieces(b.player.chart.marks).keys()
	k.sort()
	return [k.size(), x.size, hash(k) & 0xffff]


# ---- the host

## Two places that see each other, a good way apart: the test is no hide and seek.
func _field(b: Battle) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	for i in 4000:
		var p := Vector2(rng.randf_range(-700, 700), rng.randf_range(-700, 700))
		var q := p + Vector2.from_angle(rng.randf() * TAU) * 330.0
		if not b.world.inside(p.x, p.y, 200.0) or not b.world.inside(q.x, q.y, 200.0): continue
		var up := func(v: Vector2) -> Vector3: return Vector3(v.x, b.world.ground.height(v.x, v.y) + 2.0, v.y)
		if b.world.ground.normal(p.x, p.y, 3.0).y > 0.99 and b.world.ground.normal(q.x, q.y, 3.0).y > 0.99 and b.sees(up.call(p), up.call(q)) and b._clear_spot(p).distance_to(p) < 1.0 and b._clear_spot(q).distance_to(q) < 1.0: return [p, q]
	return [Vector2(-150, 0), Vector2(150, 0)]


func _host() -> void:
	_open()
	await _game()
	# the usual port is somebody else's: the test takes its own
	net.leave()
	net.create("")
	net.link.close()
	net.link.open(int(a[2]))
	# the keys of the table do nothing while its page is not the one he sees
	await m.together()
	for k: Key in [KEY_ENTER, KEY_K, KEY_P, KEY_T]:
		var e := InputEventKey.new()
		e.physical_keycode = k
		e.keycode = k
		e.pressed = true
		m._unhandled_input(e)
	if m._busy or m.battle != null or m.hangar != null or m.chapter != null or m.table.scene != "room": _note("bad", "клавиши стола сквозь экран комнаты")
	var many := int(a[3]) + _flag("dolls")
	net.change(func(r: Room) -> void:
		if a[1] == "duel": r.set_mode(Room.Mode.DUEL)
		for side in 2: r.set_many(side, maxi(_flag("tanks"), 2 if a[1] == "two" else 1)))
	net.sit(0, Player.Seat.DRIVER)
	if not await _wait_for(func() -> bool: return net.room.people.size() == many + 1 and net.room.lacks() == "", 80.0): _note("bad", "комната не собралась: %s, %d" % [net.room.lacks(), net.room.people.size()])
	net.start()
	if not await _wait_for(func() -> bool: return net._built, 60.0): _note("bad", "бой не построен")
	var b: Battle = m.battle
	var f := _field(b)
	for t: Tank in b.tanks:
		var k: int = (b.sides[t.team] as Array).find(t)
		var at: Vector2 = f[t.team] + (f[1] - f[0] as Vector2).normalized().orthogonal() * 25.0 * k
		var to: Vector2 = f[1 - t.team]
		t.place(at.x, at.y, atan2(to.x - at.x, to.y - at.y))
	if "day" in flags: _day(b)
	_watch()
	if not await _wait_for(func() -> bool: return net.host.on, 80.0): _note("bad", "не дождался гостей")
	b.own.fired.connect(_shot)
	net.link.went.connect(func(who: int, why_: String) -> void: _note("went", [who, why_, Time.get_ticks_msec() - t0]))
	t0 = Time.get_ticks_msec()
	var u0 := net.link.sent_bytes
	var slow := Engine.get_physics_frames()
	var sec := 0
	while Time.get_ticks_msec() - t0 < secs * 1000.0:
		await process_frame
		if Time.get_ticks_msec() - t0 > sec * 500:
			sec += 1
			for id: int in net.link._peers: _note("wire", [Time.get_ticks_msec() - t0, id, net.link._peers[id].get_state(), net.link.trip(id).x, net.link._net.pop_statistic(ENetConnection.HOST_TOTAL_SENT_PACKETS), net.link._net.pop_statistic(ENetConnection.HOST_TOTAL_SENT_DATA), net.link._net.pop_statistic(ENetConnection.HOST_TOTAL_RECEIVED_PACKETS)])
		if "kill" in flags and b.sides[1][0].alive() and Time.get_ticks_msec() - t0 > 6000 + _seen * 700:
			_seen += 1
			var it: Tank = b.sides[1][0]
			var at: Vector3 = Crew.middle(it) + it.basis.z * [-1.0, 0.5, 1.0, -1.6, 0.0][_seen % 5]
			var from := at + it.basis.x * 7.0 + Vector3.UP
			b.shells.fire({"pos": from, "dir": (at - from).normalized(), "shell": b.own.spec.shells[b.own.shell], "type": b.own.shell, "shooter": b.own})
		if "ruin" in flags and Time.get_ticks_msec() - t0 > 3000 + _seen * 400 and Time.get_ticks_msec() - t0 < secs * 1000.0 - 4000.0:
			_seen += 1
			_knock(b, _seen)
		if "draws" in flags and Time.get_ticks_msec() - t0 > secs * 600.0 and _pencilled == 0: _pencil(b)
		if "gone" in flags and Time.get_ticks_msec() - t0 > secs * 500.0:
			_stat("ticks", net.host.tick)
			_leaves()
			return
	_stat("ticks_s", snappedf(float(Engine.get_physics_frames() - slow) / (Time.get_ticks_msec() - t0) * 1000.0, 0.1))
	_stat("kb_s_all", snappedf((net.link.sent_bytes - u0) / secs / 1024.0, 0.1))
	_stat("told", net.host._told)
	_stat("people", net.room.people.size())
	if "ruin" in flags: _stat("wrecks", _wrecks(b))
	if "draws" in flags: _stat("sheet", _sheet(b, net.host._map_of(b.own)))
	_stat("over", b.over)
	_stat("alive", b.tanks.map(func(t: Tank) -> bool: return t.alive()))
	if "drop" in flags:
		var own_men: Array = b.mates[b.own].people
		if own_men.size() != 1 + (many - 1 if a[1] == "one" else many / 2): _note("bad", "ушедший остался в танке: %d" % own_men.size())
		if a[1] != "one" and many < 3 and not b.bots.any(func(q: Bot) -> bool: return q.me == b.tanks[1]): _note("bad", "его танк никто не ведёт")
	net.home()
	await create_timer(1.0).timeout
	if net.room == null or net.room.phase != Room.Phase.ROOM: _note("bad", "после боя не в комнате")
	await create_timer(2.0).timeout
	_done()


## A day of the campaign in small: only this game runs it.
func _day(b: Battle) -> void:
	var c := Chapter.new()
	c.data = {"units": {"late": {"side": "ru"}, "quits": {"side": "de"}}, "sides": {"de": {"ends": {}}}, "course": [
		{"when": {"t": 3}, "say": "День: слышно моторы", "task": "Держись дороги"},
		{"name": "came", "when": {"t": 7}, "bring": ["late"], "say": ["День: ещё один", "День: справа"], "tone": "bad"},
		{"when": {"after": ["came", 6]}, "leave": ["quits"], "task": "Дальше ты один"},
	]}
	var late: Tank = b.sides[1][2]
	c.men = {"late": b.made.find_key(late), "quits": b.made.find_key(b.sides[0][2])}
	var e: Roster.Entry = c.men.late
	e.at = Vector2(late.position.x, late.position.z)
	e.face = late.heading()
	late.set_off(true)
	b.coming[1] += 1
	c.tasked.connect(func(s: String) -> void: _say(["n", floori(_tick()), "task " + s, -1]))
	c.begin(b)


# ---- a guest

## The map up, the report over it, the map down again: what he has in his own hands, in a tank that is another game's.
func _paper(b: Battle) -> void:
	var c := b.player.chart
	if _seen > 0 and _seen < 3 and not c.on: _note("bad", "карта не в руках")
	if _seen == 3 and c.on: _note("bad", "карта не убрана")
	if _seen == 2 and m.hud.report.what != "crew": _note("bad", "экипаж не доложил")
	match _seen:
		0: c.take_up()
		1: Input.action_press("report")
		2:
			Input.action_release("report")
			c.put_down()
		3: _stat("paper", true)
	_seen += 1


## A picture takes seconds without a graphics card: between them nothing is drawn.
func _draws(yes: bool) -> void:
	RenderingServer.render_loop_enabled = yes
	root.disable_3d = not yes


func _guest() -> void:
	_open()
	if "look" in flags: _draws(false)
	await _game()
	var n := int(a[3])
	if "comes_late" in flags: await create_timer(15.0).timeout
	for i in 40:
		net.join("127.0.0.1", int(a[2]), "")
		if await _wait_for(func() -> bool: return net.room != null or not net.tries, 12.0) and net.room != null: break
		await create_timer(1.0).timeout
	if net.room == null:
		_note("bad", "не вошёл: %s" % net.why)
		_done()
		return
	var tank := 0
	var seat: int = Room.ORDER[n]
	if a[1] == "two": tank = n % 2
	elif a[1] == "duel": tank = 1 if n % 2 else 0
	if a[1] != "one": seat = Room.ORDER[(n + 1) / 2 if n % 2 == 0 else n / 2]
	if a[1] == "duel" and n == 1: seat = Player.Seat.GUNNER
	if _flag("seat"): seat = _flag("seat") - 1
	if "comes_late" in flags: await _wait_for(func() -> bool: return net.room.phase == Room.Phase.FIGHT, 60.0)
	net.sit(tank, seat)
	if n == 1: for i in _flag("dolls"): _doll(i)
	await _wait_for(func() -> bool: return net.me() != null and net.me().tank == tank, 20.0)
	if net.me() == null or net.me().tank != tank: _note("bad", "место не дали")
	net.ready(true)
	if not await _wait_for(func() -> bool: return net.guest != null and net.guest.on, 100.0):
		_note("bad", "боя не дождался: %s" % net.why)
		_done()
		return
	_stat("from", net.guest.newest)
	var b: Battle = m.battle
	_watch()
	_stat("tank", _index(b.own))
	b.own.fired.connect(_shot)
	if "day" in flags: net.guest.tasked.connect(func(s: String) -> void: _say(["n", floori(_tick()), "task " + s, -1]))
	if not await _wait_for(func() -> bool: return b.can_process(), 60.0): _note("bad", "не начали")
	if net.guest.newest > 0: _stat("late_join_tick", net.guest.newest)
	t0 = Time.get_ticks_msec()
	var u0 := net.link.got_bytes
	var last := 0.0
	var did := false
	var sheet := []
	var wrecks := []
	var seated := int(b.player.seat)
	while net.guest != null and net.room != null:
		last = net.guest.view
		if "draws" in flags: sheet = _sheet(b, net.guest._marks)
		if "ruin" in flags: wrecks = _wrecks(b)
		await process_frame
		var gone_by := (Time.get_ticks_msec() - t0) / 1000.0
		if net.guest == null: break
		if n == 1 and "look" in flags and gone_by > _seen * 5.0:
			_seen += 1
			_draws(true)
			for i in 3: await process_frame
			if net.guest != null: root.get_texture().get_image().save_png("%s_%02d.png" % [a[5], _seen])
			_draws(false)
		if n == 1 and "junk" in " ".join(flags): _junk()
		if n == 1 and "paper" in flags and gone_by > 4.0 + _seen * 3.0 and _seen < 4: _paper(b)
		if n == 1 and "draws" in flags and gone_by > secs * 0.3 and _pencilled == 0: _pencil(b)
		if n == 1 and "drop" in flags and gone_by > secs * 0.5:
			_stat("to", floori(last))
			_leaves()
			return
		if n == 1 and "seats" in flags and gone_by > secs * 0.4 and not did:
			did = true
			_seats()
		if gone_by > secs + 40.0:
			_note("bad", "хозяин не отпустил")
			break
	var took := (Time.get_ticks_msec() - t0) / 1000.0
	_stat("to", floori(last) - 1)
	if "draws" in flags: _stat("sheet", sheet)
	if "ruin" in flags: _stat("wrecks", wrecks)
	_stat("seat", [seated, int(b.player.seat) if is_instance_valid(b) else -1])
	_stat("kb_s", snappedf((net.link.got_bytes - u0) / took / 1024.0, 0.1))
	_stat("shot_ms", _took)
	if "gone" in flags:
		await _wait_for(func() -> bool: return net.why != "" and _home(), 30.0)
		_stat("why", net.why)
		if net.why == "" or not _home(): _note("bad", "хозяин пропал, а я не у стола: «%s»" % net.why)
	else:
		await _wait_for(_home, 30.0)
		if net.room == null or not _home(): _note("bad", "не вернулся в комнату: «%s»" % net.why)
	_done()


var _dolls: Array[Link] = []


## One more who holds a seat and does something there, without a game of his own.
func _doll(i: int) -> void:
	var l := Link.new()
	_dolls.append(l)
	var s: int = Room.ORDER[int(a[3]) + 1 + i]
	l.joined.connect(func(_me: int) -> void:
		var w := Wire.new()
		w.b = PackedByteArray([Online.Ask.SIT, 1, s + 1])
		l.send(Link.HOST, Link.Say.ASK, w)
		w = Wire.new()
		w.b = PackedByteArray([Online.Ask.READY, 1])
		l.send(Link.HOST, Link.Say.ASK, w))
	l.got.connect(func(_who: int, what: int, _r: Wire) -> void: if what == Link.Say.PREPARE: l.send(Link.HOST, Link.Say.READY, null))
	l.join("127.0.0.1", int(a[2]), "Кукла %d" % i)
	var n := 0
	while l.on:
		l.poll()
		if net.guest != null and net.guest.on:
			n += 1
			var w := Wire.new()
			w.u32(n)
			w.u32(0)
			w.b.append_array(PackedByteArray([s, (n / 20) % 2 << 2, 0, 127, 0, 3]))
			for k in 4: w.f32(sin(n * 0.01) * 0.2)
			l.send(Link.HOST, Link.Say.WORK, w, Link.Way.NEWS)
		await process_frame


## Not his to give: every one of these has to be let fall.
func _junk() -> void:
	var g := net.guest
	var w := Wire.new()
	var which := randi() % 7
	if _flag("junk"): which = _flag("junk")
	match which:
		0: for i in randi() % 300: w.u8(randi())
		1:
			w.u32(g._word + 5)
			w.u32(0)
			for i in 30: w.u8(255)
		2:
			w.b = PackedByteArray([Host.Act.SIT, randi() % 256])
			g.send(w)
			return
		3:
			w.u8(Host.Act.HANDS)
			w.any(["take", "back", "load", "open", "shut", "ask", "rm"].pick_random())
			w.any(["rf", "floor", "k", "f1", "nowhere", "bustle"].pick_random())
			w.u8(randi() % 256)
			g.send(w)
			return
		4:
			w.u8(randi() % 12)
			for i in randi() % 40: w.u8(randi())
			g.send(w)
			return
		5:
			for i in 40: w.u8([Wire.Tag.LIST, Wire.Tag.BOOK, 200].pick_random())
			net.link.send(Link.HOST, Link.Say.ASK, w)
			return
		6:
			net.link.send(Link.HOST, randi() % 40, w)
			return
	net.link.send(Link.HOST, Link.Say.WORK, w, Link.Way.NEWS)


## He asks for the seat of another (no), then for a free one (yes), then goes back.
func _seats() -> void:
	var p: Player = m.battle.player
	var was := p.seat
	for o in net.room.crew(net.me().tank):
		if o.id == net.me().id: continue
		net.guest.sit(o.seat)
		await create_timer(1.0).timeout
		if int(p.seat) == o.seat: _note("bad", "сел на чужое место")
	var free_: Player.Seat = Player.Seat.COMMANDER
	for s: int in range(5): if net.room.at(net.me().tank, s) == null: free_ = s as Player.Seat
	p.choose(free_)
	await create_timer(1.5).timeout
	if p.seat != free_: _note("bad", "не пересел: %d" % p.seat)
	p.choose(was)
	await create_timer(1.0).timeout
	if p.seat != was: _note("bad", "не вернулся: %d" % p.seat)


# ---- those who leave, and those who are left: in one process, the others are nothing but wires

class Doll:
	var link := Link.new()
	var why := ""
	var heard := {}              ## what has come to him: Say -> the last of it
	var loads := true            ## he gets done with the loading
	var seat := -1
	var flags := 0               ## as FarMan.word has them
	var _n := 0

	func _init(port: int, nick: String) -> void:
		link.got.connect(_got)
		link.lost.connect(_lost)
		link.join("127.0.0.1", port, nick)

	func _lost(w: String) -> void: why = w

	func _got(_who: int, what: int, r: Wire) -> void:
		heard[what] = r
		if what == Link.Say.PREPARE and loads: link.send(Link.HOST, Link.Say.READY, null)
		if what == Link.Say.SEAT and r.r32() >= 0: seat = r.r8()

	func ask(what: Array) -> void: say(Link.Say.ASK, what)

	func say(what: int, bytes: Array) -> void:
		var w := Wire.new()
		w.b = PackedByteArray(bytes)
		link.send(Link.HOST, what, w)

	func live() -> void:
		link.poll()
		if not link.on or not heard.has(Link.Say.FULL): return
		_n += 1
		var w := Wire.new()
		w.u32(_n)
		w.u32(0)
		w.b.append_array(PackedByteArray([seat, flags, 0, 127 if seat == Player.Seat.DRIVER and not flags & 16 else 0, 0, 3]))
		for k in 4: w.f32(0.0)
		link.send(Link.HOST, Link.Say.WORK, w, Link.Way.NEWS)


var _men: Array[Doll] = []


func _ok(what: String, yes: bool, more: Variant = "") -> void:
	if not yes: bad += 1
	print("%s  %s %s" % ["ok  " if yes else "BAD:", what, more])


func _idle(s: float) -> void: await _wait_for(func() -> bool: return false, s)


func _end() -> void:
	for d in _men: d.link.close()
	print("faults: %d" % bad)
	quit(1 if bad else 0)


func _prepare(h: Online) -> void:
	var w := Wire.new()
	w.u8(2)
	for i in 2:
		w.any(["tiger", "t34"][i])
		w.u8(i)
		w.v3(Vector3(-150 + 300 * i, 0, 0))
		w.f32(0.0)
	for k: int in [0, 1, 0, 0]: w.u8(k)
	h.link.send(net.link.me, Link.Say.PREPARE, w)


## He is the guest; the host has a room and no fight of his own.
func _loads() -> void:
	await _game(true)
	var loading := func() -> bool: return m.battle != null and m._busy
	for how: String in ["отменил", "отменил, пока убирают со стола", "отменил и начал другой", "закрыл комнату", "убрал его", "нет файлов Т-34"]:
		var h := Online.new()
		root.add_child(h)
		h.create("Хозяин")
		var done := [0]
		h.link.got.connect(func(_who: int, what: int, _r: Wire) -> void: if what == Link.Say.READY: done[0] += 1)
		net.join("127.0.0.1", h.link.port, "Петя")
		await _wait_for(func() -> bool: return net.room != null and net.me() != null, 5.0)
		h.sit(0, 3)
		net.sit(0, 1)
		net.ready(true)
		await _wait_for(func() -> bool: return h.room.lacks() == "", 5.0)
		if how == "нет файлов Т-34":
			h.change(func(r: Room) -> void: r.set_nation(0, "ussr"))
			m.set_meta("no_t34", true)
			h.start()
			var w := Wire.new()
			w.u8(1)
			w.any("t34")
			w.u8(0)
			w.v3(Vector3.ZERO)
			w.f32(0.0)
			for k: int in [0, 1, 0, 0]: w.u8(k)
			h.link.send(net.link.me, Link.Say.PREPARE, w)
			_ok("гость, %s: ушёл сам, другие не ждут, сказано почему" % how, await _wait_for(func() -> bool: return net.room == null and h.room.people.size() == 1, 5.0) and "t34.pck" in net.why and _home(), net.why)
			m.remove_meta("no_t34")
			h.leave()
			h.queue_free()
			continue
		h.start()
		_prepare(h)
		if "стола" in how: await _wait_for(func() -> bool: return m._busy and net.wish != null, 5.0)
		elif not await _wait_for(loading, 40.0): _fault("не грузит")
		match how:
			"закрыл комнату": h.leave()
			"убрал его": h.kick(net.link.me)
			_: h.home()
		if how == "отменил и начал другой":
			for p in h.room.people: p.ready = true
			h.start()
			_prepare(h)
			_ok("%s: построил другой и готов" % how, await _wait_for(func() -> bool: return done[0] == 1 and net._built and net.battle == m.battle and m.table.scene == "wait" and not m._busy, 40.0), done[0])
			h.home()
		_ok("%s: он снова у стола" % how, await _wait_for(_home, 40.0), net.why)
		await _idle(0.5)
		if h.room != null and how != "убрал его":
			_ok("%s: и в комнате, ждут его готовности" % how, net.room != null and net.room.phase == Room.Phase.ROOM and net.me().here and h.room.lacks().begins_with("Ещё не готов") and _home(), h.room.lacks())
			var was: Node = m.table.desk
			h.home()
			await _idle(0.5)
			_ok("%s: другие вернулись, а он и так в комнате: ничего не открывают заново" % how, _home() and m.table.desk == was)
			net.leave()
			h.leave()
		else:
			_ok("%s: сказано почему" % how, net.room == null and net.why != "", net.why)
			h.leave()
		h.queue_free()
	_end()


func _comes(nick: String) -> Doll:
	var d := Doll.new(net.link.port, nick)
	_men.append(d)
	await _wait_for(func() -> bool: return d.link.me > 0 and net.room.person(d.link.me) != null, 5.0)
	return d


## They sit down as they are told and the fight begins; `meanwhile` is called while the host is still loading it.
func _fight(places: Dictionary, meanwhile := Callable()) -> Battle:
	for d: Doll in places:
		d.heard.clear()
		d.seat = places[d][1]
		d.flags = 0
		d.ask([Online.Ask.SIT, int(places[d][0]) + 1, int(places[d][1]) + 1])
		d.ask([Online.Ask.READY, 1])
	if not await _wait_for(func() -> bool: return net.room.lacks() == "", 5.0): _fault("комната: " + net.room.lacks())
	net.start()
	await _wait_for(func() -> bool: return m.battle != null and m._busy, 40.0)
	if meanwhile.is_valid(): meanwhile.call()
	if not await _wait_for(func() -> bool: return net.host != null and net.host.on, 40.0): _fault("бой не начался")
	return m.battle


func _man_of(d: Doll) -> FarMan:
	return net.host.guests[d.link.me].man if net.host.guests.has(d.link.me) else null


## He is the host, commander of the first of two Tigers.
func _leaving() -> void:
	await _game(true)
	net.create("Хозяин")
	process_frame.connect(func() -> void: for d in _men: d.live())
	net.change(func(r: Room) -> void: r.set_many(0, 2))
	net.sit(0, Player.Seat.COMMANDER)

	# he had a tank for himself, and goes while the host is still building the land
	var early := await _comes("Ранний")
	var b := await _fight({early: [1, Player.Seat.DRIVER]}, func() -> void: early.link.close())
	var t: Tank = b.tanks[1]
	var from := t.position
	_ok("ушёл, пока хозяин грузил: в танке бот", net.room.people.size() == 1 and not b.mates.has(t) and b.bots.any(func(q: Bot) -> bool: return q.me == t))
	_ok("и танк едет", await _wait_for(func() -> bool: return t.position.distance_to(from) > 5.0, 25.0), "%.1f м" % t.position.distance_to(from))
	net.home()
	await _wait_for(func() -> bool: return not m._busy and m.battle == null, 20.0)

	# a loader alone in his tank, a driver and a machine gunner in the host's
	var loads := await _comes("Заряжающий")
	var drives := await _comes("Мехвод")
	var shoots := await _comes("Радист")
	b = await _fight({loads: [1, Player.Seat.LOADER], drives: [0, Player.Seat.DRIVER], shoots: [0, Player.Seat.RADIO]})
	for foe in b.foes: foe.set_off(true)          # nobody disturbs them
	t = b.tanks[1]
	var own := b.own
	_ok("у заряжающего руки свои", await _wait_for(func() -> bool: return t.loader.by_hand, 3.0))
	t.try_fire()
	await _wait_for(func() -> bool: return t.loader.chamber == "", 3.0)
	await _idle(1.0)
	_ok("выстрелил: ствол пуст, без него никто не зарядит", t.loader.chamber == "")
	loads.link.close()
	_ok("заряжающий ушёл последним: зарядил экипаж", await _wait_for(func() -> bool: return t.loader.chamber != "" and not t.loader.by_hand, 25.0), t.loader.chamber)
	_ok("и ждать его больше незачем", t.vitals.patience == 0.0 and not b.mates.has(t))

	for d: Doll in [drives, shoots]: d.flags = 8 | 16
	_ok("мехвод и радист высунулись", await _wait_for(func() -> bool: return own.hatches.out.get("driver", false) and own.hatches.out.get("radio", false), 5.0))
	var h := net.host
	var order := func(d: Doll, act: int, more := PackedByteArray()) -> void:
		var w := Wire.new()
		w.b = PackedByteArray([act]) + more
		h._hand(_man_of(d), w)
	var word := Wire.new()
	word.any("HE")
	order.call(drives, Host.Act.SHELL, word.b)
	_ok("снаряд зовут с любого места", own.orders.shell == "HE")
	order.call(drives, Host.Act.MARKS, Marks.new().whole().b)
	_ok("а на карте мехвод не рисует", not h._marks[own].fresh)
	own.vitals.kill_man("loader")
	order.call(shoots, Host.Act.SIT, PackedByteArray([Player.Seat.LOADER]))
	_ok("радист пересаживается: люк за ним закрыт", own.vitals.moving("radio") >= 0.0 and not own.hatches.out.radio and own.hatches.want.lid_radio == 0.0)
	order.call(shoots, Host.Act.SMOKE)
	_ok("дым и с дороги", own.orders.smoke)
	drives.link.close()
	_ok("мехвод ушёл: голова внутри, люк закрылся", await _wait_for(func() -> bool: return not own.hatches.out.driver and own.hatches.k.lid_driver == 0.0, 5.0))
	_ok("радист на новом месте", await _wait_for(func() -> bool: return _man_of(shoots) != null and _man_of(shoots).seat == Player.Seat.LOADER, 25.0))
	var hands := _man_of(shoots)
	await _wait_for(func() -> bool: return own.loader.by_hand and own.loader.hands == "", 5.0)
	var box := own.loader.racks.cells.find_custom(func(c: Stowage.Cell) -> bool: return c.bin == "k" and c.kind != "")
	h._handles(hands, "take", "k", box)
	_ok("из ящика у мехвода сам не берёт", box >= 0 and own.loader.hands == "", box)

	# somebody comes late to the seat of a gunner, and his game hangs
	net.wait[1] = 4000
	var hangs := await _comes("Зависший")
	hangs.loads = false
	hangs.ask([Online.Ask.SIT, 2, Player.Seat.GUNNER + 1])
	_ok("поздний сел", await _wait_for(func() -> bool: return b.mates.has(t) and (b.mates[t] as Mates).people.size() == 1, 3.0))
	_ok("пока грузит, за него работает экипаж", (b.mates[t] as Mates).at(Player.Seat.GUNNER) == null)
	_ok("так и не загрузил: место свободно, танк снова у бота", await _wait_for(func() -> bool: return not b.mates.has(t) and net.room.person(hangs.link.me) == null, 6.0) and net.room.at(1, Player.Seat.GUNNER) == null)
	_ok("и он знает почему", await _wait_for(func() -> bool: return hangs.why != "", 3.0) and "долго" in hangs.why, hangs.why)
	# another one does get done, looks out of the driver's hatch and is hit there
	var late := await _comes("Поздний")
	late.seat = Player.Seat.DRIVER
	late.flags = 8 | 16
	late.ask([Online.Ask.SIT, 2, Player.Seat.DRIVER + 1])
	_ok("другой поздний загрузил и высунулся", await _wait_for(func() -> bool: return t.hatches.out.get("driver", false), 8.0) and (b.mates[t] as Mates).at(Player.Seat.DRIVER) == _man_of(late))
	t.vitals.kill_man("driver")
	_ok("убит в чужом танке: в люке никого", not t.hatches.out.driver)
	_end()
