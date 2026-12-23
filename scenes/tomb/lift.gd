class_name KingsLift
extends AnimatableBody3D
## The king's way out: a bronze floor that sinks from the throne room to the front door.

signal arrived

## How far down the bottom is, in metres.
@export var drop := 24.0
@export var speed := 3.6
@export var grille: Node3D

var _low := false
var _moving := false
var _top := Vector3.ZERO


func _ready() -> void:
	_top = position
	sync_to_physics = true


func go(_player: Player = null) -> void:
	if _moving:
		return
	_moving = true
	_low = not _low
	Sound.play(&"lift", global_position)
	var tween := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	tween.tween_property(self, "position", _top - Vector3.UP * (drop if _low else 0.0), drop / speed).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	await tween.finished
	_moving = false
	Sound.play(&"slab", global_position)
	if _low and grille and grille.position.y < 1.0:
		Sound.play(&"grille", grille.global_position)
		create_tween().tween_property(grille, "position:y", grille.position.y + 3.4, 2.0)
	arrived.emit()


func prompt() -> String:
	return "" if _moving else "PULL THE LEVER"
