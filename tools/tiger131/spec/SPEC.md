# Tiger 131 - one skeleton out of seven area files

Measurement and decisions only; nothing is modelled. Metres. Confidence: H high, M medium, L low.

| File | What it is |
|---|---|
| `spec.py` | All shared numbers, plain constants, in one frame. **It wins over every area file.** |
| `skeleton_overlay.py` | Draws spec.py on the nine solved photos -> `check/skel_*.jpg` |
| `clash_check.py` | 77 fit checks between areas, computed from spec.py |
| `hull.md hull_in.md turret_in.md running.md rear.md engine.md cameras.md` | Detail for each area. Shapes, bolts, colours are still taken from there, **after conversion (section 1)** |

**Read first**
1. **The ground is at z +0.010, not 0.** Build everything in this frame and move the finished root once by -0.010. Never shift single parts.
2. **The turret is not symmetric.** Left cheek turned in 14.5 deg, right cheek 20 deg; the mantlet opening runs from x -0.735 to +0.845.
3. **Left and right suspension differ.** Wheels and discs are on the same planes, but the right arms trail and the left arms lead, so the torsion bars sit at different F.
4. (x, F, z) is left-handed: no naive cross products.

---

## 1. Frame and conversion

x = vehicle left +, F = forward +, z up: the frame of `cameras.json` / `proj.py`. Published drawings enter as F = 0.282 + f, z = z_published + 0.022.

The area files used three different anchors. Add these to their numbers:

| Area file | add to F | add to z |
|---|---|---|
| hull.md | +0.152 | -0.013 |
| hull_in.md | +0.152 | -0.018 |
| rear.md | +0.152 | +0.022 |
| engine.md | +0.152 | +0.022 |
| running.md | 0 | +0.010 for wheels and track; +0.022 for axes fixed in the hull |
| turret_in.md | F = 0.282 + v | z = 1.832 + w (the file itself says 1.843) |
| cameras.md | 0 | 0 |

**Why 0.282 and not 0.130.** With 0.130 the published hull front lands 15 cm behind the photos in every view, and the published wheel stations land 15 cm behind the wheels. With 0.282 hull, wheels, sprocket, idler and turret all fall on the photos at once (cameras.md: 9 photos, high). This is the "15 cm conflict" that hull.md, hull_in.md and turret_in.md each left open.

---

## 2. Old anchors that are now replaced

| Item | Old | New | Evidence | Conf |
|---|---|---|---|---|
| Turret axis F | 0.13 | **0.282** (free fit 0.298) | drawings + 9 photos | H +-0.02 |
| Turret radius | 1.05 | **1.160** out, 1.080 in | published; photos 1.162 | H |
| Turret wall lower edge | 1.855 | **1.832** | seating ring top = roof 1.822 + 0.010 | H |
| Turret roof | 2.660 | **2.647** | published 0.815 wall height | H |
| Gun axis z | 2.228 | **2.215** | published 2.217, measured 2.214 | H |
| Mantlet front F | 1.83 | **1.717** | sight and coax holes in 7 photos | H +-0.02 |
| Hull roof | two levels guessed | **one level 1.822** | roof drawing; photos 1.825 | H |
| Outer wheel plane x | 1.725 | tyre 1.701-1.771, lip **1.783** | wheel spacing drawing; photo 1.769 for the steel edge | M-H |

---

## 3. Disagreements between areas and how each was settled

### 3.1 Hull roof against turret underside
Turret 1.843-1.855, roof 1.822-1.840 in the different files. The survey gives the seating ring 10 mm above the roof and the turret wall standing on it. **Roof 1.822, turret 1.832.** H. The front underside is cut up by 0.105 ahead of about v 0.73, so it clears the hatch lids by 85 mm.

### 3.2 Driver plate foot
Photos read z 1.455, the drawing gives 1.442. The photos show the top of the weld bead in that corner. **Plate foot 1.442; model the bead on top.** H.

### 3.3 Sprocket against the nose
Sprocket (2.900, 0.814): 60 photo readings and the published position agree to a few mm. running.md's track file had 0.785, fitted with a level hull; **0.814 kept.** H. Tooth tip F 3.336, tow plate front 3.412: 76 mm behind it. The track on the sprocket (outer radius 0.494) stays 62 mm under the front mudguard.

### 3.4 Wheel height
Axles read 0.521, 0.514, 0.506, 0.499 from front to rear: the hull stands 0.4 deg nose-down on its wheels. **One level axle height 0.510** (their mean) and a level hull; error at the ends 11 mm. H.
Ground = 0.510 - 0.400 - 0.100 = 0.010. Read directly on the floor: 0.0215 +-0.015.

### 3.5 Wheel planes
Drawing: outer lip 1.783. Photos put the whole wheel set 10-18 mm further inboard. That is inside the 0.55 % scale uncertainty of the photos, so **the drawing is kept.** M-H.

### 3.6 Crew hatch opening
hull_in.md read "510 clear" from the drawing; that is the TOP diameter of the lid (560 at the bottom, 45 deg edge). The lid lies on the roof, so the hole must be smaller. hull.md's photo ratio gives 0.41, the drawing's inner relief 0.44. **Lid 0.560 / 0.510 / 30 mm thick on the roof; hole diameter 0.45 +-0.04.** M-L.

### 3.7 Items placed differently by two files

| Item | Values | Re-measured | Settled |
|---|---|---|---|
| Hull MG ball x | hull.md -0.546, hull_in.md -0.608 | dome base on the plate: -0.550, -0.560, -0.556, -0.558 (01/08, 04, 06, big) | **-0.555, z 1.632** H. hull_in.md rejected |
| Right-hand cross F | 0.437 from symmetry, cameras.md 0.305 | on the plate itself in big: 0.432, z 1.662 | **0.432** H. The 0.305 came from a free x |
| Antenna foot x | hull.md -1.440, rear.md -1.360 | sight line in big passes through (-1.44, -0.62) | **-1.440, -0.640** M |
| Antenna tube | rear.md x -1.48, 70 mm (03/22) | big: x about -1.54, 14.5 px = 50 mm | **x -1.540, 50 mm** M-H |
| Idler | running.md (-2.047, 0.591) | cap circle in 01/09 + 01/10 | **(-2.031, 0.587)** H |

### 3.8 Muzzle, breech and recoil
- Muzzle: turret_in.md 5.26, cameras.md 5.29-5.33 ahead of an axis at 0.298. Rings drawn at 5.28 and 5.33 on the photos: 5.33 falls on the bore in 01/10, 5.28 is about 45 mm short; 01/09 agrees in height. The barrel steps agree within a few cm. **v 5.320, F 5.602, +-0.04.** M
- Breech: gun length 5.316 is published, so the breech rear face is at **v +0.004**. turret_in.md's -0.15 came from a 400 px film scan and is the outlier. M
- Recoil 0.58 is a usual figure, not a source for this gun: L. Breech then reaches v -0.576. The guard's cross bar reads v -0.62 +-0.06 in 03/18, **set to -0.630**: 54 mm of air. The turret rear wall (inner face -1.080) is another 0.45 m back. **No conflict with the wall.**

### 3.9 Firewall
hull_in.md f -1.030, engine.md f -0.998, three drawings 0.994-1.003. **Front face F -0.718, rear -0.728.** H +-0.005.
engine.md says the recess is "130 deep into the crew side". Both the drawing and 03/21 show the opposite: **it goes rearward**, panel front at F -0.858. The engine front (F -0.878) clears that panel by 12 mm and the clutch collar passes the hole of radius 0.215.

### 3.10 Turret platform against bins, batteries and torsion bars
- Platform top: 1.054 in turret_in.md and 1.063 in hull_in.md look different, but converted they are 1.043 and 1.045. Published: 0.528 above the hull floor. **1.045.** H
- Floor bins 0.717-0.957, torsion bar tops 0.640: 77 mm between them. Platform ribs down to 1.000: 43 mm over the bins.
- Battery bolts: the survey's own height (1.007) touches the ribs. **Bolts cut 12 mm to 0.995**; tray unchanged. Invisible under the floor.
- Side boxes E-H were given |x| 0.72-0.90 as "free space"; that cuts into the platform rim (0.730). **Inner side moved to 0.745.** L

### 3.11 Sponson floor and ammunition
- The floor is one 25 mm plate, rising forward at a constant slope. The edge of the side plate goes level from F 2.145 on, the floor inside keeps climbing to 1.382 at the front plate. The bin K drawing confirms this within 5 mm. M-H
- Racks: 0.58 wide, 1.04 long, longest round 0.932: fits. **Height decides the layout**: 4 layers of 0.112 case rims need 0.448; the front racks have 0.478. The rack bottom therefore starts at 1.312 in front and 1.241 at the rear, on feet that follow the slope.
- The rim diameter 0.112 is the usual figure for the 88 x 571 R case; I found no page that states it. M
- Bin K fits exactly: 3 mm to the driver plate, 0 to the side plate.

### 3.12 Engine against deck, walls and floor
- Engine top 1.764, underside of the hatch frame 1.737: the engine reaches 27 mm **into** the frame opening. It fits because the opening is 1.016 wide and the engine 1.000: 8 mm per side. The hatch itself is about 33 mm above.
- Rear: 0.22 m at the top. The lower rear corner of the engine BOX would cut the sloped lower rear plate by 44 mm. The real engine does not fill that corner; **do not build a square lower rear end.**
- The fording tube (x -0.178, F -2.312) hits the leaning rear wall below about z 1.68 if it is drawn vertical. **Lean the lower part 9 deg with the wall.** Between wall and engine box there are about 13 cm at z 1.2, the tube is 12.5 cm thick.

### 3.13 Radiators and upper fuel tanks
- Radiator height 0.632 is published, the room is 0.626 high (floor 1.171, roof underside 1.797). **0.620 used, 12 mm off the feet.** M
- engine.md's base height (1.192 after conversion) ignores the slope of the floor. Tank base now 1.208 on the floor at its front, falling 24 mm to the rear; F -0.733 to -1.453. M

### 3.14 Smaller points
- Left skirt front corner is bent up 5 cm: 1.394 against 1.342 on the right. Model it; it is visible in 01/09.
- Exhaust x: 0.376 and 0.377. 0.376 kept.
- Tow cable: 28-30 mm measured, 32 published. Use 30.
- Paint line in the hull: the lower side of the weld bead on the sponson floor edge, about 12 mm under the floor surface; 1.212 on the firewall.
- Track: 96 published links close the measured loop with a chord of 0.12988 (nominal 0.130). All 23 measured top pins lie within 11 mm.

---

## 4. Overlay check (all nine pictures viewed, 1:1 and zoomed)

| Picture | Result |
|---|---|
| `skel_01_09`, `skel_01_10` | Hull, skirts, 16 bolts, cross, wheels, track pins, sprocket, idler, mantlet, holes, cupola on their lines within a few px (under 1 cm). Muzzle: on the bore in 10; about 9 px sideways in 09 |
| `skel_01_13` | Good. Pins at the sprocket sit between the photo's pins: only the running position of the track. Turret bin rear edge about 1.5 cm short (lid rim) |
| `skel_big` | Good, including MG ball, visor, sights, muzzle, antenna. Bin side edge 1.3 cm out. Wheels are drawn pitched because the tank is moving |
| `skel_01_05`, `skel_01_08` | Good. Muzzle still 20-30 px off: see below |
| `skel_01_04` | Hull front and turret good. Cupola top edge 2.5 cm high, muzzle far off |
| `skel_01_06` | Front good; side items weak, this photo has little depth |
| `skel_04_12` | Rear plate, starter port, bolts, mudguard lip, skirt good. Wheels and track about 40 px off: suspension unloaded during the refit. Not used for wheels |

**Over 2 cm and not fixed, on purpose:** the muzzle in 01/04, 05, 08 and the cupola top in 01/04. Both lie outside the area where those lenses were solved (cameras.md); the same parts agree within about 1 cm in the better photos. The cupola as a whole may sit 5-15 mm further forward and left than drawn; published and measured positions differ by that much, and I took the middle.

Changed because of this check: muzzle 5.290 -> 5.320, breech and guard with it.

---

## 5. Fit check

`clash_check.py`: 77 checks, no clash. The first run found four, now corrected: front racks through the sponson floor, battery bolts, side boxes, upper tank against the firewall. Tightest places, so nobody "tidies" them away:

| Place | Gap |
|---|---|
| Bin K to side plate / to driver plate | 0 / 3 mm |
| Radiator to roof, floor, walls | 2-3 mm |
| Clutch collar in the firewall hole | 2 mm all round |
| Platform ribs over battery bolts | 5 mm |
| Racks to armour, roof, brace, firewall | 4-7 mm |
| Engine in the hatch frame | 8 mm per side |
| Turret wall over the roof | 10 mm |
| Engine to recess panel | 12 mm |
| Platform rim to side boxes | 15 mm |
| Crew hatch lid to the turret corner while turning | 74 mm |

Two lines in the output are negative by design (engine top inside the frame, engine box corner), see 3.12.

---

## 6. What is still unknown

**Affects shape or movement**
1. Muzzle +-0.04 and therefore breech +-0.05; true recoil length; breech width (0.32 is an estimate).
2. Free turret axis fit 0.298 against 0.282: 16 mm unexplained.
3. Lengthwise scale of the photos against the drawings: 0.55 %. Drawings were trusted.
4. Hatch hole diameter +-0.04; seat and seal never visible.
5. Idler tread x (1.220-1.400) is an estimate. No photo shows the outside of a complete swing arm.
6. Right-hand track path: assumed equal to the left. True link count: 94 +-1 counted, 96 published.
7. Gearbox and steering unit outer size; propeller shaft; the three pedals; upper ends of the brake levers.
8. Side boxes E-H: length and height; closed rack covers; exact place of the radio rack.
9. Lower fuel tanks: sizes known, place L. Upper tanks and radiators: place derived.
10. True height over the ground: +-15 mm.

**Affects looks only**
11. Nose plate behind the spare tracks; belly joints and drains.
12. Left cleaning rods and roof tools today; rear end of the antenna tube.
13. Engine underside; clutch housing joint; present state of radiators, fans and tanks.
14. Commander's shield size; cupola ring and pointer; TZF 9b body (03/26 shows another type, do not copy it).
15. All colours: averaged from uncalibrated photos. No grey card anywhere.

Longer lists stand at the end of each area file.

---

## 7. Corrections after the adversarial review (these win over everything above; spec.py already has them)
- The cap at x -0.180, F -2.313 is the screwed **air-intake** cap (right). The **snorkel cover** is a larger dome at x +0.190, F -2.263, r 0.1605 (left).
- `MANTLET_OUTLINE` is the outside of the mantlet casting, never a hole in the turret front.
- hull.md: shift z by -0.013 only for its published numbers. Its photo-measured [M] heights fit as they are at the front and middle (0), falling to -0.013 at the rear plate.
- Visor 13 mm higher, jack block top z 1.931.
- Firewall recess panel stands on the hull floor (z 0.517); openings in `RECESS_HOLES` (hull_in.md section 9 has them too small and shifted).
- Side boxes E-H reach down to z 0.720. Bin J and the left floor bin are stepped (two boxes each). U-beam top z 1.007.
- Roof fan: 0.326 is the outside ring; inside flange radius 0.12, 6 nuts on radius 0.11.
- Breech ring: the case mouth and the wedge slot are ONE keyhole-shaped opening, open at the rear and the top: round flared mouth 0.19-0.20 wide, a narrower channel 0.11-0.13 wide going up through the top face; two rounded horns remain left and right. No bridge of metal over the case path.
- Smoke launchers (both turret cheeks) exist in 01/05 and 01/10 and in the trial piece; measure their place from those photos.
