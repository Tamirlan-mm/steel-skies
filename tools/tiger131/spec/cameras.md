# Tiger 131: solved cameras and hull skeleton

Units metres. x = vehicle LEFT positive, F = forward, z = up. T1 = tiger1.info (URLs at the end). "Frame" = the frame of `cameras.json`.
Files: `cameras.json` (9 photos), `proj.py` (project / ray / hit / hit_plane / turret), `check/*.jpg` (overlays, all nine viewed by me).

## 0. READ FIRST

### 0.1 One rule that puts everything together
The published drawing (T1) and the photos agree. Use the drawing and convert it with one shift:

**F = 0.282 + f_published (f measured from the turret axis), z = z_published + 0.022.** No scale, no rotation.

How well it holds. Column A was not told these hull lengths; its lengthwise scale came from the 380 mm bolt spacing (T1) and, loosely (+-4 mm), the 0.515 wheel anchors. Column B is the final solution, which was told them.

| Point | f published | A: F minus f | B: F minus f |
|---|---|---|---|
| Sprocket axis | +2.618 | 0.267 | 0.280 |
| Driver plate foot, outer face | +2.311 | 0.274 | 0.282 |
| 1st, 2nd, 3rd, 4th outer wheel | +1.928, .898, -.132, -1.162 | 0.275, .279, .285, .287 | 0.282 (all) |
| Side plate rear top corner | -2.763 | 0.302 | 0.282 |

A fits the drawing to +-4 mm once a single scale of 0.9944 lengthwise is allowed. Forcing the published lengths (B) raised the total cost
from 230.0 to 230.7, i.e. the photos cannot tell the two apart, so I kept B and `cameras.json` is B.
**The lengthwise scale therefore comes from the drawing's hull and wheel lengths, not from the photos**; scaled by the bolts instead, the hull comes out 0.55 % (28 mm in 5 m) shorter.

Heights, frame minus published: side plate top +25 mm, driver plate top +19, driver plate foot +30, sprocket +16, gun axis +19. Mean +22, spread +-6 mm.

### 0.2 The working anchors that are wrong
The old anchors came from one telephoto view of a MOVING tank, whose hull is pitched against its wheels. That view was forced through a wrong muzzle and wheel plane.

| Anchor | Old value | Now | Evidence | Confidence |
|---|---|---|---|---|
| Turret axis | F 0.13 | **0.282** (drawing); my fit 0.298 | 7 turret edges in 6 photos all fit one circle of R 1.16 to 10 mm or better; with R 1.05 they contradict each other | high (+-0.02) |
| Turret wall radius | 1.05 | **1.160** | published; fit 1.162 (weakly tied to 1.16; free fit 1.166-1.170) | high |
| Gun axis height | 2.228 | **2.214** | 8 photos; published 2.195 + 0.022 = 2.217 | high (+-0.01) |
| Mantlet front face at the sight holes | 1.83 | **F 1.70-1.72** | sight holes, 7 photos: 1.419 ahead of the axis | high (+-0.02) |
| Muzzle face | 5.26 | **about 5.57** (5.53-5.62) | see 3.2; only moderately tied | medium |
| Turret roof, rear | 2.660 | **2.645** | published 2.625 + 0.02; silhouettes 2.622-2.678 | medium-high |
| Turret underside | 1.855 | **1.832** | published 1.810 + 0.022; wall still visible down to about there in ref/big1920 | medium-high |
| Cupola centre | x 0.52, F "0.13-" | **x 0.552, 0.425 behind the axis** (F -0.143 at yaw 0 with the axis at 0.282), base radius 0.434 | tangents in 5 photos | high |
| Outer wheel, rubber/steel edge plane | 1.725 | **1.769** | ellipse shape and spacing, 4 photos; the drawing chain in `running.md` gives lip 1.783 | medium-high |
| Wheel axle z 0.51 with ground at 0 | - | keep 0.51, but then **the ground is at z = 0.02** (0.03 at F 2.3, 0.01 at F -1.5); axle about 0.49 above it | 12 floor contacts in 01/09 and 01/10, 2 mm scatter; +-0.015 because it depends on where along the rounded link end the contact is seen (x 1.67 assumed) | medium-high |

To stand the model on z = 0: subtract 0.022. That is the drawing stance (belly clearance 0.470) and, within the error, how 131 stands today.
Today the hull sits about 0.3-0.4 deg nose down on its wheels: in the hull frame the axle line rises 6.8 mm and the floor 4.9 mm per metre forward.

Consequence for the sibling files: `hull.md`, `rear.md` and `engine.md` use F = 0.13 + f: **add 0.152 to every F there**. `running.md` F values are already right.
Heights: `hull.md` uses published + 0.035 (subtract 0.013), `engine.md` published + 0 (add 0.022), `rear.md` and `running.md` are close to published (add about 0.022).

## 1. Cameras
Pinhole with one radial term. Pixel (0,0) is the top-left CORNER of the image. For a point P: a = r.(P-pos)/Z, b = u.(P-pos)/Z, Z = -b_axis.(P-pos),
s = f(1 + k1(a^2+b^2)), px = cx + s a, py = cy - s b. `cx, cy` were added to the asked format because 01/05, 01/06 and 01/13 are crops.

| Photo | camera x, F, z | f px | k1 | centre offset | points | rms px | median | wheel ellipse rms px | turret yaw / gun elev, deg |
|---|---|---|---|---|---|---|---|---|---|
| `01_exterior_museums/04_bovington_tiger131_hall_01.jpg` | 2.131, 8.197, 1.728 | 2114 | 0.068 | +0, +0 | 28 | 2.01 | 1.02 | - | 0.02 / 6.21 |
| `01_exterior_museums/05_bovington_tiger131_hall_02.jpg` | 4.904, 6.483, 1.720 | 1647 | -0.063 | +35, -34 | 38 | 1.81 | 0.84 | .70 .63 .40 | 0.04 / 6.61 |
| `01_exterior_museums/06_bovington_tiger131_hall_04.jpg` | -2.871, 12.978, 3.899 | 5175 | -0.116 | +30, -55 | 29 | 2.43 | 1.99 | - | -0.93 / 6.32 |
| `01_exterior_museums/08_bovington_tiger131_detail_02.jpg` | 1.765, 9.290, 1.605 | 1746 | -0.112 | +0, +0 | 32 | 1.60 | 0.96 | - | 80.59 / 0.11 |
| `01_exterior_museums/09_bovington_tiger131_detail_03.jpg` | 7.725, 1.078, 1.528 | 1636 | -0.110 | -0, +0 | 77 | 0.65 | 0.52 | .85 .75 .45 .33 | 80.86 / -0.50 |
| `01_exterior_museums/10_bovington_tiger131_detail_04.jpg` | 7.739, -1.774, 1.488 | 1504 | -0.148 | +0, +0 | 77 | 0.84 | 0.61 | .79 .95 .28 .40 | 80.88 / -0.41 |
| `01_exterior_museums/13_bovington_tiger131_tracks_closeup.jpg` | 5.090, 4.402, 0.774 | 1855 | -0.033 | -14, +67 | 39 | 1.62 | 0.83 | .74 .91 .45 .57 | -0.01 / 1.21 |
| `04_interior_engine_and_drivetrain/12_engine_petrol_tank_install.jpg` | 3.315, -4.823, 1.490 | 2715 | -0.011 | +0, -0 | 43 | 6.80 | 5.50 | - | - |
| `ref/big1920.jpg` | -24.822, 54.014, 4.371 | 16957 | 0.010 | -3, -1 | 49 | 2.36 | 0.79 | 1.53 1.13 .80 .87 | -0.85 / -0.23 |

- yaw positive = gun towards vehicle LEFT. Solved together with the cameras; turret model: axis F 0.298, trunnion 1.180 ahead (published), gun axis z 2.214. Yaw +-0.2 deg, elevation +-0.3 deg.
  01/13: elevation weak (only the sight holes are seen). 04/12: turret not solved.
- 01/09 and 01/10 are the best measuring photos: under 1 px, 3 to 5 mm on the left side of the hull.
- **01/06 is a heavy crop**: f 5175 px, position known only to about 0.3 m along the view. Fine for overlays, poor for depth.
- **ref/big1920.jpg** (`../ref/big1920.jpg`, not in the pack): the camera is tied to the HULL. The wheels are pitched -0.80 deg against it: wheel axle z = 0.503 - 0.0140 (F - 0.665),
  wheel F shifted by -0.008. Do not use it for ground height.
- **04/12** was taken with the engine out, so the suspension is unloaded; its wheels miss the frame positions by about 40 px (unloaded springs, or lens distortion in that corner; not resolved): do not measure wheels in it. Solved by itself from 10 left-side points plus 29 bolts, nuts and holes on the
  rear plate placed with `rear.md` and the 0.1 rule: 4.4 px on the side, 7.6 px on the rear plate, in a 3324 px image (about 7 and 12 mm). This also confirms the published rear plate position to about 15 mm.
- Beyond the outermost tie points (turret and barrel near the picture edges) the single radial term is extrapolated: with the muzzle 5.32 ahead of the axis, 01/04, 01/05 and 01/08 miss it by about 75, 30 and 20 px.

What tied the solution: hull width 3.140, driver plate foot, side plate rear corner, sprocket axis, wheel spacing 0.515, width over side guards 3.705 (all T1), and the side plate top edge taken as level.
The 380 mm bolt spacing was left almost free and came out as 382-386 mm (+0.6 %).

## 2. Hull (frame values)

| Item | Value | Source | Conf. |
|---|---|---|---|
| Side plates, outer face | x +-1.570 | T1 3.140; an earlier solution without the width as input gave 1.571 / -1.566 | high |
| Side plate top edge = roof top | z 1.825, straight and level | M: 01/09, 01/10, 01/13, 04/12, rms 4 mm; T1 1.800 | high |
| Driver plate, top outer corners | F 2.527, z 1.846 (at x +-1.57) | M 01/09, 10, 13, 05, 08, 06, big | high |
| Driver plate, straight top edge | z 1.874; runs level to x about +-1.19, then falls 28 mm to the corners | M; T1 1.855 | high |
| Driver plate foot (meets glacis) | F 2.593, z 1.455 | z M; F T1 | high |
| Driver plate slope | 9-10 deg, top leaning back | M; T1 9 | high |
| Glacis front edge (nose tip) | F 3.376, z 1.309 | T1; falls on the edge in 01/06, 01/04, 01/08 overlays | high |
| Lower front corner / belly start | F 3.088, z 0.690 / F about 2.70, z 0.492 | T1 | high / medium |
| Side plate rear top corner | F -2.481, z 1.827 | z M 01/09, 10, 04/12; F T1 | high |
| Side plate rear edge | leans 8.5-9 deg: F -2.45 at z 1.60, -2.42 at 1.36, -2.364 at 1.123 | M 4 photos | high |
| Rear plate top outer edge | F -2.481, z 1.840-1.847 (15-22 above the side plate) | T1; line fits 04/12 | high |
| Rear plate knee / lower plate end | F -2.291, z 0.644 / F about -2.11, z 0.492 | T1 | high / medium |
| Lower hull outer face | x +-0.960 | T1 1.920 | high |
| Belly underside | z 0.492 (about 0.47 above the present ground) | T1 | high |
| **Superstructure step in the roof** | **none**: the roof is one level from the driver plate to the engine deck | M side top edge; T1 | high |

**Sponson bottom (the lower edge of the 80 mm side plate, and the sponson floor behind it) is NOT level.** Read along x 1.57 in 01/13, 17 points; the T1 side elevation gives the same curve to +-9 mm:

| F | 2.53 | 2.05 | 1.62 | 1.12 | 0.55 | 0.32 (kink) | -0.10 | -0.88 | -1.81 | -2.36 |
|---|---|---|---|---|---|---|---|---|---|---|
| z | 1.336 | 1.327 | 1.302 | 1.266 | 1.232 | 1.211 | 1.197 | 1.159 | 1.136 | 1.123 |

Level at 1.334 back to F 2.13, then a straight slope to the kink (F 0.324, z 1.211), then a gentler straight slope to the rear (-2.364, 1.121). High.
The weld line where the sponson floor meets the lower hull side (x 0.96) has the same height at the same F, within 5 mm: the floor is level across the tank. High.

### 2.1 Side guards and fenders
| Item | Left | Right | Source | Conf. |
|---|---|---|---|---|
| Bolted strip, 16 hex bolts, x | 1.601-1.607 (bolt heads) | -1.605 to -1.608 (tied to the left by symmetry) | M | high |
| Strip front end | F 2.581, z 1.582 | 2.584, 1.571 | M | high |
| Bolt line front to rear | z 1.561 (F 2.532) to 1.301 (F -2.354) | 1.542 to 1.312 | M | high |
| Bolt F | 2.532, 2.148, 1.763, 1.385 / 1.286, .908, .522, .141 / .042, -.337, -.722, -1.104 / -1.204, -1.584, -1.970, -2.354 | same +-3 mm | M; T1: 4 segments, 4 bolts each, 380 apart, 100 across a joint | high |
| Guard outer edge, front corner | x 1.8525, F 2.586, z **1.394** | F 2.583, z **1.342** | x T1 (3.705), rest M | high |
| Guard outer edge, rear corner | F -2.393, z 1.104 | F -2.37, z 1.087 | M | high |
| Front fender, outer front tip | 1.769, 3.359, 1.284 | -1.779, 3.361, 1.274 | M 6 photos | high |
| Hinge line of the folding outer part, front end | 1.566, 3.347, 1.273 | -1.578, 3.350, 1.271 | M | high |
| Front fender, inner front corner | 0.970, 3.366, 1.294 | - | M | medium-high |
| Rear flap, outer lower tip | 1.780, -2.731, 0.824 | -1.778, -2.731, 0.836 | M 01/09, 10, 13, 04/12 | high |
| Rear flap, inner lower corner | 1.00 +-0.02, -2.73, 0.825 | - | M 04/12 only | medium |

The left guard's front corner reads about 50 mm higher than the right one. The left value comes from 5 photos; **everything on the right side aft of the driver plate comes from ref/big1920 alone**
(there the right bolt line itself is tilted by 19 mm at the front to -11 mm at the rear against the left one, so part of the difference is the camera). Real bend likely, 35-50 mm. Right-side values: medium.
**Overall width over the guards 3.705 (T1), over the tracks 3.50-3.55.**

### 2.2 Small fixed points, useful to place parts
| Item | x, F, z | Conf. |
|---|---|---|
| Tow plate, left: front face bottom / top | 0.894, 3.412, 0.896 / 0.895, 3.388, 1.293 | high |
| Tow plate, right: front face bottom | -0.893, 3.411, 0.895 | high |
| Shackle bolt ends, left outer / inner | 1.049, 3.369, 0.966 / 0.812, 3.365, 0.965 | high |
| Shackle bolt ends, right outer / inner | -1.055, 3.389, 0.963 / -0.809, 3.355, 0.963 | high |
| Front step (left of centre), lower corners | 0.519, 3.309, 0.566 and 0.718, 3.311, 0.559 | high |
| Glacis rod handle feet | 0.545, 3.107, 1.413 and 0.751, 3.106, 1.408 | high |
| Driver visor, lower block, lower corners | 0.315, 2.651, 1.502 and 0.686, 2.655, 1.501 | high |
| Fender clips at the driver plate, left / right x | 0.991, 1.202, 1.411, 1.529 / -0.998, -1.204, -1.426, -1.545, all F about 2.71, z 1.437 | high |
| Cross centre, left / right | 1.570, 0.435, 1.668 / x -1.57, 0.305, 1.657 (F +-0.03) | high / medium |

## 3. Turret and gun
### 3.1 Positions (frame values at yaw 0, gun level)
v = distance ahead of the turret axis. To get F add 0.282.

| Item | x, v, z | Source | Conf. |
|---|---|---|---|
| Trunnion | v 1.180, z 2.214 | v T1; z M | high |
| Trunnion cap end, left / right | 0.994, 1.182, 2.210 / -0.891, 1.183, 2.216 | M; still 5-9 px off in 01/09, so +-0.03 | medium |
| Sight (TZF) holes, 2, at the mantlet face | 0.440 and 0.522, v 1.419, z 2.283 | M 7 photos; T1 centre 0.480, 70 above the gun axis | high |
| Coaxial MG hole | -0.451, 1.459, 2.287 | M 3 photos; T1 -0.455 | medium-high |
| Side vision/pistol slit, left / right | 1.089, 0.592, 2.298 / -1.080, 0.458, 2.299 | M | medium-high |
| Cupola | centre 0.552, -0.425; base radius 0.434; upper drum radius about 0.41; top z 2.90-2.93 | M; T1 dia 0.870, 0.265 high, x 0.540 | high / medium for the top |

### 3.2 Muzzle: not settled to better than about 5 cm
Distance from the turret axis to the muzzle face, each photo by itself: 01/10 5.33, 01/09 5.29 (+-0.06), 01/06 5.32, big 5.32; near the picture edge, where the lens term is extrapolated, 01/05 5.40, 01/08 5.42, 01/04 5.46.
In solution A (shorter hull) the first four give 5.25-5.28. The published overall length 8.45, taken from the rearmost edge of the exhaust shields in `rear.md`, gives 5.25.
Suggested: **5.28, i.e. F 5.56-5.57**. The barrel is 5.316 long overall (published), so the breech would then end about 0.04 behind the turret axis; `turret_in.md` measured -0.15 +-0.05. Medium-low; needs a published gun drawing.

## 4. Running gear (frame values, left side)

| Item | F, z | Radius and plane | Source | Conf. |
|---|---|---|---|---|
| Outer road wheels (stations 1, 3, 5, 7) | 2.2096, 1.1796, 0.1496, -0.8804; z 0.521, 0.514, 0.506, 0.499 | steel disc edge r 0.339 at x 1.769; rubber r 0.39-0.40 | r, x, z M in 4 photos; F is the anchor (T1 spacing), solution A read them within 6 mm of it | high |
| Next row in (stations 2, 4) | 1.695, 0.665 | same disc, x 1.60-1.65 | M, partly hidden | medium |
| Hub flange bolts, outer wheel | 6 bolts | circle r 0.110 at x 1.705 | M 01/09 + 01/10, 1.5 mm | high |
| Sprocket axis | **2.900, 0.814** | ring of bolts, one per tooth (20): r 0.351 at x 1.553; tooth tips r 0.43; 5 hub bolts: r 0.115 at x 1.520 | M 41 + 19 readings, 4 photos, rms 3 mm; F T1 (free reading 2.894) | high |
| Idler wheel axis | **-2.031, 0.587** | cap: 6 bolts on r 0.141 at x 1.503, cap edge r 0.164 | M 01/09 + 01/10, 1.9 mm | high |
| Idler rim, outer edge | - | r about 0.31-0.32 | M, short arcs, poor | low |
| Idler crank pivot in the hull | -2.055, 0.692 | - | T1 | medium |
| Track front end / rear end (grouser tips) | F 3.36 at z 0.79 / F -2.46 at z 0.56 | - | M 01/09 | medium-high |
| Ground contact | flat run from F about 2.30 (z 0.031) to F about -1.5 (z 0.012) | contact taken at x 1.67; the same pixels read 0.025 higher at x 1.76 | M 01/09 + 01/10 | medium-high |

**Track, side to side.** Outer edge x 1.75 +-0.025 (01/08 1.745, 01/04 1.772, big 1.732 left and 1.772 right), inner edge 1.06 +-0.04 (1.065, 1.058, 1.016 left; 1.086 right).
The published 725 mm link gives 1.0485 to 1.7735; use that. Outer pin ends at x 1.737. The 2.622 "track centres" is for the narrow transport track; the 725 mm combat track centre is x 1.411. High.

**Top run** (38 pin ends followed in 01/09, 01/10 and partly 01/13; +-4 mm):

| Station | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| F | 2.210 | 1.695 | 1.180 | 0.665 | 0.150 | -0.365 | -0.880 | -1.395 |
| Pin centre z | 1.036 | 0.950 | 0.940 | 0.935 | 0.926 | 0.927 | 0.926 | 0.922 |
| Running face (pin - 0.022) | 1.014 | 0.928 | 0.918 | 0.913 | 0.904 | 0.905 | 0.904 | 0.900 |

The track lies on the tyres from station 8 to about station 3, hardly sagging between them, then climbs to the sprocket: pin z 0.971 at F 1.863, 1.020 at 2.124, 1.083 at 2.386, 1.161 at 2.660.
At the rear: 0.926 at -1.577, 0.942 at -1.844, 0.958 at -2.112, 0.910 at -2.237. Pin offsets 0.022 / 0.078 to the two faces are from `running.md`.
Measured pin pitch 0.1333 (0.1326 without the lengthwise correction) against 0.130 nominal: a worn, stretched track, or up to 1 % scale error. Medium.

## 5. How the numbers were checked
- 9 photos, 127 tie points (table below), 19 wheel ellipses, 39 readings along the side plate top edge, 7 turret silhouettes, all in one robust least squares.
- Against the final solution, an early variant without the hull width as input (not column A of 0.1) shifts the points by at most 8 mm in x, 35 mm in F, 24 mm in z (rms 3 / 14 / 14 mm); the later variants by at most 9 / 31 / 6 mm (rms 2 / 10 / 4 mm).
  Most of the F shift is the 0.55 % lengthwise scale of 0.1. Honest error of a well-seen left-side point: x 5, F 10, z 6 mm.
- Overlays in `check/`: yellow circle = where I clicked, red cross = where the 3D point projects. Lines: cyan hull above the sponsons and driver/rear plates, green lower hull, orange side guard,
  pink wheel steel edge and rubber, red sprocket / idler, white floor line, yellow turret wall (R 1.162) and cupola, orange-red gun axis. Hidden far-side lines are drawn too.
  Viewed: hull edges, wheels, guards, turret wall and cupola lie on the photo within 1-3 px in 01/09, 10, 13, 05, 08 and big; 3-5 px in 01/04 and 01/06; 5-15 px in 04/12.
- `proj.py` round trip (project, then back onto a plane) returns the point to 0.2 mm or better.

## 6. Colours
Not surveyed here; see the sibling files. Raw medians only (light and white balance of the photo included, do not use as paint values):
01/09 wheel disc #7C7261, tyre #373B47, track #5C5A5E, side guard #907E61; 01/13 wheel disc #C0AD82, tyre #646564.

## 7. Sources
T1 pages under https://tiger1.info/EN/ : Hull-dimensions, Suspension-main-axes, Final-reduction-gearbox, Turret-dimensions, Roof-height, Turret-asymmetry, Side-skirts, Rear-mudguards, Track-tension, Double-wheel (page names + ".html").
No 3D model was downloaded. Everything else is measured from the photos in the pack and ref/big1920.jpg, all of Tiger 131.

## 8. Tie points
Frame position, then photo px and reprojection error in px. b = side guard strip bolts, c = tow/track cable clamps on the side, cl/cr = fender clips, pin = outer track pins of the top run (pin0 and pin1 are the two painted yellow),
FL/FR driver plate top corners, PFL/PFR its foot, SG0 strip front end, GF/GR guard corners, RT rear top corner, FFL/FFR fender tips, SEL/SER fender hinge line, NIL inner fender corner, RFL/RFR rear flap tips, LB/RB shackle bolt ends,
TPL/TPR/TTL tow plates, VB visor block, ST step, HA glacis handle, SPC sprocket hub nut, IDL idler cap centre. A trailing R = right side.

| Point | x | F | z | photo px (error) |
|---|---|---|---|---|
| b1 | 1.603 | 2.532 | 1.561 | 01/09 389,622 (0.7); 01/10 488,580 (0.6); 01/13 620,283 (0.2) |
| b2 | 1.607 | 2.148 | 1.541 | 01/09 492,631 (0.6); 01/10 556,584 (0.5); 01/13 774,312 (0.3); 01/05 1327,874 (0.7) |
| b3 | 1.605 | 1.763 | 1.524 | 01/09 598,638 (0.1); 01/10 627,588 (0.6); 01/13 911,336 (0.5); 01/05 1396,878 (0.5) |
| b4 | 1.606 | 1.385 | 1.502 | 01/09 700,646 (0.4); 01/10 700,592 (0.1); 01/13 1032,362 (0.5); 01/05 1459,882 (0.6) |
| b5 | 1.605 | 1.286 | 1.500 | 01/09 727,647 (0.6); 01/10 720,594 (0.7); 01/13 1062,365 (0.5); 01/05 1474,883 (0.5) |
| b6 | 1.603 | 0.908 | 1.484 | 01/09 829,654 (0.3); 01/10 797,597 (0.3); 01/13 1167,385 (0.5); 01/05 1530,884 (0.6) |
| b7 | 1.601 | 0.522 | 1.467 | 01/09 932,660 (1.0); 01/10 878,601 (0.3); 01/13 1266,403 (0.4); 01/05 1581,887 (0.3) |
| b8 | 1.601 | 0.141 | 1.451 | 01/09 1032,667 (0.7); 01/10 962,606 (0.1); 01/13 1354,419 (0.4); 01/05 1629,889 (0.3) |
| b9 | 1.602 | 0.042 | 1.445 | 01/09 1058,670 (0.4); 01/10 984,607 (0.0); 01/13 1376,423 (0.4); 01/05 1641,890 (0.4) |
| b10 | 1.603 | -0.337 | 1.422 | 01/09 1156,678 (0.5); 01/10 1071,613 (0.2); 01/13 1456,440 (0.4); 01/05 1684,893 (0.2) |
| b11 | 1.602 | -0.722 | 1.401 | 01/09 1253,685 (0.6); 01/10 1162,620 (0.3); 01/13 1529,455 (0.6); 01/05 1724,895 (0.5) |
| b12 | 1.602 | -1.104 | 1.380 | 01/09 1348,693 (0.3); 01/10 1256,626 (0.6); 01/13 1596,468 (0.1); 01/05 1761,897 (0.9); 04/12 90,1091 (0.8) |
| b13 | 1.601 | -1.204 | 1.373 | 01/09 1372,695 (0.3); 01/10 1280,628 (0.5); 01/13 1613,472 (0.3); 01/05 1770,898 (0.8); 04/12 127,1098 (1.1) |
| b14 | 1.603 | -1.584 | 1.349 | 01/09 1464,703 (0.1); 01/10 1376,635 (0.5); 01/13 1674,484 (0.4); 04/12 277,1119 (4.0) |
| b15 | 1.605 | -1.970 | 1.324 | 01/09 1555,712 (0.9); 01/10 1475,644 (1.2); 01/13 1732,496 (0.7); 04/12 455,1145 (5.0) |
| b16 | 1.607 | -2.354 | 1.301 | 01/09 1643,718 (0.2); 01/10 1576,651 (1.6); 01/13 1784,508 (0.7); 04/12 663,1174 (4.0) |
| crossL | 1.570 | 0.435 | 1.668 | 01/09 955,608 (0.4); 01/10 900,555 (0.2); 01/13 1278,336 (0.7); 01/05 1584,835 (0.6) |
| c1 | 1.591 | 1.880 | 1.736 | 01/09 569,580 (1.0); 01/10 606,542 (0.7); 01/13 866,240 (2.8); 01/05 1371,820 (4.8) |
| c2 | 1.580 | 0.964 | 1.736 | 01/09 815,586 (0.5); 01/10 788,540 (0.8); 01/13 1145,287 (2.1); 01/05 1516,818 (1.2) |
| c3 | 1.588 | 0.053 | 1.739 | 01/09 1056,592 (0.1); 01/10 983,538 (0.2); 01/13 1369,323 (1.3); 01/05 1635,820 (2.1) |
| c4 | 1.591 | -0.865 | 1.729 | 01/09 1290,601 (0.7); 01/10 1198,540 (0.5); 01/13 1549,357 (1.3); 01/05 1735,822 (1.6) |
| c5 | 1.591 | -0.627 | 1.659 | 01/09 1230,618 (0.6); 01/10 1140,557 (0.5); 01/13 1507,371 (1.0); 01/05 1710,839 (2.1) |
| c6 | 1.583 | 0.222 | 1.666 | 01/09 1011,609 (1.4); 01/10 946,556 (1.4); 01/13 1331,342 (1.4); 01/05 1615,839 (3.5) |
| c7 | 1.578 | 0.651 | 1.632 | 01/09 898,616 (0.4); 01/10 853,564 (0.3); 01/13 1229,341 (2.2); 01/05 1557,844 (1.6) |
| c8 | 1.578 | -1.791 | 1.744 | 01/09 1512,606 (1.7); 01/10 1430,536 (0.6); 01/13 1697,376 (2.4); 04/12 381,779 (2.6) |
| c9 | 1.585 | -1.485 | 1.654 | 01/09 1440,624 (0.4); 01/10 1351,558 (0.8); 01/13 1652,393 (3.0); 01/05 1793,842 (4.9); 04/12 247,871 (4.8) |
| c10 | 1.578 | -1.754 | 1.600 | 01/09 1503,640 (0.3); 01/10 1420,573 (1.4); 01/13 1692,413 (4.5); 04/12 366,908 (2.4) |
| c11 | 1.557 | -2.324 | 1.638 | 01/09 1633,635 (1.3); 01/10 1566,564 (1.9); 04/12 680,843 (10.6) |
| t1 | 1.567 | 0.870 | 1.838 | 01/09 841,560 (0.2); 01/10 808,516 (1.1); 01/13 1167,257 (0.8); 01/05 1525,792 (1.4) |
| t2 | 1.566 | 0.062 | 1.837 | 01/09 1053,567 (0.6); 01/10 983,515 (0.6); 01/13 1361,292 (0.2); 01/05 1629,794 (0.2) |
| FL | 1.571 | 2.525 | 1.847 | 01/09 395,546 (0.5); 01/10 493,521 (0.7); 01/13 616,154 (0.8); 01/05 1242,778 (0.2); 01/08 1042,508 (0.7); 01/04 1488,727 (0.8); 01/06 1698,801 (3.8); big 1592,627 (0.9) |
| FR | -1.569 | 2.529 | 1.844 | 01/05 706,785 (0.8); 01/08 269,518 (0.3); 01/04 449,745 (0.7); 01/06 281,771 (1.3); big 752,644 (1.7) |
| SG0 | 1.596 | 2.581 | 1.582 | 01/09 376,617 (0.2); 01/10 480,576 (0.7); 01/13 598,271 (0.5); 01/08 1046,578 (2.6) |
| GF | 1.857 | 2.586 | 1.394 | 01/09 354,670 (1.0); 01/10 446,613 (1.9); 01/13 657,344 (0.9); 01/05 1307,931 (2.7); 01/08 1119,624 (2.8) |
| GR | 1.852 | -2.393 | 1.104 | 01/09 1683,772 (0.6); 01/10 1591,705 (0.4); 01/13 1855,556 (2.2); 04/12 478,1398 (1.9) |
| RT | 1.569 | -2.481 | 1.827 | 01/09 1668,589 (1.1); 01/10 1610,513 (1.5); 01/13 1789,372 (1.2); 04/12 759,668 (8.6) |
| FFL | 1.769 | 3.359 | 1.284 | 01/09 146,694 (0.2); 01/10 331,638 (2.0); 01/13 246,370 (2.5); 01/05 1097,981 (1.5); 01/08 1094,666 (1.1); 01/04 1546,974 (1.7); 01/06 1910,1146 (3.3); big 1755,805 (1.4) |
| FFR | -1.779 | 3.361 | 1.274 | 01/05 511,914 (0.9); 01/08 114,672 (3.2); 01/04 210,950 (1.6); 01/06 211,1143 (4.3); big 796,830 (2.4) |
| RFL | 1.780 | -2.731 | 0.824 | 01/09 1748,842 (0.9); 01/10 1679,778 (1.9); 01/13 1879,632 (2.9); 04/12 774,1724 (6.6) |
| LBO | 1.049 | 3.369 | 0.966 | 01/13 132,569 (3.6); 01/05 921,1069 (0.8); 01/08 883,758 (0.3); 01/04 1225,1106 (1.1); 01/06 1576,1298 (0.4); big 1564,900 (2.9) |
| RBO | -1.055 | 3.389 | 0.963 | 01/08 298,757 (1.3); 01/04 431,1080 (5.7); 01/06 571,1301 (4.2); big 1005,914 (5.6) |
| LBI | 0.812 | 3.365 | 0.965 | 01/08 815,758 (0.6); 01/04 1124,1102 (0.9); 01/06 1471,1298 (3.1); big 1495,903 (7.2) |
| RBI | -0.809 | 3.355 | 0.963 | 01/08 366,754 (2.0); 01/04 527,1080 (5.1); 01/06 692,1301 (1.1); big 1064,914 (1.5) |
| VBL | 0.315 | 2.651 | 1.502 | 01/05 951,874 (1.7); 01/08 716,599 (0.3); 01/04 1016,859 (0.5); 01/06 1160,963 (2.6) |
| VBR | 0.686 | 2.655 | 1.501 | 01/05 1018,878 (2.1); 01/08 810,599 (0.5); 01/04 1148,860 (2.0); 01/06 1325,966 (2.5) |
| STL | 0.519 | 3.309 | 0.566 | 01/05 830,1173 (0.3); 01/08 737,870 (1.5); 01/04 1014,1259 (1.6); 01/06 1310,1477 (2.8); big 1414,1024 (2.2) |
| STR | 0.718 | 3.311 | 0.559 | 01/05 867,1186 (0.4); 01/08 792,872 (0.2); 01/04 1095,1269 (0.6); 01/06 1400,1480 (2.3); big 1468,1024 (1.4) |
| HAL | 0.545 | 3.107 | 1.413 | 01/05 888,907 (1.2); 01/08 752,626 (0.3); 01/04 1047,903 (0.6); 01/06 1325,1054 (0.6); big 1397,768 (0.4) |
| HAR | 0.751 | 3.106 | 1.408 | 01/05 928,913 (1.1); 01/08 809,626 (1.3); 01/04 1126,907 (1.3); 01/06 1419,1058 (0.6); big 1451,768 (1.2) |
| SEL | 1.566 | 3.347 | 1.273 | 01/05 1047,979 (0.7); 01/08 1033,668 (1.0); 01/04 1452,979 (1.6); 01/06 1818,1152 (0.6); big 1701,807 (1.3) |
| SER | -1.578 | 3.350 | 1.271 | 01/08 166,668 (1.5); 01/06 312,1148 (2.0); big 843,824 (10.0) |
| NIL | 0.970 | 3.366 | 1.294 | 01/13 124,410 (2.0); 01/05 911,957 (4.2); 01/08 858,661 (2.3); 01/04 1188,963 (0.9); 01/06 1556,1145 (1.3); big 1545,806 (0.8) |
| TPL | 0.894 | 3.412 | 0.896 | 01/08 836,780 (0.9); 01/04 1155,1136 (0.8); big 1531,925 (0.9) |
| TPR | -0.893 | 3.411 | 0.895 | 01/08 334,779 (5.1); 01/04 485,1108 (3.6); 01/06 655,1337 (4.4) |
| TTL | 0.895 | 3.388 | 1.293 | 01/08 836,662 (1.2); 01/04 1155,965 (2.1); 01/06 1526,1145 (2.5); big 1527,808 (2.0) |
| SG0R | -1.590 | 2.584 | 1.571 | big 754,726 (0.7) |
| GFR | -1.853 | 2.583 | 1.342 | big 681,796 (0.5) |
| GRR | -1.852 | -2.368 | 1.087 | big 120,798 (1.0) |
| RFR | -1.778 | -2.731 | 0.836 | big 100,861 (0.2) |
| RTR | -1.568 | -2.481 | 1.830 | big 181,587 (1.2) |
| crossR | -1.517 | 0.305 | 1.657 | big 502,670 (0.0) |
| b1R | -1.607 | 2.530 | 1.542 | big 742,734 (0.7) |
| b2R | -1.608 | 2.148 | 1.527 | big 695,733 (0.6) |
| b3R | -1.606 | 1.763 | 1.510 | big 649,733 (0.6) |
| b4R | -1.605 | 1.385 | 1.496 | big 604,732 (0.3) |
| b5R | -1.608 | 1.285 | 1.490 | big 592,732 (0.5) |
| b6R | -1.607 | 0.906 | 1.472 | big 547,732 (0.6) |
| b7R | -1.607 | 0.520 | 1.458 | big 502,731 (0.6) |
| b8R | -1.605 | 0.139 | 1.442 | big 458,730 (0.5) |
| b9R | -1.606 | 0.041 | 1.437 | big 447,730 (0.5) |
| b10R | -1.607 | -0.339 | 1.417 | big 404,731 (0.3) |
| b11R | -1.606 | -0.723 | 1.398 | big 361,731 (0.3) |
| b12R | -1.605 | -1.105 | 1.381 | big 319,730 (0.2) |
| b13R | -1.605 | -1.205 | 1.375 | big 308,731 (0.2) |
| b14R | -1.607 | -1.586 | 1.350 | big 266,733 (0.2) |
| b15R | -1.608 | -1.972 | 1.331 | big 224,733 (0.4) |
| b16R | -1.608 | -2.355 | 1.312 | big 184,733 (0.6) |
| SPC | 1.522 | 2.898 | 0.816 | 01/09 292,821 (0.8); 01/10 438,729 (1.5); 01/13 439,637 (0.9); 01/05 1148,1125 (1.8) |
| IDL | 1.502 | -2.032 | 0.586 | 01/09 1552,892 (0.0); 01/10 1486,826 (0.0) |
| pin0 | 1.740 | 0.945 | 0.937 | 01/09 816,804 (0.5); 01/10 776,722 (0.6) |
| pin1 | 1.745 | 0.810 | 0.936 | 01/09 854,805 (0.0); 01/10 804,724 (0.0) |
| pin2 | 1.741 | 0.676 | 0.935 | 01/09 890,806 (0.4); 01/10 833,724 (0.5) |
| pin3 | 1.739 | 0.543 | 0.934 | 01/09 926,807 (0.6); 01/10 862,725 (0.8) |
| pin4 | 1.731 | 0.409 | 0.929 | 01/09 962,808 (0.1); 01/10 892,728 (0.1) |
| pin5 | 1.725 | 0.276 | 0.925 | 01/09 998,809 (0.3); 01/10 922,730 (0.4) |
| pin6 | 1.724 | 0.143 | 0.926 | 01/09 1033,809 (0.5); 01/10 952,731 (0.6) |
| pin7 | 1.734 | 0.013 | 0.926 | 01/09 1068,810 (0.3); 01/10 981,732 (0.3) |
| pin8 | 1.730 | -0.120 | 0.924 | 01/09 1103,811 (0.0); 01/10 1012,733 (0.0) |
| pin9 | 1.732 | -0.253 | 0.926 | 01/09 1138,812 (0.5); 01/10 1043,733 (0.6) |
| pin10 | 1.730 | -0.384 | 0.927 | 01/09 1172,812 (1.1); 01/10 1074,733 (1.2) |
| pin11 | 1.740 | -0.516 | 0.929 | 01/09 1207,812 (0.9); 01/10 1105,734 (1.0) |
| pin12 | 1.739 | -0.652 | 0.927 | 01/09 1242,812 (0.5); 01/10 1138,736 (0.6) |
| pin13 | 1.743 | -0.779 | 0.927 | 01/09 1275,813 (0.6); 01/10 1169,737 (0.7) |
| pin14 | 1.743 | -0.913 | 0.925 | 01/09 1309,813 (0.0); 01/10 1202,739 (0.0) |
| pin15 | 1.740 | -1.044 | 0.928 | 01/09 1342,813 (0.4); 01/10 1235,739 (0.4) |
| pin16 | 1.742 | -1.176 | 0.924 | 01/09 1375,814 (0.2); 01/10 1268,741 (0.3) |
| pin17 | 1.731 | -1.309 | 0.920 | 01/09 1407,815 (0.1); 01/10 1302,743 (0.2) |
| pin18 | 1.734 | -1.441 | 0.922 | 01/09 1440,815 (0.5); 01/10 1336,743 (0.6) |
| pin19 | 1.747 | -1.577 | 0.926 | 01/09 1474,815 (0.9); 01/10 1371,743 (1.0) |
| pin20 | 1.743 | -1.711 | 0.932 | 01/09 1506,814 (1.3); 01/10 1406,742 (1.4) |
| pin21 | 1.756 | -1.844 | 0.942 | 01/09 1540,812 (1.0); 01/10 1441,741 (1.0) |
| pin22 | 1.742 | -1.976 | 0.954 | 01/09 1570,806 (0.6); 01/10 1476,740 (0.6) |
| pin23 | 1.726 | -2.112 | 0.958 | 01/09 1600,806 (0.0); 01/10 1512,739 (0.0) |
| pin24 | 1.729 | -2.237 | 0.910 | 01/09 1629,818 (0.7); 01/10 1545,753 (0.7) |
| pin-1 | 1.724 | 1.078 | 0.940 | 01/09 780,803 (0.9); 01/10 750,719 (1.1) |
| pin-2 | 1.716 | 1.209 | 0.940 | 01/09 744,802 (0.8); 01/10 724,718 (1.0) |
| pin-3 | 1.734 | 1.339 | 0.941 | 01/09 708,802 (1.0); 01/10 696,717 (1.3) |
| pin-4 | 1.738 | 1.472 | 0.940 | 01/09 671,801 (0.4); 01/10 669,717 (0.5) |
| pin-5 | 1.736 | 1.606 | 0.942 | 01/09 634,800 (0.1); 01/10 643,716 (0.1) |
| pin-6 | 1.736 | 1.735 | 0.954 | 01/09 598,796 (0.5); 01/10 618,712 (0.6) |
| pin-7 | 1.750 | 1.863 | 0.971 | 01/09 562,791 (0.5); 01/10 592,708 (0.7) |
| pin-8 | 1.758 | 1.991 | 0.988 | 01/09 526,785 (0.2); 01/10 567,704 (0.3) |
| pin-9 | 1.756 | 2.124 | 1.020 | 01/09 489,775 (0.5); 01/10 542,696 (0.6) |
| pin-10 | 1.744 | 2.256 | 1.045 | 01/09 453,767 (0.6); 01/10 520,690 (0.8) |
| pin-11 | 1.742 | 2.386 | 1.083 | 01/09 417,756 (0.2); 01/10 497,681 (0.2) |
| pin-12 | 1.735 | 2.521 | 1.121 | 01/09 380,744 (0.7); 01/10 474,673 (0.9) |
| pin-13 | 1.703 | 2.660 | 1.161 | 01/09 344,732 (0.8); 01/10 454,664 (1.1) |
| PFL | 1.570 | 2.593 | 1.456 | 01/08 1042,610 (0.7); 01/04 1487,878 (1.0); 01/06 1694,983 (0.4); big 1600,744 (1.0) |
| PFR | -1.570 | 2.592 | 1.453 | 01/08 264,614 (0.5); 01/04 439,872 (1.2); 01/06 274,964 (0.9); big 760,760 (0.4) |
| cl1 | 0.991 | 2.723 | 1.438 | 01/08 887,615 (0.7); 01/04 1254,888 (1.7); 01/06 1467,1001 (0.4); big 1465,752 (1.1) |
| cl2 | 1.202 | 2.712 | 1.436 | 01/08 943,615 (0.9); 01/04 1336,888 (0.5); 01/06 1556,1003 (0.8); big 1519,752 (0.6) |
| cl3 | 1.411 | 2.725 | 1.438 | 01/08 998,615 (0.3); 01/04 1418,888 (0.7); 01/06 1647,1005 (1.4); big 1576,750 (1.3) |
| cl4 | 1.529 | 2.738 | 1.437 | 01/08 1030,615 (1.0); 01/04 1465,889 (0.3); 01/06 1698,1007 (2.7); big 1611,750 (3.2) |
| cr1 | -0.998 | 2.704 | 1.437 | 01/08 387,618 (1.0); 01/06 555,988 (1.4); big 931,763 (1.7) |
| cr2 | -1.204 | 2.709 | 1.436 | 01/08 337,618 (0.9); 01/04 523,881 (0.5); 01/06 456,988 (2.3); big 877,765 (2.7) |
| cr3 | -1.426 | 2.728 | 1.436 | 01/08 283,618 (1.6); 01/04 453,881 (0.9); 01/06 352,988 (0.2); big 816,767 (0.2) |
| cr4 | -1.545 | 2.695 | 1.433 | 01/08 257,619 (0.8); 01/04 428,880 (2.8); 01/06 288,987 (4.5); big 784,767 (4.6) |
