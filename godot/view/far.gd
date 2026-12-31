class_name Far extends RefCounted
## Shapes of a tank for far off. The engine makes simpler ones itself when it takes a model in, but it never joins separate
## pieces, so a tank half a kilometre off, ten points wide, was still a hundred thousand triangles, and several times over for the shadows.
## Here whatever lies in one cell of a grid becomes one point: cells of 3, 8, 20 and 50 cm. The engine takes such a shape when a
## cell is well under a point of the picture (SPARE, Viewport.mesh_lod_threshold).
## data/far.bin is written by make(): tools/godot/far.gd; what else the models in the packs need lies beside them, a far.bin too.

const CELLS := [0.03, 0.08, 0.2, 0.5]
const SPARE := 2.5                  ## a cell has to be so many times smaller than a point: at exactly one, wheels and tracks fray
const FILE := "res://data/far.bin"

static var _all: Dictionary = {}
static var _done := {}
static var off := false             ## for the tool that makes them, and to compare


static func key(m: ArrayMesh, s: int) -> String: return "%d_%d" % [m.surface_get_array_len(s), m.surface_get_array_index_len(s)]


## Gives a mesh its far shapes, once.
static func give(mesh: Mesh) -> void:
	var m := mesh as ArrayMesh
	if m == null or off or _done.has(m.get_instance_id()) or DisplayServer.get_name() == "headless": return
	_done[m.get_instance_id()] = true
	if _all.is_empty():
		_all = read(FILE)
		_all.merge(read(Packs.beside("far.bin")))
		_all[""] = []
	var shade := m.shadow_mesh
	if shade: give(shade)
	var list: Array = m.get("_surfaces")
	var any := false
	for s in list.size():
		var more: Array = _all.get(key(m, s), [])
		if more.is_empty(): continue
		var d: Dictionary = list[s]
		# the engine's own and these in one ladder: each step farther and simpler than the last
		var steps := []
		var had: Array = d.get("lods", [])
		for i in range(0, had.size(), 2): steps.append([had[i], had[i + 1]])
		for q: Array in more: steps.append([q[0] * SPARE, q[1]])
		steps.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		var lods := []
		var least := 1 << 40
		for q: Array in steps:
			var big := (q[1] as PackedByteArray).size()
			if big >= least: continue
			least = big
			lods.append_array(q)
		d.lods = lods
		any = true
	if not any: return
	m.set("_surfaces", list)
	m.shadow_mesh = shade


static func read(f: String) -> Dictionary:
	if f == "" or not FileAccess.file_exists(f): return {}
	var d: Variant = bytes_to_var(FileAccess.get_file_as_bytes(f).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP))
	return d if d is Dictionary else {}


static func give_all(top: Node) -> void:
	for n: Node in top.find_children("*", "MeshInstance3D", true, false): give((n as MeshInstance3D).mesh)
	for n: Node in top.find_children("*", "MultiMeshInstance3D", true, false): if (n as MultiMeshInstance3D).multimesh: give((n as MultiMeshInstance3D).multimesh.mesh)


## The far shapes of one surface: [cell, its indices as the engine keeps them], ...
static func make(m: ArrayMesh, s: int) -> Array:
	var a := m.surface_get_arrays(s)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var n := PackedVector3Array()
	if a[Mesh.ARRAY_NORMAL] != null: n = a[Mesh.ARRAY_NORMAL]
	var wide := 2 if v.size() <= 65536 else 4
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	# from the simplest shape of the engine's own that is still true enough for the cell
	var d: Dictionary = (m.get("_surfaces") as Array)[s]
	var had: Array = d.get("lods", [])
	var last := idx.size()
	var out := []
	var at := 0
	for cell: float in CELLS:
		while at < had.size() and had[at] < cell * 0.4:
			var b: PackedByteArray = had[at + 1]
			idx = PackedInt32Array()
			idx.resize(b.size() / wide)
			for k in idx.size(): idx[k] = b.decode_u16(k * 2) if wide == 2 else b.decode_u32(k * 4)
			at += 2
		var first := {}
		var to := {}
		var seen := {}
		var got := PackedInt32Array()
		for t in range(0, idx.size(), 3):
			var q := [0, 0, 0]
			var c := [Vector3i.ZERO, Vector3i.ZERO, Vector3i.ZERO]
			var face := (v[idx[t + 2]] - v[idx[t]]).cross(v[idx[t + 1]] - v[idx[t]])
			var side := face.abs().max_axis_index() * 2 + (1 if face[face.abs().max_axis_index()] > 0.0 else 0)
			for k in 3:
				var i := idx[t + k]
				c[k] = Vector3i((v[i] / cell).round())
				var w := Vector4i(c[k].x, c[k].y, c[k].z, side)
				if not to.has(w): to[w] = i
				q[k] = to[w]
			if c[0] == c[1] or c[1] == c[2] or c[0] == c[2]: continue
			var name_ := [c[0], c[1], c[2]]
			name_.sort()
			name_.append(side)
			if seen.has(name_): continue
			seen[name_] = true
			got.append_array(q)
		if got.is_empty(): got = idx.slice(0, 3)
		if got.size() > last * 0.75: continue
		last = got.size()
		var bytes := PackedByteArray()
		bytes.resize(got.size() * wide)
		for k in got.size():
			if wide == 2: bytes.encode_u16(k * 2, got[k])
			else: bytes.encode_u32(k * 4, got[k])
		out.append([cell, bytes])
	return out
