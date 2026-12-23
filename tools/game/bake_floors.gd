extends SceneTree
## Works out where monsters can walk in the tomb, and saves it as scenes/tomb/floors.res. Run it
## again after moving walls or furniture:
##   godot --headless --path . --script res://tools/game/bake_floors.gd

const OUT := "res://scenes/tomb/floors.res"
## Things that open, sink or burn away must not leave a wall behind in the map.
const NOT_WALLS := ["RoyalDoor", "Grille", "Web", "Cracked", "Lift"]


func _initialize() -> void:
	var began := Time.get_ticks_msec()
	if not ResourceLoader.exists(OUT):
		ResourceSaver.save(NavigationMesh.new(), OUT)
	var tomb: Node3D = load("res://scenes/tomb/tomb.tscn").instantiate()
	tomb.set_script(null)
	root.add_child(tomb)
	for each: String in NOT_WALLS:
		for thing in tomb.find_children(each, "", true, false):
			thing.queue_free()
	for monster in tomb.find_children("*", "CharacterBody3D", true, false):
		monster.queue_free()
	await process_frame
	await process_frame
	var mesh := NavigationMesh.new()
	mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	mesh.geometry_collision_mask = 1
	mesh.cell_size = 0.2
	mesh.cell_height = 0.2
	mesh.agent_radius = 0.4
	mesh.agent_height = 1.6
	mesh.agent_max_climb = 0.4
	mesh.agent_max_slope = 48.0
	mesh.region_min_size = 6.0
	var source := NavigationMeshSourceGeometryData3D.new()
	NavigationServer3D.parse_source_geometry_data(mesh, source, tomb)
	NavigationServer3D.bake_from_source_geometry_data(mesh, source)
	var found := mesh.get_polygon_count()
	_keep_connected(mesh, Vector3(0, 0, -10))
	print("%d of %d walkable patches connected to the front door, in %d ms, saved: %s" % [mesh.get_polygon_count(), found, Time.get_ticks_msec() - began, error_string(ResourceSaver.save(mesh, OUT))])
	quit()


## Table tops and shelves are flat too. Drops every patch that cannot be walked to from `start`.
func _keep_connected(mesh: NavigationMesh, start: Vector3) -> void:
	var points := mesh.get_vertices()
	var by_edge := {}
	var first := -1
	var nearest := INF
	for i in mesh.get_polygon_count():
		var patch := mesh.get_polygon(i)
		var middle := Vector3.ZERO
		for k in patch.size():
			middle += points[patch[k]] / patch.size()
			var edge := Vector2i(mini(patch[k], patch[(k + 1) % patch.size()]), maxi(patch[k], patch[(k + 1) % patch.size()]))
			by_edge.get_or_add(edge, []).append(i)
		if middle.distance_to(start) < nearest:
			nearest = middle.distance_to(start)
			first = i
	var kept := {first: true}
	var queue := [first]
	while not queue.is_empty():
		var patch := mesh.get_polygon(queue.pop_back())
		for k in patch.size():
			var edge := Vector2i(mini(patch[k], patch[(k + 1) % patch.size()]), maxi(patch[k], patch[(k + 1) % patch.size()]))
			for other: int in by_edge[edge]:
				if not kept.has(other):
					kept[other] = true
					queue.append(other)
	var patches: Array[PackedInt32Array] = []
	for i: int in kept:
		patches.append(mesh.get_polygon(i))
	mesh.clear_polygons()
	for patch in patches:
		mesh.add_polygon(patch)
