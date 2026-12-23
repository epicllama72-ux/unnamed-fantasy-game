class_name HeldItems
extends Node3D
## The torch and sword: they sway with each step, trail behind quick turns, and the sword swings.

## The slash, as [seconds, offset in metres, rotation in degrees], eased from one to the next.
const SLASH := [
	[0.00, Vector3.ZERO, Vector3.ZERO],
	[0.17, Vector3(0.00, 0.09, 0.05), Vector3(16.0, -5.0, -17.0)],
	[0.27, Vector3(-0.15, 0.05, -0.10), Vector3(-16.0, 24.0, 34.0)],
	[0.36, Vector3(-0.26, 0.00, -0.12), Vector3(-20.0, 34.0, 66.0)],
	[0.47, Vector3(-0.27, -0.05, -0.10), Vector3(-25.0, 36.0, 74.0)],
	[0.82, Vector3.ZERO, Vector3.ZERO],
]
## Render layer for things in the player's hands, so the torch can light them more gently
## than it lights the ground.
const HELD_LAYER := 2

@export var player: Player
@export var torch_fire: PackedScene

var _lag := Vector2.ZERO
var _last_look := Vector2.ZERO
var _breath := 0.0
var _slash := -1.0
var _rest := {}

@onready var _sword: Node3D = $Arms.find_child("SwordArm")
@onready var _torch: Node3D = $Arms.find_child("TorchArm")


func _ready() -> void:
	for part: MeshInstance3D in $Arms.find_children("*", "MeshInstance3D", true, false):
		part.layers = 1 << (HELD_LAYER - 1)
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		part.set_instance_shader_parameter("held", 1.0)
	_rest = {_sword: _sword.transform, _torch: _torch.transform}
	var fire: Fire = torch_fire.instantiate()
	fire.held = true
	fire.size = 0.20
	fire.light_energy = 1.9
	fire.light_range = 13.0
	_torch.find_child("Flame").add_child(fire)
	fire.get_node("Light").light_cull_mask = 1
	_last_look = Vector2(player.yaw, player.pitch)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		return  # this click only grabs the mouse
	if event.is_action_pressed("swing"):
		swing()


func swing() -> void:
	if _slash < 0.0 or _slash > 0.55:
		_slash = 0.0


func _process(delta: float) -> void:
	var look := Vector2(player.yaw, player.pitch)
	var turned := Vector2(wrapf(look.x - _last_look.x, -PI, PI), look.y - _last_look.y)
	_last_look = look
	_lag = (_lag + turned * 0.35).limit_length(0.16)
	_lag = _lag.lerp(Vector2.ZERO, 1.0 - exp(-9.0 * delta))
	_breath += delta

	var step := player.stride * PI
	var effort := player.effort
	var swell := sin(_breath * 1.5) * 0.0022
	var drift := Vector3(-_lag.x * 0.12, -_lag.y * 0.10 + swell, 0.0)
	var tilt := Vector3(_lag.y * 0.25, _lag.x * 0.35, 0.0)

	var left := Vector3(sin(step) * 0.012, absf(cos(step)) * -0.020, 0.0) * effort
	var right := Vector3(sin(step) * 0.016, absf(cos(step + 0.5)) * -0.024, sin(step) * 0.010) * effort
	# Running drops both arms a little and lets the sword tip fall forward.
	var hurry := smoothstep(0.55, 1.0, effort)
	_pose(_torch, drift + left + Vector3(0.0, -0.012, 0.0) * hurry, tilt + Vector3(0.0, 0.0, sin(step) * 0.02 * effort))
	var slash := _slash_pose(delta)
	_pose(_sword, drift * 1.15 + right + Vector3(0.0, -0.022, 0.0) * hurry + slash[0],
			tilt + Vector3(-0.10 * hurry, 0.0, cos(step) * 0.015 * effort) + slash[1])


func _pose(arm: Node3D, offset: Vector3, turn: Vector3) -> void:
	var rest: Transform3D = _rest[arm]
	arm.transform = Transform3D(Basis.from_euler(turn) * rest.basis, rest.origin + offset)


func _slash_pose(delta: float) -> Array:
	if _slash < 0.0:
		return [Vector3.ZERO, Vector3.ZERO]
	_slash += delta
	for k in range(1, SLASH.size()):
		var a: Array = SLASH[k - 1]
		var b: Array = SLASH[k]
		if _slash < b[0]:
			var t := smoothstep(0.0, 1.0, (_slash - a[0]) / (b[0] - a[0]))
			var angle: Vector3 = a[2].lerp(b[2], t)
			return [a[1].lerp(b[1], t), Vector3(deg_to_rad(angle.x), deg_to_rad(angle.y), deg_to_rad(angle.z))]
	_slash = -1.0
	return [Vector3.ZERO, Vector3.ZERO]
