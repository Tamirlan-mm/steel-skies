class_name Shells extends RefCounted
## Every round in the air: flight, skips, walls, trees, plates (ballistics.js).

signal impact(kind: String, info: Dictionary)  ## 'tank', 'wall', 'ground', 'tree'
signal passed(point: Vector3, miss: float)     ## a round went by the listener

const G := 9.8
const LIFE := 4.5
const SUBSTEPS := 4
const MAX_RICOCHETS := 2
const MAX_BOUNCES := 3
const GRAZE := deg_to_rad(12.0)
const DEAD_SPEED := 60.0
const NEAR := 25.0
const ARM := 35.0

var ground: Ground
var scenery: Scenery     ## houses, rocks and trees; may be null
var tanks: Array = []
var live: Array = []
var listener := Vector3.INF
var ears: Tank           ## whose own rounds are not heard going by
var ghost := false       ## they only fly and are heard: what they strike is told from another game (net/)
var _next_id := 1


func fire(r: Dictionary) -> Dictionary:
	var kind: String = r.shell.kind
	var s := {
		"id": _next_id, "pos": r.pos, "vel": r.dir * r.shell.speed, "shell": r.shell, "type": r.type, "shooter": r.shooter,
		"origin": r.pos, "life": LIFE, "kind": kind, "pen_mul": 1.0, "bounces": 0, "ricochets": 0,
		"solid": kind != "HE" and kind != "HEAT", "ignore": [], "travel": 0.0, "tree": null, "wood": {}, "armed": false, "heard": false,
		"path": PackedVector3Array([r.pos]),      # where it was at every step
	}
	_next_id += 1
	live.append(s)
	return s


func step(dt: float) -> void:
	for i in range(live.size() - 1, -1, -1):
		var s: Dictionary = live[i]
		s.life -= dt
		var dead: bool = s.life <= 0.0
		for k in SUBSTEPS:
			if dead: break
			dead = _advance(s, dt / SUBSTEPS)
		s.path.append(s.pos)
		if dead: live.remove_at(i)


func _advance(s: Dictionary, h: float) -> bool:
	var a: Vector3 = s.pos
	s.vel.y -= G * h
	var b: Vector3 = a + s.vel * h
	s.pos = b
	s.travel += a.distance_to(b)
	if ghost:
		_listen(s, a, b)
		return false
	s.ignore = s.ignore.filter(func(t: Tank) -> bool: return b.distance_to(t.position) <= t.radius + 2.5)
	var wall := {}
	if scenery:
		wall = scenery.wall_hit(a, b, s.wood)
		while s.solid and not wall.is_empty() and not wall.rock:      # logs and boards do not hold a solid round
			s.wood[wall.key] = true
			impact.emit("wood", {"shell": s, "point": wall.point, "normal": wall.normal, "dir": s.vel.normalized(), "key": wall.key})
			wall = scenery.wall_hit(a, b, s.wood)
		if not wall.is_empty(): b = wall.point
		var tree := scenery.tree_hit(a, b)
		if not tree.is_empty() and tree.key != s.tree:
			s.tree = tree.key
			scenery.fell(tree.key, s.vel, s.shell.caliber * (2.0 if s.kind == "HE" else 1.0), tree.point.y - scenery.find_tree(tree.key).pos.y)
			impact.emit("tree", {"point": tree.point, "shell": s, "dir": s.vel.normalized(), "key": tree.key})
	_listen(s, a, b)

	var best := {}
	var who: Tank
	for t: Tank in tanks:
		if t == s.shooter or not t.alive() or t in s.ignore: continue
		if Geometry3D.get_closest_point_to_segment(t.position, a, b).distance_to(t.position) > t.radius + 4.0: continue
		var hit := t.struck(a, b)
		if not hit.is_empty() and (best.is_empty() or hit.t < best.t):
			best = hit
			who = t
	if who:
		best.dist = s.travel if s.bounces > 0 else s.origin.distance_to(best.point)
		best.pen_mul = s.pen_mul
		var dir: Vector3 = s.vel.normalized()
		var res := who.take(best, _weakened(s), dir)
		impact.emit("tank", {"shell": s, "target": who, "hit": best, "result": res, "point": best.point, "normal": best.normal, "dir": dir})
		if res.has("deflect"):
			var frame := who.turret_transform().basis if best.turret else who.basis
			if _deflect(s, frame * res.deflect.dir, clampf(res.deflect.energy, 0.15, 0.9), best.point, best.normal, true):
				s.ignore.append(who)
				return false
		return true

	if not wall.is_empty():
		s.pos = wall.point + wall.normal * 0.2
		impact.emit("wall", {"shell": s, "point": s.pos, "normal": wall.normal, "dir": s.vel.normalized(), "rock": wall.rock, "key": wall.key})
		if s.kind == "HE": _burst(s)
		return true

	var gy := ground.height(b.x, b.z)
	if b.y > gy: return false
	var share := ground.segment(a, b)
	var at := a.lerp(b, share) if share >= 0.0 else b
	at.y = ground.height(at.x, at.z) + 0.1
	s.pos = at
	var n := ground.normal(at.x, at.z)
	var d: Vector3 = s.vel.normalized()
	var inc := asin(clampf(-d.dot(n), -1, 1))
	var graze: bool = s.solid and inc < GRAZE and inc > 0.0 and s.bounces < MAX_BOUNCES and s.vel.length() > DEAD_SPEED
	impact.emit("ground", {"shell": s, "point": at, "normal": n, "dir": d, "graze": graze})
	if graze:
		var out := d - n * 2.0 * d.dot(n)
		out = (out + Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5) * 0.16).normalized()
		if _deflect(s, out, clampf(0.3 + (1.0 - inc / GRAZE) * 0.35, 0.3, 0.65), at, n, false):
			s.pos.y = maxf(s.pos.y, ground.height(s.pos.x, s.pos.z) + 0.35)
			return false
	if s.kind == "HE": _burst(s)
	return true


func _weakened(s: Dictionary) -> Dictionary:
	if s.pen_mul >= 1.0: return s.shell
	var w: Dictionary = s.shell.duplicate()
	w.pen = s.shell.pen * s.pen_mul
	return w


func _deflect(s: Dictionary, dir: Vector3, energy: float, at: Vector3, n: Vector3, plate: bool) -> bool:
	if s.bounces >= MAX_BOUNCES or plate and s.ricochets >= MAX_RICOCHETS: return false
	var v: float = s.vel.length()
	if v < DEAD_SPEED: return false
	dir = dir.normalized()
	s.vel = dir * v * energy
	s.pen_mul *= clampf(pow(energy, 1.4) * 0.92, 0.05, 0.8)
	s.bounces += 1
	if plate: s.ricochets += 1
	s.path.append(at)
	s.pos = at + dir * 0.45 + n * 0.18
	return true


## High explosive in the open reaches every tank near it.
func _burst(s: Dictionary) -> void:
	for t: Tank in tanks:
		if not t.alive(): continue
		var res := t.blast(s.pos, s.shell.splash)
		if res.result == "none" or res.result == "dead": continue
		impact.emit("blast", {"shell": s, "target": t, "result": res, "point": s.pos})


func _listen(s: Dictionary, a: Vector3, b: Vector3) -> void:
	if s.heard or listener == Vector3.INF or s.shooter == ears: return
	var p := Geometry3D.get_closest_point_to_segment(listener, a, b)
	var miss := p.distance_to(listener)
	if not s.armed: s.armed = miss > ARM
	elif miss < NEAR and (p.distance_squared_to(b) > 1e-6 or (listener - b).dot(s.vel) <= 0.0):
		s.heard = true
		passed.emit(p, miss)
