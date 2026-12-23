extends Node
## What has happened so far, and the one place that announces it. The screen, the sound and the
## tomb all listen here, so nothing else needs to know about them.

## A place found or a thing picked up: a large title over a line or two.
signal announced(title: String, lines: String)
## Something quietly noticed, shown at the foot of the screen.
signal noticed(text: String)
## A page to read, until the player closes it.
signal opened(title: String, text: String)
## The king has a bar of his own. An empty name hides it.
signal boss_changed(title: String, share: float)
signal king_died

const WORLD := 1
const PLAYER := 2
const MONSTERS := 4
const USABLE := 8
const BREAKABLE := 16
## The highest edge anybody can step over without jumping, in metres.
const STEP := 0.34

var player: Player
## Things carried and things done: cups, keys, who has been met.
var done := {}
## How many monsters are trying to kill the player right now.
var hunters := 0
## How many are in the middle of a blow, so a crowd takes turns.
var striking := 0

var _pause_until := 0


func has(what: StringName) -> bool:
	return done.has(what)


func mark(what: StringName) -> bool:
	if done.has(what):
		return false
	done[what] = true
	return true


func in_danger() -> bool:
	return hunters > 0


## Whether a body has just gone through a wall or a floor since it was at `before`. Moving by
## itself it never can, but one squeezed between a wall and something big may be pushed.
func went_through(body: CharacterBody3D, before: Vector3) -> bool:
	if body.get_platform_velocity() != Vector3.ZERO:
		return false  # carried along by the lift
	var ray := PhysicsRayQueryParameters3D.create(before + Vector3.UP * 0.9, body.global_position + Vector3.UP * 0.15, WORLD)
	return not body.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()


## Lifts a body over a low edge it has caught on, as a foot would find a step. `way` is how far it
## meant to go this tick. Returns how high it was lifted.
func step_up(body: CharacterBody3D, way: Vector3, went: Vector3) -> float:
	way.y = 0.0
	went.y = 0.0
	if way.length() < 0.01 or not body.is_on_wall() or went.dot(way) > way.length_squared() * 0.4:
		return 0.0
	var here := body.global_transform
	var up := Vector3.UP * STEP
	var ahead := way.normalized() * maxf(way.length(), 0.08)
	if body.test_move(here, up) or body.test_move(here.translated(up), ahead):
		return 0.0  # no room above, or it is a wall after all
	var landing := KinematicCollision3D.new()
	if not body.test_move(here.translated(up + ahead), -up, landing) or landing.get_normal().y < 0.72:
		return 0.0
	var to := here.origin + up + ahead + landing.get_travel()
	var rise := to.y - here.origin.y
	if rise < 0.02:
		return 0.0
	body.global_position = to
	return rise


## Holds the world still for a blink, so a blow feels like it met something.
func hold_breath(seconds: float) -> void:
	var until := Time.get_ticks_msec() + int(seconds * 1000.0)
	if until <= _pause_until:
		return
	_pause_until = until
	Engine.time_scale = 0.06


func _process(_delta: float) -> void:
	if Engine.time_scale < 1.0 and Time.get_ticks_msec() >= _pause_until:
		Engine.time_scale = 1.0


func shake(amount: float, at := Vector3.INF) -> void:
	if player == null:
		return
	if at != Vector3.INF:
		amount *= clampf(1.0 - player.global_position.distance_to(at) / 24.0, 0.0, 1.0)
	player.trauma = minf(1.0, player.trauma + amount)
