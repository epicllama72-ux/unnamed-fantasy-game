class_name Weapon
extends Resource
## Something to hit things with. Each one lives in assets/weapons/ and has a model of the same
## name in hands.glb.

## The node in hands.glb that shows it.
@export var model := &"Sword"
@export var title := ""
@export_multiline var lore := ""

@export_group("Blow")
@export var damage := 20.0
@export var reach := 2.5
## How wide a swing catches things, in degrees.
@export var arc := 105.0
@export var speed := 1.0
@export var effort := 9.0
@export var push := 2.6
## Light swings, played one after the other, and the swing for a held button.
@export var moves: Array[StringName] = [&"slash", &"back", &"thrust"]
@export var heavy_move := &"chop"

@export_group("Nature")
@export var against_bone := 1.0
@export var against_king := 1.0
## Damage a second for four seconds, to anything with blood in it.
@export var venom := 0.0
## Seconds of numbing cold in each blow. Enough of them together freeze solid.
@export var chill := 0.0
@export var breaks_walls := false
## Heavy swings throw a crescent of ghost fire.
@export var throws_fire := false

@export_group("Sound")
@export var whoosh := &"whoosh"
@export var strike := &"hit_blade"
