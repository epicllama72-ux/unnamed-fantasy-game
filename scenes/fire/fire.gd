@tool
class_name Fire
extends Node3D
## A flame with sparks and a flickering light. `size` is its height in metres.

@export var size := 0.9:
	set(value):
		size = value
		if is_node_ready():
			_apply_size()
@export var light_energy := 3.2
@export var light_range := 15.0
## Drawn over the rest of the world, for a torch in the player's hand.
@export var held := false

var _noise := FastNoiseLite.new()
var _time := 0.0

@onready var _flame: MeshInstance3D = $Flame
@onready var _light: OmniLight3D = $Light
@onready var _sparks: CPUParticles3D = $Sparks


func _ready() -> void:
	_noise.frequency = 0.9
	_time = randf() * 100.0
	_flame.set_instance_shader_parameter("seed", randf() * 10.0)
	_flame.set_instance_shader_parameter("held", 1.0 if held else 0.0)
	_light.omni_range = light_range
	_apply_size()


func _apply_size() -> void:
	_flame.scale = Vector3(size * 0.72, size, size * 0.72)
	_light.position.y = size * 0.45
	_sparks.position.y = size * 0.25
	_sparks.emission_sphere_radius = size * 0.18
	_sparks.initial_velocity_min = size * 0.9
	_sparks.initial_velocity_max = size * 2.4
	_sparks.gravity = Vector3(0.0, size * 1.1, 0.0)
	_sparks.scale_amount_min = size * 0.024
	_sparks.scale_amount_max = size * 0.046


func _process(delta: float) -> void:
	_time += delta * 6.0
	_light.light_energy = light_energy * (0.88 + 0.24 * _noise.get_noise_1d(_time))
