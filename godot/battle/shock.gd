class_name Shock extends RefCounted
## What a blow on the tank does to the man who is played: his ears, his eyes and his hands.
## After what crews told (iremember.ru, the report of Lt Zabel) and what doctors measured:
## a blow far from his head he hardly hears; the high notes go and the rumble stays; the ringing
## comes up after the bang; nobody tells of double pictures or of time slowed down. The ears
## need hours or days in truth: here half a minute, and a little stays till the fight is over.

const WORST := {"ricochet": 0.24, "nonpen": 0.34, "pen": 1.0, "blast": 0.50}     ## how much of the worst loss that was measured
const DAZE := {"ricochet": 0.05, "nonpen": 0.18, "pen": 0.95, "blast": 0.45}

var ears := 0.0        ## 1: speech is a dull noise without words
var mute := 0.0        ## the second of silence after a round has come in
var ring := 0.0        ## the ringing, under everything else
var daze := 0.0        ## he sways, sees dimly, his hands do not obey
var blaze := 0.0       ## white light, as of a welder's arc held close by
var after := 0.0       ## and what stays of it in the eye
var spot := Vector2(0.5, 0.5)
var lids := 0.0        ## his eyes shut by themselves
var dim := 0.0         ## the lamps: 1 out
var t := 0.0
var _loss := 0.0
var _left := 0.0       ## does not come back before the end of the fight
var _since := 99.0
var _onset := 0.0
var _pierced := false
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
	_loss = maxf(_left, _loss - dt * (0.015 + 0.045 * _loss))
	if _since > _onset: ears = move_toward(ears, _loss, dt * 8.0)
	mute = 0.0 if not _pierced or _since < _onset else 1.0 - smoothstep(0.85, 2.4, _since)
	ring = lerpf(ring, ears, 1.0 - exp(-dt / (1.1 if ears > ring else 0.4)))
	daze = maxf(0.0, daze - dt * (0.03 + 0.16 * daze))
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
