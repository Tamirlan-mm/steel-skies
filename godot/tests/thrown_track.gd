extends SceneTree
## A track shot through: the band keeps all its links and its length, falls on the ground, not into it and
## not above it, and the tank comes down on its wheels.
##   godot --headless --path . --fixed-fps 120 --script res://tests/thrown_track.gd -- [tiger|t34]
var bad := 0
var n := 0
var x := 0.0


func _initialize() -> void: _run()


func ok(what: String, yes: bool) -> void:
	n += 1
	if not yes: bad += 1
	print("%s %s" % ["  ok   " if yes else " WRONG ", what])


func hold(s: float) -> void: for i in int(s * 120.0): await physics_frame


func make(id: String, climb: float) -> Array:
	var g := Ground.flat(climb)
	var t := Tank.new().setup(id, g, 7)
	t.bound = 1e9
	root.add_child(t)
	t.place(x, 0, 0)
	x += 60.0
	t.orders.hold_gun = true
	var v: Node3D = TigerView.new().setup(t) if id == "tiger" else T34View.new().setup(t)
	t.add_child(v)
	return [t, v]


func smash(t: Tank, s: int, at: Vector3) -> void:
	var tiger := t.id == "tiger"
	var u: String = ["track_l", "track_r"][s] if tiger else ["track_lower_l", "track_lower_r"][s]
	t.vitals.film = {"hits": [{"key": u, "kind": ["track_l", "track_r"][s], "at": at, "out": true}]}
	t.vitals.works.smash(u)
	t.vitals.works.reckon()
	t.vitals.recount()


func look(name_: String, t: Tank, v: Node3D, s: int, still: bool) -> void:
	var q: ThrownTrack.Half = v.tracks.sides[s]
	if q == null: return ok(name_ + ": the band is there", false)
	var b := q.band
	var worst := 0.0
	var deep := 0.0
	var high := 0.0
	var seen := {}
	for i in q.order: seen[i] = true
	seen[q.loose] = true
	for i in b.p.size() - 1: worst = maxf(worst, absf(b.p[i].distance_to(b.p[i + 1]) / b.pitch - 1.0))
	for i in b.p.size():
		var over := b.p[i].y - t.ground.height(b.p[i].x, b.p[i].z)
		deep = maxf(deep, -over)
		if b.on[i] == 0: high = maxf(high, over)
	var c: TigerView.Chain = v.chains[s]
	ok("%s: %d links, all there" % [name_, c.n], seen.size() == c.n and q.order.size() == c.n - 1)
	ok("%s: every rod its length, worst %.1f %%" % [name_, worst * 100.0], worst < (0.06 if still else 0.12))   # as it is torn about, a little more
	ok("%s: none under the ground (%.3f m)" % [name_, deep], deep < 0.03)
	ok("%s: comes to rest (quickest pin %.2f m/s)%s" % [name_, b.quick, "" if b.asleep else ", awake"], not still or b.quick < 0.25)
	if still:
		# beyond the hull nothing holds it up but the ground and the band itself; a fold of a few links may stand
		var inv := t.transform.affine_inverse()
		var run := 0
		var floats := 0
		for i in b.p.size():
			var h := inv * b.p[i]
			var lies := absf(h.z) < 3.4 and absf(h.x - b.lane) < 0.7 or b.p[i].y - maxf(t.ground.height(b.p[i].x, b.p[i].z) + b.up_in, b._pile[i]) < 0.06
			run = 0 if lies else run + 1
			floats = maxi(floats, run)
		ok("%s: what lies outside does not float (%d links in a row off the ground)" % [name_, floats], floats <= 4)
		var thick: float = t.spec.chassis.thickness
		var off := 0.0
		var bare := 0
		for w: Dictionary in t.wheels:
			if (float(w.x) > 0.0) != (s == 0): continue
			var gap: float = thick - float(w.d) - t._reach(t.transform * Vector3(w.x, 0, w.z), t.basis.y)
			var fell := t.shed.drop(w.x, w.z)
			if fell > thick * 0.99: bare += 1
			off = maxf(off, absf(gap - (thick - fell)))
		ok("%s: its wheels stand on the band or on the ground, %d on the ground (%.3f m off)" % [name_, bare, off], off < 0.015)
	var on_ground := 0
	var on_wheel := 0
	for k in b.on:
		if k == 1 or k == 3: on_ground += 1
		elif k == 2: on_wheel += 1
	print("        %d pins on the ground, %d on wheels, %d free, highest free %.2f; rolled %.1f m; roll of the hull %.2f deg; carried %s" % [on_ground, on_wheel, b.p.size() - on_ground - on_wheel, high, t.shed.ran[s], rad_to_deg(asin(t.basis.x.y)), b.carried])


## The film of the hit: whole till the blow, torn after it, and then all as it lies now.
func film(name_: String, t: Tank, v: Node3D, s: int) -> void:
	var tr: ThrownTrack = v.tracks
	var lies := tr.sides[s].band.p.duplicate()
	var hits: Array = t.vitals.film.hits
	v.set_physics_process(false)
	tr.film({"pose": {"at": t.transform, "l": t.belt_l, "r": t.belt_r}, "hits": hits, "before": {"state": {}}})
	var whole := not tr.holds(s)
	tr.film_to(-0.5)
	whole = whole and not tr.holds(s)
	for i in 120: tr.film_to(i / 60.0)
	var torn := tr.holds(s) and tr._film[s] != tr.sides[s] and tr._film[s].band.p[0].distance_to(tr._film[s].band.p[-1]) > 0.2
	tr.film_end()
	tr.film({"pose": {"at": t.transform, "l": t.belt_l, "r": t.belt_r}, "hits": [], "before": {"state": {hits[0].key: 2}}})
	var old := tr.holds(s) and tr._film[s] == tr.sides[s]
	tr.film_end()
	v.set_physics_process(true)
	ok("%s: film: whole before the blow, torn after it, an old break shown as it is, all back at the end" % name_, whole and torn and old and tr.holds(s) and tr.sides[s].band.p == lies)


func _run() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args()
	for id: String in (["tiger", "t34"] if args.is_empty() else [args[0]]):
		# whole, the links under the wheels stand still on the ground as the tank rolls over them
		var c: TigerView.Chain = make(id, 0.0)[1].chains[0]
		var a := c.lay(0.2)
		var d := c.lay(0.6)
		var go := 0.0
		var many := 0
		for i in c.n:
			if a[i].origin.y < 0.12 and absf(a[i].origin.z) < 1.0:
				go += d[i].origin.z - a[i].origin.z
				many += 1
		ok("%s: rolling ahead the lower run goes back under it (%.3f m)" % [id, go / many], absf(go / many + 0.4 * c.pitch) < 0.01)
		var ways := [["standing", 0.0, 0.0, 0.0, 0], ["standing, right", 0.0, 0.0, 0.0, 1], ["ahead", 1.0, 0.0, 0.0, 0], ["astern", -1.0, 0.0, 0.0, 1], ["turning", 1.0, 0.7, 0.0, 0], ["on a hill", 0.0, 0.0, 0.2, 1]]
		for w: Array in ways:
			var m := make(id, w[3])
			var t: Tank = m[0]
			var v: Node3D = m[1]
			t.orders.throttle = w[1]
			t.orders.steer = w[2]
			await hold(1.0 if w[1] == 0.0 else 6.0)
			var name_ := "%s %s (%.1f m/s)" % [id, w[0], t.speed]
			var ticks := Time.get_ticks_usec()
			smash(t, w[4], Vector3(1.3 if w[4] == 0 else -1.3, 0.95, 1.6))
			await hold(0.5)
			var cost := (Time.get_ticks_usec() - ticks) / 60000.0
			look(name_ + " after .5 s", t, v, w[4], false)
			t.orders.throttle = 0.0
			t.orders.steer = 0.0
			await hold(6.5)
			# a tick with no time in it, as when a film is cut short: nothing may be divided by it
			v.tracks._physics_process(0.0)
			await hold(0.1)
			var sound := true
			for q: Vector3 in v.tracks.sides[w[4]].band.p: sound = sound and q.is_finite()
			ok(name_ + ": a tick without time leaves it whole", sound)
			look(name_ + " at the end", t, v, w[4], true)
			print("        %.2f ms a tick with all else" % cost)
			if w[0] == "ahead": film(name_, t, v, w[4])
			t.vitals.works.mend("track_l" if id == "tiger" and w[4] == 0 else "track_r" if id == "tiger" else ["track_lower_l", "track_lower_r"][w[4]])
			t.vitals.recount()
			await hold(4.0)
			ok(name_ + ": mended, the chain has it again", v.tracks.sides[w[4]] == null and not v.tracks.holds(w[4]))
			ok("%s: and stands level again (%.2f)" % [name_, rad_to_deg(asin(t.basis.x.y))], absf(rad_to_deg(asin(t.basis.x.y))) < 0.4)
			t.queue_free()
			await process_frame
	print("%d of %d, bad %d" % [n - bad, n, bad])
	quit()
