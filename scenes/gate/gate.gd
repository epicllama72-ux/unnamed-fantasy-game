@tool
class_name KingsGate
extends Node3D
## The way into Haldor's tomb: the stair, the carved front and its two bronze doors.

const BEAM := preload("res://shaders/sunbeam.gdshader")

## How far each door leaf stands open, in degrees.
@export var left_open := 0.0:
	set(value):
		left_open = value
		if is_node_ready():
			_hang_doors()
@export var right_open := 62.0:
	set(value):
		right_open = value
		if is_node_ready():
			_hang_doors()

@onready var _left: Node3D = $Model.find_child("DoorLeft*", false)
@onready var _right: Node3D = $Model.find_child("DoorRight*", false)


func _ready() -> void:
	_hang_doors()
	_let_in_the_sun()


## Three shafts of light leaning on the front of the gate, to be seen from across the valley.
func _let_in_the_sun() -> void:
	for beam: Vector3 in [Vector3(-14.0, 40.0, 0.15), Vector3(7.0, 22.0, 0.11), Vector3(24.0, 30.0, 0.13)]:  # offset, width, strength
		var card := MeshInstance3D.new()
		card.mesh = QuadMesh.new()
		var paint := ShaderMaterial.new()
		paint.shader = BEAM
		paint.set_shader_parameter("foot", global_transform * Vector3(0.0, 4.0, 10.0))
		paint.set_shader_parameter("offset", beam.x)
		paint.set_shader_parameter("wide", beam.y)
		paint.set_shader_parameter("strength", beam.z)
		card.mesh.material = paint
		card.custom_aabb = AABB(Vector3(-400, -100, -400), Vector3(800, 700, 800))
		card.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(card, false, Node.INTERNAL_MODE_BACK)


func _hang_doors() -> void:
	_left.rotation.y = deg_to_rad(left_open)
	_right.rotation.y = deg_to_rad(-right_open)


## When the king is dead: the doors stand wide, the cups burn like ordinary fires, and the
## mourners on the stair have turned to look at the valley.
func let_them_go() -> void:
	left_open = 96.0
	right_open = 96.0
	for cup: Fire in [$CupLeft, $CupRight]:
		cup.ghostly = false
	for mourner: Node3D in $Mourners.get_children():
		if not mourner.name.begins_with("Broken"):
			mourner.rotate_y(PI)
