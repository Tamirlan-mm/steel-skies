class_name LoaderT34 extends Loader
## The same work in a T-34-85. He has no floor that turns with him: he stands on the lids of
## the ammunition boxes and walks round with the gun, so which of them he gets at depends on
## where the turret looks. Nobody hands him anything.

const PIVOT := Vector3(-0.04, 2.07, 1.46)     ## the trunnions, hull frame with the gun ahead
const REAR := 0.43                            ## z of the breech's rear face
const SITS := 0.375                           ## the base of a chambered round lies that far inside
const LONG := {"AP": 0.899, "HE": 0.985, "APHE": 0.899}
const HERE := Vector3(-0.47, 0, 0.48)         ## where he stands with the gun ahead
const STEP := 0.75                            ## m from there to a box he can still open (by feel)
const LEAN := 0.35                            ## m he can lean round a lid that stands up between him and its box
const ARM := 1.05                             ## and to a round that stands upright
const CLEAR := 0.9                            ## s until the empty case is out of the catcher and of his way
## s more than from a good place (by feel; the time of a man who does it himself, without a
## person, comes from the trials: Tank._load_seconds)
const BACK := 0.25                            ## a column of the bustle
const CLAMP := 0.3
const UPRIGHT := 0.8
const BOXED := 0.5
const UNDER_IT := 0.4                         ## a layer of a box
const FLANGE := 0.8                           ## past the rotating contact, over the third box


func _stow() -> Stowage:
	return StowageT34.new(tank.ammo, chamber)


func where(c: Stowage.Cell) -> Transform3D:
	return StowageT34.now(c, tank.turret_yaw)


## From the model's own frame of the gun, level and ahead, to the hull's as it stands now.
func gun() -> Transform3D:
	var q := Basis(Vector3.RIGHT, -tank.gun_pitch)
	return StowageT34.turned(tank.turret_yaw) * Transform3D(q, PIVOT - q * PIVOT)


func mouth(back := 0.0) -> Vector3:
	return gun() * Vector3(PIVOT.x, PIVOT.y, REAR - back)


## Nobody has a free hand for him.
func ask() -> bool:
	return false


func deep(c: Stowage.Cell) -> float:
	match c.bin:
		"bustle": return BACK * c.col
		"wall": return CLAMP
		"bow", "back_r", "back_l": return UPRIGHT
	return BOXED + UNDER_IT * ((1 if c.bin == "side" else 2) - c.row) + (FLANGE if c.bin == "f3" and c.col == 0 else 0.0)


## The tank has counted it into the time already.
func extra(_c: Stowage.Cell) -> float:
	return 0.0


## Can he get at it from where the gun leaves him to stand?
func near(c: Stowage.Cell) -> bool:
	if c.turns: return true
	if StowageT34.BOX.has(c.bin): return near_box(c.bin)
	var me := StowageT34.turned(tank.turret_yaw) * HERE
	return Vector2(c.at.origin.x - me.x, c.at.origin.z - me.z).length() < ARM


func near_box(b: String) -> bool:
	var me := StowageT34.turned(tank.turret_yaw) * HERE
	var q: Array = StowageT34.BOX[b]
	if me.x - LEAN > q[1] if b == "side" else me.z + LEAN < q[2]: return false
	return Vector2(me.x - clampf(me.x, q[0], q[1]), me.z - clampf(me.z, q[2], q[3])).length() < STEP


## The turret's own twenty first, then what stands, then the floor.
func _cost(c: Stowage.Cell) -> float:
	var s := deep(c) + where(c).origin.distance_to(mouth(0.5)) * 0.3
	if c.turns: return s
	if StowageT34.BOX.has(c.bin): s += 5.0 if racks.bins[c.bin].want < 0.5 else 3.0
	else: s += 4.0
	return s if near(c) else s + 20.0


func _bared(c: Stowage.Cell, gone: float) -> bool:
	return c == null or racks.bins[c.bin].k > 0.9 or gone > tank.reload_total * 0.6


func take(c: Stowage.Cell) -> bool:
	if by_hand and not near(c): return false
	return super(c)


func load_gun() -> bool:
	if spent < CLEAR: return false
	return super()


func _away(kind: String) -> void:
	for b: String in StowageT34.TITLES:
		var c := racks.room(b, kind)
		if c == null: continue
		c.kind = kind
		racks.version += 1
		return
