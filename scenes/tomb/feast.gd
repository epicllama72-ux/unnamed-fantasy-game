class_name Feast
extends Node3D
## The guests at the long table who are not quite dead. They sit with the rest until the bell
## calls them, then push back their chairs.

const GUEST := preload("res://scenes/monsters/skeleton.tscn")
const CHAIR := preload("res://assets/models/chair.glb")
## They have eaten well, and take that much more killing than the rest of the household: a light
## blow from the mason's maul no longer does it, though a heavy one still does.
const HARDY := 1.5

## Where they sit, as x and z. Those left of the table face right, and the other way about.
@export var seats: PackedVector2Array = []
@export var bell: SupperBell
## Whoever else comes at the last stroke.
@export var late: Array[NodePath] = []

var _guests: Array[Skeleton] = []


func _ready() -> void:
	for i in seats.size():
		var left := seats[i].x < 0.0
		var place := Transform3D(Basis(Vector3.UP, deg_to_rad(-90.0 if left else 90.0)), Vector3(seats[i].x, 0.0, seats[i].y))
		var guest: Skeleton = GUEST.instantiate()
		guest.kind = "guard" if i in [4, 9, 12] else "guest"
		guest.asleep = true
		guest.sleep_clip = [&"sit", &"sit_left", &"sit_back"][i % 3]
		guest.wake_clip = &"sit_rise"
		guest.transform = place
		add_child(guest)
		guest.max_health *= HARDY
		guest.health = guest.max_health
		var chair := RigidBody3D.new()
		chair.collision_layer = 0
		chair.collision_mask = Game.WORLD
		chair.freeze = true
		chair.mass = 6.0
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		shape.shape.size = Vector3(0.5, 1.1, 0.5)
		shape.position.y = 0.56
		chair.add_child(shape)
		var look: Node3D = CHAIR.instantiate()
		look.rotation.y = PI
		chair.add_child(look)
		chair.transform = place
		add_child(chair)
		guest.woke.connect(_push_back.bind(chair))
		_guests.append(guest)


func _push_back(chair: RigidBody3D) -> void:
	await get_tree().create_timer(0.9, false).timeout
	chair.freeze = false
	chair.apply_impulse(chair.global_basis.z * 15.0 + Vector3.UP * 5.0, Vector3.UP * 0.9)
	Sound.play(&"chair", chair.global_position)


## Three strokes of the bell, and at each one more of them lift their heads.
func rise() -> void:
	Game.noticed.emit("SUPPER IS SERVED")
	for stroke in 3:
		bell.toll(1)
		await get_tree().create_timer(0.9, false).timeout
		for i in range(stroke, _guests.size(), 3):
			if is_instance_valid(_guests[i]):
				# From now on they need no bell.
				_guests[i].wakes_at = 9.0
				_guests[i].wake()
		if stroke == 2:
			for path in late:
				if has_node(path):
					get_node(path).wake()
		await get_tree().create_timer(1.8, false).timeout
