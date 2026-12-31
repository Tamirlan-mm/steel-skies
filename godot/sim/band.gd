class_name Band extends RefCounted
## A track that has come apart: pins on a line, a link between every two. It hangs over the wheels of its
## tank, slides, falls and lies on the ground by nothing but its weight, what it lies on and what pulls it.
## Everything is in the world; the wheels come along with the hull that is given to every step.
## (Muller and others 2007, "Position based dynamics": the places are moved until every rod is as long as it is.)

const TURNS := 8                 ## times the rods are put right in one step
const GRAVITY := 9.8
const RUB := 0.6                 ## steel on earth, and on the tyres
const DRY := 0.22                ## of the difference to its neighbours a pin loses in a step: they turn hard in their eyes
const FOLD := 1.85               ## of two links: a pin does not fold sharper than some 45 degrees
const ASIDE := 0.05              ## and sideways it gives by three degrees and no more
const REST := 0.35               ## s of quiet before it is left alone

var pitch: float
var up_out: float                ## pin over the ground when the link lies on its grousers,
var up_in: float                 ## when it lies on its horns
var thick: float                 ## between two layers
var lane: float                  ## x of the middle of the track in the hull's frame
var turned := 1.0                ## which way a link's own x looks
var top: float                   ## nothing of it can be higher under the hull
var road: Array[Vector3] = []    ## wheels in the hull's frame: z, y, how far from their middle a pin lies on them
var cog: Vector3                 ## the sprocket the same way
var idler: Vector3

var p := PackedVector3Array()    ## the pins now,
var was := PackedVector3Array()  ## a step ago
var side := PackedVector3Array() ## across every link
var on := PackedByteArray()      ## what holds a pin: 0 nothing, 1 the ground, 2 a wheel, 3 a wheel stands on it
var carried := PackedByteArray() ## road wheels that stand on the band
var rim := 0.0                   ## m/s of the sprocket's edge, as the track goes over it
var drive := 0.0                 ## what the gearbox wants of it,
var hold := 0.0                  ## 0..1 and how firmly
var roll := 0.0                  ## m/s the road wheels turn with: what lies on them goes along
var spun := 0.0                  ## m the sprocket's edge has gone since the track broke
var idled := 0.0                 ## and the idler's
var quick := 0.0                 ## m/s of the quickest pin
var stir := 0.0                  ## m/s of all of them, the mean
var slap := 0.0                  ## how hard the hardest one came down in this step, m/s
var slap_at := Vector3.ZERO
var asleep := false
var hangs := true                ## some of it is still about the wheels
var land: Ground
var _q := PackedVector3Array()
var _v := PackedVector3Array()
var _w := PackedFloat32Array()
var _floor := PackedFloat32Array()
var _pile := PackedFloat32Array()
var _lie := PackedVector3Array()
var _h0 := Transform3D.IDENTITY
var _quiet := 0.0
var _stands := 0.0               ## s the tank has stood still
var _jam := PackedFloat32Array()  ## s the rods at a pin have been out of their length; below 0: it has let go of the wheels
var _n := 0


## `pins` one after the other, the way the links look; `at`: the hull; `v` how the pins move, m/s.
func begin(pins: PackedVector3Array, ground: Ground, at: Transform3D, v: PackedVector3Array) -> Band:
	land = ground
	p = pins.duplicate()
	was = pins.duplicate()
	_q.resize(p.size())
	for i in p.size(): _q[i] = p[i] - v[i] / Engine.physics_ticks_per_second
	_w.resize(p.size())
	_v.resize(p.size())
	_jam.resize(p.size())
	_floor.resize(p.size())
	_pile.resize(p.size())
	_pile.fill(-INF)
	_lie.resize(p.size())
	_lie.fill(Vector3.UP)
	on.resize(p.size())
	carried.resize(road.size())
	carried.fill(1)
	side.resize(p.size() - 1)
	side.fill(at.basis.x * turned)
	_h0 = at
	return self


## The hull has been set down elsewhere: what hung on it goes along.
func shift(by: Transform3D) -> void:
	for i in p.size():
		p[i] = by * p[i]
		_q[i] = by * _q[i]
	was = p.duplicate()
	for i in side.size(): side[i] = by.basis * side[i]
	_h0 = by * _h0
	wake()


func wake() -> void:
	asleep = false
	_quiet = 0.0
	_stands = 0.0


func step(dt: float, at: Transform3D) -> void:
	_n += 1
	var moved := at.origin.distance_to(_h0.origin) + (at.basis.z - _h0.basis.z).length() * 3.0
	if asleep:
		if hangs and moved > dt * 0.03: wake()
		else:
			was = p
			_h0 = at
			if _n % 12 == 0: _weigh(at)
			return
	was = p.duplicate()
	var n := p.size()
	var fall := Vector3.DOWN * GRAVITY * dt * dt
	_stands = _stands + dt if moved < dt * 0.02 else 0.0
	var keep := 0.9985 if stir > 0.12 else 0.97      # the last of it goes into the ground
	if _stands > 2.5: keep = 0.8                      # and a jam does not twitch for ever
	for i in n: _v[i] = p[i] - _q[i]
	for i in n:
		var v := _v[i]
		if i > 0 and i < n - 1: v += ((_v[i - 1] + _v[i + 1]) * 0.5 - v) * DRY
		v *= keep
		if v.length_squared() > 0.04: v = v.limit_length(0.2)
		_q[i] = p[i]
		p[i] += v + fall
		_w[i] = 1.0
		_floor[i] = land.height(p[i].x, p[i].z)
		if (i + _n) % 8 == 0: _lie[i] = land.normal(p[i].x, p[i].z, 0.3)
	if _n % 4 == 0: _heap()
	carried.fill(0)
	_touch(dt, at, 0)
	for k in TURNS:
		_rods(k % 2 == 1)
		if k % 3 == 1: _stiff()
		if k == 3 or k == 5: _touch(dt, at, 1)
	_touch(dt, at, 2)
	_jams(dt)
	for i in n:
		if p[i].is_finite() and _q[i].is_finite(): continue
		# it has got out of all measure: it lies where it lay, for from here on nothing would ever bring it back
		p = was.duplicate()
		_q = was.duplicate()
		_pile.fill(-INF)
		rim = 0.0
		roll = 0.0
		push_warning("a thrown track has lost its measure")
		asleep = true
		_h0 = at
		return
	_across(at)
	_count(dt, moved)
	_h0 = at


func _rods(back: bool) -> void:
	var m := p.size() - 1
	for j in m:
		var i := m - 1 - j if back else j
		var d := p[i + 1] - p[i]
		var a := _w[i]
		var b := _w[i + 1]
		var l := maxf(1e-5, d.length())
		if l > pitch * 1.03:          # such a pull drags it out even from under a wheel
			a = maxf(a, 0.5)
			b = maxf(b, 0.5)
		d *= (l - pitch) / (l * (a + b))
		p[i] += d * a
		p[i + 1] -= d * b


## Wedged between the wheels and the hull so that its rods give: after a moment it lets go.
func _jams(dt: float) -> void:
	var m := p.size() - 1
	var bad := false
	for i in m + 1:
		var is_bad := i < m and absf(p[i].distance_to(p[i + 1]) / pitch - 1.0) > 0.07
		if _jam[i] < 0.0: _jam[i] = minf(0.0, _jam[i] + dt)
		elif is_bad or bad: _jam[i] = _jam[i] + dt if _jam[i] < 0.12 else -0.3
		else: _jam[i] = 0.0
		bad = is_bad


## A pin gives one way only, and that not without end.
func _stiff() -> void:
	var least := pitch * FOLD
	for i in range(1, p.size() - 1):
		var d := p[i + 1] - p[i - 1]
		var l := maxf(1e-5, d.length())
		if l < least:
			d *= (least - l) / l * 0.5
			p[i - 1] -= d * _w[i - 1]
			p[i + 1] += d * _w[i + 1]
		var x := side[i]
		var off := (p[i] - (p[i - 1] + p[i + 1]) * 0.5).dot(x)
		var more := off - clampf(off, -pitch * ASIDE * 0.5, pitch * ASIDE * 0.5)
		if more != 0.0:
			p[i] -= x * more * 0.5 * _w[i]
			p[i - 1] += x * more * 0.25 * _w[i - 1]
			p[i + 1] += x * more * 0.25 * _w[i + 1]


## Wheels and ground. `how`: 0 before the rods, 1 between, 2 for good.
func _touch(dt: float, at: Transform3D, how: int) -> void:
	var o := at.origin
	var bx := at.basis.x
	var by := at.basis.y
	var bz := at.basis.z
	var back := _h0.basis.inverse()
	var fore := maxf(cog.x + cog.z, idler.x + idler.z) + 0.1
	var aft := minf(cog.x - cog.z, idler.x - idler.z) - 0.1
	var pulls := 0.0
	var held := 0
	var rolls := 0.0
	var round_ := 0
	if how == 2: slap = 0.0
	for i in p.size():
		var c := p[i]
		var d := c - o
		var x := d.dot(bx) - lane
		var y := d.dot(by)
		var z := d.dot(bz)
		var low := _floor[i]
		var got := 0
		var low_roof := false
		if absf(x) < 0.42 and z < fore and z > aft and y < top + 0.5:
			var wedged := _jam[i] < 0.0        # it slips off the wheels sideways
			for k in road.size():
				var r := road[k]
				var ez := z - r.x
				if wedged or absf(ez) >= r.z: continue
				var ey := y - r.y
				var l := ez * ez + ey * ey
				if l >= r.z * r.z: continue
				if ey < -r.z * 0.45 and c.y - low < 0.3:
					# between the wheel and the ground: seven tons see to it that it stays
					got = 3
					if absf(ez) < 0.3: carried[k] = 1
					continue
				l = maxf(1e-4, sqrt(l))
				ez /= l
				ey /= l
				z += ez * (r.z - l)
				y += ey * (r.z - l)
				got = maxi(got, 2)
				if ey > 0.2:
					var b := back * (_q[i] - _h0.origin)
					var lags := roll * dt - ((z - b.z) * ey - (y - b.y) * ez)
					lags = clampf(lags, -RUB * (r.z - l), RUB * (r.z - l))
					z += ey * lags
					y -= ez * lags
			for k in 2:
				if wedged: break
				var r := cog if k == 0 else idler
				var ez := z - r.x
				var ey := y - r.y
				var l := ez * ez + ey * ey
				var near := r.z + (0.012 if k == 0 else 0.004)
				if l >= near * near: continue
				l = maxf(1e-4, sqrt(l))
				ez /= l
				ey /= l
				if l < r.z:
					z += ez * (r.z - l)
					y += ey * (r.z - l)
				got = maxi(got, 2)
				# along the edge, the way it goes over the top to the front
				var a := back * (_q[i] - _h0.origin)
				var ran := (z - a.z) * ey - (y - a.y) * ez
				if k == 0:
					var lacks := rim * dt - ran
					z += ey * lacks * 0.9
					y -= ez * lacks * 0.9
					pulls -= lacks
					held += 1
				else:
					rolls += ran
					round_ += 1
			if y > top and got != 3:
				y = top
				low_roof = true
			if got == 3:
				# its horns stand between the wheels: they take it along sideways
				if absf(x) > 0.1 and absf(x) < 0.3: c += bx * (clampf(x, -0.1, 0.1) - x) * 0.12
				c.x = lerpf(_q[i].x, c.x, 0.12 if absf(x) > 0.1 else 0.0)
				c.z = lerpf(_q[i].z, c.z, 0.12 if absf(x) > 0.1 else 0.0)
				_w[i] = 0.04
			else:
				var over := x
				if got == 2: x += (clampf(x, -0.03, 0.03) - x) * 0.25
				c = o + bx * (x + lane) + by * y + bz * z
				if over == x and got == 0 and not low_roof: c = p[i]
		var lies := up_out
		if i < side.size(): lies = lerpf(up_in, up_out, smoothstep(-0.3, 0.3, side[i].cross(p[i + 1] - p[i]).y / pitch))
		elif i > 0: lies = lerpf(up_in, up_out, smoothstep(-0.3, 0.3, side[i - 1].cross(p[i] - p[i - 1]).y / pitch))
		var bed := maxf(low + lies, _pile[i])
		if c.y < bed:
			var deep := bed - c.y
			if how == 2:
				var v := (_q[i].y - was[i].y + was[i].y - c.y) / dt
				if on[i] == 0 and v > slap:
					slap = v
					slap_at = c
			c.y += minf(deep, 0.012 if got != 3 else 1.0)
			if got != 3:
				got = maxi(got, 1)
				var t := Vector3(c.x - _q[i].x, 0, c.z - _q[i].z)
				var go := t.length()
				if go > 1e-7: c -= t * minf(1.0, RUB * maxf(deep, GRAVITY * dt * dt) / go)
			if how == 2: _q[i].y = c.y                # it does not spring up again
		p[i] = c
		if how == 2: on[i] = got
	if how == 2:
		if held > 0: rim += pulls / held / dt * (1.0 - hold)
		rim = lerpf(rim, drive, hold * 0.3)
		rim = clampf(rim, -14.0, 14.0)
		spun += rim * dt
		if round_ > 0: idled += rolls / round_


## Where it comes down on itself it lies on itself.
func _heap() -> void:
	var cells := {}
	var s := 1.0 / pitch
	var n := p.size()
	for i in n:
		_pile[i] = -INF
		if p[i].y - _floor[i] < 0.6: cells[Vector2i(floori(p[i].x * s), floori(p[i].z * s))] = [i] if not cells.has(Vector2i(floori(p[i].x * s), floori(p[i].z * s))) else cells[Vector2i(floori(p[i].x * s), floori(p[i].z * s))] + [i]
	for i in n:
		if p[i].y - _floor[i] > 0.6 or p[i].y - _floor[i] < up_out + 0.01: continue
		var c := Vector2i(floori(p[i].x * s), floori(p[i].z * s))
		for a in 3:
			for b in 3:
				for j: int in cells.get(c + Vector2i(a - 1, b - 1), []):
					if absi(j - i) < 4 or p[j].y > p[i].y - 0.012: continue
					var d := Vector2(p[j].x - p[i].x, p[j].z - p[i].z)
					if d.length_squared() < pitch * pitch: _pile[i] = maxf(_pile[i], p[j].y + thick)


## The links stay square to the way they go, those on a wheel to the wheel, those on the ground flat.
func _across(at: Transform3D) -> void:
	var m := side.size()
	var bx := at.basis.x * turned
	for i in m:
		var d := (p[i + 1] - p[i]).normalized()
		var s := side[i]
		var hold_ := maxi(on[i], on[i + 1])
		if hold_ == 2: s += (bx - s) * 0.2
		elif hold_ != 0: s -= _lie[i] * s.dot(_lie[i]) * 0.25
		if i > 0: s += side[i - 1] * 0.15
		if i < m - 1: s += side[i + 1] * 0.15
		s -= d * s.dot(d)
		if s.length_squared() > 1e-6: side[i] = s.normalized()


func _count(dt: float, moved: float) -> void:
	quick = 0.0
	stir = 0.0
	hangs = false
	for i in p.size():
		var v := p[i].distance_to(was[i]) / dt
		quick = maxf(quick, v)
		stir += v / p.size()
		hangs = hangs or on[i] >= 2
	_quiet = _quiet + dt if stir < 0.025 and quick < 0.2 and (moved < dt * 0.02 or not hangs) else 0.0
	if _quiet > REST or _stands > 6.0 and stir < 0.3: asleep = true


## Which road wheels stand on it, when it lies still.
func _weigh(at: Transform3D) -> void:
	carried.fill(0)
	var inv := at.affine_inverse()
	for c in p:
		var a := inv * c
		if absf(a.x - lane) > 0.42: continue
		for k in road.size(): if absf(a.z - road[k].x) < pitch * 0.8 and a.y < road[k].y: carried[k] = 1


## Link `i` as it lies between two steps.
func link(i: int, f: float) -> Transform3D:
	var a := was[i].lerp(p[i], f)
	var d := (was[i + 1].lerp(p[i + 1], f) - a).normalized()
	var x := side[i]
	x = (x - d * x.dot(d)).normalized()
	return Transform3D(x, x.cross(d), -d, a)
