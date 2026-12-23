class_name Spider
extends Monster
## What moved into the larder. The small ones drop from the ceiling; their mother does not need to.

@export_enum("small", "mother") var kind := "small"
## Spiders that answer when the mother is hurt, first half and then the rest.
@export var brood: Array[NodePath] = []

var _calls := 0


func _set_up() -> void:
	bony = false
	voice = &"spider"
	run_speed = 5.4
	walk_speed = 2.4
	stand_off = 1.5
	if kind == "small":
		max_health = 24.0
		poise = 5.0
		scale = Vector3.ONE * randf_range(0.72, 0.9)
		girth = 0.45
		height = 0.6
		attacks = [{"clip": &"bite", "from": 0.52, "to": 0.76, "near": 0.0, "far": 2.6, "damage": 8.0, "rest": 1.0, "lunge": 6.5, "arc": 80.0}]
	else:
		voice = &"mother"
		max_health = 270.0
		poise = 60.0
		nerve = 4.0
		scale = Vector3.ONE * 2.5
		run_speed = 4.6
		walk_speed = 2.0
		stand_off = 3.2
		sight = 24.0
		girth = 1.15
		height = 1.6
		attacks = [
			{"clip": &"bite", "from": 0.52, "to": 0.78, "far": 4.4, "damage": 20.0, "rest": 0.7, "lunge": 9.0, "speed": 1.15, "arc": 80.0, "weight": 3.0},
			{"clip": &"rear", "from": 0.98, "to": 1.10, "far": 3.0, "damage": 25.0, "rest": 1.0, "arc": 130.0, "heavy": true, "push": 9.0, "cry": &"mother_alert"},
			{"clip": &"spit", "from": 0.72, "to": 0.74, "near": 5.0, "far": 20.0, "damage": 4.0, "rest": 1.2, "thrown": true, "turn": 9.0, "weight": 2.0}]


func _hanging() -> bool:
	return state == ASLEEP and sleep_clip == &"hang"


func _floats() -> bool:
	return _hanging()


func wake() -> void:
	if state != ASLEEP:
		return
	if sleep_clip != &"hang":
		super()
		return
	# Falls first; the landing is what wakes it properly.
	state = WAKING
	_clock = 6.0
	Sound.play(&"spider_wake", aim_point())
	woke.emit()


func _physics_process(delta: float) -> void:
	var was_waking := state == WAKING and sleep_clip == &"hang" and _clock > 2.0
	super(delta)
	if was_waking and state == WAKING and is_on_floor():
		play(&"land", 0.05)
		_clock = 0.75
		Sound.play(&"spider_land", global_position)


func _choose_attack(far: float) -> Dictionary:
	if kind == "mother" and _calls < 2 and health < max_health * (0.70 if _calls == 0 else 0.38):
		_calls += 1
		_call_brood()
	return super(far)


func _call_brood() -> void:
	Sound.play(&"mother_alert", aim_point(), 3.0)
	play(&"rear", 0.1)
	var half := ceili(brood.size() / 2.0)
	for i in range((_calls - 1) * half, mini(_calls * half, brood.size())):
		var child: Spider = get_node_or_null(brood[i])
		if child:
			child.wake()


func start_over() -> void:
	_calls = 0
	super()


func _release(what: Dictionary) -> void:
	if not what.get("thrown", false):
		Sound.play(&"spider_bite", aim_point(), -3.0)
		return
	var from := global_position + Vector3.UP * height * 0.7 - global_basis.z.normalized() * 1.2
	WebSpit.spit(self, from, (Game.player.eyes() - Vector3.UP * 0.3 - from).normalized(), what.damage)


func _after_landing() -> void:
	if kind == "small":
		Game.player.hampered = maxf(Game.player.hampered, 0.7)


func _lightness() -> float:
	return 1.3 if kind == "small" else 0.12


func _reel(clip: StringName, seconds: float) -> void:
	# The mother shrugs off everything but the heaviest blows.
	if kind == "mother" and clip == &"hit":
		return
	super(clip, seconds)


func _collapse(_hit: Hit) -> void:
	play(&"die", 0.05)
	for part in _parts:
		if part.name == &"Eyes":
			part.visible = false
	set_physics_process(true)
	await get_tree().create_timer(45.0 if kind == "small" else 9999.0, false).timeout
	queue_free()
