@tool
class_name Village
extends Node3D
## Sets the houses, bridge, walls and fences on the land, where the terrain layout says.

const MODELS := "res://assets/models/%s.glb"

@export var terrain: Terrain
## Fence lines, each a run of points as x, z.
@export var fences: Array[PackedVector2Array] = []
## Dry-stone wall lines, each a run of points as x, z.
@export var walls: Array[PackedVector2Array] = []
## x, z and turn in degrees.
@export var haystacks: PackedVector3Array = []
@export var wells: PackedVector3Array = []


func _ready() -> void:
	terrain.prepare()
	for site: Dictionary in terrain.layout.data["sites"]:
		var at: Array = site.position
		_place(site.model, Transform3D(Basis(Vector3.UP, deg_to_rad(-site.yaw)), Vector3(at[0], at[1], at[2])))
	var bridge: Array = terrain.layout.data["bridge"]
	_place("bridge", Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(bridge[0], bridge[1], bridge[2])))
	for spot in haystacks:
		_place("haystack", _on_ground(spot.x, spot.y, spot.z))
	for spot in wells:
		_place("well", _on_ground(spot.x, spot.y, spot.z))
	_line("fence", fences, 3.0)
	_line("field_wall", walls, 4.0)


func _place(model: String, where: Transform3D) -> void:
	var scene: Node3D = load(MODELS % model).instantiate()
	scene.transform = where
	add_child(scene, false, Node.INTERNAL_MODE_BACK)


func _on_ground(x: float, z: float, turn := 0.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(turn)), Vector3(x, terrain.height_at(x, z), z))


## Chains copies of a model that runs along +x, tilting each one to follow the ground.
func _line(model: String, runs: Array[PackedVector2Array], length: float) -> void:
	for run in runs:
		for i in run.size() - 1:
			var gap := run[i].distance_to(run[i + 1])
			var pieces := maxi(1, roundi(gap / length))
			for k in pieces:
				var a := run[i].lerp(run[i + 1], float(k) / pieces)
				var b := run[i].lerp(run[i + 1], float(k + 1) / pieces)
				# Leave a gap wherever a line crosses the road.
				var middle := (a + b) / 2.0
				if terrain.road_edge_at(middle.x, middle.y) < 1.2:
					continue
				var from := Vector3(a.x, terrain.height_at(a.x, a.y), a.y)
				var to := Vector3(b.x, terrain.height_at(b.x, b.y), b.y)
				var along := (to - from) / length
				var side := along.cross(Vector3.UP).normalized() * -1.0
				_place(model, Transform3D(Basis(along, Vector3.UP, side), from))
