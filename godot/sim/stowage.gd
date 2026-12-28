class_name Stowage extends RefCounted
## Where all 92 rounds of Tiger 131 lie: four racks of sixteen over the tracks, four boxes of
## four beside the floor, six under it and six beside the driver (British survey of the tank). Places are in the hull's
## own frame as the model has it: x to the left, y up, z ahead; a round's place is its base.

const PITCH := 0.122                          ## between the columns of a rack
const COLUMN := 1.057                         ## the column nearest the opening
## side, place of the base, which way the noses look, lowest row, row height
const RACKS := {
	"lf": [1.0, 0.430, 1.0, 1.375, 0.1175], "lr": [1.0, -0.690, 1.0, 1.352, 0.1255],
	"rf": [-1.0, 0.430, 1.0, 1.375, 0.1175], "rr": [-1.0, 0.290, -1.0, 1.352, 0.1255],
}
const BOXES := {"bf": [-0.822, 0.415, 1.0, 0.856], "br": [-0.822, 0.235, -1.0, 0.816]}
## shut and out of the loader's reach: the boxes on the gunner's side and the one by the driver
const FAR := {"gf": [0.822, 0.415, 0.856, 4], "gr": [0.822, 0.235, 0.816, 4], "k": [0.35, 1.45, 0.80, 6]}
const FLOOR := [[-0.400, 0.030, 1.0], [-0.5325, 0.728, -1.0], [-0.6445, 0.728, -1.0]]
## the covers: place of the hinge in height, height of a leaf, from and to along the tank
const COVER := {"rf": [1.3189, 0.11728, 0.423, 1.220], "rr": [1.2571, 0.13272, -0.500, 0.297]}
const LID := {"bf": [1.2330, 0.390, 1.323], "br": [1.1930, -0.658, 0.300]}
const COVER_X := -0.9785
const LID_X := Vector2(-0.8990, -0.7390)      ## hinge at the wall, edge towards the men
const NAMES := {"rf": "правая передняя укладка", "rr": "правая задняя укладка", "lf": "левая передняя укладка", "lr": "левая задняя укладка", "bf": "передний ящик", "br": "задний ящик", "floor": "короб под полом", "gf": "левый передний ящик", "gr": "левый задний ящик", "k": "короб у мехвода"}
## what lies in which row, from the lowest; the rest of the 92 places are empty
const PLAN := {
	"rf": ["HE", "HE", "APCR", "AP"], "rr": ["HE", "HE", "APCR", "AP"], "lf": ["HE", "HE", "HE", "AP"], "lr": ["HE", "HE", "HE", "AP"],
	"bf": ["AP", "AP", "AP", "AP"], "br": ["AP", "AP", "AP", "AP"], "floor": ["AP", "AP"],
	"gf": ["AP", "AP", "AP", "AP"], "gr": ["AP", "AP", "AP", "AP"], "k": ["AP", "AP", "AP", "AP", "AP", "AP"],
}

class Cell:
	var bin: String
	var row: int
	var col: int
	var kind := ""
	var at: Transform3D

class Bin:
	var key: String
	var k := 0.0            ## how far its cover is open
	var want := 0.0
	var lid := false        ## it has one that moves

var cells: Array[Cell] = []
var bins := {}
var version := 0            ## counts up whenever a round is taken or put back


func _init(ammo: Dictionary, in_gun: String) -> void:
	for b: String in NAMES:
		var o := Bin.new()
		o.key = b
		o.lid = COVER.has(b) or LID.has(b)
		if not o.lid: o.k = 1.0
		o.want = o.k
		bins[b] = o
	for b: String in RACKS:
		var r: Array = RACKS[b]
		for row in 4: for col in 4:
			_add(b, row, col, Vector3(r[0] * (COLUMN + PITCH * col), r[3] + r[4] * row, r[1] + ((col * 13 + row * 7) % 9 - 4) * 0.0012), r[2])
	for b: String in BOXES:
		var r: Array = BOXES[b]
		for row in 4: _add(b, row, 0, Vector3(r[0], r[3] + 0.1045 * row, r[1]), r[2])
	for col in 3: for row in 2:
		_add("floor", row, col, Vector3(FLOOR[col][0], 0.7805 + 0.1125 * row, FLOOR[col][1]), FLOOR[col][2])
	for b: String in FAR:
		var r: Array = FAR[b]
		for row: int in r[3]: _add(b, row, 0, Vector3(r[0], r[2] + 0.1045 * row, r[1]), 1.0)
	# as many of each as the tank carries, by the plan first and then wherever there is room
	var left := ammo.duplicate()
	if in_gun != "": left[in_gun] = int(left.get(in_gun, 0)) - 1
	for c: Cell in cells:
		var k: String = PLAN[c.bin][c.row]
		if k != "" and int(left.get(k, 0)) > 0 and not (in_gun == k and c.bin == "rf" and c.row == 3 and c.col == 0):
			c.kind = k
			left[k] -= 1
	for k: String in left:
		for c: Cell in cells:
			if int(left[k]) <= 0: break
			if c.kind == "" and (RACKS.has(c.bin) or k != "HE") and (c.bin != "rf" or c.row != 3 or c.col != 0):
				c.kind = k
				left[k] -= 1


func _add(b: String, row: int, col: int, at: Vector3, nose: float) -> void:
	var c := Cell.new()
	c.bin = b
	c.row = row
	c.col = col
	var turn := Basis(Vector3.UP, PI) if nose < 0.0 else Basis.IDENTITY
	c.at = Transform3D(turn * Basis(Vector3.BACK, (col * 5 + row * 3) * 0.37), at)
	cells.append(c)


## A round comes out only when none lies before it.
func loose(c: Cell) -> bool:
	for o: Cell in cells:
		if o.bin != c.bin or o.kind == "": continue
		if RACKS.has(c.bin) and o.row == c.row and o.col < c.col: return false
		if not RACKS.has(c.bin) and o.col == c.col and o.row > c.row: return false
	return true


## An empty place that can be reached: the deepest one in its row, with nothing before it.
func room(b: String, kind: String) -> Cell:
	if not RACKS.has(b) and kind == "HE": return null       # 932 mm: the box is too short for it
	var best: Cell = null
	for c: Cell in cells:
		if c.bin != b or c.kind != "" or not loose(c): continue
		if best == null or (c.col > best.col if RACKS.has(b) else c.row < best.row): best = c
	return best


## The nearest round of that kind to a place in the hull; what lies on the far side of the
## gun, or under the floor, only when there is no other.
func nearest(kind: String, to: Vector3) -> Cell:
	var best: Cell = null
	var far := INF
	for c: Cell in cells:
		if c.kind != kind or not loose(c): continue
		var d := (c.at * Vector3(0, 0, 0.3)).distance_to(to) + (1.0 if c.bin == "floor" else 3.0 if FAR.has(c.bin) else 0.0)
		if d < far:
			far = d
			best = c
	return best


func count(b: String) -> int:
	var n := 0
	for c: Cell in cells: if c.bin == b and c.kind != "": n += 1
	return n


func total(kind: String) -> int:
	var n := 0
	for c: Cell in cells: if c.kind == kind: n += 1
	return n


## Over a box there is room for one thing: its own lid, or the folded cover of the rack above.
func open(b: String, on: bool) -> void:
	var o: Bin = bins[b]
	if not o.lid: return
	o.want = 1.0 if on else 0.0
	if not on: return
	var other: String = {"rf": "bf", "bf": "rf", "rr": "br", "br": "rr"}[b]
	(bins[other] as Bin).want = 0.0


func step(dt: float) -> void:
	for b: String in bins:
		var o: Bin = bins[b]
		if o.k == o.want: continue
		# the lid of a box waits until the folded cover over it is out of its way, and the other way round
		if o.want > o.k:
			var other: String = {"rf": "bf", "bf": "rf", "rr": "br", "br": "rr"}[b]
			if (bins[other] as Bin).k > 0.35: continue
		o.k = move_toward(o.k, o.want, dt / 0.8)


## Where the four leaves of a cover, or a lid, stand now: moves the model's own rest place.
static func leaf(b: String, i: int, k: float) -> Transform3D:
	var f := smoothstep(0.0, 1.0, k)
	if LID.has(b):
		var p := Vector3(LID_X.x, LID[b][0], 0)
		var turn := Basis(Vector3.BACK, deg_to_rad(82.0) * f)
		return Transform3D(turn, p - turn * p)
	var c: Array = COVER[b]
	var a := f * PI * 0.5
	# the leaves fold like a bellows: every hinge goes straight down or straight inwards
	var at := Vector3(COVER_X, c[0], 0)
	for j in i: at += Vector3(sin(a) * (1.0 if j % 2 == 0 else -1.0), cos(a), 0) * float(c[1])
	at.y += 0.0085 * i * f
	var rest := Vector3(COVER_X, float(c[0]) + float(c[1]) * i, 0)
	var turn := Basis(Vector3.BACK, -a if i % 2 == 0 else a)
	return Transform3D(turn, at - turn * rest)
