class_name Trigger
extends Area3D
## Notices the player passing, once: to wake something, or to put a thought on the screen.

signal passed

@export var size := Vector3(4, 3, 1)
@export var notice := ""
## For places worth a name.
@export var title := ""
@export var lines := ""
@export var wakes: Array[NodePath] = []


func _ready() -> void:
	collision_layer = 0
	collision_mask = Game.PLAYER
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	shape.position.y = size.y / 2.0
	add_child(shape)
	body_entered.connect(_on_entered)


func _on_entered(_body: Node3D) -> void:
	for path in wakes:
		var sleeper := get_node_or_null(path) as Monster
		if sleeper:
			sleeper.alert()
	if Game.mark(StringName("passed_" + String(name))):
		if title != "":
			Game.announced.emit(title, lines)
			Sound.play(&"discovery")
		if notice != "":
			Game.noticed.emit(notice)
		passed.emit()
