class_name Reach
extends Node
## What the player is looking at, or near enough, and close enough to use.

const FAR := 2.7
## How far from the middle of the view the edge of a thing may be, in degrees.
const SLACK := 9.0

@export var player: Player

var target: Usable
var prompt := ""

var _around := PhysicsShapeQueryParameters3D.new()


func _ready() -> void:
	var ball := SphereShape3D.new()
	ball.radius = FAR
	_around.shape = ball
	_around.collision_mask = Game.USABLE
	_around.collide_with_areas = true
	_around.collide_with_bodies = false


func _physics_process(_delta: float) -> void:
	target = null if player.busy or player.dead else _find()
	prompt = target.prompt() if target else ""


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("use") and not player.busy and not player.dead and target and target.prompt() != "":
		target.use(player)


func _find() -> Usable:
	var eye := player.eyes()
	var ahead := player.facing()
	var space := player.get_world_3d().direct_space_state
	var ray := PhysicsRayQueryParameters3D.create(eye, eye + ahead * FAR, Game.WORLD | Game.USABLE)
	ray.collide_with_areas = true
	var met := space.intersect_ray(ray)
	if not met.is_empty() and met.collider is Usable and met.collider.prompt() != "":
		return met.collider
	# Nothing straight ahead, so take whatever is least far off it.
	var best: Usable = null
	var least := deg_to_rad(SLACK)
	_around.transform.origin = eye
	for found: Dictionary in space.intersect_shape(_around, 16):
		var thing := found.collider as Usable
		if thing == null or thing.prompt() == "":
			continue
		var middle := thing.global_position + Vector3.UP * thing.size.y * 0.5
		var gap := eye.distance_to(middle)
		var off := ahead.angle_to(middle - eye) - atan(minf(thing.size.x, thing.size.y) * 0.5 / maxf(gap, 0.3))
		if off < least and _in_sight(space, eye, middle, thing.size.length() * 0.5):
			least = off
			best = thing
	return best


# Whether anything solid stands between, not counting the thing itself.
func _in_sight(space: PhysicsDirectSpaceState3D, eye: Vector3, middle: Vector3, bulk: float) -> bool:
	var met := space.intersect_ray(PhysicsRayQueryParameters3D.create(eye, middle, Game.WORLD))
	return met.is_empty() or met.position.distance_to(middle) < bulk
