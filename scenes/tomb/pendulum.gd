class_name Pendulum
extends Node3D
## A blade swinging across a passage. Hangs from this node.

@export var beat := 2.6
@export var offset := 0.0
@export var widest := 64.0
@export var damage := 26.0

var _clock := 0.0
var _side := 1.0
var _bitten := 0.0

@onready var _arm: Node3D = $Arm


func _ready() -> void:
	_clock = offset


func _physics_process(delta: float) -> void:
	_clock += delta
	_bitten -= delta
	var angle := deg_to_rad(widest) * sin(_clock * TAU / beat)
	_arm.rotation.z = angle
	var side := signf(angle)
	if side != _side:
		_side = side
		Sound.play(&"blade", global_position + Vector3.DOWN * 3.0, -3.0)
	if Game.player == null or _bitten > 0.0:
		return
	# The blade is thin: near its plane, and within its arc.
	var at := _arm.global_transform.affine_inverse() * (Game.player.global_position + Vector3.UP * 0.9)
	if absf(at.z) < 0.48 and Vector2(at.x, at.y + 2.75).length() < 1.05:
		_bitten = 0.9
		var way := global_basis.z.normalized() * (1.0 if (Game.player.global_position - global_position).dot(global_basis.z) > 0.0 else -1.0)
		Game.player.take_hit(Hit.by(null, damage, Game.player.eyes(), way * 11.0 + Vector3.UP * 2.0))
		Sound.play(&"hit_blade", Game.player.eyes())
