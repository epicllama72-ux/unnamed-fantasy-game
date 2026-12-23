class_name WebSpit
extends Node3D
## A gob of wet silk. Hurts little, but slows whoever it hits.

const SILK := preload("res://assets/materials/silk.tres")
const SPEED := 13.0

var _velocity := Vector3.ZERO
var _damage := 4.0
var _owner: Node3D
var _life := 3.0


static func spit(from: Node3D, at: Vector3, way: Vector3, damage: float) -> void:
	var gob := WebSpit.new()
	gob._velocity = way * SPEED + Vector3.UP * 1.6
	gob._damage = damage
	gob._owner = from
	var ball := SphereMesh.new()
	ball.radius = 0.22
	ball.height = 0.36
	ball.radial_segments = 7
	ball.rings = 4
	ball.material = SILK
	var look := MeshInstance3D.new()
	look.mesh = ball
	gob.add_child(look)
	var tree := from.get_tree()
	(tree.current_scene if tree.current_scene else tree.root).add_child(gob)
	gob.global_position = at
	gob.reset_physics_interpolation()
	Sound.play(&"spit", at)


func _physics_process(delta: float) -> void:
	_life -= delta
	_velocity.y -= 5.0 * delta
	var step := _velocity * delta
	var ray := PhysicsRayQueryParameters3D.create(global_position, global_position + step * 1.3, Game.WORLD | Game.PLAYER)
	var met := get_world_3d().direct_space_state.intersect_ray(ray)
	if met.is_empty() and _life > 0.0:
		global_position += step
		return
	if not met.is_empty() and met.collider is Player:
		var hit := Hit.by(_owner if is_instance_valid(_owner) else self, _damage, met.position)
		if Game.player.take_hit(hit) and not Game.player.fighter.guarding:
			Game.player.hampered = 3.0
			Game.noticed.emit("WEB CLINGS TO YOUR LEGS")
	Sound.play(&"splat", global_position)
	queue_free()
