extends SceneTree
## Throws the player at every wall in Haldor's tomb, faster than anybody can run, to see whether
## one of them gives way. Starts from the middle of every patch of floor and goes eight ways.
##   godot --headless --path . --script res://tests/walls.gd              all of it
##   godot --headless --path . --script res://tests/walls.gd -- 2 4       the second quarter, to run four at once

const SPEED := 13.0
const STEPS := 60
## Further than this from any floor that can be walked on means outside.
const ASTRAY := 1.7


func _initialize() -> void:
	var began := Time.get_ticks_msec()
	var args := OS.get_cmdline_user_args()
	var share := int(args[0]) - 1 if args.size() > 1 else 0
	var shares := int(args[1]) if args.size() > 1 else 1
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	var player: CharacterBody3D = main.get_node("Player")
	var tomb: Node3D = main.get_node("Tomb")
	for each in get_nodes_in_group(&"monsters"):
		each.queue_free()
	player.set_physics_process(false)
	await physics_frame
	var map: RID = tomb.get_world_3d().navigation_map
	while NavigationServer3D.map_get_closest_point(map, tomb.global_position).distance_to(tomb.global_position) > 30.0:
		await physics_frame  # until the floors are known
	var floors: NavigationMesh = tomb.get_node("Floors").navigation_mesh
	var corners := floors.get_vertices()
	var runs := 0
	var through := {}
	for p in range(share, floors.get_polygon_count(), shares):
		var middle := Vector3.ZERO
		var patch := floors.get_polygon(p)
		for c in patch:
			middle += corners[c] / patch.size()
		for way in 8:
			var heading := Vector3.FORWARD.rotated(Vector3.UP, TAU * (way + 0.37 * (p % 3)) / 8.0)
			player.global_position = tomb.global_transform * middle + Vector3.UP * 0.05
			player.velocity = Vector3.ZERO
			for step in STEPS:
				var fall := 0.0 if player.is_on_floor() else player.velocity.y - 0.2
				player.velocity = heading * SPEED + Vector3.UP * fall
				player.move_and_slide()
			while not player.is_on_floor() and player.global_position.y > -60.0:
				player.velocity = Vector3.DOWN * 20.0
				player.move_and_slide()
			runs += 1
			var there := player.global_position
			if tomb.which_room(there) != "" and NavigationServer3D.map_get_closest_point(map, there).distance_to(there) > ASTRAY and not _somewhere_odd(tomb, there):
				var at := tomb.global_transform.affine_inverse() * there
				var key := "%d, %d, %d" % [roundi(at.x), roundi(-at.z), roundi(at.y)]
				if not through.has(key):
					through[key] = "from %.1v" % Vector3(middle.x, -middle.z, middle.y)
		if p % 40 == share % 40:
			await physics_frame
	for key: String in through:
		print("FAIL  got to (%s) %s" % [key, through[key]])
	print("%s: %d runs at the walls in %.1f s" % ["ALL PASSED" if through.is_empty() else "%d FAILED" % through.size(), runs, (Time.get_ticks_msec() - began) / 1000.0])
	quit(1 if not through.is_empty() else 0)


## Places that are meant to be reached though nobody walks there: the top of the lift, and
## on top of the furniture.
func _somewhere_odd(tomb: Node3D, at: Vector3) -> bool:
	var lift: Vector3 = tomb.get_node("ThroneHall/Lift").global_position
	if Vector2(at.x - lift.x, at.z - lift.z).length() < 2.3:
		return true
	var under := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.3, at - Vector3.UP * 2.6, 1)
	under.exclude = [root.get_node("Main/Player").get_rid()]
	var met := tomb.get_world_3d().direct_space_state.intersect_ray(under)
	return not met.is_empty() and met.position.distance_to(at) < 0.6 and NavigationServer3D.map_get_closest_point(tomb.get_world_3d().navigation_map, at).distance_to(at) < 3.0
