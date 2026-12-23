extends SceneTree
## Measures how fast the game draws at a few heavy spots, with vsync off.
##   godot --path . --disable-vsync --script res://tests/speed.gd

const SPOTS := {"start": [151.0, 0.0], "downhill": [215.0, -6.0], "village": [285.0, -8.0], "foot": [560.0, -10.0], "overlook": [1268.0, 180.0]}
const FRAMES := 240


func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	Engine.max_fps = 0
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	var player: Player = main.get_node("Player")
	player.set_physics_process(false)
	var road: Array = main.get_node("Terrain").layout.data["road"]
	for spot: String in SPOTS:
		var at: Array = road[mini(int(SPOTS[spot][0] / 2.0), road.size() - 1)]
		player.global_position = Vector3(at[0], at[1], at[2])
		player.reset_physics_interpolation()
		player.yaw = deg_to_rad(-SPOTS[spot][1])
		for i in 40:
			await process_frame
		var times := PackedFloat64Array()
		for i in FRAMES:
			var before := Time.get_ticks_usec()
			await process_frame
			times.append((Time.get_ticks_usec() - before) / 1000.0)
		times.sort()
		var total := 0.0
		for t in times:
			total += t
		print("%-10s %6.2f ms average (%4.0f fps), slowest 1%% %6.2f ms" % [spot, total / FRAMES, 1000.0 * FRAMES / total, times[int(FRAMES * 0.99)]])
	quit()
