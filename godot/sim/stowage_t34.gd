class_name StowageT34 extends Stowage
## Where the 60 rounds of a T-34-85 lie (manual of 1948, p. 48 to 52, and tools/t34/spec/inside.md):
## sixteen in the bustle and four on the right wall go round with the turret and are the ones
## at hand; five stand upright in the hull, thirty-five lie in the six boxes that are the floor
## the men stand on. A round's place is its base, in the hull's own frame with the gun ahead:
## x to the left, y up, z ahead.

const AXIS := Vector3(0, 0, 0.5)              ## the turret turns about this
## bustle: rows from the lowest, columns from the opening back; bases to the loader, noses to the left
const BUSTLE_X := -0.452
const BUSTLE_Y := [1.8785, 2.0030, 2.1275, 2.2520]
const BUSTLE_Z := [-0.4300, -0.5535, -0.6770, -0.8005]
## on the right wall, one over the other: base, and how far the nose looks out along the wall
const WALL := [[-0.7271, 1.862, -0.1676], [-0.7141, 1.988, -0.1676], [-0.6624, 2.112, -0.1772], [-0.6170, 2.232, -0.1772]]
const WALL_Z := -0.385
## upright in the hull: before the engine wall on both sides and beside the machine gunner
const STAND := {
	"bow": [Vector3(-0.795, 0.49, 1.340), Vector3(-0.795, 0.49, 1.470)],
	"back_r": [Vector3(-0.662, 0.49, -0.090), Vector3(-0.662, 0.49, -0.212)],
	"back_l": [Vector3(0.655, 0.49, -0.120)],
}
## the boxes of the floor, from the front: from and to across the tank, from and to along it
const BOX := {
	"f1": [-0.388, 0.690, 0.822, 1.092], "f2": [-0.388, 0.690, 0.560, 0.803], "f3": [-0.388, 0.690, 0.262, 0.508],
	"f4": [-0.388, 0.690, -0.004, 0.246], "f5": [-0.590, 0.490, -0.290, -0.028], "side": [-0.725, -0.398, 0.010, 1.092],
}
const BOX_X := {"f1": 0.675, "f2": 0.675, "f3": 0.675, "f4": 0.675, "f5": 0.480}
const LAYER := 0.114
const LOWEST := 0.558
const SIDE_LOW := [Vector3(-0.667, 0.560, 0.045), Vector3(-0.562, 0.560, 0.045), Vector3(-0.457, 0.560, 0.045)]
const SIDE_HIGH := [Vector3(-0.614, 0.675, 0.045), Vector3(-0.510, 0.675, 0.045)]
const FLOOR_Y := 0.500                        ## inner bottom of a box
const RIM := 0.812                            ## its upper edge
const TOP := 0.824                            ## the rubber mat on its lid, on which they stand
## A lid turns about its rear edge, the side box's about the edge towards the middle, until it
## meets something: over the second stands the flange of the rotating contact. Under that same
## flange the third cannot turn at all: it is lifted off by its loops and laid on the fourth.
const OPEN := {"f1": 92.0, "f2": 66.0, "f4": 92.0, "f5": 92.0, "side": 94.0}
const HINGE_Y := 0.800
const SWING := 1.3                            ## s for the mat and the lid (by feel)
const TITLES := {
	"wall": "укладка на правой стенке", "bustle": "укладка в нише башни", "bow": "стоячие у пулемётчика", "back_r": "стоячие у перегородки справа", "back_l": "стоячий у перегородки слева",
	"f1": "первый ящик пола", "f2": "второй ящик пола", "f3": "третий ящик пола", "f4": "четвёртый ящик пола", "f5": "пятый ящик пола", "side": "ящик у правого борта",
}
## What lies where is not written down anywhere: solid shot at hand, the boxes full of high explosive.
const LAY := {"bustle": "AP", "wall": "HE", "bow": "APHE", "back_r": "HE", "back_l": "APHE", "f1": "HE", "f2": "HE", "f3": "HE", "f4": "HE", "f5": "HE", "side": "APHE"}


const HOLDS := {"ammoFloor": ["f1", "f2", "f3", "f4", "f5"], "ammoBox": ["side"], "ammoBow": ["bow"], "ammoWallL": ["back_r"], "ammoWallR": ["back_l"], "ammoTurret": ["bustle"], "ammoSide": ["wall"]}


func _build(ammo: Dictionary, in_gun: String) -> void:
	for b: String in TITLES:
		var o := Bin.new()
		o.key = b
		o.lid = BOX.has(b)
		o.k = 0.0 if o.lid else 1.0
		o.want = o.k
		bins[b] = o
	for row in 4: for col in 4:
		_put("bustle", row, col, Vector3(BUSTLE_X, BUSTLE_Y[row] + (0.004 if row == 3 else 0.0), BUSTLE_Z[col]), Vector3.RIGHT, true)
	for row in 4:
		var w: Array = WALL[row]
		_put("wall", row, 0, Vector3(w[0], w[1], WALL_Z), Vector3(w[2], 0, sqrt(1.0 - w[2] * w[2])), true)
	for b: String in STAND: for col: int in STAND[b].size(): _put(b, 0, col, STAND[b][col], Vector3.UP, false)
	for b: String in BOX_X:
		var mid: float = (BOX[b][2] + BOX[b][3]) * 0.5
		for row in 3: for col in 2: _put(b, row, col, Vector3(BOX_X[b], LOWEST + LAYER * row, mid + (0.059 if col == 0 else -0.059)), Vector3.LEFT, false)
	for col in 3: _put("side", 0, col, SIDE_LOW[col], Vector3.BACK, false)
	for col in 2: _put("side", 1, col, SIDE_HIGH[col], Vector3.BACK, false)
	# as many of each as the tank carries; the place of the one in the gun is the emptied one
	var left := ammo.duplicate()
	if in_gun != "": left[in_gun] = int(left.get(in_gun, 0)) - 1
	var gone: Cell = null
	for c: Cell in cells: if gone == null and in_gun != "" and LAY[c.bin] == in_gun and c.col == 0 and (c.bin != "bustle" or c.row == 3): gone = c
	for c: Cell in cells:
		var k: String = LAY[c.bin]
		if c == gone or int(left.get(k, 0)) <= 0: continue
		c.kind = k
		left[k] -= 1
	for k: String in left:
		for c: Cell in cells:
			if int(left[k]) <= 0: break
			if c.kind == "":
				c.kind = k
				left[k] -= 1


func _put(b: String, row: int, col: int, at: Vector3, nose: Vector3, turns: bool) -> void:
	var c := Cell.new()
	c.bin = b
	c.row = row
	c.col = col
	c.turns = turns
	var up := Vector3.UP if absf(nose.y) < 0.9 else Vector3.BACK
	c.at = Transform3D(Basis.looking_at(nose, up, true) * Basis(Vector3.BACK, (col * 5 + row * 3) * 0.37), at)
	cells.append(c)


## Where that place is with the turret turned so far.
static func now(c: Cell, turret_yaw: float) -> Transform3D:
	return turned(turret_yaw) * c.at if c.turns else c.at


static func turned(turret_yaw: float) -> Transform3D:
	var q := Basis(Vector3.UP, turret_yaw)
	return Transform3D(q, AXIS - q * AXIS)


## In the bustle one lies behind the other and comes out forwards; in the boxes one lies on
## the other and comes out upwards. The rest hang and stand each for itself.
func loose(c: Cell) -> bool:
	for o: Cell in cells:
		if o.bin != c.bin or o.kind == "" or o == c: continue
		if c.bin == "bustle":
			if o.row == c.row and o.col < c.col: return false
		elif c.bin == "side":
			if o.row > c.row and absf(o.at.origin.x - c.at.origin.x) < 0.08: return false
		elif BOX.has(c.bin) and o.col == c.col and o.row > c.row: return false
	return true


func titles() -> Dictionary:
	return TITLES


func behind() -> Dictionary:
	return HOLDS


func fits(_b: String, _kind: String) -> bool:
	return true


func at_hand(kind: String) -> bool:
	for c: Cell in cells: if c.turns and c.kind == kind: return true
	return false


## Only in the boxes of the floor do they lie on each other; the upper two of the side box in
## the hollows between the lower three.
func beneath(c: Cell) -> Array[Cell]:
	var out: Array[Cell] = []
	if c.row == 0 or not BOX.has(c.bin): return out
	for o: Cell in cells:
		if o.bin != c.bin or o.row != c.row - 1: continue
		if absf(o.at.origin.x - c.at.origin.x) < 0.08 if c.bin == "side" else o.col == c.col: out.append(o)
	return out


## The deepest empty place that can be reached: every round fits everywhere.
func room(b: String, _kind: String) -> Cell:
	var best: Cell = null
	for c: Cell in cells:
		if c.bin != b or c.kind != "" or not loose(c): continue
		if best == null or (c.col > best.col if b == "bustle" else c.row < best.row): best = c
	return best


## He stands on the lids, so only one box is open at a time: the others shut first.
func open(b: String, on: bool) -> void:
	var o: Bin = bins[b]
	if not o.lid: return
	o.want = 1.0 if on else 0.0
	if on: for q: String in BOX: if q != b: (bins[q] as Bin).want = 0.0


func step(dt: float) -> void:
	for b: String in BOX:
		var o: Bin = bins[b]
		if o.k == o.want: continue
		if o.want > o.k and _another(b): continue
		o.k = move_toward(o.k, o.want, dt / SWING)


func _another(b: String) -> bool:
	for q: String in BOX: if q != b and (bins[q] as Bin).k > 0.35: return true
	return false


## Where the lid of a box, or the mat on it, stands now: moves the model's own rest place.
## He throws the mat back first and the lid follows it; at the end it leans on the lid.
static func flap(b: String, k: float, mat: bool) -> Transform3D:
	if b == "f3":
		var up := 0.075 * smoothstep(0.0, 0.35, k) - 0.039 * smoothstep(0.85, 1.0, k)
		return Transform3D(Basis.IDENTITY, Vector3(0, up, (float(BOX.f4[2]) - float(BOX.f3[2])) * smoothstep(0.30, 0.90, k)))
	var f := smoothstep(0.0, 0.60, k) if mat else smoothstep(0.30, 1.0, k)
	var turn := Basis(Vector3.BACK if b == "side" else Vector3.RIGHT, -deg_to_rad(OPEN[b]) * f)
	var at := Vector3(float(BOX.side[1]) + 0.0045, HINGE_Y, 0) if b == "side" else Vector3(0, HINGE_Y, float(BOX[b][2]) - 0.0045)
	return Transform3D(turn, at - turn * at)
