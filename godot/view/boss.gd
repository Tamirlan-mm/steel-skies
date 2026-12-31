class_name Boss extends MeshInstance3D
## The commander in his hatch, as others see him: his body from the hips up (tools/godot/crewman.py), in the pose in
## which a bullet finds him (Tank.bared). He comes up behind his lid and goes down before it; what he looks at he turns to.

const RISE := 0.62         ## m he goes down to be under the lid
const SLOW := 0.55         ## s it takes him
static var _made := {}

var k := 0.0               ## 0 inside .. 1 out
var _turn := 0.0


static func shape(id: String) -> ArrayMesh:
	if _made.has(id): return _made[id]
	var f := FileAccess.open("res://data/man_%s.bin" % id, FileAccess.READ)
	var n := f.get_32()
	var m := f.get_32()
	var at := f.get_buffer(n * 12).to_vector3_array()
	var raw := f.get_buffer(n * 3)
	var shade := f.get_buffer(n)
	var paint := f.get_buffer(n * 4)
	var ids := f.get_buffer(m * 6)
	var nor := PackedVector3Array()
	var col := PackedColorArray()
	var uv := PackedVector2Array()
	nor.resize(n)
	col.resize(n)
	uv.resize(n)
	for i in n:
		nor[i] = Vector3(raw.decode_s8(i * 3), raw.decode_s8(i * 3 + 1), raw.decode_s8(i * 3 + 2)).normalized()
		col[i] = Color8(paint[i * 4], paint[i * 4 + 1], paint[i * 4 + 2]).srgb_to_linear()
		uv[i] = Vector2(shade[i] / 255.0, paint[i * 4 + 3] / 255.0)
	var ix := PackedInt32Array()
	ix.resize(m * 3)
	for i in m * 3: ix[i] = ids.decode_u16(i * 2)
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = at
	a[Mesh.ARRAY_NORMAL] = nor
	a[Mesh.ARRAY_COLOR] = col
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = ix
	# simpler shapes for farther off, as the engine makes them for a model, and those of Far after them
	var im := ImporterMesh.new()
	im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a)
	im.generate_lods(60.0, 25.0, [])
	var out := im.get_mesh()
	Far.give(out)
	var s := ShaderMaterial.new()
	s.shader = load("res://shaders/man.gdshader")
	out.surface_set_material(0, s)
	_made[id] = out
	return out


func setup(tank: Tank, turret: Node3D) -> Boss:
	mesh = shape(tank.id)
	layers = 2
	position = Vector3(0, -RISE, 0)
	visible = false
	turret.add_child(self)
	return self


## `out`: he stands there; `hidden`: the eye is his own; `to`: the way he looks, in the turret's frame.
func step(dt: float, out: bool, hidden: bool, lid: float, to := 0.0, mid := Vector3.ZERO) -> void:
	k = move_toward(k, 1.0 if out else 0.0, dt / SLOW)
	visible = k > 0.0 and not hidden and lid > 0.5
	if not visible: return
	_turn = lerp_angle(_turn, to, 1.0 - exp(-dt * 2.0))
	var b := Basis(Vector3.UP, _turn)
	transform = Transform3D(b, mid - b * mid + Vector3.DOWN * RISE * (1.0 - smoothstep(0.0, 1.0, k)))
