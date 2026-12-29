class_name Wire extends RefCounted
## Bytes out and in, for the network: the writer appends, the reader takes them in the same order. Whoever reads
## never trusts them: past the end, or where it makes no sense, everything reads as nought and `bad` stays set.

const DEEP := 10             ## how many lists may lie one in another
const MOST := 4 << 20        ## bytes: nothing we send is that big
const TURN := 16777216.0 / TAU

enum Tag { NONE, NO, YES, INT, FLOAT, ZERO, ONE, WORD, TEXT, V3, V2, LIST, BOOK, TANK, FRAME, PATH }
## Words that come again and again go by their number. The parts of the tanks are added to them out of the data,
## which is the same on both sides (Link.print_of).
const WORDS := ["", "kind", "caliber", "rays", "hits", "near", "burst", "reach", "before", "after", "crew", "gone", "wounds", "ok", "state", "burning", "alive", "o", "d", "end", "far", "main", "power",
	"key", "what", "role", "roles", "from", "to", "unit", "keys", "losses", "text", "do", "bad", "dead", "lay", "hurt", "blown", "seat", "exploded", "how", "left", "gun", "lid", "shut", "shell", "auto", "lies", "dazed",
	"turret", "zone", "p", "n", "dir", "hp", "hdir", "yaw", "normal", "nl", "gear", "t", "point", "pen_mul", "dist", "result", "events", "impact", "deflect", "energy", "pose", "pitch", "l", "r", "z", "wl", "wr", "lids", "at",
	"men", "news", "toll", "limb", "ray", "a", "b", "bin", "part", "round", "lit", "sure", "lie", "bite", "seed", "blood", "bleeds", "why",
	"pen", "nonpen", "ricochet", "kill", "none", "damaged", "blast", "mg", "wounded", "killed", "down", "ammo", "module", "nothing", "fire", "man_killed", "man_wounded", "crew_out", "hole",
	"commander", "gunner", "loader", "driver", "radio", "head", "chest", "belly", "arm_l", "arm_r", "leg_l", "leg_r", "burn", "front", "side", "rear", "top", "bottom",
	"AP", "HE", "APCR", "APHE", "HEAT", "engine", "transmission", "radiator", "breech", "barrel", "traverse", "elevation", "tracks", "ammoRack", "bay", "room", "plain", "good", "warn",
	"cupola_lid", "loader_lid", "lid_driver", "lid_radio", "deck_hatch", "rear_hatch", "wedge", "case"]
static var _words: PackedStringArray
static var _number := {}

var b := PackedByteArray()
var at := 0
var bad := false
var tanks: Array = []        ## a tank in a list goes by its place in this one


func _init(from := PackedByteArray()) -> void:
	b = from


static func _learn() -> void:
	var all := {}
	for w: String in WORDS: all[w] = true
	for id: String in ["tiger", "t34"]:
		for u: String in Anatomy.about(Spec.of(id)).units: all[u] = true
		for k: String in Fittings.OF[id]: all[k] = true
	for w: String in all:
		_number[w] = _words.size()
		_words.append(w)


# ---- out

func u8(v: int) -> void:
	b.append(v & 255)


func u16(v: int) -> void:
	var i := b.size()
	b.resize(i + 2)
	b.encode_u16(i, v & 0xffff)


func u24(v: int) -> void:
	u16(v)
	u8(v >> 16)


func u32(v: int) -> void:
	var i := b.size()
	b.resize(i + 4)
	b.encode_u32(i, v & 0xffffffff)


func f32(v: float) -> void:
	var i := b.size()
	b.resize(i + 4)
	b.encode_float(i, v)


## In 32767 steps each way.
func s16(v: float, most: float) -> void:
	u16(roundi(clampf(v / most, -1.0, 1.0) * 32767.0))


func s8(v: float, most: float) -> void:
	u8(roundi(clampf(v / most, -1.0, 1.0) * 127.0))


func s24(v: float, most: float) -> void:
	u24(roundi(clampf(v / most, -1.0, 1.0) * 8388607.0))


## 0..1. What is more than nothing stays more than nothing.
func share(v: float) -> void:
	u8(0 if v <= 0.0 else clampi(roundi(v * 255.0), 1, 255))


func angle(v: float) -> void:
	u24(roundi(wrapf(v, 0.0, TAU) * TURN) & 0xffffff)


func v3(v: Vector3) -> void:
	f32(v.x)
	f32(v.y)
	f32(v.z)


## A place on the map, to a quarter of a millimetre.
func place(v: Vector3) -> void:
	for i in 3: s24(v[i], 2097.0)


## The three small numbers of the four, twenty bits each: finer than a gunner's sight can show.
func quat(from: Quaternion) -> void:
	var u := from.normalized()
	var q := Vector4(u.x, u.y, u.z, u.w)
	var big := 0
	for i in 4: if absf(q[i]) > absf(q[big]): big = i
	var up := -1.0 if q[big] < 0.0 else 1.0
	var n := big
	for i in 4: if i != big: n = (n << 20) | (roundi(q[i] * up * 1.41421356 * 524287.0) & 0xfffff)
	u32(n)
	u32(n >> 32)


func many(n: int) -> void:
	while n > 127:
		u8(n & 127 | 128)
		n >>= 7
	u8(n)


func text(s: String) -> void:
	var raw := s.to_utf8_buffer()
	many(raw.size())
	b.append_array(raw)


func raw(p: PackedByteArray) -> void:
	many(p.size())
	b.append_array(p)


## Whatever an event or a film is made of. An object that is no tank is left out.
func any(v: Variant) -> void:
	match typeof(v):
		TYPE_BOOL: u8(Tag.YES if v else Tag.NO)
		TYPE_INT:
			u8(Tag.INT)
			var n: int = v
			many(n * 2 if n >= 0 else -n * 2 - 1)
		TYPE_FLOAT:
			if v == 0.0: u8(Tag.ZERO)
			elif v == 1.0: u8(Tag.ONE)
			else:
				u8(Tag.FLOAT)
				f32(v)
		TYPE_STRING, TYPE_STRING_NAME:
			if _words.is_empty(): _learn()
			if _number.has(String(v)):
				u8(Tag.WORD)
				many(_number[String(v)])
			else:
				u8(Tag.TEXT)
				text(String(v))
		TYPE_VECTOR3:
			u8(Tag.V3)
			v3(v)
		TYPE_VECTOR2:
			u8(Tag.V2)
			f32(v.x)
			f32(v.y)
		TYPE_TRANSFORM3D:
			u8(Tag.FRAME)
			frame(v)
		TYPE_ARRAY:
			u8(Tag.LIST)
			many(v.size())
			for q: Variant in v: any(q)
		TYPE_DICTIONARY:
			u8(Tag.BOOK)
			many(v.size())
			for k: Variant in v:
				any(k)
				any(v[k])
		TYPE_PACKED_VECTOR3_ARRAY:
			u8(Tag.PATH)
			many(v.size())
			for q: Vector3 in v: v3(q)
		TYPE_OBJECT:
			var i := tanks.find(v) if v is Tank else -1
			if i < 0: u8(Tag.NONE)
			else:
				u8(Tag.TANK)
				u8(i)
		_: u8(Tag.NONE)


## To the last bit: what falls under a tank on one machine has to fall on the other.
func frame(t: Transform3D) -> void:
	for i in 3: v3(t.basis[i])
	v3(t.origin)


# ---- in

func _has(n: int) -> bool:
	if at + n <= b.size(): return true
	bad = true
	at = b.size()
	return false


func left() -> int:
	return b.size() - at


func r8() -> int:
	if not _has(1): return 0
	at += 1
	return b[at - 1]


func r16() -> int:
	if not _has(2): return 0
	at += 2
	return b.decode_u16(at - 2)


func r24() -> int:
	return r16() | r8() << 16


func r32() -> int:
	if not _has(4): return 0
	at += 4
	return b.decode_u32(at - 4)


## Never a number that is none.
func rf32() -> float:
	if not _has(4): return 0.0
	at += 4
	var v := b.decode_float(at - 4)
	if not is_finite(v):
		if is_nan(v): bad = true
		return 0.0 if is_nan(v) else v
	return v


func rs16(most: float) -> float:
	var n := r16()
	return (n - 65536 if n > 32767 else n) / 32767.0 * most


func rs8(most: float) -> float:
	var n := r8()
	return (n - 256 if n > 127 else n) / 127.0 * most


func rs24(most: float) -> float:
	var n := r24()
	return (n - 16777216 if n > 8388607 else n) / 8388607.0 * most


func rshare() -> float:
	return r8() / 255.0


func rangle() -> float:
	return wrapf(r24() / TURN, -PI, PI)


func rv3() -> Vector3:
	var x := rf32()
	var y := rf32()
	return Vector3(x, y, rf32())


func rplace() -> Vector3:
	var x := rs24(2097.0)
	var y := rs24(2097.0)
	return Vector3(x, y, rs24(2097.0))


func rquat() -> Quaternion:
	var lo := r32()
	var n := r32() << 32 | lo
	var big := n >> 60 & 3
	var q := Vector4()
	var sum := 0.0
	for i: int in [3, 2, 1, 0]:
		if i == big: continue
		var k := n & 0xfffff
		n >>= 20
		q[i] = (k - 0x100000 if k > 0x7ffff else k) / 524287.0 / 1.41421356
		sum += q[i] * q[i]
	q[big] = sqrt(maxf(0.0, 1.0 - sum))
	return Quaternion(q.x, q.y, q.z, q.w).normalized()


func rmany() -> int:
	var n := 0
	for i in 5:
		var k := r8()
		n |= (k & 127) << (i * 7)
		if k < 128: return n
	bad = true
	return 0


## At most `most` letters; what is no letter is thrown out.
func rtext(most := 4000) -> String:
	var n := rmany()
	if not _has(n): return ""
	at += n
	var raw := b.slice(at - n, at)
	if not letters(raw):
		bad = true
		return ""
	return raw.get_string_from_utf8().left(most)


## Is it text at all? The engine fills its log with complaints about what is none.
static func letters(p: PackedByteArray) -> bool:
	var i := 0
	while i < p.size():
		var c := p[i]
		var more := 0 if c < 0x80 else 1 if c >= 0xc2 and c < 0xe0 else 2 if c >= 0xe0 and c < 0xf0 else 3 if c >= 0xf0 and c < 0xf5 else -1
		if more < 0 or c == 0 or i + more >= p.size(): return false
		for k in more: if p[i + 1 + k] & 0xc0 != 0x80: return false
		if more == 2 and (c == 0xe0 and p[i + 1] < 0xa0 or c == 0xed and p[i + 1] > 0x9f) or more == 3 and (c == 0xf0 and p[i + 1] < 0x90 or c == 0xf4 and p[i + 1] > 0x8f): return false
		i += more + 1
	return true


func rraw() -> PackedByteArray:
	var n := rmany()
	if not _has(n): return PackedByteArray()
	at += n
	return b.slice(at - n, at)


func rframe() -> Transform3D:
	var x := rv3()
	var y := rv3()
	var z := rv3()
	return Transform3D(Basis(x, y, z), rv3())


func rany(deep := 0) -> Variant:
	if deep > DEEP: bad = true
	if bad: return null
	match r8():
		Tag.NO: return false
		Tag.YES: return true
		Tag.INT:
			var n := rmany()
			return -(n + 1) / 2 if n & 1 else n / 2
		Tag.FLOAT: return rf32()
		Tag.ZERO: return 0.0
		Tag.ONE: return 1.0
		Tag.WORD:
			if _words.is_empty(): _learn()
			var i := rmany()
			if i < _words.size(): return _words[i]
			bad = true
		Tag.TEXT: return rtext()
		Tag.V3: return rv3()
		Tag.V2:
			var x := rf32()
			return Vector2(x, rf32())
		Tag.FRAME: return rframe()
		Tag.LIST:
			var out: Array = []
			for i in _count(): out.append(rany(deep + 1))
			return out
		Tag.BOOK:
			var out := {}
			for i in _count():
				var k: Variant = rany(deep + 1)
				var v: Variant = rany(deep + 1)
				if k is String or k is int or k is Object: out[k] = v
			return out
		Tag.PATH:
			var out := PackedVector3Array()
			for i in _count(12): out.append(rv3())
			return out
		Tag.TANK:
			var i := r8()
			if i < tanks.size(): return tanks[i]
	return null


## How many follow: no more than there are bytes for.
func _count(each := 1) -> int:
	var n := rmany()
	if n * each <= left(): return n
	bad = true
	return 0


func rbook() -> Dictionary:
	var v: Variant = rany()
	if v is Dictionary: return v
	bad = true
	return {}


func rlist() -> Array:
	var v: Variant = rany()
	if v is Array: return v
	bad = true
	return []


# ---- the big ones are pressed

static func press(p: PackedByteArray) -> PackedByteArray:
	var w := Wire.new()
	if p.size() < 700:
		w.u8(0)
		w.b.append_array(p)
		return w.b
	w.u8(1)
	w.u32(p.size())
	w.b.append_array(p.compress(FileAccess.COMPRESSION_ZSTD))
	return w.b


static func unpress(p: PackedByteArray) -> PackedByteArray:
	if p.is_empty(): return p
	if p[0] == 0: return p.slice(1)
	var r := Wire.new(p)
	r.r8()
	var n := r.r32()
	if n > MOST or r.bad: return PackedByteArray()
	return p.slice(5).decompress(n, FileAccess.COMPRESSION_ZSTD)
