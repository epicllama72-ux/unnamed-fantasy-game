class_name Chest
extends Usable
## A box with a lid. Holds red draughts, and sometimes something better.

@export var potions := 1
@export var item := &""
@export var title := ""
@export_multiline var lore := ""
@export var health_bonus := 0.0
@export var stamina_bonus := 0.0

var _open := false

@onready var _lid: Node3D = $Lid


func _ready() -> void:
	size = Vector3(1.2, 0.9, 0.9)
	super()


func prompt() -> String:
	return "" if _open else "OPEN"


func use(player: Player) -> void:
	if _open:
		return
	_open = true
	Sound.play(&"chest", global_position)
	create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT).tween_property(_lid, "rotation:x", deg_to_rad(-105.0), 0.9)
	await get_tree().create_timer(0.55, false).timeout
	player.potions += potions
	if item != &"":
		Game.mark(item)
		player.max_health += health_bonus
		player.max_stamina += stamina_bonus
		player.heal(health_bonus)
		Game.announced.emit(title, lore)
		Sound.play(&"found_weapon", global_position)
	elif potions > 0:
		Game.noticed.emit("RED DRAUGHT.  Q TO DRINK" if potions == 1 else "%d RED DRAUGHTS.  Q TO DRINK" % potions)
		Sound.play(&"found", global_position)
