class_name Lever
extends Usable
## Pulls something else: calls `go()` on `works`.

@export var works: Node

@onready var _arm: Node3D = $Arm


func _ready() -> void:
	size = Vector3(0.6, 0.9, 0.6)
	super()


func prompt() -> String:
	return works.prompt() if works.has_method("prompt") else "PULL THE LEVER"


func use(player: Player) -> void:
	Sound.play(&"lever", global_position)
	var tween := create_tween()
	tween.tween_property(_arm, "rotation:x", _arm.rotation.x + 0.9, 0.16)
	tween.tween_property(_arm, "rotation:x", _arm.rotation.x, 0.7)
	works.go(player)
