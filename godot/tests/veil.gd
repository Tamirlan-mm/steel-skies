extends SceneTree
## Do the others see through hay and leaves better than he who is played? For pairs of places all over the field the
## picture is drawn and it is counted how much of a tank can really be seen in it; beside that stands what the bots
## reckon with (Battle.shown), from the commander's eye and from the gunner's sight, there and back.
## xvfb-run godot --path godot --resolution 480x270 --fixed-fps 30 --script res://tests/veil.gd -- <seed> <pairs> [folder for pictures] [only these pairs: 4,13] [way: only the numbers, no pictures, may be --headless]
const EYES := {"commander": 2.75, "sight": 2.15}
var cam := Camera3D.new()
var w: World
var dummy := Node3D.new()
var side: SubViewport
var twin: Node3D
var eye_: Camera3D

func _initialize() -> void: _run()

func shot(pic := "") -> int:
	RenderingServer.render_loop_enabled = true
	await RenderingServer.frame_post_draw
	RenderingServer.render_loop_enabled = false
	var i := root.get_texture().get_image()
	if pic != "": i.save_png(pic)
	return count(i)

## Leaves and corn before five places of it.
func rays(e: Vector3) -> Array:
	var out := []
	for q: Array in Battle.spots(e, dummy.global_transform, 3.1, 6.0, 1.15, 2.2):
		var p: Vector3 = q[0]
		var d := p - e
		var free := w.ground.look(e, d.normalized(), d.length()) >= d.length() - 1.0 and not w.scenery.blocked(e, p)
		out.append([snappedf(w.hedged(e, p, 1.0) + w.leaves(e, p) + w.reeds(e, p), 0.01) if free else 99.0, w.ground.veiled(e, p)])
	return out

func count(i: Image) -> int:
	i.convert(Image.FORMAT_RGB8)
	var d := i.get_data()
	var n := 0
	for k in range(0, d.size(), 3): if d[k] > 150 and d[k + 1] < 110 and d[k + 2] > 150: n += 1
	return n

## The tank with nothing round it, by the same camera.
func alone(e: Vector3, mid: Vector3) -> int:
	if side == null:
		side = SubViewport.new()
		side.own_world_3d = true
		side.size = root.size
		side.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(side)
		twin = dummy.duplicate()
		side.add_child(twin)
		eye_ = Camera3D.new()
		eye_.far = 5000.0
		side.add_child(eye_)
		eye_.make_current()
	twin.transform = dummy.transform
	eye_.look_at_from_position(e, mid)
	eye_.fov = cam.fov
	RenderingServer.viewport_set_disable_3d(root.get_viewport_rid(), true)
	RenderingServer.render_loop_enabled = true
	await RenderingServer.frame_post_draw
	RenderingServer.render_loop_enabled = false
	RenderingServer.viewport_set_disable_3d(root.get_viewport_rid(), false)
	return count(side.get_texture().get_image())

func _run() -> void:
	RenderingServer.render_loop_enabled = false        # needs --fixed-fps
	var a := OS.get_cmdline_user_args()
	await process_frame
	var rng := RandomNumberGenerator.new()
	rng.seed = int(a[0])
	w = World.new()
	root.add_child(w)
	w.setup(0.35)          # the thin grass hides nothing of a tank; the corn has a measure of its own (Ground.veiled)
	var b := Battle.new()
	b.world = w
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(1, 0, 1)
	m.disable_fog = true
	m.emission_enabled = true
	m.emission = Color(1, 0, 1)
	for q: Array in [[Vector3(3.1, 1.3, 6.0), 1.15], [Vector3(2.0, 0.8, 2.6), 2.2]]:
		var o := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = q[0]
		o.mesh = box
		o.material_override = m
		o.position.y = q[1]
		o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		dummy.add_child(o)
	root.add_child(dummy)
	cam.far = 5000.0
	cam.near = 0.05
	root.add_child(cam)
	cam.make_current()
	var many := int(a[1])
	var tries := 0
	while many > 0 and tries < 4000:
		tries += 1
		var p := Vector2(rng.randf_range(-800, 800), rng.randf_range(-800, 800))
		var far := rng.randf_range(120.0, 800.0)
		var q := p + Vector2.from_angle(rng.randf() * TAU) * far
		if not w.inside(q.x, q.y, 80.0) or not w.inside(p.x, p.y, 80.0): continue
		var pa := Vector3(p.x, w.ground.height(p.x, p.y), p.y)
		var qa := Vector3(q.x, w.ground.height(q.x, q.y), q.y)
		if w.scenery.holds(pa + Vector3.UP, 4.0) or w.scenery.holds(qa + Vector3.UP, 4.0): continue
		var mid := qa + Vector3.UP * 1.5
		var from := pa + Vector3.UP * 2.75
		if w.ground.look(from, (mid - from).normalized(), from.distance_to(mid)) < from.distance_to(mid) - 1.0 or w.scenery.blocked(from, mid): continue
		var green := w.hedged(from, mid, 0.0) + w.leaves(from, mid)
		var corn := w.ground.veiled(from, mid)
		if green < 0.12 and corn < 4.0 or green > 2.6 or corn > 40.0 or green < 0.12 and rng.randf() > 0.3: continue
		many -= 1
		dummy.position = qa
		dummy.rotation.y = rng.randf() * TAU
		if a.size() > 3 and not str(many) in a[3].split(","): continue
		w.follow(from)
		w.carpet._far_t = 0
		w.carpet.afar(from, [qa])
		w.weeds._extra_t = 0
		w.weeds.afar(from, [qa])
		for who: String in EYES:
			var e := pa + Vector3.UP * float(EYES[who])
			cam.look_at_from_position(e, mid)
			cam.fov = clampf(rad_to_deg(2.0 * atan(5.0 / far)), 0.8, 40.0)
			dummy.visible = true
			if a.size() > 4:         # what stands on the way: metres from the eye, height over the ground there, crop
				var line := ""
				for i in 16:
					var at := e + (mid - e).normalized() * (0.5 + i * 1.5)
					line += "%.1f:%.2f/%.2f(%d)  " % [0.5 + i * 1.5, at.y - w.ground.height(at.x, at.z), w.ground.crop(at.x, at.z), w.ground.kind(at.x, at.z)]
				print("VEIL WAY ", many, " ", who, " ", line)
				continue
			var n := await shot("%s/%s_%d_%s.png" % [a[2], a[0], many, who] if a.size() > 2 else "")
			var all := await alone(e, mid)
			print("VEIL ", JSON.stringify({"n": many, "who": who, "far": int(far), "rule": snappedf(b.open_share(e, Battle.spots(e, dummy.global_transform, 3.1, 6.0, 1.15, 2.2)), 0.01), "drawn": snappedf(float(n) / maxf(all, 1.0), 0.01), "bots": snappedf(b.shown(e, mid), 0.01), "back": snappedf(b.shown(mid + Vector3.UP * 1.2, pa + Vector3.UP * 1.5), 0.01),
				"green": snappedf(w.hedged(e, mid, 0.0) + w.leaves(e, mid), 0.01), "near": snappedf(w.hedged(e, mid, 0.0) - w.hedged(e, mid), 0.01), "corn": w.ground.veiled(e, mid), "rays": rays(e)}))
	quit()
