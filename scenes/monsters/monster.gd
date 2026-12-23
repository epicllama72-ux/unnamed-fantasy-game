class_name Monster
extends CharacterBody3D
## Anything in the tomb that wants the player dead: how it sleeps, notices, hunts, strikes, reels
## and falls. Each kind adds its own list of attacks and habits.

signal woke
signal fell(monster: Monster)

enum { ASLEEP, WAKING, IDLE, CHASING, STRIKING, REELING, DEAD }

## How many may be in the middle of a blow at once.
const TURNS := 3

@export var asleep := false
## Wakes by itself when the player comes this near. 0 waits to be told.
@export var wakes_at := 0.0
@export var sleep_clip := &"laid_out"
@export var wake_clip := &"step_out"
## What it leaves behind, if anything.
@export var leaves: Weapon

var state := IDLE
var health := 40.0
var max_health := 40.0
var walk_speed := 1.9
var run_speed := 3.6
var sight := 16.0
## Half its width, for judging whether a swing reaches it.
var girth := 0.35
var height := 1.75
## Taking more than this in quick succession interrupts whatever it is doing.
var poise := 10.0
## Having flinched once, it will not flinch again for this many seconds, nor stagger again for
## twice as long.
var nerve := 1.1
## How much numbing cold slows it down.
var chilled_pace := 0.6
var bony := true
var attacks: Array[Dictionary] = []
## Keeps about this far away between attacks.
var stand_off := 1.9
var clip_walk := &"walk"
var clip_run := &"run"
var clip_idle := &"idle"
var voice := &"bones"

var _home: Transform3D
var _yaw := 0.0
var _clock := 0.0
var _attack := {}
var _attack_time := 0.0
var _landed := false
var _rest := 0.0
var _shaken := 0.0
var _steady := 0.0
var _planted := 0.0
var _path := PackedVector3Array()
var _path_at := 0
var _repath := 0.0
var _hunting := false
var _has_turn := false
var _unseen := 0.0
## Its own walking, and being knocked about, kept apart so that one does not build on the other.
var _own := Vector3.ZERO
var _shove := Vector3.ZERO
var _stuck := 0.0
var _flash := 0.0
var _venom := 0.0
var _venom_left := 0.0
var _cold := 0.0
var _frozen := 0.0
var _strafe := 1.0
var _parts: Array[MeshInstance3D] = []
var _wash := Color(0, 0, 0, 0)

@onready var anim: AnimationPlayer = find_children("*", "AnimationPlayer", true, false)[0]


func _ready() -> void:
	add_to_group(&"monsters")
	collision_layer = Game.MONSTERS
	collision_mask = Game.WORLD | Game.PLAYER | Game.MONSTERS
	floor_max_angle = deg_to_rad(50.0)
	floor_snap_length = 0.5
	_home = global_transform
	_yaw = global_rotation.y
	_strafe = 1.0 if randf() < 0.5 else -1.0
	for part: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		part.extra_cull_margin = 1.5
		_parts.append(part)
	_set_up()
	health = max_health
	if asleep:
		_sleep()
	else:
		play(clip_idle)
	anim.advance(randf() * 2.0)


## Fill in the numbers for this kind.
func _set_up() -> void:
	pass


func aim_point() -> Vector3:
	return global_position + Vector3.UP * height * 0.6


func play(clip: StringName, blend := 0.15, speed := 1.0) -> void:
	anim.play(clip, blend, speed)


func alive() -> bool:
	return state != DEAD


# --- sleeping and waking ------------------------------------------------------------------------


func _sleep() -> void:
	state = ASLEEP
	play(sleep_clip, 0.0)
	_show_awake(false)


## Called by whatever disturbs it.
func wake() -> void:
	if state != ASLEEP:
		return
	state = WAKING
	_show_awake(true)
	play(wake_clip, 0.1)
	_clock = anim.get_animation(wake_clip).length
	Sound.play(StringName(voice + "_wake"), aim_point())
	woke.emit()


## Eyes and the like.
func _show_awake(_awake: bool) -> void:
	pass


## Told about the player by a neighbour, or by the room.
func alert() -> void:
	if state == ASLEEP:
		wake()
	elif state == IDLE:
		_hunt()


func _hunt() -> void:
	state = CHASING
	_unseen = 0.0
	_stuck = 0.0
	_set_hunting(true)
	Sound.play(StringName(voice + "_alert"), aim_point(), -4.0)
	for other: Monster in get_tree().get_nodes_in_group(&"monsters"):
		if other != self and other.state == IDLE and other.global_position.distance_to(global_position) < 9.0:
			other.state = CHASING
			other._set_hunting(true)


func _set_hunting(now: bool) -> void:
	if now != _hunting:
		_hunting = now
		Game.hunters += 1 if now else -1


func _take_turn(now: bool) -> void:
	if now != _has_turn:
		_has_turn = now
		Game.striking += 1 if now else -1


## Lost sight of for good: the player is rooms away.
func stand_down() -> void:
	_take_turn(false)
	_set_hunting(false)
	if state in [CHASING, STRIKING, REELING]:
		state = IDLE


## Back to how things were, for when the player falls.
func start_over() -> void:
	if state == DEAD:
		return
	_set_hunting(false)
	_take_turn(false)
	health = max_health
	global_transform = _home
	_yaw = global_rotation.y
	velocity = Vector3.ZERO
	_own = Vector3.ZERO
	_shove = Vector3.ZERO
	_venom_left = 0.0
	_cold = 0.0
	_frozen = 0.0
	anim.speed_scale = 1.0
	reset_physics_interpolation()
	if asleep:
		_sleep()
	else:
		state = IDLE
		play(clip_idle)


func _exit_tree() -> void:
	_set_hunting(false)
	_take_turn(false)


# --- thinking -------------------------------------------------------------------------------------


func to_player() -> Vector3:
	return Game.player.global_position - global_position


func sees_player() -> bool:
	if Game.player == null or Game.player.dead:
		return false
	if to_player().length() > sight:
		return false
	var ray := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * height * 0.9, Game.player.eyes(), Game.WORLD)
	return get_world_3d().direct_space_state.intersect_ray(ray).is_empty()


func _physics_process(delta: float) -> void:
	_tint(delta)
	if state == DEAD:
		return
	_suffer(delta)
	if state == DEAD:
		return
	_rest -= delta
	_shaken = maxf(0.0, _shaken - delta * 7.0)
	_steady -= delta
	_planted -= delta
	var want := Vector3.ZERO
	if _frozen > 0.0:
		_frozen -= delta
		if _frozen <= 0.0:
			anim.speed_scale = 1.0
	else:
		match state:
			ASLEEP:
				if wakes_at > 0.0 and Game.player and to_player().length() < wakes_at and sees_player():
					wake()
			WAKING:
				_clock -= delta
				if _clock <= 0.0:
					_hunt()
			IDLE:
				if sees_player():
					_hunt()
				else:
					want = _back_to_post(delta)
			CHASING:
				want = _chase(delta)
			STRIKING:
				want = _strike(delta)
			REELING:
				_clock -= delta
				if _clock <= 0.0:
					state = CHASING
					_set_hunting(true)
	_move(want, delta)


func _chase(delta: float) -> Vector3:
	if Game.player.dead:
		play(clip_idle)
		return Vector3.ZERO
	var gap := to_player()
	var far := Vector2(gap.x, gap.z).length()
	_unseen = 0.0 if sees_player() else _unseen + delta
	if far > 46.0 or _unseen > 14.0:
		_go_home()
		return Vector3.ZERO
	_turn_to(gap, delta)
	var choice := _choose_attack(far) if _unseen == 0.0 else {}
	if not choice.is_empty() and (Game.striking < TURNS or choice.get("free", false)):
		_begin(choice)
		return Vector3.ZERO
	# Close in, but hang back and circle while waiting for a turn.
	var ring := stand_off if _rest <= 0.6 else stand_off + 0.9
	var pace := 0.35 if _cold > 0.0 else 1.0
	if far > ring + 0.35 or _unseen > 0.0:
		var speed := run_speed if far > ring + 2.5 else walk_speed
		_walk(speed * pace, clip_run if speed == run_speed else clip_walk)
		return _steer(delta, Game.player.global_position) * speed * pace
	if far < ring - 0.7:
		_walk(walk_speed * 0.8 * pace, clip_walk, true)
		return -gap.normalized() * walk_speed * 0.8 * pace
	_walk(walk_speed * 0.5 * pace, clip_walk)
	return gap.normalized().cross(Vector3.UP) * _strafe * walk_speed * 0.5 * pace


## It has lost the player.
func _go_home() -> void:
	_set_hunting(false)
	state = IDLE
	_stuck = 0.0


## Walks back to where it stood before it noticed anybody.
func _back_to_post(delta: float) -> Vector3:
	var gap := _home.origin - global_position
	if Vector2(gap.x, gap.z).length() < 0.8 or _stuck > 1.0:
		if anim.current_animation != clip_idle:
			play(clip_idle)
		_yaw = lerp_angle(_yaw, _home.basis.get_euler().y, 1.0 - exp(-3.0 * delta))
		return Vector3.ZERO
	_stuck = _stuck + delta if get_real_velocity().length() < 0.2 else 0.0
	var way := _steer(delta, _home.origin)
	_turn_to(way, delta, 4.0)
	_walk(walk_speed, clip_walk)
	return way * walk_speed


func _walk(speed: float, clip: StringName, backward := false) -> void:
	var natural := run_speed if clip == clip_run else walk_speed
	play(clip, 0.2, clampf(speed / natural, 0.35, 1.3) * (-1.0 if backward else 1.0))


func _turn_to(gap: Vector3, delta: float, quick := 7.0) -> void:
	_yaw = lerp_angle(_yaw, atan2(-gap.x, -gap.z), 1.0 - exp(-quick * delta))


## Which way to walk to get somewhere, round corners if need be.
func _steer(delta: float, goal: Vector3) -> Vector3:
	_repath -= delta
	if _repath <= 0.0:
		_repath = 0.28 + randf() * 0.12
		_path = NavigationServer3D.map_get_path(get_world_3d().navigation_map, global_position, goal, true)
		_path_at = 0
	var target := goal
	while _path_at < _path.size() and Vector2(_path[_path_at].x - global_position.x, _path[_path_at].z - global_position.z).length() < 0.5:
		_path_at += 1
	if _path_at < _path.size():
		target = _path[_path_at]
	var way := target - global_position
	way.y = 0.0
	way = way.normalized()
	# Keep out of each other's bones.
	for other: Monster in get_tree().get_nodes_in_group(&"monsters"):
		if other == self or other.state == DEAD or other.state == ASLEEP:
			continue
		var apart := global_position - other.global_position
		apart.y = 0.0
		var room := girth + other.girth + 0.55
		if apart.length() < room and apart.length() > 0.01:
			way += apart.normalized() * (1.0 - apart.length() / room) * 1.4
	return way.normalized()


# --- striking --------------------------------------------------------------------------------------


## Picks among the attacks that suit this distance. Return an empty dictionary to keep walking.
func _choose_attack(far: float) -> Dictionary:
	if _rest > 0.0:
		return {}
	var fitting: Array[Dictionary] = []
	var total := 0.0
	for each in attacks:
		if far <= each.far + girth and far >= each.get("near", 0.0):
			fitting.append(each)
			total += each.get("weight", 1.0)
	var pick := randf() * total
	for each in fitting:
		pick -= each.get("weight", 1.0)
		if pick <= 0.0:
			return each
	return {}


func _begin(attack: Dictionary) -> void:
	state = STRIKING
	_attack = attack
	_attack_time = 0.0
	_landed = false
	_take_turn(true)
	play(attack.clip, 0.1, _tempo(attack))
	if attack.has("cry"):
		Sound.play(attack.cry, aim_point())


func _tempo(attack: Dictionary) -> float:
	return attack.get("speed", 1.0) * (chilled_pace if _cold > 0.0 else 1.0)


func _strike(delta: float) -> Vector3:
	var tempo := _tempo(_attack)
	var before := _attack_time
	_attack_time += delta * tempo
	var gap := to_player()
	# It can still turn while drawing back, so side-stepping must come late.
	if _attack_time < _attack.from - 0.10:
		_turn_to(gap, delta, _attack.get("turn", 5.0))
	if before < _attack.from and _attack_time >= _attack.from:
		_release(_attack)
	if not _landed and _attack_time >= _attack.from and _attack_time <= _attack.to and _attack.get("damage", 0.0) > 0.0 and not _attack.get("thrown", false):
		_try_to_land(gap)
	if _attack_time >= anim.get_animation(_attack.clip).length:
		_end_attack()
	var lunge: float = _attack.get("lunge", 0.0)
	if lunge > 0.0 and _attack_time > _attack.from - 0.14 and _attack_time < _attack.to and Vector2(gap.x, gap.z).length() > girth + 0.75:
		return -global_basis.z * lunge
	return Vector3.ZERO


## The moment the blow is let go: sounds, arrows, shock waves.
func _release(_what: Dictionary) -> void:
	Sound.play(&"whoosh", aim_point(), -8.0)


func _try_to_land(gap: Vector3) -> void:
	var flat := Vector3(gap.x, 0.0, gap.z)
	if absf(gap.y) > 2.2 or flat.length() > _attack.far + girth + 0.25:
		return
	if rad_to_deg((-global_basis.z).angle_to(flat)) > _attack.get("arc", 100.0) * 0.5:
		return
	_landed = true
	var hit := Hit.by(self, _attack.damage, Game.player.eyes(), flat.normalized() * _attack.get("push", 4.0))
	hit.heavy = _attack.get("heavy", false)
	if Game.player.take_hit(hit):
		_after_landing()
	else:
		_reel(&"stagger", 1.4)


func _after_landing() -> void:
	pass


func _end_attack() -> void:
	_take_turn(false)
	_rest = _attack.get("rest", 1.0) * randf_range(0.8, 1.4)
	_strafe = -_strafe if randf() < 0.4 else _strafe
	state = CHASING


# --- suffering ----------------------------------------------------------------------------------------


func take_hit(hit: Hit) -> void:
	if state == DEAD:
		return
	var amount := hit.damage * _worth(hit)
	var arm := hit.weapon
	if _frozen > 0.0:
		amount *= 1.6
		_frozen = 0.01
		Sound.play(&"shatter", aim_point())
	health -= amount
	_flash = 1.0
	Sparks.burst(get_tree(), hit.point, bony, arm)
	Sound.play(arm.strike if arm else &"hit_blade", hit.point)
	Sound.play(StringName(voice + "_hurt"), aim_point(), -5.0)
	if arm:
		if arm.venom > 0.0 and not bony:
			_venom = arm.venom
			_venom_left = 4.0
		if arm.chill > 0.0:
			_cold = minf(_cold + arm.chill, 5.0)
			if _cold >= 4.0:
				_freeze(2.4)
	if health <= 0.0:
		_fall(hit)
		return
	_knock(hit.push)
	if state == ASLEEP:
		wake()
		return
	if state == IDLE:
		_hunt()
	_shaken += amount
	if hit.heavy and _planted <= 0.0:
		_planted = 1.15 + nerve * 2.0
		_reel(&"stagger", 1.15)
	elif _shaken >= poise and state != WAKING and _steady <= 0.0:
		_shaken = 0.0
		_steady = nerve
		_reel(&"hit", 0.36)


## How much a blow really does to this kind of thing.
func _worth(hit: Hit) -> float:
	return hit.weapon.against_bone if hit.weapon and bony else 1.0


func _lightness() -> float:
	return 1.0


## Knocked back along the ground, and never up: a few blows running would have it in the rafters.
func _knock(push: Vector3, share := 1.0) -> void:
	_shove = (_shove + Vector3(push.x, 0.0, push.z) * 3.0 * share * _lightness()).limit_length(24.0)


func _freeze(seconds: float) -> void:
	_cold = 0.0
	_frozen = seconds
	anim.speed_scale = 0.0
	_take_turn(false)
	state = CHASING
	Sound.play(&"freeze", aim_point())


func _reel(clip: StringName, seconds: float) -> void:
	_take_turn(false)
	state = REELING
	_clock = seconds
	play(clip, 0.05)


func _suffer(delta: float) -> void:
	_cold = maxf(0.0, _cold - delta * 0.8)
	if _venom_left > 0.0:
		_venom_left -= delta
		health -= _venom * delta
		if health <= 0.0:
			_fall(Hit.by(null, 0.0, aim_point()))


func _tint(delta: float) -> void:
	_flash = maxf(0.0, _flash - delta * 9.0)
	var colour := Color(1.0, 0.92, 0.75, _flash * 0.32)
	if _flash < 0.05:
		if _frozen > 0.0:
			colour = Color(0.45, 0.72, 0.95, 0.62)
		elif _cold > 0.0:
			colour = Color(0.40, 0.62, 0.90, 0.28)
		elif _venom_left > 0.0:
			colour = Color(0.45, 0.50, 0.16, 0.30)
		else:
			colour = Color(0, 0, 0, 0)
	if colour != _wash:
		_wash = colour
		for part in _parts:
			part.set_instance_shader_parameter("wash", colour)


func _fall(hit: Hit) -> void:
	state = DEAD
	_set_hunting(false)
	_take_turn(false)
	collision_layer = 0
	collision_mask = Game.WORLD
	Sound.play(StringName(voice + "_die"), aim_point())
	if leaves:
		var gift := Pickup.of_weapon(leaves)
		get_parent().add_child(gift)
		gift.global_position = global_position + Vector3.UP * 0.55
	_collapse(hit)
	fell.emit(self)


## What is left when it dies.
func _collapse(_hit: Hit) -> void:
	queue_free()


# --- moving -----------------------------------------------------------------------------------------------


func _move(want: Vector3, delta: float) -> void:
	_own = _own.lerp(Vector3(want.x, 0.0, want.z), 1.0 - exp(-10.0 * delta))
	if state == ASLEEP or state == WAKING:
		_own = Vector3.ZERO
	velocity.x = _own.x + _shove.x
	velocity.z = _own.z + _shove.z
	if _floats():
		velocity.y = 0.0
	elif not is_on_floor():
		velocity += get_gravity() * delta
	_shove = _shove.lerp(Vector3.ZERO, 1.0 - exp(-11.0 * delta))
	global_basis = Basis(Vector3.UP, _yaw).scaled(global_basis.get_scale())
	if state == ASLEEP and (_floats() or is_on_floor()):
		return
	var before := global_position
	move_and_slide()
	if Game.went_through(self, before):
		global_position = before
	elif is_on_floor():
		Game.step_up(self, _own * delta, global_position - before)
	if global_position.y < _home.origin.y - 60.0:
		start_over()


func _floats() -> bool:
	return false
