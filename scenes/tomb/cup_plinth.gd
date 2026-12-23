class_name CupPlinth
extends Usable
## One of the five plinths before the sealed door. Its cup stands or lies mouth down.

signal turned

## Whose place it is, for the prompts.
@export var whose := "THE KING'S"
## The cup has to be found first, if this names it.
@export var needs := &""
@export var standing := true
@export var should_stand := false

var there := true

@onready var _cup: Node3D = $Cup


func _ready() -> void:
	size = Vector3(1.0, 1.9, 1.0)
	super()
	there = needs == &""
	_cup.visible = there
	_settle(0.0)


func right() -> bool:
	return there and standing == should_stand


func prompt() -> String:
	if not there:
		return "SET DOWN %s CUP" % whose if Game.has(needs) else "%s CUP IS MISSING" % whose
	return "TURN %s CUP %s" % [whose, "DOWN" if standing else "UP"]


func use(_player: Player) -> void:
	if not there:
		if not Game.has(needs):
			Game.noticed.emit("ONLY A RING IN THE DUST")
			return
		there = true
		_cup.visible = true
	else:
		standing = not standing
	Sound.play(&"cup", global_position + Vector3.UP)
	_settle(0.25)
	turned.emit()


func _settle(seconds: float) -> void:
	var goal := Vector3(0.0, 0.0, 0.0) if standing else Vector3(PI, 0.0, 0.0)
	var high := 1.04 if standing else 1.04 + 0.47
	if seconds <= 0.0:
		_cup.rotation = goal
		_cup.position.y = high
		return
	var tween := create_tween().set_parallel()
	tween.tween_property(_cup, "rotation", goal, seconds)
	tween.tween_property(_cup, "position:y", high, seconds)
