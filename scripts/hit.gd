class_name Hit
extends RefCounted
## One blow: who struck it, how hard it lands and what else it does.

var damage := 10.0
var from: Node3D
var point := Vector3.ZERO
var push := Vector3.ZERO
## Heavy blows stagger, and break through a raised guard.
var heavy := false
var weapon: Weapon


static func by(attacker: Node3D, amount: float, at: Vector3, shove := Vector3.ZERO) -> Hit:
	var hit := Hit.new()
	hit.from = attacker
	hit.damage = amount
	hit.point = at
	hit.push = shove
	return hit
