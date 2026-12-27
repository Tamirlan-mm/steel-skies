# TIGER 131 - TURRET INSIDE - MODELLING SPEC

Vehicle: Pz.Kpfw. VI Ausf. H/E, chassis 250122, turret 131, as restored at Bovington. Description and measurement only.

## 0. READ FIRST: frame, one unresolved conflict, source codes

### 0.1 Coordinates used here
Everything inside the turret is given relative to the TURRET, because the published drawings are:
- **x** = vehicle left positive (same as the common frame), metres.
- **v** = forward of the turret rotation axis, metres. `F = F_axis + v`.
- **w** = height above the bottom edge of the turret side wall, metres. `z = 1.843 + w`.
  (1.843 = gun axis 2.228 minus the published 0.385 from wall bottom to gun axis. The roof then comes to 2.658 against our fitted 2.660, so heights agree.)
- Clock angles: "15 deg behind 9 o'clock" = from vehicle left (+x) turned toward the rear. "Right of rear" = from straight back toward -x.

**Put the whole turret interior under one empty at (0, F_axis, 1.843) and build in x, v, w.** Then the F question below is one number, not a rebuild.

### 0.2 CONFLICT: turret radius and turret axis F
| | Common frame anchor | Published (German drawing and survey of this very tank) |
|---|---|---|
| Wall outer radius | 1.05 | **1.160** (inner **1.080**, wall 80 mm) |
| Turret axis F | 0.13 | not a published F, see below |
| Trunnion axis | - | v +1.180 |

- Sources: https://tiger1.info/EN/Turret-dimensions.html , https://tiger1.info/EN/Turret-asymmetry.html . Radius: HIGH confidence.
- The turret ring that must sit inside has a published outer diameter of 2.176 (r 1.088). **It cannot fit in a 1.05 shell.** The 1.05 has to go.
- Which F_axis:
  - Projecting the published shell through the existing camera solution, F_axis = 0.38 +/-0.04 matches the left silhouette (564 px against 567), the bottom right front corner (851,601 against 851,600) and the trunnion (831,517 against 835,520). R 1.05 with F 0.13 is a second, false solution of the same telephoto view.
  - But the gun says otherwise. Overall gun length is 5.316 and the breech rear face measures v -0.15 (section 3). With the muzzle anchor F 5.26 that gives F_axis about 0.09, which supports 0.13.
  - So the muzzle anchor (5.26) and the shell/trunnion fit cannot both be right with one axis. **NOT RESOLVED here.** Whoever owns the camera solve must settle it. Nothing below depends on it.
- If the 1.05 shell is kept against this advice: scale every ring part, wall part and wall-mounted box position by 0.905 in x and v (not their sizes), leave the gun, seats, bridge and floor alone, and expect clashes.

### 0.3 Source codes
- **P** = published figure on tiger1.info (German drawing or survey of 250122, stated error a few mm).
- **S** = scaled by me from a published scale drawing on tiger1.info. About +/-10 mm.
- **M nn** = measured from photo nn by ratio against a known size in or near the same plane. Error stated.
- **E** = my estimate. Not a measurement.
- Page addresses: `https://tiger1.info/EN/<Page>.html`, page name given in brackets, e.g. [Gunners-seat].
- Photo regions are `[x0,y0,x1,y1]` in ORIGINAL pixels. Folder 03 photos 05-19 and 01/18 are only about 400 px wide; 03/23 and 03/24 are 5184 x 3456.

### 0.4 Leave out
Red fire extinguisher (03/24 [3870,0,4600,1845]; also seen in 03/18), the "DANGER" tag and its chain (03/08 [130,112,172,155], 03/17 [0,97,22,127]), loose hoses and wire coil on the floor (03/09 [215,80,300,245]), "THE TANK MUSEUM" watermark. The empty clamps for the extinguisher are original and stay.

---

## 1. COLOURS (sampled medians)

Film scans 03/05-19 are bright and slightly green-yellow. Flash photos 03/23-24 are dark and warm. "Use" is my choice of base colour between them: it is a judgement, not a sample.

| Surface | Samples (photo and region) | Use |
|---|---|---|
| Ivory: walls, roof, beams, ring, boxes, cradle, breech ends, guard | #d4d6b0 03/17 [105,150,135,200]; #d0cfa4 03/08 [60,110,100,200]; #e5e7c7 box face 03/17; #e7e9d1 beam 03/05; #b9c09f panel in shade; #a78c69 flash 03/24 | **#d6d5b2** |
| Cupola inside | #eaeada 03/18 [85,40,90,55] | #dedcc4, cleaner than the walls |
| Blue-grey: floor, legs, bridge, elevation box, hydraulic gearbox, coaming, pedals, hull boxes | #6f7a83 03/07 [210,165,250,195]; #7a8589 03/09 [375,150,395,190]; #687072 floor 03/09; #555e68 coaming 03/07; #494b4b leg, flash 03/23 | **#616c73** |
| Junction box 5c | #525762 03/17 [108,95,145,132]; #3c3c48 03/08 | #484c57 |
| Fan basket and hub | #5a5d68 03/08 [212,58,232,68] | #555864 |
| Black castings: traverse gearbox, handwheels, sight hanger, ports, travel lock | #373942 03/07; #3b3b40 03/06 [210,110,240,120]; #302f2f 03/24 [3800,2050,4000,2250]; travel lock lit #606366 01/18 | #303236, satin, chipped to steel on edges |
| Seat leather | #6c7876 lit 03/18 [170,110,220,150]; #525a59 03/09; #3c4044 03/07; #3f413d 03/24 | #46504c, dark green-grey, semi-gloss |
| Cupola head pads (leather) | #393b3e 03/18 [195,8,215,35] | #333539 |
| Rubber pads | #4d5255 03/18 | #3c4042 |
| Sight brow pad | #626457 03/06 [215,142,250,152] | #585a4d, olive rubber |
| Yellow cable sleeve | #dacb3b 03/17 [147,160,151,190]; #c1b230 03/08 | **#d2bf35** |
| Canvas case bag | #4f5250 03/19 [235,130,280,175]; #4d4f4a 03/09 | #4a4d49, piping #55605c |
| Leather pad on guard | #423d37 03/05 [10,335,30,380]; reads maroon-brown by eye | #43342f |
| Commander's shield | #434449 03/05 [180,240,330,320]; #5d646c where light grazes | #393b40, crumpled sheet |
| Red primer on turret ring and teeth | #8c6656 lit 03/19 [105,20,150,30]; #351b1a in shade 03/12 | #7a4236 |
| Bare breech steel | #64644b 01/18 [70,240,130,252]; #53513a 03/09 | #6a685a metal, oily brown tint |
| Footrest worn to primer | #7d4634, #664236 03/23; bare steel #8c7a71 | see 5.4 |
| Clamp lining | #7c4627 03/23 [330,350,470,470] | #8a4c28 |
| Wooden crank handle | #6d492c 03/24 [4300,2400,4430,2560] | #6d492c |
| Wooden bar in MG mount | #5d5340 01/18 [283,160,289,190] | #6b5b41 |
| Jerrycan | #6a736c 03/09 [75,100,100,120] | #687069 |
| Vision block frames in rack | #515760 03/08; #50575c 03/05 | #55617a, clearly bluer than the floor grey by eye |
| Red plate frames, red knobs | #cd8486 (blurred) 03/05; #ac5858 button 01/18; #7b403d knob 03/09 | #a33038 |
| Stencils | black | #1c1b19 |

Finish: ivory is a thick, slightly glossy brush/spray coat that softens every weld and bolt. Wear is light: rust-brown weeping at joints (03/05 [255,395,300,415]; escape hatch bar 03/08 [115,100,135,225]), chips to dark primer at box corners, dirt in the ring trough.

---

## 2. SHELL INSIDE, ROOF, RING

### 2.1 Wall
- One 80 mm plate bent to a horseshoe. Inner radius 1.080 about the axis; straight front parts tangent to it, turned in **14.5 deg on the left, 20 deg on the right**. P, high.
- Height 0.815 (w 0 to 0.815). From v +0.325 forward the top edge falls 9 deg. Undercut 0.105 at the front bottom. P, high.
- Inner face smooth painted plate, faint rolling texture, no bolts. Vertical strips (2.2) stand proud of it.

### 2.2 Wall strips
- Boxes hang on vertical steel strips 25 wide (some 60), welded only at the roof corner and at the ring, standing clear of the wall by about 10 to 15 (E). They read as thin vertical lines with a shadow. P for method [Turret-wall-stowage], width P.
- Rear wall lines in 03/17 at px x 108, 138, 171, 224, 284, 372.

### 2.3 Roof
- 25 mm plate (front strip 40, edge line at v about +0.96). Underside w 0.790 (z 2.633) over the rear, falling 9 deg from v +0.325. P/S, high.
- Roof-to-wall joint: one fat uneven weld fillet about 20 to 25 leg, very visible ripples, 03/08 [0,5,180,35].
- Openings:
  - Cupola hole Ø0.850, centre **x +0.540, v -0.420**. P.
  - Loader hatch 0.350 (fore-aft) x 0.500, centre x -0.653, v -0.098, 10 screws round it. P/S. The opening edge is shown in 03/05 [200,0,400,75] with a rubber lip and brushed-looking edge.
  - Fan, centre x -0.550, v -0.760. P/S.

### 2.4 Roof beams (two)
- Two fore-aft plates on edge, 20 thick, outer faces 0.470 apart (x +/-0.235), from v +0.963 to -1.08. P [Roof-beams].
- Depth below roof: 32 at front, 113 at the roof break (v +0.325), 95 at the axis, 61 at the rear. Lower edge is nearly straight, w 0.656 front to 0.728 rear. S.
- Heavy hand-laid weld along the top on both sides, herring-bone ripples 8 to 10 pitch (E), 03/05 [0,112,350,135].
- **Left beam**: kinked slightly to clear the cupola and cut out there; the cut-out is covered by a spot-welded rectangular sheet. P [Commanders-shield].
- **Right beam**, face toward the loader:
  - stencil **"Dichtstopfen bezw MG"**, hand-stencil capitals and lower case, black, 03/05 [57,140,200,165]
  - number plate **3**, black figure in thin red frame, tilted, 03/05 [239,146,267,180]
  - hinged ivory clamp with wing screw and a 4-knuckle hinge below it, 03/05 [343,124,400,220]
  - oval weld plugs in the roof beside the beam, 03/05 [207,63,250,83]
- Best: 03/05, 03/17 [150,0,205,55], 01/18 [0,0,110,55].

### 2.5 Support ring (ivory shelf the crew sees round the turret foot)
- Outer Ø2.176, inner Ø1.880, 30 thick tapering to 14 at the inner edge, **top at w +0.130, z 1.973**. P [Turret-support-ring], high.
- 24 bolts on Ø2.050, 15 deg pitch, first ones at +/-7.5 deg from dead ahead; the four at the front are flush. Locking tabs 40 x 175 lie across pairs of bolts. P.
- Large hexagon heads, about 40 across (E), 03/24 [4640,40,5030,420].

### 2.6 Bearing, toothed ring
- Ball race outer Ø2.100, inner Ø1.836, 158 balls. Toothed ring: **204 internal teeth**, red primer. P [Toothed-ring], [Turret-bearing-early].
- From inside it is hidden by the race guard except at the pinions. From below it is plain: 03/19 [0,0,400,150] (red ring, black sealing groove, ivory guard).

### 2.7 Race guard (ivory cowl)
- Curved sheet in removable segments, r about 0.935, from about 41 to about 140 below the ring top (w +0.089 to -0.010), lower lip turned in about 28. S, medium.
- Long horizontal joints and countersunk screws, 03/07 [40,0,160,95], 03/24 [3050,1000,3900,2700].
- Black half-round cover over the azimuth pinion, 2 screws, 03/24 [3600,1800,4210,2410].

### 2.8 Nine sealing clamps
- Ivory. Cap plate, rounded body, big hexagon nut with a smaller threaded stud end; stand about 36 above the ring. S [Turret-seal-early], [Turret-sealing-instructions].
- Centres (x, v): (+0.322,+0.867), (-0.559,+0.739), (-0.889,+0.241), (-0.889,-0.243), (-0.650,-0.655), (-0.238,-0.899), (+0.245,-0.899), (+0.718,-0.594), (+0.902,+0.241). High.
- The one behind the commander has plate **14** (black on white, red border), 03/24 [1555,285,1690,400]. Clamp shape best at 03/24 [3500,1500,3850,1900].

### 2.9 Front inside
- Mantlet opening from the gun centreline: 0.735 to the right, 0.845 to the left, +/-0.275 vertical. P.
- Ivory L-section sealing frame round it with a 22 thick rubber; plates **2** (white figure on black, red frame) at both sides: 03/06 [169,136,178,148] and 01/18 [54,101,60,109], [304,121,311,130]. Frame bolts have bent locking tabs.
- Recess for the sight 160 x 50 with two bores (front Ø13) about 82 apart, centre x +0.480, 0.070 above the gun axis. P [Telescope-holes].
- Coaxial MG bore x -0.455, 0.070 above the gun axis. P.
- Coaming front left: blue-grey sheet 390 high with 45 deg cut corner, a niche deeper than 100 behind it, red oil filler cap behind. P/S. 03/07 [155,0,245,95].
- Black smoke-trigger cable runs round the opening edge under small welded ivory clips every 90 to 120 mm (E), 03/06 [130,115,400,125].

---

## 3. GUN INSIDE THE TURRET (KwK 36, all moves with elevation about the trunnion)

Gun axis x 0, w +0.385, **z 2.228**. Trunnion v +1.180. P.

### 3.1 Breech ring
| Item | Value | Source | Conf |
|---|---|---|---|
| Length | 0.610 (0.580 block + 0.030 collar) | S [Cradle] drawing; scale checked twice: overall 5.316 and barrel Ø0.235 both give 8.63 to 8.70 mm/px | medium-high |
| Height | 0.320, centred on the gun axis (w 0.225 to 0.545) | S | medium-high |
| Width | 0.32 | E, +/-0.03 | low |
| Rear face | **v -0.15** | M 03/09: spring drum centre v +0.03 +/-0.05, drum 0.18 ahead of rear face by 03/29. Do NOT use muzzle F minus 5.316 | medium-low |
| Front of ring | v about +0.46 | from the two above | medium-low |

- Shape (03/29, same gun type, other mount: shape only): top flat over the front 0.33, then slopes down 40 mm over the rear 0.25, ending in a corner radius about 35. All long edges rounded 20 to 30. Bottom slightly rising toward the rear.
- Rear face: tall opening for the case, oval funnel mouth about 0.15 wide x 0.24 high (E), smooth flared walls. Identity plate/stamps on the lower rear.
- Block: **vertical falling wedge**. In 131 the block is down (breech open). From above you see a rectangular slot with the round chamber mouth inside: 01/18 [61,190,145,255].
- Right side: **closing-spring drum** Ø0.19, 60 to 70 thick, centre 0.18 ahead of the rear face and about 0.08 below the gun axis, x -0.16 to -0.23, with raised centre boss Ø about 45; polished steel in 131. M 03/29 + 03/09, medium-low. Operating lever with ball end hangs from it. Above it a quadrant with stamped "Sicher" and "Feuer" and a round lug forward.
  - Best shape: 03/29 [770,560,1100,900], lever [1050,830,1220,980], markings [860,390,1010,480]. In 131: 03/09 [185,0,256,43].
- Colours: right side face, slot interior, top plate and travel-lock lugs are **bare steel**; everything else ivory. P [Gun-breech].
- Travel-lock lugs on top, 0.30 to 0.48 ahead of the rear face (v +0.15 to +0.33). S.

### 3.2 Cradle rear plate and top
- Ivory plate right in front of the breech ring with four stitched-leather buffers on metal bases, painted ivory. P [Cradle].
- On top: black scalloped handwheel (6 lobes) for the tube seal with plate **5**, 03/06 [367,125,395,150], 01/18 [163,120,188,137]; two red oil taps at its foot, 01/18 [166,139,173,145], [188,139,195,147]. A black flat link bar runs sideways to the left, 03/06 [283,137,370,150].
- Flat raised rectangle and seam lines on the cradle top, 01/18 [100,145,165,185].

### 3.3 Recoil buffer and recuperator
- **Buffer: upper RIGHT.** Ivory cylinder Ø about 0.105 (M 01/18, scale from a Ø62 tube, +/-0.015), rounded shoulder, rectangular clevis end about 75 square with a large hexagon and 4 small screws. 01/18 [183,150,245,230], end [200,212,230,252].
- **Recuperator: upper LEFT.** Ivory cylinder Ø about 0.10 (M 03/06, +/-0.015) with a cast eye, 2 hex bolts, and a grey flexible hose clipped down its side. 03/06 [262,155,335,240].
- The left breech lug sits below the centre line to clear the recuperator. P.
- Black trigger/safety box above the buffer with red push button and small red-framed plate: 01/18 [202,150,232,182].
- Red telltale lens in a black box left of the gun: 03/06 [285,161,298,178].

### 3.4 Recoil guard
- **Left side**: pressed ivory sheet panel with rolled top and bottom tube edges, about 0.155 high (M 03/05, +/-0.03), at x +0.30 to +0.34, from a bolted flange at v -0.29 back to v -0.62, there turning right in a rounded corner (R about 60) as the rear cross bar. Two independent routes agree (03/18 back-projection; 03/05 ratio to the 240 mm bracket plate gives 0.36 to 0.42 length). Medium.
- Rear cross bar at v about **-0.62 +/-0.06**. M 03/18 against the seat pivot at the same height. Note: only 0.47 behind the breech, less than the usual recoil figure, so one of the two is probably 5 to 10 cm out. Do not animate full recoil on these numbers.
- Leather pad on the inside of the rear left corner, D-shaped top, stitched edge, maroon-brown: 03/05 [0,319,41,412].
- **Recoil scale** on the panel inside: steel bar about 190 x 22 with slider and hexagonal hole at the front end, 03/05 [115,348,217,393]. Stencil below: **"braun ark"** (the brake fluid name with a missing letter) 03/05 [148,384,188,404].
- **Semi-automatic bracket plate**: 240 x 105, 6 bolts (105 pitch, rows 75 apart), just ahead of the flange, curved cam rail with a spring latch, oval ring-pull. P for the plate [Semi-automatic-bracket]. 03/05 [254,440,389,508].
- **Right side**: one ivory tube rail only, Ø about 35 (E +/-8), S-bent, running forward to a clamp on the cradle. 03/09 [0,42,400,75], clamp [365,0,400,45]; 03/05 [0,470,340,617].
- **Case bag**: dark grey-green canvas with thick piped rim, hung by small forked ivory lugs from the rails; open top the full width between the rails, front edge at about v 0, hanging nearly to the jerrycan rack. 03/09 [0,0,190,100], 03/05 [0,415,330,617], from below 03/19 [215,118,290,190]. Depth 0.40 to 0.45: E.

### 3.5 Travel lock (roof, between the beams, plate **1**)
- Black. Two bracket boxes about 90 wide x 125 high joined by a flat-faced bridge, two round shaft housings, two hooked arms below, black rod with ball ends across the front. Total width about 0.43, i.e. beam to beam. M 01/18, +/-0.05.
- v about +0.25 +/-0.10 (sits over the breech lugs). Inferred. Low-medium.
- 01/18 [91,3,212,75], plate 1 at [142,28,150,40], rod [90,55,250,85].

### 3.6 Counterbalance
- **Black spring cylinder** lying along the front right wall just above the ring, Ø about 0.10 (M 01/18, +/-0.02), visible part 01/18 [345,178,400,230]. Length not visible: E 0.40 to 0.60.
- Black forged links and yokes from it up to the mantlet right corner: 01/18 [300,92,370,205].

### 3.7 Coaxial MG mount
- 131 has **no MG 34** fitted. The mount holds a plain worn wooden bar in a black cradle: 01/18 [250,120,312,222]. Mount axis x -0.455, w +0.455, z 2.298.
- If the game needs the gun, add an MG 34 there; that is a completion, not what the photo shows.
- Black tube in a collar on the roof right of the right beam, Ø about 40, seen length about 150: 01/18 [273,0,317,82]. Very likely the MG sealing plug ("Dichtstopfen") named by the stencil. Inference.

---

## 4. GUNNER (front left)

### 4.1 TZF 9b
- Two eyepieces, centres on x +0.480 +/-0.03, sight line w about +0.455, z about 2.298, eye end at v about +0.45 (E).
- Eyepiece spacing about 60, outer Ø about 47, bright glass; brow pad: olive rubber half-horseshoe about 180 wide x 115 high. M 03/06 against the hanger feet spacing 175, +/-15 percent.
- 03/06 [190,138,270,190]. Under it brown/black optics housing and a round black cap [210,205,235,215].
- Body forward of the eyepieces is one straight articulated tube pair into the mantlet recess: no photo shows it.
- **Hanger**: black forged plate, V-shaped, two square feet at x +0.390 and +0.565, v about +0.57, bolted to the roof; chain and pin; grey plate "Achtung! ..." with two more lines (unreadable). 03/06 [181,70,278,140], 01/18 [18,35,82,90].

### 4.2 Gunner's traverse handwheel
- Horizontal black dish wheel, Ø 0.23 to 0.27 (drawing 0.273, photo ratio 0.23), centre **x +0.490, v +0.689**, w +0.30 +/-0.07 (z about 2.14). S/M, height low.
- Black cast arm 64 wide from the bracket at x +0.76 to +0.91, v +0.63 to +0.755 on the ring. Flanged joint, knurled coupling, drive shaft going down-left.
- 03/06 wheel [178,230,272,260], arm [82,212,240,245]; 01/18 [0,130,78,165].

### 4.3 Twelve-hour traverse clock
- x +0.79, v +0.55 to +0.60, facing rear and slightly right. Black square casting, ivory round dial, black 1 to 12, one pointer, jointed shaft. S [Traverse-clock]. In 131 the lower edge shows at 03/06 [90,240,140,260].

### 4.4 Bridge (Brücke) under the gun
- Main tube axis w -0.175 (z 1.668), Ø 90, from x +0.098, v +0.55 across to the flange on the elevation box at x -0.518, v +0.638; the right end swells to a Ø137 sleeve, open at the rear. S, medium-high.
- Lower tube Ø 50: elbow from the main tube, collar at (x +0.225, v +0.312), axis w -0.331, to a vertical tube at (x +0.81, v +0.139), which rises, bends over at w +0.19 and ends in a 3-bolt plate on the ring (x +0.93 to +1.04, v +0.04 to +0.18). S.
- Blue-grey, oily. 03/09 [300,20,370,100], 03/19 [100,45,180,185].

### 4.5 Elevation gear box ("box" with the loader seat on it)
- On the ring, right front. Side plate at x -0.535 to -0.55, v +0.38 to +0.68, w +0.184 to -0.263, corners cut, about 10 bolts; round flange R 0.112 at v +0.532, w +0.025. Top plate on the ring with 6 bolts (x -0.59 to -0.92, v +0.38 to +0.76). S.
- 16-tooth pinion meshing with a toothed arc under the cradle. Teeth show at 03/09 [385,42,400,108], 01/18 [235,225,258,240].
- Blue-grey cast and welded, chamfered edges, one round boss with a big nut 03/09 [343,150,370,180]. Best 03/09 [340,75,400,225].

### 4.6 Elevation handwheel and trigger
- Vertical wheel, plane x +0.187, centre v +0.551, w -0.175 (z 1.668). Ø 0.247, rim 23, 4 flat spokes, knob toward the gunner to x +0.284. S, medium-high. About 1 degree per turn.
- Black, rim worn to grey steel. Curved trigger bar behind the rim.
- Switch box with small lamp just under it, blue-grey, x +0.07 to +0.10, w -0.263 to -0.316.
- 03/19 [92,130,135,168], 03/07 [236,12,254,68]; trigger parts with a brass/wood grip 03/07 [226,58,250,85].

### 4.7 Gunner's seat
- Pan: D-shape 0.38 wide x 0.32 deep, centre x +0.530, v +0.195, turned 10 deg to the right, tilted 5 deg. Top of cushion w -0.240 (**z 1.603**), underside w -0.302. Four slots in the pan. P/S [Gunners-seat], medium-high.
- Leather cushion about 50 thick with a stitched welt round the edge.
- Back: small curved pad 200 wide on an arm clamped to the vertical tube, centre about (x +0.535, v +0.017), clamp 70 high, pad 135 above clamp. S.
- 03/07 [145,88,220,150]; underside 03/19 [130,92,200,150]. The back clamp seen in 03/07 is the black domed part [120,90,162,135].

### 4.8 Foot pedals
- Blue-grey welded frame with large round holes, turned about 18 deg right. Floor bolts at (x, v): (+0.516,+0.346), (+0.411,+0.312), (+0.310,+0.278), (+0.396,+0.574), (+0.315,+0.543), (+0.231,+0.516). P/S [Gunners-pedals].
- 131 has the **two-pedal** hydraulic control (two studded plates, right one tilted forward) and a separate small black MG pedal; linkage rod to the gearbox.
- Curved leg shield on a tube arm at the far left: 03/19 [55,115,90,240]. Frame: 03/19 [85,165,190,235].

---

## 5. FLOOR, LEGS, HYDRAULIC DRIVE

### 5.1 Turntable floor
- Disc **Ø1.460** (r 0.730), rim 35 high. P [Turret-floor-1], high.
- **Top at w -0.789, z 1.054.** Derived two ways that agree: hull floor beams, and leg length 0.550 to the bridge flange. Nominal by hull drawing 1.021; our photo frame is 33 mm higher overall. Medium-high. Headroom to the roof 1.579.
- Tread: round raised studs, **square grid 15 mm pitch** (M 03/23: 14.1 to 16.0), stud Ø about 5, height about 1.5 (E). Rows are turned 16 deg from the tank axis on the loader's door and run differently on the other plates, so do not use one continuous texture.
- The hull floor outside the disc is different: **diamond (lozenge) tread**, 03/23 [600,2500,1500,3300].
- Underside (03/19 [80,205,350,275]): central hub ring, radial ribs 45 deep tapering, and 30; rim band with rivets; slip-ring opening Ø about 0.33 (E).
- Loader's side **hinged door**: hinge line x -0.233 from v -0.29 to +0.29, hinges at v +/-0.166, edges then run out diagonally through about (x -0.367, v +/-0.52) to the rim. Oval recessed handle, plate about 110 x 160, at x -0.636, v 0. S/M. 03/23 hinges [3110,2330,3310,2500], [4070,2940,4290,3110]; handle 03/09 [188,229,222,252].
- Wear: grey paint gone from the stud tops everywhere, broad polished patch on the loader's door near the rim, rust in the seams. 03/23 [2000,2300,3300,3400].

### 5.2 Hub
- Half-open sheet dome R about 0.18 on the axis over a flange ring, with a square duct toward the rear right leg. The conduit cover is a folded strip with 4 bolts, from the leg foot (x -0.29, v -0.56) to the dome (x -0.08, v -0.21). M 03/23. Dome [3500,1640,4500,2700], strip [1990,1950,3340,2160].
- Hydraulic/slip-ring unit in it, bright metal with a small red knob: 03/09 [170,95,222,146].

### 5.3 Legs (three, 120 deg apart, each a tube Ø 52, foot flange with 2 bolts)
| Leg | Foot (x, v) | Top (x, v) | Notes |
|---|---|---|---|
| Left | +0.656, 0 | about +0.92, 0 at ring | grey box on its inside 03/19 [205,68,226,98]; leg [195,43,220,212] |
| Front right | -0.342, +0.586 | -0.373, +0.648 | 0.550 high to the bridge flange, S-bend 65 |
| Rear right | -0.335, -0.573 | -0.518, -0.914 | 4 bolts on ring; blue-grey below, **ivory above the joint** |
S [Turret-legs], medium-high.
- Rear right leg holds the spare MG barrel: black stencil **"Ersatzlauf"** along the tube 03/23 [1000,890,1310,1220]; two hinged spring clamps, blue-grey outside, orange-red lining, 03/23 [0,280,600,1100], [1440,1560,1670,1900]. In 03/09 [0,150,95,205].
- Flexible steel conduit Ø about 25 climbs this leg to junction box 5c: 03/23 [1550,1230,2060,2010].

### 5.4 Commander's footrest loop
- Tube Ø 25 bent to a loop 400 x 108, centre x +0.490, v -0.03 to 0, w -0.366 (z 1.477), behind the gunner's seat. S, medium.
- Blue-grey in 03/07 [190,130,236,157]; in 03/23 [3500,0,5184,1450] worn to **red primer with bare steel at the bend**. Use the 03/23 state.

### 5.5 Hydraulic traverse gearbox (on the floor, left)
- Blue-grey casting. Middle body x +0.166 to +0.470, v +/-0.12, about 0.314 high, 4 lugs with bolts at x +0.20 and +0.44, v +/-0.142. End housings make it about 0.68 long overall: the right end reaches the turret centre, the left end sends an inclined shaft up to the commander's gearbox. S [Turret-hydraulic-gearbox].
- Looks like a round drum with bands and a lifting eye: 03/07 [195,148,275,215].
- Black selector lever with ball knob and a T-handle: 03/23 [3750,1500,4700,2400].
- Red panel with rows of grease nipples below the floor edge at the left: 03/07 [127,216,160,250].

### 5.6 Things on the floor
| Item | Position | Size, look | Photo |
|---|---|---|---|
| Jerrycan in an angle-iron rack, corners lined with orange-brown strip | behind the hub, about (0, -0.45), M 03/09 +/-0.08 | can on its side, pressed X facing up, grey-green, chipped. Standard can 470 x 345 x 165 (general knowledge) | 03/09 [44,93,143,156] |
| KwK spares box frame, **empty in 131** | about (x +0.07, v +0.32), M 03/09 +/-0.06 | open frame 200 x 250 of low angle; box itself 200 x 250 x 140 [KwK-spares-box] | 03/09 [230,88,278,130], 03/23 [4580,2040,5184,2900] |
| Spring clamp with orange lining | about (x -0.09, v +0.37) | holds nothing | 03/23 [4700,2820,5080,3220] |
| Funnel-shaped socket | (x +0.343, v -0.567), M 03/23 +/-0.03 | flared cup on a short tube, mouth about 60; probably for the foot of a stowed periscope | 03/23 [2830,530,3030,800] |
| Tall curved guard with **wire mesh** on its inner side | rear left, standing at (x +0.49, v -0.61) to (+0.62, -0.38), M 03/23 +/-0.05 | about 0.65 tall x 0.27 wide, legs 0.15 (E); blue-grey sheet, mesh in a frame with 2 shelves; purpose unknown | 03/19 [285,67,338,215], mesh 03/23 [3000,0,3760,500] |

---

## 6. COMMANDER (rear left)

### 6.1 Traverse gearbox (black, chipped, left wall)
- Centre x +0.839, v -0.134. Housing R 0.130; lid R 0.135 with 6 bolts and raised cast lettering round the edge (unreadable). Base plate on the ring with 6 or 7 bolts. Body from w +0.141 to +0.32, top cap to w +0.371 (z 2.214). Conical lower part and pinion below the ring. S [Traverse-gears], medium-high.
- 03/07 [15,88,130,200]; pinion from below 03/19 [212,30,250,66].

### 6.2 Commander's auxiliary traverse handwheel
- On a cowl at the rear of that gearbox; axis nearly horizontal, facing the commander. Black rim about 25 thick, 4 spokes, **turned dark wooden crank handle with steel collar** standing out from the rim. Ø about 0.25 (E).
- 03/24 wheel [3995,2575,5184,3050], handle [4270,2270,4450,2610]; 03/07 [5,200,108,255].

### 6.3 Seat
- Column at x +0.490, v -0.740, on 4 bolts. S [Commanders-seat].
- Lower pad 323 fore-aft x 380 wide, plan x +0.306 to +0.683, v -0.329 to -0.624, corners R about 120, 25 deep pan. Lower pivot v -0.648, **z about 1.937**.
- Upper pad (seat when head out, else backrest) 270 x 230, rounded triangle narrowing downward, pivot v -0.70, z about 2.305. Pivots 368 apart. Lower pad to vision slits 790. P/S, medium-high.
- Black steel hinge blocks with an exposed coil torsion spring 03/24 [2350,120,3060,400]; black rubber lever grip 03/24 [1660,0,2350,270].
- Leather with crease marks, light scuffing along the front edge, thin piping. 03/24 lower [1630,1430,3490,2930], upper [2000,400,3400,1360]; both in plan 03/18 [150,95,245,220].

### 6.4 Commander's flash shield (between him and the gun)
- **Black sheet metal, not leather.** Hangs from the left beam, two bolted ribs, horizontal folds, dented and bent; scratches to grey. P for its nature and presence in 250122 [Commanders-shield].
- Length at least 0.55 (M 03/05), height 0.40 to 0.45 (E). x about +0.24, v from about -0.60 to 0.
- 03/05 [127,207,399,353] (loader's side), 03/07 [265,25,400,255], 03/24 [0,0,1830,3456] (commander's side).

### 6.5 Azimuth indicator drive
- Small egg-shaped black gearbox 217 x 115 x 50, centre x +0.785, v -0.516, 4 screws; shaft down to a pinion on the toothed ring, black jointed shaft up and forward to the cupola front. P/S [Traverse-indicator].
- 03/24 cover [3600,1800,4210,2410], shaft foot [4250,1600,4680,2165], shaft [4450,1250,5184,2000].

### 6.6 Cupola inside
- Drum centre x +0.540, v -0.420. Ø 0.870 at base, 0.840 at top. Top 0.265 above the roof: w 1.080, z 2.923 (common anchor 2.933, take the anchor and stretch 10 mm). P [Drum-cupola-main-ring].
- **Five vision slits**, one dead ahead (P), spaced evenly at 72 deg (S), 15 high, centre 0.085 above the roof (w 0.900, z 2.743). P for the heights.
- Base ring inner Ø 0.695, 10 bolts in scalloped flanges. Top opening Ø 0.460, rim ring, hatch hinge at right front (18 deg ahead of right), padlock eye opposite. P.
- Each vision position: black frame about 230 wide with glass block 150 x 70, upper and lower rows of small black rubber blocks (3 per row), a clamp with a T-screw and small lever on top. 03/18 [92,0,175,80], [232,0,318,88], [52,112,105,215], [300,120,355,205].
- Between them five **black leather head pads**, rounded slabs about 130 wide x 200 high x 40 (M 03/18, +/-20 percent): [186,0,224,46], [57,55,110,120], [303,60,352,122], [82,214,138,250].
- Ivory brackets with a bolt at each side of every frame.
- **Azimuth ring**: toothed indicator ring (red-brown) on 3 bearings with a pointer above the front block. P [Traverse-indicator]. Not visible in any of our photos: use the text only.
- Black tube arm for the scissors telescope with clamp and T-screw at the front, on two cupola bolts. P [Scissors-scope-support-1]. 03/07 [315,20,400,140].

### 6.7 Left wall, from rear to front
| Item | Where | Look | Source |
|---|---|---|---|
| MP port | rear left 45 deg: x +0.764, v -0.764; centre w +0.397 (z 2.240) | inner plug disc Ø 0.225, 6 nuts on R 0.151, ivory. Hole pattern 03/12 [25,95,68,135] | P/S |
| Plug holder loop, plate **9**, label **"Dichtstopfen"** | just by the port | ivory strap loop with wing screw | [Pistol-port-plug] |
| **"Leuchtpistole"** | beside it, tilted L-bracket, 2 hooks, belt | ivory | P [Flare-pistol] |
| **"Gasmaske"** straps | upper wall | strip with webbing loops | P [Turret-wall-stowage] |
| **"Feldflasche"** (written vertically) | below | U-loop on 50 x 25 plate | P [Water-bottle-stowage] |
| **"Fernglas"** box | 25 deg behind 9 o'clock: x +0.847, v -0.390, on the ring | 130 x 90 x 35, ivory, black stencil | P [Binoculars-stowage] |
| Second vision-block box | behind the commander | as 7.3 | S |
| Circuit board | centred 11 deg ahead of 9 o'clock: x +1.02, v +0.19; w 0.420 to 0.733 (z 2.263 to 2.576) | see 8.1 | P/S [Turret-circuit-board] |
| **"Rohr u. Wiegenbuch"** box | under the board | flat ivory book box | P [Turret-wall-stowage] |
| Vision port left, plate **8** | x +0.975, v +0.545, centre w +0.48 (z 2.32), medium-low | see 7.1 | S |
| Atemschlauch pair | on the roof, see 7.4 | | S |
Exact placing of the plug holder, pistol, Gasmaske and Feldflasche on the LEFT wall is only described, not dimensioned: medium-low.

---

## 7. LOADER SIDE AND REAR WALL

### 7.1 Side vision ports (left and right)
- Welded ivory pad plate with rounded corners; hinged black faceplate, slot opening 160 x 72, thick glass, two large black thumbwheels (octagonal grip) left and right, hinge bar on top and bottom. Hole through the wall Ø 0.170. P [Direct-vision-blocks], [Turret-vision-port-frame].
- Plate **8**: white 8 on black, red frame, turned 90 deg.
- 03/06 [15,135,107,240]; bare frame 03/12 [197,77,232,130].

### 7.2 Loader's seat (faces the REAR)
- Pad centre x -0.580, v +0.090 (v -0.061 to +0.238, 386 wide), cushion top w -0.213 (**z 1.630**). Back pad 207 x 112 at v +0.26 to +0.31, w +0.054 to +0.169. S [Loaders-seat], medium-high.
- S-bent tube Ø 35 from a post at x -0.583, v +0.343 fixed by 2 bolts to the elevation box; total 463 high, 407 reach. Seat folds up and swings 90 deg.
- Dark green cushions with rounded edges, back pad thick and slightly curved. 03/09 pad [195,140,270,216], back [306,130,352,217], tube [262,165,322,205].

### 7.3 Rear wall (03/17 is a near straight view; angles from the beam ends at +/-12.6 deg, +/-3 deg; heights +/-0.02)
| Item | Angle from rear | w bottom to top | Size W x H x D | Photo 03/17 |
|---|---|---|---|---|
| Junction box "5c" | 28 right | 0.465 to 0.630 | 0.17 x 0.17 x 0.06(E), dark grey-blue, cable glands: 5 on top, 5 on the right-hand side as seen, connector below | [95,78,155,143] |
| MP rail, vertical stencil **"M.P."** | 18 right | 0.13 to 0.68 | channel about 50 wide x 0.55, rubber-lined fork at top, grey felt pad and hinged grey foot at bottom | [158,70,180,245] |
| Plug holder ring | 17 right, at the roof | 0.74 | ivory split ring Ø about 55 with thumb lever | [163,28,195,55] |
| Vision-block box, strap **"2 Schutzgläser"** | 7 right | 0.560 to 0.715 | 165 x 155 x 115 (P) , ivory box, two blue framed glass blocks side by side | [199,57,253,106] |
| Label **"M.P. Munition"** and short strap strip under it | 11 right | label 0.55, strip 0.50 | label 118 long; strip about 200 x 25 | [177,115,214,122], [178,125,240,135] |
| Box 1 **"1 Fernhörer / 1 Mikrofon"** | 5 left | 0.480 to 0.675 | 192 x 194 x 102 (P [Headphone-box]) | [256,72,319,131] |
| Box 2, same label | 20 left | same | same | [333,68,400,131] |
| **"Leuchtmunition"** box 1 | 3 left | 0.235 to 0.385 | 160 x 145 x 110 (P [Flare-stowage]), lugs 180 x 100 | [251,163,305,212] |
| **"Leuchtmunition"** box 2 | 23 left | same | same | [350,163,400,215] |
| Label **"Steckschlüssel"** with key clip strip | 12 left | 0.41, strip 0.38 | label 98 long | [308,156,339,161] |
| Yellow sleeve | whole rear | 0.21 to 0.23 | Ø about 22 | see 8.2 |
- Boxes: folded 1.5 sheet, overlapping lid with turned edge, one centre toggle latch, spot-welded lugs. Letter height about 16 on the boxes; rounded sans-serif (like DIN) stencil, black.
- Labels sit on slightly yellower rectangles of paint: 03/08 [0,65,57,82].

### 7.4 Breathing-tube holders "Atemschlauch"
- Ivory tubes **Ø62 x 340**, hinged round lid at the rear end, stencil **"Atemschlauch"** lengthwise. P [Breathing-tube-holders].
- Gunner pair x +0.77 and +0.86, v +0.318 to +0.663. Loader one x -0.495, v +0.465 to +0.807. S.
- 03/06 [21,51,104,117], [60,52,129,116]; 01/18 [301,21,345,80]. (03/12 shows the empty mounts.)

### 7.5 Right wall, rear to front
| Item | Where | Look | Source |
|---|---|---|---|
| Escape hatch inner side | rear right 45 deg: x -0.764, v -0.764; centre w +0.460 (z 2.303) | round, outer edge Ø 0.557, inner step Ø 0.480, 120-wide notch at the bottom. Vertical locking bar 80 x 25 x 508 in U-guides at w 0.638 and 0.280, two T-screws with paddle handles. Rust streaks along the bar | P [Escape-hatch]. 03/08 [52,55,205,256], bar [118,55,170,230] |
| **"Gasmaske"** | forward of the hatch, about 22 deg behind 3 o'clock, w 0.70 | large black letters, cap height about 30 | M 03/08 [0,69,54,81] |
| **"Feldflasche"** (vertical, reads upward) | below it, w 0.16 to 0.36 | same size, with strap bracket above | M 03/08 [0,175,15,241], bracket [0,133,18,150] |
| **"Entlader"** loop | 28 deg behind 3 o'clock: x -0.950, v -0.507; 0.135 above the ring | strap loop 94 on a 130 plate | P [Shell-ejector] |
| MG bipod frame | near 3 o'clock, close to the roof (about 0.11 below) | 380 x 160 frame with belt on two strips 280 apart | P [MG-bipod-stowage]; place in 131 medium-low |
| Vision port right, plate **8** | mirror height of the left one, z 2.32 | 7.1 | S, medium-low |
| **"Gepäckschrank"** | front right wall, ahead of the port | 260 wide x 325 high (front 225) x 165 deep, 30 bevel at the forward corner, curved side tops, keyhole mounts, stencil on the rear side facing the crew | P [Loaders-box]; exact v not given |
| Counterbalance | front right, on the ring | 3.6 | |

### 7.6 Loader's hatch underside
- Underside: four sliding locking arms moved by a small lever, and a handwheel that clamps them for travel; small welded loop for the holding cable. P [Loaders-hatch]. Hinge at the front (general knowledge, not checked here). Our photos only show the hole edge, 03/05 [200,0,400,75]; the colour of the handwheel is not shown.

### 7.7 Grab handles
- 15 mm rod, ivory. Commander inner (x +0.310, v +0.112) to (+0.340, 0); outer (+0.880, +0.037) to (+0.820, -0.065); loader one 0.200 from the wall, its rear end 0.150 ahead of the axis. P [Roof-handles]. One end shows at 03/06 [350,0,385,40].

### 7.8 Smoke-grenade triggers
- Two black boxes on the roof, red stencil **"Nebelkerzen"**. One on the inside of the left beam at x +0.25, v -0.054 to +0.076; one at x +0.91, v -0.158, turned about 33 deg. P/S [Smoke-grenade-triggers]. Edge visible 03/06 [335,95,355,115].

---

## 8. FAN, LAMPS, ELECTRICS

### 8.0 Ventilator
- Centre x -0.550, v -0.760. Ø 0.325 flange with 6 hexagon nuts on lugs, bowl-shaped basket of meridian and ring bars (about 32 x 5 openings, counted in half view), closed motor hub below Ø about 0.13 x 0.07 with a small bright data plate, cable from the hub side to a round roof junction. Drop below roof about 0.20 (M 03/08, +/-0.02). P for diameter and place [First-turret-fan].
- 03/08 [172,10,275,75] (best), 03/17 [20,3,120,65].

### 8.1 Circuit board (left wall)
- Black board 0.313 high x 0.289 wide on two 25-wide strips 250 apart and one 60-wide lower leg.
- Carries: **"Notbatterie"** box, two round junction boxes, a socket, slide switch, white rotary switch, two intercom boxes. P [Turret-circuit-board], [Tiger-backup-battery]. No photo of ours shows it assembled; frame only in 03/12 [160,50,192,115].

### 8.2 Cable runs (yellow in the restored tank)
1. Junction box 5c, top right: main sleeve Ø about 22 curves down beside the MP rail, passes behind its foot, then follows the ring top round the rear wall behind the azimuth gear to the circuit-board leg. 03/17 [140,70,165,215] then [180,208,385,222]; 03/18 [215,85,310,185]; 03/24 [3000,150,3900,1000] and [4480,1520,5030,2740].
2. Fan: thin yellow wires from box to the roof junction, 03/17 [125,18,148,75].
3. Grey conduits loop from the side glands to the top of the box, 03/17 [75,72,100,125]; one goes on down behind the yellow sleeve, 03/08 [250,150,275,228].
4. Conduit from the floor hub up the rear right leg (5.3).
5. Gunner's lamp: loose thin yellow wire, 03/06 [0,65,30,85], [112,78,179,95].
6. Black smoke cable: along the left beam, round the mantlet opening and out through ports in the front side walls at x +0.888 and -0.848, v +0.722. 03/06 [280,0,400,122], 01/18 [240,25,285,90].
7. Grey sheathed trigger cable from the gun to the roof right front, 01/18 [205,70,255,145].
- P for routes 1, 4, 6 [Turret-wiring-Early].

### 8.3 Lamps
- Positions: loader x -0.600, v +0.375; gunner x +0.693, v +0.550; commander x +0.697, v +0.015. P/S [Lighting].
- In 131 now: loader lamp present, small grey-metal tube lamp with louvres on a roof strip, 01/18 [345,33,393,47]. **Gunner lamp missing**: empty bracket and wire, 03/06 [112,72,179,95]. Commander lamp not visible.

---

## 9. SUGGESTED BUILD ORDER
1. Shell, roof, beams, ring, race guard, nine clamps. 2. Floor, legs, bridge, elevation box. 3. Gun group (own empty at the trunnion). 4. Seats. 5. Gearboxes, handwheels, pedals. 6. Boxes and strips. 7. Cables. 8. Labels and plates 1, 2, 3, 5, 8, 9, 14.

Plates are 25 to 30 mm rectangles (E), thin red frame; 3 and 14 are black on light, 1, 2, 5 and 8 light on dark.

---

## 10. WHAT NO PHOTO OR SOURCE SHOWS (invent plainly, and say so)
1. The true F of the turret axis in the common frame (0.2).
2. Breech ring width; exact breech rear position (error 5 to 10 cm); underside of the breech and cradle.
3. Size of the commander's shield; no published figure.
4. Length and mounting of the counterbalance cylinder; its lower and rear end.
5. The TZF 9b body between eyepieces and mantlet in 131. Photo 03/26 is a TZF 9c from another tank: do not copy it.
6. MG 34 in its mount, its case bag and ammunition bag in 131.
7. Cupola azimuth ring and pointer in 131 (text only). Underside of the cupola hatch.
8. Height of the gunner's traverse wheel (z 2.14 +/-0.07), and the traverse clock face in 131.
9. Assembled circuit board and intercom boxes in 131: positions published, look only from text and other tanks.
10. Right vision port and "Gepäckschrank" as fitted in 131; right front wall behind the counterbalance.
11. What the mesh guard at rear left is for, and its exact height.
12. Text of the "Achtung!" plate, the cast letters on the traverse gearbox, the fan data plate.
13. Commander's traverse wheel diameter; stand-off of wall strips; bolt head sizes; sheet thicknesses of the boxes.
14. True paint values: all colours come from uncalibrated scans and flash photos.
15. The lower wall and ring area hidden behind the commander's gearbox and behind the elevation box.
