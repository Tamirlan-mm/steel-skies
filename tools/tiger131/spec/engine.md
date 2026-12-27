# Tiger 131: ENGINE AND ENGINE BAY, modelling spec

Vehicle: Pz.Kpfw. VI Ausf. H/E, chassis 250122, turret number 131, as restored at Bovington.
Target state: the bay as photographed in photo 10 (2013) with the engine shown on a pallet in photo 05 (2006). Units are metres unless "mm" is written.

## 0. Read this first

### 0.1 Frame and datum
- Our frame: x = vehicle LEFT positive, F = forward positive, z = up, ground = 0. Turret axis x = 0, F = +0.13.
- All bay numbers below are tied to the PUBLISHED hull drawing datum: **hull roof top plane z = 1.800, turret axis F = 0.13**. Conversion used: F = 0.13 - d, d = published distance behind the turret axis.
- The hull already fitted to photos sits slightly off the published drawings (front plate top fitted 1.880 against 1.855 nominal, gun axis 2.228 against 2.195, front plate F 2.618 against about 2.41, road wheels about +0.15 in F). So: **build the bay and engine as one group with origin at (0, 0.13, roof top), then move that group by the one (dF, dz) that the hull modeller uses for the rear deck.** Do not move parts individually.
- Internal consistency is better than absolute position: relative positions of parts inside the bay are good to about 15 to 25 mm, small parts to about 10 mm.

### 0.2 Left, right, front, rear (proven, do not swap)
- Cast word **"RECHTS" is on the bank at vehicle LEFT (x > 0)**; cast word **"LINKS" is on the bank at vehicle RIGHT (x < 0)**. The names fit a viewer standing at the flywheel (tank front) end and looking rearward, so they are the reverse of vehicle left and right.
- **Flywheel and clutch end faces the FRONT of the tank** (toward the crew). Magnetos, fan-drive case, vibration damper and coolant outlets are at the REAR.
- Oil tank, dipstick, starters: vehicle RIGHT side. Generator and oil filter/cooler drums: vehicle LEFT side.
- In photo 10, image left = vehicle front, image top = vehicle right, image bottom = vehicle left. In photo 15 the camera looks rearward, so image left = vehicle right.

### 0.3 Which photo is which engine
| Photo | What it really is | Use |
|---|---|---|
| 04/10 (5184x3456, 2013) | Tiger 131, bay complete, current black engine | **Main reference for everything seen through the hatch** |
| 04/05 (3504x2336, 2006) | The HL 230 now in 131, on a pallet, LINKS side | **Main reference for engine side and front** |
| 04/06 (3357x2161), 04/07 (3344x2169), 04/09 | HL 230 on a test stand, painted grey, before the 2006 black finish; exhaust shrouds off | Shapes of front and rear end, bare exhaust manifolds. Not the colours |
| 04/15 (3384x2174), 04/04 | 131 about 2003, blue-grey engine, black flat museum fan-drive boxes | Rear wall, vertical tube, fans, radiator. **Its two black boxes and its silicone hoses are obsolete** |
| 04/11, 04/12, 04/14 | 131 stripped: empty bay, new petrol tank, removed hatch | Bay walls, tank, hatch top |
| 04/13, 04/16, 04/17 | Spare HL 230 block and parts in the shop | Block, starter layout |
| 04/08 (1600x1067, 2016) | Engine lift, looking rearward | Confirms layout after 2013 |
| 04/03, 01/11 | Sectioned **HL 210 P45**, on a museum stand | The ORIGINAL engine of 131. **Not in the tank.** Do not copy it into the bay |
| 04/02 | Labelled Bovington HL 230 but it is another vehicle (casemate hull) | Same engine type only: intake manifold and carburettor tops |
| 04/01 | HL 230 at Sinsheim, not 131 | Same engine type only: exhaust pipe, generator clamps |

### 0.4 HL 230, not HL 210
Tiger 131 was built with the Maybach HL 210 P45 (21 L). That engine was sectioned and is on display. The tank now runs with a **Maybach HL 230 P45** (23.1 L), rebuilt on another block and first run in 2006. Everything in photos 05 and 10 is HL 230: two large round filters in tandem, cast "LINKS/RECHTS" covers, two separate magnetos on a high case. Consequences in the bay: the deck crossbar underside is cut back 15 mm, and the fan drive is the HL 230 type (small gearbox on each side wall), not the HL 210 type.
Sources: https://tankmuseum.org/article/tiger-engine , https://en.wikipedia.org/wiki/Tiger_131 , https://tiger1.info/EN/Rear-deck-support.html . Confidence: high.

### 0.5 How numbers were obtained
- **P** = published figure (URL given). Most come from David Byrden's survey of vehicle 250122 on tiger1.info, so they are for this very tank.
- **M** = measured in a photo with a fitted camera. Photo 10 was solved on 12 deck bolts with published pitches (residual 1 to 10 px of 5184; the 4 frame-corner points fit worse, 13 to 42 px, that is 4 to 13 mm). Photos 05, 07 and 06 were then solved on engine features (typical residual 1 to 7 px, worst 16 px). Points seen in two photos were triangulated; ray gaps were 1 to 33 mm.
- Photos 05, 06 and 07 lean on photo 10 and on the published filter and crank figures. They are not independent of them.
- **E** = estimate. Never treat E as measured.
- Fitted cameras, if you want to re-project: section 14.

---

## 1. Bay envelope

### 1.1 Openings and frame (the hatch frame bolted under the roof)
| Item | Value | Src | Conf |
|---|---|---|---|
| Frame top plane | z 1.775 (25 mm below roof top) | P [RDS] | high |
| Frame depth | 60 mm, bottom z 1.715 | P | high |
| Clear opening | 1.016 wide (x -0.508 to +0.508), 1.067 long (F -1.083 to -2.150) | P | high |
| Opening corners | 45 degree chamfer, 70 mm legs | P, seen in photo 10 | high |
| Front edge of frame | F -1.023, front lip 15 mm thick | P | high |
| Outer half width | 0.568 | P | high |
| Removable crossbar | F -2.150 to -2.250, x full width: 15 mm plate on a hollow spar 70 wide, 60 deep, underside cut 15 mm for the HL 230 | P | high |
| Rear opening | F -2.250 to -2.525, 1.016 wide | P | high |
| Rubber seal | black strip in a gutter all round, about 15 wide, stands about 5 proud | M photo 10 | medium |

Section of frame from outside to inside, photo 10: roof plate edge (bare, dusty tan) / 10 to 15 mm flat grey lip / black rubber / grey inner lip / vertical 8 mm side wall. Front corners show bright weld beads where the chamfer plates meet the sides.
Source [RDS]: https://tiger1.info/EN/Rear-deck-support.html . Best: photo 10 [259,103,1088,3214] (front edge and corners), photo 10 [3991,103,4406,3343] (rear crossbar and seal).

### 1.2 Roof-to-frame bolts (visible around the open hatch)
Row at x +/-0.556, first bolt 0.074 behind the frame front edge (F -1.097), then pitches 140, 140, 140, 140, 50, then a gap of 320 (285 after the lock was moved), 187, 115, 115, 115. Socket-head bolts, head about 28 mm, hex socket, set in 45 mm ground-out recesses, sockets packed with pale dust. P [RDS] plus photo 10. Conf: pitches high, start point medium. Bolts 1 to 6 are at F -1.097, -1.237, -1.377, -1.517, -1.657, -1.707.
Best: photo 10 [1000,0,2900,160], photo 10 [300,3150,2650,3456].

### 1.3 Walls and floor
| Item | Value | Src | Conf |
|---|---|---|---|
| Side walls of upper bay (between engine and radiator rooms) | engine face x +/-0.558, outer face +/-0.566, 8 mm plate, from z about 1.17 up to the frame | P [RDS] | high; lower edge medium |
| Lower bay below the sponson rooms | widens to x +/-0.900 | P [HD] | high |
| Floor inner face | z 0.495 | P [HD] | high |
| Rear wall inner face | plane at 9 degrees: F = -2.362 - 0.1576 x (z - 0.627). Gives F -2.543 at z 1.775, -2.440 at z 1.12. Plate 80 mm | P [HD] | high |
| Lower rear plate | 60 mm at 40 degrees; floor ends at F -2.203 | P [HD] | high |
| Firewall rear face | F -0.868, 10 mm steel | P [FW] | high |
| Firewall recess | 130 deep into the crew side, x -0.465 to +0.490, top z 1.305, 8 mm panels | P [FR] | high |
| Radiator rooms | x +/-0.566 to +/-1.490, F about -0.87 to the rear wall, floor z about 1.17 | P widths; floor derived | medium |

Firewall details: engine passes through a hole of radius 215 mm on the crank axis with a 426 mm wide slot upward and bolts at radius 235; one 120 mm round hole; windows 180x320 and 200x540; L-girder and 15 mm strip along the top. Crew side is ivory above and grey below: photo 03/21 (400x258, whole frame).
Holes in both upper side walls, all with raw red-primer edges in photo 15: hot-water port 80 mm at F -2.030, z 1.721; fan drive opening (12-bolt rubber ring, radius 72 to 138) at F -2.229, z 1.522; lower water ports at F -2.378, z 1.299 and F -2.257, z 1.191. The left wall also has small round ports lower down, photo 11 (400x255) [70,125,210,235].
[HD] https://tiger1.info/EN/Hull-dimensions.html , [FW] https://tiger1.info/EN/Firewall.html , [FR] https://tiger1.info/EN/Firewall-recess.html

### 1.4 Rear wall fittings (2003 photo, still the same structure)
| Item | Position and size | Src | Conf |
|---|---|---|---|
| Vertical tube to deck (fording/vent stack) | axis x -0.178, F about -2.463 at the deck; bore 110; round flange 180 wide with one flat rear side, flange top at the frame plane | P [RDS] | high |
| Same tube, body | about 125 outer, runs down the wall behind the magnetos; horizontal side branch about 100 mm toward vehicle right about 0.16 below the flange, ended by a round plate with a lever and clamp screw | M photo 15 | medium |
| 6 gearbox-transport or mount bosses | threaded bosses about 45 mm, 40 long, two columns, on small welded pads, in the middle of the wall | M photo 15 | medium |
| Exhaust pass-through | two holes at x +/-0.375, with a flat 30 mm deep air conduit on the wall around them | P [ERE],[FR] | high x; z medium (about 1.12) |
| Wiring | two braided grey conduits on small P-clips from the tube to the upper left corner and down | M photo 15 | medium |

Best: photo 15 [783,605,2439,1709]. [ERE] https://tiger1.info/EN/Engine-room-equipment.html

### 1.5 Bay floor
Torsion-bar tubes run across at floor level (photo 04/11 [70,170,280,255], photo 03/21). With the engine in place almost nothing of the floor is visible. Model it dark, oily, simple.

---

## 2. Engine: overall

| Item | Value | Src | Conf |
|---|---|---|---|
| Type | Maybach HL 230 P45, V12, 23.1 L, bore 130, stroke 145 | P [HL] | high |
| V angle | 60 degrees (each bank 30 degrees from vertical) | P [HL] | high |
| Overall | 1.310 long x 1.000 wide x 1.190 high | P [HL] | high |
| Same, measured in place | F -1.03 to -2.32 (1.29), x +/-0.50, z about 0.555 to 1.742 | M | medium. Agrees with P within 20 mm |
| Weight | 1200 kg | P [HL] | high |
| Crank axis | x 0, **z 0.865** (0.370 above floor) | P [FR] | high |
| Front face of flywheel housing flange | F -1.03 | M, fits the published firewall recess | medium |
| Rear face of vibration damper | F -2.15 | M photo 07 | medium |
| Rearmost point (fan-case round cover) | F -2.32 at z 1.43 | M photo 07 | medium |
| Clearance to rear wall there | about 0.17 | derived | medium |

[HL] https://en.wikipedia.org/wiki/Maybach_HL230

Build order that works: crankcase wedge, two heads, two covers, valley manifold with two carburettors, two filters on top, rear fan-drive case with magnetos on top, front gear cover, side equipment, exhaust shrouds.

### 2.1 Crankcase
- Cast iron V block. In front view: narrow sump at the bottom (about 0.40 wide at z 0.56 to 0.60, E), sides rise almost vertically to z about 0.95, then flare to the two decks. Deck planes are perpendicular to the bank axes at about 0.45 from the crank axis (M photo 06, medium).
- Rough cast surface, thick black paint, water-jacket covers and 25 to 35 mm core plugs on the sides, mostly hidden by exhaust shroud, starters and generator.
- Underside is below any view. Close it with a plain sump.
Best: photo 13 and photo 16 for bare block; photo 06 [961,817,1734,1323] for the front V.

### 2.2 Rear mounting yoke
Cast arch around the damper, two feet. M photo 07, conf medium.
- Plane F about -2.10, casting about 60 thick (E). Feet centres x +/-0.345 to +/-0.46 (the two sides measured +0.46 and -0.35; perspective error is likely, use +/-0.40, low). Foot pad bottom z 0.53 to 0.55, vertical cylindrical boss 65 diameter, 90 tall, one vertical stud with nut and washer.
- Arch underside at centre z 0.633; arms sweep down and out as an I-section with a raised rim.
Best: photo 07 [1274,1359,2042,1982].

### 2.3 Vibration damper (rear, on the crank)
Disc 0.308 diameter, rim about 40 wide; inner face with 8 round holes about 28 mm on a 0.21 circle; centre hub plate 0.144 diameter (P R72) with 8 hex bolts on radius 60 and a splined socket for the hand crank. Hidden in the tank except through the starter port. M + P https://tiger1.info/EN/Rear-of-crankshaft.html . Conf medium. Best: photo 07 [1491,1359,1885,1785].

### 2.4 Flywheel housing and clutch ring (front, faces the crew firewall)
From rear to front, photo 05 and 06:
1. Big flat ring flange, radius 0.305 (M, z 0.560 to 1.170), about 35 thick, 12 to 14 hex bolts near the rim, two ear lugs with 45 mm holes at each side, one oval window at the top.
2. Smaller stepped collar, black, radius 0.213, stands about 70 forward to F -0.962, split horizontally into two halves with a visible 5 mm gap at 3 and 9 o'clock, ring of 16 small hex bolts on its front face.
3. Inside: recessed web plate with cast ribs, brown oily bare metal, hole of radius 36 at centre and 6 pairs of bolts.
Conf medium. Best: photo 05 [2250,1050,2700,1950], photo 06 [890,1147,1460,1921].
Hidden behind the firewall in the closed tank.

---

## 3. Cylinder heads and valve covers

### 3.1 Cover shape (one prism per bank, mirror for the other)
Cross-section corners at the front end, x for the LEFT bank (RECHTS), M photo 06 on plane F -1.06, conf medium:
| Corner | x | z |
|---|---|---|
| inner lower | 0.202 | 1.358 |
| inner top | 0.233 | 1.458 |
| outer top | 0.337 | 1.458 |
| shoulder | 0.409 | 1.350 |
| outer lower edge | 0.387 | 1.244 |
Head casting below: from (0.202, 1.358) and (0.387, 1.244) down to (0.208, 1.274) and (0.316, 1.189).
- Length F -1.08 to about -2.05. Front end is a flat face with 15 to 20 mm rounded edges. The rear end rises into the oil filler tower.
- The long outer flank bulges: it is not flat. Edge radius about 20 to 25 mm all over. Casting, slightly wavy.
- **7 clamp bolts** along the outer lower edge: x +/-0.385, z 1.297, first F -1.095, pitch 0.148, last F -1.983 (M, two photos, residual under 5 px, conf high for pitch). Each bolt sits in a scooped vertical notch about 45 wide, 60 high, hex head 17 mm and washer.
- Join line cover to head shows a thin dark gasket line (reddish in photo 07).

### 3.2 Top strip (access lid) on each cover
- Long narrow lid with round ends: F -1.085 to -1.875 (0.79 long), x 0.220 to 0.317 (0.097 wide), top z about 1.47. Raised rim 8 mm, two shallow lengthwise grooves. M photo 10, conf medium.
- **3 black eight-lobed star knobs** on its centre line: x 0.272, F -1.220, -1.509, -1.801, top z 1.500, diameter 0.070, height about 28, small dished centre. LINKS matching knob: x -0.229, F -1.541, z 1.498 (triangulated, gap 9 mm). Conf high.
- Between the lid and the outer flank: 3 small cast pads with upright bolts.
Best: photo 10 [1049,2280,3201,2669]; LINKS side photo 05 [1218,540,2271,725].

### 3.3 Outer-flank details
| Detail | LEFT bank (RECHTS) | RIGHT bank (LINKS) |
|---|---|---|
| Side star knob, 0.070 | x 0.401, F -1.270, z 1.44, axis normal to the flank | same place mirrored |
| Cast name, letters about 20 high, raised | "RECHTS" at F about -1.76 | "LINKS" at F about -1.30, small casting mark after it |
| Plates | one bare light-metal plate about 110x30, 4 brass screws, F about -1.63 to -1.74, partly under the side pipe; a second plate painted black directly below it | none seen |
| Paint panel | light grey patches with worn edge near the front end | lighter grey stencil panel, see below |
Src M photos 05, 10. Conf medium. Best: photo 10 [1036,2592,3576,2980], photo 05 [1062,637,2349,1086].
- **Stencil on LINKS flank**: grey rectangle F -1.27 to -1.91, about 0.10 high on the slope (z 1.444 to 1.346), with chipped white serif stencil letters about 75 high: **HG/11/184/S9**. M, triangulated at 3 corners. Seen in 2006 (photo 05) and older (photo 07, yellowish). In photo 10 a pipe hides most of this flank, so present condition is not proven.

### 3.4 Oil filler towers (rear end of each cover)
| | LINKS (right side) | RECHTS (left side) |
|---|---|---|
| Axis | x -0.333, F -1.972 | x 0.358, F -1.962 |
| Tower | cylinder about 0.10 diameter blended into the cover with a big fillet, top z about 1.47, machined rim | same |
| Cap | black smooth pressed dome 0.090, top z 1.514 | flat round plate 0.090 with two square holes, bare worn edge, z about 1.52 |
Src M: photos 05, 07, 10 triangulated within 12 mm. Conf high for LINKS, medium for RECHTS. Best: photo 10 [3252,881,3551,1218], photo 10 [3252,2656,3602,2903].

---

## 4. Air filters (two black drums) - the dominant shape under the hatch

| Item | Value | Src | Conf |
|---|---|---|---|
| Front filter axis | x +0.015, F **-1.335** | M photo 10 | high |
| Rear filter axis | x +0.015, F **-1.783** (spacing 0.448) | M photo 10 | high |
| Lid outer diameter | **0.42** (M 0.412 to 0.426; 0.412 scaled off a German drawing) | M, P [FC] | high |
| Drum diameter | about 0.41 | M photo 05 | medium |
| Lid top | z 1.742 | P-scaled and M | medium |
| Drum bottom | z 1.550 to 1.560 | M photo 05 | medium |
| Offset | centres measured 15 mm toward vehicle left. This is inside the error, so x = 0 is also acceptable | | low |
[FC] https://tiger1.info/EN/Fan-clutches-for-HL230.html

Construction from bottom to top:
1. Drum: sheet cylinder with a 25 mm bottom corner radius, one horizontal seam about 25 above the bottom, short slots on the seam.
2. Air gap about 15 high all round (dark slot, this is the air inlet) under the lid.
3. Lid skirt about 20 high, then a flat rim flange about 8 thick overhanging about 6.
4. Lid top: outer flat ring, then a raised torus, then a smooth dish sinking about 25 to the centre well. **6 short radial ribs** (about 40 long, 4 high, 60 degrees apart) at the inner edge of the dish.
5. Centre, **front filter**: round black cap 0.139 diameter, flat, embossed in two lines "Zur Filterreinigung / Deckel abnehmen" (letters about 10 high; the text runs from the rear-right to the front-left of the vehicle, first line on the rear side), a small chain at its edge.
6. Centre, **rear filter**: cap missing. A rolled ring 0.127 diameter with a small gap, and inside it a brass thumb nut about 35 with a 105 mm steel cross rod.
Do not make the two lids identical. That difference is easy to see.
Front lid: satin, dusty, pale brown dust ring at the rim. Rear lid: rougher orange-peel paint, wet oil or water patches.
Best: photo 10 [959,1010,2229,2306] and photo 10 [2255,1023,3589,2345]; side view photo 05 [1335,208,2485,540].

---

## 5. Intake manifold and carburettors (mostly under the filters)
- One black box manifold in the V under both filters, top z about 1.53, about 0.95 long (F -1.10 to -2.0), about 0.20 wide. M/E, conf low. Its top, with two round flanges for the filters, is seen on another HL 230: photo 04/02.
- Four Solex twin carburettors are the published fit; two light-alloy bodies per side show between manifold and cover: about F -1.34 and -1.79, z 1.49, visible part about 0.16 long and 0.05 high. M photo 05, conf medium.
- Throttle rod along each side: 10 mm steel with ball joints and hex turnbuckles, bright. LEFT side also: thin black pipe, brass hex unions, one red-lacquered wire or tag at photo 10 [2073,2125,2177,2229].
Best: photo 05 [1461,520,2407,618], photo 10 [1918,2047,2669,2306].

---

## 6. Rear top: fan-drive case, magnetos, coolant necks

### 6.1 Fan-drive case (black, tall)
- Black cast box behind the rear filter. Upper part: x -0.13 to +0.20 as seen from above (treat as centred, 0.33 wide, conf medium), F -1.99 to -2.08, top z 1.74, all edges radius 20 to 25, stiffening step near the top. A small bare data plate 27 mm square with 4 screws at x 0.117, F -2.058.
- Lower part (photo 07): casting down to z about 1.15 with a round 8-bolt cover, diameter 0.18, centre x 0, F -2.32, z 1.430; and a round output flange on each side at z 1.430, x about +/-0.16, F about -2.13.
Best: photo 10 [3551,1179,3900,2229], photo 07 [1402,482,1998,1335].

### 6.2 Two magnetos (bare aluminium)
- Side by side behind the top of the case, x +/-0.085, axes along F, F -2.11 to about -2.30, z 1.63. Body about 0.13 wide, cast, slotted screws, rounded top; round end cap 0.075 (M 0.061 to the cap edge).
- Bare matt alloy, dull brownish, faint pencil marks. In photo 07 they are painted grey with red plugs: obsolete.
- **Each has a brass-coloured ribbed flexible conduit** about 25 diameter from its outer side to the rear of its cover. RECHTS side one: from x 0.21, F -1.89, z 1.52 to F -2.19, z 1.62, with bare steel elbows at both ends. LINKS side one mirrored.
Best: photo 10 [3836,1296,4173,2203], photo 10 [3084,2229,4173,2410], photo 15 [1290,1100,1960,1560].

### 6.3 Coolant outlet necks
- Two cast swan necks, one per bank, rise from the rear of the heads outside the case: pipe about 70 diameter, mid point x -0.225, F -2.158, z 1.555, hose end x -0.278, F -2.228, z 1.640 (triangulated, gap 14 to 22 mm, conf medium). Mirror for x > 0. Black in the present state.
- Then a black rubber hose 80 outer with wide steel band clamps to the big elbows of section 9.

### 6.4 Front end above the flywheel
- Pressed or cast gear cover in the V: rounded triangle, x +/-0.13, z 1.216 to 1.434, face F -1.05, with a dome and one diagonal ridge. Hidden in the tank.
- Black round pump or governor with ribs, 0.10 diameter: x -0.063, F -1.070, z 1.475 (triangulated, gap 6 mm). Braided steel hose and thin black pipes around it.
- Two coolant stubs at the front of the heads: hose 35 outer, from about (+/-0.30, -1.03, 1.29) up to (+/-0.39 to 0.45, -1.02, 1.45).
Best: photo 06 [982,683,1566,1323], photo 05 [2115,462,2661,1086].

---

## 7. Exhaust

### 7.1 Manifolds (hidden now)
Six short curved stubs per bank merge into one pipe about 0.097 diameter; square 4-bolt flange at the rear, about 0.11 square, centre x +/-0.376, F -2.20, z 1.12. The published exhaust stack axes are x +/-0.375, a good independent match. M photo 07 + P. Conf high for x, medium for the rest.
Best: photo 07 [1942,1093,2634,1367].

### 7.2 Sheet jackets (what is seen today)
One per side, full length, hides the manifold. M photos 05 and 10, conf medium.
| Item | Value |
|---|---|
| Main tube | axis x +/-0.47, z about 1.17, section about 0.17 high x 0.13 wide, F -1.07 to about -1.93 |
| Rear part | necks down to about 0.13, bends inward and flares to an open round mouth 0.19 diameter at x +/-0.38, F -2.21, z 1.12 |
| Split | upper and lower half shells, joined by an outward lip about 12 wide with small hex screws about every 0.15 on the outer lower edge |
| Ribs | rolled raised rings around the tube at about F -1.15, -1.38, -1.93 |
| Blank plate | long hexagon with rounded ends, 0.155 to 0.169 long, 0.10 high, bolt at each end, slightly raised pad: x +/-0.486, F -1.754 on the left; about F -1.70 on the right |
| Front end | open, raw sheet edge about 2 thick, one vertical bolt |
Thin sheet: slightly dented, not perfectly round.
Best: photo 05 [769,908,2300,1376], photo 10 [1088,2877,3214,3240].

### 7.3 Through the rear wall
The mouth meets the wall conduit at F -2.44. The joint itself is not visible in any photo.

---

## 8. Side equipment

### 8.1 Oil tank (right side, black)
- Pressed sheet tank beside the crankcase. Side outline (outer face, x about -0.45), triangulated from photos 05 and 07, gaps 7 to 9 mm, conf medium to high:
  rear top (F -1.990, z 1.033), rear bottom (-1.984, 0.748), front bottom (-1.554, 0.730), front lower nose (about -1.50, 0.80), top front (about -1.73, 1.05), slope from there down to the nose.
- Width: x -0.18 to -0.45 (inner side follows the block). Edge radius 25 to 30. Seam flange around the back, about 10.
- **Raised X rib** on the outer face, corner to corner, 8 wide, 4 high.
- **Round through-tunnel** 0.10 diameter along F at x -0.32, z 0.895, with a rolled rim: it gives access to the starter from the rear.
Best: photo 05 [1023,1181,1647,1717], photo 07 [1933,1319,2449,1753].

### 8.2 Oil filler/dipstick tube (right side)
- Fat tube 47 diameter from tank top (x -0.435, F -1.696, z 1.005) up and forward to an oval 2-bolt flange (x -0.434, F -1.579, z 1.254).
- Thin black tube 16 diameter from there to z about 1.72, ending in a **yellow handle ring** (ring 27 outer, 5 wire) at x -0.37, F -1.526, z 1.754. Triangulated in 05 and 10 (gap 7 mm), conf high.
Best: photo 05 [1510,169,1725,1037], photo 10 [2177,505,2592,1088].

### 8.3 Starters (right side, below the exhaust jacket)
- **Inertia starter**, upper: axis along F, x -0.33, z 0.94, bare steel. Rear cap 0.148 diameter, F -1.50 to -1.43, flattened gear hump on one side; body 0.16 diameter, F -1.42 to -1.10; held by two black cast clamp brackets with hex bolts, at F about -1.30 and -1.16.
- **Electric starter**, lower: black cylinder 0.165 diameter, x about -0.30, z 0.775, F -1.36 to -1.05, one bracket; at its rear a rounded brown-black switch box 0.16 long, 0.09 high, z 0.71 to 0.80, with two brass and steel terminals.
M photo 05 with x assumed from photo 07's tunnel. Conf medium. Best: photo 05 [1578,1240,2349,1834].

### 8.4 Generator and oil drums (left side, low, hidden in the tank)
- Large cylinder with domed 4-bolt front cap, cap about 0.125 diameter: front about x 0.34 to 0.40, F -1.11 to -1.20, z 1.03 to 1.05, running rearward and slightly down. A thick curved air duct joins it from above. Conf low to medium.
- Below it an oil filter or oil-cooler drum about 0.16 diameter, x about 0.42, F -1.39, z 0.80, and a cluster of small pumps with braided hoses and brass unions near x 0.30, F -1.12, z 0.83. Conf low.
- On the Sinsheim HL 230 (not 131) the generator is held by two clamp rings.
- The breather below is the only left-side accessory easily seen from above.
Best: photo 06 [1509,1225,1903,1745], photo 09 (400x313, whole frame).

### 8.5 Breather canister (left side)
Black pressed box with rounded ends, x 0.388 to 0.464, F -1.356 to -1.628 (0.27 long, 0.076 wide), height about 60, z about 1.40, two grooves along the top, a bolt lug at each end. Sits above the exhaust jacket beside the RECHTS cover. M photo 10, conf medium (z is E). Best: photo 10 [1697,2799,2488,3045].

---

## 9. Coolant plumbing and hot-water pipes in the bay (all light grey, glossy)

Water path (P https://tiger1.info/EN/TR0945-cooling-system.html ): both banks to the top of one radiator, out at its bottom, across behind the engine, into the top of the second radiator, out at the bottom, back to the engine.

| Pipe | Route (x, F, z) | Diameter | Conf |
|---|---|---|---|
| Big elbow RIGHT | side-wall flange (-0.555, -2.030, 1.72), then a 90 degree bend rearward and inward, hose end (-0.348, -2.134, 1.68) | 70 | high in plan, medium z |
| Big elbow LEFT | mirror: (+0.555, -2.030, 1.72) to (+0.342, -2.119, 1.68) | 70 | high in plan |
| Side pipe RIGHT | front end drops at (-0.311, -1.060, 1.55), sleeve (-0.354, -1.231, 1.60), strap (-0.356, -1.563, 1.62), S-bend outward from F -1.733 to -1.845, sleeve (-0.434, -1.971, 1.66), into the elbow stub | 38 (M 42) | medium |
| Side pipe LEFT | front end drops at (0.376, -1.054, 1.55), sleeve (0.347, -1.250, 1.60), strap (0.346, -1.557, 1.62), bend at F -1.746, sleeve (0.392, -1.971, 1.66), into the elbow stub | 38 | medium |
| Cross pipe (zig-zag) | (-0.44, -2.15) , (-0.325, -2.164), (-0.191, -2.089), (-0.068, -2.169), (0.128, -2.169), (0.189, -2.085), (0.254, -2.090), (0.315, -2.174), (0.451, -2.151), all at z about 1.70, soft bends radius 30 | 18 to 20 | high in plan, z is E |

Fittings:
- Elbow wall flange: rounded diamond plate about 150x110, 10 thick, 2 visible hex bolts (top one behind the pipe), gasket line, visible weld bead between pipe and flange.
- Cross pipe: one bolted clip at mid length, between the two magnetos.
- Elbow stubs for the side pipe and cross pipe are welded on with rough beads.
- **Sleeves**: black rubber about 95 long, 45 outer, with two bright worm-drive clips; clip screws stand up. Six sleeves on side pipes and cross pipe ends.
- Side pipes are held in the middle by a black metal strap with a flat grey bracket bolted to the valve-cover pad.
- Big hoses: black, 80 outer, wide polished band clamps with a T-bolt.
- The straight side pipes have dull satin grey paint with bright flash highlights, no rust.
Best: photo 10 [1088,492,3628,1192] (right), photo 10 [777,2488,3680,2928] (left), photo 10 [3473,233,4043,984] and photo 10 [3576,2514,4095,3291] (elbows), photo 10 [3758,336,4224,3188] (cross pipe).

---

## 10. Fan drive in the bay (current type)

- One **grey cast gearbox per side wall**: long oval, about 0.33 x 0.15 (E), tilted 30 degrees, inner end (engine side) at the shaft axis F about -2.10, z 1.430, outer end at the fan hub axis **F -2.229, z 1.522** (P, two routes agree within 1 mm, conf high). Body sits against the wall, x about +/-0.40 to +/-0.558.
- Front bracket: a welded triangular ear bolted on a conical rubber mount with a vertical stud and nut at x +/-0.383, F -1.923, z about 1.60. Visible weld bead at its top edge.
- Small grey pipe with banjo fitting along the top; several hex bolts 13 to 17 mm.
- **Oil filler funnel**: tilted tube 30 diameter from the gearbox up to an oval sheet funnel 0.115 x 0.075, thin rolled edge, at x -0.511, F -1.93, z 1.70 (right) and x +0.465, F -1.92, z 1.70 (left). **In each funnel a bright red spool-shaped plug**, 40 diameter, 45 long, with a light centre.
- **Universal shafts**: gloss black, across the bay between the engine case flange (x +/-0.16) and the gearbox (x +/-0.38), z 1.430, F about -2.10; joint cross about 80 diameter with 4 to 6 bolts per flange; joint seen at x -0.352, F -2.074.
- Do NOT model the flat black boxes with yellow bolt marks seen in photo 15. They were a museum drive and are gone in photo 10.
P: https://tiger1.info/EN/HL230-fan-drive.html , https://tiger1.info/EN/Fan-ducts.html . Best: photo 10 [3162,207,3862,1244], photo 10 [3149,2928,3628,3265].

---

## 11. Radiator and fan rooms (left and right, mirror images)

### 11.1 Radiator, one per side
| Item | Value | Src | Conf |
|---|---|---|---|
| Size | 0.920 wide (x) x 0.632 high x 0.200 thick; core 0.912 x 0.485 | P [RAD] | high |
| Place | x +/-0.568 to +/-1.488, F -1.76 to -1.96, base z about 1.17, top about 1.80 | derived from P | medium, +/-20 mm in z. Clip it so it stays under the grille |
| Tanks | top and bottom tanks with rivet and bolt rows, 6 bolts per row; feet in pairs 0.694 apart | P | high |
| Ports | top inlet 90 hole at the rear; bottom outlet 83 stub, reaching 0.261 behind centre | P | high |
| LEFT | black octagonal filler cap, 112 | P | high |
| RIGHT | round safety valve facing forward | P | high |
Core front: fine square mesh, dirty bare metal with brown stain. Casing: black in the restored tank, chipped to brown at edges.
[RAD] https://tiger1.info/EN/Radiators.html . Best: photo 15 [2724,1389,3383,1843], photo 11 (400x255) [115,45,205,115].

### 11.2 Fan duct and two fans per side (4 fans in all)
| Item | Value | Src | Conf |
|---|---|---|---|
| Duct casting | 0.923 wide, 0.583 high, bare aluminium, twin barrel shape with a central web, rear edge touches the rear wall | P [FD] | high |
| Fans | 2 per duct, 0.450 apart in x: x +/-0.803 and +/-1.253 about room centre 1.028 | P spacing; centre derived | medium |
| Fan plane | tilted 30 degrees, drive hub 0.135 below the plane and 0.269 behind the radiator-side flange | P [FD] | high |
| Ring diameter | about 0.445 | scaled off drawing | medium |
| Hub | smooth dome about 0.24, top 0.14 brown steel disc with 6 hex bolts and a tall castellated nut with wire lock | M photo 15 | medium |
| Blades | 8, broad, twisted, flat ends close to the ring | counted by angle on museum photos of the same part, not on 131 | medium |
| Access plates | two 150x75 plates, 4 screws each | P | high |
| Hot-air port and flexible | black hose stub about 90 on the inner side near the radiator top | M photo 15 | medium |
Fan and duct: dull bare aluminium with black grime in corners. **Visible from outside through the rear grilles**, so give them real geometry.
[FD] https://tiger1.info/EN/Fan-ducts.html . Best: photo 15 [2560,860,3384,1500].

---

## 12. Fuel tanks (4)

### 12.1 Upper tanks: one per side, in the sponson room in front of the radiator
| Item | Value | Src | Conf |
|---|---|---|---|
| Shape | wedge. Tall vertical face to the FRONT, sloped top falling to the REAR | P [UF], photos 11, 12 | high |
| Size | 0.900 wide (x), 0.720 long, 0.475 high at the front, flat top strip 0.118, rear edge 0.068 high | P [UF] | high |
| Gross volume | 197 L from these outer sizes | calculated | medium |
| Place | F -0.87 to -1.59, base z about 1.17, top about 1.65, x +/-0.578 to +/-1.478 | derived | medium in x, low in F and z |
| Filler neck | 92 diameter, 135 tall, round drip collar at mid height, 0.175 behind the front face, mid width | P [UF] | high |
| Cap | red | photos 11, 12 | high |
| Strap notches | two pairs (top edge and rear edge), 0.590 apart; steel straps with adjuster. One round drain boss in the middle of the rear edge | P, photo 12 | high |
| Surface | grid of rivet-like dimples about every 0.09, shallow ribs on the side faces, folded edges radius 10 | M photo 12 | medium |
Bare metal, never painted. In 131 one new tank was made about 2011 (bright, clean). Five soft strips 8 thick under it. An air duct (8 mm armour, 35 degree slope) lies just above the slope.
[UF] https://tiger1.info/EN/Upper-fuel-tanks.html . Best: photo 12 [2293,819,3080,1329].

### 12.2 Lower tanks: one per side beside the engine, under the sponson rooms
From the surveyor's notebook sketch and wartime manual photos. Sizes high, assignment to the sides high (text and sketch agree), position low.
| | RIGHT tank | LEFT tank |
|---|---|---|
| Width (x) | 0.370 | 0.255 plus a block 0.050 thick, 0.620 long, 0.290 high on the engine side |
| Top length (F) | 0.860 | 0.990 |
| Bottom length | 0.500 | 0.670 |
| Height | 0.400 | 0.420 |
| Front tip height | 0.135 | 0.135 (E, only written for one tank) |
| Volume, gross, calculated | 105 L | 101 L |
| Extra | valve group with two hoses at the front tip | two small connectors on the rear end of the block |
- Outline in side view: flat top, vertical rear, bottom flat from the rear, then a small vertical step of about 0.07, then a straight slope up to the front tip.
- Raised diagonal ribs on the big face, welded seam all round with a 10 mm lip.
- Two steel straps with screw adjusters over a protective panel, blue-grey outside, white inside. Front strap about 0.25 and rear strap about 0.05 from the ends of the bottom.
- Place: against the lower hull wall, x -0.900 to -0.530 (right) and +0.900 to +0.645 (left), top just under the sponson floor (z about 1.13), rear end F about -2.1 to -2.2. **E, low.**
- Gross sum of the four is about 600 L; the published capacity is about 540 L, which is a reasonable check.
Source: https://tiger1.info/EN/Lower-fuel-tanks.html . Almost invisible with the engine in.

---

## 13. Electrical and small items seen through the hatch
| Item | Position (x, F, z) | Description | Conf |
|---|---|---|---|
| Battery switch box, front RIGHT | x -0.41 to -0.25, F -0.99 to -1.12, z about 1.62 | black box with chamfered lid, chipped, bright screws, thick grey back plate | medium |
| Voltage regulator, front LEFT | x 0.39 to 0.48, F -0.99 to -1.07, z about 1.62 | silver-grey rounded box 80x120, embossed maker logo and text | medium |
| Relay boxes, front LEFT | x 0.50 to 0.52, F -1.00 to -1.15, z about 1.55 | two dark olive-grey rectangular boxes in a row with a gland | medium |
| Control-rod fulcrum | x 0.244, F -0.999, z about 1.45 | grey bracket, levers, spring, brass pins; black rod to the throttle | low z |
| Ignition and starter leads, front | x -0.25 to 0.15, F -1.02 to -1.10 | 20 mm braided steel hoses, cream with **yellow sleeves** at the ends, black end boots | medium |
| Right wall pipes | from front corner to F -1.9, z 1.55 to 1.72 | one straight brown pipe 10 mm, one spiral steel conduit 14 mm in waves, one brown pipe sloping down; grey P-clips every 0.2 to 0.3 | medium |
| Left wall | low pipe for hot-water transfer and tail-lamp cable | hidden behind the frame | low |
Best: photo 10 [855,622,1451,1244], photo 10 [544,2669,1088,3136], photo 10 [751,1218,1140,2177], photo 10 [829,2047,1036,2540], photo 10 [1036,311,3240,933].
P: https://tiger1.info/EN/Engine-room-equipment.html

### 13.1 Engine hatch (underside visible when open; the hinge is at the REAR)
| Item | Value | Src | Conf |
|---|---|---|---|
| Plate | about 1.139 long x 1.069 wide | scaled off [EH] | medium |
| Hinges | 2, at the rear edge, bolted blocks on the rear plate | photo 14 | high |
| Latches (20 mm square socket, 50 disc) | 4: at 0.600 from the front edge, 0.060 from each side; and at 0.070 from the front edge, 0.700 apart | P [EH] | high |
| Locks (10 mm square, radius 20) | 6: at 0.475 from the front, 0.045 from each side; at 0.060 from the front, 0.360 apart; at 0.055 from the rear edge, +/-0.200 | P [EH] | high |
| Centre vent | round opening about 0.40 across with a stepped, welded ring on the underside; armoured dome on top | M photos 10, 14 | medium |
| Front slot | long narrow air inlet across the front on top, 2 long handles beside it | photo 14 | medium |
| Hold-open | two folding arms on the top; when open the plate stands behind the bay, underside toward the front | photos 10, 14 | medium |
Underside: flat plate, blue-grey paint, faint brown dirt, weld bead around the vent ring, two small lock holes near the hinge edge. No insulation, no ribs.
[EH] https://tiger1.info/EN/Engine-hatch.html . Best: photo 10 [4186,0,5184,3395] (underside), photo 14 (400x261, whole frame, top side).

---

## 14. Colours

Raw medians from the photos. Photo 10 is flash-lit: near parts read too light, deep parts too dark, blacks lifted by glare. Use the last column as base colour. Base colours are my judgement from several samples, conf medium.

| Surface | Raw sample and region | Use as base |
|---|---|---|
| Engine black (covers, crankcase) | #49515b photo 05 [2115,871,2271,949]; #58595e photo 10 [1607,2452,1918,2524] | #2e3033, roughness 0.5 |
| Filter lids and drums | #5d5e61, #525458 photo 10 [1607,1166,1814,1321]; #636972 photo 05 [2066,364,2310,481] | #35373a, roughness 0.45; rear lid 0.3 in wet patches |
| Dust on filter rims | #4b4946 to #695d53 photo 10 [1010,1529,1062,1684] | #7a6a58 at 40 percent |
| Bay walls, 2013 | #595c60 photo 10 [1658,544,1969,648]; #54585b [1347,596,1555,699] | **#5a5f64** |
| Bay walls, 2003 look | #75878c and #52626d photo 15 | blue-grey, not the present look |
| Coolant elbows, side pipes, frame lip | #9c9f9d photo 10 [3589,414,3667,570]; #a2a3a5 [1866,790,2073,816] | #7f858a, roughness 0.35 |
| Hatch underside | #7c7e80 photo 10 [4561,1296,4769,1607]; #6c6b68 [4380,2177,4536,2488] | #6d7174 |
| Magnetos | #827c71 photo 10 [3900,1412,4004,1490]; #797064 | #8b857a, metal, roughness 0.55 |
| Brass conduit | #856953 photo 10 [3499,2299,3758,2330] | #8a6b48, metal |
| Brass nut, rear filter | #b18e5f photo 10 [2895,1565,2947,1607] | #b08d55, metal |
| Red plugs | #eb6e53 median, body redder, photo 10 [3364,3058,3426,3110] | #d93a24 |
| Dipstick ring | #fbd432 photo 10 [2221,554,2236,596]; #ffe97a photo 05 | #f0b81e |
| Exhaust jackets | #645c59 photo 10 [1451,2928,1762,3032]; #686061 [2358,3045,2566,3149] | #4a423e with rust-brown tint #5e4a40, roughness 0.8 |
| Bare exhaust manifold (hidden) | #747469 photo 07 [2054,1238,2119,1286] | #6e655a |
| Breather can | #84858a photo 10 [1918,2903,2229,2954] | #3a3c40, satin |
| Oil tank | #464746 photo 05 [1062,1357,1159,1483] | #333434 |
| Inertia starter | #373d40 to #726c67 photo 05 [1637,1396,1695,1474] | #77736d, metal, brown stain |
| Rubber hose and sleeves | #383535 photo 10 [3996,2571,4038,2612] | #242322 |
| Rubber seal | #7d7472 with dust photo 10 [2695,3185,3006,3201] | #2a2827 plus tan dust |
| Regulator | #6c7070 photo 10 [609,2747,686,2851] | #7d8283, metallic paint |
| Switch box | #383736 photo 10 [1036,894,1140,972] | #262625 |
| Fan and duct aluminium | #8a897b photo 15 [2707,1246,3027,1353] | #8e8c81, metal, grime #35322c in corners |
| Fan hub disc | #3f372f photo 15 [2814,988,2849,1024] | #5d4632 |
| Radiator casing | #110810 photo 15 [2938,1549,3116,1674] | #1b1a1b |
| Petrol tank | #545f65, #636a70 photo 12 [2836,1240,2991,1274] | #8d9396, metal, roughness 0.45 |
| Red primer at port edges | #b7877c photo 15 [2538,1317,2573,1407] | #a4503c |
| Deck edge, tan with dust | #997a4e, #cbb89f photo 10 [1296,3322,1607,3364] | from the exterior spec |

### Dirt and wear
- Clean working engine, not a wreck. Dirt is pale tan dust on every upward edge: filter rims, frame lip, bolt sockets, tops of hoses.
- Oily dark film on the crankcase, below the covers and around the oil fillers. Slightly wet rear filter lid.
- Paint worn to bare metal on: rim of the RECHTS filler, valve-cover bolt heads, wing nut, clip screws.
- Exhaust jackets are the only brown and matt parts.
- Pipes and elbows are clean, glossy grey.

---

## 15. What nobody shows (do not invent as fact)
1. Left (RECHTS) lower side of the engine as fitted now. Generator, oil filter/cooler and pumps come only from the grey test-stand photos 06 and 09.
2. Underside of the engine, sump shape and drain fittings.
3. The front of the engine in place, and how the clutch housing meets the firewall hole today.
4. The joint between the exhaust jacket mouth and the rear wall.
5. The intake manifold of 131 with the filters off. Only another HL 230 (photo 02) shows it.
6. Current state of the radiators, fans and upper tanks. Last clear views are about 2003 to 2011. The present colour of the right radiator is not shown.
7. Exact F and z of the four fuel tanks inside the hull. Sizes are surveyed, positions are derived or estimated.
8. The lower half of the current fan gearboxes and the routing of the lower coolant pipe behind the engine.
9. Whether the HG/11/184/S9 stencil is still on the LINKS cover after 2006.
10. Fan blade count on 131 itself (8 comes from the same part elsewhere).
11. Wiring behind the front corner boxes and all markings on the data plates (not legible).
12. Bay floor with the engine fitted, and any modern additions (fire suppression, electric pumps) low in the bay.

## 16. Camera fits for re-projection
Image centre is the principal point. World axes are (F, x, z).
- Photo 10: rvec(3), camera F, x, z, focal px, k1 = [-0.3174, 0.0805, 0.0414, -1.7891, 0.4534, 2.9501, 3967.3442, -0.0512] (see cam10.py)
- Photo 05: camera F, x, z, yaw, pitch, roll, focal/1000, then fitted feature values = [-0.6212, -2.2214, 1.6869, 1.9947, -0.2672, -0.0522, 3.1276, 0.203, -0.9615, 0.2137, -1.0288, 0.3052, 1.7404, 1.5604] (cam05.py, fit05.py)
- Photo 07: same layout = [-4.422, -2.0119, 1.4224, 0.7194, -0.0567, -0.0261, 3.6396, -0.3851, 1.2966, -1.9826, 0.1478, -2.1487, 0.1627, -2.135, -2.3233, -0.4331, -1.5801, 1.2501] (fit07.py)
- Photo 06: same layout = [0.9231, 1.8412, 1.5693, 3.7426, -0.1278, -0.0016, 3.4501, -0.0208, 0.2121] (fit06.py)
Scripts: tools/tiger131/spec/tmp/engine/
