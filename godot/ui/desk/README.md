# The commander's table

`Page` is a sheet of paper, laid out in **mm of the real sheet**. `Desk` is the table it lies on. `front.gd` is the pattern to copy.

```gdscript
var p := Page.new(Page.A5, "de")                  # size, kind of paper (Page.PAPERS)
p.pitch = 3.3                                     # mm from letter to letter
p.typed(18, 20, "Свободный бой")                  # x, y: y is the line the letters stand on
p.typed(18, 50, "Врагов:")
p.number(45, 50, 3, 1, 5, func(n: int) -> void: foes = n)
p.typed(18, 65, "Ненужное зачеркнуть:")
p.strike(18, 75, ["Тигр", "Т-34-85"], 0, func(i: int) -> void: tank = i)
p.choice(18, 95, "Назад", "к столу", close, 130)
p.stamp(80, 170, "В БОЙ", start)                  # one on a page
p.back.connect(close)                             # Esc

var d := Desk.new("de")                           # "de" or "ru"; add_child(d) fills the screen
var s := d.put(p, Vector2(-106, 0), -1.6, 1)      # middle, mm from the middle of the view; turn; sheets below it
d.keys(s)                                         # its page has the keys
d.lean(s)                                         # bend over it; d.rest() goes back
var c := p.flat()                                 # instead of a table: an ordinary Control, any size
```

Every call gives back its piece: `write()`, `pick()`, `choose()`, `put()` change it later.
Words: `typed` `middle` `head` `printed` `note` `tape`. To be used: `choice` `strike` `pick` `scale` `number` `field` `stamp`.
The rest: `table` `photo` `seal` `sign` `draw`. On the table: `put` `lay` (photograph) `chart` (map) `set_down` (`Things`).

- Red crayon: chosen. Blue: struck out. Pencil: what the player writes. Violet: ink of an office.
- Capitals must be 15 px high on a screen of 1080: `pitch` 3.3 when the whole table is seen. `lean(s)` comes as near as `pitch` needs; the wheel and the keys go down a longer sheet.
- Every page wears in its own way: `p.paper.folds = [["h", 0.5, 0.8]]` (across or down, where, how sharp), `holes = [65.0, 145.0]` (mm down the left edge), `torn`, `stains = [["mug", x, y, mm, turn, strength]]` (`Sheet.STAINS`), `stiff` (card), `seed`.
- Words by hand (`note`, and what the player writes) are in the hand of the side: `Mark.HANDS`. Numbers by hand are the same everywhere.
- `Desk.new(side, true)` is the board of the pause: no table, the still fight round it. `d.row = [a, b]`: the arrows go on from one sheet to the next.
- `d.make_room(s)` takes the pencil off a place where a new sheet comes down, `d.give_back()` puts it back.
- A new table hears no click for `Desk.DEAF` seconds: the second of a double click was for the old one.
- `p.faults()` tells what is cut, lies over something or runs off the sheet. Put it into a test.
- Change a page only through its pieces, or call `stir()` afterwards: nothing is drawn while nothing changes.
- Sounds: `heard("pencil")` and `heard("stamp")` come from Page and Desk; nothing plays them yet.
- Pictures and checks: `tests/desk.gd` (see its head). Textures: `tools/ui/paper.py`.

## The papers of the game

- `pages_table.gd` (`TablePages`): which papers lie there and where one goes from each. `main.gd` hears its signals `went`, `go`, `home`.
- `pages_free.gd`, `pages_campaign.gd`, `pages_report.gd`, `pages_settings.gd`: the sheets. `pages_bits.gd` (`Bits`): a typed line with its key (`way`), a whole sheet as a button, the order of the arrows.
- `data/papers/<chapter>.json`: a day in the words of the two forms, and the pencil marks for the map in metres. Without it the texts of the chapter are typed as they are.
- `Menu` keeps the settings (`user://settings.cfg`) and shows their sheet over a fight or the hangar.
- `tests/papers.gd`: every line by mouse and by keys, every setting in the file, pictures. `tests/campaign.gd`: the way through a real fight. `tests/pause.gd -- sheet`: the pause.

## Whose work

| What | Author | Licence |
|---|---|---|
| TT2020 Style B, Style E | Fredrick R. Brennan | OFL 1.1 |
| Bad Script | Gaslight | OFL 1.1 |
| Marck Script | Denis Masharov, after Marck Fogel | OFL 1.1 |
| Old Standard | Alexey Kryukov | OFL 1.1 |
| Oranienbaum | Oleg Pospelov, Jovanny Lemonad | OFL 1.1 |
| Oswald | The Oswald Project Authors | OFL 1.1 |
| wood in `table_de*.webp`: "Fine Grained Wood" | Rob Tuytel, Poly Haven | CC0 1.0 |
| wood in `table_ru*.webp`: "Wood Cabinet Worn Long" | Dimitrios Savva, Rico Cilliers, Poly Haven | CC0 1.0 |
| paper, photographs (pictures of our own hangar), all else | made here | as the game |

The fonts are unchanged, their licences lie beside them.
