class_name Indoor extends MeshInstance3D
## The smoke in the fighting compartment as the man in it sees it: shaders/indoor.gdshader,
## told every frame what sim/fumes.gd says is in the air.

const BREECH := Vector3(0, 0, -1.25)        ## behind the block, in the gun's frame
const WAYS := [Vector3(-0.55, 0.96, -0.76), Vector3(0.545, 1.12, -0.39), Vector3(-0.65, 0.94, 0.33)]  ## fan, cupola, loader's lid, in the turret's
static var _air: ImageTexture3D
var _mat := ShaderMaterial.new()
var _t := 0.0
var rehearse := false                       ## drawn though there is no smoke, to be ready for it


## Four kinds of rolling lumps in three dimensions, the same on opposite sides.
static func air() -> ImageTexture3D:
	if _air == null:
		var of: Array = []
		for k in 4:
			var n := FastNoiseLite.new()
			n.seed = 11 + k * 7
			n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
			n.frequency = 0.075
			n.fractal_octaves = 4
			n.fractal_gain = 0.55
			of.append(n.get_seamless_image_3d(48, 48, 48))
		# four of them side by side in one texture: one look-up instead of four
		var pics: Array[Image] = []
		for z in 48:
			var bytes := PackedByteArray()
			bytes.resize(48 * 48 * 4)
			for k in 4:
				var one: PackedByteArray = of[k][z].get_data()
				for i in 48 * 48: bytes[i * 4 + k] = one[i]
			pics.append(Image.create_from_data(48, 48, false, Image.FORMAT_RGBA8, bytes))
		_air = ImageTexture3D.new()
		_air.create(Image.FORMAT_RGBA8, 48, 48, 48, false, pics)
	return _air


func setup(cam: Camera3D) -> Indoor:
	var q := QuadMesh.new()
	q.size = Vector2(2, 2)
	mesh = q
	_mat.shader = load("res://shaders/indoor.gdshader")
	_mat.set_shader_parameter("air", air())
	_mat.render_priority = 100
	material_override = _mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	extra_cull_margin = 16000.0
	visible = false
	cam.add_child(self)
	return self


func step(dt: float, on: bool, tank: Tank, view: TigerView) -> void:
	_t += dt
	var f := tank.fumes
	visible = on and (rehearse or f.haze + f.plume > 0.004)
	if not visible: return
	var hull: Transform3D = view.frames.hull.global_transform.affine_inverse()
	var turret: Transform3D = hull * view.frames.turret.global_transform
	_mat.set_shader_parameter("into", hull)
	_mat.set_shader_parameter("t", _t)
	_mat.set_shader_parameter("haze", f.haze)
	# thrown back from the breech, it slows, climbs to the roof and drifts to the fan
	var s := f.since
	var from: Vector3 = hull * view.frames.gun.global_transform * (BREECH + Vector3(0, 0, -0.55 * (1.0 - exp(-s * 1.6))))
	var roof: Vector3 = turret * (WAYS[0] + Vector3(0.25, -0.22, 0.1))
	var wide := 0.16 + 0.42 * (1.0 - exp(-s * 0.7)) + 0.05 * s
	_mat.set_shader_parameter("heart", from.lerp(roof, 1.0 - exp(-s / 5.0)))
	_mat.set_shader_parameter("wide", wide)
	# the same smoke in a bigger room is thinner
	_mat.set_shader_parameter("core", f.plume * Fumes.VOLUME / (15.75 * wide * wide * wide))
	var k := [0.9 if f.fan else 0.0, tank.hatches.k.cupola_lid, tank.hatches.k.loader_lid]
	var ways: Array[Vector4] = []
	for i in 3:
		var p: Vector3 = turret * (WAYS[i] as Vector3)
		ways.append(Vector4(p.x, p.y, p.z, k[i]))
	_mat.set_shader_parameter("pull", ways)
