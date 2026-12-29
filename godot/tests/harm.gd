extends SceneTree
## What rounds do to a crew and to the machinery, counted over many tanks and held against the
## counts made in the war. Each tank is whole, stands with its turret somewhere ahead, and is hit from
## a direction as the reports have them until a round has come through once, twice or three times;
## then its fires and its wounds run on for a while. Only what happens behind the plate is
## looked at: every round here is one that came through.
## godot --headless --path godot --script res://tests/harm.gd -- <tiger|t34> [how many] [seed] [more]
##
## Held against, for one tank with five men aboard that a round came through:
## killed .6-1.1, hurt 1.2-1.7, together 2.1-2.5 (WO 205/1165, ORO-T-117); nobody hurt in 17-28 of
## a hundred, all five hit in 12-15, all five killed in 1-2; fire in 55-65; of the hurt a leg 43, an
## arm 40, the head 32, the trunk 13, the belly 12, burns 43 of a hundred.
const TIMES := [0.62, 0.86, 1.0]        ## share of the tanks pierced once, up to twice, up to three times
const WAIT := 75.0

func _initialize() -> void: _run()


func _run() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args()
	var id: String = args[0] if args.size() > 0 else "tiger"
	var many := int(args[1]) if args.size() > 1 else 300
	seed(int(args[2]) if args.size() > 2 else 1)
	var ground := Ground.new()
	var foe := "t34" if id == "tiger" else "tiger"
	var kinds: Array = Spec.rounds(foe).filter(func(k: String) -> bool: return k in ["AP", "APHE"])
	var caliber := 85.0 if id == "tiger" else 88.0
	var n := {"killed": 0, "hurt": 0, "none": 0, "every": 0, "all_dead": 0, "fire": 0, "rack": 0, "lost": 0, "pens": 0, "late": 0}
	var toll := [0, 0, 0, 0, 0, 0]
	var by_role := {}
	var limb := {}
	var hurt_men := 0
	var burnt := 0
	var why := {}
	var lost := {}
	var unit := {}
	var with_fire := [0, 0.0]
	var no_fire := [0, 0.0]
	for i in many:
		var t: Tank = Tank.new().setup(id, ground)
		root.add_child(t)
		t.set_physics_process(false)
		t.freeze = true
		t.vitals.rng.seed = randi()
		t.turret_yaw = wrapf(randfn(0.0, 0.5), -PI, PI)
		t.vitals.works.reckon()
		var saw := {"fire": false, "rack": false}
		t.vitals.event.connect(func(kind: String, data: Dictionary) -> void:
			if kind == "fire": saw.fire = true
			elif kind == "destroyed" and data.exploded: saw.rack = true)
		var dice := randf()
		var need := 1 if dice < TIMES[0] else 2 if dice < TIMES[1] else 3
		var tries := 0
		while need > 0 and t.alive() and tries < 40:
			tries += 1
			# most rounds came from ahead and from the sides, few from behind
			var az := wrapf(randfn(0.0, 1.0) * 0.95, -PI, PI)
			var from := Vector3(sin(az), randf_range(-0.01, 0.05), cos(az)).normalized()
			var mark := Vector3(randfn(0.0, 0.75), clampf(randfn(1.55, 0.6), 0.35, 2.75), randfn(0.3, 1.35))
			var a := mark + from * 12.0
			var hit := t.struck(t.transform * a, t.transform * (a - from * 24.0))
			if hit.is_empty(): continue
			if hit.zone == "gear": continue
			var res := _through(t, hit, kinds[0 if randf() < 0.67 else -1], caliber)
			n.pens += 1
			need -= 1
			t.vitals.pierced()
			for l: Dictionary in res.losses: lost[l.key] = lost.get(l.key, 0) + 1
			for h: Dictionary in t.vitals.film.hits:
				if h.kind != "crew": unit[h.kind] = unit.get(h.kind, 0) + 1
			for k in int(randf_range(4.0, 12.0) * 10.0): _live(t, 0.1)
		if tries >= 40: n.late += 1
		for k in int(WAIT * 10.0):
			if not t.alive(): break
			_live(t, 0.1)
		var v := t.vitals
		var q := v.toll()
		n.killed += q[0]
		n.hurt += q[1]
		toll[mini(5, q[0] + q[1])] += 1
		if q[0] + q[1] == 0: n.none += 1
		if q[2] == 0: n.every += 1
		if q[0] == 5: n.all_dead += 1
		var burns: bool = saw.fire or saw.rack or t.burn.alight or t.burn._wait > 0.0
		if burns: n.fire += 1
		if saw.rack: n.rack += 1
		if not t.alive(): n.lost += 1
		if v.why != "": why[v.why] = why.get(v.why, 0) + 1
		var c: Array = with_fire if burns else no_fire
		c[0] += 1
		c[1] += q[0] + q[1]
		for r: String in v.roles:
			if v.gone.get(r, "") == "dead": by_role[r] = by_role.get(r, 0) + 1
			var his: Array = v.wounds[r]
			for m: Dictionary in v.aside: if m.role == r: his = m.wounds
			if his.is_empty(): continue
			hurt_men += 1
			var seen := {}
			for w: Dictionary in his: seen[(w.limb as String).get_slice("_", 0)] = true
			if seen.has("burn"): burnt += 1
			for k: String in seen: limb[k] = limb.get(k, 0) + 1
		t.free()
	var f := 1.0 / many
	print("%s: %d tanks, %d rounds through, %d without enough of them" % [id, many, n.pens, n.late])
	print("  per tank: killed %.2f (.6-1.1)  hurt %.2f (1.2-1.7)  together %.2f (2.1-2.5)" % [n.killed * f, n.hurt * f, (n.killed + n.hurt) * f])
	print("  nobody hurt %.0f%% (17-28)  every man hit %.0f%% (12-15)  all killed %.0f%% (1-2)  fire %.0f%% (55-65)  rack %.0f%%  tank lost %.0f%%" % [n.none * f * 100, n.every * f * 100, n.all_dead * f * 100, n.fire * f * 100, n.rack * f * 100, n.lost * f * 100])
	print("  men hit 0..5: ", toll.map(func(x: int) -> String: return "%.0f" % (x * f * 100)), " (18 15 19 20 13 15)")
	print("  casualties with fire %.2f, without %.2f (x1.6-2)" % [with_fire[1] / maxf(1, with_fire[0]), no_fire[1] / maxf(1, no_fire[0])])
	print("  killed by seat %: ", _pct(by_role, f), " (loader 28 gunner 18 driver 15 commander 14 radio 13)")
	print("  where the hurt were hit %: ", _pct(limb, 1.0 / maxf(1, hurt_men)), " (leg 43 arm 40 head 32 chest 13 belly 12 burn 43)")
	print("  left because: ", _pct(why, f))
	print("  losses per 100 rounds through: ", _pct(lost, 1.0 / maxf(1, n.pens)))
	if args.size() > 3: print("  met per 100 rounds: ", _pct(unit, 1.0 / maxf(1, n.pens)))
	quit()


func _pct(d: Dictionary, f: float) -> String:
	var k := d.keys()
	k.sort_custom(func(a: String, b: String) -> bool: return d[a] > d[b])
	return ", ".join(PackedStringArray(k.map(func(x: String) -> String: return "%s %.0f" % [x, d[x] * f * 100.0])))


## Through the plate where it was struck, with something left over: how much does not matter here, it
## is drawn evenly.
func _through(t: Tank, hit: Dictionary, kind: String, caliber: float) -> Dictionary:
	var v := t.vitals
	var was := v.ok.duplicate()
	var ev: Array = ["pen"]
	v._open_film(kind, caliber)
	v._outer(hit, {"kind": kind, "caliber": caliber})
	var res := v._inside(hit, randf_range(10.0, 70.0), kind, ev, caliber)
	res.events = ev
	res = v._sum_up(res, was)
	v.shaken(res.result, caliber)
	return res


func _live(t: Tank, dt: float) -> void:
	t.vitals.blaze = maxf(t.burn.bay, t.burn.room)
	t.burn.step(dt)
	t.vitals.works.step(dt, 0.6, t.vitals.works.engine_ok)
	t.vitals.step(dt, t.orders)
