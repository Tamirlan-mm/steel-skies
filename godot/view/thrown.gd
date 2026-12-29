class_name Thrown extends RigidBody3D
## A piece a burst has torn off a tank: the turret, a lid. It flies, tumbles, comes down on the
## real ground and stays there. The ground has no body of its own for the engine, so a patch
## of it is laid out round the tank.

const GROUND := 8
static var _patches := {}

var node: Node3D
var home: Node3D             ## where it belongs, and how it stood there
var rest: Transform3D


## `what` leaves its parent as it stands and goes with this body; `pts` are its corners in its own frame.
static func off(world_: Node, land: Ground, what: Node3D, pts: PackedVector3Array, kg: float, push: Vector3, turn: Vector3) -> Thrown:
	var t := Thrown.new()
	t.node = what
	t.home = what.get_parent()
	t.rest = what.transform
	t.mass = kg
	t.collision_layer = 4
	t.collision_mask = GROUND | 2 | 4
	t.physics_material_override = PhysicsMaterial.new()
	t.physics_material_override.friction = 0.7
	t.physics_material_override.bounce = 0.05
	t.angular_damp = 0.35
	t.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	var mid := Vector3.ZERO
	for p in pts: mid += p / pts.size()
	t.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	t.center_of_mass = mid
	var c := CollisionShape3D.new()
	var h := ConvexPolygonShape3D.new()
	h.points = pts
	c.shape = h
	t.add_child(c)
	var at := what.global_transform.orthonormalized()
	world_.add_child(t)
	t.global_transform = at
	t.reset_physics_interpolation()
	what.reparent(t, true)
	what.transform = Transform3D.IDENTITY
	t.linear_velocity = push
	t.angular_velocity = turn
	_patch(world_, land, at.origin)
	return t


## For a film of what was before: back in its place, or (false) torn off again.
func whole(yes: bool) -> void:
	node.reparent(home if yes else self, false)
	node.transform = rest if yes else Transform3D.IDENTITY
	node.reset_physics_interpolation()


static func _patch(world_: Node, land: Ground, at: Vector3) -> void:
	var key := Vector2i((Vector2(at.x, at.z) / 12.0).round())
	if _patches.has(key) and is_instance_valid(_patches[key]): return
	var n := 81
	var s := StaticBody3D.new()
	s.collision_layer = GROUND
	s.collision_mask = 0
	var m := HeightMapShape3D.new()
	m.map_width = n
	m.map_depth = n
	var d := PackedFloat32Array()
	d.resize(n * n)
	var c := Vector2(key) * 12.0
	for j in n:
		for i in n: d[j * n + i] = land.height(c.x + (i - n / 2) * 1.0, c.y + (j - n / 2) * 1.0)
	m.map_data = d
	var q := CollisionShape3D.new()
	q.shape = m
	s.add_child(q)
	s.position = Vector3(c.x, 0, c.y)
	world_.add_child(s)
	_patches[key] = s
