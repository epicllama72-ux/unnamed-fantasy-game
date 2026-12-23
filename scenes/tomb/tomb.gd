class_name Tomb
extends Node3D
## Runs the place: shows only the rooms that can be seen from where the player stands, puts out
## the daylight behind them, starts the fallen again and ends the supper when the king dies.

## Boxes for telling which room a point is in, as [left, right, near, far, low, high]: metres
## right of the gate, past it, and above it.
const ROOMS := {
	"Vestibule": [[-7.2, 7.2, 0.4, 26.0, -1.0, 18.0]],
	"Descent": [[-3.0, 3.0, 26.0, 54.0, -11.0, 8.0]],
	"NarrowWay": [[-2.2, 2.2, 54.0, 70.0, -11.0, -5.0]],
	"FeastHall": [[-18.0, 18.0, 70.0, 111.6, -11.0, 9.0]],
	"Kitchen": [[-35.4, -18.0, 81.8, 98.2, -11.0, -2.0]],
	"Larder": [[-48.6, -35.4, 91.0, 98.0, -16.0, -4.0]],
	"Nest": [[-77.0, -48.6, 80.0, 109.0, -17.0, -1.0]],
	"Crypt": [[18.0, 46.2, 78.8, 101.2, -11.0, -4.0], [30.0, 34.0, 101.0, 105.8, -11.0, -5.0], [38.4, 41.6, 76.8, 79.2, -11.0, -5.0]],
	"Workshop": [[33.8, 47.2, 64.8, 77.0, -11.0, -4.0]],
	"Chapel": [[21.0, 43.0, 105.4, 126.0, -11.0, 6.0]],
	"WrensTunnel": [[27.0, 46.0, 0.4, 64.9, -11.0, 4.0]],
	"BellShaft": [[-12.6, 12.6, 111.4, 139.0, -12.0, 50.0]],
	"Court": [[-9.2, 9.2, 88.0, 114.0, 23.0, 37.0]],
	"Gifts": [[-4.0, 4.0, 62.0, 88.0, 23.0, 33.0]],
	"ThroneHall": [[-17.2, 17.2, 1.2, 62.0, 23.0, 48.0], [6.9, 15.4, 14.2, 17.8, -1.5, 24.0]],
}
const DOORS := {
	"": ["Vestibule", "ThroneHall", "WrensTunnel"],
	"Vestibule": ["", "Descent", "ThroneHall"], "Descent": ["Vestibule", "NarrowWay"], "NarrowWay": ["Descent", "FeastHall"],
	"FeastHall": ["NarrowWay", "Kitchen", "Crypt", "BellShaft"], "Kitchen": ["FeastHall", "Larder"], "Larder": ["Kitchen", "Nest"], "Nest": ["Larder"],
	"Crypt": ["FeastHall", "Workshop", "Chapel"], "Workshop": ["Crypt", "WrensTunnel"], "Chapel": ["Crypt"], "WrensTunnel": ["Workshop", ""],
	"BellShaft": ["FeastHall", "Court"], "Court": ["BellShaft", "Gifts"], "Gifts": ["Court", "ThroneHall"], "ThroneHall": ["Gifts", "", "Vestibule"],
}
## Rooms with a view of the outside.
const OPEN := ["", "Vestibule", "Descent", "ThroneHall", "Gifts", "Court", "WrensTunnel"]
## Render layer for everything underground, so the sun can pass it by.
const LAYER := 3
## From further off than this only the king's window shows.
const NEARBY := 420.0

## Everything to hide while the player is deep inside.
@export var outside: Array[Node3D] = []
@export var sun: DirectionalLight3D
@export var gate: KingsGate

var room := "?"
var _shown := {}
var _out_there := true

@onready var _feast: Feast = $FeastHall/Feast
@onready var _puzzle: CupPuzzle = $FeastHall/Cups
@onready var _king: King = $ThroneHall/King
@onready var _bell: SupperBell = $BellShaft/Bell


func _ready() -> void:
	for part: GeometryInstance3D in find_children("*", "GeometryInstance3D", true, false):
		part.layers = 1 << (LAYER - 1)
	if sun:
		sun.light_cull_mask &= ~(1 << (LAYER - 1))
		sun.shadow_caster_mask &= ~(1 << (LAYER - 1))
	_puzzle.solved.connect(_feast.rise)
	_king.rang.connect(_company)
	Game.king_died.connect(_supper_is_over)
	_begin.call_deferred()


# Everything else in the world has to be standing before we can look for the player.
func _begin() -> void:
	Game.player.died.connect(_player_fell)
	_look_around()


func which_room(at: Vector3) -> String:
	var p := global_transform.affine_inverse() * at
	for each: String in ROOMS:
		for box: Array in ROOMS[each]:
			if p.x >= box[0] and p.x <= box[1] and -p.z >= box[2] and -p.z <= box[3] and p.y >= box[4] and p.y <= box[5]:
				return each
	return "" if -p.z < 0.6 or p.y > 50.0 else room


func _physics_process(_delta: float) -> void:
	if Game.player:
		_look_around()


func _look_around() -> void:
	var now := which_room(Game.player.global_position)
	if now == "?":
		now = ""
	var far := now == "" and Game.player.global_position.distance_to(global_position) > NEARBY
	if now == room and far != _out_there:
		return
	room = now
	_out_there = not far
	var seen := {now: true}
	for next: String in DOORS[now]:
		seen[next] = true
		if now != "":
			for after: String in DOORS[next]:
				seen[after] = true
	if far:
		seen = {"ThroneHall": true}
	for each: String in ROOMS:
		var show := seen.has(each)
		if _shown.get(each) == show:
			continue
		_shown[each] = show
		var node: Node3D = get_node(each)
		node.visible = show
		for sleeper: Monster in node.find_children("*", "Monster", true, false):
			sleeper.process_mode = Node.PROCESS_MODE_INHERIT if show else Node.PROCESS_MODE_DISABLED
			if not show:
				sleeper.stand_down()
	var open := now in OPEN
	for thing in outside:
		thing.visible = open
	Sound.indoors = now != ""
	Sound.surroundings(now)
	Game.player.fighter.held.torch_light.shadow_enabled = now != ""
	if Game.has(&"king_dead"):
		if now == "Vestibule" and Game.mark(&"saw_the_shoes"):
			Game.noticed.emit("EVERY PAIR OF SHOES IS GONE. THE DOORS STAND OPEN.")
		elif now == "" and Game.mark(&"saw_the_mourners"):
			Game.noticed.emit("THE MOURNERS HAVE TURNED ROUND. THEY ARE LOOKING AT THE VALLEY.")


# --- the supper ----------------------------------------------------------------------------------------


## The king rings; the last few come.
func _company() -> void:
	_bell.toll(2)
	Sound.play(&"bell", _king.global_position, 2.0)
	var called := 0
	for each in $ThroneHall/Company.get_children():
		var guest := each as Skeleton  # some are only bones by now
		if guest and guest.state == Monster.ASLEEP and called < 3:
			called += 1
			guest.wake()


func _player_fell() -> void:
	await get_tree().create_timer(3.4, false).timeout
	Game.player.come_back()
	for each: Monster in get_tree().get_nodes_in_group(&"monsters"):
		each.start_over()
	Game.hunters = 0
	Game.striking = 0


## He has put the cup down. Everybody can go home.
func _supper_is_over() -> void:
	Game.mark(&"king_dead")
	Game.announced.emit("The Supper Is Over", "Somewhere below, forty-two chairs are pushed in.")
	Sound.play(&"peace")
	for each: Monster in get_tree().get_nodes_in_group(&"monsters"):
		if each is Skeleton and each.alive():
			each.take_hit(Hit.by(null, 9999.0, each.aim_point()))
	for fire: Fire in find_children("*", "Fire", true, false):
		fire.ghostly = false
	for glow: Glow in find_children("*", "Glow", true, false):
		glow.warm = true
		glow.light_color = Color(1.0, 0.66, 0.32)
	var glass: MeshInstance3D = $ThroneHall/Model.find_child("Glass")
	glass.material_override = load("res://assets/materials/sun_glass.tres")
	# Their shoes are gone from beside the door.
	$Vestibule/Model.find_child("Shoes").visible = false
	if gate:
		gate.let_them_go()
