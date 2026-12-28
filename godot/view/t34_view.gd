class_name T34View extends Node3D
## The opponent: the T-34-85 of the old game, until its own museum model is built.

const DIR := "res://assets/t34/"
const LOOK := {
	"paint": [Color(0.27, 0.295, 0.175), 0.76, 0.0], "track": [Color(0.15, 0.135, 0.12), 0.6, 0.55], "belt": [Color(0.16, 0.14, 0.12), 0.55, 0.6],
	"rust": [Color(0.2, 0.12, 0.08), 0.85, 0.2], "tyre": [Color(0.05, 0.05, 0.052), 0.9, 0.0], "wood": [Color(0.28, 0.2, 0.12), 0.9, 0.0],
	"steel": [Color(0.42, 0.41, 0.4), 0.35, 0.95],
}
const EXHAUST := [Vector3(0.62, 1.05, -3.2), Vector3(-0.62, 1.05, -3.2)]
const BOX_HULL := AABB(Vector3(-1.48, 0.36, -2.95), Vector3(2.96, 1.2, 5.9))
const BOX_TURRET := AABB(Vector3(-1.0, 0.0, -1.5), Vector3(2.0, 0.85, 2.8))

var tank: Tank
var frames := {}
var nodes := {}
var mats: Array = []
var holes: Array = []        ## shot through it: Breach, the newest last
var _was := {}
var _now := {}


func setup(t: Tank) -> T34View:
	tank = t
	TigerView.ride(self)
	for f: String in ["hull", "turret", "gun", "recoil"]:
		frames[f] = Node3D.new()
		frames[f].name = f
		nodes[f] = frames[f]
	add_child(frames.hull)
	add_child(frames.turret)
	frames.turret.add_child(frames.gun)
	frames.gun.add_child(frames.recoil)
	frames.turret.position = Spec.v3(t.spec.at.turret)
	frames.gun.position = Spec.v3(t.spec.at.gun)
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + "t34.json"))
	var data := PackedFloat32Array(meta.path.data)
	var path := ImageTexture.create_from_image(Image.create_from_data(int(meta.path.samples), 1, false, Image.FORMAT_RGBAF, data.to_byte_array()))
	var scene: Node = (load(DIR + "t34.glb") as PackedScene).instantiate()
	for c: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var bits := String(c.name).split("_")
		if bits[1] == "marks": continue     # the old game's number cards; painted below instead
		var look: Array = LOOK.get(bits[1], LOOK.paint)
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/t34.gdshader")
		m.set_shader_parameter("paint", look[0])
		m.set_shader_parameter("rough", look[1])
		m.set_shader_parameter("metal", look[2])
		m.set_shader_parameter("worn", 1.0 if bits[1] == "paint" else 0.0)
		m.set_shader_parameter("dust", 0.55)
		if bits[1] == "belt":
			m.set_shader_parameter("kind", 1)
			m.set_shader_parameter("path", path)
			m.set_shader_parameter("perimeter", float(meta.path.perim))
		elif bits.size() > 2 and bits[2] == "spin": m.set_shader_parameter("kind", 2)
		mats.append(m)
		var o := MeshInstance3D.new()
		o.mesh = (c as MeshInstance3D).mesh
		o.name = c.name
		o.material_override = m
		o.layers = 2
		o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		if bits[1] == "belt": o.custom_aabb = AABB(Vector3(-1.7, -0.2, -3.3), Vector3(3.4, 1.4, 6.6))
		if String(c.name) == "turret_paint_9": o.position.y = -0.002      # the cupola's rim lay in the very plane of its lid
		frames[bits[0]].add_child(o)
	scene.free()
	for side: float in [1.0, -1.0]:
		var d := Decal.new()
		d.texture_albedo = load("res://assets/marks/number.png")
		d.size = Vector3(0.86, 0.7, 0.43)
		d.cull_mask = 2
		d.normal_fade = 0.3
		frames.turret.add_child(d)
		# read from outside: its own right is the reader's right, its y points out of the plate
		var out_ := Vector3(side, 0.0, 0.0)
		d.transform = Transform3D(Basis(Vector3(0, 0, -side), out_, Vector3.DOWN), Vector3(side * 1.05, 0.62, -0.25))
	_snap()
	_was = _now
	return self


func wreck(on := true) -> void:
	for m: ShaderMaterial in mats: m.set_shader_parameter("burn", 1.0 if on else 0.0)


func _snap() -> void:
	_was = _now
	_now = {"at": tank.transform, "yaw": tank.turret_yaw, "pitch": tank.gun_pitch, "l": tank.belt_l, "r": tank.belt_r, "z": tank.recoil_z}


func _physics_process(_dt: float) -> void:
	_snap()


func _process(_dt: float) -> void:
	var f := Engine.get_physics_interpolation_fraction()
	transform = TigerView.midway(_was.at, _now.at, f)
	frames.turret.rotation.y = lerp_angle(_was.yaw, _now.yaw, f)
	frames.gun.rotation.x = -lerpf(_was.pitch, _now.pitch, f)
	frames.recoil.position.z = lerpf(_was.z, _now.z, f)
	var th := global_transform.affine_inverse()
	if not holes.is_empty(): Breach.tell(holes, mats)
	for m: ShaderMaterial in mats:
		m.set_shader_parameter("to_hull", th)
		m.set_shader_parameter("run_l", TigerView._between(_was.l, _now.l, f))
		m.set_shader_parameter("run_r", TigerView._between(_was.r, _now.r, f))
