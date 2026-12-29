class_name Roster extends RefCounted
## Who fights whom: every tank of both sides, where it starts, who sits in it. Data only; Battle
## makes the tanks of it. More kinds of tanks and nations come in with Spec: nothing here counts them.

const FREE := Vector2(INF, INF)

class Entry:
	var id := "tiger"
	var team := 0
	var at := FREE              ## m, x and z; FREE: a place in the line of its own side
	var face := INF             ## rad, as Tank.place has it; INF: towards the others
	var men := {}               ## role -> who sits there: a number or a name, Battle does not ask. Nobody at all: a Bot has the tank
	var racks := {}             ## Stowage.laid and "gun"; empty: filled as usual
	var hint := {}              ## for the Bot, see Bot.told
	var later := false          ## he is made with the others, but comes when he is called (Battle.bring)
	var name := ""              ## how the others speak of him
	var trade := ""             ## how long the crew has been at it: a key of Crew.TRADE


var tanks: Array[Entry] = []
var mine := 0                   ## which of them the person at this machine is in
var seat := 0                   ## and where (Player.Seat)
var coming: Array[int] = [0, 0] ## how many tanks of each side are still on their way: a side is not beaten while there are any


func add(id: String, team: int, at := FREE, face := INF) -> Entry:
	var e := Entry.new()
	e.id = id
	e.team = team
	e.at = at
	e.face = face
	tanks.append(e)
	return e


## The plain fight: ours alone against so many of the others.
static func duel(id: String, many: int, racks := {}) -> Roster:
	var r := Roster.new()
	var own := r.add(id, 0)
	own.racks = racks
	own.men = {"commander": "me"}
	for i in many: r.add("t34" if id == "tiger" else "tiger", 1)
	return r
