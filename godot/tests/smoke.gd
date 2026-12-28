extends SceneTree
## Smoke by itself: grey blocks where the tank would be, so that hundreds of frames are quick.
## godot --path godot --fixed-fps 60 --script res://tests/smoke.gd -- <folder> <which>
class Flat extends Ground:
	func height(_x: float, _z: float) -> float: return 0.0

func _initialize() -> void: _run()

func _box(at: Vector3, size: Vector3, c: Color) -> void:
	var o := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = size
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	b.material = m
	o.mesh = b
	o.position = at
	root.add_child(o)

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	var w := World.new()
	w.ground = Flat.new()
	var e := Effects.new()
	root.add_child(e)
	e.setup(w)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.30, 0.42, 0.62)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.7, 0.9)
	env.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	root.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.basis = Basis.looking_at(-Vector3(0.3775, 0.7415, -0.5547))
	sun.light_energy = 2.0
	root.add_child(sun)
	_box(Vector3(0, -0.1, 0), Vector3(300, 0.2, 300), Color(0.17, 0.2, 0.09))
	var body := Node3D.new()
	root.add_child(body)
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.make_current()
	var pics: Array
	if a[1] == "breech":
		_box(Vector3(0, 0, 0.4), Vector3(0.5, 0.46, 1.2), Color(0.5, 0.5, 0.42))
		_box(Vector3(0, 0, 2.0), Vector3(3, 3, 0.1), Color(0.6, 0.6, 0.5))
		cam.look_at_from_position(Vector3(-1.1, 0.35, -1.1), Vector3(0, 0.1, 0.2))
		cam.fov = 70
		e.breech_smoke(body, Vector3(0, 0, -0.25))
		pics = [20, 60, 150]
	else:
		_box(Vector3(0, 1.1, 0), Vector3(3.6, 1.4, 6.0), Color(0.5, 0.4, 0.25))
		_box(Vector3(0, 2.2, 0.2), Vector3(2.0, 0.8, 2.4), Color(0.5, 0.4, 0.25))
		_box(Vector3(0, 2.2, 3.5), Vector3(0.2, 0.2, 4.6), Color(0.5, 0.4, 0.25))
		cam.look_at_from_position(Vector3(9.5, 3.6, -7.0), Vector3(0, 2.2, 0.8))
		cam.fov = 52
		if a[1] == "candle":
			cam.look_at_from_position(Vector3(24, 7, -20), Vector3(0, 2.0, 12))
			e.smoke_screen(Transform3D(Basis(), Vector3(0, 1.8, 0.3)), Vector3(0, 0, 14))
			pics = [40, 180, 600]
		else:
			var x: Effects.Exhaust = e.engine_smoke(body, TigerView.EXHAUST, Vector3(0, 1, -0.25), a[1] == "diesel")
			for i in 110:
				x.breathe(1.0 / 60.0, 0.22, 0.0, true)
				await process_frame
			if a[1] in ["gun", "flash"]:
				e.shot(Vector3(0, 2.2, 5.8), Vector3(0, 0, 1), 88.0, true)
				e.barrel_smoke(body, Vector3(0, 2.2, 5.8), 1.0)
				pics = [12, 60, 200] if a[1] == "gun" else [1, 3, 5]
			else: pics = [2, 40, 120]
			for i in 201:
				x.breathe(1.0 / 60.0, 0.22 + (0.6 * minf(1.0, i / 80.0) if not a[1] in ["gun", "flash"] else 0.0), 1.0 if not a[1] in ["gun", "flash"] else 0.0, true)
				await process_frame
				if i in pics: root.get_texture().get_image().save_png("%s/smoke_%s_%d.png" % [a[0], a[1], i])
			quit()
			return
	for i in pics[-1] + 1:
		await process_frame
		if i in pics: root.get_texture().get_image().save_png("%s/smoke_%s_%d.png" % [a[0], a[1], i])
	quit()
