extends SceneTree
## Plays the demo with nobody at the keyboard: presses the real inputs to run the road from
## the start to the castle court, then walks into things that should be solid.
##   godot --headless --path . --fixed-fps 60 --script res://tests/walk.gd

# Not typed as Player and Terrain: those scripts need the autoloads, which start after this one.
var player: CharacterBody3D
var terrain: Node3D
var failures := 0


func _initialize() -> void:
	var began := Time.get_ticks_msec()
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	player = main.get_node("Player")
	terrain = main.get_node("Terrain")
	for i in 30:
		await physics_frame
	check("stands on the ground at the start", player.is_on_floor() and _clearance() < 0.6, "clearance %.2f m" % _clearance())

	await _run_the_road()
	await _jump()
	await _bump_into(Vector3(-13, 0, 541.5), Vector3(0, 0, 4), 2.0, 0.55, "a tree trunk")
	var house: Dictionary = terrain.layout.data["sites"][0]
	await _bump_into(Vector3(house.position[0], 0, house.position[2]), Vector3(-2.5, 0, 8), 4.0, 2.4, "a cottage")
	var castle: Array = terrain.layout.data["castle"]
	await _bump_into(Vector3(castle[0], 0, castle[2]), Vector3(34, 0, 50), 5.0, 48.0, "the castle wall")
	await _bump_into(Vector3(-1015.5, 0, 300), Vector3(9, 0, 0), 6.0, -1.0, "")
	check("cannot leave the map", player.global_position.x > -1017.0, "x %.1f" % player.global_position.x)

	print("%s in %.1f s" % ["ALL PASSED" if failures == 0 else "%d FAILED" % failures, (Time.get_ticks_msec() - began) / 1000.0])
	root.get_node("Sound").hush()
	for i in 3:  # the last sounds are let go on another thread
		OS.delay_msec(40)
		await process_frame
	quit(1 if failures else 0)


func check(what: String, passed: bool, detail := "") -> void:
	print("%s  %s  (%s)" % ["ok  " if passed else "FAIL", what, detail])
	if not passed:
		failures += 1


func _clearance() -> float:
	var p := player.global_position
	return absf(p.y - terrain.height_at(p.x, p.z))


func _face(target: Vector3) -> void:
	var gap := target - player.global_position
	player.yaw = atan2(-gap.x, -gap.z)


func _run_the_road() -> void:
	var road: Array = terrain.layout.data["road"]
	var points := PackedVector3Array()
	for p: Array in road:
		points.append(Vector3(p[0], p[1], p[2]))
	# The road ends at the gatehouse; carry on through it to the middle of the court.
	var castle: Array = terrain.layout.data["castle"]
	for step in 14:
		points.append(points[-1].lerp(Vector3(castle[0] + 2.0, castle[1], castle[2] + 33.0), 1.0 / (14 - step)))
	var k := 0
	for i in points.size():
		if points[i].distance_squared_to(player.global_position) < points[k].distance_squared_to(player.global_position):
			k = i
	Input.action_press("move_forward")
	Input.action_press("run")
	var ticks := 0
	var stalled := 0
	var airborne := 0
	var worst_gap := 0.0
	var walked := 0.0
	var last := player.global_position
	while k < points.size() - 1 and stalled < 180 and ticks < 14000:
		_face(points[mini(k + 2, points.size() - 1)])
		await physics_frame
		ticks += 1
		var p := player.global_position
		var moved := Vector2(p.x - last.x, p.z - last.z).length()
		walked += moved
		last = p
		stalled = stalled + 1 if moved < 0.03 else 0
		airborne += 0 if player.is_on_floor() else 1
		worst_gap = maxf(worst_gap, _clearance())
		while k < points.size() - 1 and Vector2(points[k].x - p.x, points[k].z - p.z).length() < 2.2:
			k += 1
	Input.action_release("move_forward")
	Input.action_release("run")
	var where := player.global_position
	check("runs the whole road", k >= points.size() - 1, "%.0f m in %.0f s of play, ended at %.1v" % [walked, ticks / 60.0, where])
	check("feet stay on the ground", worst_gap < 1.0, "worst gap %.2f m, airborne %.1f%% of the way" % [worst_gap, 100.0 * airborne / maxi(ticks, 1)])
	var out := Vector2(where.x - castle[0], where.z - castle[2]).length()
	check("goes through the gate into the castle court", out < 40.0 and where.y > castle[1] - 2.0, "%.0f m from its middle" % out)


func _jump() -> void:
	for i in 30:
		await physics_frame
	var ground := player.global_position.y
	var top := ground
	Input.action_press("jump")
	Input.action_press("swing")
	for i in 90:
		await physics_frame
		top = maxf(top, player.global_position.y)
	Input.action_release("jump")
	Input.action_release("swing")
	check("jumps and lands", top - ground > 0.6 and player.is_on_floor(), "%.2f m high" % (top - ground))


## Walks straight at `target` from `offset` away and checks something stops it `solid` metres out.
func _bump_into(target: Vector3, offset: Vector3, seconds: float, solid: float, what: String) -> void:
	var from := target + offset
	player.global_position = Vector3(from.x, terrain.height_at(from.x, from.z) + 0.1, from.z)
	player.velocity = Vector3.ZERO
	player.reset_physics_interpolation()
	for i in 20:
		await physics_frame
	Input.action_press("move_forward")
	var nearest := INF
	_face(target)
	for i in int(seconds * 60.0):
		await physics_frame
		nearest = minf(nearest, Vector2(player.global_position.x - target.x, player.global_position.z - target.z).length())
	Input.action_release("move_forward")
	if solid > 0.0:
		check("stopped by " + what, nearest > solid, "got within %.2f m of its middle" % nearest)
