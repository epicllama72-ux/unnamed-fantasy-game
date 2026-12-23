class_name LooseBones
extends Node3D
## A skeleton that has just stopped being one: every bone falls where the blow sends it.

const PIECES := preload("res://assets/models/loose_bones.glb")
## Old bones are cleared away once there are more than this many in the tomb.
const MOST := 110
const LASTS := 40.0

static var _library := {}


static func scatter(from: Skeleton, hit: Hit) -> void:
	var push := hit.push if hit.push.length() > 0.5 else Vector3(randf() - 0.5, 0.4, randf() - 0.5)
	var strong := hit.heavy or (hit.weapon != null and hit.weapon.push > 5.0)
	scatter_rig(from.skeleton, from.get_parent(), from.scale.x, push, strong)


static func scatter_rig(rig: Skeleton3D, into: Node, size: float, push: Vector3, strong: bool) -> void:
	if _library.is_empty():
		_learn()
	var heap := LooseBones.new()
	into.add_child(heap)
	for i in rig.get_bone_count():
		var joint := rig.get_bone_name(i)
		if not _library.has(joint):
			continue
		var piece: Dictionary = _library[joint]
		var body := RigidBody3D.new()
		body.collision_layer = 0
		body.collision_mask = Game.WORLD
		body.mass = 0.6
		body.angular_damp = 1.2
		body.linear_damp = 0.15
		var shape := CollisionShape3D.new()
		shape.shape = piece.shape
		shape.position = piece.middle
		var look := MeshInstance3D.new()
		look.mesh = piece.mesh
		look.scale = Vector3.ONE * size
		body.add_child(shape)
		body.add_child(look)
		heap.add_child(body)
		var pose := rig.global_transform * rig.get_bone_global_pose(i) * rig.get_bone_global_rest(i).affine_inverse()
		var joint_at := pose * rig.get_bone_global_rest(i).origin
		body.global_transform = Transform3D(pose.basis.orthonormalized(), joint_at)
		var spread := Vector3(randf() - 0.5, randf() * 0.7, randf() - 0.5)
		body.linear_velocity = push * randf_range(0.5, 1.0) * (1.25 if strong else 0.7) + spread * (4.2 if strong else 2.4)
		body.angular_velocity = Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5) * (22.0 if strong else 12.0)
	Sound.play(&"bones_scatter", rig.global_position + Vector3.UP * 0.5)


static func _learn() -> void:
	var scene := PIECES.instantiate()
	for part: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var box := part.mesh.get_aabb()
		var shape := BoxShape3D.new()
		shape.size = (box.size * 0.8).max(Vector3.ONE * 0.05)
		_library[String(part.name)] = {"mesh": part.mesh, "shape": shape, "middle": box.get_center()}
	scene.free()


func _ready() -> void:
	add_to_group(&"loose_bones")
	var heaps := get_tree().get_nodes_in_group(&"loose_bones")
	@warning_ignore("integer_division")
	if heaps.size() > MOST / 17:
		heaps[0].queue_free()
	# Once settled they are scenery: stop simulating them, and tidy up a good while later.
	await get_tree().create_timer(5.0, false).timeout
	for body: RigidBody3D in get_children():
		body.freeze = true
	await get_tree().create_timer(LASTS, false).timeout
	queue_free()
