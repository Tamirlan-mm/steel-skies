class_name Tongue extends RefCounted
## The second language. The game is written in Russian; what the player reads goes through say() on its way
## to the paper or the screen, and comes out in English if he has chosen that. The words are in
## data/words_en.json. What is not in there stays Russian: tests/words_en.gd lists it.
##
## How a text is found, the first that fits: the whole of it; one with places in it ("Осталось %d"), what stands
## there being put into English by itself; the same without the marks and numbers at its ends; its parts, cut at
## full stops, colons, commas. Capitals, ё and the kind of quotation marks make no difference.

const FILE := "res://data/words_en.json"
const RU := 0
const EN := 1
## Where a text may be cut, and what stands there in English.
const SEAMS := [["\n\n", "\n\n"], ["\n", "\n"], ["   ·   ", "   ·   "], ["      ", "      "], [".  ", ".  "], [". ", ". "], ["! ", "! "], ["? ", "? "], [" — ", " — "], ["; ", "; "], [": ", ": "], [", ", ", "], [" (", " ("], [" и ", " and "], ["  ", "  "]]
const MARKS := " .,:;!?…()-–—\"«»\n\t"
const MOST := 6000                 ## answers kept: numbers go on changing

static var to := RU                ## what the player reads now
static var heard := Callable()     ## a test may listen: gets what went in and what came out

static var _words := {}            ## the text as _plain() has it -> [the Russian, the English]
static var _forms: Array[Form] = []
static var _stays := {}
static var _known := {}
static var _letter: RegEx
static var _comma: RegEx


## A text with places in it.
class Form:
	var re: RegEx
	var part := ""                 ## the longest piece of plain text in it
	var weight := 0
	var russian := ""
	var out: Array = []            ## text, or the number of a place, or [for one, for many]


## What the player reads for a Russian text.
static func say(s: String) -> String:
	if to == RU or s == "":
		if heard.is_valid(): heard.call(s, s)
		return s
	var out: String = _find(s)[0]
	if heard.is_valid(): heard.call(s, out)
	return out


## The same for a word that means another thing in this place: "tips|нет" goes before "нет".
static func of(where: String, s: String) -> String:
	if to == RU: return say(s)
	_open()
	return _words[where + "|" + _plain(s)][1] if _words.has(where + "|" + _plain(s)) else say(s)


## The same, but only if all of it is known: a name somebody has given himself stays as it is.
static func sure(s: String) -> String: return say(s) if to == RU or knows(s) else s


static func all(list: PackedStringArray) -> PackedStringArray:
	if to == RU: return list
	var out := PackedStringArray()
	for s: String in list: out.append(say(s))
	return out


## As a typewriter of the time can write it.
static func typed(s: String) -> String:
	if to == RU: return say(s)
	s = say(s)
	for a: Array in [["“", "\""], ["”", "\""], ["’", "'"], ["—", "-"], ["–", "-"], ["…", "..."]]: s = s.replace(a[0], a[1])
	return s


static func has_russian(s: String) -> bool:
	if _letter == null: _letter = RegEx.create_from_string("[А-яЁё]")
	return _letter.search(s) != null


## Is there English for all of it, or shall it stay as it is?
static func knows(s: String) -> bool:
	return not has_russian(s) or _find(s)[1]


## Is it meant to stay Russian, and why? "" if not.
static func stays(s: String) -> String:
	_open()
	return _stays.get(_plain(s), "")


## Does a piece of a text that is glued together stand in one of the keys?
static func part_of_key(s: String) -> bool:
	_open()
	var p := _plain(s)
	for k: String in _words: if p in k: return true
	return false


# ---- how it is found

## [the English, whether all of it was found]
static func _find(s: String) -> Array:
	if _known.has(s): return _known[s]
	_open()
	var out := _look(s) if has_russian(s) else [_points(s), true]
	if _known.size() > MOST: _known.clear()
	_known[s] = out
	return out


## 0,5 is 0.5 in English.
static func _points(s: String) -> String: return _comma.sub(s, "$1.$2", true)


static func _look(s: String) -> Array:
	var p := _plain(s)
	if _stays.has(p): return [s, true]
	if _words.has(p): return [_like(s, _words[p][0], _words[p][1]), true]
	var half: Array = []
	for f: Form in _forms:
		if not f.part in p: continue
		var m := f.re.search(p)
		if m == null or _over(m): continue
		var got := _fill(f, m, s)
		if got[1]: return got
		if half.is_empty(): half = got
	if s.length() > 2 and s[0] == "«" and s[-1] == "»":
		var got := _find(s.substr(1, s.length() - 2))
		if got[1]: return ["“" + got[0] + "”", true]
	# without what stands at its ends
	for ends: String in [MARKS, MARKS + "0123456789°"]:
		var a := 0
		var b := s.length()
		while a < b and s[a] in ends: a += 1
		while b > a and s[b - 1] in ends: b -= 1
		if b - a == s.length(): continue
		var got := _find(s.substr(a, b - a))
		if got[1]: return [_marks(s.left(a)) + got[0] + _marks(s.substr(b)), true]
	for c: Array in SEAMS:
		if not c[0] in s: continue
		var whole := true
		var parts := PackedStringArray()
		for q: String in s.split(c[0], true, 1):
			var got := _find(q)
			whole = whole and got[1]
			parts.append(got[0])
		var one := [(c[1] as String).join(parts), whole]
		if whole: return one
		if half.is_empty(): half = one
	return half if not half.is_empty() else [s, false]


## A place takes no more than one sentence.
static func _over(m: RegExMatch) -> bool:
	for q: String in m.strings.slice(1): if ". " in q or "! " in q or "? " in q or "\n" in q: return true
	return false


## The marks at the ends of a text, as English has them.
static func _marks(s: String) -> String: return _points(s.replace("«", "“").replace("»", "”"))


static func _fill(f: Form, m: RegExMatch, s: String) -> Array:
	var got := PackedStringArray()
	var whole := true
	for i in range(1, m.get_group_count() + 1):
		var q := _find(s.substr(m.get_start(i), m.get_end(i) - m.get_start(i)))
		got.append(q[0])
		whole = whole and q[1]
	var out := ""
	var many := false
	for x: Variant in f.out:
		if x is int:
			out += got[x] if x < got.size() else ""
			if x < got.size() and got[x].strip_edges().is_valid_int(): many = absi(int(got[x])) != 1
		elif x is Array: out += x[1 if many else 0]
		else: out += x
	return [_like(s, f.russian, out), whole]


## With the capitals of the text it stands for.
static func _like(s: String, russian: String, english: String) -> String:
	if s.length() > 2 and s == s.to_upper() and russian != russian.to_upper(): return english.to_upper()
	var a := _first(s)
	var b := _first(russian)
	var e := _first(english)
	if a == "" or e == "": return english
	if a != a.to_lower() and e == e.to_lower(): return _with(english, e.to_upper())
	if a == a.to_lower() and b != b.to_lower() and e != e.to_lower() and not RegEx.create_from_string("^\\W*(I\\b|Tiger|[A-Z][A-Z0-9-])").search(english): return _with(english, e.to_lower())
	return english


## The first letter, if nothing but marks stands before it.
static func _first(s: String) -> String:
	for c: String in s:
		if c.to_lower() != c.to_upper(): return c
		if not c in "\"«“( ": return ""
	return ""


static func _with(s: String, first: String) -> String:
	for i in s.length(): if s[i].to_lower() != s[i].to_upper(): return s.left(i) + first + s.substr(i + 1)
	return s


## Every letter for one letter, so that places can be cut out of the text itself.
static func _plain(s: String) -> String:
	s = s.to_lower()
	for a: Array in [["ё", "е"], ["«", "\""], ["»", "\""], ["—", "-"], ["–", "-"], ["\u00a0", " "]]: s = s.replace(a[0], a[1])
	return s


# ---- the book

static func _open() -> void:
	if not _words.is_empty(): return
	_comma = RegEx.create_from_string("(\\d),(\\d)")
	var book: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	for part: String in book:
		var page: Dictionary = book[part]
		if part == "stays":
			for k: String in page: _stays[_plain(k)] = page[k]
			continue
		for k: String in page:
			var at := k.find("|")
			_words[k.left(at + 1) + _plain(k.substr(at + 1))] = [k.substr(at + 1), page[k]]
			if "%" in k: _forms.append(_form(k, page[k]))
	# what a frightened man cries has its English beside it
	for c: Array in JSON.parse_string(FileAccess.get_file_as_string("res://data/cries.json")).values():
		for q: Array in c[1]: _words[_plain(q[2])] = [q[2], q[3]]
	_forms.sort_custom(func(a: Form, b: Form) -> bool: return a.weight > b.weight)


static func _form(k: String, english: String) -> Form:
	var f := Form.new()
	f.russian = k
	var place := RegEx.create_from_string("%%|%[-+0-9.]*([sdf])")
	var p := _plain(k)
	var re := "(?s)^"
	var from := 0
	var piece := ""
	var took := func(text: String) -> String:
		f.weight += text.length()
		if text.length() > f.part.length(): f.part = text
		return text
	for m: RegExMatch in place.search_all(p):
		piece += p.substr(from, m.get_start() - from)
		from = m.get_end()
		if m.get_string() == "%%":
			piece += "%"
			continue
		re += _safe(took.call(piece)) + {"s": "(.+?)", "d": "\\s*(-?\\d+)", "f": "\\s*(-?[\\d.,]+)"}[m.get_string(1)]
		piece = ""
	piece += p.substr(from)
	f.re = RegEx.create_from_string(re + _safe(took.call(piece)) + "$")
	# %s in their order, or {1} {2}; {s} and {man|men} go by the number before them
	from = 0
	var n := 0
	for m: RegExMatch in RegEx.create_from_string("%%|%[-+0-9.]*[sdf]|\\{([^{}]*)\\}").search_all(english):
		f.out.append(english.substr(from, m.get_start() - from))
		from = m.get_end()
		var what := m.get_string(1)
		if m.get_string() == "%%": f.out.append("%")
		elif what == "":
			f.out.append(n)
			n += 1
		elif what.is_valid_int(): f.out.append(int(what) - 1)
		elif "|" in what: f.out.append([what.get_slice("|", 0), what.get_slice("|", 1)])
		else: f.out.append(["", what])
	f.out.append(english.substr(from))
	return f


static func _safe(s: String) -> String:
	var out := ""
	for c: String in s: out += "\\" + c if c in "\\^$.|?*+()[]{}/-#" else c
	return out
