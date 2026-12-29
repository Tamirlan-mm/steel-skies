class_name Shock extends RefCounted
## What a blow on the tank does to the man who is played: his ears, his eyes and his hands.
## After what crews told (iremember.ru, the report of Lt Zabel) and what doctors measured:
## a blow far from his head he hardly hears; the high notes go and the rumble stays; the ringing
## comes up after the bang; nobody tells of double pictures or of time slowed down. The ears
## need hours or days in truth: here half a minute, and a little stays till the fight is over.

const WORST := {"ricochet": 0.24, "nonpen": 0.34, "pen": 1.0, "blast": 0.50}     ## how much of the worst loss that was measured
const BLUR := {"ricochet": 0.10, "nonpen": 0.36, "pen": 1.0, "blast": 0.60}
const SOFT := 0.017        ## the worst of it
const DAZE := {"ricochet": 0.05, "nonpen": 0.18, "pen": 0.95, "blast": 0.45}

var ears := 0.0        ## 1: speech is a dull noise without words
var mute := 0.0        ## the second of silence after a round has come in
var ring := 0.0        ## the ringing, under everything else
var daze := 0.0        ## he sways, sees dimly, his hands do not obey
var blaze := 0.0       ## white light, as of a welder's arc held close by
var after := 0.0       ## and what stays of it in the eye
var spot := Vector2(0.5, 0.5)
var lids := 0.0        ## his eyes shut by themselves
var blur := 0.0        ## they do not find the sharpness again at once: how far out it is, in parts of the height of the picture
var smear := 0.0       ## the picture is torn along with the blow that goes through his head, the same measure
var dim := 0.0         ## the lamps: 1 out
var t := 0.0
var _loss := 0.0
var _left := 0.0       ## does not come back before the end of the fight
var _since := 99.0
var _onset := 0.0
var _pierced := false
var _dead := false
var dead_t := 0.0      ## s since he was killed
var _focus := 0.0
var _torn := 0.0
var _used := 0.0       ## the more often, the less he starts
var _dim_t := 0.0


## How loud a blow is to him: 1 beside his head, little at the other end of the tank.
static func close_to(far: float) -> float:
	return clampf(1.25 - far * 0.30, 0.12, 1.0)


## `kind`: "ricochet", "nonpen", "pen", "blast" (high explosive, on the tank or beside it);
## `weight` 1 for a round of 88 mm; `far` m from the place to his head; `out`: his head is in the open.
func blow(kind: String, weight: float, far: float, out: bool) -> void:
	var near := maxf(close_to(far), 0.75 if kind == "pen" else 0.0)
	# the ears of a man behind shut lids are spared most of a burst; the ring of the plates is all within
	var k := minf(1.0, weight * near * ((1.75 if out else 0.8) if kind == "blast" else 0.7 if out else 1.0))
	_loss = minf(1.0, maxf(_loss, WORST[kind] * k) + minf(_loss, WORST[kind] * k) * 0.35)
	_left = minf(0.16, _left + 0.05 * WORST[kind] * k)
	daze = minf(1.0, maxf(daze, DAZE[kind] * k) + daze * 0.2)
	_focus = minf(1.2, maxf(_focus, BLUR[kind] * k) + _focus * 0.25)
	_torn = maxf(_torn, BLUR[kind] * k)
	_since = 0.0
	_pierced = kind == "pen"
	_onset = 0.14 if _pierced else 0.07          # the bang itself always lands on open ears
	if _pierced and not out:
		blaze = 1.0
		after = 1.0
	if k > 0.3: _used += 1.0
	if kind != "blast" and k > 0.35: _dim_t = maxf(_dim_t, {"ricochet": 0.10, "nonpen": 0.5, "pen": 1.6}[kind] * k)


func step(dt: float) -> void:
	t += dt
	_since += dt
	if _dead: dead_t += dt
	_loss = maxf(_left, _loss - dt * ((0.015 + 0.045 * _loss) if not _dead else 0.0 if _since < 1.4 else 0.24))      # in the dark the fight comes back to the ear, from far away
	if _since > _onset: ears = move_toward(ears, _loss, dt * 8.0)
	mute = 0.0 if not _pierced or _since < _onset else 1.0 - smoothstep(0.85, 2.4, _since)
	ring = lerpf(ring, ears, 1.0 - exp(-dt / (1.1 if ears > ring else 0.4)))
	daze = maxf(0.0, daze - dt * (0.03 + 0.16 * daze))
	# the eye hunts for it: nearly there, and lost again
	_focus = maxf(0.0, _focus - dt * (0.035 + 0.20 * _focus))
	_torn *= exp(-dt / 0.10)
	blur = SOFT * _focus * (0.72 + 0.28 * sin(t * 2.6) * sin(t * 1.13 + 0.6)) * (1.0 + 1.6 * exp(-_since / 0.35))
	smear = 0.075 * _torn
	blaze *= exp(-dt / 0.09)
	after = maxf(0.0, after - dt * 0.28)
	# the lids come down within forty thousandths of a second, and less every time
	var hard := clampf(daze * 6.0, 0.0, 1.0) / (1.0 + 0.25 * maxf(0.0, _used - 1.0))
	lids = hard * smoothstep(0.02, 0.05, _since) * (1.0 - smoothstep(0.10, 0.26, _since))
	_dim_t = maxf(0.0, _dim_t - dt)
	# the bulbs lose touch in their sockets and find it again
	dim = move_toward(dim, 1.0 if _dim_t > 0.0 and sin(t * 47.0) + sin(t * 71.0) > -0.9 * minf(1.0, 1.4 - _dim_t) else 0.0, dt * 14.0)


## The slow swaying of a man who has lost his balance: nod, turn, lean, rad.
func sway() -> Vector3:
	return Vector3(sin(t * 2.1) + 0.5 * sin(t * 3.7 + 1.0), sin(t * 1.5 + 0.7) + 0.4 * sin(t * 2.9), sin(t * 1.1 + 2.0)) * Vector3(0.012, 0.015, 0.022) * daze * daze


## It was a round that did it, not the fire or the wounds.
func struck() -> bool:
	return _since < dead_t + 0.1


## The last thing he sees.
func last() -> void:
	_dead = true
	dead_t = 0.0


## The ammunition goes up under him: that is heard through any deafness, and felt in the dark.
func boom() -> void:
	_pierced = false
	mute = 0.0
	_loss = minf(_loss, 0.25)
	ears = minf(ears, 0.25)


## Another man's eyes: he was in the tank as well, but it did not strike him.
func wake() -> void:
	_dead = false
	daze *= 0.35
	_focus = minf(_focus, 0.30)
	blaze = 0.0
	after = 0.0
	lids = 0.0
