extends SceneTree
## Shoots the Tiger through and looks at the holes from both sides.
##   godot --path . --script res://tests/holes.gd -- <folder> <what...>   what: side_out side_in turret_out turret_in front_in engine t34 through
## Without a folder: only checks that both ends of every hole lie on the way of the round.
const SHOTS := {      # from, to: in the hull's frame, metres
	"side": [Vector3(12.0, 1.9, 2.0), Vector3(1.55, 1.52, 0.55)], "turret": [Vector3(-10.0, 2.4, 3.0), Vector3(-0.9, 2.3, 0.35)],
	"front": [Vector3(-1.0, 1.9, 14.0), Vector3(-0.35, 1.62, 2.5)], "engine": [Vector3(11.0, 1.8, -4.0), Vector3(1.5, 1.5, -2.0)],
	"back": [Vector3(3.0, 2.5, -12.0), Vector3(0.55, 2.32, -0.75)], "slant": [Vector3(6.0, 1.8, 11.0), Vector3(1.55, 1.65, 2.05)],
}
const EYES := {       # which hole, how far before (+) or behind (-) it along the way of the round, aside, up, field
	"side_out": ["side", -1.1, 0.35, 0.25, 40.0], "side_in": ["side", 0.75, 0.25, 0.12, 60.0], "turret_out": ["turret", -1.2, 0.3, 0.2, 40.0], "turret_in": ["turret", 0.7, 0.2, 0.0, 60.0],
	"near_in": ["turret", 0.42, 0.10, 0.03, 45.0], "front_in": ["front", 0.8, 0.1, 0.1, 60.0], "engine": ["engine", -1.0, 0.3, 0.3, 45.0], "slant_out": ["slant", -1.1, 0.2, 0.2, 40.0], "slant_in": ["slant", 0.5, -0.45, 0.1, 60.0],
	"back_in": ["back", 0.75, 0.2, 0.1, 60.0], "through": ["side", 0.42, 0.0, 0.0, 30.0],
}


func _initialize() -> void: _go()


func _go() -> void:
	RenderingServer.render_loop_enabled = false      # needs --fixed-fps
	var a := OS.get_cmdline_user_args()
	await process_frame
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	var t := Tank.new().setup("tiger", w.ground, 1)
	root.add_child(t)
	t.place(-60, -20, 2.4)
	t.freeze = true
	t.set_physics_process(false)
	var view := TigerView.new().setup(t)
	t.add_child(view)
	var fx := Effects.new()
	root.add_child(fx)
	fx.setup(w) if fx.has_method("setup") else null
	await process_frame
	await process_frame
	var got := {}
	var bad := 0
	var frame: Transform3D = view.frames.hull.global_transform
	for k: String in SHOTS:
		var from: Vector3 = frame * (SHOTS[k][0] as Vector3)
		var to: Vector3 = frame * (SHOTS[k][1] as Vector3)
		var way := (to - from).normalized()
		var hit := t.struck(from, to + way * 1.5)
		if hit.is_empty():
			print(k, ": МИМО")
			bad += 1
			continue
		t._mark(hit, "pen", 85.0, hit.dir)
		var h := fx.mark(view, t.marks[-1], true)
		got[k] = h
		# both ends on the line the round flew
		var o := h.global_position
		var e := h.global_transform * Vector3(0, 0, h.deep)
		var off := maxf((o - from).slide(way).length(), (e - from).slide(way).length())
		var plate := absf(h.deep * h.face.z) * 1000.0
		print("%s: %s, вход и выход в стороне от пути снаряда на %.1f мм, по броне насквозь %.0f мм, толщина плиты %.0f мм" % [k, "насквозь" if h.through else "глухая (за бронёй пока ничего нет)", off * 1000.0, h.deep * 1000.0, plate])
		if off > 0.004: bad += 1
	print("мимо: %d из %d" % [bad, SHOTS.size()])
	if a.size() < 2:
		quit()
		return
	var cam := Camera3D.new()
	cam.near = 0.02
	cam.far = 4000
	root.add_child(cam)
	cam.current = true
	for what in a.slice(1):
		var q: Array = EYES[what]
		var h: Breach = got[q[0]]
		var b := h.global_transform.basis
		var mid: Vector3 = h.global_transform * Vector3(0, 0, h.deep if q[1] > 0.0 else 0.0)
		cam.fov = q[4]
		cam.look_at_from_position(mid + b.z * q[1] + b.z.cross(Vector3.UP).normalized() * q[2] + Vector3.UP * q[3], mid)
		view.set_inside(q[1] > 0.0)
		if q[1] > 0.0: view.light_inside(1.0, 0.0, 0.0)
		w.follow(cam.position)
		var land: Array = w.get_children().filter(func(o: Node) -> bool: return o is Node3D and o.visible and not o is Light3D)
		if q[1] > 0.0: for o: Node3D in land: o.visible = false
		for i in 3: await process_frame
		RenderingServer.render_loop_enabled = true
		for i in 3: await process_frame
		RenderingServer.render_loop_enabled = false
		for o: Node3D in land: o.visible = true
		root.get_texture().get_image().save_png("%s/hole_%s.png" % [a[0], what])
		print("снято: ", what)
	quit()
