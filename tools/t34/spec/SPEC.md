# T-34-85 No. 340 (Kubinka): where every size comes from

Units: metres in `spec.py`, millimetres in the difference columns here. Frame: x to the vehicle's left, F forward, z up; F = 0 is the middle of the hull.

## How it was measured
1. **Manual** [R]: Rukovodstvo po materialnoj chasti T-34-85, 1948 (fig. 10 overall sizes, figs 5, 9, 27, 29, 32, 195).
2. **Blueprint sheets** [B1]..[B8] of the owner's pack, scaled view by view on sizes known from the manual (reading error about 7 mm; the scan is turned by 0.36 deg and its scale differs between views by up to 3 %).
3. **Photos solved together** [P]: five photos of No. 340 (kubinka 05, 06, 09, 11, 12) and the exact side view of its sister No. 35 (kubinka 02). 263 readings, 6 cameras and 95 sizes are found at once; the drawing enters only as a soft starting value. Every [P] size therefore has its own uncertainty.
   Median error of the readings: 05 1.0 px, 06 2.0 px, 09 0.8 px, 11 1.2 px, 12 1.1 px, 02 1.1 px (photos are 1920 px wide; 1 px is 2 to 5 mm on the tank).
4. The skeleton of `spec.py` was drawn back over those photos (`out/skel/*.jpg`): hull edges, wheels, drums, exhausts, cupola, fold line and gun lie on the picture within 1 to 5 px.

**Rule:** the photos of the real tank win over the drawing whenever they differ by more than twice the photo's uncertainty. The manual wins for things that were stated in numbers and cannot have changed (calibre, wheel diameter, track pitch and width, overall width). Where neither helps, the number is marked as a guess (last table).

## Main table
| Size | Manual | Blueprint | Photo (+-) | Chosen | Blueprint off by | Who wins and why |
|---|---|---|---|---|---|---|
| Length of hull with flaps | 6.100 | 6.118 | 6.10 (front flap 3.100, rear -3.002) | 6.102 | 16 | all agree |
| Length, gun forward | 8.100 | 8.10 | 8.09 (muzzle F 5.09 +-20) | 8.077 | 0 | agree within 25 mm |
| Width over fenders | 3.000 | 3.000 | 3.000 +-16 | 3.000 | 0 | all agree |
| Middle of track to middle of track | 2.450 | 2.45 | 2.45 | 2.450 | 0 | manual |
| Height of the hull over the wheels | clearance .400, deck 1.70 | wheels .452, belly .427 | wheels .517 +-7 (340), .535 +-9 (35) | wheels .517, ground at .065 | **65** | photo. The drawing shows the tank too high on its springs. The manual's numbers also say 40 to 50 mm lower than drawn, so No. 340 sags only about 18 mm more than a new tank |
| Bottom edge of tyre to ground | - | .452 below axle | .452 (No. 35, ground visible) | .452 | 0 | agree |
| Hull roof, top face | 1.70 (over the real ground, deck cover) | 1.597 to 1.625 | 1.610 +-7 | 1.610 | 15 | photo |
| Belly | .400 over the ground | .427 | .448 +-8 (.383 over the real ground) | .440 | 13 | between drawing and photo |
| Half width of roof | - | .925 | .939 +-6 | .939 | 14 | photo; follows from the 40 deg side |
| Half width at the shelf | - | 1.300 | 1.296 +-6 | 1.300 | 0 | all agree |
| Height of the shelf | - | 1.175 | 1.185 +-7 | 1.180 | 5 | middle |
| Half width of lower hull | .920 (fig 9, ratio) | .925 | .907 +-11 | .915 | 10 | middle |
| Top edge of glacis (F) | - | 1.408 | 1.413 +-10 | 1.414 | 6 | agree |
| Nose edge (F, z) | - | 2.903, .762 | 2.852 +-15, .781 +-8 | 2.852, .780 | **51**, 18 | photo; the photo point also gives exactly 60 deg, as the caption says |
| Roof edge at the rear (F) | - | -2.245 | -2.250 +-14 | -2.250 | 5 | agree |
| Lower edge of upper rear plate | - | -2.970, .918 | -3.004 +-17, .925 +-7 | -3.003, .920 | 33, 2 | photo; angle becomes 47.5 deg |
| Wheel 1, 2, 3, 4, 5 (F) | - | 1.806, .878, -.124, -1.009, -1.903 | 1.817, .875, **-.155**, -1.028, -1.904 (+-8) | 1.816, .875, -.152, -1.026, -1.903 | 10, 3, **28**, 17, 0 | photo; both tanks show the same shift of wheel 3 |
| Wheel radius | .415 | .415 | .410 +-2 (rubber worn) | .415 | 0 | manual (new tyre) |
| Idler (F, z) | - | 2.555, .700 | 2.583 +-11, .687 +-8 | 2.578, .690 | 23, 10 | photo; it is adjustable |
| Sprocket (F, z) | - | -2.655, .655 | -2.650 +-18, .661 +-12 | -2.655, .658 | 0 | agree |
| Final drive housing, radius | - | .260 | .350 | .350 | **90** | photo 12 |
| Fuel drums: diameter, length | - | .365, .980 | .354 +-3, .985 +-10 | .354, .985 | 11, 5 | photo |
| Fuel drums: middle (x, z) | - | 1.205, 1.552 | 1.249 +-7, 1.547 +-7 | 1.249, 1.547 | **44**, 5 | photo |
| Exhaust mouth (x, z) | - | .460, 1.109 | .496 +-4, 1.169 +-7 | .496, 1.169 | **36, 60** | photo |
| Round rear hatch, diameter | - | .526 | .548 +-8 | .548 | 22 | photo |
| Driver's hatch (x from, to) | - | -.050 .. .509 | .00 .. .56 (No. 101), .03 .. .547 (340) | .003 .. .553 | **50** | photo; the drawing puts it too far to the right |
| Bow MG hood foot (x) | - | -.765 .. -.258 | -.757 .. -.247 | -.765 .. -.258 | 0 | agree |
| Turret axis (F) | - | .480 | .508 +-14 | .500 | 20 | photo, weighted |
| Turret collar, radius | - | .955 | .969 +-12 | .955 | 0 | drawing (within the error) |
| Fold (mould line) of the casting, z | - | 1.798 | 1.886 +-7 (340), 1.853 to 1.872 (35) | 1.872 | **74** | photo: this is the most visible difference between drawing and tank |
| Underside of the bustle, z | - | 1.798 | 1.777 (35) | 1.777 | 21 | photo |
| Turret roof edge, z | - | 2.470 | 2.455 (340), 2.457 (35) | 2.458 | 12 | photo |
| Cupola: middle (x, v), radius | - | .365, -.425, .393 | .371 +-6, -.412 +-13, .402 +-4 | .371, -.418, .400 | 6, 7, 7 | photo |
| Pistol port (v, z) | - | .202, 2.015 | .221, 1.975 +-9 (340); .24, 1.979 (35) | .222, 1.976 | 20, **39** | photo |
| Bore height | 2.020 over the real ground = 2.068 here | 2.040 | 2.086 +-10 (340), 2.055 (35) | 2.070 | 30 | manual and photos together |
| Bore sideways | - | .040 to the right | .027 +-14 to the right | .040 to the right | 0 | agree: the gun really sits off the middle |
| Engine bulkhead (F) | -.36, -.378 (figs 5, 32) | - | not visible | -.370 | - | manual |

## No. 340 is not the drawing: things that must follow the photos
- road wheels: stamped discs with 12 bolts, not spoked castings; idler: spoked casting, 10 thin spokes with round holes between them
- two headlamps; one drum on the left rear, two on the right; long flat tool box on the right rear fender under the drums, a small box on the left side plate
- glacis and nose plate meet in a sharp welded edge, no cast beam; front guards are bent sheet, wide to the hull side
- upper rear plate lies between the ends of the side plates; row of hex bolts, two hinges at the lower edge, two pipes near the top
- turret: cast number 25112 on the rear wall, six U-loops and one rail there; two domed ventilators side by side; only a slight thickening at the muzzle
- kubinka/13 of the pack shows another tank (early turret), it was not used

## Colour of the paint (measured against the white digits on the same wall)
| Photo | state | green, as share of light sent back (R, G, B) | as screen colour |
|---|---|---|---|
| 05, turret side | old paint, shade | .10 .11 .10 | 5a5e5b |
| 11, turret side | old paint, sun | .18 .17 .14 (dusty) | 757269 |
| 09, turret side | old paint, dull day | .06 .06 .07 | 454549 |
| 02 (No. 35), turret side | hall light | .14 .15 .12 | 696b61 |
| 12, rear | new paint (glossy, clearly greener) | no white next to it | 5d6f5d raw |

The tank was repainted between the photos: 05, 06, 09, 11 show the old, faded, almost grey coat with a name on the turret and white wheel rims; 08 and 12 show the present glossy green coat without them. Hue of the present coat, measured on six patches of photo 12 against the white clouds: R : G : B = 0.70 : 1 : 0.67 (sun and shade agree within 0.03 in red). How bright it is cannot be measured there (no white next to it); 0.09 of the light in green was taken from the digits of photo 05.
The model uses the hue of the present coat with the wear of a tank that drives (`STATE='used'` in `full/mats34.py`, base colour 465443). `'fresh'` is the glossy museum coat, `'old'` the grey one.

## Still a guess or weak
| Size | Value | Why weak |
|---|---|---|
| Plate thickness of belly, deck and shelf floor | .020 / .016 / .020 | only the main plates and roof are printed on the sheets |
| Belly corner at the rear (F) | -2.523 | only its height is seen; F follows from an assumed 45 deg |
| Belly corner at the front (F) | 2.401 | the same with 53 deg |
| Fan bulkhead (F) | -1.665 | from the deck joint only |
| Deck cover heights | 1.725 and 1.740 | drawing, lowered by 15 mm together with the roof |
| Height of the swing-arm axles | .504 | drawing only; in photo 02 the caps look 10 to 30 mm higher |
| Trunnion (v) | .960 | drawing; photos allow +-17 mm |
| Muzzle (F) | 5.075 | +-20 mm |
| Driver's hatch, MG hood across the glacis | +-15 | photos of 340 look along the plate; x comes from No. 101 |
| Tyre outer edge | 1.399 | manual figure; photos say 1.417 +-7 |
| Ventilators, periscopes, antenna, loader's hatch | drawing | checked by eye only |
| kubinka 07, 10 | not solved | the files had not arrived when this was written |
| kubinka 08 | median 9 mm, 90 % within 15 mm, worst 27 mm (right front guard) | came after the model was finished; only its camera was solved, no size was touched (`check08.py`) |
