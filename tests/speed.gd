extends SceneTree
## Measures how fast the game draws at a few heavy spots, with vsync off.
##   godot --path . --disable-vsync --script res://tests/speed.gd

const SPOTS := {"start": [151.0, 0.0], "downhill": [215.0, -6.0], "village": [285.0, -8.0], "foot": [560.0, -10.0], "overlook": [1268.0, 180.0]}
## In the tomb: metres right of the gate, past it and above it, then degrees right of straight in.
const TOMB_SPOTS := {"stair": [0.0, -193.0, -58.9, 0.0], "feast": [-4.0, 86.0, -10.0, 20.0], "crypt": [20.0, 90.0, -10.0, 90.0], "court": [0.0, 108.0, 24.0, 180.0], "throne": [0.0, 56.0, 24.0, 180.0]}
const FRAMES := 200


func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	Engine.max_fps = 0
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	var player: CharacterBody3D = main.get_node("Player")
	player.set_physics_process(false)
	var road: Array = main.get_node("Terrain").layout.data["road"]
	player.max_health = 1e9
	player.health = 1e9
	var gate: Transform3D = main.get_node("Tomb").global_transform
	for spot: String in SPOTS.keys() + TOMB_SPOTS.keys():
		if TOMB_SPOTS.has(spot):
			var t: Array = TOMB_SPOTS[spot]
			player.global_position = gate * Vector3(t[0], t[2], -t[1])
			player.yaw = gate.basis.get_euler().y - deg_to_rad(t[3])
		else:
			var at: Array = road[mini(int(SPOTS[spot][0] / 2.0), road.size() - 1)]
			player.global_position = Vector3(at[0], at[1], at[2])
			player.yaw = deg_to_rad(-SPOTS[spot][1])
		player.reset_physics_interpolation()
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
