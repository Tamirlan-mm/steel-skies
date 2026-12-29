class_name Marks extends RefCounted
## What is pencilled on the paper map of one tank (Chart.marks), shared by the people in it. Only what is new goes over
## the wire: these lines are rubbed out, those are drawn. So it does not matter whose letter comes first when two draw at
## once. A letter holds no more than a guest may say (Link.LONG): a long line goes in pieces, each begins where the last ended.

const FIT := 900             ## bytes of a letter
const RUBBED := 100          ## lines rubbed out in one letter
const LINE := 200            ## points of a piece
const MOST := 200000         ## bytes of all of them, some hundred and fifty lines across the whole window: a sheet that is black
const LAND := 2048.0         ## m each way
const EVERY := 30            ## ticks between two letters

var all := {}                ## as everybody has it: hash of a piece -> [colour, points, x and z of each] as bytes
var size := 0                ## bytes of that
var fresh := false           ## something has come that the sheet does not show yet
var _drawn := false          ## or he has drawn something the others do not know of
var _sheet := {}             ## what of `all` his sheet has shown him: what is missing there now he has rubbed out
var _chart: Chart


## For the tank of this game's own player: his sheet is kept the same.
func setup(c: Chart) -> Marks:
	_chart = c
	c.drawn.connect(func(_all: Array) -> void: _drawn = true)
	return self


static func pieces(marks: Array) -> Dictionary:
	var out := {}
	for m: Dictionary in marks:
		var p: PackedVector2Array = m.points
		var from := 0
		while from < p.size() and (from == 0 or from < p.size() - 1):
			var n := mini(LINE, p.size() - from)
			var w := Wire.new()
			w.u8(int(m.colour == "blue"))
			w.u8(n)
			for q in p.slice(from, from + n):
				w.s16(q.x, LAND)
				w.s16(q.y, LAND)
			out[hash(w.b)] = w.b
			from += maxi(1, n - 1)
	return out


static func _line(b: PackedByteArray) -> Dictionary:
	var r := Wire.new(b)
	var blue := r.r8() == 1
	var p := PackedVector2Array()
	for i in r.r8():
		var x := r.rs16(LAND)
		p.append(Vector2(x, r.rs16(LAND)))
	return {"colour": "blue" if blue else "red", "points": p}


## Now and then: what he has drawn and rubbed out is told, as far as a letter holds it, and what has come is drawn on
## his sheet. Null: he has done nothing.
func step() -> Wire:
	if _chart == null or _chart.pen or not (_drawn or fresh): return null
	var now := pieces(_chart.marks)
	var gone := _sheet.keys().filter(func(k: int) -> bool: return not now.has(k))
	var later := gone.slice(RUBBED)          # for the next letter
	gone = gone.slice(0, RUBBED)
	var more := {}
	var left := {}
	var own := {}                            # no room for them any more: they stay on his own sheet
	var sum := size
	var room := FIT - 3 - gone.size() * 4
	for k: int in now:
		if _sheet.has(k): continue
		var n := (now[k] as PackedByteArray).size()
		sum += n
		if sum > MOST:
			own[k] = now[k]
			continue
		room -= n
		(more if room >= 0 else left)[k] = now[k]
	_put(gone, more)
	if fresh:
		var lines := all.merged(left).merged(own)
		for k: int in later: lines.erase(k)
		_chart.lay(lines.values().map(_line))
	fresh = false
	_drawn = not left.is_empty() or not later.is_empty()
	_sheet = all.duplicate()
	return null if gone.is_empty() and more.is_empty() else _letter(gone, more)


func _put(gone: Array, more: Dictionary) -> void:
	for k: int in gone:
		if not all.has(k): continue
		size -= (all[k] as PackedByteArray).size()
		all.erase(k)
	for k: int in more:
		var n := (more[k] as PackedByteArray).size()
		if all.has(k) or size + n > MOST: continue
		size += n
		all[k] = more[k]


static func _letter(gone: Array, more: Dictionary) -> Wire:
	var w := Wire.new()
	w.u8(gone.size())
	for k: int in gone: w.u32(k)
	w.u16(more.size())
	for k: int in more: w.b.append_array(more[k])
	return w


## Everything, for somebody who has nothing yet.
func whole() -> Wire: return _letter([], all)


## False: this is no letter of the kind; then nothing has changed.
func take(r: Wire) -> bool:
	var gone: Array = []
	var more := {}
	for i in r.r8(): gone.append(r.r32())
	for i in r.r16():
		var from := r.at
		r.r8()
		var n := r.r8()
		r.at += n * 4
		if r.bad or n == 0 or r.at > r.b.size(): return false
		var b := r.b.slice(from, r.at)
		more[hash(b)] = b
	if r.bad: return false
	_put(gone, more)
	fresh = true
	return true
