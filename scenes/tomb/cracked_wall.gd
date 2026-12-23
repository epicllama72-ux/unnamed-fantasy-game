class_name CrackedWall
extends StaticBody3D
## Loose stones where a wall was. The right weapon brings them down.

signal broken

const STONE := preload("res://assets/materials/tomb_stone.tres")

@export var wide := 2.2
@export var tall := 2.8

var _nudged := 0


func _ready() -> void:
	collision_layer = Game.WORLD | Game.BREAKABLE
	collision_mask = 0


func aim_point() -> Vector3:
	return global_position + Vector3.UP * minf(1.4, tall * 0.5)


func take_hit(hit: Hit) -> void:
	if hit.weapon == null or not hit.weapon.breaks_walls:
		Sound.play(&"block", hit.point)
		if _nudged < 2:
			_nudged += 1
			Game.noticed.emit("THE STONES SHIFT, BUT THIS WILL NOT MOVE THEM")
		return
	Sound.play(&"wall_breaks", aim_point(), 3.0)
	Game.shake(0.6, global_position)
	var push := hit.push.normalized() * 3.4
	for i in 26:
		var stone := RigidBody3D.new()
		stone.collision_layer = 0
		stone.collision_mask = Game.WORLD
		var side := randf_range(0.18, 0.46)
		var box := BoxMesh.new()
		box.size = Vector3(side * 1.4, side, side * 0.9)
		box.material = STONE
		var look := MeshInstance3D.new()
		look.mesh = box
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		shape.shape.size = box.size * 0.9
		stone.add_child(look)
		stone.add_child(shape)
		get_parent().add_child(stone)
		stone.global_transform = global_transform * Transform3D(Basis(), Vector3(randf_range(-0.5, 0.5) * wide, randf_range(0.1, 1.0) * tall, 0.0))
		stone.linear_velocity = push * randf_range(0.3, 1.1) + Vector3(randf() - 0.5, randf() * 1.6, randf() - 0.5) * 1.8
		stone.angular_velocity = Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5) * 7.0
		var settle := stone.create_tween()
		settle.tween_interval(6.0)
		settle.tween_property(stone, "freeze", true, 0.0)
	broken.emit()
	queue_free()
