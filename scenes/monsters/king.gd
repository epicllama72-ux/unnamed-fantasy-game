class_name King
extends Monster
## Haldor the Beloved. He fights one-handed, because the other hand has held the same full cup
## since the night he could not bring himself to drink it.

## He rings, and whoever is left comes to the table.
signal rang

const NAME := "HALDOR THE BELOVED"
## Shares of his health at which he calls for company.
const CALLS := [0.68, 0.36]

var _calls := 0
var _knows_spoon := false
var _rise_from := Vector3.ZERO
var _worn := 0.0


func _set_up() -> void:
	voice = &"king"
	max_health = 520.0
	poise = 9999.0
	chilled_pace = 0.82
	scale = Vector3.ONE * 1.5
	walk_speed = 2.1
	run_speed = 3.6
	stand_off = 2.7
	sight = 60.0
	height = 2.7
	girth = 0.6
	clip_idle = &"king_idle"
	clip_walk = &"king_walk"
	clip_run = &"king_walk"
	attacks = [
		{"clip": &"king_slash", "from": 0.80, "to": 1.00, "far": 3.6, "damage": 18.0, "rest": 0.8, "lunge": 5.5, "weight": 3.0, "arc": 120.0},
		{"clip": &"king_sweep", "from": 0.90, "to": 1.14, "far": 3.6, "damage": 20.0, "rest": 0.9, "lunge": 4.5, "weight": 2.0, "arc": 190.0, "sweep": true},
		{"clip": &"king_slam", "from": 1.12, "to": 1.24, "far": 5.0, "damage": 32.0, "rest": 1.2, "lunge": 6.5, "weight": 2.0, "arc": 70.0, "heavy": true, "slam": true, "cry": &"king_roar"},
		{"clip": &"king_toast", "from": 0.60, "to": 0.62, "near": 7.0, "far": 40.0, "rest": 0.4, "weight": 0.5, "cry": &"king_laugh"}]
	const WORN := ["Body", "Eyes", "Crown", "KingRobe", "KingSword", "Goblet"]
	for part in _parts:
		part.visible = part.name in WORN


func _show_awake(awake: bool) -> void:
	for part in _parts:
		if part.name == &"Eyes":
			part.visible = awake


func _floats() -> bool:
	return state == ASLEEP or state == WAKING


func wake() -> void:
	if state != ASLEEP:
		return
	super()
	_rise_from = global_position
	Sound.play(&"king_wake", aim_point(), 3.0)


func _hunt() -> void:
	super()
	Game.boss_changed.emit(NAME, health / max_health)


func _physics_process(delta: float) -> void:
	super(delta)
	if state == WAKING:
		# Stands clear of the throne as he gets up.
		var full := anim.get_animation(wake_clip).length
		var done := smoothstep(0.55, 1.0, 1.0 - _clock / full)
		global_position = _rise_from + -global_basis.z.normalized() * 1.7 * done - Vector3.UP * 0.2 * done
	_worn = maxf(0.0, _worn - delta * 9.0)


func _choose_attack(far: float) -> Dictionary:
	if _calls < CALLS.size() and health < max_health * CALLS[_calls]:
		_calls += 1
		return {"clip": &"king_ring", "from": 0.80, "to": 0.82, "far": 99.0, "rest": 0.8, "ring": true}
	return super(far)


## The lonelier he gets the harder he presses.
func _tempo(attack: Dictionary) -> float:
	return super(attack) * (1.0 + 0.14 * _calls)


func _end_attack() -> void:
	super()
	# Often one blow follows straight on another.
	if randf() < 0.30 + 0.15 * _calls:
		_rest = 0.12
	else:
		_rest *= 1.0 - 0.2 * _calls


func _release(what: Dictionary) -> void:
	if what.get("ring", false):
		rang.emit()
		return
	if what.get("slam", false):
		Sound.play(&"slam", global_position, 2.0)
		Game.shake(0.65, global_position)
		if _calls >= 1:
			GhostWave.ring(self, global_position + Vector3.UP * 0.35, 14.0)
		return
	if what.get("sweep", false) and _calls >= 2:
		var ahead := -global_basis.z.normalized()
		GhostWave.throw(self, global_position + Vector3.UP * 1.0 + ahead, ahead, 15.0)
	Sound.play(&"whoosh_heavy", aim_point(), -2.0)


func _worth(hit: Hit) -> float:
	return hit.weapon.against_king if hit.weapon else 1.0


func take_hit(hit: Hit) -> void:
	if state == DEAD or state == WAKING:
		return
	var before := health
	super(hit)
	if state == DEAD:
		return
	Game.boss_changed.emit(NAME, health / max_health)
	_worn += before - health
	if hit.weapon and hit.weapon.against_king > 2.0 and not _knows_spoon:
		_knows_spoon = true
		Game.noticed.emit("HE KNOWS THAT SPOON.")
		_reel(&"king_stagger", 3.0)
	elif _worn > 135.0:
		_worn = 0.0
		_reel(&"king_stagger", 2.9)


func _reel(clip: StringName, seconds: float) -> void:
	if clip != &"king_stagger":
		return
	super(clip, seconds)


func _freeze(_seconds: float) -> void:
	_cold = 3.0


func _lightness() -> float:
	return 0.08


func _go_home() -> void:
	pass


func stand_down() -> void:
	super()
	Game.boss_changed.emit("", 0.0)


func start_over() -> void:
	if state == DEAD:
		return
	_calls = 0
	_worn = 0.0
	super()
	Game.boss_changed.emit("", 0.0)


func _fall(hit: Hit) -> void:
	Game.boss_changed.emit(NAME, 0.0)
	super(hit)


func _collapse(_hit: Hit) -> void:
	velocity = Vector3.ZERO
	play(&"king_die", 0.1)
	Sound.play(&"king_die", aim_point(), 3.0)
	await get_tree().create_timer(4.3, false).timeout
	Sound.play(&"wine", global_position)
	await get_tree().create_timer(1.2, false).timeout
	Game.boss_changed.emit("", 0.0)
	LooseBones.scatter_rig(find_children("*", "Skeleton3D", true, false)[0], get_parent(), scale.x, Vector3(0, 0.6, 0), false)
	Game.king_died.emit()
	queue_free()
