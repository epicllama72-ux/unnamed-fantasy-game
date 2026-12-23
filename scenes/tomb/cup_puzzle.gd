class_name CupPuzzle
extends Node3D
## Five cups before a sealed door. Set each as it was left that night: turned down if it was
## drunk, standing if it was not.

signal solved

@export var door: Node3D
## The door's height, and so how far it has to sink.
@export var door_height := 7.7

var _done := false


func _ready() -> void:
	for plinth: CupPlinth in find_children("*", "CupPlinth", false):
		plinth.turned.connect(_check)


func _check() -> void:
	if _done:
		return
	for plinth: CupPlinth in find_children("*", "CupPlinth", false):
		if not plinth.right():
			return
	_done = true
	await get_tree().create_timer(0.6, false).timeout
	Sound.play(&"stone_door", door.global_position, 3.0)
	Game.shake(0.45, door.global_position)
	create_tween().tween_property(door, "position:y", door.position.y - door_height, 5.5).set_trans(Tween.TRANS_SINE)
	await get_tree().create_timer(2.2, false).timeout
	solved.emit()
