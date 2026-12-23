class_name Player
extends CharacterBody3D
## First-person walking, looking, getting hurt and getting up again.
## Fighting is next door in fighter.gd.

signal died

@export var walk_speed := 4.6
@export var run_speed := 9.0
@export var jump_speed := 5.2
@export var mouse_sensitivity := 0.0022
@export var stick_sensitivity := 2.6
@export var eye_height := 1.66
## Facing when the game starts, in degrees. 0 looks north, toward the castle.
@export var start_yaw := 0.0
@export var start_pitch := 3.0

@export_group("Body")
@export var max_health := 100.0
@export var max_stamina := 100.0

const GROUND_GRIP := 11.0
const AIR_GRIP := 2.2
## Falling faster than this hurts. A fall never kills outright.
const SAFE_FALL := 12.5

var yaw := 0.0
var pitch := 0.0
## Walk cycle position in steps; the camera and the held items both sway from it.
var stride := 0.0
## 0 standing still .. 1 running, smoothed.
var effort := 0.0
var health := 100.0
var stamina := 100.0
var potions := 2
var dead := false
## Reading, or otherwise not in control.
var busy := false
## Camera shake, 0..1. Fades by itself.
var trauma := 0.0
## How red the edges of the picture are, 0..1. Fades by itself.
var pain := 0.0
## Moving slower for a while: a mouthful of web, or cold.
var hampered := 0.0

var _start: Transform3D
var _landing := 0.0
## How much of a step the eyes have still to climb.
var _climb := 0.0
var _was_airborne := false
var _fall_speed := 0.0
var _rest_stamina := 0.0
## Its own walking, and being knocked about, kept apart so that one does not build on the other.
var _own := Vector3.ZERO
var _shove := Vector3.ZERO
var _last_step := 0
var _clock := 0.0

@onready var camera: Camera3D = $Camera
@onready var fighter: Fighter = $Fighter
@onready var reach: Reach = $Reach


func _ready() -> void:
	Game.player = self
	health = max_health
	stamina = max_stamina
	yaw = deg_to_rad(-start_yaw)
	pitch = deg_to_rad(start_pitch)
	floor_snap_length = 0.45
	floor_max_angle = deg_to_rad(47.0)
	_start = Transform3D(Basis(Vector3.UP, yaw), global_position)
	_place_camera(0.0)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		# screen_relative ignores the low internal resolution, so feel is the same at any size.
		look(event.screen_relative * mouse_sensitivity)
	elif event is InputEventMouseButton and event.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("drink") and not busy:
		drink()


func look(amount: Vector2) -> void:
	if busy or dead:
		return
	yaw = wrapf(yaw - amount.x, -PI, PI)
	pitch = clampf(pitch - amount.y, -1.45, 1.45)


## The way the eyes point.
func facing() -> Vector3:
	return Basis.from_euler(Vector3(pitch, yaw, 0.0)) * Vector3.FORWARD


func eyes() -> Vector3:
	return global_position + Vector3.UP * eye_height


func _physics_process(delta: float) -> void:
	var free := not (busy or dead)
	var stick := Input.get_vector("move_left", "move_right", "move_forward", "move_back") if free else Vector2.ZERO
	var running := free and Input.is_action_pressed("run") and stick != Vector2.ZERO and not fighter.guarding and stamina > 1.0
	var wish := Basis(Vector3.UP, yaw) * Vector3(stick.x, 0.0, stick.y)
	wish *= (run_speed if running else walk_speed) * fighter.footwork() * (0.5 if hampered > 0.0 else 1.0)
	var grip := GROUND_GRIP if is_on_floor() else AIR_GRIP
	if _shove == Vector3.ZERO:
		_own = Vector3(velocity.x, 0.0, velocity.z)
	_own = _own.lerp(wish, 1.0 - exp(-grip * delta))
	velocity.x = _own.x + _shove.x
	velocity.z = _own.z + _shove.z
	_shove = _shove.lerp(Vector3.ZERO, 1.0 - exp(-9.0 * delta)) if _shove.length() > 0.2 else Vector3.ZERO

	if is_on_floor():
		if _was_airborne:
			_land()
		if free and Input.is_action_just_pressed("jump"):
			velocity.y = jump_speed
			Sound.play(&"jump", global_position, -8.0)
	else:
		velocity += get_gravity() * 1.25 * delta
		_fall_speed = maxf(_fall_speed, -velocity.y)
	_was_airborne = not is_on_floor()

	var before := global_position
	move_and_slide()
	if Game.went_through(self, before):
		global_position = before
	elif is_on_floor():
		_climb += Game.step_up(self, wish * delta, global_position - before)
	if global_position.y < -40.0:
		come_back()

	var speed := Vector2(get_real_velocity().x, get_real_velocity().z).length() if is_on_floor() else 0.0
	effort = move_toward(effort, clampf(speed / run_speed, 0.0, 1.0), delta * 3.0)
	stride += speed * delta * 0.62
	_step_sounds(speed)

	# Running only tires you when something is after you, so the open road stays free.
	if running and Game.in_danger():
		spend(11.0 * delta)
	_rest_stamina -= delta
	if _rest_stamina <= 0.0:
		stamina = minf(max_stamina, stamina + (13.0 if fighter.guarding else 30.0) * delta)
	hampered = maxf(0.0, hampered - delta)


func _land() -> void:
	_landing = 1.0
	Sound.play(&"land", global_position, -6.0)
	if _fall_speed > SAFE_FALL and not dead:
		var hurt := minf((_fall_speed - SAFE_FALL) * 7.0, health - 1.0)
		if hurt > 0.5:
			health -= hurt
			pain = 1.0
			trauma = minf(1.0, trauma + 0.5)
			Sound.play(&"hurt", eyes())
	_fall_speed = 0.0


func _step_sounds(speed: float) -> void:
	var step := floori(stride)
	if step != _last_step and speed > 0.8:
		_last_step = step
		Sound.play(&"step_stone" if Sound.indoors else &"step_grass", global_position, -15.0 + 5.0 * effort)


# --- being hurt --------------------------------------------------------------------------------


## Takes a blow. Returns false if it was parried, so the attacker can reel.
func take_hit(hit: Hit) -> bool:
	if dead:
		return true
	var answer := fighter.meet(hit)
	if answer == Fighter.Answer.PARRIED:
		return false
	var amount := hit.damage
	if answer == Fighter.Answer.BLOCKED:
		amount *= 0.22
		_knock(hit.push, 0.9)
	else:
		_knock(hit.push, 1.8)
		Sound.play(&"hurt", eyes(), -2.0)
		pain = minf(1.0, pain + 0.35 + amount / 60.0)
	trauma = minf(1.0, trauma + 0.18 + amount / 70.0)
	health -= amount
	if health <= 0.0:
		_die()
	return true


func _knock(push: Vector3, share: float) -> void:
	_shove = (_shove + Vector3(push.x, 0.0, push.z) * share).limit_length(17.0)


func heal(amount: float) -> void:
	health = minf(max_health, health + amount)


func spend(amount: float) -> void:
	stamina = maxf(0.0, stamina - amount)
	_rest_stamina = 0.7


func drink() -> void:
	if dead or potions <= 0 or health >= max_health - 0.5:
		return
	potions -= 1
	heal(55.0)
	Sound.play(&"drink", eyes())


func _die() -> void:
	health = 0.0
	dead = true
	Sound.play(&"death", eyes())
	died.emit()


## Stand up again at the last fire that was lit, or where the game began.
func come_back() -> void:
	var where := _start
	if Game.done.has(&"last_fire"):
		where = Game.done[&"last_fire"]
	global_position = where.origin
	yaw = where.basis.get_euler().y
	pitch = 0.0
	velocity = Vector3.ZERO
	_shove = Vector3.ZERO
	_fall_speed = 0.0
	_was_airborne = false
	health = max_health
	stamina = max_stamina
	hampered = 0.0
	pain = 0.0
	potions = maxi(potions, 1)
	dead = false
	reset_physics_interpolation()


# --- the camera -------------------------------------------------------------------------------------


func _process(delta: float) -> void:
	var stick := Input.get_vector("look_left", "look_right", "look_up", "look_down")
	if stick != Vector2.ZERO:
		look(stick * stick_sensitivity * delta)
	_clock += delta
	trauma = move_toward(trauma, 0.0, delta * 1.5)
	pain = move_toward(pain, 0.0, delta * 0.9)
	_place_camera(delta)
	RenderingServer.global_shader_parameter_set("player_position", camera.global_position)


# The camera ignores the body's transform and is placed every frame instead, so looking
# around stays immediate while walking is still smoothed between physics steps.
func _place_camera(delta: float) -> void:
	_landing = move_toward(_landing, 0.0, delta * 4.5)
	_climb = lerpf(_climb, 0.0, 1.0 - exp(-14.0 * delta))
	var bob := absf(sin(stride * PI)) * 0.055 * effort
	var sway := sin(stride * PI) * 0.022 * effort
	var dip := sin(_landing * PI) * 0.10
	var jolt := trauma * trauma
	var shiver := Vector3(sin(_clock * 71.0), sin(_clock * 83.0 + 2.0), sin(_clock * 59.0 + 4.0)) * jolt * 0.045
	var feet := get_global_transform_interpolated().origin if delta > 0.0 else global_position
	var height := eye_height
	if dead:  # sinks to the floor
		height = 0.35
		shiver.z += 0.5
	camera.global_basis = Basis.from_euler(Vector3(pitch, yaw, -sway * 0.25) + shiver)
	camera.global_position = feet + Vector3.UP * (height + bob - dip - _climb) + camera.global_basis.x * sway
