class_name Priest
extends Monster
## He blessed the wine. He is only as solid as the light that falls on him, so he puts out the
## fires around him one by one, and somebody has to keep lighting them again.

const GHOSTLY := preload("res://shaders/painted_ghost.gdshader")

## The braziers whose light holds him here.
@export var fires: Array[NodePath] = []

var substance := 0.0

var _braziers: Array[Brazier] = []
var _snuff_in := 7.0
var _told := 0
var _target: Brazier


func _set_up() -> void:
	voice = &"priest"
	bony = false
	max_health = 230.0
	poise = 34.0
	nerve = 3.0
	walk_speed = 2.2
	run_speed = 3.6
	stand_off = 3.4
	sight = 30.0
	height = 2.0
	girth = 0.45
	clip_run = &"walk"
	attacks = [
		{"clip": &"slash", "from": 0.70, "to": 0.92, "far": 3.8, "damage": 17.0, "rest": 0.9, "lunge": 8.5, "arc": 90.0, "weight": 2.0},
		{"clip": &"cast", "from": 1.02, "to": 1.04, "near": 3.0, "far": 20.0, "damage": 12.0, "rest": 1.3, "thrown": true, "turn": 6.0, "weight": 2.0, "cry": &"priest_alert"}]
	for part in _parts:
		for i in part.mesh.get_surface_count():
			var paint: ShaderMaterial = part.mesh.surface_get_material(i).duplicate()
			paint.shader = GHOSTLY
			part.set_surface_override_material(i, paint)
	for path in fires:
		_braziers.append(get_node(path))


func _floats() -> bool:
	return true


## The share of his fires that are burning.
func _light() -> float:
	var lit := 0
	for each in _braziers:
		if each.lit:
			lit += 1
	return float(lit) / maxi(1, _braziers.size())


func _physics_process(delta: float) -> void:
	super(delta)
	var goal := 1.0 if state == ASLEEP else _light()
	if state == DEAD:
		goal = 0.0
	substance = move_toward(substance, goal, delta * 1.2)
	for part in _parts:
		part.set_instance_shader_parameter("substance", substance)
	if state in [CHASING, STRIKING]:
		_snuff_in -= delta


func _choose_attack(far: float) -> Dictionary:
	if _snuff_in <= 0.0:
		_target = null
		for each in _braziers:
			if each.lit and (_target == null or each.global_position.distance_to(global_position) < _target.global_position.distance_to(global_position)):
				_target = each
		_snuff_in = 8.5
		if _target:
			return {"clip": &"cast", "from": 1.02, "to": 1.04, "far": 99.0, "rest": 0.8, "snuff": true, "cry": &"priest_alert"}
	return super(far)


func _release(what: Dictionary) -> void:
	if what.get("snuff", false):
		if is_instance_valid(_target):
			_target.put_out()
		return
	if what.get("thrown", false):
		var from := aim_point() - global_basis.z.normalized() * 0.7
		var way := (Game.player.eyes() - Vector3.UP * 0.4 - from).normalized()
		var count := 1 if health > max_health * 0.5 else 3
		for i in count:
			GhostWave.bolt(self, from, way.rotated(Vector3.UP, (i - (count - 1) / 2.0) * 0.42), what.damage)
		return
	super(what)


## Blades go through him in the dark.
func take_hit(hit: Hit) -> void:
	if state == DEAD:
		return
	if state == ASLEEP:
		wake()
		return
	var solid := _light()
	if solid <= 0.0:
		Sound.play(&"ghost_puff", hit.point)
		if _told < 3:
			_told += 1
			Game.noticed.emit("THE BLOW PASSES THROUGH HIM. HE NEEDS LIGHT TO BE HERE AT ALL.")
		return
	hit.damage *= lerpf(0.45, 1.25, solid)
	super(hit)


func _go_home() -> void:
	pass


func start_over() -> void:
	super()
	_snuff_in = 7.0


func _lightness() -> float:
	return 0.5


func _collapse(_hit: Hit) -> void:
	play(&"die", 0.1)
	await get_tree().create_timer(2.4, false).timeout
	queue_free()
