@tool
class_name Glow
extends OmniLight3D
## The light of a few candles: cold ones by default.

@export var warm := false
@export var strength := 1.0

var _offset := 0.0


func _ready() -> void:
	_offset = randf() * 100.0
	light_color = Color(1.0, 0.66, 0.32) if warm else Color(0.36, 0.95, 0.84)
	light_specular = 0.0
	distance_fade_enabled = true
	distance_fade_begin = 34.0
	distance_fade_length = 8.0


func _process(_delta: float) -> void:
	var t := Time.get_ticks_msec() * 0.001 + _offset
	light_energy = strength * (0.90 + 0.10 * sin(t * 5.3) * sin(t * 3.1 + _offset))
