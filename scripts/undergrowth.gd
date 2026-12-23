@tool
class_name Undergrowth
extends MultiMeshInstance3D
## A square carpet of tufts that the shader keeps wrapped around the player, so the whole
## valley is grassy for the cost of one small patch.

@export var terrain: Terrain
@export var spacing := 0.4
@export var scatter_seed := 1


func _ready() -> void:
	terrain.prepare()
	var paint: ShaderMaterial = material_override.duplicate()
	paint.set_shader_parameter("height_map", terrain.height_texture)
	paint.set_shader_parameter("ground_map", terrain.ground_map)
	paint.set_shader_parameter("relief_map", terrain.relief_map)
	material_override = paint
	var width: float = paint.get_shader_parameter("patch_size")
	var side := int(width / spacing)
	var rng := RandomNumberGenerator.new()
	rng.seed = scatter_seed
	var rows := PackedFloat32Array()
	rows.resize(side * side * 12)
	for j in side:
		for i in side:
			var k := (j * side + i) * 12
			rows[k] = 1.0
			rows[k + 5] = 1.0
			rows[k + 10] = 1.0
			rows[k + 3] = (i + rng.randf()) * spacing
			rows[k + 11] = (j + rng.randf()) * spacing
	var card := QuadMesh.new()
	var tufts := MultiMesh.new()
	tufts.transform_format = MultiMesh.TRANSFORM_3D
	tufts.mesh = card
	tufts.instance_count = side * side
	tufts.buffer = rows
	multimesh = tufts
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# The shader moves everything, so the engine cannot work out where this really is.
	custom_aabb = AABB(Vector3(-2000, -200, -2000), Vector3(4000, 1000, 4000))
	ignore_occlusion_culling = true
