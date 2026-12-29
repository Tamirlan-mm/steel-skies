class_name Stowage extends RefCounted
## Where all 92 rounds of Tiger 131 lie: four racks of sixteen over the tracks, four boxes of
## four beside the floor, six under it and six beside the driver (British survey of the tank).
## Those under the floor come up only through the hatch in the turret floor, when it stands
## over them; those beside the driver he hands back himself when the tank stands (tiger1.info, surveys of 250122). Places are in the hull's
## own frame as the model has it: x to the left, y up, z ahead; a round's place is its base.

const PITCH := 0.122                          ## between the columns of a rack
const COLUMN := 1.057                         ## the column nearest the opening
## side, place of the base, which way the noses look, lowest row, row height
const RACKS := {
	"lf": [1.0, 0.430, 1.0, 1.375, 0.1175], "lr": [1.0, -0.690, 1.0, 1.352, 0.1255],
	"rf": [-1.0, 0.430, 1.0, 1.375, 0.1175], "rr": [-1.0, 0.290, -1.0, 1.352, 0.1255],
}
const BOXES := {"bf": [-0.822, 0.415, 1.0, 0.856], "br": [-0.822, 0.235, -1.0, 0.816], "gf": [0.822, 0.415, 1.0, 0.856], "gr": [0.822, 0.235, -1.0, 0.816]}
const FLOOR := [[-0.400, 0.030, 1.0], [-0.5325, 0.728, -1.0], [-0.6445, 0.728, -1.0]]
const DRIVER := [1.296, 1.420]                ## two across and three high, open towards the driver
## the covers: place of the hinge in height, height of a leaf, from and to along the tank
const COVER := {"rf": [1.3189, 0.11728, 0.423, 1.220], "rr": [1.2571, 0.13272, -0.500, 0.297], "lf": [1.3120, 0.1185, 0.423, 1.220], "lr": [1.2574, 0.1321, -0.697, 0.100]}
const LID := {"bf": [1.2330, 0.390, 1.323], "br": [1.1930, -0.658, 0.300], "gf": [1.2330, 0.390, 1.323], "gr": [1.1930, -0.678, 0.300]}
const COVER_X := 0.9785
const LID_X := Vector2(0.8990, 0.7390)        ## hinge at the wall, edge towards the men
## over a box there is room for one thing: its own lid, or the folded cover of the rack above
const PAIR := {"rf": "bf", "bf": "rf", "rr": "br", "br": "rr", "lf": "gf", "gf": "lf", "lr": "gr", "gr": "lr"}
## the hatch in the turret floor, on the loader's side: its hinge line, and how far out it reaches
const HATCH := Vector2(-0.233, 0.692)
const HATCH_Y := 1.0495
const MIDDLE := Vector3(0, 0, 0.282)          ## the turret turns about this
const NAMES := {"rf": "правая передняя укладка", "rr": "правая задняя укладка", "lf": "левая передняя укладка", "lr": "левая задняя укладка", "bf": "передний ящик", "br": "задний ящик", "floor": "короб под полом", "gf": "левый передний ящик", "gr": "левый задний ящик", "k": "короб у мехвода"}
const SIDE := {"r": -1.0, "b": -1.0, "l": 1.0, "g": 1.0}      ## by the first letter of a bin
## which bins stand behind which of the places a round can go through (data/real.json, `inside`)
const BEHIND := {"ammoHullL": ["rf", "rr"], "ammoHullR": ["lf", "lr"], "ammoBinL": ["bf", "br"], "ammoBinR": ["gf", "gr"], "ammoFloor": ["floor"], "ammoDriver": ["k"]}
## what lies in which row, from the lowest; the rest of the 92 places are empty
const PLAN := {
	"rf": ["HE", "HE", "APCR", "AP"], "rr": ["HE", "HE", "APCR", "AP"], "lf": ["HE", "HE", "HE", "AP"], "lr": ["HE", "HE", "HE", "AP"],
	"bf": ["AP", "AP", "AP", "AP"], "br": ["AP", "AP", "AP", "AP"], "floor": ["AP", "AP"],
	"gf": ["AP", "AP", "AP", "AP"], "gr": ["AP", "AP", "AP", "AP"], "k": ["AP", "AP", "AP", "AP", "AP", "AP"],
}

const KINDS := ["AP", "HE", "APCR", "APHE"]

class Cell:
	var bin: String
	var row: int
	var col: int
	var kind := ""
	var at: Transform3D
	var turns := false      ## its place goes round with the turret

class Bin:
	var key: String
	var k := 0.0            ## how far its cover is open
	var want := 0.0
	var lid := false        ## it has one that moves

var cells: Array[Cell] = []
var bins := {}
var version := 0            ## counts up whenever a round is taken or put back


func _init(ammo: Dictionary, in_gun: String) -> void:
	_build(ammo, in_gun)


func _build(ammo: Dictionary, in_gun: String) -> void:
	for b: String in NAMES:
		var o := Bin.new()
		o.key = b
		o.lid = b != "k"
		if b in ["k", "lf", "lr"]: o.k = 1.0          # the left covers stand open, as in the museum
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
	for col in 2: for row in 3: _add("k", row, col, Vector3(DRIVER[col], 1.433 + 0.109 * row, 1.580 - 0.0075 * (row - 1) - 0.004 * col), 1.0)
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


## Those that lie one behind the other from the opening; in the rest they lie one on the other.
static func across(b: String) -> bool:
	return RACKS.has(b) or b == "k"


## A round comes out only when none lies before it.
func loose(c: Cell) -> bool:
	for o: Cell in cells:
		if o.bin != c.bin or o.kind == "": continue
		if across(c.bin) and o.row == c.row and o.col < c.col: return false
		if not across(c.bin) and o.col == c.col and o.row > c.row: return false
	return true


func titles() -> Dictionary:
	return NAMES


func behind() -> Dictionary:
	return BEHIND


## 932 mm of high explosive: only the racks over the tracks are long enough for it.
func fits(b: String, kind: String) -> bool:
	return kind != "HE" or RACKS.has(b)


## Whether a round of that kind lies where the turret takes it along.
func at_hand(_kind: String) -> bool:
	return true


## What a round lies on: nothing, where each has a holder of its own.
func beneath(c: Cell) -> Array[Cell]:
	var out: Array[Cell] = []
	if not across(c.bin): for o: Cell in cells: if o.bin == c.bin and o.col == c.col and o.row == c.row - 1: out.append(o)
	return out


## Nothing hangs in the air: what has lost the round under it sinks into its place.
func sink(b: String) -> void:
	for turn in 12:
		var still := true
		for c: Cell in cells:
			if c.bin != b or c.kind == "": continue
			for o: Cell in beneath(c):
				if o.kind != "": continue
				o.kind = c.kind
				c.kind = ""
				still = false
				break
		if still: break
	version += 1


## What lies where, a list for each bin in the order of its places, and the way back.
func laid() -> Dictionary:
	var out := {}
	for c: Cell in cells:
		if not out.has(c.bin): out[c.bin] = []
		out[c.bin].append(c.kind)
	return out


func lay(plan: Dictionary) -> void:
	var n := {}
	for c: Cell in cells:
		var i: int = n.get(c.bin, 0)
		n[c.bin] = i + 1
		var list: Variant = plan.get(c.bin)
		var k := str(list[i]) if list is Array and i < (list as Array).size() else ""
		c.kind = k if k in KINDS and fits(c.bin, k) else ""
	for b: String in bins: sink(b)


## How much of what stands behind that place is still full: 0 when there is nothing to hit.
func share(key: String) -> float:
	var n := 0
	var full := 0
	for c: Cell in cells: if c.bin in behind().get(key, []):
		n += 1
		if c.kind != "": full += 1
	return float(full) / n if n > 0 else 1.0


## An empty place that can be reached: the deepest one in its row, with nothing before it.
func room(b: String, kind: String) -> Cell:
	if not fits(b, kind): return null
	var best: Cell = null
	for c: Cell in cells:
		if c.bin != b or c.kind != "" or not loose(c): continue
		if best == null or (c.col > best.col if across(b) else c.row < best.row): best = c
	return best


## Where a man would take hold of it.
static func grip(c: Cell) -> Vector3:
	return c.at * Vector3(0, 0, 0.42)


## The round of that kind that costs him least; `cost` gives the seconds for each.
func nearest(kind: String, cost: Callable) -> Cell:
	var best: Cell = null
	var far := INF
	for c: Cell in cells:
		if c.kind != kind or not loose(c): continue
		var d: float = cost.call(c)
		if d < far:
			far = d
			best = c
	return best


## Whether the hatch in the turret floor stands over that place now. The British got at
## them only with the turret "exactly at twelve": half an hour of the clock either way here.
static func under(p: Vector3, turret_yaw: float) -> bool:
	if absf(wrapf(turret_yaw, -PI, PI)) > deg_to_rad(15.0): return false
	var q := Basis(Vector3.UP, -turret_yaw) * (p - MIDDLE)
	return q.x < HATCH.x - 0.05 and Vector2(q.x, q.z).length() < HATCH.y - 0.03


func count(b: String) -> int:
	var n := 0
	for c: Cell in cells: if c.bin == b and c.kind != "": n += 1
	return n


func total(kind: String) -> int:
	var n := 0
	for c: Cell in cells: if c.kind == kind: n += 1
	return n


func open(b: String, on: bool) -> void:
	var o: Bin = bins[b]
	if not o.lid: return
	o.want = 1.0 if on else 0.0
	if on and PAIR.has(b): (bins[PAIR[b]] as Bin).want = 0.0


func step(dt: float) -> void:
	for b: String in bins:
		var o: Bin = bins[b]
		if o.k == o.want: continue
		# the lid of a box waits until the folded cover over it is out of its way, and the other way round
		if o.want > o.k and PAIR.has(b) and (bins[PAIR[b]] as Bin).k > 0.35: continue
		o.k = move_toward(o.k, o.want, dt / 0.8)


## Where the four leaves of a cover, or a lid, or the hatch in the floor (in the turret's own
## frame), stand now: moves the model's own rest place.
static func leaf(b: String, i: int, k: float) -> Transform3D:
	var f := smoothstep(0.0, 1.0, k)
	if b == "floor": return _about(Vector3(HATCH.x, HATCH_Y, 0), Basis(Vector3.BACK, deg_to_rad(-96.0) * f))
	var side: float = SIDE[b[0]]
	if LID.has(b): return _about(Vector3(LID_X.x * side, LID[b][0], 0), Basis(Vector3.BACK, deg_to_rad(-82.0) * f * side))
	if side > 0.0: return _stacked(b, i, f) * _stacked(b, i, 1.0).affine_inverse()
	var c: Array = COVER[b]
	var a := f * PI * 0.5
	# the leaves fold like a bellows: every hinge goes straight down or straight inwards
	var at := Vector3(-COVER_X, c[0], 0)
	for j in i: at += Vector3(sin(a) * (1.0 if j % 2 == 0 else -1.0), cos(a), 0) * float(c[1])
	at.y += 0.0085 * i * f
	var rest := Vector3(-COVER_X, float(c[0]) + float(c[1]) * i, 0)
	var turn := Basis(Vector3.BACK, -a if i % 2 == 0 else a)
	return Transform3D(turn, at - turn * rest)


static func _about(p: Vector3, turn: Basis) -> Transform3D:
	return Transform3D(turn, p - turn * p)


## The left covers rest folded in the model, so they are led back from there. A leaf is laid
## from its hinge upwards; those of the front rack are a little shorter when they stand.
static func _stacked(b: String, i: int, f: float) -> Transform3D:
	const LONG := 0.132
	var h := lerpf(COVER[b][1], LONG, f)
	var at := Vector3(0.977, COVER[b][0], 0)
	for j in i: at += Vector3(-sin(_tilt(j, f)), cos(_tilt(j, f)), 0) * h + Vector3(0, 0.0095 * f, 0)
	return Transform3D(Basis(Vector3.BACK, _tilt(i, f)) * Basis.from_scale(Vector3(1, h / LONG, 1)), at)


static func _tilt(i: int, f: float) -> float:
	return deg_to_rad(92.6 if i % 2 == 0 else -87.4) * f
