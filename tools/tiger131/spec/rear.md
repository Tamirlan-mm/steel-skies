# Tiger 131: REAR PLATE, ENGINE DECK, TURRET BIN - modelling spec

Units metres unless "mm". x = vehicle LEFT positive, F = forward, z = up, ground 0.

**Source tags**
- **[T1 page]** published drawing or survey text, https://tiger1.info/EN/<page>.html (many are surveys of hull 250122 = 131 itself).
- **[M nn/nn]** measured by me: camera solved for that pack photo from published points, then ray cut with the part's plane.
- **[M W128]** same, on a 2018 visitor photo of 131. W126-W137 are images 126-137 of the article https://www.themodellingnews.com/2018/07/tmn-on-tour-bovington-tank-museum-tiger.html , local copies `spec/tmp/rear/web/big/<n>.jpg`. **They are the best rear photos that exist here; the pack has nothing equal.**
- **[scaled]** read off a published drawing with its own scale (+-5 mm). **[E]** estimate, not a measurement.

Confidence: high = published and confirmed on a photo of 131, or two photos agree; medium = one good source; low = estimate or poor view.
Pixel regions are x0,y0,x1,y1 in the original photo.
Photos of 131 used: 01/03, 01/07, 01/10, 01/17, 03/22, 04/08, 04/12, 04/14, 04/15, W126-W137.
**04/02 is NOT a Tiger I deck** (round fan grilles, Tiger II family): do not use it. 01/21 and 01/24 (Saumur) are a later fit: not used for any number.

---
## 0. READ FIRST

### 0.1 The working frame is inconsistent by about 0.17 m lengthwise
Published drawings use the turret axis as zero; I call that P (forward +). F = P + K.
- Turret-axis anchor (axis at F 0.13) gives **K = 0.13**.
- Wheel anchors (F 2.2096 ... -0.8804) give **K = 0.30**: on 01/10 the first left outer wheel solves at P 1.907 +-0.011.
Both cannot hold. The published geometry fits photo 01/10 at all 12 points within 2.1 px, so the anchors are at fault, not the drawings. `running.md` found the same 0.15 m offset independently.

**All F below use K = 0.13** (same choice as `engine.md`). If the hull is kept on the wheel anchors, add **+0.17** to every hull and deck F here. Do not mix.

### 0.2 Turret radius
Published wall outer radius is **1.160**, not 1.05 [T1 Turret-dimensions]. In 01/10 the turret's edge is at x 1246-1247 px; R 1.16 predicts 1255.6, R 1.05 with the axis 0.15-0.17 back predicts 1263-1267, R 1.05 on the axis 1234. The bin confirms 1.16: its inner edges sit 29-30 deg off the rear centreline [M W137], published chord gives 30.1. **The bin only fits a 1.16 turret.** If the turret model stays at 1.05, scale the bin's inner curve to it and accept the error knowingly.
Other published levels: turret underside z 1.810, roof 2.625, gun axis 2.195, roof bend 0.325 ahead of the axis, roof slope 9.0 deg.

### 0.3 Rear-plate coordinates used below
Position on the plate = (x, s, o): s = distance DOWN the plate from its top outer edge, o = distance OUT from the outer face.
```
F = -2.633 + 0.1564*s - 0.9877*o        z = 1.818 - 0.9877*s - 0.1564*o
```
Everything bolted to the plate (cleaners, shields, adapter) leans with it, 9 deg, top rearward.

### 0.4 How good the measurements are
| Check | Result |
|---|---|
| 131's hatch and rear deck plate in 04/14 against the published drawings, 12 points | all within 8 mm |
| Panel front edge, 04/15 against drawing | P -1.813 both |
| Starter-adapter hole in W128 | 49 mm; published 48 |
| Port ring in W128 | 0.248-0.254; published 0.250 |
| Plate knee in W128 | s 1.224; published 1.216 |
| Air-cleaner centre in W128 | x +1.278 / -1.283; published +-1.270 |
W128 plate positions are good to about 10 mm. Distance OUT from the plate is weaker, about 30 mm.

---
## 1. REAR PLATE AND CORNERS
Best: W128 380,180,1120,830; 04/12 700,700,2100,1650; corner weld W130 230,0,360,680.

| Item | Value | Source | Conf. |
|---|---|---|---|
| Plate | 80 mm thick, 9 deg from vertical, top leans rearward | T1 Hull-dimensions | high |
| Top outer edge | F -2.633, z 1.818 (top cut square to the plate, so the inner edge is 12 mm higher; stands 25 mm above the roof) | T1 Roof-height | high |
| Knee (bottom outer edge) | F -2.443, z 0.617, s 1.216 | T1, M | high |
| Lower rear plate | 60 mm, 40 deg from horizontal, runs forward and down to belly z 0.470 | T1 | high |
| Width | visible 3.048 between side-plate ends; 46 mm of each side plate shows | T1 | high |
| Below the sponsons | hull 1.920 wide outside; sponson bottom at the rear z about 1.105 | T1 | high / medium |

- Side plates are 80 mm (x 1.49-1.57), end flush with the rear plate. The joint is a **hand-laid vertical weld on the rear face**, about 40-45 mm wide, coarse overlapping ripples about 8-10 mm pitch, slightly proud and irregular. It runs from the top down to the mudguard frame. Do not model it as a smooth bead.
- At the bottom, the hull side plates run on past the rear wall as **tow lugs** (section 8).
- Paint in the area between and beside the shields is smoke-darkened, soft-edged.

---
## 2. EXHAUST: BASES, TUBES, BAFFLES, SHIELDS
Vehicle left and right units mirror each other at x +-0.377.

### 2.1 Armoured cast base (2)
- Flange on the plate s 0.395 to 0.82, x 0.115 to 0.64: 0.425 high, 0.525 wide. [M W128] high.
- **6 hex nuts**, 3 per side column, at s 0.44 / 0.61 / 0.78. Columns: left unit x 0.155 and 0.616; right unit -0.140 and -0.598. Plain washers, nut about 40 across. [M 04/12] high.
- From the flange a thick cast horn bulges out and upward into a round collar that carries the tube. Rough sand-cast skin, rounded edges, much heavier than sheet metal. Shape best in 01/17 (one lies in front of the tank) and W131 1020,750,1180,1050. Horn profile itself: low.
- Behind it, exhaust port at x +-0.377, s 0.693; oval flange on the plate about 0.25 wide x 0.27 high, seen with the base off. [M 04/12] medium.
- Colour almost black: #3B3730, deep parts #161617. Nuts steel #646067.

### 2.2 Muffler tube and baffle (mostly hidden by the shields)
- Tube 0.850 long [T1 Mufflers]; outside about 0.23 [scaled, medium]; closed at the bottom, stands in the base collar.
- Top: **flat round baffle disc on five thin tubes with long bolts**, one bolt at the rear centre. 131's discs are modern: plain flat plate, 5 bolts with nuts. Black in 04/15 (#0D040B), rusty brown in 04/08 (185,230,390,360).
- Disc shows over the shield rim only from above.

### 2.3 Sheet shields (2) - the strongest visual feature of the rear
| Item | Value | Source | Conf. |
|---|---|---|---|
| Plan shape | U open to the plate: straight sides, half-round back | W131, 03/22 | high |
| Width | 0.41 (right); left flares to 0.48 at the top from damage | M W128 | medium-high |
| Rearmost line | o 0.445 at the top, 0.44 middle, 0.40 bottom; same for both | M W137 | medium |
| Top edge | s -0.205, z about 1.95 at the back; open top | M W128 + W137 | medium-high |
| Bottom edge | s 0.86 at the sides, about 0.93 at the back (z about 0.83) | M | medium |
| Sheet | about 3 mm | E | low |

- Each side edge is bent out onto a **vertical flat strip** (about 40 wide) held to **three small welded blocks** with one bolt each, at s 0.025 / 0.345 / 0.855. Block x: left +0.160 and +0.615; right -0.125 and -0.608. [M 04/12] high.
- One stamped double bead runs round the shell at s 0.205 (clear on the left, nearly flattened on the right). The manual shows beads near both ends; 131's lower one is not readable.
- tiger1.info calls 131's shields modern on one page; another reading is repaired originals. Either way, model them as they are: battered.
- **Left shield damage:** top rim torn at the inboard rear corner and one notch in the middle of the rim; bottom edge ragged, bent inward for its outer half; holes about 20 mm at (x 0.227, s 0.75) and 12 mm at (0.186, 0.37); broad vertical buckles.
- **Right shield damage:** torn hole 100 x 70 at (x -0.407, s 0.076), hole 45 x 35 at (-0.49, 0.50), slot 15 x 30 at (-0.296, 0.565), 10 mm at (-0.463, 0.318); inboard side has a torn slit at s 0.08-0.165; outboard edge strongly creased.
- **Colour:** scorched red-brown to mauve from the top to about s 0.39, then sand paint. Top #99837E, middle #8B716B, a pinkish patch at the left top #CBB5AA, darkest streaks grey; lower part #998A6E to #A4987A with white paint chips. Boundary soft, 50-80 mm.
Best: W128 500,190,1035,725; W131 1050,340,1600,1130; W127 0,380,410,1200.

---
## 3. FEIFEL AIR CLEANERS (2)
Best: W127 590,380,1510,1070 (right); W131 500,280,1250,930 (left); W126 (underside); W128 both.

### 3.1 One unit, top to bottom (all along the plate direction)
| Part | Size | s range | Source | Conf. |
|---|---|---|---|---|
| 2 upper cylinders | dia 0.280, axes 0.316 apart, flat lids with small rolled rim | -0.205 to -0.070 | T1 Feifel-air-precleaners, M | high |
| Oval middle chamber | 0.630 x 0.311 stadium, seam flange on top and bottom edge | -0.070 to 0.099 | scaled, M | high |
| Collar | 32 high | to 0.131 | scaled | medium |
| 2 cones | 98 high, down to the neck | to 0.229 | scaled, M | high |
| 2 necks | dia about 0.113 x 22 | to 0.251 | scaled, M | high |

- Centre x **+-1.270**, axis o **0.22** (chamber gap to the plate about 65 mm) [M W137, medium]. Top z about 1.99, lowest point z about 1.54.
- The two upper cylinders are joined by a short fat pipe stub with a raised ring in the middle.
- Rear centre of the chamber: round cap dia 0.115 x 20, knurled rim, small hex boss, with a **thin loose chain** hanging to about the cone shoulder. (Published: cap and chain are not original. They are on 131 today, so model them.)
- Neck bottoms are open; the two bottom caps are missing.

### 3.2 Pipes
- Inboard end has two ports: upper from the cylinder, s -0.138; lower from the chamber, s 0.018 (155 apart, published). Each ends at x about 0.945 in a **square flange 132 x 132, rounded corners, 4 hex bolts**, flange pairs back to back.
- From each a bent elbow, outside dia about 0.105 [E from the flange ratio, low-medium]. The **lower** elbow sweeps up and inboard behind the shield to a flange at x +-0.58, F about -2.60, z about 1.95 [M 04/15]. The **upper** one turns forward over the plate to a flange at x about 0.77-0.88, F about -2.67. The two sides are not identical; +-0.06.
- Then flexible hoses forward over the outlet grilles (section 9.6).

### 3.3 Fixings
- Top: two strap arms per unit, bolted (2 bolts each) to the front of the upper cylinders, stepping down onto blocks on the plate's top edge, 316 apart: x 1.112 and 1.428. Seen in W135 1390,80,1530,290 and W131 430,480,510,560.
- Bottom: two lugs bolted to welded blocks at s 0.130, 500 apart: x 1.020 and 1.520. One hex bolt each. W131 455,655,510,710.

### 3.4 Damage
- **Right:** hole 65 x 45 in the outer cylinder just under the rim, x -1.44 to -1.50; small notch at the same height, x about -1.30; tear 80 x 45 with curled lip at the top edge of the chamber, x -1.11 to -1.19; hole 30 x 12 at the chamber's bottom edge, x -1.48. Primer-green chips along the top seam.
- **Left:** no big hole. Outer cylinder crushed: deep vertical creases on the outboard rear side, wavy lid rim; chamber has a large triangular dent on the outboard end and lesser ones near the inboard flange.
- Colour: fresh sand #BCA880 in the light, #A3926F mid, cleaner than the hull. Under 03/22 lighting greener.

---
## 4. STARTER GROUP (centre)
Best: W128 700,280,840,820; 04/12 1330,800,1850,1620.

- **Two posts** dia 50, 95 long, weld collar about dia 60 x 8 [T1 Starter-adapter-posts]. Upper x +0.078, s 0.187; lower x -0.078, s 0.277. High (checked on 04/12).
- **Adapter plate stowed on them**, long axis vertical, centre x 0, s 0.245: pressed rhomboid dish 0.421 x 0.255, lip about 40 deep facing out, corners round. In it: central through hole dia 48; two round domed ends at top and bottom centre (321 apart) in shallow dimples; two small hex nuts on the post ends, at the upper-left and lower-right of the hole as seen from behind; a **thin rod with a cranked top** standing upright left of the hole, x about 0.045, s 0.17 to 0.40, in a small clip. Colour #887B5A.
- **Starter port**: x 0.005, s 0.975 (F -2.50, z 0.85). Closed by a round flat cover dia 0.250, bevelled rim, about 20 thick, one hex nut in the middle. #786D54. High.
- **Crank clips** near the knee on the vehicle right: x -0.198 (toggle latch) and x -0.606 (strap clip with a pin), both s 1.12 to 1.23, rusty. High for position. **Both empty in 2018.** The starting crank itself appears only in 01/17 (small, 400 px): length and exact shape are not measurable.

---
## 5. JACK AND ITS HANDLE (vehicle RIGHT, under the right cleaner)
Best: W129 whole; W126 160,430,1420,870; W127 360,820,1180,1180.
- 15-ton ratchet jack lying **horizontally**, centreline s 0.345 (z 1.457), o about 0.13 (depth low). From x -0.635 to about -1.57, so 0.93 long. [M W128] high along x.
- Inboard end: a **flared, scalloped claw** of plate, 95 high, open like a horn. Then a riveted box beam about 60 x 70 with a bent-rod carry handle on top and a small dark data plate with 4 rivets.
- Gear housing x -0.99 to -1.25, about 0.11 high: pressed two-half casing, joined on a flat flange with **hex bolts about every 60 mm** (4 along the visible edge plus corners), domed upper half.
- Lifting toe: thick curved hook welded to the beam at x -1.32, drooping and pointing down at x -1.41, s 0.47. A second rod handle above it. Outboard end: tall flat foot plate x about -1.56, s 0.25 to 0.44, set at an angle.
- **Two clamps** at x -0.835 and -1.50: bracket welded to the plate, hinged top arm, swing bolt with hex nuts in a fork at the outer end. [M] high.
- **Ratchet handle** sits on the housing: hub x -0.998, s 0.26, stack of rings, pawls and a split pin on top; flat steel arm running inboard 0.30 to x -0.70; **dark wooden grip standing up** 0.19 long, dia about 40, s 0.065 to 0.255, with a flat metal cap. The grip is held by a hinged curved strap clip at x -0.70, s 0.12 with a square wire loop.
- Colour: jack #BCA880 to #DFCAAF, dusty; brown patches on the housing; wood #32313A to #4A3628 [darker value measured, lighter E]; swing nuts same sand.
- **Jack block** is not here: 380 x 380 on the hull roof by the radio operator's hatch [T1 Jack-block].

---
## 6. TRACK TOOL BOX (vehicle LEFT, under the left cleaner)
Best: W130 whole; W128 120,395,375,515.
- Angle-iron frame, outer width 455, x 1.045 to 1.500, top at s 0.330, 160 tall, **320 deep** (rear end o 0.32); 40 x 40 angles, triangular sheet gusset on each side, 25 x 25 front angle [T1 Rear-toolbox]. Position confirmed on W128: front face x 1.055-1.498, s 0.33-0.467. High.
- Box 440 x 305 x 150, lid 30, body 120. Lid slightly wider, sharp edges with small radius, long piano hinge on the plate side.
- Front, left to right as seen from behind: toggle latch x 1.44, strap 1.376, hasp with ring 1.28, strap 1.203, toggle latch 1.13. Two webbing straps go right over the lid, wire buckles, tails tucked down; brown-khaki, painted over.
- The box is a replica, the frame original (published). Colour #9D8C6F sides; lid darker and glossy.

---
## 7. REAR MUDGUARDS (2, mirrored; both folded DOWN in 2018)
Best: W128 0,480,400,720 and 1160,510,1600,790; W126 420,730,1600,1200.

### 7.1 Frame on the plate
- Flat frame 590 x 205 x 20, inner end **x 0.960**, outer x 1.55, top s 0.515, bottom s 0.725 [T1 Rear-mudguards, M]. High.
- Two windows: inner 260 x 165, outer 255 x 165; rails 20, uprights 25; bolt holes at the corners, 160 apart in height.
- Hinge tube along the top, 550 long, 7 knuckles, starting 60 from the inner end.

### 7.2 Folding plate
- Hangs from the hinge at **about 59 deg below horizontal**, 0.587 long down the slope: from (F -2.58, z 1.305) to the lip at (F -2.88, z 0.804). [M W128, W137 agree within 10 mm] high.
- Width: x about 1.03 to 1.60 including the inner part, plus an **outer flap** about 0.21 wide that starts lower than the main plate (its top edge is about 0.12 down the slope). The flap folds on a long hinge of thin tube with flat strips and countersunk slot screws.
- Two triangular pressed ribs stand on the main plate, one at the inner edge, one beside the flap hinge, about 60 high at the top, fading to nothing at the lip. Bottom edge folded into a narrow lip.
- Top edge of the right plate is cut in steps so the frame windows show through; the left is mostly behind the tool box.
- Flap has a sliding bolt: flat strip with a long slot, one hex screw, end bent up as a finger tab, mid-height.
- Colour #AEA288 to #D1C6B0 (they catch the light), red-lead chips #B35261 at corners and hinge on the right side.

### 7.3 Tail light: NOT fitted in 2018
Only its plate remains on the **left** frame: small plate x 1.34 to 1.44, s 0.59 to 0.68, with two round bosses about 30 mm at x 1.413 and 1.379, and **one loose wire** hanging. W128 215,495,265,540. No photo of 131 used here shows a lamp, so there is nothing to copy if one is wanted.

---
## 8. LOWER REAR: TENSIONER COVERS, TOW POINTS
Best: W128 430,590,520,715 and 1035,635,1120,755; 04/12 1780,1230,1960,1460.
- **Track-tensioner covers** (2): x +0.780 / -0.768, s 1.02 (z 0.81). Rounded cone about 0.17 across on an elongated 8-sided plate about 0.18 x 0.29; **one large hex bolt above and one below, 0.235 apart** (s 0.905 and 1.14). Weld bead round the plate. High.
- **Tow lugs** (2): the hull side plates continued rearward past the wall, x about 0.90 to 0.98. Side profile: round-topped lobe from s 0.745 to 0.94 with a round hole at s 0.83, then a narrower straight tail to s 1.21. Hole dia about 0.09 [E]. **No shackles or C-hooks** hang there in any rear photo of 131.
- **Towing bracket**, centre x 0.005: small plate about 0.12 wide, s 1.12 to 1.26, held by **3 hex bolts** (two at s 1.178, x +0.043 and -0.026, one above between them); two-jaw pintle below with a vertical pin and a short bright chain on the right. Rusty brown. Medium-high.

---
## 9. ENGINE DECK
Roof top z 1.800; plates 25 mm; frame ledges 25 below the top. Castings and grilles stand up to about 25 above the roof.
Best overview: 03/22 (whole deck from the rear, small); hatch: 04/14 whole; grilles: W135, W133, 04/15 0,480,700,2174, 04/08.

### 9.1 Lengthwise layout
| Edge | P | F | Source |
|---|---|---|---|
| Inlet grille front edge | -1.043 | -0.913 | grille length 0.770 back from the seam |
| Frame front / hatch front | -1.151 / -1.184 | -1.021 / -1.054 | T1 Rear-deck-support |
| **Seam inlet grille / solid panel** | **-1.813** | **-1.683** | T1 + M 04/15, exact match |
| Hinge pin, panel / outlet grille | -2.208 | -2.078 | M 04/15 |
| Seam hatch / rear deck plate | -2.325 | -2.195 | T1 + M 04/14 |
| Rear seat (against the rear plate) | -2.715 | -2.585 | T1 |
Across: centre hatch +-0.535; side castings x 0.535 to 1.529 (0.994 wide, published); then about 40 mm of side-plate top, with a small chamfer. Conf. high.

### 9.2 Centre hatch (hinged at the rear)
1.141 long x 1.070 wide. Verified on 131's own hatch, 04/14, all 12 points within 8 mm.
| Item | Position x, P | Size |
|---|---|---|
| Latches (4) | +-0.350, -1.254; +-0.475, -1.784 | dia 50 boss, 20 mm square stud |
| Sealing locks (6) | +-0.180, -1.244; +-0.490, -1.659; +-0.200, -2.270 | dia 40, 10 mm square socket, 4 slots |
| Grab rails (2) | +-0.457, -1.246 to -1.577 | bent round bar, about 18 mm, about 60 high [E] |
| Hinges (2) | +-0.395 at -2.325 | rounded pad about 0.165 wide, 0.18 forward onto the hatch, welded all round |
| Air slot | centre P -1.385, 0.531 x 0.061, round ends | in a raised rim 0.655 x 0.165 |
| **Vent cowl** | centre x 0, P **-1.90** | base dia **0.48-0.49** [M 04/14, medium-high]; total height about 0.12 [E] |
| Hold-open hook | base x -0.06, P -2.22, arm over the seam | welded trapezoid foot, forked, beak up |
- Cowl: low drum, slightly conical shoulder, flat lid of the same diameter, **star knob** with rounded lobes dia about 90 in the centre. Tan paint worn to grey metal: #CAC7C3 top, #9B9185 side.
- F = P + 0.13 for all rows.

### 9.3 Rear deck plate (131 has the early type, no triangular panel)
0.390 x 1.087, **19** countersunk bolts dia 30 (8 rear row, 2 more down each side, 7 front row) [T1 Rear-deck-plate]:
- rear row 22 from the edge: x +-0.525, +-0.425, +-0.325, +-0.050; sides 114 apart, four per side counting the corners; front row 0, +-0.130, +-0.260, +-0.525. Hinge notches 106 x 66 at +-0.395.
- **Snorkel cover, vehicle LEFT**, x +0.190, P -2.545: smooth domed casting dia 0.321, two ears with holes at +-0.195, height about 0.10 [E].
- **Screwed cap, vehicle RIGHT**, x -0.180, P -2.595: dia 0.170 outside, 0.125 inside, cross-shaped recess 100 x 27, in a raised ring.
- Small oil cap dia 0.083, x -0.028, P -2.630, same cross recess. Drain screw dia 50, x -0.255, P -2.452.
- Surface: rough casting texture, bare brownish grey where walked on, #B7AEAA.

### 9.4 Side castings (each side: inlet grille, solid panel, outlet grille)
**Inlet grille**, 0.994 x 0.770, upper slab 50 thick with bevelled outer edges, body 60 deeper [T1 Radiator-duct]:
- 3 lengthwise ribs (x about 0.80, 1.03, 1.26) make **4 rows**; each row has **8 curved slats, 9 openings**, pitch about 0.078 [M 04/08], slats about 25-30 thick on top, deep, gently bowed. Opening field x 0.594-1.47, P about -1.10 to -1.787. Counts medium-high (Sturmtiger casting, same part; 131 matches where visible), bow direction low.
- Recessed bolts along the inner edge, 140 apart: x 0.5575, P -1.225, -1.366, -1.506, -1.647, -1.787.
- **Fuel filler cap** on the centre rib near the front: x +-1.032, P about -1.18, dia about 0.17, cross recess; it replaces the front slats of the two middle rows.
- **Mesh (131 only, modern):** diamond expanded metal over the inlet only, no frame, spot-welded along the edges, cut round the cap. Diamonds long across the tank; about 45 x 18 [E from W133, low]. Outlet grilles have **no mesh**.

**Solid panel**, P -1.813 to about -2.25: thick casting, top swelling up to the hinge line, rough. Recessed socket bolts in dished holes: front row x 0.5575, 0.617, about 0.90, and by symmetry about 1.18 and 1.45; rear inner x 0.55, P -2.16; two at the outer edge P about -2.00 and -2.23.
- **Coolant cap** x +-1.03, P -2.00, dia 0.17-0.18, low dome with cross recess, on a raised square pad about 0.25 with softened corners. Pale green primer showing at its edge, #AEA787.
- Hinge: round pin at each end, thick rounded knuckles, finger recess in the middle of the seam.

**Outlet grille**, 0.994 wide, P -2.208 to -2.71 (0.50 long), hinged at its FRONT edge to the panel [M 04/15]:
- **5 rows** of slots, row pitch 0.088, each slot about **0.150 across x 0.063 lengthwise**, webs 25, pitch across 0.175, rows **staggered by half a slot** like brickwork. Rows 1, 3, 5 (from the rear): 5 full slots. Rows 2 and 4: a short 0.055 slot at each end and 4 full ones. Row centres P -2.68, -2.59, -2.51, -2.42, -2.33. Counts high for the inboard half, medium outboard.
- Slots have rounded ends and deep walls that lean, so from above you see lit slot walls, not black holes.
- **Hold-open hook** at x +-1.21, P about -2.33 to -2.56: triangular bracket with a cross pin and hex nut, flat arm pointing rearward, big forked beak curving up. W135 1010,195,1390,390. Position high (two photos and the published mesh cut-out).

### 9.5 V-shaped intake duct on the hatch
- Flat box sitting on the slot rim, full slot width, splitting into two flat arms running rearward past the cowl on both sides. The arms' footprints on the hatch end at x +-0.34, P -1.83 [M 04/14]. Each arm then turns from a rectangle into a round spigot, ending about x +-0.36, P -1.95, held by an over-centre wire latch.
- Height about 0.08-0.10 [E]. Best: W133 420,540,800,640; W135 0,60,330,200.

### 9.6 Hoses (4) and their clamps
- Corrugated metal hose, outside about 0.12, rib pitch about 11 mm [M W135 by the 132 mm flange, medium].
- **Outer pair:** from the duct spigots to the upper-elbow flanges, x 0.36 to about 0.8.
- **Inner pair:** beside them, from the lower-elbow flanges (x +-0.58) forward to x about +-0.22, P -2.08, where they simply **end in a flat round blanking disc** dia about 0.20 with small bolts, next to the cowl. They are not connected to anything.
- Two of the four are modern (published). In 2018 the outer left one was tan, the others blackened: #786950 tan, #535054 black, ribs rubbed bright.
- **Clamps (1 per side), modern:** two threaded studs on small square feet, with hex nuts, a flat bar bent over both hoses, box-section spacers above and below. Feet: left (0.50, -1.99) and (0.20, -2.15); right (-0.48, -1.96) and (-0.24, -2.17) as (x, P) [M 04/14] high. Black with worn edges.

### 9.7 Tow-cable clamps on the deck
Square block about 40, two studs, flat top strap, one wing nut and one hex nut: about x +-1.44 and x +-0.65, P about -2.05. W135 795,290,1020,570. The cable crosses the panel in a loop between them (dia 32 published for the hull cable; its run belongs to the hull area).

---
## 10. ANTENNA
- **Mount**, vehicle RIGHT rear roof: x about -1.36, P about -0.95 (F -0.82) [M 03/22, +-0.06, medium]. Flat oval black rubber foot, short tube, brass clamp with wing screw. 01/07 160,760,220,830.
- **Rod**: thin whip, about 2.0-2.2 m above the roof [M 01/03, medium]. Folded or removed in some photos.
- **Stowage tube**: straight, lies along the RIGHT roof edge, x about -1.48, P -0.79 to about -2.72, so about 1.95 long [M 03/22; seen also in 01/03 and 04/08], medium. Dia about 70, front end with a wider sleeve about 85 x 60 long, open, with a thin rod sticking out about 90 mm [ratio to the 32 mm cable, low-medium]. Held by small welded brackets. Sand paint.

---
## 11. TURRET REAR BIN
Best: W136 300,60,1330,580 (rear); 01/07 290,150,1230,850 (right rear, below); W134 950,120,1590,980 and W133 50,20,615,560 (left side).

| Item | Value | Source | Conf. |
|---|---|---|---|
| Inner curve | on the turret wall, R 1.160 about the turret axis | T1 Standard-turret-bin (survey of 131) | high |
| Outer face | R **1.560**, one smooth curve | T1, M W137 | high |
| Inner side edges | x +-0.583, P -1.003 | T1 chord 1.165 | high |
| Outer corners | x +-0.691, P -1.398 | side panels 15 deg to the centreline, flaring outward; M gives 15.4 | high |
| Bottom | z **1.950**, flat, 0.14 above the turret underside | T1 | high |
| Height | 0.682 at the wall, 0.637 at the rear; top falls 5 deg rearward | T1, M 0.672 / 0.641 | high |
| Notch for the turret lifting lug | centre, 0.250 wide x 0.150 deep x 0.234 down from the top, open to the wall | T1 | high |

- **Two lids** 0.470 x 0.270, left and right, hinged near the turret, set 90 from the inner edge; flat sheet with a turned-down edge about 15 over the rear face. The top between them is fixed.
- **Rivets**: one row along the top of rear and side faces, about 37 apart, small round heads; also a scattered group of about 12 on the left side panel, with one small open hole.
- **Latches, 2 per lid** at x about +-0.655 and +-0.33 on the rear face, just under the lid: hinged hasp over a staple. In 2018 **three carry modern padlocks**, the one at x +0.33 has lost its hasp and shows only a small riveted plate. Leave out the padlocks for a 1943 look.
- Left side panel: small slotted oval plate with 2 rivets, about mid-height.
- **Number "131"** on the rear: centred, height about 0.26 (0.25-0.27 on two photos), total width 0.40, top 0.085-0.11 under the lid edge; digits plain upright sans, stroke 34 mm, "1" with a short flag and no foot, "3" round. Red with NO outline. #BB6D70 in W128 light, #9F5258 in W127, brighter #D78A8F in W136.
- **Damage:** burst at x +0.13, 0.34 below the top, through the foot of the first "1": hole about 20 mm, cracks out to 120, sheet pushed in; torn flap 45 x 30 at x +0.09, 0.48 below the top; slanted oval hole 32 x 57 at x -0.51, 0.08 below the top; dozens of 5-15 mm pits, thickest left of centre; long soft dents at the right end and along the bottom edge.
- Colour: hull sand with faint green cloud patches, rubbed glossy. #99917F in W128.

---
## 12. COLOURS
Sampled as medians from untouched JPEGs. W127 and W128 are the reference (floor reads neutral, #BBBBC1); W136 is exposed about a stop brighter; 01/07 is warm lamp light and too brown. These are camera colours in museum light, not paint codes.

| Item | sRGB |
|---|---|
| Sand paint, lit / mid / shaded plate | #BCA880 / #A3926F / #7E6C4E |
| Plate between the shields, sooty | #6C5F45 |
| Plate under the right cleaner, deep shade | #423B34 |
| Bin, W128 | #99917F |
| Shields: scorched top / middle / painted bottom | #99837E / #8B716B / #A4987A |
| Muffler base | #3B3730 to #161617 |
| Hoses tan / black | #786950 / #535054 |
| Blanking discs, worn paint | #958672 / #656164 |
| Deck panel, dusty | #C8BBAB; dust in corners #B9AB93 |
| Outlet grille top | #8A7A64 |
| Steel cable | #7C7478 |
| Red number | #BB6D70 |
| Red-lead chips | #B35261 |
| Coolant-cap primer | #AEA787 |
Overall finish is semi-gloss, smooth and fresh; wear is dust in recesses, rubbed edges on the deck and rust only on the towing bracket, clips and baffles.

---
## 13. TODAY versus 1943 (choose one state)
Today only: diamond mesh, two modern hoses, blanking discs and hose clamps, modern baffle discs, padlocks, caps with chains on the cleaners, replica tool box, no rear cross. In 1943 there were square-pattern framed meshes on all four grilles (inlet 0.930 x 0.715, outlet 0.930 x 0.450) and a cross on the rear [T1 6820-museum-differences, Mesh-screens].

---
## 14. WHAT NO PHOTO OR SOURCE SHOWS
1. Starting crank: only a tiny image (01/17); length, bends and handle unknown. Clips are empty in 2018.
2. Tail light or convoy light on 131: absent; type unknown.
3. C-hooks: none seen on 131's rear. Not modelled, not described.
4. Exact cast shape of the muffler bases behind the shields, and how the tube seats in them.
5. True diameter of the muffler tubes (0.23 is scaled from a drawing, not checked on 131).
6. Shield sheet thickness, and the position of the lower stamped bead.
7. Heights above the deck of the cowl, snorkel cover, V-duct and hatch rails: estimates only, no level side view.
8. V-duct: no clean overhead view on 131; arm width and taper are from its paint marks and low side views.
9. Which way the inlet slats bow, and their true depth; outer half of the outlet slot rows (seen only at a flat angle).
10. How far the jack stands off the plate (o 0.13 is an assumption used to place it), and its hidden side.
11. Brackets of the antenna tube, and whether the tube was on the tank in 2018.
12. Hinge detail of the bin lids and the notch interior.
13. The outboard end of a pale tube seen behind the left cleaner in 03/22 (10,195,45,215): not identified, probably not part of the tank.
14. Underside and inner edges of the mudguards, and the folding support arm in its working position.
