class_name T34View extends Node3D
## The museum-built T-34-85 (No. 340 of Kubinka) hung on a sim tank: four frames (hull, turret,
## gun, barrel), two chains of 72 links, one with a horn and one without by turns, ten wheels,
## and the inside. It only reads the tank; what moves is drawn between two physics steps.

const DIR := "res://assets/t34/"
## the model's own origin lies under the middle of the hull, 65 mm below the ground it stands on
const OFFSET := {"hull": Vector3(0, -0.065, 0), "turret": Vector3(0, -1.622, -0.5), "gun": Vector3(0.04, -2.07, -1.46), "recoil": Vector3(0.04, -2.07, -1.46)}
const OUTSIDE := ["hull", "fit", "kit", "run", "turret", "cup"]
## The commander's cupola and the lids stand a hand's breadth from the eyes of who looks out: they
## have pictures of their own, in the pack of the kit
const NEAR := ["cupola_ring", "cupola_lid", "loader_lid", "head_cdr"]
const NEAR_GLOW := 1.732      ## how strong the lamps are in cup_g: what t34_glb.py says as it writes them
const INSIDE := ["liner", "turin", "cab", "bay", "engine"]
const RECOIL := 0.300      ## m, the manual allows 280 to 320
const HOME := 0.55         ## s the gun takes to run out again, by eye
const A_TURN := 12.0       ## links the sprocket takes in a turn: six rollers, one to every second link
const EXHAUST := [Vector3(0.496, 1.104, -2.88), Vector3(-0.496, 1.104, -2.88)]
const TYRE := Vector2(0.415, 0.3438)       ## a road wheel: over the rubber, over the rim that carries it
const BOX_HULL := AABB(Vector3(-1.5, 0.36, -3.0), Vector3(3.0, 1.2, 6.0))
const BOX_TURRET := AABB(Vector3(-1.0, 0.0, -1.5), Vector3(2.0, 0.85, 2.75))

# ---- what a person in one of its seats has before him: the same names in TigerView
const NAME := "Т-34-85"
const VOICE := "ru"
const WIDE := 3.0
## The men's eyes: place, frame, field of view, which way each faces when he sits down; and with the hatch open. The driver of
## a T-34 does not climb out of his: he looks through the opening, still inside.
const EYES := {
	Player.Seat.COMMANDER: [Vector3(0.330, 0.848, -0.60), "turret", 74.0, 0.0], Player.Seat.GUNNER: [Vector3(0.46, 0.56, -0.02), "turret", 72.0, -0.15],
	Player.Seat.LOADER: [Vector3(-0.47, 0.60, -0.02), "turret", 72.0, 0.5], Player.Seat.DRIVER: [Vector3(0.272, 1.245, 1.60), "hull", 66.0, 0.0],
	Player.Seat.RADIO: [Vector3(-0.47, 1.33, 1.42), "hull", 70.0, 0.0],
}
const OUT := {
	Player.Seat.COMMANDER: ["turret", Vector3(0.371, 1.40, -0.43)], Player.Seat.LOADER: ["turret", Vector3(-0.436, 1.17, -0.36)],
	Player.Seat.DRIVER: ["hull", Vector3(0.228, 1.33, 1.56)],
}
const THROUGH := {Player.Seat.COMMANDER: [Vector3(0.371, 0.93, -0.50), 1.06], Player.Seat.LOADER: [Vector3(-0.436, 0.72, -0.35), 0.87]}
const PEEK := [Player.Seat.DRIVER]
const DRIVES_OUT := true         ## with his lid up is how a T-34 was driven whenever nobody fired at it
const SIGHT := Vector3(0.374, -0.002, 0.45)      ## the TSh-16's window in the mantlet, gun frame
const BOW_EYE := Vector3(-0.052, 0.085, 0.40)    ## the PPU-8T goes with its gun, a little to the left of it
const GLASS := [4, 5]
## TSh-16: 4 times, 16 degrees; PPU-8T: 1.15 times, 25 degrees (manual of 1945, part 1, p. 19). Shown so large
## that things grow against the TZF 9b as they do in the glass.
const TELE := [[12.5, 5.9], [17.0, 10.6]]
const MIL := TAU / 6000.0
const DIP := 61.0 * MIL                          ## the tip of the TSh-16's middle chevron stands that high in the field at no range: a photograph through one
const GAZE := [18.0 * MIL, 50.0 * MIL]           ## where he looks in it: at the chevrons and the scales over them
const FAR := 5200.0
const MG_FAR := 1500.0
## the middle between the two fan domes at the turret's rear, then the lids
const VENTS := [["fan", Vector3(-0.092, 0.90, -1.03), 0.16], ["cupola_lid", Vector3(0.371, 1.09, -0.42), 0.16], ["loader_lid", Vector3(-0.436, 0.90, -0.33), 0.17]]
const BREECH := Vector3(0, 0, -1.12)
const BLOW := Vector3(0, -0.15, -1)
const TRACK := [1.25, 0.5]
const CLEAR := -0.34


## As in TigerView: the loader bends to the boxes on the floor, the driver sits back from his mirrors.
static func bend(s: Player.Seat, low: bool, d: Vector3) -> Vector3:
	match s:
		Player.Seat.LOADER:
			# the guard hides the breech from where he sits: to load he stands behind it and looks
			# over the wall of the case catcher. To the floor he bends by how far down he looks
			var flat := Vector2(d.x, d.z).normalized()
			var gun := smoothstep(0.35, 0.75, flat.x) * smoothstep(-0.6, -0.1, flat.y)
			var up := Vector3(0.05 * d.x, 0.0, 0.08 * d.z).lerp(Vector3(0.09, -0.01, -0.34), gun)
			return up.lerp(Vector3(0.10, -0.50, 0.10 + 0.30 * d.z), smoothstep(0.45, 0.75, -d.y))
		Player.Seat.DRIVER: return Vector3(-0.05 * d.x, 0.05, -0.20) * smoothstep(0.90, 0.55, d.z)
	return Vector3.ZERO
## Glass to look out through: the cupola's five blocks, the slit in the right wall, the driver's two mirrors in his lid (they lift
## the view by a hand's breadth, which is left out here). The places are those of the workshop's sheets.
const CUP := Vector3(0.371, 0.883, -0.418)
## The wall leans, so the glass of its slit does too; the cut through the armour is level.
const SLIT_WALL := ["turret", Vector3(-0.7539, 0.5172, 0.1709), -1.268, 0.0, 0.129, 0.031, 0.41]
const MIRRORS := [["lid", Vector3(0.378, 1.247, 1.728), 0.087, 0.0, 0.120, 0.027], ["lid", Vector3(0.166, 1.247, 1.728), 0.0, 0.0, 0.120, 0.027]]
## [shut, open] in degrees about the hinge of the model
const LIDS := {"cupola_lid": [0.0, 98.0], "loader_lid": [0.0, 105.0], "lid_driver": [0.0, 62.0], "deck_hatch": [0.0, -70.0], "rear_hatch": [0.0, 168.0]}

var tank: Tank
var embers := 0.0            ## how much fire lights the inside
var bare_rims := 0.0         ## 0..1 the rubber has burnt off: the wheels have come down on the track by its thickness
var torn := {}               ## lids that lie somewhere else
var off := false             ## the turret has been blown off and goes its own way
var ruin: Ruin               ## what is broken inside
var meta: Dictionary
var frames := {}           ## frame -> the moving node (origin on its hinge)
var nodes := {}            ## frame -> what carries the model's own rest place
var parts := {}
var inner: Array = []      ## drawn only when one can look in
var mats: Array = []
var inside_mats: Array = []
var glows: Array = []      ## [material, how strong]: armour whose inner sides the lamps reach
var holes: Array = []      ## shot through it: Breach, the newest last
var chains: Array = []
var tracks: ThrownTrack    ## what becomes of them when they part
var spins: Array = []
var lids := {}             ## name -> {node, p, a, k}
var slits: Array = []
var within := false
var dials: T34Dials        ## needles, levers, wheels and the breech
var loading: T34Loading    ## the rounds, the boxes of the floor and the empty case
var shot_age := INF
var ran := [INF, INF]
var _was := {}
var _now := {}


## Its inside comes in a pack of its own.
static func has_inside() -> bool:
	return ResourceLoader.exists(DIR + "turin.glb")


func setup(t: Tank) -> T34View:
	tank = t
	TigerView.ride(self)
	meta = JSON.parse_string(FileAccess.get_file_as_string(DIR + "museum.json"))
	# ropes, saw, spades, ice cleats: a tank in the field has them, No. 340 does not. They come in a pack of their own
	if ResourceLoader.exists(DIR + "kit.glb"):
		meta.sets.kit = {"inside": false}
		meta.parts.kit = {"set": "kit", "frame": "hull"}
	if ResourceLoader.exists(DIR + "cup.glb"):
		meta.sets.cup = {"inside": false, "glow": NEAR_GLOW}
		for k: String in NEAR: meta.parts[k].set = "cup"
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
	var sky := {}
	for k: String in ["hull", "turret"]:
		sky[k] = TigerView._table_image(FileAccess.get_file_as_bytes(DIR + "shade_%s.bin" % k), meta["shade_" + k].size)
	for s: String in OUTSIDE:
		if meta.sets.has(s): _add_set(s, false, sky)
	for s: String in INSIDE:
		if meta.sets.has(s): _add_set(s, true, sky)
	t.fired.connect(func(_r: Dictionary) -> void: shot_age = 0.0)
	if not inner.is_empty():
		_windows()
		dials = T34Dials.new().setup(self)
		add_child(dials)
		if t.loader is LoaderT34:
			loading = T34Loading.new().setup(self, t.loader)
			add_child(loading)
	ruin = Ruin.new().setup(self)
	add_child(ruin)
	_belts()
	tracks = ThrownTrack.new().setup(self)
	add_child(tracks)
	Far.give_all(self)
	_snap()
	_was = _now
	return self


func _add_set(s: String, inside: bool, sky: Dictionary) -> void:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/tiger_inside.gdshader" if inside else "res://shaders/tiger.gdshader")
	m.set_shader_parameter("colour", Gfx.tex(DIR + s + "_c.webp"))
	m.set_shader_parameter("orm", Gfx.tex(DIR + s + "_o.webp"))
	m.set_shader_parameter("grain", Gfx.tex(TigerView.DIR + "grain.webp"))
	if inside:
		m.set_shader_parameter("light", Gfx.tex(DIR + s + "_g.webp"))
		m.set_shader_parameter("layers", Spec.v3(meta.sets[s].layers))
		inside_mats.append(m)
	else:
		m.set_shader_parameter("relief", Gfx.tex(DIR + s + "_n.webp"))
		m.set_shader_parameter("is_turret", 1.0 if s in ["turret", "cup"] else 0.0)
		m.set_shader_parameter("links", 1.0 if s == "run" else 0.0)
		for k: String in ["hull", "turret"]:
			var lo := Spec.v3(meta["shade_" + k].lo)
			m.set_shader_parameter("sky_" + k, sky[k])
			m.set_shader_parameter(k + "_lo", lo)
			m.set_shader_parameter(k + "_size", Spec.v3(meta["shade_" + k].hi) - lo)
		if meta.sets[s].has("glow"):
			m.set_shader_parameter("glow", Gfx.tex(DIR + s + "_g.webp"))
			glows.append([m, float(meta.sets[s].glow)])
		mats.append(m)
	var scene: Node = (load(DIR + s + ".glb") as PackedScene).instantiate()
	for c: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var name_ := String(c.name)
		# the importer takes a name that ends in "_wheel" for a car's wheel and cuts the end off
		if not meta.parts.has(name_) and meta.parts.has(name_ + "_wheel"): name_ += "_wheel"
		if not meta.parts.has(name_) or meta.parts[name_].set != s: continue      # the turret's own pictures still hold the lids as they were
		var q: Dictionary = meta.parts[name_]
		var mesh: Mesh = (c as MeshInstance3D).mesh
		var o: GeometryInstance3D
		if q.has("at") and q.at.size() > 1: o = _many(name_, mesh, q.at)
		else:
			o = MeshInstance3D.new()
			(o as MeshInstance3D).mesh = mesh
			if q.has("at"): o.transform = TigerView._place(q.at[0])
		o.name = name_
		o.material_override = m
		o.layers = 4 if inside else 2
		o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		if inside:
			o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			o.visible = false
			inner.append(o)
		nodes[q.frame].add_child(o)
		parts[name_] = o
		if LIDS.has(name_) and q.has("hinge"):
			lids[name_] = {"node": o, "p": Spec.v3(q.hinge[0]), "a": Spec.v3(q.hinge[1]).normalized(), "k": 0.0}
	scene.free()


func _many(name_: String, mesh: Mesh, at: Array) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = at.size()
	var rest: Array = []
	for i in at.size():
		rest.append(TigerView._place(at[i]))
		mm.set_instance_transform(i, rest[i])
	mm.custom_aabb = AABB(Vector3(-1.8, -0.4, -3.4), Vector3(3.6, 2.0, 6.8))
	mm.physics_interpolation_quality = MultiMesh.INTERP_QUALITY_FAST
	var o := MultiMeshInstance3D.new()
	o.multimesh = mm
	o.set_meta("rest", rest)
	if meta.roll.has(name_): spins.append({"mm": mm, "rest": rest, "r": float(meta.roll[name_]), "name": name_})
	if name_.begins_with("wheel"): o.set_instance_shader_parameter("tyre", TYRE)
	return o


## Horned and flat links in the order they hang together, first the left side, then the right.
func _belts() -> void:
	var horn: MultiMeshInstance3D = parts.link_horn
	var flat: MultiMeshInstance3D = parts.link
	var a: Array = horn.get_meta("rest")
	var b: Array = flat.get_meta("rest")
	var half := a.size() / 2
	for side in 2:
		var row: Array = []
		for i in half: row.append_array([a[side * half + i], b[side * half + i]])
		var c := TigerView.Chain.new(horn.multimesh, row, 0, row.size())
		c.alt = flat.multimesh
		c.from = side * half
		chains.append(c)


func _windows() -> void:
	var table: Array = []
	for i in 5:
		var a := deg_to_rad(44.0 + 72.0 * i)
		table.append(["turret", CUP + Vector3(sin(a), 0, cos(a)) * 0.303, a, 0.0, 0.125, 0.044])
	table.append(SLIT_WALL)
	table.append_array(MIRRORS)
	var on := frames.duplicate()
	if parts.has("lid_driver"):
		on.lid = Node3D.new()
		on.lid.position = -OFFSET.hull
		parts.lid_driver.add_child(on.lid)
	else: on.lid = frames.hull
	slits = TigerView.add_slits(on, table, 5, 0.0)


## Is this place inside the armour: under the turret, by the driver, in the turret or the cupola?
func holds(p: Vector3) -> bool:
	var q: Vector3 = (frames.hull.global_transform as Transform3D).affine_inverse() * p
	if q.z > -0.42 and q.z < 2.45 and q.y > 0.40 and q.y < 1.54 and absf(q.x) < (0.88 if q.y < 1.02 else 1.42 - (q.y - 1.02) * 0.85):
		if q.y - 1.50 < (1.55 - q.z) * 0.69: return true
	q = (frames.turret.global_transform as Transform3D).affine_inverse() * p
	if q.y > -0.10 and q.y < 0.83 and Vector2(q.x, q.z + 0.1).length() < 0.95: return true
	return q.y >= 0.80 and q.y < 1.05 and Vector2(q.x - CUP.x, q.z - CUP.z).length() < 0.32


## or behind the bulkhead, by the engine, where only a free eye gets?
func room(p: Vector3) -> bool:
	var q: Vector3 = (frames.hull.global_transform as Transform3D).affine_inverse() * p
	return q.z > -2.80 and q.z <= -0.42 and q.y > 0.42 and q.y < 1.48 and absf(q.x) < (0.88 if q.y < 1.02 else 1.42 - (q.y - 1.02) * 0.85)


## The eye goes in or comes out.
func set_inside(on: bool) -> void:
	for s: Array in slits: s[0].visible = on
	for m: ShaderMaterial in mats + inside_mats: m.set_shader_parameter("looking_out", 1.0 if on else 0.0)
	for m: ShaderMaterial in inside_mats: m.set_shader_parameter("from_outside", 0.0)
	within = on
	if on: TigerView.cut_slits(slits, mats + inside_mats, frames.turret, inside_mats)
	else: for h: Breach in holes: h.lit(false, Vector3.ZERO, 1.0)
	for o: Node3D in inner: o.visible = on
	if not on: for g: Array in glows: g[0].set_shader_parameter("glow_by", Vector3.ZERO)


## Seen from outside with a lid open, or through a hole: what is behind it has to be there.
func open_up(on: bool) -> void:
	set_inside(on)
	for s: Array in slits: s[0].visible = false
	for m: ShaderMaterial in mats + inside_mats: m.set_shader_parameter("looking_out", 0.0)
	for m: ShaderMaterial in inside_mats: m.set_shader_parameter("from_outside", 1.0 if on else 0.0)


func light_inside(day: float, open: float, haze: float, lamp := 0.9) -> void:
	lamp *= ruin.lamps()
	for h: Breach in holes: h.lit(true, Vector3(1.0, 0.86, 0.66) * lamp * (1.0 - 0.6 * haze), day)
	for g: Array in glows: g[0].set_shader_parameter("glow_by", Vector3(1.0, 0.86, 0.66) * lamp * g[1])
	for m: ShaderMaterial in inside_mats:
		m.set_shader_parameter("lamps", Vector3(1.0, 0.86, 0.66) * lamp + Vector3(1.0, 0.40, 0.10) * embers)
		m.set_shader_parameter("shut", Vector3(0.92, 0.97, 1.0) * 2.6 * day)
		m.set_shader_parameter("open", Vector3(0.95, 0.98, 1.0) * 2.4 * open * day)
		m.set_shader_parameter("haze", haze)


func swing(lid: String, share: float) -> void:
	var o: Dictionary = lids[lid]
	if o.k == share: return
	o.k = share
	var turn := Basis(o.a, deg_to_rad(lerpf(LIDS[lid][0], LIDS[lid][1], smoothstep(0.0, 1.0, share))))
	o.node.transform = Transform3D(turn, o.p - turn * o.p)
	(o.node as GeometryInstance3D).set_instance_shader_parameter("glow_on", 1.0 - smoothstep(0.0, 0.5, share))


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


var _idle_n := 0


func _snap() -> void:
	_was = _now
	_now = {"at": tank.transform, "yaw": tank.turret_yaw, "pitch": tank.gun_pitch, "l": tank.belt_l, "r": tank.belt_r, "wl": tank.run_l, "wr": tank.run_r}


func _physics_process(_dt: float) -> void:
	_snap()


func _process(dt: float) -> void:
	if _was.is_empty(): _was = _now
	var f := Engine.get_physics_interpolation_fraction()
	if shot_age < 90.0: shot_age += dt
	transform = TigerView.midway(_was.at, _now.at, f)
	if not off: frames.turret.rotation.y = lerp_angle(_was.yaw, _now.yaw, f)
	frames.gun.rotation.x = -lerpf(_was.pitch, _now.pitch, f)
	frames.recoil.position.z = -TigerView.recoil_travel(shot_age, RECOIL, HOME)
	var well := TigerView.shows(self, transform.origin)
	_idle_n += 1
	if well == 0 or well == 1 and _idle_n % 6: return
	var way := [TigerView._between(_was.l, _now.l, f), TigerView._between(_was.r, _now.r, f)]
	if absf(way[0] - ran[0]) + absf(way[1] - ran[1]) > 1e-5 or not visible or tracks.stirs():
		ran = way
		for i in 2: if not tracks.holds(i): chains[i].write(way[i] / chains[i].pitch)
		tracks.draw(f, [way[0] / chains[0].pitch, way[1] / chains[1].pitch])
		var wheel := [TigerView._between(_was.wl, _now.wl, f), TigerView._between(_was.wr, _now.wr, f)]
		for s: Dictionary in spins:
			for i: int in s.rest.size():
				var t: Transform3D = s.rest[i]
				var side := 0 if t.origin.x > 0.0 else 1
				var a: float = (way[side] + tracks.spun(side, true)) / chains[side].pitch / A_TURN * TAU if s.name == "sprocket" else (way[side] + tracks.spun(side, false) if s.name == "idler" else wheel[side]) / float(s.r)
				s.mm.set_instance_transform(i, Transform3D(Basis(Vector3.RIGHT, fmod(a, TAU)) * t.basis, t.origin - Vector3(0, (TYRE.x - TYRE.y) * bare_rims if s.name.begins_with("wheel") else 0.0, 0)))
	var open_: Dictionary = _now.get("lids", tank.hatches.k)      # in a film: as they were
	for l: String in lids: if open_.has(l) and not torn.has(l): swing(l, open_[l])
	if within: TigerView.cut_slits(slits, mats + inside_mats, frames.turret, inside_mats)
	if not holes.is_empty(): Breach.tell(holes, mats + inside_mats)
	var th: Transform3D = nodes.hull.global_transform.affine_inverse()
	var tt: Transform3D = nodes.turret.global_transform.affine_inverse()
	for m: ShaderMaterial in mats:
		m.set_shader_parameter("to_hull", th)
		m.set_shader_parameter("to_turret", tt)
