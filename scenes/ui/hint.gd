extends Label
## What to press. Asks for a click first; then lists the controls, which fade once the
## player has walked a little.

@export var player: Player
@export var fade_after := 9.0
@export_multiline var controls := ""

var _start: Vector3


func _ready() -> void:
	_start = player.global_position


func _process(delta: float) -> void:
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		text = controls
	if player.global_position.distance_to(_start) > fade_after:
		modulate.a -= delta * 0.7
		if modulate.a <= 0.0:
			queue_free()
