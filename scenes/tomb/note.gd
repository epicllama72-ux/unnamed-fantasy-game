class_name Note
extends Usable
## Words somebody left. They stay where they are, to be read again.

@export var title := ""
@export_multiline var text := ""
@export var model: PackedScene
@export var pose := Vector3.ZERO
@export var verb := "READ"


func _ready() -> void:
	size = Vector3(0.7, 0.5, 0.7) if size == Vector3(0.8, 1.0, 0.8) else size
	super()
	if model:
		var look := model.instantiate() as Node3D
		look.rotation_degrees = pose
		add_child(look)


func prompt() -> String:
	return verb


func use(_player: Player) -> void:
	Sound.play(&"page", global_position)
	Game.opened.emit(title, text)
