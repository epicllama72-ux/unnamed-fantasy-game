@tool
class_name Forest
extends Node3D
## Plants the woods from the painted forest mask. Trees are batched into square plots per
## detail level; the foliage shader then swaps detail tree by tree as you walk past.

const PLOT := 64.0
const FAR_PLOT := 256.0
## Where the near and middle detail levels end, in metres from the player.
const NEAR_END := 46.0
const MID_END := 150.0
## Nothing is planted further than this from the middle of the valley.
const REACH := 960.0

## Everything that can grow. `trunk` is a radius in metres; 0 means you can walk through it.
const KINDS := {
	"fir_tall": {"trunk": 0.30, "size": Vector2(0.8, 1.35)},
	"fir_old": {"trunk": 0.42, "size": Vector2(0.75, 1.15)},
	"fir_slim": {"trunk": 0.20, "size": Vector2(0.75, 1.4)},
	"oak": {"trunk": 0.40, "size": Vector2(0.75, 1.15)},
	"bush": {"trunk": 0.0, "size": Vector2(0.8, 1.5)},
	"shrub": {"trunk": 0.0, "size": Vector2(0.8, 1.6)},
}

@export var terrain: Terrain
@export var models: PackedScene
## Average metres between neighbouring trees in full forest.
@export_range(3.0, 12.0) var spacing := 5.2
@export var planting_seed := 7
## Trees placed by hand, as x, z and size. They stand where they are put, mask or no mask.
@export var framing_firs: PackedVector3Array = []
@export var framing_old_firs: PackedVector3Array = []

var _trees := {}  # kind -> Array of Transform3D


func _ready() -> void:
	terrain.prepare()
	_scatter()
	_batch()
	if not Engine.is_editor_hint():
		_build_trunks()


func tree_count() -> int:
	var total := 0
	for kind: String in _trees:
		total += _trees[kind].size()
	return total


func _plant(kind: String, x: float, z: float, turn: float, size: float) -> void:
	var place := Vector3(x, terrain.height_at(x, z) - 0.15, z)
	_trees[kind].append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size), place))


func _scatter() -> void:
	for kind: String in KINDS:
		_trees[kind] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = planting_seed
	for spot in framing_firs:
		_plant("fir_tall", spot.x, spot.y, rng.randf() * TAU, spot.z)
	for spot in framing_old_firs:
		_plant("fir_old", spot.x, spot.y, rng.randf() * TAU, spot.z)

	var cells := int(2.0 * REACH / spacing)
	for j in cells:
		for i in cells:
			var x := (i + rng.randf()) * spacing - REACH
			var z := (j + rng.randf()) * spacing - REACH
			var wooded := terrain.forest_at(x, z)
			if wooded < 0.08 or rng.randf() > wooded:
				continue
			var leafy := terrain.leafy_at(x, z)
			var kind := _pick_kind(leafy, rng)
			var span: Vector2 = KINDS[kind].size
			# Trees out in the farmland are kept small, so they never hide the village.
			var stature := lerpf(1.0, 0.72, clampf(leafy * 1.6, 0.0, 1.0)) if leafy < 0.9 else 1.0
			_plant(kind, x, z, rng.randf() * TAU, rng.randf_range(span.x, span.y) * stature)
			if leafy > 0.2 and rng.randf() < 0.75:
				var friend := "bush" if rng.randf() < 0.45 else "shrub"
				_plant(friend, x + rng.randf_range(-2.4, 2.4), z + rng.randf_range(-2.4, 2.4), rng.randf() * TAU, rng.randf_range(0.7, 1.35))


func _pick_kind(leafy: float, rng: RandomNumberGenerator) -> String:
	var pick := rng.randf()
	if leafy > 0.9:
		return "bush" if pick < 0.62 else "shrub"
	if pick < leafy * 1.15:
		return ["oak", "oak", "bush", "bush", "shrub"][rng.randi() % 5]
	pick = rng.randf()
	if leafy < 0.15 and pick > 0.90:
		return "fir_old"
	return "fir_slim" if pick > 0.58 - leafy * 0.5 else "fir_tall"


func _sort_into_plots(trees: Array, plot: float) -> Dictionary:
	var plots := {}
	for tree: Transform3D in trees:
		var key := Vector2i(floori(tree.origin.x / plot), floori(tree.origin.z / plot))
		if not plots.has(key):
			plots[key] = []
		plots[key].append(tree)
	return plots


func _batch() -> void:
	var library := models.instantiate()
	for kind: String in KINDS:
		for level in 3:
			var source: MeshInstance3D = library.get_node("%s_%d" % [kind, level])
			var mesh := _tuned_mesh(source.mesh, level)
			var plot := FAR_PLOT if level == 2 else PLOT
			var plots := _sort_into_plots(_trees[kind], plot)
			for key: Vector2i in plots:
				var here: Array = plots[key]
				var batch := MultiMesh.new()
				batch.transform_format = MultiMesh.TRANSFORM_3D
				batch.mesh = mesh
				batch.instance_count = here.size()
				var middle := Vector3((key.x + 0.5) * plot, here[0].origin.y, (key.y + 0.5) * plot)
				for k in here.size():
					batch.set_instance_transform(k, here[k].translated(-middle))
				var node := MultiMeshInstance3D.new()
				node.multimesh = batch
				node.position = middle
				if level < 2:
					node.visibility_range_end = [NEAR_END, MID_END][level] + plot * 0.75
				else:
					# Far trees are too small for their shadows to matter.
					node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				add_child(node, false, Node.INTERNAL_MODE_BACK)
	library.free()


## The imported mesh, with each material told which distances it is responsible for.
func _tuned_mesh(mesh: Mesh, level: int) -> Mesh:
	var copy: Mesh = mesh.duplicate()
	for i in copy.get_surface_count():
		var paint: ShaderMaterial = copy.surface_get_material(i).duplicate()
		paint.set_shader_parameter("show_from", [-100.0, NEAR_END, MID_END][level])
		paint.set_shader_parameter("show_to", [NEAR_END, MID_END, 100000.0][level])
		copy.surface_set_material(i, paint)
	return copy


## One static body per plot, holding a cylinder for every trunk. The shapes go straight to
## the physics server, which avoids thousands of nodes.
func _build_trunks() -> void:
	for kind: String in KINDS:
		var thick: float = KINDS[kind].trunk
		if thick <= 0.0:
			continue
		var shape := CylinderShape3D.new()
		shape.radius = thick
		shape.height = 6.0
		set_meta("trunk_" + kind, shape)  # keeps the shape alive as long as this node
		var plots := _sort_into_plots(_trees[kind], PLOT)
		for key: Vector2i in plots:
			var body := StaticBody3D.new()
			for tree: Transform3D in plots[key]:
				PhysicsServer3D.body_add_shape(body.get_rid(), shape.get_rid(), Transform3D(Basis(), tree.origin + Vector3.UP * 2.4))
			add_child(body, false, Node.INTERNAL_MODE_BACK)
