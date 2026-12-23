class_name GhostWave
extends Node3D
## Ghost fire set moving: a crescent thrown from a sword, a ring from a blow on the floor, or a
## slow bolt that follows whoever it was thrown at.

enum { CRESCENT, RING, BOLT }

const FIRE := preload("res://scenes/fire/fire.tscn")

var _kind := CRESCENT
var _way := Vector3.FORWARD
var _speed := 13.0
var _damage := 20.0
var _owner: Node3D
var _age := 0.0
var _life := 1.3
var _met := {}
var _radius := 0.5


static func throw(from: Node3D, at: Vector3, way: Vector3, damage: float) -> void:
	_make(from, at, way, damage, CRESCENT, 14.0, 1.4)


static func ring(from: Node3D, at: Vector3, damage: float) -> void:
	_make(from, at, Vector3.ZERO, damage, RING, 8.5, 1.5)


static func bolt(from: Node3D, at: Vector3, way: Vector3, damage: float) -> void:
	_make(from, at, way, damage, BOLT, 6.5, 4.0)


static func _make(from: Node3D, at: Vector3, way: Vector3, damage: float, kind: int, speed: float, life: float) -> void:
	var wave := GhostWave.new()
	wave._kind = kind
	wave._way = way
	wave._damage = damage
	wave._owner = from
	wave._speed = speed
	wave._life = life
	var tree := from.get_tree()
	(tree.current_scene if tree.current_scene else tree.root).add_child(wave)
	wave.global_position = at
	wave.reset_physics_interpolation()


func _ready() -> void:
	var count := 1 if _kind == BOLT else 7 if _kind == CRESCENT else 18
	for i in count:
		var fire: Fire = FIRE.instantiate()
		fire.ghostly = true
		fire.size = 0.55 if _kind == BOLT else 0.85
		fire.light_energy = 1.6 if i % 3 == 0 else 0.0
		fire.light_range = 7.0
		add_child(fire)
	_spread()
	Sound.play(&"ghost_fire", global_position)


func _spread() -> void:
	var side := _way.cross(Vector3.UP)
	for i in get_child_count():
		var fire: Fire = get_child(i)
		match _kind:
			CRESCENT:
				var t := (i - 3) / 3.0
				fire.position = side * t * (0.5 + _age * 2.2) - _way * t * t * 0.5
			RING:
				var a := TAU * i / get_child_count()
				fire.position = Vector3(cos(a), 0.0, sin(a)) * _radius
				fire.size = lerpf(0.95, 0.25, _age / _life)


func _physics_process(delta: float) -> void:
	_age += delta
	if _age > _life:
		queue_free()
		return
	match _kind:
		RING:
			_radius += _speed * delta
			_reach_ring()
		BOLT:
			if Game.player and not Game.player.dead:
				var want := (Game.player.eyes() - Vector3.UP * 0.4 - global_position).normalized()
				_way = _way.slerp(want, 1.0 - exp(-1.6 * delta)).normalized()
			_fly(delta)
		CRESCENT:
			_fly(delta)
	_spread()


func _fly(delta: float) -> void:
	var step := _way * _speed * delta
	var space := get_world_3d().direct_space_state
	if not space.intersect_ray(PhysicsRayQueryParameters3D.create(global_position, global_position + step * 2.0, Game.WORLD)).is_empty():
		Sound.play(&"ghost_puff", global_position)
		queue_free()
		return
	global_position += step
	var by_player := _owner is Player
	var ball := SphereShape3D.new()
	ball.radius = 0.55 if _kind == BOLT else 0.8 + _age * 2.0
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.transform = Transform3D(Basis(), global_position)
	query.collision_mask = Game.MONSTERS | Game.BREAKABLE if by_player else Game.PLAYER
	query.collide_with_areas = by_player
	for found: Dictionary in space.intersect_shape(query, 12):
		_burn(found.collider)


# Low to the ground, so jumping over it works.
func _reach_ring() -> void:
	if Game.player == null or _owner is Player:
		return
	var gap := Game.player.global_position - global_position
	if absf(Vector2(gap.x, gap.z).length() - _radius) < 0.45 and gap.y < 0.55 and gap.y > -1.0:
		_burn(Game.player)


func _burn(target: Node3D) -> void:
	if _met.has(target) or target == _owner or not target.has_method("take_hit"):
		return
	_met[target] = true
	var source: Node3D = _owner if is_instance_valid(_owner) else self
	var hit := Hit.by(self if _kind == RING else source, _damage, target.global_position + Vector3.UP, _way * 3.0)
	hit.weapon = Game.player.fighter.weapon() if source is Player else null
	target.take_hit(hit)
	if _kind == BOLT:
		Sound.play(&"ghost_puff", global_position)
		queue_free()
