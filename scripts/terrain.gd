@tool
class_name Terrain
extends Node3D
## The land. Draws the heightmap in chunks that get coarser with distance, gives it
## collision, and tells everything else how high the ground is.

const SIZE := 2048
const HALF := (SIZE - 1) / 2.0
const CHUNK := 128
const LOD_SPACING: Array[int] = [1, 2, 4, 8, 16]
const LOD_RANGE: Array[float] = [140.0, 290.0, 560.0, 1000.0]

@export var height_image: Image
@export var ground_map: Texture2D
@export var relief_map: Texture2D
@export var layout: JSON
@export var material: ShaderMaterial
## The same ground, but able to have doorways cut through it.
@export var doorway_shader: Shader

var height_texture: ImageTexture

var _heights: PackedFloat32Array
var _ground: PackedByteArray
var _relief: PackedByteArray
var _meshes: Array[ArrayMesh] = []
var _chunks: Array[MeshInstance3D] = []
var _chunk_lod: PackedInt32Array
## Chunks around the king's gate never coarsen, or the rock would swallow the carving.
var _always_fine: Array[bool] = []
var _last_eye := Vector3.INF


func _ready() -> void:
	prepare()
	_build_chunks()
	if not Engine.is_editor_hint():
		_build_collision()


## Loads the height data. Safe to call early, so other nodes can ask for heights in _ready.
func prepare() -> void:
	if not _heights.is_empty():
		return
	assert(height_image.get_width() == SIZE and height_image.get_height() == SIZE)
	var heights: Image = height_image.duplicate()
	heights.convert(Image.FORMAT_RF)
	_heights = heights.get_data().to_float32_array()
	_ground = _bytes_of(ground_map)
	_relief = _bytes_of(relief_map)
	height_texture = ImageTexture.create_from_image(heights)


func height_at(x: float, z: float) -> float:
	var fx := clampf(x + HALF, 0.0, SIZE - 1.001)
	var fz := clampf(z + HALF, 0.0, SIZE - 1.001)
	var i := int(fx)
	var j := int(fz)
	var u := fx - i
	var v := fz - j
	var k := j * SIZE + i
	return lerpf(lerpf(_heights[k], _heights[k + 1], u), lerpf(_heights[k + SIZE], _heights[k + SIZE + 1], u), v)


func slope_at(x: float, z: float) -> float:
	return Vector2(height_at(x + 1.5, z) - height_at(x - 1.5, z), height_at(x, z + 1.5) - height_at(x, z - 1.5)).length() / 3.0


## How wooded this spot was painted, 0..1.
func forest_at(x: float, z: float) -> float:
	return _ground[_map_index(x, z) + 2] / 255.0


## What grows here: 0 firs, about a half mixed broadleaf, 1 only bushes.
func leafy_at(x: float, z: float) -> float:
	return _ground[_map_index(x, z) + 1] / 255.0


## Metres to the edge of the nearest road, negative while standing on it, up to 14.
func road_edge_at(x: float, z: float) -> float:
	return (1.0 - _ground[_map_index(x, z)] / 255.0) * 16.0 - 2.0


## How much this spot is open farmland, 0..1.
func field_at(x: float, z: float) -> float:
	return _relief[_map_index(x, z) + 1] / 255.0


func _map_index(x: float, z: float) -> int:
	return (clampi(int((z + 1024.0) * 0.5), 0, 1023) * 1024 + clampi(int((x + 1024.0) * 0.5), 0, 1023)) * 3


func _bytes_of(texture: Texture2D) -> PackedByteArray:
	var image := texture.get_image()
	if image.is_compressed():
		image.decompress()
	image.clear_mipmaps()
	image.convert(Image.FORMAT_RGB8)
	return image.get_data()


func _build_chunks() -> void:
	for spacing in LOD_SPACING:
		_meshes.append(_grid_mesh(spacing))
	# A copy, so the 16 MB height texture never gets saved into the material file.
	var live: ShaderMaterial = material.duplicate()
	live.set_shader_parameter("height_map", height_texture)
	live.set_shader_parameter("ground_map", ground_map)
	live.set_shader_parameter("relief_map", relief_map)
	var pierced: ShaderMaterial = live.duplicate()
	pierced.shader = doorway_shader
	var doorways := PackedVector4Array()
	for hole: Array in layout.data["gate"]["holes"]:
		doorways.append(Vector4(hole[0], hole[1], hole[2], hole[3]))
	pierced.set_shader_parameter("doorways", doorways)
	var low: Array = layout.data["chunk_low"]
	var high: Array = layout.data["chunk_high"]
	@warning_ignore("integer_division")
	var side := SIZE / CHUNK
	for j in side:
		for i in side:
			var chunk := MeshInstance3D.new()
			chunk.position = Vector3(i * CHUNK - HALF, 0.0, j * CHUNK - HALF)
			var floor_y: float = low[j * side + i] - 24.0
			chunk.custom_aabb = AABB(Vector3(0, floor_y, 0), Vector3(CHUNK, high[j * side + i] - floor_y + 6.0, CHUNK))
			chunk.material_override = pierced if _gap_to_gate(chunk.position) < 16.0 else live
			chunk.mesh = _meshes[-1]
			add_child(chunk, false, Node.INTERNAL_MODE_BACK)
			_chunks.append(chunk)
			_always_fine.append(_gap_to_gate(chunk.position) < 60.0)
	_chunk_lod.resize(_chunks.size())
	_chunk_lod.fill(_meshes.size() - 1)


## Metres from a chunk's nearest edge to the middle of the king's gate.
func _gap_to_gate(corner: Vector3) -> float:
	var gate := gate_transform().origin
	return Vector2(gate.x, gate.z).distance_to(Vector2(clampf(gate.x, corner.x, corner.x + CHUNK), clampf(gate.z, corner.z, corner.z + CHUNK)))


## Where the king's gate stands: its threshold, with -z leading into the mountain.
func gate_transform() -> Transform3D:
	var gate: Dictionary = layout.data["gate"]
	var at: Array = gate["position"]
	return Transform3D(Basis(Vector3.UP, deg_to_rad(gate["turn"])), Vector3(at[0], at[1], at[2]))


func _process(_delta: float) -> void:
	var camera := _current_camera()
	if camera == null or camera.global_position.distance_squared_to(_last_eye) < 36.0:
		return
	_last_eye = camera.global_position
	for k in _chunks.size():
		var box := _chunks[k].custom_aabb
		var corner := _chunks[k].position + box.position
		var nearest := _last_eye.clamp(corner, corner + box.size)
		var gap := _last_eye.distance_to(nearest)
		var lod := 0
		while lod < LOD_RANGE.size() and gap > LOD_RANGE[lod] and not _always_fine[k]:
			lod += 1
		if lod != _chunk_lod[k]:
			_chunk_lod[k] = lod
			_chunks[k].mesh = _meshes[lod]


func _current_camera() -> Camera3D:
	if Engine.is_editor_hint():
		return Engine.get_singleton(&"EditorInterface").get_editor_viewport_3d(0).get_camera_3d()
	return get_viewport().get_camera_3d()


## A flat grid whose vertices the shader lifts to the heightmap. UV.x marks the skirt, a
## strip hanging off each edge that hides the seam where two detail levels meet.
func _grid_mesh(spacing: int) -> ArrayMesh:
	@warning_ignore("integer_division")
	var n := CHUNK / spacing
	var points := PackedVector3Array()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	for j in n + 1:
		for i in n + 1:
			points.append(Vector3(i * spacing, 0.0, j * spacing))
			uvs.append(Vector2.ZERO)
	for j in n:
		for i in n:
			var a := j * (n + 1) + i
			indices.append_array([a, a + 1, a + n + 2, a, a + n + 2, a + n + 1])
	var rim := PackedInt32Array()
	for i in n:
		rim.append(i)
	for j in n:
		rim.append(j * (n + 1) + n)
	for i in n:
		rim.append(n * (n + 1) + n - i)
	for j in n:
		rim.append((n - j) * (n + 1))
	var base := points.size()
	for k in rim:
		points.append(points[k])
		uvs.append(Vector2(1.0, 0.0))
	for k in rim.size():
		var next := (k + 1) % rim.size()
		indices.append_array([rim[k], base + k, rim[next], rim[next], base + k, base + next])
		indices.append_array([rim[k], rim[next], base + k, rim[next], base + next, base + k])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## The heights again, with nothing at all where a doorway leads into the rock.
func _heights_with_doorways() -> PackedFloat32Array:
	var solid := _heights.duplicate()
	var to_gate := gate_transform().affine_inverse()
	var middle := gate_transform().origin
	for j in range(int(middle.z + HALF) - 45, int(middle.z + HALF) + 45):
		for i in range(int(middle.x + HALF) - 45, int(middle.x + HALF) + 45):
			var at := to_gate * Vector3(i - HALF, middle.y, j - HALF)
			for hole: Array in layout.data["gate"]["holes"]:
				if at.x > hole[0] and at.x < hole[2] and -at.z > hole[1] and -at.z < hole[3]:
					solid[j * SIZE + i] = NAN
	return solid


func _build_collision() -> void:
	var shape := HeightMapShape3D.new()
	shape.map_width = SIZE
	shape.map_depth = SIZE
	shape.map_data = _heights_with_doorways()
	var body := StaticBody3D.new()
	var collider := CollisionShape3D.new()
	collider.shape = shape
	body.add_child(collider)
	# Unseen walls just inside the rim of the map, for anyone who climbs that far.
	for inward: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.BACK, Vector3.FORWARD]:
		var wall := CollisionShape3D.new()
		var plane := WorldBoundaryShape3D.new()
		plane.plane = Plane(inward, 8.0 - HALF)
		wall.shape = plane
		body.add_child(wall)
	add_child(body, false, Node.INTERNAL_MODE_BACK)
