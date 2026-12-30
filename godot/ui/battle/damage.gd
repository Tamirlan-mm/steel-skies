class_name Damage extends RefCounted
## What is broken in the tank, low on the right, for as long as it is broken: what the crew would answer if he asked
## them. The newest comes with its cause and stands brighter for a while; what is being mended says how long it will take;
## what has been put right says so and goes.

const MOST := 7
const SMALL := {"sight": ["Прицел треснул", "Прицел разбит"], "radio": ["Рация барахлит", "Рация молчит"], "gyro": ["Гирокомпас врёт", "Гирокомпас разбит"], "board": ["Щиток приборов треснул", "Щиток приборов разбит"]}
const FRESH := 6.0           ## s it is new

var hud: Hud
var rows: Array = []         ## {key, text, why, bad, age, k, gone, mend}
var _look := 0.0


func setup(h: Hud) -> Damage:
	hud = h
	return self


## All there is to tell now: {key, text, why, bad, mend: s or 0}.
static func list(t: Tank) -> Array:
	var v := t.vitals
	var out: Array = []
	if v.burning: out.append({"key": "fire", "text": "Пожар", "why": "F — огнетушитель" if v.kit.fpe > 0 else "огнетушителей нет", "bad": 3, "mend": 0.0})
	for l: Dictionary in v.works.losses():
		var cut := String(l.text).split(": ", true, 1)
		var mends: bool = v.repairing != "" and v.works.named_unit(v.repairing) in String(l.text)
		out.append({"key": l.key, "text": cut[0], "why": cut[1] if cut.size() > 1 else "", "bad": l.bad, "mend": v.repair_seconds() if mends else 0.0})
	var f := v.fittings
	for k: String in SMALL:
		var worst := 0
		for q: String in f.state: if f.of[q][0] == k: worst = maxi(worst, f.how(q))
		if worst > 0: out.append({"key": k, "text": SMALL[k][worst - 1], "why": "", "bad": 1, "mend": 0.0})
	if f.count("glass") > 0: out.append({"key": "glass", "text": "Стёкла щелей побиты", "why": "", "bad": 0, "mend": 0.0})
	if f.many("lamp") > 0 and f.count("lamp") >= f.many("lamp"): out.append({"key": "lamp", "text": "Свет погас", "why": "", "bad": 0, "mend": 0.0})
	return out


func step(dt: float) -> void:
	_look -= dt
	var t := hud.battle.own
	if _look <= 0.0 and t.alive():
		_look = 0.25
		var now := {}
		for l: Dictionary in list(t):
			now[l.key] = true
			var r: Dictionary = {}
			for q: Dictionary in rows: if q.key == l.key and not q.gone: r = q
			if r.is_empty():
				r = {"key": l.key, "age": 0.0, "k": 0.0, "gone": false}
				rows.append(r)
			elif int(l.bad) > int(r.bad): r.age = 0.0        # it has got worse
			r.merge(l, true)
		for r: Dictionary in rows:
			if not now.has(r.key) and not r.gone:
				r.gone = true
				r.age = 0.0
		rows.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.bad > b.bad or a.bad == b.bad and a.key < b.key)
	for i in range(rows.size() - 1, -1, -1):
		var r: Dictionary = rows[i]
		r.age += dt
		r.k = move_toward(r.k, 0.0 if r.gone and r.age > 3.0 else 1.0, dt * 3.0)
		if r.gone and r.age > 3.0 and r.k <= 0.0: rows.remove_at(i)


func draw(u: float) -> void:
	var x := hud.size.x - hud._inset() - 44.0 * u
	var y := hud.size.y - 58.0 * u
	var px := 26.0 * u
	var small := 21.0 * u
	var up := rows.slice(0, MOST)
	if rows.size() > MOST:
		Letters.put(hud, Vector2(x, y), "и ещё %d. Tab — всё" % (rows.size() - MOST), small, Letters.DIM, false, 2)
		y -= 34.0 * u
	for i in range(up.size() - 1, -1, -1):        # the worst on top
		var r: Dictionary = up[i]
		var new_: float = 1.0 if r.gone else 1.0 - smoothstep(FRESH - 1.0, FRESH, float(r.age))
		var k: float = r.k
		var col: Color = Letters.INK if r.gone else Letters.BAD if int(r.bad) > 1 else Letters.WARM if int(r.bad) == 1 else Letters.DIM
		var under := ""
		if r.gone: under = "потушили" if r.key == "fire" else "починили"
		elif r.mend > 0.0: under = "чинят, ещё %d с" % int(snappedf(float(r.mend) + 2.0, 5.0))
		elif new_ > 0.0 or r.key == "fire": under = r.why
		var wide := maxf(Letters.width(r.text, px, int(r.bad) > 1), Letters.width(under, small))
		var high := (34.0 + (26.0 if under != "" else 0.0)) * u
		Letters.shade(hud, Vector2(x - wide * 0.5, y - high * 0.42 + 6.0 * u), Vector2(wide * 0.66 + 60.0 * u, high * 0.8 + 18.0 * u), 0.4 * k)
		if under != "":
			Letters.put(hud, Vector2(x, y), under, small, Color(Letters.INK if r.mend > 0.0 or r.gone else Letters.DIM, k * (1.0 if r.mend > 0.0 or r.gone or r.key == "fire" else new_)), false, 2)
			y -= 27.0 * u
		Letters.put(hud, Vector2(x, y), r.text, px, Color(col, col.a * k * lerpf(0.78, 1.0, new_)), int(r.bad) > 1, 2)
		y -= 38.0 * u
