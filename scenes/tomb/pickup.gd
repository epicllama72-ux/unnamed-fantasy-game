class_name Pickup
extends Usable
## Something to take: a weapon, a potion, a cup, a keepsake.

@export var weapon: Weapon
@export var potions := 0
## Remembered in Game.done under this name.
@export var item := &""
@export var title := ""
@export_multiline var lore := ""
@export var model: PackedScene
## Turns the model, in degrees, so it can lie or lean.
@export var pose := Vector3.ZERO
## More health for good, for the keepsakes.
@export var health_bonus := 0.0
@export var stamina_bonus := 0.0
@export var verb := "TAKE"

var _glint: OmniLight3D


static func of_weapon(found: Weapon) -> Pickup:
	var pickup := Pickup.new()
	pickup.weapon = found
	pickup.pose = Vector3(0, 30, 0)
	return pickup


func _ready() -> void:
	size = Vector3(0.9, 0.6, 0.9)
	super()
	if weapon and model == null:
		model = load("res://assets/models/weapon_%s.glb" % String(weapon.model).to_snake_case())
	if model:
		var look := model.instantiate() as Node3D
		look.rotation_degrees = pose
		look.position.y = 0.12 if weapon else 0.0
		add_child(look)
	_glint = OmniLight3D.new()
	_glint.light_color = Color(1.0, 0.82, 0.5)
	_glint.omni_range = 2.2
	_glint.position.y = 0.6
	add_child(_glint)


func _process(_delta: float) -> void:
	_glint.light_energy = 0.55 + 0.25 * sin(Time.get_ticks_msec() * 0.004)


func prompt() -> String:
	if weapon:
		return "%s  %s" % [verb, weapon.title.to_upper()]
	if potions > 0:
		return "TAKE  RED DRAUGHT"
	return "%s  %s" % [verb, title.to_upper()]


func use(player: Player) -> void:
	if weapon:
		player.fighter.take(weapon)
		Game.announced.emit(weapon.title, weapon.lore)
		Sound.play(&"found_weapon", global_position)
	elif potions > 0:
		player.potions += potions
		Game.noticed.emit("RED DRAUGHT.  Q TO DRINK")
		Sound.play(&"found", global_position)
	else:
		Game.mark(item)
		player.max_health += health_bonus
		player.max_stamina += stamina_bonus
		player.heal(health_bonus)
		Game.announced.emit(title, lore)
		Sound.play(&"found_weapon" if health_bonus + stamina_bonus > 0.0 else &"found", global_position)
	queue_free()
