# Tiger 131: HULL OUTSIDE, modelling spec

Vehicle: Pz.Kpfw. VI Tiger Ausf. H/E, chassis 250122, turret number 131, restored, as it stands at Bovington now. Metres unless "mm" is written.
Frame: x = vehicle LEFT positive, F = forward positive, z up. "Left/right" always mean the vehicle's own sides. In a front view image right = vehicle LEFT.

## 0. Read this first

### 0.1 Datum and the ONE offset that matters
The whole hull is defined against the **turret axis** and the **hull roof top surface**, because that is how it was published (survey of this very vehicle) and how my cameras fit it.

| Nominal (drawing) quantity | Our frame in this file |
|---|---|
| f = distance ahead of turret axis | **F = f + 0.130** |
| z_nom = height with belly at 0.470 | **z = z_nom + 0.035** |
| x | same |

All F and z numbers in this file are already converted. To go back to the drawing subtract 0.130 and 0.035.
The 35 mm comes from the anchors you gave: turret roof 2.660 (published 2.625), turret underside 1.855 (1.810), gun axis 2.228 (2.195). All three are 33 to 45 mm above the drawing, so the hull roof has to be at **1.835** to meet the turret. Consequence: with this offset the real ground is at z = 0.035, not 0.

### 0.2 Frame conflicts that must be settled before assembly
1. **Running gear is tied to a different F origin.** The wheel anchors (first wheel F 2.2096, sprocket F 2.900 in `running.md`) equal f + 0.282, not f + 0.130. The line 2.448 m behind the drive shaft, which `running.md` could not identify, IS the turret axis. Check: published drive shaft f 2.448 and sprocket f 2.618; my photo fit gives first wheel f 1.926, and 2.2096 - 0.282 = 1.928. So hull and running gear agree with each other in the drawing frame, and the turret anchor F 0.13 is 0.152 m out against the wheel anchors.
   **To join: move the running gear by dF = -0.152 and dz = +0.035 onto this hull** (or move hull and turret by the opposite). Never stretch the hull to fit both.
2. **Turret wall radius.** The anchor 1.05 contradicts the published 1.160 outer (1.080 inner) [T1 Turret-asymmetry]. In photo R the silhouette fits radius 1.154 to 1.164 about the turret axis with my cameras. The old camera pose (`campose.json`) assumed 1.05, which pushes the hull about 0.2 m too far forward (driver plate top F 2.59 instead of 2.38). Do not take hull positions from that camera. The turret should be widened to 1.16.
3. **Road wheel plane.** Mine: rim outer plane |x| 1.780 +-0.006 (from 01/09 and 01/10). `running.md`: 1.783. The anchor 1.725 is wrong.
4. **Ride height.** My fit puts the wheel axles at z_nom 0.475 left and 0.464 right against 0.500 in `running.md`, so the real hull sits roughly 25 mm higher on its springs than the drawing. Within my z error (+-15 mm) plus suspension load. Use `running.md` heights.
5. **`engine.md`** uses the same F origin as this file (F = 0.13 - d) but roof top at z 1.800. To join it to this hull: dF = 0, dz = +0.035.

### 0.3 Source tags and accuracy
- **[T1 Page]** = published on tiger1.info, URL `https://tiger1.info/EN/Page.html`. Mostly a survey of vehicle 250122 itself, so for this very tank.
- **[M photos]** = measured by me. Six photos (R, 01/04, 01/06, 01/08, 01/09, 01/10) solved together in one bundle adjustment with the published hull corners, skirt bolts and hatch pitches as control: residual 0.8 to 1.6 px rms. 01/03 (1.2 px) and 01/13 (2.1 px) solved afterwards. Systematic error about +-15 mm in F and z, +-5 mm in x; relative error between neighbours about 5 mm unless stated.
- **[M 03/22]** = measured in the small (400x297) roof photo taken during the refit. Error 20 to 50 mm at the front of the roof, 100 to 250 mm in F behind the turret axis (tends to read too far forward). The layout is from that date.
- **[E]** = estimate. Not a measurement.
- Confidence: high / medium / low.
- Photo names are pack folder/file number. **R** = `../ref/big1920.jpg` (1920x1310, front three-quarter in sun). Regions are x0,y0,x1,y1 in the original photo.
- Photo dates differ. Where 03/22 (refit) and the current photos disagree, the current photos win.

### 0.4 What is NOT there on 131 today (do not model)
No headlamps (mounts only), no S-mine launchers (brackets only), no turret-ring splash guard on the roof, no Zimmerit.
**Modern additions that ARE on the tank** [T1 BOV-step, BOV-toolbox, BOV-markings]: nose crossbar, folding step strip, the spare tracks on the nose, the box on the rear plate. Include them if the target is the museum tank (it is), and keep them as separate objects.

---

## 1. Armour shell

### 1.1 Overall sizes
| Item | Value | Source | Conf. |
|---|---|---|---|
| Superstructure outer width | 3.140 (x +-1.570), inner 2.980, sides 80 mm | T1 Hull-dimensions | high |
| Lower hull outer width | 1.920 (x +-0.960), inner 1.800, sides 60 mm | T1 Hull-dimensions | high |
| Bare hull length, nose top edge to rear lip | 5.859 (F 3.225 to -2.634) | T1, summed | high |
| Length over tow plates, front | front face F 3.24 to 3.27 | M R, 01/08, 01/04 | medium |
| Width over side skirts | 3.705 (x +-1.8525) | T1 Side-skirts | high |
| Roof top surface | z 1.835, 25 mm thick | T1 Roof-height | high |
| Driver plate top edge (centre) | z 1.890, 55 mm above roof | T1 Roof-height | high |
| Belly underside | z 0.505, 25 mm thick | T1 | high |
| Lower edge of hull side plates | z 0.500, 5 mm below the belly | T1 | high |
| Inside height floor to roof | 1.280 | T1 | high |

There is **no raised step in the hull roof** of a Tiger I. The only things above the flat roof are the driver plate ridge at the front, the rear plate lip (25 mm) and the turret ring (10 mm).

### 1.2 Side profile, outer corner points (our frame, F, z)
Use these for the extrusion. Corners are the outer faces.

| Point | F | z | Nominal f, z |
|---|---|---|---|
| Driver plate, top outer edge (flat top begins) | 2.372 | 1.890 | 2.242, 1.855 |
| Driver plate outer face at roof level | 2.381 | 1.835 | 2.251, 1.800 |
| Driver plate meets glacis (A) | 2.441 | 1.455 | 2.311, 1.420 |
| Glacis front edge = nose top (B) | 3.225 | 1.317 | 3.095, 1.282 |
| Nose bottom corner (C) | 2.936 | 0.698 | 2.806, 0.663 |
| Lower nose meets belly | 2.547 | 0.500 | 2.417, 0.465 |
| Belly, rear end | -2.262 | 0.500 | -2.392, 0.465 |
| Rear bottom corner (D) | -2.443 | 0.652 | -2.573, 0.617 |
| Rear plate outer face at roof level | -2.630 | 1.835 | -2.760, 1.800 |
| Rear plate lip top | -2.634 | 1.860 | -2.764, 1.825 |
| Notch / lip front face | -2.585 | 1.835 | -2.715, 1.800 |

Source T1 Hull-dimensions (stated accuracy about 2 mm at the front, several mm at the rear). My bundle reproduces A within 2 mm in z and the driver plate corners within 1 px. High.

| Plate | Thickness | Angle | Source |
|---|---|---|---|
| Driver plate (front, upper) | 100 mm | 9 deg from vertical, top leans rearward | T1, high |
| Glacis | 60 mm | 10 deg from horizontal, falls forward | T1, high |
| Nose (front, lower) | 100 mm | 25 deg from vertical, bottom leans rearward | T1, high |
| Lower nose | 60 mm | 27 deg from horizontal, falls rearward | T1, high |
| Rear plate | 80 mm | 9 deg, **top leans rearward** | T1, high |
| Rear lower plate | 60 mm | 40 deg | T1, high |
| Superstructure side | 80 mm | vertical | T1, high |
| Lower side | 60 mm | vertical | T1, high |
| Roof, belly, sponson floor | 25 mm | flat | T1, high |

### 1.3 Superstructure side plate (x 1.490 to 1.570 each side)
- Lower edge [T1 Hull-dimensions, confirmed in 01/13 within 10 mm]: horizontal at z 1.349 from the front back to F 2.006; then falls rearward at 4.0 deg to F 0.161, z 1.220; then 1.87 deg to about z 1.135 at the rear. High.
- Top edge: level with the roof, z 1.835.
- **Front joint:** the driver plate covers the front end of the side plate. A **weld seam 30 to 35 mm wide**, rough, dressed nearly flush, runs down the vehicle side, its centre 105 to 110 mm behind the plate's front face and parallel to it: from F 2.279, z 1.786 to F 2.310, z 1.619 [M 01/09, 01/10, 01/13]. In front of it you see the END of the 100 mm driver plate, flush with the side; behind it the rolled side. High.
  **Top of the joint is an open V notch** (best seen in 01/13 600,140,700,240). Outline of the side view, F and z: front top corner (2.371, 1.841); gentle fall to (2.317, 1.836); steep fall to (2.296, 1.801); notch bottom (2.283, 1.779), rounded by weld; up a near-vertical edge to the side plate's top front corner (2.267, 1.825); then level rearward. A small rough weld bead closes the notch about 60 mm inboard. Both sides [right side mirrored, E]. High.
- Rear: the rear plate is set in a notch in the side plates, so the side plate end shows as an 80 mm edge at the rear corner [T1 Welded-hull-plates]. Rear top corner measured z 1.833. High.
- Faces are rolled plate: large flat areas, faint waves, fine scratches; bullet scars, section 9.

### 1.4 Driver plate (Fahrerfrontplatte), upper front
- Full hull width, x -1.570 to +1.570. Flat, no weld seams in it.
- Top edge: level at z 1.890 between about x -1.18 and +1.18, then falls in a straight slope to z about 1.840 at both ends [M R: slope starts x -1.187 and +1.176; ends 1.844 +-0.010]. 01/03 gives slope starts at -1.13 and +1.14. High for shape, +-30 mm for the start. Note: R, 01/03 and 01/08 read the middle of the edge at z about 1.875, 15 mm lower than the published figure; that is inside my systematic error, so the published 55 mm ridge is kept.
- Top section: flat for about 47 mm from the front edge, then slopes down to a foot on the roof 62 mm behind the outer top edge (F about 2.313) [T1 Roof-height]. High.
- Edge quality: straight but hand-cut, with small random chips 3 to 8 mm. The front top edge is worn to bright metal in places. **Two big half-round bites from hits, about 30 and 42 mm wide and 20 mm deep, sit side by side in the front top edge at x +0.10 to +0.19, in front of the vehicle-LEFT half of the ventilator cap** [M R, 01/01, 01/03, 01/08 agree within 30 mm; size from 01/12 by ratio to the 349 mm cap]. Their insides are painted, the metal below is pushed out into a small lip. Two smaller nicks at x +0.47 and +0.53. High. Best: 01/08 670,495,700,515; **01/12 420,1220,680,1330**; 01/03 1210,665,1240,680.
- Joint with glacis: the glacis sits in a groove in the driver plate, welded above and below. The bead seen on top is narrow, painted, about 10 to 15 mm wide [E], along z 1.455.
- Best photos: R 750,620,1602,760; 01/15 335,795,1530,985.
- **Two plugged sight holes** (KFF 2 binocular sight, deleted): circular weld marks, each about 20 to 25 mm across [E], at x 0.450 and 0.556, z 1.755 [M R, 01/08]. They look like low rough rings, a small pit in the middle, painted over. 01/03 1285,690,1335,712 and 01/14 1735,965,1795,985 show them as two torn-looking dark crescents just above the visor shutter. Position medium-high; whether they are pits or fully filled is not clear.

### 1.5 Glacis (upper shelf)
- Flat 60 mm plate, x -0.960 to +0.960 between the tow plates; the front mudguards continue its surface outboard on both sides.
- A transverse weld seam crosses the plate 50 to 85 mm behind the front edge, F 3.14 to 3.18, z about 1.327, from x -0.94 to +0.87 [M R, 01/08]: it is the joint with the top of the 100 mm nose plate. Bead about 12 mm wide, broken, ground nearly flush, with bright paint loss along it. High. Best: 01/03 1140,810,1560,840; 01/08 400,640,840,660.
- Front edge is a clean edge with small chips.
- On the glacis: visor splash guard (2.1), grab handle and shovel (section 6).

### 1.6 Nose, tow plates, final drive area
- Nose plate 100 mm between the side plates, almost completely hidden by the spare tracks (section 5).
- **Tow plates:** the 60 mm lower side plates run forward past the nose. x 0.900 to 0.960 (measured 0.896 to 0.963) both sides. Front face vertical at F 3.24 to 3.27, from the top at z 1.295 down to z about 0.895, then a large round curve back and down: (F 3.194, z 0.745), (3.141, 0.627), (2.965, 0.488) [M R at x 0.96; 01/04 agrees within 25 mm]. The top front corner is rounded, radius about 40 to 50 mm (01/05 880,945,930,975). Medium-high.
- Shackle hole through each plate: axis along x, at F 3.220, z 0.958.
- Outboard of the plate, the final-drive housing follows nearly the same curve, so below the shackle you see one wide band, x about 0.90 to 1.01 at z 0.63. See `running.md` section 5 for the housing.
- Inboard, below the nose, a thinner angular flange is visible at x about 0.885 to 0.900: vertical front edge at F 2.990 from z 0.775 to 0.625, then diagonal to (2.820, 0.495) and (2.700, 0.475), with a row of domed bolt heads about 25 to 30 mm across at (2.944, 0.684), (2.877, 0.604), (2.776, 0.544), (2.660, 0.529) [M 01/04]. This is the inside of the final-drive mounting. Position medium, identity medium. Best: 01/04 440,1130,620,1250; R 1430,950,1560,1060.
- Bottom rim of this area shows bare rust-brown (01/04 540,1225,570,1245).

### 1.7 Sponson floor, side corner, scalloped flange
- Sponson floor 25 mm, let into 40x25 notches in the side plates (weld 40 wide, outer land 40) [T1 Welded-hull-plates]. High.
- **Scalloped angle iron** along the inner corner between sponson floor and lower hull side, both sides, full length. One leg lies on the hull side (x about 0.975), its lower edge is cut in regular waves, a row of rivet or bolt heads runs above the waves. Measured pitch **about 0.16 m** from F 1.84 to F -0.77 [M 01/13]. The leg is about 50 to 70 mm deep. Corner line (top of the leg): z 1.309 at F 1.915, 1.263 at 1.465, 1.229 at 0.901, 1.183 at 0.227, 1.128 at -0.783. Wave points: z 1.239 at F 1.838, 1.204 at 1.353, 1.163 at 0.753, 1.131 at 0.285, 1.102 at -0.300, 1.081 at -0.766. Two irregular places (joints) near F 1.160 and F 0.060. Medium-high. Best: 01/13 600,430,1560,590.
- Colour there: dusty shaded sand, about #81713E.

### 1.8 Roof plate
- One 25 mm plate between the side plates, let in flush. A weld line about 40 mm wide runs along each side 40 mm in from the hull edge (x 1.49 to 1.53) [T1 Welded-hull-plates].
- **Turret opening:** hole radius 1.010 about the turret axis (x 0, F 0.130). The bearing ring stands 10 mm above the roof (top z 1.845), outer radius 1.085, inner diameter 1.900, 24 bolts of 18 mm on a 1.945 m circle [T1 Turret-seating-ring]. High. Turret-lock hole in the ring area forward left at 45 deg. The gap between roof and turret is 10 mm.
- Hatch openings: clear hole about 0.41 m diameter by photo ratio (03/22). Low. The lid covers it.
- Engine deck, grilles and fan covers belong to `engine.md` and the deck area; this file stops at F about -0.95 on the roof except for the items along the side edges.

---

## 2. Driver plate fittings

### 2.1 Driver's visor (Fahrersehklappe 80), vehicle LEFT, centre x 0.507
Sits on the driver plate; bolted and keyed from inside, **no welds or bolts visible outside** [T1 Welded-hull-plates]. All sizes M (01/08, R, 01/04, triangulated, relative error about 5 mm). High.

1. **Two side blocks** (cheeks). On the plate they span x 0.158 to 0.320 and 0.700 to 0.852. Front faces x 0.212 to 0.320 and 0.700 to 0.800, about 60 mm in front of the plate. Outer edge and top edge are wide bevels from the front face back to the plate. Top at the plate z 1.703, top of front face z 1.683. They run down to the glacis.
2. **Moving shutter**, x 0.316 to 0.699, between the cheeks. Top z 1.736, with small dark hinge ears at both upper ends (the left-hand one in the image sticks out as a small dark stub at x about 0.30). The upper face slopes forward to a crest line at z 1.650, which is the most forward line, about 79 mm proud of the plate; below it the face goes back to the lower edge at z 1.601, about 60 mm proud. In the top centre a shallow **trapezoid scoop** is milled into the sloping face: about 0.29 wide at the top edge, 0.21 at its lower edge, 45 long down the slope [M 01/03, ratio to the shutter width]. Lower and side edges chamfered about 10 mm.
3. **Slit** (shutter raised a little, as in all photos): x 0.322 to 0.690, z 1.554 to 1.601, black inside.
4. **Lower bar**: z 1.503 to 1.554, 56 mm proud, plain rectangular bar, chamfer on its upper front edge.
5. **Splash guard** on the glacis below: a sloped block whose top edge is x 0.267 to 0.736 at z 1.501, F 2.570, and whose foot is x 0.244 to 0.785 at F 2.604, z 1.425. Ends slope outward. Welded all round to the glacis.
Colour: as the plate, one shade lighter (#EED7BB in sun, #A08D76 in shade); edges worn to lighter sand, slit #15120F.
Best: 01/08 675,535,857,625; R 1218,660,1415,765; 01/04 965,770,1215,900; 01/03 1220,700,1420,810 (sharpest edges).

### 2.2 Hull machine gun ball (Kugelblende 100), vehicle RIGHT
All M (01/08, R, 01/04, 01/03 fitted together, plus the two swing bolts).
- Dome centre **x -0.546, z 1.634**; base diameter **0.358**, standing **0.103** out of the plate. Shape: a flattened sphere cap with an outer step: a plain flange rim about 15 to 20 mm wide, a shallow groove, then the dome. x and z high; diameter and depth medium-high (+-10 mm).
- **Funnel opening:** rounded rectangle, outer rim 205 wide (x -0.634 to -0.429) and about 150 high, top edge z 1.702; the upper edge stands out most, like an eyebrow, the lower lip is thicker and rounded. Rim 60 to 75 mm proud of the plate. Walls taper inward to an inner window about 0.150 wide x 0.095 high (x -0.615 to -0.465, z 1.567 to 1.662). Corner radius about 25 mm outside, 15 inside.
- Behind it the **ball**: smooth steel, dull, with the gun on the vehicle-right part and a **sight hole about 15 to 18 mm** beside it on the vehicle-LEFT side of the barrel, same height (01/01 805,705,820,720).
- **MG34 barrel**: jacket diameter about 25 to 28 mm [E], muzzle at (-0.527, F 2.703, z 1.579), 278 mm in front of the plate; points slightly down in the photos. Colour near black, #1E1C1E, worn steel at the muzzle. High.
- **Two swing bolts with wing nuts** (for the waterproof cover), one each side: x -0.747 and -0.350. A forked lug is welded to the plate at z 1.635; the bolt hangs down from it to a wing nut at z 1.533. Bolt about 10 mm thick, 100 long, wing nut about 35 across. High.
Best: 01/01 730,675,870,770; 01/08 452,522,560,608; R 972,645,1092,750; 01/04 675,752,812,870.

---

## 3. Mudguards and side skirts

### 3.1 Front mudguards (one per side, both alike and mirrored)
Sheet about 5 mm [E], continuing the glacis plane, hinged at the driver plate. T1 Front-mudguards for the construction, M (R, 01/08, 01/04, 01/06) for sizes. Medium-high.
- Outline, top surface: rear outer (x 1.776, F 2.466, z 1.453); front outer (1.782, 3.213, 1.281); front inner (0.980, 3.220, 1.303); rear inner about (0.97, 2.560, 1.435). So the front edge is square to the tank and the outer edge runs straight fore and aft.
- **Two parts:** inner fixed-width sheet, and a narrow outer flap that folds up. The fold is a hinge band between two parallel grooves at x about 1.545 and 1.578; at the front edge the gap is at x 1.600.
- Front and outer edges have a turned-down lip 22 to 25 mm high.
- **Four hinges** along the rear edge at x 1.547, 1.420, 1.206, 0.999 (F 2.563, z 1.435). Each is two small upright lugs about 25 high, 8 thick and 30 apart with a pin through them. High.
- **Sliding catch** for the flap at F 2.910, z about 1.370: a round rod about 10 mm thick [E] lying across the fold, inner end x 1.522, small upright pin x 1.640, tip bent up at x 1.680. High.
- Inner front corner: small notch and a wire loop at x 0.98 to 1.03 (01/05 900,940,935,965). Below it, on the hull side, a small bent hook piece (01/05 915,965,940,1000); its spring hook is lost.
- Under the sheet an angle-iron frame, riveted; small rivet heads on top are painted over and barely visible.
- **Jib socket collar** in the hinge line, between hinge 1 and 2: vertical short tube, outside diameter 110, bore 60, top 20 mm above the surface, centre 80 mm from the hull side edge (x 1.49), F about 2.570, z 1.445 [T1 Jib-sockets; M x 1.437 to 1.523]. Bore black. High.
Colour: sand as the glacis. Rain and boots make the surface shiny in 01/14; dust streaks elsewhere.
Best: R 700,755,1010,835 and 1455,740,1760,812; 01/08 855,605,1095,670; 01/06 205,960,630,1150; 01/03 780,750,1110,870.

### 3.2 Side skirts (Kettenabdeckung, type 3), both sides
T1 Side-skirts; M 01/09, 01/10, 01/13, R.
- **4 equal segments per side**, one straight line sloping down to the rear, F about 2.45 to -2.56.
- **16 bolts per side, 4 per segment.** Spacing 380, 380, 380 inside a segment, 100 across each joint, total 4.860. High.

| Segment (front to rear) | Bolt F |
|---|---|
| 1 | 2.370, 1.990, 1.610, 1.230 |
| 2 | 1.130, 0.750, 0.370, -0.010 |
| 3 | -0.110, -0.490, -0.870, -1.250 |
| 4 | -1.350, -1.730, -2.110, -2.490 |

- Bolt height: z 1.547 at the first, 1.500 at the 5th, 1.444 at the 9th, 1.379 at the 13th, 1.314 at the last [M]. Published: welded in a straight line from 1.546 to 1.310; the photo fit bows up 16 mm at mid length. Use the straight line plus 10 mm bow at the middle. High.
- The first bolt sits on the END of the driver plate, not on the side plate.
- Each bolt goes into a small square block welded to the hull side; the skirt flange lies outside the blocks, so there is a dark gap about 30 mm wide between flange and hull. Bolt-head outer plane x 1.612. Heads hexagonal, about 24 to 27 mm across flats [E], with a washer.
- **Section of a segment:** vertical flange 43 to 45 mm high (top edge z 1.571 at F 2.340, 1.532 at 1.455, 1.387 at -1.660, 1.334 at -2.570); rounded bend; sheet falls outward at 31 to 33 deg; outer lip at x 1.8525 folded down 13 to 20 mm. Skirt width 280 from the hull side. Lip top z 1.380 at F 2.350, 1.341 at 1.430, 1.179 at -1.550, 1.133 at -2.550; 01/13 reads 15 to 20 mm higher. Medium-high.
- Sheet about 3 mm [E].
- **Three triangular webs under each segment**, at the ends and the middle, the end ones larger [T1]. The front end web is visible: outer corner about (1.86, F 2.46, z 1.375).
- **Joints** lie midway in the 100 mm bolt pairs: a straight open gap 3 to 5 mm.
- Damage: see section 9.
Colour: sunlit sand #BCA472 with olive patches, underside in shade #81713E, dust in the bend.
Best: 01/13 600,130,1800,560 (best); 01/09 380,540,1680,790; 01/10 480,510,1600,710; right side 01/07 0,1130,1920,1275, R 180,575,760,800.

---

## 4. Hull roof, front part

### 4.1 Driver (left) and radio operator (right) hatches
T1 Hull-crew-hatches for shape, M for position (photo fit about 1.5 px). High.
- Centres **x +-0.900, F 1.850**.
- Lid: disc 560 diameter at the bottom, 510 at the top, 30 thick, edge a 45 deg bevel. The top has a raised rim land about 60 wide and a relieved centre about 440 diameter, 5 mm lower. The lid lies ON the roof surface (full bevel visible in 01/06), so its closed top is at about z 1.865.
- **Periscope hood:** a bridge of bent steel strip 15 thick, 120 wide, 190 long, 75 high with rounded shoulders, open on both long sides, welded to the lid. Its long axis points 30 deg inboard of straight ahead; its centre is 130 mm from the hatch centre in that direction, so at **(+-0.835, F 1.960)**. The open sides face about 60 deg outboard of forward and the opposite way. A periscope head (dark glass, black) fills the hood with about 1 mm clearance.
- **Hinge outboard**: the lid edge is cut flat on the outer side; low hinge arm and lugs on the roof at x about 1.17 to 1.25. Open, the lid stands up outboard, leaning outward (01/03 755,565,865,690 right lid outside; 1330,590,1450,665 left lid inside).
- Lid inside (seen when open): two locking arms, central boss, periscope housing, painted dark with worn sand; details in the interior area.
- Thin **double wire loop** on each lid near the front rim, driver's at F about 2.18, 0.12 wide, 0.07 high, wire about 5 to 6 mm [E]. Medium.
Best: 01/06 430,690,690,765 and 1205,715,1465,775; 03/22 40,15,300,180.

### 4.2 Front ventilator (mushroom cap)
T1 Front-ventilator. High.
- Centre **x -0.010, F 2.140**. Cap 349 diameter, 103 high above the roof: short vertical skirt, 45 deg chamfer, very flat cone on top. Stands on a neck about 235 diameter with oblong slots, so there is a dark gap under the cap. The front edge almost touches the driver plate ridge.
- Cap front rim measured x -0.204 to +0.171 at the front in R, which matches.
- Colour #AE8A52 (01/12), top dusty, small ricochet chips.
Best: **01/12 40,980,970,1240** (shape, chamfer, dust), 01/01 905,635,995,655; 01/08 615,490,700,510.

### 4.3 Headlamp mounts, NO lamps fitted
T1 Headlights; M right side. High for size, medium for place.
- **Base plate** each side: 200 long (fore-aft) x 70 wide x 10 thick, a trapezoid with chamfered corners, 4 bolt holes (4 bolts now on the right). Right: x -1.500 to -1.430, F 2.015 to 2.205. Left: mirror it (80 mm from the hull edge).
- **Cable outlet cap** each side: small angular cast cap with a pointed polygonal top and a gland on its outboard side, at (x +-0.880, F 2.215), just behind the driver plate; a 12 mm conduit sleeve runs from it outboard to the lamp base.
Best: lamp base 01/06 285,735,345,770. The cable outlet cap is only clear in the T1 pictures.

### 4.4 S-mine discharger brackets, NO dischargers
T1 S-mine-brackets, BOV-mines; right front pair M 01/06.
- **Front corners:** pairs of short welded flat strips at 45 deg with threaded holes. Right: from (-1.52, F 1.790) to (-1.42, 1.690) and from (-1.44, 1.930) to (-1.33, 1.820); each about 0.15 long, 25 to 30 wide [E], 10 high [E]. Left: mirror [E, not seen]. Best: 01/06 260,710,360,745.
- **Mid roof, left:** one pair of strips (position from the T1 drawing only). Low.
- **Rear corners:** a vertical block with two holes on the side plate at the rear end. Left block F -2.503, z 1.787 to 1.847 [M 01/09, 01/10]. The removable arm on the rear left is missing. Right rear corner: the same block, z about 1.793, F -2.516 (R 180,580,195,605). Medium-high.

### 4.5 Jack block
- Wooden block **380 x 380 [T1 Jack-block]**, about 75 mm thick [E], in 4 corner stops with a strap; its top surface is about 95 mm above the roof. Measured x -0.560 to -0.222, F 1.810 to 2.190, top z about 1.930. It lies behind the driver plate, right of the ventilator. Medium-high.
- Dark brown oiled wood #554642, edges rounded, saw marks; three steel straps over it (at both ends and centre) in sand colour, the front one with a small clamp block on its front face.
Best: 01/08 515,490,620,510; 01/03 965,655,1200,680; 01/06 900,720,1190,790.

---

## 5. Nose: shackles, crossbar, step, spare tracks

### 5.1 Tow shackles (both sides)
M R, 01/04, 01/05, 01/08. High for position, medium for bar thickness.
- U shackle hanging straight down from a bolt through the tow plate. Bolt axis along x, F 3.220, z 0.958. Bolt ends: large hexagon heads or nuts with a round shoulder on each side, centres at x +-0.83 and +-1.04, hexagon about 60 across flats [E], shoulder about 75 round [E]. The outboard end shows a stepped round pin end inside the hexagon (01/05 895,1050,935,1085).
- U bow: outside width about 0.150, lowest point z 0.752, bar about 35 mm round [E], ends swelling into eyes about 75 across around the bolt. Painted sand, wear at the bottom of the bow.
Best: 01/05 865,1045,945,1140 (left, sharpest); 01/04 440,1100,505,1160 (right); R 1490,900,1570,970.

### 5.2 Nose crossbar (modern)
- Flat-faced steel channel or bar between the tow plates, x -0.845 to +0.857, z 0.803 to 0.903, front face F 3.210, back 3.140. Welded. Colour a warmer ochre than the hull, #82542A in sun, #69615A in shade. High.
Best: 01/04 500,1100,1100,1150; R 1010,920,1520,955.

### 5.3 Folding step strip (modern)
- Flat strip about 30 x 8 [E]: two legs at x 0.536 and 0.734 (vehicle LEFT), hang from the crossbar, bend toward the hull to z 0.675 at F 3.050, then outward to a bottom rung at z 0.558, F 3.140. Sand. High.
Best: R 1430,935,1475,1030; 01/05 800,1080,890,1190.

### 5.4 Spare track on the nose (modern reproduction)
Combat-track links, hung with the **ground side outward and the pins running up-down slanted**, so you see a row of round pin lugs on top and rounded lobes below. For the link itself use `running.md` section 7.
- **Rows 1 and 2, above the crossbar:** 12 links each side by side, pitch 0.131 along x. Row 1: pin lugs z 1.265, F 3.280, x -0.633 to +0.810; lobes z 1.135, F 3.250. Row 2: lobes z 0.931, F 3.155, x -0.686 to +0.757, hanging in front of the bar's upper edge. High.
- **Row 3, below the bar:** 11 to 12 links, flat faces with the zigzag joint lines, bottom edge z 0.605, F 2.990 to 3.020, x about -0.68 to +0.74. Medium-high.
- The rows are not centred: they sit about 60 to 90 mm toward vehicle LEFT, and each lower row is shifted about 50 mm to the vehicle right.
- Pin lugs have a dark round hole with a lighter ring.
- Colour: blue-black paint over steel, #262833 (01/08), #3B3B3D (01/04), #261F1D in sun; light grey dust on edges, a few links with red-brown primer showing in the slots (01/05 875,980,890,1000). Not rusty like the running track.
- How they are held is not visible (bars behind, and the crossbar).
Best: 01/04 440,930,1210,1220; R 980,800,1580,1040; 01/08 290,655,900,870; 01/15 580,1010,1460,1330; 01/05 0,940,890,1190.

---

## 6. Glacis equipment

### 6.1 Shovel (long, socketed spade), across the glacis in front of the MG
M R, 01/08. High for the handle, medium for the blade.
- Lies nearly parallel to x. Handle end (vehicle LEFT): (0.533, F 2.715, z 1.412). Clamps at x 0.264 (z 1.428) and x -0.278 (z 1.463), F about 2.725. Socket end x -0.484, z 1.466; neck bend at (-0.684, 2.766, 1.502); overall about 1.5 m. The handle rises toward the blade, so the neck is the highest point.
- **Handle:** dark red-brown painted or oiled wood, about 38 mm round [E], #685D5F in shade, about #5A3B33 in sun; end cut square.
- **Steel socket:** sand-painted tapered tube from x -0.48 to -0.68.
- **Blade** at vehicle RIGHT: slightly dished, convex side up, about 0.30 long and 0.25 to 0.28 wide, shoulders rolled, cutting edge straight, slopes down from the neck and rests on the glacis with the cutting edge at x about -1.00, F about 2.66 to 2.98 (single-view hit, +-40 mm), so it lies half over the right mudguard. Sand paint, worn bright at the edge.
- **Clamps:** two bent strip clamps about 35 wide, 75 high on a small foot, with a toggle or wing nut on the side; rusty brown where worn.
Best: 01/03 1015,770,1385,825; 01/01 640,750,1010,800; 01/14 1390,1055,1860,1110; R 940,730,1365,790; 01/08 375,595,760,632.

### 6.2 Grab handle (original), glacis LEFT
- Round bar about 12 to 14 mm [E], a flat-topped staple standing on the glacis: feet (0.554, F 2.935, z 1.353) and (0.765, 2.956, 1.351), top z 1.405. Small weld pads at the feet with bare metal around. High.
Best: 01/03 1405,790,1490,820; 01/05 875,900,940,935; 01/14 1845,1085,1935,1115.

---

## 7. Hull sides

### 7.1 LEFT side: thin track-changing cable
A thin steel wire rope, doubled on itself in two runs, on small brackets on the side plate. **Left side only.** M 01/09, 01/10, brackets good to about 5 mm. High.
Cable centre plane x about 1.585. Diameter about 10 mm +-2 [M 01/09, ratio to the cross]. Colour grey-brown #79726B, brackets sand.

| Point | F | z |
|---|---|---|
| Front loop round a post | 2.130 | 1.727 |
| Upper run: clamp with wing nut | 1.728 | 1.728 |
| Upper run: brackets | 0.817, -0.100, -1.012 | 1.729, 1.740, 1.738 |
| Upper run: clamp | -1.926 | 1.748 |
| Upper eye with thimble | -2.261 | 1.759, on a pinned U plate reaching F -2.375 |
| Lower run starts at a post | 0.500 | 1.634 |
| Lower run: clamp | 0.074 | 1.659 |
| Lower run: bracket | -0.771 | 1.665 |
| Lower run: clamps | -1.626, -1.892 | 1.660, 1.605 |
| Rear loop round a post | -2.453 | 1.649 |
| Lower eye | -2.226 | 1.459, plate to F -2.357 |

Clamps are about 80 mm tall, 25 to 30 wide [E], hinged strip with a wing nut; plain brackets about 40 mm tall. The cable hangs 5 to 15 mm between them.
Best: 01/09 380,540,1680,790; 01/10 480,510,1600,710; 01/13 600,130,1800,560; bare brackets without cable during the refit 04/12 0,640,770,1400.

### 7.2 Tarpaulin loops
Small welded loops: base 45 x 12, loop 15 high, 22 wide [T1 Tarp-loops]. Two per side at the rear, 45 mm below the top edge: left F -0.948 and -1.775, z 1.779; right -1.007 and -1.826, z 1.765 [M]. High.

### 7.3 RIGHT side
Plain plate: no cable. Markings (section 8), tarpaulin loops, rear S-mine block, skirt. Best: 01/07 0,830,1920,1275; R 180,575,760,800.

---

## 8. Hull markings

### 8.1 Balkenkreuz, one on each hull side, none on the rear
M 01/09, 01/10 (left), R and 01/07 (right). High.
- **Outer size 0.267 wide x 0.265 high.** Arm width 0.125. Black centre bar 0.062 wide, a white strip 0.032 wide on both sides of it. Arm ends are OPEN: the black runs to the end, no white cap. No black outline.
- Left centre: F 0.290, z 1.667. Right centre: F 0.271, z 1.655.
- The museum cross is larger than the 1943 one [T1 BOV-markings]. Painted, slightly soft edges, scratched; fine dust on the lower half.
- Colour: black #23211D to #363638, white base #EBEAE6 (photo readings #D1D8ED in blue museum light, #C4B49A in warm light).
Best: 01/09 890,570,1020,650; 01/07 745,905,1017,1202.

### 8.2 Unit sign (rhomboid) and "1", front end of both sides
M 01/09, 01/10, R; 01/13 for colour. High.
- White parallelogram 0.103 long, 0.054 high, F 2.230 to 2.365, z 1.715 to 1.770. The top leans FORWARD about 22 mm on **both** sides, so the right one is the mirror image. A red vertical-slanted stripe about 15 mm wide, parallel to the front edge, 17 mm behind it.
- Behind and slightly lower a small white **"1"**, 19 x 48 mm, at F 2.210, z 1.688 to 1.735, thick plain stroke with a short square flag at the upper front.
- The driver plate weld seam passes right under the middle of the sign, so its rough texture shows through the white paint.
- Colour: white #EBEAE6, red #F56036 in sun (paint base about #C8402A [E]).
Best: 01/03 795,710,825,735; 01/14 1110,980,1140,1010; **01/13 600,180,690,235** (left side, by far the sharpest: shows the seam under the sign and the shape of the 1).
- Lower down no other text is readable on the hull in any photo. The turret number 131 belongs to the turret.

---

## 9. Damage and wear (hull)
All M unless noted.
- **Left skirt, rear segment:** kidney-shaped hole with torn edges at F -1.870 to -1.960, z 1.285 to 1.355; two small holes in the flange beside it; notches in the lower lip at F -2.140 and -2.530. High. Best 01/10 1390,600,1600,710.
- **Right skirt:** upper flange edge torn loose and curled up over about 0.25 m, F about 0.55 to 0.80, z about 1.45, with one bent tab at the rear end and a split with a folded tongue a little ahead of it (01/07 1160,1235,1400,1275) [M 01/07 by ratio to the cross, +-40 mm]. Medium.
- **Right side plate:** shallow bullet scars with bright rims: at (F 0.87, z 1.72), (F 0.99 to 1.14, z 1.48), (F 0.74, z 1.49) [same method]; 01/07 1450,970,1505,1005; 1590,1180,1740,1270; 1330,1205,1370,1235. Medium.
- **Driver plate:** clusters of small fragment scars, each 5 to 15 mm, on the vehicle LEFT end: x about 0.85 to 1.05 near the top edge and more by the left edge (01/03 1385,665,1450,740 and 1530,665,1555,700). Two nicks in the top edge, see 1.4. Medium-high.
- Glacis front edge and weld: paint rubbed to bright metal in short dashes. Mudguard corners and hinge lugs rubbed.
- Roof plate walkways: paint thin and polished around both hatches; ricochet grooves in the hatch and ventilator area (01/12 whole picture).
- Water streaks below the side cable brackets, dust in the skirt bend, dark damp rust under the nose. No heavy rust on the hull itself.

---

## 10. Roof equipment

### 10.1 Tools behind the driver plate and between the hatches
M from 01/06, 01/12, 01/08 with the roof plane. Position +-30 mm in front of F 1.5, up to 0.2 m further back. Several identities are guesses; the shapes are what is seen.

| Item | Where (x, F, z) | Description | Conf. |
|---|---|---|---|
| Sledgehammer | just behind the ridge, F about 2.230; head x 0.216 to 0.279, latch x 0.33, clamp x 0.72, handle end x 0.871 | steel head painted sand, light wooden handle about 35 round, #C09B68, held by a latch and a strip clamp. Head about 63 across the barrel, octagonal-round, chipped (01/12 900,1070,1290,1200) | high |
| Tool with a painted steel head and bare wood behind | F about 2.110, x 0.21 to 0.36 | ochre head #A27025, wood #836533, probably an axe | place medium, identity low |
| Two long wooden handles | across the roof between the hatches, F about 1.530 to 1.730, x +0.47 to -0.60 | round, about 35, dark brown | medium |
| Tool with dark heads and brown handles | right, by the turret front, from (-1.16, 1.050) to (-0.97, 1.600) | #4E361F, probably wire cutters | place medium, identity low |
| Long dark steel bar | LEFT, x 1.24, F 0.860 to -0.720, about 1.58 long | probably the crowbar | 03/22 only, low |
| Small empty bracket frame | LEFT, x 1.00 to 1.17, F 0.970 to 1.270 | flat steel, sand | 03/22, low |
| Short sand cylinder | LEFT, from (1.50, -0.430) to (1.33, -0.620) | | 03/22 only, low; not confirmed today |

Best: 01/12 40,980,1920,1230; 01/06 170,380,1480,780; 01/11 120,560,680,660; 03/22 40,15,300,180; R 1130,595,1430,640.

### 10.2 Cleaning rods and rod holders
T1 Cleaning-rod-holders; M 01/06, 03/22.
- **Holder:** a welded steel base bar with half-round notches, standing on edge across the roof, 5 notches on the right (3 for rods, 2 smaller ones outside for the tow cable); a flat clamp bar swings over it on one stud and is closed by a stud with a wing nut at the other end. Two holders per side. High for form.
- **Place, both sides: front holder F 0.730, rear holder F -0.090** (+-0.05), spacing 0.82, from |x| 1.33 to 1.56, outer end block almost at the hull edge. Left read directly from the side in 01/09 (0.714, -0.104, either side of the cross); right from R (0.750, -0.070) and 01/07 (rear one about 0.30 behind the cross centre). 01/06 and 03/22 read 0.1 to 0.25 further forward, but they look along the roof and are weak in depth; do not use them for this. Medium-high.
- End block about 42 mm long in F and 25 to 30 mm high; clamp bar and wing nut stand on top, the wing nut at about 60 mm above the roof [M 01/07, 01/09].
- **RIGHT, current:** 3 rods between the 2 runs of the tow cable: order from the edge inward cable, rod, rod, rod, cable. The rods end just in front of the front holder; their cut ends show as light ochre discs (01/06 235,630,290,655).
- Rods: wood, about 45 round [E], brown #615852, with steel threaded ferrules at the ends.
- **LEFT:** 03/22 shows rods and two holders at x 1.33 to 1.56. Both holders are there today (01/09 830,545,860,570 and 1045,555,1065,575), but the tow cable hides whether rods lie in them. T1 says early vehicles had shorter left holders for 2 rods. Medium-low.

### 10.3 Main tow cables (two, one along each roof edge)
Layout M 03/22, eyes and ends M R, 01/06, 01/13. Medium-high.
- One cable per side. Each lies doubled: **both eyes at the front**, both runs back through the rod holders, then a loop over the engine deck.
- Left: runs at x about 1.45, eyes at F 1.530 to 1.630, ferrule 1.280 to 1.370, held in the two holders (10.2), back edge of the loop F about -1.820; height of the cable centre z about 1.875. Loop: out along x 1.51 to F -1.760, round to x 0.59, F -1.780, then diagonally forward to (1.35, -0.010).
- Right: eye ends F about 1.770 at x about -1.53 and -1.34; ferrules (smooth grey sleeves about 0.10 long) directly behind the eye splice; eye clamps with wing nuts at (-1.47, 1.660) and (-1.30, 1.760). R agrees when read on the roof plane: (-1.525, 1.760) and (-1.31, 1.690). Loop at the rear: from (-1.37, -0.160) to (-0.71, -1.530 to -1.850), round to (-1.51, -1.880), forward along the right edge.
- Cable: thick laid wire rope, **about 28 to 30 mm** [M 01/07 and 01/09, ratio to the cross width], about 6 strands with a long lay (one strand crossing every 45 to 50 mm along the cable). Steel, oily dark: #2C2926 (shade), #423324 (warm light), lit strands #A2A0A3.
- Eye clamps: sand steel strap over the sleeve, about 60 wide, with a butterfly nut on top (R 675,615,755,650).
Best: R 450,590,760,650; 01/06 170,380,480,900; 01/13 700,130,1720,390; 03/22 40,15,300,180.

### 10.4 Antenna and antenna tube (rear part of the RIGHT roof edge)
M R, 03/22. Medium-high.
- **Antenna foot:** black rubber, trapezoid seen from the side, wider on top (about 90 wide, 80 to 90 high), at (-1.440, F -0.810) (03/22 gives -0.840, R gives -0.778). Rod antenna about 2 m long [E], about 10 mm at the foot, with a small ball or wing-nut joint above the rubber.
- **Stowage tube:** thin steel pipe about 45 to 50 mm outside diameter along the edge, x about -1.55, from F -0.570 to -2.590 (03/22: -0.490 to -2.500), slightly bent. Front end open and flared, dark inside; rear end closed. It rests on a bracket at the rear corner and small feet. Sand paint.
Best: R 180,570,440,620; 01/07 0,830,900,960.

### 10.5 Small things on the roof edge
- Cotter pins, small chain and thin wire ends hang from most clamps (R 1130,595,1430,640).
- Rear plate, exhausts, Feifel filters, mudflaps and engine deck: not in this file.

---

## 11. Colours

Camouflage: sand base with large soft-edged olive patches, sprayed, edges 30 to 80 mm soft. Photos taken in warm museum light or low sun read too brown. **Use 01/13 as neutral reference** (its white wall reads #FCFCFB).

| Surface | sRGB | Photo |
|---|---|---|
| Sand base, sunlit | **#BCA472** | 01/13 side |
| Olive patch, sunlit | **#A29261** | 01/13 |
| Sand, brightest front | #D6C29A | 01/13 driver plate end |
| Sand, skirt underside, shaded | #81713E | 01/13 |
| Same sand in other light | #846D4A (01/09), #91744A (01/10), #77552E (01/07 warm), #8B6D53 (R), #BBA684 (01/04), #7D6A40 (01/14 rain) | |
| Same olive in other light | #6E665A (01/09), #8F795A (01/10), #6B502C (01/07), #AD9F84 (01/04) | |
| Spare track | #262833 (01/08), #3B3B3D (01/04) | |
| Crossbar | #82542A sun, #69615A shade | R, 01/08 |
| Tow cable | #2C2926 / #423324 / lit #A2A0A3 | 01/09, 01/07, 01/06 |
| Thin side cable | #79726B | 01/09 |
| Jack block | #554642 | 01/06 |
| Cleaning rods | #615852 | 01/06 |
| Hammer handle | #C09B68 | 01/12 |
| Ventilator cap | #AE8A52 | 01/12 |

These are photo values, not albedo. For a base-colour texture start from the 01/13 pair and darken about 15 to 25 % [E], because that wall is in direct sun.

**Olive patches seen on the hull, for matching** (approximate, by eye from R, 01/03, 01/09, 01/10, 01/14):
- Driver plate: one patch at the vehicle RIGHT end, lower half, x about -1.55 to -1.15; one broad vertical patch behind and around the MG ball reaching the top edge, x about -0.85 to -0.10; one large rounded patch at the vehicle LEFT end, x about 1.05 to 1.45; the visor and the area round it are sand with a weak olive tint above.
- Sides: trace directly from 01/09 380,540,1680,790 (left) and 01/07 0,830,1920,1275 (right, partly hidden).
- Glacis and mudguards: mostly sand, weak olive shade along the middle.
Finish: matte to satin, slightly glossy where walked on. Paint thickness hides fine machining marks.

---

## 12. Which photo to open for what

| Area | Photo and region |
|---|---|
| Whole front | R 690,560,1770,1070; 01/08 0,480,1100,900; 01/15 335,795,1600,1330 |
| Front, sharpest detail of plate, visor, MG, hinges | 01/03 760,560,1560,900 |
| Head-on, for symmetry | 01/01 500,600,1400,900 |
| Left tow plate, mudguard underside, shackle | 01/05 840,900,1080,1260 |
| Right tow plate and final drive | 01/04 380,930,720,1400 |
| Left side | 01/13 600,130,1800,560; 01/09 380,540,1680,790; 01/10 480,510,1600,710 |
| Right side | 01/07 0,830,1920,1275; R 180,575,760,800 |
| Roof from above | 03/22 40,15,300,180; 01/06 170,380,1480,780 |
| Roof front close-up | 01/12 40,980,1920,1230; 01/11 120,560,680,660 |
| Bare left side with brackets, rear | 04/12 0,640,770,1400 |
| 1943 state, for reference only | 02/01 (400x234, too small to measure) |

Fitted cameras, if you want to re-project: `tools/tiger131/spec/tmp/hull/m.py` (`H(photo, pixel, plane)` returns nominal x, f, z; photos R, 08, 06, 09, 10, 04), `c03.npy` for 01/03, `c13.npy` for 01/13.
Check done on this file: about 60 points copied from the finished tables were converted back and drawn on R, 01/08 and 01/09 (`ov_R.png`, `ov_08.png`, `ov_09.png` in the same folder). They land on the parts within 1 to 6 px (3 to 15 mm at the front, up to 30 mm at the rear top corner). Not checked this way: roof items behind the turret front, the scalloped flange, colours.

---

## 13. What no photo or source shows

1. **Nose plate face behind the spare tracks**, its centre fittings, and how the tracks are hung.
2. **Belly:** plate joints, drain valves and access covers. T1 Front-drain gives a 60 mm drain hole near the front right between the first two torsion bars and mentions three drains in all, but no photo in the pack shows 131 from below at the front.
3. **Sponson floor outside**, except the strip visible in 01/13.
4. **Hatch opening diameter in the roof:** only a rough photo ratio (0.41 m). The seat and seal are not visible.
5. **Exact MG ball profile:** depth 103 mm comes from outline fitting, no side view exists. The inner step of the flange is by eye.
6. **Plugged sight holes:** whether they are filled flush or left as pits.
7. **Left front roof corner:** headlamp base bolts, S-mine strips and cable outlet are mirrored from the right side and the T1 drawings, not seen clearly.
8. **Mid-roof S-mine strips on the left:** T1 drawing only.
9. **Left cleaning rods today:** seen only in the refit photo 03/22; the left holders are confirmed.
10. **Small roof tools:** identity of the painted tool (axe?), dark-headed tool (wire cutters?) and long bar (crowbar?), and their exact place behind the turret front.
11. **Diameters** of shovel and rod handles, grab handle, shackle bar, skirt bolts: estimates from pixel width only.
12. **Sheet thickness** of skirts and mudguards, shape of the middle webs, the mudguard's under-frame.
13. **Skirt block size** behind the flange (blocks are in shadow) and thread or washer details of the 16 bolts.
14. **Rear end of the antenna tube** and its supports.
15. **Depth along the roof behind the turret front:** items known only from 03/22 or 01/06 there (cable loop over the deck, long bar, cylinder, bracket frame) may be 0.1 to 0.25 m further back than written.
16. **Which side plate wave of the scalloped flange carries which bolt** in the rear half, and the whole flange on the right side: mirrored from the left [E].
17. **True vertical position over ground:** the drawing says 470 mm clearance, my wheel fit suggests up to 25 mm more. No level reference exists in the photos.
