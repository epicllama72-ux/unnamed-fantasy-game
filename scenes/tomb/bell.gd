class_name SupperBell
extends Node3D
## The bell that called them to supper, and still does.

var _swing := 0.0
var _clock := 0.0

@onready var _look: Node3D = $Model


## Rings it `times`, a couple of seconds apart. Await it to know when the last stroke has landed.
func toll(times := 3) -> void:
	for i in times:
		_swing = 1.0
		_clock = 0.0
		Sound.play(&"bell", global_position, 4.0)
		Game.shake(0.28)
		await get_tree().create_timer(2.3, false).timeout


func _process(delta: float) -> void:
	_clock += delta
	_swing = maxf(0.0, _swing - delta * 0.12)
	_look.rotation.x = sin(_clock * 1.9) * 0.10 * _swing
