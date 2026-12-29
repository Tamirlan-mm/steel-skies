extends SceneTree
## Breaks every part of both tanks, alone and two at a time, and holds what the crew are told against
## what is left: no advice the tank cannot follow, no gun that is mended for ever, no empty blame.
## Then the men: who is bandaged, who is counted dead, when somebody else sits in his place.
##   godot --headless --path . --script res://tests/words.gd
var bad := 0
var seen := {}


func _initialize() -> void:
	for id: String in ["tiger", "t34"]:
		var spec := Spec.of(id)
		var a := Anatomy.about(spec)
		var units: Array = a.units.keys().filter(func(u: String) -> bool: return not a.units[u][0] in ["fixture", "crew"])
		var firsts := {}                     # one part of each kind is enough for the pairs
		for u: String in units: if not firsts.has(a.units[u][0]): firsts[a.units[u][0]] = u
		var n := 0
		for u: String in units:
			for how in [1, 2]:
				n += 1
				check(id, make(spec, [[u, how]]), [[u, how]])
		for f: String in firsts: for g: String in firsts:
			if f >= g: continue
			for h: Array in [[2, 2], [1, 2], [2, 1]]:
				n += 1
				check(id, make(spec, [[firsts[f], h[0]], [firsts[g], h[1]]]), [[firsts[f], h[0]], [firsts[g], h[1]]])
		print(id, ": ", units.size(), " узлов, состояний ", n)
		men(id, spec)
	print("мимо ", bad)
	quit(1 if bad else 0)


func make(spec: Dictionary, broken: Array) -> Works:
	var w := Works.new(spec)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for b: Array in broken:
		if w.fn_of(b[0]) == "ring": w.jam_ring(0.4, rng, b[1], b[0])
		else: w.smash(b[0], b[1])
	w.reckon()
	return w


func no(id: String, what: String, broken: Array) -> void:
	bad += 1
	if seen.get(what, 0) < 3: print(" МИМО ", id, " ", broken, ": ", what)
	seen[what] = int(seen.get(what, 0)) + 1


func check(id: String, w: Works, broken: Array) -> void:
	var texts := {}
	for l: Dictionary in w.losses():
		texts[l.key] = l
		if (l.text as String).ends_with(": ") or "  " in l.text or l.text.ends_with(" и ") or ":  и" in l.text: no(id, "пустая причина: " + l.text, broken)
		if l.key not in ["stall", "side_l", "side_r"] and not ": " in l.text: no(id, "без причины: " + l.text, broken)
		var d: String = l.do
		if d in ["Ехать можно, но тяжелее", "Наводи ходом танка", "Тормози заранее"] and not w.can_go(): no(id, "совет ехать стоящему: " + d, broken)
		if d.begins_with("Можно только разв") and not (w.engine_ok and w.drive_ok): no(id, "разворот без хода", broken)
		if d == "Наводи корпусом" and not (w.engine_ok and w.drive_ok and (w.side[0] or w.side[1])): no(id, "корпусом без хода", broken)
		if d.begins_with("Мотор башни работает") and not w.trav_power: no(id, "привод без тока", broken)
		if d.begins_with("Башню крут") and not w.trav_hand: no(id, "вручную без маховика", broken)
		if d.begins_with("Остались пул") and w.mends_gun(): no(id, "пулемёты, хотя чинят", broken)
	if w.engine_ok and not w.drive_ok and not texts.has("drive"): no(id, "хода нет, а не сказано", broken)
	if not w.gun_ok and not texts.has("gun"): no(id, "пушка молчит, а не сказано", broken)
	# what can be mended is mended: then the gun has to speak again, if that was promised
	var said := w.mends_gun()
	for i in 12:
		var j := w.job()
		if j == "": break
		w.mend(j)
	if said and not w.gun_ok: no(id, "чинили, а пушка молчит", broken)
	if not said and w.gun_ok and not make_same(w, broken).gun_ok: no(id, "пушку починили, а сказано бросать", broken)


func make_same(w: Works, broken: Array) -> Works:
	var q := Works.new(Spec.of("tiger" if w.tiger else "t34"))
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for b: Array in broken:
		if q.fn_of(b[0]) == "ring": q.jam_ring(0.4, rng, b[1], b[0])
		else: q.smash(b[0], b[1])
	q.reckon()
	return q


func men(id: String, spec: Dictionary) -> void:
	for s in 40:
		var rng := RandomNumberGenerator.new()
		rng.seed = s
		var v := Vitals.new(spec, rng)
		var heard: Array = []
		v.event.connect(func(k: String, d: Dictionary) -> void: heard.append([k, d]))
		# the gunner is badly hurt and lies aside; the loader takes his place, with a scratch of his own
		v.wounds.gunner.append({"limb": "arm_l", "how": 2})
		v.bleeds.gunner = 0.004
		v.fall("gunner")
		for i in 60 * 12: v.step(1.0 / 60.0, Orders.new())
		if not v.staffed("gunner"): no(id, "место наводчика пустое", [s])
		v.wounds.gunner.append({"limb": "arm_l", "how": 1})
		var had: int = v.wounds.gunner.size()
		if not v.aside.is_empty() and float(v.aside[0].bleeds) > 0.0:
			v.use_first_aid()
			var h: Array = heard.filter(func(e: Array) -> bool: return e[0] == "healed")
			if v.wounds.gunner.size() != had: no(id, "аптечка вылечила не того", [s])
			if h.is_empty() or not h[0][1].lies or float(v.aside[0].bleeds) > 0.0: no(id, "раненый не перевязан", [s])
		var before := v.toll()
		if before[0] + before[1] + before[2] != v.roles.size(): no(id, "людей не пять: %s" % [before], [s])
		v.destroy(s % 2 == 0)
		var f: Dictionary = heard.filter(func(e: Array) -> bool: return e[0] == "fled")[0][1]
		var end := v.toll()
		if end[0] + end[1] + end[2] != v.roles.size(): no(id, "после бегства людей не пять: %s" % [end], [s])
		for r: String in v.roles:
			if (r in f.dead) != (float(v.crew[r]) <= 0.0 and v.gone.get(r, "") == "dead" and r not in f.lay) and not r in f.lay: no(id, "мёртвые не сходятся: " + r, [s])
			if v.gone.get(r, "") == "dead" and float(v.crew[r]) > 0.0: no(id, "живой записан мёртвым: " + r, [s])
