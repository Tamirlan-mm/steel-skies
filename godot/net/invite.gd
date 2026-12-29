class_name Invite extends RefCounted
## The way to the host's game in twelve letters that can be read over the telephone: four bytes of the address, two of
## the port, one and a half that show a slip of the finger. No 0 and O, no 1, I and L.

const LETTERS := "23456789ABCDEFGHJKMNPQRSTUVWXYZ"     ## 31, a prime: any one wrong letter shows
const LONG := 12
const TWINS := ["АВСЕНКМРТХУ", "ABCEHKMPTXY"]       ## letters of a Russian keyboard that look like those


## "" if it is no address of the kind.
static func write(address: String, port: int) -> String:
	var q := address.split(".")
	if q.size() != 4 or port < 1 or port > 65535: return ""
	var n := 0
	for s in q:
		if not s.is_valid_int() or int(s) < 0 or int(s) > 255: return ""
		n = n << 8 | int(s)
	n = n << 16 | port
	var digits: Array[int] = []
	for i in LONG - 2:
		digits.append(n % 31)
		n /= 31
	for c in _check(digits): digits.append(c)
	var out := ""
	for i in LONG:
		if i > 0 and i % 4 == 0: out += "-"
		out += LETTERS[digits[i]]
	return out


static func _check(digits: Array[int]) -> Array[int]:
	var a := 7
	var b := 3
	for i in LONG - 2:
		a = (a + digits[i] * (i + 2)) % 31
		b = (b * 11 + digits[i]) % 31
	return [a, b]


## {address, port}, or {} if it is no invitation, or one with a slip in it.
static func read(code: String) -> Dictionary:
	var digits: Array[int] = []
	code = code.to_upper()
	for i in TWINS[0].length(): code = code.replace(TWINS[0][i], TWINS[1][i])
	for c in code:
		if c in "- \t\n\r": continue
		var i := LETTERS.find(c)
		if i < 0: return {}
		digits.append(i)
	if digits.size() != LONG: return {}
	var c := _check(digits)
	if digits[LONG - 2] != c[0] or digits[LONG - 1] != c[1]: return {}
	var n := 0
	for i in range(LONG - 3, -1, -1): n = n * 31 + digits[i]
	var port := n & 0xffff
	n >>= 16
	if port == 0 or n > 0xffffffff: return {}
	return {"address": "%d.%d.%d.%d" % [n >> 24 & 255, n >> 16 & 255, n >> 8 & 255, n & 255], "port": port}


## Whatever somebody has typed or pasted: a code, an address, an address with its port. {} if it is neither.
static func any(text: String) -> Dictionary:
	text = text.strip_edges()
	var got := read(text)
	if not got.is_empty(): return got
	if " " in text or text == "": return {}
	var port := Link.PORT
	var host := text
	if text.begins_with("["):                  # [an IPv6 address]:port
		var end := text.find("]")
		if end < 0: return {}
		host = text.substr(1, end - 1)
		if text.length() > end + 2: port = int(text.substr(end + 2))
	elif text.count(":") == 1:
		host = text.get_slice(":", 0)
		if not text.get_slice(":", 1).is_valid_int(): return {}
		port = int(text.get_slice(":", 1))
	if port < 1 or port > 65535 or host == "": return {}
	if not host.is_valid_ip_address() and ("." not in host and host != "localhost" or host.is_valid_float() or RegEx.create_from_string("^[A-Za-z0-9.-]+$").search(host) == null): return {}
	if not host.is_valid_ip_address() and RegEx.create_from_string("^[0-9.]+$").search(host) != null: return {}
	return {"address": host, "port": port}
