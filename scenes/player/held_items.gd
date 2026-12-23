class_name HeldItems
extends Node3D
## The torch and whatever is in the right hand: they sway with each step and trail behind quick
## turns, and the weapon swings, guards and changes.

## Every swing, as [seconds, offset in metres, rotation in degrees], eased from one to the next.
## `hold` is when the arm is drawn back and can wait there; it can hurt between `from` and `to`,
## and the next swing may follow after `next`.
const MOVES := {
	&"slash": {"hold": 0.17, "from": 0.23, "to": 0.36, "next": 0.46, "keys": [
		[0.00, Vector3.ZERO, Vector3.ZERO],
		[0.17, Vector3(0.00, 0.09, 0.05), Vector3(16.0, -5.0, -17.0)],
		[0.27, Vector3(-0.15, 0.05, -0.10), Vector3(-16.0, 24.0, 34.0)],
		[0.36, Vector3(-0.26, 0.00, -0.12), Vector3(-20.0, 34.0, 66.0)],
		[0.47, Vector3(-0.27, -0.05, -0.10), Vector3(-25.0, 36.0, 74.0)],
		[0.82, Vector3.ZERO, Vector3.ZERO]]},
	&"back": {"hold": 0.16, "from": 0.21, "to": 0.34, "next": 0.44, "keys": [
		[0.00, Vector3.ZERO, Vector3.ZERO],
		[0.16, Vector3(-0.25, 0.03, -0.06), Vector3(-6.0, 34.0, 58.0)],
		[0.25, Vector3(-0.10, 0.06, -0.13), Vector3(-22.0, 10.0, 12.0)],
		[0.34, Vector3(0.05, 0.01, -0.10), Vector3(-24.0, -16.0, -34.0)],
		[0.45, Vector3(0.08, -0.05, -0.06), Vector3(-20.0, -22.0, -46.0)],
		[0.80, Vector3.ZERO, Vector3.ZERO]]},
	&"thrust": {"hold": 0.18, "from": 0.23, "to": 0.33, "next": 0.44, "keys": [
		[0.00, Vector3.ZERO, Vector3.ZERO],
		[0.18, Vector3(0.00, 0.01, 0.13), Vector3(-22.0, -6.0, -6.0)],
		[0.27, Vector3(-0.17, 0.07, -0.30), Vector3(-62.0, 14.0, 6.0)],
		[0.36, Vector3(-0.17, 0.06, -0.27), Vector3(-60.0, 14.0, 6.0)],
		[0.72, Vector3.ZERO, Vector3.ZERO]]},
	&"stab": {"hold": 0.12, "from": 0.16, "to": 0.25, "next": 0.32, "keys": [
		[0.00, Vector3.ZERO, Vector3.ZERO],
		[0.12, Vector3(0.03, 0.05, 0.10), Vector3(-14.0, -10.0, -14.0)],
		[0.20, Vector3(-0.21, 0.04, -0.28), Vector3(-66.0, 20.0, 20.0)],
		[0.28, Vector3(-0.21, 0.02, -0.25), Vector3(-62.0, 20.0, 20.0)],
		[0.60, Vector3.ZERO, Vector3.ZERO]]},
	&"chop": {"hold": 0.24, "from": 0.31, "to": 0.42, "next": 0.56, "keys": [
		[0.00, Vector3.ZERO, Vector3.ZERO],
		[0.24, Vector3(-0.05, 0.13, 0.08), Vector3(30.0, 6.0, 8.0)],
		[0.38, Vector3(-0.17, 0.00, -0.18), Vector3(-52.0, 14.0, 16.0)],
		[0.44, Vector3(-0.18, -0.07, -0.18), Vector3(-64.0, 14.0, 18.0)],
		[0.56, Vector3(-0.17, -0.08, -0.16), Vector3(-62.0, 14.0, 18.0)],
		[0.95, Vector3.ZERO, Vector3.ZERO]]},
	&"smash": {"hold": 0.34, "from": 0.45, "to": 0.58, "next": 0.80, "keys": [
		[0.00, Vector3.ZERO, Vector3.ZERO],
		[0.34, Vector3(-0.09, 0.17, 0.12), Vector3(40.0, 8.0, 12.0)],
		[0.50, Vector3(-0.20, 0.00, -0.22), Vector3(-58.0, 16.0, 14.0)],
		[0.57, Vector3(-0.21, -0.12, -0.20), Vector3(-78.0, 16.0, 16.0)],
		[0.78, Vector3(-0.20, -0.13, -0.18), Vector3(-76.0, 16.0, 16.0)],
		[1.25, Vector3.ZERO, Vector3.ZERO]]},
	&"sweep": {"hold": 0.26, "from": 0.33, "to": 0.52, "next": 0.66, "keys": [
		[0.00, Vector3.ZERO, Vector3.ZERO],
		[0.26, Vector3(-0.13, 0.07, 0.03), Vector3(8.0, -14.0, -27.0)],
		[0.40, Vector3(-0.14, 0.06, -0.16), Vector3(-26.0, 18.0, 22.0)],
		[0.52, Vector3(-0.30, 0.03, -0.12), Vector3(-24.0, 44.0, 82.0)],
		[0.66, Vector3(-0.31, -0.02, -0.10), Vector3(-26.0, 46.0, 90.0)],
		[1.08, Vector3.ZERO, Vector3.ZERO]]},
}
## Where the weapon goes to catch a blow, and how it jolts when one lands.
const GUARD := [Vector3(-0.17, 0.05, -0.05), Vector3(-6.0, 10.0, 62.0)]
## Render layer for things in the player's hands, so the torch can light them more gently
## than it lights the ground.
const HELD_LAYER := 2

@export var player: Player
@export var torch_fire: PackedScene

## Seconds into the current swing, or -1.
var swing_time := -1.0
var move := &"slash"
var pace := 1.0
## Keeps the arm drawn back while the button is held.
var waiting := false
var guard := 0.0

var _lag := Vector2.ZERO
var _last_look := Vector2.ZERO
var _breath := 0.0
var _rest := {}
var _jolt := 0.0
var _lowered := 0.0
var _next_weapon := &""

@onready var _arm: Node3D = $Arms.find_child("SwordArm")
@onready var _torch: Node3D = $Arms.find_child("TorchArm")
@onready var torch_light: OmniLight3D


func _ready() -> void:
	for part: MeshInstance3D in $Arms.find_children("*", "MeshInstance3D", true, false):
		part.layers = 1 << (HELD_LAYER - 1)
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		part.set_instance_shader_parameter("held", 1.0)
	_rest = {_arm: _arm.transform, _torch: _torch.transform}
	var fire: Fire = torch_fire.instantiate()
	fire.held = true
	fire.size = 0.20
	fire.light_energy = 1.9
	fire.light_range = 13.0
	_torch.find_child("Flame").add_child(fire)
	torch_light = fire.get_node("Light")
	torch_light.light_cull_mask = 0xFFFFFFFF ^ (1 << (HELD_LAYER - 1))
	_show(&"Sword")
	_last_look = Vector2(player.yaw, player.pitch)


## Lowers the hand out of sight, changes what is in it and brings it up again.
func switch_to(model: StringName) -> void:
	_next_weapon = model
	swing_time = -1.0
	waiting = false


func _show(model: StringName) -> void:
	for child: Node3D in _arm.get_children():
		child.visible = child.name == model


func swing(kind: StringName, speed: float) -> void:
	move = kind
	pace = speed
	swing_time = 0.0
	waiting = true


func swinging() -> bool:
	return swing_time >= 0.0


## Can another swing start now?
func ready_for_more() -> bool:
	return swing_time < 0.0 or swing_time > MOVES[move].next


func drawn_back() -> bool:
	return waiting and swing_time >= MOVES[move].hold


func in_strike() -> bool:
	return swing_time >= MOVES[move].from and swing_time <= MOVES[move].to


func jolt(amount: float) -> void:
	_jolt = amount


func _process(delta: float) -> void:
	var look := Vector2(player.yaw, player.pitch)
	var turned := Vector2(wrapf(look.x - _last_look.x, -PI, PI), look.y - _last_look.y)
	_last_look = look
	_lag = (_lag + turned * 0.35).limit_length(0.16)
	_lag = _lag.lerp(Vector2.ZERO, 1.0 - exp(-9.0 * delta))
	_breath += delta
	_jolt = lerpf(_jolt, 0.0, 1.0 - exp(-14.0 * delta))
	if _next_weapon != &"":
		_lowered = move_toward(_lowered, 1.0, delta * 7.0)
		if _lowered >= 1.0:
			_show(_next_weapon)
			_next_weapon = &""
	else:
		_lowered = move_toward(_lowered, 0.0, delta * 5.0)

	var step := player.stride * PI
	var effort := player.effort
	var swell := sin(_breath * 1.5) * 0.0022
	var drift := Vector3(-_lag.x * 0.12, -_lag.y * 0.10 + swell, 0.0)
	var tilt := Vector3(_lag.y * 0.25, _lag.x * 0.35, 0.0)

	var left := Vector3(sin(step) * 0.012, absf(cos(step)) * -0.020, 0.0) * effort
	var right := Vector3(sin(step) * 0.016, absf(cos(step + 0.5)) * -0.024, sin(step) * 0.010) * effort
	# Running drops both arms a little and lets the sword tip fall forward.
	var hurry := smoothstep(0.55, 1.0, effort)
	var shield := smoothstep(0.0, 1.0, guard)
	_pose(_torch, drift + left + Vector3(-0.05 * shield, -0.012 * hurry - 0.03 * shield, 0.0), tilt + Vector3(0.0, 0.0, sin(step) * 0.02 * effort + 0.12 * shield))
	var slash := _swing_pose(delta)
	var set_aside := Vector3(0.05, -0.55, 0.05) * smoothstep(0.0, 1.0, _lowered)
	var block_turn: Vector3 = GUARD[1] * (PI / 180.0) * shield
	_pose(_arm, drift * 1.15 + right + Vector3(0.0, -0.022, 0.0) * hurry + slash[0] + GUARD[0] * shield + set_aside + Vector3(0.0, -0.05, 0.10) * _jolt,
			tilt + Vector3(-0.10 * hurry, 0.0, cos(step) * 0.015 * effort) + slash[1] + block_turn + Vector3(0.22, 0.0, 0.10) * _jolt)


func _pose(arm: Node3D, offset: Vector3, turn: Vector3) -> void:
	var rest: Transform3D = _rest[arm]
	arm.transform = Transform3D(Basis.from_euler(turn) * rest.basis, rest.origin + offset)


func _swing_pose(delta: float) -> Array:
	if swing_time < 0.0:
		return [Vector3.ZERO, Vector3.ZERO]
	var data: Dictionary = MOVES[move]
	swing_time += delta * pace
	var tremble := 0.0
	if waiting and swing_time > data.hold:
		swing_time = data.hold
		tremble = sin(_breath * 60.0) * 0.004
	var keys: Array = data.keys
	for k in range(1, keys.size()):
		var a: Array = keys[k - 1]
		var b: Array = keys[k]
		if swing_time < b[0]:
			var t := smoothstep(0.0, 1.0, (swing_time - a[0]) / (b[0] - a[0]))
			var angle: Vector3 = a[2].lerp(b[2], t)
			return [a[1].lerp(b[1], t) + Vector3(tremble, tremble, 0.0), angle * (PI / 180.0)]
	swing_time = -1.0
	return [Vector3.ZERO, Vector3.ZERO]
