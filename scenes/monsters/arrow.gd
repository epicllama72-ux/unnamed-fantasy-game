class_name Arrow
extends Node3D
## Flies straight, sticks in whatever it meets. Also used for the darts in the walls.

const LOOK := preload("res://assets/models/arrow.glb")
const SPEED := 24.0

var _way := Vector3.FORWARD
var _damage := 10.0
var _owner: Node3D
var _life := 4.0
var _stuck := false


static func loose(from: Node3D, at: Vector3, way: Vector3, damage: float) -> void:
	var arrow := Arrow.new()
	arrow._way = way
	arrow._damage = damage
	arrow._owner = from
	arrow.add_child(LOOK.instantiate())
	from.get_tree().current_scene.add_child(arrow) if from.get_tree().current_scene else from.get_tree().root.add_child(arrow)
	arrow.global_position = at
	arrow.look_at(at + way, Vector3.UP if absf(way.y) < 0.98 else Vector3.RIGHT)
	arrow.reset_physics_interpolation()


func _physics_process(delta: float) -> void:
	_life -= delta
	if _life <= 0.0:
		queue_free()
	if _stuck:
		return
	var step := _way * SPEED * delta
	var ray := PhysicsRayQueryParameters3D.create(global_position, global_position + step * 1.2, Game.WORLD | Game.PLAYER)
	var met := get_world_3d().direct_space_state.intersect_ray(ray)
	if met.is_empty():
		global_position += step
		return
	if met.collider is Player:
		var hit := Hit.by(_owner if is_instance_valid(_owner) else self, _damage, met.position, _way * 3.0)
		met.collider.take_hit(hit)
		queue_free()
		return
	Sound.play(&"arrow_hit", met.position)
	global_position = met.position - _way * 0.12
	_stuck = true
	_life = 12.0
