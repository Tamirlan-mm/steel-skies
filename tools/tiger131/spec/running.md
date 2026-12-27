# Tiger 131 (Pz.Kpfw. VI, chassis 250122) - RUNNING GEAR AND TRACKS

Modelling spec. Frame: metres, x = vehicle LEFT positive, F = forward positive, z up, ground z = 0.
All x values are given for the LEFT side; mirror (x -> -x) for the right side except where said otherwise
(the swing arms and the track link are NOT mirrored, see 2 and 7).

## 0. How to read this file

Source tags
- **[T1]** published figure or drawing on tiger1.info (survey of hull 250122 and German drawings). Page named in brackets, prefix `https://tiger1.info/EN/`.
  "drawing scaled" = I measured the drawing against a dimension printed on it (reading error about 3 mm).
- **[P 01/13]** measured by me from that photo. Cameras for 01/05, 01/09, 01/10, 01/13 were solved from the tyre and disc
  circles (R 0.400 and 0.340) of the visible wheels, then bundle-adjusted together. Edge error 0.6-1.0 px, about 3-4 mm at the wheels.
- **[E]** estimate. Not a measurement.

Confidence: high = two independent sources agree within about 5 mm; medium = one good source; low = estimate or poor view.
Pixel regions are x0,y0,x1,y1 in the ORIGINAL photo of the pack. Photos 01/01-01/13, 01/17, 04/12 and 04/21 show 131.
01/28-01/36 are other Tigers and are used only for shapes that are the same.

### READ FIRST: three corrections to the working anchors
1. **Outer wheel plane.** The working anchor "outer rim plane |x| = 1.725" is not supported. In the camera solver it was a prior, not a result.
   The drawing chain (hull side 0.960, track centres 2.622 apart, wheel section scaled by the 725 mm track) gives the outer lip of the
   outermost wheel at **|x| = 1.783**, outer tyre wall 1.771. My own photo check (cross ratio of both tracks in 01/01) gives the track
   centre spacing 2.623 +-0.036, which agrees with the published 2.622. A photo tie to the fender-strip bolts gives a lower value, 1.755.
   Use 1.783; honest range 1.755-1.783. Confidence medium.
2. **Wheel axle height** is 0.500 (0.400 wheel + 0.100 link), not 0.51. [T1 Suspension-main-axes + Tracks]. High.
3. **Possible frame offset, unverified.** The published hull reference line 2.448 m behind the drive shaft falls at F 0.282 in our frame.
   If that line is the turret axis, our F 0.13 is about 0.15 m off. I did not establish what the line is. Low; the hull/turret areas should check it.

## 1. Master coordinates (left side)

| Item | F | z | x | Source | Conf. |
|---|---|---|---|---|---|
| Hull lower side plate, outer face | - | lower edge 0.465 | 0.960 (inner 0.900) | T1 Hull-dimensions | high |
| Belly plate underside (ground clearance) | - | **0.470** | - | T1 Hull-dimensions | high |
| Sprocket axis | **2.900** | **0.785** | - | P 01/09+10+13+05: F1+0.690 +-0.002. T1 chain gives F 2.900, z 0.792 | high |
| Drive shaft axis (hull hole) | 2.730 | 0.960-0.967 | - | T1: 170 behind, 175 above sprocket axis | medium |
| Wheel stations 1..8 | 2.2096, 1.6946, 1.1796, 0.6646, 0.1496, -0.3654, -0.8804, -1.3954 | 0.500 | see 2 | anchor + T1 spacing 515 | high |
| Torsion bar axes LEFT | wheel F **- 0.370**: 1.840, 1.325, 0.810, 0.295, -0.220, -0.735, -1.250, -1.765 | 0.590 | - | T1 Suspension-main-axes, Torsion-bars | medium-high |
| Torsion bar axes RIGHT | wheel F **+ 0.370**: 2.580, 2.065, 1.550, 1.035, 0.520, 0.005, -0.510, -1.025 | 0.590 | - | same | medium-high |
| Idler WHEEL axle (as restored, present tension) | **-2.047** | **0.591** | - | P 01/09+10, 6 cap bolts, 0.3-0.5 px | high |
| Idler crank pivot in hull | -2.055 | 0.665 | - | T1 (290 behind last arm hole, 200 up) | medium |
| Track centre plane | - | - | **1.311** | T1 2622 between centres, P 01/01 2.623 | high |
| Track inner / outer edge | - | - | 1.051 / 1.776 | T1 RoadWheelSpacing drawing scaled | medium-high |

Overall width over tracks 3.552 m. Note: 1.311 is the centre of the wheel/horn system (narrow 520 mm track centre), the 725 mm link is
wider on its OUTBOARD side: 0.260 inboard and 0.465 outboard of 1.311.

## 2. Road wheels: layout

Best photos: 01/13 [600,560,1000,1010] (station 1 and 3), 01/09 [350,800,1450,1060] (all stations from the side),
04/12 [0,1500,560,2150] (rear: tyre rows one behind the other, high resolution), 04/12 [1450,1560,1720,1690] (innermost wheel seen from under the hull).

8 axles per side, 5 rows, **24 tyres per side** [T1; also https://tankmuseum.org/tiger-wheels/ : 24 per side, about 800 mm, three per arm]. High.
- **Stations 1, 3, 5, 7 (odd, the ones whose full discs you see):** one double-tyred wheel (row 4) + one single wheel OUTERMOST (row 1).
- **Stations 2, 4, 6, 8 (even):** single wheel row 2, single wheel row 3, single wheel INNERMOST row 5.
- The front outermost wheel (station 1, row 1) IS fitted on 131 (many wartime Tigers had it removed).

Lateral planes, left side, metres [T1 RoadWheelSpacing, drawing scaled by the 725 mm track]. Medium-high, about +-4 mm relative to each other,
+0/-28 mm for the whole set (see correction 1). Photo check of the row 1 to row 2 step: 0.1153 measured, 0.1165 drawing.

| Row | Stations | Outer lip | Tyre tread | Flat back disc | Clamp flange (inner) | Dish faces |
|---|---|---|---|---|---|---|
| 1 | odd | 1.783 | 1.701-1.771 | 1.7045 | 1.683 | outward |
| 2 | even | 1.6665 | 1.584-1.654 | 1.588 | 1.5655 | outward |
| 3 | even | 1.5365 | 1.455-1.524 | 1.458 | 1.436 | outward |
| 4 | odd, double | - | 1.324-1.394 and 1.228-1.298 | 1.391 and 1.231 (faces) | 1.413 and 1.210 (outer faces of the flanges) | none, both faces flat |
| 5 | even | 1.085 (toward hull) | 1.098-1.169 | 1.165 | 1.186 (outboard) | **toward the hull** |

Guide horns run at x 1.198 and 1.4237, that is: between row 5 and row 4, and between row 4 and row 3. The double wheel runs between the horns.

### 2.1 Single wheel (rows 1, 2, 3, 5)
- Tyre outer radius **0.400**, tread width 0.070, visible rubber ring from R 0.340 to 0.400 (60 mm). Disc Ø680: published [T1 ExternalTyreWheels], my free fit gave R 0.3395. High.
- Solid rubber tyre with an almost flat tread and small rounded shoulders (about 6-8 mm, E). Raised moulded lettering **CONTINENTAL** on the outer wall,
  reading around the arc, letters about 20-25 mm high (E); seen on station 1 in 01/13 [625,640,660,790].
- Overall wheel width 0.100 [T1]. Body = a **flat steel disc** (back) welded to a **smooth conical dish** (front). No holes, no ribs, no bolts are visible on the dish side.
- Dish profile, distances measured inward from the outer lip plane "XO" (row 1: 1.783):
  - R 0.340: thin rounded metal lip, 5-6 mm wide, proud of the dish, bright where paint is rubbed. XO 0.
  - R 0.33 to 0.166: smooth straight cone going inboard, ending about 0.050-0.055 deep. [P 01/13, E for exact straightness]
  - R **0.166**: circular fillet weld bead, about 8 mm wide, where dish meets the hub plate. [P 01/13, +-4 mm]
  - R **0.135**: edge of a second, raised hub plate, shallow trench outside it. [P 01/13 +-3 mm]
  - **6 hex bolts on R 0.1105** (published 110; measured 0.1106), at 60 degrees, heads about 30 mm across flats (E), in plane XO - 0.055. High for the radius.
    Between them lie flat locking tabs, 3 per hub, each tab joining two bolts; tab corners bent up against the hexes.
- Back side: flat, tyre held by a bolted clamp flange (rim ring) standing 20-22 mm proud, bolt circle R about 0.300. Bolt count of this ring NOT verified
  (drawing suggests groups 15 degrees apart). Visible on 131 only on rows 4 and 5 in shadow.

### 2.2 Hubs (what is in the middle)
- **Odd stations (outermost wheel, row 1): deep open socket.** Round tube mouth with inner **R 0.085** (Ø170, measured 0.0855 at four points) and a thin raised rim, wall about 6-8 mm.
  Inside is a hollow cone narrowing inboard, painted the same sand colour, about 0.13 deep [T1: the removable outer hub is 135 long]; at the bottom a small hexagonal oil plug.
  In side light it reads as a dark hole. Best: 01/13 [735,725,815,820]; 01/09 [445,860,520,945].
- **Even stations (row 2): shallow closed cover.** Same 6-bolt ring, but the bore holds a flat dished cover about 25-30 mm deep (E) with a stepped ring and a central hexagonal grease fitting about 25 mm across.
  Best: 01/10 [1290,820,1360,880]; 04/12 [200,1690,310,1930]. On 131 the central fitting is painted dull red on at least some wheels (post-war lubrication marking).
- Hub between row 2 and row 3: flanged spacer, flange R 0.129, 0.095 long, bore Ø162 [T1 Hub-for-wheel-2]. Not visible from outside; a plain cylinder R 0.11 is enough.
- Odd hub joint between row 4 and row 1: Ø150 tube, flange R 0.128 with two sides cut flat to 220 mm, 0.135 long [T1]. Only seen through gaps; simplify.
- Rows 2 and 3 on the same hub: bolt patterns offset by 30 degrees [T1].

### 2.3 Double wheel (row 4)
Overall width about 0.202, tyre centres 0.096 apart, two flat faces, clamp flange with bolts on both faces, tyres R 0.400 [T1 Double-wheel]. Medium. Between the two tyres is a 26 mm gap.
Seen on 131 only through the gaps: 01/13 [560,560,640,900] and through the sprocket openings.

### 2.4 Colour of wheels
| Surface | sRGB sample | Where |
|---|---|---|
| Dish, lit | #bba77a | 01/13 (705,805), sd 3.7 |
| Dish, normal | #af9c6d | 01/13 (870,830), sd 2.3 |
| Dish, shaded | #9f8e63 | 01/13 (955,660) |
| Inside of hub cone | #74622c | 01/13 (776,780) |
| Same paint, dim hall light | #7e7665 | 01/10 (1386,899) |
| Same paint, flash/shade | #4c4d3d | 04/12 (258,2026) |
| Tyre side wall | #606164 to #70726d | 01/13 (730,615), (776,946) |
| Tyre tread, dusty and scuffed | #8d8573 | 01/13 (622,805) |
| Inner tyre in shadow | #1b1814 | 01/13 |

01/13 is a bright, HDR-like exposure (concrete floor reads #dad6cd). My suggestion for a neutral base colour is paint **#92845e**, rubber **#4a4b4c** with dusty tread **#6f6757**. These are estimates (floor assumed about 45 % reflective).
Wheels are one plain colour, no camouflage pattern on them. Wear: faint radial wipe marks and grey rubber smears on the lower half of the dish, bright metal in short pieces along the outer lip,
light grey scratches on tyre walls near the tread edge. Clean museum finish, almost no mud.

## 3. Swing arms, torsion bars, bump stops, shock absorbers

No photo in the pack shows a complete arm on 131. Everything here is [T1] unless marked.
- **Torsion bars:** full hull width, 16 bars, Ø55 (first and last Ø58), 1.890 long, axis z 0.590, all inside the hull just above the belly. Interior view 04/21 [40,20,350,264]: smooth bars in light
  blue-grey interior paint (flash-lit samples #bbbcbe to #dfdfe9), thick sleeve at the arm end, toothed anchor at the other, left and right alternating.
- **Arms:** the arm end that carries the wheel is 0.370 behind the pivot on the RIGHT side (trailing) and 0.370 ahead of the pivot on the LEFT side (leading). Drop 0.090.
  Effective length **0.381**. So left and right wheels line up exactly while the pivots do not. Medium-high.
- Arm body [E]: forged tapering bar, boss R about 0.075 at the hull, about 0.065 at the wheel, web about 0.05 thick, lying in x 0.975-1.075. Hidden behind the wheels except from below. Low.
- Pivot on the hull: round flange, about Ø0.21 with a ring of small bolts (E). Low.
- **Bump stops:** only for the FIRST and LAST arm on each side. Solid rubber block in a cast steel frame held to the hull side by 3 heavy bolts. For station 8 left the bolts are,
  measured from a tiger1.info photo relative to that arm's pivot, at (F, z) **(-1.449, 0.888), (-1.382, 0.771), (-1.494, 0.771)**, +-0.02. Medium-low. For the other three corners use the same offsets from their pivot, mirrored to the
  side on which the arm lies (E).
- **Shock absorbers:** HT90, also only on first and last arms, but **inside the hull**. Outside there is only a flat raised round flange on the hull side. Do not model cylinders outside.

## 4. Drive sprocket (one per side, front)

Best photos: 01/13 [270,430,650,870] (front three-quarter, sharp, best of all), 01/09 [140,680,420,960] (almost square-on), 01/05 (second angle).
Axis F 2.900, z 0.785. **20 teeth.** Two identical tooth rings: outer ring centre plane x **1.554**, inner ring x **1.068** [T1 Tracks drawing, sprocket holes at 1.311 +-0.243]. Medium-high.

| Feature | Value | Source | Conf. |
|---|---|---|---|
| Pin pitch radius, nominal | 0.4155 (20 x 130 mm) | geometry | high |
| Pin radius actually seen (stretched track riding up) | 0.428 | P 01/13 + 01/09, 10 pins | medium-high |
| Tooth tip radius | **0.436** +-0.006 | P 01/09 + 01/13, 10 tips | medium |
| Root of the gaps / rim outer edge | 0.385 +-0.008 | P | medium |
| Seam of the removable tooth ring (inner edge) | 0.337 | P 01/13 | medium |
| Ring bolts | **20, on R 0.3517**, one exactly under each tooth | P + T1 | high |
| Bolt-face plane | x 1.570 | P (outer lip plane - 0.213) | medium |
| Openings | 10, from R 0.168 to R 0.298 | P 01/09 + 01/13 | medium |
| Spokes | 10, 25-30 mm wide at the front edge, lying between ring bolts | P + T1 RM-W-sprockets | medium-high |
| Hub cap outer edge | R 0.155 | P | medium |
| Hub cap bolts | 5 on R 0.115 +-0.004, 72 degrees apart | P | medium |
| Filler plug | R 0.077 | P | medium |

Form, from outside in:
1. **Tooth ring.** Flat ring R 0.337 to 0.385, 12-15 mm thick (E), bolted on the OUTER face of the wheel rim, so there is a small step (about 5 mm, E) at R 0.337. Teeth: narrow blunt trapezoids, about 45 mm wide at the base,
   20-25 mm at the tip (E), with rounded tip corners; gaps are round scoops of about 45 mm radius. Teeth are bare dark brown steel, worn at the flanks; the ring itself is painted.
2. **Ring bolts.** Hexagonal nut with a short round bolt end projecting (nuts outside), about 30 mm across flats (E), painted over.
3. **Wheel disc.** 10 openings, each a rounded trapezoid: long side outside, corners rounded about 12-15 mm. Spokes are narrow at the outer face and spread inboard into deep webs, so each opening looks like a funnel;
   edges are soft cast radii.
4. **Hub cap, early domed type** (NOT the flat April 1943 type) [T1 AH-sprockets, TR0945-sprocket-hub]: one gently curved machined dome, with fine turned circular lines, stepped down at the edge through a bevel into a dark groove.
   5 large hexagonal bolts with conical points stand in round recesses about 75 mm across, cut into the dome, so the bolts project only a little beyond it. Hexes about 55-60 mm across flats, with bent lock tabs.
   One more hexagonal pointed bolt in the exact centre (no recess). One small round plug (recess about 30 mm across, pale metal centre, brown rust ring) midway between two of the bolts.
   On 131's left sprocket every hub bolt lies on the line of a spoke (every second spoke) and the plug lies on the line of the spoke between two bolts.
5. **Behind the disc.** The body between the two tooth rings is a bell: about R 0.17 behind the outer disc, widening to about R 0.33 at the inner ring, which has its own ring of bolts. Shape from 01/30 [900,710,1010,920] (Lenino Tiger, track missing; same part). Dimensions E, low.

Colour: disc #8d7c50 to #9a8963, dome #a69368 (01/13); deep web shadow #1f190d; bare teeth #60503f to #83725c. Paint chips are few; the outer edges of the spokes have thin light rubs.
Rotation is free; in 01/09 one spoke points straight forward and one straight back.

## 5. Final drive housing

Best photos: 01/06 [540,1330,640,1500] and [1420,1330,1540,1490] (both housings from the front, inside the tracks), 01/08 [330,790,440,900], 01/30 [1220,700,1330,860] and 01/31 [1310,990,1500,1100] (Lenino, same type, bolts visible).
- Outline [T1 Final-reduction-gearbox]: circle **R 0.310** about the sprocket axis, blended by tangents to a circle **R 0.160** about the drive shaft (F 2.730, z 0.960). Hull hole for the shaft R 0.100. Medium-high.
- Bolts: large circle R 0.280, small circle R 0.130, spacing 17.5 and 22.5 degrees; 16 bolts on the left housing, 17 on the right. Medium.
- From outside you see a smooth painted drum with a rounded front edge between the hull side (x 0.960) and the inner edge of the track (x 1.051), hidden behind the track from the side. It stands a few centimetres below the nose plate.
- Lower front, inboard of the drum: a separate thick protective plate follows the curve (R 0.322 to 0.328) at the lower front hull edge, with **5 deep round recesses Ø46 holding 30 mm nuts**. Medium.
  On 131 itself it is visible in 01/08 [330,790,440,900]: the smooth drum outboard, then a narrow step, then the plate, whose outer edge is a chain of straight cuts (not a smooth arc), with round recesses in its face.
- Colour as hull: #928062 lit in 01/06 (575,1420), #3b2a18 in shadow (1480,1400), #626265 in the cold light of 01/08.

## 6. Idler (rear, one per side) and tensioner

Best photos: 01/10 [1390,700,1620,960] (outer side), 01/09 [1440,770,1700,1060] (outer side), 04/12 [1720,1420,1950,1620] (INNER side of the right idler from below the hull). Form also in 01/29 [1250,850,1420,1050] (Kubinka, same family).

| Feature | Value | Source | Conf. |
|---|---|---|---|
| Diameter | **0.70-0.71** | P: pins wrap at R 0.377, minus 0.022-0.024 -> R 0.353-0.355. Published 700 mm for early idlers (forum quoting Jentz and Doyle, archive.armorama.com); 600 mm only from Feb 1944 | high |
| Axle | F -2.047, z 0.591 | P | high |
| Outer rim front edge | x about 1.38 +-0.02 | P 01/09/10, ellipse of the rim | medium-low |
| Tread width | about 0.17-0.19, centred on x 1.311, running between the two rows of horns | E from horn spacing 0.226 | low |
| Rim radial depth seen from outside | R 0.280 to 0.353 | P | medium-low |
| Ribs | **10, at 36 degrees**, thin (about 12-15 mm), from hub to rim | P, counted in 01/10 and 01/09 | high |
| Hub cap outer edge | R 0.158 | P | medium-high |
| Cap bolts | **6 on R 0.1417**, face plane x 1.500 | P, two photos | high |

Form: one-piece casting. Heavy plain rim; a dished web inside it with 10 straight radial ribs standing up from the web. Where the web meets the rim there are narrow curved slots between ribs (clearly on the inner side in 04/12 and on 01/29; dark on the outer side of 131).
The hub sticks out about 0.11 outboard of the rim and carries a large cap: flat flange with 6 small hex bolts, then a shallow bevel, then a wide smooth cone with a blunt centre, cone height about 0.05 (E). In both photos one rib stands vertical and one cap bolt is 14 degrees FORWARD of the vertical.
Inner side: smaller ring of small round-head bolts near the hull (04/12 [1830,1470,1870,1500]).
Colour: cap #62533f in dim light (same sand paint as wheels, dirtier); web #29221b (shadow and rust dust); rim worn to brown steel #362d21 in dim light, use a base of about #5a4a38 (E).

**Crank and hull mount** [T1 Track-tension]. Pivot F -2.055, z 0.665. On the hull side a heavy round bearing ring: face about Ø0.29, weld foot about Ø0.35, bore about Ø0.20 (ratios from a photo, medium-low), with two small index lugs on top 60 degrees apart.
The crank hangs almost straight down in the present setting; throw 0.075 from the coordinates, one photo of a loose axle suggests up to 0.12. Low.
**Adjuster cover on the hull rear plate**, one per side, best 04/12 [1810,1250,1890,1425] (right): thick elongated plate with cut corners, long axis vertical, one hex bolt at the top and one at the bottom, a smooth cone cap in the middle.
Size about 0.28 high, cone about Ø0.17 (E, +-15 %). Position about |x| 0.78 +-0.05, z about 0.68 +-0.06 (ratio from 01/17, low). In 01/17 [115,130,135,155] and [275,130,295,155] the covers are off and only the shaft ends show.

## 7. Track Kgs 63/725/130

Best photos: ground side 01/13 [130,480,300,800] and 04/12 [560,1650,1140,2150] (the best, high resolution, left track at the idler);
side edge and pin heads 01/13 [380,820,1000,1010]; running side 01/33 [1200,510,1880,900] (Munster, spare links, same link) and 01/13 [560,440,1000,600];
inner pin ends 04/12 [1360,1630,2100,1720].

### 7.1 Main figures
| Feature | Value | Source | Conf. |
|---|---|---|---|
| Pitch nominal | 0.130 | T1 Tracks | high |
| Pitch measured on 131 (worn pins) | 0.1329 (39 links of the top run), 0.1326 (bottom run) | P | medium-high |
| Width | 0.725 | T1 | high |
| Links per side | 96 published. I count **94 +-1** on the left side of 131 in 01/09 + 01/10 | T1 / P | high / medium |
| Height, running face to ground face | 0.100 | T1 | high |
| Pin axis below running face | 0.022 (top run 0.923 over wheels at 0.900; bottom run 0.0815 under 0.100) | P | medium |
| Horn height above running face | 0.100 | T1 drawing scaled | medium-high |

94 worn links of 0.133 and 96 new links of 0.130 have the same length, so **96 links at 0.1301 fit the measured path exactly** (see 8). Use 96.
131 has plain links, **no chevron cleats** (those came in about October 1943). High.
The **same link is used on both sides**; the right track is the left track turned 180 degrees about the vertical. The sprocket hole nearer the outer end is outboard on both sides. High.

### 7.2 Cross-section of a link, by x (left side) [T1 Track2 drawing scaled 0.419 mm/px, +-3 mm]
Heights h are measured from the running face (h = 0) toward the ground (h = 0.100).
- 1.051-1.077 inner end web, standing 9 mm above the running face; ramp down to 1.085; recess 15 mm deep at 1.091-1.116.
- Pin lugs, 52 mm deep, at x **1.116-1.181, 1.263-1.359, 1.441-1.506, 1.603-1.692**. The neighbour link has its lugs in the gaps between them (fingers interlock, clearance 3-5 mm).
- Horns: centred x **1.198** and **1.4237**, 26 mm thick at the base, 14 mm at the rounded top.
- Sprocket hole 1.531-1.577, about 46 mm wide; closed on the pin side by a U-shaped hook bridge, outer 1.511-1.597, 63 mm deep, whose hump stands 9 mm above the running face. The teeth of the inner ring run in the open gap at the inner end (x 1.068).
- Outer web 1.692-1.776: thin, 10-15 mm, tapering outward.
- **One transverse grouser bar** per link, about 30-35 mm wide in the direction of travel (E from photos), full depth, ending at x 1.7405 outboard. The ground face is rounded at both ends: inboard it rises over about 90 mm of width and 52 mm of height, outboard from about x 1.654 to 1.741.
- Three shallow notches in the ground face, 4.5 mm deep, about 45 mm wide, centred at x **1.222, 1.4005, 1.554**. They divide the bar into four bright worn pads. In photos the notches are orange rust bands, narrower than in the drawing.

### 7.3 Seen from the ground side (01/13, 04/12)
Behind the bar the link is a row of open pockets separated by thin curved ribs (6-8 mm). From the inner end outward: pocket - small rectangular window (back of the horn) - large centre pocket - small rectangular window - pocket - sprocket hole with the thick rounded hook bridge crossing it -
pocket - open three-sided pocket of the outer web. The ribs curve like fingers: they leave the bar at a right angle and bend sideways toward the lugs, so pockets are trapezoids, not squares. Horn backs of the next link can be seen through the windows.
Orientation: on the vehicle LEFT, on the front of the sprocket, the bar lies BELOW its own pockets; on the RIGHT it lies ABOVE its pockets. The same follows automatically if the link is yawed 180 degrees.

### 7.4 Seen from the running side (01/33)
Flat plates with stepped, square-cornered fingers (corner radius about 6-8 mm), nearly closed surface, thin zig-zag gap between links. Two horns: each a **thin upright tongue, long in the direction of travel**, about 90-100 mm long at the base, half-round top, slightly leaning edges,
with an oval hole about 35 x 20 mm at the base (visible as a dark bean in 01/09 and 01/10). The hook bridge appears as a rounded saddle beside the square sprocket hole.

### 7.5 Side view (outer end)
Each link end is a flat bone shape: the round pin boss at one end (boss about Ø42 mm, pin head about **Ø27 mm**, P 01/13 +-3), a slim upper edge along the running face, a dark hollow under it with one slanted rib, then the grouser foot below the pin. The foot has a narrow oblong slot.
- Outer pin ends: plain round flat heads with a slight chamfer, standing 3-5 mm out, outer face at x 1.755. Some carry a thin collar. Pins are smooth, about Ø28 (E).
- Inner pin ends: boss about Ø55 with the pin end inside a separate retaining ring (04/12 [1360,1630,2100,1720]); heads and rings about 5 mm proud.
- On the left track two pin heads have a small yellow paint dot; an adjacent rib at 01/13 (545,910) has a yellow scratch-like mark.

### 7.6 Colour and wear
| Surface | sRGB sample | Where |
|---|---|---|
| Worn bar pads, polished | #e1d5ce (overexposed), #c7c6bc | 01/13 (177,602), 04/12 (735,1770) |
| Rust bands in the notches | #e2ccb7, #dfc6aa (overexposed) | 01/13 (221,605), 04/12 (797,1752) |
| Dusty bar top on the upper run | #aea093, #6f6557 | 01/13 (287,468), (340,425) |
| Side ribs, steel | #897b6b | 01/13 (370,440) |
| Pockets | #7f7268, #847460 | 01/13 (280,575), (466,904) |
| Outer web, dry rust | #b7a183 | 04/12 (548,1717) |
| Pin heads | #8c8880, #a0998c | 01/13 (266,613), (400,845) |
| Running face, rubbed by rubber | #a39b8e, #696c63 | 01/13 (865,937), 04/12 (330,2170) |
| Horn | #322a1e, #615449 | 01/13 (502,855), (552,873) |

Suggested neutral base: steel **#6b6054**, pockets **#4d4238**, polished pads **#a8a49c**, rust bands **#a07a50** (E). In dim light (01/09) the track reads cooler, blue-grey.
Pattern of wear: pads shiny grey with fine cross scratches; edges light; pockets pale dry dust; brown rust only in notches, corners and around pins. No mud, no oil film, no paint on the links in use.
(The spare links on the nose plate are painted dark blue-grey and belong to the hull area.)

## 8. Track path

### 8.1 Behaviour
From the sprocket top the track drops in a hanging curve, reaches wheel height at **station 2 to 3** (F about 1.6), lies flat on the wheel tops to station 8, then rises about 4 cm onto the idler. Nothing sags between wheels (less than 5 mm).
The front run from wheel 1 to the sprocket hangs about 35 mm below the straight tangent; the rear run from wheel 8 to the idler about 30 mm below it. Bottom run is flat, on the ground from F about 2.27 to F about -1.55.
Highest point of the pin line z 1.200 at the sprocket (track ground faces reach z 1.28 there; keep the fender clear).

### 8.2 Control points, function ready
Pin line (centres of the pins), closed loop, from the lower front of the sprocket, up over it, rearward along the top, round the idler, forward along the ground. Centripetal Catmull-Rom through these points has arc length 12.50 m, and **96 equal chords of 0.1301 close it exactly**.
Mean distance to the 94 pins measured in the photos 5 mm, largest 21 mm (at the sprocket, where the model uses the unworn radius 0.4155 instead of 0.428).

```python
TRACK_PINLINE = [  # (F, z) metres
 (3.056,0.400),(3.177,0.475),(3.265,0.587),(3.311,0.722),(3.308,0.864),(3.257,0.997),(3.164,1.106),(3.040,1.176),(2.900,1.200),  # sprocket
 (2.773,1.180),(2.653,1.136),(2.529,1.095),(2.396,1.057),(2.270,1.022),(2.140,0.991),(2.008,0.968),(1.876,0.948),(1.745,0.932),   # hanging curve
 (1.560,0.922),(1.180,0.922),(0.665,0.922),(0.150,0.922),(-0.365,0.922),(-0.880,0.922),(-1.310,0.922),                            # on wheel tops
 (-1.580,0.928),(-1.710,0.938),(-1.840,0.950),                                                                                    # rise to idler
 (-2.112,0.962),(-2.231,0.920),(-2.330,0.840),(-2.396,0.733),(-2.424,0.610),(-2.409,0.484),(-2.353,0.371),(-2.263,0.282),          # idler, R 0.377
 (-2.075,0.200),(-1.945,0.157),(-1.820,0.123),(-1.690,0.095),                                                                     # down to wheel 8
 (-1.550,0.078),(-1.395,0.078),(-0.880,0.078),(-0.365,0.078),(0.150,0.078),(0.665,0.078),(1.180,0.078),(1.695,0.078),(2.210,0.078),(2.270,0.078), # ground
 (2.395,0.103),(2.525,0.143),(2.651,0.193),(2.779,0.249),(2.895,0.308),                                                           # up to sprocket
]
# offsets from the pin line, along the loop normal: running face 0.022 toward the inside, ground face 0.078 toward the outside,
# horn tips 0.122 toward the inside.
```

### 8.3 Ready pin positions for 96 links (equal chords of 0.1301)
```python
TRACK_PINS_96 = [
 (3.0556,0.3998),(3.1671,0.4669),(3.2525,0.5651),(3.3032,0.6850),(3.3143,0.8146),(3.2848,0.9414),(3.2175,1.0528),(3.1191,1.1379),
 (2.9992,1.1883),(2.8695,1.1991),(2.7425,1.1705),(2.6206,1.1250),(2.4966,1.0854),(2.3714,1.0501),(2.2458,1.0159),(2.1190,0.9869),
 (1.9907,0.9653),(1.8620,0.9461),(1.7327,0.9310),(1.6028,0.9234),(1.4727,0.9208),(1.3426,0.9212),(1.2124,0.9219),(1.0823,0.9220),
 (0.9522,0.9220),(0.8221,0.9220),(0.6919,0.9220),(0.5618,0.9220),(0.4317,0.9220),(0.3015,0.9220),(0.1714,0.9220),(0.0413,0.9220),
 (-0.0888,0.9220),(-0.2190,0.9220),(-0.3491,0.9220),(-0.4792,0.9220),(-0.6094,0.9220),(-0.7395,0.9220),(-0.8696,0.9220),(-0.9997,0.9218),
 (-1.1299,0.9214),(-1.2600,0.9216),(-1.3901,0.9230),(-1.5202,0.9256),(-1.6502,0.9327),(-1.7797,0.9448),(-1.9094,0.9561),(-2.0392,0.9654),
 (-2.1683,0.9489),(-2.2820,0.8857),(-2.3682,0.7882),(-2.4161,0.6672),(-2.4200,0.5371),(-2.3795,0.4135),(-2.2997,0.3106),(-2.1883,0.2435),
 (-2.0668,0.1968),(-1.9431,0.1563),(-1.8175,0.1223),(-1.6903,0.0950),(-1.5612,0.0787),(-1.4311,0.0777),(-1.3010,0.0780),(-1.1708,0.0780),
 (-1.0407,0.0780),(-0.9106,0.0780),(-0.7804,0.0780),(-0.6503,0.0780),(-0.5202,0.0780),(-0.3900,0.0780),(-0.2599,0.0780),(-0.1298,0.0780),
 (0.0003,0.0780),(0.1305,0.0780),(0.2606,0.0780),(0.3907,0.0780),(0.5209,0.0780),(0.6510,0.0780),(0.7811,0.0780),(0.9112,0.0780),
 (1.0414,0.0780),(1.1715,0.0780),(1.3016,0.0780),(1.4318,0.0780),(1.5619,0.0780),(1.6920,0.0780),(1.8221,0.0780),(1.9523,0.0780),
 (2.0824,0.0780),(2.2125,0.0780),(2.3421,0.0905),(2.4678,0.1240),(2.5903,0.1680),(2.7103,0.2183),(2.8282,0.2733),(2.9430,0.3346),
]
```
To seat the pins on the teeth, rotate the sprocket so that a gap centre (not a tooth) points at TRACK_PINS_96[4] = (3.3143,0.8146).

### 8.4 Raw measurement (left track of 131, photos 01/09 and 01/10), for checking
Top run, (F, z): (3.311,.933)(3.257,1.018)(3.167,1.117)(3.045,1.179)(2.910,1.207)(2.773,1.187)(2.653,1.140)(2.529,1.095)(2.396,1.059)(2.270,1.022)(2.140,.991)(2.008,.968)(1.876,.949)(1.745,.934)(1.612,.922)(1.474,.920)(1.344,.922)(1.212,.925)
(1.079,.923)(.948,.922)(.813,.922)(.677,.921)(.543,.921)(.413,.923)(.279,.925)(.146,.924)(.013,.920)(-.119,.922)(-.252,.925)(-.383,.924)(-.516,.925)(-.647,.925)(-.780,.924)(-.909,.926)(-1.040,.926)(-1.174,.925)(-1.308,.922)(-1.439,.926)
(-1.578,.928)(-1.705,.938)(-1.841,.947)(-1.971,.963)(-2.110,.963)(-2.236,.916)(-2.341,.829).
Rear and lower rear: (-2.412,.712)(-2.426,.573)(-2.400,.444)(-2.310,.325)(-2.198,.236)(-2.075,.194)(-1.945,.153)(-1.821,.122)(-1.710,.096)(-1.573,.078). Bottom run z 0.0815 +-0.004.
Front, going up: (2.395,.108)(2.525,.138)(2.651,.192)(2.779,.247)(2.895,.319)(3.020,.365)(3.124,.430)(3.238,.524)(3.308,.643)(3.335,.764). The top-run points come from two photos (+-4 mm), the others from one (+-10 mm).

## 9. What no photo or source here shows
1. The complete outside of a swing arm, its pivot flange and the arm-to-hub joint on 131.
2. Bump stops on 131 itself, and the exact positions of the front ones and the right-side ones.
3. The back (flat side) of the single wheels on 131: number and grouping of the clamp-ring bolts.
4. The body of the sprocket between the two tooth rings, its inner bolt ring, and the inner tooth ring on 131.
5. The final drive housing of 131 from the side. Its bolt circles are known only from tiger1.info and the Lenino Tiger; the front protective plate is partly visible in 01/08 but not all 5 recesses.
6. The idler tread width and its exact lateral position; the idler crank throw; the outer-side slots in the web (dark in every photo).
7. The right-hand track path. All path points were measured on the left side; the right side is assumed equal.
8. Direct proof of |x| 1.783 for the outer wheel face: no photo shows it against a sharp known width. Range 1.755-1.783.
9. True link count on the vehicle today (I count 94 +-1; 96 is the published number).
10. Undersides of the belly at the torsion bar anchors, drain plugs and escape hatch: not visible in any photo of the pack.
11. A colour chart or grey card in any photo. All neutral base colours are estimates; the sampled values are what the photo shows.
