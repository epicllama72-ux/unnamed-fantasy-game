class_name Brazier
extends Usable
## A cold fire bowl. Light it from the torch and it heals you and fills two draughts, and you wake
## beside it if you fall.

signal changed

## The priest's fires only give light: no rest, no healing.
@export var resting_place := true
@export var lit := false

@onready var _fire: Fire = $Fire
@onready var _crackle := AudioStreamPlayer3D.new()


func _ready() -> void:
	size = Vector3(1.3, 1.5, 1.3)
	super()
	_crackle.stream = Sound.endless(&"loop_fire")
	_crackle.volume_db = -12.0
	_crackle.unit_size = 4.0
	_crackle.max_distance = 22.0
	add_child(_crackle)
	_burn()


func _burn() -> void:
	_fire.visible = lit
	_crackle.playing = lit


func prompt() -> String:
	if not lit:
		return "LIGHT THE FIRE"
	if resting_place and not Game.in_danger() and _worth_resting(Game.player):
		return "REST BY THE FIRE"
	return ""


func _worth_resting(player: Player) -> bool:
	return player.health < player.max_health - 1.0 or player.potions < 2 or Game.done.get(&"last_bowl") != get_path()


func use(player: Player) -> void:
	if not lit:
		lit = true
		_burn()
		Sound.play(&"ignite", global_position)
		changed.emit()
	if resting_place:
		player.heal(player.max_health)
		player.potions = maxi(player.potions, 2)
		var place := player.global_transform
		place.basis = Basis(Vector3.UP, player.yaw)
		Game.done[&"last_fire"] = place
		Game.done[&"last_bowl"] = get_path()
		Game.noticed.emit("YOU WILL WAKE HERE IF YOU FALL")


func put_out() -> void:
	if not lit:
		return
	lit = false
	_burn()
	Sound.play(&"snuff", global_position)
	changed.emit()
