extends SceneTree
## Plays Haldor's tomb with nobody at the keyboard: finds its own way, fights what it meets,
## lights the fires, solves the door and kills the king.
##   godot --headless --path . --fixed-fps 60 --script res://tests/tomb.gd               all of it, in order
##   godot --headless --path . --fixed-fps 60 --script res://tests/tomb.gd -- chapel     one part, from its own door
## It cannot die, but it reports how much it was hurt, which says whether a fight is fair. Add
## `clumsy` to make it hesitate, react late, forget to block and really die, and count how often.

const PARTS := ["gate", "narrow", "kitchen", "crypt", "tunnel", "chapel", "feast", "shaft", "court", "king"]
## Where each part starts when run by itself: metres right of the gate, past it and above it.
const DOORSTEPS := {
	"gate": Vector3(0, -196, -58), "narrow": Vector3(0, 24, 0.2), "kitchen": Vector3(-10, 90, -9.9), "crypt": Vector3(15.5, 90, -9.9), "tunnel": Vector3(40, 76, -9.9),
	"chapel": Vector3(32, 103, -9.9), "feast": Vector3(8, 100, -9.9), "shaft": Vector3(0, 112, -9.9), "court": Vector3(0, 113, 24.1), "king": Vector3(0, 86, 24.1),
}

var player: CharacterBody3D
var tomb: Node3D
var game: Node
var failures := 0
var hurt := 0.0
var deaths := 0
var clumsy := false
var _health := 100.0
var _ticks := 0
## In clumsy play: whether this blow has been seen coming, and in how many ticks.
var _seen := {}
## Anyone standing where they could not have walked to, and for how many looks in a row.
var _astray := {}
var _strays: Array[String] = []


func _initialize() -> void:
	var began := Time.get_ticks_msec()
	var wanted := OS.get_cmdline_user_args()
	clumsy = "clumsy" in wanted
	if clumsy:
		wanted.remove_at(wanted.find("clumsy"))
	var alone := not wanted.is_empty()
	seed(7)
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	player = main.get_node("Player")
	tomb = main.get_node("Tomb")
	game = root.get_node("Game")
	for i in 10:
		await physics_frame
	for part: String in PARTS:
		if alone and part not in wanted:
			continue
		if alone or part == "gate":
			_stand(DOORSTEPS[part])
			_prepare(part)
			for i in 20:
				await tick()
		hurt = 0.0
		deaths = 0
		var from := _ticks
		await call("_" + part)
		print("--    %s took %.0f s of play and %.0f points of health%s" % [part, (_ticks - from) / 60.0, hurt, ", died %d times, %d draughts left" % [deaths, player.potions] if clumsy else ""])
	check("nobody was squeezed through a wall or flung onto a ledge", _strays.is_empty(), ", ".join(_strays))
	print("%s in %.1f s, %.0f s of play" % ["ALL PASSED" if failures == 0 else "%d FAILED" % failures, (Time.get_ticks_msec() - began) / 1000.0, _ticks / 60.0])
	root.get_node("Sound").hush()
	for i in 3:  # the last sounds are let go on another thread
		OS.delay_msec(40)
		await process_frame
	quit(1 if failures else 0)


## Gives a part run alone what the player would have by then.
func _prepare(part: String) -> void:
	var late := PARTS.find(part)
	game.done[&"last_fire"] = Transform3D(Basis(), player.global_position)  # somewhere to come back to
	if late >= PARTS.find("tunnel"):
		player.fighter.take(load("res://assets/weapons/last_stone.tres"))
	if late >= PARTS.find("feast"):
		game.mark(&"cup_queen")
		game.mark(&"cup_priest")
	if late >= PARTS.find("shaft"):
		tomb.get_node("FeastHall/RoyalDoor").position.y -= 7.7
	if late >= PARTS.find("court"):
		var captain := tomb.get_node_or_null("BellShaft/Captain")
		if captain:
			captain.queue_free()
		player.fighter.take(load("res://assets/weapons/winterkeep.tres"))


func check(what: String, passed: bool, detail := "") -> bool:
	print("%s  %s%s" % ["ok  " if passed else "FAIL", what, "  (%s)" % detail if detail else ""])
	if not passed:
		failures += 1
	return passed


# --- a pair of hands ---------------------------------------------------------------------------------


func tick() -> void:
	await physics_frame
	_ticks += 1
	if _ticks % 10 == 0:
		_look_for_strays()
	if player.health < _health:
		hurt += _health - player.health
	if not clumsy:
		player.health = player.max_health
	elif player.dead:
		deaths += 1
		let_go()
		while player.dead:
			await physics_frame
			_ticks += 1
	elif player.health < 38.0 and player.potions > 0:
		press(&"drink")
		await physics_frame
		press(&"drink", false)
	_health = player.health


func _look_for_strays() -> void:
	for each: CharacterBody3D in get_nodes_in_group(&"monsters") + [player]:
		var out: bool = tomb.room == "" or player.get_platform_velocity() != Vector3.ZERO or _on_the_lift() if each == player else each.state in [0, 1, 6] or not each.can_process()
		if not out and each.is_on_floor() and NavigationServer3D.map_get_closest_point(tomb.get_world_3d().navigation_map, each.global_position).distance_to(each.global_position) > 1.6:
			_astray[each] = _astray.get(each, 0) + 1
			if _astray[each] == 12:
				_strays.append("%s at %.1v" % [each.name, to_tomb(each.global_position)])
		else:
			_astray.erase(each)


func _on_the_lift() -> bool:
	return flat_gap(tomb.get_node("ThroneHall/Lift").global_position) < 2.2


func press(action: StringName, down := true) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = down
	Input.parse_input_event(event)


func let_go() -> void:
	for action: StringName in [&"move_forward", &"move_back", &"move_left", &"move_right", &"run", &"swing", &"guard", &"jump"]:
		if Input.is_action_pressed(action):
			press(action, false)


func to_world(at: Vector3) -> Vector3:
	return tomb.global_transform * Vector3(at.x, at.z, -at.y)


func to_tomb(at: Vector3) -> Vector3:
	var p := tomb.global_transform.affine_inverse() * at
	return Vector3(p.x, -p.z, p.y)


func here() -> String:
	return "at %.1v" % to_tomb(player.global_position)


func _stand(at: Vector3) -> void:
	player.global_position = to_world(at)
	player.velocity = Vector3.ZERO
	player.reset_physics_interpolation()


func face(at: Vector3) -> void:
	var gap: Vector3 = at - player.eyes()
	player.yaw = atan2(-gap.x, -gap.z)
	player.pitch = clampf(atan2(gap.y, Vector2(gap.x, gap.z).length()), -1.4, 1.4)


func flat_gap(at: Vector3) -> float:
	return Vector2(at.x - player.global_position.x, at.z - player.global_position.z).length()


## Walks to a point given in tomb metres, fighting anything that objects on the way.
func walk(goal_there: Vector3, close := 0.7, seconds := 60.0, brave := false) -> bool:
	var goal := to_world(goal_there)
	var path := PackedVector3Array()
	var at := 0
	var left := int(seconds * 60.0)
	var still := 0
	var last := player.global_position
	while left > 0:
		left -= 1
		if flat_gap(goal) < close and absf(goal.y - player.global_position.y) < 1.6:
			let_go()
			return true
		if not brave and _nearest_foe(12.0):
			let_go()
			await fight(40.0)
			path.clear()
		if path.is_empty() or left % 90 == 0:
			path = NavigationServer3D.map_get_path(tomb.get_world_3d().navigation_map, player.global_position, goal, true)
			at = 0
		while at < path.size() - 1 and flat_gap(path[at]) < 0.6:
			at += 1
		var next := path[at] if at < path.size() else goal
		var end := path[path.size() - 1] if not path.is_empty() else goal
		if flat_gap(next) < 0.3 or flat_gap(goal) < Vector2(end.x - goal.x, end.z - goal.z).length() + 0.3:
			next = goal  # past the edge of the known floors, like the balcony
		face(Vector3(next.x, player.eyes().y, next.z))
		if not Input.is_action_pressed(&"move_forward"):
			press(&"move_forward")
			press(&"run")
		await tick()
		still = still + 1 if player.global_position.distance_to(last) < 0.02 else 0
		last = player.global_position
		if still > 50:  # caught on something: hop and side-step
			still = 0
			press(&"jump")
			press(&"move_left" if randf() < 0.5 else &"move_right")
			for i in 24:
				await tick()
			let_go()
	let_go()
	return false


func _nearest_foe(within: float) -> Node3D:
	var best: Node3D = null
	for each: Node3D in get_nodes_in_group(&"monsters"):
		if each.state in [0, 6] or not each._hunting and each.state != 1 or not each.can_process():
			continue
		var gap: float = each.global_position.distance_to(player.global_position)
		if gap < within and (best == null or gap < best.global_position.distance_to(player.global_position)):
			best = each
	return best


## Fights until nothing nearby is hunting. Guards when a blow is coming and breaks shields.
func fight(seconds := 60.0, within := 26.0) -> bool:
	var left := int(seconds * 60.0)
	var hold := 0
	var dither := 0
	var last_foe: Node3D = null
	var route := PackedVector3Array()
	while left > 0:
		left -= 1
		dither -= 1
		var foe := _nearest_foe(within)
		if clumsy and foe != last_foe:  # it takes a moment to see who is next
			last_foe = foe
			dither = maxi(dither, 14)
		if foe == null:
			let_go()
			return true
		if foe.get("substance") != null and foe._light() < 0.5:
			let_go()
			await _light_one()
			continue
		var gap: float = flat_gap(foe.global_position) - foe.girth
		var toward: Vector3 = foe.aim_point()
		if gap > 3.0:  # walk round the furniture, not into it
			if route.is_empty() or left % 20 == 0:
				route = NavigationServer3D.map_get_path(tomb.get_world_3d().navigation_map, player.global_position, foe.global_position, true)
			while route.size() > 1 and flat_gap(route[0]) < 0.6:
				route.remove_at(0)
			if route.size() > 1:
				toward = Vector3(route[0].x, player.eyes().y, route[0].z)
		face(toward)
		var arm: Resource = player.fighter.weapon()
		var coming: bool = foe.state == 4 and foe._attack_time > foe._attack.from - 0.22 and foe._attack_time < foe._attack.to and gap < foe._attack.far + 0.6
		if clumsy and foe.state == 4:
			# Two blows in five are never seen coming; the rest are met too early to turn aside.
			if not _seen.has(foe) or foe._attack_time < _seen[foe][1]:
				_seen[foe] = [randf() < 0.6, foe._attack_time]
			_seen[foe][1] = foe._attack_time
			coming = _seen[foe][0] and foe._attack_time > foe._attack.from - 0.42 and foe._attack_time < foe._attack.to and gap < foe._attack.far + 0.8
		_want(&"guard", coming and not player.fighter.held.waiting)
		_want(&"move_forward", gap > arm.reach * 0.72)
		_want(&"run", gap > 6.0)
		_want(&"move_back", gap < 0.5)
		if hold > 0:
			hold -= 1
			if hold == 0:
				press(&"swing", false)
		elif gap < arm.reach * 0.9 and not coming and player.fighter.held.ready_for_more() and player.stamina > arm.effort and dither <= 0:
			press(&"swing")
			dither = randi_range(34, 74) if clumsy else 0
			var heavy: bool = foe.get("_shield") == true or left % 5 == 0 and player.stamina > 60.0
			hold = 34 if heavy else 3
		await tick()
	let_go()
	return _nearest_foe(within) == null


func _want(action: StringName, on: bool) -> void:
	if Input.is_action_pressed(action) != on:
		press(action, on)


## Looks at something usable and uses it.
func use(path: String, close := 1.5) -> bool:
	var thing: Node3D = tomb.get_node_or_null(path)
	if thing == null:
		return check("finds " + path, false)
	var at := to_tomb(thing.global_position)
	await walk(at, close, 40.0)
	for i in 40:
		if not is_instance_valid(thing):
			return true
		var middle: Vector3 = thing.global_position + Vector3.UP * thing.size.y * 0.5
		face(middle)
		await tick()
		if player.reach.target == thing and player.reach.prompt != "":
			press(&"use")
			await tick()
			press(&"use", false)
			await tick()
			for j in 20:
				await tick()
			if player.busy:  # a page: close it
				if not paused:
					check("the world waits while a page is open", false, path)
				press(&"use")
				await tick()
				press(&"use", false)
				await tick()
			return true
		if i % 10 == 9:
			press(&"move_forward")
			await tick()
			await tick()
			press(&"move_forward", false)
	return false


func _light_one() -> void:
	var best: Node3D = null
	for each: Node3D in get_nodes_in_group(&"monsters"):
		if each.get("substance") == null:
			continue
		for fire: Node3D in each._braziers:
			if not fire.lit and (best == null or flat_gap(fire.global_position) < flat_gap(best.global_position)):
				best = fire
	if best == null:
		return
	for i in 240:
		if best.lit:
			break
		face(best.global_position + Vector3.UP * 0.7)
		_want(&"move_forward", flat_gap(best.global_position) > 1.5)
		if flat_gap(best.global_position) < 2.2 and player.reach.target == best:
			press(&"use")
			await tick()
			press(&"use", false)
		await tick()
	let_go()


# --- the parts ------------------------------------------------------------------------------------------------


func _gate() -> void:
	for stop: Vector3 in [Vector3(0, -180, -58), Vector3(0, -134, -39), Vector3(0, -82, -19), Vector3(0, -30, 0), Vector3(2.4, -7, 0), Vector3(1.7, 0.2, 0), Vector3(1.0, 4.5, 0)]:
		var goal := to_world(stop)
		for i in 1500:
			if flat_gap(goal) < 1.0:
				break
			face(Vector3(goal.x, player.eyes().y, goal.z))
			_want(&"move_forward", true)
			_want(&"run", true)
			await tick()
	let_go()
	var at := to_tomb(player.global_position)
	check("climbs the king's stair and walks in through the door", at.y > 3.0 and absf(at.z) < 0.4, here())
	check("knows it is indoors", tomb.room == "Vestibule", tomb.room)
	check("hides the valley only once out of sight", tomb.outside[0].visible)


func _narrow() -> void:
	check("lights a fire and will wake by it", await use("Vestibule/Brazier") and tomb.get_node("Vestibule/Brazier").lit and game.has(&"last_fire"))
	await use("Vestibule/GuestBook")
	check("closes the book again", not player.busy and not paused)
	for state: bool in [true, false]:
		press(&"release_mouse")
		await tick()
		press(&"release_mouse", false)
		await tick()
		check("the world %s" % ["stands still when paused" if state else "goes on again"], paused == state)
	await walk(Vector3(0, 53, -10))
	await fight()
	check("beats the first of them", tomb.get_node_or_null("Descent/Doorman") == null or not tomb.get_node("Descent/Doorman").alive(), here())
	hurt = 0.0
	await walk(Vector3(-0.35, 59.0, -10), 0.4, 12.0)
	for i in 90:
		await tick()
	check("a crowned slab fires darts", hurt > 5.0, "%.0f points" % hurt)
	# Past the blades, waiting for each to swing clear.
	await walk(Vector3(0, 64.2, -10), 0.4, 14.0)
	for blade: String in ["Blade1", "Blade2"]:
		var arm: Node3D = tomb.get_node("NarrowWay/%s/Arm" % blade)
		for i in 400:
			await tick()
			if absf(arm.rotation.z) > 0.85:
				break
		await walk(Vector3(0, 66.7 if blade == "Blade1" else 69.6, -10), 0.35, 5.0)
	check("gets past the blades to the feast hall", to_tomb(player.global_position).y > 69.0, here())
	check("the valley is hidden this deep", not tomb.outside[0].visible)


func _kitchen() -> void:
	await walk(Vector3(-20, 90, -10))
	await walk(Vector3(-24.6, 92.5, -10))
	await fight()
	check("beats the cook", tomb.get_node_or_null("Kitchen/Cook") == null, here())
	await _pick_up("Hemlock")
	check("takes his cleaver", player.fighter.weapons.any(func(w: Resource) -> bool: return w.title == "Hemlock"), player.fighter.weapon().title)
	await walk(Vector3(-40.6, 94.5, -11.6), 0.9)
	check("burns the web", await use("Larder/Web", 1.7))
	for i in 150:
		await tick()
	await walk(Vector3(-46.5, 94.5, -13.4), 1.2)
	await fight()
	await walk(Vector3(-52, 94.5, -14), 1.5)
	await fight(150.0)
	check("beats the mother of spiders", not tomb.get_node("Nest/Mother").alive(), "%.0f left" % tomb.get_node("Nest/Mother").health)
	check("takes the queen's cup", await use("Nest/QueensCup", 1.2) and game.has(&"cup_queen"), here())
	check("opens a chest", await use("Nest/Chest", 1.4), here())
	await walk(Vector3(-8, 90, -10), 1.0, 90.0)
	check("walks back out to the hall", to_tomb(player.global_position).x > -14.0, here())


func _crypt() -> void:
	await walk(Vector3(21, 90, -10))
	for stop: Vector3 in [Vector3(28, 90, -10), Vector3(40, 90, -10), Vector3(40, 98.5, -10), Vector3(22.8, 98.4, -10), Vector3(40, 98.5, -10), Vector3(40, 81.6, -10), Vector3(27, 81.6, -10)]:
		await walk(stop, 1.0)
		await fight()
	await walk(Vector3(44.8, 86, -8.3), 1.0)
	await fight()
	var left := []
	for each: Node3D in tomb.get_node("Crypt").get_children():
		if each.is_in_group(&"monsters") and each.alive():
			left.append("%s in state %d at %.1v" % [each.name, each.state, to_tomb(each.global_position)])
	check("clears the crypt", left.is_empty(), ", ".join(left))
	await walk(Vector3(40, 74, -10))
	check("takes the maul", await use("Workshop/LastStone", 1.2) and player.fighter.weapons.any(func(w: Resource) -> bool: return w.title == "Last Stone"), here())


func _tunnel() -> void:
	_hold("Last Stone")
	await _break_wall("Workshop/Cracked", Vector3(42, 66.6, -10))
	check("breaks through the thin wall", tomb.get_node_or_null("Workshop/Cracked") == null, here())
	await walk(Vector3(36.4, 46.5, -8.2), 1.0)
	await use("WrensTunnel/Diary2")
	await walk(Vector3(30.3, 8.2, 0), 0.6)
	check("finds Wren and her spoon", await use("WrensTunnel/Wren", 1.1) and game.has(&"spoon"), here())
	await _break_wall("WrensTunnel/Cracked", Vector3(29.6, 5.0, 0))
	for goal: Vector3 in [Vector3(30.0, 2.0, 0), Vector3(30.0, -3.5, 0)]:
		for i in 200:
			if flat_gap(to_world(goal)) < 0.6:
				break
			face(to_world(goal + Vector3(0, 0, 1.66)))
			_want(&"move_forward", true)
			await tick()
	let_go()
	check("breaks out into the open air beside the gate", to_tomb(player.global_position).y < 0.0 and tomb.room == "", here())
	if OS.get_cmdline_user_args().is_empty():
		_stand(Vector3(40, 74, -9.9))


func _chapel() -> void:
	await walk(Vector3(32, 108, -10), 1.0)
	await walk(Vector3(32, 112.5, -10), 0.8)
	for i in 200:
		await tick()
	await fight(150.0)
	var priest: Node3D = tomb.get_node_or_null("Chapel/Priest")
	check("lays the priest to rest by firelight", priest == null or not priest.alive(), "" if priest == null else "%.0f left, state %d, light %.2f, %s" % [priest.health, priest.state, priest._light(), here()])
	for i in 200:
		await tick()
	check("takes the priest's cup", await use("Chapel/PriestsCup", 1.9) and game.has(&"cup_priest"), here())


func _feast() -> void:
	await walk(Vector3(8.5, 99, -10), 1.0)
	var hall := tomb.get_node("FeastHall")
	check("the guests sit still until then", hall.get_node("Feast")._guests.all(func(g: Node3D) -> bool: return g.state == 0))
	for turn: Array in [["King", 1], ["Queen", 2], ["Captain", 1], ["Priest", 2], ["Wren", 1]]:
		for i in turn[1]:
			await use("FeastHall/Cups/" + turn[0], 1.5)
	check("sets the five cups as they were left", hall.get_node("Cups")._done, here())
	for i in 420:
		await tick()
	check("the sealed door opens", hall.get_node("RoyalDoor").position.y < -14.0)
	await fight(150.0, 40.0)
	await walk(Vector3(8, 88, -10), 1.0)
	await fight(90.0, 40.0)
	await walk(Vector3(-8, 84, -10), 1.0)
	await fight(90.0, 40.0)
	var up := 0
	for guest in hall.get_node("Feast")._guests:
		if is_instance_valid(guest) and guest.alive():
			up += 1
	check("beats the whole table", up == 0, "%d left" % up)


func _shaft() -> void:
	await walk(Vector3(0, 116, -10), 1.0)
	var top := false
	for turned in range(30, 721, 30):
		var a := deg_to_rad(turned - 90.0)
		var share := turned / 720.0 * 4.0
		var whole := floorf(share)
		var z := -10.0 + 34.0 * (whole + minf((share - whole) / 0.8, 1.0)) / 4.0 if whole < 4.0 else 24.0
		top = await walk(Vector3(cos(a) * 10.3, 126.0 + sin(a) * 10.3, z), 1.1, 30.0)
		await fight(60.0, 14.0)
	check("climbs round the bell to the king's floor", top and to_tomb(player.global_position).z > 23.0, here())
	await fight(90.0)
	check("beats the captain", tomb.get_node_or_null("BellShaft/Captain") == null)
	await _pick_up("Winterkeep")
	check("takes his axe", player.fighter.weapons.any(func(w: Resource) -> bool: return w.title == "Winterkeep"))


func _court() -> void:
	await walk(Vector3(0, 108, 24), 1.0)
	for y in [104.0, 98.0, 93.0]:
		await walk(Vector3(0, y, 24), 1.0)
		await fight()
	await use("Court/KingsBook")
	check("rests at the last fire", await use("Court/Brazier") and tomb.get_node("Court/Brazier").lit, here())
	await walk(Vector3(0, 74, 24), 1.0)
	var before: float = player.max_health
	await use("Gifts/Chest", 1.4)
	for i in 60:
		await tick()
	check("opens the one gift that matters", player.max_health > before, here())


func _king() -> void:
	if player.fighter.weapons.size() > 1:
		_hold("Winterkeep")
	await walk(Vector3(0, 60, 24), 1.0)
	await walk(Vector3(0, 42, 24), 1.0)
	var king: Node3D = tomb.get_node("ThroneHall/King")
	check("the king gets up", king.state != 0)
	for i in 300:
		await tick()
	await fight(260.0, 60.0)
	check("the king is dead", not is_instance_valid(king) or not king.alive(), "" if not is_instance_valid(king) else "%.0f left" % king.health)
	for i in 1500:
		if game.has(&"king_dead"):
			break
		await tick()
	for i in 60:
		await tick()
	check("the supper is over", game.has(&"king_dead"))
	check("their shoes are gone from the door", not tomb.get_node("Vestibule/Model").find_child("Shoes").visible)
	await _pick_up("Beloved")
	check("takes the king's sword", player.fighter.weapons.any(func(w: Resource) -> bool: return w.title == "Beloved"), here())
	check("walks out onto the balcony", await walk(Vector3(0, -3.2, 24), 1.2, 40.0, true), here())
	await walk(Vector3(12.6, 19.0, 24), 0.7, 40.0, true)
	for i in 120:
		face(to_world(Vector3(13.2, 15.6, 24.8)))
		_want(&"move_forward", flat_gap(to_world(Vector3(13.2, 16.0, 24))) > 0.5)
		await tick()
	let_go()
	await use("ThroneHall/Lift/LiftLever", 2.0)
	for i in 700:
		await tick()
	check("rides the lift down to the front door", to_tomb(player.global_position).z < 1.0, here())
	for goal: Vector3 in [Vector3(10, 16, 0), Vector3(5, 16, 0), Vector3(2.7, 8, 0), Vector3(2.7, -1.5, 0), Vector3(1.0, -7, 0)]:
		for i in 260:
			if flat_gap(to_world(goal)) < 0.7:
				break
			face(to_world(goal + Vector3(0, 0, 1.66)))
			_want(&"move_forward", true)
			await tick()
	let_go()
	check("walks out of the open doors", to_tomb(player.global_position).y < 0.0, here())


# --- odds and ends ------------------------------------------------------------------------------------------------


func _hold(title: String) -> void:
	for i in player.fighter.weapons.size():
		if player.fighter.weapons[i].title == title:
			player.fighter.choose(i)


## Goes to a weapon somebody dropped, wherever that was.
func _pick_up(title: String) -> void:
	for i in 60:
		await tick()
	for thing: Node3D in tomb.find_children("*", "Area3D", true, false):
		if thing.get("weapon") != null and thing.weapon.title == title:
			if not await use(String(tomb.get_path_to(thing)), 1.2):
				print("      could not reach %s at %.1v from %s" % [title, to_tomb(thing.global_position), here()])
			return
	print("      nobody dropped ", title)


func _break_wall(path: String, from: Vector3) -> void:
	await walk(from, 0.5)
	for i in 6:
		var wall: Node3D = tomb.get_node_or_null(path)
		if wall == null:
			break
		face(wall.aim_point())
		press(&"swing")
		for j in 4:
			await tick()
		press(&"swing", false)
		for j in 80:
			await tick()
