extends SceneTree
## Photographs the running game from fixed spots, for checking the look after a change.
##   godot --path . --script res://tests/shots.gd -- captures start,village,gate
## Each spot is metres along the road, plus where to look.

const SPOTS := {
	"start": [151.0, 0.0, 3.0], "start_left": [151.0, -70.0, 2.0], "start_right": [151.0, 70.0, 2.0],
	"feet": [156.0, 6.0, -38.0], "downhill": [215.0, -6.0, 2.0], "village": [285.0, -8.0, 2.0],
	"bridge": [338.0, 8.0, -4.0], "fields": [425.0, -40.0, 4.0], "abbey": [492.0, -45.0, 5.0],
	"foot": [560.0, -10.0, 16.0], "ledge": [820.0, 40.0, 6.0], "back": [1010.0, -150.0, -4.0],
	"gate": [1276.0, 0.0, 14.0], "court": [1303.0, 0.0, 22.0], "overlook": [1268.0, 180.0, -9.0],
}

## The same for Haldor's tomb, in metres right of its gate, past it and above it, then degrees
## right of straight in, and up.
const TOMB_SPOTS := {
	"stair": [0.0, -193.0, -58.9, 0.0, 18.0], "terrace": [0.0, -34.0, 0.0, 0.0, 20.0], "shoes": [-3.0, 6.0, 0.0, -50.0, -8.0], "narrow": [0.0, 56.0, -10.0, 0.0, -6.0],
	"feast": [-2.5, 75.0, -10.0, 10.0, 2.0], "high_table": [-4.5, 101.2, -10.0, 25.0, 2.0], "kitchen": [-20.0, 90.0, -10.0, -90.0, 2.0], "nest": [-52.0, 94.0, -14.0, -90.0, 4.0],
	"crypt": [19.5, 90.0, -10.0, 90.0, 2.0], "chapel": [32.0, 106.5, -10.0, 0.0, 6.0], "wren": [30.2, 9.5, -0.2, 180.0, -12.0], "bell": [0.0, 114.6, -10.0, 0.0, 14.0],
	"strings": [0.0, 109.0, 24.0, 180.0, 2.0], "chess": [-4.0, 99.5, 24.0, -95.0, -6.0], "gifts": [0.5, 79.0, 24.0, 175.0, -10.0], "throne": [0.0, 60.0, 24.0, 180.0, 6.0],
}


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var folder := args[0] if args.size() > 0 else "captures"
	var wanted := args[1].split(",") if args.size() > 1 else PackedStringArray(SPOTS.keys() + TOMB_SPOTS.keys())
	DirAccess.make_dir_recursive_absolute(folder)
	FileAccess.open(folder.path_join(".gdignore"), FileAccess.WRITE)  # keeps Godot from importing them
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	var began := Time.get_ticks_msec()
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	print("loaded in %d ms, %d trees" % [Time.get_ticks_msec() - began, main.get_node("Forest").tree_count()])
	var player: CharacterBody3D = main.get_node("Player")
	var road: Array = main.get_node("Terrain").layout.data["road"]
	player.set_physics_process(false)
	var gate: Transform3D = main.get_node("Tomb").global_transform
	for spot in wanted:
		main.get_node("Hud").visible = spot == "start"
		if TOMB_SPOTS.has(spot):
			player.max_health = 1e9  # nothing in there minds that this is only a picture
			player.health = 1e9
			var t: Array = TOMB_SPOTS[spot]
			player.global_position = gate * Vector3(t[0], t[2], -t[1])
			player.yaw = gate.basis.get_euler().y - deg_to_rad(t[3])
			player.pitch = deg_to_rad(t[4])
		else:
			var s: Array = SPOTS[spot]
			var k := clampi(int(s[0] / 2.0), 0, road.size() - 1)
			player.global_position = Vector3(road[k][0], road[k][1], road[k][2])
			player.yaw = deg_to_rad(-s[1])
			player.pitch = deg_to_rad(s[2])
		player.reset_physics_interpolation()
		for i in 14:
			await process_frame
		RenderingServer.force_draw(false)
		var image := root.get_texture().get_image()
		image.resize(image.get_width() * 2, image.get_height() * 2, Image.INTERPOLATE_NEAREST)
		image.save_png(folder.path_join(spot + ".png"))
		print("%s: %s, %d draw calls, %.2fM triangles" % [spot, image.get_size() / 2,
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6])
	quit()
