class_name TigerView extends Node3D
## The museum-built Tiger 131 hung on a sim tank: four frames (hull, turret, gun, barrel),
## two chains of 96 links, sixteen wheels a type that turn, lids, and the inside.
## It only reads the tank; everything that moves is drawn between two physics steps.

const DIR := "res://assets/tiger/"
const OFFSET := {"hull": Vector3(0, -0.010, -0.082), "turret": Vector3(0, -1.790, -0.282), "gun": Vector3(0, -2.215, -1.462), "recoil": Vector3(0, -2.215, -1.462)}
const OUTSIDE := ["hull", "fit", "rear", "run", "turret"]
const INSIDE := ["turin", "liner", "front", "bay"]
const ROOM := ["engine", "bay", "fan"]     ## the engine room: nobody sits there, so it is drawn only for an eye that can see into it
const ROOM_FROM := -1.0                    ## m: the bulkhead behind the turret
const FANS := 1.35                         ## turns of a fan for one of the engine: by eye, the gearing is not in the sources
const TRAVEL := 0.53        ## m the barrel comes back (measured on 131), over .07 s, and home in 1.2 s
const BACK := 0.07
const HOME := 1.2
const EXHAUST := [Vector3(0.373, 1.99, -2.957), Vector3(-0.373, 1.99, -2.957)]
## what a leaf cannot be inside: the hull with its tracks, and the turret round its own middle
const TYRE := Vector2(0.400, 0.3415)       ## a road wheel: over the rubber, over the rim that carries it
const BOX_HULL := AABB(Vector3(-1.86, 0.38, -3.05), Vector3(3.72, 1.46, 6.1))
const BOX_TURRET := AABB(Vector3(-1.08, 0.0, -1.55), Vector3(2.16, 0.92, 2.75))

# ---- what a person in one of its seats has before him: the same names in T34View
const NAME := "Tiger 131"
const VOICE := "de"
const WIDE := 3.7
## the men's eyes: place, frame, field of view, which way each faces when he sits down
const EYES := {
	Player.Seat.COMMANDER: [Vector3(0.545, 0.9395, -0.422), "turret", 70.0, 0.0], Player.Seat.GUNNER: [Vector3(0.52, 0.54, 0.218), "turret", 72.0, 0.3],
	Player.Seat.LOADER: [Vector3(-0.62, 0.57, -0.382), "turret", 72.0, 0.8], Player.Seat.DRIVER: [Vector3(0.505, 1.577, 2.28), "hull", 66.0, 0.0],
	Player.Seat.RADIO: [Vector3(-0.52, 1.62, 1.56), "hull", 70.0, 0.0],
}
## and with the head out of the hatch
const OUT := {
	Player.Seat.COMMANDER: ["turret", Vector3(0.545, 1.52, -0.42)], Player.Seat.LOADER: ["turret", Vector3(-0.653, 1.4, -0.098)],
	Player.Seat.DRIVER: ["hull", Vector3(0.9, 2.36, 1.916)], Player.Seat.RADIO: ["hull", Vector3(-0.9, 2.36, 1.916)],
}
## where the way there goes through the opening, and how high its rim is
const THROUGH := {
	Player.Seat.COMMANDER: [Vector3(0.545, 1.0, -0.422), 1.13], Player.Seat.LOADER: [Vector3(-0.653, 0.80, -0.098), 0.94],
	Player.Seat.DRIVER: [Vector3(0.9, 1.62, 1.94), 1.86], Player.Seat.RADIO: [Vector3(-0.9, 1.62, 1.94), 1.86],
}
const PEEK := []                 ## who looks out of an open hatch without putting his head through it
const DRIVES_OUT := false        ## the driver's seat, raised, has nothing to hold it up: the British found it cannot be driven so
const SIGHT := Vector3(0.44, 0.068, 1.15)        ## the TZF 9b's window in the mantlet, gun frame
const BOW_EYE := Vector3(0.06, 0.05, 0.12)       ## the KZF 2 beside its gun
const GLASS := [1, 2]            ## which glasses Optic draws for the gunner and the bow gunner
## Fields of view as built; "leaning in" shows the middle of the picture as large as the eye at the
## eyepiece had it, on a screen half a metre away. TZF 9b: 2.5 times, 24 degrees, the round field a
## little wider than the screen is high; KZF 2: 1.8 times, 18 degrees.
const TELE := [[16.4, 9.4], [12.2, 7.6]]
const MIL := TAU / 6400.0
const DIP := 0.0
const GAZE := [0.0, 0.0]
const FAR := 4000.0              ## m on the ring for the gun
const MG_FAR := 1200.0           ## the ring of the TZF 9b has a second scale, for the machine gun
## where the smoke gets out, and how wide the way is: the roof fan, then the lids
const VENTS := [["fan", Vector3(-0.55, 0.96, -0.76), 0.10], ["cupola_lid", Vector3(0.545, 1.12, -0.39), 0.16], ["loader_lid", Vector3(-0.653, 0.94, -0.098), 0.18]]
const BREECH := Vector3(0, 0, -1.2)              ## behind the block, gun frame
const BLOW := Vector3(0, 1, -0.25)               ## which way the exhaust goes
const TRACK := [1.4, 0.72]       ## half the gauge, width of a track
const CLEAR := -0.36             ## a round in the loader's arms keeps this far to the right of the gun


## Where a man's head goes from its place when he looks along `d` (his frame's): the loader bends
## down to his racks and up again, the driver takes his face from the slit to read what hangs
## beside him, the commander sinks beneath the ring of hours to see it.
static func bend(s: Player.Seat, low: bool, d: Vector3) -> Vector3:
	match s:
		Player.Seat.LOADER: return Vector3(0.16, -0.50, 0.10 + 0.22 * d.z) if low else Vector3(0.05 * d.x, 0.0, 0.10 * d.z)
		Player.Seat.DRIVER: return Vector3(-0.10 * d.x, 0.05, -0.17) * smoothstep(0.80, 0.35, d.z)
		Player.Seat.COMMANDER: if low: return Vector3(0.0, -0.36, 0.10)
	return Vector3.ZERO

## The slits with their glass: frame, middle of the inner face, yaw, pitch, width, height.
## Five round the cupola, one in either turret wall, the driver's visor.
const SLITS := [
	["turret", Vector3(0.545, 0.9395, -0.1075), 0.0, 0.0, 0.129, 0.05], ["turret", Vector3(0.8441, 0.9395, -0.3248), 1.2566, 0.0, 0.129, 0.05],
	["turret", Vector3(0.7299, 0.9395, -0.6764), 2.5133, 0.0, 0.129, 0.05], ["turret", Vector3(0.3601, 0.9395, -0.6764), 3.7699, 0.0, 0.129, 0.05],
	["turret", Vector3(0.2459, 0.9395, -0.3248), 5.0265, 0.0, 0.129, 0.05],
	["turret", Vector3(0.8979, 0.508, 0.502), 1.3177, 0.0, 0.136, 0.064], ["turret", Vector3(-0.9095, 0.509, 0.4106), -1.2217, 0.0, 0.136, 0.064],
	["hull", Vector3(0.504, 1.571, 2.351), 0.0, 0.157, 0.2115, 0.0495],
]
const SLIT_DEEP := 0.34

var tank: Tank
var embers := 0.0            ## how much fire lights the inside
var bare_rims := 0.0         ## 0..1 the rubber has burnt off: the wheels have come down on the track by its thickness
var torn := {}               ## lids that lie somewhere else
var off := false             ## the turret has been blown off and goes its own way
var ruin: Ruin               ## what is broken inside
var loading: Loading         ## the rounds, the covers and the breech at work
var slits: Array = []        ## [Node3D at the inner face, box half sizes]
var meta: Dictionary
var nodes := {}             ## frame -> Node3D that carries the model's own rest frame
var frames := {}            ## frame -> the moving node itself (origin on its hinge)
var parts := {}             ## name -> MeshInstance3D or MultiMeshInstance3D
var inner: Array = []       ## what is only drawn with the eye inside
var mats: Array = []
var inside_mats: Array = []
var floor_moves: Array[Projection] = [Projection.IDENTITY, Projection.IDENTITY, Projection.IDENTITY, Projection.IDENTITY, Projection.IDENTITY]    ## the hatch in the turret floor; the gunner's pedals: the left one with the shaft, the right one, the machine gun's, the rod
var _foot := 0.0            ## how far the traverse pedal is down: 1 to the left, -1 to the right
var _foot_mg := 0.0
var _mg_seen := 0
var _mg_t := 9.0
var turret_moves: Array[Projection] = [Projection.IDENTITY, Projection.IDENTITY, Projection.IDENTITY, Projection.IDENTITY]    ## his seat, the hand of the clock, the ring of hours, the clock's glass
var dials: Dials
var driver: TigerDriver      ## his feet and hands
var holes: Array = []        ## shot through it: Breach, the newest last
var chains: Array = []
var tracks: ThrownTrack      ## what becomes of them when they part
var spins: Array = []
var lids := {}              ## name -> {node, p, a, shut, open, want, k}
var shot_age := INF
var within := false
var ran := [0.0, 0.0]
var rod := 0.0
var _was := {}
var _now := {}
var _fan_rest: Array[Transform3D] = []
var _fan := 0.0
var _idle := 0.0           ## where the turret stood when the engine last turned it


func setup(t: Tank) -> TigerView:
	tank = t
	ride(self)
	meta = JSON.parse_string(FileAccess.get_file_as_string(DIR + "tiger.json"))
	for f: String in OFFSET:
		var h := Node3D.new()
		h.name = f
		var n := Node3D.new()
		n.name = "rest"
		n.position = OFFSET[f]
		h.add_child(n)
		frames[f] = h
		nodes[f] = n
	add_child(frames.hull)
	add_child(frames.turret)
	frames.turret.add_child(frames.gun)
	frames.gun.add_child(frames.recoil)
	frames.turret.position = Spec.v3(t.spec.at.turret)
	frames.gun.position = Spec.v3(t.spec.at.gun)
	var sky := {"hull": _table("hull"), "turret": _table("turret")}
	for s: String in OUTSIDE: _add_set(s, false, sky)
	for s: String in INSIDE: _add_set(s, true, sky)
	var more: Variant = JSON.parse_string(FileAccess.get_file_as_string(DIR + "engine.json")) if FileAccess.file_exists(DIR + "engine.json") else null
	if more != null:                      # it came later than the rest, in a pack of its own
		meta.sets.merge(more.sets)
		meta.parts.merge(more.parts)
		_add_set("engine", true, sky)
		for i in meta.parts.fan.at.size(): _fan_rest.append(_place(meta.parts.fan.at[i]))
	_floor()
	TigerSeal.build(self, mats[OUTSIDE.find("turret")])
	slits = add_slits(frames, SLITS, 5, 0.018)
	if t.loader != null:
		loading = Loading.new().setup(self, t.loader)
		add_child(loading)
		dials = Dials.new().setup(self)
		add_child(dials)
		driver = TigerDriver.new().setup(self)
		add_child(driver)
		driver._tell()
	ruin = Ruin.new().setup(self)
	add_child(ruin)
	tracks = ThrownTrack.new().setup(self)
	add_child(tracks)
	t.fired.connect(func(_r: Dictionary) -> void: shot_age = 0.0)
	Far.give_all(self)
	_snap()
	_was = _now
	return self


static func _table_image(raw: PackedByteArray, size: Array) -> ImageTexture3D:
	var w := int(size[0])
	var h := int(size[1])
	var d := int(size[2])
	var one := w * h * 4
	var pics: Array[Image] = []
	for z in d: pics.append(Image.create_from_data(w, h, false, Image.FORMAT_RGBA8, raw.slice(z * one, (z + 1) * one)))
	var t := ImageTexture3D.new()
	t.create(Image.FORMAT_RGBA8, w, h, d, false, pics)
	return t


func _table(k: String) -> ImageTexture3D:
	return _table_image(FileAccess.get_file_as_bytes(DIR + "shade_%s.bin" % k), meta["shade_" + k].size)


## The baked light as it was baked. Squeezed for the graphics card it keeps 32 steps of
## brightness, and white paint in a dim corner shows every one of them as a patch.
static func _light(s: String) -> Texture2D:
	return Effects.raw_picture("light_" + s)


func _add_set(s: String, inside: bool, sky: Dictionary) -> void:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/tiger_inside.gdshader" if inside else "res://shaders/tiger.gdshader")
	m.set_shader_parameter("colour", Gfx.tex(DIR + s + "_c.webp"))
	m.set_shader_parameter("orm", Gfx.tex(DIR + s + "_o.webp"))
	m.set_shader_parameter("grain", Gfx.tex(DIR + "grain.webp"))
	if inside:
		m.set_shader_parameter("light", _light(s))
		m.set_shader_parameter("layers", Spec.v3(meta.sets[s].layers))
		inside_mats.append(m)
	else:
		m.set_shader_parameter("relief", Gfx.tex(DIR + s + "_n.webp"))
		m.set_shader_parameter("is_turret", 1.0 if s == "turret" else 0.0)
		m.set_shader_parameter("links", 1.0 if s == "run" else 0.0)
		for k: String in ["hull", "turret"]:
			var lo := Spec.v3(meta["shade_" + k].lo)
			m.set_shader_parameter("sky_" + k, sky[k])
			m.set_shader_parameter(k + "_lo", lo)
			m.set_shader_parameter(k + "_size", Spec.v3(meta["shade_" + k].hi) - lo)
		mats.append(m)
	var scene: Node = (load(DIR + s + ".glb") as PackedScene).instantiate()
	for c: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var name_ := String(c.name)
		# the importer takes a name that ends in "_wheel" for a car's wheel and cuts the end off
		if not meta.parts.has(name_) and meta.parts.has(name_ + "_wheel"): name_ += "_wheel"
		if not meta.parts.has(name_): continue
		var q: Dictionary = meta.parts[name_]
		var mesh: Mesh = (c as MeshInstance3D).mesh
		var o: GeometryInstance3D
		if q.has("at") and q.at.size() > 1: o = _many(name_, mesh, q.at)
		else:
			o = MeshInstance3D.new()
			(o as MeshInstance3D).mesh = mesh
			if q.has("at"): o.transform = _place(q.at[0])
		o.name = name_
		o.material_override = m
		o.layers = 2 if not inside else 4
		o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		if inside:
			o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			o.visible = false
			inner.append(o)
		nodes[q.frame].add_child(o)
		parts[name_] = o
		if meta.lids.has(name_) and q.has("hinge"):
			var l: Array = meta.lids[name_]
			lids[name_] = {"node": o, "p": Spec.v3(q.hinge[0]), "a": Spec.v3(q.hinge[1]).normalized(), "shut": deg_to_rad(l[0]), "open": deg_to_rad(l[1]), "k": -1.0}
	scene.free()


static func _place(m: Array) -> Transform3D:
	return Transform3D(Vector3(m[0], m[1], m[2]), Vector3(m[3], m[4], m[5]), Vector3(m[6], m[7], m[8]), Vector3(m[9], m[10], m[11]))


func _many(name_: String, mesh: Mesh, at: Array) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = at.size()
	var rest: Array = []
	for i in at.size():
		rest.append(_place(at[i]))
		mm.set_instance_transform(i, rest[i])
	mm.custom_aabb = AABB(Vector3(-2.0, -0.4, -3.4), Vector3(4.0, 2.6, 7.0))
	mm.physics_interpolation_quality = MultiMesh.INTERP_QUALITY_FAST
	var o := MultiMeshInstance3D.new()
	o.multimesh = mm
	if name_ == "link":
		var half := at.size() / 2
		var a := Chain.new(mm, rest, 0, half)
		var b := Chain.new(mm, rest, half, half)
		chains = [a, b] if a.x > b.x else [b, a]
	elif meta.roll.has(name_): spins.append({"mm": mm, "rest": rest, "r": float(meta.roll[name_]), "name": name_})
	if name_.begins_with("wheel"): o.set_instance_shader_parameter("tyre", TYRE)
	return o


## Links lie where the pack put them; rolling by a whole link brings the chain back to
## exactly that. In between the pins run on the closed curve through all of them.
class Chain:
	var mm: MultiMesh
	var alt: MultiMesh          ## links of two kinds by turns: the odd ones are here
	var from: int
	var n: int
	var x: float
	var sx: float
	var y := PackedFloat32Array()
	var z := PackedFloat32Array()
	var pitch := 0.13
	var next := 1
	var sense := 1.0            ## -1: they are counted the way the upper run goes ahead

	func _init(m: MultiMesh, rest: Array, start: int, count: int) -> void:
		mm = m
		from = start
		n = count
		x = rest[start].origin.x
		sx = -1.0 if rest[start].basis.x.x < 0.0 else 1.0
		var low := INF
		for i in n:
			y.append(rest[start + i].origin.y)
			z.append(rest[start + i].origin.z)
			low = minf(low, y[i])
		var sum := 0.0
		var k := 0
		var ahead := 0.0
		var behind := 0.0
		for i in n:
			var j := (i + 1) % n
			var h := (i + n - 1) % n
			if y[i] < low + 0.0012 and y[j] < low + 0.0012:
				sum += Vector2(y[j] - y[i], z[j] - z[i]).length()
				k += 1
			var b: Vector3 = -rest[start + i].basis.z
			ahead += b.y * (y[j] - y[i]) + b.z * (z[j] - z[i])
			behind += b.y * (y[h] - y[i]) + b.z * (z[h] - z[i])
		next = 1 if ahead >= behind else -1
		var top := 0
		for i in n: if y[i] > y[top]: top = i
		if z[(top + 1) % n] > z[top]: sense = -1.0
		if k: pitch = sum / k

	func write(phase: float) -> void:
		var all := lay(phase)
		for i in n: put(i, all[i])


	func put(i: int, at: Transform3D) -> void:
		if alt == null: mm.set_instance_transform(from + i, at)
		else: (alt if i % 2 else mm).set_instance_transform(from + i / 2, at)


	## Where every link is with the track run on by so many.
	func lay(phase: float) -> Array[Transform3D]:
		phase *= sense
		var all: Array[Transform3D] = []
		all.resize(n)
		var whole := floori(phase)
		var t := 1.0 - (phase - whole)
		var t2 := t * t
		var t3 := t2 * t
		var w0 := -0.5 * t3 + t2 - 0.5 * t
		var w1 := 1.5 * t3 - 2.5 * t2 + 1.0
		var w2 := -1.5 * t3 + 2.0 * t2 + 0.5 * t
		var w3 := 0.5 * t3 - 0.5 * t2
		var qy := PackedFloat32Array()
		var qz := PackedFloat32Array()
		qy.resize(n)
		qz.resize(n)
		for j in n:
			var a := (j + n - 2) % n
			var b := (j + n - 1) % n
			var d := (j + 1) % n
			qy[j] = y[a] * w0 + y[b] * w1 + y[j] * w2 + y[d] * w3
			qz[j] = z[a] * w0 + z[b] * w1 + z[j] * w2 + z[d] * w3
		var shift := posmod(whole, n)
		for i in n:
			var j := (i + n - shift) % n
			var k := (j + n + next) % n
			var d := Vector2(qy[k] - qy[j], qz[k] - qz[j]).normalized()
			all[i] = Transform3D(Vector3(sx, 0, 0), Vector3(0, -d.y * sx, d.x * sx), Vector3(0, -d.x, -d.y), Vector3(x, qy[j], qz[j]))
		return all


## With nothing in the turret ring the sun would shine in beside the gun: a floor and a
## front of plain darkness, seen only through the gaps.
func _floor() -> void:
	var dark := StandardMaterial3D.new()
	dark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dark.albedo_color = Color(0.006, 0.005, 0.005)
	dark.cull_mode = BaseMaterial3D.CULL_DISABLED
	var disc := CylinderMesh.new()
	disc.top_radius = 0.98
	disc.bottom_radius = 0.98
	disc.height = 0.02
	for e: Array in [["turret", Vector3(0, 1.935, 0.282)], ["hull", Vector3(0, 1.6, 0.282)]]:
		var o := MeshInstance3D.new()
		o.mesh = disc
		o.material_override = dark
		o.position = e[1]
		o.name = "plug"
		o.layers = 2
		nodes[e[0]].add_child(o)
		parts["plug_" + String(e[0])] = o


## The glass of the slits and the cut behind it. `table`: frame, middle of the inner face, yaw, pitch, width, height and, if the glass leans, how much; `cup` = how
## many of them, from the first, are the cupola's and stand `near` m closer to the eye. -> [[node, half sizes of the cut]]
static func add_slits(on: Dictionary, table: Array, cup: int, near: float) -> Array:
	var slits_: Array = []
	for i in table.size():
		var q: Array = table[i]
		var o := Node3D.new()
		on[q[0]].add_child(o)
		o.transform = Transform3D(Basis.from_euler(Vector3(-q[3], q[2], 0)), q[1])
		if i < cup: o.position -= o.basis.z * near
		o.visible = false
		var w: float = q[4]
		var h: float = q[5]
		slits_.append([o, Vector3(w * 0.5, h * 0.5, SLIT_DEEP * 0.5)])
		var pane := MeshInstance3D.new()
		var plane := QuadMesh.new()
		plane.size = Vector2(w, h)
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/block_glass.gdshader")
		m.set_shader_parameter("size", Vector2(w, h))
		m.set_shader_parameter("seed", i * 0.137)
		plane.material = m
		pane.mesh = plane
		pane.layers = 4
		if q.size() > 6:      # the glass leans by this much while the cut stays level: its nearest edge is where the cut begins
			pane.rotation.x = -q[6]
			pane.position.z = sin(q[6]) * h * 0.5
		o.add_child(pane)
		# the cut through the armour, seen from the inside: four dark walls
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var c := [Vector2(-w, -h) * 0.5, Vector2(w, -h) * 0.5, Vector2(w, h) * 0.5, Vector2(-w, h) * 0.5]
		for k in 4:
			var a: Vector2 = c[k]
			var b: Vector2 = c[(k + 1) % 4]
			for v: Array in [[a, 0.0], [b, 0.0], [b, 1.0], [a, 0.0], [b, 1.0], [a, 1.0]]:
				st.set_color(Color(0.018, 0.03, 0.022).lerp(Color(0.10, 0.09, 0.07), v[1]))
				st.add_vertex(Vector3(v[0].x, v[0].y, v[1] * SLIT_DEEP * 0.45))
		var walls := MeshInstance3D.new()
		walls.mesh = st.commit()
		var wm := StandardMaterial3D.new()
		wm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		wm.vertex_color_use_as_albedo = true
		wm.cull_mode = BaseMaterial3D.CULL_DISABLED
		walls.material_override = wm
		walls.layers = 4
		walls.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		o.add_child(walls)
	return slits_


static func cut_slits(slits_: Array, all: Array, turret: Node3D, inside_: Array) -> void:
	var list: Array[Projection] = []
	for s: Array in slits_:
		var box := Transform3D(Basis.from_scale(s[1]), Vector3(0, 0, s[1].z - 0.012))
		list.append(Projection(((s[0] as Node3D).global_transform * box).affine_inverse()))
	while list.size() < 10: list.append(Projection(Vector4.ZERO, Vector4.ZERO, Vector4.ZERO, Vector4(9, 9, 9, 1)))      # nowhere
	for m: ShaderMaterial in all: m.set_shader_parameter("slit", list)
	var ring := Projection(turret.global_transform.affine_inverse())
	for m: ShaderMaterial in inside_: m.set_shader_parameter("ring", ring)


## The eye goes in or comes out: show the inside, and let the lamps burn.
## Is this place inside the armour, in the fighting compartment or the driver's?
func holds(p: Vector3) -> bool:
	var q: Vector3 = (nodes.hull.global_transform as Transform3D).affine_inverse() * p
	if q.z > -1.02 and q.z < 2.62 and q.y > 0.46 and q.y < 1.80 and absf(q.x) < (0.90 if q.y < 0.98 else 1.70):
		if q.z < 2.25 or q.y < 1.62: return true
	q = (frames.turret.global_transform as Transform3D).affine_inverse() * p
	if q.y > -0.05 and q.y < 0.90 and Vector2(q.x, q.z).length() < 0.98: return true
	return q.y >= 0.88 and q.y < 1.12 and Vector2(q.x - 0.545, q.z + 0.42).length() < 0.27


## or in the engine room behind them, where only a free eye gets?
func room(p: Vector3) -> bool:
	var q: Vector3 = (nodes.hull.global_transform as Transform3D).affine_inverse() * p
	return q.z > -2.40 and q.z <= -0.95 and q.y > 0.50 and q.y < 1.80 and absf(q.x) < (0.90 if q.y < 0.98 else 1.49)


func set_inside(on: bool) -> void:
	for s: Array in slits: s[0].visible = on
	for m: ShaderMaterial in mats + inside_mats: m.set_shader_parameter("looking_out", 1.0 if on else 0.0)
	for m: ShaderMaterial in inside_mats: m.set_shader_parameter("from_outside", 0.0)
	within = on
	if on: cut_slits(slits, mats + inside_mats, frames.turret, inside_mats)
	if not on: for h: Breach in holes: h.lit(false, Vector3.ZERO, 1.0)
	for o: Node3D in inner: o.visible = on
	parts.plug_turret.visible = not on
	parts.plug_hull.visible = not on


## Seen from outside with a lid open: what is behind it has to be there too.
func open_up(on: bool) -> void:
	set_inside(on)
	for s: Array in slits: s[0].visible = false
	for m: ShaderMaterial in mats + inside_mats: m.set_shader_parameter("looking_out", 0.0)
	for m: ShaderMaterial in inside_mats: m.set_shader_parameter("from_outside", 1.0 if on else 0.0)


func light_inside(day: float, open: float, haze: float, lamp := 0.9) -> void:
	lamp *= ruin.lamps()
	for h: Breach in holes: h.lit(true, Vector3(1.0, 0.86, 0.66) * lamp * (1.0 - 0.6 * haze), day)
	for m: ShaderMaterial in inside_mats:
		m.set_shader_parameter("lamps", Vector3(1.0, 0.86, 0.66) * lamp + Vector3(1.0, 0.40, 0.10) * embers)
		m.set_shader_parameter("shut", Vector3(0.92, 0.97, 1.0) * 2.6 * day)
		m.set_shader_parameter("open", Vector3(0.95, 0.98, 1.0) * 2.4 * open * day)
		m.set_shader_parameter("haze", haze)


func wreck(on := true) -> void:
	char_(1.0 if on else 0.0, 1.0 if on else 0.0)


## How far the fire has got with the paint and the rubber.
func char_(burn: float, ash: float, within_ := -1.0) -> void:
	for m: ShaderMaterial in mats:
		m.set_shader_parameter("burn", burn)
		m.set_shader_parameter("ash", ash)
	for m: ShaderMaterial in inside_mats: m.set_shader_parameter("burn", within_ if within_ >= 0.0 else burn)
	if bare_rims != ash:
		bare_rims = ash
		ran = [INF, INF]


## The openings the flame comes out of: Vector4 in the frame of the model, w the reach of the soot, less than 0 on the turret.
func flues(list: Array[Vector4]) -> void:
	for m: ShaderMaterial in mats:
		m.set_shader_parameter("flues", mini(9, list.size()))
		m.set_shader_parameter("flue", list.slice(0, 9))


static func recoil_travel(t: float, far := TRAVEL, home := HOME) -> float:
	if t >= BACK + home: return 0.0
	if t < BACK: return far * sin(t / BACK * PI * 0.5)
	var u := (t - BACK) / home
	return far * (1.0 - smoothstep(0.0, 1.0, minf(1.0, u * 1.02)))


## The model lays itself between two physics steps and does so before anything else looks
## at it. So the eye, the glass before it and the plates it is cut through all have one and
## the same place in every frame; read from the body they would be a step apart.
static func ride(v: Node3D) -> void:
	v.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	v.top_level = true
	v.process_priority = -10


var _idle_n := 0


static func midway(a: Transform3D, b: Transform3D, f: float) -> Transform3D:
	return b if a.origin.distance_squared_to(b.origin) > 4.0 else a.interpolate_with(b, f)


func _snap() -> void:
	_was = _now
	_now = {"at": tank.transform, "yaw": tank.turret_yaw, "pitch": tank.gun_pitch, "l": tank.belt_l, "r": tank.belt_r, "wl": tank.run_l, "wr": tank.run_r, "wheel": tank.wheel}


func _physics_process(_dt: float) -> void:
	_snap()


## How well a tank can be seen from where the picture is taken: 0 not at all, 1 so small that a link of its track is
## less than half a point of the picture, 2 well. What nobody sees need not turn.
static func shows(v: Node3D, at: Vector3) -> int:
	var cam := v.get_viewport().get_camera_3d()
	if cam == null: return 2
	var p := cam.global_transform.affine_inverse() * at
	if p.length_squared() < 900.0: return 2
	if p.z > 0.0: return 0
	var size_ := v.get_viewport().get_visible_rect().size
	var up := tan(deg_to_rad(cam.fov) * 0.5)
	if absf(p.y) > -p.z * up * 1.2 + 9.0 or absf(p.x) > -p.z * up * size_.x / maxf(size_.y, 1.0) * 1.2 + 9.0: return 0
	return 2 if size_.y / (-2.0 * p.z * up) > 4.0 else 1


static func _between(a: float, b: float, f: float) -> float:
	var d := b - a
	if absf(d) > 250.0: d -= signf(d) * 500.0
	return a + d * f


func _process(dt: float) -> void:
	if _was.is_empty(): _was = _now
	var f := Engine.get_physics_interpolation_fraction()
	if shot_age < 30.0: shot_age += dt
	transform = midway(_was.at, _now.at, f)
	if not off: frames.turret.rotation.y = lerp_angle(_was.yaw, _now.yaw, f)
	frames.gun.rotation.x = -lerpf(_was.pitch, _now.pitch, f)
	frames.recoil.position.z = -recoil_travel(shot_age)
	var well := shows(self, transform.origin)
	_idle_n += 1
	if well == 0 or well == 1 and _idle_n % 6: return
	var l := _between(_was.l, _now.l, f)
	var r := _between(_was.r, _now.r, f)
	var phase := [l / chains[0].pitch, r / chains[1].pitch]
	if absf(l - ran[0]) + absf(r - ran[1]) > 1e-5 or not visible or tracks.stirs():
		ran = [l, r]
		for i in 2: if not tracks.holds(i): chains[i].write(phase[i])
		tracks.draw(f, phase)
		var wheel := [_between(_was.wl, _now.wl, f), _between(_was.wr, _now.wr, f)]
		for s: Dictionary in spins:
			var teeth := roundf(TAU * s.r / chains[0].pitch) if s.name == "sprocket" else 0.0
			var driven: bool = s.name == "sprocket" or s.name == "idler"
			for i: int in s.rest.size():
				var t: Transform3D = s.rest[i]
				var side := 0 if t.origin.x > 0.0 else 1
				var a: float = (phase[side] + tracks.spun(side, true) / float(chains[0].pitch)) / teeth * TAU if teeth > 0.0 else (ran[side] + tracks.spun(side, false) if driven else wheel[side]) / float(s.r)
				s.mm.set_instance_transform(i, Transform3D(Basis(Vector3.RIGHT, fmod(a, TAU)) * t.basis, t.origin - Vector3(0, (TYRE.x - TYRE.y) * bare_rims if s.name.begins_with("wheel") else 0.0, 0)))
	var open_: Dictionary = _now.get("lids", tank.hatches.k)      # in a film: as they were
	for k: String in lids:
		var o: Dictionary = lids[k]
		if o.k == open_[k] or torn.has(k): continue
		o.k = open_[k]
		var turn := Basis(o.a, lerpf(o.shut, o.open, smoothstep(0.0, 1.0, o.k)))
		o.node.transform = Transform3D(turn, o.p - turn * o.p)
	_aerial()
	if within:
		cut_slits(slits, mats + inside_mats, frames.turret, inside_mats)
		_engine_room(dt)
		_hands(f)
		_feet(dt)
	if not holes.is_empty(): Breach.tell(holes, mats + inside_mats)
	var th: Transform3D = nodes.hull.global_transform.affine_inverse()
	var tt: Transform3D = nodes.turret.global_transform.affine_inverse()
	for m: ShaderMaterial in mats:
		m.set_shader_parameter("to_hull", th)
		m.set_shader_parameter("to_turret", tt)


## The engine room is drawn for whoever can see into it: from outside, or past the bulkhead. The
## fans that draw the air through the radiators turn with the engine.
func _engine_room(dt: float) -> void:
	if _fan_rest.is_empty(): return
	var eye := get_viewport().get_camera_3d()
	var seen := eye != null and ((nodes.hull.global_transform as Transform3D).affine_inverse() * eye.global_position).z < ROOM_FROM
	if not seen: seen = eye != null and not holds(eye.global_position)
	for k: String in ROOM: parts[k].visible = seen
	if not seen or not tank.running: return
	_fan = fmod(_fan + dt * tank.rpm / 60.0 * TAU * FANS, TAU)
	for i in _fan_rest.size(): (parts.fan as MultiMeshInstance3D).multimesh.set_instance_transform(i, _fan_rest[i] * Transform3D(Basis(Vector3.UP, _fan), Vector3.ZERO))


## The wheels under the men's hands: a degree of the gun is one turn of its wheel, the turret's
## goes round some seven hundred times for a circle, and only when the engine does not do the
## work; the driver's goes a quarter over each way (that by eye).
func _hands(f: float) -> void:
	var w := lerpf(_was.get("wheel", 0.0), _now.get("wheel", 0.0), f) * (driver.grip if driver != null else 1.0)
	if tank.running: _idle = frames.turret.rotation.y
	for q: Array in [["elev_wheel", -frames.gun.rotation.x * 360.0], ["traverse_wheel", wrapf(frames.turret.rotation.y - _idle, -PI, PI) * 700.0], ["steering_wheel", w * PI * 0.5]]:
		var h: Array = meta.parts[q[0]].hinge
		var p := Spec.v3(h[0])
		var turn := Basis(Spec.v3(h[1]).normalized(), fmod(q[1], TAU))
		parts[q[0]].transform = Transform3D(turn, p - turn * p)


## The gunner's feet. The drive of the turret hangs on one shaft with two pedals: the left one is
## fast to it and pressed forward turns the turret to the left; the right one stands tipped
## forward, and its heel pressed down turns to the right and takes the shaft back with it. On the
## same shaft hangs the small pedal of the machine gun (https://tiger1.info/EN/Gunners-pedals.html).
## How far they go is by eye.
const PEDAL := deg_to_rad(13.0)
func _feet(dt: float) -> void:
	var to := 0.0
	if tank.running and tank.alive() and not tank.orders.hold_gun or absf(tank.turret_vel) > 0.004 and tank.running:
		var share := tank.turret_vel / maxf(0.01, tank.traverse_top())
		to = signf(share) * sqrt(clampf(absf(share), 0.0, 1.0)) if absf(share) > 0.01 else 0.0
	_mg_t = 0.0 if tank.mg_shots.coax != _mg_seen else _mg_t + dt
	_mg_seen = tank.mg_shots.coax
	var was := Vector2(_foot, _foot_mg)
	_foot = move_toward(_foot, to, dt * 7.0)
	_foot_mg = move_toward(_foot_mg, 1.0 if _mg_t < 0.12 else 0.0, dt * 12.0)
	if was == Vector2(_foot, _foot_mg): return
	var axle := Vector3(0.949, 0.0, 0.316).normalized()
	var on := Vector3(0.363, 1.2215, 0.710) + Vector3(-0.316, 0.0, 0.949) * 0.030
	var tip := func(a: float) -> Transform3D:
		var b := Basis(axle, a)
		return Transform3D(b, on - b * on)
	var shaft: Transform3D = tip.call(PEDAL * _foot)
	var eye := on - axle * 0.224 + Vector3(0, 0.065, 0)
	floor_moves[1] = Projection(shaft)
	floor_moves[2] = Projection(tip.call(PEDAL * (_foot if _foot < 0.0 else _foot * 0.25)))
	floor_moves[3] = Projection(tip.call(deg_to_rad(-9.0) * _foot_mg))
	floor_moves[4] = Projection(Transform3D(Basis.IDENTITY, shaft * eye - eye))
	(parts.platform.material_override as ShaderMaterial).set_shader_parameter("lid_move", floor_moves)


## The barrel lays the aerial down where it sweeps over the right rear corner.
func _aerial() -> void:
	var a := fposmod(rad_to_deg(-tank.turret_yaw), 360.0)
	var want := smoothstep(88.0, 108.0, a) * (1.0 - smoothstep(158.0, 177.0, a))
	if want == rod: return
	rod = want
	var q: Dictionary = meta.parts.antenna_rod
	var p := Spec.v3(q.hinge[0])
	var turn := Basis(Spec.v3(q.hinge[1]), deg_to_rad(-88.0 * rod))
	parts.antenna_rod.transform = Transform3D(turn, p - turn * p) * _place(q.at[0])
