class_name PressureSlab
extends Area3D
## A crowned slab in the floor. Step on it and the smiling faces on either side spit darts.

## Where the darts come from, each a marker whose -z is the way they fly.
@export var mouths: Array[NodePath] = []
@export var damage := 9.0

var _down := false

@onready var _look: Node3D = $Model


func _ready() -> void:
	collision_layer = 0
	collision_mask = Game.PLAYER | Game.MONSTERS
	body_entered.connect(_pressed)


func _pressed(_body: Node3D) -> void:
	if _down:
		return
	_down = true
	Sound.play(&"slab", global_position)
	create_tween().tween_property(_look, "position:y", -0.055, 0.10)
	await get_tree().create_timer(0.32, false).timeout
	for path in mouths:
		var mouth: Node3D = get_node(path)
		var way := -mouth.global_basis.z.normalized()
		for fan: float in [-0.30, 0.0, 0.30]:
			var turned := way.rotated(Vector3.UP, fan + randf_range(-0.05, 0.05))
			Arrow.loose(self, mouth.global_position + Vector3.UP * randf_range(-0.12, 0.12), turned, damage)
	Sound.play(&"darts", global_position)
	await get_tree().create_timer(3.5, false).timeout
	create_tween().tween_property(_look, "position:y", 0.0, 0.8)
	await get_tree().create_timer(0.8, false).timeout
	_down = false
	if not get_overlapping_bodies().is_empty():
		_pressed(null)
