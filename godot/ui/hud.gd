class_name Hud extends Control
## What the player reads, in Russian. While nothing happens there is nothing: the glasses of his seat
## and the tank. The crew tell him what a crew would, in a line or two under the picture, and what he
## has just changed (the round, the range, the gear, where the turret points) comes up for a moment and
## goes again. All the rest he asks for: Tab, the crew's report; F1, the keys. Nothing here a man in
## that seat could not know: no mark on the enemy, no measured range, no seconds to the next round.

const SEATS := ["Командир", "Наводчик", "Заряжающий", "Мехвод", "Радист"]
const TELLERS := ["Командир", "Наводчик", "Заряжающий", "Мехвод", "Радист", "Пулемётчик"]
## what the hands do in each seat, on the page of keys and in the hangar
const HANDS := [
	"T или нажать колёсико — показать наводчику, куда навести   ·   Левая кнопка — «Огонь!»: он выстрелит, как наведёт   ·   Правая кнопка — бинокль, на шкале тысячные   ·   M — карта   ·   O — высунуться или сесть, крутить колёсико — выше и ниже   ·   L — открыть или закрыть люк, не высовываясь",
	"Мышь — башня и орудие   ·   Колесо — дальность на прицеле, шаг 50 м, с Ctrl 25 м   ·   B — шкала пулемёта   ·   Левая кнопка — выстрел   ·   Пробел — пулемёт   ·   Правая кнопка — приблизить   ·   Shift — оторваться от прицела",
	"Точка в центре — твоя рука   ·   Левая кнопка — открыть укладку, взять снаряд, дослать в ствол   ·   Посмотри вниз — нагнёшься к укладкам   ·   O — высунуться из люка, колесо — выше и ниже   ·   L — открыть люк, не высовываясь",
	"W A S D — ехать   ·   E и Q — передача выше и ниже   ·   R — переключать сам   ·   O — высунуться из люка, только стоя, колесо — выше и ниже   ·   L — открыть люк, не высовываясь",
	"Мышь — курсовой пулемёт   ·   Левая кнопка — очередь   ·   Правая кнопка — приблизить   ·   Shift — оторваться от прицела   ·   O — высунуться из люка, колесо — выше и ниже   ·   L — открыть люк, не высовываясь",
]
## where the T-34's differ
const HANDS_T34 := {
	2: "Точка в центре — твоя рука   ·   Левая кнопка — открыть ящик, взять снаряд, дослать в ствол   ·   Посмотри вниз — нагнёшься к ящикам на полу   ·   O — высунуться из люка, колесо — выше и ниже   ·   L — открыть люк, не высовываясь",
	3: "W A S D — ехать   ·   E и Q — передача выше и ниже   ·   R — переключать сам   ·   O или L — люк перед лицом: с открытым видно дорогу и можно ехать",
	4: "Мышь — курсовой пулемёт   ·   Левая кнопка — очередь   ·   Правая кнопка — приблизить   ·   Shift — оторваться от прицела   ·   Люк — своего на этом месте нет",
}
const ALWAYS := [
	"Tab — держать: доклад экипажа", "1 2 3 4 5 — сесть: командир, наводчик, заряжающий, мехвод, %s", "C — следующее место", "Цифра убитого — нажми дважды, пересядешь туда: это время", "W A S D — ехать и поворачивать",
	"Z X V — следующий снаряд: бронебойный, осколочный, особый", "F, H, G — огнетушитель, аптечка, дым", "P — пауза и свободная камера", "Esc — меню",
]
## the first: who sits by the driver
const OWN := {
	"tiger": ["радист", "Башня — педаль и маховики, идёт за рукой наводчика", "Ещё снаряды — слева по борту (разверни башню), под люком в полу, в коробе у мехвода", "Щиток мехвода — справа от него, курс слева", "Часы башни — у наводчика слева, у командира кольцо над головой"],
	"t34": ["пулемётчик", "Башня — электромотор и маховики, идёт за рукой наводчика", "Снаряды — 16 в нише башни, 4 на стенке, 40 внизу", "Щитки мехвода — слева и справа от него", "Где башня — у наводчика указатель на погоне", "Командир — щели башенки и перископ в её крышке"],
}
const RANGING := {
	"tiger": ["От вершины до вершины треугольников в прицеле 4 тысячных.", "Т-34 шириной 3 м занял 6 тысячных: до него 500 м. 4 тысячных — 750 м, 3 — 1000 м, 2 — 1500 м. Боком он вдвое длиннее, и цифры вдвое больше.", "Поставь дальность колесом и наведи вершину большого треугольника."],
	"t34": ["Между соседними угольниками и штрихами прицела 4 тысячных.", "«Тигр» шириной 3,7 м занял 7 тысячных: до него 500 м. 5 тысячных — 700 м, 4 — 900 м, 3 — 1200 м, 2 — 1800 м. Боком он в полтора раза длиннее.", "Поставь дальность колесом и наведи вершину среднего угольника."],
}
const RULE := {"tiger": "Т-34 шириной 3 м: 6 тысячных — 500 м, 4 — 750, 3 — 1000, 2 — 1500", "t34": "«Тигр» шириной 3,7 м: 7 тысячных — 500 м, 5 — 700, 4 — 900, 3 — 1200, 2 — 1800"}
const PLURAL := {"AP": "бронебойные", "HE": "осколочные", "APCR": "подкалиберные", "APHE": "каморные"}
const ROOM := 3              ## lines of talk at once

static var always := false   ## the menu: the plan stays in its corner
static var _pics := {}

var battle: Battle
var player: Player
var help := false            ## the page of keys is open
var feed: Array = []        ## what was said: [text, colour, age, weight, who, his words, its number once it is on the screen, s it has waited, how high it stands]
var result := ""
var task := ""              ## what he has been told to do, in the campaign
var next := "Enter — новый бой"
var fps := 0.0
var show_fps := false
var bare := false           ## only the glasses, for clean pictures
var tips: Tips
var report: Report
var damage: Damage
var changes: ChangeList      ## another tank, in the campaign
var _glass: Optic
var _hurt := 0.0
var _u := 1.0
var _copy: BackBufferCopy
var _daze: ColorRect        ## his eyes after a blow, over the glass and under the letters
var _plan := ColorRect.new()
var _over := Control.new()  ## the talk: it is read over the report too
var _black := ColorRect.new()   ## he is dead, or his tank is lost: nothing shines through it, not the glass, not a word
var _n := 0
var _task_t := -1.0
var _end_k := 0.0
# what has changed a moment ago, s it still shows, and how far each has come up
var _left := {"turret": 0.0, "range": 0.0, "gear": 0.0, "seats": 0.0}
var _up := {"turret": 0.0, "range": 0.0, "gear": 0.0, "seats": 0.0}
var _was := {}
var _swung := 0.0
var _asked := 0.0


func setup(b: Battle) -> Hud:
	battle = b
	player = b.player
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.said.connect(say)
	_glass = Optic.new().setup(player)
	add_child(_glass)
	_copy = BackBufferCopy.new()
	_copy.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT
	_copy.show_behind_parent = true
	add_child(_copy)
	_daze = ColorRect.new()
	_daze.show_behind_parent = true
	_daze.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_daze.set_anchors_preset(Control.PRESET_FULL_RECT)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/daze.gdshader")
	_daze.material = m
	add_child(_daze)
	_plan.show_behind_parent = true
	_plan.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pm := ShaderMaterial.new()
	pm.shader = load("res://shaders/plan.gdshader")
	pm.set_shader_parameter("plan", load("res://ui/battle/plan_%s_s.png" % b.own.id))
	pm.set_shader_parameter("axis", Report.AXIS[b.own.id])
	_plan.material = pm
	_plan.visible = false
	add_child(_plan)
	report = Report.new().setup(self)
	add_child(report)
	_over.set_anchors_preset(Control.PRESET_FULL_RECT)
	_over.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_over.draw.connect(_talk)
	add_child(_over)
	_black.color = Color.BLACK
	_black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_black.set_anchors_preset(Control.PRESET_FULL_RECT)
	_black.visible = false
	add_child(_black)
	tips = Tips.new(b)
	damage = Damage.new().setup(self)
	if b.change != null:
		changes = ChangeList.new().setup(self, b.change)
		add_child(changes)
		b.change.moved.connect(_follow)
	return self


## He sits in another tank now: all that is read is about that one.
func _follow() -> void:
	player = battle.player
	_glass.player = player
	_glass._ring = -1.0
	report.follow()
	tips.follow()
	damage.rows.clear()
	(_plan.material as ShaderMaterial).set_shader_parameter("plan", load("res://ui/battle/plan_%s_s.png" % battle.own.id))
	(_plan.material as ShaderMaterial).set_shader_parameter("axis", Report.AXIS[battle.own.id])
	feed.clear()
	_was.clear()
	_swung = 0.0
	for k: String in _left: _left[k] = 0.0
	for k: String in _up: _up[k] = 0.0


## He is told what to do: the words stand for a while, and in the report as long as they hold.
func order(what: String) -> void:
	task = what
	_task_t = 12.0


static func hands(id: String, s: int) -> String:
	return HANDS_T34.get(s, HANDS[s]) if id == "t34" else HANDS[s]


## The same just now: with the map in his hands the mouse and the keys are for that.
func now() -> String:
	return player.chart.words() if player.chart.on else hands(battle.own.id, player.seat)


static func seat_name(id: String, s: int) -> String:
	return "Пулемётчик" if id == "t34" and s == Player.Seat.RADIO else SEATS[s]


static func picture(id: String, kind: String) -> Texture2D:
	var n := "%s_%s" % [id, "he" if kind == "HE" else "ap"]
	if not _pics.has(n): _pics[n] = load("res://ui/battle/%s.png" % n)
	return _pics[n]


# ---- the talk

## Words with a name before them are that man's: «Мехвод: мотор остыл», «Кариус: «За мной!»».
static func teller(text: String) -> PackedStringArray:
	var i := text.find(": ")
	if i < 0 or i > 26: return ["", text]
	var who := text.left(i)
	var words := text.substr(i + 2)
	if words.begins_with("«") and words.ends_with("»"): return [who, words.substr(1, words.length() - 2)]
	return [who, Battle.first_up(words)] if who in TELLERS else ["", text]


func say(text: String, tone := "plain") -> void:
	if text == "" or player.dead >= 0.0 and battle.onlooker == null: return        # the dead are told nothing
	if tone == "bad": _hurt = 1.0
	for f: Array in feed:
		if f[0] == text and f[7] < 5.0:                # the same again: it only stands longer
			f[2] = minf(f[2], 0.4)
			return
	var t := teller(text)
	# his own words need no name before them, and nobody speaks in a dead man's
	if t[0] in TELLERS and (t[0] == seat_name(battle.own.id, player.seat) or not _lives(t[0])): t[0] = ""
	feed.push_front([text, Color(1.0, 0.76, 0.66) if tone == "bad" else Letters.INK, 0.0, {"bad": 2, "warn": 1, "good": 1}.get(tone, 0), t[0], t[1], -1, 0.0, INF])
	if feed.size() > 9:                       # the least weighty goes, of those alike the oldest
		var drop := feed.size() - 1
		for i in range(feed.size() - 1, 0, -1): if feed[i][3] < feed[drop][3]: drop = i
		feed.remove_at(drop)


func _lives(who: String) -> bool:
	for i in 5: if seat_name(battle.own.id, i) == who: return battle.own.vitals.staffed(Player.ROLES[i])
	return true


## As long as it takes to read.
static func _life(f: Array) -> float:
	return clampf(1.7 + 0.062 * (f[4] + f[5]).length(), 3.0, 7.5)


## Three lines at most are up. The rest wait their turn, what weighs more before what weighs less.
func _pick(dt: float) -> void:
	if player.dead >= 0.0 and battle.onlooker == null: feed.clear()
	for i in range(feed.size() - 1, -1, -1):
		var f: Array = feed[i]
		f[2 if f[6] >= 0 else 7] += dt
		if f[2] > _life(f) or f[7] > 6.0: feed.remove_at(i)
	while true:
		var up := feed.filter(func(f: Array) -> bool: return f[6] >= 0)
		var best: Array = []
		for i in range(feed.size() - 1, -1, -1): if feed[i][6] < 0 and (best.is_empty() or feed[i][3] > best[3]): best = feed[i]
		if best.is_empty(): return
		if up.size() >= ROOM:
			var least: Array = up[0]
			for f: Array in up: if f[3] < least[3] or f[3] == least[3] and f[6] < least[6]: least = f
			if least[3] < best[3] or least[2] > 0.55 * _life(least): least[2] = maxf(least[2], _life(least) - 0.18)
			return
		best[6] = _n
		_n += 1


func _talk() -> void:
	if battle == null or bare or player.dead >= 0.0 and battle.onlooker == null: return
	if report.what == "keys" and report.k > 0.5: return
	var px := 35 * _u
	var y := size.y - (92.0 if battle.onlooker == null else 104.0) * _u
	if result != "": y = size.y * 0.62
	var up := feed.filter(func(f: Array) -> bool: return f[6] >= 0)
	up.sort_custom(func(a: Array, b: Array) -> bool: return a[6] > b[6])
	if report.k > 0.5 and not up.is_empty():       # under the report there is room for the last word only
		up = [up[0]]
		y = size.y - 34 * _u
	var place := 0
	var up_ := 0.0             # above the lowest line
	for f: Array in up:
		# a line that goes keeps its place till it is gone, then those above it come down
		f[8] = up_ if f[8] == INF else lerpf(f[8], up_, 1.0 - exp(-get_process_delta_time() * 16.0))
		var k := clampf((f[2] - 0.08) / 0.15, 0.0, 1.0) * clampf((_life(f) - f[2]) / 0.35, 0.0, 1.0)
		var name_: String = f[4] + ".  " if f[4] != "" else ""
		var first := Letters.width(name_, px)
		var rows := Letters.rows(f[5], px, 1150 * _u - first, true)
		var dim := 1.0 if place == 0 else 0.86
		for i in range(rows.size() - 1, -1, -1):
			var w := Letters.width(rows[i], px, true) + (first if i == 0 else 0.0)
			var x := size.x * 0.5 - w * 0.5
			var y1: float = y - f[8] - (rows.size() - 1 - i) * 49 * _u
			Letters.shade(_over, Vector2(size.x * 0.5, y1 - px * 0.34), Vector2(w * 0.72 + 90 * _u, 62 * _u), 0.42 * k)
			if i == 0 and name_ != "": x += Letters.put(_over, Vector2(x, y1), name_, px, Color(Letters.NAME, k * dim))
			Letters.put(_over, Vector2(x, y1), rows[i], px, Color(f[1], k * dim), true)
			up_ += 49 * _u
		place += 1
	if tips.k > 0.0 and (changes == null or not changes.visible) and battle.onlooker == null and result == "" and report.k <= 0.0 and player.dark() <= 0.0: _hint(tips.now, tips.k)


## The key that is of use now, under everything.
func _hint(tip: Array, k: float) -> void:
	var px := 25 * _u
	var y := size.y - 36 * _u
	var gap := 14 * _u
	var a := Letters.width(tip[0], px, true)
	var b := Letters.width(tip[1], px)
	var x := size.x * 0.5 - (a + gap + b) * 0.5
	Letters.shade(_over, Vector2(size.x * 0.5, y - px * 0.3), Vector2((a + b) * 0.7 + 70 * _u, 44 * _u), 0.36 * k)
	Letters.put(_over, Vector2(x, y), tip[0], px, Color(Letters.WARM, k), true)
	Letters.put(_over, Vector2(x + a + gap, y), tip[1], px, Color(Letters.INK, 0.92 * k))


# ---- what has just changed

func _changed(key: String, value: Variant) -> bool:
	var had: Variant = _was.get(key)
	_was[key] = value
	return had != null and had != value


func _watch(dt: float) -> void:
	var t := battle.own
	if _changed("range", [player.hand, player.mg_hand, player.on_mg]) and player.seat == Player.Seat.GUNNER: _left.range = 4.0
	if _changed("gear", [t.gear, t.orders.gear]) and player.seat == Player.Seat.DRIVER: _left.gear = 2.2
	if _changed("seat", player.seat): _left.seats = 2.4
	_swung += absf(angle_difference(float(_was.get("yaw", t.turret_yaw)), t.turret_yaw))
	_was.yaw = t.turret_yaw
	_swung = maxf(0.0, _swung - dt * 0.035)
	if _swung > 0.12 and not (player.seat == Player.Seat.LOADER and player.works()):
		_left.turret = 2.2
		_swung = minf(_swung, 0.2)
	if Input.is_action_just_pressed("report"): for k: String in ["turret", "seats"]: _left[k] = 0.0
	var off := battle.onlooker != null or player.dead >= 0.0 or result != "" or player.dark() > 0.0 or not t.alive()
	for k: String in _left:
		_left[k] = maxf(0.0, _left[k] - dt)
		var on: bool = _left[k] > 0.0 or always and (k == "turret" or k == "gear" and player.seat == Player.Seat.DRIVER or k == "range" and player.sight and player.seat == Player.Seat.GUNNER)
		if off or k in ["range"] and player.seat != Player.Seat.GUNNER or k == "gear" and player.seat != Player.Seat.DRIVER: on = false
		if player.chart.on and k != "seats": on = false
		_up[k] = move_toward(_up[k], 1.0 if on else 0.0, dt * (5.0 if on else 2.6))


## He asks something of the tank that it cannot do: whoever knows says why.
func _answer(dt: float) -> void:
	_asked = maxf(0.0, _asked - dt)
	var t := battle.own
	if _asked > 0.0 or not battle.manned or battle.over or not t.alive() or not player.able() or player.numb() or player.away or player.chart.on: return
	var v := t.vitals
	if player.seat == Player.Seat.GUNNER and Input.is_action_just_pressed("fire") and not t.can_fire():
		_asked = 2.5
		if not v.works.gun_ok: say("Пушка не стреляет" + (", заряжающий чинит" if v.works.mends_gun() and v.staffed("loader") else ""), "warn")
		elif t.ammo.get(t.shell, 0) <= 0: say("Заряжающий: такие снаряды кончились", "warn")
		elif not v.staffed("loader"): say("Заряжать некому: место заряжающего пустое", "warn")
		else: say("Заряжающий: заряжаю, ещё не готов!")
		return
	for a: String in ["ahead", "back", "left", "right"]:
		if not Input.is_action_just_pressed(a): continue
		if v.works.can_go() and v.works.stall <= 0.0 and v.staffed("driver"): continue
		_asked = 6.0
		if not v.staffed("driver"): say("За рычагами никого: место мехвода пустое", "warn")
		else:
			for l: Dictionary in v.works.losses():
				if not l.key in ["engine", "stall", "drive", "side_l", "side_r", "fuel"]: continue
				say("Мехвод: " + String(l.text) + (", чинят, ещё %d с" % int(snappedf(v.repair_seconds() + 2.0, 5.0)) if v.repairing != "" and v.works.named_unit(v.repairing) in String(l.text) else ""), "warn")
				break
		return


func _process(dt: float) -> void:
	_hurt = maxf(0.0, _hurt - dt * 1.4)
	_u = minf(size.y / 1080.0, size.x / 1728.0)
	Letters.paper = player.chart.k * (1.0 - player.chart.glance) if battle.onlooker == null else 0.0
	var k := player.shock
	var white := k.blaze if player.dazzle else k.blaze * 0.25
	_black.visible = battle.onlooker == null and player.dead >= 0.0
	_black.color.a = player.dark()
	_daze.visible = battle.onlooker == null and (k.daze > 0.02 or white > 0.01 or k.after > 0.0 or k.lids > 0.0 or k.blur > 0.0004)
	_copy.visible = _daze.visible
	if _daze.visible:
		var m := _daze.material as ShaderMaterial
		for a: Array in [["daze", k.daze], ["blaze", white], ["after", k.after], ["spot", k.spot], ["lids", k.lids], ["blur", k.blur], ["smear", player.thrown * k.smear], ["aspect", size.x / size.y]]: m.set_shader_parameter(a[0], a[1])
	if dt > 0.0: fps = lerpf(fps, Engine.time_scale / dt, 0.05)
	_pick(dt)
	_watch(dt)
	_answer(dt)
	damage.step(dt)
	if _task_t > 0.0 and report.k <= 0.0 and player.dark() <= 0.0: _task_t -= dt
	var in_ := battle.onlooker == null and player.dead < 0.0
	report.what = "keys" if help else "crew" if in_ and result == "" and not bare and Input.is_action_pressed("report") else ""
	report.step(dt)
	if changes != null: changes.step(dt)
	tips.step(dt, changes != null and changes.visible or _task_t > 0.0 or result != "" or not in_ or report.k > 0.0 or bare)
	_end_k = move_toward(_end_k, 1.0 if result != "" else 0.0, dt * 1.6)
	_plan.visible = _up.turret > 0.0 and not bare
	if _plan.visible:
		var side := Report.SQUARE * 330.0 * _u / Report.TALL
		_plan.size = Vector2(side, side)
		_plan.position = Vector2(_inset() + 206 * _u, size.y - 196 * _u) - _plan.size * 0.5
		var m := _plan.material as ShaderMaterial
		m.set_shader_parameter("yaw", battle.own.turret_yaw)
		m.set_shader_parameter("k", smoothstep(0.0, 1.0, _up.turret))
	queue_redraw()
	_over.queue_redraw()


## On a very wide screen the corners are too far from the eye: what comes up there comes nearer.
func _inset() -> float:
	return maxf(0.0, size.x * 0.5 - size.y * 0.96)


func _draw() -> void:
	if battle == null or bare: return
	if battle.onlooker != null:           # outside there are no instruments, only words
		if result != "": _end()
		elif not battle.over:
			if battle.change != null: Letters.shade(self, Vector2(size.x * 0.5, size.y - 44 * _u), Vector2(860, 74) * _u, 0.6)
			Letters.put(self, Vector2(size.x * 0.5, size.y - 36 * _u), "Свои ещё в бою.  %s%s,  Esc — в ангар" % ["U — пересесть в другой танк (%s),  " % battle.change.words() if battle.change != null and battle.change.may() else "", next] if battle.far == null else "Свои ещё в бою.  Esc — выйти из боя", 25 * _u, Letters.INK if battle.change != null else Letters.DIM, false, 1)
		return
	var t := battle.own
	var night := player.dark()
	if player.dead >= 0.0: return         # the dead read nothing: _black lies over everything
	if night > 0.0:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.012, 0.01, 0.01, night))
		Letters.put(self, size * Vector2(0.5, 0.48), _why(t), 38 * _u, Color(Letters.INK, night), true, 1)
	if player.sight and night <= 0.0 and player.seat == Player.Seat.GUNNER: _pedal(t)
	if _hurt > 0.0:
		var e := Color(0.6, 0.06, 0.02, _hurt * 0.4)
		var no := Color(e.r, e.g, e.b, 0)
		var w := size.x * 0.2
		draw_polygon([Vector2.ZERO, Vector2(w, 0), Vector2(w, size.y), Vector2(0, size.y)], [e, no, no, e])
		draw_polygon([Vector2(size.x - w, 0), Vector2(size.x, 0), size, Vector2(size.x - w, size.y)], [no, e, e, no])
	if player.works(): _dot()
	if t.alive() and night <= 0.0 and result == "" and report.k <= 0.0 and not player.chart.on: damage.draw(_u)
	if _up.range > 0.0: _range(smoothstep(0.0, 1.0, _up.range))
	if _up.gear > 0.0: _gear(t, smoothstep(0.0, 1.0, _up.gear))
	if _up.seats > 0.0: _places(smoothstep(0.0, 1.0, _up.seats))
	if _task_t > 0.0 and result == "" and night <= 0.0: _orders()
	if show_fps: Letters.put(self, Vector2(size.x - 28 * _u, 40 * _u), "%d" % int(roundf(fps)), 21 * _u, Letters.DIM, false, 2)
	if result != "": _end()


## What stands in the dark.
func _why(t: Tank) -> String:
	var me: String = Player.ROLES[player.seat]
	if not t.vitals.staffed(me) and t.vitals.moving(me) < 0.0: return "Ты убит: %s" % battle.man(me)
	for s: Dictionary in t.vitals.swaps:
		if s.from == me: return "Пересаживаешься на место: %s. Ещё %d с" % [battle.man(s.to), ceili(t.vitals.swap_left(s))]
	return "Теперь ты %s" % battle.man(me)


## How far the pedal is down: the turret still has this way to go.
func _pedal(t: Tank) -> void:
	var off := wrapf(player.lay.x - t.turret_yaw, -PI, PI)
	if absf(off) <= 0.006: return
	var way := -signf(off)
	for i in 1 + int(absf(off) / Player.LEAD * 3.99):
		var at := size * 0.5 + Vector2(way * (size.y * 0.79 + i * 17 * _u), 0)
		var p := PackedVector2Array([at + Vector2(-way * 6, -13) * _u, at + Vector2(way * 6, 0) * _u, at + Vector2(-way * 6, 13) * _u])
		draw_polyline(p, Color(0, 0, 0, 0.5), 5.0 * _u, true)
		draw_polyline(p, Letters.INK, 2.6 * _u, true)


## The loader's hand: a dot, and what the left button does there.
func _dot() -> void:
	var c := size * 0.5
	var h := player.hands
	var can := h.what != "" and h.what != "none"
	draw_circle(c, (6.0 if can else 4.0) * _u, Color(0, 0, 0, 0.5), true, -1.0, true)
	draw_circle(c, (4.0 if can else 2.4) * _u, Letters.INK, true, -1.0, true)
	if can:
		draw_arc(c, 14 * _u, 0, TAU, 48, Color(0, 0, 0, 0.4), 4.2 * _u, true)
		draw_arc(c, 14 * _u, 0, TAU, 48, Letters.INK, 1.8 * _u, true)
	if h.hint == "": return
	Letters.shade(self, c + Vector2(0, 58 * _u), Vector2(Letters.width(h.hint, 27 * _u) * 0.7 + 80 * _u, 50 * _u), 0.4)
	Letters.put(self, c + Vector2(0, 67 * _u), h.hint, 27 * _u, Letters.INK if can else Letters.DIM, false, 1)


## The number he has turned to, in the black beside the glass.
func _range(k: float) -> void:
	var glass := size.x * 0.5 - size.y * 0.86
	var x := maxf(_inset() + (46.0 + 330.0 * _up.turret) * _u, glass)
	var y := size.y - 58 * _u
	var w := Letters.put(self, Vector2(x, y), str(int(player.mg_hand if player.on_mg else player.hand)), 70 * _u, Color(Letters.INK, k), true)
	Letters.put(self, Vector2(x + w + 12 * _u, y), "м", 34 * _u, Color(Letters.DIM, k * 0.8))
	if player.on_mg: Letters.put(self, Vector2(x, y - 72 * _u), "пулемёт", 27 * _u, Color(Letters.DIM, k * 0.8))
	if int(tips.done.get("rule", 0)) < 1500:                  # frames he has had it before him: half a minute, all told
		tips.done["rule"] = int(tips.done.get("rule", 0)) + 1
		Letters.put(self, Vector2(size.x * 0.5, 122 * _u), RULE[battle.own.id], 25 * _u, Color(Letters.INK, k), false, 1)


func _gear(t: Tank, k: float) -> void:
	var x: float = _inset() + (56.0 + 330.0 * _up.turret) * _u
	var y := size.y - 58 * _u
	var s := "нейтраль" if t.gear == 0 else "%d-я" % t.gear if t.gear > 0 else "назад, %d-я" % -t.gear
	var w := Letters.put(self, Vector2(x, y), s, 56 * _u, Color(Letters.INK, k), true)
	if t.orders.gear > 0 and t.orders.gear != t.gear: Letters.put(self, Vector2(x + w + 16 * _u, y), "рычаг на %d-й" % t.orders.gear, 27 * _u, Color(Letters.DIM, k * 0.8))
	elif always: Letters.put(self, Vector2(x + w + 16 * _u, y), "%d км/ч" % int(roundf(absf(t.speed) * 3.6)), 34 * _u, Color(Letters.DIM, k * 0.8))


## Who sits where, while he changes over.
func _places(k: float) -> void:
	var v := battle.own.vitals
	var px := 29 * _u
	var gap := 44 * _u
	var words: Array = []
	var wide := -gap
	for i in 5:
		var role: String = Player.ROLES[i]
		if not v.crew.has(role): continue
		var how: String = v.gone.get(role, "")
		var here: bool = v.crew[role] > 0.0
		var s := seat_name(battle.own.id, i) + ("" if here else ", пусто" if how == "left" else ", ранен" if how == "down" else ", убит")
		var on := i == player.seat
		words.append([str(i + 1), s, on, Letters.INK if on else Letters.DIM if here else Color(Letters.BAD, 0.8)])
		wide += Letters.width(str(i + 1), px * 0.8) + 9 * _u + Letters.width(s, px, on) + gap
	var x := size.x * 0.5 - wide * 0.5
	Letters.shade(self, Vector2(size.x * 0.5, 60 * _u), Vector2(wide * 0.72, 62 * _u), 0.4 * k)
	for w: Array in words:
		x += Letters.put(self, Vector2(x, 70 * _u), w[0], px * 0.8, Color(Letters.WARM, k * (1.0 if w[2] else 0.75))) + 9 * _u
		x += Letters.put(self, Vector2(x, 70 * _u), w[1], px, Color(w[3], w[3].a * k), w[2]) + gap


func _orders() -> void:
	var a := clampf(_task_t / 1.2, 0.0, 1.0) * clampf((12.0 - _task_t) / 0.6, 0.0, 1.0)
	var rows := Letters.rows(task, 40 * _u, 1150 * _u, true)
	for i in rows.size():
		var y := size.y * 0.2 + i * 52 * _u
		Letters.shade(self, Vector2(size.x * 0.5, y - 14 * _u), Vector2(Letters.width(rows[i], 40 * _u, true) * 0.72 + 90 * _u, 70 * _u), 0.4 * a)
		Letters.put(self, Vector2(size.x * 0.5, y), rows[i], 40 * _u, Color(Letters.INK, a), true, 1)


## How it ended, low over the field: the wreck stands in the middle.
func _end() -> void:
	var k := smoothstep(0.0, 1.0, _end_k)
	var top := size.y * 0.55
	var no := Color(0, 0, 0, 0)
	var dark := Color(0.01, 0.01, 0.012, 0.86 * k)
	draw_polygon([Vector2(0, top), Vector2(size.x, top), Vector2(size.x, size.y * 0.8), Vector2(0, size.y * 0.8)], [no, no, dark, dark])
	draw_rect(Rect2(0, size.y * 0.8, size.x, size.y * 0.2), dark)
	var c := Vector2(size.x * 0.5, size.y * 0.79)
	Letters.put(self, c, result, 92 * _u, Color(Letters.INK, k), true, 1)
	var n := battle.tally
	var said_ := "Подбито %d из %d.  " % [Battle.lost(battle.foes), battle.foes.size()]
	if not battle.friends.is_empty(): said_ += "Своих потеряно %d из %d.  " % [Battle.lost(battle.sides[battle.own.team]), battle.friends.size() + 1]
	said_ += "Выстрелов %d, попаданий %d, пробитий %d.  В нас попали %d.  Бой длился %d:%02d" % [n.shots, n.hits, n.pens, n.taken, int(battle.clock) / 60, int(battle.clock) % 60]
	Letters.put(self, c + Vector2(0, 62) * _u, said_, 28 * _u, Color(Letters.INK, 0.9 * k), false, 1)
	Letters.put(self, Vector2(c.x, size.y - 44 * _u), next + "      " + ("K — повтор      " if not battle.reel.is_empty() else "") + "Esc — в ангар и настройки", 27 * _u, Color(Letters.WARM, k), false, 1)
