class_name Wren
extends Usable
## What is left of the cupbearer, an arm's length from the open air.

@export var spoon: Weapon


func prompt() -> String:
	if not Game.has(&"spoon"):
		return "TAKE WHAT SHE IS HOLDING"
	if Game.has(&"king_dead") and not Game.has(&"told_wren"):
		return "TELL HER IT IS OVER"
	return ""


func use(player: Player) -> void:
	if Game.mark(&"spoon"):
		player.fighter.take(spoon)
		Game.announced.emit(spoon.title, spoon.lore)
		Sound.play(&"found_weapon", global_position)
	elif Game.has(&"king_dead") and Game.mark(&"told_wren"):
		Game.announced.emit("Wren", "Forty-four were poured. The last one is yours\nto pour away. Go home.")
		Sound.play(&"peace")
