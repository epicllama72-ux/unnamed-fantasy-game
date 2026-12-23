class_name Fighter
extends Node
## The fighting half of the player: swings, guards, and carries the weapons that have been found.

signal weapon_changed(weapon: Weapon)

enum Answer { STRUCK, BLOCKED, PARRIED }

## Hold the button this long and the blow becomes a heavy one.
const HEAVY_AFTER := 0.42
const HEAVY_EFFORT := 1.9
const HEAVY_DAMAGE := 2.1
## A guard raised within this long of a blow turns it aside completely.
const PARRY_WINDOW := 0.24

@export var player: Player
@export var held: HeldItems
@export var weapons: Array[Weapon] = []

var current := 0
var guarding := false

var _guard_age := 0.0
var _chain := 0
var _held_for := 0.0
var _heavy := false
var _struck := {}
var _queued := false
var _since_swing := 9.0


func weapon() -> Weapon:
	return weapons[current]


func _unhandled_input(event: InputEvent) -> void:
	if player.busy or player.dead:
		return
	if event is InputEventMouseButton and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		return  # this click only grabs the mouse
	if event.is_action_pressed("swing"):
		attack()
	elif event.is_action_pressed("next_weapon"):
		choose(current + 1)
	elif event.is_action_pressed("previous_weapon"):
		choose(current - 1)
	else:
		for i in 6:
			if event.is_action_pressed("weapon_%d" % (i + 1)) and i < weapons.size():
				choose(i)


## Starts a swing, or remembers to once the present one allows.
func attack() -> void:
	if guarding:
		return
	if not held.ready_for_more():
		_queued = true
		return
	var arm := weapon()
	if player.stamina < arm.effort * 0.5:
		Game.noticed.emit("OUT OF BREATH")
		return
	if _since_swing > 0.55:
		_chain = 0
	_heavy = false
	_held_for = 0.0
	_struck.clear()
	_queued = false
	held.swing(arm.moves[_chain % arm.moves.size()], arm.speed)
	_chain += 1


func choose(index: int) -> void:
	index = wrapi(index, 0, weapons.size())
	if index == current:
		return
	current = index
	held.switch_to(weapon().model)
	weapon_changed.emit(weapon())
	Sound.play(&"draw", player.eyes(), -8.0)


## Adds a weapon to the belt and puts it in the hand.
func take(found: Weapon) -> void:
	if found in weapons:
		return
	weapons.append(found)
	choose(weapons.size() - 1)


## Slower while swinging or guarding, so a fight is not a foot race.
func footwork() -> float:
	if guarding:
		return 0.55
	return 0.72 if held.swinging() else 1.0


func _physics_process(delta: float) -> void:
	var able := not (player.busy or player.dead)
	_guard(delta, able)
	_since_swing = 0.0 if held.swinging() else _since_swing + delta
	if not held.swinging():
		return
	if held.waiting:
		_held_for += delta
		var pressing := able and Input.is_action_pressed("swing")
		if held.drawn_back():
			if not _heavy and _held_for >= HEAVY_AFTER and pressing and player.stamina > weapon().effort:
				_heavy = true
				# The wind-up of the heavy swing takes over from wherever the light one was held.
				held.move = weapon().heavy_move
				held.swing_time = minf(held.swing_time, HeldItems.MOVES[held.move].hold)
			if not pressing or _held_for > 2.2:
				_let_go()
		elif not pressing and not _heavy:
			held.waiting = false
			_let_go()
	if held.in_strike():
		_sweep()
	if _queued and held.ready_for_more():
		attack()


func _let_go() -> void:
	held.waiting = false
	var arm := weapon()
	player.spend(arm.effort * (HEAVY_EFFORT if _heavy else 1.0))
	Sound.play(arm.whoosh, player.eyes(), -4.0 if _heavy else -9.0)


# Finds everything in front that this swing can reach and has not already met.
func _sweep() -> void:
	var arm := weapon()
	var eye := player.eyes()
	var ahead := player.facing()
	var reach := arm.reach * (1.12 if _heavy else 1.0)
	var ball := SphereShape3D.new()
	ball.radius = reach
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.transform = Transform3D(Basis(), eye - Vector3.UP * 0.35)
	query.collision_mask = Game.MONSTERS | Game.BREAKABLE
	query.collide_with_areas = true
	var space := player.get_world_3d().direct_space_state
	for found: Dictionary in space.intersect_shape(query, 24):
		var target: Node3D = found.collider
		if _struck.has(target) or not target.has_method("take_hit"):
			continue
		var middle: Vector3 = target.aim_point() if target.has_method("aim_point") else target.global_position + Vector3.UP * 0.9
		var toward := middle - eye
		var flat := Vector3(toward.x, 0.0, toward.z)
		var near: float = target.get("girth") if target.get("girth") != null else 0.4
		if flat.length() > near + 0.5 and rad_to_deg(Vector3(ahead.x, 0.0, ahead.z).angle_to(flat)) > arm.arc * 0.5:
			continue
		if toward.length() - near > reach:
			continue
		var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(eye, middle, Game.WORLD))
		if not wall.is_empty() and wall.collider != target and wall.position.distance_to(eye) < toward.length() - near - 0.15:
			continue
		_struck[target] = true
		_land_on(target, middle - toward.normalized() * near)
	if arm.throws_fire and _heavy and not _struck.has(self):
		_struck[self] = true
		GhostWave.throw(player, eye - Vector3.UP * 0.7, Vector3(ahead.x, 0.0, ahead.z).normalized(), arm.damage * 1.4)


func _land_on(target: Node3D, at: Vector3) -> void:
	var arm := weapon()
	var hit := Hit.by(player, arm.damage * (HEAVY_DAMAGE if _heavy else 1.0) * randf_range(0.92, 1.08), at)
	hit.weapon = arm
	hit.heavy = _heavy
	var ahead := player.facing()
	hit.push = Vector3(ahead.x, 0.12, ahead.z).normalized() * arm.push * (1.7 if _heavy else 1.0)
	target.take_hit(hit)
	Game.hold_breath(0.085 if _heavy else 0.045)
	player.trauma = minf(1.0, player.trauma + (0.32 if _heavy else 0.14))


# --- guarding -------------------------------------------------------------------------------------


func _guard(delta: float, able: bool) -> void:
	var want := able and Input.is_action_pressed("guard")
	if want and not guarding and held.ready_for_more():
		guarding = true
		held.swing_time = -1.0
		held.waiting = false
		_guard_age = 0.0
	elif not want:
		guarding = false
	_guard_age += delta
	held.guard = move_toward(held.guard, 1.0 if guarding else 0.0, delta * 8.0)


## What a raised guard makes of a blow.
func meet(hit: Hit) -> Answer:
	if not guarding or hit.from == null:
		return Answer.STRUCK
	var toward := hit.from.global_position - player.global_position
	var ahead := player.facing()
	if absf(Vector2(ahead.x, ahead.z).angle_to(Vector2(toward.x, toward.z))) > deg_to_rad(65.0):
		return Answer.STRUCK
	held.jolt(1.0)
	if _guard_age < PARRY_WINDOW:
		Sound.play(&"parry", player.eyes())
		Game.hold_breath(0.10)
		return Answer.PARRIED
	player.spend(hit.damage * (1.5 if hit.heavy else 0.9))
	if player.stamina <= 0.0:
		guarding = false
		Sound.play(&"guard_break", player.eyes())
		return Answer.STRUCK
	Sound.play(&"block", player.eyes())
	return Answer.BLOCKED
