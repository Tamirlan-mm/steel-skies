# Tiger 131 (250122) - HULL INSIDE - modelling spec

Measurement and description only. Nothing has been modelled.

## 0. Frame, datum, how to read the numbers

- Our frame, metres: **x** = vehicle LEFT positive, **F** = forward positive, **z** = up, ground z = 0, turret axis at x = 0, F = 0.13.
- Published drawings give distance forward of the turret axis (**s**) and nominal height above ground. I converted with **F = 0.13 + s** and **z = nominal + 0.04** (nominal turret roof 2.625 is 2.660 in our frame = +0.035; nominal turret underside 1.810 is 1.855 = +0.045).
- **KNOWN CONFLICT (must be settled before building):** by the Henschel drawings the outer foot of the driver's plate is at s 2.311 = F 2.44. The existing exterior camera fit (cam.json) put the front plate at F 2.618, and the road-wheel anchors also sit about 0.15 further forward than the drawings. So everything forward of the turret axis may need a common forward shift of 0.15-0.20, or a stretch. All my positions are internally consistent with each other in the drawing frame. If the hull shell is moved, move the front group (section 2-5) with the front plate and the rear group (section 7-8) with the firewall.
- Confidence: **H** published survey figure or read directly; **M** measured on a photo with a solved camera or a ratio to a known length; **L** estimate, order of size only.
- Photo names: `03/02` = `03_interior_crew_and_turret/02_*.jpg`, `04/20` = `04_interior_engine_and_drivetrain/20_*.jpg`. Pixel regions are x0,y0,x1,y1 in the ORIGINAL file.
- TI = https://tiger1.info/EN/ , BY = https://byrden.com/panzers/EN/ (surveys of Tiger 250122 at Bovington unless noted).

### How photo positions were obtained
- 03/01 camera solved (f ~2450-2710 px) from: glass frame 217 mm wide, two plugged holes 105 mm apart, roof/front-plate weld line, ventilator ring at s 2.010. Independent checks that were NOT inputs: visor centre came out at x +0.49 to +0.505 (published seat centre 0.505), and the panel hanger came out vertical to within 2 mm over 0.28 m.
- 03/02 joined to 03/01 by 34 common points. Panel scale is good to about +-8 %, positions +-0.03 to 0.05.
- 03/03 (only 400 px wide): solved from hatch ring, sponson edge, front plate foot and bin post. Check: grab handle measures 165 mm, published 170. Positions +-0.05.
- 03/04: fit is poor (error up to 4 px in 400). Positions there are **L**, +-0.08.
- 03/21: firewall plane scale 0.785 px/mm. Check: air slots came out at x -0.221, -0.111, +0.108, +0.218; published +-0.225, +-0.115.

## 1. Shell surfaces seen from inside

| Item | Value (our frame) | Source | Conf |
|---|---|---|---|
| Hull floor, inner face | z 0.535; plate 25 thick, underside 0.510 | TI Hull-dimensions | H |
| Roof, inner face | z 1.815; 25 thick, top 1.840 | TI Hull-dimensions, Roof-height | H |
| Clear height floor to roof | 1.280 | TI Hull-dimensions | H |
| Lower hull side walls, inner face | x +-0.900; 60 thick | TI Hull-dimensions | H |
| Sponson outer walls, inner face | x +-1.490; 80 thick | TI Hull-dimensions | H |
| Driver's plate, inner face | 9 deg from vertical; F 2.284 at z 1.815 to F 2.355 at z 1.36; 100 thick | TI Hull-dimensions + calc | H (shape), see conflict |
| Glacis, inner side | 60 thick, 10 deg from horizontal, meets foot of driver's plate at z about 1.35 | TI + 03/01 | M |
| Nose | outer nose tip s about 3.10 z 1.33; lower corner s 2.81 z 0.71 | calc from TI | M |
| Sponson floor | slopes DOWN to rear: z 1.404 at F 2.34, 1.335 at F 1.29, about 1.22-1.23 at firewall | TI Front-ammunition-bin drawing | M |
| Firewall front face | F **-0.900** (s -1.030), +-0.03; 10 mm steel | TI Firewall, Hull-layout | H |
| Hatch openings | centres x +-0.892 to 0.900, F **1.84** (s 1.713); clear diameter 510 inside, 560 outside, 45 deg edge | TI Hull-crew-hatches, Front-ventilator (HSK 3432) | H |
| Front ventilator hole | x -0.010, F 2.140, diameter about 0.25; ring lip under roof, 25 deep | TI Front-ventilator | H |

Construction details
- **Weld beads are big and obvious.** Roof to front plate: 2-3 stacked runs, band 25-35 mm wide, rippled, painted over in ivory (03/01 region 0,170,3394,560). Sponson floor edge to lower side wall: one fat bead 25-30 mm wide, runs the whole length, ivory (03/23 region 700,30,2600,1250; 03/03 region 0,140,190,200).
- Thin long straight weld or scribe lines on the roof underside (03/01 region 2150,150,2500,330).
- Two round plugged holes above the visor: diameter 55, rough ring of weld to diameter about 65, centres 105 +-4 apart, symmetrical about the visor centre, z **1.751** (138 mm up the plate from the glass centre). TI BT010-visor-holes confirms 131 has them closed. Conf M. Photo 03/01 region 280,270,835,500.
- **KFF 2 periscope base plate** under the roof, directly above the visor: flat plate about 0.52+ x 0.24, from x +0.11 to beyond +0.63, F 2.02 to 2.26, with **three round holes diameter 110-115**, centres x +0.578, +0.428, +0.267 (pitch 150-160), F about 2.13. Holes show thick turned-looking edges. Rear right corner is cut at an angle. Several hex bolts/nuts at its right end. All ivory. 131 really has this plate (TI RFM-Kff2-panel). Conf M. Photo 03/01 region 0,0,1960,370.
- **Superstructure support (gusset) at each front corner:** 30 mm plate standing in the plane of the lower hull wall (x +-0.90), joining front plate, sponson floor and hull wall. 300 above and 170 below the sponson floor, base 230 deep, sloping edge 19 deg, concave R 150 top, top edge bent over as a 120 wide flange with R 150 scallop. Ivory above, blue-grey below. TI Superstructure-supports, H. Photo 03/04 region 300,50,335,175; 03/03 region 160,60,190,145.
  - **Grab handle** on it: 16 mm rod, 170 long, 60 stand-off, corner radii about 20, ivory. H. Photo 03/03 region 180,93,198,136; 03/04 region 289,101,312,150.
  - **Red button/knob** at the lower rear corner of each gusset: diameter about 30, z 1.46, F about 2.30, colour #84473e. On both sides. Purpose not identified. M/L. Photo 03/04 region 297,142,311,156.
- **Cross brace** behind the hatches: 16 mm transverse plate at F 1.235-1.251 (s 1.105-1.121) across the roof and both sponsons, gussets about 155 long with scalloped edges at the side walls. Right side has a big rounded opening closed by a bolted panel; two round cable holes near the centre-line side. H. (TI Superstructure-supports, Radio-sponson-rear). No clear photo in the pack; edge seen in 03/02 region 1900,480,2169,1100.

## 2. Driver's visor, inside

Best photo 03/01 region 0,480,1450,1480. Centre **x +0.505, z 1.602, F about 2.32** (M, +-0.02).

| Part | Size | Conf |
|---|---|---|
| Cast frame (black) | about **0.49 wide x 0.30 high x 30-40 thick**, follows the 9 deg plate | M |
| Glass block | 240 x 85 flange, box 225 x 70 x 94 deep, visible glass 217 x 55; 5 thick sheets + thin inner pane | H (TI Direct-vision-blocks) |
| Glass holder | 250 x 88 outer, corners chamfered 10-12 | M |
| Handwheel | overall diameter **100**, rim section 14 | M |

Construction, from the photo
- Frame is one casting: a flat plate with raised rounded edges, top bar thin (about 30 high) with a step cut in the lower side. Both upper corners swell into large round lobes (radius about 45) covering the shield axles. Windows inside the frame show ivory armour behind.
- Main opening is stepped: wide at mid height (the glass sits there), narrower below. Inner edges have a 5-8 mm bevelled wall.
- Holder: rectangle with a black, cracked **rubber strip** along the top and another along the bottom (each about 215 x 14). One slotted countersunk screw in each corner, four in all.
- Two hinge lugs under the holder, 175 apart, each with a 3-leaf knuckle and pin.
- Two **ball-end lever catches** above the holder, 180 apart, levers pointing towards each other; ball diameter 14, arm 45 long. Left pivot is a plain domed pin, right pivot a castle nut.
- **Handwheel**: five finger lobes and five round-ended windows, black gloss, bright hex nut with blue nylon insert in the centre. It sits at the LOWER RIGHT corner of the frame (seen from the seat), centre 185 right of and 105 below the glass centre, stands off about 70.
- Oiling points: bright steel plungers diameter 18 with centre dimple, each surrounded by a **red painted ring** diameter 28. Four are visible: lower left, far lower left, centre-right low, top right. A fifth is partly behind the handwheel.
- Hex bolts AF 17-19 in the corners, black.
- Small black shelf/tab 45 long on top of the right lobe with a loop of thin bare wire above it.
- **Ivory block to the right of the frame**: 70 x 165 x 30 proud, long corners chamfered 10. It is the locked end of the side armour cover's tab (TI Drivers-vision-port). There is a matching one on the left (not in shot). Published hole pattern outside: tab slots +-255 from centre; shield axles +-138 across, 145 apart vertically (M, scaled from TI photo).
- Below the frame, on the ivory strip: a vertical double-strap hanger with a cross bolt (AF 17), holding a ring clamp behind the steering wheel hub.
- Guard-bar bolts: five M20-type nuts in a row 104 apart along the plate foot, centred on the visor (TI Drivers-vision-port, scaled, M).

Colours: frame #2b2c34, sheen #a0bbbf at grazing light; rubber #5d686e lit; red #763434.

**Two welded ivory strips on the front plate**, splayed like an inverted V, left one from x +0.11 (z 1.76) to x +0.165 (z 1.55), 28-35 wide, 205 long, 6-8 thick, one screw near each end (03/01 region 1445,420,1630,1010). The mirror strip is in 03/04 region 105,55,130,152. They carried the ventilator duct. **The duct itself (sheet metal, 200 wide, 70 deep box splitting in two legs; TI Front-ventilator) is NOT in 131's restored interior photos.** Leave it out.

## 3. Driver's controls

### 3.1 Steering wheel - 03/01 region 0,1190,1210,2100; 03/02 region 150,1880,560,2716
- Centre **x +0.53 +-0.03, F 2.11 +-0.05, z 1.31 +-0.03**. Plane leans about 15 deg: the wheel axis points rearward and 15 deg up. M.
- **Outer diameter 0.36 +-0.03**, rim tube 30 thick including tape. M (triangulated from two photos; cross-check: centre nut comes out 41 mm across flats, which is a standard size).
- **It is not a full circle.** Rim covers about 255 deg and is OPEN at the bottom. Rim ends are rounded and stick out about 10 deg past the lower spokes.
- **Four spokes** at about 43, 134, 207 and 334 deg (0 = right, counter-clockwise, seen by the driver). Flat bright aluminium with a slight ridge, 28 wide at the rim, 40 at the hub. Hub diameter 52, domed hex nut AF 41.
- Rim wound with glossy black tape, spiral turns 12-15 wide, each turn visible. Rim #3a4352, spokes #d7e2e9 with small dark pits and scratches, nut brownish steel.
- The published note that LATE Tigers had 2 spokes does not apply to 131 (TI Hachette-steering-wheel).

### 3.2 Instrument panel - best 03/02 region 300,1180,2110,1900 (straight-on); 03/01 region 1440,850,2920,1990
**It faces the driver, i.e. it faces vehicle LEFT, not rearward.** Its long side runs fore-and-aft above the gearbox. Confirmed by TI BOV-added photo 3.
- Face: **0.60 long (fore-aft) x 0.19 high**, scale +-8 %. Box about 60-80 deep. M (depth L).
- Position: front end F 2.26-2.29, rear end F 1.67-1.69; top edge **z 1.525**, bottom edge z 1.345. x at top edge +0.155 (front) to +0.197 (rear), x at bottom edge +0.20 to +0.25. The face is tilted about 15 deg so it looks slightly upward, and is turned about 4 deg so that the rear end is nearer the driver.
- Hangs from the roof on **one flat black strap**: 90-95 wide, about 8 thick, 0.28 long, vertical, broad face rearward, x +0.046 to +0.14, F 2.02, top foot bent forward 45 with a hex bolt. Stamped number "2733 1..." down the rear face (partly read). 03/01 region 1840,50,2195,970.
- Black semi-gloss over brush marks, edges rounded R 3-5. #24232e in shade, #737d7f in flash glare.

Layout. **u** = mm from the front (driver's left) edge, **v** = mm down from the top edge, on a 600 x 190 face:

| Item | u | v | Size | Details |
|---|---|---|---|---|
| Upper rotary switch | 35 | 33 | hex nut 40, lever 38 long | grey paddle lever pointing down. Label below, 85 x 10 white: "Schaltbrettleuchten" (partly hidden, read as "...brettleuchten") |
| Lower rotary switch | 34 | 97 | same | label "Abblendschalter" (partly hidden, "Abblend...er") |
| Rev counter | 163 | 96 | body diameter **125**, dial 108 | black dial. Numbers 300 500 1000 1500 2000 2500 3000 3500 clockwise from top. Segmented rim scale: white, then **green arc 1500-2400**, short white, **red arc 2500-3200**, white. White pointer, black centre cap 33 |
| Speedometer | 288 | 45 | body **90**, dial 74 | white dial, "km/h", 0 20 40 60 80 clockwise from upper right; odometer window above ("00681"), trip counter below, brass reset knob diameter 13 at left |
| Coolant gauge | 370 | 32 | body 70, dial 48, stands proud 22 | black dial with white arc 0 4 8 12, "C x10 COOLANT" in ENGLISH. Modern/British replacement |
| Oil pressure gauge | 289 | 150 | body 66, dial 52 | white dial, "Oel", "kg/cm2", 0 1 2 3 4 6 12 |
| Red lamp | 362 | 86 | bezel 38, lens 30 dome | grey-black ring |
| Label "Kraftstoffpumpe" | 321 | 99 | 37 x 11 | white, 2 rivets |
| Starter push button | 363 | 125 | 30 | black bakelite, ringed rubber boot |
| Ignition switch | 362 | 150 | 14 | positions "2 1 0" engraved below. Round steel key with a 105 long cross rod |
| Bosch plate | 457-527 | 2-56 | 70 x 54 | black with white letters: "Nicht Anlassen, solange Motor oder Anlasser sich bewegen. Sobald der Motor anspringt, Druckknopf loslassen. ROBERT BOSCH G.m.b.H. STUTTGART" |
| Type plate | 527-603 | 0-43 | 76 x 43 | pale brass/ivory, "Pz Kpfw Tiger Ausf E / Turm Nr / Fahrgest No", empty boxes, 4 rivets |
| Suppression plate | 529-602 | 42-66 | 73 x 24 | "Entstört nach Gruppe [ ]", 2 rivets |
| Fuse box | 462-577 | 65-192 | 115 x 127, recessed | **4 reddish-brown bakelite covers**, 2 x 2, each 49 x 60, R 4 corners, one slotted screw in the centre. Centre column of 8 screw terminals, 12 each |
| Left label strip | 449 | 68-189 | 20 x 121 | white: Abblendlicht links / Abblendlicht rechts / Turm-Sicherungen / Schaltbrettleuchte / Kraftstoffpumpe / Steckdosen |
| Right label strip | 589 | 68-189 | 20 x 121 | Fernlicht links / Fernlicht rechts / Abstandrücklicht / Standlicht rechts / Standlicht links |

On the top edge: two black **sausage-shaped panel lamps** (72 long, diameter 27, dome ends), swung on bent wire arms from 2-screw clamps at u 226 and u 330. Two round grey **sockets** with screw-in caps (diameter 38, side entry) at u about 435 and 485, each on a 2-screw flange. All gauges have black rubber or rope-like sealing rings.
Below: a loose bundle of 6-8 **braided metal-sheathed cables** diameter 8-10, silver-grey, drooping to the gearbox (03/02 region 400,1800,1400,2050).
Colours: bakelite #423539 to #2e1e29, chipped tan edges; enamel plates #babd9f; labels #d4d6d1; tacho green #52837a; dials #e7f0f2; lamp red #6f3f44.

### 3.3 Gear selector (Olvar pre-selector) - 03/02 region 440,1910,1140,2716; 03/01 region 1430,1580,1980,2155
- On the LEFT rear side of the steering-unit/gearbox joint, face towards the driver. Drum centre x +0.24, F 2.15, z 1.20 (M, +-0.05).
- Black dished disc, diameter **120**, numbers **8 7 6 5 4 3 2 1** engraved white on the rim across the top (8 at front, 1 at rear), one slotted screw on the face. Behind it a **toothed blue-grey drum** diameter 115, 70 deep, with square notches 6 wide at 12 pitch and long slots in the side.
- Dark engraved instruction plate 85 x 85, tilted, on a bracket above the drum (text not readable).
- **Two black ball knobs**, diameter 50 and 40, on 12 mm grey rods to the right of the drum.
- **Direction lever** below the drum: vertical 14 mm rod with a clevis. White hand-painted letters on the casing beside it, top to bottom in 03/02: **R, N, F** (R nearest the drum), 25 high. English, post-war.
- Thin bare control wire with a brass adjuster runs back along the gearbox (03/02 region 830,2070,1670,2230).

### 3.4 Brake levers, pedals, linkage
- Two large steering-brake levers, one each side of the seat, pivoted near the floor. Left lever slants forward; bare worn steel tube diameter about 28 (03/03 region 222,205,242,245). Position of top ends L.
- Left brake mechanism: cast bearing and cam group on a **floor pad plate** centred x +0.695, F 2.07 (s 1.936), bolt pattern 250 x 125, plate with a rectangular window (TI Brake-actuator, H). Turnbuckle rod goes up to the brake's red-painted arm.
- **Cross shaft** diameter about 45 runs under the gearbox to the right wall at the same F, with a universal joint near the seat (TI Brake-actuator, M).
- Pedals: accelerator, clutch and foot brake exist, but **no photo in the pack and no survey page shows them**. Do not copy the game's shapes as fact.

### 3.5 Driver's seat - 03/03 region 130,222,240,255 (top of back only)
- Seat centre **x +0.505** (131 only; drawing 0.520). TI Drivers-seat-stand, H.
- Stand: two inverted-U side plates joined by **two arched tubes** with triangular gussets. Top rails 300 apart, about 475 long, flanged 40. Each rail has 5 + 5 holes: group length 120 (30 pitch), 155 between groups, diameter 12 and 10. H (BY Drivers-seat).
- Feet bolted to four welded pads at F **2.20** and **1.82** (s 2.071 and 1.686), x +0.67 and +0.37. In 131 raised about 40 on spacers. M.
- Seat pan: bent tube 25, about 0.38 wide x 0.41 long, four rows of zig-zag flat wire springs; F 1.74 to 2.15 in mid position. Pan height z 0.85-0.90 (L, from eye height at the visor).
- Back: tube frame with rounded top corners, 0.41 high, hinged at the pan's rear, leaning 10-12 deg, same springs, green-black gloss tube #1f1d1d, removable cushion. In 03/03 the back shows bare wire springs with tan cloth. Clamp handle on the left of the hinge.
- Hull floor at the seat is crowded: arms, shafts, cam group all visible between the rails.

### 3.6 Low floor panel behind the driver - TI Driver-floor-panel (shape H, scale L)
- One piece, about 0.58 wide x 0.53 deep (+-10 %, the drawing has a scale bar without a figure). Flat at the rear, front half bent down about 6 deg. Notches at the front corners. L-bars below.
- Lift-out hatch about 0.34 x 0.29 with **4 finger holes** (two pairs), tool bin below it. Oval strip holder for an oil can behind. Slot about 0.05 x 0.18 to its right. Headset box about 0.09 x 0.18 x 0.18 at the right edge. No photo in the pack.

### 3.7 Left side of the driver's bay - 03/03
- **Gyro compass** (Kurskreisel, 8-type) on an ivory twin-upright sheet bracket standing on the sponson floor against the front wall. Centre x **+1.08**, F **2.23**, z **1.59** (M). Body **0.195 wide x 0.19 high**, bracket feet at z 1.41. Photo 03/03 region 116,75,162,142; front detail 03/25 region 200,300,2165,2808 (serial "2444").
  - Black cast body, roughly octagonal. Window 0.53 of the width, white rimmed, two horizontal scales: upper black (command), lower orange-yellow (tracking), 12 divisions, vertical hair line. Red warning window at upper left. Round "Fest/Frei" window at lower right. Large push-turn knob below centre with a knurled skirt and red-brown centre dome. Small knob on top. A/E switch on the right side. Threaded connector below. TI/BY Gyrocompass.
  - Bracket ivory with scratches.
- **Modern box** above it: ivory plastic, 0.18 x 0.11 x about 0.05, 4 small lamps and 3 slot switches, z 1.69-1.80 (fire system; TI BOV-added). Omit for 1943, include for "as restored".
- Thin black cable from a roof fitting to the front plate, one drip loop.
- **Cover strip** on the blue-grey hull wall under the sponson edge: 0.61 long x 0.08 high, F 1.62 to 2.22, z 1.27-1.35, two round-head screws 0.39 apart. M. 03/03 region 63,155,176,202.
- **Tool box** on the wall behind it: blue-grey, lid top worn to ivory-grey, one big toggle latch, front end at F 1.63, lid at z 1.25. 03/03 region 0,197,88,255. #6b767b.
- Hatch balance spring above: see section 10.

## 4. Front ammunition bin "K" (6 rounds, left of the driver)
Photo 03/03 region 0,55,120,150. TI Front-ammunition-bin. H unless marked.
- Sits on the left sponson against the outer wall: x +1.23 to +1.49 (260 wide), F **1.29** (rear) to about 2.29 (front). 1005 long at the top, longer at the bottom because the front end is sloped 9 deg. 418 high at the rear. Top 62 below the roof (z 1.753).
- 2 mm sheet over a U-section frame. No back shell.
- Opening 720 wide, starting 118 from the rear end, so the front 0.165 stays closed by a flat ivory panel (seen between the shells and the gyro).
- Door folds DOWN: three hinged leaves 125, 100 and the rest, piano hinges, 3 pressed ribs on the lower leaves, two latches. In 03/03 it hangs open and lies on the sponson floor.
- 6 rounds, 2 across x 3 high, vertical pitch 130, noses forward, in wooden cradles on ivory rails with small snap clamps.
- Rounds: HE 932 long, AP 869 long (TM E9-369A via https://collection.lonesentry.com/manuals/88mm-antiaircraft-gun/ammunition-german-88-mm-aa-gun.html, H). In the photo: **dull brown-bronze cases #45371d, black projectiles #161412, light driving-band edge**.

## 5. Radio operator's station

### 5.1 MG 34 in ball mount (Kugelblende 100) - 03/01 region 2430,340,3394,1010; 03/04 region 128,5,282,165; 03/02 region 700,560,1560,1200
- Ball/bolt circle centre on the front plate **x -0.608, z 1.618** (M, +-0.02, from three bolts). Bolt circle radius **141**.
- Ring plate ivory, held by large hex bolts AF 32-36 wired in pairs with twisted safety wire. Three are visible at 21 deg above, 21 deg below the horizontal on the left side, and near the top. The angles fit **8 bolts at 45 deg**; the total count is an inference (L).
- Ball itself: ivory with big worn patches down to **red primer** #704a39, on the lower left.
- **Balance spring**: black coil, 45 diameter, 12-13 turns, about 130 long stretched, wire 5. From a bolted ivory lug at the roof/plate corner (x -0.46, z 1.80) diagonally down to the mount frame (x -0.55, z 1.68).
- MG 34 body black, butt removed, rear cap round diameter 50 at the upper right.
- **Head pad**: round leather mushroom, diameter 0.21 +-0.02, 45 thick, cracked dark brown #1e1716 with worn light rim. On a **bent black tube** diameter 14 that rises from the mount's right side, bends 90 deg and enters the pad from the right. Pad centre about x -0.37, F 1.98, z 1.74 (L).
- **Brow pad**: crescent of dark brown rubber around the eyepiece, open below, 0.19 across, section 40. #3d3838.
- **KZF 2 telescope**: dark green #23281d tube diameter 32 with a cast prism box (30-35 square) at the front lower left, brass ring half way, black eyepiece diameter 20. Runs parallel to the gun, lower and to its LEFT. Eyepiece about x -0.42, z 1.57.
- **Shoulder/hand tube**: straight black tube diameter 45-48, 0.16-0.18 long, hanging down from the mount, slightly inclined. Domed black knob diameter 80 behind it.
- To the right behind the gun: ivory pressed **splash panel** with stencilled black text "...einsatz".
- Sizes marked without a source are ratios to the bolt circle, L.

### 5.2 Radio rack - 03/04 region 0,0,120,235
- Hung from the roof above the gearbox, right of the panel, sets facing the operator (facing right/rear). About x +0.10 to -0.30, F 1.6 to 2.0, z 1.15 to 1.75. L (position), H (that it hangs there).
- Three slots: two above side by side, one below left (BY/TI Radio-wiring). Built of blue-grey angle and flat bar, bolted; each slot has **felt or leather strips 0.045 wide with 3 bright rivets** at the front and rear edges, light spring clips, diagonal braces. #a2b6c1 lit, #5c6871 shade. Strips #7a7971 brown.
- Set boxes: **314 wide x 199 high x 178 deep**, 1 mm steel, two toothed rails on top 18 wide, 274 apart (BY Electronics-boxes; US manual TM E 11-227 gives 318 x 190). H.
- In 131 today: transmitter 10 W.S.c top right, receiver Ukw.E.e lower, and a wrong receiver of another type sticking out at top left; not wired (TI BOV-radio). Faces: black-grey crackle paint, small dial window, vertical yellow stripe on the receiver, black knobs.
- **In photo 03/04 the rack is EMPTY.** In 03/01 and 03/02 (another date) it is not fitted at all.
- Modern "12V to 24V power control box" about 0.16 x 0.13, black face, red guarded switch, hung between visor and rack, plus a third box on the back of the rack (TI BOV-added). Not in the pack photos.
- Intercom box "Kasten Pz 20" under the centre of the cross brace: 106 x 64 plate face, lugs 80 x 80 (BY Bordsprechanlage-20). H size, no pack photo.

### 5.3 Right sponson, front bay - 03/04 region 300,50,400,242; 03/02 region 1400,560,2169,1230
- Splash panel along the side wall carrying up to **8 MG belt bags** in a row on a top rail; front wall 3 bags; rear wall 3 bags plus the MG tool box. Panel ivory, 1-1.5 mm, held on two rows of welded lugs (5 upper, 3 lower). TI Radio-sponson-side-front, -rear. H.
- Stencil **"Gurtsäcke"** on the panel, black, letters 12-15 high (03/04 region 369,69,390,75).
- MG tool box: **180 x 225 x 48**, marked "MG Werkzeug" (BY MG-tool-storage). H.
- **MG accessory/ammunition box** on the sponson floor: blue-grey, about 0.33 x 0.20 x 0.10, wire handle on the lid, two wire-loop latches, vertical ribs; standing on a small tray. #5c6871. 03/02 region 1440,800,1880,1090; 03/04 region 365,112,400,185. Size L.
- Ivory conduit diameter about 20 runs along the sponson edge bead, bending down behind the gusset (03/04 region 285,150,400,235).
- Black padded **back rest**: curved bolster about 0.09 thick, 0.42 long, vinyl, on a blue-grey swinging arm with a square rubber block (03/02 region 1840,690,2140,1250). L.
- Operator's seat: cushion fixed to a floor panel; two EUa transformer plates beneath it near the side wall, U10a transformer under the panel just behind him (TI Radio-transformers). H (layout), shape of cushion not seen.

### 5.4 Roof lamp - 03/02 region 1275,420,1700,560
Black strip lamp about 0.11 long on an ivory 2-bolt plate, centre about x -0.34, F 1.85. Fed by a braided cable diameter 7 held by ivory P-clips. M.
Roof clamp next to it: ivory block 45 x 95 with a cross bar and a socket-head screw (03/02 region 1590,60,1900,310).

## 6. Gearbox, steering unit, brakes, shaft

### 6.1 L 600 C steering unit
- Transverse, in the nose, on the drive-shaft axis: F **2.578** (s 2.448), z **1.012** (175 above and 170 behind the sprocket axle). TI Suspension-main-axes, H.
- Shape: horizontal ribbed casting as wide as the space between the brakes. Upper half is a long **smooth cylinder** (03/04 region 200,163,250,242), flat bolted joint flange behind it with hex bolts AF 24-27 at about 90 pitch, eye bolts for lifting. Its top reaches just below the foot of the driver's plate, z about 1.33. M.
- Best shape reference: 04/19 region 300,150,1700,1300. **Not Tiger 131**: cut-away museum exhibit, same units.

### 6.2 Olvar OG 40 12 16 gearbox
- Behind the steering unit, slightly RIGHT of centre. Gap left for it between the front floor frames is x +0.159 to -0.238 at F 0.84-1.14, so its centre there is about x **-0.04** (TI Hull-floor-panels, H).
- Top cover: long flat sheet/cast lid, z **1.24-1.25**, left edge at x about +0.18, from about F 2.0 rearwards; round hole diameter about 90 near the front right, spring clips and two hinged lugs for the cover (03/01 region 1980,1880,3394,2155; 03/04 region 0,205,125,242). M.
- Along its left top edge: a **black engraved oil/gear scale strip** about 0.33 x 0.013, rivets 100 apart (03/02 region 1095,2035,1960,2085). Text is number groups with diamonds and arrows, not fully readable.
- "ACHTUNG! ..." black data plate, elongated hexagon, about 0.11 x 0.035, 6 screws (03/02 region 1100,1955,1390,2030).
- Large flat blue-grey side sheet covers the left side in 03/02 (region 1070,2200,2169,2716), hex bolts at the edge.
- Overall length, width and weight: no published figure found. Take the envelope from F 1.0 to 2.3 and width 0.45-0.55 as an estimate, L.

### 6.3 Brakes - 04/20 region 100,20,200,140
- One on each inner side wall, on the drive-shaft axis (F 2.578, z 1.012). TI calls them large drum brakes; the visible part is a **finned round housing**.
- Housing diameter about **0.50 +-0.07**, axial thickness 0.13-0.15 (L, ratio to the 125 mm swing-arm tube). Rim faceted, about 40 radial ribs on the face and square lugs with bolts around the rim. Bright steel hub diameter 0.13 with splined stub towards the centre.
- Colour: red primer in 04/20 #94423b (during restoration); **finished tank blue-grey** #444c50 (03/03 region 190,150,250,232). A flat sheet guard band covers its rear half.
- Linkage on the wall: vertical return spring, red arm, turnbuckle rod.

### 6.4 Slip-ring and pump unit under the turret - TI Turret-junction, H
- Centred on the turret axis (x 0, F 0.13). Slip ring: diameter **292**, neck 170, total 155 high, body 95; 4 small + 3 large hex bolts on top; two hose outlets.
- Below it a cast bevel-gear housing with round flanges front and rear: diameter about 0.18, 8-9 bolts. Bilge pump and lever at one side. Corrugated metal hoses diameter 25. Cast parts pale grey-green/ivory, slip ring dark blue-grey.
### 6.5 Propeller shaft
- Runs from the firewall to this unit and on to the gearbox, **completely under the floor panels**, on the centre line. There is no raised tunnel through the fighting compartment in the survey plans. Tube diameter and exact axis height: not published. Use 0.10-0.12 diameter, L.

## 7. Under the floor

### 7.1 Torsion bars and arms - best 04/21 (whole image, looking FORWARD, vehicle left at image left), 04/20 region 0,140,400,255
- 16 bars, axes at **z 0.635**, spacing 515, right and left sets offset 225. H.
- Axis F (= 0.13 + s; drawing datum may be up to 0.03 too far forward):

| Side of arm | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Right | 2.428 | 1.913 | 1.398 | 0.883 | 0.368 | -0.147 | -0.662 | -1.177 |
| Left | 1.688 | 1.173 | 0.658 | 0.143 | -0.372 | -0.887 | -1.402 | -1.917 |

- Bar 1890 long, diameter **55** (first and last on each side 58). TI Torsion-bars, H.
- Arm end: wall flange diameter 211 x 50, ring 165; tube 125 from |x| 0.82 to 0.65, taper 105 to 95 to an inner bearing ring diameter **154 x 110** at |x| 0.427-0.539. M (read off drawing).
- Fixed end on the opposite wall: oval plate 235 long, two hex bolts with tab washers 181 apart, boss 102. M.
- Shock absorbers HT 90 inside the hull on arms 1 and 8 each side: oil tube with 160 stroke, 23.4 kg (TI Shock-absorbers). H (existence), not visible in the pack.

### 7.2 Floor stiffeners
- Longitudinal strips 10 thick at x **+-0.465**, full length, round holes for the bearing rings and long rounded slots for the bars. H.
- Transverse strips 10 thick, 135 high, rising to 200 at the hull walls, every 515, 140 from the adjacent axes. Each made of two pieces joined by a small welded rectangle. H (TI Floor-struts).
- A second pair of thin longitudinal strips inboard in the front half. M (04/21 region 140,0,275,120).
- Two flat sheet-metal air ducts along the belly under the bars. H.
- **Red lubrication boards**: 4 pieces, about 0.15 x 0.17-0.21, red top, **10 nipples** in rows 3-4-3, tubes underneath. Rear pair F -0.568 to -0.416, |x| 0.511-0.681, on pillars; front pair F 0.617 to 0.769, |x| 0.470-0.681. H. 03/21 region 28,185,88,212 and 325,185,392,212.
- Front floor drain: hole diameter 60, handwheel diameter 102 with 4 round holes, bridge 140 x 40, in the front RIGHT, 307 from the inner wall (x -0.593), between the first two right bars (F about 2.20). H (TI Front-drain).
- Bolt pads on the bare floor left in red primer where fittings bolt on (04/21).

### 7.3 Boxes under the panels
| Box | F | x | z | Notes | Conf |
|---|---|---|---|---|---|
| LEFT stowage bin | -0.398 to +0.602 | +0.393 to +0.713 (rear 245 only +0.468 to +0.713) | 0.735 to 0.975 | plain steel | H |
| RIGHT bin "J", 6 rounds | -0.350 to +0.805 | -0.333 to -0.713 in the middle | same | stepped plan; wooden racks and end panels, webbing belts, riveted, rim strip | H |
| 4 corner boxes | front 0.858 to 1.149, rear -0.884 to -0.568 | front +0.199/+0.670, -0.231/-0.668; rear 0.527-0.670 | - | - | M |
| Battery trays x 2 | port -0.761 to -0.211; starboard 60 further back | 0.101-0.459 each side | tray 0.725-0.765, bolts to 1.025 | 358 x 550 x 40, four long bolts each, one U-leg | H |
Source TI Large-floor-boxes, Hull-layout, Batteries. **No photo shows the batteries themselves.** TI found none at Bovington.

### 7.4 Crew floor
- Frame tops z **1.065**, panel surface z **1.060** (525 above the hull floor). Turret floor z 1.063, diameter 1.46. H (TI Hull-floor-panels).
- Two U-beams 50 high, |x| 0.700, F -0.90 to 1.13, on paired brackets whose tops are 440 above the floor. H.
- Fixed panels: **diamond tread plate**, 25 pitch across, 128 deg corner angle, long diagonal about 2x the short. One finger hole diameter about 25 in the middle of each. Frames L 40 x 40 x 5. H. Photo 03/23 region 60,1450,1750,3456.
- Rear centre panel 1.00 wide, raised lip and notch at the rear, 5 gap to the firewall. Front fixed panels F 0.840-1.140: left x +0.159 to +0.707, right x -0.238 to -0.709. M.
- Panels follow the turret circle with a cut arc and an upstanding rim strip 10 high.
- Semi-gloss blue-grey, bright metal on the diamond ridges, thin red primer at edges.

## 8. Sponson and side ammunition (total 92 rounds)
TI Ammo-bins (British report corrected by survey): four sponson racks of **16** (A, B right; C, D left), four side boxes of **4** (E-H), J **6** under the floor, K **6** beside the driver. H.

### 8.1 Sponson racks
- Each sponson holds two racks between the cross brace (F 1.24) and the firewall (F -0.90), so about 1.06 per rack. Section: |x| 0.90-1.49, floor to roof. H (space).
- Each rack is **4 across x 4 high**. All noses forward EXCEPT the rear right rack, whose noses point to the rear. H.
- Construction (03/20 region 0,0,245,404 - **the rack is standing on its end in the workshop**, so its horizontal trays are vertical transverse frames in the tank): three rectangular frames of U-channel 80-85 deep, tied by tubes diameter 18-22 and corner angles. Frame spacing about 0.35 and 0.42. M/L. The sheet-metal back is ribbed.
- Four parallel cradle rails per frame. Each has grey rubber or felt pads 35 x 30 held by **2 bright rivets**, at every division, and a **wire snap clamp** at the end. The base frame has pine boards with shallow half-round cut-outs. Hinged retaining tabs on the outside.
- In the tank the forward end of a rack is a solid ivory sheet panel about 0.12-0.15 long; two frames stand close together near it (TI Ammo-bins photo 2).
- **Covers**: folding sheet panels with a pressed raised border, piano hinges and small toggles. They fold down and lie on top of the side box. **Ivory outside** in the restored tank (03/23 region 300,0,2050,560), edges chipped.
- Colour in 03/20 is unfinished light grey #c7cabd, pads #7d807d (shaded value), wood #dfcea0. In the finished tank rails and frames are ivory.
### 8.2 Side boxes E-H (4 rounds each)
- Long narrow blue-grey lidded boxes standing between the U-beams and the hull walls, |x| about 0.72-0.90, one behind the other, top just under the sponson edge (position L, from the free space between beam and wall).
- Lid hinged on the wall side, 25 lip, small hinges outside. Outer face has **3-4 long pressed horizontal ribs** and **two toggle latches**; ends slope. Shell semi-gloss #5a636a. M. Photo 03/23 region 0,60,2540,2060.
### 8.3 On the bins
Bare panels carried mess-tin clips, belt-bag clips and "Feldflasche" bottle loops (U wire on a 50 x 25 plate). A second MG tool box sits in the rear right corner on the bin. TI Mess-tins, Water-bottle-stowage, MG-toolboxes. H (existence in type), position in 131 M.

## 9. Firewall (crew side)
Best 03/21 (whole image; it looks REARWARD, so image LEFT = vehicle RIGHT). Plane F -0.900. Positions M +-0.015 unless marked.

| Item | x | z | Size and look |
|---|---|---|---|
| Top angle/strip | across | 1.735-1.815 | L-girder and 15 thick flat strip, notched in the middle for the turret ring; small ivory clips |
| 4 air slots | -0.225 -0.115 +0.115 +0.225 | 1.585 | **50 x 130**, round ends, grey-blue edges (H) |
| Slot lever hub | 0.00 | 1.576 | diameter 18 hole; lever not preserved. Rows of 5 screws 95 above/below |
| Round bosses with hole | -0.49, +0.50 | 1.47-1.48 | ring 45, hole 22, arc of tiny screws above |
| Plain holes | -0.43, 0.00, +0.44 | 1.42-1.43 | diameter 20 |
| Two small bolted brackets | -0.33 | 1.67 and 1.41 | 60 x 25, 1 and 2 bolts |
| Hand-lettering | -0.10 to -0.14 and +0.27 | 1.72, 1.67 | thin black script "Wasserfahrt" / "Landfahrt" (TI Hot-air-control-handle: text H, which is which side L) |
| **Dark bottle** (Graviner fire bottle, modern) | -0.84 | 1.26-1.79 | diameter 0.17, 0.38 body + neck, dome top, blue-black #2f3038, white label, 2 clamps, alloy valve down |
| **Ivory bottle** | +0.705 | 1.32-1.82 | diameter 0.145-0.16, dome ends, #eaf1e0, one black strap at z 1.65, alloy valve down |
| **Bilge pipe** | -0.61 above, S-bend at z 1.20-1.33 to -0.79 | 1.75 to 0.90 | diameter 45-50, blue-grey #828d8e, flanged top elbow, one ivory clamp at z 1.41, small branch cock at z 1.45, **red rubber joint** z 0.92-1.01 #6d4e5b |
| **Central recess** | -0.44 to +0.475 | top 1.343-1.35 | corners R 50, set back 0.14 (panel at F -1.04) (H) |
| in it: round hole | -0.32 | 1.22 | diameter 100, 4 screws |
| in it: rectangular opening | -0.39 to -0.23 | 0.88 to 1.13 | corner R 15 |
| in it: small hole | 0.00 | 1.22 | diameter 45 |
| in it: **big shaft/fan hole** | +0.01 | 0.995 | diameter **0.37**, 12 screws round it, riveted doubler above |
| in it: tall opening | +0.25 to +0.46 | 0.88 to 1.32 | left side, cover missing in the photo |
| 2 side slots | -0.68 to -0.50; +0.52 to +0.71 | 1.12 to 1.20 | 180 x 70, corner R 15 |
| Round hole | +0.52 | 0.89 | diameter 60, left only |
| Bottom step | - | shelf at 0.735 | shelf 200 above floor, then plate 160 further back (H) |

- A strip shelf (hinged flap edge) in ivory above the tall opening, x +0.19 to +0.58, z 1.33-1.37. Two grey-green hydraulic/metal hoses hang from it down the centre-left to the floor (x +0.22).
- Thin grey wire along the top in small clips, end to end, z 1.79.
- Pale green primer patches around both bottles (#b6cea5) and missing covers: **the photo is during restoration**. In a finished model fill them ivory. L.
- Turret lock hole etc. belong to the turret ring spec.

## 10. Hatches from inside
- Opening edge bevelled 45 deg, bare brown rubber or old primer on the bevel, ivory lip outside (03/03 region 50,5,190,45; 03/04 region 265,0,400,32).
- **Balance spring units**: two fat ivory coil drums on a common shaft beside each hatch, outboard rear side. Each drum about 0.055 diameter x 0.09-0.11 long, 11-12 visible turns, clevis arm in the middle to the hatch. 03/03 region 0,28,112,64; 03/02 region 1130,520,1680,640. Three bolts in a triangle at |x| 1.28-1.32, F 1.79-1.90 hold it (H from HSK 3432).
- Hatch 30 thick, 25 under; periscope holder under the hatch, offset 130 from centre. H.

## 11. Colours: exactly where the split runs
131's restored scheme is **ivory above, blue-grey below**. Sampled sRGB depends on the flash; recommended paint values are averages.

| Paint | Use | Samples |
|---|---|---|
| **Ivory (Elfenbein)** recommended albedo **#ddd9b4** | see below | 03/01 #d6debc, #e0e6c7; 03/04 #e6eac2; 03/21 #f1f3da; 03/03 (dim, yellow) #aba571, weld #cac89b |
| **Blue-grey** recommended **#56646e** | see below | 03/01 #485765; 03/02 #4e606d; 03/03 #495154, #6b767b; 03/04 #657177; 03/21 #5c696d; 03/23 #4c4f50 |
| Red primer | wear, spare parts, floor pads | #94423b, #704a39 |

- **Front plate:** ivory all the way down to its foot (z about 1.35). Glacis underside, steering unit, gearbox, brakes: blue-grey.
- **Sponsons:** walls, roof, sponson FLOOR and the fat weld bead on its edge are ivory. The split runs along the **lower side of that weld bead**, at x +-0.90, z about 1.39 at the front falling to 1.22 at the firewall. Below it the vertical wall is blue-grey.
- **Gussets and front corner:** ivory above the sponson floor, blue-grey below.
- **Firewall:** horizontal line at **z 1.225-1.24** (sponson floor level), sharp, right across the wing plates. The whole recessed centre panel is blue-grey although its top reaches z 1.35.
- **Floor, bars, stiffeners, floor boxes, U-beams, side boxes E-H, radio rack, MG boxes, seat stand:** blue-grey.
- **Roof, front bin K, gyro bracket, sponson racks and covers, hatch springs, splash panels:** ivory.
- **Black:** visor frame, instrument panel, panel strap, MG, gyro.
- Red primer is NOT a base colour of the finished interior. Lubrication boards and single oil points are deliberately red (#7a3030).
- Finish: semi-gloss, thick, brush-applied over rough plate; orange-peel and old pits show through.
- Wear: small chips to dark metal on gearbox sheet edges, bright scratches on the cylinder guard, yellowed ivory near hatches, oil streaks on the floor. Overall clean museum condition.

## 12. Escape items
No dedicated escape equipment (breathing sets, floor escape hatch) is visible in the hull or listed in the surveys. The Tiger has no belly escape hatch. Way out is the two roof hatches. The turret's rear-side hatch belongs to the turret spec.

## 13. Differences between photos (choose one state)
1. 03/01 and 03/02: bare 1990s-type restoration. No radio rack, no modern boxes.
2. 03/03 and 03/04: later. Modern ivory box above the gyro, empty radio rack fitted.
3. 03/20, 03/21, 04/20, 04/21: workshop, parts missing, primer visible.
4. TI photos of about 2013: radios placed in the rack, two more modern boxes.
Recommended: state 2 with the correct Fu 5 sets, without the modern boxes; or exactly state 2.

## 14. What no photo or source shows
1. The three pedals: shape, spacing, position.
2. Upper ends and grips of both steering-brake levers; the right-hand lever at all.
3. Lower left corner of the driver's bay behind the brake guard.
4. Depth and back of the instrument panel; full text of the switch labels, "ACHTUNG" plate, scale strip and the tilted selector plate.
5. Gearbox and steering-unit overall dimensions, underside and right side; no published size found.
6. Propeller shaft diameter, joints and exact height.
7. Exact number of bolts on the MG ball mount; lengths of KZF 2 and the mount frame.
8. Radio operator's seat cushion and its backrest mounting; exact position of the radio rack.
9. Sponson racks installed in 131 with covers closed: cover division, latch count, marking.
10. Side boxes E-H: exact length and height.
11. Right rear corner and the second MG tool box in the finished tank.
12. Batteries, transformers and battery main switch in place (switch size is known: diameter 100, lugs 120 apart, BY Battery-switch).
13. Underside of the floor panels; headset and tool boxes behind the driver in 131.
14. Finished state of the firewall covers (03/21 has them removed) and the original position of the two bottles.
15. True forward position of the whole front group relative to the turret axis in our frame (section 0 conflict).
