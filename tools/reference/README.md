# How the three.js game drives, shoots and flies

`node tools/reference/record.mjs` runs the game's own classes (nothing drawn, fixed 60 steps a second, fixed dice) and writes `old_game.json`. Two runs give the same file. The new engine's physics is checked against it.

- `tanks.<id>.drive`: standing start, coasting, braking, turning, pivoting, climbs of 5 to 35 degrees, every kind of ground.
- `tanks.<id>.gun`: quarter turn of the turret, spread (mrad) still, turning and moving, settling, recoil.
- `tanks.<id>.shells`: time and drop every 100 m.
- `armour.<gun>>tiger`, `armour.tiger><target>`: plate behind its slope, what the round beats, odds of a ricochet.
- `planes.<id>`: level speed, roll, pull-up, glide, a quarter turn flown by the mouse instructor. The game's air is scaled down: a fighter flies at 34 to 54 m/s, not at its real speed.

On climbs past a tank's limit the old model hunts around the point where the tracks let go, so those speeds are not a target.
