class_name Sparks
extends CPUParticles3D
## A handful of chips thrown off when something is struck: bone, or sparks, or blood too dark to
## be sure about.

static var _chip: QuadMesh


static func burst(tree: SceneTree, at: Vector3, bony: bool, weapon: Weapon) -> void:
	var colour := Color(0.95, 0.85, 0.62) if bony else Color(0.36, 0.10, 0.12)
	if weapon == null:
		colour = Color(1.0, 0.72, 0.3)
	elif weapon.chill > 0.0:
		colour = Color(0.62, 0.84, 1.0)
	var chips := Sparks.new()
	if _chip == null:
		_chip = QuadMesh.new()
		_chip.size = Vector2.ONE
		var paint := StandardMaterial3D.new()
		paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		paint.vertex_color_use_as_albedo = true
		paint.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		paint.billboard_keep_scale = true
		# One that flies past your eyes would fill the view.
		paint.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_DITHER
		paint.distance_fade_min_distance = 0.5
		paint.distance_fade_max_distance = 1.5
		_chip.material = paint
	chips.mesh = _chip
	chips.one_shot = true
	chips.explosiveness = 0.95
	chips.amount = 16
	chips.lifetime = 0.55
	chips.direction = Vector3.UP
	chips.spread = 80.0
	chips.initial_velocity_min = 1.6
	chips.initial_velocity_max = 4.6
	chips.gravity = Vector3(0, -11.0, 0)
	chips.scale_amount_min = 0.018
	chips.scale_amount_max = 0.046
	chips.color = colour
	chips.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	(tree.current_scene if tree.current_scene else tree.root).add_child(chips)
	chips.global_position = at
	chips.emitting = true
	chips.finished.connect(chips.queue_free)
