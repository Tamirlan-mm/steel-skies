extends SceneTree
## The barrel, the lids and the men in them: nothing may go through anything else, seen both
## by the sim's plates and by the real model's triangles.
## godot --headless --path godot --script res://tests/hatches.gd
var bad := 0
var n := 0

func _initialize() -> void: _run()

func ok(what: String, yes: bool) -> void:
	n += 1
	if not yes: bad += 1
	print("%s %s" % ["  ок  " if yes else " МИМО ", what])


## Metres the model's lid reaches into the model's gun (0: clear).
func touch(v: Node3D, t: Tank, l: String) -> float:
	var hull: Transform3D = v.frames.hull.global_transform
	var d: Dictionary = v.lids[l]
	var end: Array = [d.shut, d.open] if d.has("open") else [0.0, deg_to_rad(T34View.LIDS[l][1])]
	var a := lerpf(end[0], end[1], smoothstep(0.0, 1.0, t.hatches.k[l]))
	var turn := Basis(d.a, a)
	var inv: Transform3D = (t.gun_transform()).affine_inverse() * hull * (v.nodes.hull as Node3D).transform
	var deep := 0.0
	var m: Mesh = d.node.mesh
	for s in m.get_surface_count():
		var arr := m.surface_get_arrays(s)
		var pts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var ix: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		var more := PackedVector3Array()
		for i in range(0, ix.size(), 3):      # a flat plate has its corners far apart: look between them too
			var a0 := pts[ix[i]]
			var b0 := pts[ix[i + 1]]
			var c0 := pts[ix[i + 2]]
			var far := maxf(a0.distance_to(b0), maxf(b0.distance_to(c0), c0.distance_to(a0)))
			var n_ := int(far / 0.04)
			for u in range(1, n_): for w_ in n_ - u: more.append(a0 + (b0 - a0) * float(u) / n_ + (c0 - a0) * float(w_) / n_)
		pts.append_array(more)
		for q: Vector3 in pts:
			var w: Vector3 = inv * (turn * (q - d.p) + d.p)
			for g: Array in t.hatches.gun: if w.z > g[0] and w.z < g[1]: deep = maxf(deep, float(g[2]) - 0.012 - Vector2(w.x, w.y).length())
	return deep


## `secs` are those of the quick turret this was first written for: this one takes a minute for the circle.
func sweep(t: Tank, to: float, secs: float) -> void:
	t.orders.by_hand = true
	for i in int(secs * 3.4 * 120):
		t.orders.lay = Vector2(t.turret_yaw + clampf(wrapf(to - t.turret_yaw, -PI, PI), -0.3, 0.3), t.orders.lay.y)
		t.revs = 2000.0
		t.running = true
		t._lay_gun(1.0 / 120.0)


func _run() -> void:
	await process_frame
	var t := Tank.new().setup("tiger", Ground.flat(0.0), 1)
	t.freeze = true
	root.add_child(t)
	t.place(0, 0, 0)
	t.set_physics_process(false)
	var v := TigerView.new().setup(t)
	t.add_child(v)
	await process_frame
	var h := t.hatches
	# shut lids never hinder it, anywhere round the circle
	sweep(t, PI, 12.0)
	ok("с закрытыми люками башня проходит полкруга (%.0f°)" % rad_to_deg(t.turret_yaw), absf(wrapf(t.turret_yaw - PI, -PI, PI)) < 0.01)
	sweep(t, 0.0, 12.0)
	for side: Array in [["driver", "lid_driver", 1.0, "мехвода"], ["radio", "lid_radio", -1.0, "радиста"]]:
		h.open(side[0], true)
		sweep(t, 0.0, 1.0)
		ok("люк %s открывается, когда ствол прямо (%.2f)" % [side[3], h.k[side[1]]], h.k[side[1]] == 1.0)
		sweep(t, side[2] * 1.5, 6.0)
		var at := rad_to_deg(t.turret_yaw)
		var deep := touch(v, t, side[1])
		ok("ствол упёрся в открытый люк %s на %.1f°, в модель вошёл на %.0f мм" % [side[3], at, deep * 1000.0], absf(at) > 12.0 and absf(at) < 40.0 and h.jam == side[1] and deep < 0.02)
		# how near it came: a metre round the lid is no good stop either
		h.k[side[1]] = 1.0
		var gap := 0.0
		var yaw := t.turret_yaw
		while gap < 0.2 and touch(v, t, side[1]) <= 0.0:
			t.turret_yaw += side[2] * 0.002
			gap += 0.002 * 2.2
		t.turret_yaw = yaw
		ok("зазор до люка %.0f мм" % (gap * 1000.0), gap < 0.08)
		# the same lid now asked to shut: the barrel lies where it has to come down
		h.open(side[0], false)
		sweep(t, t.turret_yaw, 2.0)
		deep = touch(v, t, side[1])
		ok("люк %s под стволом не закрылся (открыт на %.0f %%), в ствол вошёл на %.0f мм" % [side[3], h.k[side[1]] * 100.0, deep * 1000.0], h.k[side[1]] > 0.2 and h.stuck == side[1] and h.shutting and deep < 0.02)
		sweep(t, 0.0, 6.0)
		ok("ствол ушёл, и люк %s закрылся сам (%.2f)" % [side[3], h.k[side[1]]], h.k[side[1]] == 0.0 and h.stuck == "")
		h.open(side[0], true)
		sweep(t, 0.0, 1.5)
		sweep(t, side[2] * 1.5, 6.0)
		sweep(t, 0.0, 3.0)
		ok("назад ствол уходит свободно (%.1f°)" % rad_to_deg(t.turret_yaw), absf(t.turret_yaw) < 0.01)
		# a man's head
		h.climb(side[0], t.turret_yaw, t.gun_pitch)
		h.k[side[1]] = 0.0 
		h.want[side[1]] = 0.0
		h.out[side[0]] = true
		sweep(t, side[2] * 1.5, 6.0)
		ok("ствол упёрся в человека в люке %s на %.1f°" % [side[3], rad_to_deg(t.turret_yaw)], h.jam == side[0] and absf(t.turret_yaw) < 0.6)
		h.out[side[0]] = false
		# the barrel lies over the hatch: the lid comes up against it
		sweep(t, side[2] * 0.47, 5.0)
		h.open(side[0], true)
		sweep(t, side[2] * 0.47, 2.0)
		deep = touch(v, t, side[1])
		ok("люк %s под стволом открылся на %.0f %% и упёрся, в ствол вошёл на %.0f мм" % [side[3], h.k[side[1]] * 100.0, deep * 1000.0], h.k[side[1]] < 0.9 and h.stuck == side[1] and deep < 0.02)
		h.climb(side[0], t.turret_yaw, t.gun_pitch)
		ok("высунуться под стволом нельзя", not h.out.get(side[0], false))
		h.open(side[0], false)
		sweep(t, 0.0, 4.0)
	h.want.deck_hatch = 1.0
	sweep(t, 0.0, 1.0)
	t.orders.lay.y = 0.0
	sweep(t, PI * 0.98, 12.0)
	ok("над открытой крышкой мотора ствол не проходит (стоит на %.0f°)" % rad_to_deg(t.turret_yaw), h.jam == "deck_hatch" and absf(t.turret_yaw) < 3.0)
	t.queue_free()
	await _t34()
	print("мимо допуска: %d из %d" % [bad, n])
	quit()


## The other tank: the driver's lid stands up under the barrel, the deck's behind the turret.
func _t34() -> void:
	var t := Tank.new().setup("t34", Ground.flat(0.0), 1)
	t.freeze = true
	root.add_child(t)
	t.place(0, 0, 0)
	t.set_physics_process(false)
	var v := T34View.new().setup(t)
	t.add_child(v)
	await process_frame
	var h := t.hatches
	for l: String in h.plates:
		if not v.lids.has(l): continue
		# the plate of the sim against the triangles of the model, all round and at every height of the gun
		var worst := 0.0
		var most := 0.0
		h.k[l] = 1.0
		for i in 72:
			for j in 6:
				t.turret_yaw = TAU * i / 72.0
				t.gun_pitch = lerpf(t.elev_min(t.turret_yaw), t.spec.elevMax, j / 5.0)
				var sim: float = h._in_lid(h._barrel(t.turret_yaw, t.gun_pitch), l, 1.0)
				var real_ := touch(v, t, l)
				if sim <= 0.0: worst = maxf(worst, real_)
				if real_ <= 0.0: most = maxf(most, sim)
		h.k[l] = 0.0
		t.turret_yaw = 0.0
		t.gun_pitch = 0.0
		ok("Т-34, %s: где расчёт пускает ствол, модель задета не глубже %.0f мм; где модель свободна, запас до %.0f мм" % [l, worst * 1000.0, most * 1000.0], worst < 0.015 and most < 0.09)
	sweep(t, PI, 8.0)
	ok("Т-34 с закрытыми люками: башня проходит полкруга (%.0f°)" % rad_to_deg(t.turret_yaw), absf(wrapf(t.turret_yaw - PI, -PI, PI)) < 0.01)
	sweep(t, 0.0, 8.0)
	h.want.deck_hatch = 1.0
	sweep(t, 0.0, 1.0)
	sweep(t, PI * 0.98, 8.0)
	ok("Т-34: над открытой крышкой мотора ствол стоит (на %.0f°)" % rad_to_deg(t.turret_yaw), h.jam == "deck_hatch")
