class_name Usable
extends Area3D
## Something the player can look at and use with one key. Set `size` to the box they look at,
## standing on the node's origin.

@export var size := Vector3(0.8, 1.0, 0.8)


func _ready() -> void:
	collision_layer = Game.USABLE
	collision_mask = 0
	monitoring = false
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	shape.position.y = size.y / 2.0
	add_child(shape)


## What using it would do, or nothing if it cannot be used now.
func prompt() -> String:
	return ""


func use(_player: Player) -> void:
	pass
