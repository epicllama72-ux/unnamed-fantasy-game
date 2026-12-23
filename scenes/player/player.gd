class_name Player
extends CharacterBody3D
## First-person walking: WASD, run, jump, mouse or right-stick look.

@export var walk_speed := 4.6
@export var run_speed := 9.0
@export var jump_speed := 5.2
@export var mouse_sensitivity := 0.0022
@export var stick_sensitivity := 2.6
@export var eye_height := 1.66
## Facing when the game starts, in degrees. 0 looks north, toward the castle.
@export var start_yaw := 0.0
@export var start_pitch := 3.0

const GROUND_GRIP := 11.0
const AIR_GRIP := 2.2

var yaw := 0.0
var pitch := 0.0
## Walk cycle position in steps; the camera and the held items both sway from it.
var stride := 0.0
## 0 standing still .. 1 running, smoothed.
var effort := 0.0

var _start: Vector3
var _landing := 0.0
var _was_airborne := false

@onready var camera: Camera3D = $Camera


func _ready() -> void:
	_start = global_position
	yaw = deg_to_rad(-start_yaw)
	pitch = deg_to_rad(start_pitch)
	floor_snap_length = 0.45
	floor_max_angle = deg_to_rad(47.0)
	_place_camera(0.0)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		# screen_relative ignores the low internal resolution, so feel is the same at any size.
		look(event.screen_relative * mouse_sensitivity)
	elif event.is_action_pressed("release_mouse"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseButton and event.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		get_viewport().set_input_as_handled()


func look(amount: Vector2) -> void:
	yaw = wrapf(yaw - amount.x, -PI, PI)
	pitch = clampf(pitch - amount.y, -1.45, 1.45)


func _physics_process(delta: float) -> void:
	var stick := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var wish := Basis(Vector3.UP, yaw) * Vector3(stick.x, 0.0, stick.y)
	wish *= run_speed if Input.is_action_pressed("run") else walk_speed
	var grip := GROUND_GRIP if is_on_floor() else AIR_GRIP
	var flat := Vector3(velocity.x, 0.0, velocity.z).lerp(wish, 1.0 - exp(-grip * delta))
	velocity.x = flat.x
	velocity.z = flat.z

	if is_on_floor():
		if _was_airborne:
			_landing = 1.0
		if Input.is_action_just_pressed("jump"):
			velocity.y = jump_speed
	else:
		velocity += get_gravity() * 1.25 * delta
	_was_airborne = not is_on_floor()

	move_and_slide()
	if global_position.y < -40.0:
		global_position = _start
		velocity = Vector3.ZERO
		reset_physics_interpolation()

	var speed := Vector2(get_real_velocity().x, get_real_velocity().z).length() if is_on_floor() else 0.0
	effort = move_toward(effort, clampf(speed / run_speed, 0.0, 1.0), delta * 3.0)
	stride += speed * delta * 0.62


func _process(delta: float) -> void:
	var stick := Input.get_vector("look_left", "look_right", "look_up", "look_down")
	if stick != Vector2.ZERO:
		look(stick * stick_sensitivity * delta)
	_place_camera(delta)
	RenderingServer.global_shader_parameter_set("player_position", camera.global_position)


# The camera ignores the body's transform and is placed every frame instead, so looking
# around stays immediate while walking is still smoothed between physics steps.
func _place_camera(delta: float) -> void:
	_landing = move_toward(_landing, 0.0, delta * 4.5)
	var bob := absf(sin(stride * PI)) * 0.055 * effort
	var sway := sin(stride * PI) * 0.022 * effort
	var dip := sin(_landing * PI) * 0.10
	var feet := get_global_transform_interpolated().origin if delta > 0.0 else global_position
	camera.global_basis = Basis.from_euler(Vector3(pitch, yaw, -sway * 0.25))
	camera.global_position = feet + Vector3.UP * (eye_height + bob - dip) + camera.global_basis.x * sway
