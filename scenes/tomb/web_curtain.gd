class_name WebCurtain
extends Usable
## A wall of web across a passage. It burns.

const FIRE := preload("res://scenes/fire/fire.tscn")

var _burning := false

@onready var _block: CollisionShape3D = $Block/Shape
@onready var _look: Node3D = $Model


func _ready() -> void:
	size = Vector3(4.4, 3.4, 0.8)
	super()


func prompt() -> String:
	return "" if _burning else "BURN THE WEB"


func use(_player: Player) -> void:
	if _burning:
		return
	_burning = true
	Sound.play(&"web_burns", global_position + Vector3.UP)
	for i in 7:
		var fire: Fire = FIRE.instantiate()
		fire.size = randf_range(0.5, 1.1)
		fire.light_energy = 1.6 if i % 3 == 0 else 0.0
		add_child(fire)
		fire.position = Vector3(randf_range(-1.8, 1.8), randf_range(0.1, 2.4), 0.0)
	var tween := create_tween()
	tween.tween_property(_look, "scale", Vector3(1.0, 0.02, 1.0), 1.3).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	tween.tween_callback(func() -> void: _block.disabled = true)
	tween.tween_interval(0.5)
	tween.tween_callback(queue_free)
